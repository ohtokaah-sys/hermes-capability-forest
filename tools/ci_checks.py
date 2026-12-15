#!/usr/bin/env python3
"""本仓 CI 单一入口：把「文档声称的东西是否存在」压成一条可复现的红/绿。

设计取舍（对齐 repo-claim-verification 技能）：
  - 引擎不重复造：锚点核对用 tools/check_anchor_paths.py，链接/索引核对用 tools/check_repo_links.py。
    本脚本只做编排 + 存量记账，不另写一套判定，避免三份口径各自漂。
  - 判据：默认严格（有任何 missing 就红）；存量走 `--grandfather` 记账，只许下降，
    且永远把「grandfather N 条 / 过期 M 条」打在输出里，不隐藏。
  - 退出码：0=绿，1=红。

用法：
  python3 tools/ci_checks.py                                   # 严格：有任何 missing → 红（条数以末行 summary 为准）
  python3 tools/ci_checks.py --grandfather tools/anchor_grandfather.txt   # 记账后 → 绿
  python3 tools/ci_checks.py --repo /tmp/mut --against ../qing-plugins    # 对变异副本跑
  python3 tools/ci_checks.py --skip-anchors                    # 单独克隆：anchors 行显式 SKIP，不计 pass
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 硬地板：被检查集合为空时必须红，不许「无对象 → 0 处不一致 → PASS」。
# 教训：capabilities/ 空 + 空 INDEX.md 曾让 pass=3 fail=0 RC=0，闸门成了装饰品。
MIN_PAGES = 1
MIN_ANCHORS = 1


def run(cmd: list[str]) -> tuple[int, str]:
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def load_grandfather(path: str) -> set[tuple[str, str]]:
    """文件格式：一行 `<文件>\t<锚点路径>`；# 开头与空行忽略。"""
    entries: set[tuple[str, str]] = set()
    if not os.path.exists(path):
        return entries
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) != 2:
                print(f"  WARN grandfather 行格式不对，已忽略：{line!r}")
                continue
            entries.add((parts[0].strip(), parts[1].strip()))
    return entries


def _heads(path: str) -> set[str]:
    """二级标题集合；围栏代码块里的假标题不算。"""
    out: set[str] = set()
    fence = False
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if s.startswith("```") or s.startswith("~~~"):
                    fence = not fence
                    continue
                if fence:
                    continue
                if line.startswith("## "):
                    out.add(line[3:].strip())
    except OSError:
        pass
    return out


def _match(head: str, name: str) -> bool:
    """精确或「名称 + 括号/冒号/空格」才算；用子串会让 `## 证据锚点X` 混过去。"""
    if head == name:
        return True
    return any(head.startswith(name + p) for p in ("（", "(", "：", ":", " "))


def check_sections(repo: str):
    """INDEX 阅读路径里承诺的章节名，必须在能力页里真实存在。"""
    req = os.path.join(HERE, "required_sections.txt")
    if not os.path.exists(req):
        return None
    names = [l.strip() for l in open(req, encoding="utf-8") if l.strip() and not l.startswith("#")]
    pages = sorted(glob.glob(os.path.join(repo, "capabilities", "*.md")))
    weak = []
    for name in names:
        hit = sum(1 for p in pages if any(_match(h, name) for h in _heads(p)))
        if pages and hit < len(pages):
            weak.append(f"{name} {hit}/{len(pages)}")
    if len(pages) < MIN_PAGES:
        weak.append(f"FLOOR 能力页 {len(pages)} 个 < 硬地板 {MIN_PAGES}："
                    f"没有可检查的对象，章节检查不作任何断言，不许算 PASS")
    row = ("sections", "FAIL" if weak else "PASS",
           f"names={len(names)} pages={len(pages)} below_full={len(weak)}")
    return row, weak, names, len(pages)


def check_links(repo: str):
    rc, out = run([sys.executable, os.path.join(HERE, "check_repo_links.py"), "--repo", repo])
    broken = [l for l in out.splitlines() if l.strip().startswith("BROKEN")]
    dead = [l for l in out.splitlines() if l.strip().startswith("DEAD_ANCHOR")]
    idx_bad = [l for l in out.splitlines() if "missing_page" in l and "missing_page=[]" not in l]
    idx_bad += [l for l in out.splitlines() if "orphan_page" in l and "orphan_page=[]" not in l]
    # 硬地板（rc=5）：链接集合为空 = 没核任何东西，不许落 PASS。引擎该打 FLOOR 行；
    # 只给码不给行也要红——码与话不一致时宁可信更坏的那个。
    floor = [l.strip() for l in out.splitlines() if l.strip().startswith("FLOOR")]
    if rc == 5 and not floor:
        floor = ["FLOOR links 引擎 rc=5 但没打出 FLOOR 行（码与话不一致，不许当 PASS）"]
    if rc not in (0, 1, 2, 3, 5):
        idx_bad.append(f"ENGINE_ERROR check_repo_links rc={rc}")
    bad = bool(broken or dead or idx_bad or floor)
    row = ("links", "FAIL" if bad else "PASS",
           f"broken={len(broken)} dead_anchor={len(dead)} index_issues={len(idx_bad)} floor={len(floor)}")
    return row, broken, dead, idx_bad + floor, out


def _anchor_blocking(out: str, rc: int, gf: set[tuple[str, str]]):
    """把 check_anchor_paths 的输出转成（blocking 列表, stale 列表）。"""
    missing = [l.split(None, 2) for l in out.splitlines() if l.strip().startswith("MISSING")]
    oor = [l.strip() for l in out.splitlines() if l.strip().startswith("OUT_OF_RANGE")]
    blocking: list[str] = []
    seen: set[tuple[str, str]] = set()
    for parts in missing:
        loc, anchor = parts[1], parts[2]
        fname = loc.split(":")[0]
        # 记账键带行号：去掉行号会让「已登记的包路径上再加一条假锚点」自动免疫
        key = (fname, anchor)
        seen.add(key)
        if key not in gf:
            blocking.append(f"{loc}  {anchor}")
    # 引擎自身异常（rc 不是 0/1）必须红，不能只看 stdout 就当作缺失为 0
    if rc not in (0, 1):
        blocking.append(f"ENGINE_ERROR check_anchor_paths rc={rc}：{out.strip().splitlines()[-1:]}")
    blocking += [f"OUT_OF_RANGE {l}" for l in oor]
    return blocking, sorted(gf - seen)


def check_anchors(repo: str, against: str, gf: set[tuple[str, str]], skip_anchors: bool):
    """锚点核对只产生一行结果：SKIP 时也占一行，不许被算成 PASS。"""
    if skip_anchors:
        row = ("anchors", "SKIP",
               "未跑：没有同级 qing-plugins（--skip-anchors）。SKIP 不计通过，也没有 missing 可报")
        return row, [], [], ""
    rc, out = run([sys.executable, os.path.join(HERE, "check_anchor_paths.py"),
                   "--repo", repo, "--against", against])
    blocking, stale = _anchor_blocking(out, rc, gf)
    if rc in (0, 1):
        # 硬地板：0 条锚点 = 没核任何东西，不许落 PASS（引擎异常已由 _anchor_blocking 报红）
        m = re.search(r"anchors=(\d+)", out)
        if m is None:
            blocking.append("FLOOR anchors 计数读不到（引擎输出没有 anchors=N，不许当 0 处不一致）")
        elif int(m.group(1)) < MIN_ANCHORS:
            blocking.append(f"FLOOR 锚点 {m.group(1)} 条 < 硬地板 {MIN_ANCHORS}："
                            f"整仓没有可核的锚点，锚点检查不作任何断言")
    n_missing = sum(1 for l in out.splitlines() if l.strip().startswith("MISSING"))
    row = ("anchors", "FAIL" if blocking else "PASS",
           f"missing={n_missing} grandfather={len(gf)} stale={len(stale)} blocking={len(blocking)}")
    return row, blocking, stale, out


def _print_failures(weak, blocking, broken, dead, idx_bad, stale) -> None:
    for w in weak:
        print(f"FAIL sections {w}")
    for line in blocking:
        print(f"FAIL anchors  {line}")
    for line in broken + dead + idx_bad:
        print(f"FAIL links    {line.strip()}")
    for key in stale:
        print(f"WARN grandfather 过期未命中（应删掉这行）：{key[0]}\t{key[1]}")


def _print_coverage(out: str, out2: str, names, pages_count: int) -> None:
    """把「核了多少、跳了多少」打在屏幕上，比一句 OK 经得起追问。"""
    m = re.search(r"anchors=(\d+)\s+hit=(\d+)\s+missing=(\d+)", out)
    sk = re.search(r"skipped_internal=(\d+)", out)
    ml = re.search(r"links=(\d+)\s+broken=(\d+)\s+dead_anchor=(\d+)", out2)
    if m:
        print(f"coverage anchors 检查 {m.group(1)} 条 / 跳过 [内部] {sk.group(1) if sk else '0'} 条 / 缺失 {m.group(3)}")
    if ml:
        print(f"coverage links   {ml.group(1)} 条链接 / 断 {ml.group(2)} / 死锚 {ml.group(3)}")
    if pages_count:
        print(f"coverage sections {len(names)} 个章节名 × {pages_count} 页")


def _finish(results, out: str, out2: str, names, pages_count: int,
            gf: set, stale) -> int:
    passed = sum(1 for _, st, _ in results if st == "PASS")
    failed = sum(1 for _, st, _ in results if st == "FAIL")
    skipped = sum(1 for _, st, _ in results if st == "SKIP")
    for name, st, detail in results:
        print(f"  {st:4} {name:8} {detail}")
    _print_coverage(out, out2, names, pages_count)
    print(f"pass={passed} fail={failed} skip={skipped} of {len(results)} checks")
    if failed == 0 and skipped == 0:
        print(f"OK 文档声明与实际一致（grandfather {len(gf)} 条，stale {len(stale)}）")
        return 0
    if failed == 0:
        # 降级绿：SKIP 必须自己占一行、并且不计入 pass，否则单独克隆下「一次 SKIP 两个 PASS」
        skipped_names = [n for n, st, _ in results if st == "SKIP"]
        print(f"OK 仓内检查通过；但 SKIP {skipped} 项未核：{skipped_names} —— 这些项对跨仓锚点不作任何断言")
        return 0
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.dirname(HERE))
    ap.add_argument("--against", default=os.path.join(os.path.dirname(os.path.dirname(HERE)), "qing-plugins"),
                    help="锚点核对的目标仓（默认同级 qing-plugins）")
    ap.add_argument("--skip-anchors", action="store_true",
                    help="跳过跨仓锚点核对（单独克隆本仓、无同级 qing-plugins 时用；链接/章节仍全跑）")
    ap.add_argument("--grandfather", default="", help="存量记账文件（不传=严格模式）")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)

    gf = load_grandfather(args.grandfather) if args.grandfather else set()
    row_a, blocking, stale, out = check_anchors(repo, args.against, gf, args.skip_anchors)
    row_l, broken, dead, idx_bad, out2 = check_links(repo)
    sec = check_sections(repo)

    results = [row_a, row_l]
    weak, names, pages_count, row_s = [], [], 0, None
    if sec:
        row_s, weak, names, pages_count = sec

    _print_failures(weak, blocking, broken, dead, idx_bad, stale)
    if row_s:
        results.append(row_s)
    return _finish(results, out, out2, names, pages_count, gf, stale)


if __name__ == "__main__":
    raise SystemExit(main())

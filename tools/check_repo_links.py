#!/usr/bin/env python3
"""本仓完整性检查：Markdown 相对链接 + 死锚点 + INDEX 目录行与 capabilities 页是否一一对应。

用途：Q5 这类「说得有、仓里没有」的问题，锚点只是其中一种。本脚本管另外三种引用：
  1. `[文字](相对路径)` 链接指向的文件是否存在（跳过 http/https/mailto/纯 # 锚点）
  2. `[文字](x.md#片段)` 的片段是否真在目标文件里有对应标题（死锚点）
  3. INDEX.md 里出现的 `CM-<数字>` 与 capabilities/CM-*.md 实物文件取差集（缺页 / 孤页）

退出码契约（2026-12-13 修正，原版只按断链判红，索引问题只打印不进退出码，
导致 ci_checks 判红、本脚本判绿——独立复核抓到的硬矛盾，见台账 §17-P1.20）：
  0=全通过；1=断链；2=死锚点；3=索引缺页/孤页；4=被检查的仓不存在（不许当成「零链接=通过」）；
  5=整仓一条相对链接都没有（空集合没有地板，同样不许当成通过；2026-12-15 迭代8 F2 补）。

用法：
  python3 tools/check_repo_links.py                # 检查本仓
  python3 tools/check_repo_links.py --repo ../hermes-progressive-disclosure   # 查另一个仓（本地副本若叫 pd-repo，写实际路径即可）
"""
from __future__ import annotations

import argparse
import glob
import os
import re

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
ID_RE = re.compile(r"CM-\d+")
HEAD_RE = re.compile(r"^#{1,6}\s+(.*)$")
REMOTE_PREFIXES = ("http://", "https://", "mailto:")
# 硬地板：链接集合为空时必须红，不许「无对象 → 0 处断链 → 通过」。
# 教训：删光全部 Markdown 链接后 `links=0 broken=0` 仍 RC=0，闸门成了装饰品。
MIN_LINKS = 1


def _norm(s: str) -> str:
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", s.lower())


def _headings(path: str) -> set[str]:
    out: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                m = HEAD_RE.match(line.rstrip("\n"))
                if m:
                    out.add(_norm(m.group(1)))
    except OSError:
        pass
    return out


def _iter_links(path: str):
    """逐条产出 (行号, 原始链接目标)。读不了的文件当零链接（不炸）。"""
    try:
        fh = open(path, encoding="utf-8")
    except OSError:
        return
    with fh:
        for lineno, line in enumerate(fh, 1):
            for m in LINK_RE.finditer(line):
                yield lineno, m.group(1).strip()


def _verdict(base: str, rel_path: str, lineno: int, raw: str):
    """单条链接的判据。kind ∈ {skip, ok, broken, dead}；skip=不计数（纯 # 锚点/外链）。"""
    if raw.startswith(REMOTE_PREFIXES):
        return "skip", None
    target, _, frag = raw.partition("#")
    if not target:
        return "skip", None            # 纯 #frag 指本页，交由别的检查；这里不判
    abs_t = os.path.normpath(os.path.join(base, target))
    if not os.path.exists(abs_t):
        return "broken", (rel_path, lineno, raw)
    if frag and abs_t.endswith(".md") and _norm(frag) not in _headings(abs_t):
        return "dead", (rel_path, lineno, raw)
    return "ok", None


def check_links(root: str):
    total = 0
    broken = []
    dead_anchor = []
    for path in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
        if "/.git/" in path:
            continue
        rel = os.path.relpath(path, root)
        base = os.path.dirname(path)
        for lineno, raw in _iter_links(path):
            kind, item = _verdict(base, rel, lineno, raw)
            if kind == "skip":
                continue
            total += 1
            if kind == "broken":
                broken.append(item)
            elif kind == "dead":
                dead_anchor.append(item)
    return total, broken, dead_anchor


def check_index(root: str):
    index = os.path.join(root, "INDEX.md")
    cap_dir = os.path.join(root, "capabilities")
    if not (os.path.exists(index) and os.path.isdir(cap_dir)):
        return None
    text = open(index, encoding="utf-8").read()
    listed = set(ID_RE.findall(text))
    files = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(cap_dir, "CM-*.md"))}
    rows = [l for l in text.split("\n") if ID_RE.search(l) and ("人签" in l or "机械" in l)]
    human = [l for l in rows if "人签" in l]
    mech = [l for l in rows if "机械" in l]
    return listed, files, len(rows), len(human), len(mech)


def _report_links(total: int, broken, dead) -> None:
    print(f"links={total} broken={len(broken)} dead_anchor={len(dead)}")
    for b in broken:
        print(f"  BROKEN {b[0]}:{b[1]}  {b[2]}")
    for d in dead:
        print(f"  DEAD_ANCHOR {d[0]}:{d[1]}  {d[2]}")


def _report_index(root: str) -> int:
    idx = check_index(root)
    if not idx:
        return 0
    listed, files, rows, human, mech = idx
    miss = sorted(listed - files)
    orph = sorted(files - listed)
    print(f"index_rows={rows} pages={len(files)} missing_page={miss} orphan_page={orph}")
    print(f"signoff 人签={human} 机械={mech}")
    return len(miss) + len(orph)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    root = os.path.abspath(args.repo)

    if not os.path.isdir(root):
        print(f"REPO_MISSING 被检查的仓不存在或不是目录：{root}")
        print("  ⇒ 缺目标不能当成「零链接 = 通过」，先确认路径再跑。")
        return 4

    total, broken, dead = check_links(root)
    print(f"repo={root}")
    _report_links(total, broken, dead)
    idx_issue = _report_index(root)

    if total < MIN_LINKS:
        print(f"FLOOR links={total} < 硬地板 {MIN_LINKS}：整仓没有一条相对链接可核，"
              f"链接检查不作任何断言，不许算 PASS（删光链接也会落到这里）")
        return 5
    if broken:
        return 1
    if dead:
        return 2
    if idx_issue:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""证据可核验比例：46 条能力里，外部读者能自己核对几条。

来源：2026-12-15 游宝才 / 刘勇 / 崔远涛 三方评审同一条 —— 「证据 94%+ 是 `[内部]`，
外部读者核不了」。本脚本把这件事变成可复跑的数字 + 一张逐条清单：数字不许手抄，
清单里的每一行都要能指回页内某一行实物。

两级口径（别混，混了就是拿一个数冒充另一个数）：
  pages_*    页面级。一条能力页里**全部**「- 证据：」行都含 `[内部]` ⇒ 仅内部证据；
             只要有一条不带 `[内部]` ⇒ 公开可核验。总数 = `ls capabilities/CM-*.md | wc -l`。
  anchors_*  锚点级。上述「- 证据：」行，一行一锚点，取该行**第一个**反引号片段
             （页内固定格式 `- 证据：`<锚点>`｜状态：…`，第二个反引号是代码符号/说明，不算锚点）。

红（exit 1，fail-closed）：
  1) 某页一条「- 证据：」行都没有 → 判不了，不许静默算进任何一边
  2) 有非 `[内部]` 锚点既不在 EVIDENCE_PUBLIC.md 正表、也不在缺口表（有人没交代）
  3) 正表某行对不上实物：页/行不存在、锚点文本不符、或那行带 `[内部]`
  4) 缺口表某行其实能在公开仓定位 → 该进正表，不许留在缺口里充数
  5) README.md / INDEX.md 的比例行与现读数字不一致（漂移：页面增删了没更新文案）
  6) 正表目标文件在公开仓核不到，或行号超出文件尾（拿不存在的路径充数）
  7) 正表行数 + 缺口行数 ≠ anchors_public（行数等式不成立：复制行虚增、漏删行）
  8) 正表内同一 (能力 id, 页内行号) 出现多次 → 重复行，点名是哪一个
  9) 缺口表内同一 (能力 id, 页内行号) 出现多次 → 重复行，点名是哪一个

绿（exit 0）：上述全过。
用法：
    python3 tools/evidence_ratio.py            # 全量报告
    python3 tools/evidence_ratio.py --check    # 精简版（make ci 用）
    python3 tools/evidence_ratio.py --json     # 机器可读
    python3 tools/evidence_ratio.py --repo /tmp/x  # 核另一份仓（测试夹具）
退出码：0=绿；1=红；2=仓内文件读不了/结构坏
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)

EVID_LINE_RE = re.compile(r"^\s*-\s*证据[：:](.*)$")
TICK_RE = re.compile(r"`([^`]+)`")
INTERNAL = "[内部]"
PUBLIC_DOC = "EVIDENCE_PUBLIC.md"
PUBLIC_START = "<!-- public-anchors:start -->"
PUBLIC_END = "<!-- public-anchors:end -->"
GAP_START = "<!-- gaps:start -->"
GAP_END = "<!-- gaps:end -->"
ROW_RE = re.compile(r"^\|\s*CM-(\d+)\s*\|")
PAGE_REF_RE = re.compile(r"CM-(\d+)\.md:(\d+)")
TRAIL_PAREN_RE = re.compile(r"[（(][^（）()]*[）)]\s*$")
SPAN_RE = re.compile(r"^(.*?):(\d+(?:-\d+)?)$")


def load_pages(root: str) -> dict[str, list[dict]]:
    """扫能力页，收集每页的「- 证据：」行（一行 = 一个深度点证据）。"""
    pages: dict[str, list[dict]] = {}
    for path in sorted(glob.glob(os.path.join(root, "capabilities", "CM-*.md"))):
        cap_id = os.path.basename(path)[:-3]
        evid = []
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                if not EVID_LINE_RE.match(line):
                    continue
                tick = TICK_RE.search(line)
                evid.append({
                    "id": cap_id,
                    "page_line": lineno,
                    "anchor": tick.group(1).strip() if tick else "",
                    "internal": INTERNAL in line,
                })
        pages[cap_id] = evid
    return pages


def split_anchor(anchor: str) -> tuple[str, str]:
    """把锚点拆成 (路径, 行号区间)。行号可为空或 `a-b`。"""
    a = anchor.strip()
    if a.startswith(INTERNAL):
        a = a[len(INTERNAL):].strip()
    a = TRAIL_PAREN_RE.sub("", a).strip()
    m = SPAN_RE.match(a)
    if m:
        return m.group(1).strip(), m.group(2)
    return a, ""


def resolve(roots: list[str], path: str, span: str) -> dict | None:
    """在候选仓根里找锚点目标文件；找到返回 {root, path, lines, in_range}。"""
    if not path:
        return None
    for r in roots:
        target = os.path.join(r, path)
        if os.path.isfile(target):
            with open(target, encoding="utf-8", errors="replace") as fh:
                lines = sum(1 for _ in fh)
            in_range = True
            if span:
                in_range = int(span.split("-")[-1]) <= lines
            return {"root": r, "path": path, "lines": lines, "in_range": in_range}
    return None


def _block(text: str, start: str, end: str) -> str:
    m = re.search(re.escape(start) + r"(.*?)" + re.escape(end), text, re.S)
    if not m:
        raise ValueError(f"找不到标记块 {start} … {end}")
    return m.group(1)


def _rows(segment: str) -> list[dict]:
    """解析标记块里的表行：能力 id + 页内行号（写在锚点格里的 `CM-xx.md:行`）+ 锚点文本。"""
    out = []
    for line in segment.splitlines():
        m = ROW_RE.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        ref = PAGE_REF_RE.search(line)
        tick = TICK_RE.search(cells[1]) if len(cells) > 1 else None
        out.append({
            "id": f"CM-{int(m.group(1)):02d}",
            "page_line": int(ref.group(2)) if ref else None,
            "anchor": tick.group(1).strip() if tick else "",
        })
    return out


def headline(total: int, pub: int, internal: int, anchors_public: int) -> str:
    """README / INDEX 顶部那一行（逐字比对的唯一真身）。"""
    return (f"{total} 条能力中：公开可核验 {pub} 条 / 仅内部证据 {internal} 条"
            f"（锚点级：不带 [内部] 的「- 证据：」行 {anchors_public} 条）")


def _page_counts(pages: dict[str, list[dict]]) -> tuple[int, list, list, list]:
    total = len(pages)
    pub, interior, empty = [], [], []
    for cap_id, evid in pages.items():
        if not evid:
            empty.append(cap_id)
        elif all(e["internal"] for e in evid):
            interior.append(cap_id)
        else:
            pub.append(cap_id)
    return total, pub, interior, empty


def _roots(root: str) -> tuple[list[str], str, bool]:
    """候选仓根：本仓 + 同级 qing-plugins（可用 QING_PLUGINS 指路）。"""
    env_sib = os.environ.get("QING_PLUGINS", "").strip()
    sibling = os.path.abspath(env_sib) if env_sib else os.path.join(os.path.dirname(root), "qing-plugins")
    have = os.path.isdir(sibling)
    return ([root, sibling] if have else [root]), sibling, have


def _load_public_doc(root: str) -> tuple[list[dict], list[dict], str | None]:
    """读 EVIDENCE_PUBLIC.md 的正表与缺口表；结构坏就返回错因（不抛）。"""
    try:
        with open(os.path.join(root, PUBLIC_DOC), encoding="utf-8") as fh:
            text = fh.read()
        return (_rows(_block(text, PUBLIC_START, PUBLIC_END)),
                _rows(_block(text, GAP_START, GAP_END)), None)
    except OSError as exc:
        return [], [], f"读不了 {PUBLIC_DOC}：{exc}"
    except ValueError as exc:
        return [], [], f"{PUBLIC_DOC} 结构坏：{exc}"


def _audit_table(table: list[dict], page_lines: dict) -> tuple[list[str], set]:
    problems, listed = [], set()
    for row in table:
        k = (row["id"], row["page_line"])
        real = page_lines.get(k)
        if real is None:
            problems.append(f"正表行指不到页内证据行：{row['id']} 第 {row['page_line']} 行")
        elif real["internal"]:
            problems.append(f"正表行指向的页内证据带 `[内部]`（应挪进缺口表）：{row['id']}:{row['page_line']}")
        elif row["anchor"] and real["anchor"] and row["anchor"] != real["anchor"]:
            problems.append(f"正表锚点文本与页内不符：{row['id']}:{row['page_line']}"
                            f" 表=`{row['anchor']}` 页=`{real['anchor']}`")
        else:
            listed.add(k)
    return problems, listed


def _audit_gaps(gaps: list[dict], page_lines: dict) -> tuple[list[str], set]:
    problems, listed = [], set()
    for row in gaps:
        k = (row["id"], row["page_line"])
        real = page_lines.get(k)
        if real is None:
            problems.append(f"缺口行指不到页内证据行：{row['id']} 第 {row['page_line']} 行")
        elif real["internal"]:
            problems.append(f"缺口行指向的证据本来就带 `[内部]`（缺口表只收「未标但核不了」）："
                            f"{row['id']}:{row['page_line']}")
        else:
            listed.add(k)
    return problems, listed


def _audit_ledger(table: list[dict], gaps: list[dict], anchors_public_count: int) -> list[str]:
    """清单必须把 anchors_public 一一交代：行数等式 + 两张表各自不许有重复行。

    只查「交代过的行」是不够的：复制一行正表，重复行会把行数虚增，
    而「没交代去向」那一条因为 key 已入 listed 不会红——这就是可绕过的口子。
    """
    problems: list[str] = []
    got = len(table) + len(gaps)
    if got != anchors_public_count:
        diff = got - anchors_public_count
        problems.append(
            f"正表 {len(table)} 行 + 缺口 {len(gaps)} 行 = {got} ≠ anchors_public={anchors_public_count}"
            f"（{'多' if diff > 0 else '少'} {abs(diff)} 行：行数等式不成立，"
            f"{'多出来的多半是复制行/漏删行' if diff > 0 else '有锚点没落到任何一张表'}）")
    for name, rows in (("正表", table), ("缺口表", gaps)):
        counts: dict[tuple, int] = {}
        for row in rows:
            key = (row["id"], row["page_line"])
            counts[key] = counts.get(key, 0) + 1
        for (cap_id, page_line), times in sorted(counts.items()):
            if times > 1:
                problems.append(
                    f"{name}行重复：{cap_id} 第 {page_line} 行出现 {times} 次"
                    f"（同一锚点只能列一次；重复行会把行数等式虚增，别拿复制行充数）")
    return problems


def _audit_targets(table: list[dict], gaps: list[dict], roots: list[str], have_sibling: bool):
    """正表目标要在公开仓命中；缺口行不许混进真能核的。没同级克隆就 SKIP，不冒充通过。"""
    if not have_sibling:
        return [], "SKIP(no-sibling)"
    problems = []
    for row in table:
        path, span = split_anchor(row["anchor"])
        hit = resolve(roots, path, span)
        if not hit:
            problems.append(f"正表行公开仓核不到实物：{row['id']}:{row['page_line']} `{path}`")
        elif not hit["in_range"]:
            problems.append(f"正表行行号超出目标文件行数（{hit['lines']} 行）："
                            f"{row['id']}:{row['page_line']} `{row['anchor']}`")
    for row in gaps:
        path, span = split_anchor(row["anchor"])
        if resolve(roots, path, span):
            problems.append(f"缺口行其实在公开仓能定位（应挪进正表）：{row['id']}:{row['page_line']} `{path}`")
    return problems, "OK"


def _audit_headline(root: str, expect: str) -> tuple[list[str], dict]:
    problems, hits = [], {}
    for name in ("README.md", "INDEX.md"):
        try:
            with open(os.path.join(root, name), encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            problems.append(f"读不了 {name}：{exc}")
            continue
        hits[name] = expect in text
        if hits[name]:
            continue
        stale = [l.strip() for l in text.splitlines() if "条能力中：" in l]
        problems.append(f"{name} 的比例行与现读不一致。应为：{expect}"
                        + (f"；实际：{stale[0]}" if stale else "；文件里根本没有这一行"))
    return problems, hits


def analyse(root: str) -> dict:
    pages = load_pages(root)
    if not pages:
        raise ValueError("capabilities/CM-*.md 一条都没扫到（空集合不许算成 0/0）")

    total, pub_pages, int_pages, empty_pages = _page_counts(pages)
    all_evid = [e for evid in pages.values() for e in evid]
    anchors_public = [e for e in all_evid if not e["internal"]]
    roots, sibling, have_sibling = _roots(root)
    table, gaps, doc_err = _load_public_doc(root)
    page_lines = {(e["id"], e["page_line"]): e for e in all_evid}

    problems: list[str] = []
    if empty_pages:
        problems.append("判不了（页内没有任何「- 证据：」行，不许算进任一边）：" + ", ".join(empty_pages))
    if doc_err:
        problems.append(doc_err)
        resolve_state = "SKIP(doc)"
    else:
        listed: set = set()
        for found, part in (_audit_table(table, page_lines), _audit_gaps(gaps, page_lines)):
            problems += found
            listed |= part
        problems += _audit_ledger(table, gaps, len(anchors_public))
        problems += [f"未标 `[内部]` 的锚点没交代去向（正表/缺口皆无）：{e['id']}:{e['page_line']} `{e['anchor']}`"
                     for e in anchors_public if (e["id"], e["page_line"]) not in listed]
        target_problems, resolve_state = _audit_targets(table, gaps, roots, have_sibling)
        problems += target_problems

    expect = headline(total, len(pub_pages), len(int_pages), len(anchors_public))
    line_problems, hits = _audit_headline(root, expect)
    problems += line_problems

    return {
        "root": root,
        "pages_total": total,
        "pages_public": sorted(pub_pages),
        "pages_internal": sorted(int_pages),
        "pages_no_evidence": sorted(empty_pages),
        "anchors_total": len(all_evid),
        "anchors_public": len(anchors_public),
        "anchors_internal": len(all_evid) - len(anchors_public),
        "public_anchor_rows": len(table),
        "gap_rows": len(gaps),
        "resolve": resolve_state,
        "sibling": sibling if have_sibling else None,
        "headline": expect,
        "headline_present": hits,
        "problems": problems,
    }


def report(res: dict, verbose: bool) -> None:
    pub, interior = len(res["pages_public"]), len(res["pages_internal"])
    print("证据可核验比例（数字全部现读；脚本 tools/evidence_ratio.py）")
    print(f"  pages_total={res['pages_total']}  pages_public={pub}  pages_internal={interior}"
          f"  pages_no_evidence={len(res['pages_no_evidence'])}")
    print(f"  anchors_total={res['anchors_total']}  anchors_internal={res['anchors_internal']}"
          f"  anchors_public={res['anchors_public']}")
    print(res["headline"])
    print("  口径（页面级）：该页全部「- 证据：」行都含 [内部] ⇒ 仅内部证据；"
          "只要有一条不带 [内部] ⇒ 公开可核验。锚点级按「- 证据：」行计，一行一锚点（取该行第一个反引号片段）。")
    print(f"  {PUBLIC_DOC}: 正表 {res['public_anchor_rows']} 行 + 缺口 {res['gap_rows']} 行"
          f" = {res['public_anchor_rows'] + res['gap_rows']}（应等于 anchors_public={res['anchors_public']}）"
          f"｜正表实物核对={res['resolve']}")
    if res["resolve"] == "SKIP(doc)":
        print("  SKIP 正表实物核对：EVIDENCE_PUBLIC.md 读不出/结构坏，没得核（上面已点名）——不计通过。")
    elif res["resolve"] == "SKIP(no-sibling)":
        print("  SKIP 正表实物核对：未找到同级克隆 ../qing-plugins（可用 QING_PLUGINS=/path 指定）"
              "——这一项本轮没核，不计通过。")
    if verbose:
        print("公开可核验的页面：" + (", ".join(res["pages_public"]) or "（无）"))
        print("仅内部证据的页面：" + (", ".join(res["pages_internal"]) or "（无）"))
        print("复跑：python3 tools/evidence_ratio.py --check（make ci 里同一道闸）")
    if not res["problems"]:
        if res["resolve"] == "OK":
            print("OK evidence_ratio：比例行、正表、缺口表三者与仓库实物一致（含目标文件实物核对）")
        else:
            print("OK evidence_ratio：比例行与清单结构一致；目标文件实物核对=SKIP（没核，不计通过，别当已核）")
        return
    print(f"FAIL evidence_ratio: {len(res['problems'])} 项问题")
    for line in res["problems"]:
        print(f"  - {line}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="证据可核验比例（页面级 + 锚点级）")
    ap.add_argument("--repo", default=DEFAULT_ROOT, help="仓根（默认本脚本上一级）")
    ap.add_argument("--check", action="store_true", help="精简输出（make ci 用）")
    ap.add_argument("--json", action="store_true", help="机器可读 JSON")
    args = ap.parse_args(argv)

    try:
        res = analyse(os.path.abspath(args.repo))
    except (OSError, ValueError) as exc:
        print(f"FAIL evidence_ratio: {exc}")
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        report(res, verbose=not args.check)
    return 1 if res["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

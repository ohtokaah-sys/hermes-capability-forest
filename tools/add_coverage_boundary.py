#!/usr/bin/env python3
"""给能力页批量加一行「覆盖边界：」——脚本化插入，幂等，不逐页手改。

背景：迭代10 · forest T2。每页判据小节末尾补一行覆盖边界，讲清「这页的判据证到哪、
证不到哪」。诚实优先——证据锚点里真有本仓可跑用例的页写具体命令，其余一律写默认值，
不许编。

插入位置（--anchor auto，默认）：
  1) 标题含「判据」的小节（如 `### 判据`、`### 判据与验收`）→ 该小节最后一个列表项之后；
  2) 该页没有判据小节的 → 退回 `## 我们的做法（深度点）` 小节最后一个列表项之后。
  行缩进与列表项一致（这些页的列表项是顶层，故不带缩进）。

内容规则：
  证据锚点小节里有「本仓可跑」行、且其反引号路径在本仓真实存在 ⇒
    覆盖边界：覆盖 `bash <path>`（本仓用例，<说明>）；不覆盖 运行时行为与外部环境（需实跑才能证明）
  否则（含路径不在本仓、只有仓外用例、或没有可跑用例）⇒
    覆盖边界：本页判据为方法论/文档级；不覆盖 运行时行为与外部环境（需实跑才能证明）

幂等：该页已有 `- 覆盖边界：` 行 ⇒ 跳过，不重复插。

注意（行号耦合）：本脚本在页内插一行后，该页被插点之后的所有行号都会 +1。EVIDENCE_INDEX.md 的正表/缺口表按「页码 + 行号」引用页面行，
若插入点位于被引用行之前，`make check` 的 evidence 员会报 FAIL（引用行不再是证据行）。处置：按报错的「期望文本」把 EVIDENCE_INDEX.md
相应行的行号 +1；这是人工联动点，脚本不自动改正表，防止静默改写公开引用。

用法：
    python3 tools/add_coverage_boundary.py            # 实插
    python3 tools/add_coverage_boundary.py --dry-run  # 只报不写
    python3 tools/add_coverage_boundary.py --anchor judge-only   # 只改有判据小节的页
    python3 tools/add_coverage_boundary.py --repo /tmp/x        # 对另一份仓跑（测试夹具）
退出码：0=已插完（含「无需插」）；1=有页找不到落点（红，不静默）；2=读不了文件。
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
LIST_RE = re.compile(r"^(\s*)[-*]\s+")
EXIST_RE = re.compile(r"^\s*-\s*覆盖边界[：:]")
TICK_RE = re.compile(r"`([^`]+)`")
DEEP_SECTION = "我们的做法（深度点）"
EVID_SECTION = "证据锚点"

DEFAULT_TEXT = "覆盖边界：本页判据为方法论/文档级；不覆盖 运行时行为与外部环境（需实跑才能证明）"


def read_page(path: str) -> list[str]:
    with open(path, encoding="utf-8") as fh:
        return fh.read().split("\n")


def section_range(lines: list[str], needle: str | None, level: int | None) -> tuple[int, int] | None:
    """返回 (heading_index, end_index)；标题文本含 needle（None=按 level 匹配首个）。"""
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if not m:
            continue
        hlevel, text = len(m.group(1)), m.group(2).strip()
        if needle is not None and needle not in text:
            continue
        if needle is None and level is not None and hlevel != level:
            continue
        end = len(lines)
        for j in range(i + 1, len(lines)):
            m2 = HEADING_RE.match(lines[j])
            if m2 and len(m2.group(1)) <= hlevel:
                end = j
                break
        return i, end
    return None


def last_list_item(lines: list[str], start: int, end: int) -> int | None:
    """小节内最后一个列表项的行号（找不到返回 None）。"""
    for i in range(end - 1, start, -1):
        if LIST_RE.match(lines[i]):
            return i
    return None


def find_anchor(lines: list[str], policy: str) -> tuple[int, str, str] | None:
    """定位落点：返回 (插在哪一行之后, 落点类型, 小节标题)。"""
    judge = section_range(lines, "判据", None)
    if judge:
        head, end = judge
        idx = last_list_item(lines, head, end)
        if idx is not None:
            return idx, "judge", HEADING_RE.match(lines[head]).group(2).strip()
        return None
    if policy == "judge-only":
        return None
    deep = section_range(lines, DEEP_SECTION, None)
    if deep:
        head, end = deep
        idx = last_list_item(lines, head, end)
        if idx is not None:
            return idx, "fallback", DEEP_SECTION
    return None


def runnable_commands(lines: list[str], repo: str) -> list[str]:
    """证据锚点小节里「本仓可跑」行，反引号路径在本仓真实存在的才算。"""
    evid = section_range(lines, EVID_SECTION, None)
    if not evid:
        return []
    head, end = evid
    cmds: list[str] = []
    for line in lines[head:end]:
        if "本仓可跑" not in line:
            continue
        for tick in TICK_RE.findall(line):
            path = tick.strip()
            if not path.endswith(".sh") or not os.path.exists(os.path.join(repo, path)):
                continue
            cmd = f"bash {path}"
            if cmd not in cmds:
                cmds.append(cmd)
    return cmds


def boundary_text(lines: list[str], repo: str) -> str:
    cmds = runnable_commands(lines, repo)
    if not cmds:
        return DEFAULT_TEXT
    listed = "、".join(f"`{c}`" for c in cmds)
    return f"覆盖边界：覆盖 {listed}（本仓用例，accept/reject 判定）；不覆盖 运行时行为与外部环境（需实跑才能证明）"


def process_page(path: str, repo: str, policy: str, dry_run: bool) -> tuple[str, str]:
    """返回 (动作, 说明)；动作 ∈ inserted / skipped / blocked。"""
    lines = read_page(path)
    if any(EXIST_RE.match(line) for line in lines):
        return "skipped", "已有覆盖边界行"
    anchor = find_anchor(lines, policy)
    if anchor is None:
        return "blocked", "找不到判据小节，也找不到可退回落点"
    idx, kind, sec = anchor
    newline = "- " + boundary_text(lines, repo)
    lines.insert(idx + 1, newline)
    if not dry_run:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
    return "inserted", f"{kind}:{sec}"


def main() -> int:
    ap = argparse.ArgumentParser(description="给能力页批量加「覆盖边界：」行")
    ap.add_argument("--repo", default=DEFAULT_ROOT, help="仓库根（默认本仓）")
    ap.add_argument("--pattern", default="capabilities/CM-*.md")
    ap.add_argument("--anchor", choices=("auto", "judge-only"), default="auto")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pages = sorted(glob.glob(os.path.join(args.repo, args.pattern)))
    if not pages:
        print(f"ERROR 没有匹配到页面：{args.pattern}", file=sys.stderr)
        return 2

    counts = {"inserted": 0, "skipped": 0, "blocked": 0}
    kinds = {"judge": 0, "fallback": 0}
    for path in pages:
        action, note = process_page(path, args.repo, args.anchor, args.dry_run)
        counts[action] += 1
        if action == "inserted":
            kinds[note.split(":")[0]] += 1
        elif action == "blocked":
            print(f"BLOCKED {os.path.relpath(path, args.repo)}｜{note}")
        if action == "inserted" and args.dry_run:
            print(f"would-insert {os.path.relpath(path, args.repo)}｜{note}")

    mode = "（dry-run，未写盘）" if args.dry_run else ""
    print(f"inserted={counts['inserted']} skipped={counts['skipped']} total={len(pages)}{mode}")
    print(f"anchor 落点：judge={kinds['judge']} fallback={kinds['fallback']} blocked={counts['blocked']}")
    return 1 if counts["blocked"] else 0


if __name__ == "__main__":
    sys.exit(main())

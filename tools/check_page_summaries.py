#!/usr/bin/env python3
"""页首「10 分钟」摘要块的硬闸。

口径（全部机械可判，不看语义）：
  0. 摘要块必须在**页首**：第一个非空标题行（`# …`）之后、正文任何 `##`/`###` 小节之前。
     块被搬到页尾、或塞进某个 `##` 小节里 → 红并点名（本闸不认「整页任意位置有个块」）。
  1. 每个能力页 `capabilities/CM-*.md` 必须恰好有一个摘要块；缺块 → 红并点名。
  2. 摘要块必须恰好 3 行（`**10 分钟**：①` / `②` / `③`），中间夹空行 → 红。
  3. 任一行正文 > 40 字 → 红。**「字」= Unicode 字符数**（中文、标点、反引号各计 1）；
     「正文」= ①/②/③ 之后的正文，**不含** `**10 分钟**：` 前缀，也不含行首 `①②③` 标记符
     及其后的空白——这三行本身是给人 10 秒扫的，宁可短。
  4. ②行里的每个反引号片段（路径/命令/符号）必须在本页正文逐字出现过；
     块内文字不算「正文」，否则自己引自己等于没核。找不到 → 红并列出「哪个片段、哪一页」。
     ②行允许不写反引号（例：`本页仅为方法论，无实现证据`）——那种情况本闸不判，由人读。
  5. 页数与摘要块数必须相等；页面数**现读**（`--glob` 匹配到的文件），不写死任何数字。

退出码：0 = 全部通过；1 = 有任一违规；2 = 用法/读不到文件。

用法：
  python3 tools/check_page_summaries.py                  # 在本仓根跑
  python3 tools/check_page_summaries.py --repo /path --glob 'capabilities/CM-*.md'
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

BLOCK_START = "**10 分钟**："
MARKERS = ("①", "②", "③")
MAX_CHARS = 40
METHOD_ONLY = "本页仅为方法论，无实现证据"

_START_RE = re.compile(r"^\s*" + re.escape(BLOCK_START) + r"\s*" + MARKERS[0] + r"\s*")
_CONT_RE = re.compile(r"^\s*(" + "|".join(MARKERS[1:]) + r")\s*")
_BQ_RE = re.compile(r"`([^`\n]+)`")
_TITLE_RE = re.compile(r"^#{1,6}\s")     # 标题行（`# …`、`## …` 都算）
_SECTION_RE = re.compile(r"^#{2,6}\s")   # 正文小节（`##` 及更深）


class PageSummaryError(Exception):
    """用法错误（读不到仓库/没有页面）。"""


def _content_of(line: str, index: int) -> str:
    """取该行的「正文」：去掉块前缀与行首标记符，再去首尾空白。"""
    pattern = _START_RE if index == 0 else _CONT_RE
    m = pattern.match(line)
    return line[m.end():].strip() if m else line.strip()


def _find_blocks(lines):
    """返回 [(start_index, end_index)]，end 为块后的下一个下标（不含）。"""
    return [(i, i + 3) for i, ln in enumerate(lines) if _START_RE.match(ln)]


def _head_region(lines):
    """页首区 [start, end)：标题行之后、正文第一个 `##` 小节之前。

    起始 = 第一个 `# …` 标题行的下一行（页面没标题行时退回第一行之后；
    标题缺失属派生索引/章节闸的判据，本闸不重复判）。
    终点 = 第一个 `##` 及更深小节的起始行（没有小节时取页尾）。
    """
    title = next((i for i, ln in enumerate(lines) if _TITLE_RE.match(ln)), None)
    start = 0 if title is None else title + 1
    end = next((i for i, ln in enumerate(lines)
                if i >= start and _SECTION_RE.match(ln)), len(lines))
    return start, end


def _shape_issues(lines, start: int, name: str):
    """规则 2：第 2/3 行必须是 ②/③；空行、少行、多行都算形状错。"""
    for offset, marker in ((1, MARKERS[1]), (2, MARKERS[2])):
        line = lines[start + offset] if start + offset < len(lines) else ""
        if not line.strip() or not _CONT_RE.match(line) or not line.strip().startswith(marker):
            return [(
                "bad_block_shape", name,
                f"摘要块第 {offset + 1} 行不是 `{marker}` 行（空行/多行/少行都算）",
            )]
    return []


def _content_issues(content, name: str):
    """规则 3：每行正文 ≤ MAX_CHARS 字，且不许是空的。"""
    issues = []
    for i, body in enumerate(content):
        if not body:
            issues.append(("empty_line", name, f"{MARKERS[i]} 行是空的"))
        elif len(body) > MAX_CHARS:
            issues.append((
                "line_too_long", name,
                f"{MARKERS[i]} 行 {len(body)} 字 > {MAX_CHARS} 字：{body}",
            ))
    return issues


def _anchor_issues(content, page_text: str, name: str):
    """规则 4：②行每个反引号片段须在块外正文逐字出现（防编造路径/命令）。"""
    return [
        ("anchor_not_in_page", name, f"②行片段 `{frag}` 在本页正文找不到（块外逐字搜索）")
        for frag in _BQ_RE.findall(content[1])
        if frag.strip() and frag not in page_text
    ]


def check_page(path: str):
    """返回该页的问题列表（空列表 = 通过）。"""
    name = os.path.basename(path)
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    blocks = _find_blocks(lines)
    if not blocks:
        return [("missing_block", name, "页首没有 `**10 分钟**：①` 摘要块")]

    issues = []
    head_start, head_end = _head_region(lines)
    if not any(head_start <= start and end <= head_end for start, end in blocks):
        issues.append((
            "block_not_at_head", name,
            f"摘要块在第 {blocks[0][0] + 1} 行，不在页首区"
            f"（须整块落在第 {head_start + 1}–{head_end} 行之间：标题行之后、正文第一个 `##` 小节之前）",
        ))
    if len(blocks) > 1:
        issues.append(("duplicate_block", name, f"有 {len(blocks)} 个摘要块，只允许 1 个"))
    for start, end in blocks:
        shape = _shape_issues(lines, start, name)
        issues.extend(shape)
        if shape:
            continue
        content = [_content_of(lines[start + i], i) for i in range(3)]
        issues.extend(_content_issues(content, name))
        issues.extend(_anchor_issues(content, "\n".join(lines[:start] + lines[end:]), name))
    return issues


def check_repo(repo: str, pattern: str):
    """返回 (pages, issues)。"""
    pages = sorted(glob.glob(os.path.join(repo, pattern)))
    if not pages:
        raise PageSummaryError(f"按 `{pattern}` 在 {repo} 找不到任何能力页")
    issues, blocks = [], 0
    for path in pages:
        issues.extend(check_page(path))
        with open(path, encoding="utf-8") as fh:
            blocks += len(_find_blocks(fh.read().split("\n")))
    if blocks != len(pages):
        issues.append((
            "count_mismatch", "*",
            f"页面数 {len(pages)} ≠ 摘要块数 {blocks}（现读 glob，不写死数字）",
        ))
    return pages, issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="页首 10 分钟摘要块硬闸")
    ap.add_argument("--repo", default=".", help="仓库根（默认当前目录）")
    ap.add_argument("--glob", default="capabilities/CM-*.md", help="能力页匹配式（相对 repo）")
    args = ap.parse_args(argv)

    try:
        pages, issues = check_repo(args.repo, args.glob)
    except PageSummaryError as exc:
        print(f"FAIL page-summaries: {exc}")
        return 2

    for kind, name, detail in issues:
        print(f"FAIL {kind} {name}: {detail}")
    if issues:
        print(f"FAIL 摘要块闸：pages={len(pages)} issues={len(issues)}"
              f"（口径：页首 / 3 行 / 每行 ≤{MAX_CHARS} 字 / ②片段须在正文逐字出现）")
        return 1

    print(f"OK 摘要块闸：pages={len(pages)} blocks={len(pages)}"
          f" max_chars={MAX_CHARS}（逐页 3 行，②片段全部在本页正文出现）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

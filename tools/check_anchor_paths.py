#!/usr/bin/env python3
"""检查 capabilities/*.md 里不带 [内部] 的路径锚点：目标仓里有没有这个文件，行号落没落在文件行数内。

用途：防止「能力条目声称已落地，但公开仓里没有那个文件」，以及「文件在、行号是编的」。
口径：
  - 只扫 capabilities/*.md
  - 只取反引号包裹的锚点，且该锚点所在行不含 [内部]（更严格：只认紧挨着这条锚点的 [内部] 标记）
  - 去掉 `:行号` / `:起-止` 尾巴后判存在性；带行号的锚点再做一次范围校验：
    `:N` 要求目标文件行数 ≥ N，`:N-M` 要求行数 ≥ M，越界记为 OUT_OF_RANGE 并计入失败
  - 行号窗口 = `:N` → [N-2, N+2]，`:N-M` → [N-2, M+2]（夹到文件首尾）
  - 内容锚（WARN，不判红）：同一行里锚点之外的代码符号反引号（如 `_is_enabled()`）就是「被声称的关键词」；
    窗口里一个都找不到 → WARN_CONTENT；窗口全空也 WARN。同行没有符号可提 → 计入 content_skipped（不猜、不报喜）
  - 内容锚只报警不判红：同一符号可能写在相邻段、或符号本身是概念名而非代码名，判红会误伤
  - 排除 `packages/…`（省略号占位）这类模板文本

用法：
  python3 tools/check_anchor_paths.py --against ../qing-plugins
  python3 tools/check_anchor_paths.py --against ../qing-plugins --prefix packages/
  # 自测：把某个锚点改成 :99999 → 期望 OUT_OF_RANGE + rc=1；改回 → rc=0
退出码：0=全部命中且行号在范围内（或无可扫锚点），1=有缺失或有行号越界，2=找不到 capabilities 目录。
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ANCHOR_RE = re.compile(r"`([^`]+)`")
LINE_SUFFIX_RE = re.compile(r":\d+(-\d+)?$")
SKIP_TOKENS = ("packages/…", "…")
SYMBOL_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
# 这些词写进反引号也不是「代码符号」，当关键词会天天误报
STOP_SYMBOLS = {"true", "false", "none", "null", "make", "python3", "json", "yaml"}


SKIPPED = {"internal": 0}


def claimed_symbols(line: str, anchor_start: int, anchor_end: int):
    """同一行、锚点之外的代码符号反引号 = 这条锚点声称的东西（如 `_is_enabled()` / `kanban_create`）。"""
    out = []
    for m in ANCHOR_RE.finditer(line):
        if m.start() >= anchor_start and m.end() <= anchor_end:
            continue
        tok = m.group(1).strip().rstrip("()")
        if not tok or "/" in tok or "…" in tok or " " in tok:
            continue
        if not SYMBOL_RE.fullmatch(tok) or tok.lower() in STOP_SYMBOLS:
            continue
        out.append(tok)
    return out[:3]


def window_text(lines, lo: int, hi: int) -> str:
    """行号窗口：±2 行，夹到文件首尾（1-indexed）。"""
    lo = max(1, lo - 2)
    hi = min(len(lines), hi + 2)
    return "\n".join(lines[lo - 1:hi])


def iter_anchors(cap_dir: str):
    for name in sorted(os.listdir(cap_dir)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(cap_dir, name)
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                for m in ANCHOR_RE.finditer(line):
                    tok = m.group(1).strip()
                    if tok.endswith("…") or tok in SKIP_TOKENS:
                        continue
                    # [内部] 只对「它自己那条锚点」生效：标在锚点前 24 字符内才算。
                    # 原版整行跳过，一个 token 就能给整行公开断言上免疫（独立复核实测，见台账 §17-P1.20）。
                    # 只有「紧挨着这条锚点」的 [内部] 才算数：取锚点前最后一个非空 token 比对。
                    # 原版整行跳过 → 同行任意位置写一个 [内部] 就能给公开断言上免疫（复核实测）。
                    before = line[:m.start()].rstrip()
                    if tok.startswith("[内部]") or before.endswith(("[内部]", "[内部]：", "[内部]:", "[内部]|")):
                        if "packages/" in tok:   # 只统计本检查器管的那类锚点
                            SKIPPED["internal"] += 1
                        continue
                    yield name, lineno, tok, claimed_symbols(line, m.start(), m.end())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help="被扫描的仓根（默认本脚本所在仓）")
    ap.add_argument("--against", required=True, help="要核对的目标仓根目录")
    ap.add_argument("--prefix", default="packages/", help="只核对以此开头的锚点（默认 packages/）")
    args = ap.parse_args()

    cap_dir = os.path.join(args.repo, "capabilities")
    if not os.path.isdir(cap_dir):
        print(f"no capabilities dir: {cap_dir}", file=sys.stderr)
        return 2

    total = hit = 0
    content_checked = content_skipped = 0
    missing = []
    out_of_range = []
    content_warn = []
    for name, lineno, tok, syms in iter_anchors(cap_dir):
        if not tok.startswith(args.prefix):
            continue
        total += 1
        rel = LINE_SUFFIX_RE.sub("", tok)
        full = os.path.join(args.against, rel)
        if not os.path.exists(full):
            missing.append((name, lineno, tok))
            continue
        # 行号不只是装饰：:N / :N-M 必须落在目标文件行数内（原版从不校验，复核实测 :99999 照样算 hit）
        m_line = re.search(r":(\d+)(?:-(\d+))?$", tok)
        if m_line and os.path.isfile(full):
            try:
                n_lines = sum(1 for _ in open(full, encoding="utf-8", errors="ignore"))
            except OSError:
                n_lines = 0
            hi = int(m_line.group(2) or m_line.group(1))
            lo = int(m_line.group(1))
            if lo < 1 or hi > n_lines:
                out_of_range.append((name, lineno, tok, n_lines))
                continue
            # 内容锚：行号在范围内 ≠ 那几行真写着声称的东西（原版只验范围，指到无关行照样 hit）
            try:
                with open(full, encoding="utf-8", errors="ignore") as fh:
                    lines = fh.read().splitlines()
            except OSError:
                lines = []
            chunk = window_text(lines, lo, hi)
            if not chunk.strip():
                content_checked += 1
                content_warn.append((name, lineno, tok, "行号窗口内没有文本（指到空行/文件尾）"))
            elif syms:
                content_checked += 1
                if not any(s in chunk for s in syms):
                    content_warn.append((name, lineno, tok, f"窗口内未见 {'/'.join(syms)}"))
            else:
                content_skipped += 1
        hit += 1

    print(f"repo={args.repo}")
    print(f"against={args.against}")
    print(f"prefix={args.prefix}  anchors={total}  hit={hit}  missing={len(missing)}  out_of_range={len(out_of_range)}  skipped_internal={SKIPPED['internal']}"
          f"  content_checked={content_checked}  content_warn={len(content_warn)}  content_skipped={content_skipped}")
    for name, lineno, tok in missing:
        print(f"  MISSING {name}:{lineno}  {tok}")
    for name, lineno, tok, n in out_of_range:
        print(f"  OUT_OF_RANGE {name}:{lineno}  {tok}（目标文件只有 {n} 行）")
    for name, lineno, tok, why in content_warn:
        print(f"  WARN_CONTENT {name}:{lineno}  {tok}（{why}）")
    if total == 0:
        print("  WARN anchors=0：本轮没有可核对的锚点（全部被 [内部] 或模板占位滤掉）——这一项绿不代表已核对")
    return 0 if not (missing or out_of_range) else 1


if __name__ == "__main__":
    raise SystemExit(main())

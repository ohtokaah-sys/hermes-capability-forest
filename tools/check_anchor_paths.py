#!/usr/bin/env python3
"""检查 capabilities/*.md 里不带 [内部] 的路径锚点：目标仓里有没有这个文件，行号落没落在文件行数内。

用途：防止「能力条目声称已落地，但公开仓里没有那个文件」，以及「文件在、行号是编的」。
口径：
  - 只扫 capabilities/*.md
  - 只取反引号包裹的锚点，且该锚点所在行不含 [内部]（更严格：只认紧挨着这条锚点的 [内部] 标记）
  - 去掉 `:行号` / `:起-止` 尾巴后判存在性；带行号的锚点再做一次范围校验：
    `:N` 要求目标文件行数 ≥ N，`:N-M` 要求行数 ≥ M，越界记为 OUT_OF_RANGE 并计入失败
  - 行号只校验「在文件行数范围内」，不校验该行内容是否真是锚点描述的那段（做不到，也没打算做）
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


SKIPPED = {"internal": 0}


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
                    yield name, lineno, tok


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
    missing = []
    out_of_range = []
    for name, lineno, tok in iter_anchors(cap_dir):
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
        hit += 1

    print(f"repo={args.repo}")
    print(f"against={args.against}")
    print(f"prefix={args.prefix}  anchors={total}  hit={hit}  missing={len(missing)}  out_of_range={len(out_of_range)}  skipped_internal={SKIPPED['internal']}")
    for name, lineno, tok in missing:
        print(f"  MISSING {name}:{lineno}  {tok}")
    for name, lineno, tok, n in out_of_range:
        print(f"  OUT_OF_RANGE {name}:{lineno}  {tok}（目标文件只有 {n} 行）")
    return 0 if not (missing or out_of_range) else 1


if __name__ == "__main__":
    raise SystemExit(main())

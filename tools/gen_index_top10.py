#!/usr/bin/env python3
"""INDEX「Top 10 一页纸」派生视图生成器（读 capabilities.index.json，禁手写）。

口径（两段判据，可复算）：
  A. 外部可引用厚度：`evidence.public_anchors` 降序——公开仓路径数，是「外部能直接引用/核对」
     的上限代理指标；**不是真实外链计数**，所以不要把它读成热度排名。
  B. 证据落地厚度：`depth_points.landed` 降序 → `depth_points.total` 降序 →
     `evidence.internal_anchors` 降序 → id 升序（同分时按页号，保证幂等）。

排序结果是「证据厚度」，不是「能力重要性」。视图只做一件事：让第一次来的人 5 分钟内
从 46 页里挑出证据最厚、最值得先读的 10 页。

用法：
  python3 tools/gen_index_top10.py            # 写回 INDEX.md 的标记块
  python3 tools/gen_index_top10.py --check    # 只比对，不一致 exit 1（CI 用）
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_JSON = os.path.join(REPO, "capabilities.index.json")
INDEX_MD = os.path.join(REPO, "INDEX.md")
START = "<!-- TOP10:START"
END = "<!-- TOP10:END -->"
TOP_N = 10


def rank(caps):
    def key(c):
        return (
            -c["evidence"]["public_anchors"],
            -c["depth_points"]["landed"],
            -c["depth_points"]["total"],
            -c["evidence"]["internal_anchors"],
            c["id"],
        )
    return sorted(caps, key=key)[:TOP_N]


def render(data):
    caps = data["capabilities"]
    picked = rank(caps)
    pub = data["totals"]["evidence"]["public_anchors"]
    pages = data["count"]
    lines = [
        START + "（由 tools/gen_index_top10.py 从 capabilities.index.json 生成，禁手改；改页后跑 make index）-->",
        "### Top 10 一页纸（派生视图）",
        "",
        "口径：先按 `公开锚点`（`evidence.public_anchors`，外部可引用/核对的上限**代理指标**，"
        "不是真实外链计数）降序；再按 `已落地深度点` → `总深度点` → `内部锚点` 降序，同分按页号。",
        "排序是**证据厚度**，不是能力重要性——别把它当热度榜读。",
        "",
        "| # | ID | 能力 | 层 | 深度点（已落地/总） | 公开锚点 | 内部锚点 |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, c in enumerate(picked, 1):
        dp = c["depth_points"]
        ev = c["evidence"]
        lines.append("| {} | {} | {} | {} | {}/{} | {} | {} |".format(
            i, c["id"], c["title"], c["layer"], dp["landed"], dp["total"],
            ev["public_anchors"], ev["internal_anchors"],
        ))
    lines += [
        "",
        "一句话读法：{} 页里公开锚点一共 {} 个，且全在 `{}` —— 其余页的「可核性」只能靠本仓 "
        "`tests/` 断言与仓外可跑引用补（见 `make ci` 与各页 `## 证据锚点`）。".format(
            pages, pub, picked[0]["id"],
        ),
        END,
    ]
    return "\n".join(lines)


def replace_block(md_text, block):
    if START not in md_text or END not in md_text:
        raise SystemExit("FAIL top10: INDEX.md 里找不到 TOP10 标记块（缺 {} 或 {}）".format(START, END))
    head, rest = md_text.split(START, 1)
    tail = rest.split(END, 1)[1]
    return head + block + tail


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只比对不写")
    args = ap.parse_args(argv)

    with open(INDEX_JSON, encoding="utf-8") as fh:
        data = json.load(fh)
    block = render(data)
    with open(INDEX_MD, encoding="utf-8") as fh:
        md = fh.read()

    old = START + md.split(START, 1)[1].split(END, 1)[0] + END if START in md and END in md else None
    if old == block:
        print("OK top10: INDEX.md 派生视图与 index.json 一致（top {}）".format(TOP_N))
        return 0
    if args.check:
        print("FAIL top10: INDEX.md 的 Top 10 与 capabilities.index.json 漂移——跑 make index 并提交")
        return 1
    with open(INDEX_MD, "w", encoding="utf-8") as fh:
        fh.write(replace_block(md, block))
    print("OK top10: 已写回 INDEX.md（top {}，{} 页按证据厚度排序）".format(TOP_N, len(data["capabilities"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""复核时限闸：capabilities.layers.json 的 owner / review_due。

来源：崔远涛 2026-12-15 评审 §5.6 —— L3「暂判未证」条目原来只有层级+判据，
没有复核时限和责任人，等于判不了就一直挂着。本闸把「什么时候复核、谁负责」
变成可机械判定的红绿。

比较日**写死** TODAY = 2026-12-15，不读系统时钟：闸的红绿必须可复现，
换台机器、换一天跑出不同结论就没法当验收证据用。

红（exit 1，fail-closed）：
  1) layers 文件坏 / 没有 layers 对象 → 红（空集合不许落成「零差异 = PASS」）
  2) 缺 owner 或 owner 为空 → 点名 id
  3) 缺 review_due / 不是严格 YYYY-MM-DD / 不是有效日期 → 点名 id
  4) review_due < TODAY → 「过期 N 条」+ id 列表
  5) review_due 超窗（L3 超过 TODAY+90 天、L0–L2 超过 TODAY+180 天）→ 点名 id
     （时限是评审口径，不许把日期推到天边把闸架空）
绿（exit 0）：每条都有人认领、日期合法、未过期、在时限窗内。

用法：
    python3 tools/check_review_due.py                 # 核本仓
    python3 tools/check_review_due.py --repo /tmp/x   # 核另一份仓（测试夹具）
退出码：0=绿；1=红；2=layers 文件不可读/坏 JSON（与 1 区分只为排查方便，都是输）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAYERS_NAME = "capabilities.layers.json"
DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# 写死比较日（不读系统时钟，见模块 docstring）
TODAY = "2026-12-15"
# 轮换/复核机制（2026-12-25 裁决）：TODAY 写死只为判据可复现，不等于永远有效。
# REVIEW_ROTATE_ON 到期后必须人工复核（更新 TODAY / review_due 口径）；
# 到期由 tools/check_review_due_rotation.py 用真时钟判红，不许静默过期。
REVIEW_ROTATE_ON = "2027-06-15"
# 复核时限（天）：L3 暂判 90 天，L0–L2 180 天
HORIZON_DAYS = {"L0": 180, "L1": 180, "L2": 180, "L3": 90}


def _days_between(start: str, end: str) -> int:
    """两个 YYYY-MM-DD 之间相差的天数（end - start）。"""
    from datetime import date

    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def check_one(cap_id: str, item: object, today: str) -> tuple[bool, str | None, bool, str | None]:
    """核一条条目，返回（缺责任人, 日期问题, 是否过期, 超窗说明）——拆开是为了每个分量都能单独点名。"""
    if not isinstance(item, dict):
        return False, f"{cap_id}: 条目不是对象", False, None
    owner_bad = not str(item.get("owner") or "").strip()
    due = item.get("review_due")
    if not isinstance(due, str) or not DUE_RE.match(due):
        return owner_bad, f"{cap_id}: review_due 缺失或格式非法 {due!r}", False, None
    try:
        offset = _days_between(today, due)
    except ValueError:
        return owner_bad, f"{cap_id}: review_due 不是有效日期 {due!r}", False, None
    if offset < 0:
        return owner_bad, None, True, None
    layer = item.get("layer")
    horizon = HORIZON_DAYS.get(layer) if isinstance(layer, str) else None
    if horizon is not None and offset > horizon:
        msg = f"{cap_id}: review_due {due} 超窗（{layer} 上限 {horizon} 天，实际 {offset} 天）"
        return owner_bad, None, False, msg
    return owner_bad, None, False, None


def check(layers: dict | None, today: str = TODAY) -> tuple[int, list[str]]:
    """核一组层级条目，返回 (问题条数, 每条问题的说明)。空集合也算红。"""
    if not isinstance(layers, dict) or not layers:
        return 1, [f"{LAYERS_NAME} 缺少非空 `layers` 对象（空集合不许当成零差异通过）"]

    bad_owner: list[str] = []
    bad_due: list[str] = []
    expired: list[str] = []
    problems: list[str] = []
    for cap_id in sorted(layers, key=lambda k: (len(k), k)):
        owner_bad, due_problem, is_expired, over_msg = check_one(cap_id, layers[cap_id], today)
        if owner_bad:
            bad_owner.append(cap_id)
        if due_problem:
            bad_due.append(cap_id)
            problems.append(due_problem)
        if is_expired:
            expired.append(cap_id)
        if over_msg:
            problems.append(over_msg)

    if bad_owner:
        problems.insert(0, f"缺复核责任人 {len(bad_owner)} 条：{', '.join(bad_owner)}")
    if bad_due:
        problems.append(f"review_due 非法/缺失 {len(bad_due)} 条：{', '.join(sorted(set(bad_due)))}")
    if expired:
        problems.append(f"过期 {len(expired)} 条：{', '.join(expired)}")
    return len(problems), problems


def load_layers(root: str) -> dict | None:
    """读 capabilities.layers.json；坏文件抛 OSError/ValueError 交给 main 判 2。"""
    path = os.path.join(root, LAYERS_NAME)
    with open(path, encoding="utf-8") as fh:
        body = json.load(fh)
    if not isinstance(body, dict):
        raise ValueError(f"{LAYERS_NAME} 顶层不是对象")
    return body.get("layers")


def main() -> int:
    ap = argparse.ArgumentParser(description="复核时限闸（比较日写死 2026-12-15）")
    ap.add_argument("--repo", default=os.path.dirname(HERE), help="仓根（默认本脚本上一级）")
    args = ap.parse_args()
    root = os.path.abspath(args.repo)

    try:
        layers = load_layers(root)
    except json.JSONDecodeError as exc:
        print(f"FAIL review_due: {LAYERS_NAME} 不是合法 JSON：{exc}")
        return 2
    except (OSError, ValueError) as exc:
        print(f"FAIL review_due: 读不了 {LAYERS_NAME}：{exc}")
        return 2

    red, problems = check(layers)
    if red:
        print(f"FAIL review_due: {len(problems)} 项问题（比较日 {TODAY}）")
        for line in problems:
            print(f"  - {line}")
        return 1
    print(f"OK review_due: {len(layers or {})} 条全部有人认领、日期合法、未过期且在时限内（比较日 {TODAY}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""复核轮换闸（AUD-20261225-04）：TODAY 写死保可复现，但冻结日不许静默过期。

机制：
  - TODAY（tools/check_review_due.py）= 写死的比较日，保判据可复现（裁决：可保留写死）
  - REVIEW_ROTATE_ON = 复核到期日；真时钟过了它 → 本闸红（exit 1），必须人工复核轮换
  - --today YYYY-MM-DD：注入日期（夹具/模拟）
  - --selftest：三种模拟日期自检（未到期/已到期/常量不自洽）
退出码：0=未到期；1=到期或常量不自洽；2=读不到常量
"""
import argparse
import importlib.util
import os
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "check_review_due.py")


def load_consts(path=SRC):
    spec = importlib.util.spec_from_file_location("crd_for_rotation", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TODAY, mod.REVIEW_ROTATE_ON


def check(today_s: str, today: date, rotate_on: str):
    try:
        date.fromisoformat(today_s)
        b = date.fromisoformat(rotate_on)
    except ValueError as exc:
        return 1, "FAIL rotation: 常量日期非法 %s" % exc
    if rotate_on <= today_s:
        return 1, "FAIL rotation: REVIEW_ROTATE_ON(%s) 必须晚于 TODAY(%s)" % (rotate_on, today_s)
    if today > b:
        return 1, ("FAIL rotation: 复核到期（ROTATE_ON=%s, today=%s）"
                   "——请复核并轮换 TODAY/review_due 口径" % (rotate_on, today.isoformat()))
    return 0, "OK rotation: 未到期（today=%s ≤ rotate_on=%s; TODAY=%s）" % (
        today.isoformat(), rotate_on, today_s)


def selftest(today_s: str, rotate_on: str) -> int:
    b = date.fromisoformat(rotate_on)
    cases = [
        ("before", b - timedelta(days=1), 0),
        ("on_date", b, 0),
        ("after", b + timedelta(days=1), 1),
    ]
    bad = 0
    for name, d, want in cases:
        rc, msg = check(today_s, d, rotate_on)
        ok = rc == want
        print(("PASS" if ok else "FAIL") + " rotation-selftest case=%s rc=%d want=%d" % (name, rc, want))
        bad += 0 if ok else 1
    rc_bad, _ = check(today_s, b - timedelta(days=1), today_s)
    ok = rc_bad == 1
    print(("PASS" if ok else "FAIL") + " rotation-selftest case=inconsistent_const rc=%d want=1" % rc_bad)
    bad += 0 if ok else 1
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="复核轮换闸（TODAY 写死 + REVIEW_ROTATE_ON 到期红）")
    ap.add_argument("--today", default=None, help="注入日期 YYYY-MM-DD（默认系统时钟）")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    try:
        today_s, rotate_on = load_consts()
    except (ImportError, AttributeError, ValueError) as exc:
        print("FAIL rotation: 读不到常量：%s" % exc)
        return 2
    if args.selftest:
        return selftest(today_s, rotate_on)
    today = date.fromisoformat(args.today) if args.today else date.today()
    rc, msg = check(today_s, today, rotate_on)
    print(msg)
    return rc


if __name__ == "__main__":
    sys.exit(main())

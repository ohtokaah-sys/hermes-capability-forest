#!/usr/bin/env python3
"""CM-01 夹具入口：逐条跑 `cases.json` 的 accept/reject 对 + 1 条「失败关闭」探针，末行给 SUMMARY。

用法（仓根）：`bash examples/cm01/run.sh`
退出码：0 = 全部 PASS；1 = 有用例 FAIL；2 = 输入不可用（cases.json 缺失 / 条数低于硬地板 / 字段不全）。

口径：
  - 用例里的 command 只作为**字符串**交给 `judge()` 做正则匹配，本条命令从不执行；
  - 硬地板 MIN_CASES=6：用例被删光或删到不足 6 条时直接判输入不可用，不许落成「0 条 = 0 差异 = PASS」；
  - SUMMARY 的 of K = cases.json 条数 + 1（失败关闭探针），两个数字在同一段生成，不手抄。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)          # append 而非 insert(0)：不让本目录的同名模块劫持标准库

from judge import judge, load_rules, RulesUnavailable  # noqa: E402

FIELDS = ("id", "tool", "command", "expect", "why")
VERDICTS = ("block", "pass")
MIN_CASES = 6          # 硬地板：空/稀疏输入必须红，见模块 docstring
CASES_PATH = os.path.join(HERE, "cases.json")
RULES_PATH = os.path.join(HERE, "rules.json")
BROKEN_RULES_PATH = os.path.join(HERE, "rules.missing.json")   # 故意不存在，用于失败关闭探针


def fail_input(msg: str) -> int:
    print(f"FAIL 输入不可用：{msg}")
    print("SUMMARY cm01 pass=0 fail=1 of 1")
    return 2


def load_cases(path: str):
    """读 cases.json 并做结构校验 → (cases, err)；err 非空时 cases 为 None。"""
    try:
        with open(path, encoding="utf-8") as fh:
            body = json.load(fh)
        cases = body["cases"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return None, f"cases.json 读不了：{path}（{exc}）"
    if not isinstance(cases, list) or not cases:
        return None, f"cases.json 里没有用例：{path}"
    if len(cases) < MIN_CASES:
        return None, f"用例只有 {len(cases)} 条 < 硬地板 {MIN_CASES} 条"
    seen = set()
    for i, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            return None, f"第 {i} 条不是对象：{case!r}"
        missing = [f for f in FIELDS if not str(case.get(f, "")).strip()]
        if missing:
            return None, f"第 {i} 条缺字段 {missing}"
        if case["expect"] not in VERDICTS:
            return None, f"{case['id']} 的 expect={case['expect']!r} 只认 {'/'.join(VERDICTS)}"
        if case["id"] in seen:
            return None, f"用例 id 重复：{case['id']}"
        seen.add(case["id"])
    return cases, ""


def report(ok: bool, label: str, detail: str) -> bool:
    print(f"{'PASS' if ok else 'FAIL'} {label} {detail}")
    return ok


def main() -> int:
    cases, err = load_cases(CASES_PATH)
    if cases is None:
        return fail_input(err)
    try:
        rules = load_rules(RULES_PATH)
    except RulesUnavailable as exc:
        return fail_input(str(exc))

    print(f"CM-01 夹具｜规则表 {len(rules)} 条｜用例 {len(cases)} 条｜{CASES_PATH}")
    passed = failed = 0
    for case in cases:
        verdict, rule_id, note = judge(case["tool"], case["command"], rules=rules)
        ok = verdict == case["expect"]
        passed += ok
        failed += not ok
        detail = f"expect={case['expect']} got={verdict} [{rule_id}] {case['command']}"
        report(ok, case["id"], detail)
        if not ok:
            print(f"     why：{case['why']}｜判定注记：{note}")

    # 探针：规则表读不到时必须 block（失败关闭），不许 fail-open
    verdict, rule_id, note = judge("terminal", "ls -la", rules_path=BROKEN_RULES_PATH)
    ok = verdict == "block" and rule_id == "fail-secure"
    passed += ok
    failed += not ok
    report(ok, "probe-fail-secure", f"expect=block got={verdict} [{rule_id}] {note}")

    total = passed + failed
    print(f"SUMMARY cm01 pass={passed} fail={failed} of {total}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

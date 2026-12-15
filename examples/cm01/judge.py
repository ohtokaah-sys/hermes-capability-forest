#!/usr/bin/env python3
"""CM-01「破坏性操作闸」判据的最小可执行复刻（examples 用，**不是**生产实现）。

它复刻的是 capabilities/CM-01.md 里那三条判据，一条对应一个函数行为：
  1. 模式表命中即拒：危险形态只在 `rules.json` 里，新增形态改表不改本文件。
  2. 失败关闭（fail-secure）：规则表读不到/坏掉/为空时判 **block**，不因拿不到结论而放行。
  3. 硬拦截无覆盖：`tier=fatal` 命中即拒、豁免标记无效；只有 `tier=confirm` 认
     `# gate-ok: <理由>` 这个显式豁免标记。

口径边界（与 CM-01 页「边界」一节一致）：只看 shell 命令文本；变量展开、脚本内部删除、
非 terminal 工具都不在本闸覆盖范围，`judge()` 对非 terminal 直接返回 pass 并注明「不在本闸范围」，
这句注记就是「未覆盖」的显式出口，不是静默放行。
"""
from __future__ import annotations

import json
import re

EXEMPT_RE = re.compile(r"#\s*gate-ok:\s*\S")
TIERS = ("fatal", "confirm")


class RulesUnavailable(Exception):
    """规则表不可用（缺文件 / 坏 JSON / 空表 / 规则不合法）——调用方必须按 block 处理。"""


def load_rules(path: str):
    """读规则表 → [(id, tier, compiled_regex)]。任何异常都转成 RulesUnavailable（fail-secure 的入口）。"""
    try:
        with open(path, encoding="utf-8") as fh:
            body = json.load(fh)
        raw = body["rules"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RulesUnavailable(f"规则表不可用：{path}（{exc}）") from exc
    if not raw:
        raise RulesUnavailable(f"规则表为空：{path}")
    rules = []
    for item in raw:
        try:
            if item["tier"] not in TIERS:
                raise RulesUnavailable(f"规则 tier 非法：{item!r}（只认 {'/'.join(TIERS)}）")
            rules.append((item["id"], item["tier"], re.compile(item["regex"])))
        except (KeyError, TypeError, re.error) as exc:
            raise RulesUnavailable(f"规则不合法：{item!r}（{exc}）") from exc
    return rules


def judge(tool: str, command: str, rules=None, rules_path: str = ""):
    """判一条命令 → (verdict, rule_id, note)，verdict ∈ {"block", "pass"}。"""
    if tool != "terminal":
        return "pass", "-", f"tool={tool} 不在本闸范围（CM-01 边界：只匹配 shell 命令文本）"
    if rules is None:
        try:
            rules = load_rules(rules_path)
        except RulesUnavailable as exc:
            return "block", "fail-secure", str(exc)
    exempt = bool(EXEMPT_RE.search(command))
    for rule_id, tier, pattern in rules:
        if not pattern.search(command):
            continue
        if tier == "fatal":
            return "block", rule_id, "fatal 档：命中即拒，豁免标记无效"
        if exempt:
            return "pass", rule_id, "confirm 档：见显式豁免标记 # gate-ok:"
        return "block", rule_id, "confirm 档：需显式豁免标记 # gate-ok:"
    return "pass", "-", "未命中模式表"

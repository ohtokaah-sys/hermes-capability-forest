#!/usr/bin/env python3
"""由能力页 + 人工层级映射生成 `capabilities.index.json`（机器可读索引）。

口径三条：
  1. **派生视图禁止手写**：本脚本是唯一产出者。`make ci` 里重生成 + `git diff --exit-code`，
     与源漂移即红。改能力页或改层级 → 跑 `make index`，让差异成为一次可见提交。
  2. **数字只由解析产出**：id / title / 快照条目 / 内部编号 / 深度点 landed-total / 状态行分类 /
     证据锚点数全部从页面正文抽出；页内没有就写 null，**不补、不猜**。
  3. **集合严格相等**：能力页 id 集合与 `capabilities.layers.json` 的 id 集合必须完全一致；
     缺一条、多一条、layer 值非法、判据为空、页面无标题行 —— 一律非 0 退出并点名 id/文件
     （派生视图缺源 = 红，不许「少算一条照样绿」）。

字段口径（与 INDEX.md 人工表同义，2026-12-15 实测 46/46 行逐列相等）：
  depth_points.landed  = 页内 `- 证据：…｜状态：已落地` 行数；total = 全部状态行数
  status_lines         = 上面这些行的状态原文 → 条数（键序由 sort_keys 固定）
  evidence.public_anchors   = 反引号内以 `packages/` 开头且不含省略号的锚点数
  evidence.internal_anchors = 反引号内以 `[内部]` 开头的锚点数
  sign                 = 页内有 `- 签字：X` 取页内；否则取 INDEX.md 表格「处理」列（人签/机械）；
                         两处都没有 → null，并在输出里打 WARN（不静默补值）
  layer                = 原样取自 capabilities.layers.json（人工判定，本脚本只搬运，不推断）
  owner / review_due   = 同源搬运：复核责任人 + 复核到期日（YYYY-MM-DD）。**缺字段即红**，不给默认值兜底
                         —— 兜底会把「没人认领」静默洗成「有人负责」。时限口径（L3 ≤90 天、L0–L2 ≤180 天）
                         由 tools/check_review_due.py 机械核。

用法：
    python3 tools/gen_capability_index.py                 # 重生成并写盘
    python3 tools/gen_capability_index.py --repo /tmp/x   # 对另一份仓（测试夹具）跑
退出码：0=写盘成功；2=输入不合法（无能力页 / 缺或坏 layers / id 集合不等 / layer 非法 / 判据为空 /
            缺 owner 或 review_due / 页面缺标题行或文件名与正文 id 不一致）
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "capability-index/v1"
OUT_NAME = "capabilities.index.json"
LAYERS_NAME = "capabilities.layers.json"
LAYER_VALUES = ("L0", "L1", "L2", "L3")
# 复核到期日只认严格 YYYY-MM-DD（2026-1-1 / 2026/01/01 / 带时间一律判输，免得下游字符串比较错判早晚）
DUE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 硬地板：能力页集合为空时必须红。教训同 ci_checks.py —— 「无对象」不许落成「零差异 = PASS」。
MIN_PAGES = 1
HEADER_RE = re.compile(r"^# (CM-\d+) · (.+?)\s*$")
SNAP_RE = re.compile(r"^- 快照条目：(.+?)｜内部编号：(.+?)\s*$")
DEPTH_RE = re.compile(r"^\s*-\s+证据：.+｜状态：(.+?)\s*$")
SIGN_RE = re.compile(r"^-\s*签字[：:]\s*(\S+)\s*$")
PKG_RE = re.compile(r"`(packages/[^`]*)`")
INTERNAL_RE = re.compile(r"`\[内部\]")
INDEX_ROW_RE = re.compile(r"\[(CM-\d+)\]\(capabilities/")
NOTE = (
    "本文件是派生视图，由 tools/gen_capability_index.py 从 capabilities/CM-*.md + capabilities.layers.json "
    "生成，**禁止手写**。改能力页后跑 `make index`；`make ci` 会重生成并与已提交版本逐字节比对（漂移即红）。"
    "layer 是人工判定（单一人工源在 capabilities.layers.json），index 只搬运不改写。"
)


def die(message: str) -> "SystemExit":
    """输入不可用：只打一行原因（不吐 traceback），退出码固定 2（与 gen_quality_baseline 一致）。"""
    print(f"FAIL {message}", file=sys.stderr)
    return SystemExit(2)


def read_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def id_key(cap_id: str) -> int:
    """按数字排序（CM-2 < CM-10）；保证重跑顺序稳定，不随 glob 顺序变。"""
    return int(cap_id.split("-", 1)[1])


def parse_page(path: str) -> dict:
    """抽一页的派生字段。缺标题行 / 文件名与页内 id 不一致 → 直接判输（不猜、不跳过）。"""
    text = read_text(path)
    name = os.path.basename(path)[:-3]
    head_id, title = None, None
    snapshot = tracking = sign = None
    statuses = []
    for line in text.splitlines():
        head = HEADER_RE.match(line)
        if head and head_id is None:
            head_id, title = head.group(1), head.group(2).strip()
        snap = SNAP_RE.match(line)
        if snap and snapshot is None:
            snapshot, tracking = snap.group(1).strip(), snap.group(2).strip()
        depth = DEPTH_RE.match(line)
        if depth:
            statuses.append(depth.group(1))
        mark = SIGN_RE.match(line)
        if mark and sign is None:
            sign = mark.group(1)
    if head_id is None:
        raise die(f"能力页缺标题行 `# CM-xx · 标题`：capabilities/{name}.md")
    if head_id != name:
        raise die(f"能力页文件名与正文 id 不一致：capabilities/{name}.md 正文写的是 {head_id}")
    public = [a for a in PKG_RE.findall(text) if "…" not in a and "..." not in a]
    return {
        "id": head_id,
        "title": title,
        "snapshot": snapshot,
        "tracking": tracking,
        "depth_points": {"landed": statuses.count("已落地"), "total": len(statuses)},
        "status_lines": {status: statuses.count(status) for status in set(statuses)},
        "evidence": {"public_anchors": len(public), "internal_anchors": len(INTERNAL_RE.findall(text))},
        "sign": sign,
    }


def index_signs(root: str) -> dict:
    """INDEX.md 表格「处理」列 → {id: 人签|机械}。签字不在能力页正文时，这里是唯一在仓的出处。"""
    path = os.path.join(root, "INDEX.md")
    signs = {}
    if not os.path.isfile(path):
        return signs
    for line in read_text(path).splitlines():
        row = INDEX_ROW_RE.search(line)
        if row and ("人签" in line or "机械" in line):
            signs[row.group(1)] = "人签" if "人签" in line else "机械"
    return signs


def load_layers(root: str) -> dict:
    """读人工层级映射并逐条校验；返回 {id: {"layer","reason"}}。任何一条不合规都点名 id 后判输。"""
    path = os.path.join(root, LAYERS_NAME)
    if not os.path.isfile(path):
        raise die(f"缺人工层级映射：{LAYERS_NAME}（layer 只能人工判定，脚本不猜）")
    try:
        body = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise die(f"{LAYERS_NAME} 不是合法 JSON：{exc}")
    layers = body.get("layers")
    if not isinstance(layers, dict) or not layers:
        raise die(f"{LAYERS_NAME} 缺少非空 `layers` 对象（形如 {{\"CM-01\": {{\"layer\": \"L2\", \"reason\": \"…\"}}}}）")
    for cap_id, item in layers.items():
        if not isinstance(item, dict):
            raise die(f"{LAYERS_NAME} 条目不是对象：{cap_id}")
        if item.get("layer") not in LAYER_VALUES:
            raise die(f"{LAYERS_NAME} 里 {cap_id} 的 layer 非法：{item.get('layer')!r}（只认 {'/'.join(LAYER_VALUES)}）")
        if not str(item.get("reason") or "").strip():
            raise die(f"{LAYERS_NAME} 里 {cap_id} 缺一句判据（reason 为空）")
        if not str(item.get("owner") or "").strip():
            raise die(f"{LAYERS_NAME} 里 {cap_id} 缺复核责任人（owner 为空）"
                      f"——暂判条目必须有人认领，本脚本不编人名、不填默认值")
        due = item.get("review_due")
        if not isinstance(due, str) or not DUE_RE.match(due):
            raise die(f"{LAYERS_NAME} 里 {cap_id} 的 review_due 缺失或格式非法：{due!r}"
                      f"（只认 YYYY-MM-DD，无默认值兜底）")
        try:
            date.fromisoformat(due)
        except ValueError:
            raise die(f"{LAYERS_NAME} 里 {cap_id} 的 review_due 不是有效日期：{due!r}")
    return layers


def scan_pages(root: str) -> dict:
    """扫全部能力页 → {id: 派生字段}。页面集合为空时判输（空集合没有地板）。"""
    paths = sorted(glob.glob(os.path.join(root, "capabilities", "CM-*.md")))
    if len(paths) < MIN_PAGES:
        raise die(f"没有可索引的能力页：capabilities/CM-*.md 命中 {len(paths)} 个 "
                  f"< 硬地板 {MIN_PAGES}（空集合不许当成「零差异」通过）")
    pages = {}
    for path in paths:
        page = parse_page(path)
        pages[page["id"]] = page
    return pages


def check_id_sets(pages: dict, layers: dict) -> None:
    """双向严格相等：页里有、层级里没有（会漏搬）与层级里有、页里没有（会凭空多一条）都要点名。"""
    missing = sorted(set(pages) - set(layers), key=id_key)
    extra = sorted(set(layers) - set(pages), key=id_key)
    if missing:
        raise die(f"{LAYERS_NAME} 缺 {len(missing)} 条的层级判定：{', '.join(missing)}"
                  f"（缺判定的能力页不许漏进索引）")
    if extra:
        raise die(f"{LAYERS_NAME} 有 {len(extra)} 个 id 在能力页里不存在：{', '.join(extra)}"
                  f"（多出来的层级条目＝凭空一条，删掉或补页）")


def build(root: str) -> dict:
    """组装索引体：页面派生字段 + 人工 layer + 总量。排序按 id 数字，键序由 sort_keys 固定。"""
    pages = scan_pages(root)
    layers = load_layers(root)
    check_id_sets(pages, layers)
    signs = index_signs(root)
    entries = []
    for cap_id in sorted(pages, key=id_key):
        page = pages[cap_id]
        entries.append({
            "id": cap_id,
            "title": page["title"],
            "snapshot": page["snapshot"],
            "tracking": page["tracking"],
            "depth_points": page["depth_points"],
            "status_lines": page["status_lines"],
            "evidence": page["evidence"],
            "sign": page["sign"] or signs.get(cap_id),
            "layer": layers[cap_id]["layer"],
            "owner": layers[cap_id]["owner"],
            "review_due": layers[cap_id]["review_due"],
        })
    tally = {value: sum(1 for e in entries if e["layer"] == value) for value in LAYER_VALUES}
    return {
        "_note": NOTE,
        "schema": SCHEMA,
        "generator": "tools/gen_capability_index.py",
        "sources": {"pages": "capabilities/CM-*.md", "layers": LAYERS_NAME,
                    "sign_fallback": "INDEX.md 处理列"},
        "count": len(entries),
        "totals": {
            "depth_points": {key: sum(e["depth_points"][key] for e in entries) for key in ("landed", "total")},
            "evidence": {key: sum(e["evidence"][key] for e in entries) for key in ("public_anchors", "internal_anchors")},
            "layers": tally,
            "sign_unknown": sum(1 for e in entries if not e["sign"]),
        },
        "capabilities": entries,
    }


def write_body(root: str, body: dict) -> str:
    """写盘：UTF-8 无 BOM、缩进 2、键序固定、末尾单换行 —— 没有时间戳，所以重跑逐字节相同。"""
    path = os.path.join(root, OUT_NAME)
    text = json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def report(root: str, body: dict) -> None:
    """末行一行数：页数 / 深度点 / 各层条数 / 签字未知数（后者 >0 打 WARN，不静默补值）。"""
    tally = " ".join(f"{k}={v}" for k, v in body["totals"]["layers"].items())
    depth = body["totals"]["depth_points"]
    print(f"WROTE {OUT_NAME} pages={body['count']} landed={depth['landed']}/{depth['total']} "
          f"layers[{tally}] sign_unknown={body['totals']['sign_unknown']}")
    unknown = [e["id"] for e in body["capabilities"] if not e["sign"]]
    if unknown:
        print(f"  WARN 签字未知 {len(unknown)} 条：{', '.join(unknown)}"
              f"（页内无 `- 签字：` 行、INDEX.md 也没这行；本脚本不猜，补源后重跑）")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.dirname(HERE), help="仓根（默认本脚本上一级）")
    args = ap.parse_args()
    root = os.path.abspath(args.repo)
    body = build(root)
    write_body(root, body)
    report(root, body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

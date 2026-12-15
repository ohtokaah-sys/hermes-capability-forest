#!/usr/bin/env python3
"""生成 tools/quality_baseline.json（结构债基线）。

口径一条：**数字只由命令产出，人不许手敲**。本脚本不测量、不判断，只做三件事：
调用共享质量工具 scan → 把绝对路径改写成仓内相对路径 → 写盘（`--check` 时只比对不写盘）。

为什么键是相对路径：quality_selfcheck 的扫描键是 `Path(...).resolve()` 出来的绝对路径，
原样落盘会把本机家目录前缀带进公开仓（privacy_gate 机器扫描直接判红）。
代价讲清楚：共享工具 compare() 按绝对路径查基线，相对键在它那里匹配不上，
**B5 那一道靠的是硬阈值（文件 600 行 / 函数 80 行 / 嵌套 4 / CCN 15 / 裸 except>0）**；
逐文件漂移判定在本脚本里做，判据见下方「漂移判据」——**与基线逐键严格相等**（共享工具那套「基线以内可持平」的宽松口径在这里不适用，
由 `make ci`（= `make baseline-check`）跑 `--check` 执法，反例覆盖在 `tests/test_quality_baseline.py`。

用法：
    python3 tools/gen_quality_baseline.py            # 重新测量并写盘
    python3 tools/gen_quality_baseline.py --check    # 只比对已提交基线，漂移即 exit 1
环境变量：
    QUALITY_SELFCHECK  覆盖质量工具路径（默认 tools/quality_selfcheck.py，随仓库分发；
                       来源与改动点见 tools/NOTICE.md）
退出码：0=写盘成功/无漂移；1=漂移；2=质量工具不可用（此时不写盘，避免写出空基线冒充绿）

漂移判据（2026-12-14 收紧；2026-12-15 迭代8 F5 补键集双向）：**与基线逐键严格相等**才叫「无漂移」——
文件行数、每个函数的 length/nesting/ccn、裸 except 计数，任一上下变化都判红；
**键集双向严格相等**：顶层键、debt_totals 键、每个文件的指标键、每个函数的指标键，
基线多一个未知键（手改/旧版残留）也红、实测多一个新键（新维度没进比对）也红，
schema/roots 值不同同样红；debt_totals 逐项严格相等。
要合法改变数字 → 跑一次 `make baseline` 让它成为一次可见的提交，而不是让闸门静默跟着走。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "quality_baseline.json")
TOOL_ENV = "QUALITY_SELFCHECK"
DEFAULT_TOOL = os.path.join(HERE, "quality_selfcheck.py")
ROOTS = ("tools", "tests")          # 本仓定制代码 + 测试；两处都要跟硬阈值同一条线
FUNC_KEYS = ("length", "nesting", "ccn")
SCHEMA = "quality_selfcheck/baseline-relative-v1"
NOTE = (
    "键为仓内相对路径（不写本机绝对路径，避免隐私泄露）。质量工具 tools/quality_selfcheck.py 随仓库分发"
    "（来源见 tools/NOTICE.md）；逐文件逐键严格比对：任一指标上下变化、键集差异、总量不等都判红，"
    "由 tools/gen_quality_baseline.py --check 在 make ci 里跑。数字全部由本脚本测量产出，禁手改。"
)


def die(message: str, code: int = 2) -> "SystemExit":
    """工具/输入不可用：只打一行原因，不吐 traceback，退出码显式。"""
    print(f"FAIL {message}", file=sys.stderr)
    return SystemExit(code)


def import_tool(path: str):
    """按路径加载质量工具（同一份代码本仓内可达，干净 clone 不依赖本机目录）。"""
    spec = importlib.util.spec_from_file_location("quality_selfcheck_vendored", path)
    if spec is None or spec.loader is None:
        raise die(f"质量工具无法加载：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tool_path() -> str:
    return os.environ.get(TOOL_ENV) or DEFAULT_TOOL


def measure() -> dict:
    """扫 tools/ 与 tests/，返回相对键的基线体（含实测 totals 与 meta）。"""
    tool = tool_path()
    if not os.path.isfile(tool):
        raise die(f"质量工具不可用：{tool}（默认应为 tools/quality_selfcheck.py；可用 {TOOL_ENV} 覆盖）")
    qs = import_tool(tool)
    qs.load_thresholds(qs.DEFAULT_THRESHOLDS)
    roots = [os.path.join(ROOT, name) for name in ROOTS if os.path.isdir(os.path.join(ROOT, name))]
    if not roots:
        raise die("tools/ 与 tests/ 都不存在，无从测量")
    current = qs.scan(roots, qs.DEFAULT_EXCLUDES)
    files = {os.path.relpath(abs_path, ROOT).replace(os.sep, "/"): data
             for abs_path, data in current["files"].items()}
    totals = {
        "violations": qs.total_violations(current),
        "files": len(files),
        "wide_except_handlers": sum(d["wide_except"] for d in files.values()),
    }
    meta = {
        "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "tool": "tools/gen_quality_baseline.py",
        "quality_selfcheck": os.path.basename(tool),
        "thresholds": os.path.basename(qs.DEFAULT_THRESHOLDS),
        "thresholds_sha256": qs.THRESHOLDS_SHA256,
        "limits": dict(qs.LIMITS),
        "max_file_lines": qs.MAX_FILE_LINES,
    }
    return {"schema": SCHEMA, "_note": NOTE, "roots": list(ROOTS),
            "files": files, "debt_totals": totals, "meta": meta}


def write_body(body: dict) -> None:
    text = json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    totals = body["debt_totals"]
    print(f"WROTE {os.path.relpath(OUT, ROOT)}  files={totals['files']} "
          f"violations={totals['violations']} wide_except={totals['wide_except_handlers']} "
          f"thr={body['meta']['thresholds_sha256'][:8]}")


def drift_file(rel: str, data: dict, old: dict) -> list[str]:
    """单文件对基线：文件行数、每个函数三指标、裸 except —— 逐键严格相等，任一变化都判红。"""
    out = []
    if data["file_lines"] != old.get("file_lines"):
        out.append(f"DRIFT {rel}: file_lines {old.get('file_lines')}->{data['file_lines']}")
    old_funcs = old.get("funcs") or {}
    now_funcs = data["funcs"]
    for name in sorted(set(old_funcs) | set(now_funcs)):
        base, now = old_funcs.get(name), now_funcs.get(name)
        if base is None:
            out.append(f"DRIFT {rel}: 新增函数 [{name}] 不在基线（改完跑 make baseline 记账）")
        elif now is None:
            out.append(f"DRIFT {rel}: 基线里的函数 [{name}] 实测不存在（删/改名也要 make baseline）")
        else:
            out += [f"DRIFT {rel}: {key}[{name}] {base.get(key)}->{now.get(key)}"
                    for key in FUNC_KEYS if now.get(key) != base.get(key)]
    if data["wide_except"] != old.get("wide_except"):
        out.append(f"DRIFT {rel}: wide_except {old.get('wide_except')}->{data['wide_except']}")
    return out


def _key_diff(label: str, now: dict, old: dict) -> list[str]:
    """键集双向差：基线多一个（旧维度残留或手改）、实测多一个（新维度没进比对）都算漂移。"""
    return [f"DRIFT {label} 键 [{k}] 基线里有、实测没有" for k in sorted(set(old) - set(now))] + [
        f"DRIFT {label} 键 [{k}] 实测有、基线里没有（新维度必须记账，否则等于没比对）"
        for k in sorted(set(now) - set(old))]


def drift_keys(body: dict, base: dict) -> list[str]:
    """结构键集严格相等：顶层、debt_totals、每个文件、每个函数——多一个键红、少一个键也红。

    为什么单列这一道：只比对「已知键」时，基线里多出来的未知字段（例如手加的
    unknown_metric）永远没人读，drift 恒 0，闸门对新维度完全失明（迭代8 F5 实证）。
    """
    out = _key_diff("顶层", body, base)
    if base.get("schema") != body["schema"]:
        out.append(f"DRIFT schema {base.get('schema')}->{body['schema']}")
    if base.get("roots") != body["roots"]:
        out.append(f"DRIFT roots {base.get('roots')}->{body['roots']}")
    out += _key_diff("debt_totals", body["debt_totals"], base.get("debt_totals") or {})
    now_files, base_files = body["files"], base.get("files") or {}
    for rel in sorted(set(now_files) & set(base_files)):
        data, old = now_files[rel], base_files[rel]
        out += _key_diff(f"{rel} 指标", data, old)
        for name in sorted(set(data["funcs"]) & set(old.get("funcs") or {})):
            out += _key_diff(f"{rel} func[{name}] 指标", data["funcs"][name], old["funcs"][name])
    return out


def drift_lines(body: dict, base: dict) -> list[str]:
    """当前实测 vs 已提交基线：返回漂移明细（空 = 无漂移）。

    严格相等口径：键集（顶层/总量/每文件/每函数）、文件集合、逐文件指标、函数集合、
    总量全部不许有差异。少一行、多一行、删函数、加函数、加一个未知键——统统要跑一次
    make baseline 记账。
    """
    qs = import_tool(tool_path())
    base_files = base.get("files") or {}
    now_files = body["files"]
    out: list[str] = drift_keys(body, base)
    for rel in sorted(now_files):
        data = now_files[rel]
        old = base_files.get(rel)
        if old is None:
            out.append(f"DRIFT {rel}: 基线里没有这个键（新文件要么 make baseline 记账，要么不进扫描根）")
            out += [f"DRIFT {rel}: 新增文件已带债 {item}" for item in qs.new_debt(data)]
        else:
            out += drift_file(rel, data, old)
    for rel in sorted(set(base_files) - set(now_files)):
        out.append(f"DRIFT {rel}: 基线有、实测没有（删/改名/移出扫描根都要 make baseline 同步）")
    base_totals = base.get("debt_totals") or {}
    for key, now_value in body["debt_totals"].items():
        if base_totals.get(key) != now_value:
            out.append(f"DRIFT 总量 {key} {base_totals.get(key)}->{now_value}（须严格相等）")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只比对已提交基线，不写盘")
    args = ap.parse_args()
    body = measure()
    if not args.check:
        write_body(body)
        return 0
    if not os.path.exists(OUT):
        print(f"FAIL 基线文件不存在：{os.path.relpath(OUT, ROOT)}（先跑 make baseline）")
        return 2
    with open(OUT, encoding="utf-8") as fh:
        base = json.load(fh)
    problems = drift_lines(body, base)
    for line in problems:
        print(line)
    print(f"CHECK files={body['debt_totals']['files']} violations={body['debt_totals']['violations']} "
          f"baseline_files={len(base.get('files') or {})} drift={len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""跨仓锚点记账的退化用例：SKIP 不算 PASS、分母不放大、未跑不报 missing=0、真红灯照常红。

为什么需要：`--skip-anchors` 曾经一次 SKIP 产出两行 PASS（先 append 一行 SKIPPED，
又落进解析块 append 一行 missing=0），单独克隆时分母从 3 变 4，等于「没跑还多算一项通过」。
这些用例把那个形态钉死在 CI 里：改坏了这里必须红。
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
TMP = os.environ.get("TMPDIR") or tempfile.gettempdir()
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc")

passed, failed = [], []


def fresh_copy():
    base = pathlib.Path(tempfile.mkdtemp(prefix="forest-selftest-", dir=TMP))
    dst = base / "forest"
    shutil.copytree(ROOT, dst, ignore=IGNORE)
    return dst


def run_ci(repo, *args, cwd=None):
    p = subprocess.run([sys.executable, str(repo / "tools" / "ci_checks.py"), *args],
                       cwd=str(cwd or repo), capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def case(name, fn):
    try:
        detail = fn()
        passed.append(name)
        print(f"PASS selftest {name} | {detail}")
    except AssertionError as e:
        failed.append(name)
        print(f"FAIL selftest {name} | {e}")


def solo_skip_counts_once():
    dst = fresh_copy()
    rc, out = run_ci(dst, "--against", ".", "--skip-anchors")
    rows = [l for l in out.splitlines() if re.match(r"^\s+(PASS|FAIL|SKIP)\s+anchors\b", l)]
    assert len(rows) == 1, f"anchors 结果行 {len(rows)} 条（一次 SKIP 只能占一行）：{rows}"
    assert "SKIP" in rows[0], f"SKIP 没被显式标出：{rows[0]!r}"
    assert "missing=" not in rows[0], f"未跑的锚点不许报 missing=（会被读成「核过且为 0」）：{rows[0]!r}"
    assert "coverage anchors" not in out, "未跑的锚点不许打覆盖统计"
    m = re.search(r"pass=(\d+) fail=(\d+) skip=(\d+) of (\d+) checks", out)
    assert m, f"找不到 summary：{out[-300:]}"
    p, f, s, total = map(int, m.groups())
    assert s == 1, f"skip={s}，应恰好 1 项（anchors）"
    assert p == total - 1, f"pass={p} 但 total={total}（skip 被算成通过）"
    assert total == 3, f"分母={total}，单独克隆下分母被放大了（应恒为 3 项检查）"
    assert rc == 0, f"SKIP 降级模式应该绿，rc={rc}"
    return f"rc={rc} / {m.group(0)} / 单行 SKIP"


def anchor_missing_does_not_count_pass():
    """真跑锚点、缺一条 → 必须 FAIL（不是 SKIP、不是 pass）。"""
    dst = fresh_copy()
    # 造一个必然缺口：指向目标仓里不存在的文件
    cap = sorted((dst / "capabilities").glob("*.md"))[0]
    cap.write_text(cap.read_text(encoding="utf-8") + "\n- 反证锚点：`packages/does-not-exist-xyz/__init__.py`\n",
                   encoding="utf-8")
    rc, out = run_ci(dst, "--against", str(dst))
    assert rc == 1, f"缺锚点仍 rc={rc}"
    assert re.search(r"^\s+FAIL\s+anchors\b", out, re.M), "anchors 行没标 FAIL"
    m = re.search(r"pass=(\d+) fail=(\d+) skip=(\d+) of (\d+) checks", out)
    assert m and int(m.group(2)) >= 1, f"fail 计数没涨：{m.group(0) if m else out[-300:]}"
    return f"rc={rc} / {m.group(0)}"


def broken_link_is_red():
    dst = fresh_copy()
    cap = sorted((dst / "capabilities").glob("*.md"))[0]
    cap.write_text(cap.read_text(encoding="utf-8") + "\n[反证链接](no-such-file-xyz.md)\n", encoding="utf-8")
    rc, out = run_ci(dst, "--against", str(dst))
    assert rc == 1, f"断链接仍 rc={rc}"
    assert re.search(r"^\s+FAIL\s+links\b", out, re.M), "links 行没标 FAIL"
    return f"rc={rc}"


case("单独克隆 SKIP 只占一行且不计 pass", solo_skip_counts_once)
case("锚点缺失必须是 FAIL", anchor_missing_does_not_count_pass)
case("断链接必须红", broken_link_is_red)

print(f"SUMMARY selftest pass={len(passed)} fail={len(failed)} of {len(passed) + len(failed)} cases")
sys.exit(1 if failed else 0)

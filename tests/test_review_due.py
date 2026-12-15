"""复核时限闸契约：过期必红、缺字段必红、超窗必红、比较日写死、空集合是硬地板。

守的是崔远涛 2026-12-15 评审 §5.6 的落地口径：L3「暂判未证」条目不能只有层级+判据，
必须有复核责任人和到期日；到期日过了就红，而且红绿必须可复现（比较日写死 2026-12-15，
不读系统时钟——否则「今天绿明天红」没法当验收证据）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL_SRC = os.path.join(REPO, "tools", "check_review_due.py")
LAYERS_NAME = "capabilities.layers.json"


def run_gate(root: str):
    """跑闸；返回 (rc, stdout+stderr)。禁管道取码 —— 直接取 returncode。"""
    proc = subprocess.run([sys.executable, TOOL_SRC, "--repo", root],
                          capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def item(layer: str = "L3", owner: str = "本仓维护者", due: str = "2027-03-15", reason: str = "暂判未证。") -> dict:
    return {"layer": layer, "reason": reason, "owner": owner, "review_due": due}


class ReviewDueTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="forest-due-")
        self.root = os.path.join(self._tmp.name, "repo")
        os.makedirs(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def write_layers(self, layers) -> None:
        with open(os.path.join(self.root, LAYERS_NAME), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"schema": "capability-layers/v1", "layers": layers},
                                ensure_ascii=False, indent=2) + "\n")

    # —— 绿：本仓真实数据全部在窗内 ——
    def test_this_repo_is_green(self):
        rc, out = run_gate(REPO)
        self.assertEqual(rc, 0, out)
        self.assertIn("OK review_due", out)
        self.assertIn("2026-12-15", out, "比较日必须写死并可回显，不许跟系统时钟漂移")

    # —— 红：过期（验收第 3 条的原样场景）——
    def test_expired_due_is_red_and_names_id(self):
        self.write_layers({"CM-09": item(due="2026-01-01"), "CM-05": item(layer="L0", due="2027-06-13")})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("过期 1 条", out)
        self.assertIn("CM-09", out)

    def test_boundary_today_is_not_expired_but_yesterday_is(self):
        self.write_layers({"CM-05": item(layer="L0", due="2026-12-15")})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 0, out)  # 到期日当天仍算未过期（复核窗口含当天）
        self.write_layers({"CM-05": item(layer="L0", due="2026-12-14")})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("过期 1 条", out)

    # —— 红：缺字段（不是默认值兜底）——
    def test_missing_owner_is_red_and_names_id(self):
        bad = item()
        del bad["owner"]
        self.write_layers({"CM-09": bad})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("缺复核责任人", out)
        self.assertIn("CM-09", out)

    def test_missing_review_due_is_red_and_names_id(self):
        bad = item()
        del bad["review_due"]
        self.write_layers({"CM-09": bad})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("review_due", out)
        self.assertIn("CM-09", out)

    # —— 红：日子写得不严格 ——
    def test_malformed_due_is_red(self):
        for bad in ("2027-3-15", "2027/03/15", "2027-02-30", "2027-03-15T00:00:00"):
            with self.subTest(due=bad):
                self.write_layers({"CM-09": item(due=bad)})
                rc, out = run_gate(self.root)
                self.assertEqual(rc, 1, out)
                self.assertIn("CM-09", out)

    # —— 红：超窗（把日期推到天边等于架空时限）——
    def test_beyond_horizon_is_red(self):
        self.write_layers({"CM-09": item(layer="L3", due="2027-03-16")})  # 91 天
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("超窗", out)
        self.assertIn("CM-09", out)
        self.write_layers({"CM-05": item(layer="L0", due="2027-06-14")})  # 181 天
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("CM-05", out)

    def test_horizon_boundary_is_green(self):
        self.write_layers({"CM-09": item(layer="L3", due="2027-03-15"),
                           "CM-05": item(layer="L0", due="2027-06-13"),
                           "CM-06": item(layer="L1", due="2027-06-13"),
                           "CM-07": item(layer="L2", due="2027-06-13")})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 0, out)

    # —— 硬地板：空集合/坏文件不许落成零差异 PASS ——
    def test_empty_layers_is_floor_fail(self):
        self.write_layers({})
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 1, out)
        self.assertIn("空集合", out)

    def test_missing_layers_file_is_red(self):
        rc, out = run_gate(self.root)
        self.assertEqual(rc, 2, out)
        self.assertIn("FAIL review_due", out)


if __name__ == "__main__":
    unittest.main()

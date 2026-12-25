"""复核轮换闸（AUD-20261225-04）契约测试：到期必红、未到期必绿、常量不自洽必红。"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import unittest
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(REPO, "tools", "check_review_due_rotation.py")
SRC = os.path.join(REPO, "tools", "check_review_due.py")


def _consts():
    spec = importlib.util.spec_from_file_location("crd_test", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TODAY, mod.REVIEW_ROTATE_ON


def run(today: str | None = None):
    cmd = [sys.executable, TOOL]
    if today:
        cmd += ["--today", today]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


class RotationTest(unittest.TestCase):
    def test_constants_consistent(self):
        today_s, rotate_on = _consts()
        self.assertGreater(rotate_on, today_s, "REVIEW_ROTATE_ON 必须晚于 TODAY")
        rc, out = run(today_s)
        self.assertEqual(rc, 0, out)

    def test_before_rotate_green(self):
        _, rotate_on = _consts()
        before = (date.fromisoformat(rotate_on) - timedelta(days=1)).isoformat()
        rc, out = run(before)
        self.assertEqual(rc, 0, out)
        self.assertIn("OK rotation", out)

    def test_after_rotate_red(self):
        _, rotate_on = _consts()
        after = (date.fromisoformat(rotate_on) + timedelta(days=1)).isoformat()
        rc, out = run(after)
        self.assertEqual(rc, 1, out)
        self.assertIn("复核到期", out)

    def test_selftest_green(self):
        p = subprocess.run([sys.executable, TOOL, "--selftest"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()

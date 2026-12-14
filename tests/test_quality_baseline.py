"""质量基线的两条硬约束：**键必须是仓内相对路径**（否则隐私闸红）、**数字必须由测量产出**。

共享质量工具 quality_selfcheck 不在本仓（它属于本机共享件），所以：
  - 有它 → 真跑测量；
  - 没有 → SkipTest（明确说「没核」），绝不假绿。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(REPO, "tools", "gen_quality_baseline.py")
TOOL = os.environ.get("QUALITY_SELFCHECK") or os.path.expanduser(
    "~/DSH_kaah/xq_monitor/xd_audit/quality_selfcheck.py")


def _copy_repo(dst: str) -> None:
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))


def _run(script: str, *args: str):
    proc = subprocess.run([sys.executable, script] + list(args), capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


class QualityBaselineTest(unittest.TestCase):
    def setUp(self):
        if not os.path.isfile(TOOL):
            raise unittest.SkipTest(f"共享质量工具不在本机：{TOOL}（设 QUALITY_SELFCHECK 指定路径）")
        self._tmp = tempfile.TemporaryDirectory(prefix="forest-baseline-")
        self.root = os.path.join(self._tmp.name, "repo")
        _copy_repo(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def gen(self, *extra):
        return _run(os.path.join(self.root, "tools", "gen_quality_baseline.py"), *extra)

    def load(self):
        path = os.path.join(self.root, "tools", "quality_baseline.json")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        return text, json.loads(text)

    def test_keys_are_repo_relative_and_exist(self):
        rc, out = self.gen()
        self.assertEqual(rc, 0, out)
        text, body = self.load()
        self.assertNotIn("/home/", text)                     # 不许把家目录带进公开仓
        keys = list(body["files"])
        self.assertTrue(keys, "基线里必须真有文件条目")
        for rel in keys:
            self.assertFalse(rel.startswith("/"), f"绝对路径键：{rel}")
            self.assertTrue(os.path.isfile(os.path.join(self.root, rel)), f"键指向不存在的文件：{rel}")

    def test_measured_debt_is_zero_and_matches_disk(self):
        """当前实测结构债必须为 0（B5 靠的就是这条线），且文件数与磁盘一致。"""
        rc, out = self.gen()
        self.assertEqual(rc, 0, out)
        _, body = self.load()
        self.assertEqual(body["debt_totals"]["violations"], 0, "本仓仍有结构债，基线不许写出绿数")
        n = 0
        for sub in ("tools", "tests"):
            for dirpath, _dirs, files in os.walk(os.path.join(self.root, sub)):
                if "__pycache__" in dirpath:
                    continue
                n += sum(1 for f in files if f.endswith(".py"))
        self.assertEqual(body["debt_totals"]["files"], n)

    def test_check_passes_on_clean_tree(self):
        self.assertEqual(self.gen()[0], 0)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 0, out)
        self.assertIn("drift=0", out)

    def test_check_catches_new_debt(self):
        """基线外新增一个超限文件 → --check 必须 exit 1（否则基线等于橡皮章）。"""
        self.assertEqual(self.gen()[0], 0)
        long_func = "def fat():\n" + "".join(f"    x{i} = {i}\n" for i in range(90)) + "    return x0\n"
        with open(os.path.join(self.root, "tools", "fat_probe.py"), "w", encoding="utf-8") as fh:
            fh.write(long_func)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("DRIFT", out)


if __name__ == "__main__":
    unittest.main()

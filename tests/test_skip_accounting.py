"""记账口径的退化用例：SKIP / 缺失 / 断链 三态都不许被算成「通过」。

口径三条（改动这里之前先想清楚为什么）：
  1. 一次 SKIP 只占一行，不进 pass 计数，分母恒为 3（anchors/links/sections）；
  2. 锚点缺失进了 tools/anchor_grandfather.txt → 绿，但输出里必须带 grandfather 条数；
  3. 断链永远是红，记账表管不到链接。

每个用例的「仓」由 _synth 在临时目录现造，不读本机现有仓。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

import _synth

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CI = os.path.join(REPO, "tools", "ci_checks.py")


class SkipAccountingTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="forest-acct-")
        self.tmp = self._tmp.name
        self.repo = os.path.join(self.tmp, "repo")
        self.target = os.path.join(self.tmp, "target")
        self.gf = os.path.join(self.tmp, "grandfather.txt")

    def tearDown(self):
        self._tmp.cleanup()

    def run_ci(self, *extra):
        cmd = [sys.executable, CI, "--repo", self.repo, "--against", self.target,
               "--grandfather", self.gf] + list(extra)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")

    def write_gf(self, rows):
        with open(self.gf, "w", encoding="utf-8") as fh:
            fh.write("# 夹具记账表\n")
            for row in rows:
                fh.write(row + "\n")

    def test_skip_takes_one_row_and_never_counts_as_pass(self):
        _synth.make_repo(self.repo)
        self.write_gf([])
        rc, out = self.run_ci("--skip-anchors")
        self.assertEqual(rc, 0, out)
        rows = [l for l in out.splitlines() if l.strip().startswith("SKIP")]
        self.assertEqual(len(rows), 1, out)              # 一次 SKIP 只占一行
        self.assertIn("skip=1", out)                     # 计入 skip
        self.assertIn("pass=2", out)                     # 不计入 pass
        self.assertIn("of 3 checks", out)                # 分母恒为 3，不被 SKIP 稀释
        self.assertIn("SKIP 1 项未核", out)               # 绿也要把「没核什么」说出来

    def test_grandfather_entry_turns_missing_green_but_is_reported(self):
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/gone.py:7"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(3)})
        self.write_gf(["CM-001.md\tpackages/gone.py:7"])
        rc, out = self.run_ci()
        self.assertEqual(rc, 0, out)
        self.assertIn("grandfather=1", out)              # 记账多少条必须打在脸上
        self.assertIn("stale=0", out)

    def test_unlisted_missing_is_red(self):
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/gone.py:7"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(3)})
        self.write_gf([])                                # 没登记 → 红
        rc, out = self.run_ci()
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL anchors", out)
        self.assertIn("packages/gone.py:7", out)

    def test_stale_grandfather_entry_is_warned(self):
        """登记了一条早已不存在/已修好的锚点 → 只 WARN 提示删行，不判红。"""
        _synth.make_repo(self.repo)
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(9)})
        self.write_gf(["CM-001.md\tpackages/old.py:3"])
        rc, out = self.run_ci()
        self.assertEqual(rc, 0, out)
        self.assertIn("WARN grandfather 过期未命中", out)

    def test_broken_link_is_red_regardless_of_grandfather(self):
        _synth.make_repo(self.repo)
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(9)})
        _synth.write(os.path.join(self.repo, "INDEX.md"),
                     _synth.make_index(["CM-001"], ["| [坏链](capabilities/nope.md) | x |"]))
        self.write_gf([])
        rc, out = self.run_ci()
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL links", out)


class EngineGuardTest(unittest.TestCase):
    """引擎自己坏了（缺 capabilities 目录 → rc2）必须红，不许静默绿。"""

    def test_engine_error_is_red_with_human_message(self):
        with tempfile.TemporaryDirectory(prefix="forest-engine-") as tmp:
            repo = os.path.join(tmp, "repo")
            os.makedirs(repo)                            # 没有 capabilities/
            _synth.write(os.path.join(repo, "INDEX.md"), "# 空索引\n")
            cmd = [sys.executable, CI, "--repo", repo, "--against", repo,
                   "--grandfather", os.path.join(tmp, "none.txt")]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            out = (proc.stdout or "") + (proc.stderr or "")
            self.assertEqual(proc.returncode, 1, out)
            self.assertIn("ENGINE_ERROR", out)
            self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()

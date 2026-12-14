"""检查器单测：本仓三个判定引擎的行为契约（绿 / 红 / 缺目标 / 不许 traceback）。

每个用例的「仓」都由 _synth 在临时目录现造，不读本机现有仓。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

import _synth

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(REPO, "tools")


def run_tool(script: str, *args: str):
    """跑一个检查器，返回 (rc, stdout+stderr)。"""
    cmd = [sys.executable, os.path.join(TOOLS, script)] + list(args)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


class TempCase(unittest.TestCase):
    """统一的临时仓脚手架：每个用例一进一出。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="forest-test-")
        self.tmp = self._tmp.name
        self.repo = os.path.join(self.tmp, "repo")
        self.target = os.path.join(self.tmp, "target")

    def tearDown(self):
        self._tmp.cleanup()

    def assertHumaneFailure(self, out: str):
        """缺依赖/缺目标时只许有人话，不许把 traceback 甩给用户。"""
        self.assertNotIn("Traceback", out)
        self.assertTrue(out.strip(), "失败时必须有一句人话，不能静默")


class AnchorPathsTest(TempCase):
    """tools/check_anchor_paths.py：文件存在性 + 行号范围。"""

    def test_normal_repo_is_green(self):
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/a.py:2", "packages/a.py:1-3"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(10)})
        rc, out = run_tool("check_anchor_paths.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 0, out)
        self.assertIn("anchors=2", out)
        self.assertIn("missing=0", out)

    def test_missing_target_file_is_red(self):
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/gone.py:1"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(3)})
        rc, out = run_tool("check_anchor_paths.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 1, out)
        self.assertIn("MISSING", out)
        self.assertIn("packages/gone.py:1", out)

    def test_line_number_beyond_file_is_red(self):
        """锚点文件在、行号是编的 → 必须红（原版只验存在性，:99999 也算命中）。"""
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/a.py:99999"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(5)})
        rc, out = run_tool("check_anchor_paths.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 1, out)
        self.assertIn("OUT_OF_RANGE", out)

    def test_missing_capabilities_dir_is_not_a_pass(self):
        os.makedirs(self.repo)
        rc, out = run_tool("check_anchor_paths.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 2, out)
        self.assertIn("no capabilities dir", out)
        self.assertHumaneFailure(out)

    def test_internal_marks_are_skipped_and_counted(self):
        """[内部] 锚点不核对，但必须报出跳过了几条——绿不能掩盖「一条都没核」。"""
        _synth.make_repo(self.repo, {"CM-001": {"internal": ["packages/private/a.py:1"]}})
        rc, out = run_tool("check_anchor_paths.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 0, out)                      # 无可核对锚点 → 绿
        self.assertIn("skipped_internal=1", out)
        self.assertIn("anchors=0", out)                   # 但数字要明说，不许当成「核过了」


class RepoLinksTest(TempCase):
    """tools/check_repo_links.py：断链 / 死锚 / INDEX 与实物对不上 / 目标缺失。"""

    DEAD_ROW = "| [死锚](capabilities/CM-001.md#不存在的标题) | x |"
    EXTRA_ROW = "| CM-999 | 夹具 | 0/1 | 人签 |"

    def test_normal_repo_is_green(self):
        _synth.make_repo(self.repo)
        rc, out = run_tool("check_repo_links.py", "--repo", self.repo)
        self.assertEqual(rc, 0, out)
        self.assertIn("broken=0", out)
        self.assertIn("missing_page=[]", out)

    def test_broken_link_is_red(self):
        _synth.make_repo(self.repo)
        row = "| [坏链](capabilities/nope.md) | x |"
        _synth.write(os.path.join(self.repo, "INDEX.md"), _synth.make_index(["CM-001"], [row]))
        rc, out = run_tool("check_repo_links.py", "--repo", self.repo)
        self.assertEqual(rc, 1, out)
        self.assertIn("BROKEN", out)

    def test_dead_anchor_is_red(self):
        _synth.make_repo(self.repo)
        _synth.write(os.path.join(self.repo, "INDEX.md"), _synth.make_index(["CM-001"], [self.DEAD_ROW]))
        rc, out = run_tool("check_repo_links.py", "--repo", self.repo)
        self.assertEqual(rc, 2, out)
        self.assertIn("DEAD_ANCHOR", out)

    def test_index_count_vs_real_files_is_red(self):
        """INDEX 写了 CM-999、仓里没有这一页 → 计数与实际不符，必须红。"""
        _synth.make_repo(self.repo, {"CM-001": {"anchors": []}})
        _synth.write(os.path.join(self.repo, "INDEX.md"),
                     _synth.make_index(["CM-001"], [self.EXTRA_ROW]))
        rc, out = run_tool("check_repo_links.py", "--repo", self.repo)
        self.assertEqual(rc, 3, out)
        self.assertIn("CM-999", out)

    def test_missing_repo_is_not_a_silent_pass(self):
        """目标仓不存在 → 4，不许报成「0 条链接 = 通过」（橡皮章入口）。"""
        rc, out = run_tool("check_repo_links.py", "--repo", os.path.join(self.tmp, "nowhere"))
        self.assertEqual(rc, 4, out)
        self.assertIn("REPO_MISSING", out)
        self.assertHumaneFailure(out)


class CIChecksFloorTest(TempCase):
    """tools/ci_checks.py 的硬地板：被检查集合为空必须红，不许「无对象 → 0 处不一致 → PASS」。"""

    def test_empty_capability_set_is_red(self):
        os.makedirs(os.path.join(self.repo, "capabilities"))
        _synth.write(os.path.join(self.repo, "INDEX.md"), "# 空索引\n")
        rc, out = run_tool("ci_checks.py", "--repo", self.repo, "--against", self.repo)
        self.assertNotEqual(rc, 0, out)                   # 曾经这里是 pass=3 fail=0 RC=0
        self.assertIn("FLOOR", out)

    def test_normal_repo_still_green(self):
        _synth.make_repo(self.repo, {"CM-001": {"anchors": ["packages/a.py:2"]}})
        _synth.make_target(self.target, {"packages/a.py": _synth.lines(10)})
        rc, out = run_tool("ci_checks.py", "--repo", self.repo, "--against", self.target)
        self.assertEqual(rc, 0, out)
        self.assertIn("pass=3 fail=0", out)


if __name__ == "__main__":
    unittest.main()

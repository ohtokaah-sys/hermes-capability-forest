"""结构债基线契约：**键是仓内相对路径**（否则隐私闸红）、**数字必须由测量产出**、
**漂移判定是严格相等**（上下都红）、**工具缺失是 exit 2 而不是假绿**。

质量工具随仓库分发（tools/quality_selfcheck.py，来源与改动点见 tools/NOTICE.md），
所以干净 clone 里这些用例必须真跑，不许 Skip。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(REPO, "tools", "gen_quality_baseline.py")
VENDORED_TOOL = os.path.join(REPO, "tools", "quality_selfcheck.py")
THRESHOLDS = os.path.join(REPO, "tools", "quality_thresholds.json")
# 阈值文件与上游逐字节一致；要放松阈值 = 一次可见的提交，不是一次静默编辑
THRESHOLDS_SHA256 = "bb4aad4603c3abb70d67aef61798c68144a5d672f2dd696eae55de98ba79e335"


def _copy_repo(dst: str) -> None:
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))


def _run(script: str, *args: str, env: dict | None = None):
    proc = subprocess.run([sys.executable, script] + list(args), capture_output=True,
                          text=True, env=env)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


class QualityBaselineTest(unittest.TestCase):
    def setUp(self):
        if not os.path.isfile(VENDORED_TOOL):
            self.fail(f"随仓库分发的质量工具缺失：{VENDORED_TOOL}（干净 clone 也应该有）")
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

    def edit(self, rel: str, delta: int) -> None:
        """给被测文件加/删 delta 行（delta<0 时删末尾行）。"""
        path = os.path.join(self.root, rel)
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
        if delta > 0:
            lines += ["# pad\n"] * delta
        else:
            lines = lines[:delta]
        with open(path, "w", encoding="utf-8") as fh:
            fh.writelines(lines)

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

    def test_vendored_tool_has_no_absolute_path(self):
        with open(VENDORED_TOOL, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("/home/", text)
        self.assertNotIn("/mnt/", text)

    def test_thresholds_are_pinned(self):
        with open(THRESHOLDS, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(digest, THRESHOLDS_SHA256,
                         "阈值文件与钉住的 sha256 不一致：放松阈值必须是一次可见变更")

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

    def test_check_reds_on_one_extra_line(self):
        """+1 行（远未超阈值）——严格相等口径下也是漂移，必须红。"""
        self.assertEqual(self.gen()[0], 0)
        self.edit("tools/check_repo_links.py", +1)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("file_lines", out)

    def test_check_reds_on_one_missing_line(self):
        """-1 行同样是漂移：闸门不区分「往好里改」，一切变化都要 make baseline 记账。"""
        self.assertEqual(self.gen()[0], 0)
        self.edit("tools/check_repo_links.py", -1)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("file_lines", out)

    def test_check_reds_when_baseline_key_disappears(self):
        """基线有、实测没有（删/改名）→ 红，不许因为「少了一个文件」就静默放过。"""
        self.assertEqual(self.gen()[0], 0)
        os.remove(os.path.join(self.root, "tools", "check_anchor_paths.py"))
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("基线有、实测没有", out)

    def test_missing_tool_is_exit_2_without_traceback(self):
        """工具不可用 = exit 2、一行原因、无 traceback，且不许写出空基线冒充绿。"""
        env = dict(os.environ, QUALITY_SELFCHECK=os.path.join(self.root, "tools", "gone.py"))
        rc, out = _run(GEN, "--check", env=env)
        self.assertEqual(rc, 2, out)
        self.assertNotIn("Traceback", out)
        self.assertIn("质量工具不可用", out)

    def write_baseline(self, body: dict, text: str) -> None:
        """按原文件的缩进风格写回基线（改坏一个键，不该顺带改掉整份格式）。"""
        path = os.path.join(self.root, "tools", "quality_baseline.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

    def test_unknown_baseline_key_is_red_then_green_after_restore(self):
        """基线里多一个未知键 → 必须红（原版只读已知键，drift 恒 0，对新维度完全失明）。

        恢复原基线 → 必须重新绿：红不是靠「基线坏了」这种一次性的副作用换来的。
        """
        self.assertEqual(self.gen()[0], 0)
        text, body = self.load()
        body["unknown_metric"] = {"max_nesting_depth": 4}
        self.write_baseline(body, text)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("DRIFT 顶层 键 [unknown_metric]", out)
        with open(os.path.join(self.root, "tools", "quality_baseline.json"), "w", encoding="utf-8") as fh:
            fh.write(text)                                   # 原样（含原始缩进）写回
        rc, out = self.gen("--check")
        self.assertEqual(rc, 0, out)

    def test_unknown_per_file_metric_key_is_red(self):
        """每文件的指标键集同样双向严格相等：多一个 unknown 键就红，不许静默忽略。"""
        self.assertEqual(self.gen()[0], 0)
        text, body = self.load()
        rel = sorted(body["files"])[0]
        body["files"][rel]["unknown_func_metric"] = 0
        self.write_baseline(body, text)
        rc, out = self.gen("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("DRIFT", out)
        self.assertIn("unknown_func_metric", out)


if __name__ == "__main__":
    unittest.main()

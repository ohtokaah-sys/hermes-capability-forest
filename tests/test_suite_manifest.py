"""测试清单闸：tests/ 下的测试文件集合必须与这里钉住的清单**完全相同**。

为什么需要它：`python3 -m unittest discover` 只跑「存在的」文件——有人把用例删掉/改名，
discover 一样报 OK，绿得毫无信息量。所以「少了哪个文件」必须由清单来说话。
新增测试文件 → 同时把它加进 MANIFEST（这是本文件唯一需要手工维护的地方）。
"""
from __future__ import annotations

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

MANIFEST = {
    "test_checkers.py",          # 三个判定引擎的绿/红/缺目标三态 + ci_checks 硬地板
    "test_quality_baseline.py",  # 结构债基线：相对键 / 严格相等漂移 / 工具缺失 exit 2
    "test_skip_accounting.py",   # 记账口径：一次 SKIP 只占一行、不计 pass、分母恒 3
    "test_suite_manifest.py",    # 本文件
}


class SuiteManifestTest(unittest.TestCase):
    def discovered(self) -> set[str]:
        return {name for name in os.listdir(HERE) if name.startswith("test_") and name.endswith(".py")}

    def test_manifest_matches_disk(self):
        discovered = self.discovered()
        missing = sorted(MANIFEST - discovered)
        extra = sorted(discovered - MANIFEST)
        self.assertEqual(
            [], missing,
            f"清单里的测试文件在盘上不见了：{missing}——删/改名会让 discover 静默变绿，必须同步 MANIFEST")
        self.assertEqual(
            [], extra,
            f"盘上有清单外的测试文件：{extra}——新增用例要登记进 MANIFEST，否则没人保证它一直跑")


if __name__ == "__main__":
    unittest.main()

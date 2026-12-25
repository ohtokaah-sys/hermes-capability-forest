"""测试清单闸：tests/ 下的测试文件集合必须与这里钉住的清单**完全相同**，且每个文件必须
贡献不少于清单下限的用例数。

为什么需要它：`python3 -m unittest discover` 只跑「存在的」文件——有人把用例删掉/改名、
或者把整个文件清空，discover 一样报 OK（实测清空 test_checkers.py 后仍 `Ran 17 tests ... OK`），
绿得毫无信息量。所以「少了哪个文件」「文件里还剩几个用例」都必须由清单来说话。

新增测试文件 / 删减用例 → 同时改 MANIFEST（这是本文件唯一需要手工维护的地方）。
下限按当前实数钉死：用例要变少，必须先在这里显式改数字，「顺手删两条例外」就删不动了。
"""
from __future__ import annotations

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

MANIFEST = {
    "test_checkers.py": 14,          # 三个判定引擎的绿/红/缺目标三态 + 两条硬地板（含空链接集）
    "test_quality_baseline.py": 12,  # 结构债基线：相对键 / 严格相等漂移（含未知键双向）/ 工具缺失 exit 2
    "test_skip_accounting.py": 6,    # 记账口径：一次 SKIP 只占一行、不计 pass、分母恒 3
    "test_capability_index.py": 17,  # 索引派生物：字段口径 / 幂等 / 集合双向严格相等 / 硬地板 / 已提交索引新鲜 / 缺 owner·review_due 即红
    "test_suite_manifest.py": 2,     # 本文件：文件集合 + 每文件最小用例数
    "test_page_summaries.py": 12,    # 页首摘要块闸：绿 / 缺块 / 空行 / 少行 / 超长 / 幻觉锚点 / 页数现读
    "test_review_due.py": 10,        # 复核时限闸：过期 / 缺字段 / 坏日期 / 超窗 / 边界 / 空集合硬地板 / 比较日写死
    "test_review_due_rotation.py": 4,  # 复核轮换闸：到期红/未到期绿/常量一致/selftest
    "test_evidence_ratio.py": 11,    # 证据可核验比例闸：比例行漂移 / 锚点翻转数字跟着动 / 空集硬地板 / 无证据页判不了 / 正表指错行·文本不符·核不到·超行号 / 缺口塞真锚点
}


class SuiteManifestTest(unittest.TestCase):
    def discovered(self) -> set[str]:
        return {name for name in os.listdir(HERE) if name.startswith("test_") and name.endswith(".py")}

    def count_cases(self, name: str) -> int:
        """按 discover 的真实装载口径数用例：数的是「装载出来的」，不是源码里的 `def test_`。"""
        suite = unittest.TestLoader().discover(HERE, pattern=name, top_level_dir=HERE)
        return suite.countTestCases()

    def test_manifest_matches_disk(self):
        discovered = self.discovered()
        missing = sorted(set(MANIFEST) - discovered)
        extra = sorted(discovered - set(MANIFEST))
        self.assertEqual(
            [], missing,
            "清单里的测试文件在盘上不见了：{}——删/改名会让 discover 静默变绿，必须同步 MANIFEST".format(missing))
        self.assertEqual(
            [], extra,
            "盘上有清单外的测试文件：{}——新增用例要登记进 MANIFEST，否则没人保证它一直跑".format(extra))

    def test_each_file_contributes_min_cases(self):
        """文件还在但被清空/瘦身 → 也红（只锁文件名的话，空文件照样 OK）。"""
        thin = []
        for name, floor in sorted(MANIFEST.items()):
            got = self.count_cases(name)
            if got < floor:
                thin.append("{}: {} 例 < 清单下限 {}".format(name, got, floor))
        self.assertEqual(
            [], thin,
            "这些文件的用例数低于清单下限（清空/删用例会让 discover 静默变绿）：{}".format(thin))


if __name__ == "__main__":
    unittest.main()

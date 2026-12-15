"""页首摘要块闸（tools/check_page_summaries.py）的行为契约：绿 / 六类红 / 不许 traceback。

夹具全部由本文件在临时目录现造——不读本仓 `capabilities/`，否则本仓今天的样子会被编进测试
（今天绿、删一页就假红，本仓坏了测试跟着坏）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(REPO, "tools", "check_page_summaries.py")

# 一条在页正文里真实存在的锚点（夹具页的证据锚点节会原样带上）
LIVE_ANCHOR = "packages/fixture_gate.py:12"


def run_tool(repo: str):
    proc = subprocess.run(
        [sys.executable, TOOL, "--repo", repo],
        capture_output=True, text=True,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def page(name: str, second: str = None, extra_body: str = "") -> str:
    """造一页：只有本闸关心的两件东西——正文锚点 + 摘要块。"""
    if second is None:
        second = "`{}`（夹具锚点）".format(LIVE_ANCHOR.split(":")[0])
    block = (
        "**10 分钟**：① 夹具能力，用于验证摘要块闸\n"
        "          ② {}\n"
        "          ③ 换栈要改夹具函数\n"
    ).format(second) if second != "" else (
        "**10 分钟**：① 夹具能力，用于验证摘要块闸\n"
        "          ③ 换栈要改夹具函数\n"
    )
    return (
        "# {name}\n\n"  # noqa: E501
        "- 快照条目：00.00\n\n"
        "{block}\n"
        "## 证据锚点\n\n"
        "  - 证据：`{anchor}`｜状态：已落地\n"
        "{extra}"
    ).format(name=name, block=block, anchor=LIVE_ANCHOR, extra=extra_body)


def make_repo(root: str, pages: dict) -> str:
    for cap, text in pages.items():
        path = os.path.join(root, "capabilities", f"{cap}.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return root


def _move_block(text: str, to_end: bool) -> str:
    """把摘要块整块搬走：to_end=True → 页尾；False → 塞进第一个 `##` 小节里。"""
    lines = text.split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith("**10 分钟**"))
    block = lines[start:start + 3]
    rest = lines[:start] + lines[start + 3:]
    if to_end:
        while rest and not rest[-1].strip():
            rest.pop()
        return "\n".join(rest + ["", *block, ""])
    sec = next(i for i, ln in enumerate(rest) if ln.startswith("## "))
    return "\n".join(rest[:sec + 1] + [""] + block + rest[sec + 1:])


class PageSummaryGateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def check(self, pages: dict):
        make_repo(self.root, pages)
        return run_tool(self.root)

    # ---------- 绿 ----------
    def test_green_when_every_page_has_block(self):
        rc, out = self.check({"CM-01": page("CM-01"), "CM-02": page("CM-02")})
        self.assertEqual(0, rc, out)
        self.assertIn("pages=2 blocks=2", out)

    def test_green_ignores_page_count_number(self):
        """页数现读：5 页照样绿，不写死 2/46 之类的数字。"""
        pages = {f"CM-{i:02d}": page(f"CM-{i:02d}") for i in range(1, 6)}
        rc, out = self.check(pages)
        self.assertEqual(0, rc, out)
        self.assertIn("pages=5 blocks=5", out)

    def test_method_only_line_allowed_without_backticks(self):
        """② 行不写反引号（本页仅方法论）→ 不判锚点，仍绿。"""
        text = page("CM-01", second="本页仅为方法论，无实现证据")
        rc, out = self.check({"CM-01": text})
        self.assertEqual(0, rc, out)

    def test_anchor_found_even_if_deep_in_body(self):
        text = page("CM-01") + "\n补充说明：`packages/fixture_gate.py:12` 已在锚点节出现\n"
        rc, out = self.check({"CM-01": text})
        self.assertEqual(0, rc, out)

    def test_exactly_40_chars_passes(self):
        body = "字" * 40
        text = page("CM-01", second=body)
        rc, out = self.check({"CM-01": text})
        self.assertEqual(0, rc, out)

    # ---------- 红：规则 0 页首（迭代9 E7：闸不认「整页任意位置有个块」）----------
    def test_block_moved_to_page_end_red_and_names_page(self):
        """变异：整块搬到页尾 → 必须红并点名（旧闸在页尾也能过）。"""
        text = _move_block(page("CM-01"), to_end=True)
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("block_not_at_head CM-01.md", out)
        self.assertIn("页首区", out)

    def test_block_inside_first_section_red_and_names_page(self):
        """变异：块塞进 `## 证据锚点` 小节里 → 同样不算页首。"""
        text = _move_block(page("CM-01"), to_end=False)
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("block_not_at_head CM-01.md", out)

    # ---------- 红：规则 1 缺块 ----------
    def test_missing_block_red_and_names_page(self):
        broken = page("CM-02").replace("**10 分钟**：① 夹具能力，用于验证摘要块闸\n", "") \
            .replace("          ② `packages/fixture_gate.py`（夹具锚点）\n", "") \
            .replace("          ③ 换栈要改夹具函数\n", "")
        rc, out = self.check({"CM-01": page("CM-01"), "CM-02": broken})
        self.assertEqual(1, rc, out)
        self.assertIn("missing_block CM-02.md", out)
        self.assertIn("页面数 2 ≠ 摘要块数 1", out)

    # ---------- 红：规则 2 行数/空行 ----------
    def test_two_line_block_red(self):
        text = page("CM-01").replace("          ③ 换栈要改夹具函数\n", "")
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("bad_block_shape CM-01.md", out)

    def test_blank_line_inside_block_red(self):
        text = page("CM-01").replace(
            "          ② `packages/fixture_gate.py`（夹具锚点）\n",
            "\n          ② `packages/fixture_gate.py`（夹具锚点）\n",
        )
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("bad_block_shape CM-01.md", out)

    # ---------- 红：规则 3 超长 ----------
    def test_41_chars_red(self):
        text = page("CM-01", second="字" * 41)
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("line_too_long CM-01.md", out)

    # ---------- 红：规则 4 幻觉锚点 ----------
    def test_ghost_anchor_red_and_names_fragment(self):
        text = page("CM-01", second="`packages/ghost.py`")
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("anchor_not_in_page CM-01.md", out)
        self.assertIn("packages/ghost.py", out)

    def test_anchor_only_inside_block_does_not_count(self):
        """块内自己写一遍不算「正文出现过」——否则幻觉锚点自己给自己作证。"""
        text = page("CM-01", second="`packages/selfonly.py`")
        rc, out = self.check({"CM-01": text})
        self.assertEqual(1, rc, out)
        self.assertIn("packages/selfonly.py", out)

    # ---------- 红：用法错误 ----------
    def test_no_pages_is_usage_error_not_traceback(self):
        rc, out = run_tool(self.root)
        self.assertEqual(2, rc, out)
        self.assertIn("FAIL page-summaries", out)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()

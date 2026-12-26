"""索引生成器契约：**派生字段必须来自页面解析**、**重跑逐字节相同**、**缺源/多余的 id 一律非 0 并点名**。

这组用例守的是「机器可读索引」本身的可信度：
  - 生成物和源漂移 → `make ci` 的 index-check 红；这里再红一层，保证判定引擎没坏；
  - 层级映射是人工源，缺一条或多一条都必须点名叫停，不许「少算一条照样绿」；
  - 空能力页集合是硬地板，不许落成「零条 = 零差异 = PASS」（同 ci_checks.py 的教训）。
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
GEN_SRC = os.path.join(REPO, "tools", "gen_capability_index.py")
INDEX_NAME = "capabilities.index.json"
LAYERS_NAME = "capabilities.layers.json"
HEAD = "| 页 | 能力 | 深度点 | 锚点 | 公开实现 | 可跑用例 | 仅内部证据 | 处理 |\n|---|---|---|---|---|---|---|---|\n"


def run_gen(root: str):
    """跑夹具里的生成器；返回 (rc, stdout+stderr)。禁管道取码 —— 直接取 returncode。"""
    proc = subprocess.run([sys.executable, os.path.join(root, "tools", "gen_capability_index.py"), "--repo", root],
                          capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def make_page(root: str, cid: str, title: str, statuses, extra: str = "", snap: str = "14.01",
              tracking: str = "T69") -> None:
    """写一个最小能力页：状态行全部挂在 `- 证据：` 行上（与真页同构）。"""
    lines = [f"# {cid} · {title}", "", f"- 快照条目：{snap}｜内部编号：{tracking}", "", "## 我们的做法", ""]
    for i, status in enumerate(statuses):
        lines.append(f"- 判据{i}：某判据一句话。")
        lines.append(f"  - 证据：`packages/pkg/m{i}.py:1-2`｜状态：{status}")
    lines.extend(["", "## 证据锚点", ""])
    if extra:
        lines.extend(extra.splitlines())
    with open(os.path.join(root, "capabilities", f"{cid}.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def write_json(path: str, body) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


class CapabilityIndexTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="forest-index-")
        self.root = os.path.join(self._tmp.name, "repo")
        os.makedirs(os.path.join(self.root, "tools"))
        os.makedirs(os.path.join(self.root, "capabilities"))
        shutil.copy(GEN_SRC, os.path.join(self.root, "tools", "gen_capability_index.py"))
        self.layers = {"CM-01": {"layer": "L2", "reason": "生效挂在工具调用前的事件点上。",
                                 "owner": "本仓维护者", "review_due": "2027-06-13"}}

    def tearDown(self):
        self._tmp.cleanup()

    # —— 夹具 ——
    def add_layer(self, cid: str, layer: str = "L0", reason: str = "照文档做即可。",
                  owner: str = "本仓维护者", review_due: str = "2027-06-13") -> None:
        self.layers[cid] = {"layer": layer, "reason": reason, "owner": owner, "review_due": review_due}

    def write_layers(self) -> None:
        write_json(os.path.join(self.root, LAYERS_NAME), {"schema": "capability-layers/v1", "layers": self.layers})

    def write_index_md(self, rows) -> None:
        with open(os.path.join(self.root, "INDEX.md"), "w", encoding="utf-8") as fh:
            fh.write(HEAD + "".join(rows))

    def index_path(self) -> str:
        return os.path.join(self.root, INDEX_NAME)

    def load_index(self) -> dict:
        with open(self.index_path(), encoding="utf-8") as fh:
            return json.load(fh)

    def entry(self, cid: str) -> dict:
        return {e["id"]: e for e in self.load_index()["capabilities"]}[cid]

    # —— 派生字段：全部来自页面 + layers，页里没有就 null ——
    def test_derives_fields_from_pages_and_layers(self):
        make_page(self.root, "CM-01", "破坏性操作闸", ["已落地", "已落地", "未实现（仅构思）"],
                  extra="`[内部] state/gate.jsonl`\n`[内部] skills/x/SKILL.md`")
        make_page(self.root, "CM-02", "质量闸", ["已落地"])
        self.add_layer("CM-02", "L1", "一段独立代码即可。")
        self.write_layers()
        self.write_index_md([
            "| [CM-01](capabilities/CM-01.md) | 破坏性操作闸 | 2/3 | ✓ | 3 | 0 | 2 | 人签 |\n",
            "| [CM-02](capabilities/CM-02.md) | 质量闸 | 1/1 | ✓ | 1 | 0 | 0 | 机械 |\n"])
        rc, out = run_gen(self.root)
        self.assertEqual(rc, 0, out)
        entry = self.entry("CM-01")
        self.assertEqual(entry["title"], "破坏性操作闸")
        self.assertEqual(entry["snapshot"], "14.01")
        self.assertEqual(entry["tracking"], "T69")
        self.assertEqual(entry["depth_points"], {"landed": 2, "total": 3})
        self.assertEqual(entry["status_lines"], {"已落地": 2, "未实现（仅构思）": 1})
        self.assertEqual(entry["evidence"], {"public_anchors": 3, "internal_anchors": 2})
        self.assertEqual(entry["layer"], "L2")
        self.assertEqual(entry["owner"], "本仓维护者", "责任人必须原样搬进索引")
        self.assertEqual(entry["review_due"], "2027-06-13", "复核到期日必须原样搬进索引")
        self.assertEqual(entry["sign"], "人签")
        self.assertEqual(self.entry("CM-02")["sign"], "机械")
        body = self.load_index()
        self.assertEqual(body["count"], 2)
        self.assertEqual(body["totals"]["depth_points"], {"landed": 3, "total": 4})
        self.assertEqual(body["totals"]["layers"], {"L0": 0, "L1": 1, "L2": 1, "L3": 0})
        self.assertIn("pages=2 landed=3/4", out)

    def test_sign_null_when_no_source_and_warn_not_silent(self):
        make_page(self.root, "CM-01", "无签字页", ["已落地"])
        self.write_layers()
        self.write_index_md([])
        rc, out = run_gen(self.root)
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.entry("CM-01")["sign"])
        self.assertIn("WARN 签字未知 1 条：CM-01", out)
        self.assertEqual(self.load_index()["totals"]["sign_unknown"], 1)

    # —— 幂等：格式固定、无时间戳、重跑逐字节相同 ——
    def test_rerun_is_byte_identical_and_format_is_fixed(self):
        make_page(self.root, "CM-01", "闸", ["已落地"])
        self.write_layers()
        self.assertEqual(run_gen(self.root)[0], 0)
        with open(self.index_path(), "rb") as fh:
            once = fh.read()
        self.assertEqual(run_gen(self.root)[0], 0)
        with open(self.index_path(), "rb") as fh:
            self.assertEqual(fh.read(), once, "重跑必须逐字节相同（不许带时间戳/随机序）")
        text = once.decode("utf-8")
        self.assertFalse(text.startswith("\ufeff"), "不许带 BOM")
        self.assertTrue(text.endswith("\n"), "末尾必须有单换行")
        self.assertIn('\n  "capabilities": [', text)
        self.assertIn('\n    {\n      "depth_points": {', text, "缩进 2 / 键序固定（sort_keys）")

    def test_sorted_by_numeric_id_not_lexicographic(self):
        for cid in ("CM-10", "CM-02", "CM-01"):
            make_page(self.root, cid, f"能力{cid}", ["已落地"])
            if cid != "CM-01":
                self.add_layer(cid)
        self.write_layers()
        self.assertEqual(run_gen(self.root)[0], 0)
        self.assertEqual([e["id"] for e in self.load_index()["capabilities"]], ["CM-01", "CM-02", "CM-10"])

    def test_title_change_shows_up_in_index(self):
        make_page(self.root, "CM-01", "破坏性操作闸", ["已落地"])
        self.write_layers()
        self.assertEqual(run_gen(self.root)[0], 0)
        make_page(self.root, "CM-01", "破坏性操作闸门", ["已落地"])
        self.assertEqual(run_gen(self.root)[0], 0)
        self.assertEqual(self.entry("CM-01")["title"], "破坏性操作闸门")

    # —— 集合严格相等：缺一条 / 多一条 / 值非法 / 判据为空 ——
    def test_missing_layer_entry_fails_and_names_id(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        make_page(self.root, "CM-02", "乙", ["已落地"])
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-02", out)
        self.assertIn("缺 1 条的层级判定", out)
        self.assertFalse(os.path.exists(self.index_path()), "不合法输入不许留下半成品索引")

    def test_extra_layer_entry_fails_and_names_id(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.add_layer("CM-99", "L1", "凭空一条。")
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-99", out)
        self.assertIn("不存在", out)

    def test_illegal_layer_value_fails(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.layers["CM-01"]["layer"] = "L9"
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-01", out)
        self.assertIn("layer 非法", out)

    def test_empty_reason_fails(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.layers["CM-01"]["reason"] = "   "
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("缺一句判据", out)

    # —— 复核责任人 / 复核时限：缺字段即红，不许默认值兜底（同行评审 2026-12-15 §5.6）——
    def test_missing_owner_fails_and_names_id(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        del self.layers["CM-01"]["owner"]
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-01", out)
        self.assertIn("缺复核责任人", out)
        self.assertFalse(os.path.exists(self.index_path()), "缺字段不许留下半成品索引")

    def test_empty_owner_fails(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.layers["CM-01"]["owner"] = "   "
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-01", out)
        self.assertIn("缺复核责任人", out)

    def test_missing_review_due_fails_and_names_id(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        del self.layers["CM-01"]["review_due"]
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CM-01", out)
        self.assertIn("review_due", out)
        self.assertFalse(os.path.exists(self.index_path()), "缺字段不许留下半成品索引")

    def test_malformed_review_due_fails(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        for bad in ("2027-6-13", "2027/06/13", "2027-02-30", " 2027-06-13"):
            with self.subTest(due=bad):
                self.layers["CM-01"]["review_due"] = bad
                self.write_layers()
                rc, out = run_gen(self.root)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("CM-01", out)
                self.assertIn("review_due", out)

    # —— 硬地板与坏页：不许静默跳过 ——
    def test_no_capability_pages_is_floor_fail(self):
        self.write_layers()
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("没有可索引的能力页", out)
        self.assertIn("硬地板", out)

    def test_page_without_header_is_named(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.write_layers()
        with open(os.path.join(self.root, "capabilities", "CM-02.md"), "w", encoding="utf-8") as fh:
            fh.write("没有标题行的一页\n")
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("capabilities/CM-02.md", out)
        self.assertIn("缺标题行", out)

    def test_filename_id_mismatch_fails(self):
        make_page(self.root, "CM-01", "甲", ["已落地"])
        self.write_layers()
        with open(os.path.join(self.root, "capabilities", "CM-02.md"), "w", encoding="utf-8") as fh:
            fh.write("# CM-03 · 冒名页\n")
        rc, out = run_gen(self.root)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("文件名与正文 id 不一致", out)

    # —— 已提交的索引必须与源同步（ci 的 index-check 在本进程内再红一层）——
    def test_committed_index_in_this_repo_is_fresh(self):
        committed = os.path.join(REPO, INDEX_NAME)
        self.assertTrue(os.path.isfile(committed), f"{INDEX_NAME} 必须随仓提交（派生视图也要在版本里）")
        copy = os.path.join(self._tmp.name, "real")
        shutil.copytree(REPO, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        rc, out = run_gen(copy)
        self.assertEqual(rc, 0, out)
        with open(committed, "rb") as fh:
            expected = fh.read()
        with open(os.path.join(copy, INDEX_NAME), "rb") as fh:
            self.assertEqual(fh.read(), expected,
                             f"已提交的 {INDEX_NAME} 与源漂移——跑 make index 后提交（派生物禁手写）")


if __name__ == "__main__":
    unittest.main()

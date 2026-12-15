"""证据可核验比例闸契约：数字必须现读、清单必须与页内实物一一对上、README 不许手抄。

守的是 2026-12-15 游宝才 / 刘勇 / 崔远涛 三方同一条评审：「证据 94%+ 是 [内部]，
外部读者核不了」。这条闸要能挡住九类退化：
  ① 比例行手抄/页面增删后没更新文案（数字漂移）
  ② 清单里少了锚点（有人把未标 [内部] 的锚点悄悄藏起来）
  ③ 正表行指不到页内实物 / 锚点文本不符 / 指向带 [内部] 的行
  ④ 正表目标文件核不到、或行号超出文件尾（写了个不存在的路径充数）
  ⑤ 缺口表里塞进其实能核的锚点（拿「核不了」充数）
  ⑥ 空能力集 / 某页一条证据都没有（静默算 0 或算进某一边）
  ⑦ 正表 + 缺口行数 ≠ anchors_public（复制行虚增 / 漏删行）
  ⑧ 正表内同一 (能力 id, 页内行号) 重复
  ⑨ 缺口表内同一 (能力 id, 页内行号) 重复
每次变异只动一处，断言必须落在「哪条判据红」上，不是笼统「rc 非 0」。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL_SRC = os.path.join(REPO, "tools", "evidence_ratio.py")


def run_gate(root: str, *args: str):
    """跑闸；直接取 returncode（禁管道取码）。"""
    env = {k: v for k, v in os.environ.items() if k != "QING_PLUGINS"}
    proc = subprocess.run([sys.executable, TOOL_SRC, "--repo", root, *args],
                          capture_output=True, text=True, env=env)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def headline(total: int, pub: int, internal: int, anchors_public: int) -> str:
    """README / INDEX 顶部那一行的口径（与 tools/evidence_ratio.py 同格式）。"""
    return (f"{total} 条能力中：公开可核验 {pub} 条 / 仅内部证据 {internal} 条"
            f"（锚点级：不带 [内部] 的「- 证据：」行 {anchors_public} 条）")


TABLE_HEAD = ("| 能力 id | 锚点（路径:行号） | 复跑方式 | 最近核验日期 |\n"
              "|---|---|---|---|\n")
GAP_HEAD = ("| 能力 id | 锚点（路径:行号） | 为什么公开核不了 | 处置 |\n"
            "|---|---|---|---|\n")


def build(tmp: str, *, cm01_public_anchor: str = "`packages/x.py:1`",
          table_row: str | None = None, gap_row: str = "",
          line_public: int = 3, headline_text: str | None = None,
          sibling: bool = True, cm01_public: bool = True) -> str:
    """搭一个最小仓（root = tmp/repo，同级 tmp/qing-plugins 充当公开目标仓）。"""
    root = os.path.join(tmp, "repo")
    os.makedirs(os.path.join(root, "capabilities"))
    os.makedirs(os.path.join(root, "tools"))
    if sibling:
        os.makedirs(os.path.join(tmp, "qing-plugins", "packages"))
        with open(os.path.join(tmp, "qing-plugins", "packages", "x.py"), "w", encoding="utf-8") as fh:
            fh.write("a = 1\nb = 2\nc = 3\n")

    public_line = ("- 证据：" + cm01_public_anchor + "｜状态：已落地"
                   if cm01_public else "- 证据：`[内部] state/x.jsonl`｜状态：已落地")
    with open(os.path.join(root, "capabilities", "CM-01.md"), "w", encoding="utf-8") as fh:
        fh.write("# CM-01 · 测试页 A\n\n"
                 + "\n".join([public_line] * (line_public - 3))
                 + ("\n" if line_public > 3 else "")
                 + public_line + "\n"
                 + "- 证据：`[内部] state/x.jsonl`｜状态：已落地\n")
    with open(os.path.join(root, "capabilities", "CM-02.md"), "w", encoding="utf-8") as fh:
        fh.write("# CM-02 · 测试页 B\n\n- 证据：`[内部] state/y.jsonl`｜状态：已落地\n")

    if table_row is None:
        table_row = f"| CM-01 | {cm01_public_anchor}（页内 CM-01.md:{line_public}） | `ls` | 2026-12-15 |\n"
    doc = ("# 公开可核验锚点清单\n\n"
           "<!-- public-anchors:start -->\n" + TABLE_HEAD + table_row + "<!-- public-anchors:end -->\n\n"
           "<!-- gaps:start -->\n" + GAP_HEAD + gap_row + "<!-- gaps:end -->\n")
    with open(os.path.join(root, "EVIDENCE_PUBLIC.md"), "w", encoding="utf-8") as fh:
        fh.write(doc)

    if headline_text is None:
        headline_text = headline(2, 1, 1, 1)
    for name in ("README.md", "INDEX.md"):
        with open(os.path.join(root, name), "w", encoding="utf-8") as fh:
            fh.write(f"# 标题\n\n> **证据可核验比例**：{headline_text}\n")
    return root


class EvidenceRatioTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    # ① 基线：绿
    def test_green_baseline(self):
        root = build(self.tmp)
        rc, out = run_gate(root)
        self.assertEqual(0, rc, out)
        self.assertIn("OK evidence_ratio", out)
        self.assertIn("pages_public=1  pages_internal=1", out)

    # ② 比例行手抄：README 与现读不一致 → 红
    def test_headline_drift_red(self):
        root = build(self.tmp, headline_text=headline(2, 2, 0, 1))
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("README.md 的比例行与现读不一致", out)

    # ③ 公开锚点翻成 [内部]：页面级与锚点级都要各减 1，清单同步后仍绿
    def test_public_anchor_flip_moves_numbers(self):
        root = build(self.tmp, cm01_public=False, table_row="",
                     headline_text=headline(2, 0, 2, 0))
        rc, out = run_gate(root, "--json")
        self.assertEqual(0, rc, out)
        res = json.loads(out[:out.rindex("}") + 1])
        self.assertEqual(0, len(res["pages_public"]))
        self.assertEqual(2, len(res["pages_internal"]))
        self.assertEqual(0, res["anchors_public"])

    # ④ 空能力集：不许算成 0/0，直接红
    def test_empty_capability_set_red(self):
        root = build(self.tmp)
        for name in os.listdir(os.path.join(root, "capabilities")):
            os.remove(os.path.join(root, "capabilities", name))
        rc, out = run_gate(root)
        self.assertEqual(2, rc, out)
        self.assertIn("一条都没扫到", out)

    # ⑤ 某页没有任何「- 证据：」行：判不了，不许静默算进某一边
    def test_page_without_evidence_red(self):
        root = build(self.tmp)
        with open(os.path.join(root, "capabilities", "CM-03.md"), "w", encoding="utf-8") as fh:
            fh.write("# CM-03 · 空页\n\n没有证据行。\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("判不了", out)
        self.assertIn("CM-03", out)

    # ⑥ 正表行指不到页内证据行 → 红
    def test_row_points_to_missing_line_red(self):
        root = build(self.tmp, table_row="| CM-01 | `packages/x.py:1`（页内 CM-01.md:99） | `ls` | 2026-12-15 |\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("指不到页内证据行", out)

    # ⑦ 正表锚点文本与页内不符（有人改了表没改页，或反之）→ 红
    def test_row_anchor_mismatch_red(self):
        root = build(self.tmp, table_row="| CM-01 | `packages/y.py:1`（页内 CM-01.md:3） | `ls` | 2026-12-15 |\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("锚点文本与页内不符", out)

    # ⑧ 未标 [内部] 的锚点没交代去向（正表/缺口都没有）→ 红
    def test_unaccounted_public_anchor_red(self):
        root = build(self.tmp, table_row="")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("没交代去向", out)

    # ⑨ 缺口表塞进其实能核的锚点 → 红
    def test_gap_row_that_resolves_red(self):
        root = build(self.tmp,
                     table_row="",
                     gap_row="| CM-01 | `packages/x.py:1`（页内 CM-01.md:3） | 假的 | 假的 |\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("应挪进正表", out)

    # ⑩ 正表目标文件核不到（写了个不存在的路径）→ 红
    def test_public_row_target_missing_red(self):
        root = build(self.tmp, cm01_public_anchor="`packages/nope.py:1`")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("核不到实物", out)

    # ⑪ 行号超出目标文件尾 → 红
    def test_public_row_span_beyond_file_red(self):
        root = build(self.tmp, cm01_public_anchor="`packages/x.py:999`")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("行号超出目标文件行数", out)


    # ⑫ 正表复制一行（重复行）：行数虚增，必须点名「重复」+ 等式不等 → 红
    def test_duplicate_table_row_red(self):
        row = "| CM-01 | `packages/x.py:1`（页内 CM-01.md:3） | `ls` | 2026-12-15 |\n"
        root = build(self.tmp, table_row=row + row)
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("正表行重复", out)
        self.assertIn("≠ anchors_public", out)

    # ⑬ 缺口表复制一行 → 红；缺口行整行漏删 → 行数等式不等 + 没交代去向
    def test_duplicate_and_missing_gap_row_red(self):
        gap = "| CM-01 | `private/nope.py:1`（页内 CM-01.md:3） | 私有 | 补 [内部] |\n"
        root = build(self.tmp, cm01_public_anchor="`private/nope.py:1`",
                     table_row="", gap_row=gap)
        rc, out = run_gate(root)
        self.assertEqual(0, rc, out)  # 基线：缺口行正当 → 绿

        with open(os.path.join(root, "EVIDENCE_PUBLIC.md"), "w", encoding="utf-8") as fh:
            fh.write("# 公开可核验锚点清单\n\n<!-- public-anchors:start -->\n" + TABLE_HEAD
                     + "<!-- public-anchors:end -->\n\n<!-- gaps:start -->\n" + GAP_HEAD
                     + gap + gap + "<!-- gaps:end -->\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("缺口表行重复", out)
        self.assertIn("≠ anchors_public", out)

        with open(os.path.join(root, "EVIDENCE_PUBLIC.md"), "w", encoding="utf-8") as fh:
            fh.write("# 公开可核验锚点清单\n\n<!-- public-anchors:start -->\n" + TABLE_HEAD
                     + "<!-- public-anchors:end -->\n\n<!-- gaps:start -->\n" + GAP_HEAD
                     + "<!-- gaps:end -->\n")
        rc, out = run_gate(root)
        self.assertEqual(1, rc, out)
        self.assertIn("正表 0 行 + 缺口 0 行 = 0 ≠ anchors_public=1", out)
        self.assertIn("没交代去向", out)


if __name__ == "__main__":
    unittest.main()

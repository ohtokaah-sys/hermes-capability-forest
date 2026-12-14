"""合成夹具：测试里用到的「仓」全部在临时目录现造，不读本机现有仓的任何内容。

这样做的原因：拿本仓当夹具，会把「本仓今天恰好长什么样」编进测试——今天绿、明天删一页就假红；
反过来本仓坏了，测试还会跟着一起坏，分不清是测试坏了还是代码坏了。
"""
from __future__ import annotations

import os

# 与 tools/required_sections.txt 同一份口径（章节结构承诺）。夹具页必须全量带上，sections 才应判绿。
REQUIRED_SECTIONS = (
    "业务问题",
    "实现模式（架构级）",
    "我们的做法（深度点）",
    "组件（叶子 / 角色）",
    "触发方式",
    "失败语义",
    "可移植性",
    "证据锚点",
)


def write(path: str, text: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def lines(n: int) -> str:
    """造一个恰好 n 行的文本文件内容（用于行号越界判定）。"""
    return "".join(f"row {i}\n" for i in range(1, n + 1))


def page_text(name: str, anchors=(), internal=(), links=()) -> str:
    """一页能力文档：八个必备章节 + 可选证据锚点 + 可选相对链接。"""
    out = [f"# {name}", ""]
    for sec in REQUIRED_SECTIONS:
        out += [f"## {sec}", "", "（夹具内容）", ""]
    for a in anchors:
        out.append(f"  - 证据：`{a}`｜状态：已落地")
    for a in internal:
        out.append(f"  - 证据：[内部] `{a}`｜状态：已落地")
    for link in links:
        out.append(f"  - 参考：[夹具链接]({link})")
    out.append("")
    return "\n".join(out)


def make_index(rows, extra=()) -> str:
    """INDEX.md：`CM-<数字>` 目录行（带 人签/机械 列）+ 可选额外行（用于造索引缺页）。"""
    out = ["# 夹具索引", "", "| ID | 能力 | 深度点 | 处理 |", "|---|---|---|---|"]
    for cap in rows:
        out.append(f"| [{cap}](capabilities/{cap}.md) | 夹具 | 1/1 | 人签 |")
    out += list(extra)
    out.append("")
    return "\n".join(out)


def make_repo(root: str, pages=None, index_extra=()) -> str:
    """造一个本仓形状的夹具：INDEX.md + capabilities/CM-*.md。

    pages: {cap_id: {"anchors": [...], "internal": [...], "links": [...]}}
    """
    pages = {"CM-001": {"anchors": ["packages/a.py:2"]}} if pages is None else pages
    for cap, spec in pages.items():
        write(os.path.join(root, "capabilities", f"{cap}.md"), page_text(cap, **spec))
    write(os.path.join(root, "INDEX.md"), make_index(list(pages), index_extra))
    return root


def make_target(root: str, files) -> str:
    """造锚点核对的目标仓：files = {仓内相对路径: 文件内容}。"""
    for rel, text in files.items():
        write(os.path.join(root, rel), text)
    return root

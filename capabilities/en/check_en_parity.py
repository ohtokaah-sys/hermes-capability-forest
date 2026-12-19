#!/usr/bin/env python3
"""zh ↔ en 逐页机械比对（能力森林英文页线）。

用法：
    python3 capabilities/en/check_en_parity.py            # 自动找 en/ 下所有 CM-*.md
    python3 capabilities/en/check_en_parity.py CM-04 CM-05

五项判据（任一页不过 → 退出码 1）：
  ① 小节标题数相等（`## ` 行数）
  ② 数字串多重集相等（去首行标题、去标点分词；英文页首行翻译声明不计）
  ③ `[内部]` 出现次数相等
  ④ 状态值成对相等（已落地→Status: landed；未实现（仅构思）→Status: not implemented (design only)）
  ⑤ 英文页首行必须含可解析的链接（GLOSSARY.md 与/或 ../CM-XX.md 中文原页）

放在 capabilities/en/ 而不是 tools/：本线硬约束是不动 tools/tests/CI。

边界（写在这里免得以后有人误会）：
  1. **本工具不在 CI 内**。Makefile 的 `ci` 目标不调用它，`make ci` 全绿也不代表英文页齐；
     改过英文页必须手动跑 `python3 capabilities/en/check_en_parity.py`。要接进 CI 属于改 CI，须单独授权。
  2. **判据①与②按设计排除页面首行 `# CM-XX · 标题`**。因此只是标题行里的编号漂移
     （例如把 CM-04 改成 CM-11）不会被本工具抓到；标题编号一致性靠人眼或另设检查。
  3. 判据②是「数字串多重集」，不是逐行比对：同一页内数字总数与取值必须一致，
     但出现在哪一行、以什么语序，不在本工具的判定范围内。
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

EN_DIR = Path(__file__).resolve().parent
CAP_DIR = EN_DIR.parent
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
PROVENANCE = "> Translation of"

PAIRS = [
    ("状态：已落地", "Status: landed"),
    ("状态：未实现（仅构思）", "Status: not implemented (design only)"),
]


def tokens(text: str) -> Counter:
    """数字串多重集：去尾部标点，只按数字分词。"""
    return Counter(m.group(0).rstrip(",.") for m in NUM.finditer(text))


def body(text: str, drop_first_line: bool = False) -> str:
    lines = text.splitlines()
    lines = [l for l in lines if not re.match(r"^# CM-\d+ · ", l)]
    if drop_first_line and lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(l for l in lines if not l.startswith(PROVENANCE))


def check(cid: str) -> list[str]:
    zh_path = CAP_DIR / f"{cid}.md"
    en_path = EN_DIR / f"{cid}.md"
    bad: list[str] = []
    if not zh_path.exists():
        return [f"中文页缺失 {zh_path}"]
    if not en_path.exists():
        return [f"英文页缺失 {en_path}"]
    zh_raw = zh_path.read_text(encoding="utf-8")
    en_raw = en_path.read_text(encoding="utf-8")
    zh, en = body(zh_raw, True), body(en_raw, True)

    # ① 小节标题数（二级 + 三级小节都算）
    zh_h = sum(1 for l in zh.splitlines() if re.match(r"^#{2,3} ", l))
    en_h = sum(1 for l in en.splitlines() if re.match(r"^#{2,3} ", l))
    if zh_h != en_h:
        bad.append(f"① 小节数 {zh_h}/{en_h}")

    # ② 数字串多重集
    zt, et = tokens(zh), tokens(en)
    if zt != et:
        extra = sorted((zt - et).items())
        missing = sorted((et - zt).items())
        bad.append(f"② 数字多重集不齐 中文多={extra[:8]} 英文多={missing[:8]}")

    # ③ [内部]
    if zh.count("[内部]") != en.count("[内部]"):
        bad.append(f"③ [内部] {zh.count('[内部]')}/{en.count('[内部]')}")

    # ④ 状态值
    for zk, ek in PAIRS:
        if zh.count(zk) != en.count(ek):
            bad.append(f"④ {zk} {zh.count(zk)} vs {ek} {en.count(ek)}")

    # ⑤ 首行链接
    first = en_raw.splitlines()[0] if en_raw else ""
    links = re.findall(r"\]\(([^)]+)\)", first)
    if not first.startswith(PROVENANCE) or not links:
        bad.append("⑤ 首行不是翻译声明或没有链接")
    else:
        for l in links:
            if not (en_path.parent / l).resolve().exists():
                bad.append(f"⑤ 链接断链 {l}")
    return bad


def main() -> int:
    args = sys.argv[1:]
    if args:
        ids = args
    else:
        ids = sorted(p.stem for p in EN_DIR.glob("CM-*.md"))
    if not ids:
        print("没有可查的英文页")
        return 1
    rc = 0
    for cid in ids:
        bad = check(cid)
        zh = CAP_DIR / f"{cid}.md"
        en = EN_DIR / f"{cid}.md"
        state = "PASS" if not bad else "FAIL"
        size = f"zh={zh.stat().st_size}B en={en.stat().st_size}B" if en.exists() else "en缺失"
        print(f"{state} {cid} {size}")
        for b in bad:
            print(f"   - {b}")
            rc = 1
    print(f"TOTAL pages={len(ids)} rc={rc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

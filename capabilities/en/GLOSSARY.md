> English pages live in `capabilities/en/CM-XX.md`. The Chinese page `capabilities/CM-XX.md` is authoritative; this file fixes the vocabulary used across all English pages. Parity is checked mechanically by `check_en_parity.py` in this directory.

# GLOSSARY · English rendering of capability-page vocabulary

Scope: the fixed sections, the fixed status strings and the recurring terms of `capabilities/CM-*.md`. One Chinese term → one English rendering, everywhere, in every page. If a term is missing here it must be added to this file first (a one-line addition), not invented per page.

## Rules that outrank style

1. **Numbers are copied, not recomputed.** Every count, byte size, line number, timestamp, cron id and SHA in a Chinese page is carried over digit for digit. Nothing is rounded, nothing is re-measured on the English side.
2. **Identifiers are copied verbatim.** File names, paths, cron ids (`cron:79b9ce5af03f`), capability ids (`CM-01`), layer names (`L0`–`L3`), leaf names (`base:s2d-gate`), hook names, SHA values and the `角色`-column enums (`implements` / `enforces` / `audits`) already written in Latin letters are left untouched.
3. **`[内部]` anchors are copied as-is, including the Chinese parenthetical** `（私有部署，不公开核验）`. They are opaque pointers: translating the inside would create a second, non-identical string. The marker is explained once in `README.en.md` and once per page in the two-kind note under the summary block.
4. **`<已脱敏>` becomes `<redacted>` wherever it appears** — a leaf name (`hook:<redacted>`) or the middle of a path (`skills/.archive/<redacted>/SKILL.md`). The placeholder is prose; the rest of the path is kept, so the anchor still points at the same thing.
5. **No new assertions.** The English page says what the Chinese page says — no added adjectives, no added scope, no added internal identifier that the Chinese page does not carry, no softening of a stated gap.
6. **Status strings keep their exact meaning pair.** `已落地` → `Status: landed`; `未实现（仅构思）` → `Status: not implemented (design only)`. Only these two exist in the current pages; a third one must be added here before it is used.
7. **Section headings are fixed strings** (table below). Sub-headings under `我们的做法（深度点）` are translated by the same table when the term is listed; unlisted one-off sub-headings are translated plainly and added here on first use.
8. **Strings the system actually emits stay in Chinese, with an English gloss in parentheses.** Trigger words, delivered copy and format labels (「准备道具」 ("prepare the props"), 「🟡 本次使用了情报分析框架…」, `verdict=silent_ok`) are quoted verbatim and glossed once; prose that describes behaviour is translated. Translating an emitted string would claim the system emits English.
9. **The first line of every English page is the provenance line**, carrying two links: one to the Chinese source `../CM-XX.md` and one to `GLOSSARY.md`. `check_en_parity.py` fails a page whose first line has no resolvable link. (`../CM-XX.md` here is a template placeholder — the literal string belongs to each page, not to this line.)
10. **A gloss inside parentheses must not repeat a number.** The Chinese quotation keeps its digits; the English gloss explains the meaning without them (「计划 8 家，完成 4 家」 ("the planned count, the completed count")). This is the single most frequent parity failure: the digits survive twice and the multiset check fails.

## Fixed section headings

| Chinese heading (verbatim) | English heading |
|---|---|
| 业务问题 | Business problem |
| 实现模式（架构级） | Implementation pattern (architectural level) |
| 我们的做法（深度点） | Our approach (depth points) |
| 组件（叶子 / 角色） | Components (leaf / role) |
| 触发方式 | Trigger |
| 失败语义 | Failure semantics |
| 可移植性 | Portability |
| 证据锚点 | Evidence anchors |

## Terms (37)

Fixed section headings are in the table above and are not repeated here.

| Chinese (as it appears) | English | Note |
|---|---|---|
| 能力页 | capability page | Never "capability card" or "entry" |
| 快照条目 | snapshot entry | The `快照条目：14.01` line; number copied verbatim |
| 内部编号 | internal code | The `内部编号：T69` line; code copied verbatim |
| 10 分钟块 · 摘要块 | the 10-minute block | The page-top ①②③ block; see the length note below |
| 深度点 | depth point | One claim plus its evidence line |
| 判据 | decision criteria | 怎么判 / 判据 alike; never "judgement rule" |
| 叶子 | leaf | A concrete artefact (hook / base / cron / skill) |
| 角色 | role | `implements` / `enforces` / `audits` |
| 人身级 | person-level | One person's whole output set, not a single deliverable |
| 证据： | Evidence: | The lead-in of every depth-point evidence line, including the ② line of the block |
| 状态：已落地 | Status: landed | "landed" matches `totals.depth_points.landed` in `capabilities.index.json` |
| 状态：未实现（仅构思） | Status: not implemented (design only) | 仅构思 = design only, not "planned" |
| 覆盖边界 | Coverage boundary | A `- 覆盖边界：…` bullet; keep the bullet form |
| `[内部]` | `[内部]` | Kept verbatim, never `[internal]` |
| 仅私有可核 · 同级仓可核 | privately verifiable only · checkable in the sibling repo | The ② line of the block; these two renderings only |
| 闸 · 闸门 | gate | 闸 = gate; a gate that judges, not a "check" |
| 拦 · 拦截 · 命中即拒 | block · reject on hit | One verb family: block |
| 放行 | allow through | 放行 ≠ "pass"; a timeout that 放行 is fail-open |
| 失败关闭（fail-secure） | fail-secure | Kept as the page writes it; not silently swapped for fail-closed |
| 确认码 | confirmation code | One-time, bound to the command hash |
| 台账 | ledger | Append-only record; 账本 → ledger as well |
| 棘轮 | ratchet | Baseline may only go down |
| 基线 | baseline | Frozen metric snapshot |
| 钩子 | hook | pre-tool hook, self-check hook |
| 落盘 | write to disk | 落盘验证 → disk-artefact verification |
| 空转 | spinning | Running with no artefact: "looks like it thought" |
| 假绿 | false green | Status green while the artefact is missing |
| 静默失效 | silent failure | 静默 = silent; never "quiet" |
| 出声 · 报警 | speak up · raise an alarm | 出声 = make a noise rather than log |
| 第十人 | tenth man | The adversarial reviewer role |
| 深思 | deep thinking | Nightly long analysis |
| 脱敏 · `<已脱敏>` | redacted · `<redacted>` | See rule 4 |
| 复跑 | re-run | 本仓可跑 → runnable in this repo; 仓外可复跑 → re-runnable outside this repo |
| 实测 | measured | With its date copied verbatim (`measured 2026-12-15`) |
| 代码审查流水线 | code-review pipeline | CM-47's subject |
| 结构闸 | structural gate | One gate script, applied to structural thresholds (CM-02 / CM-47 share it) |
| 结构阈值 | structural threshold | A threshold on structure, not on content |

## Length note on the 10-minute block

The block keeps the ①②③ shape, three lines, same content, same backticked fragments. In English the three lines exceed the character cap that `tools/check_page_summaries.py` enforces on `capabilities/CM-*.md`; that gate reads the Chinese pages only (`--glob capabilities/CM-*.md`), so the English pages are outside it and are not made shorter at the cost of meaning. If that glob is ever widened to include `capabilities/en/`, the block prefix and the cap have to be decided first — an i18n branch in the gate, or the literal `**10 分钟**：` prefix kept on the English side.

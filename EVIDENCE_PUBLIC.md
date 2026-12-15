# 公开可核验锚点清单（EVIDENCE_PUBLIC）

> **本表只收外部读者能自己跑一遍的锚点**：目标文件必须能在公开仓（本仓或同级 `qing-plugins`）里定位到实物，
> 且页内那一行**没有**标 `[内部]`。`[内部]` 锚点一律不进表。
> 页内**没标** `[内部]` 却指向私有文件的锚点，也不进正表——单列在「缺口」，写明为什么核不了、该怎么处置。
> 这样读者一眼能看出「哪条是标错了，不是真的公开」。
>
> 行数与口径都不手抄，由 `python3 tools/evidence_ratio.py` 核：
> **正表行数 + 缺口行数 = `anchors_public`**（不带 `[内部]` 的「- 证据：」行总数），
> 且正表每一行都要指回页内实物行、目标文件在公开仓命中、行号不超文件尾；缺口行则必须核不到（核得到就该挪进正表）。
>
> 页面级比例（46 条里公开可核验几页 / 仅内部几页）见 [README](README.md) 与 [INDEX](INDEX.md) 首行，同一个脚本产出。
> **两级别混着用**：一页可以挂多条锚点，所以「页数」和「锚点数」不是一个数，不能互相当证明。
>
> 复跑前置：目标文件在同级 `qing-plugins` 包里；克隆到别处时用 `QING_PLUGINS=/path/to/qing-plugins` 指过去，
> 表里的命令都是 `${QING_PLUGINS:-../qing-plugins}` 写法，直接粘贴即可跑。

## 正表：公开可核验

<!-- public-anchors:start -->
| 能力 id | 锚点（路径:行号） | 复跑方式 | 最近核验日期 |
|---|---|---|---|
| CM-01 | `packages/destructive-gate/patterns.yaml`（页内 CM-01.md:24，「模式表命中即拒」） | `ls ${QING_PLUGINS:-../qing-plugins}/packages/destructive-gate/patterns.yaml` → 打印出文件路径即命中；顶层键只有 `patterns:` | 2026-12-15 |
| CM-01 | `packages/destructive-gate/rules/patterns.py:182-202`（页内 CM-01.md:27，「失败关闭」） | `grep -n 'def _is_enabled' ${QING_PLUGINS:-../qing-plugins}/packages/destructive-gate/rules/patterns.py` → 回显 `181:def _is_enabled() -> tuple[bool, str]`（距窗首 1 行，页内锚点取的是函数体区间）；再 `sed -n '182,202p'` 该文件，异常分支均 `return True` | 2026-12-15 |
| CM-01 | `packages/destructive-gate/__init__.py:7`（页内 CM-01.md:32，「一次性确认码」） | `sed -n '7p' ${QING_PLUGINS:-../qing-plugins}/packages/destructive-gate/__init__.py` → 回显 `- 随机码 override: …（绑定命令哈希、10 分钟过期、5 次错误重生成、单行输入）` | 2026-12-15 |
| CM-01 | `packages/destructive-gate/__init__.py:8`（页内 CM-01.md:35，「硬拦截无覆盖」） | `sed -n '8p' ${QING_PLUGINS:-../qing-plugins}/packages/destructive-gate/__init__.py` → 回显 `- 硬拦截 no-override（不可逆操作不允许 override）` | 2026-12-15 |
| CM-01 | `packages/destructive-gate/patterns.yaml`（页内 CM-01.md:45，「非命令路径覆盖 · 未实现」） | 同一文件的另一面：`grep -c 'tool_name' ${QING_PLUGINS:-../qing-plugins}/packages/destructive-gate/patterns.yaml` → `0`，同族关键词 `on_tool_call` / `pre_tool` / `ToolCall` 命中数同为 `0` ⇒ 表里只有命令行文本规则，没有 MCP 工具调用的事件级判定，与页内「未实现」一致 | 2026-12-15 |
<!-- public-anchors:end -->

## 缺口：页内没标 `[内部]`，但公开仓里核不到

> 这四条不是「证据不存在」——是**标错了**：页内那一行没带 `[内部]` 前缀，读者会以为能核，实际指向私有部署。
> 处置属改判据/改红绿口径，需主控裁定；本轮只报告，不动页面、不动比例。

<!-- gaps:start -->
| 能力 id | 锚点（路径:行号） | 为什么公开核不了 | 处置 |
|---|---|---|---|
| CM-31 | `config.yaml:134-135`（页内 CM-31.md:24） | 指向私有部署的 Hermes 主配置（web 的 search / extract 后端两行）；本仓与 `qing-plugins` 都没有 `config.yaml`，读者无处可核。页内**没标** `[内部]` | 页内补 `[内部]` 前缀 → 该页转「仅内部证据」，比例行由 `tools/evidence_ratio.py` 现读重算（不是手工改数） |
| CM-40 | `semantic/session_recall.py:9-11`（页内 CM-40.md:43） | 指向私有部署的混合检索实现（降级日志）；公开仓没有 `semantic/` 目录。页内**没标** `[内部]` | 同上 |
| CM-40 | `semantic/session_recall.py:11-12`（页内 CM-40.md:46） | 同上，私有实现里的「不可区分」分支。页内**没标** `[内部]` | 同上 |
| CM-40 | `semantic/session_recall.py:307-311`（页内 CM-40.md:49） | 同上，私有实现里的 FTS 保位段。页内**没标** `[内部]` | 同上 |
<!-- gaps:end -->

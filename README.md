# hermes-capability-forest · 能力地图（证据层）

> **English version**: [`README.en.md`](README.en.md)（全文英译；中文为准）

## 这是什么

每条能力一页，回答四个问题：

1. **能干什么**（业务问题 + 判据）
2. **坏了会怎样**（失败模式，以及失败时是出声还是静默）
3. **换别的 Agent 要改哪**（可移植性）
4. **证据在哪**（文件/行号，或对应插件包）

能力页不是功能清单，而是「这套系统凭什么可信」的底稿。

## 5 分钟怎么跑

```bash
make ci               # 全套闸：单测 → 基线 → 索引新鲜度 → 页首摘要 → 复核时限 → Top10 → 证据比例 → 链接/章节/锚点
make evidence         # 只跑「证据可核验比例 + 公开锚点清单」（逐条现读，报红就说明文案与实物漂了）
make summaries-check  # 只跑页首「10 分钟」摘要块（每页恰好 3 行、每行 ≤40 字、②行片段须在本页正文出现）
```

期望末行（2026-12-15 实测；数字随页面增删变化，一律以命令回显为准，本页不写死）：

```
OK 文档声明与实际一致（grandfather 0 条，stale 0）                                  ← make ci 末行
pass=3 fail=0 skip=0 of 3 checks                                                    ← make ci 的口径行（不是末行）
OK evidence_ratio：比例行、正表、缺口表三者与仓库实物一致（含目标文件实物核对）        ← make evidence 末行
OK 摘要块闸：pages=46 blocks=46 max_chars=40（逐页 3 行，②片段全部在本页正文出现）    ← make summaries-check 末行
```

单独克隆、没有同级 `qing-plugins` 时，锚点那一项按 `SKIP` 处理、**不计通过**——口径与实测回显只在「单独克隆时怎么跑」一处，此处不复述。

## 能干什么

- **判断这套东西真假**：`INDEX.md` 目录表四列（`公开说明 / 公开实现 / 可跑用例 / 仅内部证据`）把每条能力的证据停在哪一层摆在明面上，缺口在数字里，不靠形容词。
- **抄一条设计**：每页的 `pattern`（做法与判据）+「失败模式」两节可整段搬走，先读这两节再决定要不要看证据。
- **迁移到别的 Agent**：每页「可移植性」+ `capabilities.layers.json` 的 L0–L3 层级，直接给出要替换的点清单。
- **复跑校验**：`make ci` 一条命令把「文档声称 ↔ 仓库实物」压成红/绿；派生视图（`capabilities.index.json`、INDEX Top10）由脚本生成，`--check` 逐字节比对。

## 不能干什么（先说清楚，再往下读）

- **`[内部]` 锚点核不了**：指向私有部署，路径在公开仓里不存在；`make ci` 里按 `SKIP anchors` 跳过，**不计通过**（条数以 `make anchors` 回显为准）。
- **本仓不证明「能力跑得通」**：`tests/` 里直接断言某条能力页判断的用例**仍为 0 条**；`make ci` 核的是摘要块／锚点／章节／索引一致，不是能力可用性。可跑用例只有 CM-01（本仓 `examples/cm01/run.sh` 10 条 accept/reject + 1 条失败关闭探针，末行 `SUMMARY cm01 pass=11 fail=0 of 11`；仓外 `quickstart/check.sh` 5 例 + `packages/destructive-gate/tests` 19 条断言）。
- **不做「与相邻仓一致」的声明**：口径分别核验，差异见「与其它仓的关系」。
- **仓内 `/tmp` 字面量**：工作树仍有多行 `/tmp` 字面量（`tools/` 5 个脚本头部的用法示例、`capabilities/CM-21.md` 与 `CM-25.md` 正文的做法说明、本 README 这一行自身；`tests/` 0 命中），此外 `examples/cm01/cases.json:64` 还有 1 处（`.json`，不在下面命令的范围内）。这些是演示与测试用，不是部署依赖——部署侧只看 `TMPDIR`。复跑：
  `git grep -c "/tmp" -- '*.md' '*.py' | awk -F: '{s+=$2}END{print s}'` → 现读 **9**（README 自计 2：本段正文 1 + 命令里的模式串 1；非 README 7）；只看非 README 用 `git grep -c "/tmp" -- '*.md' '*.py' ':!README.md'` → 7。数字随文案变，一律以命令回显为准。

## 证据在哪

> **证据可核验比例（命令产出，勿手抄）**：47 条能力中：公开可核验 3 条 / 仅内部证据 44 条（锚点级：不带 [内部] 的「- 证据：」行 9 条）。
> 口径 = `python3 tools/evidence_ratio.py`（`make ci` 里同一道闸，数字漂了直接报红）：页面级——该页所有「- 证据：」行都含 `[内部]` ⇒ 仅内部证据，只要有一条不带 ⇒ 公开可核验。锚点级逐条清单见 [EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md)：只收外部读者能自己复跑的锚点，核不到的单独列「缺口」并写明该补 `[内部]`。
> **「公开可核验 3 条」是名义口径——别读成「这 3 页的全部主张都已公开证明」**：3 条 = 该页**至少有一条**公开锚点的页；页内其余主张可能仍记在缺口表里，靠「该补 `[内部]`」兜着。当前 `CM-31` 记 1 条缺口、`CM-40` 记 3 条缺口（`CM-01` 无缺口），逐条见 [EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md) 缺口表；缺口行数现读：`python3 tools/evidence_ratio.py | grep '正表 .* 缺口 .* anchors_public'`。

- **结论行**：本节开头那块引用的第一行（命令产出，`make evidence` 逐字比对，手抄即红；`tools/evidence_ratio.py` 按全文找「条能力中：」这一行，所以放在本页哪一节都不影响闸——但只放这一处）。
- **逐条清单**：[EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md)——正表 = 外部读者能自己复跑的锚点；缺口表 = 核不到的锚点 + 该补 `[内部]` 的去向，两表行数之和必须等于锚点级总数（`tools/evidence_ratio.py` 的行数等式闸）。
- **机器可读**：`capabilities.index.json`（派生视图，`make index` 生成，`index-check` 验新鲜度）+ `capabilities.layers.json`（L0–L3 人工判定源）。
- **全量闸**：`make ci`（锚点/链接/章节/证据比例）。

> **脱敏声明（Desensitization notice）**：本仓是公开子集。可识别细节——家庭场景、客户行业、内网地址、模型与厂商型号、金额账目——已替换为类别描述，**能力条目一条未删**；每页顶部写明该页替换了什么。
> **`[内部]` 标记**：证据锚点若属私有部署，写成 `[内部] 路径:行号（私有部署，不公开核验）`——保留结构，不指向可访问路径。凡是没有 `[内部]` 的路径，都可以在本仓或 `qing-plugins` 里直接核对。
> **English**: this repository is a desensitized public subset. Identities, client industries, internal addresses and model names are replaced by categories; the capability set itself is not trimmed. Anchors marked `[内部]` belong to a private deployment and are not publicly verifiable.
>
> **公开边界（四段式 · 与相邻仓口径分别核验，不宣称「一致」）**
> **公开**：全部能力页的判据、失败模式、可移植性与证据锚点结构（脱敏后的文件名/行号）。**页数不手抄**：以 `ls capabilities/*.md | wc -l` 为准。
> **不公开**：私有部署的源码与配置、凭据、家庭与客户场景的可识别细节、内网地址与模型/厂商型号、金额账目。
> **可复现**：条目里的判断可以直接搬到自己 Agent 上；`make ci`（锚点/链接/章节/证据比例）、`make anchors`（对照 `qing-plugins` 核对非内部锚点，条数以回显 `anchors=` 为准）、`make citations`（核对同级 `hermes-progressive-disclosure` 的引用登记：默认先按这个公开仓名找，其次兼容本地别名 `pd-repo`）三条命令可复跑。
> **不可复现**：`[内部]` 锚点指向的私有实现（路径在本机不存在，仓内不做路径核对）；标「机械」的页面只做过敏感词机械扫描、未逐页人读（页数以 INDEX.md 签字表的「机械」行计，见「公开集与签字」）。

## 怎么读

- 只想看有哪些能力：读 [INDEX.md](INDEX.md)，能力页按簇分组（页数与簇数以该文件的表格为准，不在本 README 手抄）。
- 想抄设计：先看每页的 **pattern** 与 **失败模式** 两节，再决定要不要看证据。
- 想验证：带 `[内部]` 的跳过。`make anchors` 的回显就是口径——**下列数值只是当前回显，页面/锚点增删后以命令末行为准**：
  `anchors=6  hit=6  missing=0  out_of_range=0  skipped_internal=13  content_checked=1  content_warn=0  content_skipped=2`，
  三个数分开读、**不要加总**：
  - `anchors=6`：不带 `[内部]` 且以 `packages/` 开头的锚点 6 条，逐条验「目标文件存在 + 行号在文件行数内」，全部能在 `qing-plugins` 对应包里找到；
  - `skipped_internal=13`：带 `[内部]` 的 `packages/…` 锚点 13 条，跳过不核（**不是** 13+6=19 条都验过）；
  - `content_checked / content_warn / content_skipped`：其中带 `:N` 的 3 条另做「内容锚」——同一行括号里写的代码符号（如 `_is_enabled()`）须在目标行 ±2 行内出现，否则打 `WARN_CONTENT`（只警告、不判红，避免同一符号写在相邻段时误伤）；同行没写符号的计 `content_skipped`，**不算通过**。
  - 工作区路径 `<workspace>/…` 共 17 条、全部带 `[内部]`，只作线索、不做路径核对；`skills/`、`scripts/`、`cron/` 等路径同理，同属私有部署。计数按 `capabilities/*.md` 里的反引号锚点算（复算：`grep -o '<workspace>' capabilities/*.md | wc -l` 得 18，减去 1 处非反引号锚点得 17；那 1 处可用 `grep -n '<workspace>' capabilities/*.md | grep -v '\[内部\]'` 定位）。
  复跑前置：`make anchors` 需同级克隆 `qing-plugins`（布局不同用 `make anchors QING_PLUGINS=/path/to/qing-plugins`）；`make citations` 属跨仓核对，需同级有 `hermes-progressive-disclosure` 的克隆——默认先按公开仓名 `../hermes-progressive-disclosure` 找，找不到再兼容本地旧副本名 `../pd-repo`，两者都没有才报错；目录名两者都不是时用 `make citations PD_REPO=/path/to/hermes-progressive-disclosure`。缺目录时两条命令都直接 FAIL 并给出 clone 提示（Makefile 配方 `exit 1`，`make` 自身把失败报成 **RC=2**——实测 `make anchors; echo RC=$?` 与 `make citations; echo RC=$?` 均为 2，不是 1），不抛 traceback、不静默跳过：不给 pass，也不冒充通过。

### 三档阅读路径：5 / 15 / 60 分钟

同一个仓库，三种读者预算。token 一律是**粗估**——口径 = `wc -c` 字节数 ÷ 4；中文页面实际约 1 token / 1–1.5 字节，所以真实消耗会比这列**偏高**，别拿它当计费依据。**字节列只报量级，不写死精确值**：三档都把 `README.md` 自己算进了分母，README 改一行这个数就跟着变。取整口径：字节就近按万取整，token 就近取整（千/万，留一位小数）。迭代8 手抄过一次精确值（60 分钟档写 327823），当场快照复算却是 327764——差 59 字节，纯粹是写死之后自己漂的。要精确值就现跑下面那三条命令，别抄表。

| 档 | 读什么 | 字节（`wc -c`，就近按万取整） | token 粗估（量级，÷4） |
|---|---|---|---|
| 5 分钟 | `README.md` + `INDEX.md` + `capabilities/CM-01.md`（唯一既有公开实现锚点、又挂了仓外可跑用例的页，先看它长什么样） | ≈3 万 | ≈8 千 |
| 15 分钟 | 上面 3 个 + `capabilities/CM-33.md`（判点级一致性检查，深度点最密的页）+ `capabilities/CM-38.md` + `capabilities/CM-40.md` + `capabilities.index.json`（机器可读索引） | ≈7 万 | ≈1.7 万 |
| 60 分钟 | 上面 7 个 + 其余 42 张能力页（全 46 页）+ `tools/*.py`（8 个脚本，闸和生成器都在里面） | ≈33 万 | ≈8.2 万 |

复算（一条命令一档，不手抄数字）：

```bash
cat README.md INDEX.md capabilities/CM-01.md | wc -c                                             # 5 分钟
cat README.md INDEX.md capabilities/CM-01.md capabilities/CM-33.md \
    capabilities/CM-38.md capabilities/CM-40.md capabilities.index.json | wc -c                   # 15 分钟
cat README.md INDEX.md $(ls capabilities/CM-*.md) capabilities.index.json tools/*.py | wc -c      # 60 分钟
```

每张能力页页首另有固定的三行「**10 分钟**」块（解决什么 / 证据在哪 / 换栈改哪），`make ci` 里有闸守着它：块必须在**页首**（标题行之后、正文第一个 `##` 小节之前——搬到页尾或塞进某个小节里就红）、必须恰好 3 行、每行 ≤40 字（**40 字 = ①/②/③ 之后的正文**：中文、标点、反引号各计 1 字，**不含** `**10 分钟**：` 前缀和行首 `①②③` 标记符）、②行的反引号片段必须在该页正文逐字出现——所以那三行不是文案，是**被机械核过的索引**。

## 机器可读索引与移植层级

`capabilities.index.json` 是**派生视图，不许手写**：由 `tools/gen_capability_index.py` 扫 `capabilities/CM-*.md`、合并 `capabilities.layers.json` 的 layer 生成（按 id 数字排序、缩进 2、UTF-8 无 BOM、不带时间戳——重跑逐字节相同）。

- 改了能力页（标题 / 深度点状态 / 证据锚点）或改了层级 → 跑 `make index`，让 index 的差异成为同一次提交的一部分。
- `make ci` 里有一道 `index-check`：重生成后 `git diff --exit-code capabilities.index.json`，不新鲜就红——**派生视图不许和源漂移**；index 只留在工作区、没进版本管理同样红。
- 逐条字段口径（页里没有就写 `null`，脚本不补不猜）：`depth_points` = 页内「- 证据：…｜状态：…」行的统计，`landed` 只数「已落地」；`status_lines` = 上述行的状态原文分类计数；`evidence.public_anchors` = 反引号内以 `packages/` 开头、不含省略号的锚点数；`evidence.internal_anchors` = 反引号内以 `[内部]` 开头的锚点数；`sign` = 页内有 `- 签字：X` 取页内，否则取 INDEX.md 表格「处理」列，两处都没有就 `null`；`owner` / `review_due` = 原样搬 `capabilities.layers.json` 的复核责任人与到期日（`YYYY-MM-DD`，**缺字段即红，无默认值兜底**——兜底会把「没人认领」静默洗成「有人负责」）。
- 复核时限（`review-due-check`）：L3「暂判未证」不是判不了就一直挂着——L3 条目 `review_due` 必须在 **90 天**内、L0–L2 在 **180 天**内，过期或超窗一律红并打印「过期 N 条 + id 列表」。比较日**写死 2026-12-15**（`tools/check_review_due.py` 顶部常量，不读系统时钟），换天/换机器跑出同一结论，红绿才能当验收证据。
- 这套数字与 INDEX.md 人工表同义（2026-12-15 实测 46/46 行逐列相等：`python3 tools/gen_capability_index.py` 末行 `landed=367/387`，与 INDEX.md 求和一致）。

`capabilities.layers.json` 是**人工判定一次**的移植层级映射，也是 layer 的唯一人工源（能力页正文不写 layer，避免两处判定各说一套）：

| 层 | 含义 |
|---|---|
| L0 | 纯方法论：交付物是文本判据（流程/清单/评级法/写法），照文档做即可 |
| L1 | 纯函数+CLI：交付物是一段能独立跑的代码，给输入出结论，不挂宿主事件点 |
| L2 | 需 hook 运行时：判据可移植，但「生效」依赖宿主事件点（工具调用前/发送前/输出后/定时调度/会话入口）或宿主工具（搜索/浏览器/模型/投递出口） |
| L3 | 绑定特定运行时：正确性依赖特定产品面（网页前端/桌面壳/手机端/网关/通道协议/隧道/私有服务）；**页内只见描述、判不了的也归这里，标「暂判 L3（未证）」**——宁可高估，不猜成 L1 |

层级按「要搬的东西」算，不按「验收时用到哪些本机命令」算（验收命令换环境替换掉不升级层级）。判定口径逐层写在 `layers.json` 的 `rubric`，逐条写在每条 `reason`；`reason` 以「暂判 L3（未证）」开头的就是暂时判不了、按高估处理的条目（复算条目数：`grep -c '"reason": "暂判 L3（未证）' capabilities.layers.json`；注意 rubric 里也有一处同样措辞，别用不带 `"reason"` 的 grep 数），拿到运行时细节后应回 L1/L2 复核。

id 集合必须与能力页**严格相等**：少一条（页有、层级没有）、多一条（层级有、页没有）、layer 值不在 L0–L3、`reason` 为空、`owner`/`review_due` 缺失或日期非法、页面缺标题行、文件名与正文 id 不一致——生成脚本一律非 0 退出并点名 id / 文件（缺源不许「少算一条照样绿」）。各层条数看脚本末行 `layers[L0=… L1=… L2=… L3=…]`，本 README 不手抄。

## 公开集与签字

| 项 | 数 |
|---|---|
| 能力页总数 | 46 |
| 逐页人读签字 | 13 |
| 机械扫描 CLEAN（未逐页人读） | 33 |
| 合计公开 | 46 |

计数口径（**可复跑，数字随页面增删而变，以命令回显为准**）：页总数 `ls capabilities/*.md | wc -l`；人签/机械按 INDEX.md 表格行计（`grep -cE '\| 人签 \|' INDEX.md` 含 1 行汇总表，实际页数 = 该数 − 1；机械同理）；深度点求和 `awk -F'|' '/CM-[0-9][0-9]/{gsub(/ /,"",$4);split($4,a,"/");l+=a[1];t+=a[2]} END{print "landed="l" total="t" missing="t-l}' INDEX.md`。本表数值为 2026-12-13 回显，与命令冲突时以命令为准。

签字门槛（缺一不放行）：`public.ok` + `public.signed` + 阅人 + 阅人日期 + 正文无敏感词（或已带脱敏说明）。含家庭/客户/内网词的页面逐页人读；其余页面机械扫描 CLEAN 后放行——两类各多少页看上面的签字表（不在此重复手抄），索引里逐条标 `人签/机械`，两者不混。

## 每个月会变

本仓的刷新是**手动**的：从源数据重生成 → 过脱敏签字门槛 → 推 `master`，diff 即该次提交的变更（新增/改写的页、签字状态变化、缺口数量变化）。看到 diff 说明仓库还在维护；长期无 diff 会在本行注明。

## 边界

- 本仓能力页是**能力清单的子集**（页数看上表，以命令为准），不是全部；另有 558 个组件没有被任何能力页覆盖，属已知缺口（该数取自重生成前的私有源，公开仓内无法复算：**脱敏后不可复现**）。
- 深度点总数、已落地数与未实现数由 INDEX.md 表格两列求和（命令见「公开集与签字」节；当前回显 landed=367 total=387 missing=20，以命令为准）——未实现的列在每页 status 里，不隐藏。
- 多数能力绑定 Hermes 运行时，页面里逐条写了替换点。

## 许可

MIT，见 [LICENSE](LICENSE)。

## 与其它仓的关系

- 为什么这么设计：`hermes-qing`
- 怎么实现、怎么测：`qing-plugins`
- 上下文工程的数字与方法：`hermes-progressive-disclosure`

**跨仓口径（不做「一致」声明）**：`wide_except` 口径只在 `qing-plugins` 的 `make ci` 里执法（权威＝`except_reason`：带 `# reason:` 的宽 except 允许；外部 `quality_selfcheck` 要求 0，取舍见其 `KNOWN_LIMITS.md` KL-01）。本仓的 `tools/*.py` 未接该门禁（`grep -rn 'wide_except' . --include='*.py'` 当前 0 行）。两仓差异逐次核验、不写死数字：`make anchors`（对照 `qing-plugins`，回显 `anchors=…`）、`make ci`（本仓锚点/链接/章节/证据比例，回显 `pass=…`）、`make citations`（对照同级 `hermes-progressive-disclosure` 的引用登记）。

## 单独克隆时怎么跑

`make ci` 在两种布局下都能跑（口径看 `pass=` 那一行，**不是末行**——末行是 `OK 文档声明与实际一致…`/`OK 仓内检查通过…` 这类结论句；**SKIP 不计通过**，只算没核的项）：

- **有同级 `qing-plugins`**：锚点核对 + 链接 + 章节结构三项全跑（另有一道 `evidence-check` 证据比例闸同跑，它自报 `OK evidence_ratio…` 行，不进下面这项汇总，也不占 `pass=` 计数）。实测回显 `pass=3 fail=0 skip=0 of 3 checks`（本页数字由 `make ci` 产出，2026-12-15 复测）；
- **只克隆本仓**：跨仓锚点无法核（目标仓不在），会打印 `SKIP anchors（跨仓）: 未找到同级克隆 ../qing-plugins`，
  然后照常跑链接与章节结构，实测回显 `pass=2 fail=0 skip=1 of 3 checks`——那一项是 SKIP，**没有**算进 pass，别把 2+1 读成 3。
  该布局下 `anchors` 永远是 SKIP、不计 pass；要真核这一项，就得让目标仓在同级（或显式给路径）后复跑：

  ```
  git clone <qing-plugins 远端> ../qing-plugins     # 或者不 clone，直接指路径
  make ci                                            # 期望 pass=3 fail=0 skip=0 of 3 checks
  make ci QING_PLUGINS=/path/to/qing-plugins         # 同上，路径不在同级时用
  make anchors                                       # 逐条列锚点（回显字段与数字口径见「怎么读」一处，此处不重复抄）
  make anchors QING_PLUGINS=/path/to/qing-plugins    # 只要锚点这一项、且目标仓不在同级时用（实测同上一行）
  ```

  `anchors=` 这组数字只由 `make anchors` 打印，`make ci` 不打印它（`make ci > out.txt; grep -n 'anchors=' out.txt` 无匹配即为准）。
  单独克隆、又没有同级 `qing-plugins` 时，裸 `make anchors` 会直接 FAIL（回显 `FAIL anchors: 找不到锚点目标仓 ../qing-plugins` + `make: *** [Makefile:54: anchors] Error 1`，命令 RC=2，2026-12-15 实测），
  它**不给 pass、也不冒充通过**——这就是为什么 `make ci` 在那种布局下把这一项记成 SKIP 而不是 pass。

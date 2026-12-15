# hermes-capability-forest · 能力地图（证据层）

> **脱敏声明（Desensitization notice）**：本仓是公开子集。可识别细节——家庭场景、客户行业、内网地址、模型与厂商型号、金额账目——已替换为类别描述，**能力条目一条未删**；每页顶部写明该页替换了什么。
> **`[内部]` 标记**：证据锚点若属私有部署，写成 `[内部] 路径:行号（私有部署，不公开核验）`——保留结构，不指向可访问路径。凡是没有 `[内部]` 的路径，都可以在本仓或 `qing-plugins` 里直接核对。
> **English**: this repository is a desensitized public subset. Identities, client industries, internal addresses and model names are replaced by categories; the capability set itself is not trimmed. Anchors marked `[内部]` belong to a private deployment and are not publicly verifiable.
>
> **公开边界（四段式 · 与相邻仓口径分别核验，不宣称「一致」）**
> **公开**：全部能力页的判据、失败模式、可移植性与证据锚点结构（脱敏后的文件名/行号）。**页数不手抄**：以 `ls capabilities/*.md | wc -l` 为准。
> **不公开**：私有部署的源码与配置、凭据、家庭与客户场景的可识别细节、内网地址与模型/厂商型号、金额账目。
> **可复现**：条目里的判断可以直接搬到自己 Agent 上；`make ci`（锚点/链接/章节）、`make anchors`（对照 `qing-plugins` 核对非内部锚点，条数以回显 `anchors=` 为准）、`make citations`（核对同级 `hermes-progressive-disclosure` 的引用登记：默认先按这个公开仓名找，其次兼容本地别名 `pd-repo`）三条命令可复跑。
> **不可复现**：`[内部]` 锚点指向的私有实现（路径在本机不存在，仓内不做路径核对）；标「机械」的页面只做过敏感词机械扫描、未逐页人读（页数以 INDEX.md 签字表的「机械」行计，见「公开集与签字」）。

## 这是什么

每条能力一页，回答四个问题：

1. **能干什么**（业务问题 + 判据）
2. **坏了会怎样**（失败模式，以及失败时是出声还是静默）
3. **换别的 Agent 要改哪**（可移植性）
4. **证据在哪**（文件/行号，或对应插件包）

能力页不是功能清单，而是「这套系统凭什么可信」的底稿。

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

**跨仓口径（不做「一致」声明）**：`wide_except` 口径只在 `qing-plugins` 的 `make ci` 里执法（权威＝`except_reason`：带 `# reason:` 的宽 except 允许；外部 `quality_selfcheck` 要求 0，取舍见其 `KNOWN_LIMITS.md` KL-01）。本仓的 `tools/*.py` 未接该门禁（`grep -rn 'wide_except' . --include='*.py'` 当前 0 行）。两仓差异逐次核验、不写死数字：`make anchors`（对照 `qing-plugins`，回显 `anchors=…`）、`make ci`（本仓锚点/链接/章节，回显 `pass=…`）、`make citations`（对照同级 `hermes-progressive-disclosure` 的引用登记）。

## 单独克隆时怎么跑

`make ci` 在两种布局下都能跑（口径看 `pass=` 那一行，**不是末行**——末行是 `OK 文档声明与实际一致…`/`OK 仓内检查通过…` 这类结论句；**SKIP 不计通过**，只算没核的项）：

- **有同级 `qing-plugins`**：锚点核对 + 链接 + 章节结构三项全跑。实测回显 `pass=3 fail=0 skip=0 of 3 checks`（本页数字由 `make ci` 产出，2026-12-15 复测）；
- **只克隆本仓**：跨仓锚点无法核（目标仓不在），会打印 `SKIP anchors（跨仓）: 未找到同级克隆 ../qing-plugins`，
  然后照常跑链接与章节结构，实测回显 `pass=2 fail=0 skip=1 of 3 checks`——那一项是 SKIP，**没有**算进 pass，别把 2+1 读成 3。
  该布局下 `anchors` 永远是 SKIP、不计 pass；要真核这一项，就得让目标仓在同级（或显式给路径）后复跑：

  ```
  git clone <qing-plugins 远端> ../qing-plugins     # 或者不 clone，直接指路径
  make ci                                            # 期望 pass=3 fail=0 skip=0 of 3 checks
  make ci QING_PLUGINS=/path/to/qing-plugins         # 同上，路径不在同级时用
  make anchors                                       # 逐条列锚点，回显 anchors=6 hit=6 missing=0
  make anchors QING_PLUGINS=/path/to/qing-plugins    # 只要锚点这一项、且目标仓不在同级时用（实测同上一行）
  ```

  `anchors=` 这组数字只由 `make anchors` 打印，`make ci` 不打印它（`make ci > out.txt; grep -n 'anchors=' out.txt` 无匹配即为准）。
  单独克隆、又没有同级 `qing-plugins` 时，裸 `make anchors` 会直接 FAIL（回显 `FAIL anchors: 找不到锚点目标仓 ../qing-plugins` + `make: *** [Makefile:54: anchors] Error 1`，命令 RC=2，2026-12-15 实测），
  它**不给 pass、也不冒充通过**——这就是为什么 `make ci` 在那种布局下把这一项记成 SKIP 而不是 pass。

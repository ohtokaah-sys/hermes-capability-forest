# hermes-capability-forest · 能力地图（证据层）

> **脱敏声明（Desensitization notice）**：本仓是公开子集。可识别细节——家庭场景、客户行业、内网地址、模型与厂商型号、金额账目——已替换为类别描述，**能力条目一条未删**；每页顶部写明该页替换了什么。
> **`[内部]` 标记**：证据锚点若属私有部署，写成 `[内部] 路径:行号（私有部署，不公开核验）`——保留结构，不指向可访问路径。凡是没有 `[内部]` 的路径，都可以在本仓或 `qing-plugins` 里直接核对。
> **English**: this repository is a desensitized public subset. Identities, client industries, internal addresses and model names are replaced by categories; the capability set itself is not trimmed. Anchors marked `[内部]` belong to a private deployment and are not publicly verifiable.
>
> **公开边界（四段式 · 与公共口径一致）**
> **公开**：46 条能力的判据、失败模式、可移植性与证据锚点结构（脱敏后的文件名/行号）。
> **不公开**：私有部署的源码与配置、凭据、家庭与客户场景的可识别细节、内网地址与模型/厂商型号、金额账目。
> **可复现**：条目里的判断可以直接搬到自己 Agent 上；`make ci`（锚点/链接/章节）、`make anchors`（对照 `qing-plugins` 核对 6 条非内部锚点）、`make citations`（核对 `../pd-repo` 的引用登记）三条命令可复跑。
> **不可复现**：`[内部]` 锚点指向的私有实现（路径在本机不存在，仓内不做路径核对）；标「机械」的 33 页只做过敏感词机械扫描，未逐页人读。

## 这是什么

每条能力一页，回答四个问题：

1. **能干什么**（业务问题 + 判据）
2. **坏了会怎样**（失败模式，以及失败时是出声还是静默）
3. **换别的 Agent 要改哪**（可移植性）
4. **证据在哪**（文件/行号，或对应插件包）

能力页不是功能清单，而是「这套系统凭什么可信」的底稿。

## 怎么读

- 只想看有哪些能力：读 [INDEX.md](INDEX.md)，46 条按 9 个簇分组。
- 想抄设计：先看每页的 **pattern** 与 **失败模式** 两节，再决定要不要看证据。
- 想验证：带 `[内部]` 的跳过——`make anchors` 的回显就是口径（`anchors=6 hit=6 missing=0 skipped_internal=13`：`packages/…` 锚点里 13 条带 `[内部]` 跳过、6 条逐条核存在性与行号范围）；工作区路径 `<workspace>/…` 共 17 条、全部带 `[内部]`，只作线索、不做路径核对；`skills/`、`scripts/`、`cron/` 等路径同理，同属私有部署。计数按 `capabilities/*.md` 里的反引号锚点算（`<workspace>` 子串共出现 18 处，其中 1 处不是反引号锚点，不计）；不带标记的 `packages/…` 锚点共 6 条，全部能在 `qing-plugins` 的对应包里找到（`make ci` 一条命令可复跑；单跑锚点用 `make anchors`）。
  复跑前置：锚点核对需要同级克隆 `qing-plugins`（克隆布局不同用 `make ci QING_PLUGINS=/path/to/qing-plugins`）；`make citations` 属跨仓核对、需要同级克隆 `pd-repo`（用 `make citations PD_REPO=/path/to/pd-repo`）。缺目录时两条命令都直接 FAIL 并 exit 1，不会静默跳过。

## 公开集与签字

| 项 | 数 |
|---|---|
| 能力页总数 | 46 |
| 逐页人读签字 | 13 |
| 机械扫描 CLEAN（未逐页人读） | 33 |
| 合计公开 | 46 |

签字门槛（缺一不放行）：`public.ok` + `public.signed` + 阅人 + 阅人日期 + 正文无敏感词（或已带脱敏说明）。含家庭/客户/内网词的 13 页逐页人读；其余 33 页机械扫描 CLEAN 后放行，索引里逐条标 `人签/机械`，两者不混。

## 每个月会变

本仓每月 1 日从源数据重生成并公开 diff：新增/改写的页、签字状态变化、缺口数量变化。看到 diff 说明仓库还活着；某月无 diff 会在这里写一行"本月无变化"。

## 边界

- 46 条能力是**能力清单的子集**，不是全部；另有 558 个组件没有被任何能力页覆盖，属已知缺口。
- 深度点 387 条，367 已落地、20 未实现——未实现的列在每页 status 里，不隐藏。
- 多数能力绑定 Hermes 运行时，页面里逐条写了替换点。

## 许可

MIT，见 [LICENSE](LICENSE)。

## 与其它仓的关系

- 为什么这么设计：`hermes-qing`
- 怎么实现、怎么测：`qing-plugins`
- 上下文工程的数字与方法：`hermes-progressive-disclosure`

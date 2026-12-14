# NOTICE — 第三方/外部来源代码清单

本目录有两个**非本仓原创**的文件，随仓库一起分发以便离线自检。本文件记录来源、
改动点和许可状态。仓库其余文件为原创。

## tools/quality_selfcheck.py

- **来源**：本机工作区文件 `DSH_kaah/xq_monitor/xd_audit/quality_selfcheck.py`
  （不是来自 git 仓库；该文件自带 310 行纯标准库 AST 实现）。
- **形态**：vendored 且已修改（vendored, modified）。
- **改动点（相对来源的**全部**差异，difflib 逐行可比）**：
  1. 在 `DEFAULT_ROOTS` 上方新增 1 行注释（说明这是 vendored 副本）。
  2. `DEFAULT_ROOTS`：来源的组内绝对路径 `["<内部 workspace 目录>"]` → `["."]`。
  3. `DEFAULT_THRESHOLDS`：来源的组内绝对路径 → 与本文件同目录的
     `quality_thresholds.json`（`os.path.join(os.path.dirname(os.path.abspath(__file__)), ...)`）。
  4. 文件头第 4 行注释里的内部昵称 → 中性表述（`（2026-12-11 本仓维护口径，改动须过评审）`），
     纯注释文字、不涉逻辑。
  除此之外**没有任何**逻辑改动：AST 度量、阈值读取、`--record` 拒收上调的口径全部原样保留。
- **许可**：**无法确认许可**。来源文件没有版权声明头，旁边没有 LICENSE/COPYING，
  也不是来自可查证许可的公开仓库。因此这里**不主张 MIT 或任何其他许可**；
  它是同一权利人（组内）的内部工具，仅本地使用，对外再分发须另行确认。
- **为什么 vendor 而不是去掉依赖**：去掉依赖就等于用本仓自造的近似度量替换一套
  共享的、阈值驱动的度量——同名「结构债」在不同仓库会变成两个意思，闸门也会
  悄悄变成装饰品。vendoring 让本仓可离线自验，这正是「闸门你能自己跑」的前提。

## tools/quality_thresholds.json

- **来源**：`qing-plugins` 仓库的 `tools/quality_thresholds.json`。
- **形态**：**逐字节相同**（byte-identical，sha256 `bb4aad4603c3abb70d67aef61798c68144a5d672f2dd696eae55de98ba79e335`）。
  该 sha256 被 `tests/test_quality_baseline.py` 钉住：放松阈值是一次可见的决策，不是一次静默编辑。
- **许可**：同源仓库口径，随该仓库分发；本仓只做副本保存，不做二次授权声明。

## 维护规则

- 不改副本里的业务逻辑。要改度量语义 → 改上游来源，然后重新 vendoring 并更新本文件
  的改动点清单与 sha256（否则 `tests/test_quality_baseline.py` 的钉值会红）。
- 阈值 JSON 与上游保持逐字节一致；阈值一旦变化，基线必须随仓库整体重生成，
  并在本次提交说明里写明原因。
- 本文件是「组内路径/来源」信息在校验脚本里的**唯一**允许出现处（provenance 必须指名来源），
  其余文件不得出现组内绝对路径。

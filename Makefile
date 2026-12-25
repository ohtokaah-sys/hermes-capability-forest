# 唯一检查入口：`make ci` 一条命令跑完「文档声明 ↔ 仓库实物」四类校验
# （锚点路径、相对链接、章节结构、证据可核验比例与公开锚点清单）。
# 依赖：python3（stdlib），无第三方包。
# 跨仓前置（克隆布局不同时用变量覆盖，缺省按同级目录）：
#   QING_PLUGINS  锚点核对的目标仓（默认 ../qing-plugins）
#   PD_REPO       引用锚点核对的目标仓（默认先找 ../hermes-progressive-disclosure，没有再兼容本地旧副本名 ../pd-repo）
.PHONY: ci strict anchors links citations selftest test baseline baseline-check index index-check summaries-check review-due review-due-check review-due-rotation-check review-due-rotation-selftest top10 top10-check en-parity-check evidence evidence-check

QING_PLUGINS ?= ../qing-plugins
# PD_REPO 兜底解析：公开仓名优先（对外克隆的就是这个名字），其次本机旧工作副本别名 pd-repo。
# 命令行走 PD_REPO=/path 时优先生效（make 命令行变量优先于这里的赋值）。
PD_REPO ?= $(shell [ -d ../hermes-progressive-disclosure ] && echo ../hermes-progressive-disclosure || echo ../pd-repo)

# 记账模式（存量走 tools/anchor_grandfather.txt；当前为空，即严格=记账）
# 先跑 test：它真跑三个检查器的绿/红/缺目标三态，证明判定引擎本身没坏，再谈仓库内容绿不绿。
ci: test baseline-check index-check summaries-check review-due-check review-due-rotation-check top10-check en-parity-check evidence-check
	@if [ -d "$(QING_PLUGINS)" ]; then \
		python3 tools/ci_checks.py --against "$(QING_PLUGINS)" --grandfather tools/anchor_grandfather.txt; \
	else \
		echo "SKIP anchors（跨仓）: 未找到同级克隆 $(QING_PLUGINS)"; \
		echo "  ⇒ 本仓内检查（链接/章节结构）照常执行；锚点核对需同级 qing-plugins，或用 QING_PLUGINS=/path 指定。"; \
		python3 tools/ci_checks.py --against . --skip-anchors --grandfather tools/anchor_grandfather.txt; \
	fi

# 中英能力页逐页机械比对（小节数/数字多重集/[内部]/状态值/首行链接）；EN 漂移即红。
# 契约：capabilities/en/check_en_parity.py。
en-parity-check:
	python3 capabilities/en/check_en_parity.py

# 证据可核验比例（游宝才/刘勇/崔远涛 2026-12-15 同一条：「证据 94%+ 是 [内部]，
# 外部读者核不了」）：页面级 + 锚点级两个数全部现读，README/INDEX 顶部那行逐字比对，
# 手抄或页面增删后没更新文案都在这里报红；EVIDENCE_PUBLIC.md 正表+缺口表必须正好
# 覆盖所有非 [内部] 锚点，且正表每行要能在公开仓（本仓 / QING_PLUGINS）核到实物。
# 契约单测在 tests/test_evidence_ratio.py（六类变异必须红）。
evidence-check:
	QING_PLUGINS="$(QING_PLUGINS)" python3 tools/evidence_ratio.py --check

evidence:
	QING_PLUGINS="$(QING_PLUGINS)" python3 tools/evidence_ratio.py

# 全套单测（标准库 unittest，无第三方依赖）：检查器契约 + 质量基线口径
test:
	python3 -m unittest discover -s tests -v

# 记账口径的退化用例：一次 SKIP 只占一行、不计 pass、分母恒为 3；锚点缺失/断链必红
# + 三个检查器的绿/红/缺目标三态（含空能力集必须红）——判定引擎坏了要在这里先红。
selftest:
	python3 -m unittest discover -s tests -p 'test_skip_accounting.py' -v
	python3 -m unittest discover -s tests -p 'test_checkers.py' -v

# 结构债基线：只由命令产出，不许手改（键=仓内相对路径，避免把本机路径带进公开仓）
baseline:
	python3 tools/gen_quality_baseline.py

# 基线漂移：与已提交基线逐键严格相等才算绿；任一指标上下变化/键集差异/总量不等都 exit 1
# （要合法改数字 → 跑一次 make baseline，让它成为一次可见提交）
baseline-check:
	python3 tools/gen_quality_baseline.py --check

# 机器可读索引（capabilities.index.json）：由能力页 + capabilities.layers.json 生成，派生视图禁手写
# 改完能力页/layer 就跑这一条，让 index 的差异成为一次可见提交
index:
	python3 tools/gen_capability_index.py
	python3 tools/gen_index_top10.py

# INDEX「Top 10 一页纸」派生视图漂移检查：重生成后与 INDEX.md 标记块逐字比对，漂移即红
top10:
	python3 tools/gen_index_top10.py

top10-check:
	python3 tools/gen_index_top10.py --check

# 页首 10 分钟摘要块硬闸：块必须在页首（标题行之后、第一个 `##` 小节之前），每页恰好 3 行、
# 每行 ≤40 字（= ①/②/③ 之后的正文，不含 `**10 分钟**：` 前缀与行首标记符）、②行反引号片段须在本页
# 正文逐字出现、页数与块数相等（页数现读 glob）。契约单测在 tests/test_page_summaries.py（六类变异必须红）。
summaries-check:
	python3 tools/check_page_summaries.py

# 复核时限闸（崔远涛 2026-12-15 评审 §5.6）：layers 里每条必须有 owner + review_due，
# review_due 用**写死的比较日 2026-12-15**（不读系统时钟，红绿可复现）判过期；L3 ≤90 天、L0–L2 ≤180 天。
# 输出「过期 N 条 + id 列表」，任一超期/缺字段即 exit 1。契约单测在 tests/test_review_due.py。
review-due-check:
	python3 tools/check_review_due.py

review-due:
	python3 tools/check_review_due.py

# 复核轮换闸：TODAY 写死保可复现，但 REVIEW_ROTATE_ON 到期必须人工复核，不许静默过期
# 契约单测 tests/test_review_due_rotation.py（到期红/未到期绿/常量不自洽红）
review-due-rotation-check:
	python3 tools/check_review_due_rotation.py

review-due-rotation-selftest:
	python3 tools/check_review_due_rotation.py --selftest

# 索引新鲜度：重生成后与已提交版本逐字节比对（含键序、缩进、无 BOM），漂移即红；
# 未纳入版本管理也算红——派生视图只留在工作区等于没提交
index-check:
	@git ls-files --error-unmatch capabilities.index.json >/dev/null 2>&1 || { \
		echo "FAIL index-check: capabilities.index.json 未纳入版本管理（派生视图必须提交）"; \
		exit 1; }
	python3 tools/gen_capability_index.py
	@git diff --exit-code -- capabilities.index.json || { \
		echo "FAIL index-check: 派生视图与源漂移——改完能力页/layers 请跑 make index 并提交"; \
		exit 1; }

# 严格模式：任何缺失即红，不看记账表
strict:
	@test -d "$(QING_PLUGINS)" || { \
		echo "FAIL strict: 找不到锚点目标仓 $(QING_PLUGINS)"; \
		echo "  锚点核对需要同级克隆 qing-plugins；克隆布局不同请用：make strict QING_PLUGINS=/path/to/qing-plugins"; \
		exit 1; }
	python3 tools/ci_checks.py --against "$(QING_PLUGINS)"

# 单跑某一项，便于定位
anchors:
	@test -d "$(QING_PLUGINS)" || { \
		echo "FAIL anchors: 找不到锚点目标仓 $(QING_PLUGINS)"; \
		echo "  克隆布局不同请用：make anchors QING_PLUGINS=/path/to/qing-plugins"; \
		exit 1; }
	python3 tools/check_anchor_paths.py --against "$(QING_PLUGINS)"

links:
	python3 tools/check_repo_links.py

# hermes-progressive-disclosure 的引用锚点核对（跨仓调用）。单独目标，不进 `make ci`：
# 森林仓单独克隆时 ci 仍能跑仓内三项；citations 需要另一份仓，缺了就给明确 FAIL。
# 注意：默认按公开仓名找同级目录；本地工作副本若叫别的名字（例如 pd-repo），用 PD_REPO= 覆盖。
citations:
	@test -d "$(PD_REPO)" || { \
		echo "FAIL citations: 找不到目录 $(PD_REPO)"; \
		echo "  引用锚点核对需要同级克隆 hermes-progressive-disclosure（git clone https://github.com/ohtokaah-sys/hermes-progressive-disclosure）"; \
		echo "  默认先找 ../hermes-progressive-disclosure、其次兼容本地别名 ../pd-repo（两个都不存在就落到这条错误）；布局或目录名不同，用：make citations PD_REPO=/path/to/hermes-progressive-disclosure"; \
		exit 1; }
	@test -f "$(PD_REPO)/tools/check_citations.py" || { \
		echo "FAIL citations: $(PD_REPO) 里没有 tools/check_citations.py，不像目标仓"; \
		echo "  请确认 PD_REPO 指向 hermes-progressive-disclosure 的克隆根（默认 ../hermes-progressive-disclosure）"; \
		exit 1; }
	python3 "$(PD_REPO)/tools/check_citations.py" --repo "$(PD_REPO)"

# 唯一检查入口：`make ci` 一条命令跑完「文档声明 ↔ 仓库实物」三类校验
# （锚点路径、相对链接、章节结构）。
# 依赖：python3（stdlib），无第三方包。
# 跨仓前置（克隆布局不同时用变量覆盖，缺省按同级目录）：
#   QING_PLUGINS  锚点核对的目标仓（默认 ../qing-plugins）
#   PD_REPO       引用锚点核对的目标仓（默认 ../pd-repo）
.PHONY: ci strict anchors links citations

QING_PLUGINS ?= ../qing-plugins
PD_REPO ?= ../pd-repo

# 记账模式（存量走 tools/anchor_grandfather.txt；当前为空，即严格=记账）
ci:
	@test -d "$(QING_PLUGINS)" || { \
		echo "FAIL ci: 找不到锚点目标仓 $(QING_PLUGINS)"; \
		echo "  锚点核对需要同级克隆 qing-plugins；克隆布局不同请用：make ci QING_PLUGINS=/path/to/qing-plugins"; \
		exit 1; }
	python3 tools/ci_checks.py --against "$(QING_PLUGINS)" --grandfather tools/anchor_grandfather.txt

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

# pd-repo 的引用锚点核对（跨仓调用）。单独目标，不进 `make ci`：
# 森林仓单独克隆时 ci 仍能跑仓内三项；citations 需要另一份仓，缺了就给明确 FAIL。
citations:
	@test -f "$(PD_REPO)/tools/check_citations.py" || { \
		echo "FAIL citations: 找不到 $(PD_REPO)/tools/check_citations.py"; \
		echo "  引用锚点核对需要同级克隆 pd-repo；克隆布局不同请用：make citations PD_REPO=/path/to/pd-repo"; \
		exit 1; }
	python3 "$(PD_REPO)/tools/check_citations.py" --repo "$(PD_REPO)"

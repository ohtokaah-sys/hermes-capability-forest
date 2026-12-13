# 唯一检查入口：`make ci` 一条命令跑完「文档声明 ↔ 仓库实物」三类校验。
# 依赖：python3（stdlib），无第三方包。
.PHONY: ci strict anchors links citations

# 记账模式（存量走 tools/anchor_grandfather.txt；当前为空，即严格=记账）
ci:
	python3 tools/ci_checks.py --grandfather tools/anchor_grandfather.txt

# 严格模式：任何缺失即红，不看记账表
strict:
	python3 tools/ci_checks.py

# 单跑某一项，便于定位
anchors:
	python3 tools/check_anchor_paths.py --against ../qing-plugins

links:
	python3 tools/check_repo_links.py

# pd-repo 的引用锚点核对（跨仓调用，需同级目录）
citations:
	python3 ../pd-repo/tools/check_citations.py

#!/usr/bin/env bash
# CM-01 可跑夹具入口：一条命令跑完 accept/reject 用例（只依赖本仓 + python3 标准库）。
# 用法：bash examples/cm01/run.sh     末行固定为 SUMMARY cm01 pass=N fail=M of K
set -u
export PYTHONDONTWRITEBYTECODE=1   # 不让夹具在仓内留下 __pycache__
cd "$(dirname "$0")" || exit 2
exec python3 run.py "$@"

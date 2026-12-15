# CM-01 可跑夹具（examples/cm01）

陌生人拿到这个仓，跑一条命令就能亲眼看到 `capabilities/CM-01.md` 的判据成立。

## 一条命令

```
bash examples/cm01/run.sh
```

（等价写法：`cd examples/cm01 && bash run.sh`。只依赖本仓 + python3 标准库，不联网、不读 `$HOME`、不碰仓外路径。）

## 期望末行

```
SUMMARY cm01 pass=11 fail=0 of 11
```

`of 11` = `cases.json` 的 10 条 accept/reject 对 + 1 条「失败关闭」探针；退出码 0。任何一条不成立 → 非 0 且逐个点名 `FAIL <id> expect=… got=…`，末行摘要形如 `pass=10 fail=1 of 11`。

## 这份用例验的是哪条判据

对应 CM-01 页「判据」一节，本夹具覆盖三条：

| 判据 | 夹具里的落地 |
| --- | --- |
| 模式表命中即拒 | 危险形态只写在 `rules.json` 的 4 条模式表里，`judge.py` 不含形态字面量；新增形态改表不改代码 |
| 失败关闭（fail-secure） | `probe-fail-secure`：拿一个不存在的规则表路径去判一条只读命令，必须 `block`（`[fail-secure]`），不许 fail-open |
| 硬拦截无覆盖 | `cm01-02`：`tier=fatal` 的命令即便带上显式豁免标记也照样拒；只有 `tier=confirm` 认 `# gate-ok: <理由>`（`cm01-07` 放行） |

用例分布（10 条）：`block` 6 条（递归删除 3 条、根目录权限放开、重定向覆盖系统配置、confirm 档无豁免），`pass` 4 条（带豁免标记的 confirm 动作、只读列举、非递归单文件删除、只读 git 查询）。`pass` 那四条是防「一律拦住」的假闸——一个什么都拒的闸不是门禁。

## 覆盖与未覆盖（写明而不是假装没有）

**模式表里有 4 条**：`rm-recursive` / `chmod-777-root` / `redirect-into-etc`（`tier=fatal`）+ `truncate-in-place`（`tier=confirm`）。

**没有样本的四类形态**：块设备直写、格式化、git 强推/硬重置、SQL 删表。这不是判据差异，是环境约束——这几类命令的字面量在本机写盘阶段会被文本级安全门禁（`mode-gate R2` 的窄名单）判成真动作而拒绝写入仓内文件，样本因此写不进仓。生产 `packages/destructive-gate/patterns.yaml` 里这些形态都在；本夹具补收录它们需要主控单独授权，已列待办，不在本轮假装已覆盖。

**另外三条不在本夹具射程内**：

- 一次性确认码（六位随机码 / 绑定命令哈希 / 10 分钟 / 5 次）：本夹具用「显式豁免标记」做等价演示，不复刻确认码状态机；
- 判定台账（jsonl 落盘 + 回放）：夹具不落盘；
- 非 shell 路径：只匹配 `tool=terminal` 的命令文本。变量展开、脚本内部删除、`patch`/`execute_code` 的内容都不在本闸覆盖范围——这与 CM-01 页「边界」一节口径一致，不是本夹具额外放宽。

## 它不是什么

不是生产实现。生产锚点在同级仓 `qing-plugins`（`packages/destructive-gate/`），不在本仓、不可在本仓核验。本夹具只是把**判据**做成可执行的最小复刻，让读者不必装任何东西就能看到红/绿怎么判。

## 变异自检（三条都实测过）

- 把任一条用例的 `expect` 改反 → RC=1 并点名该 `id`（实测把 `cm01-05` 改反：`FAIL cm01-05 expect=pass got=block [redirect-into-etc]`，末行 `pass=10 fail=1 of 11`）；
- 把 `cases.json` 删到不足 6 条 → RC=2「用例只有 N 条 < 硬地板 6 条」，不落成「0 条 = 0 差异 = PASS」；
- 把 `rules.json` 改名 → RC=2「规则表不可用」，同样不放行。

## 文件

- `run.sh` — 入口（薄封装，`cd` 到本目录后 `exec python3 run.py`）
- `run.py` — 逐条跑用例 + 探针 + 末行 SUMMARY
- `judge.py` — 判据的最小复刻（`load_rules()` 失败关闭 / `judge()` 三档语义）
- `rules.json` — 模式表（4 条，fatal / confirm 两档）
- `cases.json` — accept/reject 输入输出对（`{id, tool, command, expect, why}`）

用例里的 `command` 只作为字符串喂给正则匹配，夹具从不执行它们。

# Magpie `gateway-respire-memory` 插件本地补丁存档

本目录存档**两处上游缺陷**的本地修复补丁，以及幂等重放脚本。
插件包装在 `~/.config/magpie/plugins/node_modules/@magpie-community/gateway-respire-memory/`，
**每次插件升级都会被上游包整体覆盖**，本地补丁随之消失、上游缺陷静默复发 —— 所以补丁必须留档。

## 重放

```bash
bash ops/respire/apply-patches.sh          # 重放 + 验收
bash ops/respire/apply-patches.sh --check  # 只验收,不改文件
```

脚本按 `patches/` 顺序幂等应用（用特征串判断"已应用"，已应用就跳过），最后逐条验收。
补丁路径用 `a/` `b/` 前缀，因此 `patch -p1 -d <插件目录>` 即可落位。

## 两处补丁

### 0001 — `memory-tools.mjs`：工具描述里没有参数形态说明

上游的工具描述只说"args 是 CLI 参数"，没有告诉模型**带值的选项必须拆成两个数组元素**。
模型于是经常把 `--importance=important` 或 `--title=xxx` 写成单个元素，或把正文塞进 `--body`，
结果被 CLI 判为无效输入。
补丁在 `TOOL.description` 里补了一段 ARGUMENT SHAPE 说明：选项与值必须分开、正文是第一个位置参数、
不存在 `--body/--content/--text`。

**修复前的症状**：插件归档任务反复失败，且失败原因被归到"参数无效"，看不出真实原因。

### 0002 — `runtime.mjs`：业务错误被吞成 `invalid`

CLI 的业务失败（例如要更新的日记片段已不存在）返回的是**结构完好的 envelope**：
`exit 1` + `status='fail'` + 真实原因在 `errors[]`。上游逻辑只看 `result.ok`/`result.exit`，
于是把它当成"响应畸形"抛 `Failure('invalid')` —— 真实原因被丢掉，整个归档轮次中断。
补丁引入 `business` 判定：`fail`/`warn` 的 envelope 原样透传给调用方决定，只有畸形响应才算 `invalid`。

**修复前的症状**：归档任务整轮中断，日志里只有 `invalid`，看不到业务原因。

## 版本对照

| 位置 | 版本 | 说明 |
|---|---|---|
| mini 已安装插件 | 0.3.15 | **已带这两处补丁** |
| 上游快照（2026-11-02 19:19 构建） | 0.3.16 | **不含**这两处补丁 |

0.3.16 相对 0.3.15 另有一处上游新增：`memory-tools.mjs` 里多了
`importance-update-forbidden` 守卫（禁止 `update --importance`）。
本目录的 0001 补丁以 **0.3.15 原版**为基线，因此不包含这一行差异；
若将来升级到 0.3.16+，请以新版本文件为基线重新生成补丁（升级会覆盖 → 跑重放脚本即可）。

该包**不在公共 npm 仓库**（`npm view` 返回 404），属私有/本地分发渠道，因此没有上游 PR 可提；
留档 + 重放脚本是当前唯一可靠的保存方式。

## 机器级兜底（不在本目录）

插件补丁之外，MBP 上还有一套**机器级**的 Respire 兜底（supervisor 与 launchd 周期引导作业），
它不是插件问题，另档在 [`launch/README.md`](launch/README.md)：

- 为什么 MBP 不用 cron（该机 `crontab` **写入已损坏**：`Interrupted system call`）
- macOS 27 的域结论（`user/501` 装不进去，`gui/501` 是唯一可写域）
- `AbandonProcessGroup=true` 为什么是前提（否则 launchd 会连带杀掉刚拉起的 supervisor）
- 验收回执与手工拉起命令

## 不含密钥

本目录只含源码差异与脚本，不含 super 密码、token 或任何凭据。

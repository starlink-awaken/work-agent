# HOP3/S00 Studio Ops 观测适配独立审查

结论：**CLEAR**。`specCompliance=PASS`（候选代码与 hermetic 范围），`quality=CLEAR`。最终冻结 V3 无未解决的代码审查 finding；本结论不代表两台 Studio 的实机接入或部署验收。

## 审查对象与范围

- 候选根：`/Users/xiamingxing/.codex/worktrees/57eb/work-agent`。
- 完整需求：`/tmp/hop3-studio-ops-adapter-brief.md`。
- 以 `/tmp/hop3-studio-ops-adapter-implementation.md` 的“最终冻结 V3（覆盖前述冻结）”10 文件 manifest 为准，逐件 SHA256 **10/10 匹配**。
- `/tmp/hop3-studio-ops-review.diff` 与当前冻结源码均已核对；`scripts/_bounded_read.py` 是 root 提供的共享依赖，不计入本次作者改动。
- 未改源码、配置、主树、部署或秘密；未真实 SSH/ping/nc/cycle/通知/温控。reviewer `filesModified=["/tmp/hop3-studio-ops-adapter-review.md"]`。

## 需求核对

| 要求 | 结论与源码依据 |
|---|---|
| 逐节点 SSH 配置、旧 IP-only API | PASS。`main.py:83` 与 `collectors/resource_monitor.py:81` 传递节点 user/key；两个 public API 保留默认值；`remote_readings.py:27` 以验证后的 argv 构造固定命令。 |
| 严格 host key、只读命令 | PASS。`remote_readings.py:33` 设置 StrictHostKeyChecking=yes、UpdateHostKeys=no、BatchMode=yes；第 6 行起仅 uname/hostname、Linux proc、Darwin sysctl/vm_stat、df 读取，无 sudo、远端配置写入或任意命令输入。 |
| Darwin/Linux 与指标口径 | PASS。`remote_readings.py:7` 实际 uname 分支；第 17 行起采 Darwin 读数；第 57 行起用实际页头/free/inactive/total 算占比，缺项未知。README 明确 load average 与内存口径，不称系统内存压力。 |
| 空值、截断、非有限/超界值、非零 stdout | PASS。`remote_readings.py:46` 仅接受 system/end 完整协议，按标签独立解析；第 38、72、75 行分别守数值及内存/磁盘关系。`resource_monitor.py:42` 与 `node_observation.py:31` 先拒 SSH 非零，工具 assignment 的非零分支不输出该项伪值。 |
| ICMP 与采集异常三态 | PASS。`node_observation.py:20` 各工具异常独立捕获后继续 SSH；第 33 行仅 TCP 负观察加 SSH 明确网络错误才判本次不可达，UID/auth/hostkey/采集器失败保持 unknown。`main.py:85` 只接受 bool；第 94 行只在双方已知时触发翻转。 |
| DB、summary、UI | PASS。`db/models.py:173` 写 NULL，183 行读回 None；`main.py:166` 统计 unknown，228 行保留节点三态；SwiftBar 第 33 行计未知、49 行显示未知、75 行起不将 null 折成 false，第 92 行起显示 ?。 |
| 静态档案与心跳 | PASS。`db/models.py:112` 静态 upsert 不写 heartbeat，新增 online=NULL；第 168 行只有当前在线正证据更新 heartbeat，unknown/负观察保留上次成功时刻。没有清洗历史数据的扩大改动。 |
| 温控与告警原职责 | PASS（代码/hermetic）。原温控阈值/动作/通知策略未改；unknown 不进入在线温控池；已知在线转离线合同仍保留。 |
| Python3.9、标准库、有界外部调用、依赖闭包 | PASS。新 Python 按 3.9 AST 解析通过；本地外部调用复用 `_bounded_read`；wrapper 固定 `/usr/bin/python3`；新 helper 与仓内入口的导入闭包可达，资源模块绝对路径隔离加载已修复。 |

## 已修复的审查反馈

- ping/nc 超时原本会阻断后续正 SSH 证据：现逐工具捕获；回归覆盖超时后 TCP/SSH 成功。
- 遗留三行 parser 容易接受不完整协议：现严格 system/end，测试夹具同步更新。
- Linux 原来只有手造输出的解析证据：现新增实际执行共享远端命令的全 reader 替身正例与 reader 非零伪 stdout 负例（`tests/test_ops_engine.py:857` 起）。
- `resource_monitor.py` 绝对路径独立加载原报 `ModuleNotFoundError: No module named 'collectors'`：第 22 行补包根，已通过无网络隔离加载复核。
- `health_check.py` 的 `is_node_alive()` 孤立调用有相同依赖遗漏：第 15 行补包根，独立隔离导入后实际调用、四种 mock TCP 返回/异常路径均通过；不再依赖其它模块预先加载包路径。
- 新测试已放在 `unittest.main()` 前；系统 Python 固定、main strict-bool 与 UI 未知计数均已核实。

## 验证证据

独立 reviewer 实跑：

- 最终 manifest：10/10 SHA256 匹配。
- manifest 中所有 Python：`ast.parse(..., feature_version=(3,9))` PASS。
- `/usr/bin/python3 -I -B`、runpy 非 main 入口：`resource_monitor.py` 与 `node_observation.py` 绝对路径隔离导入 PASS；V3 再以各自全新解释器复核 resource/health，health 的 `is_node_alive()` 在全 mock 工具下实际执行，rc0/rc1/rc2/OSError 分别为 True/False/None/None，4/4 PASS。未执行真实采集。
- 同一解释器下纯 parser 边界 **19 项 PASS**：空/未知/截断协议、空 load 不错位、NaN/Inf/负 load、非法内存/磁盘、Darwin 16KiB 正例以及页头/free/inactive 各自缺失仍保留其它字段。首次 reviewer 临时脚本因 format 花括号夹具出错，修正脚本后全通过；没有因此修改源码。
- 冻结后 `git diff --check` PASS。

root 单独提供的 V3 冻结后合并测试证据（reviewer 未重复运行并已读取最终日志尾）：系统 Python3.9，**152 项 PASS / 10.756s / exit0**，包括 Ops73、thermal12、bounded19、module hygiene3、daily coverage45；日志 `/tmp/hop3-studio-ops-final-integration.log`。该轮覆盖 health 孤立调用修复，替代此前 151 项结果。实现报告另有红回归与各阶段日志；温控和 cycle 的日志来自临时状态根及 monkeypatch 假通道。

## 验收边界

当前只能判候选代码与 hermetic 行为。没有真实 Studio 身份、host key/认证、Darwin 当前读数或单位网络回执；没有部署。本仓活跃 LaunchAgent 指向主树且探针会被每轮重读，主树回填可能改变运行行为，**不能称为纯离线文档回填**。共享 helper 的独立修复与部署授权仍由 root 对应工作项掌握。本审查没有批准发布，也未推断历史 DB 的 online/heartbeat 代表当前在线。

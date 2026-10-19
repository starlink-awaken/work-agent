# 原生fleet候选补丁

本目录保存MBP dotfiles隔离工作树的N1审阅产物。源仓基线为`f1e22939987ce92de585748f8b0349e1497fb455`；实际实现位于MBP `~/dotfiles-ops-worktrees/fleet-hardening-20261019`，仅watch、metrics与共享helper三文件。候选内容摘要和剩余门槛见`candidate-manifest.json`。

2026-10-20补充：N2独立审阅发现N1沿用的SSH解析器可能忽略通配Host、Match、Include及解析失败中的代理规则，导致绕过路由审阅而尝试直连。N1冻结产物保留作历史证据，禁止据此切换生产；后续修复及动作门禁单独记录在[N2候选](n2/README.md)。历史离线验收未覆盖这些配置情形。

## 已验证范围

- 默认plan零连接、零legacy缓存写入；显式`--collect`才执行受限SSH。
- maintenance/inventory_only前置跳过，不依赖旧cache；端点去重，每目标至多一次SSH。
- 严格known_hosts、零提示，`-F /dev/null`隔离可执行SSH配置，只解析显式连接数据；需要跳板的路由保留待审。
- 每目标最长15秒；selectors对stdout/stderr各限64KiB；超时后有界回收，不用无界communicate。
- TERM/INT清理同进程组并释放锁；提交前中断保留旧缓存，提交已经开始则延后处理信号，允许完整新配对落盘。主动setsid脱组的进程不跨组追杀，也不能挂住本进程读取管道。
- 共享flock保护watch/metrics；完整临时文件后逐文件原子替换，输出600；已有0755但不可被他人写入的state根可接受，新目录700。
- 拒绝重复YAML键、merge/alias、复杂键和空/超过250项机器表；错误输入零连接，旧缓存保持。
- legacy保持states两列、metrics五列；CPU为load/核数比例，可超过100；reason sidecar保留安全错误分类，失败非零退出。

发布机制是**逐文件原子替换和锁内回滚**。第二次rename失败会恢复旧reason；回滚也失败时保留600恢复副本。断电/进程崩溃仍可能落在两次rename之间，reader必须核`legacy_sha256`，失配时拒绝当前结论并保留上一有效版本。这不是双文件事务，相关reader验收仍属于N3。

root已用独立临时配置/fake SSH核对默认模式、策略/去重、metrics=250、严格参数、重复/空表拒绝、超时、TERM与锁恢复。另将补丁应用到临时冻结基线，三个结果文件SHA均与MBP候选一致。Python3.9语法及shell语法已核对；未向真实舰队执行候选collect。

## 进入切换前的剩余工作

1. N2：动作授权与资产范围，watch/metrics/cmd所有执行入口共同识别inventory_only，修cmd的数据插值面。
2. N3：SwiftBar、dashboard、inventory及metrics等reader处理UNKNOWN/TTL/维护/可选状态，并核验sidecar与legacy摘要。缺数不能回退0。
3. 通知、服务端口探测尚未迁移，候选默认禁用；功能去向和通知对象须明确，不将SSH探活等同业务探活。
4. N4：固定source/install/helper和配置摘要，在一个受控窗口同步显式cron `--collect`参数；保留旧入口和回退资料，避免两个writer并行。
5. 崩溃/恢复及实际单台观测、消费者结果验收通过，再扩展。mini的iCloud旧入口另行迁移。

本轮未改活跃dotfiles脚本、cron、symlink、凭据或业务服务。补丁不含fleet端点配置或consumer秘密原行。阶段状态和正式Task完成仍由原生治理与实际回执确定。

候选不再source旧`clash-scripts.conf`或自动取`REPO_DIR`。helper默认从自身安装根读取fleet.yaml；固定代码安装时需显式绑定已审阅的`--fleet`位置与摘要，以及SSH配置/known_hosts/state根，不能只复制wrapper而遗漏配置。`--ssh-binary`只用于本轮fake SSH验证，实际安装应固定为`/usr/bin/ssh`。

## 检查

本仓`python3 scripts/project_check.py`核候选清单/补丁摘要、三文件完整重建摘要、Python3.9及wrapper语法。它不应用到原生目录、不连接主机；实际切换另按[收敛方案](../../docs/FLEET_CONVERGENCE_PLAN.md)和[兼容审阅](../../docs/FLEET_COMPATIBILITY_REVIEW.md)完成。

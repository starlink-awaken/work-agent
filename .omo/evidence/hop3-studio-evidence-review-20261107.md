# HOP3/S00 Studio 证据独立复核

裁决：CLEAR（两份报告在其 PARTIAL 范围内可作为证据输入；不是 S00 验收通过）。无阻断性发现。仅写本复核文件，未修改输入、源码或业务状态；未联网、SSH、运行 OpsEngine、解包或执行备份恢复。

## 复核证据

- 原生接入报告第 7、23、27 行正确区分本地 UID 解析失败、未知目标状态与历史 is_online=0，没有把 unknown 折成 offline。第 9 行明确 mode=ro、非 immutable 的 WAL 感知只读口径；本复核未重新连接运行库。
- 原生接入报告第 15、19、27 行把来源回执、源码能力与当前数据库分开，未把配置登记、端口、heartbeat 当推理功能或 SSH 身份证据。源码交叉核实：health_check.py:41 只传 IP/key；resource_monitor.py:45-49、120-127 固定 root 和共享 key；scripts/ops_engine/scripts/node_health.sh:13、52 默认 root、读取 Linux /proc；scripts/ops_engine/db/models.py:105-124 的 upsert 更新 heartbeat。静态缺口与当前主树一致。
- 备份报告第 5、9-11、22-24 行只认本机历史配置包，机器归属缺证；摘要一致、成员可读均未被提升为双 Studio 当前数据完整或异机独立恢复。未缺项等于未遗漏：snapshot.py:18-37 是可选存在性白名单；第 39-40 行回执没有逐文件清单。
- 备份报告第 20 行正确处理 bootstrap 软链契约。bootstrap-user.py:21-31 将旧 .local/share 路径链接到 Library 输出根；MBP 本地缺链不能推出远端 Studio 路径 bug。
- 备份报告 JSON source_files 的 8 项 SHA256 与当前主树文件逐项匹配。本复核未重读归档字节流；归档可读、摘要匹配等是输入审计的采样记录，不冒充本复核重跑结果。
- 四份输入均已完整读取，未见原始机器 UUID、令牌、私钥、API key 值或认证配置内容；仅有布尔身份标记、摘要、路径与公开字段名。无重复敏感原始输出。

## 合并交付必须保留的边界

1. 最新用户事实是双 Studio 均在单位；fleet zone=home 是待对账声明，不能覆盖用户事实。新机未到，不能将其写成已部署/已接入；Mini HA 保留、不迁移。本两份专题报告没有声称迁移或新机已上线，但也没有完整重述这两项约束，根报告须显式保留。
2. 本复核针对主树当前源码和历史采样。候选接入修复位于独立 worktree，不能写成主树已经生效。依父任务已核事实，com.localbrain.ops-engine.plist 指向主树 main，且 shell health 每周期读取；将候选回填主树会影响运行入口，不能宣称无运行影响。本复核未独立读取 launchd 注册。
3. source/fixture 测试只能证明静态路径或模拟行为；本输入没有双 Studio 新鲜原生采样、推理或独立恢复执行证据。报告内“未执行/无网络/有界”属于作者操作声明；源码与报告核对不能独立证明完整操作日志。

## 输入冻结摘要（SHA256）

- native-access JSON：be25ccd7752bdf5767999c6cd1f7154f2254ce01504b3025814958ccb9717af6
- native-access Markdown：03f2ec525fafa84f0889e21485f812e13300e0b2133c6cb148ea4d7517c9e67d
- existing-backup JSON：d6cdfc26337e5aba070ac63e4f474251c5b656016cae90aee7ffd8dc0c53738b
- existing-backup Markdown：904bc1e8ee523d08ecbf5d0d988a0e97cc6363aaa2088e9164db891c229f68a3

filesModified=[/tmp/hop3-studio-evidence-review.md]。未运行测试：本任务只读复核，不修改实现；只执行报告/源码读取和摘要核对。

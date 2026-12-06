# Fleet 网络与服务故障快速处置卡

目的：先区分“节点发现、网络路径、DNS、TLS、应用、数据”哪一层故障，再选择经过验证的恢复入口。此卡根据 2026-12-06 的现役读数编写；每次操作仍须先核对当前设备、HostKey、来源主机和最新现场回执。

## 通用处置顺序

1. **保留当前可用会话。** 不先重启、不改路由/DNS/ACL、不拔线；确保至少一条严格 SSH 或现场控制台恢复路径仍开着。
2. **从两个独立观察点读同一目标。** 优先 M4 `unit-mac-03` 与 MBP/M6；记录时间、源主机、目标地址和所用路径。网络样本 `UP`、Tailnet ping 成功、端口监听和 HTTPS 应答是不同证据，不能互相替代。
3. **按层检查。** 先确认接口/默认路由，再分别测 DNS UDP 与 TCP、目标 TCP 端口、严格 TLS、HTTP health/readiness、最后核对返回数据源及新鲜度。不得用 `curl -k`、忽略 HostKey 或猜 IP 来宣布健康。
4. **只执行故障域对应的恢复动作。** 一次只改一个变量；凡会切断管理会话的动作，必须有另一条独立路径或已验证的自动回退。
5. **恢复确认。** 新建 SSH 会话（旧会话仍保留），从实际使用客户端验证 DNS/TLS/业务请求，再观察正式自然采样和告警；记录回切、恢复时长与回执。

## 故障场景表

| 现象 | 判别步骤 | 当前可用动作 | 停止条件与恢复判据 |
|---|---|---|---|
| 单台机器 SSH 不通，但 Tailnet ping 成功 | 从第二观察点读取 MagicDNS/IP；分别验证 TCP/22、LAN/Thunderbolt 路径；确认目标 sshd 监听。ping 只证明 Tailnet 节点路径，不证明 TCP 授权 | `unit-mac-04` 最近一次登录窗口验收证明系统 Tailscale LaunchDaemon 可在无 GUI 登录时恢复 SSH；可用已验证的 LAN/雷电路径交叉诊断。`unit-mac-01` 曾有 Tailnet ping 成功但 TCP/22 仍失败；此前经 M4 Thunderbolt 可达，但该路径依赖 M4 | HostKey 不匹配、无第二恢复路径、或还未确定 ACL/目标过滤原因时停止；不得关闭防火墙、ShieldsUp 或放宽 Tailnet grants 试错。恢复须新建严格 SSH 会话成功，并做最小授权请求验证 |
| A/B 两台 DNS 中一台不可达 | 分别向存活解析器做 UDP/53 与 TCP/53 查询；区分解析器不通与记录指向服务不可用 | 使用仍可达且返回正确记录的解析器；管理 SSH 优先走 Tailnet MagicDNS。保留现有客户端认证与证书校验 | 不能证明存活解析器返回正确记录或 TLS 可信时，不手工写静态 hosts/DNS。恢复须 UDP、TCP 及最终受信服务请求均成功 |
| `ops.remote.svc.unit.internal` 可解析，但 B/9443 服务故障 | 分别测 A/B DNS 与 HTTPS/TLS/health/readiness；查看返回的 source 与 freshness；DNS 双节点并不代表后端双活 | **当前保持人工处置，不自动改 DNS。** 现役记录仍只指向 B；A standby 的证书/数据源和从 B 到 A 的 9443 路径尚未完成同源同鲜度与受信 TLS 验收 | A 的 TLS 仍不受目标客户端信任、B→A TCP/9443 仍超时且丢弃点未定位。出现任一情况停止 DNS/Nginx 切换；恢复前须修复并从真实消费者完成正向、拒绝、故障接管、回切四项验收 |
| 多台单位节点同时失联或都无法访问外网 | 对比 LAN 网关 `192.168.77.1`、跨网 MBP/M6 与 Tailnet；确认是否同一站点/电源/交换机/上游故障域 | 先使用不依赖故障设备的现场控制台或真正独立的 WAN。Tailscale 当前仍依赖站点上游，不能绕过共同网关 | A/B 第二有线口当前无载波、Wi‑Fi 未关联；没有已验收的独立站点出口。没有独立链路/控制台时停止远程路由改动，现场恢复供电、线路或上游后再验证。恢复须从站点外新建连接及业务请求通过 |
| Mac 重启后停在登录窗口，桌面服务掉线 | 分别核对 FileVault 状态、system LaunchDaemon、Tailnet Online、SSH、console/loginwindow，以及用户级 LaunchAgent | 04 已有一次无图形登录的 Tailscale SSH 实测；系统级 daemon 与 GUI/用户服务分开看。只恢复必须的系统管理面，不为救网络而禁用 WindowServer 或盲目重启 | FileVault 预启动锁定、Tailnet/SSH 均不可达或出现新的 panic 时走现场/KVM 恢复；CLI-only 不绕过 FileVault，也不保证 GUI 服务运行。恢复须登录窗口状态下的新 SSH 会话与必要服务健康分别验收 |
| NAS/备份显示 daemon 在线但没有新备份 | 先确认 UGOS 内任务定义、来源、目标 UUID、调度、最近成功回执和日志；再确认目标有新文件及大小/时间 | 当前只知道 `syncbackup_serv` 进程运行；systemd disabled、无 systemd 备份 timer，登记的三个目标目录为空。先查 UGOS 应用/容器任务，不要启 systemd unit 代替应用调度 | 来源、目标盘身份或保留规则不明时不得向目标写入/格式化/改 ACL。恢复须有新成功备份、内容完整性抽查和代表性文件实际还原 |

## 当前验证边界（2026-12-06）

- M4 手动复测 A/B DNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness 均通过；正式五分钟周期尚未接入该探针，不能视为持续监控或故障切换验收。
- A/B 共用 `192.168.77.1`，备用口无 carrier、Wi‑Fi 未关联；同站点外网/网关容错未完成。
- A 是 LAN standby 路径，但目标客户端 TLS 信任、与 B 相同业务数据和 B 对 A 的 TCP/9443 访问未验收；服务名仍只解析到 B。
- 04 的 Model 卷已挂载，卷自动挂载守护做过在线复位验收；原生 oMLX 外盘真实推理和断电冷启动恢复尚未完整验收。
- NAS daemon 在线不等于备份成功；目标目录为空、无 systemd 同步 timer，真实 UGOS 调度路径待查。
- 全舰队账号授权、备用网络与维护验收以 [USER-ACTIONS](../tasks/USER-ACTIONS.md) 为待办唯一入口；现场动作完成后更新该表和中枢蓝图，不在本文另造第二本任务账。

## 禁止的快捷动作

- 不因 ping 成功就改 DNS/ACL 或关闭防火墙；不因 daemon/端口存在就认定服务、备份或模型可用。
- 不把 04 的 Wi‑Fi 切换结果推广到其他机器；不把 Tailnet 当成独立 WAN。
- 不在没有独立恢复路径时改默认路由、网卡优先级、SSH/Tailscale 策略或远程重启。
- 不在来源/目标/备份保留策略未确认时覆盖、清空或格式化数据盘。

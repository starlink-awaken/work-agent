# 舰队网络兜底、账号与各中枢投产验收

### 2026-12-06 12:31 CST 中枢现读续记：云 VPS 网络和账号

MBP 对当前可达 7 台云 VPS 做短超时 SSH 只读取证：每台仅一张在线 `eth0`、一条 IPv4 默认路由；Tailscale 六台未运行、一台 daemon active 但 Tailnet 状态未证实。另有 `tencent-light-01` alias 未解析，保持 unknown。云端兜底需依赖经验证的云控制台/快照、跨区域供应商副本和独立告警，不把 Tailnet 或同一云内虚拟网关算作独立出口。

现有 SSH aliases 全部以 root 登录。五台的有效 sshd 配置读数中，root 公钥登录允许；两台 Tencent Rocky Linux 仍允许密码认证。香港节点本轮超时、`aly` 的 sshd 有效配置读数缺失。因云控制台恢复、具名日常管理员和服务账号消费者尚未验明，不关闭 root SSH、不改密码策略。该风险已经纳入[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1226-cst-云-vps-网络兜底现读)；后续按“恢复台验证 → 具名账号二路验收 → 逐台权限收敛 → 正反向业务验证”实施。

### 2026-12-05 22:34 CST DNS 双端与服务 TLS 当前态

从 MBP 分别向 A `100.111.221.105`、B `100.127.82.84` 发起 UDP 与 TCP DNS 查询，四次都将 `ops.remote.svc.unit.internal` 解析到 B `100.127.82.84`。以系统默认信任库访问 `https://ops.remote.svc.unit.internal:9443/healthz` 时，TLS 校验失败：证书为 self-signed（curl verify 18），HTTP 未建立。当前是双解析器、单后端且 TLS 客户端验收失败；没有进行 `-k` 健康判定，没有修改 DNS/Nginx/证书/ACL。

### 2026-12-05 22:32 CST M4 权威维护快照复核

在正式采集端 `unit-mac-03` 上重新运行 Fleet Ops `maintenance_check.py --summary`，读回 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK`、`snapshot=FRESH`，与 20:08 的维护基线一致。该摘要没有展开逐机待办；在线状态和单机服务检查也不自动转为维护验收。没有修改正式快照或设备配置。

### 2026-12-05 22:28 CST 单位 Mac 无图形登录管理复验与 01 CLI 入口修复

在 04 当前停留 macOS 登录窗口时，从 MBP 严格 SSH 读到 `/dev/console=root`、FileVault Off；`com.tailscale.tailscaled` 为系统 LaunchDaemon，CLI 1.106.4 返回 `BackendState=Running`、`Online=true`。MBP 到 04 Tailnet 地址 `100.106.3.109:22` 成功，证明此时 Tailscale 管理链不依赖图形用户登录。该结果不代替受控重启后的验收，也不证明 oMLX/用户级调度能在登录窗口运行。

单位四台现读到系统级 Tailscale daemon：01/03/04 使用 `com.tailscale.tailscaled` 与 `/var/run/tailscale.brew.sock`（01 CLI 1.106.3、03 的 LaunchDaemon 活跃），02 使用 `sh.brew.tailscale` 与 `/var/run/tailscaled.socket`；02/03/04 的 Tailnet 状态均为 Running/Online，四台 SSH 管理别名均可用，但 01 的 Tailnet TCP/22 例外见下文。四台 `/Applications/Tailscale.app` 均不存在，当前均以无 GUI App 的 Homebrew daemon 形态运行。此为运行态快照，不代表逐台受控重启验收。

01 用户目录的 `~/.local/bin/tailscale` 原来仍调用已不存在的 `/Applications/Tailscale.app/Contents/MacOS/Tailscale`，导致默认 CLI 失效。本轮已备份为 `~/.local/bin/tailscale.pre-headless-20261205`，将入口修为调用 Homebrew CLI 与实际 system daemon socket；shell 语法、版本和在线状态读回通过。未改 daemon、Tailnet 策略、防火墙或 SSH 配置。

01 Tailnet 管理流量仍未恢复：M4 `tag:hub` 到 01 的 Tailscale ping 成功；从 MBP 管理员到 `100.85.78.34` 的 TCP/22、443、445、5900、8000 均超时，而 01 本机确认这些端口均有 listener，Thunderbolt SSH 救援仍正常。MBP/管理源能 ping、节点在线，故问题落在 01 的入站 TCP 数据面而非节点发现或单个 sshd。Tailscale API 显示设备未启用 blocks-incoming，CLI 曾读到 ShieldsUp=false，Application Firewall 显示 sshd 放行，未发现明确 PF TCP drop；早前 pktap 看到 MBP SYN 到达而无 SYN-ACK。02→01 的 TCP/22 超时不能用于放宽策略，因为 `tag:inference` 到 `tag:inference` 当前没有授权，这是预期拒绝。01 的目标侧过滤/网络扩展根因仍未定位；不通过关闭 stealth/firewall 或放宽 ACL 来试错。

### 2026-12-05 19:24 CST 中枢在线面与维护快照刷新

在 M4 原生运维主机重新运行 `maintenance_check.py --summary`：结果仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK`、`snapshot=FRESH`。从 MBP 经 Tailnet SSH 分别复核 A `unit-ops-01`、B `unit-net-01`：两端的 `work-agent-dns-pilot.service` 均 active，UDP/TCP 53 分别绑定自己的 Tailnet IP（A `100.111.221.105`，B `100.127.82.84`）。A 的 `work-agent-lan-standby-https.service` 与 summary origin active，但 9443 仅监听 LAN `192.168.77.31`；B 的 Nginx active，9443 监听 `0.0.0.0`。该读数没有证明 HTTPS 证书可信、业务源健康、或 DNS 会自动把流量切到 A；之前的 TLS 和业务单点问题仍需在切换设计前解决。本轮只读，没有改 DNS、ACL、监听、证书或服务。

### 2026-12-05 19:23 CST 单位 Mac 无头接入现读与自动复电补齐

从 MBP 经现有 Tailnet SSH 读取：`unit-mac-01/02/03` 可达，`unit-mac-04` 超时；当前没有配置 LAN SSH 别名。01/02/03 的交流电 `autorestart` 起初均为 0。01/02 的 sudo 可无交互执行，已分别设置 `pmset -a autorestart 1`，命令后重新读回均为 `AC Power: autorestart 1`；没有调整睡眠策略、网络顺序或重启主机。03 的 sudo 需要现场授权，因此其自动复电设置待现场处理；04 最近一次记录为已设置 1，但本轮无法复验。

启动与 Tailscale 现状：01 运行独立 GUI App，未安装 Homebrew `tailscaled`；02 已有 `/Library/LaunchDaemons/sh.brew.tailscale.plist`，`system/sh.brew.tailscale` active；03 已有 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`，FileVault On；04 当前不可达、不能据旧读数断言仍在线。01/02 FileVault Off。01–03 此刻处于 `xiamingxing` 控制台会话，故没有“登录窗口冷启动仍可管理”的实际验收。无 GUI 的 tailscaled 变体官方定位为经验管理员管理的无人值守安装，支持登录前启动但没有自动更新；安全换变体要求先删除当前 App、清空废纸篓、重启后再安装目标变体。基于该要求，本轮没有远程卸载、安装或重启。现场应先验 02/03 现有 daemon 的登录窗口恢复；01/04 保持 LAN/本地控制台恢复路径后再逐台迁移，并核对原 Tailnet 身份与 ACL。

边界：CLI-only Tailscale 只解决 VPN 客户端不依赖图形登录，不绕过 FileVault 预启动解锁，也不让 Fleet Ops 用户级 LaunchAgent、oMLX GUI 服务自动运行。03/04 FileVault 与系统服务恢复要另行单独验收。参考：[Tailscale macOS 变体说明](https://tailscale.com/docs/concepts/macos-variants)。

### 2026-12-05 19:14 CST 128G Studio 自动复电与单位 Mac Tailscale CLI-only 现场安排

经 M4 `unit-mac-03` 的 LAN SSH 跳转进入 `unit-mac-04` 后，确认 `sudo -n` 可用，执行 `sudo /usr/bin/pmset -a autorestart 1` 并读回 AC `autorestart=1`。此设置仅在断电恢复供电时自动开机，不会修复 WindowServer watchdog panic，也不绕过 FileVault 启动盘解锁。04 当前处于登录窗口、由 M4 SSH 管理；Model 外置 APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载在 `/Volumes/Model`，明确未加密、未锁定。自动挂载和 oMLX 启动是分开的；TimeMachine 未触碰。

单位四台 Mac 的客户端状态重新对照：01 和 04 的 Tailscale GUI App/系统扩展当前在线，CLI-only Homebrew `tailscaled` 二进制与 LaunchDaemon 缺失；02 的 `sh.brew.tailscale`、03 的 `com.tailscale.tailscaled` 系统 LaunchDaemon 已存在，当前由各自系统域运行。01 已读回 AC `autorestart=1`；02/03 先前读数也是 1，04 本轮从 0 改为 1。01/04 的 Tailscale GUI 到 CLI-only 跨变体切换按官方要求必须分阶段：保留 LAN SSH/现场控制台、移除 GUI App 并清空废纸篓、重启后再安装 CLI-only daemon、重新认证并核对原节点/ACL；不预装并启动第二种客户端，不并行切换。FileVault On 的 02/03/04 仍需启动盘解锁；Tailscale CLI-only 不绕过 FileVault。02/03 只做停在登录窗口的冷启动验收。此轮没有重启机器、切换客户端、修改 ACL 或安装包。

参考：[Tailscale macOS variants](https://tailscale.com/docs/concepts/macos-variants)、[Apple FileVault SSH unlock](https://support.apple.com/guide/deployment/dep82064ec40/1/web/1.0)。

### 2026-12-05 19:17 CST 128G Studio Model 盘 UUID 自动挂载守护

在 04 创建 root 所有的 `/usr/local/libexec/work-agent-model-volume-mount.sh` 和 `/Library/LaunchDaemons/com.work-agent.model-volume-mount.plist`。守护按 APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 查盘；若未挂载而盘已出现则调用 `diskutil mount UUID`，若卷已挂载则退出，若盘未出现则等下一轮。`RunAtLoad=true`、`StartInterval=60`，避免外置设备比系统启动晚枚举时漏挂。没有格式化、写模型数据或处理 TimeMachine。

验收：`plutil -lint` 返回 OK；system LaunchDaemon 已 bootstrap；手动 kickstart 后 `runs=3`、`last exit code=0`；脚本 owner/mode 为 `root:wheel 755`，plist 为 `root:wheel 644`；卷仍挂载于 `/Volumes/Model`，UUID 匹配且 `Encrypted=No`、`Locked=No`。下次重启仍需实际验收启动盘解锁后系统守护是否运行、盘是否自动挂载；oMLX 当前 GUI LaunchAgent 尚未迁为无头系统服务，不能宣称模型服务已在登录窗口恢复。

### 2026-12-05 18:48 CST M4 正式采集器会话依赖复核

经 MBP 严格 SSH 只读读取 M4 的 launchd 与状态文件：`/dev/console=xiamingxing`，正式 `com.fleetops.cycle` 仍加载在 `gui/502`，程序为 `/bin/sh .../Project/fleet-ops/tools/cycle.sh`，每 300 秒触发；运行计数 298、最近退出码 0，权威 `state.json` mtime 为 18:46:49 CST。LaunchAgent 报 `state=not running`、`active count=0` 是周期任务空闲时的状态，与新鲜快照相符，不能误判成停止。由于当前用户仍登录，登录窗口下的行为尚未实测；system domain 的无头采集也尚未部署。Fleet Ops 本地已有改动将该 job 标为 user domain，并注明无 sudo 时暂挂用户 LaunchAgent、系统级守护待交互 sudo。继续实施时必须先做单写入方迁移：准备系统 LaunchDaemon 和回滚、取得管理员交互认证、停用原 LaunchAgent 后再启用唯一的系统写入方，最后在登录窗口观察至少两个 300 秒周期、比对快照时间戳和最近作业结果；不得同时启动两个 collector。此轮未改调度或采集配置。

### 2026-12-05 18:47 CST A/B 服务入口与 128G Studio 存储目标复验

从 MBP 重新进行限时只读检查：A `unit-ops-01`、B `unit-net-01` Tailnet ping 均成功，当前都是经公网地址直连；A/B DNS 对 `ops.remote.svc.unit.internal` 的 UDP 与 TCP 查询均返回 B `100.127.82.84`，MBP 原生解析一致。B `:9443/healthz` 的标准 HTTPS 请求仍因自签证书失败（curl verify 60），故目前双解析器不提供业务接管，且 HTTPS 信任链未通过；没有用跳过证书验证结果冒充客户端验收，也未改证书、DNS、Nginx 或 ACL。

同一时段严格 SSH 只读检查 128G Studio：Model 卷仍以 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载在 `/Volumes/Model`，APFS、PCIe、SMART `Verified`，已用约 982.2 GB、可用约 1.07 TB。`tmutil destinationinfo` 明确返回 `No destinations configured`，故虽有 `/Volumes/TimeMachine` 卷但仍没有 Time Machine 目标/首备。`pmset -g custom` 中 `autorestart=0`，断电复电自动开机未启用。Model 盘已在目标 Studio，不需要再做介质搬迁；后续只做 oMLX 无头启动/授权与真实推理验收。未写盘、未添加备份目标、未改电源设置。

### 2026-12-05 18:44 CST M4 权威维护快照复核与宿主作用域区分

经严格 SSH 在正式采集端 `unit-mac-03` 上运行 Fleet Ops `maintenance_check.py --summary`，权威结果为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。MBP 本地同一命令报告 `PENDING=38`、所有维护回执缺失；这是本机状态目录的读数，不能替代 M4 正式采集端，也不能与其合并。当前有效证据仍表明大量节点的维护验收未完成，即使网络样本在线也不提升节点验收状态。本轮未修改远端配置、账号、策略、DNS、存储或调度。

### 2026-12-05 18:39 CST 四台单位 Mac 与 128G Studio 复核

MBP 当前 Tailscale 状态显示 `unit-mac-03`（M4）与 `unit-mac-04`（128G Studio）在线。严格 SSH 复核四台：01/04 仍装有 `/Applications/Tailscale.app`；02/03 没有 GUI App，分别有系统 LaunchDaemon `sh.brew.tailscale`、`com.tailscale.tailscaled`。02/03 的守护进程当前运行，但 `/dev/console` 都是 `xiamingxing`，尚未完成停在登录窗口的冷启动验收；01/04 同样处于用户会话。四台 FileVault 为 01 Off、02/03/04 On。故目前只有 02/03 已具备 CLI-only 的启动形态，01/04 尚未切换；FileVault 解锁和 Tailscale 启动是两件事。

04 这次已可管理。只读实测 `/Volumes/Model` 与 `/Volumes/TimeMachine` 均挂载；Model UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`，容量 1.9 TiB、已用 915 GiB，`/Volumes/Model/models` 下有 7 个一级目录。`com.local.work-agent.studio-omlx` 在 `gui/501` 加载，oMLX 进程存在，回环 `/health` 返回 200，匿名 `/v1/models` 返回 401。证明盘、进程与鉴权入口在线，不证明已加载模型或真实推理；TimeMachine 卷挂载不证明已登记备份任务或已完成首备。FileVault 为 On，`pmset -g custom` 显示 `autorestart 0`，即断电复电自动开机目前未启用。没有改 Mac 配置、访问密钥、卸载 App 或触发重启。

现场按单机维护顺序推进：先对 02、03 分别做停在登录窗口的冷启动验收，不重复安装 CLI daemon；再为 01、04 各自保留有线/LAN SSH 恢复通道、完成 Tailscale 官方 CLI-only 变体切换并用新认证验证，避免同时切换。04 的 FileVault 保持开启；检查并经管理员认证启用 `autorestart` 后，再分别验证开机网络恢复、Model/oMLX 健康、TimeMachine 目标配置与首备状态。01/04 CLI 变体切换及 `autorestart` 尚未应用。

### 2026-12-05 17:49 CST MBP 尾网实际路径与 SSH 管理面复测

从 MBP 运行 Tailscale 原生 `netcheck`：backend 为 Running，UDP、IPv4、IPv6 均可用，最近 DERP 为北京 `bjc`；本地网关通过 UPnP、NAT-PMP、PCP 提供映射。初始 `tailscale ping --c 2` 显示 A `unit-ops-01` 从 `DERP(bjc)` 转为直连，B `unit-net-01` 与 M4 `unit-mac-03` 直接返回直连；NAS `unit-nas-01` 与 i9 `unit-node-04` 的两次探测均为 DERP，因此再对这两台扩大到最多 10 次复测。追加复测中 NAS 和 i9 也均由 `DERP(bjc)` 起始并在第二个响应切换为直连。随后对 NAS 与 i9 的严格主机密钥、非交互 SSH 均成功，分别确认主机名 `DH4300PLUS-F517`、`unit-node-04`。

这证明 MBP 当前有跨站尾网管理通道，已测 A/B/M4/NAS/i9 均可建立 P2P 直连，部分初始握手通过北京 DERP；但不说明服务数据面吞吐或单位 LAN/路由器 WAN 已具备切换。单次 `netcheck` 的 NAT 映射结果更不能代替拔 WAN、拔线、回切演练。若 P2P 建链失败，DERP 是兜底路径；但实际使用非北京 DERP 的回退仍需故障演练验证。本轮无配置变更。

### 2026-12-05 17:45 CST 最新 Fleet 维护快照与 04 SSH 交叉检查

从 MBP 通过严格 SSH 在 M4 `unit-mac-03` 运行正式 `tools/maintenance_check.py`：样本快照年龄约 35 秒，汇总 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。本轮 A/B、i9、NAS、三台 PVE、bot 池及多数其他已登记节点的网络样本为 `UP`；这只表示当前采集网络样本，不等于其所有加固/账号/恢复验收均已 PASS。MBP 本机 Tailscale backend 为 `Running`、self 在线，当前看到 22 个在线 peer。`unit-mac-04` 仍 `NO_ACCESS`。再从 MBP 直连其 Tailscale 地址 `100.73.85.45:22`，SSH 在 6 秒连接超时；所以此刻不能远程修复 04 的 FileVault 后启动可达性、账号/SSH、Model/oMLX 或 Time Machine。需现场确认电源/屏幕锁定状态与网络，再建立恢复路径。

### 2026-12-05 16:08 CST 网络与中枢在线面复核

从 MBP 以严格 SSH 只读检查，`unit-ops-01`（A）、`unit-net-01`（B）、`unit-node-04`（i9）、`unit-nas-01` 与 `unit-hv-01..04` 均可达；128G Studio `unit-mac-04` 仍不可达。Fleet Ops 正式维护检查 fresh 汇总为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，不是全舰队验收通过。A/B 上已确认主口 `enp171s0` 有载波并走同一默认网关 `192.168.77.1`；备用口 `enp170s0` 都是 no-carrier，当前不构成物理链路容错。i9 的 `enp3s0` DHCP 正常，`wlo1` 仍 DOWN；它有线恢复已证实，无线备用未接入。

DNS 以 MBP 分别直查 A `100.111.221.105`、B `100.127.82.84` 均把 `ops.remote.svc.unit.internal` 指向 B。B 的 HTTPS `/healthz` 在跳过验证时为 200，但该客户端 curl 不信任其自签证书（verify code 18）；B 的 DNS 答复和 Nginx 因此不能记作“受信 TLS + 自动故障转移”。A 的 standby HTTPS 只监听 LAN `192.168.77.31:9443`，未发现 Tailnet `:9443` 监听。A/B 服务存活、DNS 正反向检查历史通过，不等于链路故障时的端到端服务高可用。没有改生产 DNS、Nginx、路由、ACL 或接口配置。

存储中枢在线面：PVE `unit-hv-02` 的 `pvesm status` 所列存储当前均为 active；NAS 的管理网口与 Tailnet 在线，但本次 `df` 只读结果没有展示业务数据卷，不能据此验收 NAS 数据面、复制或恢复。128G Studio 的 Model 盘挂载与 oMLX ready 仅有 15:20–15:32 的历史读数；因 04 当前离线，本轮不把历史状态写成现在正常，也不卸盘、不迁移权重。记忆/任务中枢可达性只证明 A、B、M6 节点可连；不能替代数据新鲜度、定时采集完整性、告警送达和恢复演练。账号分组已有初步基线（PVE 具名只读审计账号完成边界验证；A/B `ops` 可 sudo；i9 `ops` 已于 14:27 加入 `sudo` 组并通过 `visudo`/权限查询，仍待新会话交互验证；NAS 提权未由日常账号证实），仍需统一身份角色表、服务账号清单、密钥轮换/撤销与逐机授权验收，不从当前无特权会话对 NAS 追加 sudo。

当前可继续做的是不依赖 04 的文档/清单治理、在线节点只读核验，以及在保持双路径的前提下准备可审查的修复包。需周一现场的事项：检查 04 屏幕/电源与 FileVault 解锁，获取可信 SSH；确认 A/B 第二网口的交换机端口并接线后再演练 active-backup；i9/NAS 的本地提权入口；NAS 数据卷实际挂载和备份恢复抽查。所有生产网络切换均须先证明回滚路径，不在本轮贸然触发。

### 2026-12-05 16:16 CST 节点类型标签权威清单复核

从单位 M4 的 Fleet Ops 权威副本读取 `inventory/hosts.toml`（HEAD `7c62d4d`，37 个 host 条目、67 个 endpoint）：37/37 均声明至少一个 `node_types`，类型多选并存，分布为 `compute=13`、`network=10`、`bot=10`、`app=10`、`ops=7`、`storage=7`、`memory=1`。因此“为每台机器设计/登记节点类型”的基础台账已经具备；它不等于逐机部署验收完成，也不等于 Tailscale ACL 的权限组。当前唯一 `memory` 类型挂在 `studio-01`（物理访问名 `unit-mac-01`）；本轮只确认字段归属，尚未裁定它是否符合现在的数据/记忆中枢职责。资产标签、Tailscale `tag:*`、人员 `group:*`、OS 本地组、服务运行身份是五个独立面，不可因名字相似而继承权限。需在 Fleet Ops 原仓确认这个标签的语义和未来两个中枢/数据记忆职责后再改权威清单，避免在 work-agent 复制第二份资产表。

### 2026-12-05 16:20 CST Tailnet 管理面与账号例外复核

通过 A（`unit-ops-01`）上既有的受限只读观察器调用 Tailscale 官方 API；ACL 原始策略在读取前后 ETag 与 SHA-256 均为 `baac6e2a…8283b037`，确认未写入策略。现役设备 28 台，其中 25 台有设备 Tag；Tailnet `groups` 为空；Tailscale Services 发布数为 0。观察凭据不含 `users:read`，官方用户清单端点返回 404，因此目前不能据此建立或核验人员组成员关系。现役策略较 12 月 4 日候选已变化，旧候选不再适用；不得直接套用旧 ACL 草案。

设备摘要中 25 台已打 Tag 的节点均关闭 Key Expiry。三台未关闭者为近期活跃且未打 Tag 的 `mbp`、近期活跃的 `mbp-5-rex`（`tag:client-limited`），以及自 2026-11-04 起未见的旧 `localhost` 身份。此结果仅用于账号/设备归属复核；不自动关闭 Key Expiry、不删除设备、不改 Tag，避免影响个人设备或误删旧身份。周一先确认 `localhost` 是否可退役、`mbp` 与 `mbp-5-rex` 的设备所有者及预期续期策略，再逐项更新。

现阶段可安全继续的是设计并校验新版 ACL 的 allow/deny 矩阵、整理服务清单与账号职责映射；要落地人员 `group:*` 必须先拿到用户名册读取权限或由管理台导出成员映射。所有策略写入须以现役 ETag 为前置条件，先验证候选并保留回滚版本。本次 API 读取和 `/validate` 未改变现役策略。

账号目标分层（只作授权模型，不宣称已经创建）：

| 身份层 | 建议名称/边界 | 可授权内容 | 当前状态 |
|---|---|---|---|
| 人员组 | `group:fleet-admins` | 极少数具名管理人；仅批准的管理目标，保留 break-glass 并启用 MFA | 官方 roster 目前不可读，未配置/验收 |
| 人员组 | `group:fleet-operators` | SSH 到明确管理节点、登记的维护 API；无全局 ACL/设备删除权 | 未配置；需逐人映射和端口矩阵 |
| 人员组 | `group:fleet-auditors` | 只读仪表/API；PVE 已有 `xiamingxing-audit@pve` 的 `Sys.Audit` 作为单独授权面 | PVE 三台既有 HTTPS 边界已验；Tailnet 人员组未配置 |
| 人员组 | `group:fleet-users` | 只访问明确批准的业务入口；不访问 SSH、PVE、DNS 管理与备份端口 | 未配置；需逐人映射和业务清单 |
| 设备身份 | 现有机器 `tag:*` | 按职责授予节点到节点所需的最小端口；标签所有权由受限 `tagOwners` 控制 | 25/28 台已打 Tag；须重建矩阵后再审策略 |
| 服务身份 | 每服务独立 Unix 用户/容器 UID 与凭据 | 仅服务自己的数据、端口和凭据；禁止共享人类登录/跨服务密钥 | 逐服务盘点及权限验收未完成 |
| 本地人员账号 | 管理员个人账号 + 无 sudo 运维账号；sudo 分组按任务授权 | 主机本地提权，不继承 Tailnet Tag | A/B、PVE 部分已核验；i9 新会话、NAS、04 仍需验 |

命名同名不意味着权限继承：`fleet-ops node_types` 是资产分类，`tag:*` 是设备身份，`group:*` 是人员身份，OS 组决定本机提权，服务 UID 决定进程访问；需在各自权威清单登记并各自验收。当前 28 台设备都关联同一个 Tailnet 用户身份，把这个用户加入多个组会累加 Grants，不能借此隔离管理员、运维、审计和普通用户；需先确定是否建立独立管理身份或有可靠的设备姿态区分。执行前先获取 roster 和每人职责，产出「人 → 组 → 设备/服务 → 端口/动作」明细及拒绝测试，再变更策略。

### 2026-12-05 16:28 CST A/B 与家庭 M6 在线链路复测

从 MBP 对 A `unit-ops-01`、B `unit-net-01` 做严格 SSH 只读复核：两台均在线，主口 `enp171s0` UP，备用 `enp170s0` DOWN，Wi-Fi `wlo1` DOWN；默认路由都走 `192.168.77.1`。因此当前跨站管理可用，但没有新增物理链路或上游路径容错。同一时段 M4 正式维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、库存 `OK`、snapshot `FRESH`；04 SSH `NO_ACCESS`。M6 `mini-home-01` Tailscale BackendState 为 `Running` 且 Online=true；本次 M6 客户端版本 `1.106.3` 与尾网控制端 `1.104.7` 不同，仅记版本差异，不代表服务故障。

A/B 的官方 DNS 端点本轮都继续把 `ops.remote.svc.unit.internal` 解析到 B 的 `100.127.82.84`。B 的 CoreDNS、Nginx 和 tailscaled 均 active，TCP `:9443` 监听在 `0.0.0.0`；MBP 对该 HTTPS 端点验证失败，OpenSSL verify code 18（自签证书），因此目前不能把标准客户端 HTTPS 记为健康。A 的 DNS 与 LAN 备用服务 active：`work-agent-tailnet-observer.timer` active；其 oneshot service 上次成功退出为正常行为，不是守护进程故障。`work-agent-lan-standby-https.service` active，实际 Nginx master 独立运行且仅监听 `192.168.77.31:9443`；`nginx.service` 本身被 mask，不能误操作为启用通用 Nginx。该 A 入口仍不可被远端 Tailnet 客户端接管，DNS 也未指向 A。

128G Studio `unit-mac-04` 本轮从 MBP Tailnet SSH 仍超时。没有尝试重启、改 A/B 服务或修改 DNS/ACL。当前最近可验证的故障边界仍是：B 证书信任不通过、A 备用 HTTPS 只限 LAN、A/B spare NIC 无载波、04 失联。修复顺序应先拿到 B 受信证书方案与 A Tailnet 入口的审查候选，再依次验证远程访问和回滚；网线与 04 留到现场窗口。

### 2026-12-05 16:31 CST NAS 存储与备份服务在线面复核

从 MBP SSH 只读连接 NAS `DH4300PLUS-F517`（Tailnet `unit-nas-01` / `100.78.228.91`），本机 Tailscale 视图为 direct 且 ping 成功。UGOS 主数据卷 `/volume1` 已挂载 Btrfs，约 10.87 TiB，`df` 已用约 41 GiB、可用约 10.83 TiB；`/proc/mdstat` 显示四块 3.6 TB 盘组成 RAID5，`[4/4] [UUUU]`。另有 12.7 TiB RTL9201 USB ext4 盘挂载在 `/mnt/@usb/sda`，本次可读到的根目录只有 `@tmp`、`.write_test`、`lost+found`。这证明数据卷与阵列当前在线，但不证明有有效备份集或已成功恢复。

UGOS 的 Samba、NFS 和 `syncbackup_serv` 进程均 active；其 systemd 单元 `syncbackup_serv.service` 显示 disabled，且 Tailscale 实际 daemon 由 UGOS 单独以 `/tmp/tailscaled.sock` 运行、不是通用 `tailscaled.service`。服务当前在线与开机恢复/备份任务调度仍需分别核实。没有写入、格式化或重启 NAS，也没有创建备份目录。后续需先在 UGOS UI 确认 USB 盘角色、备份源/范围、保留策略和调度，再做一份受控样本的完整恢复验收。

16:32 CST 对 systemd 单元定义和调度器再做只读复核：`syncbackup_serv.service` 是 UGOS 的同步备份服务端组件（依赖存储、Nginx、总线与任务管理服务），当前进程在线而通用 systemd 单元为 disabled；系统可见 timers 仅有 `dpkg-db-backup.timer`，没有可归属于用户数据备份的 timer。该证据不足以断言 UGOS UI 内部没有计划任务，但足以说明不能把该 daemon 当成已运行的备份作业。没有启用 systemd 单元或改 UGOS 配置。下次现场操作先在 UGOS 的备份/同步页面识别任务、源、目标、保留周期和最近成功回执，再决定 USB 盘用途；若页面没有任务，先建受控小样本任务并完成恢复抽查。

### 2026-12-05 16:31 CST M4 调度器当前运行域复核

MBP 经严格 SSH 在 M4 `unit-mac-03` 查询 `launchctl`：`com.fleetops.cycle` 已加载在 `gui/502`，文件位于用户 `~/Library/LaunchAgents/com.fleetops.cycle.plist`，上次退出码 0、累计 274 次运行；`~/.local/state/fleet-ops/state.json` 修改时间为 16:31:09 CST。该快照说明当前调度链正常产出新鲜数据，但其运行域确实依赖用户图形会话，机器重启停在登录窗口时不能保证继续执行。没有退出用户会话、停止/重载任务或切换 launchd 域；迁移验收需要安排不打断现役工作并能确认登录窗口状态的维护时段。

### 2026-12-05 16:32 CST 尾网观察器新鲜快照

A 上既有受限观察器于 16:30:06 CST 成功写入 `latest.json`，有效期到 17:00:06 CST。快照计数为 28 台授权、25 台在线、25 条 grants、0 条已发布 Services、0 个 Apps 连接器定义、1 条 split-DNS 路由；ACL、设备、服务与 DNS 均标记 `unchanged`。策略内容摘要与上次快照的 ETag 摘要表示不同字段/摘要口径，不能直接互比；本次以观察器的四项 `unchanged` 判定及本地策略摘要为准。无策略写入。人员 roster 的 `users:read` 仍不在凭据权限内，因此不能创建或验证个人组。该快照确认继续执行网络中枢规划的现役基线，不证明 ACL 最小权限或服务故障切换已经完成。

16:34 CST 再尝试通过当前浏览器控制通道查看 Tailnet 管理台：Chrome 应用正在运行，但浏览器枚举为空且报告 `browser access host is unavailable`。因此这不是“管理后台未登录”的证据，而是本会话无法读取页面；本轮也没有创建、扩权或删除任何身份。若周一浏览器控制通道仍不可用，可由管理员从 Tailnet 管理台导出脱敏后的成员/组映射，或为现有只读观察器单独授予 `users:read` 后重新核验；不要共享 API 密钥。

### 2026-12-05 16:41 CST 继续接续前的在线状态复核

MBP 限时 SSH 复查 `unit-mac-04` 仍超时；从 M4 `unit-mac-03` 的 Tailscale peer 视图也确认 04 `Online=false`，`LastSeen=2026-12-05T07:30:00Z`（15:30 CST），Tailnet 地址仍为 `100.73.85.45`。同一时点 M4 上正式 `maintenance_check.py --summary` 仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK snapshot=FRESH`。此结果更新了离线节点的最近在线时刻，但没有改变恢复路径：04 的现场解锁/上电或网络恢复仍是继续检查 Model/oMLX 与无头启动的前置条件。

### 2026-12-05 16:44 CST 核心 Linux 与 PVE 账号权限实读

从 MBP 以现有固定 SSH 身份只读核验 A、B、i9 和四台 PVE。A/B/i9 的 Linux `ops` 均在本机 `sudo` 组；但有效权限明显不同：A 的 `/etc/sudoers.d/ops` 明确为 `ops ALL=(ALL) NOPASSWD:ALL`（文件 `440 root:root`，`visudo -c` parsed OK），B 对 `ops` 的非交互授权检查要求交互认证，i9 允许完整 sudo 命令。该差异需进入账号标准：A 是当前确认的免密全权例外。虽然 A 提供现成 `work-agent-a-sudo-console` 15 分钟回退机制，既有 `tasks/USER-ACTIONS.md` 要求在 A 本机/KVM 控制台执行并人工确认，本轮没有远程移除规则或改变 sudoers。

四台 PVE 当前均有启用的 `xiamingxing-audit@pve`，`fleet-auditors` 组成员一致；自定义 `FleetNodeObserver` 在四节点都只有 `Sys.Audit`，分别限于 `/nodes/285h-01`、`/nodes/exec-host-01`、`/nodes/unit-hv-03`、`/nodes/unit-hv-04` 且 `propagate=0`。这确认 PVE 节点审计身份已按节点最小权限落地，不应把它等同于 Tailnet 人员组或主机 root。除 A 免密 sudo 外，本轮无账号/权限改动。

### 2026-12-05 16:45 CST Bot 运维账号与 worker 运行身份复核

MBP 对 bot-01…08 做只读 SSH 检查：只有 bot-01 存在 `ops`（已在 `sudo` 组）；bot-02…08 均无 `ops` 账号，系统 `sudo` 组为空。`worker.service` 在 bot-01/02/03/04/06 为 loaded+active 且 `User=root`；bot-05/07/08 该 unit 不存在。当前 Bot 运维访问仍依赖既有 root SSH，单机 ops 试点尚未扩展；worker 的 root 运行边界也未改变。没有新增账号/密钥、修改 sudo 或触碰 worker unit。后续须先完成每台恢复入口与独立运维身份设计，再进行非特权 worker 影子切换和逐台验收，不能把“ops 缺失”用批量加入全权 sudo 作为默认修法。

### 2026-12-05 16:48 CST i9 Wi-Fi 备用链路重验

MBP 当前无法经单位 LAN `192.168.77.0/24` 到达 i9：候选 `start-trial.command --preflight` 的 SSH 前置在 `192.168.77.215:22` 超时，脚本未继续应用。之后通过 i9 现有 Tailnet root SSH 做只读核验：`enp3s0` 仍 UP，DHCP 默认路由经 `192.168.77.1`、metric 100；`wlo1` 存在但 DOWN；`/run/work-agent-i9-wifi` 目录/定时回退均不存在。MBP 本地有用户填写的 3 个 Wi-Fi profile 文件，权限为 `600`；未读取或输出任何 SSID/口令。说明试点候选与凭据都在，但实时环境不满足包内规定的“MBP 单位有线 root 控制终端”条件。保持有线 SSH 不受影响，没有启用 Wi-Fi、写 Netplan 或发起断线；待 MBP 回到单位 LAN 后先重跑预检，再接入已确认的独立上游进行有界试点和回退演练。

## 2026 年 12 月 2 日已实测

- i9 装回 2TB 后启动原 512GB 系统。主板网口编号由 `enp2s0` 变成 `enp3s0` 后，按永久 MAC 匹配的 Netplan 仍启用 DHCP。MBP 有线 SSH、家庭 M6 到 i9 的 Tailnet SSH，以及 Tailnet 上的 worker 健康端点均通过。目前 DHCP 地址为 `192.168.77.215`，worker 监听 Tailnet。无线驱动与扫描通过，备用网络尚待接入和断线演练。
- 运维节点 A（`unit-ops-01`）的两条有线配置按各自 MAC 匹配。隔离生成配置时逐项比较了地址、DNS 与路由。应用后 MBP 有线 SSH、M6 Tailnet SSH，以及 A 权威 DNS UDP/TCP 都通过。原配置在 A 已备份，并复制到 MBP 私有回执目录核对 SHA-256。
- i9 未安装 LXD 实例服务，安装套接字累计接入为零。已停用该套接字并撤销 `ops` 的 `lxd` 组资格。新的有线与 Tailnet 公钥会话、worker 服务、密码认证设置及 HTTP 健康检查均已复核。备份保留了精确回滚方式。
- A 与 B 的 Tailnet DNS 都答复远端服务域，但都返回 B 的地址。MBP 用系统解析和已登记证书验证了 B 的 `/healthz`、`/readyz`、`/ops/summary`，摘要源是 M6 且样本新鲜。
- B 的 HTTPS 入口之外，MBP 已通过严格 SSH 直连家庭 M6，执行现有 Fleet Ops 检查并取得新鲜状态。这条路径可手工查状态。A、B、三台 285H 以及 UM870 当前都只有一路物理有线链路在线，且默认路由共用单位网关。
- MBP 已启用 `fleet-ops-summary`。默认查 B 的固定域名、证书及数据时效，连接故障、超时或 HTTP 5xx 时自动从既有 SSH 入口查 M6。`fleet-ops-summary --direct` 可从一开始走 M6。在仅阻断测试进程访问 9443 的实机演练中，新 SSH 查询返回 38 个资产的维护汇总。错误证书不触发回退。
- MBP 现役 HawkUI 的服务健康区已启用 B HTTPS、A 固定主机密钥 SSH、M6 固定主机密钥 SSH 的顺序回退。隔离阻断 B 后，真实 A 摘要通过 API 和浏览器验证。再在测试进程中模拟 A 不可达，浏览器显示 M6 的三个真实服务探针。证书错误终止回退，B 的有效 503 诊断保留。现役发布后确认主入口正常，本机只监听回环。B 域名对其他客户端的自动接管仍待验收。
- M6 05:20 现有定时归档通过。扩充 A 的有线备份后，于 17:48 手动触发同一个正式任务，A 为 144 项、B 为 24 项，运行态归档也通过。将 M6 正式归档中的有线副本传回 A 的隔离目录执行 Netplan 生成，输出规则逐文件一致。扩充后的下一次 05:20 自然触发仍需核验。
- A 的 systemd 路径服务已启用，实际触发后导出文件更新，现役 Netplan 哈希保持一致。导出只接受审核过的有线字段，拒绝无线与未知字段。失败时保留最近一次有效副本，恢复前要核对源与导出时间及恢复版本。完整 Netplan 源文件继续排除在 M6 归档之外。
- A 的 Tailnet 只读观察器 17:00 自然运行退出 1。17:15:01 再次由原定时器触发，17:15:06 正常退出，未更换凭据或写入 Tailnet 策略。
- 18:00 自然触发再次遇到外部 API 传输失败。A 原有定时器仍启用，新增的 systemd 配置在失败 30 秒后重试，每五分钟最多启动两次。隔离单元验证首轮失败后由 systemd 自动恢复。实际观察器 18:06 手动运行通过，18:15 原定时器自然触发也通过。M6 正式备份在 18:09 手动触发后包含重试配置和有线恢复副本，A 145 项、B 24 项，两项文件校验一致。
- B 已有可登录的有线主口，第二个有线口无载波。B 的管理员操作当前需要本地密码认证。当前尚未证明 B 的有线配置能跨 PCI 枚举变化继续匹配。
- i9 恢复包仅识别其系统卷 UUID 和主机名，具备只读预检、精确备份、系统 Netplan 生成校验和应用失败回退。MBP 与家庭 M6 均有校验通过的独立副本，实体 U 盘恢复演练仍待实测。
- i9 机箱装回后，从 MBP LAN 和家庭 M6 Tailnet 再次建立新的固定主机密钥 SSH 会话。worker 返回 HTTP 200。现役板载网卡 `enp3s0` 由 MAC 匹配的规则管理，速率为 1 Gbps，`ssh.socket` 和 `tailscaled` 均启用并运行。
- 在 i9 用现役 Netplan 和虚构热点内容隔离生成无线候选。本机 Netplan 的 networkd 后端在生成时拒绝 Wi‑Fi 条目内的 MAC `match`，以 `wlo1` 生成 WPA 服务和 DHCPv4 规则成功。有线生成规则哈希一致。独立 Linux 网络命名空间内，主路由 metric 为 100，备用为 700。启用该命名空间的 `ignore_routes_with_linkdown` 后，模拟拔线及回切通过。两口都有载波且网关无响应时，路由仍选择主口。生产命名空间的全局同名参数为 0，实际切换须用 networkd 管理 DHCP 并现场演练确认。
- A、B 两台现役 CoreDNS 的运维服务域仅授权 MBP 与家庭 M6。两台授权客户端通过原生系统解析，i9 直查 A、B 及 Tailscale 代理得到 `REFUSED` 和 EDE `Blocked`，i9 的 MagicDNS 正常。保留运维服务域的角色边界。备用 Wi‑Fi 验收时用 i9 的 MagicDNS 与实际 Tailnet 业务验证，运维域的正向检查在已授权管理端执行。

## 舰队链路筛查

M6 清单有 38 个资产。17:44 的采样覆盖 36 个，32 个在线、3 个离线、1 个跳过。未采样的是未注册的 `muse` 和待部署的 `lab-gw-01`。这轮核对了 22 台单位在线设备的接口或路由，详见现场回执。

| 设备 | 实测链路与待验场景 |
|---|---|
| i9 | 有线与 Tailnet 管理入口均通过。无线硬件可识别，尚未接入用户管理的独立备用网络 |
| A、B 和三台 285H | 每台只有一路在线有线，各有另一个物理网口。备用口接好后逐台验线缆、交换机和回切 |
| UM870、8 台 bot、单位 NAS | 每台当前只观测到一个物理网口。盘池和生产负载应先验证替代管理路径，再安排故障演练 |
| 两台虚机 | 每台可见一张 virtio 网卡。上游容错应优先验证宿主网桥和物理出口 |
| 四台单位 Mac | 从各自 Wi-Fi 接口到 Tailscale 控制面 HTTPS 均返回 302。Mac 03 的无线首跳为 `192.168.177.1`，另三台为 `192.168.40.254`。需验证隔离上游和新会话能否实际切换 |

单位侧已核对设备的主 IPv4 网关都是 `192.168.77.1`。同路由器的第二根网线可以覆盖局部链路故障。站点网关和共同上游故障另需跨出口验证。

## 复用现有权威

| 职责 | 现有入口 | 投产标准 |
|---|---|---|
| 网络和服务入口 | 单位飞鱼星作为站点网关，B 负责现有网络服务，A 与 B 提供授权的分域 DNS | 验证线缆、交换机、网关和上游故障。分别从跨网和单位 LAN 观察 DNS、TLS、SSH 和一个真实服务，记录失败范围、接管和回切时间 |
| 运维 | M6 正式采集和告警，A 运行运维观察和现有影子任务 | 影子产生新鲜可对账结果，自然调度连续通过。正式写入切换前演练回退和告警，观测期间保持唯一正式写入方 |
| 存储 | 存量 NAS 与 UM870/PVE 角色按资产和备份账核定 | 按卷 UUID 和物理设备身份验收。独立目标读取备份并对代表性数据做真实恢复，记录时间、容量和数据范围 |
| 记忆 | 既有共享记忆层和 Respire 链路按服务原账核定 | 正式写入、读取与跨节点恢复均在实际使用入口验证。凭据和私有数据沿现有分级管理 |
| 任务管理与调度 | 既有 OMO Broker 和主账的任务状态、工作流与调度 | 用已经登记的执行资源走一次原生端到端任务。验证派发、监督、业务回执、失败恢复及任务身份，避免重复执行 |
| 应用、算力和治理 | 以既有舰队、端口、算力和架构台账为入口 | 每个服务具有负责人、可达范围、正式入口、依赖、告警、回滚和退役回执 |

## 网络兜底实施顺序

1. 锁定有线身份。Linux 网络配置按永久 MAC 或稳定管理接口绑定。核对实际生成规则，PVE 要同时核对桥与物理口。系统盘、启动分区和数据盘使用稳定 UUID。每轮换硬件后冷启动，用 MBP 和独立观察点复测。
2. 单机独立出口。为 i9 优先选择用户管理的独立热点，在不同子网验证备用出口。先核对无线永久 MAC 与接口名，隔离生成 Netplan 并比较有线规则。保留有线默认路由，给无线 IPv4 高 metric，关闭该备用口的 IPv6 RA。现场 SSH 套接字侦听所有 IPv4 与 IPv6 地址。隔离命名空间已经加载仅拒绝 `wlo1` 新建普通 TCP/22 的规则。现场接入后从热点网内检查拒绝，从 LAN 和 Tailnet 验证允许。备份网络与过滤配置，提前安排定时回退。断开有线之后实测 i9 MagicDNS、M6 到 i9 的新 SSH 和 worker 请求，接回有线后验证回切。热点未就绪时用现有 LAN 和 Tailnet 保持管理。
3. 二层备用。两台 235H 与三台 285H 在各自备用口实际有载波后分批验证。PVE 在同一管理 VLAN 内逐台验证 active-backup。若两条线共用交换机，验收范围只覆盖网卡或网线失效。
4. 上游与服务故障。路由 metric 优先级只覆盖主链路失效。另测有线载波正常但上游不能出网，以及 B 完全下线时的域名和服务。A/B DNS 故障演练必须检查每个解析器与最终 TLS 服务。测试单位路由器现有域名职责和 WAN 状态后才调整 DHCP 或 DNS。
5. 回滚和验收。在现有 Fleet Ops 维护回执中记录 `management_access`、`network_performance`、`backup_restore`。写入之前备份并安排独立回退，测试之后凭新会话、业务请求和自然采样关闭回退。记录故障域、来源站点和物理依赖。

## 账号管理

- 人员身份使用具名账号。独立角色覆盖所有者和紧急恢复、系统管理员、日常运维、只读审计、服务使用。将人员角色映射至 Tailnet 组和机器的本地账户，逐项确定正常和紧急入口。
- 服务身份按权限拆分。观察与监控仅保留读取权限。DNS、访问策略、部署、备份及恢复各用既有独立授权。计算节点和工作负载使用设备标签，标签分发权单独验证。
- 12 月 5 日 14:43 的官方 API 快照是当前 Tailnet 策略读数：25 条 Grants、没有人员 `groups` 定义，且有管理员通配授权。策略文件已读取但本轮未写入；必须先从成员目录核实人员归属/MFA、获得策略版本并跑正反用例，再安排收敛。
- 17:47 A 读取到的策略规范化散列与 12 月 1 日导出一致。可用该基线整理现有通配规则的影响范围，发布时仍需回读版本、人员和设备身份。通过现有真实管理入口逐项建立允许测试，再为跨角色管理、只读身份和退出节点访问建立拒绝用例。
- 首先读回现役策略与成员映射。宽泛允许规则存在时，新增细粒度规则仍会叠加原权限。候选要覆盖现有受信管理、DNS、日志、任务以及服务消费路径，也测试运维读身份无法发布、执行节点无法横向访问管理平面。
- 先验证独立恢复账号、新会话、现有观察者和备份依赖，再分批收敛高权限组。A 的异常宽 `NOPASSWD` 规则必须单独验证本地应急和交互提权，按现有备份与回退计划处理。
- UM870 PVE 当前实读为 2 个账户、0 个组、4 条 ACL，其中 2 条作用在根路径。按 PVE 池、存储和任务用途拆分，并先核实现役令牌和业务链。
- 单位 PBS 在现役映像的无网隔离容器复核了备份帐号角色。`DatastoreAdmin` 同时赋予审计、新建备份、修改、清理、读取和验证数据的权限。`DatastoreBackup` 的有效授权为 `Datastore.Backup`，对自有备份支持读取恢复。生产账号角色保留原值。收敛候选限定 `backup1`，先核对各备份组的所有权与现役任务，保留 ACL 前像，逐项验收新备份和自有备份恢复后才接受变更。
- 策略提交前验证语法及正反访问测试，并比对当前策略版本。生效后由独立观察来源复测。任何影响跨站管理的变更以实际回退作为验收条件。

首批访问用例按已有依赖制定。来源归属与标签须用发布前的成员和设备清单回读。仍含通配允许的基线只能先跑连通性回归，收紧通配后要同时跑拒绝回归。

| 主体范围 | 需要延续的权限 | 必须验证的限制 |
|---|---|---|
| 已授权的运维终端 | 到 A 和 M6 的 SSH，B 的私有 HTTPS，A、B 的分域 DNS TCP 与 UDP | 证书异常时明确失败，未授权设备不能调用管理员入口 |
| A 与 B 的服务身份 | B 连接 A 的摘要源站，A 读取 B 的观察接口 | 观察身份不能修改 Tailnet 策略，摘要源站仅向已登记来源开放 |
| 备份服务 | UM870 向单位 PBS 写入并读取其备份对象，M6 读取指定配置投影 | 管理员写权限与只读观察分开验收，普通执行节点不能访问备份管理 |
| 算力和应用消费者 | 已登记调用方到对应 worker 或服务端口 | 不得由通用算力授权获得管理 SSH、备份、策略编辑或退出节点权限 |

### PVE 具名账号现状（2026-12-05 最新核验）

| 节点 | 现读用户与分组 | 当前审计权限结论 |
|---|---|---|
| `unit-hv-01` | `root@pam`、启用的 `xiamingxing-audit@pve`；`fleet-auditors` 有该用户 | 仅节点 `Sys.Audit`；HTTPS 已验匿名 401、节点状态 200、系统日志 403 |
| `unit-hv-02` | `root@pam`、`agent@pve`、`fleet-monitor@pve`、启用的 `xiamingxing-audit@pve`；组包括 `fleet-auditors`、`fleet-monitoring` | 审计账号仅节点 `Sys.Audit`；自动化/监控身份分开保留；HTTPS 已验匿名 401、节点状态 200、系统日志 403 |
| `unit-hv-03` | `root@pam`、启用的 `xiamingxing-audit@pve`；`fleet-auditors` 有该用户 | 仅节点 `Sys.Audit`；HTTPS 已验匿名 401、节点状态 200、系统日志 403 |
| `unit-hv-04` | `root@pam`、`xiamingxing-audit@pve`；存在 `fleet-auditors` | 仅 `/nodes/unit-hv-04: Sys.Audit`；HTTPS 已验匿名 401、节点状态 200、系统日志 403 |

此表是节点级现读，不是全舰队账号完成证明。下一步先用权威资产清单生成统一身份矩阵，分别盘点 Linux/macOS 本地用户与 sudo 组、PVE/PBS realm 与 ACL、Tailscale 用户/设备标签/策略组、服务账号与密钥持有者；逐行关联负责人、用途、最小权限、恢复路径、轮换方式及最近验证时间。统一组名只在完成现权盘点和正反权限测试后应用，避免把空组误当成已治理，或因批量变更锁死现有管理路径。

### 账号分组目标矩阵（目标态；未映射成员前不创建/改权）

| 身份类别 | 规范职责/候选组 | 权限边界 | 现状与准入条件 |
|---|---|---|---|
| 人员：平台紧急管理员 | `group:fleet-recovery-admins`（Tailnet 候选名） | 仅紧急恢复，强 MFA、双人保管恢复材料、每次使用复核；不作日常登录组 | 成员、MFA 与独立恢复方式未核对；不创建空组、不移除现有管理员 |
| 人员：系统管理员 | `group:fleet-system-admins`（Tailnet 候选名） | 按获批职责管理指定系统；不作为日常登录身份，不自动获得全网 SSH 或 Tailnet 策略写权 | Tailnet 当前无 groups 定义；须以官方成员目录确认人员，再逐规则 allow/deny 验收 |
| 人员：日常舰队运维 | `group:fleet-operators`（Tailnet 候选名） | 按运维终端→管理节点最小端口/SSH 用户授权；不得自动继承 PVE 全局管理、PBS 清理或 ACL 写权 | Tailnet 当前无 groups 定义；须以官方成员目录确认人员与设备，再逐规则 allow/deny 验收 |
| 人员：只读审计 | PVE 本地 `fleet-auditors` 已实装；Tailnet `group:fleet-auditors` 仅为候选名 | PVE 节点范围 `Sys.Audit`；Tailnet 仅允许必要状态/HTTPS，不允许 SSH root、系统日志或策略写入 | PVE 四节点 HTTPS 边界 PASS；Tailnet policy 尚无 `groups` 定义，不能将 PVE 本地组当成 Tailnet 组 |
| 人员：服务使用者 | `group:fleet-service-users`（Tailnet 候选名） | 仅登记的服务入口/协议；无管理 SSH、PVE、备份管理、DNS 管理或退出节点授权 | 具体成员与服务调用清单待从应用消费者/端口台账关联 |
| 机器身份 | 现有 Tailnet Tag：`hub/ops/net/hv/storage/inference/worker/client-limited` | 表示设备角色；权限按设备职责；多标签权限并集须纳入策略测试 | 标签已在设备面可见；Tag 不能代表人员组，`tagOwners` 当前仅 admin |
| 自动化/服务身份 | 按现有用途隔离的 PVE、DNS、监控、备份、任务凭据 | 无交互登录；每个身份绑定消费者、作用资源、轮换与撤销路径 | `agent@pve`、`fleet-monitor@pve` 是 `unit-hv-02` 现役身份；先追踪调用者，禁止批量改密/收权 |
| 本机管理员 | 各 OS 原生本地具名账号/特权组 | 按主机维护职责授予 sudo/admin；个人账号与服务账号分离 | 已读样本：`unit-mac-03`、`unit-mac-04`、`home-mac-01` 的 `xiamingxing` 为 macOS admin；A/B 与 i9 各有 Linux `ops`；不能外推至未读节点 |
| 本机应急身份 | `root@pam`、Linux root 或既有控制台恢复账号 | 封存、按需、独立验证；保留最短可恢复路径，使用后审计 | 多机仍使用 root SSH/控制台；逐台确认备份凭据、来源限制和恢复演练后再考虑禁用 |

名称只用于目标设计；除 PVE 本地 `fleet-auditors` 外，以上 Tailnet `group:*` 均未建立。PVE 本地组与同名 Tailnet 组属于不同授权域，不能互相授予权限。账号矩阵的权威来源应由 Fleet Ops 资产 ID 关联 Tailnet 成员/设备、OS 本地用户、PVE/PBS 账户、服务消费者与凭据保管人；不得仅按用户名合并身份。每项变更须有变更前快照、批准范围、正向授权样本、负向拒绝样本、独立恢复测试和回滚证据。

### 2026-12-05 13:49 CST PVE 审计账号分组试点扩展

从 MBP 以已登记 SSH 主机身份只读复核 `unit-hv-01`、`unit-hv-02`、`unit-hv-03`、`unit-hv-04`：四台均为独立 PVE（没有 Corosync 集群配置）；三台待补主机已有 `fleet-auditors` 组、`FleetNodeObserver` 精确权限 `Sys.Audit`，以及各自非继承的节点 ACL。用 `pveum` 原生权限读回确认后，在 `unit-hv-01`（PVE 节点名 `285h-01`）、`unit-hv-02`（`exec-host-01`）、`unit-hv-03` 新建统一具名账号 `xiamingxing-audit@pve`，分别加入对应本机 `fleet-auditors`，并保持 `enable=0`。三台的实际权限查询均严格等于各自 `/nodes/<node>: Sys.Audit`，没有系统日志或其他路径权限。`unit-hv-04` 既有账号保持不变。账号密码尚未设置、账户仍禁用；需在 MBP 终端逐台交互设置各自密码并启用，随后做匿名 401、节点状态允许、系统日志拒绝的 HTTPS 验收。未修改 root、`agent@pve`、监控身份、现有 ACL 或其他角色。`unit-hv-02` 没有 jq，本轮预检因此安全停止后改用 Python 完成，不产生该节点部分写入。

### 2026-12-05 13:51 CST 核心节点本地账号与提权组盘点

从 MBP 通过现有 SSH 身份只读读取核心节点用户目录与 sudo/admin 组（不读密码散列、密钥内容或服务令牌）：A `unit-ops-01` 与 B `unit-net-01` 的 Linux `ops` 均 UID 1000 且属于 `sudo`；i9 `unit-node-04` 有 `ops` UID 1000、`lbworker` UID 1001，但 `sudo` 组为空，和现场“ops 不在 sudoers”的提示一致；NAS `unit-nas-01` 只有此读法确认的 `xiamingxing` UID 1000，`sudo` 组为空；四台 PVE 的 OS 用户读法没有普通 UID≥1000 的登录账号，Web/API 帐号应按 PVE realm/ACL 单独核对。macOS `unit-mac-03`、`unit-mac-04`、`home-mac-01` 的 `xiamingxing` 均是本机 `admin` 组成员。该抽样不是完整 38 资产身份清册；i9 与 NAS 的 sudo 提权不能从当前日常账号远程完成，后续须经受控 root/控制台路径授权和记录，不能为方便而直接添加 sudo。PVE 禁用审计账号的终端激活脚本已放在 MBP 私有 closeout 目录，密码只在三台对应终端交互输入。

### 2026-12-05 13:55 CST PVE 审计账号启用后复核

用户在 MBP 终端逐台设置密码并启用 `unit-hv-01`、`unit-hv-02`、`unit-hv-03` 的 `xiamingxing-audit@pve`。随后通过严格 SSH 对四台独立 PVE 只读复核：账号均唯一且 `enable=1`，四台 `fleet-auditors` 组成员均为该具名账号，ACL 各自只绑定本节点 `/nodes/<node>`、`propagate=0`、角色 `FleetNodeObserver`；每台 `pveum user permissions` 只读结果严格为本节点 `Sys.Audit`。新启用的三台匿名 HTTPS 状态请求均返回 401（第三台经 SSH 隧道），此前 `unit-hv-04` 的完整 HTTPS 验收为匿名 401、节点状态 200、系统日志 403。新启用三台仍需补交互登录正向检查与 syslog 403 拒绝检查；在完成前不宣称账号端到端验收通过。未改 root、监控/自动化用户、其他 ACL 或角色。

## 存储、记忆和任务入口现况

- 单位 NAS 的阵列四块盘在线，数据卷约 11 TiB。PVE 独立备份目标目录为空，当前 SSH 账号没有目标写权限。Model 盘的独立副本尚待核实。
- UM870 PVE 和数据容器在线，三项负载有近期备份。两个本地备份路径位于同一逻辑卷。CT 110 已生成首份独立 PBS 快照，归档存于 `unit-bot-05` 的独立物理盘。用原生 PBS 客户端完整取回数据，并用 PVE 原生恢复到不启动的非特权临时容器。核对 `/srv/data` 的 6 个文件内容、大小及权限，源容器主进程未重启。每日 00:45 的 CT 110 独立 PBS 快照任务已启用，任务保留全部归档，首次自然运行仍待验。NAS 的专用落盘目录仍需要管理员建立，VM 101 和 VM 102 的异机备份还待验收。
- VM 101 的首份独立 PBS 快照已完成，原生 `pvesm extractconfig` 成功读回，源 VM PID 未变。VM 102 在 VM 101 归档确认后开始顺序备份。两台 VM 均保持运行。虚机完整磁盘恢复演练仍待完成。
- i9 的 PostgreSQL 是现役 Respire 服务端。已导出一致性逻辑归档，并在同机隔离的 PostgreSQL 16 中完成原生恢复。20 个表的逐表行数与来源一致，现役 Respire 就绪检查仍为 200。异机副本待建立。家庭 M6 的共享记忆链接仍指向已挂到 `unit-mac-02` 的旧盘路径，两份旧盘快照的 WAL 与对应当前文件并不相同。MBP 的本地缓存仍有写入，M6 客户端待重新验收。
- M6 正式舰队状态及告警产生了新鲜样本。OMO 的现役 `agent-tick-daemon` 使用生产状态根，已有六个 AgentHost 任务的原生 tick 回执。另外两个 resident 角色按 120 秒运行并具备同一队列的轮询代码，生产库尚未初始化。隔离工作树已补齐原生健康任务，经实际 CLI 验证只有显式 execute 角色领取一次，并形成排队、运行、完成回执。独立测试通过。现役安装根有并行改动，需用受控的窄范围版本发布统一两个消费者后，才能提交正式调度验收。
- 已在 M6 原生 Python 3.14.7 的隔离副本再次完成 OMO 调度验收。沙箱阻止联网和目录外写入。非法载荷被拒绝，决策角色与仅同名投影的进程领取 0 次，执行角色完成 1 次。退出后只读 SQLite 核对任务完成且尝试为 1。生产队列仍未创建。安装仓的登记子仓版本比运行副本领先四个提交，正式发布须单独固定并验收两个消费者使用的版本。M6 回执位于 `~/.local/state/omostation/omo-resident-canary.zgtgpc08/acceptance.json`。
- 正式登记的 OMO 版本 `be1a900b` 已在 M6 用同一已审查补丁独立复验。四个新增提交没有改动探针涉及的三个文件。M6 原生运行证实仅执行角色领取，任务完成一次，重复运行领取零次。可据此制定窄范围发布，现役子仓仍为 `980b9cbf`，正式队列仍未初始化。登记版本的隔离回执为 `~/.local/state/omostation/omo-resident-canary-be1.170nf83k/acceptance.json`。

## Model 盘迁移

源盘是 MBP 的 2 TB 外置 APFS `Model` 卷，UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。实测已用约 1.7 TiB，余量 202 GiB。目标 `unit-mac-04` 实测为 128 GiB Studio，内盘余量 870 GiB。目标已安装 oMLX 0.8.4，当前未运行推理进程。现役配置绑定回环地址、关闭自动启动，声明一个模型目录。计划将原外置盘移到 Studio，并保留 APFS 卷结构。

| 依赖 | 本轮实测 | 迁移验收 |
|---|---|---|
| MBP 模型消费者 | LM Studio 和 Splash 持有 `LMStudio` 目录文件，磁盘健康监控也持有卷内文件 | 确定 MBP 的推理回退入口，逐项确认负载退出或切换，正常弹出卷后才拔线 |
| MBP Docker Desktop | `DataFolder` 仍指向 Model，`Docker.raw` 逻辑 120 GiB，实际分配约 8.3 GiB。Docker Desktop 停止期间，已在 FileVault 内盘保留副本并通过全量字节比对。复制前内盘余量约 705 GiB | 经授权用 Docker Desktop 的磁盘映像位置设置迁回 MBP。核实外部绑定挂载。断开 Model 后验 Docker 启动、容器与具名卷 |
| 独有目录与整盘保护 | `Backup` 占约 8.8 GiB，另有 Microsoft、SteamLibrary 等应用目录。Time Machine 排除整个 Model。已查到的 NAS 无此迁移批次的专用落盘目录 | 核实应用数据和归档归属，备份到同一数据授权范围内的独立存储，并验证完整恢复或逐类确认可重建来源 |
| 模型目录引用 | 8 个目录检查到 65 个符号链接。其中 22 个是依赖原挂载路径的卷内绝对链接，3 个指向 MBP 家目录，4 个指向其他卷，3 个卷内链接目标已缺失，余下 33 个是卷内相对链接 | 用本地私有清单核对这 32 条引用。确认有权使用的实际文件后修正必要路径，再验证模型加载。保留原有引用和源文件用于回退 |
| Studio 卷访问 | 12 月 5 日复核已确认 Studio 挂载正确 UUID，登录用户可读取模型目录；oMLX 健康 200、模型列表匿名 401 | 验证应用对可移除卷的 TCC 授权，按已核定目录纳入模型，验代表性模型加载与真实推理，重启后再读一次 |

保留 MBP 上原服务配置与模型路径。Studio 切换失败时先停止其卷消费者，正常弹出后接回 MBP，用原 UUID 和旧入口复验。只将已明确归属的模型目录加入 Studio 服务。

### 2026-12-05 12:28 CST 现场复核

本次通过 `unit-mac-04` 的现有严格 SSH 信任配置只读复核：`/Volumes/Model` 已挂载，APFS 卷 UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`；登录用户 `xiamingxing` 可遍历卷根及 `/Volumes/Model/models`。现役 `com.local.work-agent.studio-omlx` LaunchAgent 已加载，回环 `:8000/health` 返回 HTTP 200，`/v1/models` 未带凭据返回 HTTP 401（认证保护正常）。这证明挂载、用户目录权限和服务应答，不证明 oMLX 已读取外盘模型、加载模型或完成真实推理；应用对可移除卷的 TCC 授权和实际推理验收仍待完成。未改配置、未启动推理、未触碰凭据。

同日对 `unit-hv-03` 进行 PVE 原生接口只读复核：`FleetNodeObserver` 当前仅含 `Sys.Audit`，`fleet-auditors` 组在 `/nodes/unit-hv-03` 有非继承 ACL，但组成员为空；`xiamingxing-audit@pve` 尚不存在。暂存事务 `preflight` 因现役 `/etc/pve/user.cfg` 摘要与候选前像漂移而停止，状态仍为 `unstarted`。未创建用户、未改角色或 ACL。需依据新鲜现役前像重新封包、复核权限边界后，再走目标节点的单独交互式账号设置与 HTTPS 正反权限验收。

### 2026-12-05 12:38 CST 网络复核

MBP 当前在家庭网络，默认网关为 `192.168.31.1`。从 MBP 直连单位 LAN 的 i9 SSH 超时；同一轮 Tailscale 状态显示 `unit-node-04` 在线，且使用本地已钉住的主机密钥建立新 SSH 后，读取到 i9 `enp3s0=UP`、`192.168.77.215/24`、默认路由仍经 `192.168.77.1`，`ssh.socket`、`tailscaled.service`、`lb-worker.service` 均 active。`wlo1` 为 `DOWN`、`unmanaged`，无 Wi‑Fi 地址或已连接网络；因此当前 i9 仍只有有线默认出口。该结果区分了“家庭到单位 LAN 无路径”和“节点宕机”。

对本地 i9 无线候选包完成 SHA-256 全量校验后，经严格主机密钥的 Tailnet SSH 调用其 `--preflight`，返回 `preflight-ok`。预检不写持久配置；未应用无线配置、未保存热点凭据、未断开有线。候选正式 `--apply` 仍受原设计约束，只接受 MBP 单位 LAN 的 root 前台会话或 i9 实体控制台，因此不能从家庭 Tailnet 绕过。待人在单位、独立热点可用时再输入隐藏凭据并做五分钟自动回退及实际拔线/回切验收；在这之前不得登记为已具备生产网络容错。

同日经 Tailnet 对 `unit-hv-03` 的只读复核仍见仅 `root@pam` 用户；`fleet-auditors` 组存在但成员为空，节点 `/nodes/unit-hv-03` 的 `FleetNodeObserver` ACL 为非继承。`xiamingxing-audit@pve` 仍不存在，尚未改账号、角色或 ACL。应基于新鲜前像重建受控候选，不能复用此前因摘要漂移而停止的事务。

### 2026-12-05 12:42 CST 运维状态账复核

home M6 上只读运行 `fleet-ops/tools/maintenance_check.py` 得到 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，清单完整，但其本地采集快照为 `STALE`，年龄约 39.8 小时（`state.json` mtime 为 12 月 3 日 21:02 CST）。12:50 再核 `mini-home-01`，`com.fleetops.cycle` 未加载，用户 LaunchAgents 目录也没有对应 plist。此证据仅代表 M6 本地副本陈旧；不据此推断全网采集停摆，正式调度归属需与迁移后的 `unit-mac-03` 实况一并判断。

MBP 本地 fleet-ops 状态目录与 M6 分离：本机快照没有 `maintenance/` 回执目录，故本机运行同一检查会将资产显示为 `PENDING`。这是状态根/写入职责不同，不可把 MBP 结果误当成全网失联。MBP 与 M6 两处 fleet-ops 检出均有未提交改动并落后各自远端主线；本轮未覆盖、同步、生成或部署这些并行改动。

### 2026-12-05 12:52 CST 调度主控迁移复核（以本节覆盖前述暂定判断）

当前调度声明 `config/schedule.toml` 已把 `cycle` 从 `control-01` 迁到 `unit-mac-03`，M4 工作树的变更注释也记录了迁移意图。对 `unit-mac-03`（M4）原生读回确认：`com.fleetops.cycle` LaunchAgent 已加载，最近状态为 `exited`、`last exit code=0`、累计 `runs=234`；LaunchAgent plist 与周期日志均存在。周期日志在 12:50:51Z 记录最新采集完成，31 台 `up`、2 台 `down`、3 台 `skipped`；双 DERP 探测 `2/2`。`state.json` mtime 为 12:50:47 CST，`maintenance/` 有 35 份 JSON 回执。由此当前单一正式采集器已被证明持续运行，M6 的陈旧快照符合主控迁移后的本地副本状态。

M4 上同一只读 `maintenance_check.py --summary` 仍报 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，但 `snapshot=FRESH`。因此采集新鲜不等于逐机维护验收完成；下一步要查 23 个 PENDING 与 14 个 BLOCKED 对应的具体验收项，按可达性和权限逐批完成，不能以采集在线数替代维护 PASS。M4 fleet-ops 检出本身仍有未提交文件且落后 origin/main 7 个提交；现役周期正在使用该检出，本轮未重启、同步、覆盖或改动 M4 的周期任务。先保留该现役代码与状态，审查迁移后差异并建立可回滚的干净发布版本，再进行任何周期切换。

### 2026-12-05 13:11 CST 全网中枢、Tailnet 与账号复核（覆盖 12:52 的 M4 工作树判断）

从 MBP 经固定主机密钥只读连入 M4、128G Studio、各 PVE 节点，并读取本机 Tailnet 状态。M4 的 `~/Project/fleet-ops` 当前为 `main...origin/main`，工作树干净且已同步；这覆盖 12:52 对 M4“脏且落后 7”的判断。M4 的 `com.fleetops.cycle` 是周期任务，观察时 `not running` 属于空闲状态；累计运行 236 次、最近退出码 0，`state.json` 于 13:01:58 CST 更新。M4 的维护账为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0` 且快照 FRESH：有新鲜采集，不代表节点维护验收完成。最新快照中 `bwg2` 为 DOWN，`nas`、`mbp-5-rex`、`y7000p` 为 SKIPPED，`muse` 未注册、`lab-gw-01` 未采样；这些分别是离线、跳过、未登记/未采样状态，不合并成“机器不存在”。M6 本地副本的采集快照仍停在 12 月 3 日 21:02 CST（STALE）；正式采集已在 M4 运行，因此不能把 M6 本地旧快照当作当前全网状态。

MBP 目前在家庭网络，单位 LAN 地址不可直接路由；Tailnet 中 M6、A、B、NAS、M4、128G Studio、UM870 等关键节点状态为在线。MBP 到 A、B、M4、UM870 的五次 Tailnet ping 均经 `DERP(bjc)` 成功，netcheck 的 UDP、IPv4、IPv6 均可用；这些结果证明 DERP 中继兜底可用，但本轮未建立直接路径，也未验证其他站点/设备的端到端服务。`infra-ops-01`、`infra-net-01` 不是当前 MagicDNS 设备名；现役名称为 `unit-ops-01`、`unit-net-01`，不能把旧别名解析失败记作节点离线。实测设备标签含 M6 `tag:hub`、B `tag:net`、NAS `tag:storage`、M4 `tag:hub,tag:inference`、128G Studio `tag:inference`、A `tag:ops`、UM870 `tag:hv`。在线和标签本身不证明访问策略最小化；M4 多标签按 Tailscale 语义是权限并集，不是交集。收敛前必须读取当前 ACL/Grants 原文及策略版本，核验每个组、标签 owner 与设备成员，并做允许和拒绝用例。

PVE 账号只读普查发现：

| PVE 节点 | 已读账号与权限事实 | 当前判断 |
|---|---|---|
| `285h-01` | 仅 `root@pam`；`fleet-auditors` 为空；节点级 `FleetNodeObserver` 非继承 ACL | 尚无具名审计用户 |
| `unit-hv-02` / `exec-host-01` | 有 `root@pam`、`agent@pve`、`fleet-monitor@pve`；监控组已存在；`agent@pve` 在根路径有传播的 `PVEVMAdmin` 和存储权限 | 自动化依赖不能误伤；广域权限需单独审查 |
| `unit-hv-03` | 仅 `root@pam`；`fleet-auditors` 为空；节点级 `FleetNodeObserver` 非继承 ACL | 尚无具名审计用户 |
| `unit-hv-04` | `root@pam` 与 `xiamingxing-audit@pve`；该具名账号仅具节点 `Sys.Audit` | 已完成审计账号试点：匿名 401、节点状态 200、系统日志 403 |

### 2026-12-05 14:23 CST PVE 审计账号分组扩至四节点

用户交互式激活了 `unit-hv-01`（PVE 节点 `285h-01`）、`unit-hv-02`（`exec-host-01`）和 `unit-hv-03`（`unit-hv-03`）上的 `xiamingxing-audit@pve`。随后经四台 PVE 的固定 SSH 管理路径原生只读复核：四台均有且仅有一个名为 `fleet-auditors` 的审计组成员 `xiamingxing-audit@pve`；该组在各自节点路径绑定 `FleetNodeObserver`，实际有效权限均精确为各自 `/nodes/<node>` 上 `Sys.Audit`，没有直接给审计用户或其 token 另加 ACL。`unit-hv-02` 上既有 `agent@pve`、`fleet-monitor@pve` 及其 VM/存储权限保持独立，本轮没有更改。

四节点的匿名拒绝、审计账号登录、节点状态允许、系统日志拒绝仍待一次统一 HTTPS 原生验收；其中 `unit-hv-04` 已在 12 月 4 日单独通过匿名 401、节点状态 200、系统日志 403。前三台只完成了用户创建/启用及权限面复核，不把 CLI 权限读数当成 HTTPS 登录验收。其余 PVE、PBS、Linux、macOS 与 Tailnet 人员/服务身份的全域账号盘点仍未完成。

### 2026-12-05 14:26 CST 单位域主机账号只读抽样

从 M4 `unit-mac-03` 按其 `fleet-ops/inventory/hosts.toml` 读取具有 SSH 别名且处于 active/optional 的 19 条单位域主机记录；17 台通过严格主机密钥 SSH 成功，128G Studio `unit-mac-04` 当前不可达，M4 本机不作为远端目标。本轮仅枚举普通 UID 用户、管理员/特权组成员和当前 SSH 登录身份，不读取密码、密钥或 token，也未改权限。

读数显示 PVE 与若干执行节点的管理通道仍以 root SSH 为主；Bot 登录通道使用 root，部分节点另有 `bot` 用户；两台单位 Mac Studio 上 `xiamingxing` 属于本机 admin；运维中枢 `infra-ops-01` 的 `ops` 在 sudo 组；NAS 的 `xiamingxing` 当前不在 sudo 组。i9 `unit-node-04` 有 `ops`、`lbworker` 普通账号，`ops` 不在 sudo 组，只有独立 root SSH 可作为管理员恢复通道。以上只代表这 17 台成功读取的机器，不可推广到未读节点或整个 Tailnet。基于这项缺口，先建立并验收 i9 的 named-admin 恢复入口，再决定是否收紧 root SSH；其他节点权限仍需逐机核验，不按相同用户名批量扩权或改 key。

### 2026-12-05 14:27 CST i9 具名管理员恢复权限

在核实 `unit-node-04` 主机身份、root SSH 恢复通道、sudoers 语法及原组列表后，将已有 `ops` 加入系统 `sudo` 组；没有创建新账号、改密码、修改 sudoers、动 `lbworker` 或关闭 root SSH。前后组差为仅新增 `sudo`，`visudo -c` 全项通过，`sudo -l -U ops` 显示 `(ALL : ALL) ALL`；root 下 `runuser -u ops -- id -Gn` 也已证实新登录组包含 `sudo`。SSH 与 Tailscale 服务仍 active。原有已打开的 ops 会话需要重新登录才能刷新 supplementary groups。回退为 root 执行 `gpasswd -d ops sudo`。ops 交互式 sudo 密码验收尚待从新会话执行；root SSH 保留为不依赖 ops 密码的独立恢复链。

以上只覆盖已读 PVE 节点，不代表所有 Proxmox、PBS、Linux、macOS、Tailnet 身份均已盘完。执行统一账号分组前还须确认 PVE 集群/realm 关系、各机器本地账号与 sudo 组、服务账号、SSH key 持有者及恢复路径；每一角色分开验证，不共享人员密码，不把审计组提升成管理员。`agent@pve` 是现役自动化身份，尚未确认所有消费者，不得直接收权或轮换。

中枢职责仍复用现役事实源，不另造第二台账：运维/采集与告警归 M4 及 Fleet Ops；站点网络与入口归飞鱼星、B 和授权 DNS A/B；存储归 NAS、PVE 与既有备份任务；记忆归既有 Respire/记忆仓；任务状态和派发归 OMO Broker；Tailscale 提供设备身份、MagicDNS、受控网络面与服务发现入口。进入下一阶段前的交付次序为：① 修订并实测 Tailnet 访问矩阵（只新增最小规则，不能误把 additive Grants 当覆盖规则）；② 维护台逐项处理 PENDING/BLOCKED 并将 `bwg2` 归因；③ 完成 A/B/i9/PVE 的有线 MAC/桥与备用上游演练，保存独立恢复路径；④ 按角色建立具名人类与服务身份矩阵，逐节点执行正反权限验收；⑤ 将 Model 盘的 TCC 授权、oMLX 多目录配置、缺盘行为、实际加载与推理、卸盘回滚分别验收；⑥ 逐个中枢用原生工作流证明故障检测、告警、接管、恢复和账本闭环。当前只有计划和部分只读/路径验收，不能宣称全网兜底或所有中枢已投产。

服务发现采用分层命名：节点身份用 MagicDNS 主机名；一个服务若要在多台宿主间保持稳定入口，优先评估 Tailscale Services 的服务名和多宿主健康接管；私有运维域 DNS 继续遵守 A/B 的客户端授权边界。HTTP/HTTPS 路由、TLS 终止和应用级健康检查由 Nginx 承担；DNS 解析本身不等价于连接级负载均衡，TTL 也不能替代后端健康检查。候选上线须验证接管、故障恢复、证书身份和策略范围，不能仅凭解析成功验收。

### 2026-12-05 13:11 CST Model 盘挂载状态复核

128G Studio 的 Model 卷仍由远端只读复核确认已挂载（UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`）。但 oMLX 实际 `loaded_count=0`，当前配置目录仍未指向该盘，应用的可移除卷 TCC 授权曾返回 `REMOVABLE_ACCESS_DENIED`。因此挂载迁移已完成，模型服务迁移尚未完成。接入前先在 Studio 桌面上下文验证/授予必要卷访问，再检查支持的模型目录配置和缺盘启动保护；配置备份后只做一个已确认模型的加载和真实推理，验证成功及卸盘后的安全失败，最后再登记为完成。

### 2026-12-05 13:17 CST Tailnet 管理 API 新基线

MBP 使用本机钥匙串中的只读 OAuth 身份，通过 Tailscale 官方 API 读取策略、设备、DNS 和 Services。九类读取均返回 HTTP 200。策略 HuJSON ETag/SHA-256 为 `baac6e2aaa2b32ac36e9dec8e3d4972b13d4ac3f2679a2dab02ed74b8283b037`；快照保存在 MBP 私有 closeout 目录，不含可复用访问令牌。现读策略含 25 条 Grants、0 条旧式 ACL、0 个用户组、10 个 tagOwners、2 条 SSH 规则及 1 条 nodeAttrs；Tailnet 有 28 台已授权设备，26 台连控制面，25 台关闭 key expiry，25 台带标签，28 台均关联同一个用户身份。`home-mac-02` 和 `mobile-phone-01` 此刻未连接；`mobile-phone-01` 最后活动时间为 11 月 4 日，先向资产负责人确认是否仍在用，再决定保留、重新认证或移除。

本次 API 读回揭示的策略加固点：① `nodeAttrs` 向 `autogroup:member` 宣告 `tailscale.com/cap/funnel` 能力；这是策略层允许，不代表当前已有节点实际开启 Funnel，需单独对账设备运行态；② `autogroup:admin` 可访问任意目的地址、任意 IP 协议端口，是完整 break-glass 权限，应限于少数受管人员，并通过成员设备盘点和审计日志监视；③ `tag:hub` 可 SSH 到 ops、net、hv、inference、storage、worker 全部设备，`tag:ops` 也可 SSH 到 net、hv、worker、storage、inference，需按运维职责核对是否全部需要；④ 当前无 Tailscale 人员组，设备角色主要依赖 tag，无法由策略层单独表达只读审计人员。M4 同时带 `tag:hub` 与 `tag:inference`，其网络权限为两个角色规则的并集；⑤ MagicDNS 开启，公共 nameserver/search path 为空，`remote.svc.unit.internal` split DNS 指向 B 与 A；Tailscale Services 当前为零。以上五项不能通过新增窄规则自动收敛；Tailscale Grants 是累加许可，必须在候选策略中移除/替换对应宽规则后重新验证。

权限分组候选：人类身份分 `fleet-admins`（极少数紧急管理）、`fleet-operators`（批准的运维端口）、`fleet-auditors`（只读审计端点）、`fleet-users`（明确登记的业务入口）；无人值守节点继续用受控的服务标签和 `tagOwners`。但目前 28 台设备都绑定同一人类身份；若把同一个用户同时加入多个组，Grants 会把其权限叠加，不能实现设备级最小权限。需先决定是否建立独立管理身份，或以可靠的设备姿态/身份提供方条件区分受管终端；不能靠给一人加四组宣称完成分权。随后用策略测试覆盖管理、SSH、PVE、DNS、HTTPS、Funnel 和退出节点的允许/拒绝；未确认设备 owner、离线设备用途和本地恢复路径前，不收紧生产规则。当前 API 客户端只有只读 scopes，本轮没有写入访问策略、DNS、标签或设备状态。

| 身份组 | 成员范围与使用目的 | 网络授权候选 | 系统级授权边界 |
|---|---|---|---|
| `group:fleet-admins` | 两个独立恢复端点上的具名所有者；人数尽量少 | 仅批准管理目标的 SSH、PVE UI/API、网络/运维 HTTPS；保留 break-glass 通路并审计 | 通过节点各自的 sudo/PVE 管理账号；不以 Tailscale 管理员身份自动授予系统 root |
| `group:fleet-operators` | 日常运维人员与受管终端 | 按角色开放 A/B 管理、被管理节点 SSH、PVE UI、授权 DNS 和运维入口；明确排除普通 worker 横向 SSH | 日常 sudo 使用命名用户和受控命令集；PVE 使用分离的人类账号 |
| `group:fleet-auditors` | 只读审计人员 | 只开放需要的 HTTPS/API/SSH 读取入口；不开放执行端口或配置端口 | PVE `Sys.Audit`、系统只读账号、服务只读凭据分别实施；Tailnet 组本身不授予这些权限 |
| `group:fleet-users` | 使用批准业务服务的人员 | 只到业务 HTTPS 或被批准的推理服务，不到节点 SSH、PVE、DNS 管理和备份端口 | 业务应用单独认证、授权和审计 |
| 设备身份标签 | 非人员身份的 M4 collector、A/B、PVE、NAS、worker、Studio/inference 等 | 由 `tagOwners` 限定可分配者；一机多角色前须证明每项权限必要 | 使用各服务自己的用户/令牌；设备标签不能代替服务端认证 |

实施次序：先读成员列表并标识每台设备 owner、MFA/密钥过期设置、离线状态和设备类型；然后生成旧策略与候选策略的逐流量差异；让策略测试覆盖原本依赖的正向流量及必须拒绝的横向访问、普通用户管理、审计写入和 Funnel；用官方 validate/preview 和独立 LAN/物理恢复路径批准候选；先试点单个人员组与一个非关键目标，真实新会话验证后再分批收敛。只有策略版本回读、新旧设备 SSH/PVE/DNS/HTTPS 探测、系统/应用权限与回滚均通过，才能扩大到全舰队。不能在写权限凭据缺失时通过修改标签、设备 ACL 或本地防火墙绕过策略流程。

### 2026-12-05 13:20 CST 关键节点 Tailnet 路径与 Studio 模型服务复验

MBP 再对 `unit-ops-01`、`unit-net-01`、M4、128G Studio、UM870 各发起 3 次 Tailnet ping，15/15 收到回应，全部经 `DERP(bjc)`，往返时延约 33–70 ms；同站点/跨站点直连未建立。网络兜底因此依赖可用的 DERP 中继与两端上网，不等于存在独立 WAN/物理链路备援。后续应在不同网络出口再次测 NAT 穿透与直连概率，并分别实测单位上游断网、Tailscale 协调服务中断时现存会话、DNS 与站内采集。

再次从 Tailnet SSH 只读检查 128G Studio：Model APFS 卷仍挂载于 `/Volumes/Model`，UUID 匹配，oMLX LaunchAgent 已加载，健康返回 `healthy`；引擎声明 2 个模型、`loaded_count=0`。匿名状态端点返回 401，符合认证保护。由此再次确认挂载正常但尚无模型载入/推理证据；现役配置和 TCC 未改动。

### 2026-12-05 13:43 CST 128G Studio Model 盘复核

用户报告 Model 盘已接到 128G Studio 后，从 MBP 经 `unit-mac-04` 严格 SSH 做只读复核：`/Volumes/Model` 当前挂载为 APFS，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；`com.local.work-agent.studio-omlx` LaunchAgent 已加载，`http://127.0.0.1:8000/health` 返回 `healthy`，引擎报告 `model_count=2`、`loaded_count=0`。只读目录清单显示外盘现有 `swift1.5-flashnext-mlx47`、`Swift1.5-Qwen3.8-Flash-Next-MLX-4.7bpw`、`ds4-DeepSeek-V4-Flash-0731-ds4f-q2`、`ds4-GLM-5.3-Flash-Q2` 等目录；当前引擎登记的两个模型仍是另一组本地模型，因此不自动改路由。外盘挂载和服务存活有新鲜证据；外盘模型发现、TCC 授权、实际加载与推理尚未验收。未读取/改写模型数据、未启动推理、未修改 TCC 或 oMLX 配置。

### 2026-12-05 13:55 CST 128G Studio 新网关状态复核

从 MBP 经严格固定主机密钥 SSH 只读核验 `unit-mac-04`：Model 卷为 APFS、UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，当前已挂载；旧 `com.local.work-agent.studio-omlx`、新 `com.omlx.gateway` 与 `com.omlx.autostart` 三个 LaunchAgent 均在运行。新 LiteLLM 网关 `127.0.0.1:4000` 与按需代理 `127.0.0.1:9000` 正在 loopback 监听；Tailscale Serve 将 `unit-mac-04:4000` 和其 MagicDNS 名称暴露为 Tailnet-only 服务。新网关 `/v1/models` 返回 HTTP 200；旧 `:8000/health` 也健康，但其旧引擎 `loaded_count=0`，不能把这项旧状态当作新网关是否加载模型的判据。新网关 `/health` 五秒请求无响应，本轮不判它健康；不触发推理、不改配置。Fleet Ops 现行库存另外登记：Qwen 外置模型 13 文件摘要一致、独立 oMLX 真实推理通过；此项引用库存记录，不等于本轮重复执行了推理。当前已证实 Model 盘挂载和 Tailnet 网关模型列表可读；网关故障切换、冷启动、持续推理与卸盘安全失败仍需单独验收。

### 2026-12-05 14:00 CST 存储副本检查

从 NAS 现有 SSH 用户只读查看 `/volume1`：Btrfs 数据卷约 11 TiB 可用，`backups/pve-vzdump`、`backups/fleet-state`、`backups/models-archive` 目录存在且归 `root:root`；`models-archive` 顶层当前没有归档项。因此目录存在不等于 Model 盘已有独立副本。Studio 侧当次 `tmutil destinationinfo` 在远程读取中超过观察时间并被停止，不能用这次结果判定 Time Machine 配置状态；Fleet Ops 最近登记仍显示 1 TB `TimeMachine` 卷未配置为备份目标。未发起大容量复制、未改 NAS 权限或 Time Machine 配置。Model 盘独立副本与 Time Machine 首次备份均需单列验收。


### 2026-12-05 12:50 CST Model 盘再核

经 `unit-mac-04` 已登记主机密钥的 Tailnet SSH 只读复核：`/Volumes/Model` 仍挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，APFS 卷可写；`com.local.work-agent.studio-omlx` 仍加载，`:8000/health` 返回 `healthy`，但实时摘要 `loaded_count=0`。安全读取认证 API 后，oMLX 当前目录配置只有 `~/.local/share/work-agent/models`；认证 `/v1/models` 返回的两个模型 ID 是 `MiniCPM5-1B-MLX` 与 `Qwen3-4B-Instruct-2507-MLX-4bit`，都不是外盘 `/Volumes/Model/models` 的现有目录（外盘目录树当前含 `cold-models`、`staging-mini`、若干 Swift/DS4 模型目录）。因此“Model 盘已挂到 Studio”已确认，“oMLX 已从该盘发现/加载模型”未成立。上一轮已读的启动器会拒绝非内置模型目录；在接入前还需核对应用可移动卷授权、启动器支持多目录及缺盘时的安全行为，并先准备逐文件备份与回滚。未改配置、未启动模型或推理。

### 2026-12-05 13:04 CST Model 盘现场复核

经 Tailnet SSH 对 `unit-mac-04` 再做只读复核：`/Volumes/Model` 当前在位，仍为 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`、APFS、可写；`com.local.work-agent.studio-omlx` 运行中，健康端点返回 `healthy`，运行态仍为 `loaded_count=0`。这确认用户报告的“Model 盘已挂载”与现场一致。12 月 5 日保存的应用权限回执 `20261205-studio-model-permission-recheck.LBPb3D03/gui-permission.json` 为 `REMOVABLE_ACCESS_DENIED`，随后回执显示 `external_alias_present=no`；本轮没有在 Studio 桌面上下文重测或修改 TCC。故当前结论是物理挂载已确认，oMLX 对外置卷的应用权限与模型发现/加载仍未验收；不得仅因 shell/SSH 能读盘就宣称模型服务接入完成。


### 2026-12-05 13:28 CST B 运维 HTTPS 证书信任复核

从 MBP 使用仓内 `ops/235h-field/preflight.py` 解析的登记公用叶证书，未关闭 TLS 校验，访问 `ops.remote.svc.unit.internal:9443`：`/healthz`、`/readyz`、`/ops/summary` 均返回 HTTP 200，远端均为 B `100.127.82.84`。使用系统默认信任库访问则因自签证书返回验证错误。故 DNS、B 服务及登记证书校验链当前有效；普通系统/浏览器信任尚未建立。不得以 `curl -k` 或关闭证书校验作为修复。后续应将登记 CA/证书以受控方式部署至授权客户端信任库，或改用受信任的内部 CA/证书自动化，并分别验证浏览器与原生客户端；证书更新时还需保留回滚副本。此次只读复核，没有更改信任库、DNS 或 Nginx。


### 2026-12-05 13:31 CST M4 现役采集器与新鲜维护账

从 MBP 检查两台 Mac 的 Fleet Ops 采集职责：M4 `unit-mac-03` 的 `~/.config/fleet-ops/host` 与 `hub` 均为 `unit-mac-03`，其 `com.fleetops.cycle` LaunchDaemon 正在按 5 分钟周期运行；13:30:23 的 `state.json` 是新鲜全网快照。`home-mac-01` 上同名 LaunchDaemon 文件虽在磁盘，但 job 不在 launchd 注册态；该机 `host` 不是 hub，周期脚本只做心跳转交，因此它本机的 state.json 停在 12 月 3 日属于旧副本，不能拿来判 M4 中枢采集停止。

M4 当前真实维护账 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，snapshot `FRESH`。周期采集最近报 `up=31`、`down=[embp2014,bwg2]`、`skipped=3`；新鲜维护检查中不少设备虽 `sample=UP`，但 `management_access`、网络性能、服务健康、更新及备份验收仍为 `PENDING`，bot 管理访问多为 `BLOCKED`。因此节点在线只证明采集路径可见，不代表账号、容错或服务验收通过。后续以 M4 hub 作为当前 Fleet Ops 全网状态入口，修复 `embp2014` 与 `bwg2` 的离线归因，并逐台推进阻塞项。


### 2026-12-05 13:34 CST 中枢、PVE 与 i9 物理网络实测

从 MBP 经各节点 SSH 只读读取 `ip -br link`、地址和默认路由；本次仅验证运行态，不改链路配置：

| 节点 | 在线主链路 | 备用接口实测 | 当前默认路由与结论 |
|---|---|---|---|
| A `unit-ops-01` | `enp171s0`，`192.168.77.31/24` | `enp170s0` 为 `NO-CARRIER`；`wlo1` DOWN | 网关 `192.168.77.1` 经 `enp171s0`；单链路 |
| B `unit-net-01` | `enp171s0`，`192.168.77.237/24` | `enp170s0` 为 `NO-CARRIER`；`wlo1` DOWN | 网关 `192.168.77.1` 经 `enp171s0`；单链路 |
| i9 `unit-node-04` | `enp3s0`，`192.168.77.215/24` | `wlo1` DOWN；未见第二条有线接口 | 网关 `192.168.77.1` 经 `enp3s0`；单链路 |
| PVE `285h-01` | `nic1` → `vmbr0`，`192.168.77.33/24` | `nic0` DOWN | 网关经 `vmbr0`；单链路 |
| PVE `unit-hv-03` | `nic1` → `vmbr0`，`192.168.77.35/24` | `nic0` DOWN | 网关经 `vmbr0`；单链路 |
| PVE `unit-hv-04`（旧 SSH 别名 `285h-02`） | `nic1` → `vmbr0`，`192.168.77.34/24` | `nic0` DOWN | 网关经 `vmbr0`；单链路 |
| PVE `exec-host-01` | `nic0` → `vmbr0`，`192.168.77.10/24` | 本次未见第二个物理口；`vmbr1` 是 `10.77.0.0/24` 隔离虚拟网络，不能计作上游备援 | 网关经 `vmbr0`；单链路 |

这些服务器目前的主要共同故障域是单位路由器/上游与单根活动链路。A/B 与 285H 的备用口有物理条件但无载波；先核对交换机端口 VLAN、静态地址/MAC 绑定和 PVE 桥接规划，再从现场逐台接线。禁止将第二口直接接入现有 LAN 后同时启用独立网桥/DHCP，以免形成二层环路或双默认路由。合适的有线方案应明确为交换机支持的 active-backup bond 或等价受控切换，保留主口地址与管理回程；每台维护窗口内先启用带自动回滚的候选，再用拔主线、恢复主线两轮实测。i9 的 Wi-Fi 是另一链路候选，但须确认其既有凭据、AP/上游是否独立，并在不影响主链路时验证路由优先级与回切。Tailnet/DERP 只覆盖互联网中继可达，不替代 LAN 上游、供电和控制面独立性。


### 2026-12-05 13:36 CST 备用接口配置面复核

只读核对可读的现役配置：A 的 `/etc/netplan/99-infra-ops.yaml` 已用 MAC 固定两个物理口；`enp171s0` 配静态 `192.168.77.31/24` 与默认路由 metric 100，`enp170s0` 禁 DHCP、无地址且无备用路由。它目前只是被稳定命名的空闲接口，不具备自动切换配置。B 的 Netplan 文件属 root，当前 SSH 运维账号不能无交互 sudo 读取；因此只知道内核态 `enp170s0` 无载波，不推断其持久配置。三台 PVE 的 `/etc/network/interfaces` 都将 `nic1` 作为 `vmbr0` 唯一 bridge port、静态管理地址挂在 `vmbr0`，`nic0` 是 `manual` 且未加入管理桥。

因此可实施候选是把第二个物理口纳入经验证的 active-backup bond，再把现有管理地址/默认路由留在 bond 上的 bridge；但必须先确认交换机/VLAN、DHCP 保留与 MAC 绑定、bond 主备 MAC 稳定性、MTU及虚机 bridge 行为。PVE 变更还需实体控制台或独立管理路径、保存 `/etc/network/interfaces` 完整回滚副本并设定自动恢复计时器，随后一台一台切换。当前没有写入或重载任何网络配置。


### 2026-12-05 13:37 CST 网络服务发现与健康链路复核

从 MBP 只读调用现役 HawkUI `http://127.0.0.1:3000/api/service-health`，HTTP 200，读数 `observed_at=1796448863`。在登记的活跃端点中，A/B 两台 CoreDNS 的解析目标、UDP 与 TCP 检查均为 `PASS`；B `infra-net-01-ops-https` 的地址、HTTPS 和 TLS 到期检查均为 `PASS`。这证明当前运维中枢已通过登记端点及固定证书信任验证网络服务；此前系统默认信任库/普通浏览器仍拒绝自签证书，是客户端系统信任分发问题，不是服务健康探针失败。端点清单仍归 Fleet Ops `inventory/hosts.toml`，本次未写运行态或修改登记。


### 2026-12-05 13:40 CST M4 Respire 记忆插件补丁修复

在 M4 `unit-mac-03` 发现 `gateway-respire-memory` 0.3.15 缺少仓内已归档的两项兼容修复：工具参数形态说明缺失，以及 CLI 业务失败 envelope 被折成 `invalid`。在改写前将 `memory-tools.mjs` 与 `runtime.mjs` 原件按原权限复制到私有回滚目录 `/Users/xiamingxing/.local/state/work-agent/closeouts/respire-patches.4Je2MWK9/`；原件 SHA-256 分别为 `edc93c57df28f238fc8fee92ba8b28a6991b01565181f47e7abd8d38e141c09e`、`8fe179d4af2b95cf44ff62026362f2f893a6691c240c7fa624616d64b1e3607c`。用仓内幂等脚本重放两个补丁，随后两文件 `node --check` 通过，脚本再次 `--check` 显示两补丁均已应用。

当前 `ai.risense.respire.runtime...` 与 off-host DB launchd 项均为已加载、PID `-`（无运行进程）；因此这证明插件文件已修复，不证明 Respire 运行时重载、真实记忆调用或写入/召回闭环通过。本次未启动/重启服务、未读写记忆内容、未接触凭据。下次原生运行时启动后仍需先做不含敏感内容的只读健康和召回验证，再考虑完整记忆读写验收。


### 2026-12-05 13:40 CST 单位 NAS 存储实况

从 MBP 经 `unit-nas-01` SSH 只读读取块设备与挂载状态：NAS `DH4300PLUS-F517` 运行约 3 天；四块约 3.6T 成员盘组成 md RAID5，状态 `active raid5 [4/4] [UUUU]`；Btrfs 数据卷 `/volume1` 约 10.9 TiB，已用约 41 GiB、可用约 11 TiB。另有约 12.7 TiB ext4 USB 盘挂载在 `/mnt/@usb/sda`。本轮只读到设备与容量，未验证该 USB 盘与阵列是否处于独立电源/机箱故障域，也未读取备份目录内容。先前记录中的 NAS 专用备份落点、PVE/VM 备份覆盖及异机恢复仍未验收；RAID 状态不得替代独立副本与恢复演练。

### 2026-12-05 14:08 CST Tailnet DNS 与跨网路径复核

在家用 MBP 上通过 Tailscale CLI 对 `unit-net-01` 与 `unit-ops-01` 各发起 2 次节点层 ping，均收到响应，但四次都经 `DERP(bjc)`，本次未建立直连。Tailnet 后端为 `Running`，当前设备视图含 25 个 peer。分别直接查询 A `100.127.82.84` 与 B `100.111.221.105` 的 `ops.remote.svc.unit.internal`，UDP 与 TCP 四次查询均返回 `100.127.82.84`。这证明两个 DNS 响应器在当前 MBP 路径上都可回答，不能证明服务目标故障时会切到 A；该名称目前仍固定指向 B。当前远程管理可用性依赖 Tailscale 控制面/DERP 与两端互联网出口，单位 LAN 断网、家中上游故障、DERP 故障及新会话恢复未在本轮演练。未修改 Tailnet、DNS、路由器或节点配置。

### 2026-12-05 14:10 CST M4 权威维护账复核

本次从 MBP 严格 SSH 到 `unit-mac-03`（Fleet Ops hub），在 M4 的 `~/Project/fleet-ops` 上运行同版只读 `maintenance_check.py --json`。M4 结果为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、库存 `OK`、快照 `FRESH`；37 条登记中有 33 份有效维护回执、4 条缺失（`nas`、`mbp-5-rex`、`lab-gw-01`、`unit-nas-01`）。各验收维度：identity 20 PASS/17 PENDING；management access 13 BLOCKED/24 PENDING；network performance 37 PENDING；service health 4 PASS/33 PENDING；monitoring 6 PASS/31 PENDING；updates 2 PASS/1 BLOCKED/34 PENDING；backup/restore 2 PASS/35 PENDING。14 个阻断节点包括 8 个 Bot、两台 worker VM、`embp2014`、`y7000p`、`aly` 和 `unit-studio-01`。

MBP 本地 `~/.local/state/fleet-ops/maintenance` 不存在，因此在 MBP 本地运行同一检查会把所有节点显示成缺回执；这是不同主机状态目录造成的作用域差异，不是 M4 的正式维护账。后续以 M4 运行态作为全网维护状态权威，MBP 只作管理客户端/备用观察点；生成或同步回执前必须先定义来源签名、版本、时间与冲突处理，不能把快照文件当作回执源。

### 2026-12-05 14:12 CST 128G Studio 在线状态复核

M4 维护快照在 14:10 将 `unit-mac-04` 记录为 `NO_ACCESS`。MBP 随后以 Tailnet 固定地址 `100.73.85.45` 和已登记主机密钥尝试 SSH，连接超时；Tailscale 状态读回该设备 `Online=false`、最后活动时间 `2026-12-05T06:00:00Z`（CST 14:00）、当前无端点地址。因此截至本次复核，128G Studio 以及其 Model 盘服务不能远程验收。13:55 的历史现场曾确认 Model 卷挂载且网关监听，不可当作当前在线证据。原因未判定；需现场确认供电/网络并观察 FileVault 解锁与登录状态后再继续，不能因设备离线去变更模型配置或重新挂盘。

### 2026-12-05 14:13 CST Tailnet 设备归属与标签抽样

MBP 本地 Tailscale 状态快照列出 25 个 peer；其中 23 个设备共享同一个 Tailnet `UserID`，另外 2 个属于第二个 `UserID`。可见标签计数为 `worker=8`、`inference=5`、`hv=4`、`hub=2`、`storage=2`、`net=1`、`client-limited=1`、`ops=1`；peer 中 `home-mac-02`、`mobile-phone-01` 与 `unit-mac-04` 当前离线。该 CLI 视图只能显示设备归属 ID 与设备标签，不能替代成员目录、组成员清单、`tagOwners`、Grants 或设备姿态策略读回，也不能据此给人自动分组。策略写入前仍需通过官方管理面核对人员 MFA、组成员与宽权限流；当前未更改任何 Tailnet 策略。

### 2026-12-05 14:14 CST i9 备用网络现场状态

经 MBP SSH 对 `unit-node-04` 做只读复核：`enp3s0`（MAC `00:e0:4c:b5:03:41`）为唯一 `UP` 的物理链路，DHCP 地址 `192.168.77.215/24`、默认路由经 `192.168.77.1`、metric 100；Wi-Fi `wlo1` 当前 `DOWN`，即使 `/etc/netplan/99-i9-mac.yaml` 文件存在，也不能据此宣称无线备用已就绪。该节点目前仍是单活动出口。未读取或输出 Wi-Fi 密码，未更改网络配置；实际热点接入、断开有线后的新 SSH/worker 测试和回切仍需维护窗口。

### 2026-12-05 14:31 CST PVE 审计账号 HTTPS 验收

用户运行 `verify-audit-https.py` 完成 `unit-hv-01`、`unit-hv-02`、`unit-hv-03` 三台 PVE 的具名审计账号验收，三台均为匿名请求 `401`、登录成功、节点状态 `200`、系统日志 `403`，总状态 `PASS`。结合此前 `unit-hv-04` 同样通过的回执，四台节点的只读审计入口均已完成在线权限边界验证。凭据只在交互终端输入，未进入回执。该验收仅证明 PVE 节点审计权限；不代表 Tailnet 组策略或全舰队账号分组已完成。

现场预检在修正摘要源判据后重新运行：本机处于家庭网络，单位路由器及 LAN SSH 按设计记为 `BLOCKED/no_direct_router_route`；A、B Tailnet SSH 和网关读数均通过。两台 DNS 的 UDP/TCP A 与 SOA 序列均通过，原生 DNS 通过，B 的已验证 HTTPS 摘要返回 `source=unit-mac-03` 且新鲜，因此摘要检查现为 `PASS`。报告整体 `checks_passed=false` 是因为家庭侧无法验证单位路由器与 LAN 路径，不应误读为 Tailnet 中枢或摘要服务故障。该预检验证的是观测路径；A 的 HTTPS 9443 仍未证明可接管 B 的 HTTPS 服务。

14:38 CST 再读 Tailnet 状态，`unit-mac-04` 仍为 `Online=false`，最后活动为 14:02 CST；Model 卷挂载及 oMLX 状态尚无新证据，继续等待 Studio 恢复在线后复核。

### 2026-12-05 14:46 CST FileVault 远程恢复路径补充

Apple 当前平台安全文档说明：Apple 芯片 Mac 运行 macOS 26 或更新版本，且预先启用 Remote Login、重启后网络可用时，FileVault 可通过 SSH 解锁。该能力可能避免计划外重启后必须有人到机器前输入密码，但不能仅凭机型或历史 SSH 成功推定已就绪。对 `unit-mac-04` 的 macOS 版本、解锁前以太网连接和 SSH 解锁能力目前均未取得现场读数；当前 Tailscale `Online=false`、Tailnet SSH 超时，所以不能从 Tailscale 路径解锁，也不能断言只能现场处理。

恢复后将按以下顺序验收，不关闭 FileVault、不启用自动登录、不把 SSH 暴露到公网：① 读取机型架构和 macOS 版本；若为 Apple 芯片且 macOS 26+，检查 Remote Login 与防火墙；② 使用路由器 DHCP 保留的有线地址，从受信任的管理 LAN 做一次 FileVault 锁定后的受控重启与 SSH 解锁演练；③ 解锁后确认 Tailscale、Model 卷、网关与真实模型服务恢复；④ 配置并验证断电后自动启动，接入 UPS 后检查供电中断告警与安全关机。仅当局域网 SSH 解锁演练通过，才将此节点标记为“无需现场解锁的恢复路径已验证”。若系统版本较旧、重启前网络不可用或硬件故障，则仍需现场解锁/排障；UPS 与自动启动降低故障发生和停机概率，但本身不会解锁 FileVault。计划内重启可另评估一次性授权重启能力，不把它当作突然掉电的兜底。

### 2026-12-05 14:56 CST 128G Studio 远程恢复实测状态

MBP 本机 Tailscale 后端为 `Running`，`unit-mac-04` 仍为 `Online=false`，最后活动时间 `2026-12-05T06:02:46.1Z`（CST 14:02），SSH 入口因设备离线而不可用。故当前无法从远端判断主机是处于 FileVault 预启动锁屏、macOS 尚未启动，还是供电/物理网络故障；13:55 及之前的 Model 盘和网关结果只能作为历史状态。对“是否必须本人到场”的结论仍是条件式：如果设备符合 Apple Silicon + macOS 26+、重启前 Remote Login 已启用且预启动阶段网络可用，SSH FileVault 解锁可能免现场；这台机器没有完成这些条件核验及一次锁定状态下的 SSH 解锁演练，不能承诺突然重启后远程恢复。若设备无法上电、固件/网络未启动、无法建立可信 LAN 路径或 SSH 解锁不支持，仍需现场处理。

下一步不做远程配置变更或盲目重启。待设备重新在线后，只读确认 macOS 版本、芯片、Remote Login、固定有线 DHCP 保留、启动后网络与 FileVault 状态；再安排一次有人监看、可现场中止/恢复的锁定状态演练。另将“断电后自动开机”“锁盘后网络可达”“SSH FileVault 解锁”“登录后服务恢复”作为四个独立验收项，分别留回执；UPS 只覆盖供电风险，不替代解锁凭据或远程通道。当前未读取/写入密码、恢复密钥或用户资料，也未修改 FileVault、自动登录及 Tailnet 策略。

### 2026-12-05 14:57 CST M4 全舰队维护账新鲜复核

从家用网络的 MBP 以严格 SSH 连接 M4 `unit-mac-03`，在维护账主机上运行同版只读 `maintenance_check.py`。结果仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，库存 `OK`、快照 `FRESH`，样本年龄约 181 秒。i9 `compute-i9-01`、A/B、四台 PVE、NAS、Bot 节点和两台 Studio（除不可达的 128G Studio 外）均有 `UP` 样本；128G Studio `unit-mac-04` 仍是 `NO_ACCESS`。`bot-01` 至 `bot-08` 有多台当前样本 `UP`，但管理访问仍 `BLOCKED`，说明可观测在线并未自动赋予可运维权限。NAS 维护回执缺失、若干节点的管理访问/网络性能/备份恢复仍待验。该轮只读复核没有改变维护账结果；后续应优先处理已在线节点的账号/访问验收与缺失回执，再处理需现场的单链路和 FileVault 演练。

### 2026-12-05 14:43 CST Tailnet ACL 与 DNS API 只读审计

从 MBP Keychain 认证的只读 API 快照读取了当前 Tailnet 管理面（9 个端点均 HTTP 200，快照位于 MBP 私有 closeout）。当前策略有 25 条 Grants、2 条 SSH 规则、10 个 `tagOwners`，但没有 `groups` 定义。管理员规则 `autogroup:admin → *` 加 `ip:*` 是广泛网络访问；另外 `autogroup:admin → autogroup:internet` 明确允许互联网目的访问。其余角色规则允许 hub/ops 跨角色管理多类节点；Grants 会叠加，不能把更窄规则当作对既有通配权限的覆盖。虽然设备侧已有 `hub`、`ops`、`net`、`hv`、`inference`、`storage`、`worker`、`client-limited` 标签，但这只代表机器角色，不代表人员已按职责分组。当前不修改生产策略。

账号与 Tailnet 收敛顺序：先从官方成员目录核对真实人员、管理员身份、MFA 与设备归属；再定义最小人员组（平台管理员、日常运维、只读审计、服务开发/推理使用者）及每组负责人；机器继续按现有角色 Tag 分类，服务身份使用独立、可轮换凭据；随后逐条构建 policy 测试，覆盖允许/拒绝、跨组、互联网出站、SSH 用户范围与 break-glass 恢复；保留策略版本和可回滚副本，分阶段收窄通配 Grants，并通过 API 原生读回与两个独立管理端验证。不得从设备 `UserID` 猜测人员组，也不得在管理员成员和紧急恢复验证前移除通配管理员规则。

DNS API 快照中，`dns-split` 明确返回 `remote.svc.unit.internal` 的 A、B 两个 nameserver；独立 `dns-nameservers` 资源的 `dns` 列表为空，`dns-searchpaths` 为空。此处只记录各资源原始语义，不把 nameserver 空列表误判为 split DNS 失效；后续需依据 API schema 和客户端原生解析测试，核对受限域名实际由哪两台服务器回答。Tailnet `services` 资源当前 `vipServices` 为空，因此服务入口尚未使用 Tailscale VIP Services；当前以 MagicDNS 与现有 CoreDNS split DNS 为准，不把空资源等同于没有服务。

### 2026-12-05 15:09 CST Bot 账号与 worker 权限基线

经 MBP 对 `bot-01` 至 `bot-08` 做严格主机密钥校验的只读 SSH 盘点，8/8 root SSH 可达；八台 root `authorized_keys` 均含相同三把获准公钥（本次仅比对指纹，未回显公钥内容）。`bot-01` 有 `bot` 普通账号但不在 sudo 组；其余七台没有 UID≥1000 的普通用户。`bot-01` 已完成具名 `ops` 密钥登录试点：ops 属 sudo 组、密码锁定、sudoers 为全权限免密，`visudo` 校验与新 SSH 会话中的 `sudo -n id -u` 均通过，root SSH 保留。该结果仅覆盖 bot-01，不视为全池账号标准化完成。

批量试点在 bots 02–08 的无写入预检阶段发现系统均未安装 sudo，且 `/etc/sudoers` 与 `/etc/sudoers.d` 不存在；因此未安装软件包、未留下 `ops` 账号或 sudoers 残留，不能把 bot-01 的配置直接复制到其他节点。主动 worker 角色需按节点逐台先确认恢复入口、包管理和任务运行身份，再制定有回退的账号/提权部署批次。

`worker.service` 当前仅在 bot-01–04 与 bot-06 活跃，均以 root 运行，单元 SHA-256 与仓内 `services/lb-worker/worker.service` 一致；bot-05/07/08 没有该服务，本轮不把它们当作 worker 主机。root 运行 worker 是后续最小权限整改候选，但尚未变更：需先核对工作目录、任务文件、socket/设备访问、子进程所需权限和回滚路径，并在一台非关键 worker 影子验证后再滚动迁移。当前在线/SSH 可达只证明通道，不构成管理访问、网络容错或服务健康全部验收。

本轮再从五台活跃 worker 现场只读核对：bot-01/02/03/04/06 的 `worker.service` 均 active，TCP 8080 均绑定 `0.0.0.0`，各自 nftables `INPUT` 默认策略均为 `accept`。bot-01 的实际规则包含 Tailscale 自动链，但没有阻断普通 LAN 入站 8080 的规则；因此服务并非仅绑定 Tailnet。尚未验证交换机、路由器或上游 ACL 对 8080 的边界，不能称公网可达，但已证实执行池的主机本地防火墙没有对该端口实施默认拒绝。

源码风险评估：`/jobs` 的鉴权不是普通 X-Token，而是 HMAC 签名；现场读取五台 Bot 的 `/health` 均报告 `auth/lease/domain/target_host/concurrency/persist/cancel=true`、`require_target_host=true`、`running=0`、`queued=0`。这些守卫限制调用身份、租约和目标，但允许的命令仍包括 `python3`、`python`、`bash`、`sh`、`node`、`curl`、`wget`、`jq`、`cat`、`ls`、`docker`，参数由请求提供；满足 HMAC、租约、域和目标约束的任务仍可运行 Python/shell 代码。结合服务以 root 运行，持有有效签名密钥的调用方在获准任务范围内可执行 root 权限代码。风险高，但不能只靠新增 `ops` 用户解决。

调用面只读审计：当前 `scripts/daily_jobs.sh` 的两个目标是 `192.168.77.11:8080` 与 `.12:8080`（PVE VM 101/102），不是 Bot；`bot_dispatch_probe.py --mode offline` 扫描 MBP 上登记的工作区代码未发现 `lb-task` Bot 客户端，声明的 Bot 派工目标为 0。离线探针不证明全网无临时/仓外调用方，五台现场 health 的运行/排队计数为 0 也只代表采样时没有在途任务。因此 8080 的实际消费面仍需以日志、调用端和 Tailnet/路由器策略补证，不能据离线扫描直接封口。

后续处置顺序：先确认各机 HMAC 密钥的身份/持有者与全部真实调用来源；再建立负向/回滚验证，把入站限制到批准的调度端和运维端；随后在一台非关键 worker 影子验证专用低权限服务账户、状态库/任务目录最小访问、systemd 沙箱和现有任务兼容；最后把通用命令执行迁移为固定注册任务接口并分批验收。完成前不声称 worker 权限已收敛，也不在未知调用源时盲目封闭 8080。

### 2026-12-05 15:18 CST Worker 凭据和 rootless 迁移前置事实

五台活跃 worker 的 `/opt/lb-worker/app.py` SHA-256 均与当前仓内文件相同；`worker.service` 仍以 root 运行。有效路径由 unit 环境变量指向 `/etc/lb-worker/auth.key`、`placement.key`、`leases.json`、`/etc/lb-worker/epoch` 与 `/var/lib/lb-worker/state.sqlite`（本轮仅读取变量名与路径，未读值）。HMAC 与 placement key 文件均为 `600 root:root`，其父目录 `/etc/lb-worker` 为 `700 root:root`；两种密钥在五台间均为 5 个不同的 SHA-256 指纹，未共享同一把密钥。`/var/lib/lb-worker` 为 `700 root:root`，`/opt/lb-worker` 为 `755 root:root`。这些权限说明不能仅把 `User=root` 改为普通用户：服务将失去密钥、租约文件和状态库目录的读取/写入权限。

rootless 影子方案须同时处理：以 systemd `LoadCredential=` 将 HMAC/placement 凭据只读交给专用服务用户；用 `StateDirectory=` 或经审计的迁移步骤将状态目录交给服务用户且保留 SQLite/WAL/备份；只读安装代码；按已批准任务需求配置文件、网络和设备访问；逐项开启 `NoNewPrivileges`、文件系统保护和 capabilities 限制。先在非关键节点保存权限/数据库前像、停止前确认队列为空，切换后验证 health 守卫、受控任务、重启持久化与回滚；在任务协议改为固定注册任务前，不把 systemd 限制等同于完整隔离。

### 2026-12-05 15:20 CST 128G Studio 与外置盘当前运行态

从 MBP 通过现有 SSH 主机别名只读连接 `unit-mac-04`：机器在线，启动时间 14:02；Tailnet 状态列出该节点在线，LAN 地址为 `192.168.77.204`。2TB `/Volumes/Model` 已挂载，约 915 GiB 已用、993 GiB 可用，模型树在 `/Volumes/Model/omlx/models-active`；1TB `/Volumes/TimeMachine` 也已挂载，APFS、SMART `Verified`。但 `tmutil destinationinfo` 明确返回无备份目标，故当前只是接盘，不是已配置/已验证的 Time Machine 备份。

oMLX `/health` 返回 200，默认模型 `MiniCPM5-1B-MLX`，`model_count=2`、`loaded_count=0`。`com.local.work-agent.studio-omlx`、`com.omlx.gateway`、`com.omlx.autostart` 与 `com.omlx.resident` 均已加载；运行进程及模型目录位于 Model 外置卷。该结果纠正了 13:11 历史笔记中的“当前配置路径不在外置卷”判断，但仍不能证明任一模型已加载或推理成功。当前边界：不重启、不卸载卷、不更改 TCC/服务；下一验收需从受支持的 oMLX 管理入口启动一个已登记模型，确认模型实际驻留并完成本机受控推理，然后确认缺盘启动行为与恢复方式。Time Machine 目标需另行在 macOS 设置中配置并完成首次备份/恢复抽查。

同一时点只读电源/解锁检查：FileVault 为 `On`，`pmset -g custom` 显示 AC `sleep=0`，但 `autorestart=0`；Tailscale macOS system extension 进程存在。可确认的改进缺口是断电恢复后自动开机尚未启用；该项与 FileVault 解锁是两个不同层次。计划内重启可评估一次性授权重启路径；意外断电冷启动仍要通过现场或预先配置并验证的 FileVault 解锁通道，不能把自动登录当作解法。此轮未改电源策略、FileVault 或登录策略。

### 2026-12-05 15:53 CST 用户提供的 macOS panic 与 128G Studio 可达性复查

用户提供的 panic 报告显示 `userspace watchdog timeout`，触发点是 `WindowServer` 两次 induced crashes 后 123 秒没有成功 check-in；报告还显示 compressor segments 达 100% limit、90 个 swapfiles，但 swap space 为 OK。Epoch 换算为 `Boot=2026-12-04 15:27:26 CST`、`Calendar=2026-12-05 14:02:02 CST`，二者相差 81,276 秒，与报告服务累计运行约 81,275 秒相符。因此 14:02 是该 panic 发生时刻，不是这份报告所示的启动时刻。内存压力是重要相关线索，单份报告不能证明它导致 WindowServer 崩溃；回溯只列出 Apple watchdog，`last started kext=autofs` 也不能单独确定根因。

15:51–15:53 CST 当前只读复测：MBP 的 Tailscale 后端为 `Running`，`unit-mac-04`（Tailnet `100.73.85.45`）状态 `Online=false`，管理面 `LastSeen=15:30 CST`。从单位 M4 `unit-mac-03` 对 `192.168.77.204` 连续三次测得 ICMP 成功且 TCP 22 开放；同一来源上 TCP 4000、8000 关闭。MBP 直接访问单位 LAN 的 SSH 超时，符合当前不在该 LAN 的路径限制，不能反证 M4 侧读数。结论：15:53 的证据不支持“主机完全无响应”，而支持 LAN 网络栈和 SSH 监听仍工作；但 Tailnet 已离线、oMLX 两个端口未监听，且尚未获得有效 SSH 登录/身份回读，不能确认桌面、FileVault、进程或 Model 卷当前状态。panic 日志的 14:02 时间早于 Tailnet 最近在线的 15:30，故它不能单独解释 15:30 之后的断连，也尚未证明是同一台物理机器产生的日志。

后续处置：不盲目重启、不卸载 Model 盘、不重复推理。先由现场确认屏幕状态与 panic 文件所在机器；若为登录窗口，记录后再登录桌面，复测 Tailnet、SSH 认证、Model 卷及两个 oMLX 端口；若桌面仍可用，先保存该 panic 文件，再只读收集同一时间窗口的 WindowServer 崩溃记录、`memory_pressure`/`vm_stat`、外设列表与启动/睡眠事件。若下一次重现，记录发生时间、显示器/扩展坞/USB 外设和当时负载，按一次只移除非关键外设的方式隔离；保留 Model 盘连接，避免把模型数据卷当作首个拔除对象。未完成跨事件日志关联前，归因保持未判定。

### 2026-12-05 15:57 CST 单位 Mac 无图形登录运行能力只读抽查

Apple 的启动域划分是关键：放在 `/Library/LaunchDaemons` 的 LaunchDaemon 由系统 `launchd` 管理，可在任何用户登录前启动；用户目录 `~/Library/LaunchAgents` 的 LaunchAgent 代表该用户运行，需要用户登录。当前单位 M4 `unit-mac-03` 上 `com.fleetops.cycle` 实际位于 `/Users/xiamingxing/Library/LaunchAgents/`，`launchctl list` 显示已加载；因此 Fleet Ops 周期采集目前有用户会话依赖，重启停在登录窗口时不能假定它会运行。只读查看 `unit-mac-01`、`unit-mac-02` 的 `/Library/LaunchDaemons`，两机均有 `com.local.work-agent.studio-health` 与 `com.local.work-agent.studio-omlx`，其 plist 为 `RunAtLoad=true`、`UserName=xiamingxing`；这表明 launchd 配置并不要求 Aqua 图形登录，但本次没有在锁屏启动后验证端口/模型服务可用，不能据此宣称服务无头验收通过。`unit-mac-04` 当前无法通过 M4 SSH 登录，其 plist 启动域和服务状态未知。

设计结论：管理、采集、健康检查、Tailscale/SSH 与不需要窗口服务器的后端应使用系统 LaunchDaemon（尽量用专用非管理员服务身份；凭据用受控文件权限/钥匙串适用方式交付），并显式处理依赖网络、外置 Model 卷 UUID 和 FileVault 解锁时序；菜单栏、桌面自动化、需要 Aqua/WindowServer 的应用仍属于图形用户会话，不应伪装成系统守护进程。FileVault 开启时 macOS 禁用自动登录，且“系统服务能在登录前启动”不等于加密 Data 卷已解锁；Apple Silicon + macOS 26+ 在 Remote Login 预先开启且网络可用时支持 SSH 解锁 FileVault，但每台仍须现场读取版本/策略并完成有人监看的受控解锁演练。当前建议优先把 `unit-mac-03` 的 Fleet Ops 采集器评估迁入系统服务域，先做配置、权限、日志和回滚设计；`unit-mac-04` 恢复后再核实其自管 oMLX/外置卷依赖，不关闭 FileVault、不启用自动登录、不直接迁移运行配置。

### 2026-12-05 18:21 CST CLI-only Tailscale 冷启动准备复核

从 MBP 只读检查四台单位 Mac，并检查当前尾网连接：`unit-mac-01` Tailnet 在线，`/Applications/Tailscale.app` 存在、`com.tailscale.tailscaled` 系统 LaunchDaemon 未加载；FileVault Off。`unit-mac-02` 与 M4 `unit-mac-03` Tailnet 在线、Tailscale App 不存在，分别有 `/Library/LaunchDaemons/sh.brew.tailscale.plist` 和 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`；两机 FileVault On。三台的 sudo 均要求交互式管理员认证。`unit-mac-04` Tailnet 仍 Offline，现场修复其 SSH 管理授权后再评估。02/03 的当前在线证明 daemon 数据路径此刻可用；它们的 `/dev/console` 均返回 `xiamingxing`，所以尚未完成“重启后停在登录窗口”的验收。没有执行安装、卸载、重启或策略改动。

到单位后的受控顺序：先验 02，再验 01，最后验权威采集器 03；04 等 SSH/现场身份恢复后单独处理。每台重启后停在 macOS 登录窗口，不输入图形账户，分别从 MBP 验证 Tailnet peer、严格 SSH 主机密钥、daemon 加载状态和服务探针；03 完成后再刷新 Fleet Ops 权威快照。02/03 已具备 CLI daemon，不重复安装；只做受控重启验收。01 切换前先保证同一单位 LAN 上有独立 SSH 恢复路径、管理员可交互认证、CLI-only 官方安装包来源与版本已核对，并准备好尾网重新授权；Tailscale macOS 客户端变体切换会中断现有尾网管理，不能远程无感替换。04 当前离线，不能预置或宣称完成。

FileVault On 的机器必须把“登录图形桌面”“FileVault 解锁”“Tailscale daemon 启动”分成三个验收面。CLI-only 不关闭 FileVault、不启用自动登录，也不绕过启动卷解锁；如果冷启动后网络栈尚未提供受支持的远程 FileVault 解锁路径，尾网不可达是预期恢复边界，需要现场解锁或完成单机受控的 Apple Silicon SSH 解锁演练。所有 Mac 的自动重启/断电恢复和服务是否无头启动也需分别验收。当前没有完成任何一台新的 loginwindow 冷启动验收。

### 2026-12-05 18:27 CST A/B DNS 双点与业务入口单点复测

从 MBP 家庭网络复测 A `100.111.221.105` 与 B `100.127.82.84`：两者 `tailscale ping` 均成功（分别约 75ms/50ms）；两台 DNS 的 UDP 与 TCP 查询均返回 `ops.remote.svc.unit.internal A 100.127.82.84`，MBP 原生解析也返回相同地址。B 的 `:9443/healthz` 以标准 TLS 校验访问失败，curl verify 18（证书自签）；仅用于区分应用可达性时，跳过校验得到 HTTP 200。A/B 双 DNS 目前只保证名称解析有两个服务端，记录仍单指 B，所以不构成业务入口故障转移；B 的 TLS 信任链也仍不合格。没有修改 DNS、ACL、证书或 Nginx。下一阶段应先完成受信 HTTPS，再验证 A 是否具备同等业务副本与 Tailnet 入口，之后才可设计 Tailscale VIP Service 或其他客户端可用的健康切换；不要把 DNS 双解析器或 `curl -k` 当成业务 HA 验收。

### 2026-12-05 18:28 CST MBP 家庭双链路现场读数

在 MBP 当前家庭网络上读取服务顺序、接口、默认路由并分别以有线/无线源地址探测路由器：默认路由走 USB 千兆接口 `en7`（`192.168.31.53`）；Wi-Fi `en0`（`192.168.31.202`）也已连接同一网关。两接口各向 `192.168.31.1` 发 2 次 ICMP，均 0% 丢包；Wi-Fi RTT 约 19–22ms，有线约 3–5ms。服务列表仍有 `AX88179A` 静态单位网配置 `192.168.77.2/24`，但当前硬件地址为 null、接口缺席；没有改动该服务或网络优先级，因为它是现场单位 LAN 恢复配置，不能在家中擅自禁用。以上只证明两条家庭本地链路此刻都通到网关，不证明自动切换、外网连续性或单位 LAN 备用恢复。

### 2026-12-05 18:31 CST Tailnet 现役策略与设备标签只读回读

经 MBP → A `unit-ops-01` 的已验证 SSH 路径，使用既有受限观察凭据只读读取 ACL、设备、用户与 VIP Services，并将候选送官方 `validate`（未调用策略写入接口）。前后 ETag 一致，`end_to_end_acl_unchanged=true`。此刻现役数据为：28 台授权设备、25 台有设备标签、`tagOwners` 10 项、25 条 grants、0 个具名人员组、0 个 VIP Services、没有 `src=* / dst=* / ip=*` 通配 grant。设备查询能报告的启用路由只有 `mini-home-01` 的 `0.0.0.0/0` 与 `::/0`。与 12 月 4 日候选基线相比，`derpMap`、`grants`、`ssh`、`tagOwners` 已变化，设备角色输入也有变化，故旧候选不能直接 rebase/提交，当前验证结果未返回候选通过项。观察凭据缺少 `users:read`；用户端点返回 404、控制面查询无法给出具名成员清单，设备归属的单一用户字段不能代替成员名册。`tailscale status` 同时显示 22 个 peer 在线、`unit-mac-04` 离线，在线 peer 均有标签。接续账号分组时需先由有权管理员提供可信名册，再按人员组、机器标签、OS 账号和服务身份分开设计；不能从设备标签推定人员授权。控制面与读数源均已确认，但成员分组和 VIP 服务仍待落实。

### 2026-12-05 15:25 CST 单位四台 Mac 的断电恢复设置只读普查

MBP 通过现有 SSH 别名对 `unit-mac-01` 至 `unit-mac-04` 逐台只读核对 FileVault 与 AC `autorestart`：四台均可 SSH；FileVault 分别为 01 Off、02/03/04 On；AC `autorestart` 分别为 01/02/03=`1`、04=`0`。因此 128G Studio 是此四台中唯一确认未启用“断电恢复后自动开机”的节点。对 04 执行 `sudo -n pmset -a autorestart 1` 时系统要求管理员密码，命令未执行、配置未变。此设置需由 ops 本人通过交互式 SSH 输入 Studio 管理员密码后才能启用；完成后复查 AC 字段。即使开启，FileVault 意外冷启动仍须另有解锁路径；当前未证明该路径可远程完成。

### 2026-12-05 15:32 CST 128G Studio 双推理栈与 Model 盘实测

补查 `unit-mac-04` 的只读配置后，确认有两套不同用途的 oMLX 运行面：系统 oMLX App 的 `~/.omlx/settings.json` 把 `model_dir` 指向内置 `~/.local/share/work-agent/models`（两模型合计约 2.7 GiB），其 `:8000/health` 为 200、`loaded_count=0`；Model 盘上另有自管推理树 `/Volumes/Model/omlx`（约 19 GiB，权重在 `weights-local`，目录 `models-active` 提供别名），且 `/Volumes/Model/omlx/bin/omlx status` 曾读到 11 个模型服务 active。自管网关只监听 `127.0.0.1:4000`，`/health/liveliness` 与 `/health/readiness` 返回 200；模型服务端口由自管脚本启动，部分回环端口可读到 `/v1/models`。README 记载的 `/opt/homebrew/bin/omlx` 在该机不存在，实际可执行入口是 Model 卷内脚本。这些发现表明 Model 盘并非空置，但“ App 默认模型目录迁移”尚未做；两套栈不可混作一个 `loaded_count`。

为验收外置权重，本轮发起了一次 `omlx test coding-fast` 短提示推理请求。命令没有回传完成结果；等待期间经 Tailnet SSH 超时，随后从 MBP 和 `unit-mac-03` 对 `unit-mac-04` 的 Tailnet、LAN 22/4000/8000 连接均超时或报告 Host is down。关联性尚未证明，不能归因于推理请求。现在不重发、不远程重启；待节点恢复后先核对机器/启动时间、模型服务和日志，再决定是否重做一次受控推理。此次没有改模型配置、路由或服务定义。

### 2026-12-05 15:35 CST 128G Studio LAN SSH 与身份复核

从 MBP 经 `unit-mac-03` 的现场 LAN 复查已能 ping 通 `192.168.77.204`，TCP 22 建连成功；对端拒绝已配置 SSH 公钥。LAN 端呈现的 SSH host key 指纹与先前 Tailnet 地址 `100.73.85.45` 的已知主机指纹相同，支持目标仍为原 `unit-mac-04`。所以前一时刻的 Tailnet/管理连接超时不等于主机掉电；目前能确认的是主机网络栈和 sshd 在 LAN 可达，但公钥认证不通。FileVault 预启动界面/锁盘状态仍未直接观察；可能需要交互式账号密码走预启动解锁，但须由用户在终端输入，不能据此把预启动状态写成已证实。没有执行重启或再次推理。

### 2026-12-05 15:43 CST 128G Studio 远程通道复测

再次从 MBP 经 `unit-mac-03` 探测 `192.168.77.204`：ICMP 2/2 成功，TCP 22 可建立；随后以已登记 HostKeyAlias 与严格主机密钥策略尝试 ProxyJump，只使用现有公钥，返回 `Permission denied (publickey,password,keyboard-interactive)`。因此当前已确认 LAN 路径、目标 SSH 守护进程与主机身份可达，但没有可用的公钥认证；尚不能判明 FileVault 预启动、普通登录窗口或 SSH 授权配置哪一种。没有尝试密码、没有重启、没有再次推理。

下一步由 ops 在 MBP 本机终端交互式 SSH 输入 Studio 登录密码（若该 SSH 入口接受密码）；密码不得复制到聊天或回执。若得到 `System successfully unlocked` 或会话建立，则立即新开只读会话核对启动时间、macOS/芯片版本、FileVault 状态、Remote Login、`autorestart`、Tailnet、Model UUID/挂载与 Time Machine 目标。若密码认证被拒或 SSH 连接中断，依据现场显示器判断是否需现场登录；不要重复尝试、重启、重发推理或假设 Model 卷和服务当前状态。Apple 芯片 + macOS 26+ 的 SSH FileVault 解锁还须预先开启 Remote Login 且预启动网络可用，必须通过一次受控锁定演练才算该机远程恢复路径验收完成。

### 2026-12-05 15:46 CST Fleet Ops 维护账运行权威核验

从 MBP 经固定 SSH 访问 `unit-mac-03`，在其 Fleet Ops 工作树运行 `tools/maintenance_check.py --summary` 与 `--json`：结果 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、库存 `OK`、快照 `FRESH`，检查对象 37 台；其中 19 个 PENDING 节点的探针样本为 `UP`。在 M4 上 `launchctl list` 显示 `com.fleetops.cycle` 已加载，PID 2465。独立 SSH 查询 Fleet Ops 别名 `control-01` 返回主机名 `mini-home-01`，未发现 `com.fleetops.cycle` 加载项。该实测支持 M4 是当前周期采集/维护账运行端，而不是 `control-01`。

交叉审阅 `fleet-ops/docs/RUNBOOK-machine-maintenance.md` 发现其仍写着“在中央 control-01 查询正式验收进度”，与当前运行态不符。该 Fleet Ops 工作树有大量未提交文件且 `main` 落后 `origin/main` 13 个提交；为保护共享改动，本轮没有修改或同步该仓。后续任何官方维护回执仍须写到实际权威的 M4 `~/.local/state/fleet-ops/maintenance/`，但在其 owner 复核并修正文档前，不批量写入回执；本轮只读，无回执变更。


### 2026-12-05 16:02 CST `unit-mac-04` 重启后管理恢复处理

MBP 本机复测：Tailscale 后端 `Running`；`unit-mac-04`（`100.73.85.45`）`Online=false`，管理面最近在线时间为 2026-12-05 15:30 CST；严格非交互 SSH 超时。此前经单位 M4 中继的最新样本显示 LAN 22/4000/8000 均未建立连接。当前无法安全地对 04 远程改启动项、切换客户端或重启；既缺目标机状态，也缺可用的远程回滚链。本轮只完成只读核验与现场步骤准备，没有改动 04。

运行形态结论按 Tailscale 官方 macOS 变体区分：Standalone / Mac App Store 图形客户端运行在用户会话里，登录窗口阶段不能据此期待 Tailnet 在线；官方 CLI-only `tailscaled` 变体可以在登录前运行，但它是另一种部署形态，官方建议仅由熟悉 macOS 系统管理的管理员用于无人值守场景。Windows 的 unattended 开关不是 macOS 解法，`TailscaleStartOnLogin` 也只是用户登录后启动应用。不要在不可达的 04 上远程并装或切换变体；官方切换步骤要求移除原 App 并重启，失去链路时无法兜底。保留 FileVault，不启用自动登录。

周一现场一次性处置顺序：① 先确认显示器/键盘、供电与有线 LAN，保留 Model 盘和 TimeMachine 盘原状；② 登录后只读记录 `sw_vers`、芯片型号、`fdesetup status`、`pmset -g custom`、Remote Login、Tailscale 客户端变体与启动域、外置卷 UUID/挂载、oMLX LaunchDaemon/Agent 与最近重启/WindowServer panic 记录；③ 交互授权将 AC `autorestart` 从此前读到的 `0` 改为 `1`，复核值；④ 先不改变当前 Tailscale 形态，检查是否能通过 Apple Silicon + macOS 26+ 的预启动 SSH 解锁 FileVault（Remote Login 必须预先启用、预启动网络须可用），在有人现场监看的条件下做一次解锁路径演练；⑤ 若要求登录窗口阶段 Tailnet 仍在线，再评估将 GUI 客户端迁移为 CLI-only `tailscaled`，先准备保持可用的 LAN SSH/本地恢复凭据、保留原安装与授权回执、确认节点身份和 ACL，再在现场窗口实施；⑥ 每步单独验证冷启动后 LAN SSH、FileVault 解锁、Tailnet 在线、Model 卷按 UUID 挂载、oMLX 健康/就绪及一次受控推理；任一步失败就按预备回滚恢复原客户端并停止后续步骤。禁止关闭 FileVault、设置自动登录、卸载 Model 卷或在验收前再次发起推理。

官方参考：Tailscale [macOS 客户端变体](https://tailscale.com/docs/concepts/macos-variants)、[无人值守运行说明](https://tailscale.com/docs/how-to/run-unattended)、[CLI 参数](https://tailscale.com/docs/reference/tailscale-cli)、[系统策略](https://tailscale.com/docs/features/tailscale-system-policies)；Apple [FileVault 安全指南](https://support.apple.com/guide/security-pdf/managing-filevault-sec8447f5049/web)。

### 2026-12-05 16:50 CST Fleet Ops 采集器与检查主机交叉验证

从 MBP 严格 SSH 连接实际运行采集的 M4 `unit-mac-03`。`gui/502/com.fleetops.cycle` 已加载，执行文件为 `tools/cycle.sh`，周期 300 秒、累计 277 次、最近退出码 0；M4 的 `~/.local/state/fleet-ops/state.json` 在 16:48:31 更新。相同版本的 `maintenance_check.py` 在 M4 运行得到 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、库存 `OK`、快照 `FRESH`，样本年龄约 146 秒；i9、A/B、PVE、NAS、bot 等有新 `UP` 样本，`unit-mac-04` 仍为 `NO_ACCESS`。该检查不会把在线采样提升为管理权限或服务验收。

交叉验证发现同一检查若在 M6 `mini-home-01` 执行，会读取 M6 本机快照并报 `STALE`（约 43.8 小时），而不是 M4 采集器写出的文件。M4 的实际周期数据与 M6 的本地状态是两个不同来源；后续 Fleet Ops 运行手册、SwiftBar 和维护入口必须标明数据来源机器，并在远端读数中携带来源主机与生成时间，不能只显示一个无来源的 `STALE`/`FRESH`。当前正确入口仍是 M4；`control-01` 的维护文档漂移已于 15:46 记录，待 Fleet Ops 仓 owner 处理。本轮没有重载采集器、改调度或写维护回执。

### 2026-12-05 16:55 CST M6 经 M4 查询全网维护状态

已从 M6 `mini-home-01` 通过严格主机密钥校验 SSH 到 M4，并在 M4 执行正式只读维护检查，实测快照 `FRESH`、样本年龄约 31 秒、库存 37 项有效；结果仍是 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`unit-mac-04` 为 `NO_ACCESS`。这证明 M6 可以作为操作入口、M4 作为该检查的权威执行/采集端，无需把 M4 状态复制进 M6 的旧本地快照。可从 M6 运行：

```sh
ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=yes unit-mac-03 'cd ~/Project/fleet-ops && /opt/homebrew/bin/uv run --offline --script tools/maintenance_check.py'
```

这是已执行验证过的只读命令；它依赖 M6 的 `unit-mac-03` SSH 别名、有效主机密钥记录和 M4 在线，不构成 M6 本地 HawkUI/SwiftBar 已切换到权威源的证明。尚未修改 dashboard、Fleet Ops 仓或其调度。

### 2026-12-05 16:57 CST MBP HawkUI 权威数据同步链验收

MBP 上 `com.local.hawkui-fleet` 正在 `127.0.0.1:3000` 提供 HawkUI；API `/api/overview` 成功返回，含 `collector`、`ts`、`age_s`、`stale`、`collection_scope` 字段，当前 36 个 host 条目。MBP 的 `com.fleetops.sync` 是已加载的系统 LaunchDaemon，60 秒周期，配置 hub 为 `unit-mac-03`；累计运行 2493 次、最近退出码 0，最新日志为 `sync_state status=SUCCESS`。在同一时刻，M4 与 MBP 的 `~/.local/state/fleet-ops/state.json` SHA-256 完全一致（`0e48a79b...2a784`），快照 `collector` 字段为 `unit-mac-03`。因此 MBP 的 HawkUI 当前由 M4 权威采集、MBP 每分钟同步，不是先前 M6 本机 43.8 小时旧快照；M6 直接本地检查仍需经 M4 运行。此链当前健康，但单一 M4 采集器仍是全网新鲜度的单点，M4 离线时应以 HawkUI 暴露的 `age_s/stale` 识别旧数据，不能把保留快照当实时。没有改同步配置或服务。

### 2026-12-05 17:00 CST Fleet 快照三副本摘要交叉验证

追加核验 M4 每 5 分钟调用的 bd-bj 限制 SSH 快照写入器：M4 16:59:41 的 `state.json` SHA-256 为 `146f21130e48053a5fba089002c6fe5f8214f5921b8a3152bec87cc00158f846`；M4 周期日志收到写入器 `status=PUBLISHED`，报告字节数 `78110`、摘要完全相同。MBP 的 60 秒同步日志连续报告 `sync_state status=SUCCESS`，MBP 同一文件也为该摘要、mtime 16:59:41。故在该采样时刻，有 M4 当前态、MBP HawkUI 镜像与 bd-bj 接收确认三处副本。云端确认来自固定主机密钥与受限写入命令；没有独立读取远端落盘文件或做还原演练，故不把接收回执等同于可恢复性验收。M4 仍是唯一活跃采集器；其它副本提供最后已知状态，不会自动接管采集。没有修改配置或触发额外写入。


### 2026-12-05 16:06 CST Fleet Ops 与 Tailnet 现读复核

从 M4 `unit-mac-03` 运行正式只读 `maintenance_check.py --summary/--json`：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，库存 `OK`、快照 `FRESH`。本次记录的 04（`unit-mac-04`）为 `NO_ACCESS`，采样约 4 分钟前；身份 PASS 来自 12 月 3 日 20:06Z，服务 PASS 来自 12 月 3 日 21:06Z，备份恢复 PASS 来自 12 月 5 日 01:11Z。它们是先前回执，不代表当前服务或管理链已恢复。

MBP 的 Tailscale 客户端后端 `Running`；本地视图有 25 个 peer，其中 23 个 peer 带设备 Tag。已看到 M6 `hub`、A `ops`、B `net`、PVE `hv`、NAS 与 bot-05 `storage`、worker 节点 `worker`、Studio 与 Y7000P `inference`、M4 同时 `hub,inference`、04 `inference`（仍离线）、MBP-5-Rex `client-limited`。未带 Tag 的两个 peer 是状态为离线的 `localhost` 与旧名“夏明星的MacBook Pro (2)”；当前 MBP self 没有 Tag。该读数只说明设备 Tag 分布，不读取/证明 KeyExpiry、Tailnet 人员组或 ACL 已收敛；人员组与宽泛 Grant 仍按 14:43 官方 API 快照待处理。

严格非交互 SSH：`unit-mac-03` 可达，`unit-mac-04` 超时；04 Tailnet 管理状态仍 `Online=false`，`LastSeen=2026-12-05 15:30 CST`。当前可继续从 M4 做只读筛查和受控任务准备，不能对 04 改启动方式或执行重启。

### 2026-12-05 17:08 CST M4 采集登录依赖与快照副本复核

M4 `unit-mac-03` 的 `com.fleetops.cycle` 实际位于 `gui/502`，LaunchAgent 每 300 秒运行；17:05 查询时 job 上次退出码 0、状态为周期空闲，M4 `state.json` 的更新时间为 17:05:16 CST。M4 上正式维护检查继续报 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK snapshot=FRESH`。因此当前服务在线且采集新鲜，但若重启后停在登录窗口，不能保证这个权威采集链启动；尚未把它迁为 LaunchDaemon，也没有第二个采集器自动接管。

同一时点 MBP 本机 `state.json` SHA-256 与 M4 一致：`ec5ad94fd8952a8dbec43e1bb5371ec1af692f4cb377a0983610a1c2e764e13f`。M4 周期日志还记录受限 bd-bj 写入器 `PUBLISHED`、78110 字节、相同 SHA-256。三处证据说明这份快照已复制到 MBP 并获 bd-bj 写入回执；仍没有远端独立读回、隔离恢复或恢复演练，所以不验收为可恢复备份。一次早期检查在另一台 `unit-mac-01` 上读到 12 月 3 日旧文件；不要把该 Studio 的本地副本当成 MBP 镜像，也不要只凭文件名推断机器身份。

现在能安全完成的是维持 M4 现役周期、继续用 SSH 从 MBP/M6 查询其权威读数，并保留副本摘要；把周期任务从 GUI 域迁往 system 域需要先拆分并核验其 SSH、通知、代理与密钥依赖，再在维护窗口部署独立候选、保留旧 LaunchAgent、做登录窗口冷启动和回滚验收。本轮没有重载/迁移 LaunchAgent、触发第二个写方、改生产网络或写维护回执。17:08 时 Fleet Ops 手册仍把 `control-01` 写成正式查询源；17:12 已在 M4 权威 checkout 的 `main` 上修订手册，最新状态见下文。

### 2026-12-05 17:12 CST Fleet Ops 维护手册入口修订

在 M4 上核实 `fleet-ops` 权威 `main` 原本干净且与 `origin/main` 同步；先在独立 worktree `codex/fleet-maintenance-runbook` 整理并审阅后，将文档修订放回权威 checkout。`docs/RUNBOOK-machine-maintenance.md` 已改为说明检查脚本读取运行主机本地状态目录、当前权威查询经 MBP SSH 到 `unit-mac-03`，并记录 M6 本机旧快照与 M4 用户域采集器的差异；也补全原文 literal `...` 截断的规则与步骤，包括状态解释、回执字段/状态、归档旧回执和禁止手改 `state.json`。修订后的手册命令现场实际执行成功，仍报告 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。Fleet Ops `main` 上只有该手册的未提交修改，`git diff --check` 通过；没有改采集代码/调度、写维护回执、提交或推送。权威仓 owner 审阅/提交仍待办。

### 2026-12-05 17:15 CST M4 周期采集无图形登录迁移前置核对

只读读回 `~/Library/LaunchAgents/com.fleetops.cycle.plist` 与 `launchctl print gui/502/com.fleetops.cycle`：现役入口仍为用户 `gui/502`、300 秒间隔，最近退出码 0；该域继承 `SSH_AUTH_SOCK`。周期脚本包含远端 SSH 快照发布及 `--notify` 告警步骤。故直接复制 plist 到 `/Library/LaunchDaemons` 或在登录前启动同一脚本，不能证明私钥/agent socket、用户配置与通知依赖可用，还可能形成第二个采集/告警写方。本轮不复制或启用第二个 writer。迁移的下一项安全前置是只读确认受限发布身份能否在没有 GUI agent socket 的情况下完成认证，并逐个确定哪些周期组件需要登录用户/钥匙串；之后才准备 shadow Launcher 和对等回滚验收。现役服务保持不变；无头重启验收仍待安排维护窗口。

### 2026-12-05 17:19 CST M4 采集 SSH 身份读取方式订正

只读核对权威 M4 `tools/collect.py` 的 `_run_fixed_observer`：SSH 命令显式传 `IdentityAgent=none`、`IdentitiesOnly=yes`，并由固定观察者 profile 指定 `identity_file`；`SSH_AUTH_SOCK` 虽出现在 LaunchAgent 环境中，但这条受限采集 SSH 不使用 agent。因此 17:15 将“先解决 SSH agent 依赖”列为前置的表述过强，现由本条订正：需要进一步核对的是 profile/私钥文件在系统域运行用户下的可读性与目录权限，以及完整周期所用的用户级 `uv`、HOME/PATH、通知和状态路径。Fleet Ops 维护手册已新增 macOS 无 GUI 会话验收与单写者迁移闸口，包含 FileVault 解锁、系统服务/桌面 Agent 分界、隔离影子验证和回滚要求。没有启动第二个任务或改现役 LaunchAgent；M4 `main` 仍只有 `docs/RUNBOOK-machine-maintenance.md` 一项未提交修改。

### 2026-12-05 17:20 CST 续接时 M4 维护状态复查

从当前工作机严格 SSH 到 M4 `unit-mac-03`，再次在权威 `fleet-ops` checkout 运行只读 `tools/maintenance_check.py --summary`，实测 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。状态快照仍标记采集源为 `unit-mac-03`。本次只证明该检查时刻 M4 快照新鲜、库存解析正常；没有把历史单机回执提升为当前 PASS，也未对远端状态文件进行改写。账号组、备份恢复和 04 的物理恢复仍按各自证据缺口处理。

### 2026-12-05 17:26 CST A/B 私有 DNS 权限与服务 HTTPS 交叉验收

从 M4 `unit-mac-03`（尾网地址 `100.93.88.38`）只读检查 A `unit-ops-01` 与 B `unit-net-01`：两边 DNS pilot 均 active，分别监听自身 Tailnet 地址 UDP/TCP 53；从 M4 查询 B 收到 `REFUSED`。检查 B Corefile 后确认这符合显式 allowlist：只允许 `100.68.80.44/32` 与 `100.64.110.118/32`，M4 不在名单，拒绝是预期访问控制，不能据此说 B 故障。

再从允许的 M6 `mini-home-01`（`100.64.110.118`）分别向 A `100.111.221.105` 与 B `100.127.82.84` 发起 UDP 和 TCP DNS 请求；两服务器都权威返回同一记录 `ops.remote.svc.unit.internal A 100.127.82.84`。M6 macOS 原生 `dscacheutil` 解析也返回该地址，证明该客户端的双解析器记录一致。B 的 `:9443/healthz` 使用该 DNS/SNI 可取得 HTTP 200，但标准 TLS 校验返回 `curl 60` / verify 18。B 当前证书有效期至 2027-03-27，SAN 含 `ops.remote.svc.unit.internal` 与 `ops.svc.unit.internal`，issuer 与 subject 相同（自签名），所以问题是客户端信任链而非 DNS、端口或名称不匹配。当前可通过传输的仍是健康端点；标准客户端 HTTPS 体验尚未合格。

本轮没有放宽 B 的 DNS ACL、导入自签 CA、签发公开证书或改 nginx。后续应采用受控内部 CA 并只向获准管理客户端分发根证书，或者针对公开透明度明确授权后使用 Tailscale HTTPS 证书；不要用 `curl -k` 当生产验收。A/B 物理备用口仍 `NO-CARRIER`，Wi-Fi `DOWN`，因此这轮通过的是尾网 DNS 双点应答，不是 A/B 物理链路切换。

### 2026-12-05 17:30 CST NAS 阵列、卷与备份服务复查

从 M4 经现有 SSH 只读复查 NAS `unit-nas-01`（设备报告名 `DH4300PLUS-F517`）：`/proc/mdstat` 显示 `md1` 为 RAID5 `[4/4] [UUUU]`；`/volume1` 为 11TB Btrfs，已用 41GB；外接 `/dev/sda` 为 13TB ext4，挂载在 `/mnt/@usb/sda`，已用约 2.1MB。Samba、NFS 与 `syncbackup_serv` 当前均 active；`syncbackup_serv` 的 systemd enabled 状态为 `disabled`，systemd timers 列表没有明确备份 timer。NAS/UGOS 可能另由应用调度管理，所以不能仅据 systemd 状态断言任务不存在；同样，服务 active、卷挂载及 RAID 健康都不证明有成功备份或可恢复副本。

当前可确认数据面在线，但独立 USB 目标几乎空白，实际备份计划、最近成功时间、保留策略及恢复演练仍未知。下一步在 UGOS 管理界面核对 `syncbackup` 作业配置/运行历史与目标，确认源和目标范围后做一个非破坏性抽样恢复；在确认 USB 盘用途与备份策略前，不格式化、不清理、不创建大规模复制任务。本轮没有写 NAS 数据或修改服务。

### 2026-12-05 17:36 CST bd-bj Fleet 快照独立读回与隔离恢复演练

从 M6 经 M4 `unit-mac-03` 读取 M4 现役状态文件，并用 bd-bj 已有受限快照接收端的管理只读 SSH 路径独立读取 `/var/lib/work-agent-fleet-snapshot/state.json`。两边 SHA-256 相同：`926e9fa01970d88cb15ac072a2f29f202828bc54946dcf5025a9005d024ee587`，文件大小 78,108 字节。接收端与 M4 现役文件当时均为 Unix mtime `1796463197`。将 bd-bj 副本下载至 M4 独立临时目录、设置原 mtime、复核哈希，再以该目录作为 `FLEET_OPS_STATE` 运行正式 `maintenance_check.py --summary`，得到 `inventory=OK snapshot=FRESH`；隔离目录没有验收回执，因此结果为 `PASS=0 PENDING=37 BLOCKED=0 INVALID=0`。演练完成后临时目录由 trap 清理。

同一时间在 M4 权威目录运行维护检查为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`，源文件摘要与 bd-bj 一致。由此证明 bd-bj 快照可独立读回、字节完整，且可作为维护检查器的状态输入恢复使用；没有证明接收端会接管采集、告警或任务调度，也没有包含维护回执/完整配置，因此仍不是全中枢灾备。恢复演练只读，未更改 M4、bd-bj 现役文件或任何调度。

紧接着在 M4 运行正式 JSON 维护检查复核 04：总体仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、库存有效、快照新鲜；`unit-mac-04` 的最新可达样本是 `NO_ACCESS`，年龄约 303 秒。其身份、服务、监控与备份恢复状态来自既有历史回执；管理访问、网络性能、更新仍是 PENDING。04 当前仍不能远程实施启动/账号/Model/oMLX/Time Machine 变更，须到周一现场恢复管理链后再逐项验收。

### 2026-12-05 17:43 CST NAS 包管理服务与 128G Studio 再复核

M4 经 SSH 对 NAS `unit-nas-01` 做只读检查：`syncbackup_serv` 进程已运行约 3 天 7 小时，systemd 视角为 `ActiveState=active/running`、`UnitFileState=disabled`，单元来自 `/lib/systemd/system/syncbackup_serv.service`。UGOS 的 `/var/lib/ugb/com.ugreen.syncbackup` 包目录含 `init.d` 服务文件和外部 systemd desired-state 标记；因此 `disabled` 不能单独作为服务未运行或配置失效的结论。systemd timer 列表未显示备份任务。本轮没有读取作业配置或凭据内容，也不能确认 UGOS 作业调度、最近成功时间、覆盖范围、保留策略或恢复结果；这些仍需在 UGOS 作业/历史页核实，并做小样本非破坏性恢复。

M4 同时再次运行正式维护检查：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，库存有效、快照新鲜；`unit-mac-04` 最新样本为 `NO_ACCESS`，约 208 秒。此时无法远程改动 04 的启动/账号/Model/oMLX/Time Machine。周一现场恢复后再核对启动模式、FileVault 解锁后的无头网络可达性和图形登录依赖，再实施经备份与回滚保护的配置。


### 2026-12-05 17:58 CST 128G Studio 经 M4 的 SSH 转发与认证复核

从 MBP 使用 `unit-mac-03` 作 SSH jump，对 `192.168.77.204:22` 建立 `ssh -W` 转发；在 9 秒硬超时内退出码为 0，收到目标 banner `SSH-2.0-OpenSSH_10.5`。随后以目标既有 Tailnet 主机密钥别名 `100.73.85.45`、严格 `StrictHostKeyChecking=yes`、禁用 ControlMaster，尝试对 `unit-mac-04-lan` 执行只读 `hostname/id/uptime`，目标返回 `Permission denied (publickey,password,keyboard-interactive)`。因此当前证据支持：经 M4 的 LAN 数据路径与目标 sshd 可用；MBP 现有公钥对该 macOS 账号未获接受。先前 15:43 的目标认证受阻状态仍成立，但 17:58 的有效转发推翻了“现在只能周一现场恢复网络”的判断。尚不能远程恢复账号授权或检查目标 FileVault/Model/oMLX/Time Machine；需目标上一次本机交互登录后修复/核验 SSH 授权，随后再做远程只读检查。本轮未改 04、未尝试密码登录、未重启。


### 2026-12-05 18:00 CST M4 维护账刷新与 04 状态分层

经 MBP 严格 SSH 到 M4 `unit-mac-03`，再次运行权威 `maintenance_check.py --json`：库存 `OK`、快照 `FRESH`、总计 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。04 的周期采样仍是 `NO_ACCESS`、样本约 276 秒。和 17:58 的直接 `ssh -W` 证据结合，04 并非 LAN 完全不可达或 sshd 未监听：其 LAN TCP 22 可从 M4 转发并返回 OpenSSH 10.5 banner；当前明确失败在既有账号公钥认证。维护采集目前将传输可达与账号认证折叠为 `NO_ACCESS`，这是网络/运维可观测性的一项待改进，不应据此断言机器掉电。没有对 M4 或 04 做写操作。


### 2026-12-05 18:09 CST 单位四台 Mac 的 Tailscale 启动形态盘点

从 MBP 以严格 SSH 主机密钥核验读取 `unit-mac-01` 至 `unit-mac-03`：01 为 macOS 27.0.1、FileVault Off，用户会话内运行 `/Applications/Tailscale.app`（1.104.2），LAN `192.168.77.202`；02 为 macOS 27.2、FileVault On，未安装 `/Applications/Tailscale.app`，存在系统 LaunchDaemon `/Library/LaunchDaemons/sh.brew.tailscale.plist`（`RunAtLoad=true`、`KeepAlive=true`），`tailscaled` 1.104.5 正运行，LAN `.200`；M4 03 为 macOS 27.0、FileVault On，图形 App 不存在，系统 LaunchDaemon `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`（同为 RunAtLoad/KeepAlive true），`tailscaled` 正运行，LAN `.203`。02/03 当前状态证明 CLI-only 守护已在运行，尚未证明重启停在登录窗口时 Tailnet 自动恢复；需在可现场回退窗口逐台冷启动验证。

04（128G Studio）从 MBP 的 Tailnet peer 当前 `Online=false`；但经 M4 的 LAN SSH TCP 转发返回 `SSH-2.0-OpenSSH_10.5`。严格使用既有主机密钥别名和 MBP 公钥登录被拒 `publickey,password,keyboard-interactive`。说明 LAN 路径/sshd 存在，账号授权未通过。未对任何 Mac 执行包切换、删除 App、重启或配置写入。实施顺序应为：02/03 先验原有 daemon 冷启动，不重复转换；01 以 LAN/M4 回退为前提做 CLI-only 单机试点并核对 Tailnet 新身份/ACL；04 现场修复账户与密钥，再检查 FileVault SSH 解锁条件和 Tailscale 变体后再决定是否迁移。

### 2026-12-05 18:15 CST 单位 Mac 无图形登录网络恢复策略复核

从 MBP 对 01/02/03 读取 `/dev/console` 所属用户，三台当前均是 `xiamingxing`，尚无“冷启动后停在 loginwindow 仍可由 Tailnet 管理”的实测。02/03 已运行 CLI-only `tailscaled` LaunchDaemon，现阶段只需逐台冷启动验收，避免重复安装。03 同时承担 Fleet Ops 权威采集，不与其他机器并行重启。

01 仍运行 Tailscale GUI App，FileVault Off、架构 arm64、Homebrew 可用，但 CLI-only 公式未安装。官方 macOS 变体说明：CLI-only 无 GUI，可登录前运行，但自动更新缺失；跨变体需删除当前 App、清空废纸篓并重启后才安装目标变体。不能把“安装 Homebrew formula 并保留 GUI App”当成安全切换，也不应在一次远程事务里同时删除、重启、重新认证。执行时先确保 `.202` 经 M4 的独立 LAN SSH 回退仍可用，再分阶段切换和重新认证；完成后现场确认网络、SSH、节点身份及 ACL。

04 当前 Tailnet 离线、LAN sshd 可响应但 MBP key 被拒，先恢复本机授权。其为 Apple Silicon 且运行 macOS 27；Apple 说明 macOS 26+ 可在 Remote Login 开启并有网络时 SSH 解锁 FileVault，可纳入现场冷启动演练：保持 FileVault，在独立 LAN 路径测试解锁，再验证系统启动后的 Tailnet/SSH。该能力当前未在 04 实测，不视为已配置。不要用关闭 FileVault 或自动登录来掩盖恢复链缺口。

本次只读复核未执行 app 删除、包安装、launchd 写入或机器重启。参考：[Tailscale macOS variants](https://tailscale.com/docs/concepts/macos-variants)、[Apple FileVault SSH unlock](https://support.apple.com/guide/deployment/dep82064ec40/1/web/1.0)。

### 2026-12-05 18:56 CST 单位 Mac 供电恢复、无线备用与启动形态复核

MBP 通过现有 SSH 路径重新读取 01–04 的 `pmset`、控制台用户、Tailscale 变体与无线接口。四台当前均有 `xiamingxing` 会话；AC `autorestart=1` 为 01/02/03，04 仍为 `0`。04 的 `autorestartatconnect=1` 是另一项设置，不能替代断电后的自动恢复。SSH 账号均不能无交互 sudo；尚未改动电源设置。

02/03 的 Tailscale CLI-only system LaunchDaemon 当前为 running；01/04 仍运行 GUI App。01/02/03 Wi-Fi radio 为 On，但 `networksetup -getairportnetwork en1` 均报告未关联 AP。接口有 IPv4 地址不能证明有可用上游或拔线接管，因此 Wi-Fi 暂不计入网络冗余。04 当前 Tailnet SSH 超时，LAN 跳转读取也未建立，故该机其他接口状态不可判。

不批量迁移 Tailscale 变体：官方要求切换时移除现有 App、清空废纸篓、重启后再安装另一变体；CLI-only 无 GUI，且官方定位为由熟悉 macOS 的管理员管理的无人值守安装。现场要逐台保留 LAN/本地恢复路径、核对节点身份与 ACL、执行重新认证，再停留在登录窗口做冷启动验收。04 先完成 `autorestart=1` 的管理员授权，再单独处理 FileVault 预启动解锁和 Tailnet 冷启动。参考：[Tailscale macOS variants](https://tailscale.com/docs/concepts/macos-variants)。

### 2026-12-05 19:00 CST 128G Studio watchdog 重启后的恢复路径与外置盘状态

Tailnet SSH 到 04 超时后，通过 `ssh -J unit-mac-03 unit-mac-04-lan` 使用现有 M4 中继与固定主机密钥成功登录。04 开机约 2 分钟、`/dev/console=root`、0 个登录用户、FileVault On。`ResetCounter-2026-12-05-185709.diag` 报 `Boot faults: wdog,reset_in_1`、`Boot failure count: 0`，与已提供的 WindowServer watchdog panic 时间相符；本证据支持 watchdog 自动重启，但不确定 WindowServer 卡死的直接原因。

AC `autorestart` 仍为 `0`。Model（2 TB，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`）和 TimeMachine（1 TB，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`）物理盘和 APFS 容器均被识别，但两个卷在登录窗口阶段都未挂载，`/etc/fstab` 不存在。对 Model 做只读挂载确认 UUID/数据目录后已卸载，保持其原本未挂载状态；没有访问、挂载或修改 TimeMachine 数据。oMLX 的用户 LaunchAgent 未运行，`:4000` 与 `:8000` 均无监听；因此当前重启后恢复链停在“机器已起、LAN SSH 可用”，还未到外置模型卷和推理服务恢复。

现场恢复应先交互设置 AC `autorestart=1` 并复核；登录后确认外置卷是否自动挂载，再查 Model 卷的实际挂载写入选项和服务启动依赖。将 Model 自动挂载或把 oMLX 迁为系统服务须另做回滚方案和权限审查；TimeMachine 保持不变，先在图形界面确认其目标与加密选择。冷启动验收需要分别覆盖 watchdog 重启和断电复电，并验证 LAN/Tailnet、Model UUID 挂载、oMLX 就绪及受控推理。

### 2026-12-05 19:02 CST 128G Studio Model 卷恢复挂载

通过 M4 LAN 中继复查时，04 仍只有来自 `192.168.77.203` 的 SSH 会话，没有 `/dev/console` 用户桌面或 `gui/501` launchd 域。Model 卷以正常读写方式挂载成功：UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`、`/Volumes/Model`、可用约 993 GiB；`/Volumes/Model/omlx`、`models-active`、`weights-local` 均存在。用户域 LaunchAgent 文件存在但未加载，oMLX `:4000` 和 `:8000` 仍无监听。故此动作只恢复了当前卷挂载，不代表下次重启会自动挂载，也不代表推理服务恢复。没有触碰 TimeMachine，没有启动模型服务或修改持久配置。

### 2026-12-05 18:53 CST 128G Studio oMLX 健康端点交叉复核

对 `unit-mac-04` 的自管网关 `127.0.0.1:4000` 交叉读取后确认：`lsof` 与 `netstat`（由 `sh` 启动）均显示监听，`nc` 的 TCP 连接成功；`/`、`/health/liveliness`、`/health/readiness` 返回 HTTP 200。先前访问 `/health` 超时是探测路径不匹配，不构成网关宕机证据。系统 oMLX App `:8000/health` 返回 200，匿名 `/v1/models` 返回 401，说明鉴权边界生效。本轮没有加载模型或发送推理请求；真实推理仍需单独验收。没有更改服务配置。
### 2026-12-05 19:07 CST A/B DNS 与网络入口 failover 复核

A `unit-ops-01` 的 CoreDNS systemd 服务运行中并监听 Tailnet `100.111.221.105:53`，B DNS 也在线。A 当前 zone 的 `ops.remote.svc.unit.internal` 仍回 B `100.127.82.84`；B 自己的同名 zone 也回 B 地址，因此 DNS 双点不等于业务接管。

A 的备用 Nginx 由独立 `work-agent-lan-standby` 配置启动，仅监听 LAN 地址 `192.168.77.31:9443`。M4 `unit-mac-03` 从 LAN 请求 `/healthz` 和 `/readyz` 均 HTTP 200，但两者均以 `curl -k` 忽略 TLS 验证；普通 TLS 报自签证书错误。A 的 `100.111.221.105:9443` 未监听，MBP Tailnet 直连 A `:9443` 不通；A 的 `:18080` Tailnet 探针收到 connection reset。B `:9443` `/healthz` 也只在忽略 TLS 验证后返回 200，标准校验失败。由此确认现状为“DNS 双点、业务 B 单点、两侧证书均未形成可信 HTTPS”；A 的 LAN standby 尚非 Tailnet 可用的故障切换入口。

可行变更前提是定清服务访问面和证书信任方案，再为 A 建 Tailnet 可达且受 ACL 限制的健康代理，并将两端切换纳入具备故障探测/滞回/恢复的受控机制。不能简单把静态 DNS 改为双 A 记录，因为当前 A 尾网地址没有对应 9443 服务，且自签证书会让标准客户端拒绝。当前只读，无 DNS、Nginx、证书或 ACL 修改。

### 2026-12-05 19:38 CST 四台单位 Mac Thunderbolt 管理备用链实连验收

从 M4 `unit-mac-03` 通过 Thunderbolt `bridge0` 对四台 Mac 的观测地址逐台发起 SSH，使用既有 LAN 主机密钥作为 `HostKeyAlias`，全部严格主机密钥校验通过，并分别返回对应身份：

| 机器 | bridge0 地址 | SSH 身份读回 |
|---|---|---|
| unit-mac-01 | 10.251.247.1 | `unit-mac-01 / xiamingxing` |
| unit-mac-02 | 10.251.247.2 | `unit-mac-02 / xiamingxing` |
| unit-mac-03 | 10.251.247.3 | `unit-mac-03 / xiamingxing` |
| unit-mac-04 | 10.251.247.4 | `unit-mac-04 / xiamingxing` |

04 还通过这条路径读取到 `FileVault Off`、AC `autorestart=1`、Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载。与旧快照中的“FileVault On / autorestart 未设”不同，本条是本轮新鲜读数；此前 19:00 的 watchdog 诊断保留为历史，不覆盖当前状态。04 的有线 `.77`、Wi-Fi `192.168.1.75` 分别绑定源地址访问 `controlplane.tailscale.com` 都返回 HTTP 302；这证明两条当下各自可出网，不证明拔掉其中一条后自动切换成功。04 GUI Tailscale 无已登录 GUI 域/CLI-only daemon，Tailnet SSH 仍未恢复。

追加只读核对：01、02 的 `tailscale status --json` 报各自 `Online=true`，但查询的 system launchd 标签 `com.tailscale.tailscaled` 不存在；这只能证明当前客户端在线，不能证明登录窗口时有 system daemon。03 的 system `com.tailscale.tailscaled` LaunchDaemon 为 running，但本轮状态 JSON 命令未得到有效 JSON，因此不把其 Tailnet Online 记为通过。04 的 status 明确 `Online=false`。四台的登录窗口冷启动验收仍各自待做。

### 2026-12-05 19:40 CST MBP 雷电备用 SSH 别名固化

在 MBP `~/.ssh/config` 末尾新增四个明确命名的 `unit-mac-01-tb` 至 `unit-mac-04-tb` 别名。每条都经 `ProxyJump unit-mac-03` 连接对应 `10.251.247.1–.4`，用 `HostKeyAlias` 复用原来已固定的 LAN 主机身份，强制 `StrictHostKeyChecking yes`、`UpdateHostKeys no`、`IdentitiesOnly yes`；未接受新密钥或放宽验证。原文件先备份至 `~/.ssh/config.pre-unit-mac-thunderbolt-20261205`。

四个别名均在 MBP 新鲜严格 SSH 调用中成功，输出分别为 `unit-mac-01/02/03/04` 和账号 `xiamingxing`。这将已实证的雷电桥管理路径变为可重复的命令入口，但仍依赖 M4 作为在线跳板；M4 不可用时无法经此别名访问其他三台。雷电地址重启持久性与登录窗口自动协商仍待现场冷启动复测。

### 2026-12-05 19:51 CST 单位 Mac 登录窗口与 Tailscale 服务形态复核

再次经 MBP 的四个严格 Thunderbolt SSH 别名只读核对：01、02、03 的 Tailscale CLI 状态均为 `Online=true`。01 安装了 Tailscale.app 和 Homebrew CLI 包 `1.106.3`，但没有 `tailscaled` LaunchDaemon；02 安装 CLI 包 `1.104.5`，系统服务标签为 `sh.brew.tailscale`，进程在运行；03 同为 `1.104.5`，系统服务标签 `com.tailscale.tailscaled`，进程在运行。两台现有 daemon 形态均未做登录窗口冷启动验收，02 的服务配置还引用 `192.168.77.10:17890` 代理，需验证代理主机不可用时是否仍能直接连接控制面。

04 本次启动时间为 12 月 5 日 18:56 CST，`/dev/console=root`，处于系统登录窗口；严格 SSH 仍可经 Thunderbolt 管理，但没有 Tailscale.app 用户会话或 `tailscaled` 进程，故 Tailnet 不在线。机上已有 Homebrew Tailscale 包 `1.106.4`，而 `/Applications/Tailscale.app` 也存在。01、04 的 CLI 包与 GUI App 并存于磁盘；不应同时启动两种 daemon。切换官方 macOS 运行变体需要卸除当前 App、重启，再单独启动 CLI daemon 并完成该设备重新认证；此前提是 Thunderbolt/现场恢复路径保持可用。官方文档说明 CLI-only `tailscaled` 支持登录前启动，但不含自动更新；Standalone GUI 变体不支持登录前运行。该切换尚未执行，避免在无人可恢复时主动丢失 Tailnet。

本次只读还确认四台的 `xiamingxing` 均属于 macOS `admin` 组；01、02、04 当前 `sudo -n true` 可用，03 不可无交互 sudo。该读数不等于已经建立职责分离的本地运维/审计组，也不代表每台都配置相同。后续账号治理应逐机盘点命名管理员、受限运维账号、只读审计账号及 break-glass 恢复入口，先验证本地恢复再收紧 Tailscale Grants；不得把 macOS admin、PVE 权限和 Tailnet 用户组混为一类。

### 2026-12-05 19:54 CST Tailscale CLI-only 支持边界与现役 launchd 交叉核对

补查官方资料发现两处口径需要并列保留：macOS 变体文档的对比表称 CLI-only `tailscaled` 可以登录前运行；官方“Run unattended”文档则称 macOS 独立系统 daemon 当前不受支持，GitHub wiki 将其定位为高级、较少测试用法。因此这里的 CLI-only 是现有可运行技术路径，不应表述为 Tailscale 对 macOS 的受支持无人值守保证；各台必须以本机登录窗口冷启动验收为准。

交叉验证 `launchctl print system/...` 后，02 的系统级 `sh.brew.tailscale` 与 03 的 `com.tailscale.tailscaled` 均为 `LaunchDaemon / running`；此前无标签 `com.tailscale.tailscaled` 的检查只适用于 03 标签，不能用于判断 02 的 Homebrew 标签。Homebrew `services info` 在非 sudo 用户上下文显示的是用户服务状态，不能覆盖 launchd system 域实读。02 plist 明确使用 `http(s)_proxy=192.168.77.10:17890`；此前尚未验证其直连控制面能力。04 未加载任何 system tailscaled LaunchDaemon，`/var/lib/tailscale` 状态目录也不存在；若建立 CLI 节点，需规划独立持久状态、启动自愈、DNS 处理、版本更新和重认证，并按其原 `tag:inference` 权限核实新设备准入。未执行变体卸载、daemon 安装、Tailnet 重新认证或重启。

随后在 02 做了只读路径复核：服务 plist 的 `LimitLoadToSessionType` 明确包含 `LoginWindow`；代理端口 `192.168.77.10:17890` 当前可连；去除代理环境并将源接口固定为 `en0` 后，直接请求 Tailscale 控制面得到 HTTP 404 响应（有 DNS/TCP/TLS/HTTP 往返，404 是该探测路径的响应，不当成服务健康判据）。因此 02 当前同时具备代理与直接控制面两种可用出口路径，但尚未实际断开代理再测 daemon 的自然重连，也未在登录窗口验证整机 Tailnet SSH。

### 2026-12-05 19:56 CST 128G Studio Model 卷容量和挂载复核

从 MBP 经 `unit-mac-04-tb` 严格 SSH 只读复核：Model 是 `/dev/disk7s1`、APFS、UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 的 2 TB 卷，04 本次启动后已挂载；系统报告已用约 982 GB、可用约 993 GiB。卷内已有约 272 GB 的 `models/`、487 GB 的 `LMStudio/`、124 GB 的 `hf-cache/`、19 GB 的 `omlx/`，顶层另有约 8.8 GB `Backup/`。这说明磁盘上已有模型/缓存资产，不能再把“迁移模型文件”作为默认步骤；仍需按模型清单/哈希核对目录归属和可用引擎。

用户目录 `~/.local/share/work-agent/models/` 目前只有两个小模型目录（约 589 MB 与 2.1 GB），当前已知启动脚本要求模型位于此内置盘根目录下，并绑定 loopback；旧 oMLX LaunchAgent 与新 `com.omlx.*` GUI jobs 在当前 `gui/501` 均未加载。故外盘已正确安装、自动挂载且有充足空闲空间，但当前 Model 服务没有在用该盘，推理入口/权限/Tailnet 访问也没有验收。未复制、移动或删除模型数据，未修改启动器、配置或 TCC。

### 2026-12-05 19:59 CST M4 维护总账快照

经 `unit-mac-03-tb` 在现役 M4 执行只读 `tools/maintenance_check.py`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，`inventory=OK`、`snapshot=FRESH`。本轮快照中 31 台节点为 UP，36 台有采样（其中包含 DOWN 与 SKIPPED）；`bwg2` 为可选节点且 DOWN，`nas` 与 `mbp-5-rex` 可选并 SKIPPED，`y7000p` 可选并 SKIPPED；`lab-gw-01` 是 proposed/未采样。这些状态按用途区别保留，不当作网络故障或机器不存在。多数活跃节点仍缺管理访问、网络性能、服务健康、更新、备份恢复等逐项验收；14 个 BLOCKED 主要落在工作/备份节点的管理访问面。此总账说明“采集覆盖与身份在线”已有证据，但整舰队加固与账号分层尚未完成。

### 2026-12-05 19:42 CST 128G Studio 当前推理服务与 Model 卷边界

从 MBP 经新建的 `unit-mac-04-tb` 严格 SSH 读回：04 仍停在无桌面登录域状态，`launchctl print gui/501` 返回 domain 125；Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载于 `/Volumes/Model`。Tailscale `Self.Online=false`；本机 `:4000`/`:8000` 当前都无监听。

`~/Library/LaunchAgents/com.local.work-agent.studio-omlx.plist` 与几个 `com.omlx.*` LaunchAgent 文件仍存在，但用户域未加载。自定义启动脚本 `~/.local/state/work-agent/studio128-durable-model-v1/run-local-omlx.py` 权限为 0600，验证 native settings 中 server 必须绑定 `127.0.0.1:8000`、禁止 unauthenticated inference，并把模型根限制为 `~/.local/share/work-agent/models` 下内部盘上的特定模型；随后调用 App bundle 内 Python 与 `--headless`。因此它不使用 `/Volumes/Model`，也不构成从 Tailnet 提供 Model 卷服务的启动器。不能仅把现有 plist 复制进 `/Library/LaunchDaemons`：这会改变 launchd 信任域，却不改变脚本的模型路径/本地绑定约束，且可能绕过需要在图形会话里授予的外置卷权限。

下一步应在任何启动器迁移前确定：实际从 2 TB Model 卷提供哪些模型、使用 oMLX App 还是已验证 CLI、监听 Tailnet 哪个身份地址、仅允许哪些访问者、管理 key 如何从受限文件读取；再做隔离 shadow、严格 TLS/ACL、原生推理和回滚验证。当前没有启动服务、修改 plist、改 Tailscale 或触碰盘内容。M4 原生维护快照同一时刻为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。

### 2026-12-05 19:44 CST 网络中枢 DNS 与入口现读

经 MBP 对 A `unit-ops-01` 与 B `unit-net-01` 做只读 SSH：两边 `work-agent-dns-pilot.service` 均为 active。A CoreDNS 在 `100.111.221.105:53` 监听 UDP/TCP；B CoreDNS 在 `100.127.82.84:53` 监听 UDP/TCP。MBP 逐个向两端发送 UDP 与 TCP 查询，两个服务器均返回 `ops.remote.svc.unit.internal A 100.127.82.84`。这表明 DNS 双点可应答，但目标仍只有 B，没有健康切换。

A Nginx standby `:9443` 仍只绑定 LAN `192.168.77.31`；B Nginx `:9443` 绑定 `0.0.0.0`。本轮未对后端做故障注入或切流，也未改 zone、Nginx、证书或 ACL。M4 同时读回 AC `autorestart=1`、`sudo -n` 仍不可用；正式维护快照为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。因此 03 的电源设置已有值，不需再经 sudo 操作；后续仍需现场登录窗口冷启动验收 Tailscale。

雷电地址与主机身份映射是本轮观测结果，尚未验重启后的地址持久性和无用户登录时桥接自动恢复；管理桥不等同于 Tailscale 服务网络，也不应直接作为业务承载。桥上 ICMP 丢包，故桥连通性应用 SSH/TCP 验收，不以 ping 判红。Fleet Ops 的 `inventory/hosts.toml` 当前存在未提交且多人维护的改动，本轮没有碰该文件；桥地址待 Fleet Ops owner 审核后再纳入 SSOT，禁止手改生成投影。

下一验收窗口：逐台在登录窗口状态做 Thunderbolt SSH 冷启动验证；单独测试 04 有线拔除后的 Wi-Fi 管理恢复（先确保桥接 SSH/现场恢复可用，不并行改服务顺序）；02/03 核对 CLI-only Tailscale daemon 在登录窗口的在线身份，01/04 先做好现场回退与重新认证再转换。未在本轮卸载 App、改 ACL、改 DNS、改服务顺序或重启。

### 2026-12-05 20:08 CST 现行维护快照与中枢蓝图

经 MBP 的 `unit-mac-03-tb` 在 M4 上再次运行正式只读维护检查：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。本轮没有把在线采样提升为完成验收，也未修改远端服务。

新增[中枢、身份与网络兜底蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)，明确网络/运维/数据/存储/记忆/任务调度/推理边界、人员组模板、机器标签与服务账号分层、网络/DNS/管理恢复路径、Model 卷职责及阶段闸。账号组仍待从管理面成员 roster 对应到真实身份；01/04 仍未迁移 CLI-only，02/03 的登录窗口冷启动也未验；A/B 业务后端仍单点；128G Model 服务迁移与备份恢复仍待验。蓝图明确这些是未完成项，不构成实机配置完成回执。

Tailscale 官方 macOS 变体文档列出 CLI-only 发行形式，并称其适合由有经验的 macOS 管理员管理的 unattended installs；官方 unattended 指南同时明确说 macOS 独立 system daemon 当前不受支持。开源 wiki 提供手动安装 `tailscaled` system daemon 的方法，但这不是官方受支持的 unattended 保证。故 02/03 只按实验性形态处理，仍须登录窗口冷启动和恢复实测；若不稳定，应把无人值守管理职责迁至 Linux 节点，Mac 保留现场/同站救援路径。参考：[macOS 变体](https://tailscale.com/docs/concepts/macos-variants)、[unattended 指南](https://tailscale.com/docs/how-to/run-unattended)、[macOS `tailscaled` 社区 wiki](https://github.com/tailscale/tailscale/wiki/Tailscaled-on-macOS)。

### 2026-12-05 20:28 CST 01/04 CLI-only Tailscale 迁移准备

MBP 经 Thunderbolt SSH 实测 `unit-mac-01`、`unit-mac-02`、`unit-mac-03`、`unit-mac-04` 四台均可达；01/04 的 `Remote Login=On`、FileVault Off、`autorestart=1`，并且当前 `sudo -n` 可用。02/03 已各有运行中的系统 LaunchDaemon（02 `sh.brew.tailscale`，03 `com.tailscale.tailscaled`），保持原配置。01/04 的 Homebrew `tailscale` CLI 已安装（01 1.106.3，04 1.106.4），两台旧 Tailscale.app 已移出 `/Applications` 并分别保存在各机 `~/.local/state/work-agent/tailscale-cli-migration-20261205/<hostname>/Tailscale.app`；`codesign --verify --deep --strict` 通过。两台 App 的 Network Extension 仍显示 active，当前旧后端分别为 Running 与 Stopped；没有新 CLI system daemon，也没有完成新节点登录。

尝试用 `systemextensionsctl uninstall W5364U7YZB io.tailscale.ipn.macsys.network-extension` 预卸载旧扩展时，macOS 在 SIP 开启状态下拒绝该命令；未关闭 SIP。Tailscale 官方变体切换要求移除旧 App 并重启后再装新变体；上游资料同时指出 CLI `tailscaled` 在 macOS 的无人值守能力有支持口径差异，且 open-source daemon 较少测试。故当前只完成可回滚的 App 停放；不在旧扩展仍活动时并启另一个 daemon。01/04 需现场重启到 macOS 登录窗口（不必图形登录），再经 Thunderbolt SSH 核实旧扩展是否退出；若退出，再启动已安装的 Homebrew system daemon、完成 `tailscale up` 新设备授权并逐台验证 Tailnet SSH。CLI 注册可能生成新设备身份，需重新核对设备 owner/tag 与 grants。若旧扩展重启后仍活动，停止切换，不关闭 SIP；恢复 App 或安排受支持的卸载流程。

本轮没有重启机器、改账号权限/ACL、签发 auth key 或复用旧节点状态。四台 Thunderbolt SSH 仍通；管理桥作为回退路径保留。官方参考：[macOS 变体切换与启动时序](https://tailscale.com/docs/concepts/macos-variants)、[开源 `tailscaled` macOS 安装说明](https://github.com/tailscale/tailscale/wiki/Tailscaled-on-macOS)。

### 2026-12-05 20:38 CST 四台单位 Mac 的备用链路只读验收

逐台只读检查 `unit-mac-01` 至 `unit-mac-04`：Ethernet `en0` 均取得单位网 DHCP 地址（`.202/.200/.203/.204`），默认路由均为 `192.168.77.1 dev en0`。Wi‑Fi `en1` 均取得独立 DHCP 地址；从 `en1` 源地址 ping 对应 Wi‑Fi 网关并强制 `curl --interface en1` 访问 Tailscale 控制面，四台均通过（HTTP 302，证明 TCP/TLS/HTTP 往返，不把 302 解释为 Tailscale 客户端已连）。01 Wi‑Fi 网关为 `192.168.177.1`，02–04 为 `192.168.1.1`；未读取 SSID，不能断言这些 Wi‑Fi 对应独立运营商/WAN。

四台 Thunderbolt Bridge 分别持有 `10.251.247.1` 至 `.4`，当前 MBP 的 Thunderbolt SSH 均可达，保留作站内恢复面。02 的 `USB 10/100/1000 LAN` 服务无 DHCP 地址、MAC 返回 null，不能计作备用链路。Tailscale 读回：01/02/03 `BackendState=Running` 且 Self 在线；04 `BackendState=Stopped`、Self 离线，待 CLI-only 冷启动迁移。Ethernet 默认路由尚未中断，因此本次只证明 Wi‑Fi 路径自身可用，**没有证明拔线/断链后系统会自动切路由、Tailscale 会自动重连或服务会恢复**。未改变服务顺序、Wi‑Fi、网卡、电源或路由器配置。

下一步把 01/04 的 Tailscale 迁移与链路验收分开：先完成登录窗口 daemon 验收；之后在有现场人手、Thunderbolt SSH 和回退 App 可用的维护窗口，逐台暂时断开 Ethernet，观察默认路由迁至 Wi‑Fi、Tailnet 恢复、管理 SSH/关键服务恢复，再复原 Ethernet 并确认回切。若 Wi‑Fi 实测与有线共用同一上游/供电，不作为独立 WAN 计数。02 的 USB 网卡只有接线并取得有效地址、路由及实际请求成功后才重新评估。

### 2026-12-05 20:39 CST M4 权威维护快照刷新

通过 `unit-mac-03-tb` 在 M4 上运行 `~/Project/fleet-ops/tools/maintenance_check.py`：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`，采样年龄约 61 秒。当前纳管主机多数 `sample=UP`，三台 285H、compute-i9-01、两台中枢 Linux、四台单位 Mac 均有新鲜在线样本；这仅证明在线采样，不等于管理权限/服务健康/网络性能/补丁/恢复已验收。14 个阻断项包括 8 个 Bot/备份节点、vm-code-01、vm-browser-01、unit-studio-01 等的管理访问 BLOCKED，embp2014 离线，y7000p optional/skipped，以及可选 VPS `aly` 的更新 BLOCKED。另有 NAS/mbp-5-rex optional/skipped，`bwg2` optional/down，均按可选状态记录，不宣称必需资产故障。该检查没有改机或调度。

### 2026-12-05 20:49 CST 服务登记与实际健康覆盖复核

只读检查 Fleet Ops 现役 `inventory/hosts.toml` 与 `tools/cycle.sh`：服务登记仍以 `hosts.toml` 为唯一真源，包含 58 条端点，`generated/ports.json` 是生成投影。通用 `tools/service_health.py` 已实现对登记端点执行 DNS/HTTPS 探测，但没有接入 M4 五分钟周期脚本。M4 周期目前接入的是独立 `unit_endpoint_health.py`，在现役状态目录写出 `unit-endpoint-health.json`，覆盖 6 个单位工作/PBS 端点；本次从 M4 经 `unit-mac-03-tb` 只读复核，该回执约 4.5 分钟新鲜，六项均为 `UP/VERIFIED`。因此目前有服务登记和一组局部服务探测，不代表 58 条都已持续健康监控。没有修改 Fleet Ops 仓、调度、端口或网络配置；建议由该仓 owner 审查通用探测的授权观察点、证书信任与落盘/展示路径后再接入正式周期。

### 2026-12-05 20:52 CST M4 权威维护快照再次刷新

经 `unit-mac-03-tb` 再次运行 Fleet Ops 正式只读维护检查，结果仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`，本次采样年龄约 80 秒。compute-i9-01、unit-mac-04、unit-mac-03、两台 235H、三台 285H 与登记中的 Bot/VM 多数均为 `sample=UP`；Bot 在线样本已恢复，但其管理访问验收仍 BLOCKED。14 项阻断为 embp2014 管理面/离线、y7000p 管理面/跳过、bot-01 至 bot-05、bot-06 至 bot-08、vm-code-01、vm-browser-01、unit-studio-01 的管理访问阻断，以及可选 VPS `aly` 的 updates 阻断。`bwg2` 当前 optional/DOWN，NAS 与 `mbp-5-rex` 当前 optional/SKIPPED；unit-nas-01 有 UP 样本但维护回执缺失。在线样本与服务可用、受管、备份可恢复仍分开看待。本轮无远端变更。

### 2026-12-05 20:57 CST PVE 巡检链路自动回退与备份脚本修复

在 MBP 执行只读 `bash scripts/um870_monitor.sh --pve-auto-only`，输出 `PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102 transport=tailnet`。该探针先检测 LAN HTTPS 匿名接口，连接失败后转到 Tailnet，再以受限 PVE API 读取两个 storage 和 VM 列表；本轮确认自动选择 Tailnet 后读数成功，没有触发 VM/存储变更。

审阅本地 `scripts/sync-backups.sh` 现有未提交改动时发现远端配置归档 SSH 命令引号未闭合，无法可靠执行。已修正为先通过 `/usr/local/libexec/work-agent/pve-backup-rsync-sender --check`，再由远端 `/bin/sh -s` 运行带 `set -eu` 的脚本；归档经 tar 列表校验后用同目录硬链接原子发布，已存在归档只验证、不覆盖；本地 rsync 保持追加语义，未完成传输落入 `.rsync-partial` 以便重试，不再删除 MBP 旧副本。远端 sender `--check` 当前返回成功；Bash 与远端 POSIX shell 语法检查、`git diff --check` 通过。没有执行实际归档创建、rsync、保留期清理或删除。

### 2026-12-05 21:00 CST 128G Studio Model 卷与推理入口现读

从 `unit-mac-04-tb` 只读复核：`/dev/disk7s1` 的 APFS Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载于 `/Volumes/Model`。`/dev/console` owner 为 `root`，`gui/501` 不支持当前 SSH 会话读取，表示没有可操作的用户图形域；本次未发现 oMLX/LM Studio 相关进程，TCP 4000/8000/1234 无监听。故外置盘接入和自动挂载成立，模型服务尚未启动或对外提供推理。没有启动/迁移模型、改 LaunchAgent/Daemon、改监听地址或读写模型文件。下一步要先在 Studio 完成受控用户登录，再确认具体模型/运行时与服务身份，做单模型原生请求、鉴权和重启恢复验收。

### 2026-12-05 21:01 CST 中枢账号 sudo 边界复核

从 MBP 经严格主机密钥 SSH 只读读取两台 235H 的 `ops` 身份与无交互 sudo 行为。A `unit-ops-01` 的 `ops` 在 `sudo` 组，sudoers 同时允许 `(ALL : ALL) ALL` 和 `NOPASSWD: ALL`；B `unit-net-01` 的 `ops` 也在 `sudo` 组，但无密码 sudo 被拒绝、需要交互认证。A 的免密全权是已实测的高权限面，不符合长期最小权限基线。未直接修改 sudoers：A 同时承载运维入口，必须先确认 root/控制台恢复通道与回滚文件，再逐项迁移到具名个人账号 + 受限操作；保留 break-glass，并验证允许/拒绝动作。Tailnet 人员 roster/API 读权限目前不足以确认真实成员，因此本轮只登记逻辑组模板，不创建猜测成员或收窄现役 ACL。

同一轮完成 PVE 只读巡检的 LAN→Tailnet 自动回退验证；服务登记的 58 条端点仍只有 6 条接入正式五分钟周期。`scripts/sync-backups.sh` 的语法与远端 sender 身份检查通过，但未生成归档、未执行 rsync，也未删除旧副本。01/04 的 CLI-only Tailscale 仍需现场重启后验收旧扩展卸载与系统 daemon 登录前启动；Model 卷虽已挂载，当前登录窗口没有可运行的推理 GUI 用户域。以上缺口分别保留为待验收项，不以计划或在线样本折算为完成。

### 2026-12-05 21:06 CST 单位 Linux/PVE/worker 账号范围复盘

从当前 MBP 以严格主机密钥对可达的 235H、285H/PVE、i9 与 bot 节点只读读取登录用户、sudo 判定和 worker systemd 运行用户。结果：两台 235H 都以 `ops` 登录且在 sudo 组；A `unit-ops-01` 仍有全权及免密全权，B `unit-net-01` 需要交互 sudo。i9 以 root SSH 登录，但已有 `ops` 在 sudo 组且其授权需要交互认证。PVE 的 SSH 登录仍为 root，未见 OS `ops` 账号；`/root/.ssh/authorized_keys` 是 PVE 集群路径的符号链接，目标文件在 4 个已查节点上均为 `root:www-data`、模式 600。PVE 的 `xiamingxing-audit@pve` 是 PVE realm 的独立具名账号，不能与 OS SSH 账号混为一谈。

Bots 01–08 当前均可用 root SSH；root 授权文件均为 root 所有、模式 600。bot-01 另有 `ops`，处于 sudo 组并具备 `(ALL : ALL) ALL` 与 `NOPASSWD: ALL`；bot-02 至 bot-08 没有 `ops` 账号。正在运行的 worker 实际为 bot-01/02/03/04/06 五台，`worker.service` 均以 `User=root` 运行；bot-05/07/08 不在本次查询到的运行 worker 集合。不能因补 `ops` 账号就宣称 worker 降权完成；需先审查任务代码对文件、设备、网络与子进程的依赖、未知外部调用方、密钥持有人，再以一台影子节点测试 rootless 权限和恢复路径。没有新增账号、改 sudoers、复制密钥、停服务或改 Tailnet ACL。

资产映射补充：Fleet Ops 中 `infra-ops-01` 的 `access_name`/`tailnet_name` 明确是 `unit-ops-01`，其当前 SSH alias 解析到同一主机是既有声明，不是另一个可独立操作的机器。类似地，`285h-02` 实际系统 hostname 为 `unit-hv-04`，`um870` 与 `exec-host-01` 指向同一 PVE。机器别名、OS hostname、PVE node name 必须继续通过资产锚点配对，不以字符串相同作为身份依据。

SSH 恢复面补查：A、i9、bot-01 以及四台可达 PVE 的有效 `sshd -T` 均显示 `PasswordAuthentication no`、`PubkeyAuthentication yes`；i9/bot/PVE-01..03 为 `PermitRootLogin prohibit-password/without-password`，PVE-01..03 例外显示 `yes`（但密码认证关闭，实际仍是密钥）。这说明当前 root 入口为密钥认证，不是 root 密码登录。B 的有效 sshd 配置因当前 ops sudo 需要交互认证而未读到，不能把其 SSH 认证方式按其他节点推断。当前密钥登录恢复路径可用，但 root SSH 仍是共享高权限；转向具名 SSH 账号前，须逐服务迁移自动化身份并做新账号登录、sudo 和回退验收，最后才收紧 root 登录策略。本轮没有改 sshd。

### 2026-12-05 21:27 CST PVE 异机备份补齐与完整性验收

修复 `scripts/sync-backups.sh` 的 PVE 目标为既有 `um870` Tailnet SSH 别名后，运行一次真实追加同步，脚本返回 `SYNC_OK newest=vzdump-qemu-102-2026_12_05-21_00_16.vma.zst hostcfg=pve-etc-2026-12-05.tar.gz`。MBP 本地 `~/Backups/um870-dump` 现有 10 份虚拟机归档；PVE 当前轮转保留 6 份，本次从 PVE 补入 4 份，逐份大小与 SHA-256 均与源端匹配。另同步 `pve-etc-2026-12-05.tar.gz`，本地归档大小 22,317 字节且 `tar -tzf` 检查通过。同步逻辑只追加缺失文件，临时分片在成功后发布；本轮未删除或覆盖任何历史副本。目标盘剩余约 416 GiB。PVE 源端轮转导致其已无的旧归档无法再与源比对；MBP 本地旧副本仍保留。此验收证明当前这些归档字节一致，不替代隔离恢复演练，也不代表有第二个独立异地副本。

### 2026-12-05 21:35 CST 128G Studio 启动后恢复与 Tailnet 登录

用户报告 `unit-mac-04` 已开机。M4 官方维护检查刷新为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`，该采样中 04 为 UP。MBP 用严格已固定的 Thunderbolt 别名 `unit-mac-04-tb` 成功 SSH；当前控制台 owner 为 root，`gui/501` 域不可用，FileVault Off，Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，Time Machine 无 destination，oMLX/LM Studio 无进程及 4000/8000/1234 监听。`pmset -g custom` 显示 AC `autorestart=1`；之前取 `autorestartatconnect=0` 的短探针误读已纠正，没有改电源配置。

04 的系统级 `com.tailscale.tailscaled` LaunchDaemon 为 running，但状态是 `NeedsLogin`/`Logged out`，因此 Tailnet SSH 尚不可达。该客户端带有过期的 `ExitNodeAllowLANAccess=true` 偏好而未配置 Exit Node；已用 `tailscale set --exit-node-allow-lan-access=false` 清除这项无效偏好（不改变 Exit Node，因为当前为空），随后 `tailscale up --hostname=unit-mac-04` 正在等待用户完成尾网授权。授权链接已由尾网登录服务生成并交给用户；未提供 auth key，也未记录凭据。其他单位 Mac 的读取：01/02 控制台登录且 Tailnet Running/Online，均没有已加载的系统 Tailscale daemon；03 控制台登录、系统 daemon running，但本次 Tailscale 状态命令未返回可解析结果，需复测。04 的 GUI 推理服务、Time Machine 首备及登录窗口冷启动仍未完成。

同一轮从 MBP 实测网络中枢的容灾缺口：A `100.111.221.105` 与 B `100.127.82.84` 的 UDP/TCP DNS 都以 TTL 60 将 `ops.remote.svc.unit.internal` 指向 B；A 的 9443 HTTPS 连接不可达，B 的 9443 返回 TLS verify code 18（自签证书）。这证明当前 DNS 双解析器仍指向单一业务后端，A 不能接管服务，B 也不满足标准客户端 TLS 信任。暂不把 A 写进 DNS 轮询或宣称服务 HA；需先给两侧建立受信任的 HTTPS 入口及独立健康判据，再做主动/备用切换和故障演练。没有修改 CoreDNS、Nginx、证书、Tailnet ACL 或服务策略。

### 2026-12-05 21:44 CST 128G Studio watchdog 与授权复核

用户报告 `unit-mac-04` 开机后，MBP 通过严格固定主机密钥的 `unit-mac-04-tb` SSH 再次成功，主机名为 `unit-mac-04`。21:43:45 CST 的原生 `tailscale status --json` 读回 `BackendState=NeedsLogin`、`Self.Online=false`，设备地址 `100.73.85.45`；因此开机和 Thunderbolt 管理可达不等于 Tailnet 已恢复。设备授权链接已发送，等待用户在 Tailnet 管理流程中批准，尚未宣称完成。

本机最近的 panic 记录为 `panic-full-2026-12-05-185708.0002.panic`，摘要是 watchdogd 93 秒无 checkin；同一记录显示 compressor segments 达 100%（BAD）、100 个 swapfiles、swap 空间 LOW。前一轮用户提供的 panic 是 WindowServer 两次崩溃后 watchdog timeout，也报告 compressor segments 100% 与 90 个 swapfiles。现有证据支持“watchdog 连续故障并伴随压缩内存/交换空间压力”的关联，但不能单独证明内存硬件故障或确定触发源。重启后的空闲内存读数不能还原崩溃瞬间；继续保留 panic 原件并结合崩溃前负载、系统更新/驱动与重复趋势判断。不要通过关闭 watchdog、盲目禁用 WindowServer 或自动重启循环掩盖故障。

该机的 AC `autorestart=1`、FileVault Off、Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 自动挂载已读回；这只解决断电复电与卷挂载，不修复 panic。Model 卷仍没有已验证的推理服务，Time Machine 也没有配置目标。Tailnet 登录批准后还需分别验收 Tailnet SSH、登录窗口冷启动、单模型原生请求和 Time Machine 备份/恢复；不因设备上线而提前切换服务职责。

### 2026-12-05 21:56 CST 单位 Mac MagicDNS 与 Tailnet SSH 验收

用户完成 04 设备授权后，按每台实际运行的 `tailscaled` socket 读取原生状态：01–04 的后端均为 `Running`、`Self.Online=true`，当前地址分别为 `100.85.78.34`、`100.124.50.75`、`100.93.88.38`、`100.106.3.109`。01/03/04 使用 `/var/run/tailscale.brew.sock`；02 使用 `/var/run/tailscaled.socket`。默认 CLI 对 01/03/04 会连到错误/default socket，曾分别显示旧 IP/离线、连接错误或 `Logged out`；这不代表实际 system tailscaled 离线。后续排障应先读守护进程实际 socket，不能混用默认客户端读数。

MBP 的标准 `unit-mac-01` 至 `unit-mac-04` SSH 别名已改用各自 MagicDNS 名称，并沿用已固定的 LAN 主机密钥别名、`StrictHostKeyChecking=yes`、`UpdateHostKeys=no`。变更前副本：`~/.ssh/config.pre-magicdns-unit-macs-20261205`。02/03/04 从 MBP 经 MagicDNS SSH 实连成功并确认 hostname 与 Tailnet IP；01 的 MagicDNS 解析与 `tailscale ping` 成功，但 TCP/22 超时。01 本机从 Thunderbolt SSH 测试到自身 Tailnet IP:22 及 localhost:22 成功；应用防火墙开启、stealth mode 开启，sshd-auth 规则显示允许入站。故障仍可能在来源 ACL、pf/过滤路径或服务绑定；证据不足以确定根因，未改防火墙、ACL 或 SSH 服务。

M4 原生维护检查刷新为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`；本轮显示 03 与 04 均 `sample=UP`、身份 PASS、监控 PASS，04 `service_health=PASS`。这不是完整维护通过。04 当前处在无图形用户会话状态，系统 `tailscaled` 已在本次开机后连上 Tailnet，证明批准后的登录窗口运行路径可用；尚未做受控重启后的持久性验收。

Model 仍只是已挂载的存储卷，推理服务和 1TB Time Machine 目标尚未配置/验收；网络中枢 A/B DNS 与 HTTPS 单后端、证书信任缺口仍未改变。

### 2026-12-05 22:02 CST 04 授权完成后的即时复核

用户完成 Tailscale 设备授权后，本轮从 `unit-mac-04` 的现有严格 SSH 通道即时复核：`hostname=unit-mac-04`，实际 system `tailscaled` socket `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`、`Online=true`，地址 `100.106.3.109` 与 `fd7a:115c:a1e0::352b:36e`。单位 Mac 01–04 的 MagicDNS SSH 逐台复测为 02/03/04 成功，01 仍在 TCP/22 超时；04 当前可由 Tailnet SSH 到达，不代表 panic 根因已排除，也不代表重启后必然恢复。没有改 ACL、防火墙、sshd、账号、路由或服务配置。

额外现场态复核显示 04 的 `/dev/console` 属主为 `root`，`system/com.tailscale.tailscaled` 的 `launchctl` 记录为 `state=running`、`type=LaunchDaemon`，来源 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`，参数使用 `/var/run/tailscale.brew.sock`。这证明当前登录窗口下 Tailscale 系统守护进程与 Tailnet SSH 可用；尚未通过受控重启验证冷启动持久性，也不等于 watchdog 崩溃已修复。

### 2026-12-05 22:38 CST unit-mac-04 登录窗口状态与 macOS daemon 支持边界

用户报告 04 当前开机。本轮通过现有 SSH 只读复核：`hostname=unit-mac-04`、`/dev/console=root`、运行约 3 小时 42 分；MBP 当前仍可连入。`/Library/LaunchDaemons/com.tailscale.tailscaled.plist` 使用 Homebrew `tailscaled`，`RunAtLoad=true`、`KeepAlive=true`，系统 launchd 域显示 `state=running`，原生 socket `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`、`Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`，CLI 版本 `1.106.4`。FileVault 为 Off，AC 恢复自动开机 `autorestart=1`。Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载 `/Volumes/Model`，本次未见 oMLX/LM Studio 进程。当前状态证明“用户未登录时现有启动路径能运行”，不证明冷重启后持久恢复，也不证明此前 WindowServer/watchdog panic 已消失。本轮没有重启、改 Tailscale、网络、账号或模型服务配置。

查阅官方资料发现 macOS `tailscaled` 无 GUI 运行方式的文档口径不一致：官方 macOS variants 页面称其可在登录前启动、适用于由有经验管理员管理的无人值守安装；官方 unattended 指南又称 macOS standalone system daemon 目前不受支持，且正式 unattended mode 仅在 Windows。按保守边界，保留当前已验证配置，不宣传为厂商保证的无人值守方案；下次现场维护应在 Tailnet 与 Thunderbolt/LAN 两条恢复路径都通的条件下受控冷重启，登录窗口即验证 Tailnet SSH、LaunchDaemon 与 Model UUID 挂载，再决定是否把这套方式作为单位标准。官方出处：`https://tailscale.com/docs/concepts/macos-variants`、`https://tailscale.com/docs/how-to/run-unattended`。

### 2026-12-05 22:40 CST 单位四台 Mac 的当前 Tailscale 与救援路径核对

从单位 03 的管理会话分别读实际 daemon socket，而非默认 CLI socket：01 使用 `/var/run/tailscale.brew.sock`，02 使用 `/var/run/tailscaled.socket`，03/04 使用 `/var/run/tailscale.brew.sock`。四台目前均为 `BackendState=Running`、`Online=true`，MagicDNS 名分别为 `unit-mac-01/02/03/04.starling-lungfish.ts.net`。01 的 Tailnet SSH/22 故障仍在，但本轮通过 Thunderbolt 别名 `unit-mac-01-tb` 成功进入，且其 Tailnet daemon 在线；这证明备用管理链存在，不表示 Tailnet TCP/22 已修复。02、03 登录控制台用户为 `xiamingxing`；04 为 `root`，仍处登录窗口。01 与 04 的 FileVault 均 Off、AC `autorestart=1`。未重启任何机器，也未更改网络、防火墙、账号、Tailscale 或启动配置。

### 2026-12-05 22:51 CST 家庭侧巡检的跨站网络兜底

用户报告 `unit-mac-04` 已开机。继续复核可达性时发现，旧 MBP `um870_monitor.sh` 把工作 VM 与 Bot 都按单位 LAN 地址/路径检查；MBP 回到家庭网络后，日志把无单位 LAN 路径记成 worker、bot down。现役 M4 定时入口由 `com.localbrain.scheduled-jobs` 调度，09:00 会调用仓内这份 `scripts/um870_monitor.sh`；先前看到的 `com.localbrain.monitor.plist` 在 disabled 目录，不是当前触发该巡检的入口。

本轮只改 MBP 本地巡检脚本：PVE 检查先走 LAN，传输层失败才走 Tailnet；Bot SSH 存活检查改用权威 `fleet-ops/inventory/hosts.toml` 中已登记的 MagicDNS 名（本轮实测 bot-01–05 的 TCP/22 均通）；工作 VM 的 `/health` 先直查 LAN，若为连接/超时类错误，则通过已固定 SSH 主机密钥的 PVE Tailnet 入口从单位 LAN 代查。代查不放开 VM ShieldsUp，不传递任务 token，也不修改节点配置。直接读到 PVE 上的两条 worker `/health` 都返回 HTTP 200。HTTP 非 200 仍报告服务异常；两条观测路径都不可用时报告 `unreachable-from-monitor`，不伪装成已证实的宕机。

检查结果：`bash -n scripts/um870_monitor.sh`、`git diff --check` 通过；读回 PVE Tailnet 上的两台 worker HTTP 200；五台 Bot MagicDNS SSH 端口均可达。没有运行完整监控，因此没有触发通知或外发告警；没有重启主机、变更 ACL、访问策略、DNS、服务账户或目标机配置。MBP 下次 09:00 自然巡检将使用现存调度入口和更新后的脚本验证完整路径。`daily_jobs.sh` 的任务提交及备份同步仍依赖单位 LAN，家庭侧继续失败；下一步需单独设计从单位网络安全执行/转发任务，不能复用只读巡检代理路径。

### 2026-12-05 22:57 CST 单位四台 Mac 的电源恢复与无头管理复核

从 MBP 经各自严格 SSH 通道逐台只读检查 01–04：四台 `pmset -g custom` 均有 `autorestart=1`；`fdesetup status` 均为 FileVault Off；系统 launchd 中各自的 Tailscale LaunchDaemon 均为 running（01/03/04 `com.tailscale.tailscaled`，02 `sh.brew.tailscale`）。04 仍停在登录窗口且经 Tailscale SSH 可达。因此目前不需要再改四台的 AC 断电自动开机值或 Tailscale 启动域；这些读数证明当前配置和在线状态，不代替受控断电复电/冷启动演练，也不证明 WindowServer panic 已修复。

01 的 Tailnet SSH/22 问题仍存在：本轮可由 Thunderbolt SSH 进入；其本机 `netstat` 显示 `*.22` 正在监听，应用防火墙开启、Stealth 开启、Block All 关闭；MBP 通过 MagicDNS 的 TCP/22 仍超时。故当前证据更支持入站过滤/策略或路径层问题，不支持“sshd 未监听”。尚未读回权威 ACL 的具体来源/目标匹配，也没有证明 pf 或应用防火墙是根因；不放宽 grant、不关闭 Stealth、不改防火墙，保留 Thunderbolt 救援路径。

04 当前启动时间为 2026-12-05 18:56 CST；Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载正常，卷约 1.9 TiB、使用 915 GiB（48%）。本次没有发现 oMLX/LM Studio 进程，也没有 `:4000`/`:8000` 监听；`tmutil destinationinfo` 仍为 `No destinations configured`。Model 存储已到位，但推理职责没有恢复；Time Machine 磁盘尚未成为备份目标，遵守用户“稍后再设置”的既有选择，不擅自配置/抹盘。

本轮从 MBP 执行 `scripts/um870_monitor.sh --pve-auto-only`，PVE API 实际选中 Tailnet 并成功读取 `vm-fast`、`local-lvm` 与 VM 101/102 状态。没有运行会推送告警的全量巡检，没有重启或修改节点配置。`ops/studio/README.md` 明确本仓服务只适用于已登记的 Studio 运行面，生产模型网关职责应由既有 omlxc/AetherForge 接管；因此此刻不直接启动本仓/盘内候选服务，也不触发推理负载。

### 2026-12-05 23:02 CST macOS 无头运维定义与通道复核

将“CLI-only”明确为不需要桌面用户登录即可从远端 SSH/Tailscale 管理，不关闭 macOS 的 WindowServer/loginwindow，也不自动登录、不机械迁移用户 LaunchAgent。单位 02/03/04 从 MBP 严格 SSH 可达；01 仍只通过 Thunderbolt 救援别名可达，MBP→01 Tailnet SSH/22 超时。不能把 SSH job 在 launchd 中显示空闲直接判为 Remote Login 关闭：本次连接实际成功；状态须结合受限管理员读数和真实连接判断。没有更改启动配置、账号、防火墙或 Tailscale。

04 曾有 WindowServer watchdog panic，报告记录 compressor segments 达上限及 90 个 swapfiles；这提示系统内存/图形会话压力，但根因未定。无头网络路径可用不等于 panic 已修复。下一现场窗口保留 panic 原件，关联 WindowServer crash、memory pressure、外设及模型负载；随后在双救援路径下执行受控冷启动，分别验证 loginwindow SSH/Tailnet 与用户域调度行为。

同一轮继续追查 01：从 01 的 Thunderbolt 管理会话读取到当前 Tailscale IP `100.85.78.34`；从 MBP 的 `tailscale ping` 经 DERP/直连均得到 pong，但 TCP/22 从 MBP 和单位 02/03/04 到该现读地址都超时。01 本机 22 监听，应用防火墙 Block All 关闭、签名软件自动放行开启，PF 规则输出只有 Apple anchors；此证据未证明 ACL 或本机策略中的具体拒因。Fleet Ops `inventory/hosts.toml` 仍登记旧 IP `100.74.244.58`，形成明确的资产读数漂移，但因 MagicDNS 解析到现地址后 TCP/22 仍失败，不能把漂移当作唯一根因。Fleet Ops 工作树落后远端 46 个提交且有大量共享未提交改动，本轮不触碰其权威库存；需在 Fleet Ops 受控整合后更新并重新生成投影。01 暂保留 Thunderbolt 恢复入口，不放开 ACL 或防火墙。

### 2026-12-05 23:10 CST Tailscale 客户端变体残留复核

从 01 的 Thunderbolt 通道只读读取四台单位 Mac 的 `systemextensionsctl list` 与 Homebrew CLI 版本：01 的系统扩展 `io.tailscale.ipn.macsys.network-extension` 为 1.104.2，CLI 为 1.106.3；02 扩展/CLI 均 1.104.5；03 扩展 1.104.1、CLI 1.104.5；04 扩展/CLI 均 1.106.4。四台均显示 Tailscale Network Extension 为 activated/enabled，虽然当前 CLI daemon 形态为 Homebrew `tailscaled`、Tailscale.app 不在 `/Applications`。官方说明开源 `tailscaled` 变体使用内核 `utun`，而非 Network Extension；官方跨变体切换要求先正常移除 App、清空废纸篓并重启。此版本/扩展残留是系统变体未收敛的证据，01 的版本还不匹配，但不能单独断言它就是 TCP/22 入站故障根因。没有卸载/停用扩展或重启；应在 Thunderbolt/本地登录可用的维护窗内逐台按官方过程收敛并回归验证。

### 2026-12-05 23:06 CST Fleet Ops 最新维护快照

从 MBP 经 `unit-mac-03` 在 Fleet Ops 原生环境刷新 `tools/maintenance_check.py`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory OK，snapshot FRESH（样本约 72 秒）。网络样本显示 A/B、NAS、i9、三台在线 PVE、Mac 01/03/04、bot-01..08 及多数 VPS 为 UP；`bwG2` 样本 DOWN，`embp2014` DOWN，`y7000p` SKIPPED，另有按职责停用/未纳管项目 SKIPPED/UNSAMPLED。Bot 与 worker 虽有 UP 网络样本，其管理访问仍 BLOCKED；整套维护项目前没有 PASS。此快照是新鲜网络/身份读数，不代表安全、性能、服务健康、更新和备份恢复验收完成。

### 2026-12-05 23:17 CST 04 在线与 WindowServer watchdog 证据复核

用户报告 `unit-mac-04` 已开机。从 MBP 严格 SSH 实测：`hostname=unit-mac-04`、`/dev/console=root`、已运行约 4 小时 18 分；系统 Tailscale LaunchDaemon `com.tailscale.tailscaled` 为 running，实际 socket `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`、`Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`。这次复核再次证明登录窗口/无用户桌面会话下仍可用 SSH 与 Tailnet 管理；当前无须先登录图形桌面。它不替代后续受控重启验收，也不证明 panic 已根治。

Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载在 `/Volumes/Model`；`oMLX`/LM Studio 的 `:4000`、`:8000` 监听仍为 0。04 的 FileVault Off、AC `autorestart=1` 读回正常。当前启动后 `memory_pressure` 报告系统可用内存 95%，swap 使用 0；因此这次在线快照不支持“当前仍处于内存耗尽”判断，但不能倒推此前 panic 的因果。

复核 `/Library/Logs/DiagnosticReports/WindowServer_*.spin` 中 2026-12-04 14:29–15:25 CST 的多份 watchdog 样本。最新样本的 WindowServer 主线程在捕获的全部 12 个样本中停在 SkyLight → QuartzCore → IOMobileFramebuffer → IOKit → kernel 等待路径，线程此前约 39 秒未运行；同期记录多次 WindowServer 初始化/恢复失败。此栈使显示合成/帧缓冲/驱动等待成为值得优先验证的方向，尚不能区分系统软件、显示器/线材/转接器、固件或硬件问题；公开的类似栈案例不构成该机根因证据。现有 panic 同时出现 compressor/swap 压力读数，但当前资源恢复正常；两个证据不能混为一个已证实根因。

下一维护窗口：保存并关联 panic 与 WindowServer spin 原件；记录直接连接的显示器型号、线材/转接器、分辨率/刷新率及外设；先断开非必要 USB/扩展坞、使用显示器直连、观察是否复发，再按 Apple Diagnostics 流程检测并将重复 panic 原件交 Apple 支持。不要为追求 CLI-only 而停用 WindowServer，也不要在远程无救援的情况下做 Tailscale 变体卸载或系统大版本升级。本轮仅采集与更新记录，未重启、改防火墙、Tailscale、账号、磁盘或服务。

补充：本机 `sw_vers` 为 macOS 27.2.1 / Build 26B131；Apple 支持页面当前列出 27.2.1 为 macOS 27 最新版，但其发布说明只称包含一般错误修复与安全更新，没有确认包含本机这类 WindowServer watchdog 修复。`ioreg -r -c IODisplayConnect` 当前未枚举显示器；这只是现在的硬件读数，不能说明 12 月 4 日崩溃当时的显示器连接状态。

同轮网络兜底现读：`en0=192.168.77.204` 与 `en1=192.168.1.75` 均为 active，当前默认路由走 `en0`；按接口绑定源地址分别访问 Tailscale control plane，两个接口均收到 HTTP 405 响应（服务端可达但该路径不接受 HEAD 方法）。这证明当前两个接口都能出网触达控制面，不证明拔掉 `en0` 后系统路由/Tailscale 会自动切到 `en1`，也不证明两条上联有独立供电或运营商故障域；本轮未拔线或改 service order。

### 2026-12-05 23:31 CST 04 有线到 Wi-Fi 实际故障切换

在保留严格 SSH 主机密钥校验、MBP Tailnet 直连以及经 `unit-mac-03` 的 Thunderbolt Bridge 救援路径后，对 `unit-mac-04` 做一次可自动回滚的真实接口切换。先由 root 设置 50 秒恢复保护，再暂时禁用 macOS `Ethernet` 网络服务。切换后复测到 `en0` 无 IP、`en1=192.168.1.75`、默认路由经 `en1` 到 `192.168.1.1`，Tailnet SSH 保持连通，绑定 Wi-Fi 的 Tailscale 控制面请求仍可达；恢复保护自动重新启用 Ethernet 并恢复 `en0=192.168.77.204`、默认路由 `192.168.77.1`。MBP 从 Tailnet 侧随后 `tailscale ping 100.106.3.109` 经 `utun0` 成功，严格 SSH 也成功。故障切换、回切均有现场读数，配置没有永久改动。此结果只证明 04 当前两条不同逻辑网络路径可切换；尚未证明 Wi-Fi 上游与单位有线链路的供电、路由器、互联网出口等故障域完全独立，也不能推广成其他机器已具备相同备援。

04 的 Homebrew 系统级 Tailscale 使用 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist` 和专用 socket `/var/run/tailscale.brew.sock`。经默认 socket 查询 CLI 一度报 `NeedsLogin`，与 MBP 对端 `Online=true` 及 `tailscale ping` 不一致；改为显式指定真实 socket 后读到 `BackendState=Running`、`Online=true`、Tailnet IP `100.106.3.109`。后续巡检须依节点的实际 LaunchDaemon socket 查询，不能把默认 socket 的状态当成设备离线证据。该项不是账号重新授权，也未变更 Tailnet 策略。

### 2026-12-05 23:36 CST 全舰队维护与 A/B DNS 后端复核

从 `unit-mac-03` 的 Fleet Ops 原生环境再次运行权威维护检查：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory=`OK`、snapshot=`FRESH`（采样约 78 秒）。Bot/worker 多数网络样本为 UP，但各自 `management_access=BLOCKED`；网络可见不能替代具名管理身份验收。`embp2014` 样本仍 DOWN，`bwg2` 样本仍 DOWN，NAS 回执缺失。

分别通过严格 SSH 和 DNS 直查核实 A (`100.111.221.105`) 与 B (`100.127.82.84`)：两侧 CoreDNS UDP/TCP 53 均在监听，`ops.remote.svc.unit.internal` 查询结果一致，TTL 60 秒且仍只返回 B 地址 `100.127.82.84`。A 的备用 Nginx 监听 `192.168.77.31:9443`，B 的 Nginx 监听 `0.0.0.0:9443`；这只证明组件/监听存在，不证明备用入口证书、权限、服务内容及切换回切已验收。`ops.svc.unit.internal` 在这两次查询没有返回 A 记录。当前仍是 DNS 双解析器、`ops.remote` 服务后端单点；没有更改 DNS、Nginx 或 Tailnet 策略。

### 2026-12-05 23:43 CST 单位 Mac 无图形登录管理链复核

用户批准 `unit-mac-04` 加入 Tailnet 后，本轮从 MBP 经 MagicDNS 严格 SSH 登录成功。04 的 system `com.tailscale.tailscaled` LaunchDaemon（`/Library/LaunchDaemons/com.tailscale.tailscaled.plist`）为 `running`，实际 socket `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`，地址 `100.106.3.109`；系统控制台会话报告未知用户且 `kCGSessionLoginDoneKey=FALSE`，没有已完成的桌面登录。远程登录已启用；FileVault Off；AC `autorestart=1`；`pmset` 的 system sleep 为 0。由此确认 04 此刻无需图形用户登录即可使用 Tailscale 与 SSH 管理。此为当前启动会话证据，未做新的受控冷重启验收。

04 的 2 TB Model APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载 `/Volumes/Model`。`last reboot` 显示 12 月 5 日 14:02、15:35、18:56 有启动记录；仅凭启动记录不能断言每次都是 panic，也不构成 panic 根因诊断。WindowServer 与 loginwindow 系统进程仍在运行，因此“CLI-only”在此按“无人登录桌面也可运维”理解，不通过停用图形栈来追求字面上的无 GUI。

同批 01–03 只读对比：02 MagicDNS SSH 成功，system `sh.brew.tailscale` LaunchDaemon running、Tailscale `Running`；FileVault Off、AC `autorestart=1`，但控制台当前有用户桌面会话。03 MagicDNS SSH 成功，system `com.tailscale.tailscaled` LaunchDaemon running、Tailscale `Running`、FileVault Off；读电源设置需交互 sudo，本轮未改动。01 经 Tailnet SSH 仍超时，但通过 03 的既有 Thunderbolt Bridge 救援别名可登录；01 system `com.tailscale.tailscaled` LaunchDaemon running。故 01 的 Tailnet 入站 TCP/22 仍是明确缺口，不能把“tailscaled 在跑”记作远程管理链通过。

本轮无重启、无自动登录变更、无停用 WindowServer、无账号/ACL/防火墙或服务改动；只做在线读回和记录。下一步是对 04 做现场可回退的受控冷重启验收，并对 01 单独诊断 Tailnet 入站 SSH；没有远程救援或现场回退时不触碰客户端变体卸载。此复核只覆盖四台单位 Mac 的当前管理链，不等于全舰队维护验收。

### 2026-12-05 23:49 CST 04 无图形登录冷启动与 Model 卷恢复验收

在重启前分别验证 04 的 MagicDNS Tailnet SSH 与经 03 的严格 Thunderbolt Bridge 救援 SSH 均通，且没有 oMLX/LM Studio 进程。执行一次受控重启后，约 16 秒即从 MBP 再次通过 Tailnet SSH 连回；真实 system Tailscale socket 显示 `Running`、`Online=true`、地址 `100.106.3.109`。新启动后控制台 `kCGSessionLoginDoneKey=FALSE`、未知用户，FileVault Off，AC `autorestart=1`、system sleep 0；LaunchDaemon `com.tailscale.tailscaled` 为 running。由此完成 04 一次“重启后不登录桌面即可 SSH/Tailnet 管理”的验收。雷电救援路径也在重启后复验成功。此结果说明远程管理路径可恢复，不证明 WindowServer watchdog/panic 根因已解决。

Model 卷本次在开机约 26 秒时已被系统识别为外接 2 TB APFS，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，但当时 `Mount Point=Not Mounted`。检查 `/etc/fstab` 没有非注释规则。现场原有 `com.work-agent.model-volume-mount` LaunchDaemon 仍加载，`RunAtLoad=true`、每 60 秒重试；重启后 launchd 显示 `runs=4`、最近退出码 0。由于本轮在 60 秒重试窗口前已手工执行 `diskutil mount /dev/disk5s1`，后续守护项运行时卷已经挂载，因此不能据此判断守护项是否会在无人干预时成功自动挂载。当前按已确认 UUID 手工挂载成功，回读 `/Volumes/Model`、UUID 与 2 TB 容量正确；自动挂载验收仍未完成，未改卷格式、数据或挂载策略。

随后从 Tailnet 与 Thunderbolt 两条路径再次验证 SSH；当前仍无用户桌面登录，Model 已挂载。本次没有改账号、ACL、防火墙、自动登录、Tailscale 配置或 WindowServer。

重启后从 03 原生环境再次运行 `tools/maintenance_check.py`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory=`OK`、snapshot=`FRESH`（采样年龄约 311 秒）。04 的网络样本为 UP、身份 PASS，但管理访问仍为 PENDING；这份全舰队回执尚未将本轮临时连通性验收转为持久维护 PASS。

### 2026-12-05 23:59 CST A/B 网络兜底与 128G Studio 现状复验

从 MBP 以已登记的 Tailnet 主机密钥连接 A (`100.111.221.105`) 与 B (`100.127.82.84`)：两台 `tailscaled`、CoreDNS、Nginx 均 active；A 的 HTTPS 备用摘要入口监听 `192.168.77.31:9443`，B 主入口监听 `0.0.0.0:9443`。A/B 的权威 DNS 在 UDP 与 TCP 查询均应答；`ops.remote.svc.unit.internal` TTL 60 秒，仍只解析到 B `100.127.82.84`，SOA serial 一致为 `2026112701`。因此解析器有双节点，业务名本身仍没有通用 DNS 自动切换。

此前同日的隔离验收回执 `20261205-a-lan-standby.nQbU52db` 证明 M4 客户端能用受信任证书读取 A 的 `/readyz` 与新鲜 `/ops/summary`，并验证 POST 被拒 (403)、错误 Host 被拒 (421)、未知路径返回 404。B 的 9443 与 B DNS 在隔离场景不可达时，客户端实际选择 `a-lan-https`；B 恢复后恢复 `b-https`。这是针对 Fleet Ops 摘要读取的备用路径，不等价于所有客户端自动切换、服务域名高可用或任意业务后端冗余。B 直连备份只读路径另有回执：25 个文件经 B 直连与 A 中继读取内容相同；身份失败时不回退到另一身份，6 类越权/错误命令负向请求均无输出。备份路径不承担在线业务流量。

128G `unit-mac-04` 在受控重启后保持无桌面登录，Tailscale LaunchDaemon 与 SSH 回来；Model 卷仍为 APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，现已挂载 `/Volumes/Model`。但当前没有 oMLX/LM Studio 进程或 8000/4000 监听；`/Library/LaunchDaemons` 仅发现 Model UUID 挂载守护，oMLX plist 仍在用户 LaunchAgents 目录、登录窗口时未加载。`tmutil destinationinfo` 为 `No destinations configured`。所以磁盘物理迁入已完成，模型服务接入与 Time Machine 首备没有完成；本轮未改 oMLX、TCC 或 Time Machine 设置。

### 2026-12-06 00:04 CST 04 headless 状态与正式维护基线复核

从 MBP 严格 SSH 复测 `unit-mac-04`：`com.tailscale.tailscaled` 仍由 `/Library/LaunchDaemons` 以 system LaunchDaemon 运行，Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载在 `/Volumes/Model`。oMLX/LM Studio 进程及 TCP 8000/4000 监听均未发现；`tmutil destinationinfo` 仍为 `No destinations configured`。这确认无人登录时基础管理链在线，但推理和 Time Machine 业务仍未接通。

同一时段从 MBP 严格 SSH 到正式维护采集端 `unit-mac-03`，运行 `tools/maintenance_check.py --summary`，得到 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。因此全舰队运维验收仍未完成，在线采样不能替代各节点账号、网络、服务、更新与备份恢复验收。

账号分组实施仍受 Tailnet 管理端人员 roster 权威读数缺失限制；现有只读观测器只落策略/设备/DNS/Services 的计数与摘要，不应从设备标签或共享设备 owner 推断真实人员。当前可安全推进的是角色模板、权限矩阵和本机 named account/PVE audit 的分层；生产 Tailnet 人员组变更需取得真实成员清单、独立身份分工及可回滚写权限后，逐条做策略测试与客户端负向验收。本轮未改 Tailnet ACL/DNS、账号、oMLX、TCC 或 Time Machine。

### 2026-12-06 00:08 CST A/B 管理链与 DNS 后端复核

MBP 先按短主机名尝试严格 SSH 时因 `known_hosts` 中没有短名条目而拒绝连接；未关闭主机密钥校验。随后以现役 Tailnet IP 作为 `HostKeyAlias`，并核对已有 known_hosts 键后，分别成功连接 A `unit-ops-01` (`100.111.221.105`) 和 B `unit-net-01` (`100.127.82.84`)。两台 `tailscaled` 与 `work-agent-dns-pilot.service` 均 active。

定位到调用差异：Fleet Ops 生成的 SSH 条目为 `StrictHostKeyChecking accept-new`，且没有设置 `HostKeyAlias`。本轮命令显式覆盖为 `StrictHostKeyChecking=yes` 后，OpenSSH 按短名查找 host key，因此拒绝；用 IP `HostKeyAlias` 后固定键验证通过。长期修复应在 Fleet Ops SSH 配置生成真源里配置稳定的 `HostKeyAlias=<Tailnet IP>` 并采用严格校验，再生成与实测，不应靠 `accept-new` 或关闭 host-key 校验消除提示。本轮没有编辑 Fleet Ops 的生成物或其 dirty worktree。

从 MBP 分别向 A/B 的 Tailnet DNS 端点查询 `ops.remote.svc.unit.internal A`，两者均返回唯一后端 `100.127.82.84`。A 的 `work-agent-lan-standby-https.service`、`work-agent-lan-standby-origin.service` 为 active，备用 HTTPS 监听在 LAN `192.168.77.31:9443`；A 的系统 `nginx.service` inactive 是因备用路径由独立服务承载。B 的 `nginx.service` active，9443 监听 `0.0.0.0`。这证明当前 A/B DNS 应答与服务角色分工仍在，但没有改变“后端 B 单点、A 仅为已验收 Fleet Ops 摘要客户端提供 LAN 备用入口”的边界。未改 DNS、Nginx、Tailnet ACL 或路由。

### 2026-12-06 00:16 CST Tailnet Services 与 Model 自动挂载核验

通过本机钥匙串中的既有只读 OAuth 会话查询 Tailnet Services API，只输出计数与 HTTP 状态：HTTP 200，`vipServices` 数量为 0。当前 DNS 和自建 CoreDNS/Nginx 仍承担已部署的服务入口；Tailscale Services 尚未登记服务，不能声称已纳入其服务发现/调度面。本轮没有读取或记录令牌，也没有申请写权限。

MBP 严格 SSH 到 `unit-mac-04` 再核验 Model 盘：主机名正确，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前挂载 `/Volumes/Model`。`com.work-agent.model-volume-mount` 是系统 LaunchDaemon，`RunAtLoad=true`、`StartInterval=60`，执行 `/usr/local/libexec/work-agent-model-volume-mount.sh`；脚本只在卷未挂载且 UUID 可见时调用 `diskutil mount <UUID>`，不改内容。当前挂载状态正确，但这次只读检查不能证明下一次冷启动后守护能自行完成挂载；过去一次受控启动因手工挂载早于 60 秒重试，自动挂载仍未获独立验收。当前未发现 oMLX/LM Studio 进程，模型服务接入仍未完成。

### 2026-12-06 00:22 CST 04 无桌面登录状态与维护采集权威源复核

通过已登记 SSH 主机密钥从 MBP 再次连到 04，现场读到 `console=root`、系统 `com.tailscale.tailscaled` LaunchDaemon `running`；明确传入其 socket `/var/run/tailscale.brew.sock` 后，Tailscale CLI JSON 为 `BackendState=Running`、`Self.Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`。Model UUID 仍挂载在 `/Volumes/Model`，oMLX/LM Studio 进程为 0，TCP 8000/4000 监听为 0。此前默认 socket 的 CLI 命令没有返回 JSON，原因是 CLI 没有指向 LaunchDaemon 使用的 socket；这属于客户端查询路径错误，不是 Tailnet 离线证据。

维护回执必须在正式采集端 `unit-mac-03`（M4）读取：该端 `maintenance_check.py --summary` 当前为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`，逐台 JSON 为 37 台、33 份有效结构回执、4 台缺回执、0 份 INVALID。管理访问仍 BLOCKED 的 13 台分布为：`embp2014`（样本 UP）、`y7000p`（SKIPPED）、`bot-01`–`bot-08`（样本均 UP）、`vm-code-01`、`vm-browser-01`、`unit-studio-01`（样本 UP）；另有 `aly` 的更新项 BLOCKED。MBP 本地状态目录没有 maintenance 子目录，因此在 MBP 上直接运行检查会把 38 台都显示为缺回执；该本地结果不是权威值，不能用于判断正式回执被删除。本轮没有改回执或生产配置。

同一连接中对 Model 自动恢复做了无重启验收：确认 04 没有 oMLX/LM Studio 进程或 8000/4000 监听后，正常卸载 `/Volumes/Model`，立即 `launchctl kickstart system/com.work-agent.model-volume-mount`。约 2 秒后卷由已有 LaunchDaemon 自动挂回；复核 UUID 仍为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。过程中第一次等待命令误用了不存在的 macOS `/usr/bin/sleep`，导致流程提前退出；随即使用 `/bin/sleep` 路径触发守护并确认恢复。卷已恢复，不存在当前挂载缺失。此项证明已开机系统中的挂载守护可自愈，不替代冷启动时介质识别和自动挂载验收；也未改动卷内容或格式。

### 2026-12-06 00:24 CST 04 两条独立管理路径即时复验

从 MBP 分别实际 SSH 到 `unit-mac-04`（Tailnet MagicDNS 直连）与 `unit-mac-04-tb`（经 `unit-mac-03` 的 Thunderbolt Bridge `10.251.247.4`）。两条路径均返回真实主机名 `unit-mac-04`；Thunderbolt 入口复用固定 HostKeyAlias `192.168.77.204` 并强制 `StrictHostKeyChecking=yes`，Tailnet 入口也使用对应固定 host-key 配置。初次尝试的 `unit-mac-04-lan` 并非当前 SSH 配置中的别名，DNS 解析失败是别名错误，不是 LAN/桥接链路失败。本复验确认此刻有两种可用管理路径，不等价于任一链路故障时另一条路径必然自动接管；未改 SSH 配置或网络设置。

随后从同一 MBP 用 SSH 数据通道各传输 16 MiB 零填充数据到远端 `/dev/null`：Tailnet `unit-mac-04` 完成 2.663 秒，约 6.01 MiB/s；Thunderbolt `unit-mac-04-tb` 完成 3.190 秒，约 5.02 MiB/s，均退出 0。Tailnet ping 通过 MBP 实际 socket `/var/run/tailscaled.socket` 返回约 35 ms，路径显示经 `39.144.78.132:9830` 中继；因此本测量的 Tailnet 路径不是已证明的 direct。Thunderbolt 对端的 5 次 ICMP ping 全丢但 SSH 和数据传输成功，当前只证明 ICMP 不应答，不能单凭它推断 TCP 服务或桥接通道失败。初次 Tailnet ping 因误用 04 的 `/var/run/tailscale.brew.sock` 而失败，改用 MBP 实际 socket 后查询成功。以上为单次低负载基线，尚缺多轮波动、网卡协商速率/错误计数和代表性生产负载资源读数，故 `network_performance` 仍保持 PENDING；没有写维护回执。

接口侧交叉核验：04 主有线口 `en0` 为 active、MTU 1500、`2500Base-T <full-duplex>`，LAN 地址 `192.168.77.204/24`；默认路由经 `en0` 到 `192.168.77.1`。Thunderbolt `bridge0` active、MTU 1500、`10.251.247.4/28`，成员接口含 `en2/en9/en3/en4`；其中 en9 active。另见 `en6` active、`100baseTX`、但地址为链路本地 `169.254.109.67/16`，不视为已验证备用上行；Wi-Fi `en1` 当前未关联 AP，虽读到 `192.168.1.75`，不把其地址误当作无线可用证据。接口错误计数未从本次 `ifconfig` 读到，所以该项仍待取得可用驱动计数或同场景对照样本。

### 2026-12-06 00:10 CST 全舰队维护维度缺口盘点

从 MBP 严格 SSH 在 M4 正式采集端执行 `tools/maintenance_check.py --json`，只汇总 37 台声明主机的现有回执状态，没有触发设备采集或写入。总账为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。分维度统计为：身份 `PASS=20/PENDING=17`；管理访问 `BLOCKED=13/PENDING=24`；网络性能 `PENDING=37`；服务健康 `PASS=4/PENDING=33`；监控 `PASS=6/PENDING=31`；更新 `PASS=2/BLOCKED=1/PENDING=34`；备份恢复 `PASS=2/PENDING=35`。

该读数说明 Fleet Ops 已有 37 台逐节点维护回执结构，但全舰队网络容错尚未进入验收状态，服务健康覆盖、监控与恢复能力也没有相应证据。后续应先恢复管理访问被阻断的 13 台，再按网络路径类型逐台证明至少两条独立恢复/管理路径；每条路径分别验收连接、DNS、TLS、授权与故障回切。当前数字只代表正式回执内容，不代表所有机器的现场实时链路状态；不因样本在线或配置存在而自动补写 PASS。

进一步按维护 JSON 的 `reachability.sample_status` 交叉分层，管理访问 `BLOCKED` 的 13 台中，`bot-01`–`bot-08`（其中 `bot-05` 是 PBS 主机）、`vm-code-01`、`vm-browser-01` 与 `unit-studio-01` 的最近样本为 `UP`；`embp2014` 为 `DOWN`，`y7000p` 为 `SKIPPED`。因此前述 11 台不能因为“管理访问 BLOCKED”就按掉电或网络不可达处置；其运维凭据/身份与 SSH 管理验收仍未通过，确切阻断原因需按各节点现有授权路径查明。接入处理须先建立具名账号和主机密钥固定，再验证权限边界，不能批量推送共享 root 密钥或放宽 Tailnet ACL。

### 2026-12-06 00:12 CST Tailnet 人员组现役策略只读核验

使用 MBP 本机钥匙串中既有只读 OAuth 身份，直接向 Tailscale 官方 API GET 当前 ACL 策略；仅在内存提取组数与授权规则计数，不保存策略正文、成员邮箱、客户端 secret 或 bearer token。API 返回 HTTP 200、ETag 存在；当前 `groups=0`、`grants=25`、旧式 `acls=0`、`tagOwners=10`。这将账号分组的现状从历史记录升级为本轮实时证据：设备标签机制已经有 10 个 owner 映射，但没有 Tailnet 人员组。当前 OAuth 仅有读取 scope，无策略写权限；成员 roster 也未读出，因此本轮未创建人员组、未推测成员、未改变 25 条现役授权。下一步需要经授权管理流程取得真实 roster 与策略写权限，先做人组候选规则和 allow/deny 测试，再保留回滚地分批实施。

本次从 M4 读取的维护摘要仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`（36/37 个登记主机有样本，snapshot=`FRESH`）。账号组仍是蓝图模板：Tailnet 人员 roster 未得到权威读取，不据设备身份推断成员或写入新 groups；PVE 四节点 `xiamingxing-audit@pve` 的节点级 `Sys.Audit` 已通过 HTTPS 正反向权限验收。正式任务仍由 OMO Broker/Ledger 管理，Fleet Ops 只维护节点/服务目录与健康状态；不新建并列调度权威。

### 2026-12-06 00:35 CST Bot/VM 管理账号与密钥现役只读复核

从正式采集端 `unit-mac-03` 经现役 SSH 别名只读核验 bot-01–bot-08、vm-code-01、vm-browser-01：十台均可用 root 公钥 SSH 返回主机身份；`sshd -T` 均为 `PermitRootLogin without-password`、`PasswordAuthentication no`、`PubkeyAuthentication yes`。十台 `/root/.ssh/authorized_keys` 均为 `600 root:root`、3 行，三把公钥的指纹集合逐台相同。没有修改账号、授权密钥或 SSH 配置。

账号差异：bot-01 的 `ops`（UID 1001）在 sudo 组，`sudo -l -U ops` 显示含 `NOPASSWD: ALL`，等同 root 权限；其余 7 台 bot 与 2 台 VM 未发现 `ops` 用户。`unit-studio-01` 的 `xiamingxing` 属 macOS admin 组。y7000p 的 SSH 主机可达，但 Windows 不提供 POSIX `sh`，原 POSIX 命令失败不能算节点离线；`embp2014` 本轮 SSH 超时。历史阻断证据引用的 `20261126-maintenance-initial-evidence.json` 在正式端限定目录内未找到，当前阻断原因仍不可判。

本轮从 M4 到 12/13 台获得只读 SSH 正向连接；这不等于 management_access 验收通过，仍缺权限边界负向验证与具名运维账号双会话验证。共享 root 公钥的归属和 bot-01 的无密码全权 sudo 需逐项盘点；在确认每把密钥持有人、建立可回退的具名账号并验证第二条登录路径前，不批量替换密钥、不关闭 root break-glass、不改变 sudoers。账号审计尚未完成，维护状态继续保留 BLOCKED/PENDING。

### 2026-12-06 00:40 CST 共享 root key 与 MBP 公钥文件匹配

在 MBP 本机计算 `~/.ssh` 下公钥文件的 OpenSSH SHA-256 指纹，并经 `unit-mac-03` 的只读 SSH 通道读取 bot-01 `/root/.ssh/authorized_keys` 的指纹；集合逐项完全一致。匹配到 MBP 本地公钥文件 `~/.ssh/id_ed25519.pub`、`~/.ssh/id_ed25519_um870.pub`、`~/.ssh/tmp/mini_key.pub`。该结果把现役共享 root key 收敛到三份有名公钥文件，但文件匹配不证明私钥当前由谁持有、是否复制到其他设备、`mini_key` 的实际责任人，也不说明每把 key 访问这十台机器的业务必要性。故仍保留原 authorized_keys 与 root break-glass；下一步需盘点私钥实际存放/agent 加载设备、对应使用者和用途，再规划逐台具名账号替换与移除。

MBP 本机本轮还检查了对应私钥路径的存在性：`id_ed25519` 与 `id_ed25519_um870` 私钥文件存在，`tmp/mini_key` 私钥文件不存在；当前 shell 没有可连接的 ssh-agent。因此只能确认 MBP 有两份匹配私钥文件、另一份对应公钥仅有本地副本，不能确认 mini 设备是否仍持有私钥或正在使用。私钥内容未读取。

### 2026-12-06 00:44 CST unit-mac-04 登录窗口冷启动后的无头管理与推理服务分层

从 MBP 经严格 Tailnet SSH 进入 `unit-mac-04`，再经固定 HostKeyAlias 的 Thunderbolt SSH 别名做独立路径复验。系统 uptime 约 53 分钟；`/dev/console` 为 root，`who` 无交互用户，WindowServer 与 loginwindow 存在，确认当前停在 macOS 登录窗口。FileVault 为 Off，AC `autorestart=1`。系统域 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist` 中 `com.tailscale.tailscaled` 为 running；使用该 daemon 的 socket 查询到 Tailnet `Online=true`，SSH 两条路径均返回主机名。故本次重启后无需图形用户登录，远程管理链已恢复；这不代表 WindowServer panic 根因已修复。

Model 卷当前仍由 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载到 `/Volumes/Model`。挂载 LaunchDaemon 最近运行成功并正常退出；服务不常驻进程是预期结构。相反，oMLX :8000 与内置网关 :4000 均无监听，健康端点无应答。`gui/502` 登录域不存在；oMLX 三个旧启动器与 `com.local.work-agent.studio-omlx` 都是用户 LaunchAgent，尚未在这次登录窗口环境加载。

只读配置元数据核验：已装 oMLX.app 为 0.8.4，用户 `~/.omlx/settings.json` 权限 `0600`，主 API key 存在、跳过鉴权关闭、匿名推理关闭，但 server host 当前仅为 `127.0.0.1`、port 8000。API key 值未读出。随 App 提供的 `omlx-cli serve --help` 显示支持 `--headless`；官方项目文档也列出 `omlx serve --headless` 和 Homebrew service 作为运行方式，但不等于本机已具备开机、无登录自启。既有历史 runbook 记录 root LaunchDaemon 与另一个启动方争抢端口、造成重试风暴；因此不得简单把用户 LaunchAgent 复制成 root daemon。下一步应在不暴露密钥的前提下，设计以 `xiamingxing` 用户身份运行的系统级 headless 服务、Model 挂载依赖、Tailnet-only 受控入口及登录后防重复启动，再做单机回滚保护试点。本轮未启动/停止 oMLX、未改配置或权限。

### 2026-12-06 01:22 CST unit-mac-04 Tailnet approval and unit-mac-01 TCP/22 trace

用户批准了 pending Tailscale 设备 `unit-mac-04`。从 MBP 严格 SSH 复核 04：`/dev/console=root`、系统 `com.tailscale.tailscaled` running，使用 `/var/run/tailscale.brew.sock` 查询为 `BackendState=Running`、Online、地址 `100.106.3.109`，FileVault Off。该证据说明当前登录窗口可管理，不等于未来冷重启验收。

01 仍可经 `unit-mac-01-tb` Thunderbolt 救援路径 SSH。必须使用 `/var/run/tailscale.brew.sock` 查询；它返回 Online、地址 `100.85.78.34`。旧记录/对端状态中的 `100.74.244.58` 是另一条残留身份：01 同时有 `utun2=100.74.244.58` 和 `utun5=100.85.78.34`，System Extension `io.tailscale.ipn.macsys.network-extension` 版本 1.104.2 activated/enabled，而 Homebrew CLI daemon 版本 1.106.3。MBP 发往 `.85:22` 的 SYN 已在 01 `utun5` 抓到，但没有观察到 SYN-ACK；TCP/22 有监听、Remote Login 为 On，Application Firewall 明确允许 sshd wrapper，PF 顶层规则无 TCP block。故障聚焦 01 入站数据路径；残留旧扩展/客户端变体冲突是强线索但仍未证实为唯一根因。没有改 ACL、防火墙、扩展或重启。

从 MBP 同轮读取扩展版本：02 为 1.104.5（其 CLI 正确 socket 尚未确认）、03 为 1.104.1 且 CLI Tailnet Running `100.93.88.38`、04 为 1.106.4 且 CLI Tailnet Running `100.106.3.109`；四台都仍有 Tailscale 系统扩展登记。下一步按官方变体迁移流程逐台收敛，在继续保留 Thunderbolt/LAN 救援通道的前提下，先准备可用的 Standalone 扩展管理工具，再受控停用旧扩展并安排重启/验证；不得禁用 SIP 或放宽 ACL。总体中枢、账号、存储/Model、记忆、任务调度与全舰队维护仍未结项。

### 2026-12-06 01:30 CST unit-mac-04 登录窗口、Model 与单位 Mac 复核

MBP 严格 SSH 复核 `unit-mac-04`：启动时间为 2026-12-05 23:47:47 CST，当前 `/dev/console=root`（停在登录窗口）；Tailnet MagicDNS `unit-mac-04` 与 Thunderbolt 别名 `unit-mac-04-tb` 两条 SSH 路径都能返回主机名。系统 `com.tailscale.tailscaled` LaunchDaemon running，使用 `/var/run/tailscale.brew.sock` 查询 `BackendState=Running`、Online，地址 `100.106.3.109`。FileVault Off、AC `autorestart=1`。这是当前启动下无需图形登录的管理证据，不替代未来冷启动或断网恢复验收。

04 的 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍正确挂载到 `/Volumes/Model`；`tmutil destinationinfo` 返回 `No destinations configured`，oMLX/LM Studio 端口 `8000/4000` 无监听。DiagnosticReports 仍保留 12 月 4 日 WindowServer watchdog/panic 报告；本轮没有读取或修改原件。

复核单位四台 Mac：01–03 当前有 `xiamingxing` 控制台会话，04 为登录窗口；四台 FileVault Off、AC `autorestart=1`。01/03/04 的 Homebrew `tailscaled` 由系统 LaunchDaemon 管理，实际 socket 读数在线；02 的服务标签是 `sh.brew.tailscale`（不是 `com.tailscale.tailscaled`），默认 socket 查询可返回 `Running/Online`，地址 `100.124.50.75`。因此此前把 02 标为 socket 不可读是查询标签/路径错误，不是离线。

01 现在从 MBP 和 04 到 Tailnet 地址 `100.85.78.34:22` 均超时；01 从本机向 MBP 的 Tailscale ping 可经 DERP 与直连返回 pong，01 的 `*.22` 正在监听；04 到 01 的 LAN `192.168.77.202:22` 可连。故障仍限于 01 的 Tailnet 入站 TCP 数据路径。未改 ACL、防火墙、扩展、账号、磁盘或重启任何机器。M4 正式维护摘要仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。

### 2026-12-06 01:36 CST Time Machine 盘与网络中枢 A/B 当前入口复测

04 上只读核对外置物理盘后，确认 2TB Model 为 `/dev/disk4`，1TB TimeMachine 为 `/dev/disk6`；目标 APFS UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，此前未挂载、卷已用约 975KB、FileVault/卷加密为 No。通过 `diskutil mount <UUID>` 无损挂载到 `/Volumes/TimeMachine`，复读 UUID/卷名/挂载点一致；`tmutil destinationinfo` 仍为 `No destinations configured`，没有设置目标或启动首备。启用加密需用户设定并掌握备份口令，不能默认为不加密后就把备份当作已完成。

从 MBP 现读 A `100.111.221.105`、B `100.127.82.84`：两端 UDP 与 TCP DNS 都对 `ops.remote.svc.unit.internal` 返回 B `100.127.82.84`。同名 HTTPS `:9443/healthz`：A 连接失败；B 返回 TLS verify 18（自签名证书，正常信任链校验失败）。因此目前是双 DNS 应答、单业务后端，且服务 TLS 未验收；没有改 DNS、Nginx、证书或 ACL。

Fleet Ops 本地仓当前有大量未提交改动并落后远端 46 个提交，包含 service health、collector、cycle、HawkUI 和 inventory 改动；本轮只读查看，未修改、未运行其探针或测试，以保留既有工作所有权。

### 2026-12-06 01:41 CST unit-mac-04 no-login state and oMLX launch boundary

从 MBP 严格 SSH 复核 04：`/dev/console=root`；Tailscale system LaunchDaemon 为 Online；Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 和 TimeMachine UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 均已挂载。TimeMachine 仍未加密、`tmutil destinationinfo` 无目标，未启动备份。oMLX 原生启动器只读 `--check` 通过，确认其仅绑定 `127.0.0.1:8000`、认证开启、匿名推理关闭，且选择内置 4B 模型。GUI 域不存在，`:8000`/`:4000` 无监听。尝试把既有 LaunchAgent bootstrap 到 `user/501`，普通用户与 sudo 两种方式均收到 launchd I/O error，服务未加载、配置未改变。结论：04 当前无图形登录下的远程管理已工作；oMLX 无图形启动尚未恢复。下一步若做开机服务，需新增受控系统 LaunchDaemon，以 `xiamingxing` 身份运行并显式设 `HOME`，声明 Model 挂载依赖、限制本机/Tailnet入口、防止 GUI 登录后重复启动，先建立逐项回滚再单机验收；不能复制 root 启动器或把失败 bootstrap 当作已解决。本轮未启动推理、未改 oMLX/Tailscale 配置、未重启。

### 2026-12-06 01:48 CST unit-mac-04 oMLX system-domain headless backend

为解决登录窗口下 GUI LaunchAgent 不会启动的问题，在 04 建立并验收系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless`，`UserName=xiamingxing`/`GroupName=staff`，显式设置 HOME 和离线环境，启动已存在的 `studio128-durable-model-v1/run-local-omlx.py`。该 runner 只绑定 `127.0.0.1:8000`、读取权限 0600 的原生设置、要求 API key、关闭匿名推理和在线模型下载；本轮只加载内置 4B 模型配置，不使用 `/Volumes/Model` 中的权重，也不向 Tailnet 暴露端口。旧 `com.local.work-agent.studio-omlx` GUI plist 已备份至目标机 `/var/backups/work-agent-omlx-headless-1796492787-7e3264/` 并移出 LaunchAgents，避免登录后双启动；可用备份恢复原文件。现场回执：LaunchDaemon PID 6285/UID 501；`/health=200`、匿名 `/v1/models=401`、原生认证 `/v1/models=200` 且预期模型在册；`lsof` 确认仅 `127.0.0.1:8000`。第一次验收错误地由 root 读取 0600 用户设置，触发自动回滚；修正为用户态验收后成功部署，key 未打印、未进参数或日志。尚未做受控重启、实际推理、Serve/Tailnet 发布或 Model 盘模型目录接入；TimeMachine 仍未加密且未设目的地。本轮不据此宣称完整生产准入。

### 2026-12-06 01:50 CST unit-mac-04 DNS and service reachability across Tailnet

从 04 的 Tailnet daemon 实测 `tailscale ping` 至 A `100.111.221.105` 与 B `100.127.82.84` 均成功（2–3 ms，路径分别经 LAN `192.168.77.31` 和 `.237`）；这只证明 Tailscale peer 可达。直接向 A/B 的 UDP 与 TCP/53 查询 `ops.remote.svc.unit.internal` 都收到 DNS `REFUSED`；04 的 macOS split resolver 已含 `remote.svc.unit.internal`，但系统解析仍失败。Tailnet TCP/9443 至 A、B 均超时；从 04 LAN 侧 `.236` 的 22/53/9443 均不可达，`.237` 的 22/9443 可达。04 到 A/B 的 SSH/Tailnet 22 也超时；经 MBP `ProxyJump=unit-mac-04` 尝试连接 B LAN `.237` 时因目标拒绝现有公钥失败，未做写操作。该组合与 DNS/Nginx 的来源白名单及 Tailscale ACL 覆盖不足相符，但尚未读取服务器规则证明具体是哪一层拒绝。下一步需从已授权的管理通道核对 B 的来源白名单、A 管理/路由路径及 Tailnet policy，按最小范围纳入 04 的 `100.106.3.109`，同时为 DNS UDP/TCP 53 和所需 HTTPS 入口分别授权；不能仅因 peer ping 成功就认定 DNS/业务访问正常。本轮未改 DNS、ACL、服务器规则或证书。

### 2026-12-06 01:55 CST M4 maintenance snapshot after 04 service recovery

从 03/M4 严格 SSH 运行 Fleet Ops 维护检查（只读）：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory OK、snapshot FRESH；04 当前维护账仍为 sample UP，identity PASS、service_health PASS、monitoring PASS，但管理访问与网络性能仍 PENDING。此分类没有独立区分刚部署的 oMLX 后台服务，所以本轮 oMLX 的独立现场验收仍以 01:48/01:50 记录为准。多个 bot 的接入仍 BLOCKED，285h-01/02/03 管理/网络/服务/备份多为 PENDING；不以本轮单台 Mac 服务恢复代替舰队完成。
### 2026-12-06 01:59 CST 单位 Mac 无头守护复核

从 MBP 对单位 Mac 做有界只读 SSH：02、03、04 均可达，当前 console 分别为用户会话、用户会话、`root`（loginwindow）。02 系统域运行 Homebrew `sh.brew.tailscale`，03/04 运行系统域 `com.tailscale.tailscaled`；三台 Tailscale CLI 均报 `BackendState=Running`。04 的 `com.local.work-agent.studio-omlx-headless` 仍在运行，`/health=200`，Model 卷存在。01 的 MagicDNS SSH 在本轮 `ConnectTimeout=5` 下超时，需保留该机 Thunderbolt 救援路径，不能把单次超时解释成机器关机。

02/03/04 的系统 launchd 清单仍有 Tailscale Network Extension，版本分别为 1.104.5、1.104.1、1.106.4；它们与正在运行的系统 Tailscale daemon 并存。先前也见 01 有旧扩展与 Homebrew CLI 版本差异。这个证据说明客户端形态尚未收敛，但不证明是 01 SSH 故障的根因。此轮未卸载扩展、切客户端、重启、改 Tailnet ACL 或防火墙；保持现场和现有救援通道，等有每台机器独立的回退与维护窗口后再逐台治理。

该轮是登录后即时运行态检查，不构成冷启动接受。账号分组、网络中枢 DNS/HTTPS 白名单、存储与 Time Machine、其他中心及全舰队维护仍分别有待办；不要据这次单机验证宣称总体落地。
### 2026-12-06 02:02 CST unit-mac-01 管理路径复核

从 MBP 使用 `unit-mac-01-tb` 并显式禁用 SSH multiplex，仍能成功返回 `hostname=unit-mac-01`、`console=xiamingxing`；读取有效 SSH 参数后确认此别名经 `ProxyJump=unit-mac-03` 到 01 的 Thunderbolt 地址 `10.251.247.1`，host key alias 为 `192.168.77.202`。因此这是独立于 01 Tailnet 地址的可用 SSH 管理路径，但依赖 M4 `unit-mac-03` 与 Thunderbolt bridge，不能描述为不依赖其他节点的第二条端到端链。

01 系统 LaunchDaemon `com.tailscale.tailscaled` 正在运行，使用 `/var/run/tailscale.brew.sock`；CLI 状态列出 `unit-mac-01` 的 Tailnet IP `100.85.78.34`。本轮 MBP 到该 MagicDNS/Tailnet 端点的 SSH 仍超时。故当前是 Tailnet 入站故障而非整机离线；未改 ACL、PF、Application Firewall、Tailscale 扩展或重启。02:02 连接复核加强了备用管理路径证据，但不改变 01 TCP/22 故障根因未明的结论。
### 2026-12-06 02:04 CST A/B DNS 与 B 管理面复测

从 MBP 直接向 A `100.111.221.105`、B `100.127.82.84` 分别发 DNS UDP/TCP 查询；四次均得到有效 A 记录 `ops.remote.svc.unit.internal → 100.127.82.84`。这与 04 在先前时点收到 REFUSED 不同，证明 DNS 行为受来源/时段影响或中间状态已变化；尚未查明原因。无论来源，A 与 B 当前都给同一个 B 地址，故仍是单服务后端，没有 DNS 健康切流证据。

MBP 到 B 的 `:9443` TLS 握手可完成，但系统证书验证失败（self-signed）；仅对 `/healthz` 的一次只读探测使用 `curl -k` 后得到 HTTP 200（`tls_verify=NOT_CHECKED`），这只能证明该路径上的 Nginx 健康端点应答，不能证明标准 HTTPS 客户端信任或访问策略完整。经 Tailnet IP `100.127.82.84` 的 `xiamingxing` SSH 公钥登录仍是 `Permission denied (publickey)`；配置的 short alias `unit-node-02` 在 MBP 当前系统解析失败。未改服务端配置或密钥，受控恢复 SSH key 仍是后续修改白名单/证书/ACL 的前提。
### 2026-12-06 02:09 CST A/B HTTPS 服务面交叉测试

从 MBP 分别将 `ops.remote.svc.unit.internal` 指向 A `100.111.221.105` 与 B `100.127.82.84`，对 `:9443/healthz` 做有界 HTTPS 请求。A 在 34 ms 内拒绝/未建立 TCP 连接；B 成功返回 HTTP 200，但本次探测跳过了证书验证。结合 02:04 两侧 DNS 均将该名称解析到 B，可确认当前 DNS 与 HTTPS 都没有 A/B 双活或自动切换，服务数据面单点在 B。B 标准 TLS 信任未通过，不适合当前作为已验收服务入口。本轮只读，无改动。
### 2026-12-06 02:11 CST B 管理认证路径修正

从 MBP 以 `BatchMode=yes` 的只读 SSH 握手读取认证能力：直连 B Tailnet `100.127.82.84` 只提供 `publickey`，因此上一节建议用 Tailnet IP 运行 `ssh-copy-id` 不可行，应作废。经 ProxyJump `unit-mac-04` 到 B LAN `192.168.77.237`，B 提供 `publickey,password`；MBP 本机 `known_hosts` 已分别固定 B Tailnet IP 与 LAN IP，且 04 跳板 host key 已固定。有效恢复路径应经 04 到 LAN IP 执行 `ssh-copy-id`，严格校验 host key，密码只在本机终端输入。当前没有在任何目标端写入密钥；等待用户现场终端认证。

### 2026-12-06 02:15 CST 04 登录窗口管理链及 Model 服务即时复核

用户报告 `unit-mac-04` 已开机。MBP 严格 SSH 实测主机身份正确；`/dev/console` 属主 `root`，表示当前停在登录窗口而非用户桌面。Tailscale 使用 system daemon 的实际 socket `/var/run/tailscale.brew.sock`，`BackendState=Running`，MagicDNS `unit-mac-04.starling-lungfish.ts.net`、IPv4 `100.106.3.109`；`/Volumes/Model` UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、可写；oMLX `127.0.0.1:8000/health` 返回 200。01–03 本轮均通过 SSH，Tailscale 后端为 Running，控制台用户均为 `xiamingxing`。这证明 04 当前无图形登录时管理链与已部署后台服务可用，不替代未做的断网自动切换、意外 panic 根因定位或下一次冷启动验收。未重启、未变更 ACL/路由/账号或 Model 数据。

### 2026-12-06 02:19 CST 单位 Mac 辅助接口和维护账刷新

从 M4 `unit-mac-03` 重跑权威只读维护检查：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`，快照样本年龄约 289 秒。该维护分类仍不等于整舰队完成。

MBP 对 01–04 做接口级只读验证：均有 en1 地址，向其配置网关做源地址 ping 成功；`route -n get -ifscope en1 192.200.0.106` 均选择 en1 和各自网关；用 `curl --interface en1` 访问 Tailscale 控制面均收到 HTTP 302。当前默认路由仍全部经有线 en0/`192.168.77.1`。01 en1 网关为 `192.168.177.1`，02–04 为 `192.168.1.1`。但 `networksetup -getairportnetwork en1` 四台均报告未关联 AirPort 网络，因此这些读数只证明 en1 有可用的 scoped 出口，无法确认无线 AP/上游身份独立，也没有停用 en0 验证自动故障切换。未改服务顺序、路由、SSID 或网络配置。

同批只读检查确认四台 `/Applications/Tailscale.app` 均不存在，系统 LaunchDaemon 文件分别是 01/03/04 `com.tailscale.tailscaled.plist`、02 `sh.brew.tailscale.plist`；四台 `AC Power autorestart=1`、FileVault Off，Tailnet 状态均 Running。02 的不同 plist label 是现役安装形态，不代表缺少登录前服务。未切换客户端、重启或改 FileVault/电源设置。

进一步用 `systemextensionsctl list` 复核发现四台仍有旧 Standalone `io.tailscale.ipn.macsys.network-extension` 记录且标记 `activated enabled`，版本分别为 01 1.104.2、02 1.104.5、03 1.104.1、04 1.106.4；四台同时运行 Homebrew `tailscaled`，CLI 版本为 1.106.3、1.104.5、1.104.5、1.106.4。系统扩展 CLI `tailscale sysext status` 在现役 Homebrew `tailscale` 上返回 unknown subcommand，因此不能用该入口核验/撤销旧扩展。未发现 Tailscale GUI App 或 `IPNExtension` 进程，但现有证据不足以断言扩展是否参与当前数据面，也没有证据证明它导致 01 入站问题。

官方资料对 macOS 无人值守口径存在冲突：macOS 变体页称开源 `tailscaled` 使用 `utun`、无 GUI、可登录前运行，并仅推荐由有经验管理员管理的无人值守安装；专门的 unattended 页面又称 macOS standalone system daemon 当前不受支持。变体页还要求不要并装 App Store 与 Standalone 两种 GUI 变体，但没有明确裁定“已移除 App、CLI daemon 正运行、旧 Standalone system extension 仍 activated”的迁移收尾。现场 04 登录窗口在线是直接运行证据；在厘清扩展归属和可回滚卸载方法前不批量停用，保留 LAN/Thunderbolt 与当前 daemon。官方参考：[macOS variants](https://tailscale.com/docs/concepts/macos-variants)、[run unattended](https://tailscale.com/docs/how-to/run-unattended)、[tailscaled daemon](https://tailscale.com/docs/reference/tailscaled)。

### 2026-12-06 02:27 CST 04 Model 盘当前推理接线复核

04 仍处于 loginwindow；系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 运行中，监听仅为 `127.0.0.1:8000`，健康端点 HTTP 200。只读检查 `/Users/xiamingxing/.omlx/settings.json` 的非敏感模型路径字段，当前 `model_dirs` 与兼容字段 `model_dir` 都指向内置盘 `/Users/xiamingxing/.local/share/work-agent/models`。因此外置 `/Volumes/Model` 虽已自动挂载、约有 993 GiB 空闲，但目前不是这个 headless oMLX 实例的模型目录。

同时读取 Model 盘上的旧自管目录：`/Volumes/Model/omlx/bin/omlx status` 当前报告“没有运行中的 omlx 服务”；盘内只读发现 `weights-local/vision/muse-glimmer-30b-4bit/config.json`，没有确认该模型已由现役 headless 实例注册或推理。旧自管配置、启动脚本与原 GUI/多服务布局不作为现役配置执行。官方 oMLX 当前源码已支持 `model_dirs` 列表、旧 `model_dir` 兼容及按目录发现模型，但这不能证明 Studio 上已安装的 0.8.4 版本、现有 system LaunchDaemon wrapper 或该模型格式完全兼容。故本轮不改设置、不重启、不加载模型、不移动数据；下一阶段应先对照 0.8.4 的固定版本实现，验证目标模型目录结构/格式及 wrapper 的启动参数，再通过可回滚副本做单模型影子发现与推理验收。官方源码参考：[oMLX settings.py](https://github.com/jundot/omlx/blob/main/omlx/settings.py)、[model discovery](https://github.com/jundot/omlx/blob/main/omlx/model_discovery.py)。

### 2026-12-06 02:50 CST 04 Model 影子推理成功但后台卷权限未解决

04 上已安装的 oMLX 0.8.4 原生 `discover_models_from_dirs` 能识别 Model 卷目录下的 Muse Glimmer，类型为 VLM，估算权重约 20.4 GB。临时影子实例使用随机本机端口和临时凭据，匿名模型列表为 401，认证列表能发现 Muse；实际聊天补全返回 HTTP 200、`finish_reason=stop`，对“只回答 2+2 的结果”返回 `2`。影子进程与临时目录随后清理。此证据只证明当前登录用户上下文、影子服务配置下可推理。

尝试把 Model 目录加入现役 `/Users/xiamingxing/.omlx/settings.json` 并由系统 LaunchDaemon 启动后，启动器读卷状态报 `MODEL_INVALID_PermissionError`，现役服务自动退到内置模型目录；LaunchDaemon 日志明确只发现原来的两个内置模型。因此没有把它记作外盘接入成功。诊断脚本曾有语法错误并触发服务重启限流；已从 `/Users/xiamingxing/.local/state/work-agent/studio128-durable-model-v1/backups/model-volume-20261205T184312Z/` 恢复原始 `run-local-omlx.py` 与 `settings.json`，随后重新 bootstrap 系统 LaunchDaemon。恢复验收：LaunchDaemon active/running，`127.0.0.1:8000/health` 为 200、匿名 `/v1/models` 为 401、认证模型列表为 200，清单只有 `MiniCPM5-1B-MLX` 与 `Qwen3-4B-Instruct-2507-MLX-4bit`；`lsof` 复核仅监听 `127.0.0.1:8000`。原 runner 与 settings 的 SHA-256 分别回到 `25cac5ea639748b86b65fcef8635e0d3b2807ae63678dfc4ac2f8334a6da3976` 与 `81be5135195d570ec959a9aaaf8b7fc86d0aa0611a0e474040a6c432041d1d19`。没有格式化/移动 Model 数据，也没有把模型端口暴露到 Tailnet。

后续要先定位系统 LaunchDaemon 访问外置 APFS 卷的 `PermissionError`（交互用户可读、daemon 上下文不可读）；确认可由系统支持的隐私权限或可回滚运行方式解决后，再重复服务上下文下的模型发现与推理验收。当前 Model 卷尚未接入现役推理服务。此时不得删旧模型或回收原备份。

Apple 的文件访问文档说明，可移动卷属于 macOS 隐私控制范围；应用首次访问且没有隐含授权时需要用户授权。这个机制与当前“交互读取成功、无人值守 daemon 报 PermissionError”相符。后续于 2026-12-06 02:58 CST 查到 TCC 直接证据，见下方新记录；不再把根因标为未知。若需授权，应走本机隐私设置或已受管理设备上的组织策略，不能尝试直接改 TCC 数据库。[Apple: removable-volume privacy authorization](https://developer.apple.com/documentation/bundleresources/information-property-list/nsremovablevolumesusagedescription)、[Apple: controlling app access to files](https://support.apple.com/en-mide/guide/security-pdf/secddd1d86a6/1/web/1)。

### 2026-12-06 02:53 CST 04 双管理路径与全舰队维护快照

从 MBP 用 StrictHostKeyChecking 验证 04 的 Tailnet SSH 成功；经 `unit-mac-03` 的 Thunderbolt 备用别名 `unit-mac-04-tb` 也成功，均返回 `unit-mac-04`。因此当前有两条可用管理链，但此读数只证明两条可分别连通，未演练自动切换，也未验证 03 故障时的 Thunderbolt 路径。

04 当前 `stat /dev/console` 为 `root`（loginwindow）；`com.local.work-agent.studio-omlx-headless` 为 running，Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载。推理服务配置已恢复到内置模型，Model 上的 Muse 暂未加入现役服务。

### 2026-12-06 02:58 CST 04 外置 Model 权限根因与无人值守选项

通过严格主机密钥 SSH 经 `unit-mac-04-tb` 只读检查，04 仍在 loginwindow（`/dev/console` owner 为 root），Model APFS 卷仍挂载，oMLX LaunchDaemon 为 running，`127.0.0.1:8000/health` 返回 healthy；Tailscale 用实际 socket 查询为 `Running/Online=true`，地址 `100.106.3.109`。双路径复核再次成功：Tailnet SSH 和经 `unit-mac-03` 的 Thunderbolt SSH 均返回 `unit-mac-04`。

根因由现场日志证实：TCC 对 `app.omlx`（签名 Team ID `PSK5TQ5T46L`）的嵌入式 Python 3.11 请求 `kTCCServiceSystemPolicyRemovableVolumes`，明确记录 `Refusing ... in background session`；相邻事件也对 `kTCCServiceSystemPolicyAllFiles` 记录 `modify TCCAccessRequest ... to be record_denial`。04 当前未注册 MDM（`Enrolled via DEP: No`、`MDM enrollment: No`），安装配置描述中也没有 PPPC 授权；本机 `tccutil` 帮助仅提供 `reset SERVICE [BUNDLE_ID]`，不是授权接口。因此外置 Model 推理的阻塞点不是卷未挂载或普通文件权限，而是后台会话没有可交互的 TCC 用户授权上下文。

结论与执行门：先需要一次本机用户会话，通过 oMLX 自己的文件选择器选择 Model 上的模型目录，让系统以受支持方式记录用户同意；之后仍必须在 loginwindow 的生产 LaunchDaemon 上做读目录、模型发现、鉴权和真实推理验收，不能把 GUI 影子推理当成后台权限通过。Apple 的 PPPC 资料也把 Removable Volumes 标为需要用户批准的授权方法；因此即使未来接入 MDM，也不能预先承诺它能静默绕过这次用户同意。当前未注册 MDM，既不能下发 PPPC，也没有授权写入路径。保持 oMLX 在内置模型目录运行，不反复试错、不写 TCC 数据库、不删或移动 Model 原始数据与备份。现场一次授权和后台验收完成前，Model 卷仍不算现役推理存储。[Apple: PPPC payload settings](https://support.apple.com/en-mt/guide/deployment/dep38df53c2a/web)。

另行复核的管理链：Tailnet 后端与 03 Thunderbolt 路径目前都在线，但这是并行可用入口，不是自动链路切换验收；全舰队 Fleet Ops 检查仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`，多数节点有 UP 样本不代表管理与维护项通过。本轮没有更改网络、Tailscale、账号、隐私权限或现役推理配置。

通过 `unit-mac-03` 以严格主机密钥重新运行 Fleet Ops `maintenance_check.py`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`，采样年龄约 119 秒。该快照中多数 active 节点样本为 UP，但这仍不代表管理、网络性能、服务健康、更新及备份各项已经 PASS；optional/offline/proposed 资产仍按原分层统计。一次尝试通过 `home-mac-01` 别名运行时遇到 SSH host-key verification failure，没有接受新密钥或修改 known_hosts；权威只读检查改由当前可验证的 `unit-mac-03` 完成。

### 2026-12-06 03:07 CST 04 开机登录窗口无头管理即时复核

用户报告 04 当前开机。从 MBP 使用既有严格主机密钥 SSH 成功读到 `hostname=unit-mac-04`，启动时间约 2026-12-05 23:47 CST，`/dev/console` 属主为 `root`（停在 macOS 登录窗口）。`com.tailscale.tailscaled` LaunchDaemon 为 running；经其实际 socket `/var/run/tailscale.brew.sock` 读得 `BackendState=Running`、`Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`、Tailnet IPv4 `100.106.3.109`。AC `autorestart=1` 已读回，Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载且可写；系统 oMLX LaunchDaemon running，`127.0.0.1:8000/health` 返回 `healthy`。这些证据证明此刻无需用户图形登录即可使用系统级管理 daemon 与本机健康端点；不证明本机 SSH 入站端口、远程推理、冷启动持久性或网络故障自动切换，本轮也未改配置。

关于“单位 Mac 全部 CLI-only”：必须区分“机器停在登录窗口、服务用 LaunchDaemon 运行”与“移除/禁用 macOS 图形登录栈”。前者已在 04 即时验证；后者不是受支持的 macOS 服务器安装模式，可能让现有恢复与应用兼容路径更差，且无法由本轮 WindowServer watchdog 日志推出它能消除 panic。故暂不禁用 WindowServer、不启用自动登录、不改 FileVault；逐台保留系统级 Tailscale、SSH 和现场恢复路径，下一轮安排有恢复通道的冷启动验收及 panic 前后日志/内存压力归因。04 的 Model 后台卷授权仍受 TCC 阻挡，health healthy 只代表现役内置模型服务健康。

### 2026-12-06 03:14 CST 全舰队服务健康调度与 04 存储复核

经 M4 `unit-mac-03` 再次运行正式 `maintenance_check.py`，快照仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`；节点近期 UP 样本不能替代管理、网络性能、服务、更新和备份恢复验收。M4 现役 Fleet Ops checkout 是 `7c62d4d`，`com.fleetops.cycle` 已加载；cycle/collect 源码没有通用 `tools/service_health.py` 调用，运行状态中有 `unit-endpoint-health.json`，但没有通用 service-health reading。全量通用探测目前没有进入生产周期。

代码安全边界复核：MBP 本地 Fleet Ops checkout 落后 `origin/main` 46 commits，并有覆盖 inventory、cycle、collector、HawkUI、SwiftBar 与健康探针的大批未提交改动；这些不是 M4 已部署版本，也不应由本工作区覆盖或直接部署。下一步由 Fleet Ops 变更 owner 先同步并审阅当前并行工作，再在其唯一周期/健康产物链里完成通用端点采集、鲜度与失败告警、离线/恢复演练；服务清单继续只读 `inventory/hosts.toml`。本轮未修改 Fleet Ops repo 或 M4 调度。

同一轮在 04 只读复核存储：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载，约 993 GiB 可用；TimeMachine 卷 UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 已挂载且可写，但 `tmutil destinationinfo` 仍返回 `No destinations configured`，没有启动首备。遵守用户此前“暂时只接盘、稍后再设置”的指示，不代选目标、不触发抹盘/接管流程。Model 后台访问仍受 TCC 阻挡；保持现役 oMLX 使用内置模型。

### 2026-12-06 03:16 CST 四台单位 Mac Tailnet 路径现测

在 unit-mac-01/02/03/04 分别读取 `tailscale netcheck`：四台均 `UDP=true`、IPv4 可用，IPv6 不可用；都报告 `MappingVariesByDestIP=true`、无 UPnP/PCP/NAT-PMP 端口映射，最近 DERP 为北京。北京 DERP 往返约 36–40 ms、上海约 46–52 ms、东京约 82–85 ms、新加坡约 104–112 ms。01 与 03 的 netcheck 同时出现 `routerIP/FetchRIB: sysctl: cannot allocate memory` 诊断警告，但仍给出完整有效结果；不能据此单独认定内存压力，需结合系统内存和日志另查。

从 04 发起 peer 检查：到 01 与 03 的尾网探测均建立 LAN 直连（约 4 ms、9 ms）；到 02 走 `DERP(bjc)`（约 51–65 ms），尚未建立直连。04 本机还能通过 Tailnet SSH 与经 03 的 Thunderbolt SSH 到达，且都返回 `unit-mac-04`、console owner `root`。这确认当前两条独立管理路径可分别使用，但没有做链路断开/自动切换演练。

网络兜底结论：四台共享同一单位出口和站点故障域，Tailnet 使用 UDP/DERP 是穿越 NAT 的能力，不是第二条物理 WAN；当前 netcheck IPv6 不可用，也没有端口映射。02 的 DERP 路径可维持加密管理连通，但时延较高，LAN TCP/22 可达不等于 Tailnet SSH 认证通过。现阶段保留 Tailnet 主路径、固定主机密钥的 LAN/Thunderbolt 备用路径和现场控制台；不宣称自动物理链路容错、WAN 故障接管或 DNS/HTTPS 服务 HA。下一次维护窗应单机分别记录失效检测、备用路径接管、恢复和回切耗时，且不要同时断开两条管理链。

### 2026-12-06 03:18 CST unit-mac-04 Tailnet 批准后连通复核

从 MBP 经 `unit-mac-04-tb`（经 03 的 Thunderbolt 跳板）及 `unit-mac-04`（MagicDNS/Tailnet）分别以严格主机密钥 SSH，均返回 `hostname=unit-mac-04`、console owner `root`。经 `tailscaled` 实际 socket `/var/run/tailscale.brew.sock` 读取到 `BackendState=Running`、`Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`、IPv4 `100.106.3.109`。这证明 04 当前处于无需 GUI 登录即可经 SSH 管理的状态；不证明刚重启后的冷启动保持、物理链路自动切换或外置 Model 的 TCC 权限已解决。

### 2026-12-06 03:20 CST 04 到网络中枢服务面交叉核验

从 04 直接访问 A `100.111.221.105` 与 B `100.127.82.84`：两台 UDP/53 与 TCP/53 均完成连接，但对 `ops.remote.svc.unit.internal` 的 UDP 和 TCP DNS 查询都返回 `REFUSED`（rcode 5、零答案）；TCP/9443 连接未建立。故此刻 A/B peer 在线、DNS 端口可连，不代表该来源被 CoreDNS 授权或 HTTPS 服务面可用。与 MBP 于 02:04 的 DNS 成功响应不同，问题具有来源/策略差异特征；仍需读取 A/B 的 allowlist 与 Tailnet ACL 来定位，不能靠扩大规则猜修。本轮未更改配置。

随后从 MBP 严格主机密钥 SSH 登录 B `unit-net-01`（`100.127.82.84`）做只读交叉核验：`work-agent-dns-pilot.service` 与 Nginx 均为 active，B 本机 SNI HTTPS `/healthz` 返回 200；但从 B 对 A、B 的 Tailnet DNS 地址查询同名仍返回 `REFUSED`。在 B 上访问 `127.0.0.1:53` 超时，说明服务没有在 loopback 提供 DNS。当前证据更支持 DNS 响应策略按来源/接口限制，而非两台 CoreDNS 进程都停止；但具体规则文件尚未读取，不能把来源 ACL 作为已证实根因，也不能把 B 健康端点 200 当作 DNS/HTTPS 用户面验收。

### 2026-12-06 03:28 CST 04 DNS 访问源修复与 B 待同步

进一步读取 A/B 的现役 Corefile 和 Tailnet 状态后，确认两台都在 CoreDNS ACL 中只允许 `100.68.80.44/32`（`mobile-mac-01`）与 `100.64.110.118/32`（`home-mac-01`）；A 另允许 `100.93.88.38/32`（`unit-mac-03`），随后均 `block` 其他来源。04 的 `100.106.3.109` 不在任一允许列表，正是其 DNS 查询收到 `REFUSED` 的直接规则原因。B 自己 `100.127.82.84` 也不在列表，故从 B 发起的自查询同样被拒。

在 A `unit-ops-01` 上以免交互 sudo 做最小原子变更：在 ACL 仅增加 `100.106.3.109/32`，保留既有客户端；写前 SHA-256 `dff6933c7f361e03a5343500ac764732cd3836f886550fb3b3c836e0b50b28f5`，写后 `1d78725411573523dd736f0666958884263e75d36c5ff3e822be10a7f963d461`，原件备份 `/var/backups/work-agent-coredns-acl-20261205T192937Z/Corefile.before`。CoreDNS 重启后为 active。04 对 A 的 UDP 与 TCP DNS 查询均为 NOERROR、返回 `ops.remote.svc.unit.internal → 100.127.82.84`；对 Tailscale DNS stub `100.100.100.100` 查询也返回 NOERROR。B 暂未更改：其原 ACL SHA-256 为 `0df5b459fa2439ef854c41e96fcabd21587d27aeed2bf8923e289d82c84240a2`，已准备只增加同一 `/32` 的受哈希保护脚本并传至 `/tmp/work-agent-coredns-allow-04.py`，执行需 B 上 `ops` sudo 交互认证。因 B 尚未同步，不能宣称双 DNS 均支持 04；继续由授权用户在终端输入 sudo 密码后运行该脚本，再从 04 分别验证 B 的 UDP/TCP 与 Tailscale split resolver。

同一轮发现 A `nginx.service` 为 inactive，A 的 TCP/9443 未建立；B 的 Nginx 健康端点对自身可返回 200，但 04 到 B 的 TCP/9443 未建立。故 DNS 查询恢复不等于 HTTPS 服务入口恢复。未启动或重配 A Nginx，避免把状态未知的 pilot 入口擅自提升为生产服务。

### 2026-12-06 03:34 CST HTTPS 入口当前禁用/未授权层复核

在 A 读到 `/etc/systemd/system/nginx.service -> /dev/null`，`LoadState=masked`、`UnitFileState=masked`；链接时间为 2026-12-03 21:56 CST。故 A Nginx 不只是暂时未运行，而是被明确 mask；未恢复它。非 root 的 `nginx -t` 显示配置语法 OK，但随后因无法打开 `/run/nginx.pid` 报权限错误，所以不能据此完成 root 配置验收。

B 的 Nginx 正在 `0.0.0.0:9443` 监听，网络 pilot 的 `ops.remote.svc.unit.internal` server block 仍只允许 `127.0.0.1`、MBP LAN `192.168.77.2`、`mobile-mac-01` `100.68.80.44` 与 `home-mac-01` `100.64.110.118`，然后 `deny all`；04 `100.106.3.109` 未授权。这是即使网络层放通后仍会遇到的应用层拒绝。当前从 04 到 B 9443 的 TCP 连接也无法建立，故需要再单独核对 Tailscale grants/主机防火墙，不能只改 Nginx allowlist 推断端到端恢复。A 的 9443 由于 Nginx 被 mask 当前没有服务端监听。本轮未更改 Nginx、防火墙或 Tailscale 策略。

### 2026-12-06 03:35 CST M4 正式维护检查刷新

从 MBP 以严格主机密钥 SSH 到 M4 `unit-mac-03`，运行 Fleet Ops 正式 `maintenance_check.py --json`，样本年龄约 35 秒，`inventory=OK`、`snapshot=FRESH`、汇总仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。摘要显示 `infra-ops-01`、`infra-net-01` 的 service_health/monitoring/updates 为 PASS，其管理访问、网络性能、备份恢复仍 PENDING；`unit-mac-04` sample UP、identity/service_health/monitoring PASS，但管理访问、网络性能、更新、备份恢复仍 PENDING；`compute-i9-01` sample UP、identity PASS，其余检查仍 PENDING。该正式检查未列出 unit-mac-01/02 两台机器作为独立库存项。节点可达与单机命令实测不自动转成维护回执或 PASS。

### 2026-12-06 03:41 CST 04 登录窗口下的管理与模型服务复验

04 当前在无人 GUI 登录状态仍可严格 SSH 管理，`/dev/console` owner 为 `root`（loginwindow）。Tailscale 1.106.4 通过实际 `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`、节点 `unit-mac-04`、IPv4 `100.106.3.109`；`com.tailscale.tailscaled` 系统 LaunchDaemon 与 Remote Login 均在。AC `pmset -g custom` 读到 `sleep=0`、`autorestart=1`、`womp=1`、`tcpkeepalive=1`，FileVault 为 Off。此次证明当前未登录状态可管理，不证明 WindowServer panic 根因已修，也不证明冷启动/断电后的无现场恢复。

Model PCIe APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前挂载在 `/Volumes/Model`。系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running，`127.0.0.1:8000/health` 返回 HTTP 200；未认证 `/api/status` 返回 401。服务进程存活与健康端点应答已复验，但外置权重是否被运行时加载仍未证实。

同次从 04 分别查询：A `100.111.221.105` 对 `ops.remote.svc.unit.internal` 返回 `100.127.82.84`；B `100.127.82.84` 没有返回答案；04 到 A/B 的 TCP/9443 均超时。因此 DNS ACL 仅 A 对 04 生效，B 尚未修复，HTTPS 两入口均不可达；Tailscale/SSH 控制面恢复不等于 DNS 或 HTTPS 高可用。

### 2026-12-06 03:48 CST M4 Fleet Ops 维护账刷新

经 SSH 在 M4 `unit-mac-03` 运行现役离线维护检查，snapshot 年龄 43 秒，`inventory=OK`、`snapshot=FRESH`，汇总 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。样本显示多个 bot worker 与 VM worker 处于 UP，`bwg2` 为 DOWN；`nas` 和 `unit-nas-01` 因回执缺失仍 PENDING。机器在线不会自动关闭管理访问、网络性能、备份恢复等待验项。该命令仅读取并输出维护结果，未改生产配置。

### 2026-12-06 03:50 CST 单位 Mac 无头路径与 sudo 只读复核

01–04 严格 SSH 均成功，Tailscale CLI 对四台均返回 `Running`；01/03/04 使用系统 label `com.tailscale.tailscaled`，02 使用 `sh.brew.tailscale`。四台 AC power 读数均为 `sleep=0`、`autorestart=1`、`womp=1`；01/02/03 console owner 为 `xiamingxing`，04 为 `root`（loginwindow）。Remote Login 在 01/02/04 直接读到 On，03 此次 `systemsetup` 查询需要交互 sudo；但该机当前 SSH 会话已成功，不能据此写成已现场验明 Remote Login 配置。04 是当前唯一实测未登录 GUI 仍在线的节点；其他三台仍处于用户桌面会话。

只读 `sudo -n -l` 显示个人账号 `xiamingxing` 在 01/02/04 持有 `(ALL) NOPASSWD: ALL`；03 持有 `(ALL) ALL`，另含 ServBay、`networksetup` 等免密命令。尚未改任何 sudoers。账号收敛前需要先核对 launchd/调度作业中的实际提权命令，先建立具名救援身份和回滚，再逐机缩小权限；不能因账号名称相同就推断四台权限一致。

同一批次逐台读取 `fdesetup status`，unit-mac-01/02/03/04 均报告 FileVault Off。它解释了为什么这些 Mac 当前可无人值守启动到 loginwindow，但也意味着启动卷静态加密保护未启用。未改 FileVault：开启它会引入重启后的解锁门槛；需先有经验证的 MDM/恢复密钥托管和现场救援方案，再单独安排维护窗口评估。

### 2026-12-06 03:52 CST Model 盘与推理运行目录对账

只读检查 04 的 `~/.omlx/settings.json` 白名单字段，headless oMLX 配置的 `model.model_dir` 仍为内置盘路径 `/Users/xiamingxing/.local/share/work-agent/models`，其中有两项目录；外置 `/Volumes/Model/LMStudio` 是另一棵模型树。通过进程内读取现有 API key、只放入 HTTP Authorization 头（不打印、不落盘）访问 `/v1/models` 得到 HTTP 200、`model_count=2`。因此 Model 盘物理迁移与自动挂载已做，但 oMLX 当前模型根仍指内盘；不能声称外置权重已被 headless 推理服务采用。未改路径、未移动模型、未重启服务，需先核对两棵目录的格式/内容映射并留出回退后再切换。

### 2026-12-06 04:08 CST 经 M4 复核 235H 中枢与访问策略断点

本机直连单位 Tailnet 主机失败后，改从 unit-mac-03（`tag:hub`）经其严格 SSH 主机密钥路径复核 `unit-net-01` 和 `unit-ops-01`，两台均可达；因此先前失败是执行端路径限制，不能解释成中枢离线。B `unit-net-01` 的 Tailscale、CoreDNS pilot、Nginx 均 active；主接口 `enp171s0` 持有 `192.168.77.237/24`，备用 `enp170s0` 和 Wi-Fi `wlo1` 当前 DOWN，未形成主机侧自动链路备份。A `unit-ops-01` 的 Tailscale、DNS pilot active，Nginx 为 masked；运维 API 只在 `100.111.221.105:18080`、`192.168.77.31:18080` 与 loopback 监听。

从 unit-mac-03 对 A/B 的 DNS 与 HTTPS 交叉测试：A 对私有服务名返回 B `100.127.82.84`，B DNS 对 hub 源返回 `REFUSED`；04 查询 A 正常、B 仍 `REFUSED`。B 的 `/healthz`、代理后的 `/readyz` 和 `/ops/summary` 从本机回环 + 正确 SNI 均为 200，证明 B 应用本身健康。M4 hub 到 B TCP/9443 可连接但收到 403；04 到 B TCP/9443 不通。官方 Tailscale 策略中已有 `tag:hub → tag:net` 的 tcp/9443 grant，`tag:inference` 只有 DNS 53 grant，没有 9443 grant，因此维持 04 对管理 HTTPS 的默认拒绝；不扩大该权限。实际断点是 B CoreDNS 来源 allowlist 漏掉 `unit-mac-03` (`100.93.88.38/32`) 与 `unit-mac-04` (`100.106.3.109/32`)，B Nginx 的 `ops.remote` vhost 同时漏掉 hub 源 `100.93.88.38`。A Corefile 已含两个 DNS 来源。

已准备并经哈希前像与脚本 AST 核验 B 的单次事务脚本，精确同步这两个 DNS 来源，并仅在 B 私有只读 HTTPS vhost 加入 hub `100.93.88.38`；对预期 SHA 不符即停止，写前备份、原子替换、`nginx -t`、服务重载/重启及失败回滚。脚本 SHA-256 `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4` 已通过 ProxyJump 严格主机密钥传至 B `/tmp/work-agent-b-hub-access.py`，权限 `0600 ops:ops`。B 的 `ops` 没有免密 sudo，配置尚未应用；需用户在本机终端输入 sudo 密码后运行该脚本。权限验证不通过前不宣称 DNS 双点或 hub HTTPS 已修复。

### 2026-12-06 04:37 CST NAS 备份目标目录与任务运行态复核

经 Tailnet 固定地址 `100.78.228.91`、已钉 ED25519 主机密钥只读连接 NAS。`syncbackup_serv.service` 实际指向 UGREEN 自带的 `/volume1/@appstore/com.ugreen.syncbackup/sbin/syncbackup_serv`，从 12 月 2 日 10:37 起长驻且 0 restart；过去 24h 该 unit 的 journal 条目为 0。只检查目录元数据与文件清单：`/volume1/backups/{fleet-state,models-archive,pve-vzdump}` 三个登记目录全为空，文件数均为 0。故该进程运行不能证明任何备份作业已完成，当前 NAS 没有上述三类数据的备份副本证据。

本轮未向 NAS 写入数据，也未创建作业或触发覆盖型同步。下一步需先从各来源系统明确源路径、数据所有者、排除项、频率、保留、加密和冲突/删除传播策略，再为每类挑小样本恢复验收；不得把整个未知源直接同步到空目标。

### 2026-12-06 04:36 CST B 网络中枢候选变更与实际用户路径复验

经 `unit-mac-03` ProxyJump 严格主机密钥进入 B，只读复核待执行脚本的两个源配置摘要仍与其精确基线一致：Corefile `0df5b459fa2439ef854c41e96fcabd21587d27aeed2bf8923e289d82c84240a2`、Nginx pilot `14012169421205171711f8d019573483726db1c61682a41ee19c944b9e567f5b`；两服务均 active，B 本机使用正确 SNI 的 HTTPS health 为 200。故候选 ACL 变更尚未落地。

从运维中枢 03 查询 A DNS 得到 NOERROR，但 `ops.remote.svc.unit.internal` 仍只指向 B `100.127.82.84`；B DNS 对 03 来源返回 REFUSED。03→A HTTPS health 为无连接（HTTP 000），03→B 为 403。当前仍是 DNS 单后端、业务 HTTPS 单后端且中枢来源未获 B 应用层许可；B 的本机 200 不代表中枢用户路径可用。脚本只针对 DNS source ACL 与只读 HTTPS hub allowlist，需 `ops` 在 B 交互 sudo 后执行；没有借用 A 的宽免密权限，也没有改配置。

### 2026-12-06 04:26 CST 单位 Mac 登录窗口和 04 watchdog 后状态复核

04 从 MBP 严格 SSH 成功，`/dev/console=root`（loginwindow），启动时间 2026-12-05 23:47:47 CST；系统 `com.tailscale.tailscaled` LaunchDaemon 与 `com.local.work-agent.studio-omlx-headless` 均为 running，oMLX `127.0.0.1:8000/health` 返回 200。Tailscale CLI 经 `/var/run/tailscale.brew.sock` 返回节点 `unit-mac-04`、地址 `100.106.3.109`。AC `autorestart=1`、`sleep=0`，FileVault Off。证明本次启动下不登录 GUI 仍有 SSH、Tailnet 与本机健康服务；不等于 WindowServer panic 已修复，也不等于自动物理链路切换。

本轮内存读数为 128 GiB、系统空闲约 95%、swap usage 0，oMLX server RSS 约 245 MiB；这只说明采样时内存不紧张，不能排除崩溃前的内存/压缩器压力。诊断目录有多份 2026-12-04 `WindowServer` crash/spin 报告，`.contents.panic` 索引最后修改于 2026-12-05 18:57 CST；本轮未能将该索引条目与用户粘贴的 panic 日志逐一对应，尚无可确证的单一根因。当前 oMLX 原生服务仍服务内部盘模型，`/Volumes/Model` 虽挂载但尚未接入该服务；Time Machine `tmutil destinationinfo` 仍返回 `No destinations configured`。

其中 2026-12-04 15:25:39 的一份 WindowServer watchdog stackshot 显示被监测的服务是 WindowServer，主线程 12/12 个样本都落在未符号化的 SkyLight 调用链，约 5.5 秒内 CPU 总计 0.148 秒，footprint 138.28 MiB。它说明该次响应停滞不呈现高 CPU/高进程 footprint 特征；无法据此确认显示驱动、外设、系统缺陷或与后续 panic 的因果关系。

从 MBP 严格 SSH 另复核 01–03：01 经 Thunderbolt 跳板可达、02/03 Tailnet SSH 可达；四台的 Tailscale 都由系统 LaunchDaemon 托管（01/03/04 label 为 `com.tailscale.tailscaled`，02 为 `sh.brew.tailscale`）。01–03 当前在 `xiamingxing` 用户会话，04 在 loginwindow。故系统 Tailscale 启动路径已覆盖四台，但只有 04 当前直接实证了无人 GUI 登录的服务状态；尚未逐台演练故障重启、冷启动及管理链路接管。本轮无生产配置或数据改动。

### 2026-12-06 04:24 CST 235H 运维账号权限现读

从 M4 经严格 SSH 分别只读核验两台 235H：`unit-net-01`、`unit-ops-01` 均有 UID/GID 1000 的 `ops`，均属于 `sudo` 组。B 的 `sudo -n -l -U ops` 明确需要交互认证；A 仍允许 `(ALL : ALL) ALL` 与 `(ALL) NOPASSWD: ALL`，即全 root 等价权限。与既有蓝图一致，尚无人员 roster 和 break-glass 复验，未更改账号、组或 sudoers。后续先登记服务所需 sudo 命令，再逐机用第二条管理会话验证收窄，不批量撤权。

### 2026-12-06 04:23 CST 单位 NAS 阵列与备份目标只读复核

经 M4 使用已登记、固定主机密钥的 `unit-nas-01` 路径只读查看：四盘 RAID5 `/proc/mdstat` 为 active、`[4/4] [UUUU]`；Btrfs `/volume1` 约 10.87 TiB，使用约 40.72 GiB，预计空闲约 10.83 TiB。USB ext4 盘 `/dev/sda` 挂载 `/mnt/@usb/sda`，总量约 13 TiB，已用约 2.1 MiB。NAS 的 SSH、SMB、同步备份与 Docker 服务均 active，当前所列系统定时器未出现 NAS 备份作业 timer；同步备份守护进程存在不等于任务成功、数据覆盖完整或恢复可用。现役维护检查仍将 NAS 回执标为 MISSING，备份/恢复尚无 PASS。没有读取私人文件内容、没有更改卷或启动备份/恢复。

### 2026-12-06 04:21 CST M4 调度域与 Model 外盘模型树接线复核

在 M4 (`unit-mac-03`) 只读查看现役 `com.fleetops.cycle`：它安装在 `~/Library/LaunchAgents`，属于 `gui/502`，`StartInterval=300`，当前 console 为 `xiamingxing`，最近周期执行退出码 0。该 job 是五分钟周期的用户域 LaunchAgent；当前成功不证明登出 GUI 后还能运行，也不应直接复制成 system LaunchDaemon，因为周期脚本依赖该用户的 HOME、SSH 身份、配置和凭据环境。M4 是运维中枢采集端，这条登录依赖必须纳入无人值守设计；先审查所依赖命令和 secret/keychain 访问，候选迁移仍须在 Fleet Ops owner 整合其落后远端且有并行未提交工作的 checkout 后实施。

在 04 只读盘点外置 `/Volumes/Model/omlx`：配置声明 23 个 MLX endpoint，运行状态均为 stopped；`models-active` 下发现 27 条 symlink，目标全部存在（0 条断链），卷当前使用约 915 GiB、可用约 993 GiB。原生 headless oMLX 的认证 `/v1/models` 则只列出两个内部盘模型 `MiniCPM5-1B-MLX` 与 `Qwen3-4B-Instruct-2507-MLX-4bit`。这提供了后续逐模型校验和选择的资产基线，但不证明外盘配置与当前 oMLX 版本/运行器兼容；未启动模型、未改权重或路由。

### 2026-12-06 04:17 CST M4 正式维护快照和待处理网络事务复核

从 M4 `unit-mac-03` 使用正式只读入口刷新 `maintenance_check.py`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory `OK`、snapshot `FRESH`，采样年龄约 75 秒。三个 285H、i9、A/B、NAS 与多台 bot 当前有 UP 样本；`bwg2`、`embp2014` 仍 DOWN，多个 bot 的管理访问仍 BLOCKED，NAS 回执缺失。不能把节点在线折成全面维护 PASS。

再次从 04 的实际服务环境看，A 能解析私有服务名至 B，而 B 仍对 04 的 DNS 查询无可用答案；两边 9443 对 04 均未建立 TCP。B 的最小修复脚本仍为远端 SHA `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`，配置未应用。本步骤等待操作者使用 ops 密码执行，不尝试绕开 sudo 或扩大 Tailnet 许可。

### 2026-12-06 04:16 CST 04 无头服务与外置 Model 实际接线复核

从 MBP 用严格 SSH 再次连接 `unit-mac-04`，`/dev/console=root`，说明仍停在登录窗口；主机在线。系统 Tailscale LaunchDaemon 和 `com.local.work-agent.studio-omlx-headless` 均 running，后者以 `xiamingxing` 身份运行，`RunAtLoad=true`、失败后 KeepAlive，`127.0.0.1:8000/health` 返回 200。Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前挂载，现有卷守护 LaunchDaemon 最近退出码 0；Time Machine 仍 `No destinations configured`。

再次只读读取原生 oMLX 配置白名单字段：服务仍只 bind `127.0.0.1:8000`、认证开启，模型目录是内部盘 `/Users/xiamingxing/.local/share/work-agent/models`，不是 `/Volumes/Model`。其模型 API key 只确认存在，不读取或输出内容。外接 Model 盘另有一套 `/Volumes/Model/omlx/conf/models.json`，记录 23 个自定义 MLX endpoint，均尚未启动；这套旧运行树及原生 LMStudio/模型目录不是现役 headless 服务自动可用的目录。故物理盘迁移和挂载已有证据，但实际模型迁移/推理接入仍未完成；不改模型根、不复制/移动权重、不启动 23 路负载。

从 04 复测私有服务 DNS：A `100.111.221.105` 仍返回服务地址 B `100.127.82.84`，B `100.127.82.84` 仍没有给 04 一个可用答案；两台的 9443 均无法建立 TCP。A DNS 解析结果不等于服务双点健康。B 的 hash-guarded 单次脚本仍在 `/tmp/work-agent-b-hub-access.py`，远端 SHA-256 与本地候选一致（`9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`，权限 `0600 ops:ops`）；需要 B 的 ops 交互 sudo 才能应用 CoreDNS 与只读 HTTPS 来源白名单修正。账号/权限分组、广义 ACL、Model 运行时切换与 Time Machine 均未改动。

### 2026-12-06 03:58 CST 04 Tailnet 审批状态和跨站入口复核

从当前执行端通过现存只读 Tailscale OAuth 接口刷新快照，9 个 GET 面均 HTTP 200。官方设备记录中 `unit-mac-04` 为 `authorized=true`、`connectedToControl=true`；严格 SSH 仍成功，登录窗口下系统 Tailscale daemon 为 `Running/Online=true`，Model 卷仍挂载，oMLX `/health` 返回 200。04→`ops.remote.svc.unit.internal:9443` 的 HTTPS 探测超时（HTTP 结果 `000`），业务入口仍不可用。当前 Tailnet 策略汇总 `groups=0`、`grants=25`、`tagOwners=10`、`devices=28`、`vipServices=0`；成员组尚未建立，不能在没有成员 roster 和写权限时猜测映射或改 ACL。当前执行端对 `unit-node-02`、`infra-ops-01`、`unit-net-01` 的 SSH 失败，对 unit-mac-01/02/03/04 成功；这是本次执行端的路径读数，不等于这些单位中枢离线。本轮没有写入 Tailnet 策略或主机配置。

### 2026-12-06 04:42 CST 04 登录窗口在线与 Model 盘接入状态复核

用户报告 04 已开机。从 MBP 使用既有严格 SSH 主机身份成功连接：`hostname=unit-mac-04`，`/dev/console=root`（仍停在 loginwindow），系统 Tailscale LaunchDaemon `com.tailscale.tailscaled` 为 running，指定 `/var/run/tailscale.brew.sock` 的 CLI 返回 `BackendState=Running`、`Online=true`、IPv4 `100.106.3.109` 与 IPv6 地址。系统级 `com.local.work-agent.studio-omlx-headless` LaunchDaemon 正在运行，`127.0.0.1:8000/health` 返回 200；确认此刻无需 GUI 用户登录即可有 SSH、Tailnet 与健康端点。

2 TB Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载在 `/Volumes/Model`，占用约 915 GiB/1.9 TiB。oMLX 版本 0.8.4 的现役 `~/.omlx/settings.json` 仍将 `model.model_dir` 指向内置盘 `/Users/xiamingxing/.local/share/work-agent/models`；运行时只监听 `127.0.0.1:8000`，健康 200，`:4000` 无响应。外置盘有 `omlx/models-active`、`weights-local` 目录及 27 条目标存在的模型链接，但这不等于原生 oMLX 已加载或推理这些权重。本轮未改模型路径、TCC、账号、服务或磁盘内容，也未触发推理。下一步先确认外盘目录与 0.8.4 原生格式的对应关系、权限和恢复副本，再选一个模型做隔离加载及真实推理验收；若后台访问被 macOS 可移动卷授权拦截，需要在 04 本机桌面授权后复验，不绕过 TCC。

这次在线复验不是 WindowServer watchdog 的根因修复，也不是拔网/断电/重启演练。01–04 的系统级 Tailscale 路径已有配置，但 04 目前只重复证明登录窗口下仍可管理；链路自动切换与 panic 后免现场恢复仍待各自独立验收。

### 2026-12-06 04:55 CST 四台单位 Mac 与 235H 中枢的接口兜底矩阵

从 MBP 经固定 SSH 主机密钥只读读取 01–04 的 `ifconfig` 与默认路由，并把有非主地址的接口分别绑定到 `https://controlplane.tailscale.com/` 做 TLS 请求（仅回读 HTTP 状态/远端地址，不输出响应正文）：

- `unit-mac-01`：`en0=192.168.77.202`（2.5GbE active，默认路由）；`en1=192.168.177.102` 可单独 HTTPS 到控制面并获 302；Thunderbolt `bridge0=10.251.247.1/28`。备用路径出网成立，系统未切默认路由，也未验证 Tailscale 自动接管。
- `unit-mac-02`：`en0=192.168.77.200`（2.5GbE active，默认路由）；另一活动接口 `en5` 只有 `169.254.94.157` 链路本地地址，无 DHCP 路由；`bridge0=10.251.247.2/28`。目前没有已验证的第二条互联网出口。
- `unit-mac-03`：`en0=192.168.77.203`（1GbE active，默认路由）；`en1=192.168.1.145` 可单独 HTTPS 到控制面并获 302；`bridge0=10.251.247.3/28`。备用接口可以出网，但仍未验证自动改路由或 Tailnet 接管。
- `unit-mac-04`：`en0=192.168.77.204`（2.5GbE active，默认路由）；`en1=192.168.1.75` 可单独 HTTPS 到控制面并获 302；`bridge0=10.251.247.4/28`。除本轮源地址绑定测试外，04 此前已做过禁用主 Ethernet 的真实切换，Wi-Fi 默认路由和 Tailnet SSH 保持可用，恢复 Ethernet 后回切通过。

源地址绑定成功证明接口具备到 Tailnet 控制面的 TLS 出口，不证明链路故障时系统路由、Tailscale、SSH 业务会自动迁移，也不证明 01/03/04 的备用上游独立于同一台路由器/ISP。当前 01–04 默认路由均为 `en0`。正式策略应维持有线优先，备用接口仅用于管理接管；每台在现场维护窗单独切换、测 SSH/Tailnet/服务并记录恢复时延。

同时经 `unit-mac-03` 以已固定主机密钥只读查看 235H：`unit-ops-01`（A）和 `unit-net-01`（B）都只有 `enp171s0` 当前 UP 并有 `192.168.77.x/24`；第二有线口 `enp170s0` 与 Wi-Fi `wlo1` 均 DOWN。A 为静态默认路由 `192.168.77.1`，B 为 DHCP 默认路由 `192.168.77.1`。因此两个中枢均缺少已运行的主机侧物理备用上联；软件配置不能替代布线/关联上游。下一步先接通已计划的第二有线口或在现场关联独立 Wi-Fi 上游，再逐台做出网和故障切换演练，避免同时改变 A/B。

同轮从 M4 原生入口刷新 Fleet Ops `maintenance_check.py`：`inventory=OK`、`snapshot=FRESH`、汇总 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。状态是维护回执覆盖，不等同于 14 台当前断网；其中多个节点现场样本为 UP，但管理访问/其余验收尚未 PASS。

### 2026-12-06 10:28 CST 网络探针判定语义与中枢复验

从运维中枢 `unit-mac-03` 通过现有严格 SSH 主机别名读取权威 Fleet Ops 结果。维护账 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory/snapshot 为 OK/FRESH。官方 `service_health.py` 输出 A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 三个端点均 PASS；此为当前中枢服务健康，未做任何断电、拔链或 DNS 回切演练。

重新执行 `verify_25g_cutover.py --json`：A/B 与 285h-01/03 当前 1GbE，285h-02 为 100MbE，UM870/i9 为 1GbE；两台 Studio 与 NAS 为 2.5GbE，M4 为 1GbE 且符合其登记目标。第二物理口/无线仍未形成运行备用。检查远端源码确认 JSON 的 `ok` 表示 SSH 采集成功，不表示 `max_speed >= expect`；达标计算仅存在于文本输出分支。i9 因该脚本硬编码 `root@192.168.77.215` 且未显式固定严格 HostKey 选项而失败，canonical alias `compute-i9` 在此前只读复验可通。该探针存在假绿消费风险，待 Fleet Ops owner 在已整合权威工作树中修复；当前工作树落后且有并行改动，不在其上写改动。本轮只追加本仓证据，没有变更生产网络、ACL、路由、无线、Tailnet 或 Fleet Ops。

## 现场故障快速处置

故障发生时使用[《Fleet 网络与服务故障快速处置卡》](FLEET-INCIDENT-QUICK-RUNBOOK.md)：按“保留恢复会话 → 双观察点分层判别 → 最小恢复 → 新连接及业务验证”执行。它当前明确标为人工处置的 DNS/HTTPS 单后端故障、同站点上游故障、NAS 备份和 Mac GUI 登录故障，不可因进程在线或 Tailnet ping 成功自动切换配置。所有需用户/现场操作的长期事项仍集中登记在 [`tasks/USER-ACTIONS.md`](../tasks/USER-ACTIONS.md)。

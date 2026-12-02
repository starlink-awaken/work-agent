# 285h-01首台装机、初始化与重启收口

**11月25日接续更新**：首台管理准入保持；后续路由DNS调整、Mac客户端更新、Studio旧同步任务及第二台安装故障的新证据，统一取[11月25日配置交接](2026-11-25-router-and-fleet-tuning-handoff.md)。下面v5是11月24日阶段记录，其中“第二台待错误原文”已被新证据取代。

日期：2026-11-24｜文档v5：首台准入、中枢原生链与第二台失败诊断｜最新已核重启：`21:13:46`｜状态：`FIRST_PVE_ADMITTED_NATIVE_CHAIN_VERIFIED_SECOND_INSTALL_FAILED`

**当前：首台unit-hv-01已完成受信公钥SSH、真实重启、SSH仅公钥认证及正式管理入口准入。** OS仍`285h-01`，LAN`192.168.77.33`、TS`100.101.117.120`保持；`status=active/reach=tailnet`，root/key入口已生成，但`role_deployed=false`，无生产负载。hub原生300秒采集、MBP自动同步与HawkUI已收到同一30记录批次；只确认首台up，不代表全部主机健康。

第二台`unit-hv-03`已获本台核定NVMe安装许可，用户随后报告`Installation failed`；使用此前校验通过的32GB PVE盘，确切最后报错待取，`.77.35`尚未在线、MAC未读回、仍proposed。按[第二台诊断交接](2026-11-24-second-285h-install-live-handoff.md)保留失败现场，先取错误原文。

背景见[77切换历史](2026-11-24-unit-lan77-cutover.md)、[四WAN设计](../specs/2026-11-24-volans-four-wan-fleet-design.md)、[路由当前接线](2026-11-24-volans-router-configuration-handoff.md)和[命名方案](2026-11-24-fleet-naming-and-access-plan.md)。16时安装、20时命名及NeedsLogin/PARTIAL原始报告保留为带时历史；本页不另建资产事实源。

## 1. 已验证的主机基线

| 项目 | 实际结果与边界 |
|---|---|
| 主机与管理口 | `285h-01.unit.internal`，管理口`nic1`，本轮已核MAC`c8:ff:bf:0d:3a:9b` |
| 持久网络 | `192.168.77.33/24`，网关/持久DNS目标`192.168.77.1`，搜索域`unit.internal`；interfaces/hosts已迁77，旧`.0.33`移除 |
| 显示启动参数 | 独立备份后准确将`quiet`改为`quiet nomodeset`，update-grub成功并核Linux启动条目；实际重启cmdline含`nomodeset` |
| 第一次真实重启 | `16:12:32`，用户确认无需编辑菜单即自动到登录界面；77网络、FQDN、服务与管理端口读回通过 |
| 第二次真实重启 | 基础初始化后`16:43:09`；Web Shell再次读回nomodeset、77地址/默认路由/解析器持久；`Asia/Shanghai` |
| 系统服务 | 第二次重启后`pveproxy`、`pvedaemon`、`ssh`、`tailscaled`均active；管理入口可用 |
| 包一致性 | `dpkg --audit`为空，受审手工批次的精确版本复核通过 |
| 向导检查 | `BASELINE --check PASS`，**只覆盖SSH/软件包判据**，不代表Tailnet已接入或完整业务验收 |
| R3 apply原始报告 | 当时基线、时区、Tailscale安装已执行；报告`PARTIAL`仅因当时尚未登录。后续授权成功不覆写原报告或伪造重跑PASS |
| Tailscale20时阶段 | `1.104.7`已装、daemon自启；后续本人授权成功、Running。首台TS更名为`unit-hv-01`后MBP实测新FQDN、同一IP`100.101.117.120`与online=true；OS仍`285h-01` |
| 未部署负载 | 只见`dir/local`与`lvmthin/local-lvm`；无VM/CT/cluster/Ceph。本批重启为空载，不等同VM/业务恢复验证 |

持久配置与第二次重启DNS为`.77.1`；之后认证窗口临时使用上游`.1.1`。窗口现已结束，helper另外实测确认恢复`.77.1`，并非只相信trap。当时选择性prefs读回为CorpDNS=false、RouteAll=false、RunSSH=false、AdvertiseRoutes=null、ExitNodeID空；入Tailnet另由后续本人授权与Running/peer事实证明。`2026-11-24T20:16:01+08`更名后再次读回：`unit-hv-01.tail0483a1.ts.net`及`100.101.117.120`的22/8006各TCP OPEN，新短名三次经`192.168.77.33:41641`均1ms直连；ED25519指纹仍`SHA256:x/KtkSZUS17ecxJUzdQGg8M37SDURpxFCAkdsEyf1/c`。CorpDNS/RouteAll/RunSSH仍false、resolver`.77.1`、四服务active。20:16时尚无SSH免密认证证据；较晚严格认证与重启结果见§1.1，旧TCP读数不替代认证。

### 1.1 21时后续：正式准入与原生观测链

| 项目 | 已核结果与边界 |
|---|---|
| 受信身份与SSH | MBP经LAN/TS、中枢经TS均严格校验已知服务端指纹并fresh公钥登录，控制台与SSH的身份摘要/MAC一致；只加入两把现有管理员公钥，无私钥复制 |
| PVE密钥保存 | `/root/.ssh/authorized_keys → /etc/pve/priv/authorized_keys`符号链接、原条目及权限保持，原文件已备份；`21:13:46`真实重启后再次核对身份、77网络、nomodeset和authorized_keys保持 |
| SSH仅公钥 | `21:38`仅新增`/etc/ssh/sshd_config.d/00-work-agent-keyonly.conf`；PasswordAuthentication/KbdInteractiveAuthentication均no，主配置未改。sshd-t、两地fresh SSH、四服务及HTTPS复验通过；平台PAM密码未改 |
| 管理准入 | 正式清单为active/tailnet/root/key入口；role_deployed=false，无VM/CT/集群及生产负载。MBP iTerm由29到30 profiles，仅新增首台、原GUID保留；GUI重载未直接观察 |
| hub发布与兼容 | hub原main guarded发布22文件，MBP合入12兼容文件；34稳定ID、43端点、6卷及家庭mini实际LAN`.31.184`保持。库存SHA`5cce6806024f8e7a58564b72aabb69c78266d5619ba1039f6517ab9bc2048737`，hub gencheck/166项fleet测试及两个新旧别名真实SSH通过；未commit/push |
| 原生采集→同步→面板 | hub既有300秒周期实际落盘30条host，`ts=1795528279.491282`（`21:51:19.491282+08`）、collector control-01；MBP既有同步及HawkUI收到同批，stale=false。首台up/pwauth0/fails0、breaches全null；temp/互联网null未验，exec_enabled=false；不是全30台健康验收 |
| 过时告警 | 新实测MagicDNS MATCH且旧finding消失后，只本地resolve过时“unit-hv-01未登记”项；原生同步后旧行消失，其他告警不变，无外发或silence |

本节证据集中于MBP私有`~/.local/state/work-agent/closeouts/20261124-pve-ssh-admission/`，代表本次真实管理与观测链；生产任务、备份恢复、温度/互联网及告警发送另验。

## 2. 初始化障碍与实际处理

### 2.1 FAT目录AppleDouble误拒

资料盘v2存在目录伴随项`._legacy-v1`，入口与Python核心两层都用`buddy.is_file()`，误拒有真实目录伙伴的合法AppleDouble；不是45个清单成员被篡改。

- 先冻结并核v2清单SHA`e1ad977518f9f494d11bc3b9f47cb0daca5af0fad2e263dd8848501d61921c26`，45项/390,083字节全hash正确。
- 在新的root私有0700目录只复制清单成员，再运行plan；原v2文件与完整性规则没有为过关而修改。
- 两处源码已精确修成“伙伴为文件或目录且不是symlink”，不是忽略所有`._`文件。7项回归、74项定向测试、独立16项及额外异常case复核为CLEAR；不据此声称全仓测试全绿。

### 2.2 路由公网DNS间歇故障

切77后公网查询曾成功，但16:14仍复现UDP/TCP间歇超时，本地两条记录稳定，不能说路由DNS已全部修好。后台登录过期，需要用户重新登录后继续定位；不擅改WAN、防火墙或清空全套DNS配置。

PVE安装批次临时使用实际WAN1上游DNS`192.168.1.1`成功，各批结束后均实读恢复`.77.1`；本次Tailscale认证窗口也已结束并再次实际确认恢复，不能复制临时DNS作为整个舰队永久模板。

### 2.3 PVE无订阅软件源

主机订阅状态为`notfound`，无VM/CT/集群/Ceph。已先备份两个enterprise `.sources`，保留原文件并设置`Enabled: no`，新增`work-agent-pve-no-subscription.sources`，使用官方trixie源及原Signed-By keyring；Debian基础/安全源未改。未关闭签名校验，没有删除企业源或关闭订阅提示来掩盖状态。

### 2.4 nvme-cli触发已有包更新

首次向导因`nvme-cli`依赖需要更新已有util-linux家族包而正确返回`PARTIAL`，保护没有被放宽。在既有初始化授权内，经独立复核执行单台精确版本维护批次：

1. 固定**14个已有包更新＋7个新增**的21包精确集合和版本。
2. 版本固定后模拟、下载、再次模拟一致，`Remv=0`，再执行受审手工安装。
3. 实际包版本精确匹配，`dpkg --audit`空、相关服务active；其余211包未升级，无full-upgrade。
4. 随后回到原向导继续R3 apply，基线/时区/Tailscale安装完成；当时最终PARTIAL原因只有未登录；后续本人授权已成功，原报告保持历史。

该21包版本集合只适用于本台当时依赖图，不给下一台复制执行。后续主机出现APT升级需求仍应保留向导阻断、重新形成受审维护批次，不自动修锁或放宽guard。

## 3. 资料USB的R3交付与正确入口

| 对象 | 实际交付 |
|---|---|
| 新目录 | `FLEET-SETUP-20261124-R3`，45个清单成员/390,123字节 |
| R3清单SHA-256 | `ad925d1a1e64aa2086b06e7f3d33415f08eef88b5f11c6c634658918808d3f96` |
| USB根新增入口 | `START-FLEET-SETUP.sh`、`FLEET-SETUP-README-R3.txt` |
| 保留结果 | 只新增上述3个根名字；旧v1的33项和v2的45项前后hash已核，原根名字保留；无格式化、raw write或删除旧文件 |
| 实机验证 | 真实PVE使用R3，带真实USB目录`._`伴随项的plan为READY/VERIFIED；USB根launcher实际`--help`及`--check`为PASS |
| 介质状态 | 已sync并正常umount，可拔；仍是**安装后资料盘，不是boot盘** |

正常入口在PVE root终端运行：

```sh
bash /mnt/fleet-setup/START-FLEET-SETUP.sh
```

Ubuntu使用者在相同命令前加`sudo`。挂载点不同则先按卷标确认实际路径，不能直接复制设备号；当前已正常卸载的盘如要再次运行，先重新插入并按现场状态挂载。USB根新README/launcher为当前入口，旧包说明保留为历史快照，不继续照旧说明手动拼模块。

## 4. 20时本机命名历史与当前接续

以下首段是20时v4快照，其当时的PVE未准入及远端未发布状态已由§1.1取代；原检查分母与回执保留。

**较晚本机实际部署已完成。** 20份fleet＋5份dotfiles guarded copy到原main，逐文件review SHA一致；SSH追加10条Host行原子部署，69旧alias全字段不变、28/28唯一eligible新名等价（含两VM/Key顺序/defaults）。home-mac-01、unit-mac-01、mobile-mac-01以strict host key＋BatchMode真实hostname成功，OS分别mini-home-01/studio-01/mbp。iTerm实际28→29 profiles，原27节点＋Base GUID保留，生成/check/实际摘要一致；HawkUI初次等待超时后恢复HTTP200、实际/api/overview 29/29旧state节点显示新名，exec.enabled仍false；SwiftBar符号链指main、实际stdout29名称齐、原state不改。iTerm/SwiftBar App GUI重载未直观观察。150Python＋30Bun＋3Python消费者＋1Node行为及gencheck PASS；main DIRTY、逐文件SHA/回退备份齐、未commit/push。其他Mac/远端未发布，不写全队完成。

1. **第二台先诊断安装失败。** 保留最后报错/日志，核实际目标盘、失败阶段及本次介质读数；用户确认使用此前已校验的32GB PVE盘不等于本次无故障，也不支持直接归因为USB坏。未获得确切错误前不盲重装或扩大擦盘。
2. **原生链已实证，按新证据续接。** 首台active、hub300秒原生采集、MBP自动同步和面板同批30记录已核，取§1.1。无需为让名字出现重复准入；role_deployed=false继续保留。
3. **导出路由新配置并修DNS。** WAN2已转LAN4/WAN2供第二台，WAN4为LAN2供首台，MBP保持LAN1；WAN1/3未改。登录恢复后导出含新增端口变更的完整备份，另按UDP/TCP/冷查询定位公网DNS间歇问题。
4. **逐台推进其他设备与客户端。** 02保留盘点、UM870保护既有PVE/VM/盘，235H先核旧NAT/guard。hub已发布，其他Mac客户端仍按各自旧配置/GUID分批验收；Windows认证过期、muse待核及GUI重载单列。

## 5. 给下一agent的复制指令

```text
在 /Users/xiamingxing/Project/work-agent 接续。先读AGENTS.md、本页、第二台诊断交接及路由现场交接，核宿主/分支/脏树，保留他人改动。
首台unit-hv-01已MBP LAN/TS及hub严格公钥SSH验收，OS仍285h-01，77.33/TS100.101.117.120保持。
21:13:46真实重启后身份/网络/nomodeset/authorized_keys保持；PVE authorized_keys符号链接保留，无私钥复制。
21:38仅新增keyonly drop-in，SSH密码与键盘交互认证no，sshd-t/两地fresh SSH/四服务/HTTPS复验通过，平台PAM密码未改。
首台active/tailnet/root/key入口已生成，role_deployed=false、无生产负载；iTerm30 profiles保留旧GUID。
hub原main22文件已guarded发布，MBP合入12兼容文件；34ID/43endpoint/6volume/家庭mini真实LAN31.184保留，无commit/push。
hub既有300秒周期→MBP自动同步→HawkUI已见同批ts1795528279.491282、collectorcontrol-01、30hosts、stalefalse，首台up/pwauth0/fails0。
温度/互联网null未验，不称30台全健康；exec_enabled=false。过时未登记告警按新实测仅本地resolve，无外发/silence，其他告警不变。
第二台unit-hv-03用户报告Installation failed，使用此前通过的32GB PVE盘，先取最后错误原文；77.35未在线/无MAC，仍proposed，勿猜USB坏或盲重装。
用户擦盘许可只覆盖这台核定NVMe；02/UM870/235H保护范围保持。安装成功后才按R3根入口、旧role285h-03独立初始化/认证/重启验收。
WAN2不使用→LAN4/WAN2供第二台、WAN4不使用→LAN2供首台、MBP LAN1、WAN1/3不变；路由登录恢复后补完整新备份和DNS排错。
其余客户端、其他设备、GUI重载、生产负载、完整DNS/四WAN/恢复及告警发送仍另验。
```

## 6. 可复核证据位置

证据留在实际执行机器，路径本身不代表另一宿主也存在；不包含口令、认证链接或二维码内容。

| 主机 | 证据 |
|---|---|
| MBP | `/tmp/pve77-final-initialized-reboot-result.png`，第二次重启后真实读回 |
| MBP | `/tmp/pve77-final-baseline-check.png`，有限范围baseline检查 |
| MBP | `/tmp/pve77-usb-r3-publish-result.png`，R3发布/回读/卸载 |
| MBP | `/tmp/pve77-manual-tools-result.png`，独立21包维护结果 |
| MBP | `/tmp/pve77-tailscale-install-progress.png`，安装阶段，不作登录成功证据 |
| PVE | `/root/fleet-final-baseline-result.json`、`/root/fleet-usb-r3-publish-result.json`、`/root/fleet-manual-tools-result.json`、`/root/fleet-r3-usb-check.json`（真实check产物） |
| PVE | `/var/lib/work-agent/fleet-setup/run-*/report.json`为实际apply批次报告；plan/check不自动生成run报告，可按调用另存指定输出文件 |
| MBP私有回执 | `~/.local/state/work-agent/closeouts/20261124-volans-four-wan/pve77-persistence-and-reboot-result.json`，前一次持久化/重启证据，不冒充第二次初始化结果 |
| 独立复核回执 | 私有`independent-pve77-initialized-final-verification-20261124T164638.json`，SHA-256`c559f54faa8d3ced9a650233fcb922c31f5b764c5c303aac3d07e59f986e4218`；独立verifier实际查看5张截图及CLI并CLEAR，不覆盖未完成的TS认证，后续DNS恢复以另行实读为证 |
| MBP本机部署回执 | `~/.local/state/work-agent/closeouts/20261124-fleet-naming/`内`local-source-and-ssh-deployment.json`、`local-ssh-installed-acceptance.json`、`iterm-profile-local-deployment.json`、`local-hawkui-swiftbar-acceptance.json`、`online-new-alias-ssh-acceptance.json`；分开记录源码/SSH参数、实际iTerm文件、HTTP/插件输出及3台Mac真实SSH，不冒充PVE认证或App GUI重载 |
| MBP后台最终读回 | `~/.local/state/work-agent/closeouts/20261124-fleet-naming/tailscale-admin-final-readback.json`；20:32:37+08，后台10台新名/IP集合不变，在线新FQDN端口及离线/过期边界 |
| MBP更名后试点回执 | `~/.local/state/work-agent/closeouts/20261124-volans-four-wan/tailscale-unit-hv-01-naming-pilot.json`；20:16:01+08新名/同IP/22与8006/直连/指纹及偏好实测，不含认证URL |
| PVE与MBP认证窗口历史状态 | PVE`/root/fleet-tailscale-auth-status.json`及MBP`/tmp/pve77-final-auth-state-only.png`：不含认证URL，记录当时NeedsLogin/无TailnetIP、选择性prefs和实际DNS恢复；不充当较晚授权/更名结果 |
| MBP首台21时证据 | `~/.local/state/work-agent/closeouts/20261124-pve-ssh-admission/`：`mbp-strict-ssh-admission.json`、`hub-strict-ssh-admission.json`、`post-reboot-platform-baseline.json`、`post-reboot-mbp-strict-ssh-v2.json`及`post-reboot-hub-default-knownhosts-ssh.json`，记录身份、两地严格认证和重启后结果 |
| MBP SSH仅公钥 | 同目录`ssh-keyonly-apply-result.json`、`hub-after-keyonly-fresh-ssh.json`、`ssh-keyonly-private-collector-verification.json`；apply中pending为当时阶段，后续fresh SSH已验 |
| hub发布与兼容 | 同目录`hub-source-deployment-result.json`、`hub-after-publish-verification.json`、`mbp-hub-compat-deployment.json`及逐文件release manifest；原生采集/同步读数与发布前旧state分开保存 |
| 原生采集与同步最终复核 | 同目录`mbp-native-sync-and-overview.json`及`independent-final-runtime-verification.json`，直接核对新30条批次、hub/MBP同SHA与epoch、PVE在线、HawkUI与SwiftBar；`hub-after-publish-verification.json`中的29条旧state不作最终运行验收 |
| 过时告警本地销账 | 同目录`stale-pve-drift-alert-resolution.json`；按新实测resolve单项、其他告警保持，不代表发送测试 |

截至本次21时更新，首台SSH、重启、仅公钥认证、正式管理入口和中枢原生观测链已实证。当前优先取得第二台失败原文，接续路由新备份/DNS与其余设备；业务任务、恢复、四WAN及告警发送仍由各原责任面分别验收。

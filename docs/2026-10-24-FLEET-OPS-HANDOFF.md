---
type: handoff
owner: work-agent
status: proposed
last-reviewed: 2026-10-24
---

# 舰队治理(fleet-ops)交接:已做什么、查到什么、下一步给谁

**日期:** 2026-10-24 ｜ **交出方:** Studio 上的 Claude Code 会话(受用户整体委托治理全部机器) ｜ **接收方:** MBP 上 work-agent 的 agent
**一句话:** 一套"单一清单 + 心跳 + 分级告警 + SwiftBar 抓手"的治理骨架已上线(独立私有仓库 `fleet-ops`,不替代本仓);实验网外网仍是断的,**当前的直接原因是 192.168.77.1 的随身 WiFi(CPE-S01)在二层不应答**,需要用户到现场处理。

> 凭据:本文**不含任何密钥/口令**。随身 WiFi 与交换机的登录信息由用户当面提供,未落盘;网关密钥已迁入 Studio 钥匙串(见 §6)。

---

## 0. 先读这几条(避免踩雷)

1. **不要执行"恢复 MBP 临时 NAT"。** 我在会话里曾向用户提议"在 MBP 上手工恢复 NAT 救急(路径 A)"——这与本仓 `docs/MBP-NAT-ANCHOR.md` §2 的红线结论冲突(恢复它等于重开实验网→单位办公网的跨域通路)。**请以 MBP-NAT-ANCHOR.md 为准,忽略我的那条建议**;用户尚未对此作出授权。
2. **我早先的断网归因有误,已更正。** 我曾归因于"MBP 10-23 10:49 重启 + 转发回 0 + 规则丢失";本仓记录的 `en10` 消失(10-22 15:21)才是 NAT 失效的更早、有证据的原因。两者并不矛盾(NAT 本就已死),但**以本仓的时间线为准**。
3. **WISP 切换(10-23 17:0x)只改了 PVE 宿主和两台 VM 的网关到 .1,5 台 bot 仍指向 192.168.77.2(MBP,NAT 已死)。** 见 §3。
4. magpie 域、密钥、SSH 私钥、macOS defaults 一律零接触;不向企业微信群发测试消息。

---

## 1. 交付物总览

### 1.1 `fleet-ops` 仓库(私有)
- 地址: `https://github.com/starlink-awaken/fleet-ops`,CI 绿,58 个测试。三份克隆:Studio、mini、MBP 的 `~/Project/fleet-ops`(MBP 的 `core.fileMode=false`)。
- **与本仓的分工:** 本仓管"实验网施工/OMO/资料";`fleet-ops` 管"全舰队机器清单、监控、告警、日志、SwiftBar 抓手、Linux 基线"。两边不互相写对方的文件。
- 关键目录:
  - `inventory/hosts.toml` — **机器清单唯一事实源**(22 台)。改机器先改它再 `make gen`,生成 `generated/{ssh_config.fleet,nodes.json,ansible_inventory.ini}`。
  - `tools/` — `notify.py`(路由/冷却/降级/静音/恢复)、`heartbeat.py`(含"从未出现也算失败")、`collect.py`(统一探针,含 `egress`)、`v6_exposure.py`、`watchdog.sh`(外部看门狗)、`cycle.sh`、`rotate_logs.py`。
  - `config/` — `routes.toml`、`thresholds.toml`、`heartbeats.toml`、`exposure.toml`、`logs.toml`。
  - `swiftbar/fleet.1m.py` — SwiftBar 抓手(只读为主;非 hub 机器的"静音/恢复/立即采集"会转到 hub 执行)。
  - `ansible/` — `base` role(Linux 基线);`ansible/playbooks/group_vars/role_{hypervisor,backup}.yml` 为 T0 关键设备的最小集合。
  - `docs/` — `ARCHITECTURE / NETWORK / IPV6 / ROADMAP / SECURITY / RUNBOOK-linux-baseline`、`decisions/0001–0005`、`runbooks/rb-001~003`。**路线图状态以 `docs/ROADMAP.md` 为准。**

### 1.2 已部署
| 机器 | 清单 id | 运行内容 |
|---|---|---|
| mini(hub) | control-01 | `com.fleetops.cycle`(5 分钟:采集→告警→心跳核对;每小时 IPv6 暴露检查)。推送通道指向既有 `clash-notify.sh`(企业微信),`ok_match="✅"`。 |
| Studio | studio-01 | cycle(轻量心跳经 hub 告警)、sync、logrotate;SwiftBar 插件已软链,**SwiftBar 应用未启动**。 |
| **MBP(本机)** | infer-01 | `com.fleetops.sync`(读 hub 状态);SwiftBar 插件软链;`~/.config/fleet-ops/{host=infer-01,hub=mini}`;**crontab 增加 `test-all`(07:23,备份在 `~/Backups`)**。 |

### 1.3 Studio 个人配置(与本仓无关,仅供知悉)
shell 个人层、git 配置、Claude Code `settings.json`(中文、attribution 为空、只读白名单、4 条 deny)、Brew 工具链;`studio-health` LaunchAgent 修复(去掉 `LimitLoadToSessionType=Background`);网关密钥迁入钥匙串。

### 1.4 本轮在 MBP 上做过的所有改动(请核对没有残留)
- 新增:`~/Project/fleet-ops`、`~/.config/fleet-ops/`、SwiftBar 插件软链、`com.fleetops.sync` LaunchAgent、crontab 一行。
- **临时动作且已还原:** 为探测随身 WiFi,开过 MBP 的 Wi-Fi(en0)三次并尝试加入 `WIFI6-5C1C`(均"找不到网络"),**已关回关闭**;默认路由全程是 en11。在 bot-02 上临时加过 `192.168.100.50/24` 别名并已删除(`ip -4 addr` 仅剩 192.168.77.22)。`/tmp/tenda*` 临时文件已删。
- **没有**修改 pf、转发、`/etc/pf.anchors/mbp-nat`、任何 LaunchDaemon;没有 sudo。

---

## 2. 决策记录(用户 2026-10-24 的明确选择)

| 议题 | 决定 |
|---|---|
| lab-gw | **不放在 bot 上**(bot 专心干活)。改为 um870 上专用 LXC `lab-gw-01`,清单里 `status="proposed"`(不进 ssh/ansible/采集)。见 `fleet-ops/docs/decisions/0005-lab-gw-not-on-bot.md`。上线需:实验网有外网 + 用户同意在 PVE 建 LXC + 用户在 Tailscale 管理台建 ACL/auth key(密钥不给 agent)。 |
| bot-05(PBS)/ um870(PVE)是否应用基线 | **同意**,但已按 T0 最小集合准备(不装 unattended-upgrades;PVE 不 `update_cache`,因 enterprise 源无订阅 401;只补 node_exporter 仅 127.0.0.1)。时区两台本就是 Asia/Shanghai,不会移动备份/定时任务。**仍需外网;先 `--check --diff` 给用户看再正式应用。** |
| mini 磁盘清理 | 已做(models-staging 6.9G + bun cache + npm cache,可用 57G→68G)。`~/.cache/uv` 14G 核对后几乎都被运行中的 serena/agora/kos 引用,**未动**。MBP 磁盘 84% **还没清**。 |
| magpie 绑定 | 用户授权,已把 `com.yetone.magpie.serve.plist` 的 `--web=0.0.0.0:3430` 改为 `127.0.0.1:3430`(备份在 Studio `~/.config/studio-setup-backup-20261023/`)。**3425 网关保持对 tailnet 开放**(mini、MBP 都用 `http://100.74.244.58:3425`;magpie 无网关绑定参数)。过程中服务因 `bootstrap` 首次 I/O 错误掉线数分钟后重载恢复;mini→Studio 3425 返回 401(在线)、3430 不通(符合预期)。 |
| 看门狗 VPS | 建议 **tencent-sv**(Rocky 9.4,30 天未重启,4GB/52GB 空闲,负载≈0,能访问企业微信/Telegram/Bark/钉钉;仅跑 xray)。**待用户确认,并提供专用推送地址**(不得复用 mini 的 webhook)。注意其无主机防火墙、SSH 允许密码登录、无 fail2ban,加固未动(同机跑用户的 xray)。 |
| muse | 用户说明:"meta 的一个 bot 机器,没用过"。已在清单登记为 `bot / optional`。实测 2026-09-28 入 tailnet、从未握手,`tailscale ping` 超时,22/5900/3389/8080 不通,**当前无法纳管**。 |
| gh | Studio 已 `gh auth login` + `gh auth setup-git`,可直接 push。 |

**用户自己的待办:** 轮换 magpie 网关密钥(迁移前以明文出现过;Claude Code 会话记录与 shell 快照里仍有旧值,我不能改写那些文件)。轮换后需同步 Studio 钥匙串服务 `fleet-ops/magpie-gateway`,以及 mini/MBP 的 magpie providers。属 magpie 域,由用户执行或明确授权。

---

## 3. 实验网:本轮新证据(只读,2026-10-24)

### 3.1 现状一图
```
应当是: [CPE-S01 随身WiFi 192.168.77.1] ── 交换机 ── um870(gw=.1) / 2 VM(gw=.1) / bot-01..05(gw=.2 ← MBP)
实际:   192.168.77.1 在二层不应答(ARP FAILED/INCOMPLETE);192.168.100.1(出厂地址)也不应答
```
- **PVE 宿主 um870:** 默认路由 `via 192.168.77.1`,`.1` 不通、223.5.5.5 不通。
- **bot-01 / bot-03 / bot-02:** 默认路由 `via 192.168.77.2`(MBP),`.2` 通,`.1` 和 223.5.5.5 不通。**即 bot 从未切到 .1(WISP-CUTOVER 脚本只改了两台 VM)——它们的出网一直依赖那条已死的 MBP NAT。**
- 本轮没能测两台 VM(MBP 上无其 ssh 别名),但 VM 网关在 10-23 已切到 .1,按理同样受 .1 失联影响。**请你用既有路径复测 VM 出网。**
- 之前我写进 `fleet-ops` 文档的"根因是 MBP 重启"已更正(见 `fleet-ops/docs/ROADMAP.md`、`docs/NETWORK.md`),这份交接以本节为准。

### 3.2 腾达交换机 TEG2208D(192.168.77.102)只读勘察
- 登录接口 `POST /goform/userLogin`(JSON;密码为 Base64 后奇数位字符码减 1 的混淆);查询接口 `GET /goform/{getBasic,getStatis,getVlanCfg,getVlanEn,getVlanIdList,getDevInfo,getSysInfo}`;`/goform/loginout` 登出。前端分块脚本在 `/js/page/<name>.js`。**未修改任何设置,已登出。**
- **VLAN 未启用**,全部端口 PVID 1、untagged——不存在隔离问题。
- 交换机自身 IP 是 **DHCP 获取**(`autoIp=1`):IP 192.168.77.102、**网关与 DNS 192.168.77.1**。它的 DHCP DISCOVER 持续发出而**无人应答**(bot-02 上 AF_PACKET 被动嗅探 30 秒×2 得到)。
- 端口链路(读数时刻 10-24 ~11:00):1–6 口 1000M/FDX(5 台 bot + um870);**8 口 100M**(MBP 的 USB 10/100 网卡 en8,流量大头);**7 口先无链路、数分钟后起链为 100M,累计接收错误 2550**(与"CPE-S01 接在 7 口、刚上电/线缆或接口不稳"吻合,但无直接证据)。
- 交换机运行约 18 小时(即 10-23 傍晚前后重启过,与切换窗口相符)。
- 嗅探到的二层发言者只有:交换机(.102)、MBP(.2)、被嗅探的 bot 本身。**没有任何 DHCP 服务器,也没有 .1。**

### 3.3 随身 WiFi
- 用户提供了 SSID `WIFI6-5C1C`(出厂网关 192.168.100.1;切换后应为 192.168.77.1)。口令/管理账号由用户当面提供,**不在本文**。
- 通电 + 有线入交换机后,**MBP 在单位侧多次尝试加入该 SSID 都是"找不到网络"**。
- 三个假设(未证实):① 设备在重启/未联网;② 设备被恢复出厂但不应答出厂地址;③ 网口不是 LAN 或线缆问题(7 口 2550 个接收错误)。区分办法见 §4 P0。

---

## 4. 给 work-agent 的待办(按优先级)

**P0 · 找回 192.168.77.1(需要用户在现场)**
- 请用户看:设备电源灯/4G 信号灯、网口灯、交换机 7 口灯;换线、换口;等启动 2 分钟;必要时 reset(会清空现有设置,**由用户决定**)。
- 用户反馈后,你可用本文 §3.2 的方法复核:ARP 是否出现 `.1`、交换机 DHCP 是否被应答、7 口错误数是否停涨。
- **不要**为了"救急"去恢复 MBP NAT(§0.1)。

**P1 · bot 网关一并切到 .1(待 P0 完成;需用户批准)**
- 现状是 PVE/VM 在 .1,5 台 bot 在 .2。`.1` 恢复后,bot 的 `default via` 与 DNS 应改为 `192.168.77.1`(Debian 13,是 `/etc/network/interfaces` 或 netplan,**先逐台看实际写法**)。改前备份;先 bot-02 当金丝雀;改错会失联,bot 只能经 MBP 的 en8 到达,务必保留回滚路径。
- 同时更新 `docs/WISP-CUTOVER.md`/`tasks/USER-ACTIONS.md`:`#14` 写的"出网恢复"只覆盖了 VM,不覆盖 bot。

**P2 · 基线(待外网恢复)**
- `fleet-ops/ansible`:`ansible-playbook playbooks/base.yml --check --diff -l bot-02` → 幂等复查 → bot-03/04;bot-05/um870 用 group_vars 最小集合,先 `--check --diff` 给用户看。运行方式见 `fleet-ops/docs/RUNBOOK-linux-baseline.md`。
- Ansible 连接用 ssh 别名(不要裸 IP,否则绕过 ssh config 的 IdentityFile 报 Permission denied);实验网是 root 密钥登录、无 sudo,play 已按 `ansible_user==root` 不提权。

**P3 · 监控补缺口**
- 实验网断网已超一天**无任何告警**:`collect.py` 的 `egress` 探针目前只对 `role=lab-gw` 告警,而 lab-gw 尚未上线。建议在 `config/thresholds.toml` 里把告警临时挂到一台金丝雀(bot-02),`lab-gw-01` 上线后移回。**此项改动属 `fleet-ops`,可由我方后续做,也可你在 `fleet-ops` 里提 PR。**
- 看门狗:`tools/watchdog.sh` 部署到 tencent-sv(待用户确认 + 专用推送地址)。
- `docs/ROADMAP.md` 中 Phase 2/3 的其余条目(调度 registry、newsyslog、events.jsonl、备份回执、恢复演练、sync-drift 接入)。

**P4 · 与本仓现有工作的衔接**
- 本仓 MBP 侧 `test-all` 有 5 个 magpie 相关红(refresh/scene-state),我没有动(magpie 域)。MBP 的 `local-ops` 与 mini 不在同一提交且有未提交改动,也没动。
- mini 上 `dotfiles` 有别人做到一半的暂存删除,未代提交。
- 磁盘:mini 84%、MBP 84%(`/System/Volumes/Data` 才是准的,`df /` 会误导)。MBP 候选清理对象需你先只读盘点再请用户确认。

---

## 5. 怎么用 `fleet-ops`(给接手 agent 的速查)

```bash
cd ~/Project/fleet-ops
make test            # 58 个测试
make gen             # 清单 → ssh/ansible/nodes 生成物(提交 generated/)
uv run --script tools/collect.py --help
uv run --script tools/notify.py --help
```
- 状态目录 `~/.local/state/fleet-ops/`(`state.json` 是 hub 上的权威状态);本机私有配置 `~/.config/fleet-ops/`(`host`、`hub`、`channels.toml`,**不入仓**)。
- hub 是 mini(`ssh mini` / 别名 `mini-ts`);Studio 用 `mini-ts`,MBP 用 `mini`。**mini 到不了实验网,实验网一律经 MBP。**
- 告警等级:T0/T1 推送;T2 降级进日报;`noaccess` 与 `info` 不推送。冷却 crit 600s、warn 3600s。**不要往企业微信发测试消息**(那是个群,可能有别人)。

---

## 6. 已知问题与我犯过的错(别重复)

- 我曾凭 `lsof` 没看到 22 端口就断言 Studio 没开 Remote Login——错;root 的 sshd 对普通用户不可见(实际是开着的)。
- "8000 vs 18080 端口不一致"不是故障:`studio-health` 的 plist 用环境变量覆盖,只是文档漂移。
- macOS 看磁盘要看 `/System/Volumes/Data`。
- ssh/Claude 的 shell 是 `Background` launchd 会话,写钥匙串会 "User interaction is not allowed";要在 Aqua 会话(`gui/<uid>`)用一次性 LaunchAgent(见 `fleet-ops/docs/runbooks/rb-003`)。
- 带 `LimitLoadToSessionType=Background` 的 LaunchAgent 在 GUI 登录后永远不加载。
- 重载 launchd 服务时,先确认旧实例已完全退出再 `bootstrap`,否则会 "Bootstrap failed: 5: Input/output error" 并导致服务掉线(magpie 就这样掉过几分钟)。
- 会话里的权限分类器曾拦下:对凭据文件的裸 `grep`、改写 Claude Code 自身会话记录、以及(在用户授权前)改 magpie 的 plist。被拦就停下说明,不要绕。
- 我把 192.168.77.102 先后误认为"未登记设备"和"随身 WiFi",它其实是腾达交换机。

---

## 7. 证据索引
- 交换机/端口/嗅探的原始读数和脚本思路见 §3.2;未保存原始 JSON 到仓库(含设备序列号与 MAC,按需重新只读采集)。
- `fleet-ops` 提交:`4c60079`(lab-gw/muse/基线/ADR-0005)、`f6e32c4`(断网根因更正)及其后的文档提交。

---

## 8. 补充(2026-10-24 傍晚):阶段 3 收尾与 Studio 加固

- **新工具(fleet-ops):** `tools/events.py`(任务事件 `jobs.jsonl`,hub 每小时汇总)、`tools/drift_check.py`(tailnet↔清单漂移,hub 每小时)、`rotate_logs.py` 新增 `prune_after_days`。`com.fleetops.logrotate` 已装到 mini/MBP/Studio(**本机 MBP 上已实际执行**:清理 51 个过期 Codex 日志、轮转 3 个大日志,释放 154MB)。注意 `events.jsonl` 是 notify 的告警历史,任务事件在 `jobs.jsonl`。
- **没有替换你们已有的轮转**:Workspace `bin/ssot/log-rotate.py`(cron 03:00)、`zvec-log-rotate.sh`、`/etc/newsyslog.d/ai-stack-newsyslog.conf` 都原样保留,fleet-ops 只补缺口(kilo/opencode/oMLX 单文件日志、豆包/Codex/mimocode 的应用自建日志)。
- **🔒 需要用户关注:** MBP `~/.local/state/secret-sanitize-backup-20261021-210650/` 是会话记录**脱敏前原件**(2GB+,含 1.1GB 与 700MB 的 Codex rollout),原本要去掉的明文密钥仍在其中。我没读也没动。建议确认脱敏结果可用后安全删除。
- **sync-drift 集成:** 补丁在 `fleet-ops/docs/patches/sync-drift-fleet.patch`(验证可应用,**未应用**:`~/dotfiles` 与 origin 分叉 ahead 53 且子模块有改动)。
- **MBP 可清理的额外项:** 豆包 `DoubaoWork/sdk_storage/log` 每天新增约 0.5GB,现由 2 天保留策略自动清理。
- **Studio:** 备份其实正常(mini 03:30 拉取);SwiftBar 已启动并自启;FileVault 用户选了关闭(待其执行);tencent-sv 已加固(仅公钥 + firewalld),看门狗等用户写入专用推送地址后上膛。

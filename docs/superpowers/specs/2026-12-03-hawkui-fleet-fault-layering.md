# HawkUI-Fleet 故障分层与假告警收敛（第二阶段）

- 日期：2026-12-03
- 对象：`~/Project/fleet-ops/hawkui`（面板跑在 MBP `infer-01`，采集中枢 `unit-mac-03`）
- 触发：用户「修复一下吧」—— 第一阶段 UI 重做后暴露的真实故障
- 前序：[2026-12-03-hawkui-fleet-ui-redesign-design.md](2026-12-03-hawkui-fleet-ui-redesign-design.md)
- 状态：**已执行完毕**（三项授权全部落地；剩余阻塞项见 §6）

---

## 1. 现场事实（取证口径：时间戳 + 交叉验证）

| 现象 | 实测证据 | 定性 |
|---|---|---|
| 舰队一度掉到 11/36 | `history.jsonl` 采样台数时间线：14:06→16:24 仅 7–9 台，17:00→20:11 仅 12–15 台，**20:17 起恢复 31–32 台** | 采集中枢从 `control-01`(家里 M6) 迁到 `unit-mac-03`(单位 M4)，迁移中间态只覆盖少数主机 |
| `aly`/`bwg3`/`tencent-light-01` 偶发超时 | `reason` 格式为 `aly: 超时`，只可能来自 `collect.py:577` 的 `subprocess.TimeoutExpired` 分支；unit 侧实测 TCP:22 **0s 可达**，各段探针单独跑 **0–3s** | **不是连不上**，是 SSH 会话挂死耗尽 40s 总预算；失败率 2.7–4.9%，自愈 |
| 9 条 MagicDNS 漂移告警 | 告警原文「control-01 MagicDNS 名称漂移: 登记 mini-home-01，实测 home-mac-01」 | **假告警**：unit 侧清单是旧命名（`mini-home-01`），本侧清单已是核实过的 `home-mac-01` |
| `nas` 不可达(连续 5926 次) | 清单 notes：「SSH 未开放(端口 22 实测 closed)⇒ 不登记 ssh_alias」 | 清单声明无 SSH 入口 ⇒ 按契约不该采集 |
| `mbp-5-rex` 无法采集(连续 89 次) | 清单 notes：「无 ssh 入口 ⇒ collect 按 skipped 处理；不自动授予 SSH/管理/派工权限」(2026-12-02 用户裁决) | 同上；采集器「找 SSH 名」退化到 `access_name`=`mobile-mac-02`，该名在 unit 的**手写** `~/.ssh/fleet-hub-move.conf` 里有块 ⇒ 误连 |
| `sshbrute_today` 单调爬升 | bd-bj：05:00=592 → 09:00=6129 → 10:00=9470 → 15:00=11223 → 20:00=12402 | 外部公网扫描持续放量，非采集器频率 |

---

## 2. 关键结论（**本节已按权威文档订正**）

### 2.1 清单「双向分叉」是伪命题

两侧 `inventory/hosts.toml` 逐字段比对：

- unit 侧 39 台、本侧 38 台，**共有 38 台，unit 侧仅多 1 台 `muse`**（unregistered，从未握手）
- unit 侧独有的字段只有 11 处：`bot-02..08`/`exec-host-01` 的 `via='bot-01'`（本侧已升级为 `reach=tailnet` + 真实 `tailnet_ip`）、`compute-i9-01.note` 与 `unit-studio-01.note`（**原文已完整迁移进本侧 `notes`**）、`infra-ops-01.planned_reach`
- 唯一本侧更短的 notes：`lab-gw-01`（本侧是更新版：V6.2 全员直入 Tailscale 已替代单点跳板规划）

⇒ **本侧是更新后的新基线，unit 侧是陈旧副本**；不是双向分叉。589 行差异里没有一条是 unit 侧独有的资产信息。

### 2.2 订正：`muse` 应**移除**而非回灌

初版结论是「以本侧为基线 + 回灌 `muse` 一条」。执行前复核 `docs/ROADMAP.md:4` 的 2026-12-02 订正：

> 38 台在册设备（+unit-nas-01、+mbp-5-rex、**−muse 退役移除**）

且 `docs/ARCHITECTURE-V6.2-UNIFIED-TAILSCALE.md:70` 的 §3.2 表只是 2026-12-01 的**规划快照**（规划名 `cloud-node-01`），不是在册名册。

⇒ `muse` 已退役，正确动作是**从 unit 侧移除**，不是回灌。已撤回插入，两侧最终**一致 38 台**。

---

## 3. 本轮实施（三项授权全部执行）

### 3.1 故障分层（服务端判定，前端只消费）

`hawkui/server.py` 新增：

- `reach_confirm()` —— 读 `config/thresholds.toml [reach].confirm`（当前 **2**），与采集器告警**同一口径**
- `ssh_provisioned(hid)` —— 清单是否声明 SSH 入口（`ssh_alias`/`ssh_user`），判据与 `tools/inventory_gen.py` 生成 `ssh_config.fleet` 的准入规则一致
- `fault_layer(host, expected_offline, ssh_entry, confirm)` —— 五态判定，投影为快照字段 `fault_layer`

| 层 | 判据 | 呈现 |
|---|---|---|
| `fault` | 连续失败达 `confirm`，或指标越线 | 红/琥珀实线，进「需要关注」，计入「持续故障」 |
| `transient` | 本轮失败但未达 `confirm` | 弱化琥珀虚线 + 「瞬时抖动」，**不进关注区**，单列「抖动」筛选档 |
| `expected` | 清单 `expected_offline = true` | 灰色虚线 + 「预期离线」 |
| `not_collected` | 清单未声明 SSH 入口 | 灰色点线 + 「按清单不采集」，并入「未采集」档 |
| `ok` | 其余 | 正常 |

治理约束落地：计划关机、暂时失联、按契约不采集、真实故障**分别呈现**。
面板只读不变量保持：分层仅由服务端计算，前端不二次推断。

### 3.2 清单基线收敛（授权 ①）

1. 备份 unit 侧：`/tmp/fleet-backup-20261203-211335/inventory-generated.tgz`
2. 下发 `inventory/hosts.toml` + `tools/inventory_gen.py`（unit 侧该生成器是干净文件，未碰对方 WIP）
3. unit 侧**自行** `make gen` ⇒ `make check` 通过
4. 两侧 **11 个生成物逐字节一致**（`inventory/hosts.toml` md5 两侧同为 `325813326728d147433cbafbc453519e`）
5. `drift_check` 假告警清零：9 条 MagicDNS 漂移 + 8 条未纳管误报 + generated 不一致告警全部消失，只剩 2 条 info 级 `peer-missing`（`vm-code-01` / `vm-browser-01`）
6. 文档残留清理：删 `ARCHITECTURE-V6.2` §3.2 的 muse 行并加退役脚注；`NETWORK-ARCHITECTURE.md` tailnet 行「9+1」→「9」；`ROADMAP.md` 开放问题第 3 条标为已关闭

### 3.3 ssh 暴破加固（授权 ②）

**普查推翻了原假设**：三台密码认证**早已关闭**（`passwordauthentication no`），30 天内密码登录成功次数**全为 0**，成功登录源只有自有家庭动态 IP（111.193 / 221.216 / 39.144）—— **无入侵痕迹**；`sshbrute_today` 统计的是 btmp 里的「被拒尝试」，数量大 ≠ 风险高。

真正缺口是 `aly` 的 fail2ban 是**空元包**（rpmdb 有 `fail2ban` 记录，但 `fail2ban-server`/`firewalld` 子包从未安装，`fail2ban-client` 与 systemd unit 都不存在）；CentOS 8 EOL 的源满足不了 `fail2ban-selinux` 依赖链（且 SELinux 已 Disabled），最终 `dnf download` + `rpm -ivh --nodeps` 装齐 server/firewalld/sendmail 三包。

| 机器 | 密码认证 | fail2ban | ignoreip | sshd 削载 |
|---|---|---|---|---|
| `aly` | no（早已关闭） | **本轮补装** server+firewalld+sendmail，`jail.d/00-work-agent.local`（backend=systemd，banaction=firewallcmd-ipset，maxretry 5/findtime 600/bantime 86400） | ✅ | 直接追加 `sshd_config`（**OpenSSH 8.0p1 拒绝 `Include`**） |
| `bd-bj` | no | 本已在封禁（22 IP / 累计 366） | ✅ 补齐 | `sshd_config.d/99-fleet-hardening.conf` |
| `tencent-sh` | no | 本已在封禁（3 IP / 累计 42） | ✅ 补齐 | `sshd_config.d/99-fleet-hardening.conf` |

- ignoreip 豁免：`127.0.0.1/8 ::1 100.64.0.0/10 192.168.31.0/24 192.168.77.0/24 10.0.0.0/8`（此前为空 ⇒ 自方节点连续 5 次认证失败即被封 24h，会让 fleet 采集全线变红）
- sshd 削载（不触碰认证路径）：`LoginGraceTime 30`（120→30）+ `MaxStartups 10:30:200`（抬高并发上限以免扫描洪峰随机丢弃自家采集连接）；`MaxAuthTries` 保持默认 6（采集端可能依次试多把密钥，收紧有锁死风险）
- 每步都 `sshd -t` 校验 + reload + 从 MBP 与 unit-mac-03 两端复测 SSH
- 采集器已确认加固生效：三台 `f2b=up`、`pwauth=0`
- **云安全组收口未做**：本机无 aliyun/tc/tencentcloud CLI，需控制台权限（已记入清单 notes 待办）

### 3.4 采集器三项修复（授权 ③，仅本侧 MBP clone，未上 unit）

`tools/collect.py`：

1. **尊重清单的 SSH 准入**：`pick_ssh_name` 改为「清单未声明 SSH 入口（无 `ssh_alias` 且无 `ssh_user`）就不去连」；`probe_host` 对此类主机返回 `skipped` + 原因「清单未声明 SSH 入口(按契约不采集)」
2. **超时可归因**：新增 `_probe_trace()` 把 `TimeoutExpired` 的部分 stdout/stderr 落 `state_dir()/probe-timeout.log`（由新增 `_PROBE_TRACE` 开关控制，仅 main() 开启）
3. **半开连接快速判死**：ssh 命令加 `ServerAliveInterval=5` + `ServerAliveCountMax=3`（半开连接 ≈15s 自判死，不再挂满 40s 预算）；`ssh_connect_timed_out` 扩展为同时匹配 "server not responding"

**撤回了一项与对方冲突的改动**：原想在 `TimeoutExpired` 后重试一次，但对方的 `tests/test_collect_probe.py::test_hung_remote_script_is_not_retried` 明确断言「远端脚本挂死不重试」（连接层超时才重试，避免给已吃力的机器加倍负载）——这是有意且有测试固化的设计，故保留不重试。

新增测试：`tests/test_collect_ssh_contract.py`（8 项）、`tests/test_drift_known_hosts.py`（6 项）。

### 3.5 收敛引入的 bot 主机键回归（我自己造成的，已修）

收敛把 `bot-02..08` 的接入方式从「LAN+跳板」改成「直连 tailnet」，unit 的 known_hosts 没有这些新地址的键，采集器强制 `StrictHostKeyChecking=yes` ⇒ 七台同时 `noaccess`（21:14 轮起）。

修复程序：对每台先以 `accept-new` + 临时 known_hosts 走 tailnet 直连抓键（**公钥认证成功即证明机器持有我方私钥 ⇒ 确是我方机器**），再走旧 LAN 路径（经 bot-01 跳板）抓同一台机器的键**交叉比对**，七台全部「两路键一致」才写入 known_hosts。

- known_hosts 行数 141 → 148（+7 条 bot tailnet 键），备份 `~/.ssh/known_hosts.bak-20261203`
- 踩坑修正：① `ssh` 会吞 stdin 导致 while 循环只跑一轮（改用 `ssh -n`）；② `cut -d' ' -f2` 取到的是 keytype 而非 keydata（改为取整行写入）

### 3.6 known_hosts 覆盖闸门（本侧 `tools/drift_check.py`）

新增 `is_collector()`（本机身份 == hub 身份才生效，非中枢节点查了也是假缺口）、`_known_host_key()`（用 `ssh-keygen -F` 兼容哈希条目）、`known_hosts_gaps()`（判据与生成器规则一致：跳过 unregistered/proposed/windows/alias、跳过无 SSH 入口的机器、tailnet 取 `tailnet_ip` 其余取 `lan_ip`），在 `run()` 中以中枢闸门接入。

### 3.7 陈旧告警存量收敛（本轮新增，必要修正）

清单收敛让 `drift_check` 不再报这 18 条，但 **alerts.json 里的旧记录仍是 `firing`**，导致面板「告警处置」里 23 条警告有 18 条是已消亡的假告警。

- 根因：`drift_check.py` 的自动恢复机制用 `drift.json` 里的**上一轮 findings 集合**做差集来 resolve；本轮中途一次**不带 `--notify` 的手工运行**覆盖了 `drift.json`，把上一轮集合冲成只剩 2 条 ⇒ 自动恢复路径失效
- 处置：在 hub（告警真源）用 `tools/notify.py resolve --host fleet --check <key>` 显式恢复 **19 条**陈旧记录（18 条本轮假告警 + `drift-unregistered-mbp-5-rex`）
- 保留：`drift-tailnet-name-unknown-vm-browser-01` / `-vm-code-01`（peer-missing info，**当前仍在报**）、`bwg2/reach`（清单 notes 明写「先留档止噪」）、`infra-net-01/svc:...https`（真实服务检查失败）
- 结果：hub firing **31 → 12**；面板「警告」**23 → 5 条**，「不作为故障」2 条

---

## 4. 验证证据（本轮实测）

### 4.1 测试

| 命令 | 结果 |
|---|---|
| `uv run --python 3.12 python -m unittest discover -s tests -p "test_*.py"` | **Ran 350 tests — OK**（0 fail） |
| `node --test tests/hawkui_naming.test.cjs` | 1 pass / 0 fail |
| `node --test tests/test_hawkui_service_health.mjs` | 2 pass / 0 fail |
| 对方 `tests/test_collect_probe.py` | 18 项始终保持绿 |

### 4.2 舰队与面板

- 采集中枢最新轮次：`up=32 down=[nas, embp2014] noaccess=[mbp-5-rex] skipped=[y7000p]`（36 台在册采集项）
- 面板快照 `age_s≈161 / collector=unit-mac-03 / stale=false`
- 分层分布：**`{ok:29, fault:4, expected:2, not_collected:1}`**
- 告警处置：警告 **5** 条（aly/bd-bj/tencent-sh sshbrute、control-01 swap、infra-net-01 服务检查）+ 不作为故障 **2** 条（mbp-5-rex、embp2014）
- 实拍：`/tmp/f_overview.png`（总览）、`/tmp/f_admin2.png`（管理页·告警处置）
- 深链：`?focus=transient` → 抖动档；`?focus=attention` → 异常档；`?tab=admin` → 管理页

### 4.3 两侧一致性

- `inventory/hosts.toml` md5 两侧同为 `325813326728d147433cbafbc453519e`；11 个生成物逐字节一致
- unit known_hosts：七台 bot tailnet IP 各 1 条键（`ssh-keygen -F` 复核），总行数 141 → 148
- 三台 VPS 加固复核：`PasswordAuthentication no` + `f2b active` + `LoginGraceTime 30` + `MaxStartups 10:30:200`，`sshd -t` 均 OK

### 4.4 未上 unit 的部分（按用户授权，仅本侧）

`unit` 侧 `tools/collect.py` 无 `_probe_trace` / `ServerAliveInterval`、`tools/drift_check.py` 无 `known_hosts_gaps`；`tools/fleetlib.py` 仍是对方脏文件（含「must not be replaced」声明，本轮全程未触碰）。

---

## 5. 顺带修掉的真实缺陷

- `index.html` 关注区徽章写成 `statusPill(h.status)`（传字符串）⇒ 色调恒为灰。已改 `statusPill(h)`。
- 摘要卡「不可达」用 `countBy('down') - expectedOfflineCount` 相减，跨状态口径不成立 ⇒ 改为按层直接计数。
- 离线 AST 测试夹具未提供 `shutil`/`HUB_ALIAS` 等模块级名字 ⇒ 我方 hub 修复引入 `shutil.which` 后 5 项报错，已补齐夹具绑定。

---

## 6. 阻塞项与待用户决策

| # | 事项 | 状态 |
|---|---|---|
| 1 | **云安全组收口 22 端口来源段**（bd-bj / aly / tencent-sh） | 本机无三家云 CLI，需控制台权限手工操作；已记入清单 notes |
| 2 | **`aly` 的 sshd_config 无 `Include` 支持** | OpenSSH 8.0p1 解析拒绝；该机只能直接追加 sshd_config，与另两台目录式管理不统一 |
| 3 | **unit 侧 `tools/fleetlib.py` 仍是旧版** | 对方明写不得替换 ⇒ unit 侧命名契约校验弱于本侧，待两侧收敛 |
| 4 | **本侧三项采集器修复未上 unit** | 用户明确选择「只在本侧写好补丁与测试，等两侧收敛时一并带走」⇒ unit 侧仍会探测 nas/mbp-5-rex（假 reach 告警仍在，面板已分层为「不作为故障」）；unit 侧也未启用 known_hosts 闸门 |
| 5 | **两侧 git HEAD 不同 + 各自未提交在制品** | MBP `f7c6c8f` / unit `db7f5e7`；改动涉及另一会话的在制品，未替用户提交 |

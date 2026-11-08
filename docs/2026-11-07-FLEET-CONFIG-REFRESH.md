# 2026-11-07 舰队节点整理与配置刷新 · 核验报告

> 触发：用户要求「整理汇总所有机器节点 + 更新 ssh 配置 / iTerm2 profile / dotfiles / SwiftBar」。
> 本文只记录本轮**已验证**的事实与变更；机器清单真源 = `~/Project/fleet-ops/inventory/hosts.toml`（29 台），
> iTerm2 真源 = `~/dotfiles/sharedconf/ClashConfig/fleet.yaml` + `bin/iterm2-fleet-profiles.ts`。

## 一、机器节点汇总（2026-11-07 22:3x 实测口径）

### 家庭/移动域
| 机器 | 别名 | 地址 | 角色 | 本轮实测 |
|---|---|---|---|---|
| control-01 | mini, mini-ts, mini-home… | TS 100.64.110.118 | T0 运维中枢 | ✓ |
| infer-01 | mbp, mbp-master | TS 100.68.80.44 | T1 主力(本机) | — |
| embp2014 | embp2014-ts, mbp-backup | TS 100.65.44.118 | T2 家人机(离线常态) | ✗ 离线 |
| y7000p | win-y7000p | TS 100.64.43.36 | T2 Windows | 未测 |

### 单位实验网 192.168.77.0/24
| 机器 | 别名 | 地址 | 角色 | 本轮实测 |
|---|---|---|---|---|
| studio-01 | studio-home, studio-ts, unit-studio-02(历史错名,保留) | TS 100.74.244.58 / LAN .103 | T1 推理(11-07 从家迁入) | LAN ✓ / **TS 打洞不通** |
| unit-studio-01 | unit-studio, unit-studio-ts, unit-studio-lan | TS 100.124.50.75 / LAN .112 | T1 推理主力 | ✓ |
| compute-i9-01 | compute-i9, compute-i9-ts | TS 100.99.19.109 / LAN .109 | T2 编译/容器 | ✓ |
| exec-host-01 | um870 | LAN .10 (via bot-01) | T0 PVE hypervisor | ✓ |
| vm-code-01 / vm-browser-01 | — | LAN .11/.12 (via bot-01) | T2 worker VM | ✓（本轮修复）|
| bot-01 | — | TS 100.99.63.14 / LAN .21 | T2 lab 网关 | ✓ |
| bot-02..bot-08 | — | LAN .22~.28 (via bot-01) | worker×6 + PBS×1 | 抽测 bot-02/05/08 ✓ |

### 公网 VPS
tencent-sv(硅谷 Reality) · tencent-sh(上海 derper) · bj-aly(北京 derper 主中继) · bd-bj(冷备) ·
tencent-light-01(轻量, **12月到期撤收**) · aly(**ssh 超时待查**) · bwg2(v6 主路) · bwg3(CN2 GIA) · hk-vm(geo 存疑)。
另: muse(unregistered 不可达)、lab-gw-01(proposed 未部署)。

## 二、本轮变更（全部已 commit + push）

### fleet-ops @ 088289d（真源与生成器）
1. **生成器支持 `ssh_keys` 列表**：lab 系输出双 `IdentityFile` + `IdentitiesOnly`——
   `[id_ed25519_um870, id_ed25519]`，MBP 用专钥(xJJvohci=local-brain-um870)、
   mini 用主钥匙(BFxp0lh)，lab 全员 authorized_keys 两把都已种，**双机各得其所**。
   单值方案在双机钥匙文件名不同时会锁死一侧（实测教训：compute-i9 无 MBP 主公钥、bot 系无 um870 专钥公钥）。
2. **bwg2 `reach: via(tencent-sv) → alias`**：Include 置顶后生成段(v4+ProxyJump tencent-sv)遮蔽了
   各机手写 v6 主路；改 alias 交还手写段。实测 MBP 经 mini 跳 v6 3.8s 恢复、mini v6 直连 OK。
3. Mac 台(studio-01/unit-studio-01/embp2014)与 tencent-light-01 填单值主钥匙（双机同名文件，均已实测）。
4. embp2014 `aliases += mbp-backup`；unit-studio-01 `aliases -= unit-studio-lan`（lan 后缀由 MBP 手写 LAN 快路接 .112 语义）。
5. vm-code/browser notes 更新：ssh_keys 双钥匙使 **MBP→两 VM 历史 publickey 拒绝修复**（专钥即 local-brain 体系钥匙）。

### ~/.ssh/config（双机大扫除，各自留 .bak-20261107-fleet-cleanup）
- **MBP**：Include 置顶保持；删 15 个被生成段遮蔽的死块（mini/mbp/embp2014×2/unit-studio-02 组/studio-ts 组/
  bot-01..08/um870/unit-studio×3/compute-i9×2/tencent-light-01）；bwg2 块去重 ControlMaster；
  新增 LAN 快路段：`studio-lan(.103)` `unit-studio-lan(.112)` `compute-i9-lan(.109)` `um870-lan(.10)` `bot-01-lan(.21)`。
- **mini**：删 6 个死块/毒块——`studio`(**192.168.31.167 家里旧IP**)、`studio-ts`(HostKeyAlias 旧IP)、
  `unit-studio`(**100.90.191.45 老TS IP**)、`compute-i9`、`embp2014`×2；mbp 块保留连接优化参数；y7000p 两块合一。

### iTerm2（双机一致）
- `ssh-fleet.json` 17 条（SSH Base + 16），显示名：家Studio→**Studio(单位·103)**、单位Studio→**Studio(单位·112)**。
- **studio.json 退役**（4 条重复 profile）：MBP 删 symlink、mini 删实体、dotfiles git rm 源；CC 全 string 校验通过。
- `ssh-fleet.deployed.json` 快照更新为 2026-11-07 收敛版；治理 README 更新。

### SwiftBar
- MBP：`make install-swiftbar` 幂等安装 ✓，`fleet.1m.py` 干跑 exit=0（含告警菜单/操作闭环）。
- mini：`fleet.1m.py` 与 `sync.30s.sh` 在 `.disabled/`（2026-10-29 有意禁用），如需启用移回即可。

## 三、验证矩阵（22:0x–22:3x）
- fleet-ops `make check` 同步 ✓，`make test` 90/90 ✓，双机 git 同 commit 088289d ✓
- MBP：解析 11 别名全符合预期；连通 bot-01/02/08、um870、compute-i9、vm-code/browser、unit-studio、
  studio-lan、5 条 LAN 快路、bwg2(v6 经 mini)、tencent-light-01 全 OK
- mini：解析 5 关键别名（老 IP 全清）；连通 mbp/unit-studio/um870/compute-i9/bot-02/vm-code-01/bwg2(v6 直连) 全 OK
- iTerm2 生成器 `--check` 双机与产物语义一致

## 四、遗留与待办
1. ~~studio-01 Tailscale 打洞不通~~ **✅ 2026-11-08 结案（自愈）**：实为搬网后 tailscaled 过渡态。
   复测：`tailscale ping` 走 LAN 直连 192.168.77.103:41641 仅 3ms（同交换机）；ssh 双向实测通
   （MBP 同网 + mini 跨网），3 连稳定。**两条诊断教训**：① 系统 ICMP ping 对 TS IP 不触发 disco 打洞，
   TS 排障必须用 `tailscale ping`（TS 层）；② MBP 无 Tailscale.app，跑的是 homebrew tailscaled，
   CLI = `/opt/homebrew/bin/tailscale`（昨晚错误路径 + `2>/dev/null` 制造了"不在 peer 列表"的假证据）。
   hosts.toml notes 已订正（fleet-ops @ 5a4b621）。
2. **✅ 2026-11-08 mini 采集 cycle 复活**：`com.fleetops.cycle`（StartInterval 300s）的 launchd timer
   静默死亡 6h（无卡进程、系统未睡、其余 agent 正常）——`launchctl kickstart -k` 立即恢复。
   macOS launchd StartInterval 的已知坑，复发则再 kickstart 或迁 LaunchDaemon。
3. **✅ 2026-11-08 sqlite-backup 心跳链修复**：两个独立故障叠加——
   a) MBP 的 com.fleetops.{sqlite-backup,sync,logrotate} 三 agent **未被 launchd 装载**（20:00 起），
      需 GUI 会话跑 `launchctl bootstrap gui/$UID <plist>`（Background 域无权操作，已交用户执行）；
   b) mini 的 fleetlib.py 随 35824d8/ce205b6（system-audit）漂移 → runner 防篡改锁（DEPENDENCY_TUPLES）
      双组均不匹配 → REPORT_TRANSPORT_FAILED。照 2026-11-06 先例重登记：FLEETLIB_SHA → 335c4c8d…，
      11-06 主组降级 RECOVERY。手动 `--run` 验证 REPORTED，mini 心跳恢复。
   ⚠ 今后 fleetlib.py/notify.py/heartbeat.py 任何改动 → 必须同步重登记 runner 锁，否则心跳断。
4. infer-01 的 v6 3425(magpie) 公网暴露待收口（notes 已记 pf 挡板方案）。
5. aly **✅ 2026-11-08 结案**：TCP/ssh 实测通（226ms 美西正常）——"超时待查"系实例关机期的陈年注释。
6. embp2014 离线（optional 常态）；muse 未纳管（35824d8 标待核）。
7. tencent-light-01 12 月到期，撤收清单在 hosts.toml notes；bwg2 每月 23 日 KiwiVM 重置
   （known_hosts 重种 + config 同步，drift_check 会提示）。
8. work-agent 本报告文件未提交（授权范围外，待用户决定）。

### 2026-11-08 协作注记
并发会话经 GitHub PR #1 将 35824d8 合回 main（ce205b6），双机 fleetlib 统一 335c4c8d；
sqlite 备份心跳修复（锁重登记）由本会话完成。fleet-ops 发布链：MBP/mini commit → mini push origin。

## 五、关键运维事实（新增认知）
- **lab 钥匙矩阵**（authorized_keys 指纹实测）：bot 全员 + um870 + compute-i9 + 两 VM =
  {local-brain(xJJvohci=MBP um870 专钥), mini 主(BFxp0lh)}；compute-i9 另有 studio-fleet(x4UyTFVk)；
  um870(.10) 另有 MBP 主(OEfesj1)；两台 Studio = 四把全有。
- **MBP↔github git 不通**为持续状态：发布走「MBP commit → mini `git fetch ssh://mbp/...` → mini push origin」。
- ssh config Include 置顶后「生成段优先、手写段只补缺」是双机统一语义；手写段别再定义生成段已有别名的 HostName。

# 安全面与到期时间线只读审计（security-expiry）

任务来源：team-lead。约束：只读，不修，不改任何机器配置。Plan mode 下所有执行动作均为只读查询命令。

## 已完成（证据收集）

- [x] 读 `/Users/xiamingxing/Project/fleet-ops/inventory/hosts.toml`（机器清单 + 端点台账）
- [x] 读 `/Users/xiamingxing/dotfiles/sharedconf/ClashConfig/fleet.yaml`（VPS cert/服务记录）

### 从真源直接提取的日期线索（静态部分）

| 日期 | 事项 | 来源 |
|---|---|---|
| 2026-12（具体日未记录） | tencent-light-01 到期，撤收清单 5 项 | hosts.toml + fleet.yaml |
| 每月 23 日（11-23, 12-23, 01-23, 02-23, 03-23, 04-23） | bwg2 KiwiVM 自动重置，HostKey 变，须重种 known_hosts | hosts.toml reset_day=23 |
| 每月 02 日（12-02 起每期） | bwg3 KiwiVM 重置（hosts.toml 未登记 reset_day，仅 fleet.yaml 注释） | fleet.yaml bwg3 注释 |
| 2026-12-23 | derp-bj.fshwjw.top LE 证书到期（自动续） | fleet.yaml bj-aly cert 字段 |
| 未记录 | derp.fshwjw.top、derp-light.fshwjw.top、aly.cer 证书到期日（需实测） | 实测补 |
| 未记录 | 域名 fshwjw.top 注册到期（两份真源均无 → 记缺口） | 缺口 |
| 未记录 | tencent-sv / tencent-sh 轻量实例到期日（两份真源均无 → 缺口） | 缺口 |

## 待执行（全部只读）

### 1. fail2ban 覆盖核查（SSH，命令：`systemctl is-active/is-enabled fail2ban` + `sshd -T` 认证项）
- 点名 VPS：tencent-light-01、bj-aly、tencent-sh
- 点名 lab：bot-01、um870、compute-i9
- 顺带：tencent-sv、hk-vm、bwg2、bwg3、bd-bj、aly（维护中，可能不通）
- tencent-sv 加查 `firewall-cmd --list-all`（核实 hosts.toml "firewalld 放行 ssh+8443" 与 fleet.yaml "8444:reality" 的端口不一致）

### 2. 证书实际到期（SSH 上 openssl，只读）
- tencent-light-01：`acme.sh --list` / 证书文件 enddate（derp-light.fshwjw.top）
- bj-aly：机上 `openssl s_client localhost:8443 SNI derp-bj`（本机握手✓，规避家宽 DPI）
- tencent-sh：同法 SNI derp.fshwjw.top
- aly：`openssl x509 -enddate -in /usr/local/etc/xray/certs/aly.cer`（若在线）

### 3. 本机与 LAN 暴露实测（nc/lsof，只读）
- 确认本机身份（infer-01/MBP，en0 是否在 192.168.77.0/24）
- lsof 核对 *:3425(magpie)、*:39855(lmlink-co) 当前监听
- nc 192.168.77.112 8000（unit-studio oMLX，台账无实测记录）

## 产出（最终报告四表）

1. 到期日历表（2026-11 → 2027-05）
2. 暴露面分级表（公网 + LAN，风险级别 + 已知缓解）
3. fail2ban 覆盖表（实测结果 vs 记录，含 aly "暴破1085次待办"核实）
4. 凭据单点清单（ntfy push-url / dns_cf API key / KiwiVM / ssh 双钥匙 / github token 缺口）

完成后 SendMessage 回 team-lead。

## 执行结果（2026-11-08，全部只读，13 台实测）

- fail2ban：8/9 VPS active+enabled（tencent-light-01/bj-aly/tencent-sh/tencent-sv/hk-vm/bwg2/bwg3/bd-bj）；**aly 未安装**（"暴破1085次待办"核实=未完成，但密码认证已关，属日志噪音）；**lab 三台（bot-01/um870/compute-i9）全未安装**，纯公钥+实验网可接受
- sshd：13 台实测全部 passwordauthentication no ✓；tencent-sh/tencent-sv/aly 为 permitrootlogin yes（可收紧）
- 证书：derp-bj 2026-12-23 / derp 2026-12-22 / aly.cer 2026-12-20 / derp-light renew 2027-01-05 —— 三台 acme.sh cron 自动续全部实测在跑 ✓；四台全是 dns_cf 模式
- **CF dns_cf token 四处散布**（bj-aly/tencent-sh/aly/tencent-light-01 的 /root/.acme.sh/），任一失守可改 fshwjw.top 全部 DNS
- tencent-sv 实测仅 xray 监听 *:8443（Reality 在 8443，fleet.yaml 的 443/8444 记录过时）；firewalld 放行 8443+18080（18080 无服务=配置债）
- aly "维护中"但 443+8444 仍在监听
- MBP 实测：magpie *:3425(v6)、lmlink-co *:39855 监听中；unit-studio code-server :3000 OPEN、oMLX :8000 **closed**（台账 note 与实况不符）、:8001 closed（绑 tailnet 符合设计）
- mini 实测：magpie *:3425(v6)、omlx-embed *:18700、LM Studio *:1234 三个全接口监听
- 缺口：fshwjw.top 域名注册到期日、tencent-sv/tencent-sh 实例到期日、github token 位置、bwg3 reset_day 未入 hosts.toml、light 撤收清单缺 CF key 回收项

四表完整版随最终报告交付。

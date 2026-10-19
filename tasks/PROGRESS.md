# 任务进度总账

**更新：** 2026-10-19 ｜ 执行者：Infrastructure Agent（MBP 本机，SSH 密钥通道）

## ✅ 已完成（全部有实际命令输出为证）

| # | 事项 | 证据 |
|---|---|---|
| 1 | P0 只读盘点 + 与交接文档比对 | `reports/UM870_AUDIT.md` |
| 2 | SSH 密钥体系：`id_ed25519_um870` + `ssh um870` 别名 | KEY_AUTH_SUCCESS / ALIAS_LOGIN_OK |
| 3 | Debian 13.2 netinst ISO + 13 cloud image 下载、哈希校验、上传 | SHA256/SHA512 与官方一致 |
| 4 | VM 101 vm-code-01：Debian 13.7 / 6C12G / 64G / 77.11 | SSH 登录 |
| 5 | VM 102 vm-browser-01：Debian 13.7 / 4C8G / 48G / 77.12 | SSH 登录 |
| 6 | 还原演练（199→验证→销毁） | RESTORE_TEST_OK |
| 7 | **MBP 临时 NAT**（用户批准）：pf nat on en10 ← 192.168.77.0/24，forwarding=1 | pfctl -s nat 输出 |
| 8 | VM 网络**持久化**：cloud-init gw=77.2 + nameserver（重启验证 proto static） | DNS_OK 双机 |
| 9 | VM 101 工具：git 2.47.3 / Node v22.20.0+npm 10.9.3 / qemu-guest-agent | AGENT101_OK |
| 10 | VM 102 工具：git / Node v22.20.0 / qemu-guest-agent | AGENT102_OK |
| 11 | NTP：两台 VM clock synchronized = yes | timedatectl |
| 12 | 最小闭环测试（101）：`{"status":"succeeded","stdout":"42"}` | smoke-001 JSON |
| 13 | Playwright + Chromium（102，browser 专用用户，root 装依赖/用户装浏览器） | PW_TITLE 验证（见下） |
| 14 | 三份基线备份：101 初始版 / 101 工具版 / 102 基线 | backup-staging/dump/ |
| 15 | 交付文档四件套 + 本进度表 | docs/ tasks/ |

## ⚠️ 临时 NAT（须知）

- MBP 上 `sysctl forwarding=1` + pf nat 规则**重启即失效**（临时授权，正好符合"临时"）
- 长期方案仍是 360 P1 WISP 独立出口
- 关闭命令：`sudo sysctl -w net.inet.ip.forwarding=0; sudo pfctl -F nat -d`

## 📋 待办（Phase 5，需逐项批准）

1. vmbr1 沙盒网桥（PVE `/etc/network/interfaces` 变更）
2. VM 迁移至 vmbr1 + PVE 防火墙规则（先放行 77.2 管理口）
3. PVE `PermitRootLogin prohibit-password` 收紧
4. PVE API Token 手动创建（Web UI）
5. 变更记录同步回 handoff 包 `docs/07-CHANGE-LOG.md`（已追加 10-17 段，10-19 段待补）

## 🔐 遗留风险收口（2026-10-19 第二轮，全部有验证）

| 风险 | 状态 | 证据 |
|---|---|---|
| 1 MBP NAT 临时出口 | 📋 预案就绪，待 360 P1 到货 | `docs/WISP-CUTOVER.md`（到货日照单执行+撤 NAT） |
| 2 VM 无网络层过滤 | ✅ 已解决 | `firewall=1` + 放行规则；CODE01_OK/BROWSER01_OK/INET_200；回滚=firewall=0 |
| 3 PVE API Token 缺失 | ✅ 已解决 | `agent@pve!localbrain`（privsep，PVEVMAdmin）；API 列出双 VM；secret 在 `.secrets/pve-token`(600) |

## 🔄 第三轮推进（2026-10-19 下午，用户批准 #2-#9，#1 等 360 P1）

| # | 事项 | 验证 |
|---|---|---|
| 2 | 备份任务自动化（每日21:00 keep-last=3） | API `enabled=1` |
| 3 | VM 自动安全补丁 + 时区/NTP | timer enabled；synced=yes |
| 6 | 异机备份（MBP ~/Backups/um870-dump） | SYNC_OK + LaunchAgent 09:00 |
| 4 | 管理面封禁（VM→PVE 22/8006/3128 DROP）+ vmbr1 预建 | VM→8006=000 封禁；MBP 200 正常；vmbr1 10.77.0.1 UP |
| 5 | worker.service（FastAPI:8080，命令白名单+token） | 5050 闭环；重启存活；401/400 越权拒 |
| 8 | 巡检脚本+告警（存储水位/VM存活/备份新鲜度/worker） | 首跑抓出权限洞→补权→ALL_OK；LaunchAgent 09:30 |
| 9 | git 版本化（首提交 5afd766） | git log 确认，.secrets 排除 |
| 7 | mini 盘点工具+台账模板 | 待设备接交换机（口4-8） |

## 待办（下一轮入口）

1. 360 P1 到货 → `docs/WISP-CUTOVER.md`（撤 MBP NAT）
2. vmbr1 迁移 runbook（首个不可信负载启动时执行，写于 NETWORK_SECURITY.md 待补）
3. 五台 mini 实物接入 → 逐台盘点 → 选一台试点 Debian

## 🧭 第四轮：愿景对齐（2026-10-19 晚）

| 项 | 结果 | 验证 |
|---|---|---|
| 统一任务协议 lb-task/0.1 | 规范落成 `docs/TASK-PROTOCOL.md`，worker 升级（幂等/数据分级守卫/metrics/health） | 幂等重放 deduplicated=true 同结果；unit-restricted 400 拒收；metrics 计数正确 |
| MBP 推理面盘点 | **已有完整栈**：omlx:8000（OpenAI 兼容，whisper/bge-reranker/Qwen3.5 等）、ollama 3 模型、LM Studio、:4000 疑似网关——不重复建设 | 只读 lsof/curl 探测 |
| Playwright 真实采集 | quotes.toscrape.com 结构化抓取 10 条/1s，JSON 落盘 ~/scrapes/ | JSON 文件存在 |
| bot-init.sh | 裸机 mini 一键初始化（身份唯一/镜像/时钟/SSH加固/指纹输出） | 静态审查，待实物实测 |
| README.md | 仓库导航 + 网络地图 + 红线速记 | — |

新增决策依据：跨域通道形态、主调度形态、第三副本去向 → 全部等 USER-ACTIONS #5-#10 登记（见 ROADMAP.md「决策待定」）

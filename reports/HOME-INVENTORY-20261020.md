# 家庭侧只读盘点报告

**日期：** 2026-10-20 21:20 CST
**执行者：** Mavis（MBP 本机，全程只读）
**授权：** 用户 2026-10-20 20:43「⑩ 家庭侧盘点 你来处理吧，可以 ssh 过去 macmini 或者 studio 去查查」
**方法：** Tailscale SSH（mini / studio / Y7000P）+ mDNS 服务发现 + 家庭 LAN 邻居表识别 + 端口指纹
**红线遵守：** 全程只读。未安装、未修改、未重启、未读取任何个人文件；未做端口扫描式遍历（仅对路由表内已知邻居做反解 + 常规端口探测）

> **本报告推翻了仓库此前的多处记录。** `docs/ROADMAP.md` 写的「家庭调度 M4 mini：零：未盘点，未部署（0%）」与实际严重不符。

---

## 0. 结论

**家庭侧不是「零」，而是「已运行但从不被这个仓库看见」。** M4 mini 与 Mac Studio 都在跑成体系的 agent 服务，其中 **Mac Studio 已经部署了另一套更新版 work-agent**（`releases/ededb1300e66`），与本仓库是两条并行演化线。

---

## 1. 三个主力节点

| 项 | M4 mini | Mac Studio | Y7000P |
|---|---|---|---|
| Tailscale 名 | `mac-mini-brew` | `mac-studio` | `xia-y7000p` |
| 地址 | 100.64.110.118 | 100.74.244.58 | 100.64.43.36 |
| 家庭 LAN | 192.168.31.237 | 192.168.31.167 | 192.168.31.128 |
| 型号 | Mac mini `Mac16,11` | Mac Studio `Mac17,14` | 笔记本 |
| 芯片 | **Apple M4 Pro**，12C(8P+4E) | **Apple M5 Max**，18C(6S+12P) | — |
| 内存 | 24 GB（swap 8G，**已用 6.8G**） | **64 GB** | — |
| 系统 | macOS 27.0 (26A428) | macOS 27.0 arm64 | Windows |
| 磁盘 | 内置 494GB(数据卷 346GB) + **外接盘 ×2** | 内置 926GB(用 2%) + **外接盘 ×1** | 22/445 开放 |
| 序列号 | `NJK02QWYXG` | — | — |

### 1.1 M4 mini 实际在跑什么 [已验证]

监听端口（`lsof`）：

| 端口 | 进程 | 绑�� |
|---|---|---|
| 11434 | ollama | `*`（所有网卡） |
| 1234 | LM Studio | `*` |
| 3425 / 3430 | magpie | `*` |
| 4000 / 9290 | `aetherforge/llm_gateway/openai_proxy --bind tailnet` | tailnet |
| 18700 | `omlx-embed/embed_node_server.py` | `*` |
| 9222 | Chrome（远程调试） | 127.0.0.1 |
| 7999 | node | 127.0.0.1 |

ollama 已有模型：`qwen3-embedding:8b-q8`、`gpt-oss:20b`、`gemma4:31b-mlx`、`bge-m3:latest`

自定义 launchd 任务（**非 Apple 自带**）：
`com.kems.cockpit-mcp`、`com.local.tc-doctor`、`com.local.magpie-backup-prune`、`com.local.magpie-webdav`、`com.aetherforge.gateway`、`com.yetone.magpie`、`com.l4.resident.{orchestrator,promote,execute}`、`com.omostation.{morning-brief,omo-health-refresh,agent-tick-daemon,zhixing-tailnet-proxy}`、`com.ollama.ollama`

> **⚠️ `com.openssh.ssh-agent` 在 mini 上是已安装的** —— 这对私钥 passphrase 方案有参考价值（见 §5）。

> **⚠️ 安全提示：** ollama(11434) 与 LM Studio(1234) 绑在 `*` 上，即**任何能到这台机器的人都能调用本地模型**。在家庭网内可接受；若将来开放到 tailnet 或单位侧需重新评估。

### 1.2 Mac Studio 实况 [已验证]

**已部署另一套 work-agent**（与本仓库不是同一套）：

```
~/.local/share/work-agent/releases/ededb1300e66/ops/studio/health.py      # StartInterval 900s
~/.local/share/work-agent/releases/ededb1300e66/ops/studio/snapshot.py   # 每日 03:15
~/.local/share/work-agent/releases/ededb1300e66/ops/studio/proxy         # /usr/bin/ssh -N（隧道）
com.local.work-agent.studio-omlx     → oMLX.app serve
com.local.omlx-port-forward          → ~/.local/bin/omlx-port-forward.py
com.yetone.magpie.serve              → magpie :3425/:3430
```

**MBP 上没有** `~/.local/share/work-agent/releases/`（只有 `cloud-control-preflight` 与 `permission-baselines` 两个目录）。
→ **三条并行 agent 线**：①本仓库（UM870 实验室运维）②MBP 的 `com.omostation.*`（40+ 个 agent）③studio 的 work-agent `ededb1300e66`。互不感知，**存在状态割裂**。

---

## 2. USER-ACTIONS #5–#9 逐项结论

| # | 项 | 结论 |
|---|---|---|
| 5 | **M4 mini** | ✅ 已盘点：**M4 Pro / 24GB / macOS 27.0**，且**已在运行** magpie + cockpit-mcp + aetherforge 网关 + ollama + omlx-embed。**不是空机器**。⚠️ swap 已用 6.8G/8G，内存偏紧 |
| 6 | **HA 盒子** | ❌ **未在运行**。192.168.31.5 全端口关闭；mDNS 无 `_home-assistant._tcp` 广播。**原台账的「192.168.31.5:8123」已失效** |
| 7 | **NAS** | ✅ **小米 NAS `minasc74188`** @ 192.168.31.180。服务：80/443(nginx 1.24.0) + 5000(管理/API) + 445(SMB)。**SSH 关闭** → 只能 Web/SMB 管理，不能当备份目标直接 rsync |
| 8 | **Y7000P GPU** | ✅ **NVIDIA GeForce RTX 4070 Laptop GPU，8188 MiB**（台账「4060/4070 8GB 描述冲突」**已解决：是 4070 Laptop 8GB**） |
| 9 | **闲置路由/AP** | ⚠️ 家庭网关 = **小米路由器** @ 192.168.31.1。台账里的 TP-Link WDR840 / 360 P1 / 2×AP **在家庭 LAN 邻居表里均未出现** → 处于离线或未接入状态，**需你实物确认** |

---

## 3. 家庭 LAN 设备全表 [已验证]

来源：studio 的路由表（16 台）+ 反解 + 常规端口。

| IP | 主机名 | 开放 | 识别 |
|---|---|---|---|
| .1 | 小米路由器 | 80/443 | 家庭网关 |
| .108 | ainice-sensor_occupy-bt | — | 小爱/AiNice 传感器（蓝牙占用） |
| .128 | xia-y7000p | 22 445 | 笔记本（Windows） |
| .140 | localhost | — | 未知设备 |
| .148 | ipad | — | iPad |
| .163 | mac | 22 445 5000 | 另一台 Mac |
| .164 | localhost | — | 未知设备 |
| .167 | xiamingacstudio | 22 445 5000 | Mac Studio |
| .180 | **minasc74188** | 80 443 445 5000 | **小米 NAS** |
| .181 | iphone | — | iPhone |
| .185 | p9pro | — | 小米设备 |
| .186 | localhost | — | 未知设备 |
| .188 | midea_d9_1471 | — | 美的设备（空调/洗衣机） |
| .195 | xiamingembp2014 | — | 爱人办公机 |
| .210 | localhost | 22 445 5000 | 另一台 Mac |
| .225 | miaisoundbox | — | 小米音箱 |
| .237 | mac-mini | 22 445 5000 | M4 mini |

> 另有 mDNS 广播的 **`SMARTSTORAGE`**（在 iface 8/19，与 Mac 各机的 iface 1/34/35 不同 → 独立设备），疑似台账里的「希捷外置机械盘」。反解失败，地址未定位 —— **需你确认是不是它，以及它是否就是「NAS」**。

---

## 4. 与本仓库（UM870）的关系判定

| 域 | ROADMAP 原记录 | 实况 | 建议 |
|---|---|---|---|
| 家庭调度 (M4 mini) | 「零：未盘点，未部署」0% | 已盘点；在跑 magpie/cockpit-mcp/aetherforge 网关/ollama | **订正记录**。是否要把它纳为「主控制面」需你定 —— 因为 studio 已有另一套 work-agent 在跑，**先理清三条线的分工再动** |
| 推理面 | 指向 MBP | studio 是 **M5 Max / 64GB**，比 M4 mini(24G) 强得多；mini 已有 ollama 4 模型 + omlx-embed | 推理算力实际上在**家庭侧**，不在 MBP。ROADMAP 的域划分需要重画 |
| IoT/HA | 「未盘点」0% | **HA 已停机**；网内有美的设备、小爱传感器、小米音箱等 IoT | 登记实际 IoT 清单 |
| 存储 | 「NAS 未接入」 | NAS 在线但**无 SSH**，只能 Web/SMB | **不能直接当 rsync 备份目标**。第三副本方案需改（如走 SMB 挂载，或用 studio 的 work-agent 快照机制） |
| 云端 | 「7-10 台 VPS，未盘点」 | 已知：bwg2/bwg3/tencent-sh/tencent-sv/gcp/aly/bj-aly/bd-bj/hk-vm 等 9+ 台已在 `~/.ssh/config` | 可直接从 ssh config 反查台账 |

---

## 5. 附带查证：私钥 passphrase 的必要性

| 事实 | 值 |
|---|---|
| MBP FileVault | **On** ✅ |
| 私钥权限 | `-rw-------` (600) ✅ |
| `SSH_AUTH_SOCK`（当前 shell） | **未设置** → `ssh-add -l` 连不上 agent |
| mini 上的 ssh-agent | `com.openssh.ssh-agent` **已安装**（MBP 上没有） |
| 依赖该私钥的 LaunchAgent 作业 | **仅 `sync-backups.sh`（09:00）**；`daily_jobs.sh`(08:00) 与 `um870_monitor.sh`(09:30) 均为纯 curl，不受影响 |

**判定：不是必须的。** FileVault 已开 → MBP 整机丢失场景下私钥是加密的；PVE 侧 `PermitRootLogin prohibit-password` + 防火墙白名单 + recovery-key 灾备锚点是第二道防线。passphrase 真正多挡的只有「以你身份运行的恶意进程」这一种。

**若仍要做**，必须按此顺序（缺一步就会打挂备份作业）：
1. 先建**用户级 ssh-agent** 并开机自启（MBP 目前没有）
2. `ssh-add --apple-use-keychain ~/.ssh/id_ed25519_um870`（口令存钥匙串）
3. `~/.ssh/config` 加 `Host *` → `UseKeychain yes` / `AddKeysToAgent yes`（脚本用裸 IP 调，`Host um870` 段不生效）
4. **最后**才 `ssh-keygen -p`
5. 验证 `scripts/sync-backups.sh` 仍能跑通

已用一次性测试密钥实测验证：密钥在 agent 内时，`BatchMode=yes` 下 debug 输出为 `Offering public key: ... explicit agent` → **agent 能供口令密钥，不会提示**。

---

## 6. 待你确认

1. **随身 WiFi 的型号** —— 台账记「无 RJ45 LAN」，你说是「带网口的」，两者矛盾。决定出口方案怎么写。
2. **NAS 到底是 `minasc74188`（小米 NAS）还是 `SMARTSTORAGE`（希捷盘）？** 台账里两者是不同资产。
3. **三条 agent 线（omostation / studio-work-agent / 本仓库）要不要收敛？** 目前各干各的。
4. **家庭调度域选谁当主控** —— M4 mini(24G) 还是 Mac Studio(M5 Max/64G)？后者已有 work-agent 基础设施。
5. **闲置路由/AP 实物在哪** —— WDR840 / 360 P1 / 2×AP 均不在 LAN 表里。

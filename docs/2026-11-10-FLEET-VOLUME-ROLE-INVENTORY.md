# 全舰队 · 外置卷角色盘点与收敛方案

> ⚠ **实测日**：2026-11-10 14:2x~14:4x（mini 侧只读 + 三机远端只读）
> ⚠ **触发**：用户「这台机器未来还是可能会使用 Model 盘，Lex 会给别的盘使用；studio 的盘也已经同样的处理了，未来会做一个收敛」
> ⚠ **性质**：⚠ 第一遍**只读**（⚠ 14:2x~14:4x）；⚠ **14:47 起按用户裁决执行了「原地改卷名」**（⚠ 详见 §2.1）⇒ ⇒ **内容没有搬迁**（⚠ 759,099 个文件逐项核对），⚠ **但路径变了**（⚠ ⇒ ⇒ 活依赖必须跟着改）。
> ⚠ **关联**：[AGENTS.md 契约表（已同步订正）](../AGENTS.md) · ⚠ [存储布局登记](STORAGE_LAYOUT.md) · ⚠ [治理方案 §11.16](2026-11-08-STUDIO-FLEET-GOVERNANCE-PLAN.md) · ⚠ fleet-ops `inventory/hosts.toml`

---

## 0. 一句话结论

⚠⚠⚥ **舰队现在的卷，靠【名字】互相指认，而名字已经【不再是身份】** —— ⚠ 同名不同物**同时存在**（mini 与 MBP 各有一块 `/Volumes/Model`，⚠ 但一块是 1.0 TB USB SSD、一块是 2 TB PCIe）⇒ ⇒ **「Lex 腾给别的盘」这件事的前提不是「腾空间」，而是「先把依赖清单清干净」**（⚠ 见 §3）。

---

## 1. 现状：四台机的外置卷实况

### 1.1 mini（control-01 · 本机）

| 卷 | 身份 | 内容 | 状态 |
|---|---|---|---|
| `/Volumes/Model` | ⚠ APFS · **USB** · **1.0 TB** · **SSD** · UUID `9AD4869E-03A0-4B0D-AE0E-FCFB81F5D739` | `models/` **26 G**（Qwen3-14B-4bit · Qwen3.8-27B-Splash）· `mini-retained-20261019/` ⚠ **实测 0 B** · ⚠ **没有 `LMStudio/`** | ✅ 在挂载 |
| `/Volumes/Lex` | ⚠ APFS · **USB** · **2.0 TB** · **SSD** · UUID `69B4517B-C234-404A-B774-2D693E87EB33` | `omlx-weights/` **116 G**（⚠ **mini 推理权重的唯一副本**）· `magpie-webdav/` **19 G**（⚠ **活依赖**）· `rsrs/` 4.9 M（⚠ 含 `credentials.txt`）· `magpie-config-archive-20261031.tar.gz` 1.0 G · `DockerDesktop/` 9.9 M（⚠ 空壳） | ✅ 在挂载（⚠ **2026-11-10 14:2x 实况**）· ⚠⚠⚥ **⚠ 2026-11-12 21:3x：⚠ 这块盘（⚠ 改名后叫 `/Volumes/Data`）已【不在系统视野里】**（⚠ 2026-11-11 硬件换代后没接上新机 ⇒ ⇒ **116 G 推理权重此刻不可用且无备份** ⇒ ⇒ 见[第 1 步实施账](2026-11-12-VOLUME-ROLE-CONVERGENCE-STEP1.md) §4） |

### 1.2 MBP（infer-01）

| 卷 | 身份 | 内容 | 状态 |
|---|---|---|---|
| `/Volumes/Model` | ⚠ **Lexar NM1090 PRO 2 TB · PCIe** · 容器 `disk7` | `LMStudio/`（✅ 39 项，⚠ **可读**）· `Backup/` · `DockerDesktop/` · `hf-cache/` · `_non-lmstudio/` | ✅ 在挂载（⚠ 1.9 Ti 用了 **89%**） |
| `/Volumes/MODEL-STORE` | ⚠ 1.9 Ti | ⚠ `macmini-lex-backup/`（**125 G**）· `pinokio/`（**264 G**）· `rsrs/` 2.2 M | ✅ 在挂载 |
| `/Volumes/USBDISPLAY` | ⚠ 磁盘映像 | — | ✅ 在挂载 |

⚠⚠⚥ **MBP 上有 2821 条软链指向 `/Volumes`**（⚠ 而 mini 上只有 30 条）⇒ ⇒ **MBP 的本地能力对卷的依赖面比 mini 大一个量级**。

### 1.3 studio-01 / unit-studio-01

| 机 | 外置卷 | 状态（2026-11-10 14:2x） |
|---|---|---|
| **studio-01** | ⚠ `SHAREDMODEL`（1.9 T）· `MOVESPEED`（1.9 T）· `SHAREDWORK`（2 TB） | ⚠ **全部未挂载**（⚠ `/Volumes` 只有 `Macintosh HD` ＋ `Recovery`）⇒ ⇒ ⚠ **daemon plist 里的 `/Volumes/SHAREDMODEL/lmstudio` 现在读不到** ⇒ ⇒ omlx 跳过它（⚠ 启动日志实录 `PermissionError (Operation not permitted)`）⇒ ⇒ **omlx 仍正常起**（⚠ 内置模型 87 G 够用） |
| **unit-studio-01** | ⚠ `Model`（My Passport 1 TB） | ⚠ **今天 06:27 还在挂载**（⚠ 实测 `ls -1 /Volumes` 有 `Model`）⇒ ⇒ **14:2x 已不在** ⇒ ⇒ ⚠ **盘被拔了/掉电了** ⇒ ⇒ ⚠ 内置模型 70 G ⇒ ⇒ 推理链不断 |

⚠ **两块盘同时不在** ⇒ ⇒ ⚠ **「外置卷 unplugged」是一个正在发生的常态**，⚠ 而**服务却假设它在**（⚠ 见 §3 D5/D6）。

---

## 1.5 ⚠ 实施账：2026-11-10 14:47 的卷改名（⚠ 用户拍板「原地改卷名, 内容不动」）

| 项 | 结果 |
|---|---|
| ⚠ **卷** | ⚠ `/Volumes/Lex` ⇒ **`/Volumes/Data`**（⚠ `diskutil rename` 实测输出：`Volume on disk5s1 renamed to Data`） |
| ⚠ **身份** | ⚠ **UUID 不变**：`69B4517B-C234-404A-B774-2D693E87EB33`（⚠ APFS · USB · 2.0 TB · SSD） |
| ⚠ **数据** | ⚠ **逐项相同**：⚠ 改名前 **4 个顶层项 / 759,099 文件 / 19,540,128 KB** ⇒ ⇒ 改名后**同数** |
| ⚠ **活依赖** | ⚠ 只有 **1 条**：`~/.local/share/magpie-webdav` ⇒ ⇒ 已原子改指 `/Volumes/Data/magpie-webdav` |
| ⚠ **服务复验** | ⚠ rclone 在听 `100.64.110.118:8090` · ⚠ PROPFIND ⇒ **401**（在应答）· ⚠ 日志 14:48:06 `WebDav Server started` |
| ⚠ **配置侧** | ⚠ `~/.config/omlxc/config.toml` 的权重 placement 已改指 `/Volumes/Data/omlx-weights`（⚠ 备份 `config.toml.bak-20261110-rename`）⇒ ⇒ omlxc 已带新配置重启（⚠ 14:49:19） |
| ⚠ **脚本侧** | ⚠ `local-ops` 5 处写死卷名的引用已改（⚠ `lms-resident` · `omlx-ensure-loop.sh` · `mini-disks` · `aictl` · `README.md`）⇒ ⇒ **commit `9d807fa` 已推** |
| ⚠ **台账侧** | ⚠ AGENTS.md 契约表：⚠ `/Volumes/Lex` 行改为**「本机存在＝否」**（⚠ 保留是为了让正文里的历史叙述仍有归属）⚠ **并新增 `/Volumes/Data` 行**（⚠ 存在＝是）⇒ ⇒ **契约测试绿** |
| ⚠ **回退** | ⚠ `diskutil rename /Volumes/Data Lex` ＋ 软链改回 `/Volumes/Lex/magpie-webdav` ＋ `launchctl bootout/bootstrap gui/$(id -u)/com.local.magpie-webdav` |

⚠⚠⚥ **⚠ 一条【与本次改名无关】的旧账**：`~/.config/omlxc/config.toml` 里那个 `disabled.vision-nemotron-omini.path`
⚠ 指向 `nemotron-3-nano-omni-30b-a3b-reasoning-gguf` ⇒ ⚠ **该目录在改名前后都不存在**（⚠ `lmstudio-community` 下只有 gemma/Qwen 那几个）⇒ ⇒ **不是改名造成的**，⚠ 但它是**一条本就断的 placement** ⇒ ⇒ 记在 §5。

## 2. 角色表（收敛目标）

⚠ **核心主张**：**卷名 ≠ 身份，UUID 才是；路径写死 ≠ 可维护，角色才可维护。**

| ⚠ 角色 | ⚠ 身份（UUID / 物理盘） | mini | MBP | studio-01 | ⚠ 谁在用 |
|---|---|---|---|---|---|
| **models**（模型主库） | ⚠ `9AD4869E…`（mini 1 TB USB SSD）· `7B762734…`（studio SHAREDMODEL）· MBP 的 PCIe 盘 | `/Volumes/Model` | `/Volumes/Model` | `/Volumes/SHAREDMODEL` | ⚠ omlx · omlxc · LM Studio |
| **cold**（冷仓） | ⚠ `8715B96B…`（studio MOVESPEED） | — | `/Volumes/MODEL-STORE`（⚠ 混着 pinokio 264 G ＋ lex 备份 125 G ⇒ ⚠ **角色不纯**） | `/Volumes/MOVESPEED` | ⚠ 冷模型 · pinokio |
| **webdav**（对外 WebDAV 根） | ⚠ `69B4517B…`（⚠ **14:47 已由 `Lex` 改名 `Data`** ⇒ ⇒ **名字腾出来了**） | `/Volumes/Data` | — | — | ⚠ rclone serve webdav |
| **store**（杂项/资料） | ⚠ studio SHAREDWORK | — | — | `/Volumes/SHAREDWORK` | ⚠ — |

⚠⚠⚥ **⚠ 还要加一条「角色 ↔ 物理盘」的迁移账** —— ⚠ **今天 06:27，unit-studio-01 上挂着的 `/Volumes/Model`，内容与 mini 那块同构**（⚠ 同样的 `INDEX.md` ＋ `mini-retained-20261019` ＋ `models`；⚠ 而 mini 那块的 INDEX 标题是「**mini 外置盘索引**」）⇒ ⇒ **同一块物理盘被拿到另一台机上用了**（⚠ 两台机的 `hostname` 已核对：**unit-studio-01 ≠ Mac-mini**）⇒ ⇒ **角色表不能只记「哪个角色在哪台机」，还要记「这个角色现在挂在哪块物理盘上、这周挂过哪几台机」** ⇒ ⇒ **这正是 UUID 身份要解决的问题**。

⚠⚠⚥ **这张表今天【不成立】的三处**（⇒ ⇒ 收敛要做的正是这三处）：
1. ⚠ ✅ **`webdav` 角色已不叫 `Lex`**（⚠ 14:47 原地改名为 **`Data`** ⇒ ⇒ **`Lex` 这个名字已经腾给别的盘** ⇒ ⇒ ⚠ 而 `webdav` 角色仍在同一块盘上（⚠ ⚠ **它同时还兼着 `weights` 角色** ⇒ ⇒ 这正是第 3 步要拆的「一个卷两个角色」）；
2. ⚠ **`cold` 角色里混着 pinokio ＋ lex 备份**（⚠ `MODEL-STORE` 是个杂物间）⇒ ⇒ **角色不纯**；
3. ⚠ **`models` 角色在不同机上是不同的盘、不同的内容**（⚠ mini 26 G / MBP 1.9 T 89% / studio SHAREDMODEL 未挂载）⇒ ⇒ **同名不同物**。

---

## 3. 依赖清单（⚠ 逐条：谁依赖 · 断了会怎样 · 怎么处理）

| # | ⚠ 依赖 | ⚠ 位置 | ⚠ 活的？ | ⚠ 断了会怎样 | ⚠ 处置建议 |
|---|---|---|---|---|---|
| **D1** | ⚠ **WebDAV 数据根** | ⚠ mini `~/.local/share/magpie-webdav` → `/Volumes/Data/magpie-webdav`（**19 G**）· ⚠ **✅ 14:47 已改指并复验** | ✅ **活**（⚠ rclone PID 4460 在听 `100.64.110.118:8090` · ⚠ PROPFIND ⇒ 401） | ⚠ Lex 改名/搬走 ⇒ **软链断** ⇒ ⚠ rclone 的根变空 ⇒ ⚠ WebDAV 变成「在应答但没数据」 | ⚠ **改软链即可，不必改 plist**（⚠ plist 只写 `~/.local/share/magpie-webdav`）⇒ ⇒ **这是 Lex 改名时唯一必须改的活依赖** |
| **D2** | ⚠ **omlx 权重 116 G** | ⚠ mini `/Volumes/Data/omlx-weights/lmstudio`（⚠ `~/.config/omlxc/config.toml` 注明「**未迁移**」· ⚠ **✅ 14:47 已改指**） | ✅ **活**（⚠ 这是 mini 推理权重的**唯一副本**） | ⚠ 腾空 Lex ⇒ ⚠ **mini 本地推理能力直接消失** | ⚠ **必须先有新家**（⚠ Model 盘 / 内置盘 / 新盘）⚠ ⇒ ⇒ **这是「Lex 腾给别的盘」的硬前置** |
| **D3** | ⚠ **omlx-ensure-loop 的 Lex 守卫** | ⚠ `local-ops/bin/omlx-ensure-loop.sh:96` | ⚠ **休眠代码**（⚠ 进程不在、⚠ 日志文件不存在）· ⚠ **✅ 14:47 已改指** | ⚠ 若将来启用 ⇒ ⚠ **`/Volumes/Lex` 不在 ⇒ 整轮 tick 跳过** ⇒ ⇒ **omlx 监管静默失效**（⚠ 不报错） | ⚠ **改守卫的判据**（⚠ 按角色/UUID 而不是卷名）⇒ ⇒ 属 `local-ops` 仓，⚠ 跨仓实现先进入目标仓 |
| **D4** | ⚠ **omostation-omlxc 的 30 条 git 跟踪软链** | ⚠ `~/ws-respire-keepalive-20261107/.subtrees/omlxc/models-active/**` → `/Volumes/Model/LMStudio/**` | ⚠ **在 MBP 成立；在 mini 上 30/30 全断** | ⚠ mini 上 omlxc 的 active 模型集**现在就是空的** | ⚠⚠⚥ **绝对路径软链跨机必漂** ⇒ ⇒ **要么改相对路径，要么改成按角色解析**（⚠ 属 `omostation-omlxc` 仓 · ⚠ HEAD `f46d0f6`） |
| **D5** | ⚠ **studio-01 daemon 的模型目录** | ⚠ `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` 的 `--model-dir` 含 `/Volumes/SHAREDMODEL/lmstudio` | ⚠ **警告级**（⚠ 卷未挂载 ⇒ omlx 跳过它 ⇒ **仍正常起**） | ⚠ 不致命（⚠ 内置 87 G 兜底）⇒ ⚠ 但**模型面少一块** | ⚠ **可留**（⚠ 提示：⚠ 挂载与否都会写 `PermissionError` ⇒ ⇒ 建议**改成按角色解析**，⚠ 卷不在时就不列进 `--model-dir`） |
| **D6** | ⚠ **unit-studio-01 的 `Model` 盘** | ⚠ `/Volumes/Model` | ⚠ **已 unplugged**（⚠ ⚠ **06:27 还挂载** · ⚠ ⚠ **14:2x 没了** ⇒ ⇒ **同一天里掉了一次**） | ⚠ 不断（⚠ unit-studio-01 内置模型 70 G 兜底） | ⚠ **无需处置**，⚠ 但**要记住：外置卷会掉，服务必须能在没有它的情况下活**（⚠ 这条今天**实测发生过一次**） |
| **D7** | ⚠ **dotfiles 采集脚本** | ⚠ `dotfiles/menubar/parts/model-fleet-collect.sh:21` → `VOLUME="/Volumes/Model"` | ⚠ 采集面 | ⚠ **跨机同名不同物** ⇒ ⚠ 在 mini 上它读的是 1 TB SSD、⚠ 在 MBP 上读的是 2 TB PCIe | ⚠ 改成**按角色解析**（⚠ 仓内已有先例：`dotfiles/bin/fleet_endpoint.py`「端点地址的唯一派生口」） |
| **D8** | ⚠ **AGENTS.md 契约表两条** | ⚠ `/Volumes/Model`（曾写「mini 上不存在」）· `/Volumes/Lex` | ⚠ **契约面** | ⚠ ⚠ **契约测试已经红了**（⚠ 实测：「声明 mini 上不存在，实际存在」） | ✅ **本轮已订正**（⚠ 三行）⇒ ⇒ **契约测试回绿** |
| **D9** | ⚠ **Lex 上的凭据与散物** | ⚠ `rsrs/credentials.txt` · `magpie-config-archive-20261031.tar.gz`（1.0 G）· `DockerDesktop/Docker.raw`（9.9 M） | ⚠ — | ⚠ ⚠ **凭据躺在可拔的 USB 卷上**（⚠ 与 `.secrets` 纪律不一致） | ⚠ **归位**：⚠ 凭据回 `~/.secrets` 或 `.config`（⚠ 600）· ⚠ 归档移出卷根 · ⚠ 空壳 Docker 目录可删（⚠ ⚠ **但 MBP 同名目录是 125 G 真镜像盘** ⇒ ⇒ **同名不同物，删前先认 UUID**） |
| **D10** | ⚠ **`mini-retained-20261019` 与 `docker-desktop-mini-20261019`** | ⚠ mini `/Volumes/Model/` | ⚠ ⚠ **与文档对不上** | ⚠ ⚠ §5.78 记的「保留库 82.6 GB（ollama 43 + lmstudio 40）」**实测 0 B**；⚠ `docker-desktop-mini-20261019` **不存在** ⇒ ⇒ **文档在说谎** | ⚠ **订正文档**（⚠ 或确认那 82.6 G 已被有意销毁 ⇒ ⇒ 但**不许默认「没了就没事」** ⇒ ⇒ 需你确认） |

---

## 4. 收敛方案（⚠ 三步 · 每步都可回退）

### 第 0 步（**本轮已完成**）：把「文档与实物对不上」订正

- ⚠ ✅ AGENTS.md 契约表三行已订正（⚠ `/Volumes/Model` · `/Volumes/Lex` · `/Volumes/Model/LMStudio/**`）⇒ ⇒ **契约测试从红转绿**
- ⚠ ✅ fleet-ops 台账已补（⚠ 上一波已推）
- ⚠ ⚠ **待办**：§5.78 的「保留库 82.6 G」与 `mini-retained-20261019`（⚠ 实测 0 B）需要你确认是「有意销毁」还是「丢了」

### 第 1 步：**角色化**（⚠ 不动数据，只改「引用怎么写」）

- ⚠ ✅ **声明角色表已立**：⚠ ⚠⚥ **⚠ 2026-11-10 第 1 步收敛后已换落点** —— ⚠ 原写「仓内 `config/volumes.json`」，
  ⚠ **该文件已于 2026-11-10 删除**（⚠ 【第二真源】的温床）⇒ ⇒ **声明面唯一归 fleet-ops**
  （⚠ 真源 = `inventory/hosts.toml` 的 `[[volume]]` 段 ⇒ ⇒ 投影 `generated/volumes.json`）
  ⇒ ⇒ 见[第 1 步实施账](2026-11-12-VOLUME-ROLE-CONVERGENCE-STEP1.md)。
- ⚠ ✅ **机检已立**：⚠ `scripts/volume_role_audit.py`（⚠ **按 UUID 归口** ⇒ ⇒ **改名没改声明会判红**）＋ `tests/test_volume_role_audit.py`（⚠ **25 项合同测试** · ⚠ 2026-11-12 起真正 hermetic）
- ⚠ **解析口**：⚠ 原方案沿用 `dotfiles/bin/fleet_endpoint.py` 先例落 `dotfiles`；⚠⚠ **2026-11-14 已裁决改落 `fleet-ops`**（⚠ `tools/volume_resolve.py` · ⚠ 台账与解析口同仓同版本）⇒ ⇒ 各机脚本一律 `$(fleet_volume models)` ⇒ ⇒ **不再写死 `/Volumes/<卷名>/**`**
- ⚠ **落点仓（⚠ 2026-11-14 已收口）**：`fleet-ops`（⚠ 解析口 + 台账真源）· ⚠ `local-ops`（⚠ D3 守卫等 4 脚本已全部经 `bin/fleet-volume` 按角色解析 · ⚠ 未提交）· ⚠ `omostation-omlxc`（⚠ D4 重建脚本 `scripts/rebuild-model-links.py` 已写 · ⚠ 留本地）· ⚠ 本仓（⚠ `config/studio.json` 两处已补 `volume_role` 声明 · ⚠ 台账已补登 `studio-01-models`）
- ⚠ ⚠ **各机脚本【最终应向角色表要路径】，而不是各写各的** —— ⚠ `dotfiles/bin/fleet_endpoint.py` 已经是这个先例（⚠ 「端点地址的唯一派生口」）⇒ ⇒ **卷地址也该有唯一派生口** ⇒ ⇒ ⚠ 本仓的 `scripts/volume_role_audit.py` 已经能回答「这个角色在这台机上挂哪儿」

### 第 2 步：**腾 Lex**（⚠ 顺序不可颠倒）

1. ⚠ **先给 D2 的 116 G 找新家**（⚠ 唯一副本 ⇒ ⇒ 必须先落位再校验，⚠ **不能先删后补**）
2. ⚠ ⚠ **校验**：⚠ 目标与源**逐目录 sha256 或文件数＋字节数比对**（⚠ ⚠ **不许用 `du` 当校验** ⇒ ⇒ `du` 只给占用，给不出内容等价）
3. ⚠ **D1 的软链改指**（⚠ `~/.local/share/magpie-webdav` ⇒ 指向新路径）⇒ ⇒ **验证 WebDAV 真的还在应答且能读到目录**
4. ⚠ **D9 的凭据与散物归位**
5. ⚠ **最后才改卷名**（⚠ `diskutil rename`）⇒ ⇒ 改完立刻全量复验（⚠ ⛔ 顺序反了 ⇒ ⇒ D1/D2 会断）

### 第 3 步：**收敛成「一个角色一个卷」**

- ⚠ `cold` 角色拆干净（⚠ `MODEL-STORE` 里 pinokio 264 G ＋ lex 备份 125 G ⇒ ⇒ **一个卷两个角色** ⇒ ⇒ 要么分卷，要么明确认它是杂物间并写进角色表）
- ⚠ ⚠ **`models` 角色统一**：⚠ mini 26 G / MBP 89% 满 / studio 未挂载 ⇒ ⇒ **同名不同物 ⇒ ⇒ 要么统一到一块，要么在角色表里显式承认「按机不同」**

---

## 5. 边界与风险

- ⚠⚠⚥ **本轮零写动作** —— ⚠ **没有搬迁、没有改名、没有改任何软链、没有动任何 plist**；⚠ 真机状态与 14:2x 实测一致。
- ⚠⚠⚥ **腾 Lex 的硬前置是 D2（116 G 唯一副本）** —— ⚠ **备份不覆盖**：⚠ MBP 的 `/Volumes/MODEL-STORE/macmini-lex-backup` 里**没有 `omlx-weights`**，⚠ 且其 `magpie-webdav` 是 **38 G 的旧快照**（⚠ mini 侧现 19 G）⇒ ⇒ **「先删后补」会丢 116 G**。
- ⚠⚠⚥ **跨机同名不同物** —— ⚠ `/Volumes/Model`（mini 1 TB SSD vs MBP 2 TB PCIe）· `/Volumes/DockerDesktop`（mini 9.9 M 空壳 vs MBP 125 G 真镜像）· ⚠ **删任何东西之前先认 UUID**。
- ⚠ **卷会掉** —— ⚠ 今天 unit-studio-01 的 Model 盘从「在」变「不在」，⚠ studio-01 的三块盘**现在都不在** ⇒ ⇒ **任何服务都不能假设卷在** ⇒ ⇒ 这条与 A-D29（USB 挂死）是同一类风险的两端（⚠ 挂死 / 掉线）。
- ⚠ **`rsrs/credentials.txt` 躺在可拔卷上** —— ⚠ 凭据纪律问题，⚠ 与卷整理一并处理。
- ⚠ **一条与改名无关的旧断链** —— ⚠ `~/.config/omlxc/config.toml` 的 `disabled.vision-nemotron-omini.path` 指向的 `nemotron-3-nano-omni-30b-a3b-reasoning-gguf` **改名前后都不存在**（⚠ `lmstudio-community` 下只有 gemma/Qwen 那几个）⇒ ⇒ **它是【本来就断】的 placement**，⚠ 与卷改名无关（⚠ 但仍该处置）。
- ⚠⚠⚥ **本清单是 2026-11-10 14:2x 的快照** —— ⚠ **卷的插拔状态随时会变** ⇒ ⇒ **动手前重新核一遍**（⚠ 尤其 D1/D2）。

---

## 6. 需要你定的三件事

| # | ⚠ 决定 | ⚠ 为什么必须你定 |
|---|---|---|
| **Q1** | ⚠ **Lex 腾空的方向**：⚠ 原地改卷名 / 内容迁到 Model / 等新盘 / 先只出清单 | ⚠ **取决于 D2 的 116 G 新家**（⚠ 只能放 Model 1 TB 或新盘）⇒ ⇒ ⚠ 也取决于你「Lex 给别的盘用」的具体含义（⚠ 是**腾名字**还是**腾整盘**） |
| **Q2** | ⚠ **要不要做机检探针**（⚠ `scripts/volume_role_audit.py` ＋ 合同测试）⇒ ⇒ 让「卷角色与依赖」以后能被机器核对 | ⚠ 这是「收敛」能不能落地的分界：⚠ 没有机检 ⇒ ⇒ 收敛只存在于文档里（⚠ 下一个插拔周期又会漂） |
| **Q3** | ⚠ **`mini-retained-20261019` 的 82.6 G**：⚠ **有意销毁** 还是 **丢了** | ⚠ ⚠ 文档记着 82.6 G，⚠ 实测 **0 B** ⇒ ⇒ **不许默认「没了就没事」** |

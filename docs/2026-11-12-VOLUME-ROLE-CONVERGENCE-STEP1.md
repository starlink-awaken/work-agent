# 卷角色收敛 · 第 1 步实施账（跨两仓 · 2026-11-10 → 2026-11-12）

> ⚠ **实测日**：2026-11-12 21:3x–21:5x
> ⚠ **触发**：承接[全舰队 · 外置卷角色盘点与收敛方案](2026-11-10-FLEET-VOLUME-ROLE-INVENTORY.md) §4「第 1 步：角色化」
> ⚠ **性质**：⚠ **声明面与机检两块已跨两仓落地并跑通**；⚠ **本轮零数据写动作**（⚠ 不搬 · 不删 · 不改卷名 · 不改软链 · 不改任何真实配置）
> ⚠ **关联**：[AGENTS.md 契约表](../AGENTS.md) · fleet-ops `inventory/hosts.toml` 的 `[[volume]]` 段 · [盘点与收敛方案](2026-11-10-FLEET-VOLUME-ROLE-INVENTORY.md)

---

## 0. 一句话结论

⚠⚠⚥ **第 1 步的「声明面 ＋ 机检」已落地**（⚠ 台账真源在 fleet-ops ⇒ ⇒ 本仓不再存第二份角色表），
⚠⚠⚥ **但 2026-11-12 21:3x 实测发现：⚠ mini 的 2 TB 权重卷（`/Volumes/Data`）此刻【不在系统视野里】**
⇒ ⇒ **mini 的推理权重（116 G · ⚠ 唯一副本 · ⚠ 无备份）此刻不可用** —— ⚠ 这是当前最高优先级的一条，⚠ 不是文档问题。

---

## 1. 这一轮改了什么（⚠ 跨两个仓）

| 仓 | 文件 | 动作 | 为什么 |
|---|---|---|---|
| `work-agent` | `config/volumes.json` | **删除** | ⚠ 它是【第二真源】的温床（⚠ 卷名会漂 ⇒ ⇒ 两份各说各话）⇒ ⇒ 声明面唯一归 fleet-ops |
| `work-agent` | `scripts/volume_role_audit.py` | 改 | ⚠ 声明面改读 fleet-ops 投影 `generated/volumes.json`；⚠ 加「本机口径」（⚠ 只判本机那几条） |
| `work-agent` | `tests/test_volume_role_audit.py` | 改 | ⚠ 夹具换成 fleet-ops 投影形状；⚠ **并修掉 hermetic 契约破裂**（⚠ 见 §3） |
| `work-agent` | `AGENTS.md` | 改 | ⚠ 契约表那一行同步（⚠ 声明面归 fleet-ops ＋ 本机口径） |
| `fleet-ops` | `inventory/hosts.toml` | 改 | ⚠ 新增 `[[volume]]` 台账段（⚠ 5 条卷登记 ＋ 依赖面 `deps`） |
| `fleet-ops` | `tools/volume_resolve.py` | **新增** | ⚠ **卷角色的唯一解析口**（⚠ 角色 → 挂载点 · ⚠ 三种结局三个退出码 0/2/3） |
| `fleet-ops` | `tools/inventory_gen.py` · `tools/fleetlib.py` | 改 | ⚠ 台账 → 投影（⚠ `generated/volumes.json` ＋ `generated/VOLUMES.md`） |
| `fleet-ops` | `tests/test_volume_resolve.py` | **新增** | ⚠ 解析口的合同测试 |
| `fleet-ops` | `tests/test_inventory.py` | 改 | ⚠ 期望值过期（⚠ 见 §4） |

---

## 2. ⚠⚠⚥ 订正一处「文档说谎」

⚠ **原话**（⚠ `scripts/volume_role_audit.py` 的模块说明）：
「投影 `generated/volumes.json`（⚠ 由 `tools/inventory_gen.py` 生成 ⇒ ⇒ **CI 保证与真源同步**）」

⚠⚠⚥ **2026-11-12 核：不实** —— ⚠ 同步那道闸**在 fleet-ops 仓自己**（⚠ `tools/inventory_gen.py --check`
⇒ ⇒ 不同步就退 1）⇒ ⇒ **本仓 `.github/workflows/project-check.yml` 上没有这条闸**
（⚠ CI 上没有 fleet-ops 仓 ⇒ ⇒ 这一面在**本仓 CI 上【不可判】**）⇒ ⇒ 已按实情改写。

⚠ **教训**：⚠ **「谁在保证」必须写清是哪台机器的哪道闸** —— ⚠ 否则跨仓的分工会被读成「本仓 CI 管了」。

---

## 3. ⚠⚠⚥ 修掉一处「hermetic 契约破裂」

⚠ **现象**：⚠ `tests/test_volume_role_audit.py` 里那条「UUID 与挂载点都对 ⇒ 绿」的用例，
⚠ 2026-11-12 在本机变红（⚠ 期望 `aligned` · ⚠ 实得 `unjudgeable`）。

⚠ **根因**（⚠ 不是实现错 · ⚠ 是**夹具**错）：
⚠ 上一版把夹具的 `deps` 指向了**真机路径**（⚠ `~/.local/share/magpie-webdav` ·
⚠ `~/.config/omlxc/config.toml` · ⚠ `/Volumes/Model/models`）
⇒ ⇒ **用例结果随「本机那两块盘挂没挂」变** —— ⚠ 而模块头自己写着
「⚠ hermetic：⚠ 不连任何机器 · ⚠ 不碰任何真实卷 · ⚠ 不读真台账」⇒ ⇒ **契约破了**。
⚠ 2026-11-12 21:3x 真机 `diskutil list external physical` 只认出 1.0 TB 那块 ⇒ ⇒ `/Volumes/Data` 读不到
⇒ ⇒ 依赖面判 `unjudgeable` ⇒ ⇒ 整条用例变红。

⚠ **修法**：⚠ **整套夹具搬进临时目录** —— ⚠ 卷、软链、配置文件**全是假的**
（⚠ 与仓内 `DependencyFaceContract` 那一组既有做法同口径）⇒ ⇒ **两条断言都不再依赖真机状态**。

⚠ **复验**：⚠ `HOME=$(mktemp -d) python3 -B -m unittest discover -s tests -p test_volume_role_audit.py`
⇒ ⇒ **25 项全绿**（⚠ 空 HOME 下同样全绿 ⇒ ⇒ hermetic 成立）。

---

## 4. ⚠⚠⚥ 2026-11-12 实测新事实：⚠ mini 的 2 TB 权重卷此刻不在线

### 4.1 实测

| 读数 | 值 |
|---|---|
| `diskutil list external physical` | ⚠ **只有 `disk6`（1.0 TB）** ⇒ ⇒ **2 TB 盘不在系统视野里** |
| `/Volumes/` 实际内容 | ⚠ `Model/` · `Recovery/` · `Macintosh HD` ⇒ ⇒ **没有 `Data`** |
| `diskutil info /Volumes/Data` | ⚠ **读不到** |
| 本机 en0 | ⚠ `192.168.31.184`（⚠ 与 fleet-ops 台账 `control-01.lan_ip` 一致） |
| 本机型号/内存 | ⚠ `Mac18,5` · ⚠ 16 GB（⚠ 对应台账记的「Mac mini M6/16G」） |

### 4.2 ⚠⚠⚥ 为什么（⚠ 与 2026-11-11 硬件换代对上了）

⚠ fleet-ops 台账 `control-01.notes` 记：
「⚠ **2026-11-11 硬件换代为 Mac mini M6/16G**（⚠ 角色转工作站），⚠ DHCP 租约变更 ⇒ en0 实测 192.168.31.184」
⇒ ⇒ **换机那天那块 2 TB 盘没有跟着接上新机**（⚠ 或接了但系统没认出）
⇒ ⇒ 旧机上的「`/Volumes/Data` 在挂」这条事实**在换代后就不再成立**。

### 4.3 ⚠⚠⚥ 影响（⚠ 按严重度排）

1. ⚠ **mini 的推理权重不可用** —— ⚠ `omlx-weights/` **116 G** 在那块盘上
   ⇒ ⇒ `~/.config/omlxc/config.toml` 仍指向 `/Volumes/Data/omlx-weights`
   ⇒ ⇒ **任何要加载权重的服务此刻会失败**（⚠ 读不到 ≠ 坏了）。
2. ⚠ ⚠ **无备份** —— ⚠ MBP 的 `/Volumes/MODEL-STORE/macmini-lex-backup` 里**没有 `omlx-weights`**
   ⇒ ⇒ ⚠ **这块盘不见了 = 116 G 唯一副本失踪**（⚠ 见[盘点与收敛方案](2026-11-10-FLEET-VOLUME-ROLE-INVENTORY.md) §5）。
3. ⚠ WebDAV 数据根不可达 —— ⚠ `~/.local/share/magpie-webdav` 软链指向 `/Volumes/Data/magpie-webdav`（**19 G**）。
4. ⚠ 机检读数 —— ⚠ `scripts/volume_role_audit.py` 对它判 **`unjudgeable`**（⚠ 读不到 ≠ 坏了）⇒ ⇒ **不是「坏了」，是「不在线」**。

### 4.4 ⚠ 需要你定的一件事

⚠ **那块 2 TB 盘现在在哪**？⚠ 三种可能 ⇒ ⇒ **处置完全不同**：
⚠ ① 还插在**旧机**上（⚠ 旧机是否还开机？⚠ 是否已被重装/重配？）
⚠ ② 插在**新机**上但**没认出来**（⚠ ⇒ 要看供电/线缆/AppleAPFSMedia 兼容性）
⚠ ③ **不在场**（⚠ ⇒ ⚠ 116 G 唯一副本失踪 ⇒ ⇒ ⚠ 这是最高级别事故）

⚠⚠ **2026-11-14 你已裁决**：⚠ **盘已挪到别处（你手里），后面直接挂给 Studio** ⇒
⇒ §4.3 的「最高级别事故」情形**解除**（⚠ 不是失踪，是**有主的挪动**）。
⚠⚠⚥ 但**两条风险在挂上前不解除**：① 116 G 仍是**唯一副本**（⚠ 挂上 studio 并校验前，无备份状态不变）；
② 挂上 studio 后 role/deps 要重估（⚠ 台账已记：见 fleet-ops `control-01-weights` 的 note 2026-11-14 段）。
⚠ 挂上后的动作清单：studio 侧按 **UUID 69B4517B…** 认身份（⚠ 不认卷名）⇒ 台账迁条目到 studio-01 ⇒ ⇒ 校验 116 G ⇒ ⇒ 备份落地。

---

## 5. ⚠ 边界（⚠ 这一轮**没做**什么）

- ⚠ **零数据写动作** —— ⚠ 没搬数据、没删东西、没改卷名、没改软链、没改任何真实配置。
- ⚠ **没碰第 2 步（腾 Lex）** —— ⚠ 前置（116 G 落位）**至今不成立**（⚠ 见 §4.3）。
- ⚠ **没改各机脚本的写死卷名** —— ⚠ `local-ops` 的 D3 守卫、⚠ `omostation-omlxc` 的 D4 软链、
  ⚠ 本仓 `config/studio.json` 的两处仍写死卷名 ⇒ ⇒ **第 1 步尚未收口**（⚠ 见 §6）。
- ⚠ **没解析口落点的分歧** —— ⚠ 原方案写「解析口落 `dotfiles/bin/`」（⚠ 沿用 `fleet_endpoint.py` 先例），
  ⚠ 实际实现落在 **`fleet-ops/tools/volume_resolve.py`** ⇒ ⇒ **两处口径需要你拍板**（⚠ 别再出现两套解析口）。

---

## 6. ⚠ 下一步（⚠ 按可执行性排序）

| # | 事项 | 阻塞在 |
|---|---|---|
| 1 | ⚠ **§4.4 那块 2 TB 盘的去向** | ⚠ ~~你的一句话~~ ⇒ ⇒ **2026-11-14 已裁决**（⚠ 盘已挪离 mini、计划直接挂给 studio · ⚠ 见 §4.4） |
| 2 | ⚠ **解析口落点二选一**（⚠ `dotfiles/bin/` vs ⚠ `fleet-ops/tools/`） | ⚠ ~~你的拍板~~ ⇒ ⇒ **2026-11-14 已裁决**：⚠ **留在 fleet-ops**（⚠ 见 §8.2） |
| 3 | ⚠ **各机脚本改按角色解析**（⚠ D3 守卫 · ⚠ D4 软链 · ⚠ 本仓 `config/studio.json` 两处） | ⚠ ~~需逐仓改动 ＋ 回归~~ ⇒ ⇒ **2026-11-14 已收口**（⚠ 见 §9） |
| 4 | ⚠ 两个仓各自提交（⚠ 跨仓 ⇒ ⇒ **先提 fleet-ops**，⚠ 本仓再引用其投影） | ⚠ 11-13 已提一轮（fleet-ops 15bf76a · 本仓 9404a64/baa7211）；⚠ 11-14 的增量见 §9.4 |

⚠⚠⚥ **顺序不可颠倒**：⚠ 第 2 步「腾 Lex」的前置是 ⚠ **116 G 先落位并校验**
（⚠ 原方案已写明：⚠ 不许先删后补 ⇒ ⇒ 校验必须逐目录 sha256 或文件数＋字节数 ⇒ ⇒ **不许用 `du` 当校验**）。

---

## 7. ⚠ 验证记录（⚠ 2026-11-12 21:3x–22:0x · ⚠ 本轮实跑）

### 7.1 `work-agent` 仓

| 口径 | 结果 |
|---|---|
| ⚠ `python3 scripts/project_check.py`（⚠ CI 第 1 道） | ⚠ **PASSED**（⚠ 61 候选任务 · DAG · 来源 · 文档 · shell 语法） |
| ⚠ `python3.14 -m pytest tests/ -q`（⚠ 全量） | ⚠ **4339 passed · 8 skipped · 168 subtests** |
| ⚠ `python3 -B -m unittest discover -s tests`（⚠ CI 口径） | ⚠ **4341 tests · OK（skipped=8）** |
| ⚠ `python3 -B -m unittest discover -s tests -p test_volume_role_audit.py` | ⚠ **25 项全绿** |
| ⚠ ⚠ 同上 · ⚠ **空 `HOME` 下**（⚠ 验证 hermetic） | ⚠ **25 项全绿**（⚠ ⇒ ⇒ 不再依赖真机状态） |
| ⚠ `plan_coverage_probe.py --fail-on-plan-drift` | ⚠ **EXIT=0** |
| ⚠ `bot_dispatch_probe.py --mode offline --fail-on-registry-drift` | ⚠ **EXIT=0** |
| ⚠ `declaration_drift_sweep.py --list` | ⚠ **EXIT=0** |
| ⚠ `compute_capability_probe.py --omostation-dir /nonexistent … --fail-on-registry-drift` | ⚠ **EXIT=0** |
| ⚠ `goal_vision_probe.py --workspace /nonexistent --fail-on-vision-drift …` | ⚠ **EXIT=0** |
| ⚠ `suite_denominator_audit.py` | ⚠ **EXIT=0** |
| ⚠ ⚠ `model_gateway_probe.py --mode offline --fail-on-config-drift`（⚠ 2026-11-13 改判据后） | ⚠ **EXIT=0**（⚠ 此前是 2）⚠ 死配置仍照实报（⚠ stderr 3 条） |
| ⚠ ⚠ `tests/test_model_gateway_probe.py`（⚠ 2026-11-13 改判据后） | ⚠ **419 项全绿** |
| ⚠ ⚠ 2026-11-13 基线再声明后的全量复验（⚠ `pytest tests/ -q` @3.14） | ⚠ **4339 passed · 8 skipped · 168 subtests** |
| ⚠ ⚠ 同上（⚠ CI 口径 `unittest discover` @3.15） | ⚠ **4341 tests · OK（skipped=8）** |
| ⚠ ⚠ `gate_baseline_audit.py`（⚠ 四面对账） | ⚠ 面② **MATCH 41/41 · 漂 0**（⚠ 面③与 11-05 旧观测对账仍有「新红 3 / 销账 2」⇒ 与本轮改动无关） |

### 7.2 `fleet-ops` 仓（⚠ 跨仓 ⇒ ⇒ 它先动）

| 口径 | 结果 |
|---|---|
| ⚠ `tools/inventory_gen.py --check`（⚠ 清单同步闸） | ⚠ **generated/ 与清单同步**（⚠ 重生成后） |
| ⚠ `python -m unittest discover -s tests` | ⚠ **138 tests · OK** |
| ⚠ `shellcheck tools/watchdog.sh` | ⚠ **OK** |

### 7.3 ⚠ 一条环境注意（⚠ 与本轮改动无关）

⚠ **本机 `python3` 现在解析到 3.15.2**（⚠ `/opt/homebrew/bin/python3`）⚠ 而 **3.14 仍在**
（⚠ `/opt/homebrew/Cellar/python@3.14/3.14.10/bin/python3.14`）⇒ ⇒ ⚠ **3.15 下 `pytest` 收不起来**
（⚠ `tests/test_channel_probe.py` ＋ `tests/test_planning_probe.py` 的 `from scripts import …`
⚠ ⇒ ⇒ `ModuleNotFoundError: No module named 'scripts'`）⇒ ⇒ ⚠ **CI 口径（unittest）在 3.15 下是绿的**
⚠ ⇒ ⇒ ⚠ 本地跑 pytest 请显式用 3.14，或给仓根补一个 `conftest.py`（⚠ 本轮没做 ⇒ ⇒ 记此账）。

---

## 8. ⚠⚠⚥ 两条需要你点头的事

### 8.1 ⚠ `model_gateway_probe` 在这个分支上是红的（⚠ 但**不是我改出来的**）

⚠ **实测**：`python3 scripts/model_gateway_probe.py --mode offline --fail-on-config-drift` ⇒ ⇒ **退出码 2**。
⚠ **对照**：⚠ 在干净 `main`（`abe9767`）的独立 worktree 上跑 ⇒ ⇒ **同样退出码 2** ⇒ ⇒ **既有红**。

⚠ **它红在哪**：⚠ 路由表引用了 **3 个不存在的模型名**
（⚠ `bge-m3-mlx` · ⚠ `ornith-35b` · ⚠ `qwen-3.8-27b`）
⇒ ⇒ **但这 3 条全在 `policies` 块里**（⚠ §5.45 实测该块**无运行时消费方**）⇒ ⇒ **探针自己判定「真红 0 条」**。

⚠⚠⚥ **⚠ 探针里写明了这是【有意为之】**：⚠ 脚本第 1205/1226–1228 行写着
「⚠ 名字确实缺失 ⇒ 声明与实物不一致 ⇒ 仍是 `DRIFT`；⚠ **要你点头**（会改 `--fail-on-config-drift` 的退出码行为）」
⇒ ⇒ ⚠ **所以老王没擅自改** ⇒ ⇒ **这条 CI 步骤在你拍板前会一直红**。

⚠ **三个选项**：
⚠ **A**（推荐）⇒ ⇒ 把「死配置里的悬空引用」从 `DRIFT` 里摘出去 ⇒ ⇒ 归为**信息**（⚠ 与「真红 0 条」的结论对齐）
⚠ ⇒ ⇒ 改 `scripts/model_gateway_probe.py` 的判定 ＋ 同步 AGENTS.md 的契约描述 ＋ 补合同测试。
⚠ **B** ⇒ ⇒ 保留 `DRIFT`，把 CI 那一步的 `--fail-on-config-drift` 去掉 ⇒ ⇒ ⚠ 门禁变弱（⚠ 老王不推荐）。
⚠ **C** ⇒ ⇒ 先把 `policies` 块里那 3 个悬空引用**删掉**（⚠ 死配置）⇒ ⇒ ⚠ 但那是改配置（⚠ 不止是探针）。

⚠⚠⚥ **2026-11-13 决议：⚠ 用户选 A ⇒ ⇒ 已实施** ——
⚠ ① `scripts/model_gateway_probe.py`：⚠ 死配置条目**分流到 `dead_config_drift`**（⚠ 不进 `config_drift` ⇒ ⇒ 不改退出码）
⚠ 　⇒ ⇒ **但仍照实报**（⚠ payload 有 `dead_config_drift` · ⚠ stderr 也逐条打 · ⚠ 人读输出有桥接句）
⚠ ② `audit_route_names` 的 verdict **仍是 `DRIFT`**（⚠ 那是「声明与实物不一致」这个**事实**）
⚠ 　⇒ ⇒ **门禁面只看真红**（⚠ 两层口径分开 ⇒ ⇒ 输出里写清楚了 ⇒ 不然读者会以为门禁漏了）
⚠ ③ `tests/test_model_gateway_probe.py` 的 `TestRouteNameDeadConfigWiring` **改钉新契约**
（⚠ 「不进 `config_drift`、但仍被报出来」⇒ ⇒ **测试方法数不变** ⇒ ⇒ 契约表的项数声明不用动）
⚠ ④ AGENTS.md §5.49 与契约表那一行**同步订正**（⚠ 原文写着「仍留在 `config_drift` 里」⇒ ⇒ 已不成立）
⚠ **复验**：⚠ 探针 `--mode offline --fail-on-config-drift` ⇒ ⇒ **EXIT=0**（⚠ 此前是 2）⚠ 真机合同测试 **419 项全绿**。

⚠⚠ **2026-11-13 后续：⚠ 基线自陈腐被这次源码改动触发** ——
⚠ 改 `model_gateway_probe.py` 源码 ⇒ ⇒ 源码摘要（`probe_sha256`）变了 ⇒ ⇒ `docs/GATE-BASELINE.json` 里
该探针 4 个门禁面（`--fail-on-config-drift` / `--fail-on-declaration-drift` / `--fail-on-route-ambiguity` / `--fail-on-shared-key`）
**判 DRIFT** ⇒ ⇒ 3 个基线合同测试红（`gate_baseline_audit` ×2 · `gate_semantics_audit` ×1）。
⚠⚠⚥ **这是「基线必须能自陈腐」的预期机制**（⚠ 不是事故）⇒ ⇒ 修法是**重新声明**，不是绕过。
⚠ **已再声明**（2026-11-13T12:20:36Z）：⚠ `--emit-baseline` 对 diff ⇒ ⇒ **只有 4 个 `probe_sha256` 变了**
（⚠ 红码语义 2/5/4/3 与 non_red 全部没动）⇒ ⇒ 手术式只换这 4 个摘要＋`declared_at`
（⚠ `accepted_red` / `observed` / `note` 原样保留）⇒ ⇒ 面② **MATCH 41/41** ⇒ ⇒ 3 个测试回绿。

### 8.2 ⚠ 解析口落点：⚠ 原方案说 `dotfiles/bin/`，⚠ 实际落在 `fleet-ops/tools/`

⚠ 原方案（§4 第 1 步）写：「⚠ 解析口落 `dotfiles`（⚠ 沿用 `fleet_endpoint.py` 的先例）」。
⚠ **实际实现**落在 **`fleet-ops/tools/volume_resolve.py`**（⚠ 2026-11-10 15:45）。
⚠ **老王建议留在 fleet-ops** ⇒ ⇒ 台账与解析口**同仓同版本** ⇒ ⇒ 不会出现「解析口版本落后于台账」；
⚠ ⚠ 但若 `dotfiles` 才是 fleet 的工具落点（⚠ `fleet_endpoint.py` 在那儿），⚠ 就该按原方案搬过去。
⚠ ⇒ ⇒ **你拍板一个**（⚠ 老王建议：⚠ 留在 fleet-ops ⇒ ⇒ 把它做成可安装的命令 `fleet-volume` ⇒ ⇒ 两边都能调）。

⚠⚠ **2026-11-14 你已裁决**：⚠ **按最优方案 ⇒ ⇒ 留在 fleet-ops**（⚠ 实现在 `tools/volume_resolve.py`）。
⚠ **可安装命令已落**：⚠ `local-ops` 的 `bin/fleet-volume` + `lib/fleet_volume.py`（⚠ 薄转接 · ⚠ 不复制解析实现 · ⚠ 三态退出码 0/2/3）
⇒ ⇒ `local-ops` 四个脚本（D3 守卫 · `aictl` · `lms-resident` · `mini-disks`）已全部改经它解析（⚠ 见 §9.2）。
⚠ 11-10 盘点文档里「解析口落 `dotfiles`」的旧表述**已不成立**（⚠ 已在该文档订正）。

### 8.3 ⚠ 提交（⚠ 两个仓 · ⚠ 跨仓 ⇒ ⇒ 顺序有讲究）

⚠ **建议顺序**：⚠ **先提 `fleet-ops`**（⚠ 台账真源 + 投影 + 解析口）
⇒ ⇒ **再提本仓**（⚠ 它的声明面指向 fleet-ops 的投影）⇒ ⇒ 否则本仓单独提会指向一个还不存在的上游状态。
⚠ ⚠ 另外本仓当前在分支 `docs/storage/volume-role-inventory`（⚠ HEAD `5d253f7`），
⚠ 而 **`main` 指针还停在 `abe9767`**（⚠ 落后 6 个 commit）⚠ ⇒ ⇒ 提完之后要不要一并合到 `main`，也请你定。

⚠⚠⚥ **2026-11-13 实际执行**：⚠ 按「先 fleet-ops、后本仓」的顺序**已提**（⚠ **未 push**）——
⚠ `fleet-ops` **15bf76a**（⚠ 台账 + 投影 + 解析口 + `lan_ip` 更新）· ⚠ 本仓 **9404a64**（⚠ 声明面换源 + 合同测试 hermetic 修复 + 文档订正）。
⚠ ⚠ **2026-11-13 你的决定**：⚠ **先留本地，等 CI 绿了再推** ⇒ ⇒ ⚠ **未 push** ⇒ ⇒ 待 §8.1 的判据改完、CI 在 GitHub 上真绿之后再推。

⚠⚠ **2026-11-13 后续（§8.1 实施后）**：⚠ 本仓在 9404a64 之后又落了 **第二个 commit**
（⚠ `model_gateway_probe` 死配置摘出＋合同测试改钉＋AGENTS.md 订正＋基线再声明＋本账补记）⇒ ⇒ 仍**未 push**。
⚠ 本地全绿口径见 §7.1（⚠ 4339 pytest / 4341 unittest / 面② MATCH）⇒ ⇒ ⚠ 推之前在 GitHub 上看一眼 Actions 真绿。

---

## 9. ⚠⚠ 2026-11-14 收口：⚠ 第 1 步「各机脚本按角色解析」全部落地

⚠ **当日输入**：⚠ 你三条裁决 —— ① 2 TB 盘已挪离 mini、后续直接挂给 Studio（⇒ §4.4）；
② 解析口按最优方案（⇒ §8.2 留 fleet-ops）；③ 继续。

### 9.1 ⚠ fleet-ops：⚠ 台账补登 studio-01 的卷 ＋ weights 状态改判

- ⚠ **补登 `studio-01-models`**（⚠ UUID `7B762734-0E1B-4E2B-92EA-D32641384578` · ⚠ mount `/Volumes/SHAREDMODEL` · ⚠ state `not-mounted`）
  —— ⚠ 此前台账里 studio-01 名下**零卷登记**，而本仓 `config/studio.json` 与 daemon plist（D5）都在引用它的挂载点 ⇒ ⇒ **声明无真源**。
  ⚠ protocol/size_bytes 未实测 ⇒ **不登记**（⚠ 不凭空补全）。
- ⚠ **`control-01-weights` state `mounted` ⇒ `not-mounted`** ＋ note 补记（⚠ 11-12 实测不在 · ⚠ 11-14 你裁决挪走、计划挂给 studio-01 ⇒ ⇒ 挂上后迁条目并重估 role/deps）。
- ⚠ 投影已重生成（`generated/volumes.json` 等 9 文件）⇒ `inventory_gen --check` **同步** ⚒ `python -m unittest discover -s tests` **138 OK**。

### 9.2 ⚠ local-ops：⚠ D3 与四脚本全部经 `fleet-volume` 解析（⚠ 复核实测）

⚠ 发现 `local-ops` 工作树里已有一套完整的未提交改动（4 脚本 + `bin/fleet-volume` + `lib/fleet_volume.py` 薄转接），
本轮**逐文件复核 + 实测**后确认可用：
- ⚠ `bin/fleet-volume models`（mini）⇒ **EXIT=0** 打出 `/Volumes/Model`（⚠ 台账解析，非写死）；
- ⚠ `bin/fleet-volume weights`（mini）⇒ **EXIT=3**「在册但此刻不可用」（⚠ 与 §4 事实一致 · ⚠ 三态不折成一态）；
- ⚠ `bash -n` / `py_compile` 全过 ⚒ 受影响测试（`test_aictl_status` ×2 · `test_lms_resident`）**12 项 OK**。
- ⚠ `mini-disks` 的远端采集也改按角色（⚠ 注释写明「解析在远端那台机上做」—— ⚠ 角色是每台机各自的）。
⚠ **待办**：⚠ MBP/studio 侧要有 `fleet-volume`（local-ops checkout 或装到 `~/.local/bin`）远端解析才成立。

### 9.3 ⚠ omostation-omlxc（D4）：⚠ 重建脚本已写、**留本地未提交**

- ⚠ **新脚本 `scripts/rebuild-model-links.py`**（⚠ 默认 dry-run · ⚠ `--write` 才 `ln -sfn`）：
  目标盘**永远按 models 角色向 fleet-ops 台账解析**（⚠ 不写死卷名）；实体不在本机盘上 ⇒ **不建断链、如实报**；相对链（2 条）自动跳过。
- ⚠ **mini 上实测**：解析出 `/Volumes/Model` ⇒ 28 条绝对链的实体不在 mini 的盘（⇒ 预期 · 那些模型在 MBP 盘上）⇒ **EXIT=3 照实报**；
  ⚠ 在 MBP 上跑（或 studio 挂上 SHAREDMODEL 后跑）才会真重建。
- ⚠ `ruff check` 干净（⚠ 该仓 CI 口径）。
- ⚠⚠ **未提交**：⚠ 这是 starlink-awaken 的外部仓（PR 流程）⇒ 留给你看过 diff 再决定提交/PR。

### 9.4 ⚠ 本仓：⚠ `config/studio.json` 两处补「角色声明」

- ⚠ `model_roots[1]`（`/Volumes/SHAREDMODEL/lmstudio`）补 `volume_role: "models"` + `volume_ledger`（⚠ 指向 fleet-ops 台账条目 `studio-01-models`）；
- ⚠ `applications.lmstudio.model_dir` 补 `model_dir_volume_uuid` + `model_dir_volume_role`；
- ⚠ 静态声明文件不做动态解析 —— ⚠ 收口形态 = **身份（UUID）＋角色（models）＋真源指向（台账条目）三样齐全**，审计可按角色对账。
- ⚠ 全仓回归：⚠ **4339 passed · 8 skipped · 168 subtests**（⚠ 3.14 pytest）。

### 9.5 ⚠ 提交状态（2026-11-14 增量）

| 仓 | 状态 |
|---|---|
| `fleet-ops` | ⚠ 台账 + 投影改动**已就绪未提交**（⚠ 沿用先 fleet-ops 后本仓的顺序） |
| `local-ops` | ⚠ 4 脚本 + 2 新文件**已就绪未提交**（⚠ 该仓惯例 commit 后推 ⚒ 本轮未动） |
| `omostation-omlxc` | ⚠ 新脚本**留本地未提交**（⚠ 外部仓 ⇒ 留给你定 PR） |
| 本仓 | ⚠ `config/studio.json` + 本账**已就绪未提交** |


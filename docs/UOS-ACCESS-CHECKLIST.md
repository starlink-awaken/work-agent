# 单位 UOS 接入：清单与回填模板

**状态：** 🔵 待用户提供输入（2026-10-22 建）
**适用范围：** 单位 UOS 办公电脑（资产编号 `office-uos-01`）
**边界依据：** 本仓 9 处文档一致立场 —— UOS 属**单位业务域**（受限域），**不映射**进本体系、不与本体系连通；禁止连接个人实验网/云端读取单位业务资料；禁止未经批准建立路由/桥接/NAT/代理/Tailscale 出口；仅可作为**经单位授权的独立执行节点**。

---

## 0. 先说结论

**目前不能、也不应该从本机「连过去」。** 能立刻推进的只有一件事：在**那台机器本机**跑一份只读盘点，把台账里全是「待核」的字段填实。这不需要任何跨域通道，也不需要任何新授权（只要单位允许你在这台机器上执行只读命令）。

盘点结果拿到后，才能判断它到底是不是 LoongArch、能不能装工具、值不值得接入——这决定了后面所有动作。

---

## 1. 需要你先回答的三问（决定后续路径）

| # | 问题 | 为什么是它 | 你的回答 |
|---|---|---|---|
| 1 | 「连接」具体指哪一种？<br>①纳管观测 ②在单位用它干授权的活 ③只是盘点它是什么 | ①③ 几乎零风险，② 需要单位对「工作量」和「结果存放」的授权 | |
| 2 | 单位给的**正规通道**是什么？<br>①跳板机 ②单位 VPN ③只能物理到机器前 | 决定「远程」是否可能；没有正规通道就不存在「远程连接」这个选项 | |
| 3 | 你打算用它**做什么**？ | 若答案是「用它的能力」，最省事也最不越界的形态是：**让它作为单位域内的独立执行节点**——活在那儿干、结果留在那儿，不把数据搬回个人网 | |

> 第 3 问的补充判断：**如果它是 LoongArch**，现成的 x86_64 二进制（Python 轮子、Node 预编译包、Playwright、OCI 镜像）都不能直接用，工具链要重建，成本比想象中大。这一点在盘点前只能标「疑似」（`04-ASSET-INVENTORY.csv:15` 记的是「LoongArch 疑似，待 uname 核」）。

---

## 2. 可直接拷贝过去的只读盘点清单

### 2.1 一行版（如果你只想快速知道是不是 LoongArch）

把这段贴到 **UOS 那台机器的终端**里跑：

```bash
uname -m; uname -sr; cat /etc/os-release 2>/dev/null | head -3
```

三行输出贴回来，我就能判断架构与系统类型。

### 2.2 完整版（一次跑完，只读）

原始脚本 `local-brain-agent-handoff-v4/scripts/uos_readonly_audit.sh` 是**只读**的（不装包、不改服务、不远程连接），但它只覆盖 OS/架构/CPU/内存/磁盘/工具版本六项，对「能不能接」的判断还不够。下面是**扩展版**，同样只读、不改任何东西：

```bash
#!/bin/bash
# UOS 只读盘点（不安装任何软件、不改任何配置、不发起远程连接）
echo "===== 1. 架构与内核 ====="
uname -m
uname -a
echo
echo "===== 2. 发行版 ====="
cat /etc/os-release 2>/dev/null
cat /etc/debian_version 2>/dev/null
cat /etc/lsb-release 2>/dev/null
echo
echo "===== 3. CPU ====="
lscpu 2>/dev/null | head -30 || cat /proc/cpuinfo | head -40
echo
echo "===== 4. 内存 ====="
free -h 2>/dev/null || cat /proc/meminfo | head -5
echo
echo "===== 5. 磁盘 ====="
df -h / /home 2>/dev/null || df -h
echo
echo "===== 6. 工具链版本 ====="
for c in python3 pip3 node npm git gcc make cmake docker podman curl wget tar unzip; do
  printf '%-10s ' "$c"
  command -v "$c" >/dev/null 2>&1 && "$c" --version 2>&1 | head -1 || echo "(未安装)"
done
echo
echo "===== 7. 包管理器与软件源 ====="
command -v apt >/dev/null 2>&1 && echo "apt 可用，源：" && grep -rhE '^deb ' /etc/apt/sources.list /etc/apt/sources.list.d/ 2>/dev/null | head -8
command -v dnf >/dev/null 2>&1 && echo "dnf 可用" || true
command -v yum >/dev/null 2>&1 && echo "yum 可用" || true
echo
echo "===== 8. 桌面环境（判断能否当办公辅助用）====="
echo "XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-（无）}"
echo "DESKTOP_SESSION=${DESKTOP_SESSION:-（无）}"
ls /usr/share/xsessions/ 2>/dev/null | head
echo
echo "===== 9. 网络（只读，不改）====="
ip -brief addr 2>/dev/null || ifconfig -a 2>/dev/null | grep -E '^[a-z0-9]+:|inet '
ip route 2>/dev/null || netstat -rn 2>/dev/null | head -10
cat /etc/resolv.conf 2>/dev/null | grep -v '^#' | head -5
echo
echo "===== 10. 是否有 python3 科学栈（判断能否直接跑工具）====="
python3 -c "import importlib.util as u; print({m: bool(u.find_spec(m)) for m in ['numpy','pandas','requests','playwright','torch']})" 2>/dev/null || echo "（python3 不可用或过旧）"
echo
echo "===== 11. 时间与时区 ====="
date
timedatectl 2>/dev/null | head -5 || echo "TZ=${TZ:-（未设）}"
echo
echo "===== 12. 是否 x86 二进制可直接跑（若架构非 x86_64）====="
uname -m | grep -q 'x86_64' && echo "x86_64：通用二进制可直接用" || echo "非 x86_64：现成 x86_64 二进制不可直接用，工具链需按架构重建"
echo
echo "===== 盘点结束：以上均为只读，未做任何修改 ====="
```

> ⚠️ **前提**：需单位允许你在该机上执行只读命令。脚本不改服务、不装包、不联网。
> 如果你**没有**在该机上的执行权限，就退到 §2.1 的三行版，或者向单位 IT 要一句「架构 + 系统版本」的口头答复即可先解冻判断。

### 2.3 交接包原始脚本的定位

`local-brain-agent-handoff-v4/scripts/uos_readonly_audit.sh` 是**冻结基线（L3）**的一部分，仓内记录显示它**从未执行过**（`local-brain-agent-handoff-v4/README.md:64`、`04-ASSET-INVENTORY.csv:15`、交接包 `docs/05-NEXT-ACTIONS.md` P5）。
本清单是它的**超集**，放在 `docs/` 下，**不改动冻结包**，因此不需要重生成 `SHA256SUMS.txt`。

---

## 3. 结果回填模板

把 §2 的输出贴回来后，我会把下面这张表填实并回写进台账（`tasks/USER-ACTIONS.md` #15、`04-ASSET-INVENTORY.csv:15`、`reports/` 核验报告）。**你只需填「实测值」一列。**

| 字段 | 台账现值 | 实测值（你来填） | 判定影响 |
|---|---|---|---|
| 架构 | LoongArch **疑似**，待 `uname -m` 核 | | 决定工具链路线：x86_64 可直接用现成二进制；LoongArch 需重建 |
| 内核 / 版本 | 待核 | | 决定可用的软件源与包版本 |
| 发行版 | 待核 | | 决定包管理器（apt/dnf/yum） |
| CPU 型号 / 核数 | 待核 | | 决定并发能力 |
| 内存 | 待核 | | 决定能跑多大的本地模型/任务 |
| 磁盘 / 可用空间 | 待核 | | 决定能否放模型权重与结果 |
| Python3 版本 | 待核 | | 决定科学栈可用性 |
| Node / npm | 待核 | | 决定浏览器类任务可行性 |
| Docker / Podman | 待核 | | 决定能否用容器化工作流 |
| gcc / make / cmake | 待核 | | 决定能否自建工具链 |
| 软件源是否可达 | 待核 | | 决定离线装包是否必需 |
| 桌面环境 | 待核 | | 决定能否当办公辅助终端 |
| IP / 网段 | 待核（单位业务网） | | 决定是否与个人实验网**同段**——同段会引出跨域路由的合规问题 |
| 默认网关 / DNS | 待核 | | 判断能否只作出口，还是可作独立节点 |
| 时间同步状态 | 待核 | | 影响任务结果的可比对性 |

---

## 4. 三种场景各自的下一步（拿到盘点结果后）

| 你的回答 | 后续动作 | 是否需要新授权 | 跨域风险 |
|---|---|---|---|
| **③ 只是盘点** | 把上表填实，回写台账，结束 | 否（单位允许本机只读即可） | 无 |
| **① 纳管观测** | 需同时解决三件事：<br>1. 单位**书面**许可（接入其业务域资产）<br>2. 通道方式（跳板机 / 单位 VPN / 本机执行）<br>3. 工具链重建（若非 x86_64） | 是 | **高**：任何把个人侧可达性带进单位域的通道都要逐项评估 |
| **② 在单位用它干授权的活** | 形态建议：**单位域内独立执行节点**——活在那儿干、结果留在那儿，必要时你手工取回 | 是（工作量与结果存放都要单位认可） | **低**：不建立任何跨域通道 |

---

## 5. 三条不要做的事（红线）

1. **不要**把 MBP / 个人实验网 / 云端 / Tailscale 直接连到 UOS，或让 UOS 做跳板 —— 这正是 `08-DECISIONS-AND-RISKS.md` K10 与 `06-SECURITY-APPROVAL.md` 要防的跨域转发。
2. **不要**把单位业务资料拷回本机、云端或个人实验网任何节点（含本体系 worker；worker 协议层也拒收 `unit-restricted` / `home-private`）。
3. **不要**在没拿到单位许可前，替 UOS 装任何包、改任何服务配置、开任何端口 —— 那是单位业务环境的变更。

---

## 6. 本文件不改变什么

- 不建立任何通道、不改任何配置、不启动任何服务。
- 不改变台账里 UOS 的现状结论（仍为「受限域 / 不映射 / 未接入」）。
- 待 §1 三问有答复、§3 回填表有实测值后，再更新 `tasks/USER-ACTIONS.md` #15 与 `reports/`。

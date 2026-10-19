# 本地智慧大脑 v4：完整交接简报

**2026-10-16｜面向下一位实际执行 Agent 的单文件背景资料。**

## 使命与约束

用户希望逐步构建可长期工作的个人／家庭 AI Agent 系统：编程、资料处理、公开信息整理、家居状态、设备监测、任务自动化和必要的云端协作。现在优先把**单位个人实验网的 UM870 Slim**建成可管理、可恢复、权限隔离的 Agent 执行主机；随后加入五台旧 Intel Mac mini 组成轻量 Bot 池，最终在合法授权的数据和网络范围内对接家庭 M4 主调度、MBP 模型、NAS 和 HA。

最大约束：**个人实验网不得未经批准与单位办公网/业务资料互通；HA 家庭控制保持独立；宿主不能变成无限制执行不可信代码的环境。**新 Agent 必须先明确实际运行位置、用户许可和当前设备可访问性。

## 设备一览

**单位个人实验侧：** 已购 UM870 Slim 32GB；原 Kingston 1TB 已装 PVE 9.2；新增雷克沙 THOR PRO 2TB 已建立 `vm-fast`；腾达 TEG2208D 8口千兆交换机；随身 Wi-Fi 无 RJ45、月流量标称 1.5TB，暂未通过路由器给交换机提供出口；旧 360 路由器疑似 P1，待拿来确认原厂 WISP；另有五台 i5/16GB/256GB 旧 Intel Mac mini，实际年份/当前系统未知；MBP 可通过独立网口管理 PVE，办公网双接入许可待确认；单位 UOS 电脑可能是 LoongArch，应只留在单位业务域。

**家庭侧：** 原有 M4 系列 Mac mini 24GB（建议主调度）、Apple Silicon MBP 128GB（建议主推理）、Y7000P 48GB/8GB 级 GPU（显卡精确型号待核）、小米 NAS 8TB 红盘、外接 6TB 机械盘、独立 HA 专用盒子（此前用户在家中成功浏览 `192.168.31.5:8123`）、大量米家和其他智能设备、闲置路由/AP。**这些角色为设计目标，不等于对应服务实际部署。**

**云端：** 用户有 7–10 台入门 VPS，先盘点已有用途，再选少数用于公网回调、监测、公开资料任务；不默认接入家居管理、单位业务域或存储全量隐私数据。

## UM870 最新状态（已从用户命令验证）

- 宿主：`exec-host-01`，Proxmox VE 9.2.0 / pve-manager 9.2.2，内核 `7.0.2-6-pve`，AMD Ryzen 7 8745H 8C16T，系统可见约 29GiB RAM。
- 有线管理：`vmbr0 192.168.77.10/24`，通过交换机与 MBP 通信。PVE 路由表 `default via 192.168.77.1` 是预留，**当时没有真实网关**。
- Kingston 系统盘约 953.9G（当时 `/dev/nvme0n1`）：`root` 96GiB ext4、swap 8GiB、`local-lvm` 256GiB thin pool、`backup-staging` 400GiB ext4，挂载 `/mnt/pve/backup-staging`，PVE 状态 `active`，剩余 VG 空间约 190GiB。
- Lexar THOR PRO 2TB（当时 `/dev/nvme1n1`）：已建立独立 VG/thinpool `vm-fast`，PVE `active`，薄池约 1.83TiB，最后 Data% 0、Meta% 0.15；不需要再格式化这块盘。
- `local` 为系统目录型 ISO/模板存储，`local-lvm`、`backup-staging`、`vm-fast` 都已生效。
- MT7902 Wi-Fi `[14c3:7902]` 仅 PCIe 硬件识别、没有绑定有效驱动，`iw dev` 为空，不能假定能使用 PVE Wi-Fi；`mt7921e.ko` 存在不代表支持 MT7902。
- 尚未收到创建 Debian VM、浏览器 VM、上传 ISO 的实际验收输出；必须先用 `qm list`、`pct list` 和 PVE ISO 列表核查，而不是假定已创建。

## 当前阶段与最短下一步

**当前阶段为：PVE 宿主和双 SSD 存储已经落地；下一阶段是第一台 Debian 13 代码执行 VM 的前置审计与隔离设计。**

1. 执行 P0 只读：版本、四项存储、挂载、卷组剩余、现有 VM/CT、IP/路由和 ISO 列表。
2. 以 `vm-code-01`（初拟 VMID101、Debian 13 amd64、6vCPU/12GiB/64GiB SSD）为第一试点，下载和上传官方 ISO 的路径、来源、哈希要经过许可。
3. 先明确 VM 网络边界：`vmbr0` 是管理网；临时可让**可信的基础 Debian 安装 VM**访问它，但在隔离和拒绝规则验收前禁止运行不可信脚本/不可信网页。
4. 变更前让用户批准指定 VMID/磁盘/网络/系统和预期副作用，不向 PVE 宿主直接安装 Docker/Agent。
5. 之后安排浏览器 VM、恢复演练；五台旧 mini 逐台盘点、一台试点，再分批上线。

## 不要复工旧步骤

不要重新安装 PVE；不要重做 `lvextend`、`lvcreate`、`mkfs`、`pvesm add` 或初始化 Lexar `vm-fast`；这些已完成。也不要从 archive 里的 2026-10-13 规划直接推断当前硬盘仍未分区。

## 文件组织

- `docs/01-VERIFIED-STATE.md`：精确证据和已知未知。
- `docs/02-TARGET-ARCHITECTURE.md`：目标角色/任务架构。
- `docs/03-NETWORK-TOPOLOGY.md`：家庭/单位个人实验/单位业务/云端分区。
- `docs/05-NEXT-ACTIONS.md`：带验收门槛的分阶段路线。
- `docs/06-SECURITY-APPROVAL.md`：权限、单位数据和有风险变更的审批。
- `runbooks/PVE-READONLY-AND-VM-PREP.md`：接下来真正能执行的只读命令和 VM 参数。
- `handoff/START_HERE.md`：复制即用的 Agent 启动提示词。

## 每轮汇报格式

开头先说：`本轮已完成/未完成`，接着标记 `[已验证]` 和 `[计划]`；列出实际做过的命令及验证结果、发生的问题、回滚/备份状态；结束时给出**一个最小的下一步**，不要一次性提交涉及多个磁盘和网络的批量高风险脚本。

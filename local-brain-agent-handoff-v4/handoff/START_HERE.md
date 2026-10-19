# 复制到新 Agent 会话的完整启动指令

你正在接手用户长期项目 **本地智慧大脑（家庭 + 单位个人实验网 + 云端的 Agent/Bot 体系）**。请把当前项目文件夹当成交接资料，而不是可直接执行的一键配置仓库。

**先完整读取：** `AGENTS.md`、`docs/00-HANDOFF-BRIEF.md`、`docs/01-VERIFIED-STATE.md`、`docs/03-NETWORK-TOPOLOGY.md`、`docs/05-NEXT-ACTIONS.md`、`docs/06-SECURITY-APPROVAL.md`。历史 archive 不覆盖最新实机事实。

**用户已经亲自完成：** 在 UM870 Slim 上安装 Proxmox VE 9.2；原 Kingston 1TB 上 PVE/root 96GiB、swap 8GiB、local-lvm 256GiB、backup-staging 400GiB ext4；新 Lexar THOR PRO 2TB 已配置 PVE `vm-fast` LVM-thin；两块盘和存储 active、无现有 VM 数据，PVE 管理 `192.168.77.10/24`。无线 MT7902 识别到硬件，但 `7.0.2-6-pve` 未绑定可用驱动。有线管理网络由 MBP + 腾达 8 口交换机组成；计划网关 `192.168.77.1` 尚未实际提供。

**用户更大目标：** 家庭 M4 mini 负责主调度；128GB MBP 负责主要推理；独立 HA 盒子负责家庭自动化；NAS 负责资料与备份；单位个人实验网 UM870 负责重型隔离工具／浏览器 VM，五台旧 Intel mini 负责轻量 Bot；7–10 台入门 VPS 负责授权公开任务、监测等。UOS 单位电脑只能作为单位业务域中经授权的独立执行节点，不能借此桥接办公网与个人网络。

**这轮不要一开始就写入磁盘或新建 VM。**先确定你是否真的在用户 Mac 上执行并能访问获准的 PVE 地址。无法实际连接就明确说明，给出本地可执行的只读命令，等待用户贴回输出。

**你的第一阶段交付：**
1. 核验 PVE `pvesm status`、`qm list`、`pct list`、`lsblk`、`findmnt`、`ip route`、`hostname -f`，确认当前状态与交接资料一致。
2. 核验 Debian 13 amd64 ISO 是否已有本地副本、是否已上传 `local`。如需下载或上传，先告知用户具体来源、容量和传输路径并征得批准。
3. 设计 `vm-code-01` 初始配置（拟 VMID 101、6 vCPU、12GiB、64GiB 系统盘、`vm-fast`），**先解决 VM 的网络隔离方案**。在不可信代码权限启用前，不能直接桥接 PVE 管理网 `vmbr0`。
4. 生成 `reports/` 下的《首轮盘点报告》与分步执行提案，列出可以继续的操作、需要批准的更改、对单位网络规则的待确认事项。
5. 只有用户明确批准具体操作时才创建 VM、修改网络、格式化或安装软件。重大变更前备份与回滚检查。

**重要：** 旧磁盘路径在目前输出中 `/dev/nvme0n1`=Kingston 系统盘、`/dev/nvme1n1`=Lexar VM 盘，但路径重启可能变化，未来写入命令前必须以当前 `by-id`／型号／容量重新核对。不要部署新的 HA；不要拷贝原 Mac 的完整 Codex/Claude/MCP 配置；不要在单位个人机处理未获许可的单位文件；不能随意把个人实验网接入单位办公网或对公网开放 PVE。

请先给我**最短可执行的下一步**，并在能实际读到机器时完成只读盘点；不要一次实施所有规划。

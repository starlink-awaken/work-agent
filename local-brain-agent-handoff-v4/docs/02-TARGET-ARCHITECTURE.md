# 长期目标架构与服务边界（设计，不代表已实现）

## 0. 设计目标
本地智慧大脑 = 个人/家庭 Agent 控制系统 + 隔离执行资源池 + 可替换推理后端 + 授权的 IoT 交互 + 统一资料/备份与审计。主导目标是稳定、权限最小、可恢复、成本可控，而不是把全部设备拼成“分布式大模型显存”。

## 1. 逻辑拓扑

```mermaid
flowchart TB
  Person[用户 / 已授权个人终端] --> Core[家庭 M4 mini: 计划主控制/任务事实源]
  Core --> Model[128GB MBP: 主模型 / 可用时服务]
  Core --> CloudAPI[授权云模型 API: 按数据级别/预算使用]
  Core --> Queue[有权限和状态的任务投递]
  Queue --> OfficeEdge[单位个人实验站点: 本地任务接收/缓存]
  OfficeEdge --> PVE[UM870 / PVE: 代码与浏览器隔离 VM]
  OfficeEdge --> Bot[5x Intel Mac mini: 轻量 Bot 工作池]
  Core --> NAS[家中 NAS: 允许范围内的原件与归档]
  HA[独立 HA 专用盒子] --> IOT[米家及其他智能设备]
  Core --> HAAPI[白名单 HA 适配层 / 有审批]
  HAAPI --> HA
  VP[7-10 台入门 VPS: 选少量] --> Watch[外部监控/公开任务/可选回调]
  UOS[单位 UOS 办公电脑] --- OFFICE[单位业务域：独立受管理]
```

图中逻辑调用**不代表默认允许跨家庭／单位／云之间建立通道**。必须先核实单位政策与具体任务的数据级别；若不允许联网互通，单位站点独立运行获准任务、保持本地结果。

## 2. 分层责任

| 层 | 默认位置 | 角色与约束 |
|---|---|---|
| 控制面 | 家里 M4 mini（预期） | 身份、任务状态、审批、模型路由；先盘点已有软件，不重复建设 |
| 推理面 | 128GB MBP + 未来可选专用 GPU + 授权 API | 模型服务可变；不把 MBP 设为家庭基本自动化必需品 |
| 重型执行面 | UM870 PVE | 独立可信代码 VM、独立浏览器 VM；高风险输入受隔离/网络白名单 |
| 轻量执行面 | 5 台 Intel mini，分别 `bot-01`~`bot-05` | 监测、资料预处理、公开采集、可信复核、冷备用；角色可迁移 |
| IoT  | 家中独立 HA 专机 | 设备、预设自动化独立于大模型；先只读接入，控制用白名单 |
| 存储 | 家中 NAS + 外置备份 | 原件、完成产物、异地/离线备份；单位资料不得擅自同步 |
| 云端 | 7-10 台 VPS 中选少量 | 公共/脱敏任务入口和监测，不存全套生产密钥、HA 权限 |
| 单位业务域 | 单位 UOS 和业务系统 | 仅获批的单位工作流；不可充当个人实验网的隐蔽网关 |

## 3. 节点规划

- `exec-host-01`：PVE 宿主；下一阶段 `vm-code-01`（拟 VMID101，6 vCPU/12GiB/64GiB）和 `vm-browser-01`（拟 4 vCPU/8GiB/48GiB），系统盘在 `vm-fast`。工作盘按真实任务再添加。
- `bot-01`：服务状态与通知。`bot-02`：授权材料预处理。`bot-03`：公开来源采集。`bot-04`：可信代码简单测试。`bot-05`：冷备测试/临时替代。
- 每台旧 mini 16GB＋256GB 是购买事实；CPU 与年份未确认，**先按真实机型决定 Debian 13 amd64 是否直接适用**。

## 4. 统一任务标准

```text
submitted → validated → approval_required/queued → leased → running
                                           └─→ succeeded | failed | cancelled | expired | outcome_unknown
```

每次任务至少含：`job_id`、caller、allowed_capability、tool_version、data_class、input_ref、deadline、idempotency_key、approval_ref（适用）、lease、status、result_ref。离线后未完成副作用任务转 `outcome_unknown`，不自动重复执行。

## 5. 非目标

不搞跨公网模型参数切分、不把五台 mini 拼成共享内存；不在 PVE 宿主装完整开发环境；不做横跨单位和家庭的透明网络桥接；不立即搭 Kubernetes/Ceph、分布式 DB、多主 HA；不自行迁移 HA；不为“每个 Bot 单独一台机器”而强制增加软件复杂度。

# 28TB 硬盘 P0 与恢复准备单

GOAL-03；当前 `P1 / DEVICE_PARTIAL_READY`。2026-10-22 20:00–20:04 CST 已核验 UM870 只接入 1 张 14TB：`/dev/sda` 为 TOSHIBA MG08ACA14TE，SN `71E0A08JFRVH`，14.0TB，经 RTL9201 USB 桥接。SMART health 与 short offline 自检均 PASSED；自检 20:01:24 CST 启动、20:03:29 CST 轮询为 `Completed without error`，当时温度 37°C（Min/Max 23/40）。该盘 `/dev/sda2` 已有 12.7T NTFS（label `Getea`，UUID `80602F19602F1606`），因此不能进入加密初始化。第二张 14TB 未出现；用户估计明天到货，到货后必须重新核验，不能按估计生效。证据在本地 ignored 目录 `reports/local/v34-goal03/um870-disk-preflight-20261022/`。

2026-10-21T01:33:42Z（北京时间09:33）做了一次Studio只读连接观察：UID501、Mac17,14，`diskutil list -plist external physical`实际退出0，当次≥25TB候选数为0。SSH退出0、stderr为空；仅运行机型查询与外置物理盘枚举，未执行SMART、磁盘读块或写入。回执为`reports/local/v34-wave15/vault28-attachment-morning/receipt.json`，manifest摘要`d7047855dd5c8cfbe08600efe8a12a1fc7778e7ba2a7babf62d4db0ffc55ddf9`。这是300秒连接快照，不证明物流到货与否；过期或接线变化后不再用于设备准入，P0仍未启动。

## 已准备的检查工具

2026-10-22 新增只读探针 `scripts/storage/um870-disk-preflight.sh`（本地或远程可连时执行），
用于枚举磁盘容量、型号、序列号与已有占用，不读取块数据、不运行 SMART、不建池。可连通后先跑它，再按下方顺序推进。

Studio于2026-10-20 17:13 UTC通过Homebrew预编译包安装smartmontools 7.5，安装、已安装版本查询及`/opt/homebrew/bin/smartctl --version`均退出0。仅完成工具安装，没有扫描设备或读取SMART。实际回执保留于本地`reports/local/v34-wave5/studio-smart-tools-install/`；七字段SHA `5d55fa778eff2031c4cf288d414fd4747072a25775ecbe14f44a5194112bf67b`。后续设备访问仍需按下列顺序核实目标及权限，不把工具版本当磁盘验收。

## 到货前已收敛的执行顺序

1. **实物和身份**：确认独立供电、散热、承载主机、连接桥接芯片；只读枚举型号、容量、序列号摘要与实际设备路径。序列号由用户现场对照，不能根据容量或可移动盘标志自动选择格式化目标。
2. **无损基线**：保存 `smartctl -x` 和 OS 设备信息；核查重映射、待映射、不可纠正、CRC及错误日志。新盘通电时长/氦气等属性必须按具体型号解释，不把不存在的厂商属性当0或PASS。
3. **自检与温度**：先 short，设备支持时再 conveyance；不支持则 UNKNOWN/UNSUPPORTED 并保留替代验证。轮询到设备报告完成，不能把“测试已启动”当通过。温度必须 <50°C；异常掉盘、错误或过热即停。
4. **只读抽样**：前/中/尾区间只读，记录偏移、字节数、耗时、温度和实际退出码。原包“非破坏性连续读写”表述不成立：对未知原始盘写入会破坏数据。测速预期不是强制合格区间，须结合型号/接口/桥接判断。
5. **加密初始化审批**：P0结果审阅后，列出准确目标主机、物理设备标识、现有分区/数据及备份状态、将删除的数据范围、加密方案与恢复钥匙保管，再取得当次确认。当前没有可执行格式化命令。
6. **小样本恢复先行**：只复制有明确范围的小型 SQLite 在线 `.backup` 与配置归档；隔离目录解密还原、哈希与表结构/完整性验证。VM恢复先确认备份ID、存储余量与网络断开方式，不覆盖正在运行的VM。
7. **撤回记录防复活**：先用完全合成数据验证 tombstone 重放、派生索引/全文缓存/查询结果，再接原生恢复钩子。包内单测通过不证明真实 NAS/Restic/VM 恢复链已接线；隐私数据不发给单位 verifier。
8. **分批扩展**：首次恢复验收后再搬可再下载模型、建立 manifest、做加密备份，最后才考虑不可再生家庭资产；全程保留原件。气隙盘完成校验后由现场物理断电，不宣称软件能实现物理气隙。

## 四区预算需先校准单位与余量

材料写 5/10/8/2.4 **TiB**，合计25.4TiB；28 **TB** 约25.47TiB，几乎未给文件系统、元数据及增长留空间。不能直接按四个固定保留容量执行。

| 区域 | 原材料意图 | 到货后确定的参数 |
|---|---|---|
| 01_model_warehouse | 模型冷库 5 | 单位、最大配额、源 manifest、可再下载分类 |
| 02_fleet_restic_and_vm_vault | Restic/VM 10 | 实际备份量、保留周期、恢复密钥、淘汰策略 |
| 03_family_and_knowledge_lake | 家庭/知识 8 | 独立授权、tombstone源、加密与离线副本 |
| 04_quarantine_and_scrub | 校验缓冲 2.4 | 上限、清理规则、无唯一原件 |

到货后以实测可用字节计算预算，明确 TB/TiB，另留安全余量。APFS 的目录不自动执行配额；若需硬上限，应使用实际支持的加密卷配额并验收，而非仅 `mkdir` 后声称配额生效。不得自动给各卷分配 reserve 导致空间耗尽。

## 证据与停机

每阶段生成 `source / observed_at / code_sha / scope / evidence / expiry / outcome` 回执，包含真实命令、退出码、输入/日志摘要及未跑项。健康、加密、恢复、隐私防复活分别判定。任一未知不冒充通过；不迁唯一原件，不删除旧备份，不启用自动 prune。

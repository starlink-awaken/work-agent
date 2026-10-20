# 单位 UID 出站 guard

`ops/unit/egress_guard.py` 提供纯合同、可注入的单次状态机与薄 Linux adapter。实现候选尚未部署；FakeNative 测试只证明合同和调用顺序，不证明 nft 原生语法、当前主机配置、IPv4/IPv6 流量阻断或完整 `unit_zone` 准入。

固定合同为 `inet omo_public_egress_v1`，唯一 output/filter 链，priority `-10`、policy `accept`，唯一规则 `meta skuid <fresh positive UID> counter drop`。无 loopback、DNS、established 等放行例外；不接管任意同名表，不 replace/flush。它影响本机该 UID 的 inet output；其他网络/进程/文件系统隔离仍需各自验收。

## 接口与状态

纯接口 `validate_identity`、`build_contract`、`parse_owned_table` 保留；`now` 必须由可信调用侧传入。保存合同、解析 JSON、文档日期都不刷新 binding 的 300 秒有效窗口。Task1 的原始负例保留，basis 增加 bot02 独审与实际 nft 二进制 pin。

`run_guard(binding, adapter, ...)` 默认 `check-only`：fresh collect 并验证后返回 `CHECK_ONLY_READY_NO_MUTATION`；不运行 nft check/create/delete，不写文件或锁。注入 FakeNative 必须明确标识合成来源；不会自动构造真实 adapter。

显式 `apply` 顺序：fresh 身份/账户/完整线程四 UID 零计数/所有已知 family 的目标名缺席 → 固定 exclusive CLI batch 与 SHA → `nft -c -f -` → 再次 fresh 全部门禁和名称缺席 → 唯一一次 `nft -f -` → 仅本表 strict JSON 回读。成功仅为 `HOST_UID_INET_OUTPUT_GUARD_CONFIGURED_TRAFFIC_NOT_VERIFIED`。check 成功不算 create 成功；create0 与严格本表回读缺一不可。

参数、前检、check 或实际发送前的 native 门禁失败为 `REFUSED`。发送 create/delete 后非零、超时、丢失/非预期输出、异常或后验证不符均为 `EFFECT_UNKNOWN_OR_POSTVERIFY_FAILED`；停止，不重试、不自动删除、不因后来读到完整表改成成功。本实现不做可选失败对账；最多的一次本表 postverify 只出现在 create0 之后。

显式 `rollback` 要求原成功 creation receipt 的精确原始字节及 SHA，由 root 选定受控文件。历史 receipt 与其中的 creation binding 是过去归属证明：保留原 observed_at、validated_at、operation_id、contract、comment 和原始字节，不刷新或改写。仍校验 source provenance、固定 basis、batch、成功状态、完整 postverify 形状与摘要格式；历史 validated_at 必须不晚于 receipt 时间，receipt 时间不来自未来。历史 age 超过 300 秒不使归属证明失效，也不使它成为当前健康或操作许可。

本次操作使用独立受控 binding 并须处于真实当前 300 秒窗口：原创建操作仍在窗口内时，可使用完全相同原 binding 即时回退；未来回退使用新的 operation_id 与当前 validated_at。仅修改旧操作 validated_at、直接重放过期旧 binding 均拒绝。新旧 target/machine/boot/source/UID/GID/basis 必须严格相同；新操作时间不得早于 creation receipt。boot 或 source 变化时失败关闭，后续处置需另审，不能按名接管或删除。

rollback 两次 fresh 身份/账户/零目标线程/库存检查使用本次 binding；两次 strict owned 回读显式传入已核验的历史 creation contract，匹配原 comment/结构。Native 每次 `_gate` 仍核本次受控操作材料。只使用最后一次 strict read 的正整数 table handle 删除，不使用 receipt 旧 handle。删后 fresh names 确认缺席才返回 `HOST_UID_INET_OUTPUT_GUARD_REMOVED_TRAFFIC_NOT_VERIFIED`；开始缺席为 `ALREADY_ABSENT_NOT_PROVEN_ROLLBACK`。旧 boot、错 SHA/receipt/token、额外结构和缺 handle 均拒绝。这是本运维工具的维护协议调整，未获得新原生 unit_zone Spec 接受。

## CLI 合同（仅说明，未现场执行）

只有 Linux、euid0、固定 bot01/bot02 machine pin、当前 boot、source 实际字节 SHA 和受控 binding 一致才可继续。root 部署目录与操作材料审核另行进行；当前用户拥有的 worktree 不作为受控部署证明。不支持 stdin/未知 source，不接受用户传入字符串替代实际 source 核验。

```text
python3 -B /root-controlled/egress_guard.py --target bot01 \
  --binding /root-controlled/binding.json --binding-sha256 <64-lowercase-hex>

# 仅增加一个明确模式；apply 与 rollback 互斥
... --apply
... --rollback --creation-receipt /root-controlled/creation-receipt.json \
  --creation-receipt-sha256 <64-lowercase-hex>
```

binding 为纯合同源码 `BINDING_FIELDS` 的精确 JSON 字段，basis 必须与当前 `BASIS_PINS` 全部相同。操作材料必须明确指定为非秘密文件；root 拥有的 regular 文件及所有祖先目录不可组/他写，逐级 descriptor/nofollow 打开，拒绝 symlink、FIFO/设备与过大输入，核对原始字节摘要。CLI 不提供额外任意系统读取入口。重复参数、缩写、未知参数、非小写 SHA、缺 rollback 回执均拒绝；所有结果 stdout 仅一个仓库七字段 JSON，成功 exit0，其余 exit2。CLI 不代写/持久化 creation receipt；root 需按独立审议的操作方案保管精确 stdout 字节。

Linux adapter 每次变更前重核 binding/source/host/boot/netns/nft 工具及手册。要求当前 netns 与 `/proc/1/ns/net` 相同；nft 为固定 `/usr/sbin/nft`，二进制 SHA、1.1.3 版本与两份已知压缩手册 pin 相符。工具原路径祖先及解析后的 root 所有目录/文件不可组他写，实际工具 hash 写入 code_sha；这不构成所有动态依赖或外部 root writer 的完整防护。

账户仅定点查询 `getent -s files passwd/group` 的账户名及预期 UID/GID、`id -G omo-public` 与 `passwd -S omo-public`；只导出合同所需字段，不输出密码占位、GECOS 或原始账户行。`id -G` 的唯一 GID 必须与单独核实的主组一致。没有使用 `getent ... initgroups` 必须含主组的错误谓词：bot01 的实际诊断显示 id-G 为989，initgroups 只有账户名；该差异的内部机制保持未知。

完整扫描 `/proc/<numeric pid>/task/<numeric tid>/status` 的四 Uid，仅统计目标匹配数。消失视 transient；权限/格式异常、未读到 PID1/自身线程或扫描超时拒绝。扫描是有界快照，不是阻止 fork/身份变化的同步锁。列表只保留 table family/name metadata，未知其他表 comments 不导出；从不读取其他表规则。

所有 subprocess 采用固定 argv、无 shell、最小 env、close_fds、独立进程组、10 秒单命令限时、每输出流1 MiB上限、kill 后最多1秒收尾。未知 stderr 只记 `NONEMPTY_UNCLASSIFIED` 等安全分类，日志只含固定公开 argv/UTC/exit/known；不输出原始诊断或环境。超时/收尾未知为 unknown，不做主机表清理。root 受信进程仍可能在检查和 exec 或 handle 删除之间改动；handle 不是结构/comment CAS，不能消除复用窗口。

PGID 生命周期清理要求调用进程单线程、无外部 waiter/reaper，Popen 前只读核实 `SIGCHLD=SIG_DFL`；忽略、非默认 handler 或读取异常均不启动子进程，不修改 handler。还依赖受信运行环境未通过原生 sigaction 启用自动回收。直接子进程保持未回收锚点，且清理 poll 明确返回 None 时，才对其独立 PGID 发一次 SIGKILL，随后最多1秒 wait。poll/wait 调用前撤销锚点；已回收或调用异常即不再发信号，输出解码失败不能恢复归属；signal0 也不能恢复归属。仍可证明归属的 live child 保留有限清理。selector、各管道的清理各自处理失败，保留实际 command 元数据和固定 `CLEANUP_UNKNOWN` 等分类；任何收尾失败不宣称 known。

父进程已回收不代表整棵进程树退出；独立 PGID 后代不在扩杀范围。发生 wait/poll 归属未知时可能留下子进程或同组后代，结果保持 UNKNOWN，由独立审议处理，不扫描 PID、不重试、不以裸数字 PGID 扩杀。上述约束不消除外部 root writer、动态依赖或信号策略并发变化的信任边界。当前只修复源码与纯 mock 回归：旧 source `60704248…` 的历史安装/check-only 不证明新源码已部署或安全，原始现场材料不追改新 pin。

## 最小阶段证据

七个顶层字段不变。`evidence.observations` 按实际调用记录 `check`、`pre_mutation`，或 `rollback_fresh_1`、`rollback_fresh_2`、`rollback_absence` 的开始/结束时间、实际 observed_at 与脱敏摘要。账户仅保留数值 UID/GID、组计数/组 GID 以及固定目标名称/home/shell/锁定状态的匹配布尔值；线程只保留目标四 UID 计数、complete、安全错误类别及已列举/已读/消失数量；库存只保留目标各 family 存在计数与总表数，不输出其他表名、comment 或规则。预期 contract 单独保存，不能替代实际 observation。

Native collect 每次重新初始化 partial 进度，identity/accounts/thread_scan/table_list 分别标记 NOT_STARTED、COMPLETED 或 FAILED。扫描中途权限、格式、超时、消失后缺必要线程等拒绝时，保留已完成账户、partial counts、readable/disappeared 和失败阶段；未观察字段为 null/UNKNOWN。正常消失仍为 transient，全部消失或缺 PID1/自身观察仍失败关闭。前一次成功 collect 不能补回后一次失败的数据。

`owned_reads` 保存两次实际 strict 校验阶段、时间、数值 proof、原回读摘要和固定结构验证标签；失败仅记录固定拒绝码。rollback 的 `creation_proof` 显式保存历史 contract/时间/receipt SHA，`authorization` 保存本次有效 binding，避免历史事实冒充 fresh 当前观察。原历史 receipt 中其他未知字段不转存。

`syntax_check` 和 `mutation` 只投影实际返回的 known/rc/输出是否为空，不记录 stdout/stderr。mutation 区分 NOT_ATTEMPTED、方法 call_attempted、确定 NOT_SENT 与保守 POSSIBLY_SENT；Native 本地门禁或进程未启动可证明未发送，其余失败保持 unknown。进程启动、方法返回0或 strict 读取都不是独立内核提交证明，kernel_submission 始终 UNKNOWN。未知 schema、异常文本、命令未知字段、原始账户行/GECOS/密码占位/密码日期、env 和任意未知对象不进入回执；命令仅允许固定公开 argv 与类型受限元数据。

合成 FakeNative 始终标记 FAKE_NATIVE_SYNTHETIC_ONLY。Native 方法测试全部 mock 系统依赖，测试中的 LINUX_NATIVE 仅表示被测 adapter 协议，测试报告必须标注 MOCKED_NATIVE；不构成真实 Linux、/proc、nft 或现场动作证据。

## 已 pin 的历史依据及未知

bot01：wave5 `unit-nft-native-abi-bot01-actual/native-schema.json` 与 `unit-nft-native-abi-bot01-independent/REVIEW.md`。bot02：wave6 对应 actual schema 与 `unit-nft-native-abi-bot02-independent/REVIEW.md`。两目标分别 pin 自身已独审事实；相同 schema/hash 不替代机器身份。它们仅证明各自历史私有 netns 中固定 CLI→JSON、exclusive 同名冲突 batch、后续语义失败终态与 fresh handle 删除案例。

Task1 中“bot02 原生 ABI 未实测”的文字已过时，此文与当前源码更新该限定；Task1 归档报告保留原观察时间，不被改写。固定案例不证明通用交易原子性、独立 kernel 提交、JSON 原生输入、host 当前状态或流量隔离。source/tool/kernel/host/scope 改变需重核。无 daemon/service/lock/状态库/Broker/自动持久化、reboot 或 worker 启动。实际 canary、管理 SSH/root listener、IPv4/IPv6 计数与保留/删除决定均另行审查和授权。

# 第四阶段：原生恢复、投影发布与阶段复盘

返回[全景入口](README.md)｜前阶段历史见[第三阶段实施状态](IMPLEMENTATION_STATUS.md)。

记录日期：2026-11-05；采证宿主 MBP；私有证据运行号 `20261105-phase4`。本阶段整体 **PARTIAL**。下列结果只对记录时刻和所选实例成立，不代替正式任务状态或人类最终接受。

## 已落地的投影链

Dashboard 原发布树被原地修改：清单预期 244 个文件，实际 245 个；模板摘要改变并增加了备份文件，身份校验报 `release_tree_hash_mismatch`。原生服务持续启动失败。完整前驱通过校验，但直接恢复会暂时失去两项合法采集修复。

本轮先经原生 restore 恢复完整前驱，再从真实历史 Git 提交重建保留两项采集修复的发布，最后只发布已审阅的 FIB-02 两项资产。每步使用原生发布器，分别核完整树、非选中文件继承、所选摘要和稳定运行实例。旧损坏发布树保留用于审计，没有重算其清单掩盖修改。

最终代码为 `17afa5408a01b164af14be4c559f615766715025`，publication ID 为 `0c898071716f40368528150bcb2e4b02`。独立验收取得同 PID 超过 15 秒、实际解释器与工作目录一致的证据；既有 producer 随后自然生成绑定最终代码的新 revision。manifest 与三份 artifact 摘要通过，内容为 `BOUND_FRESH`、租约为 `VALID`，实际 HTTP、SSE 和访问边界检查通过。HTTP 页面有原生脚本注入，不能要求响应逐字等于磁盘页面。

这些结论来自 `projection/operation-approved.json`、逐阶段 `stage*-native.json`、稳定性回执及 `projection/projection-runtime-acceptance.json`，并非仅依据 HTTP 200。最近健康回退点是保留两项采集修复的 repair 发布；未来回退仍须先核当前 previous 与完整性，不得反复盲调 restore。

## Fleet 恢复与当前边界

只读证据确认原同步链仍在运行，但源端当前可用会话域没有采集任务，生产快照仍旧。历史停机原因没有证明。手工生产 canary 因缺并发保护被撤回，未写生产状态或 history。

经过独立审阅，首次尝试用原 plist 注册同 uid 的原生任务。系统返回错误 5，回查确认没有注册服务、没有采集 writer。随后根据本机官方会话文档，独立审查并执行一次同一原 plist 的 Background 加载；命令返回 0，但完整回读仍无注册服务，裁决仍为 `UNKNOWN`，不能当作恢复成功。两次尝试各自留存回执，未继续换命令试探，未手工覆盖生产状态。持续生产采集、同步和实际读面仍待验收。

最终独立回查确认当前可核域与进程上下文没有该任务或采集进程，生产 state/history 的摘要、大小和修改时间均与尝试前一致，没有新自然样本。该线为 **BLOCKED**，具体系统拒绝原因仍 `UNPROVEN`；可用 GUI 用户会话是后续待核条件，不能承诺登录即可修好。依据为 `fleet/native-load-final-reconcile-independent.json` 与会话回查回执。

## FIB-03 并行补证

四个选定实例（fullrefresh、republisher、materialize、dashboard）分别核对声明、实际注册、入口摘要、源码引用和状态根，结果见 `fib03-lineage.json`。四实例均有实际注册；三份脚本入口与各自 Git HEAD blob 一致，不能因此推定完整依赖树来源一致。fullrefresh 已有自然 `publish_ok`，dashboard 有上述实际验收；materialize 保留了内容时间，但观测到的 prod 副本仍为旧 revision。

声明中的旧 dashboard 入口／日志、materialize 的 mini-only 描述已点名；本轮未改 registry 或启动项。republisher 历史输入输出完整继承及进程完整依赖树来源仍为 `UNPROVABLE`，没有为了统一名称而合并源码、安装或状态根。

## 尚未完成

| 项目 | 当前证据与后续条件 |
|---|---|
| 浏览器 | 实际工具返回 `The browser access host is unavailable`；页面渲染未验证，API/SSE 通过不能替代 |
| 复制时钟 | Dashboard 保持原配置，副本显示 `UNCONFIGURED`；环境变量可能传递到子进程，影响未证明前保持 HOLD |
| 大小合同 | Reader 64 MiB 与 HTTP/测试 32 MiB 的两项既有失败未修；32 MiB 收敛提案已准备，当前样本均在界内，但新增源码范围尚未准入 |
| 正式交付 | 本阶段无新增 commit、push 或 merge；没有把 BET 记为 complete，也没有接管他人 claim |

## 阶段复盘与下一批顺序

1. 不可变发布树不得原地修补。修复从真实 Git 来源经原生发布向前推进，每阶段保留可验证健康回退点。
2. 源码、夹具、注册、稳定进程、自然生产、摘要绑定、API、浏览器和人类接受分别记录。任何一层通过都不自动补齐其他层。
3. 恢复原生唯一 writer，再观察自然周期；同步健康与聚合文件时间均不能证明逐对象观测新鲜。
4. 先完成 Fleet 的持续生产证据、浏览器和复制时钟缺口；大小合同走合法新范围后实施。FIB-03 只读补证可并行，生产清单和状态根继续由原系统维护。

完整私有复盘见该运行号下 `PHASE4_RETROSPECTIVE.md`；公开文档仅保留必要版本与证据索引，不复制秘密、完整环境或现场日志。

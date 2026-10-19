# N4 已审源码完整包

本目录归档九个已审源码文件，包含 N4-A 对 inventory 与 SwiftBar consumer 两入口的相邻真实脚本路径绑定修正。`independent_review: APPROVED` 表示九文件源码审查链已通过；此次归档冻结后仍须独立复核。

状态为 `OFFLINE_VERIFIED_NOT_DEPLOYED`，未部署、未安装 runtime，不含真实 policy。策略绑定为 `SCRIPT_REALPATH_ADJACENT`；运行策略须私有提供。本源码包不包含 Python、PyYAML 或其他 runtime 依赖，不能视为整个 runtime 自包含。

N2/N3 冻结，其 manifest 依赖 SHA 与九文件代码 SHA 不可漂移。`candidate-manifest.json` 列出完整来源、基线、固定候选摘要与执行位；静态 CI 独立固定这些值。

旧通知与服务端口功能未迁移。完整普通入口含 API/网络行为，不可作为 cache-only 入口执行。非活跃安装及 Python、PyYAML、策略的独立 pin 按 `docs/NATIVE_FLEET_RELEASE_PLAN.md` 办理。

本包只做静态语法和完整性检查，不声称整库 lint 通过：原 fleet_view.py 三个 F401 保留。

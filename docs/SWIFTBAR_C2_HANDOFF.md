# SwiftBar N4-C2 数据链交接

更新时间：2026-10-20。本文与 [Studio/SwiftBar现场核验](2026-10-20-STUDIO-SWIFTBAR-STATUS.md) 共同记录当前来源、缓存和运行入口。对应说明会同步到 MBP dotfiles 隔离分支的 `sharedconf/ClashConfig/swiftbar/README.md`。

## 目标数据链

```text
受控 collector → fleet-states + fleet-metrics + reasons sidecars
              → 固定 helper/policy/C2 pins
              → SwiftBar / Dashboard / Inventory 只读 renderer
```

三种 reader 共用配对解析、TTL、recovery 和 UNKNOWN 语义。展示入口只能读取缓存；缺失、过期、摘要错配或 recovery 阻断时显示 UNKNOWN，不回退为0、不启动 collector。真实采集只由既有受控周期执行。C2候选中的端口探测与通知保持禁用。

## 当前来源与现场状态

- dotfiles 主树仍在 `main`，HEAD `eb51d6d`；`proxy-fleet.30s.sh` 原版 SHA-256 为 `ad991709170f6861d77b8fc8340cf93183c69c700e82a9aac216ced91fdae395`。主树现有的 `web-access` submodule dirty 状态未触碰。
- 新候选在 `codex/swiftbar-data-update-20261020` 隔离 worktree，基于上述主树 HEAD。N4-C2 manifest、9个固定源码、两个 README 已归档；工作副本中的活跃脚本与归档字节按manifest逐项校验。
- MBP 上 SwiftBar App 运行中，但插件目录仅有 `ai-scene.5m.sh` 和 `toolchain.5m.sh`，没有 fleet 插件。旧 `fleet-states` 与 `fleet-metrics` 文件存在；C2 的两个 reasons sidecar 缺失。
- 本次没有刷新舰队缓存、运行旧 collector、启动通知或端口探测。源代码候选不等于 SwiftBar 已加载，也不等于数据新鲜。

## 部署门禁

work-agent 的 C2 Task2B 与方案C仍未完成 installer/readback 路径保护，因此这份 worktree 是源码候选，尚不能安装或激活。接续时需先完成方案C、做一次新鲜目标机预检，按新摘要只创建非活跃 release，并逐项验证3个 plan、3个 cache-only reader、2个 collect 拒绝和wrapper负例。随后才能另行审议唯一 writer、真实周期和SwiftBar加载。通知及端口策略仍须单独授权。

目标仓库没有密钥、订阅、缓存内容或本地policy副本；运行时数据留在目标机私有目录。

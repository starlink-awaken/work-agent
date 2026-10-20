# GitHub 管理与维护

复用已有私有仓库 `starlink-awaken/work-agent`。本轮筹备从 `prep/omo-studio-20261019` 分支交付草稿 PR，保留 main 历史。原始资料、现场证据、密钥与模型不上传。

## 状态与责任

- GitHub 阶段 Issue 管理 B0–B6 交付与阻断项；61个WP等候选编号作为其清单锚点，避免另造61个运行任务。
- `.omo/task-pool.json` 保存版本化计划及依赖，默认候选未完成。原生执行 Task/Run/Claim 由既有 OMO 创建并通过链接引用。
- PR 必须说明问题、改动、真实检查与未跑项；部署另外附 host/install SHA/config digest/service check/rollback receipt。
- 不以演示 PASS、transport ack、HTTP200 或草稿PR当部署/业务完成。

## 日常流程

1. 从阶段 Issue 选最小交付；确认目标主机与写路径；多任务用独立 worktree。
2. 更新代码/配置和相关文档；执行 `python3 scripts/project_check.py`，并完成该变更专属检查。
3. 检查暂存文件名单及敏感项；遵守真实 Git hooks，不绕过失败。
4. 创建草稿 PR，CI通过后转待审；人工决定合并/发布。
5. 受控部署固定 SHA，保存实际运行回执；只在验收范围内关闭 Issue。

## 检查与更新频率

仓库 CI 只运行 stdlib 项目检查和 shell语法，不接触远程节点、凭据或模型。每周复核依赖锁、来源和服务状态；每双周看真实价值与注意力负担；备份清理在真实恢复演练后单独决定。API/模型供应链更新先做 manifest diff，再在 shadow 环境验收。

# HOP3 本地工具主树集成最终独立核验

结论：**本轮9文件源码增量与证据一致性 PASS**，未解决的本轮代码审查发现：0。**全仓plan coverage为PARTIAL / drifted=true**，仍有6个探针未登记、41个面未匹配sweep；不将本轮PASS扩写为全仓通过。

范围：只读核对主树最终字节、已经存在的测试/只读校验回执及三处本轮文档增量。未执行suite、SSH、网络、传输、health、pmset或历史包读取；未修改source/docs/真实state、未commit/push。唯一写入为本报告，保留主树全部他人dirty改动。

## 主树最终字节：9/9 PASS

逐个计算主树文件SHA256，同时比对正式独立审查 `/tmp/hop3-local-tools-hardening-review.md` 与 `.omo/evidence/hop3-local-tools-integration-20261107.json` 的对应摘要；三方全部相等。

| 路径 | SHA256 | 结果 |
|---|---|---|
| ops/studio/pull-backups.sh | 77ad456136152d3da8adb5c54aea24171eafa42b4c09ae4d2c812f6255f8ebfb | PASS |
| ops/studio/backup_pull.py | e2780487fbd2c3361f97c6890d16f8d51243bf7baa7837d1deea0199292b7203 | PASS |
| ops/studio/health.py | 5890442e6aa7fe907357ba2243a8b245fcf465dd8a2ba16425353c28fd876016 | PASS |
| ops/studio/README.md | 8aeeb6537690749ab72ab8401a5464c1ad3d9dc0cc4b51cb648ed9f4c78660f8 | PASS |
| tests/test_studio_backup_pull.py | fe4a129804daefc037c25d71cc239feed1d351680cd9c6b8d2bd227faf2b1290 | PASS |
| tests/test_restore_drill_audit.py | 21ca9ae523e42bd4aa922955718fc7514561ec20a8098710bae3140d62754c58 | PASS |
| scripts/compute_capability_probe.py | 251ad25765a3e10cc95c7277b88c98862bb802eff4f5fcf950c4c13f15d66d44 | PASS |
| tests/test_compute_probe_transport.py | 31d500e49597587c96e540072c243ff52ddd6568558052ca8eeb9ceb8eff35bf | PASS |
| tests/test_compute_capability_probe.py | 2050625ac4abd4f6e86596924e71294200e1d07c8d0a3244963dcfb27a791225 | PASS |

仓内正式审查副本 `.omo/evidence/hop3-local-tools-code-review-20261107.md` 与原审查报告逐字节相等（SHA256 `fc67742237eddb7c13e3654c421c473e7d1e7fdf71bbe94f1dcde8ce37740c81`）。

## 集成回执与原始结果：PASS

对 `.omo/evidence/hop3-local-tools-integration-20261107.json` 做8项自动化只读字段对账，8/8 PASS：

- `.omo/evidence/hop3-backup-tool-tests-20261107.txt`确有`Ran 147 tests in 15.839s`及`OK`，与集成回执完全一致。日志中的argparse错误为负向合同测试输出，最终suite结果为OK；恢复审计输出中的旧NOT_RUN/硬编码来自临时夹具路径，不是主树新实现或真实备份状态。
- `.omo/evidence/hop3-compute-action-tests-20261107.txt`确有`Ran 99 tests in 0.407s`、`OK`、`GUARD_BLOCKED_SSH_CALLS=0`；集成回执中的99/PASS/guard0一致。147+99=246，与STATE头部总数一致。
- `.omo/evidence/hop3-backup-tool-live-readonly-20261107.json`外层与内部verification_process均status=OK、returncode=0；嵌套实际入口JSON为`LOCAL_ARCHIVE_DIGESTS_VERIFIED`、verified_archive_count=3，与集成回执一致。
- 只读回执的`content_modes_mtimes_entries_unchanged=true`与集成回执一致；其输入指纹为`efc3a243d27920d1566202e15ea4e2b2d035c8b2b6a0f00dfdfe802a5dcba449`。本核验只确认已有回执之间一致，没有再次读取历史包或重新构造前后快照。
- 只读回执`network_or_sync_requested=false`；源身份UNKNOWN、物理故障域UNPROVEN、覆盖UNKNOWN、restore_validation_performed=false，与集成回执一致。
- 集成回执保留早期未mock SSH与默认home读取偏离，未将最终guard0追溯成全程零SSH。
- 集成回执明确runtime_deployment_performed=false、commit_or_push_performed=false、ops_candidate_still_unpublished=true、overall_goal_complete=false。

测试执行属于root的实际运行，本核验未重跑suite。集成回执additional_checks将project_check限定为PASS_61_PREPARATION_ONLY、git_diff_check为PASS；本核验未将这些结果冒充自己运行或额外执行检查。

## 文档增量边界：3/3 PASS

- `docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md:188`起末节将本轮明确限定为9文件本地源码回填、147+99定向合同和历史三包一致性；保留当前来源、物理故障域、覆盖和恢复未证，不运行真实同步/完整health/部署/切换，Ops候选未发布，S00现场验收及整体任务未完成。
- `tasks/PROGRESS.md:3722`起末节与上述证据相符：9文件、147/15.839s、99/guard0、CLEAR/APPROVE、P2关闭；原清单/权限/调度保持，真实同步/部署/提交未做，来源/恢复仍未验收，后续由原owner发布完整依赖。
- `.omo/STATE.md:7`仅记录246定向测试和三历史包只读摘要通过，明确现场恢复与部署未验收，不替代正式Broker状态。

## 补充plan coverage核对：PARTIAL / drifted=true

此补读发生在前述9文件核验之后，仅重读新增集成additional_checks、原coverage JSON summary和两文档末尾附加检查段，没有重查9文件或运行suite/SSH。

`.omo/evidence/hop3-local-tools-plan-coverage-20261107.json`的summary与集成回执additional_checks.plan_coverage逐项相等：

| 字段 | 原coverage summary | integration additional_checks | 结果 |
|---|---|---|---|
| drifted | true | true | 一致 |
| missing_references | 0 | 0 | 一致 |
| unregistered_probes | 6 | 6 | 一致 |
| opt_in_faces_not_run_by_sweep | 41 | 41 | 一致 |

该命令虽由root报告exit0，summary明确存在漂移；结论为规划声明/覆盖面仍有缺口，不代表运行态验证通过。集成回执scope也明确为additional_repository_declaration_reading_not_a_runtime_validation。

`HOME_OFFICE_V3_INTEGRATION.md`与`tasks/PROGRESS.md`最后附加段均如实保留上述6/41/0和drifted=true，明确不根据exit0声称全仓全绿，相关登记表与sweep未在本轮修改/接管，留原owner核对。该限定与原JSON一致，未夸大本轮成果。

本次PASS适用于已审源码主树集成与已有证据/文档的一致性；不构成双Studio运行态、真实SSH信任、远端writer、独立恢复或整体交付验收。

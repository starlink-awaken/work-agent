# 舰队四机只读巡检 — 数据底稿（2026-11-08 21:10-21:12 采集，全部只读）

任务：只读巡检 mini / studio-home / unit-studio / MBP。未做任何写操作。
对照源：/Users/xiamingxing/Project/fleet-ops/inventory/hosts.toml

## 最终状态表

| 机器 | 磁盘水位 | swap | 内存 | 系统 | uptime / load1 | brew 落后 |
|---|---|---|---|---|---|---|
| MBP (infer-01) | Data 54% (975G/1.8T); Model盘 67% (1.2T/1.9T); MODEL-STORE 空 | 0/0 | 128G free 56% | 27.2 (26B123) | 1d47m / 3.18 | 15 (auto-update 口径) |
| mini (control-01) | Data 62% (256G/460G); Lex 8% | 1.74G/3.07G (56%) | 24G free 69% | 27.0 (26A428) | 3d8h / 1.98 | 4 |
| studio-home (studio-01) | Data 16%; SHAREDMODEL 45%; MOVESPEED 7%; SHAREDWORK 空 | 0/0 | 64G free 95% | 27.0.1 (26A434) | 1d14h / 1.46 | 44 |
| unit-studio (unit-studio-01) | Data 11% (94G/926G); Model 3% (27G/931G) | 0/0 | 64G free 67% | 27.2 (26B123) | 3d10h / 1.59 | 39 |

brew 计数口径：mini/studio-home/unit-studio 带 HOMEBREW_NO_AUTO_UPDATE=1；MBP 15 为首条命令自然完成（auto-update 后）口径。
MBP df 需 /bin/df（本机 df 被 shell 别名为 duf）。

## 与 hosts.toml 历史对照
- mini (2026-11-04 体检): Data 75%→62% 改善(-13pp); free 37%→69% 改善; swap 96%→56% 改善。但 uptime 仅 3d8h ⇒ 期间重启过，3 天重新积 1.7G swap ⇒ 积累是持续行为，非纯陈年。"数据无备份 P1" 本次未复核(超范围)。
- studio-home: hosts.toml 2026-11-08 "TS 已自愈/SSH 可用" —— 本次 ssh 多命令全通，一致。全绿。
- unit-studio: 登记 "931G Model 盘 + oMLX 推理" —— Model 盘实测仅 27G/3%，与推理主力预期落差大。
- MBP: notes 挂账 :3425 magpie 公网 v6 暴露(pf 挡板已备需 sudo 未上, 2026-11-07 记录)。本次未测端口(超范围)。

## 异常清单
1. [中] mini swap 持续积累: 24G 内存扛 T0 中枢+writer, 3 天积 1.7G/3.07G。非救火，中期需关注。
2. [低] brew 落后: studio-home 44 / unit-studio 39 明显落后; mini 4 / MBP 15。
3. [低] 版本碎片: 27.0 / 27.0.1 / 27.2 三版本并存, mini(T0) 最老 27.0。
4. [信息] unit-studio Model 盘 3% 利用率 vs 推理主力登记不匹配。
5. [信息] MBP Model 盘 67% 为全舰队最高单卷水位。
6. [运维提示] unit-studio 裸跑 brew outdated 无 NO_AUTO_UPDATE 会卡 >5min(auto-update 慢); 通道本身 SSH_OK 秒回。后续脚本必须带 NO_AUTO_UPDATE。
7. [挂账未闭环, 来自 hosts.toml, 本次未复测] MBP :3425 公网 v6 暴露; mini 数据无备份 P1。

## 过程记录（踩坑）
- 首轮四机批量命令的输出被 RTK 截断，尾部 sw_vers/uptime/brew 全丢 ⇒ 已逐台补跑短命令。
- MBP df 别名 duf ⇒ /bin/df 绕过。
- unit-studio 首轮 ssh 因远端 brew auto-update 卡死 ⇒ TaskStop 后改 NO_AUTO_UPDATE 重采。

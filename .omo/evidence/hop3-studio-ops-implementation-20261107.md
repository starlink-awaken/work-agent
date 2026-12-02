# HOP3/S00 Ops Darwin 观测适配实现待审

所有实现仅在隔离 worktree `/Users/xiamingxing/.codex/worktrees/57eb/work-agent`。
未 commit/push/部署；未真实网络、SSH、ping、nc、通知、温控动作；未调用真实 cycle。主循环合同只使用临时 state 根、替身 collector/alert。

## 根因与改动
- main 与 collect_all_metrics 传递已有 ssh_user/key_path；旧 IP-only public 调用保持 root/shared-key 默认。
- 新 collectors/remote_readings.py 为固定只读远端协议和数值解析唯一实现，实际 uname -s 分 Linux/Darwin，LC_ALL=C。
- Linux 保留 proc loadavg / MemAvailable 和 df -Pk。Darwin 用 sysctl vm.loadavg/hw.memsize、vm_stat 实际页大小与 free+inactive 页、df -Pk。
- Darwin 内存占比=(total-(free+inactive)*page_size)/total，并非系统内存压力；CPU 为 1m load average。
- SSH StrictHostKeyChecking=yes / UpdateHostKeys=no / BatchMode=yes；验证 IP/user/key，固定远端命令，无 sudo，无任意命令入口。
- 新 node_observation.py 用共享 _bounded_read 逐工具有界调用；node_health.sh 为固定入口。ping/nc 错误单独保留 unknown，不阻断 SSH；SSH 非零即丢弃 stdout。
- 未知系统/缺 end 标记/截断协议不接受；按 tag 保留空字段，无三行 legacy 解析兜底；各指标独立未知，拒绝 NaN/Inf/负值/超界比例/反向磁盘容量。
- 网络负观察只有 SSH 255+TCP负+明确 connection refused/timed out/no route 诊断才产生本次 offline，不推断关机。认证/hostkey/本地 UID/collector 失败均 unknown。
- unknown 贯穿 main → SQLite NULL → dashboard JSON null → SwiftBar ? 与未知计数；unknown 不触发 offline/recovered 翻转。
- upsert 静态档案不写 heartbeat，新增档案 online=NULL；仅当前在线正证据刷新 last_heartbeat，未知与失败保留上次成功时间。
- 热阈值/温控动作/通知策略不变；未知节点不进入既有在线温控池。

## 文件
修改：scripts/ops_engine/collectors/health_check.py、resource_monitor.py、scripts/ops_engine/scripts/node_health.sh、main.py、db/models.py、localbrain-ops.5m.sh、README.md、tests/test_ops_engine.py。
新增：scripts/ops_engine/collectors/remote_readings.py、node_observation.py。
注意：scripts/_bounded_read.py 是 root 预先复制的只读依赖，本 agent 没有修改。

## 验证
- 现有 baseline：52 项，1 个既有失败（共享 helper 已新增 signal/selectors，而旧 stdlib allowlist 未涵盖）。
- 实跑红回归 `/tmp/hop3-adapter-red.log`：55 项，3 失败（既有白名单 + 非有限数值 + 空字段错位）。当时新增静态 heartbeat 合同已绿，此项没有声称红转绿。
- 最终 `/usr/bin/python3` 3.9.6：test_ops_engine.py 68/68 PASS（最终日志 `/tmp/hop3-adapter-py39.log`）。
- test_thermal_guard.py 12/12 PASS（`/tmp/hop3-adapter-thermal.log`）。动作日志来自 monkeypatched fake 通道，不是真实关机。
- test_bounded_subprocess_contract.py 19/19 PASS（`/tmp/hop3-adapter-bounded.log`）。
- bash -n 两个改动 shell 入口 PASS；git diff --check PASS。
- Darwin 16KiB/缺页头：实际执行固定 remote shell，uname/hostname/sysctl/vm_stat/df 全部临时可执行替身。
- 覆盖 Linux tagged、部分字段、locale、NaN/Inf/负值、非零 SSH 伪 stdout、ping失败/超时但SSH成功、UID未知、main/DB/snapshot/UI三态、已知状态翻转仍告警、节点SSH配置传递。

## 待审与边界
- root 独立审查尚未完成，此报告不是验收批准。
- 没有真实 Studio/单位网络功能回执，也没有部署；主树 live-source 变更可能立即被已有 launchd 周期读取，回填必须按发布边界处理。
- 历史数据库已有 heartbeat/online 值没有批量清洗；新周期未知会更新 NULL，而旧 heartbeat 保留为历史成功时间。这里没有伪称已有两台 Studio 当前在线。
- 没有测温、不启服务、不推理。Darwin 内存是明确说明的占比口径，不替代 memory_pressure。

## 独立审查后补验与冻结

- shell wrapper 固定 `/usr/bin/python3`，网络工具仍按原 PATH 替身测试；未改全局 PATH。
- main 仅接受 strict bool；数字 1/0 不当在线证据。
- 新测试已置于 unittest.main 前，系统 Python 3.9.6 直接执行 `tests/test_ops_engine.py`，71/71 PASS（`/tmp/hop3-adapter-final.log`）。
- Linux 新增真实执行共享 remote CMD 的全工具替身正例，以及内存 reader 非零但 stdout 伪合法的负例；后者内存 null，load/disk 正常，无字段错位。
- bash -n、git diff --check PASS。未部署，待 reviewer 复核。

冻结 SHA256（本 agent 最后写入之后）：

`scripts/ops_engine/collectors/health_check.py` `80baa198728da74cf7adb675753d3a985550ef935d193f285375ab7da977daeb`

`scripts/ops_engine/collectors/resource_monitor.py` `93da1faae3e954e6085ba9e063c5abaf3fd93875a77e2b00c9e1f28c91894a2e`

`scripts/ops_engine/collectors/remote_readings.py` `b05091953ae9c113aa15e9b2538450be208ab78bd1d5a111c9f45388be26ed9b`

`scripts/ops_engine/collectors/node_observation.py` `a7ceee216a5b8796994f091ca7bdf77e53344b7feb9ca9ee037cf8987c9958a3`

`scripts/ops_engine/scripts/node_health.sh` `c28920994a3a5c0876022e89a0b98dfc487c83cac127c451884bd26ec38363b5`

`scripts/ops_engine/main.py` `b02d7afea1306a4bd70e64a2350d421a6e693f86a07a567bbb3636e3db8baa67`

`scripts/ops_engine/db/models.py` `db4192300cedc42934f57e126dc0056e00df5d85b972c4431cbaf77a7e7bb49b`

`scripts/ops_engine/localbrain-ops.5m.sh` `71ea4b4b57d684339210b53d0f978785d2fc7b8c1ba1681b8134008f20543fdc`

`scripts/ops_engine/README.md` `21243852643b783e876f52374722ed554c5c6d2145f34f85f244b3d6dd750681`

`tests/test_ops_engine.py` `e0aeb20501d08889bd7f74f6603a15af2e76da92c22634e19b245d932411f9b6`


## 最终替代冻结（以本节为准）

修复 resource_monitor 绝对路径孤立导入依赖：显式加入 ops_engine 包根；新增系统 Python `-I`/cwd=/、runpy 非main入口合同，未采样。系统Python3.9直接入口最终72/72 PASS，git diff --check PASS。下列摘要覆盖前节冻结。

`scripts/ops_engine/collectors/health_check.py` `80baa198728da74cf7adb675753d3a985550ef935d193f285375ab7da977daeb`

`scripts/ops_engine/collectors/resource_monitor.py` `a3467517ab0ee2c935313561f5c5f8588adbfdaef411b6aac82c745c15772087`

`scripts/ops_engine/collectors/remote_readings.py` `b05091953ae9c113aa15e9b2538450be208ab78bd1d5a111c9f45388be26ed9b`

`scripts/ops_engine/collectors/node_observation.py` `a7ceee216a5b8796994f091ca7bdf77e53344b7feb9ca9ee037cf8987c9958a3`

`scripts/ops_engine/scripts/node_health.sh` `c28920994a3a5c0876022e89a0b98dfc487c83cac127c451884bd26ec38363b5`

`scripts/ops_engine/main.py` `b02d7afea1306a4bd70e64a2350d421a6e693f86a07a567bbb3636e3db8baa67`

`scripts/ops_engine/db/models.py` `db4192300cedc42934f57e126dc0056e00df5d85b972c4431cbaf77a7e7bb49b`

`scripts/ops_engine/localbrain-ops.5m.sh` `71ea4b4b57d684339210b53d0f978785d2fc7b8c1ba1681b8134008f20543fdc`

`scripts/ops_engine/README.md` `21243852643b783e876f52374722ed554c5c6d2145f34f85f244b3d6dd750681`

`tests/test_ops_engine.py` `89d4b23fdd46488d9a432468c3547faeeb15d0777ddf873014f5bddc616e25b7`


## 最终冻结 V3（覆盖前述冻结）

health_check 同样显式加入 ops_engine 包根，新增 Python -I/runpy 非main后 fake run_compat 调用 is_node_alive 的行为合同，无网络。系统Python3.9直接入口73/73 PASS，git diff --check PASS。

`scripts/ops_engine/collectors/health_check.py` `66648b435ca945747f0856a9eaf643bb204afeb00f73e83ad14c4a186a290a85`

`scripts/ops_engine/collectors/resource_monitor.py` `a3467517ab0ee2c935313561f5c5f8588adbfdaef411b6aac82c745c15772087`

`scripts/ops_engine/collectors/remote_readings.py` `b05091953ae9c113aa15e9b2538450be208ab78bd1d5a111c9f45388be26ed9b`

`scripts/ops_engine/collectors/node_observation.py` `a7ceee216a5b8796994f091ca7bdf77e53344b7feb9ca9ee037cf8987c9958a3`

`scripts/ops_engine/scripts/node_health.sh` `c28920994a3a5c0876022e89a0b98dfc487c83cac127c451884bd26ec38363b5`

`scripts/ops_engine/main.py` `b02d7afea1306a4bd70e64a2350d421a6e693f86a07a567bbb3636e3db8baa67`

`scripts/ops_engine/db/models.py` `db4192300cedc42934f57e126dc0056e00df5d85b972c4431cbaf77a7e7bb49b`

`scripts/ops_engine/localbrain-ops.5m.sh` `71ea4b4b57d684339210b53d0f978785d2fc7b8c1ba1681b8134008f20543fdc`

`scripts/ops_engine/README.md` `21243852643b783e876f52374722ed554c5c6d2145f34f85f244b3d6dd750681`

`tests/test_ops_engine.py` `e91fe5e354337fa7191ab169c0b60c0246b1ecc8602451e7d07895eaf4ab557b`


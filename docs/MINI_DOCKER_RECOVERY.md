# mini Docker Desktop 数据盘迁移恢复

2026-10-19，Asia/Shanghai。用户要求修复mini因4TB外置盘移到Studio而失效的Docker。本次把原数据迁回mini保留的Model卷。本次未修改Studio Colima。

## 结果

Docker Desktop已经正常运行，daemon可读；使用迁移后的原Docker.raw，保留11个既有镜像和1个既有卷，现有容器数为0。没有factory reset、prune、删除镜像/卷、创建空白数据盘、启动测试容器或执行任务。

| 项目 | 实测 |
| --- | --- |
| 目标主机 | Mac-mini，UID502 |
| Docker Desktop | 4.95.0 (242831) |
| Engine | 29.8.2，linux/arm64 |
| 保留参数 | Cpus=5，MemoryMiB=6144，DiskSizeMiB=131072，AutoStart=true |
| daemon资源 | NCPU=5；MemTotal=6,210,437,120字节 |
| 新DataFolder | `/Volumes/Model/docker-desktop-mini-20261019` |
| 原数据源 | Studio：`/Volumes/SHAREDMODEL/DockerDesktop/Docker.raw` |
| 数据盘逻辑大小 | 137,438,953,472字节，128GiB |
| 目标启动前实占 | 4,302,405,632字节，约4.01GiB |
| 真实清单 | 11镜像、0容器、1卷；0运行容器 |
| 数据盘使用证据 | lsof显示虚拟机进程打开新路径Docker.raw |

仅核对镜像/卷元数据，详细名称留本机私有回执；未读取卷内私密内容、容器env或验证各镜像业务功能。

## 数据一致性与过程

1. 操作前确认mini没有Desktop/backend进程及desktop-linux socket，仅保留系统特权vmnetd helper。目标新目录不存在，Model卷可用640GiB；内盘未用作数据盘。Studio原盘无打开者，源目录仅一个Docker.raw。
2. 原配置`~/Library/Group Containers/group.com.docker/settings-store.json`复制到私有目录，备份权限600。实际CPU字段为`Cpus`，保留原资源参数。
3. 新建独立目标目录，使用稀疏复制：

   ```sh
   /usr/bin/rsync -aS -z --rsync-path=/opt/homebrew/bin/rsync --stats \
     studio:/Volumes/SHAREDMODEL/DockerDesktop/ \
     /Volumes/Model/docker-desktop-mini-20261019/
   ```

   mini本机不存在预期的`/opt/homebrew/bin/rsync`，首次路径调用返回127，未复制或改配置；随后使用系统openrsync（protocol29、2.6.9兼容），远端显式指定Homebrew rsync，成功返回0。未为此安装工具。日志留私有目录；没有128GiB实写铺盘。
4. 复制完成后，顺序对Studio源、mini目标各读取完整128GiB逻辑内容计算SHA-256，包含稀疏零区。源约56秒，目标约59秒，结果完全一致：

   ```text
   9ec3f2cacd34a7503f86c8b96c5b17b4c9b59c92428fcc20ca445589f6fdc918
   ```

   源size/mtime_ns在哈希前后相同。源mtime_ns为`1792409644395293413`，复制后及Docker启动后源秒级mtime仍为`1792409644`，源保持原样。系统openrsync把目标mtime保留到秒（`1792409644000000000`纳秒表示），内容一致性由完整SHA证明。
5. 改配置前再次确认backend未运行、原配置字节与备份相同。原子写入JSON，仅`DataFolder`的语义值改变，所有其他字段保留；读回确认资源参数不变。
6. `open -a Docker`正常启动，随后`docker desktop status`返回running；`docker --context desktop-linux version/info/ps -a/image ls/volume ls`均成功。lsof确认新盘实际被使用；无新增隐私权限或本机认证阻断。

启动后的Docker.raw会发生正常运行写入，启动前一致性校验记录作为迁移证据；不声称运行中的目标仍与离线源逐字节相同。

## 私有回执与恢复边界

所有私有回执仅落在本机ignored目录：

`/Users/xiamingxing/Project/work-agent/reports/local/2026-10-19/docker-mini-recovery/`

- `settings-store.before.json`：原设置，权限600。
- `rsync.log`：成功复制统计，权限600。
- `source-sha.json`、`target-sha.json`：启动前完整摘要、大小、时间与耗时，权限600。
- `receipt.json`：UTC时间、选定配置、daemon版本与完整真实元数据清单，权限600；内部路径和名字不外发。

原Studio Docker.raw保留不动，不能把它误认为日常同步副本；两端现在是独立数据，后续不得同时把它们作为同一个Docker状态运行或反向覆盖。mini依赖Model卷保持挂载且路径稳定。尚未验收mini整机重启、外盘自动挂载、FileVault解锁之后的无人值守恢复。

如需回退，先正常退出mini Docker并确认数据盘无打开者，再明确目标恢复点。原配置指向已经移走的SharedModel盘，直接恢复旧配置会重现故障；只有原卷已在mini正确挂载或改用经过验证的数据副本后才恢复相应路径。回退前保留当前新盘，不删除它，也不覆盖Studio原盘。

本次完成的是迁移、daemon恢复和既有数据目录元数据验收；未运行镜像业务测试、HA操作或新服务，没有commit/push。

## 空闲休眠与唤醒复查

后续复查发现Desktop进程仍在、info/镜像/卷清单可读，但`docker desktop status`报stopped，Docker.raw无打开者。核实没有DOCKER_HOST/DOCKER_CONTEXT等环境覆盖，desktop-linux为本地Unix socket；backend日志明确记录`idle mode activated`。这是空闲资源节约模式，不能把缓存清单可读单独当作VM正在运行，也不能把此时无盘句柄直接当迁移失败。

执行只读`docker --context desktop-linux system df`后正常唤醒，返回11镜像/0容器/1卷/0构建缓存；Desktop状态回到running，lsof确认虚拟化进程以6u打开新路径Docker.raw。`docker desktop start`在空闲时只回答already running，不能单独用于验收唤醒。保留既有空闲策略，未关闭节约模式、创建容器或运行镜像；本次不替代整机重启后的挂载验收。

2026-10-20再次复查：目标仍为Mac-mini，Desktop running；system df仍为11镜像、0容器、1卷，实际数据盘句柄仍指向新路径。私有回执位于`reports/local/2026-10-20/docker-mini-recheck/`。此次仅核元数据与句柄，没有启动容器、清理数据或验证整机重启。

2026-10-20本轮复核：Mac-mini / UID502 / Mac16,11，初始空闲状态为stopped，读取system df后Desktop恢复running；11镜像、0容器、1卷保持，虚拟化进程实际打开`/Volumes/Model/docker-desktop-mini-20261019/Docker.raw`。本轮私有回执为`reports/local/2026-10-20/docker-mini-current/4a6495bf4b72408f822f9b732cf09c11.json`。只核元数据与句柄，未运行容器或进行冷启动验收。

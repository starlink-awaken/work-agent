# 舰队备份与恢复能力只读审计（2026-11-08）

只读审计，未做任何变更。证据来源：MBP 本机 + ssh 实测 mini / studio-home / um870 / bot-05 + work-agent、fleet-ops 仓库文档。

## 一、资产 × 备份覆盖矩阵

| 数据资产 | 主副本 | 备份1 | 备份2 | 离机/异地 | 新鲜度（2026-11-08 实测） |
|---|---|---|---|---|---|
| fleet-ops 仓库（含 hosts.toml） | MBP ~/Project/fleet-ops | GitHub starlink-awaken/fleet-ops | — | GitHub（真异地） | 11-08 15:43 提交，新鲜 |
| omostation 仓库（mini Workspace） | mini | GitHub omostation | — | GitHub（git 追踪面） | 新鲜 |
| omostation runtime/data（event-ledger.sqlite3、cards.db、kos-index.sqlite） | mini ~/Workspace/{runtime,data} | 冷备份（GPG，cold-backup-drill.sh，launchd 未自动注册） | — | MBP ~/Backups/cold-backup-mini | 最近副本 2026-10-10（约 30 天前） |
| work-agent 仓库 | MBP | GitHub work-agent | mini/studio 各有 clone（旧） | GitHub | 新鲜 |
| studio work-agent 运行配置 | studio ~/.local/share/work-agent/config-snapshots | mini ~/Backups/studio-work-agent（03:30 launchd rsync + SHA256 回执，追加不删） | — | mini（第二物理机） | 归档 11-08 20:23 源 / mini 回执 11-08 03:30，27 份，新鲜 |
| dotfiles / clash / ssh / 本机凭据（conf 快照） | 各 Mac 本机 ~/Backups/conf/YYYY-MM-DD | 对端 Mac 互备（conf-backup.sh rsync+link-dest，KEEP 14） | NAS rclone（nas-backup.sh） | 互备=另一台 Mac；NAS=从未成功（401） | MBP 停在 11-03（5 天）；mini 停在 10-30（9 天）；NAS 11-07 三路全 401 |
| fleet-ops sqlite（omostation 状态库） | MBP | ~/.local/share/fleet-ops/backups/sqlite-scheduled（LaunchDaemon 每半小时，runs 快照） | NAS（401 失败） | 无 | 快照 11-08 21:00 新鲜，但只在本机 |
| magpie WebDAV 库 | mini | 活库 rsync 至 MBP inbox-mini（nas-stage.sh，11-07 修订后只同步活库） | NAS（401 失败） | MBP（活库） | 活库镜像 11-07 07:07；140 份历史全库快照只在 mini |
| um870 VM 101/102 | um870 vm-fast | vzdump 21:00 → backup-staging（keep-last=3） | vzdump 22:00 → backup-hdd（keep-last=10，实际是 backup-staging/hdd 子目录=同一块 LVM） | MBP ~/Backups/um870-dump（sync-backups.sh 镜像 keep-last=3 + 48h 告警 + pve-etc 配置 tar） | 11-08 21:00 完成；MBP 镜像 11-07 |
| um870 宿主配置 /etc/pve 等 | um870 | tar 快照 backup-staging/host-config（14 天） | MBP um870-host-config | MBP | 11-07 |
| bot-05 PBS | Docker 容器 ayufan/proxmox-backup-server，datastore backup1 | — | — | — | 空：job list 空、namespace 空、备份组空，仅 10-21 VMID 199 还原演练残留；um870 pvesm 配了 bot-05-pbs 但无 job 使用 |
| studio 模型盘 /Volumes/SHAREDMODEL | studio | 无 | — | — | 850G，模型可重下，非硬单点 |
| Time Machine | MBP：本地盘 HD（595G quota） | — | — | 无（同机盘） | mini / studio-home / unit-studio 均 No destinations configured |

## 二、单点数据清单（丢即没）

1. **mini omostation runtime/data（sqlite 三件套 + 非git数据面）**——唯一异机副本是 10-10 的 GPG 冷备份（约 30 天）；cold-backup-drill.sh 存在但 launchd/cron 未注册常态运行；hosts.toml:35 的"数据无备份(P1短板)"至今未摘，基本仍成立。
2. **MBP fleet-ops sqlite 快照链 + 源库**——全在 MBP 本机，NAS 推送 401；本机盘灾难=库与快照同灭（MBP TM 本地盘同灭）。
3. **conf 快照链的最新状态**——互备两端都停更（MBP 11-03 / mini 10-30），调度入口在两边 crontab/launchd 均找不到（静默死亡）；当前最新可用副本=11-03。dotfiles 有 git 兜底，但 ~/.ssh、.local/etc、clash 运行态快照不在 git。
4. **magpie 140 份历史全库快照**——只在 mini（设计上只同步活库）。
5. **um870 "双备份"是假冗余**——backup-hdd 实为 backup-staging/hdd 子目录，同一 LVM/物理盘；真异机只有 MBP 一份（RPO≈24h，且 MBP 与 um870 同在一处）。
6. **studio work-agent 本地状态（白名单外）**——仅单机；mini 只归档白名单配置。
7. **bot-05**——role=backup 的宿主实际是空 PBS，零备份任务。

## 三、恢复演练记录（grep RECOVERY/restore/runbook + 实测）

- docs/UM870_AUDIT.md:147：VMID 199 经 PBS 还原→启动→SSH→销毁，已验证（2026-10-21，一次性）。
- mini ~/Backups/studio-work-agent/last-sync.json：`"restore_drill": "NOT_RUN"`——配置归档明确记录未演练。
- REPO-SURVEY-20261020："还原演练 90 天提醒永久空转"[已验证]——演练制度假绿。
- docs/MINI_DOCKER_RECOVERY.md：mini Docker 数据盘迁移恢复实战（全量 SHA-256 校验），属迁移非灾备演练。
- cold-backup-drill.sh + cold-backup-passphrase-check + pytest 工具链齐全，但无常态调度；最后真实冷备份 10-10。
- sync-backups.sh 防御性好：源端前置校验防 --delete 删空、48h 新鲜度告警。

## 四、一句结论

最脆的不是"没有备份"，而是三大备份层正在静默失败：conf 互备停更 5 天、NAS rclone 从未成功（401）、bot-05 PBS 是空壳——叠加 mini 的 omostation 数据面唯一异机副本已 30 天，全舰队真实的最后一道防线只剩 GitHub（git 追踪面）和 MBP 这一台机器本身。

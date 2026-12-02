# HOP3/S00 Studio 原生接入只读审计

裁决：PARTIAL。未发起网络连接，未运行 OpsEngine/collector，未修改源码或配置。filesModified=[]（仅产生本报告及同名 JSON）。

## 当前本机证据

两台既有别名 studio、unit-studio 的 ssh -G（StrictHostKeyChecking=yes、UpdateHostKeys=no）均退出 255：No user exists for uid 501。该错误发生于本地，不是目标离线证据。

Ops 状态根和 SQLite 存在；使用 8 秒 bounded 子进程、mode=ro、非 immutable 读取 schema 及仅两 Studio 的节点/历史摘要，见 JSON。未实例化 OpsDatabase（其初始化/连接路径可写）。

## 来源声明与原回执

assets/anchors/Ops 均登记两台为单位域，assets allowed_actions=[] 与 skip_pending_authorization 不能作为绕过家庭云 collector 边界的理由；单位 Ops README 的健康/资源观测范围须单独确认。fleet 的原家庭 Studio 仍为 zone=home，名称和服务说明不能证明当前位置或功能。

HOME_OFFICE_V3_INTEGRATION.md 的 2026-11-07 S00 原回执说明 studio 外置 4.1TB 盘、8000 listener 与 API key 要求；本次未重测。端口与磁盘信息不证明权重完整、模型加载/推理、开机自愈或独立恢复。

## 原生采集前置缺口

health_check.py 只传 IP 与共享 key，node_health.sh 默认 root 并读 Linux /proc；resource_monitor.py 同样固定 root@IP、共享 key 与 /proc，collect_all_metrics 没有消费节点 ssh_user/key_path。节点虽声明 macOS、用户与独立 key，不能据登记推断这条运行路径已支持 Darwin。temp_sensor SSH 代码还使用 StrictHostKeyChecking=no，本次未执行。main 包含写库、通知与热保护动作，不可用来补只读证据。

## 下一可执行动作

先由 owner/admin 恢复正常本地用户上下文，再沿同一原生通道重做严格主机密钥 ssh -G。单位域只读范围核实后，以有界采证逐台核身份、盘/权重、启动解锁、服务与鉴权；Darwin/逐节点 SSH 参数如需实现须进入既有准入。推理功能与独立备份恢复另取真实回执。读不到不得归为 offline。

## 现有数据库摘要

unit-studio 按 hostname/当前地址筛出两行，可能包含地址变更后的历史登记；最新 last_heartbeat=2026-11-07 00:32:14 UTC，is_active=1、is_online=0。两行均无采样 machine_id、disk_total_gb 为空；当前地址的指标、温度、告警历史均为 0。studio 无对应节点和上述历史。schema 没有独立服务 metadata 表。heartbeat 来自引擎登记/更新路径，既非 SSH 身份证据，也不能用历史 is_online=0 宣判当前实机离线。

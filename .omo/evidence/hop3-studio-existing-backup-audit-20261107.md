# HOP3 / S00 原 Studio 既有本地备份证据核验

采样时间：2026-11-07T00:34:46.127415+00:00；采样主机：mbp。

结论：PARTIAL。本机既有配置归档可核；不能据此验收已迁单位的双 Studio 当前数据独立恢复。

## 已有材料
- `/Users/xiamingxing/Library/Application Support/WorkAgent/config-snapshots`：PRESENT；归档 3，回执 3。
  - `20261027T154655.908350Z.tar.gz`：SHA256 `17544546f9194b5a16ea90ecea498a24d30676d9062f8f06672c94efc20d93ec`；回执摘要匹配 True；tar READABLE_ALL_REGULAR_MEMBER_BYTES；常规文件 26，全部字节流读数 138825；现行白名单成员覆盖 4/12；归档内writer白名单 12。机器来源未自证；名称时刻仅作历史线索。
  - `20261027T154656.359437Z.tar.gz`：SHA256 `b3f1847dde72e589d4e942c44a06879857880b43c39eea86422a2adba6416302`；回执摘要匹配 True；tar READABLE_ALL_REGULAR_MEMBER_BYTES；常规文件 26，全部字节流读数 138825；现行白名单成员覆盖 4/12；归档内writer白名单 12。机器来源未自证；名称时刻仅作历史线索。
  - `20261027T154656.790727Z.tar.gz`：SHA256 `4262d60ecd50855739add93f6b27cbfd55cfb65d7abf219eda4c9f250dfafec2`；回执摘要匹配 True；tar READABLE_ALL_REGULAR_MEMBER_BYTES；常规文件 26，全部字节流读数 138825；现行白名单成员覆盖 4/12；归档内writer白名单 12。机器来源未自证；名称时刻仅作历史线索。
- `/Users/xiamingxing/.local/share/work-agent/config-snapshots`：MISSING；归档 None，回执 None。
- `/Users/xiamingxing/Backups/studio-work-agent`：MISSING；归档 None，回执 None。

## 原恢复回执
- `/Users/xiamingxing/.local/share/work-agent/second-host-backup.json`：MISSING；演练字段 不可核。
- `/Users/xiamingxing/Backups/studio-work-agent/last-sync.json`：MISSING；演练字段 不可核。

## 合同与验收边界
- bootstrap-user.py 明确用软链将 pull 的远端源路径接到 snapshot 输出路径，两者有既有引导契约。本机缺该软链，只说明本机没这条安装证据；未读取 Studio 远端，不能判其路径失配，也不据此要求换路径。
- 白名单按存在性选取配置/源文件，回执没有逐文件完整性 manifest。成员未出现不能直接推断备份遗漏。
- 这些是当前宿主的历史配置材料，机器归属缺证；本次没有读取双 Studio 的现场材料。
- 配置副本与模型权重、认证材料、用户/业务数据及整机恢复分别裁决。后三类未获这些配置包覆盖证明；模型与认证明确在 writer 声明射程外。
- 即使归档字节和摘要一致，也仅证明所读历史包完整性；当前双 Studio 的每机来源身份、当前数据范围、异机可取与独立恢复演练仍缺证。
- 全部候选读取/摘要/tar字节流位于 _bounded_read.run_bounded 子进程（30秒总界）；无 SSH、网络、NAS探测、解包、备份/恢复执行、通知或业务状态写入。仅写此 Markdown 与同名 JSON。

源码摘要、逐包统计与明确缺失来源见 JSON。

补充源码观察：pull 自身未显式固定 SSH StrictHostKeyChecking=yes / UpdateHostKeys=no（未读客户端有效配置）；second physical host 是未核物理身份的 scope 常量；--ignore-existing 跳过已有目的文件，后置摘要能发现受回执引用的坏副本，但不会修复。上述为源码边界，不代表发生过实际事故。

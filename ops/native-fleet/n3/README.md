# N3 离线已审候选归档

状态为 OFFLINE_VERIFIED_NOT_DEPLOYED，独立审阅 APPROVED。仅归档安全完整候选，禁止运行此目录替换 live。consumer 的 base_sha256 是已净化基线摘要，不能作为含秘密原始 consumer 的 SHA；不生成原始 consumer diff。

缓存 TTL 为 7200 秒。缺失、过期或摘要不一致显示 UNKNOWN/null；SSH 可达性与业务健康分别解释。policy SHA 与缓存实际字节摘要配对校验，拒绝混配。cache-only 在任何 source、配置读取和联网前分流；Python 使用 -I -B，并从固定脚本位置加载本地模块。SwiftBar 技术错误显示橙色，外层保留退出码。

展示由 bar/阈值色统一为 C/M/D 数字，保留 manual SSH 菜单和登记 metadata。既有实际离线验收从初始 77 条修正至 126 条，另有 18 条外层退出码断言，独立审阅通过。本归档静态检查不重复这些 reader 测试；普通在线入口、GUI 和真实集成未验。

N4 安装 pin、唯一 writer、cron 显式采集、恢复验收、通知与端口迁移仍待完成。CI 只校验 manifest、字节摘要、Python 3.9 AST、shell 及其 Python heredoc 语法，不 import 候选、不执行入口。

补充检查边界：`ruff check scripts/project_check.py`通过；对冻结候选额外执行Ruff时，`fleet_view.py`有3项F401（json、math、re未使用）。归档任务未修改已审源码；这3项保留为后续清理，不把静态语法通过表述为候选整库lint通过。

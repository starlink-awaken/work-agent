# HOP3 Studio fleet 位置小修独立复核

裁决：CLEAR，无发现。仅认可离线 metadata 修正，不代表实机、原生采集或服务验收。

复核对象：/tmp/work-agent-hop3-fleet-location-20261107，相对 HEAD 0b52136。已读实现报告、完整两文件 diff、inventory_gen 的 render 路径与 fleetlib schema；未重跑已由实施者报告通过的 16 项测试。

- inventory/hosts.toml:39 仅 studio-01 zone 从 home 改 lab；第 48 行 notes 在旧文本后追加 2026-11-07 用户位置确认，保留历史 Tailnet 名并明确不代表服务验收。
- 独立 tomllib 逐值比较确认两侧均 29 台、ID 集合一致；仅 studio-01 的 zone/notes 两字段不同，其余 28 台全字段一致。studio-01 的 Tailnet 历史名、IP、aliases、key、role、status 均未变；unit-studio-01 未变。
- generated/nodes.json:29 的唯一差异是 studio-01.zone home→lab。inventory_gen.py:50-56 投影包含 zone、不包含 notes；:86-91 的 render 复用这一路径，变更符合生成规则与 schema 的 lab 枚举。
- 独立按 HEAD 字节比对 generated/ssh_config.fleet、generated/ansible_inventory.ini，均完全一致。diff --name-only 只有 hosts.toml 与 nodes.json。
- /Users/xiamingxing/Project/fleet-ops 主树 git status --short --branch 只显示 main...origin/main，无改动。候选仍在独立 worktree，不应描述为主树已生效。

没有运行网络、SSH、采集、重启、通知、commit 或 push；仅写本复核文件。实际修改 filesModified=[/tmp/hop3-studio-fleet-location-review.md]。

实施报告中的 --check、16 tests 与 diff --check 为作者执行证据；本复核提供独立 diff/schema/逐值与字节对账证据，不冒充重跑测试。

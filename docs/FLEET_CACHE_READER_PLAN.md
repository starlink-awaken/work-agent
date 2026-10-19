# 原生 fleet 缓存读者实施合同（N3）

2026-10-20。状态：离线候选已实施、合成验收及独立复审通过；尚未部署。前置为 N2 动作门禁审阅通过。

## 范围与输入

统一只读 reader 服务 SwiftBar、dashboard、inventory；不新增周期采集器或 writer。reader 不调用 subprocess、网络、通知、凭据或控制 API，不写 legacy 或恢复旧缓存。仅从显式传入的 states/metrics 与各自 reason sidecar 生成 JSON。

已核 writer 格式为 `native-fleet.ssh-observation/v1`，字段为 `kind: watch/metrics`、`run_id`、`generated_at`、`fleet_sha256`、`helper_sha256`、`legacy_sha256` 与 `records`。records 包含 id、alias、maintenance、optional、inventory_only、observed_at、status、reason、facts。实现须按实际字段验证，不能直接采用准备提案中的假设字段名。

## 统一展示语义

| 输入 | 展示及统计 |
| --- | --- |
| 缺文件、缺节点、旧缓存无 sidecar、格式错 | UNKNOWN；可显示标明来源的历史值，不计当前健康 |
| legacy 字节 SHA 与 sidecar 不同 | UNKNOWN/PAIR_MISMATCH，禁止混搭两代数据 |
| 实际文件 mtime 或采集时间超过 7200 秒 | STALE；states、metrics 独立计时 |
| 文件或采集时间来自未来 | FUTURE，不默默把年龄归零 |
| 配对与时间有效且明确维护/仅登记 | 维护/仅登记，排除健康与硬故障分母 |
| 明确 optional 且观测离线 | 可选离线；缺数不推断休眠 |
| 有效 SSH up/down | 仅代表 SSH/采集观测，不代表业务健康 |

mtime 用打开文件的 fstat；复制时间或读取时间不能为旧采集续期。TTL 正好 7200 秒仍有效。读取期间身份/内容变化可有界重读一次，仍不稳定则 UNKNOWN。reader 不承诺保存上一有效版本；跨文件发布不是事务，上一有效快照若需保留，必须另行设计私有不可变版本，不能假装当前文件仍有效。

JSON 分开保留 observation、policy、freshness、pair_verified、reason_code 和各指标采样时间。缺数用 null，禁止转换为 0；CPU 是 load/核数比例，允许有限非负值超过 100；mem/disk 必须在 [0,100]。零分母比例为 null，显示“无当前有效样本”。`mac-mini → mini` 只作精确展示 join，不扩张执行授权；重复 ID/别名冲突拒绝。

缓存内 policy 只证明采集时策略，不能宣称当前配置仍相同。N4 固定安装时需校验当前策略摘要与 sidecar；不匹配则标策略变更/UNKNOWN，不沿用旧健康或维护豁免。

## 三入口与秘密边界

MBP dotfiles 固定基线 `f1e22939987ce92de585748f8b0349e1497fb455` 下 dashboard、inventory 已独立核 SHA：分别 `ba58ec1511f2e12a8b5c9e8f68738d36da2217199aad3dc0d7879d56a068b875`、`afcd8f1e50ddbd19d8c0e273417bc8790c4e78e3ba9c49d5a1ffcb161d3b40d3`。

两个完整脚本在 fleet 段前均存在 API/SSH 等在线动作。因此 `--fleet-cache-only` 必须在 source 配置、展开凭据和任何在线动作之前分流到纯 renderer。普通在线入口可调用同一 renderer；离线验收不能执行普通入口。inventory 的登记信息和观测分开传入，缺观测仍显示 UNKNOWN，不自动刷新。

SwiftBar 同样只消费单份 reader JSON；顶栏、节点状态、各指标菜单均去除缺数回退 0。完整 consumer 有控制 API/地理后台逻辑，必须抽离纯 renderer，不能以“缺凭据”作为零网络保证。先用固定源 SHA 门禁的内存转换删除硬编码 fallback 和凭据 argv，只写无秘密候选；禁止复制原秘密全文或发布包含删除秘密行的 diff。

准备回执：上述内存转换已在MBP私有目录完成，源摘要门禁匹配，无fallback候选SHA为`b0988448e4ba7d64a7fc5935769a5ed1b6376fc7d3811ee998b24f5f675d7ad1`，shell语法与内嵌Python AST通过。没有执行consumer、控制API或修改活跃文件；该净化基线随后已接入统一reader，最终候选见[安全完整归档](../ops/native-fleet/n3/README.md)。归档不包含原秘密文件的删除diff。

## 离线验收与切换

使用临时虚构 fixture 验 missing、旧无 sidecar、摘要失配/发布中断、7200 秒边界、future、维护、可选离线、仅登记、重复 ID、null/NaN/越界、CPU>100、零分母及三个纯渲染入口。测试不得导入或执行完整在线入口、读取真实配置或连接真实设备。

N3 完成仍不等于切换：N4 需同步固定 helper/reader/配置摘要、所有实际 reader 和 cron 显式采集参数，确认仅一个 writer，并保留旧安装与回退材料。通知与端口探测仍未迁移，不能静默丢失后宣称全功能完成。

## N3 离线交付记录

最终冻结版本在MBP隔离worktree实施并在mini核对五文件摘要：独立reader、renderer及三个入口。初版77项合成断言，修正后126项、追加18项外层退出码断言通过；独立复审解除技术错误着色、环境模块回退及正常shell末尾覆盖退出码三项问题。`--fleet-cache-only`在配置加载前分流；固定解释器使用`-I -B`和同目录固定文件加载，拒绝环境导入回退；普通三入口保留fleet失败退出码。普通在线入口、真实API、GUI及周期链未运行验收。

统一展示保留人工SSH菜单和inventory登记信息，fleet指标改为C/M/D数字及新鲜度，不再使用原bar和阈值颜色。技术错误呈橙色，SSH硬故障优先红色；SSH成功率与指标缺失分开。全文件SHA、净化基线、N2依赖和静态检查见N3归档。

N4接续须先准备固定安装清单、明确cron采集参数、当前策略摘要和全部实际reader，审阅通知/端口功能迁移及崩溃窗口恢复，再做有回退的实际切换。现有活跃源码、iCloud副本和cron保持原状态；离线通过不表示业务健康、运行部署或全功能迁移完成。

N4接续已完成策略绑定修正及非活跃整包准备，具体版本/策略/依赖pin与UNKNOWN实测见[固定版本计划](NATIVE_FLEET_RELEASE_PLAN.md)。现有周期、正式Writer与普通在线入口尚未切换。

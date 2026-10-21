# 原生准入接线缺口补充

2026-10-20；候选审计补充，源为 fresh-main `fccce2b5b91594089a182ca6b794bee709aee88a` 与 OMO `36c64babc893f76afaa8a4d9b0ac7d6cf3946315`。这份补充不改变已经独立冻结的 [Parser Spec](V34_PARSER_SPEC_DRAFT.md) 正文，不代表已接受。

## 已有能力与尚缺的前半段

| 入口 | 已查到的实现 | 本次不能据此声称的能力 |
|---|---|---|
| bet-ledger.py claim-bet | 认领已存在的BET | 分配新三年台账BET编号 |
| bet-ledger.py spec-init | 给已有BET补绑定，并把Spec写为accepted | 核验真实人类接受决定、创建新BET |
| ledger-safe-insert.py | 校验外置entry、唯一ID、binding形状、文件存在与字节摘要等子集，原子入册 | 分配ID、核验Spec accepted元数据、收集人类决定或生成接受绑定 |
| hitl-proposal | 保存actor与响应时间 | Spec摘要绑定、BET分配；create本身还依赖bet/run |
| cockpit compass bet / C2G | 从Pitch导入OMO goal/planned task | 同步三年台账并生成accepted SpecificationBinding |

在上述CLI、相关协议与源码的本次检索范围内，没有定位到新BET分配→真实接受记录→Spec binding→入册的一体入口。`next-adr-id`只分配ADR，不能代作BET分配。人工决定的记录载体有历史先例，但未找到对应专用创建/接受CLI。

## 为什么不能只填写一个decision URI

`bet-ledger.py::validate_accepted_specification` 校验精确四键binding、`decision://accepted/<BET-ID>` 格式、Spec位置、accepted元数据与实际字节SHA；它不会读取人类接受原话或验证接受记录。OMO `orchestration_contract::_validate_spec_binding` 也从ledger解析URI，不读取独立人类决定文件。

因此“格式通过”不等于真实接受。后续需要记录：用户精确接受原话、UTC与可回查来源、被接受草案SHA、范围、实际分配的BET/track/window、最终canonical Spec路径和SHA。仅编号/接受元数据改变也应列明；正文变更需重新审议。不把AI自评、旧已done条目或自造URI当接受证明。

## 可执行后半段的前提

真实接受及治理分配齐备后，准备canonical accepted Spec、接受记录和外置entry，再由 `ledger-safe-insert --dry-run` 检查；该dry-run不是全量ledger lint。实际入册须使用同一工具，随后ledger lint→start --profile/--bet→affected-graph回执→逐项claim→源码实施。

准入写面是Spec/decision/entry/ledger，实施写面是共享parser/三调用者/测试。当前普通delivery start要求BET先存在；治理流程要求先准备真实accepted Spec，而safe-insert本身只核文件存在/摘要等子集，完整accepted metadata由后续ledger lint校验。现有governance豁免workflow声明的写面不覆盖全部准入文件，不能借它消除前置条件，也不能关闭gate。

当前保留这项接线缺口。用户接受Parser方案后，仍须明确新BET的治理分配与准入写面，不能宣称一次勾选已经完成原生start/claim。工作区外候选材料和独立基准fixture可继续准备；生产状态不靠手写账本补齐。

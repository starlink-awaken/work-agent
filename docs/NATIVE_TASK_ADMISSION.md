---
type: ephemeral
owner: work-agent
status: proposed
last-reviewed: 2026-10-19
---

# 首批原生Task准入草案

本批只准备WP-001、WP-002、WP-003的输入材料，共3项、7个原文tests引用；其余58项未映射。机器可读草案见[`.omo/native-task-drafts.json`](../.omo/native-task-drafts.json)。它是`DRAFT_NOT_SUBMITTABLE`，不是正式Task、批准回执、Claim、运行队列或可直接喂给OMO的配置；`approved=false`、`submission_enabled=false`。

本轮只读主树最新task-pool、acceptance-registry、运行权威评审和交接；补读已知MBP的`omo_task.py`/`omo_ingress_task_lifecycle.py`源码，未调用CLI或导入原生代码、未打开DB/env/凭据、未写原生仓。检查原定义只读取YAML文本并核SHA，未解析成操作或执行原包脚本。

root后续补证见[权威来源复核](AUTHORITY_SOURCE_REVIEW.md)：当前仓库文档明确Plan active/adopted、ADR-0410 ACCEPTED及Panorama v2.3 superseded，并发现Plan头部元数据差距。它补充WP-001的实际上下文，不替整包批准、七项跨包绑定或正式Task登记放行。

## 来源与批准分离

- 来源包：`织星OMOStation_v3.3_全景数字大脑与多Agent一键协同全量包.zip`；登记SHA-256 `b848e0c70e34abb915ab240db0852fc2aaba1320b125afac7f4c07711c672836`。
- 候选来源路径：`materials/extracted/v3.3/OMOStation-v3.3-Panorama-20261018/17-PANORAMA-TASK-MAP/master-task-map.json`，已实际读取并计算`source_file_sha256`；源包摘要来自`materials/source-manifest.json`，不构成Principal批准。
- 原文tests数组取自主树`.omo/task-pool.json`，逐项顺序和内容不改。验收绑定状态取自主树`.omo/acceptance-registry.json`；JSON记入这些输入以及两份治理报告的摘要，便于独立复核和识别漂移。
- `approved_source_sha=UNKNOWN`。正式owner、批准回执、批准源版本与跨包合同绑定尚未确定；不能将上述包SHA、当前HEAD或角色名替换为批准事实。
- 稳定source_ref只提供模板`work-agent:{APPROVED_SOURCE_SHA}:candidate:<候选ID>`。当前`source_ref=null`，模板为PENDING_OWNER_APPROVAL；占位符不得直接投递。批准后由owner明确批准的是哪一份源快照及其摘要，并与包SHA/原生运行release SHA分别记录。

## 三项具体输入

| 候选ID及原题 | 原文tests（按原顺序） | 草案产物 | 目前准入状态 |
|---|---|---|---|
| WP-001 核实v2.1/三年Plan/新方案权威与批准状态 | `A01`、`A02` | 既有方案/ADR/Plan权威顺序、原文SHA与Principal receipt差异、待真实owner裁决清单 | DRAFT_NOT_SUBMITTABLE |
| WP-002 核实生产代码根/状态根/安装根/服务版本 | `A03`、`O01` | 各主机各服务source/code/install/state/launch/writer/owner证据表、dirty来源待核、固定安装落位提案 | DRAFT_NOT_SUBMITTABLE |
| WP-003 Workflow Mesh/Run/Claim/Lease 与双克隆权威核查 | `A04`、`A05`、`S09` | 各写面权威、Task/Run/WorkPacket/Claim/Lease身份链、双客户端竞态实验的隔离准入方案 | DRAFT_NOT_SUBMITTABLE |

JSON每项的`proposed_native_create_args`已经列title、desc、priority、source_docs、test_plan、deliverables、evidence_required、task_type、risk_level、allowed_operation_level、context_uri、source_ref。`priority=P0`和`task_type=audit`只是本批提议；L0来自原候选op_level，只描述审阅草案，不授权Task登记、Claim、实验或设备动作。source_docs中的`repo://work-agent/...`是待审阅的来源定位符，须由正式owner确认如何在原生仓解析，不假装原生当前可访问。

正式`TaskID/runtime_task_ref/run_id/run_ref/claim_id/claim_ref/assigned_to/dispatch_id/review_ref/approval_ref/evidence_ref`全部null；不从既有报告反填正式任务完成状态。原生create会生成正式ID，因此草案也不预造ID或把WP编号冒充TASK编号。

## 七项验收绑定

| 引用 | 当前唯一候选定义名称 | binding_status / 原因 | 实现/原生门禁 | oracle/执行 |
|---|---|---|---|---|
| A01 | 正式源 SHA + 接受回执核对 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| A02 | 旧方案权威优先级 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| A03 | Code/State/Install 根分离 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| O01 | 真实Fleet观测 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| A04 | Mesh claims 身份 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| A05 | 独立 clone 锁可见性 | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |
| S09 | 不同物理主机通过同一OMO Broker竞争Claim | UNRESOLVED / CROSS_PACKAGE_BINDING_UNCONFIRMED | UNRESOLVED / UNRESOLVED | NOT_RUN / NOT_RUN |

7项`definition_status=UNIQUE`只说明注册表中有唯一候选定义，不证明它绑定到当前v3.3工作包的原生门禁。定义候选来自v3.2.1 `07-DELIVERY/acceptance-tests.yaml`，文件SHA `df132af45e2d9a162c88ed099b6b025ec8a6907032c7f6736160055ddbf11d38`。JSON保留准确来源路径、行范围、section与定义块SHA，原文只本地读取，每项`execution_authorized=false`；不导入提及记录冒充定义，不升级历史PASS。

S09包含真实Claim竞争；“仅1 accepted、另一个CONFLICT、拒绝side effect=0”是候选验收目标，当前没有执行。A05的竞态实验同样只形成建议，需目标/隔离/授权/oracle齐全后另议。当前fleet/配置恢复报告只能作为限定scope的既有证据来源，不能替代O01正式绑定与完整运行验收。

## 必须补齐的UNKNOWN

每项JSON都显式列出以下未知，不能把`owner_role`/`verifier_role`当真人或服务身份：

- 真实目标主机与网络授权域；候选`control-home-01`保留原文，但它不自动解析为mini或MBP。
- 真实source authority/code root、批准source SHA、native release SHA及dirty变更owner。
- 真实formal owner与独立verifier身份、原生authority host、state/install/ingress roots和claims生效权威。
- 是否已有语义重复的正式Task、应归属的BET、WorkPacket及正式依赖映射。

现有[运行权威评审](RUNTIME_AUTHORITY_REVIEW.md)与[执行交接](OMO_EXECUTION_HANDOFF.md)中mini PID1435读写ledger、两机dirty源码与MBP安装根等均为有时间边界的已有证据，不据此替owner作跨机主写域裁决。本批未重新探测运行进程或刷新数据库状态。

## 依赖、去重与投递边界

三项原始`depends_on=[]`完整保留。建议的准入顺序是先澄清WP-001权威，再用WP-002形成根/运行来源映射，最后细化WP-003的Claim/lease准入；这是新增建议，不写回原始依赖，也不伪造正式已批准依赖。

MBP源码只读核对确认`cmd_task_create`支持上述输入参数，文件摘要记录在JSON的`native_api_evidence`。其`create_planned_task`查`registry.tasks.by_source_ref`：同source_ref映射到不同TaskID会拒绝；CLI每次随机生成TaskID，所以重试前必须由已有原生查询/受控读取找回真实映射，不能改source_ref绕过去重。这里没有给一条可复制执行的create命令。

正式登记的前置条件：

1. 真实owner确定源权威、目标主机、单writer域、roots及批准源版本；7项跨包绑定和oracle有明确结论。
2. 检查已有原生Task/BET/WorkPacket避免重复；明确本批3项对应现有父工作包或确实需新增的理由。
3. 依原生仓治理在其受管worktree中完成bootstrap/start/profile/affected receipt/claim；这些都有潜在写入，当前不执行。
4. 由唯一获准入口登记planned/candidate，取得真实TaskID、ingress artifact与稳定source_ref映射后，再另批回填本仓引用；登记不等于active、执行或完成。
5. 提升、租约/Claim、执行、取消、独立review、done证据分开验收。status/ledger/queue入口可能初始化或RW连接，不把“查一下”当无副作用。

后续全61项映射必须逐项保留来源、批准、依赖、风险、目标和正式Task对照；本批3项仅完成草案准备，剩余58项仍为未映射候选。没有写正式registry、DB、Task YAML或第二队列。

## 静态检查与交付

本轮只新增本文与`.omo/native-task-drafts.json`。标准库检查覆盖schema/字段类型、恰好3个唯一候选、原文tests/depends_on、7个验收引用与绑定状态、定义文件SHA及定义块SHA（原文只本地读取）、正式链接全null、批准全false、模板未解析、输入摘要一致和剩余58项计数。检查不运行原生代码、CLI或任务，不新增tests文件。root负责集成和独立验收；未commit/push。

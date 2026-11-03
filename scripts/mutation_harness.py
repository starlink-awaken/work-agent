#!/usr/bin/env python3
"""§5.88 变异验证 harness（收编自 /tmp/mut_wave2.py；§5.101 新增 `s5101` 层；§5.103 新增 `s5103` 层 ⇒ 十五层）。

用法： python3 scripts/mutation_harness.py <repo> <target> [base_sha]
      [--only point-prefix,...] [--guards guard-key]

⚠⚠⚠ **纪律**（§5.79 踩出来的）：
  ① **基线必须先全绿**，否则整轮拒绝出结果
  ② **变异点字符串必须与源码逐字匹配且恰好 1 次**
  ③ **判据 = 守卫：被测文件的那些测试模块必须抓住**（⇒ 全被抓住才算数）
  ④ **等价变异 = 无效变异**（⇒ 「改完行为一样」不算）
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源

WORKERS = int(os.environ.get('MUT_WORKERS', '4'))
ACTIVE_GUARDS = None
SRC = None
TARGET = None
BASE_SHA = None
# ⚠⚠⚥⚠▣⚠▣ **§5.99：`PROBE` 必须是【模块级全局】** ——
#   ⚠ **收编时（§5.96）它被挪进了 `main()` ⇒ 成了局部变量**
#   ⇒ ⇒ ⚠ **`one_mutation()`（模块级函数）里的 `rel or PROBE` 直接 NameError**
#   ⇒ ⇒ ⚠ **每一层都崩 ⇒ 「175/175」没人能复现**
#   ⚠ **教训一**：⚠ **模块级函数用到的名字，必须是模块级的**
#   ⚠ **教训二**：⚠ **别让模块级函数依赖「谁记得在 `main()` 里赋 `global`」** ——
#   ⇒ ⇒ ✅ **`one_mutation()` 另有结构兜底 `PROBE_MAP[TARGET]`**（⚠ **同一个值**）
PROBE = None

# ── 判据模块集合：引用被测文件的**全部**测试模块 ──────────────────
# ⚠⚠⚠ **deploy 的判据全部在 `TestDeployDriftLayer` 里**（实测：含 deploy 关键词的行
#   **25 行全在这个类**）⇒ ⇒ **那 197 秒的机器探活测试与本层无关**
#   ⇒ ⇒ **判据集合用它 ⇒ 快且 hermetic**（另加其余 4 个快模块）
# ⚠⚠⚠ **代表点会再用【整模块】复核一次**（证明整套测试也抓得住）
GUARDS = {
    'deploy': ['tests.test_model_gateway_probe.TestDeployDriftLayer',
               'tests.test_plan_coverage_probe',
               'tests.test_compute_capability_probe',
               'tests.test_probe_provenance_contract',
               'tests.test_portability_contract'],
    'deploy_full': ['tests.test_model_gateway_probe',
                    'tests.test_plan_coverage_probe',
                    'tests.test_compute_capability_probe',
                    'tests.test_probe_provenance_contract',
                    'tests.test_portability_contract'],
    'ALL': ['ALL'],
    'retract': ['tests.test_plan_coverage_probe',
                'tests.test_agents_md_contracts',
                'tests.test_probe_provenance_contract'],
    'sheet': ['tests.test_plan_coverage_probe',
              'tests.test_agents_md_contracts',
              'tests.test_probe_provenance_contract'],
    # ⚠⚠⚠⚠⚠ **§5.82 第 14 面** —— 判据取「第 14 面那两个类」＋ 方案侧两个
    'declared': ['tests.test_model_gateway_probe.TestDeclaredVsMeasuredLayer',
                 'tests.test_model_gateway_probe.TestDeclaredVsMeasuredRender',
                 # ⚠⚠⚠⚠⚥ **§5.84 收尾实测**：这条是【漏了判据模块】的现场 ——
                 #   ⚠ `tests/test_declared_vs_measured.py` 里那条
                 #   ⚠ `test_the_model_probe_reads_all_three_sections` **引用了被测文件**
                 #   ⚠ ⇒ ⇒ **它属于判据集合**（判据 = 引用被测文件的全部测试模块）
                 #   ⚠ ⇒ ⇒ **原先没列进来 ⇒ ⇒ 补的那条测试在变异轮里【根本没跑】**
                 #   ⚠ ⇒ ⇒ **⇒ 「补了测试」不等于「变异被抓住」**
                 'tests.test_declared_vs_measured',
                 'tests.test_plan_coverage_probe',
                 'tests.test_agents_md_contracts'],
    'anchor': ['tests.test_plan_coverage_probe',
               'tests.test_agents_md_contracts'],
    # ⚠⚠⚥ **§5.84：共享实现层**（一份字节 ⇒ 探针与测试共用）
    'shared': ['tests.test_declared_vs_measured',
               'tests.test_plan_coverage_probe',
               'tests.test_model_gateway_probe.TestDeclaredVsMeasuredLayer'],
    # ⚠⚠⚥ **§5.84：§7 ⑪ 认领判据层**
    'claim': ['tests.test_plan_coverage_probe',
              'tests.test_declared_vs_measured',
              'tests.test_agents_md_contracts'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.85 的三层**
    #   ⚠ **接线层**：8 个探针的 `declared_section` ⇒ ⇒ **判据必须包含
    #   「10 个探针都调共享实现」那条**（它才是接线的守卫）
    'wiring': ['tests.test_declared_vs_measured',
               'tests.test_plan_coverage_probe',
               'tests.test_agents_md_contracts'],
    'conflict': ['tests.test_declared_vs_measured',
                 'tests.test_plan_coverage_probe',
                 'tests.test_agents_md_contracts'],
    'render': ['tests.test_declared_vs_measured',
               'tests.test_model_gateway_probe.TestDeclaredVsMeasuredRender',
               'tests.test_goal_vision_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.86 的层**：两行新契约 ＋ 含糊理由判据
    's586': ['tests.test_channel_probe',
             'tests.test_bot_dispatch_probe',
             'tests.test_declared_vs_measured',
             'tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.87 的层**：统一召回入口的「有燃料」判据
    's587': ['tests.test_memory_layer_probe',
             'tests.test_declared_vs_measured'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.88 的层**：§0.1 底片的「机检」列 ＋ 算力层探针接第 14 面
    's588': ['tests.test_plan_coverage_probe',
             'tests.test_declared_vs_measured',
             'tests.test_compute_capability_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.101 的层**：§4.7 三读数【并列】的可比性机检
    #   ⚠ **判据只取 planning 自己的合同测试**（⚠ **它是 hermetic 的 ⇒ 快**）
    's5101': ['tests.test_planning_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.103 的层**：编号唯一性（章节号 ＋ 推广规则号）
    's5103': ['tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.104 的层**：launchd 面的判定
    #   ⚠ **判据只取 planning 自己的合同测试**（⚠ **它是 hermetic 的 ⇒ 快**）
    's5104': ['tests.test_planning_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.108 的层**：本机声明巡检器 ＋ 两处【假红】修复
    #   ⚠ **三个文件共用一层**（⚠ **「接线层跨 8 个探针」的同族** ——
    #   ⚠ **一层可以跨文件**，靠的是每个点自带 `rel`）
    's5108': ['tests.test_declaration_drift_sweep',
              'tests.test_channel_probe',
              'tests.test_kems_pipeline_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.109 的层**：「不可判」这个声明取值 ＋ 巡检器那条跨探针判据
    #   ⚠ **共享实现那几条是最贵的**（⚠ **它被 13 个探针共用**）
    #   ⇒ ⇒ **判据集合里必须带上【用它的探针侧测试】**（§5.85：被提到 ≠ 会被执行）
    's5109': ['tests.test_declared_vs_measured',
              'tests.test_declaration_drift_sweep',
              'tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣ **§5.111 的层**：「生产侧还活着吗」那条判据
    #   ⚠ **它住在 `planning_probe` 里** ⇒ ⇒ **判据集合是那一个测试模块**
    #   ⇒ ⇒ ⚠ **§5.85：被提到 ≠ 会被执行** ⇒ ⇒ ✅ **必须真的登记进 GUARDS**
    's5110': ['tests.test_planning_probe'],
    # ⚠⚠⚥⚠§ **§5.112 的层**：「规则号的两副面孔」
    's5111': ['tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.113 的层**：「外部读必须有界」＋「索引覆盖率」
    #   ⚠ **判据在探针的合同测试里**（⚠ **它自带 FIFO 夹具**
    #   ⚠ **⇒ CI 上能复现 MBP 那个「`open()` 永不返回」的病灶**）
    #   ⚠⚠⚥ **⇒ 必须带上 `tests.test_memory_layer_probe`**（⚠ **被提到 ≠ 会被执行**）
    's5112': ['tests.test_memory_layer_probe', 'tests.test_declaration_drift_sweep'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.114 的层**：「不可判不许折成 0」＋「崩掉不许假装读不到」
    #   ⚠ **判据集合 = 【两个被治过的探针】的合同测试**
    #   ⚠⚠⚥ **⇒ 必须带上 `tests.test_curation_candidates_probe`**
    #   ⚠⚠⚥ **⇒ 必须带上 `tests.test_card_records_probe`**
    #   ⚠ （⚠ **§5.85：被提到 ≠ 会被执行** ⇒ ⇒ **必须真的登记进 GUARDS**）
    's5113': ['tests.test_curation_candidates_probe',
              'tests.test_card_records_probe'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.114 的第二层**：「读不动」不许被说成「一个都没有」
    #   ⚠ **判据在模型网关的合同测试里**（⚠ **它自带 chmod 000 夹具**
    #   ⚠ **⇒ CI 上能复现「列不出来」⇒ 不需要真机**）
    's5114': ['tests.test_model_gateway_probe'],
    # ⚠⚠⚥⚠▣ **§5.115 的层**：⚠ 「探针跑过了 ⇒ 报告算数」
    #   ⚠ ＋ ⚠ 「POSIX 陷阱形状归零」（⚠ 靠【AST 形状判据】抓）
    's5115': ['tests.test_declaration_drift_sweep',
              'tests.test_bounded_subprocess_contract'],
    # ⚠⚠⚥⚠▣ **§5.116 的层**：「同名」不等于「同一个东西」
    #   ⚠ **外来章节号必须带来源标注**（⚠ 判据在方案自审探针的合同测试里）
    's5116': ['tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣ **§5.117 的层**：⚠ 小节号三个口径 ＋ 指向能不能落地
    #   ⚠ ＋ ⚠ 复用形态的「层级」判据（⚠ 判据 = 方案自审探针的合同测试）
    's5117': ['tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣ **§5.118 的层**：⚠ 绿灯的边界必须可见
    #   ⚠ 探针的门禁面不许悄悄长出来（⚠ 判据 = 方案自审探针的合同测试）
    's5118': ['tests.test_plan_coverage_probe'],
    # ⚠⚠⚥⚠▣ **§5.119 的层**：⚠ 「已登记的债」要能逐处钉住
    #   ⚠ ＋ 两种形状都数 ＋ 发布清单受管 ＋ 副本不许分叉
    #   ⚠ （⚠ 判据 = 子进程形状合同测试）
    's5119': ['tests.test_bounded_subprocess_contract'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.120 的层**：⚠ 「过热线」的口径不止一个
    #   ⚠ ＋ 死表要认出来 ＋ 不可判不许折成 0 ＋ docstring 不算引用
    #   ⚠ ＋ 保护链三段 ＋ 轮次聚合（⚠ 不是「最新一行」）
    #   （⚠ 判据 = 温度口径审计的合同测试）
    's5120': ['tests.test_thermal_threshold_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.121 的层**：⚠ 「候选」这两个字到底保证了什么
    #   ⚠ ＋ 基线归属四类（活文件 · 别的阶段的候选 · 失联 · 查不了）
    #   ⚠ ＋ 「纯新增」的声明可以被现实推翻
    #   ⚠ ＋ 「会覆盖」只取决于目标路径现在有没有东西
    #   ⚠ ＋ `source_base_sha` 是【字段名】⇒ 同名不同义要跨阶段判
    #   （⚠ 判据 = 候选链基线归属审计的合同测试）
    's5121': ['tests.test_candidate_source_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.122 的层**：⚠ 「实际在跑的那棵树」在仓外
    #   ⚠ ＋ 目录名不是 sha ⇒ ⇒ 不可判（⚠ 不是「落后 0 个」）
    #   ⚠ ＋ 「抄得旧」≠「抄的是禁形」
    #   ⚠ ＋ 两侧必须用【同一个】形状口径（⚠ 否则合法豁免被误报）
    #   ⚠ ＋ 入口从注册解析（⚠ 不许写死）＋ 注册读不出来 ⇒ 不可判
    #   ⚠ ＋ 一跳可达（⚠ 静态口径）＋ 两类挂死形状分开报
    # （⚠ 判据 = 部署态快照审计的合同测试）
    's5122': ['tests.test_deploy_tree_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.123 的层**：⚠ 「被判过的那份发布」与「实际发布出去的那棵树」之间没有接缝
    #   ⚠ ＋ 清单不许复制（⚠ 必须从发布器里读）
    #   ⚠ ＋ 文件集对账分【三个桶】（⚠ 合成一个差集会把两个问题混成一个）
    #   ⚠ ＋ 正在被 launchd 执行的入口在不在清单里（⚠ 最尖锐的一条）
    #   ⚠ ＋ 「它是不是这份清单产出的」要问 git
    #   ⚠ ＋ 出处证明在不在快照旁边（⚠ 事后能不能自证）
    # （⚠ 判据 = 发布清单接缝审计的合同测试）
    's5123': ['tests.test_release_manifest_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.125 的层**：⚠ 「照这份清单发布」出来的那份能不能被加载
    #   ＋ 清单不许复制（⚠ 从发布器读）＋ 债台账不许复制（⚠ 从逐处登记读）
    #   ＋ ⚠ 模块名 ↔ 清单路径不是一回事（⚠ 否则兄弟 import 全成假缺口）
    #   ＋ ⚠ 隔离模拟必须【像真跑一样】（⚠ 兄弟目录要进 sys.path）
    #   ＋ ⚠ 只跑仓内副本（⚠ 不执行部署态快照里的任何脚本）
    #   ＋ 清单 ∩ 债台账 ＝ 每次发布都会带出去的债
    # （⚠ 判据 = 发布清单闭包审计的合同测试）
    's5125': ['tests.test_release_closure_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.124 的层**：⚠ 「仓里修好的那份」到没到节点上
    #   ＋ 节点清单不许写死 IP（⚠ 从锚点表按域自动发现）
    #   ＋ 部署映射不许复制（⚠ 从下发脚本读）
    #   ＋ ⚠「按单元名认机器」是错的（⚠ 按【单元文件内容】认）
    #   ＋ 「是不是同一个」不可判时 ⇒ 不许去比代码
    #   ＋ 节点上那份用【仓内同一把尺子】扫禁形
    #   ＋ 三态分开（读到 / 那个文件没有 / 连不上）
    #   ＋ 不可判不许折成 0 / False
    # （⚠ 判据 = 节点 worker 副本漂移审计的合同测试）
    's5124': ['tests.test_fleet_worker_drift_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.126 的层**：⚠ 「清单对得上」不等于「清单够」
    #   ＋ 两份清单都不许复制（⚠ 都得从源码里读）
    #   ＋ 差集抓不到【两边一致地缺】⇒ ⇒ 只有闭包那一层抓得住
    #   ＋ 按【安装单元】算闭包（⚠ 不许拿发布器那份当所有单元的清单）
    #   ＋ 认不出来的形态 ⇒ 不可判（⚠ 不是猜，⚠ 不是空）
    #   ＋ ⚠ docstring 里提一句文件名 ≠ 会写那个文件（⚠ §5.65 的坑）
    #   ＋ 缺口只许缩不许长（⚠ 真仓断言 = CI 上的真闸）
    # （⚠ 判据 = 发布单元闭包审计的合同测试）
    's5126': ['tests.test_release_unit_audit'],
    # ⚠⚠⚥⚠▣⚠▣ **§5.127 的层**：⚠ 「备份」能不能救回【发布物】
    #   ＋ 归档与发布物是【两棵不同的树】（⚠ 工作树前缀 vs release 目录）
    #   ＋ 三方要分【四个桶】（⚠ 第四个桶＝两边都没有＝救不回）
    #   ＋ 桶名不许有歧义（⚠ 沿用 §5.123 的口径）
    #   ＋ 回执要能自证（⚠ 读不到 ⇒ 不可判，⚠ 对不上 ⇒ False）
    #   ＋ ⚠ 不许解包到磁盘（⚠ 只读成员表就够了）
    # （⚠ 判据 = 备份与发布物对账的合同测试）
    's5127': ['tests.test_backup_release_audit'],
    # ⚠ ⚠ §5.128：备份机制覆盖面审计（⚠ 判据 = 备份机制覆盖面审计的合同测试）
    's5128': ['tests.test_backup_scope_audit'],
    # ⚠ ⚠ §5.129：恢复演练回执对账（⚠ 判据 = 恢复演练回执对账的合同测试）
    's5129': ['tests.test_restore_drill_audit'],
    # ⚠ ⚠ §5.130：模型常驻的记账方对账（⚠ 判据 = 模型常驻记账方对账的合同测试）
    's5130': ['tests.test_model_residency_audit'],
    # ⚠ ⚠ §5.131：大脑常驻族的四面对账（⚠ 判据 = 常驻族四面对账的合同测试）
    's5131': ['tests.test_resident_tick_audit'],
    's5132': ['tests.test_action_page_coverage_audit'],
    's5133': ['tests.test_section_pointer_audit'],
    # ⚠ ⚠ §5.134：号归属台账（⚠ 判据 = 号归属台账的合同测试）
    's5134': ['tests.test_section_number_registry'],
    # ⚠ ⚠ §5.135：CI 作用域体检（⚠ 判据 = CI 作用域体检的合同测试）
    's5135': ['tests.test_ci_scope_audit'],
    # ⚠ ⚠ §5.136：CI 闸可达性（⚠ 判据 = CI 闸可达性的合同测试）
    's5136': ['tests.test_ci_gate_reachability_audit'],
    # ⚠ ⚠ §5.137：推广规则登记面（⚠ 判据 = 推广规则登记面体检的合同测试）
    's5137': ['tests.test_rule_registry_scope_audit'],
    # ⚠ ⚠ §5.138：方案自限条款（⚠ 判据 = 方案自限条款体检的合同测试）
    's5138': ['tests.test_self_limit_audit'],
    # ⚠ ⚠ §5.139：待核清单（⚠ 判据 = 待核清单体检的合同测试）
    's5139': ['tests.test_pending_item_audit'],
    # ⚠ ⚠ §5.140：证据索引（⚠ 判据 = 证据索引体检的合同测试）
    's5140': ['tests.test_evidence_index_audit'],
    # ⚠ ⚠ §5.141：方案不变量（⚠ 判据 = 方案不变量体检的合同测试）
    's5141': ['tests.test_invariant_audit'],
    # ⚠ ⚠ §5.142：数据分级体检（⚠ 判据 = 数据分级体检的合同测试）
    's5142': ['tests.test_data_class_audit'],
    # ⚠ ⚠ §5.143：门禁面退出码语义体检（⚠ 判据 = 语义体检的合同测试）
    's5143': ['tests.test_gate_semantics_audit'],
    # ⚠ ⚠ §5.144：两域边界对账体检（⚠ 判据 = 边界对账的合同测试）
    's5144': ['tests.test_domain_boundary_audit'],
    # ⚠ §5.146：散文条数声明体检（⚠ 判据 = 条数声明体检的合同测试）
    's5145': ['tests.test_declared_count_audit'],
    # ⚠ ⚠ §5.150：launchd plist 的读法（⚠ 判据 = 规划链探针的合同测试）
    's5146': ['tests.test_planning_probe'],
    # ⚠ ⚠ §5.151：断言可达性（⚠ 判据 = 断言可达性体检的合同测试）
    's5147': ['tests.test_skip_surface_audit'],
    # ⚠ ⚠ §5.152：声明面体检（⚠ 判据 = 声明面体检的合同测试）
    's5148': ['tests.test_declared_surface_audit'],
    # ⚠ ⚠ §5.153：在册红账本体检（⚠ 判据 = 在册红账本体检的合同测试）
    's5149': ['tests.test_accepted_red_link_audit'],
    # ⚠ ⚠ §5.154：红的归因（⚠ 判据 = 红的归因体检的合同测试）
    's5150': ['tests.test_red_attribution_audit'],
    # ⚠ ⚠ §5.155：声明腐的稳定性（⚠ 判据 = 声明腐稳定性体检的合同测试）
    's5151': ['tests.test_declaration_stability_audit'],
    # ⚠ ⚠ §5.157：声明面准入（⚠ 累计量必须写成【下限声明 ≥ N】）
    's5152': ['tests.test_declaration_admission'],
    # ⚠ ⚠ §5.163：本机运行态快照（⚠ 机器相对 ＋ 四态不许折 ＋ 瞬时量不判漂）
    's5153': ['tests.test_runtime_snapshot_audit'],
    # ⚠ ⚠ §5.164：只读体检的读数包（⚠ 四态不许折 ＋ 退出码不承载红不红）
    's5154': ['tests.test_daily_readings'],
    # ⚠ ⚠ §5.165：知识域的变更对账（⚠ 四态不许折 ＋ 「第一次」不许折成「对上了」）
    's5155': ['tests.test_documents_change_audit'],
    # ⚠ ⚠ §5.168：日常入口的覆盖面（⚠ 五态不许折 ＋ 「调到了」≠「读到了」
    #   ＋ 候选集不许从清单反推 ＋ 差值清单封顶而计数不封顶）
    # ⚠ ⚠ **一层跨三个文件**（⚠ 覆盖面体检 ＋ 读数包 ＋ 差值对账）
    's5156': ['tests.test_daily_reading_coverage_audit',
              'tests.test_daily_readings',
              'tests.test_documents_change_audit'],
    # ⚠ ⚠ §5.169：归属不许是隐式的（⚠ 四类要盖住整个 `scripts/` ＋ 留存 ＋ 回执）
    #   ＋ ⚠ 「射程外」优先于命名约定 ＋ ⚠ 留存封顶 ＋ ⚠ 回执四态
    # ⚠ ⚠ **一层跨三个文件**（⚠ 覆盖面体检 ＋ 读数包 ＋ 回执）
    's5157': ['tests.test_daily_reading_coverage_audit',
              'tests.test_daily_readings',
              'tests.test_readings_receipt_audit'],
    # ⚠ ⚠ §5.170：「变了」必须能拆开（⚠ 钟走了 ≠ 读数变了）＋ 比之前先判【可比】
    #   ＋ ⚠ hermetic 要靠隔离（⚠ 合同测试不许写真机状态目录）
    # ⚠ ⚠ **一层跨三个文件**（⚠ 回执 ＋ 读数包 ＋ 形状判据）
    's5158': ['tests.test_readings_receipt_audit',
              'tests.test_daily_readings',
              'tests.test_state_dir_hermeticity'],
    # ⚠ ⚠ §5.171：「基线腐了没人知道」⇒ ⇒ **「今天」这个输入必须真的存在**
    #   ⚠ **四态不许折 ＋ 两个数不许折 ＋ 陈旧度不改变裁决 ＋ 产物那一环**
    # ⚠ ⚠ **一层跨三个文件**（⚠ 门禁基线体检 ＋ 观测产物 ＋ 留存）
    's5159': ['tests.test_gate_baseline_audit',
              'tests.test_daily_readings',
              'tests.test_state_dir_hermeticity'],
    # ⚠ ⚠ §5.172：「落了产物」≠「产物里有那味原料」
    #   ⚠ **四态不许折** ＋ ⚠ **天花板是【上限】** ＋ ⚠ **缺哪几个要逐个点名**
    #   ⚠ ＋ ⚠ **两种缺口不许折**（⚠ 采集侧 / 形态侧）
    #   ⚠ ＋ ⚠ **【生产者 ↔ 消费者】的形状必须真的对得上**（⚠ 夹具不许验虚构形状）
    # ⚠ ⚠ **一层跨四个文件**（⚠ 就绪体检 ＋ 采集器 ＋ 归因 ＋ 留存）
    's5160': ['tests.test_attribution_readiness_audit',
              'tests.test_declaration_drift_sweep',
              'tests.test_red_attribution_audit',
              'tests.test_state_dir_hermeticity'],
    # ⚠ ⚠ §5.173：回执报的『变了』还是≈恒真的 ⇒ ⇒ **【真源单一化 ＋ 出处面 ＋
    #   六态 ＋ 四面趋势体检】**
    #   ＋ ⚠ **两个维度不许折**（⚠ 状态 / 信任）＋ ⚠ **四种变化不许折**
    #   （⚠ 真变了 / 只因出处变了 / 只有钟走了 / 自指）
    # ⚠ ⚠ **一层跨四个文件**（⚠ 趋势体检 ＋ 回执 ＋ 真源 ＋ 读数包）
    's5161': ['tests.test_readings_trend_audit',
              'tests.test_readings_receipt_audit',
              'tests.test_daily_readings',
              'tests.test_state_dir_hermeticity'],
    # ⚠ ⚠ §5.174：「套件全绿」这句话的【分母】
    #   ⚠ **尺子缺口那一族**（⚠ 方法级 skip ＋ 运行时 skip ＋ 分母区间
    #   ＋ 依赖面 ＋ 执行环境面）
    #   ⚠ **一层跨三个文件**（⚠ 判据 ＋ 每日清单 ＋ CI 工作流）
    's5162': ['tests.test_suite_denominator_audit'],
    # ⚠ ⚠ §5.175：「读数对应哪一份代码」—— ⇒ ⇒ 而「代码变了」与「代码判不出来」是两件事
    #   ⚠ **身份面**（⚠ 与 `tree_root` 同级 ⇒ ⇒ **不进 `provenance()`**）
    #   ⚠ **三态不许折**（⚠ `CLEAN` / ⚠ **`DIRTY` ＝ 不可判** / ⚠ `UNKNOWN`）
    # ⚠ **一层跨三个文件**（⚠ 真源 ＋ 读数包 ＋ 回执）
    's5163': ['tests.test_probe_provenance_contract',
              'tests.test_daily_readings',
              'tests.test_readings_receipt_audit'],
    # ⚠ ⚠ §5.177：「出处」只许有一种形状 —— ⇒ ⇒ 体检 ＋ 真源 ＋ 出处面登记
    #   ⚠ **一层跨三个文件**（⚠ 体检 ＋ 真源 ＋ 回执）
    's5164': ['tests.test_rule_registry_scope_audit',
              'tests.test_readings_receipt_audit'],
}


# ⚠⚠⚥⚠▣⚠▣ **§5.117 的层**：小节号的三个口径 ＋ 指向能不能落地
#   ⚠ **这一层测的是【层级】与【指向】** —— ⚠ **不是「号存不存在」
#   ⇒ ⇒ ⚠ **「同名」不等于「同一个东西」的第二副面孔**（⚠ 同 #66）
S5117_MUTS = {
    # ⚠⚠⚥⚠▣ **层级被忽略** —— ⚠ **更深一层的子项会被当成续号**
    #   ⇒ ⇒ ⚠ **「④-1 / ④-2 是 ④ 的子项」被误报成「槽位被复用」**
    'S5117_01_level_ignored_when_detecting_reuse': (
        "                by_level.setdefault(item['level'], []).append(item)",
        "                by_level.setdefault(0, []).append(item)",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **续号形态被当成本体** —— ⚠ **复用就再也检不出来**
    'S5117_02_continuation_form_treated_as_base': (
        "    if m.group(4):\n        return 'hyphen', int(m.group(4))",
        "    if m.group(4):\n        return 'circle', int(m.group(4))",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **举例不抹** —— ⚠ **「详见 ⑦」这个例子会变成一条真指向**
    #   ⇒ ⇒ ⚠ **判据把自己的举例当成缺陷 ⇒ ⇒ 假红**
    'S5117_03_quoted_examples_not_masked': (
        "    out = line\n    for rx in POINTER_EXAMPLE_RES:\n"
        "        out = rx.sub(lambda mm: ' ' * len(mm.group(0)), out)\n    return out",
        "    return line",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **局部指向不查** —— ⚠ **落空就再也检不出来**
    'S5117_04_local_pointer_not_checked': (
        "            if marker not in cur['all_marks']:\n"
        "                dangling.append({'kind': 'local_marker_missing',",
        "            if False:\n"
        "                dangling.append({'kind': 'local_marker_missing',",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **跨节指向不查** —— ⚠ **「§5.1 ⑤」指错了也没人知道**
    'S5117_05_cross_section_pointer_not_checked': (
        "            elif marker not in target['all_marks']:\n"
        "                dangling.append({'kind': 'target_marker_missing',",
        "            elif False:\n"
        "                dangling.append({'kind': 'target_marker_missing',",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **歧义不报** —— ⚠ **「详见 ⑤」指不到唯一的东西也没人知道**
    'S5117_06_ambiguous_pointer_not_reported': (
        "            elif len(target['plain'].get(marker) or []) > 1:\n"
        "                ambiguous.append({'kind': 'target_marker_ambiguous',",
        "            elif False:\n"
        "                ambiguous.append({'kind': 'target_marker_ambiguous',",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **summary 里三个数写死成 0** —— ⚠ **报告与 audit 说的不是一回事**
    'S5117_07_summary_hardcodes_zero': (
        "        'reused_subsection_markers': len(\n"
        "            (out.get('subsection_integrity') or {}).get('reused_markers') or []),\n"
        "        'dangling_section_pointers': len(\n"
        "            (out.get('subsection_integrity') or {}).get('dangling_pointers') or []),\n"
        "        'ambiguous_section_pointers': len(\n"
        "            (out.get('subsection_integrity') or {}).get('ambiguous_pointers') or []),\n"
        "        'section_pointer_count': (\n"
        "            (out.get('subsection_integrity') or {}).get('pointer_count')),",
        "        'reused_subsection_markers': 0,\n"
        "        'dangling_section_pointers': 0,\n"
        "        'ambiguous_section_pointers': 0,\n"
        "        'section_pointer_count': 0,",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **读数不接进 audit()** —— ⚠ **判据活在没人调用的函数里**
    'S5117_08_audit_drops_the_reading': (
        "    out['subsection_integrity'] = audit_subsection_integrity(plan_text or '')",
        "    pass  # ⚠ 变异：读数不接进 audit()",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **插号乱序不报** —— ⚠ **读者数圈号会数错却没人知道**
    'S5117_09_out_of_order_not_flagged': (
        "                out_of_order = False\n                for cont in conts:",
        "                out_of_order = False\n                for cont in []:",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **局部的歧义不报** —— ⚠ **「详见 ⑤」在本节指不到唯一的东西也没人知道**
    'S5117_11_local_ambiguous_pointer_not_reported': (
        "            elif len(cur['plain'].get(marker) or []) > 1:\n"
        "                ambiguous.append({'kind': 'local_marker_ambiguous',",
        "            elif False:\n"
        "                ambiguous.append({'kind': 'local_marker_ambiguous',",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **指向数恒 0** —— ⚠ **判据空转却看不出**
    'S5117_10_pointer_count_hardcoded_zero': (
        "    return {'readable': True, 'reused_markers': reused,\n"
        "            'dangling_pointers': dangling, 'ambiguous_pointers': ambiguous,\n"
        "            'pointer_count': pointer_count}",
        "    return {'readable': True, 'reused_markers': reused,\n"
        "            'dangling_pointers': dangling, 'ambiguous_pointers': ambiguous,\n"
        "            'pointer_count': 0}",
        'scripts/plan_coverage_probe.py'),
}


# ⚠⚠⚥⚠▣ **§5.118 的层**：「绿灯的边界必须可见」
#   ⚠ **这一层测的是【门禁面】** —— ⚠ **探针自己的 `--fail-on-*`**
#   ⇒ ⇒ ⚠ **⇒ 而日常巡检一个都不调**（⚠ 那就是绿灯的边界）
#   ⚠⚠⚥⚠▣ **⚠ 这一层的靶子分两处** ——
#   ⚠ **① `scripts/opt_in_faces.py`**（⚠ 面的推导 ＋ 旗标的推导）
#   ⚠ **② `scripts/plan_coverage_probe.py`**（⚠ 判据的接线 ＋ 口径）
S5118_MUTS = {
    # ⚠⚠⚥⚠▣ **【面】的定义点不看 `add_argument`** —— ⚠ **于是面一个都推不出来**
    #   ⇒ ⇒ ⚠ **「清单」变成空表 ⇒ ⇒ 「绿灯的边界」变成「没有边界」**
    'S5118_01_face_definition_point_ignored': (
        "        if name != 'add_argument':\n            continue",
        "        if name != 'never_matches_anything':\n            continue",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **【旗标】的定义点不看 `add_argument`** —— ⚠ **同上的后果**
    'S5118_02_flag_definition_point_ignored': (
        "        if name != 'add_argument':\n            continue",
        "        if name != 'never_matches_anything':\n            continue",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **docstring 里的提及被算成面** —— ⚠ **判据自己会变红**
    #   ⇒ ⇒ ⚠ **§5.65 的坑**（⚠ 文本扫 vs AST）
    'S5118_03_face_definition_point_too_loose': (
        "        if name != 'add_argument':\n            continue",
        "        if False:\n            continue",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **docstring 里的提及被算成「巡检器调了」** —— ⚠ **最坏的假绿**
    #   ⇒ ⇒ ⚠ **判据说「巡检器跑了这个面」⇒ ⚠ 实际没跑**
    'S5118_04_docstring_mention_counted_as_called_flag': (
        "    for node in ast.walk(tree):\n"
        "        if not isinstance(node, ast.Call):\n"
        "            continue\n"
        "        func = node.func\n"
        "        name = getattr(func, 'attr', None) or getattr(func, 'id', None)\n"
        "        if name not in func_names:\n"
        "            continue",
        "    for node in ast.walk(tree):\n"
        "        if not isinstance(node, ast.Call):\n"
        "            continue\n"
        "        func = node.func\n"
        "        name = getattr(func, 'attr', None) or getattr(func, 'id', None)\n"
        "        if False:\n"
        "            continue",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **宽口径不排除 docstring** —— ⚠ **假绿复发**
    #   ⇒ ⇒ ⚠ **判「没被调用」就会把「只在文档里提过的」说成「没调」⇒ ⇒ 假红**
    'S5118_05_wide_scan_keeps_docstring_mentions': (
        "        if id(node) in doc_ids:\n            continue",
        "        if False:\n            continue",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **「没被调用」用回紧口径** —— ⚠ **假红方向**
    #   ⇒ ⇒ ⚠ **把「调了」说成「没调」**（⚠ `argv.append` 那种形态）
    'S5118_06_not_run_uses_narrow_scope_instead_of_wide': (
        "    not_run = [list(f) for f in faces if f[1] not in sweep_possible]",
        "    not_run = [list(f) for f in faces if f[1] not in sweep_flags]",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **未登记的面不报** —— ⚠ **面可以悄悄长出来**
    'S5118_07_unregistered_faces_not_reported': (
        "    unregistered = [list(f) for f in faces if f not in registered]",
        "    unregistered = []",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **读不到清单时按「零个面」处理** —— ⚠ **不可判折成 0**
    #   ⇒ ⇒ ⚠ **§5.60 的老坑**（⚠ 读不到 ≠ 没有）
    'S5118_08_unreadable_inventory_treated_as_zero_faces': (
        "        'readable': bool(sweep_readable and inv_readable),",
        "        'readable': bool(inv_readable) or True,",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **读数不接进 audit()** —— ⚠ **判据活在没人调用的函数里**
    'S5118_09_audit_drops_the_reading': (
        "    out['opt_in_faces'] = audit_opt_in_faces(root)",
        "    pass  # ⚠ 变异：读数不接进 audit()",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **summary 里的数写死成 0** —— ⚠ **报告与 audit 说的不是一回事**
    'S5118_10_summary_hardcodes_zero': (
        "        'opt_in_face_count': (\n"
        "            (out.get('opt_in_faces') or {}).get('face_count')),",
        "        'opt_in_face_count': 0,",
        'scripts/plan_coverage_probe.py'),
}


# ⚠⚠⚥⚠▣ **§5.119 的层**：「已登记的债」要能逐处钉住
#   ⚠ **这一层测的是【范围外的债】** —— ⚠ **不是【仓内】那份**
#   ⇒ ⇒ ⚠ **⇒ 靶子 = `tests/test_bounded_subprocess_contract.py` 的判据本身**
S5119_MUTS = {
    # ⚠⚠⚥⚠▣ **① release 快照里的那份（有界执行）退回 `subprocess.run(timeout=)`**
    #   ⇒ ⇒ ⚠ **⇒ 逐处登记判据必须红**（⚠ 债不许悄悄回来）
    'S5119_01_health_reverts_to_subprocess_run': (
        "    _pmset_out, _pmset_err = _run_bounded(['/usr/bin/pmset', '-g', 'custom'], 10)",
        "    _pmset_out, _pmset_err = subprocess.run(['/usr/bin/pmset', '-g', 'custom'],"
        " check=False, capture_output=True, text=True, timeout=10).stdout, b''",
        'ops/studio/health.py'),
    # ⚠⚠⚥⚠▣ **② 独立服务那份退回 `subprocess.run(timeout=)`**
    #   ⇒ ⇒ ⚠ **⇒ 逐处登记判据必须红**
    'S5119_02_lbworker_reverts_to_subprocess_run': (
        # ⚠ **第二十三轮锚点更新**：lb-task/0.2 P1 给 `_run_bounded` 加了 `on_start` 钩子
        #   （取消语义要拿到子进程句柄）⇒ 原锚点已不存在 ⇒ **变异点会选不中**
        #   ⇒ **逐处登记判据会报 POINT_COUNT**（= 变异没生效）。
        #   ⇒ 锚点改为**当下的真实源码形态**；变异**意图不变**
        #   （把有界执行换回 `subprocess.run(timeout=)` ⇒ 契约判据必须红）。
        "        proc = _run_bounded(full_cmd, timeout, capture_output=True, text=True,\n"
        "                            on_start=_register if GUARD_CANCEL else None)",
        "        proc = subprocess.run(full_cmd, capture_output=True, text=True,"
        " timeout=timeout)",
        'services/lb-worker/app.py'),
    # ⚠⚠⚥⚠▣ **③ 仓内工具那份退回 `subprocess.run(timeout=)`**
    #   ⇒ ⇒ ⚠ **⇒ 逐处登记判据必须红**
    'S5119_03_benchmark_reverts_to_subprocess_run': (
        "            head = _br.run_compat(['git', '-C', str(root), 'rev-parse', 'HEAD'], check=True,",
        "            head = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], check=True,",
        'ops/studio/benchmark-native-route.py'),
    # ⚠⚠⚥⚠▣ **④ 副本不杀子进程** —— ⚠ **超时后子进程泄漏**
    #   ⇒ ⇒ ⚠ **⇒ 副本不许分叉判据必须红**
    'S5119_04_copy_drops_the_kill': (
        "                try:\n"
        "                    proc.kill()\n"
        "                except Exception:\n"
        "                    pass",
        "                try:\n"
        "                    pass\n"
        "                except Exception:\n"
        "                    pass",
        'ops/studio/health.py'),
    # ⚠⚠⚥⚠▣ **⑤ 副本无界回收** —— ⚠ **退回 `subprocess.run(timeout=)` 的老坑**
    #   ⇒ ⇒ ⚠ **⇒ 副本不许分叉判据必须红**
    'S5119_05_copy_reaps_without_bound': (
        "                try:\n"
        "                    proc.wait(timeout=0.5)",
        "                try:\n"
        "                    proc.wait()",
        'ops/studio/health.py'),
    # ⚠⚠⚥⚠▣ **⑥ 洞①的回归** —— ⚠ **已登记文件里【新增】一处陷阱**
    #   ⇒ ⇒ ⚠ **⇒ 逐处登记判据必须红**（⚠ 这正是原来的假绿）
    'S5119_06_new_trap_in_an_already_declared_file': (
        "ALLOWED_DATA_CLASSES = {\"public\", \"internal\"}",
        "def _s5119_injected_trap():\n"
        "    return subprocess.run(['/bin/echo', 'x'], check=False,\n"
        "                          capture_output=True, text=True, timeout=5)\n"
        "\n"
        "\n"
        "ALLOWED_DATA_CLASSES = {\"public\", \"internal\"}",
        'services/lb-worker/app.py'),
    # ⚠⚠⚥⚠▣ **⑦【字符串里嵌的】那份副本不杀子进程**
    #   ⇒ ⇒ ⚠ **⇒ 副本不许分叉判据必须红**
    #   ⚠⚠⚥ **⇒ 这一条专门验证「字符串里的副本也被管着」**
    #   （⚠ 远端脚本那份实现就躲在那里面 ⇒ ⚠ AST 看不见它）
    'S5119_07_embedded_copy_drops_the_kill': (
        "                try:\n"
        "                    proc.kill()\n"
        "                except Exception:\n"
        "                    pass",
        "                try:\n"
        "                    pass\n"
        "                except Exception:\n"
        "                    pass",
        'scripts/model_gateway_probe.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.120 的层**：「过热线」的口径不止一个
#   ⚠⚠⚥ **⚠ 这一层的每一个点都改【被测源码】**（⚠ 改判据没用 ——
#   ⚠ 判据只报真违规 ⇒ 当前无违规者 ⇒ 不红 ⇒ 0/7 ⇒ 推广规则第三百二十版）
S5120_MUTS = {
    # ⚠⚠⚥⚠▣ **① 死配置的判定被摘掉** —— ⚠ `DEFAULT_THRESHOLDS` 变成「活的」
    #   ⇒ ⇒ ⚠ **它与真实 node type 零交集这件事没人管了**
    #   ⇒ ⇒ ⚠ **口径枚举会谎报「活」** ⇒ ⇒ **判据必须红**
    'S5120_01_dead_config_reported_as_live': (
        "        'live': bool(would_fall_back),\n",
        "        'live': True,\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **② 可达兜底被污染** —— ⚠ 不再只认 `DEFAULT_THRESHOLDS` 那一个 `.get()`
    #   ⇒ ⇒ ⚠ **兜底值被别的 `.get('warning', …)` 顶掉** ⇒ ⇒ **报出来的兜底不是兜底**
    #   ⇒ ⇒ ⚠ **「表里写 70/80、真正生效的是 80/90」这条会被抹掉** ⇒ ⇒ **判据必须红**
    'S5120_02_reachable_fallback_polluted': (
        "        if holder not in receiver:\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 死表的判定被摘掉** —— ⚠ 没有写方的表也判 LIVE
    #   ⇒ ⇒ ⚠ **「没有告警记录」又变成「没告警过」** ⇒ ⇒ **判据必须红**
    'S5120_03_dead_table_reported_as_live': (
        "                        'DEAD_SEED_ONLY' if seeds else 'DEAD_NO_WRITER'),\n",
        "                        'DEAD_SEED_ONLY' if seeds else 'LIVE'),\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 「不可判」被折成 0** —— ⚠ 读不到那张表 ⇒ 阈值 (0, 0)
    #   ⇒ ⇒ ⚠ **任何温度都变成 critical** ⇒ ⇒ ⚠ **分歧带凭空出现**
    #   ⇒ ⇒ ⚠ 违反「不可判不许折成 0」⇒ ⇒ **判据必须红**
    'S5120_04_undetermined_folded_to_zero': (
        "        if not pairs:\n            return (None, None)\n",
        "        if not pairs:\n            return (0, 0)\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ docstring 被算成引用** —— ⚠ §5.65 的坑
    #   ⇒ ⇒ ⚠ **提一句表名的笔记文件会变成读者/写方** ⇒ ⇒ **死表会被误判成活的**
    #   ⇒ ⇒ **判据必须红**
    'S5120_05_docstring_counts_as_a_reference': (
        "        if id(node) in doc_ids:\n            continue\n        stmt = node.value.strip()\n",
        "        if False:\n            continue\n        stmt = node.value.strip()\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 保护链的门控被摘掉** —— ⚠ 找不到 `on_critical` 的比较式
    #   ⇒ ⇒ ⚠ **critical 那段永远判「不动作」** ⇒ ⇒ ⚠ **门控改了也没人知道**
    #   ⇒ ⇒ **判据必须红**
    'S5120_06_critical_gate_undetectable': (
        "            return {'key': 'on_critical', 'acts_only_when_equals': cmp.value,\n"
        "                    'comparison': type(node.ops[0]).__name__, 'left': left}\n",
        "            return None\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧「活配置里没阈值的 type」被抹掉** —— ⚠ 死配置「活」的两个原因
    #   ⇒ ⇒ ⚠ **第二个原因（custom_thresholds 总是先走）被摘掉**
    #   ⇒ ⇒ ⚠ **兜底什么时候会被问到就判不出来了** ⇒ ⇒ **判据必须红**
    'S5120_08_types_without_config_threshold_dropped': (
        "    types_without_threshold = [t for t in node_types if t not in thresholds]\n",
        "    types_without_threshold = []\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 「推不出来」被折成「不动作」** —— ⚠ 源码改了判据不会知道
    #   ⇒ ⇒ ⚠ **推不出来必须是「不可判」（None），⚠ 不是「不动作」（False）**
    #   ⇒ ⇒ **判据必须红**
    #   ⚠⚠⚥ **⚠ 第一版写成了【改那个分支里的表达式】⇒ ⇒ 等价变异**（⚠ 那一行
    #   ⚠ 在「推不出来」的分支里【根本走不到】⇒ ⇒ **改了也测不出东西**）
    #   ⚠ **⇒ ⇒ 必须改【分支本身】**（⚠ 推广规则第三百二十版：等价变异不算）
    'S5120_09_undetermined_warning_stage_folded_to_no_action': (
        "    if action_gate is None:\n        warning_acts = None\n",
        "    if action_gate is None:\n        warning_acts = False\n",
        'scripts/thermal_threshold_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 轮次聚合被换成 min** —— ⚠ 「该节点最大值」变成「该节点最小值」
    #   ⇒ ⇒ ⚠ **「最新一行 ≠ 节点最大值」那条坑会重新踩进去** ⇒ ⇒ **判据必须红**
    'S5120_07_round_aggregation_uses_min': (
        "            'SELECT node_ip, timestamp, MAX(temperature_c) '\n",
        "            'SELECT node_ip, timestamp, MIN(temperature_c) '\n",
        'scripts/thermal_threshold_audit.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.121 的层**：「候选」这两个字到底保证了什么
#   ⚠⚠⚥ **⚠ 每一个点都改【被测源码】**（⚠ 改判据没用 —— ⚠ 判据只报真违规
#   ⚠ ⇒ 当前无违规者 ⇒ 不红 ⇒ 0/10 ⇒ 推广规则第三百二十版）
S5121_MUTS = {
    # ⚠⚠⚥⚠▣ **① 「基线其实是同链候选」被摘掉** ⇒ ⇒ **自我引用的基线没人认**
    'S5121_01_sibling_candidate_class_removed': (
        "            elif base in index:\n                baseline_class = CLASS_SIBLING\n",
        "            elif False:\n                baseline_class = CLASS_SIBLING\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「基线是活文件」被摘掉** ⇒ ⇒ **真的基线被当成失联**
    'S5121_02_live_file_class_removed': (
        "            elif source_present and _sha256(source_root / path) == base:\n",
        "            elif source_present and False:\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「查不了」被折成「失联」** ⇒ ⇒ **两者被混成一类**
    'S5121_03_undetermined_folded_to_unresolved': (
        "                baseline_class = CLASS_UNDETERMINED\n",
        "                baseline_class = CLASS_UNRESOLVED\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 「查不了」被算进「不是活文件」** ⇒ ⇒ **不可判折成了结论**
    'S5121_04_undetermined_counted_as_not_live': (
        "    summary['baseline_is_not_live_file'] = (\n"
        "        summary['baseline_sibling_candidate'] + summary['baseline_unresolved'])\n",
        "    summary['baseline_is_not_live_file'] = (\n"
        "        summary['baseline_sibling_candidate'] + summary['baseline_unresolved']\n"
        "        + summary['baseline_undetermined'])\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 「会覆盖」不看目标路径** ⇒ ⇒ **拿基线分类去推它**
    #   ⇒ ⇒ **目标不存在的那几个会被误报成「会覆盖」** ⇒ ⇒ **判据必须红**
    'S5121_05_overwrite_ignores_the_target_path': (
        "            if target_state == 'EXISTS':\n                overwrite_risk = True\n",
        "            if baseline_class != CLASS_NULL:\n                overwrite_risk = True\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 「纯新增」的声明被推翻这条旗标被摘掉** ⇒ ⇒ **假声明没人报**
    'S5121_06_false_new_claim_not_flagged': (
        "                'declared_absent_but_exists': (\n"
        "                    baseline_class == CLASS_NULL and target_state == 'EXISTS'),\n",
        "                'declared_absent_but_exists': False,\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「覆盖了但没记下被覆盖的是什么」被摘掉**
    #   ⇒ ⇒ **最尖锐的那一条没人报了** ⇒ ⇒ **判据必须红**
    'S5121_07_overwrite_without_live_baseline_not_flagged': (
        "            elif overwrite_risk is True and baseline_class != CLASS_LIVE:\n"
        "                overwrite_without_live_baseline = True\n",
        "            elif overwrite_risk is True:\n"
        "                overwrite_without_live_baseline = True\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 「同名不同义」被摘掉** ⇒ ⇒ **同一个字段名指向不同仓没人认**
    'S5121_08_field_meaning_drift_not_flagged': (
        "    field_means_different_repos = len(resolved_sets) > 1\n",
        "    field_means_different_repos = False\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 阶段清单被截断** ⇒ ⇒ **新阶段被漏掉**（⚠ 写死清单的老毛病）
    'S5121_09_stage_discovery_truncated': (
        "    for path in sorted(base.rglob('candidate-manifest.json')):\n",
        "    for path in sorted(base.rglob('candidate-manifest.json'))[:3]:\n",
        'scripts/candidate_source_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 「不适用」被折成「不自洽」** ⇒ ⇒ **patch 型阶段被误报**
    'S5121_10_not_applicable_folded_to_inconsistent': (
        "            bundle_ok = (bundle_sha == pin) if bundle_applicable else None\n",
        "            bundle_ok = (bundle_sha == pin)\n",
        'scripts/candidate_source_audit.py'),
}

# ⚠⚠⚥⚠▣ **§5.111 的层**：「生产侧还活着吗」那条判据
# ⚠⚠⚥⚠▣⚠▣ **§5.122 的层**：「实际在跑的那棵树」在仓外 —— 而仓里的判据一眼都不看它
S5122_MUTS = {
    # ⚠⚠⚥⚠▣ **① 目录名不是 sha 也被当成 commit** ⇒ ⇒ **不可判被折成了「一个 commit」**
    'S5122_01_non_sha_dir_name_treated_as_commit': (
        "        commit = name if _SHA_NAME_RE.match(name) else None\n",
        "        commit = name\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「落后几个提交」查不到时折成 0** ⇒ ⇒ **不可判被折成了「没落后」**
    'S5122_02_behind_folded_to_zero': (
        "    values = [s['commits_behind_head'] for s in snapshots\n"
        "              if s['commits_behind_head'] is not None]\n"
        "    return max(values) if values else None\n",
        "    values = [s['commits_behind_head'] or 0 for s in snapshots\n"
        "              if s['commits_behind_head'] is not None]\n"
        "    return max(values) if values else 0\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「抄得旧」被当成「抄的是禁形」** ⇒ ⇒ **那 12 处无界等待被误报成分叉**
    #   ⇒ ⇒ **⚠ 这是本波最容易犯的错** ⇒ ⇒ **判据必须红**
    'S5122_03_old_copy_treated_as_shape_divergence': (
        "            entry['trap_divergence'] = bool(missing) and r_state == 'READ'\n",
        "            entry['trap_divergence'] = entry['status'] == 'DIFFERENT'\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 合法豁免被摘掉**（⚠ 判据换成宽口径）
    #   ⇒ ⇒ **仓里那份【自管超时】的实现被误报成禁形** ⇒ ⇒ **假红**
    'S5122_04_bounded_exemption_dropped': (
        "        comms = _communicate_timeout_outside_bounded(str(p))\n",
        "        from test_bounded_subprocess_contract import _communicate_timeout_sites\n"
        "        comms = _communicate_timeout_sites(str(p))\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 读不懂被折成「零处」** ⇒ ⇒ **不可判被折成了结论**
    'S5122_05_undetermined_folded_to_zero': (
        "    except Exception:\n"
        "        # ⚠⚠⚥ **⚠ 读不懂就是「不可判」，⚠ 不是「零处」**\n"
        "        return 'UNDETERMINED', []\n",
        "    except Exception:\n"
        "        return 'READ', []\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 仓内那份读不出来，也被算成「已分叉」** ⇒ ⇒ **不可判折成了结论**
    'S5122_06_undetermined_repo_side_counted_as_divergence': (
        "            entry['trap_divergence'] = bool(missing) and r_state == 'READ'\n",
        "            entry['trap_divergence'] = bool(missing)\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 入口被写死** ⇒ ⇒ **换台机器 / 换个注册就看不见了**
    'S5122_07_entry_hardcoded': (
        "        for job in live_jobs:\n"
        "            for arg in job.get('entry_args', []):\n"
        "                candidate = Path(arg)\n"
        "                if candidate.is_file():\n"
        "                    entry_files.append(candidate)\n",
        "        for job in live_jobs:\n"
        "            candidate = found['path'] / 'ops' / 'studio' / 'pull-backups.sh'\n"
        "            if candidate.is_file():\n"
        "                entry_files.append(candidate)\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 一跳可达被摘掉** ⇒ ⇒ **「禁形不在执行路径上」这条结论没人验**
    'S5122_08_one_hop_reachability_dropped': (
        "                hit.add(path.name)\n",
        "                pass\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 没有活的快照时，「不活跃」被折成 False** ⇒ ⇒ **不可判折成了结论**
    'S5122_09_no_live_snapshot_folded_to_false': (
        "        'banned_shapes_reachable_in_one_hop': (\n"
        "            any(s['trap_files_reachable_in_one_hop'] for s in live)\n"
        "            if live else None),\n",
        "        'banned_shapes_reachable_in_one_hop': (\n"
        "            any(s['trap_files_reachable_in_one_hop'] for s in live)\n"
        "            if live else False),\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ launchd 指向被摘掉** ⇒ ⇒ **「谁在跑它」没人知道**
    'S5122_10_launchd_reference_dropped': (
        "        live_jobs = [j for j in jobs if j['snapshot'] == name]\n",
        "        live_jobs = []\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 两类挂死形状被合并成一个数** ⇒ ⇒ **「一个数好几个口径」**
    'S5122_11_two_hang_shapes_merged_into_one_number': (
        "            'trap_sites_total': sum(len([x for x in s['sites']\n"
        "                                         if x['posix_trap']]) for s in shapes),\n",
        "            'trap_sites_total': sum(len(s['sites']) for s in shapes),\n",
        'scripts/deploy_tree_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 注册路径只按字面比**（⚠ 不解析）⇒ ⇒ **符号链接那台机器上静默看不见**
    'S5122_12_registration_path_compared_literally': (
        "                arg_resolved = str(Path(arg).resolve())\n",
        "                arg_resolved = arg\n",
        'scripts/deploy_tree_audit.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.123 的层**：「被判过的那份发布」与「实际发布出去的那棵树」之间没有接缝
S5123_MUTS = {
    # ⚠⚠⚥⚠▣ **① 清单被复制一份** ⇒ ⇒ **「唯一真源」这条被破坏**
    #   ⇒ ⇒ **那份清单会腐，⚠ 而没人知道它什么时候腐的** ⇒ ⇒ **判据必须红**
    'S5123_01_manifest_copied_instead_of_read': (
        "    return tuple(_release_manifest_files())\n",
        "    return ('ops/studio/health.py', 'ops/studio/snapshot.py')\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「清单不覆盖正在被跑的入口」被摘掉** ⇒ ⇒ **最尖锐那条没人报**
    'S5123_02_entry_coverage_folded_to_covered': (
        "        'manifest_covers_scheduled_entries': (\n"
        "            not any(e['entry'] not in set(man) for e in entries)\n"
        "            if entries else None),\n",
        "        'manifest_covers_scheduled_entries': (\n"
        "            True if entries else None),\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 清单外的入口不再被点名** ⇒ ⇒ **只给一个布尔，⚠ 没人知道是哪个**
    'S5123_03_uncovered_entries_not_named': (
        "        'scheduled_entries_missing_from_manifest': sorted(\n"
        "            e['entry'] for e in entries if e['entry'] not in set(man)),\n",
        "        'scheduled_entries_missing_from_manifest': [],\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 三个桶被合成一个方向** ⇒ ⇒ **「清单不覆盖实际在跑的东西」这一半不见了**
    'S5123_04_buckets_collapsed_to_one_direction': (
        "        'snapshot_only': sorted(snap - man),\n",
        "        'snapshot_only': [],\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 「那笔 commit 上没有发布器」被判成「有」**
    #   ⇒ ⇒ **「它不可能是这份清单产出的」没人认** ⇒ ⇒ **判据必须红**
    'S5123_05_publisher_always_existed': (
        "    return out.returncode == 0\n",
        "    return True\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 「是不是清单产出的」恒真** ⇒ ⇒ **那份外来快照被当成合规发布**
    'S5123_06_produced_by_manifest_always_true': (
        "            produced_by_manifest = bool(\n"
        "                builder_there and not buckets['manifest_only']\n"
        "                and not buckets['snapshot_only'])\n",
        "            produced_by_manifest = True\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「自带出处证明」恒真** ⇒ ⇒ **「事后无法自证」没人认**
    'S5123_07_self_provable_always_true': (
        "            'self_provable': bool(evidence['manifest_files_in_snapshot']\n"
        "                                  or evidence['staged_manifest_present']),\n",
        "            'self_provable': True,\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ staging 里的清单不算出处证明** ⇒ ⇒ **那一半的证据被摘掉**
    'S5123_08_staged_manifest_not_counted': (
        "        out['staged_manifest_present'] = bool(found)\n",
        "        out['staged_manifest_present'] = False\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 目录名不是 sha 也被当成 commit** ⇒ ⇒ **不可判被折成了结论**
    'S5123_09_non_sha_dir_name_treated_as_commit': (
        "        commit = name if _dta._SHA_NAME_RE.match(name) else None\n",
        "        commit = name\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 入口拿绝对路径去比清单** ⇒ ⇒ **相对路径那层换算没了**
    #   ⇒ ⇒ **入口永远「不在清单里」** ⇒ ⇒ **判据必须红**
    'S5123_10_entry_compared_by_absolute_path': (
        "                rel = Path(arg).resolve().relative_to(snap_root.resolve())\n",
        "                rel = Path(arg).resolve()\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 快照根不存在也报「在」** ⇒ ⇒ **不可判被折成了结论**
    'S5123_11_missing_releases_root_reported_as_present': (
        "    releases_present = Path(releases_root).expanduser().is_dir()\n",
        "    releases_present = True\n",
        'scripts/release_manifest_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 文件集一致恒真** ⇒ ⇒ **「清单与快照不是一个东西」没人认**
    'S5123_12_file_set_always_equals_manifest': (
        "            'file_set_equals_manifest': (\n"
        "                not buckets['manifest_only'] and not buckets['snapshot_only']),\n",
        "            'file_set_equals_manifest': True,\n",
        'scripts/release_manifest_audit.py'),
}

S5124_MUTS = {
    # ⚠⚠⚥⚠▣ **① 域过滤被摘掉** ⇒ ⇒ **别的域的机器被算进这一轮的清单**
    #   ⇒ ⇒ **「实验网这一批」的边界没了** ⇒ ⇒ **判据必须红**
    'S5124_01_domain_filter_removed': (
        "        if anchor.get('domain') != domain:\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **② 端点读不到就给它一个假 IP** ⇒ ⇒ **一个不存在的节点进了清单**
    #   ⇒ ⇒ **那一台会报「连不上」⇒ ⇒ 不可判被塞进了计数** ⇒ ⇒ **判据必须红**
    'S5124_02_missing_endpoint_gets_a_fake_ip': (
        "        primary = endpoints.get('primary')\n",
        "        primary = endpoints.get('primary') or '0.0.0.0'\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 锚点表读不到 ⇒ 报「零个节点」** ⇒ ⇒ **不可判被折成 0**
    #   ⇒ ⇒ **「没查到」会被读成「一个都没有」** ⇒ ⇒ **判据必须红**
    'S5124_03_undetermined_node_count_folded_to_zero': (
        "        'nodes_total': len(results) if anchors is not None else None,\n",
        "        'nodes_total': len(results),\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 单元内容认不出来 ⇒ 永远当成「就是仓里那个」**
    #   ⇒ ⇒ **⚠「单元名撞形」那个洞被重新打开** ⇒ ⇒ **判据必须红**
    'S5124_04_same_worker_always_true': (
        "            entry['same_worker'] = entry['unit_matches_repo']\n",
        "            entry['same_worker'] = True\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 不是同一个也去比代码** ⇒ ⇒ **「跑着另一套东西」被当成落后**
    #   ⇒ ⇒ **两个问题被合成一个** ⇒ ⇒ **判据必须红**
    'S5124_05_other_program_compared_as_stale': (
        "            entry['app_matches_repo'] = None\n",
        "            entry['app_matches_repo'] = False\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 节点上的禁形被折掉** ⇒ ⇒ **节点上跑的那份的债又没人看见了**
    #   ⇒ ⇒ **这正是这一波要治的病** ⇒ ⇒ **判据必须红**
    'S5124_06_node_only_traps_dropped': (
        "        extra = {k: v for k, v in node_counts.items()\n"
        "                 if v > repo_counts.get(k, 0)}\n",
        "        extra = {}\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「在不在跑」的不可判被折成 False**
    #   ⇒ ⇒ **「读不到」会被读成「没在跑」** ⇒ ⇒ **判据必须红**
    'S5124_07_undetermined_liveness_folded_to_false': (
        "        elif entry['same_worker'] is None:\n"
        "            # ⚠⚠⚥ **⚠ 单元读不到 ⇒ ⇒ 「是不是仓里那个」不可判**\n"
        "            # ⚠ **⇒ ⇒ 「在不在跑」也不可判（⚠ 不是 False）**\n"
        "            entry['worker_live'] = None\n",
        "        elif entry['same_worker'] is None:\n"
        "            entry['worker_live'] = False\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 远端命令没成功被当成读到了** ⇒ ⇒ **半截读数被当成完整读数**
    #   ⇒ ⇒ **判据必须红**
    'S5124_08_failed_remote_treated_as_read': (
        "    if proc.returncode != 0:\n",
        "    if False:\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 部署映射读不到 ⇒ 报「有」** ⇒ ⇒ **「不知道下发到哪」被读成「知道」**
    #   ⇒ ⇒ **判据必须红**
    'S5124_09_missing_deploy_map_reported_as_present': (
        "        'deploy_map_present': bool(mapping and mapping['files']),\n",
        "        'deploy_map_present': True,\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 节点上那个单元的路径写死** ⇒ ⇒ **回到「静态假定」**
    #   ⇒ ⇒ **⚠ 在跑另一个程序的节点上会静默判错** ⇒ ⇒ **判据必须红**
    'S5124_10_unit_node_path_hardcoded': (
        "    unit_node_path = unit_file['node_path'] if unit_file else None\n",
        "    unit_node_path = '/etc/systemd/system/worker.service'\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 单元名写死** ⇒ ⇒ **⚠ 单元名在舰队里撞形 ⇒ ⇒ 会认错机器**
    'S5124_11_unit_name_hardcoded': (
        "    unit_name = Path(unit_node_path).name if unit_node_path else None\n",
        "    unit_name = 'worker.service'\n",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 占位符漏替换** ⇒ ⇒ **远端去读一个叫 `__UNIT_PATH__` 的文件**
    #   ⇒ ⇒ **单元永远读不到** ⇒ ⇒ **「不可判」被制造出来** ⇒ ⇒ **判据必须红**
    'S5124_12_unit_path_placeholder_not_substituted': (
        "    snippet = snippet.replace(\n"
        "        '__UNIT_PATH__', unit_node_path or '/nonexistent')\n",
        "",
        'scripts/fleet_worker_drift_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 单元读不到 ⇒ 「是不是同一个」折成 False**
    #   ⇒ ⇒ **「查不了」被折成「不是」** ⇒ ⇒ **判据必须红**
    'S5124_13_unreadable_unit_folded_to_not_same': (
        "            entry['unit_matches_repo'] = None\n"
        "            entry['same_worker'] = None\n",
        "            entry['unit_matches_repo'] = None\n"
        "            entry['same_worker'] = False\n",
        'scripts/fleet_worker_drift_audit.py'),
}

S5125_MUTS = {
    # ⚠⚠⚥⚠▣ **① 清单被复制一份** ⇒ ⇒ **「唯一真源」这条被破坏**
    #   ⇒ ⇒ **那份清单会腐，⚠ 而没人知道它什么时候腐的** ⇒ ⇒ **判据必须红**
    'S5125_01_manifest_copied_instead_of_read': (
        "    return tuple(_release_manifest_files())\n",
        "    return ('ops/studio/health.py',)\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **② 债台账被复制一份** ⇒ ⇒ **登记与实测会分叉**
    'S5125_02_debt_registry_copied_instead_of_read': (
        "    return dict(DECLARED_DEBT)\n",
        "    return {}\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 模块名 ↔ 清单里的【路径】搞混** ⇒ ⇒ **每个兄弟 import 都变成假缺口**
    #   ⇒ ⇒ **假红比不判更坏** ⇒ ⇒ **判据必须红**
    'S5125_03_module_name_matched_against_manifest_paths': (
        "    file_modules = {Path(f).stem for f in files if f.endswith('.py')}\n",
        "    file_modules = set(files)\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 清单里已有的依赖也被报成缺口** ⇒ ⇒ **缺口数虚高**
    'S5125_04_covered_dependencies_also_reported_as_gaps': (
        "            if dep in file_modules:\n                continue\n",
        "            if False:\n                continue\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 本地依赖判定被拆开** ⇒ ⇒ **标准库 import 也被算成本地依赖**
    #   ⇒ ⇒ **每个标准库 import 都变成假缺口** ⇒ ⇒ **判据必须红**
    'S5125_05_standard_library_imports_counted_as_local': (
        "            root_name = node.module.split('.')[0]\n"
        "            if root_name in index:\n"
        "                found.add(root_name)\n",
        "            root_name = node.module.split('.')[0]\n"
        "            if True:\n"
        "                found.add(root_name)\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 缺口恒为零** ⇒ ⇒ **「清单缺依赖」没人报**
    'S5125_06_closure_gaps_always_empty': (
        "    return gaps, undetermined\n",
        "    return [], undetermined\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「不可判」被折掉** ⇒ ⇒ **读不到的文件被当成「没有缺口」**
    'S5125_07_undetermined_manifest_files_dropped': (
        "        if not path.is_file():\n"
        "            undetermined.append({'file': rel, 'reason': '清单里的文件读不到'})\n"
        "            continue\n",
        "        if not path.is_file():\n"
        "            pass\n"
        "            continue\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 隔离模拟漏了「兄弟目录进 sys.path」** ⇒ ⇒ **报假缺口**
    #   ⇒ ⇒ **⚠ 第一版模拟就踩了这个 ⇒ ⇒ 判据必须红**（⚠ 假红比不判更坏）
    'S5125_08_sibling_directory_not_on_sys_path': (
        "          \"sys.path.insert(0, sys.argv[1]);\"\n",
        "          \"pass;\"\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 隔离模拟跑了 `__main__`** ⇒ ⇒ **有副作用**
    'S5125_09_simulation_runs_main_guard': (
        "          \"runpy.run_path(sys.argv[2], run_name='__not_main__')\")\n",
        "          \"runpy.run_path(sys.argv[2], run_name='__main__')\")\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 通道挂掉被当成「加载失败」** ⇒ ⇒ **不可判被折成了结论**
    'S5125_10_runner_failure_treated_as_load_failure': (
        "                results.append({'file': rel, 'state': 'UNDETERMINED',\n"
        "                                'detail': str(exc)[:200]})\n",
        "                results.append({'file': rel, 'state': 'FAILS',\n"
        "                                'detail': str(exc)[:200]})\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 隔离副本用完不删** ⇒ ⇒ **留残迹**
    'S5125_11_simulation_directory_not_removed': (
        "        shutil.rmtree(workdir, ignore_errors=True)\n",
        "        pass\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 清单 ∩ 债台账恒为空** ⇒ ⇒ **「每次发布带出去的债」没人报**
    'S5125_12_debt_overlap_always_empty': (
        "        rows.append({'file': rel, 'func': func, 'shape': shape, 'count': count})\n",
        "        pass\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 债的处数被算成 1** ⇒ ⇒ **「带出去的债有几处」这个数是假的**
    'S5125_13_debt_site_count_flattened_to_one': (
        "        rows.append({'file': rel, 'func': func, 'shape': shape, 'count': count})\n",
        "        rows.append({'file': rel, 'func': func, 'shape': shape, 'count': 1})\n",
        'scripts/release_closure_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 「发布物自洽」恒真** ⇒ ⇒ **「发布出来是坏的」没人认**
    'S5125_14_release_always_self_consistent': (
        "        'published_release_self_consistent': (\n"
        "            not gaps and not failures and not undetermined\n"
        "            and not load_unknown) if simulate else None,\n",
        "        'published_release_self_consistent': True,\n",
        'scripts/release_closure_audit.py'),
}

S5110_MUTS = {
    # ⚠⚠⚥⚠⚣ **最贵的一条** —— ⚠ **拿「搬运时刻」当「数据时刻」**
    #   ⇒ ⇒ ⚠ **这正是那 2.8 天的假绿形状**：⚠ **搬运侧每 5 分钟重新包一层**
    #   ⇒ ⇒ ⚠ **目录 mtime 一直在走 ⇒ ⇒ 「数据冻结」会被看成「一切正常」**
    #   ⇒ ⇒ ⚠ **判据必须是【内容里的数据时间】**
    'S5110_01_carrier_timestamp_used_as_the_criterion': (
        "        stamp = revision_data_time(path)",
        "        stamp = _mtime",
        'scripts/planning_probe.py'),
    # ⚠ **冻结了却报「在产」** ⇒ ⇒ ⚠ **假绿**
    'S5110_02_frozen_reported_as_alive': (
        "        out['verdict'] = 'PRODUCER_FROZEN'\n        out['frozen'] = 1",
        "        out['verdict'] = 'PRODUCER_FROZEN'\n        out['frozen'] = 0",
        'scripts/planning_probe.py'),
    # ⚠ **「不可判」被当成「在产」** ⇒ ⇒ ⚠ **§5.109 的「不可判不许变 MATCH」同族**
    'S5110_03_unknown_counts_as_alive': (
        "        'frozen': None,            # ⚠ 1 = 没在产 · 0 = 在产 · None = 不可判",
        "        'frozen': 0,                # ⚠ 1 = 没在产 · 0 = 在产 · None = 不可判",
        'scripts/planning_probe.py'),
    # ⚠ **判据没接进 `audit_entry`** ⇒ ⇒ ⚠ **探针照旧报「有调度」⇒ ⇒ 假绿还在**
    'S5110_04_producer_not_wired_into_entry': (
        "    out['producer'] = audit_producer(agent_brief, revisions_dir=revisions_dir, now=now)",
        "    out['producer'] = None",
        'scripts/planning_probe.py'),
    # ⚠ **白名单里没有它** ⇒ ⇒ ⚠ **声明面取不到它 ⇒ ⇒ 这条判据接不进「声明 vs 读数」**
    'S5110_05_metric_missing_from_the_whitelist': (
        "    'planning.producer_frozen': ('entry', 'producer_frozen'),\n",
        "",
        'scripts/planning_probe.py'),
    # ⚠⚠⚥ **白名单里有它，但 `declared_section` 没把 `entry` 段挂进去** ——
    #   ⇒ ⇒ ⚠ **声明面照样取不到它** ⇒ ⇒ ⚠ **同一条洞的第二个入口**
    #   ⇒ ⇒ ⚠ **不是等价变异**：挂上 `entry` 段时该测试绿 · 挂不上时红
    'S5110_06_entry_section_not_wired_into_declared_section': (
        "         'readings': report.get('readings') or {},\n"
        "         'entry': report.get('entry') or {}},",
        "         'readings': report.get('readings') or {}},",
        'scripts/planning_probe.py'),
    # ⚠⚠⚥⚠§ **机器身份没往下传** ⇒ ⇒ ⚠ **声明面退回「只认本机 hostname」**
    #   ⇒ ⇒ ⚠⚠⚥ **CI runner 的 hostname 不是 `Mac-mini` ⇒ 声明被过滤 ⇒ 声明面空**
    #   ⇒ ⇒ ⚠ **本地绿（因为本机刚好叫 `Mac-mini`）· CI 红** ⇒ ⇒ ⚠ **假绿**
    #   ⇒ ⇒ ⚠ **不是等价变异**：传了 ⇒ 哨兵机器名能取到 · 不传 ⇒ 取不到
    'S5110_07_machine_identity_not_injected_into_the_declared_section': (
        "        plan_path=plan_path, whitelist=DECLARED_METRICS, node=node)",
        "        plan_path=plan_path, whitelist=DECLARED_METRICS)",
        'scripts/planning_probe.py'),
}


# ⚠⚠⚥⚠§ **§5.112 的层**：「规则号的两副面孔」—— ⚠ **同号两说 / 悬挂引用 / 缺前缀**
S5111_MUTS = {
    # ⚠ **同号两说判据被关掉** ⇒ ⇒ ⚠ **同一个号说两句话，报不出来** ⇒ ⇒ ⚠ **假绿**
    'S5111_01_title_conflicts_never_detected': (
        "        if len(titles) > 1:",
        "        if False:",
        'scripts/plan_coverage_probe.py'),
    # ⚠ **悬挂引用判据被关掉** ⇒ ⇒ ⚠ **「被引用、却没登记」的号报不出来**
    'S5111_02_dangling_references_never_detected': (
        "        if num not in titled:",
        "        if False:",
        'scripts/plan_coverage_probe.py'),
    # ⚠ **缺前缀判据被关掉** ⇒ ⇒ ⚠ **「体检器看不见它」报不出来**
    # ⚠⚠⚥ **⚠ 必须让变异后的程序【依然合法】** ——
    #   ⇒ ⇒ ⚠ **引入一个未定义的名字 ⇒ 崩 ⇒ 崩不是「断言失败」⇒ ⇒ 假抓住**
    'S5111_03_prefix_missing_never_detected': (
        "            if num not in known and not in_bold:\n                continue",
        "            if True:\n                continue",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠§ **中文数字换算被改坏** ——
    #   ⇒ ⇒ ⚠ **「零」不再清当前位 ⇒ 「一百零五」被算成 105 而不是 5**
    #   ⇒ ⇒ ⚠ **含「零」的规则号全归错桶 ⇒ ⇒ 「同号两说」的清单整个是假的**
    #   ⇒ ⇒ ⚠ **这不是等价变异**：**换算错了 ⇒ 冲突检不出来 / 误报**
    'S5111_04_chinese_numerals_with_zero_are_misfiled': (
        "            total += (cur or 1) * 100\n            cur = 0",
        "            cur = (cur or 1) * 100",
        'scripts/plan_coverage_probe.py'),
    # ⚠ **没接进 `audit()`** ⇒ ⇒ ⚠ **报告里根本没有这一层** ⇒ ⇒ ⚠ **静默的洞**
    'S5111_05_registry_audit_not_wired_into_audit': (
        "    out['rule_registry'] = audit_rule_registry(plan_text)",
        "    out['rule_registry'] = None",
        'scripts/plan_coverage_probe.py'),
    # ⚠ **指针形态判不出来** ⇒ ⇒ ⚠ **括号注释被当成「标题」** ⇒ ⇒ ⚠ **满屏假冲突**
    'S5111_06_pointer_forms_treated_as_titles': (
        "RULE_POINTER_RE = re.compile(r'^\\s*(?:[（(]|(?:⚠\\s*)?(?:\\*\\*)?见)')",
        "RULE_POINTER_RE = re.compile(r'^\\s*(?!)')",
        'scripts/plan_coverage_probe.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.113 的层**：「外部读必须有界」＋「索引覆盖率」
#   ⚠⚠⚥ **这一层测的是【本波最贵的那条纪律】** ——
#   ⚠ **「挂住」不许被当成「读不到」，也不许被当成「没有」**
#   ⚠ **⇒ ⇒ 每一个变异都必须让【三态挤成两态】的那条路断掉**
S5112_MUTS = {
    # ⚠⚠⚥⚠▣ **超时被报成「失败」** ——
    #   ⇒ ⇒ ⚠ **「挂住」与「出了故障」是两回事** ⇒ ⇒ ⚠ **报错了就分不出来**
    #   ⇒ ⇒ ⚠ **这不是等价变异**：⚠ **状态值变了 ⇒ ⇒ 断言看得到**
    'S5112_01_timeout_reported_as_failure': (
        "        return {'status': STATUS_TIMEOUT, 'stdout': '', 'stderr': '',\n"
        "                'returncode': None, 'ran': False}",
        "        return {'status': STATUS_FAILED, 'stdout': '', 'stderr': '',\n"
        "                'returncode': None, 'ran': False}",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥⚠▣ **「读不到 / 挂住」时把结果折成空字符串** ——
    #   ⇒ ⇒ ⚠ **空字符串会被下游当成「读到了，内容是空的」**
    #   ⇒ ⇒ ⚠ **那正是「没有内容」的读法** ⇒ ⇒ ⚠ **假绿**
    'S5112_02_missing_or_timeout_folded_into_empty_text': (
        "    argv = [_python_exe(), '-c', _CHILD_READ, str(path),\n"
        "            str(-1 if limit is None else int(limit))]\n"
        "    res = run_bounded(argv, timeout=timeout)\n"
        "    if res['status'] != STATUS_OK:\n"
        "        return res['status'], None",
        "    argv = [_python_exe(), '-c', _CHILD_READ, str(path),\n"
        "            str(-1 if limit is None else int(limit))]\n"
        "    res = run_bounded(argv, timeout=timeout)\n"
        "    if res['status'] != STATUS_OK:\n"
        "        return res['status'], ''",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥⚠▣⚠▣ **⚠ 最贵的一条** —— **「不可判」被折成「不在」** ——
    #   ⇒ ⇒ ⚠ **路径解析不出来 ⇒ 谈「文件存不存在」是没有意义的**
    #   ⇒ ⇒ ⚠ **折成 `False` ⇒ 报告看起来「3 声明 2 在 1 不在」**
    #   ⇒ ⇒ ⚠ **⚠ 而真相是「3 声明 2 在 1 不可判」** ⇒ ⇒ ⚠ **那是一处假绿**
    #   ⇒ ⇒ ⚠ **这不是等价变异**：⚠ **`exists` 从 `None` 变成 `False`**
    'S5112_03_unresolved_folded_into_absent': (
        "        unresolved_source = item.get('source_state') in ('TIMEOUT', 'FAILED')",
        "        unresolved_source = item.get('source_state') in ('FAILED',)",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **「不可判」没被算进「不可判的处数」** ——
    #   ⇒ ⇒ ⚠ **那个计数会少一处** ⇒ ⇒ ⚠ **声明层会以为自己测到了**
    'S5112_04_unresolved_source_not_counted_as_unresolved': (
        "                             unresolved=bool(unresolved_source\n"
        "                                             or r.get('state') == 'TIMEOUT')))",
        "                             unresolved=bool(r.get('state') == 'TIMEOUT')))",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **「不可判」被算进「确实不在」** ——
    #   ⇒ ⇒ ⚠ **三态又挤成两态了**（⚠ **§5.60 的最后一层**）
    'S5112_05_unresolved_counted_as_absent': (
        "        'indexes_absent': sum(1 for r in readings if r.get('exists') is False),",
        "        'indexes_absent': sum(1 for r in readings if r.get('exists') is not True),",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **早退路径丢掉「覆盖了几处」那句话** ——
    #   ⇒ ⇒ ⚠ **「一个索引都读不到」那条路径也得说「0/N 处」**
    #   ⇒ ⇒ ⚠ **否则那句话会随分支悄悄消失**
    'S5112_06_early_exit_drops_the_coverage_sentence': (
        "        out['detail'] = ('一个索引都读不到 ⇒ **不可判**'\n"
        "                         '（读不到 ≠ 没有内容）；' + coverage)",
        "        out['detail'] = ('一个索引都读不到 ⇒ **不可判**'\n"
        "                         '（读不到 ≠ 没有内容）')",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **读得到的那条路径丢掉「覆盖了几处」那句话** ——
    #   ⇒ ⇒ ⚠ **「已索引文档 = N 篇」离开覆盖数就没有意义**（⚠ **N 是下限**）
    'S5112_07_readable_path_drops_the_coverage_sentence': (
        "    out['detail'] += '；' + coverage",
        "    out['detail'] += ''",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥ **白名单里少一条** ⇒ ⇒ ⚠ **那条声明永远核不到**
    #   ⇒ ⇒ ⚠ **声明面会出现一个「谁都不认的路径」**（⚠ §5.84 会判红）
    'S5112_08_unresolved_metric_removed_from_the_whitelist': (
        "    'memory.indexes_unresolved': ('fuel', 'indexes_unresolved'),",
        "    # (撤掉这一条)",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **⚠ 返回顺序搞反** ——
    #   ⇒ ⇒ ⚠ **本波第一版就犯过** ⇒ ⇒ ⚠ **「读到了 OK 这个词」被当成内容**
    #   ⇒ ⇒ ⚠ **⇒ L4 的路径永远解析不出来** ⇒ ⇒ ⚠ **测试当场抓住**
    'S5112_09_read_text_helper_returns_status_first': (
        "    return text, status",
        "    return status, text",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **读不到时把「不知道」折成 0** ——
    #   ⇒ ⇒ ⚠ **0 会被读成「一个都没有」**（⚠ §5.60）
    # ⚠⚠⚥⚠▣⚠▣ **巡检器不许用 `subprocess.run(timeout=)`** ——
    #   ⇒ ⇒ ⚠ **POSIX 上它在超时后调 `process.wait()`（无限等）**
    #   ⇒ ⇒ ⚠ **探针卡在【不可中断】的 I/O 里时，它跟着一起挂死**
    #   ⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：巡检器挂了 17 分钟没返回**
    #   ⇒ ⇒ ✅ **⇒ 只能用共享实现那个「杀完就走、放弃回收」的形状**
    #   ⇒ ⇒ ⚠ **⚠ 这条判据在 CI 上【只能靠形状】**（⚠ **不可中断 I/O 造不出来**）
    'S5112_11_sweep_uses_subprocess_run_timeout_again': (
        "    run = _br.run_bounded([exe, script, '--json'], timeout=timeout)",
        "    proc = subprocess.run([exe, script, '--json'], capture_output=True,\n"
        "                          text=True, timeout=timeout)\n"
        "    run = {'status': 'OK', 'stdout': proc.stdout, 'stderr': proc.stderr,\n"
        "            'returncode': proc.returncode}",
        'scripts/declaration_drift_sweep.py'),
    'S5112_10_entity_doc_links_folded_to_zero_when_unreadable': (
        "        'entity_doc_links': (sum(r['reading'].get('entity_doc_links') or 0\n"
        "                                 for r in deduped) if deduped else None),",
        "        'entity_doc_links': (sum(r['reading'].get('entity_doc_links') or 0\n"
        "                                 for r in deduped)),",
        'scripts/memory_layer_probe.py'),
}



# ⚠⚠⚥⚠▣⚠▣ **§5.115 的层**：「不可判要一路传下去」＋「POSIX 陷阱形状归零」
#   ⚠⚠⚥ **这一层测的是【本波最贵的那两条纪律】** ——
#   ⚠ **① 探针跑过了 ⇒ 它的报告就是真相**（⚠ 退出码只是门禁标志）
#   ⚠ **② 仓内不许再出现 `subprocess.run(timeout=)` 这个 POSIX 陷阱形状**
S5115_MUTS = {
    # ⚠⚠⚥⚠▣ **「跑完了但退出码非 0」被报成「没跑」** ——
    #   ⇒ ⇒ ⚠ **巡检器在解析 JSON 之前就 return** ⇒ ⇒ ⚠ **报告从来没被看到**
    #   ⇒ ⇒ ⚠ **而那恰好发生在【挂载又挂了】的时候** ⇒ ⇒ ⚠ **最需要读数的时候读数没了**
    'S5115_01_finished_nonzero_exit_reported_as_not_run': (
        "        return {'status': STATUS_FAILED, 'stdout': text_out, 'stderr': text_err,\n"
        "                'returncode': proc.returncode, 'ran': True}",
        "        return {'status': STATUS_FAILED, 'stdout': text_out, 'stderr': text_err,\n"
        "                'returncode': proc.returncode, 'ran': False}",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥⚠▣ **巡检器改回看 `status`** ⇒ ⇒ ⚠ **同一个坑换个地方踩**
    'S5115_02_sweep_judges_by_status_again': (
        "    if not run.get('ran'):",
        "    if run['status'] != _br.STATUS_OK:",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥ **超时被吞掉（不抛 `TimeoutExpired`）** ——
    #   ⇒ ⇒ ⚠ **4 处靠它 catch 的语义坏掉** ⇒ ⇒ ⚠ **「挂住」被说成「跑完了」
    'S5115_03_timeout_not_raised_as_timeout_expired': (
        "        raise subprocess.TimeoutExpired(argv, timeout)",
        "        return subprocess.CompletedProcess(argv, None, '', '')",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥ **进程起不来被吞掉（不抛 `OSError`）** ——
    #   ⇒ ⇒ ⚠ **「压根没起来」被说成「跑完了」** ⇒ ⇒ ⚠ **假绿**
    'S5115_04_process_start_failure_swallowed': (
        "        raise OSError('子进程跑不起来：%s' % (res.get('stderr') or res['status']))",
        "        return subprocess.CompletedProcess(argv, None, '', '')",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥ **`check=True` 不再抛 `CalledProcessError`** ⇒ ⇒ ⚠ **非 0 被当成 0**
    'S5115_05_check_true_does_not_raise': (
        "        raise subprocess.CalledProcessError(code, argv, out, err)",
        "        out = out",
        'scripts/_bounded_read.py'),
    # ⚠⚠⚥⚠▣ **探针又用回 `subprocess.run(timeout=)`** ——
    #   ⇒ ⇒ ⚠ **POSIX 陷阱回来了** ⇒ ⇒ ⚠ **只能靠【AST 形状判据】抓住**
    #   ⚠⚠⚥ **⚠ 这一条是「判据不许看文本」的最好例子** ——
    #   ⚠ **按文本判会被注释里的解释骗过去**
    'S5115_06_probe_goes_back_to_subprocess_run_timeout': (
        "        proc = _br.run_compat(cmd, capture_output=True, text=True, timeout=30)",
        "        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **第二处探针也退回去** ⇒ ⇒ ⚠ **判据不许只钉一个文件**
    'S5115_07_compute_probe_goes_back_to_subprocess_run_timeout': (
        "        proc = _br.run_compat([interp, '-c', 'import tomllib'],\n"
        "                              capture_output=True, timeout=15)",
        "        proc = subprocess.run([interp, '-c', 'import tomllib'],\n"
        "                              capture_output=True, timeout=15)",
        'scripts/compute_capability_probe.py'),
    # ⚠⚠⚥⚠▣ **「自己管超时」跑到 `*_bounded` 外面** ——
    #   ⚠ **⚠ 同一个 POSIX 陷阱的另一种写法**（⚠ `Popen().communicate(timeout=)`）
    #   ⇒ ⇒ ⚠ **判据必须两个形状都管**
    'S5115_08_popen_communicate_timeout_outside_bounded_impl': (
        [("import json\nimport os\nimport sys\n",
          "import json\nimport os\nimport subprocess\nimport sys\n"),
         ("            proc_ping = _br.run_compat(['ping', '-c', '1', '-W', '2', ip],\n"
          "                                       timeout=timeout_sec + 2)",
          "            proc_ping = subprocess.Popen(['ping', '-c', '1', '-W', '2', ip],\n"
          "                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)\n"
          "            _, _ = proc_ping.communicate(timeout=timeout_sec + 2)")],
        [("import json\nimport os\nimport subprocess\nimport sys\n",
          "import json\nimport os\nimport subprocess\nimport sys\n"),
         ("            proc_ping = subprocess.Popen(['ping', '-c', '1', '-W', '2', ip],\n"
          "                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)\n"
          "            _, _ = proc_ping.communicate(timeout=timeout_sec + 2)",
          "            proc_ping = subprocess.Popen(['ping', '-c', '1', '-W', '2', ip],\n"
          "                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)\n"
          "            _, _ = proc_ping.communicate(timeout=timeout_sec + 2)")],
        'scripts/ops_engine/collectors/health_check.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.116 的层**：「同名」不等于「同一个东西」
#   ⚠ **外来章节号必须带来源标注**（⚠ 写成「来源名 §号」）
#   ⇒ ⇒ ⚠ **这一层测的是【引用语义】** —— ⚠ **不是「号存不存在」
#   ⇒ ⇒ ⚠ **而是「这个号是谁的号，说清楚了没有」**
S5116_MUTS = {
    # ⚠⚠⚥⚠▣ **反引号里的号不算引用** ——
    #   ⇒ ⇒ ⚠ **反引号里的是【字面量】**（⚠ 测试夹具里的假号）
    #   ⇒ ⇒ ⚠ **不抹 ⇒ 夹具里的假号会变成「未标注的外来号」⇒ ⇒ 假红**
    'S5116_01_backticked_number_counted_as_a_ref': (
        "    for m in re.finditer(r'`[^`]*`', line):",
        "    for m in re.finditer(r'(?!x)x', line):",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **抹掉整段反引号（而不是只抹号本身）** ——
    #   ⇒ ⇒ ⚠ **来源名可能就在反引号里**（⚠ `MEMORY-INVENTORY.md` §9.4）
    #   ⇒ ⇒ ⚠ **抹整段 ⇒ 找不到来源 ⇒ 假红**
    'S5116_02_mask_the_whole_backtick_span': (
        "        out.append(re.sub(r'§\\s?\\d+(?:\\.\\d+)*',\n"
        "                          lambda mm: ' ' * len(mm.group(0)), m.group(0)))",
        "        out.append(' ' * len(m.group(0)))",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **本文档自己的号被当成外来号** ——
    #   ⇒ ⇒ ⚠ **每一个本文档的号都变成「未标注」⇒ ⇒ 满屏假红**
    'S5116_03_own_section_numbers_treated_as_foreign': (
        "            if num in own or ('.' not in num and num in own_top):\n"
        "                continue",
        "            if False:\n"
        "                continue",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **「紧邻」不管汉字** ——
    #   ⇒ ⇒ ⚠ **「Studio 族的过程节 §N」被当成紧邻** ⇒ ⇒ **配错了号**
    'S5116_04_cjk_in_the_gap_still_counts_as_adjacent': (
        "                if CJK_IDEOGRAPH_RE.search(gap):\n"
        "                    continue",
        "                if False:\n"
        "                    continue",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **「紧邻」不管间隔长度** ——
    #   ⇒ ⇒ ⚠ **来源名会配到【另一句】的号上** ⇒ ⇒ **假绿**
    'S5116_05_gap_window_ignored': (
        "                if len(gap) > FOREIGN_SOURCE_MAX_GAP:\n"
        "                    continue",
        "                if False:\n"
        "                    continue",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **登记清单里少一个来源名** ——
    #   ⇒ ⇒ ⚠ **那一族的引用全部变成「未标注」⇒ ⇒ **而没人知道少的是谁**
    'S5116_06_registry_loses_the_studio_source': (
        "    'Studio': 'Studio 族的过程节编号（release builder · fresh manifest · '\n"
        "              '`--review-for` · symlink 检查 …）',",
        "    # ⚠ 变异：登记清单里删掉了 Studio 这一族",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **读数不接进 audit()** ——
    #   ⇒ ⇒ ⚠ **判据活在没人调用的函数里 ⇒ ⇒ 等于没有**
    'S5116_07_audit_drops_the_reading': (
        "    out['foreign_section_refs'] = audit_foreign_section_refs(plan_text or '')",
        "    pass  # ⚠ 变异：读数不接进 audit()",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **summary 里那个数恒为 0** ——
    #   ⇒ ⇒ ⚠ **报告说「没洞」而 audit 说「有洞」⇒ ⇒ 报告在骗人**
    'S5116_08_summary_hardcodes_zero': (
        "        'foreign_section_refs_unannotated': len(\n"
        "            (out.get('foreign_section_refs') or {}).get('unannotated') or []),",
        "        'foreign_section_refs_unannotated': 0,",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣ **报告不点名是哪一处** ——
    #   ⇒ ⇒ ⚠ **读者得自己回去找那一行**（⚠ §5.88 的题眼）
    'S5116_09_render_drops_the_pointing_out': (
        "        for u in foreign.get('unannotated') or []:",
        "        for u in []:",
        'scripts/plan_coverage_probe.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.114 的层**：「不可判不许折成 0」＋「崩掉不许假装读不到」
#   ⚠ **这一层测的是【本波最贵的那条纪律】** ——
#   ⚠ **「读不动」不许顺着任何一层折成 0**（⚠ 0 会被读成「一个都没有」）
S5113_MUTS = {
    # ⚠⚠⚥⚠▣ **超时的域被折成「0 个文件」** ——
    #   ⇒ ⇒ ⚠ **0 会被读成「这个域一个文件都没有」** ⇒ ⇒ ⚠ **那是最贵的假绿**
    #   ⇒ ⇒ ⚠ **这不是等价变异**：⚠ **`None` 变成 `0`**
    'S5113_01_curation_timed_out_domain_becomes_zero': (
        "    return None, None\n",
        "    return 0, {}\n",
        'scripts/curation_candidates_probe.py'),
    # ⚠⚠⚥⚠▣ **不可判时判定不被抑制** ——
    #   ⇒ ⇒ ⚠ **半个域读到了 ⇒ 会被判成「真的没燃料」** ⇒ ⇒ ⚠ **假红**
    'S5113_02_curation_verdict_not_suppressed_when_undecidable': (
        "    if summary.get('layer_state') == 'UNRESOLVABLE':",
        "    if False:",
        'scripts/curation_candidates_probe.py'),
    # ⚠⚠⚥⚠▣ **覆盖度标志被抹掉** ——
    #   ⇒ ⇒ ⚠ **那个数不再自称【下限】** ⇒ ⇒ ⚠ **读者会把它当成完整的数**
    'S5113_03_curation_coverage_flag_cleared': (
        "        'counts_are_lower_bound': bool(unresolved),",
        "        'counts_are_lower_bound': False,",
        'scripts/curation_candidates_probe.py'),
    # ⚠⚠⚥⚠▣ **覆盖不全时比率不被置空** ——
    #   ⇒ ⇒ ⚠ **半个域算出的比率会被当成事实**（⚠ 「看起来像事实」是最难拆的假绿）
    'S5113_04_curation_ratio_kept_when_included_set_incomplete': (
        "        if cov.get('included_is_lower_bound'):\n"
        "            summary['self_reference_ratio_by_window'][key] = None",
        "        if False:\n"
        "            summary['self_reference_ratio_by_window'][key] = None",
        'scripts/curation_candidates_probe.py'),
    # ⚠⚠⚥⚠▣ **退出码 5（不可判）那条路被去掉** ——
    #   ⇒ ⇒ ⚠ **不可判不再优先于 `--fail-on-*`** ⇒ ⇒ ⚠ **会误判红**
    'S5113_05_curation_undecidable_exit_code_removed': (
        "    if report['summary'].get('layer_state') == 'UNRESOLVABLE':",
        "    if False:",
        'scripts/curation_candidates_probe.py'),
    # ⚠⚠⚥⚠▣ **卡片层不可判时，`total` 被折成 0** ——
    #   ⇒ ⇒ ⚠ **0 = 「这个仓一张卡都没有」** ⇒ ⇒ ⚠ **假绿**
    'S5113_06_card_layer_total_folded_to_zero': (
        "        'total': None,",
        "        'total': 0,",
        'scripts/card_records_probe.py'),
    # ⚠⚠⚥⚠▣⚠▣ **⚠ 最贵的一条** —— **裁决可达数被折成 0** ——
    #   ⇒ ⇒ ⚠ **那是【声明面里的一个指标】** ⇒ ⇒ ⚠ **0 会被拿去跟文档声明比**
    #   ⇒ ⇒ ⚠ **⇒ MISMATCH ⇒ 假红** ⇒ ⇒ ⚠ **跨层传染**（§5.60 的最后一层）
    'S5113_07_card_reachable_count_folded_to_zero': (
        "        out['reachable_count'] = None",
        "        out['reachable_count'] = 0",
        'scripts/card_records_probe.py'),
    # ⚠⚠⚥⚠▣ **卡片层不可判时派生数不再置 `None`** ——
    #   ⇒ ⇒ ⚠ **那些数在说谎**（⚠ 「可见卡片 = 0 张」）
    'S5113_08_card_derived_numbers_not_nulled': (
        "    if cards_unresolved:\n"
        "        for _key in CARDS_DERIVED_SUMMARY_KEYS:",
        "    if False:\n"
        "        for _key in CARDS_DERIVED_SUMMARY_KEYS:",
        'scripts/card_records_probe.py'),
    # ⚠⚠⚥⚠▣ **卡片层不可判时 `exists` 被折成 False** ——
    #   ⇒ ⇒ ⚠ **「读不到」被说成「不在」** ⇒ ⇒ ⚠ **假绿**
    'S5113_09_card_exists_folded_to_false': (
        "        'exists': None,",
        "        'exists': False,",
        'scripts/card_records_probe.py'),
    # ⚠⚠⚥⚠▣ **空回顾闸的「不可判」抑制被去掉** ——
    #   ⇒ ⇒ ⚠ **「读不到」被当成「0 件事」** ⇒ ⇒ ⚠ **假红**
    'S5113_10_card_empty_review_gate_not_suppressed': (
        "        if card_layer_undecidable:\n"
        "            # ⚠⚠⚥⚠▣ **⚠ 这里原本会判红** ⇒ ⇒ **读不到被当成了「0 件事」**",
        "        if False:\n"
        "            # ⚠⚠⚥⚠▣ **⚠ 这里原本会判红** ⇒ ⇒ **读不到被当成了「0 件事」**",
        'scripts/card_records_probe.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.114 的第二层**：「读不动」不许被说成「一个都没有」
#   ⚠ **这一层测的是【远端盘点那条假绿】** ——
#   ⚠ **实测（MBP）**：`os.listdir` 抛 `InterruptedError` ⇒ ⚠ **旧代码静默吞掉**
#   ⇒ ⇒ ⚠ **盘点返回 `[]` ⇒ 「模型库里有 0 个目录」** ⇒ ⇒ ⚠ **假绿**
S5114_MUTS = {
    # ⚠⚠⚥⚠▣ **列不出来的目录被静默吞掉** ——
    #   ⇒ ⇒ ⚠ **盘点变成空清单** ⇒ ⇒ ⚠ **「库里什么都没有」= 假绿**
    'S5114_01_unreadable_dir_swallowed_in_remote_scan': (
        "            unreadable.append({\"dir\": current, \"error\": type(exc).__name__})",
        "            pass",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **本地侧把「不可判的盘点」当成空清单** ——
    #   ⇒ ⇒ ⚠ **候选数变成 0** ⇒ ⇒ ⚠ **「盘上一个候选都没有」= 假绿**
    'S5114_02_undecidable_inventory_treated_as_empty': (
        "    inventory = ownership.get('fs_inventory')\n"
        "    fs_readable = inventory is not None",
        "    inventory = ownership.get('fs_inventory') or []\n"
        "    fs_readable = True",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **存在性不可判的落点被算进桶里** ——
    #   ⇒ ⇒ ⚠ **进桶 = 声称「实物不在」** ⇒ ⇒ ⚠ **假绿**
    'S5114_03_unresolved_existence_counted_into_a_bucket': (
        "        if any(e.get('exists') is None for e in entries):\n"
        "            exists_unresolved += 1\n"
        "            continue",
        "        if False:\n"
        "            exists_unresolved += 1\n"
        "            continue",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **meta 模式又带上了盘点** ——
    #   ⇒ ⇒ ⚠ **元数据被 6 秒/目录的盘点拖死** ⇒ ⇒ ⚠ **两者一起丢**
    'S5114_04_meta_mode_scans_again': (
        "if MODE == \"meta\":",
        "if False:",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **远端脚本的子进程又用回 `subprocess.run(timeout=)`** ——
    #   ⇒ ⇒ ⚠ **POSIX 上它超时后调 `process.wait()`（无限等）**
    #   ⇒ ⇒ ⚠ **子进程卡在【不可中断】的 I/O 里时，远端脚本跟着挂死**
    #   ⇒ ⇒ ⚠ **实测（MBP）：`probe_storage` 45 秒超时** ⇒ ⇒ ⚠ **那一轮读数全丢**
    'S5114_05_remote_child_back_to_subprocess_run_timeout': (
        "    out_s, err_s = _run_bounded([PY, \"-c\", _CHILD, root], timeout)",
        "    out_s, err_s = subprocess.run([PY, \"-c\", _CHILD, root],\n"
        "                                 capture_output=True, text=True,\n"
        "                                 timeout=timeout)",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **存储层计数不看覆盖度** ——
    #   ⇒ ⇒ ⚠ **有卷读不动时给出的是【下限】** ⇒ ⇒ ⚠ **它是【声明面指标】**
    #   ⇒ ⇒ ⚠ **下限跟声明值比 ⇒ MISMATCH ⇒ 假红**
    'S5114_06_storage_counts_ignore_coverage': (
        "    out['models_count'] = len(models) if _complete else None",
        "    out['models_count'] = len(models)",
        'scripts/model_gateway_probe.py'),
    # ⚠⚠⚥⚠▣ **本地侧 `probe_storage` 又用回 `subprocess.run(timeout=)`** ——
    #   ⇒ ⇒ ⚠ **SSH 客户端卡住 ⇒ 探针卡住**
    'S5114_07_probe_storage_back_to_subprocess_run_timeout': (
        "    run = _br.run_bounded(cmd, timeout=timeout, input=script)",
        "    run = {'status': 'OK', 'stdout': '', 'stderr': '', 'returncode': 0}",
        'scripts/model_gateway_probe.py'),
}

S5132_MUTS = {
    # ⚠⚠⚥⚠▣ **① 「小节号只认标题行」被放宽** ⇒ ⇒ **外来章节号被当成本方案的小节号**
    #   ⇒ ⇒ ⇒ 而外来章节号是【别的仓的】⇒ ⇒ ⇒ 那个「只引小节号」的桶就【污染】了
    'S5132_01_foreign_section_counted_as_own': (
        "    return set(SECTION_HEADING_RE.findall(plan_text))\n",
        "    return set(SECTION_HEADING_RE.findall(plan_text)) | set(SECTION_REF_RE.findall(plan_text))\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **② 小节号的尾点边界被拆掉** ⇒ ⇒ `§5.1.` 被切成 `§5.1`
    #   ⇒ ⇒ ⇒ **⇒ 那个尾点不是号的一部分** ⇒ ⇒ ⇒ 切进去就是假读数
    'S5132_02_section_ref_boundary_dropped': (
        r"SECTION_REF_RE = re.compile(r'§(\d+(?:\.\d+)+)(?![\d.])')",
        r"SECTION_REF_RE = re.compile(r'§(\d+(?:\.\d+)+)')",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 小节号只留一段** ⇒ ⇒ `§5.10` 被切成 `§5.1`
    #   ⇒ ⇒ ⇒ **⇒ 那是两个不同的号** ⇒ ⇒ ⇒ 切错就是拿错了条目
    'S5132_03_section_ref_truncated_to_one_dot': (
        r"SECTION_REF_RE = re.compile(r'§(\d+(?:\.\d+)+)(?![\d.])')",
        r"SECTION_REF_RE = re.compile(r'§(\d+(?:\.\d+))')",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 「引了文件名」被取反** ⇒ ⇒ 守卫认得的那批变成【没引】
    #   ⇒ ⇒ ⇒ **⇒ 三分法整个翻面** ⇒ ⇒ ⇒ 「守卫罩得住」变成「守卫罩不住」
    'S5132_04_file_citation_inverted': (
        "    cites_file = bool(plan_basename) and plan_basename in body\n",
        "    cites_file = bool(plan_basename) and plan_basename not in body\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 「只引小节号」被折成「引了文件名」** ⇒ ⇒ 那道洞被假装补上了
    'S5132_05_section_only_folded_into_file': (
        "    elif cited:\n        shape = 'cites_plan_section_only'\n",
        "    elif cited:\n        shape = 'cites_plan_file'\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 「不可判」被折成「只引小节号」** ⇒ ⇒ **「读不到」冒充「不是方案产生的」**
    #   ⇒ ⇒ ⇒ §5.60 家族 ⇒ ⇒ ⇒ **不可判绝不许折**
    'S5132_06_undecidable_folded_into_section': (
        "    else:\n        shape = 'cites_nothing'\n",
        "    else:\n        shape = 'cites_plan_section_only'\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「与本方案小节号求交集」这一步被去掉** ⇒ ⇒ **外来号也进桶**
    'S5132_07_plan_section_intersection_dropped': (
        "    cited = sorted(set(SECTION_REF_RE.findall(body)) & plan_sections)\n",
        "    cited = sorted(set(SECTION_REF_RE.findall(body)))\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 条目解析用了错的正则** ⇒ ⇒ **条目数与守卫对不上**
    #   ⇒ ⇒ ⇒ 「口径必须与守卫一致」这条纪律一破 ⇒ ⇒ ⇒ 后面每个数都是假的
    'S5132_08_item_regex_swapped': (
        "    matches = list(guard.ACTION_ITEM_RE.finditer(ua_text))\n",
        "    matches = list(guard.ACTION_REF_RE.finditer(ua_text))\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 条目正文边界错一位** ⇒ ⇒ **下一条的引用被算到上一条头上**
    #   ⇒ ⇒ ⇒ 一个条目「引没引方案」会被隔壁那条决定 ⇒ ⇒ ⇒ 那是彻底的假读数
    'S5132_09_item_body_spans_next_item': (
        "        end = matches[index + 1].start() if index + 1 < len(matches) else len(ua_text)\n",
        "        end = matches[index + 2].start() if index + 2 < len(matches) else len(ua_text)\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 勾选态恒假** ⇒ ⇒ 「已完成」那一栏永远空 ⇒ ⇒ ⇒ 挂着/完成分不开
    'S5132_10_done_flag_always_false': (
        "            'done': match.group(1).lower() == 'x',\n",
        "            'done': False,\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 条目编号取错组** ⇒ ⇒ **`9b` 这种带字母后缀的编号会丢**
    'S5132_11_item_id_takes_wrong_group': (
        "            'id': match.group(2),\n",
        "            'id': match.group(1),\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 声明行上的编号一个都不认** ⇒ ⇒ **漏项检查变成空转**
    'S5132_12_declared_ids_never_read': (
        "    ids = set(guard.ACTION_REF_RE.findall(line or ''))\n",
        "    ids = set()\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 拿掉一个编号时【连别的编号一起拿掉】** ⇒ ⇒ **前缀串味回归**
    #   ⇒ ⇒ ⇒ `#7` 会啃坏 `#75` ⇒ ⇒ ⇒ 那个红是【别的原因】造成的 ⇒ ⇒ ⇒ 假抓住
    'S5132_13_drop_removes_every_id': (
        "    for match in guard.ACTION_REF_RE.finditer(line):\n        if match.group(1) == number:\n",
        "    for match in guard.ACTION_REF_RE.finditer(line):\n        if True:\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 拿掉一个编号时【一个都不拿掉】** ⇒ ⇒ 那个实验测了个空气
    'S5132_14_drop_removes_nothing': (
        "    for match in guard.ACTION_REF_RE.finditer(line):\n        if match.group(1) == number:\n",
        "    for match in guard.ACTION_REF_RE.finditer(line):\n        if False:\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 找不到 §9 时返回原文**（⚠ 而不是一个明确的「没有」）
    #   ⇒ ⇒ ⇒ **不可判不许折成一个像模像样的字符串** ⇒ ⇒ ⇒ 那是「读不到」冒充「读到了」
    'S5132_15_missing_section_nine_returns_text': (
        "    if section is None:\n        return None\n",
        "    if section is None:\n        return plan_text or ''\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 角度个数被写死** ⇒ ⇒ **那一栏不再跟着守卫走** ⇒ ⇒ ⇒ 假红假绿都由它决定
    #   ⇒ ⇒ ⇒ ⚠ **本波的前一波就踩过这个**（⚠ 写死 9 ⇒ ⇒ 凭空造出一个红）
    'S5132_16_angle_count_hardcoded': (
        "        angle_count = len(base.get('angles') or [])\n",
        "        angle_count = 9\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 「守卫罩得住全部挂着的」恒真** ⇒ ⇒ **那个洞被读成「没有洞」**
    'S5132_17_covers_all_pending_always_true': (
        "        'guard_covers_all_pending': (\n            out['counts']['guard_plan_pending_total']\n            == out['counts']['pending_total']),\n",
        "        'guard_covers_all_pending': True,\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 「超出守卫覆盖面」恒 0** ⇒ ⇒ **差集读不出来** ⇒ ⇒ ⇒ 差集才是那个洞
    'S5132_18_beyond_scope_always_zero': (
        "        'pending_beyond_guard_claimed_scope': (\n            out['counts']['pending_total']\n            - out['counts']['guard_plan_pending_total']),\n",
        "        'pending_beyond_guard_claimed_scope': 0,\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 「行动页上没列的待办」用错分母**（⚠ 用了守卫口径而不是声明行口径）
    #   ⇒ ⇒ ⇒ **两个数长得不一样** ⇒ ⇒ ⇒ 那是最贴近用户的那一条 ⇒ ⇒ ⇒ 不许口径漂
    'S5132_19_not_on_page_uses_guard_scope': (
        "        'pending_not_on_action_page': sorted(\n            set(item['id'] for item in pending)\n            - set(out['guard']['declared_ids']), key=order),\n",
        "        'pending_not_on_action_page': sorted(\n            set(item['id'] for item in pending)\n            - set(out['guard']['plan_pending_ids']), key=order),\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 受保护 / 不受保护两组反了** ⇒ ⇒ **对照组反了** ⇒ ⇒ ⇒ 危害就反了
    'S5132_20_protected_and_unprotected_swapped': (
        "        'protected': sorted(declared & guard_plan_pending, key=order),\n        'unprotected': sorted(declared - guard_plan_pending, key=order),\n",
        "        'protected': sorted(declared - guard_plan_pending, key=order),\n        'unprotected': sorted(declared & guard_plan_pending, key=order),\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 危害实验只跑受保护组** ⇒ ⇒ **对照组没了** ⇒ ⇒ ⇒ 「同批跑」这条纪律一破
    #   ⇒ ⇒ ⇒ 就没法排除「与编号无关的红」⇒ ⇒ ⇒ 危害就变成假象
    'S5132_21_only_protected_group_dropped': (
        "    dropped = {'protected': [], 'unprotected': []}\n    for group in ('protected', 'unprotected'):\n",
        "    dropped = {'protected': [], 'unprotected': []}\n    for group in ('protected',):\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 拿掉之后用的是【没改过的文本】** ⇒ ⇒ **那个实验根本没做实验**
    'S5132_22_dropped_text_not_used': (
        "            result = guard.audit_action_page(tampered, ua_text, plan_basename,\n",
        "            result = guard.audit_action_page(plan_text, ua_text, plan_basename,\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 空组被折成 `False`** ⇒ ⇒ **「一个都没测」冒充「一个都没抓到」**
    #   ⇒ ⇒ ⇒ **三态不许折** ⇒ ⇒ ⇒ `None` 才是「这一组不存在」
    'S5132_23_empty_group_folded_to_false': (
        "        'drop_undetected_for_all_unprotected': (\n            all(item.get('verdict_after_drop') != 'DRIFTED'\n                for item in dropped['unprotected'])\n            if dropped['unprotected'] else None),\n",
        "        'drop_undetected_for_all_unprotected': (\n            all(item.get('verdict_after_drop') != 'DRIFTED'\n                for item in dropped['unprotected'])\n            if dropped['unprotected'] else False),\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ 拿掉的是【别的编号】** ⇒ ⇒ **拿掉的那条还在** ⇒ ⇒ ⇒ 那个实验白跑
    'S5132_24_wrong_id_dropped': (
        "            tampered = drop_from_declaration(plan_text, guard, number)\n",
        "            tampered = drop_from_declaration(plan_text, guard, '999')\n",
        'scripts/action_page_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **㉕ 编号排序不跟守卫那把尺子** ⇒ ⇒ **同样一批编号排成两种顺序**
    #   ⇒ ⇒ ⇒ 而「本判据的读数必须与守卫【逐字相等】」这句话就只在真仓里碰巧成立
    #   ⇒ ⇒ ⇒ ⚠ **这是本波实测出来的真缺陷**（⚠ `9b` vs `75`）⇒ ⇒ ⇒ 所以它得点名
    'S5132_25_id_order_not_the_guard_order': (
        "    by_file = sorted((item['id'] for item in pending\n                      if shapes[item['id']]['shape'] == 'cites_plan_file'),\n                     key=order)\n",
        "    by_file = sorted((item['id'] for item in pending\n                      if shapes[item['id']]['shape'] == 'cites_plan_file'))\n",
        'scripts/action_page_coverage_audit.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.133 的层**：「外来章节号」那条规则【扩展到外部文件】
#   ⚠ **守卫只读方案文档自己** ⇒ ⇒ **用户入口文件从来没被扫过**
#   ⇒ ⇒ **这一层测的是【三个桶不许折】＋【入口文档不许定义号】
#   ＋【不可判不许折成 0】** —— ⚠ 判据 = 章节锚点审计的合同测试
#   ⇒ ⇒ ⚠ **一层一个文件** —— ⚠ **影子文档法 ＋ 三桶 ＋ 逐行对齐 ＋ 不可判**
S5133_MUTS = {
    # ⚠⚠⚥⚠▣ **① 入口文档的掩码被摘掉** ⇒ ⇒ 外来号被「洗成」本方案的号 ⇒ ⇒ **假绿**
    'S5133_01_entry_heading_mask_removed': (
        "    return text.replace('#', ' ')\n",
        "    return text\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **② 掩码改成【不等长】** ⇒ ⇒ 行号全错 ⇒ ⇒ 报出来的位置是假的
    'S5133_02_entry_mask_not_length_preserving': (
        "    return text.replace('#', ' ')\n",
        "    return text.replace('#', '')\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「不许夹汉字」这条被摘掉** ⇒ ⇒ 那个来源名配到的是【另一句】的号
    'S5133_03_cjk_gap_rule_dropped': (
        "        if guard.CJK_IDEOGRAPH_RE.search(gap):\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 「间隔不许超上限」这条被摘掉** ⇒ ⇒ 同上 ⇒ ⇒ **配到别的句子的号**
    'S5133_04_gap_limit_dropped': (
        "        if len(gap) > guard.FOREIGN_SOURCE_MAX_GAP:\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 「取最近的」变成「取第一个」** ⇒ ⇒ 同一行两处同号 ⇒ 归错桶
    'S5133_05_nearest_source_becomes_first': (
        "        if best is None or match.start() > best[0]:\n",
        "        if best is None:\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 间隔算成【空】** ⇒ ⇒ 汉字规则与上限规则同时失效
    'S5133_06_gap_collapsed_to_empty': (
        "        gap = before[match.end():]\n",
        "        gap = ''\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「守卫认得」这个判断被摘掉** ⇒ ⇒ 合规的那批被重新分桶
    'S5133_07_guard_annotated_ignored': (
        "        if item['guard_annotated']:\n",
        "        if False:\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 「判据认不出」被折成「合规」** ⇒ ⇒ **假绿**
    'S5133_08_unregistered_folded_into_annotated': (
        "                item['bucket'] = BUCKET_UNREGISTERED\n",
        "                item['bucket'] = BUCKET_ANNOTATED\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 「候选」被折成「判据认不出」** ⇒ ⇒ **洞被洗掉**
    'S5133_09_candidate_folded_into_unregistered': (
        "                item['bucket'] = BUCKET_CANDIDATE\n",
        "                item['bucket'] = BUCKET_UNREGISTERED\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 「候选」被折成「合规」** ⇒ ⇒ **洞被洗成没问题**
    'S5133_10_candidate_folded_into_annotated': (
        "                item['bucket'] = BUCKET_CANDIDATE\n",
        "                item['bucket'] = BUCKET_ANNOTATED\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 逐行对齐的游标被摘掉** ⇒ ⇒ 同一行两处同号 ⇒ 位置配错
    'S5133_11_alignment_cursor_dropped': (
        "                    used = index + 1\n",
        "                    used = 0\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 「只取入口文档那几行」这个过滤被摘掉** ⇒ ⇒ 方案文档自己的读数混进来
    'S5133_12_entry_line_filter_dropped': (
        "        if not isinstance(line, int) or line <= offset:\n            continue",
        "        if False:\n            continue",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 行号回退被摘掉** ⇒ ⇒ 报出来的行号是影子文档的行号 ⇒ ⇒ 位置是假的
    'S5133_13_line_offset_dropped': (
        "        by_line.setdefault(line - offset, []).append(ref)\n",
        "        by_line.setdefault(line, []).append(ref)\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 号空间被问错**（⚠ **守卫自己的号被当成外来号**）⇒ ⇒ 假红
    'S5133_14_own_numbers_inverted': (
        "    return set(unique) - foreign\n",
        "    return foreign\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 号空间的探针被摘掉** ⇒ ⇒ 「问守卫」变成「什么都说不是自己的」
    'S5133_15_own_probe_empty': (
        "    probe = '\\n'.join('§%s' % number for number in unique)\n",
        "    probe = ''\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 「来源名」的形状被放宽**（⚠ 扩展名白名单被拆掉）
    'S5133_16_source_shape_extension_closed_set_dropped': (
        r"    r'[\w.-]+\.(?:md|markdown|txt|py|sh|json|ya?ml|toml|ini|cfg|conf|log|fw|plist)'",
        r"    r'[\w.-]+\.[A-Za-z0-9]+'",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 「不可判」被折成「空列表」** ⇒ ⇒ **读不到 ≠ 一个都没有**
    'S5133_17_undecidable_folded_into_empty_list': (
        "            record['foreign_refs'] = None\n",
        "            record['foreign_refs'] = []\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 读不到的入口文件被算成「读到了」** ⇒ ⇒ 覆盖面被虚报
    'S5133_18_unreadable_counted_as_readable': (
        "        'entry_files_readable': len(rels) - undecidable,\n",
        "        'entry_files_readable': len(rels),\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 「洞存在」这个稳定读数被写死成 False** ⇒ ⇒ **结论被洗掉**
    'S5133_19_blind_spot_reading_hardcoded_false': (
        "        'blind_spot_exists': entry_foreign_total > 0,\n",
        "        'blind_spot_exists': False,\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 「守卫那份清单落后」这个稳定读数被写死成 False**
    'S5133_20_stale_source_list_reading_hardcoded_false': (
        "        'guard_source_list_is_stale': buckets[BUCKET_UNREGISTERED] > 0,\n",
        "        'guard_source_list_is_stale': False,\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 桶的计数不累加** ⇒ ⇒ 三桶加起来与总数对不上
    'S5133_21_bucket_counter_not_accumulated': (
        "            buckets[bucket] += 1\n",
        "            buckets[bucket] = 1\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 入口文件的读数总数被写死成 0** ⇒ ⇒ 洞的大小被洗掉
    'S5133_22_entry_foreign_total_hardcoded_zero': (
        "        entry_foreign_total += len(refs)\n",
        "        entry_foreign_total += 0\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 局部指向的「不可判」被改成「可判」** ⇒ ⇒ 假绿
    'S5133_23_local_pointer_claimed_decidable': (
        "        'local_pointer_decidable': False,\n",
        "        'local_pointer_decidable': True,\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ 局部指向的个数不数** ⇒ ⇒ 「读不到」冒充「没有」
    'S5133_24_local_pointer_count_dropped': (
        "        local_count += len(guard.LOCAL_POINTER_RE.findall(raw))\n",
        "        local_count += 0\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉕ 指向的落空过滤被摘掉** ⇒ ⇒ 方案文档自己的落空混进入口文件
    'S5133_25_pointer_line_filter_dropped': ([
        ("        if isinstance(line, int) and line > offset:\n"
         "            copy = dict(item)\n"
         "            copy['file'] = entry_rel\n"
         "            copy['line'] = line - offset\n"
         "            dangling.append(copy)\n",
         "        if isinstance(line, int) and line > 0:\n"
         "            copy = dict(item)\n"
         "            copy['file'] = entry_rel\n"
         "            copy['line'] = line - offset\n"
         "            dangling.append(copy)\n"),
        ("        if isinstance(line, int) and line > offset:\n"
         "            copy = dict(item)\n"
         "            copy['file'] = entry_rel\n"
         "            copy['line'] = line - offset\n"
         "            ambiguous.append(copy)\n",
         "        if isinstance(line, int) and line > 0:\n"
         "            copy = dict(item)\n"
         "            copy['file'] = entry_rel\n"
         "            copy['line'] = line - offset\n"
         "            ambiguous.append(copy)\n")],
        None,
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉖ 上下文窗口的左边界被摘掉** ⇒ ⇒ 窗口退化成「行首」⇒ ⇒ 看错
    'S5133_26_context_window_left_edge_dropped': (
        "    left = max(0, start - width)\n",
        "    left = 0\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉗ 上下文窗口的右边界被摘掉** ⇒ ⇒ 同上
    'S5133_27_context_window_right_edge_dropped': (
        "    right = min(len(text), end + width)\n",
        "    right = len(text)\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉘ 省略号被摘掉** ⇒ ⇒ 窗口看不出被截断了
    'S5133_28_context_window_ellipsis_dropped': (
        "    prefix = '…' if left > 0 else ''\n",
        "    prefix = ''\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉙ 读不到方案文档时不判不可判** ⇒ ⇒ **空文档当空计划**
    'S5133_29_missing_plan_not_unverifiable': (
        "    if plan_text is None:\n        out['verdict'] = 'UNVERIFIABLE'\n",
        "    if False:\n        out['verdict'] = 'UNVERIFIABLE'\n",
        'scripts/section_pointer_audit.py'),
    # ⚠⚠⚥⚠▣ **㉚ 默认入口文档被摘掉** ⇒ ⇒ **入口文件根本不在审计范围里**
    'S5133_30_default_entry_docs_dropped': (
        "    for name in ROOT_ENTRY_DOCS:\n        docs.append(name)\n",
        "    for name in ():\n        docs.append(name)\n",
        'scripts/section_pointer_audit.py'),
}


S5134_MUTS = {
    # ⚠⚠⚥⚠▣ ⚠ **① 掩码被摘掉** ⇒ ⇒ 反引号里的字面量进了号空间 ⇒ ⇒ 占位号混进「本仓无主」
    'S5134_01_backtick_mask_dropped': (
        '        out.append(guard._mask_backtick_section_refs(line))\n',
        '        out.append(line)\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **② 上游那份「本文档拥有哪些号」被无视** ⇒ ⇒ 主人全错
    'S5134_02_own_numbers_ignored': (
        '        own = own_numbers(guard, texts[rel], all_numbers)\n',
        '        own = set()\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **③ 归档件不算主人** ⇒ ⇒ 凭空多出一批【假的「本仓无主」】
    'S5134_03_archived_document_owns_nothing': (
        '    for rel in sorted(texts):\n',
        '    for rel in live:\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **④ 「本文件自己的号」这个判断被摘掉** ⇒ ⇒ 本文档自己的号被当成歧义
    'S5134_04_self_local_check_dropped': (
        '                if number in own_sets[rel]:\n',
        '                if False:\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑤ 【顺序】那条** ⇒ ⇒ 「指错了」被降级 ⇒ ⇒ 已证信号被冲掉
    'S5134_05_misnamed_downgraded_to_no_owner': (
        '                    else:\n                        cls = CLASS_MISNAMED\n',
        '                    else:\n                        cls = CLASS_NO_OWNER\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑥ 「已证洞」被折成「本仓判不了」** ⇒ ⇒ 洞被洗掉
    'S5134_06_misnamed_folded_into_unresolved': (
        '                        cls = CLASS_MISNAMED\n',
        '                        cls = CLASS_UNRESOLVED\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑦ 「本仓无主」被折成「多主人没指名」** ⇒ ⇒ 本仓无主被隐藏
    'S5134_07_no_owner_folded_into_bare_shared': (
        '                elif not owner_list:\n                    cls = CLASS_NO_OWNER\n',
        '                elif not owner_list:\n                    cls = CLASS_BARE_SHARED\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑧ 「多主人没指名」被折成「唯一主人」** ⇒ ⇒ **歧义被隐藏（假绿）**
    'S5134_08_bare_shared_folded_into_bare_unique': (
        '                    cls = CLASS_BARE_SHARED\n',
        '                    cls = CLASS_BARE_UNIQUE\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑨ 「唯一主人」被折成「多主人没指名」** ⇒ ⇒ 规模被夸大
    'S5134_09_bare_unique_folded_into_bare_shared': (
        '                elif len(owner_list) == 1:\n                    cls = CLASS_BARE_UNIQUE\n',
        '                elif len(owner_list) == 1:\n                    cls = CLASS_BARE_SHARED\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑩ 「指名且指对了」被折成「指错了」** ⇒ ⇒ 假阳
    'S5134_10_resolved_folded_into_misnamed': (
        '                    if resolved in owner_list:\n                        cls = CLASS_RESOLVED\n',
        '                    if resolved in owner_list:\n                        cls = CLASS_MISNAMED\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑪ 「那份文件就是这个号的主人」这个判断被摘掉** ⇒ ⇒ 指名的一律判成指错
    'S5134_11_resolved_membership_dropped': (
        '                    if resolved in owner_list:\n',
        '                    if True:\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑫ 【跨仓同名】那条** ⇒ ⇒ 「路径限定」这个必要条件被摘掉
    'S5134_12_qualified_requirement_dropped': (
        '                elif resolved is not None and qualified:\n',
        '                elif resolved is not None:\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑬ 「路径限定」被写死成 True** ⇒ ⇒ 裸文件名被当成钉死了是哪一份
    'S5134_13_qualified_always_true': (
        "    qualified = '/' in token\n",
        '    qualified = True\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑭ 「路径限定」被写死成 False** ⇒ ⇒ 连路径限定名也判不了
    'S5134_14_qualified_always_false': (
        "    qualified = '/' in token\n",
        '    qualified = False\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑮ 路径优先被摘掉** ⇒ ⇒ 带目录的名字解析不到
    'S5134_15_path_priority_dropped': (
        '    if token in by_rel:\n        return token, qualified\n',
        '    if False:\n        return token, qualified\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑯ 【基名不唯一】那条** ⇒ ⇒ 不唯一时也取第一个 ⇒ ⇒ 瞎猜
    'S5134_16_ambiguous_basename_takes_first': (
        '    if len(hits) == 1:\n        return hits[0], qualified\n',
        '    if hits:\n        return hits[0], qualified\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑰ 归档目录段判定放宽成子串匹配** ⇒ ⇒ 「archival-说明」被误判成历史件
    'S5134_17_archive_segment_match_loosened': (
        '        if part.lower() == ARCHIVE_SEGMENT:\n',
        '        if ARCHIVE_SEGMENT in part.lower():\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑱ 历史件的文件名标记被摘掉**
    'S5134_18_historical_marker_dropped': (
        '    return HISTORICAL_MARKER in parts[-1].upper()\n',
        '    return False\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑲ 归档件被当成现行文档扫** ⇒ ⇒ 历史件的引用混进危害面
    'S5134_19_archived_treated_as_live': (
        '    live = [rel for rel in sorted(texts) if not is_archived(rel)]\n',
        '    live = sorted(texts)\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑳ 桶的计数不累加** ⇒ ⇒ 三桶加起来与总数对不上
    'S5134_20_bucket_counter_not_accumulated': (
        '            buckets[BUCKET_ONE_OWNER] += 1\n',
        '            buckets[BUCKET_ONE_OWNER] = 1\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉑ 「本仓无主」那个桶不累加** ⇒ ⇒ 规模被隐藏
    'S5134_21_no_owner_bucket_not_accumulated': (
        '            buckets[BUCKET_NO_OWNER] += 1\n',
        '            buckets[BUCKET_NO_OWNER] = 1\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉒ 稳定读数被写死成 False** ⇒ ⇒ **结论被洗掉**
    'S5134_22_stable_reading_hardcoded_false': (
        "        'same_number_multiple_owners_exists': buckets[BUCKET_MANY_OWNERS] > 0,\n",
        "        'same_number_multiple_owners_exists': False,\n",
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉓ 「引用总数」少算一个** ⇒ ⇒ 完整性断言破
    'S5134_23_references_scanned_undercounted': (
        "            'references_scanned': sum(counts.values()),\n",
        "            'references_scanned': sum(counts.values()) - 1,\n",
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉔ 「靠裸文件名判成已解析」这个附注不累加** ⇒ ⇒ 诚实附注被洗掉
    'S5134_24_bare_name_counter_not_accumulated': (
        '                        bare_name_resolved += 1\n',
        '                        bare_name_resolved = 0\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉕ 「整行别处写了来源形状」这个附注不累加** ⇒ ⇒ 诚实附注被洗掉
    'S5134_25_shared_elsewhere_not_accumulated': (
        '                        shared_elsewhere += 1\n',
        '                        shared_elsewhere = 0\n',
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉖ 逐号两面里「可疑引用数」被写死成 0** ⇒ ⇒ 危害面被隐藏
    'S5134_26_suspect_refs_hardcoded_zero': (
        "            'suspect_refs': sum(1 for c in classes\n                                if c in PROVEN_DEFECTS + NEEDS_ADJUDICATION),\n",
        "            'suspect_refs': 0,\n",
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉗ 逐号两面的「主人个数」被写死成 1** ⇒ ⇒ 结构面被隐藏
    'S5134_27_number_face_owner_count_hardcoded': (
        "            'owners': len(owners.get(number, [])),\n",
        "            'owners': 1,\n",
        'scripts/section_number_registry.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉘ 归档主人那个旗标被写死成 False** ⇒ ⇒ 归档件的影响被隐藏
    'S5134_28_archived_owner_flag_hardcoded_false': (
        "                        'archived': is_archived(owner_list[0])})\n",
        "                        'archived': False})\n",
        'scripts/section_number_registry.py'),
}


S5135_MUTS = {
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉗ 「真探针」的口径被改坏** ⇒ ⇒ **普通脚本被说成探针**
    'S5135_27_real_probe_shape_broken': (
        "        entry['is_probe'] = script.endswith('_probe')",
        "        entry['is_probe'] = script.endswith('_pro')",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **① 假树哨兵被摘掉** ⇒ ⇒ **假树全被判成真树** ⇒ ⇒ **那个形态直接消失**
    'S5135_01_fake_sentinel_dropped': (
        "FAKE_SENTINELS = ('/nonexistent', '/dev/null', '/tmp/wa-no-such')",
        'FAKE_SENTINELS = ()',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **② 探针名的形状被改坏** ⇒ ⇒ **一道闸都认不出来**
    'S5135_02_probe_shape_broken': (
        "PROBE_INVOCATION_RE = re.compile(r'scripts[/]([A-Za-z0-9_]+)[.]py\\b')",
        "PROBE_INVOCATION_RE = re.compile(r'ZZZ([A-Za-z0-9_]+)ZZZ')",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **③ 「含 `/`」这条被摘掉** ⇒ ⇒ **仓内相对路径全被漏掉**
    'S5135_03_path_like_slash_dropped': (
        "PATH_LIKE_RE = re.compile(r'/|^[~.]')",
        "PATH_LIKE_RE = re.compile(r'^[~.]')",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **④ `search` 被改成 `match`** ⇒ ⇒ **锚到开头 ⇒ ⇒ 仓内相对路径漏掉**
    'S5135_04_path_like_search_to_match': (
        '        if not PATH_LIKE_RE.search(value):',
        '        if not PATH_LIKE_RE.match(value):',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑤ 折叠写法（`run: >-`）不再拼接** ⇒ ⇒ **那几行命令读不全**
    'S5135_05_folded_run_block_dropped': (
        "            if rest and rest not in ('>', '>-', '|', '|-', '>-', '>'):",
        '            if True:',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑥ 「真假混」被折成「真树」** ⇒ ⇒ **最危险的那个形状被藏起来**
    'S5135_06_mixed_folded_into_real': (
        '    if fake and real:\n        bucket = GATE_MIXED',
        '    if fake and real:\n        bucket = GATE_REAL',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑦ 「真假混」被折成「假树」** ⇒ ⇒ **同上**
    'S5135_07_mixed_folded_into_fake': (
        '    if fake and real:\n        bucket = GATE_MIXED',
        '    if fake and real:\n        bucket = GATE_FAKE',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑧ 「没有路径参数」那个闸被折成「假树」** ⇒ ⇒ **读仓的闸说成读假树**
    'S5135_08_no_path_gate_folded_into_fake': (
        "        #   ⇒ ⇒ **仓库内的判据（⚠ 如 `plan_coverage_probe`）读的就是【真树】**\n"
        "        bucket = GATE_REAL",
        "        #   ⇒ ⇒ **仓库内的判据（⚠ 如 `plan_coverage_probe`）读的就是【真树】**\n"
        "        bucket = GATE_FAKE",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑨ `fake_only` 恒假** ⇒ ⇒ **「只量假树的闸」这个形态被洗掉**
    'S5135_09_fake_only_always_false': (
        "        entry['fake_only'] = (GATE_FAKE in entry['buckets']",
        "        entry['fake_only'] = (False and GATE_FAKE in entry['buckets']",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑩ `fake_only` 恒真** ⇒ ⇒ **每个探针都被说成只量假树**
    'S5135_10_fake_only_always_true': (
        "        entry['fake_only'] = (GATE_FAKE in entry['buckets']\n"
        "                              and not entry['real_tree_gate']\n"
        "                              and GATE_MIXED not in entry['buckets'])",
        "        entry['fake_only'] = True",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑪ `fake_only` 不再看 mixed** ⇒ ⇒ **两个桶重叠** ⇒ ⇒ **「三桶不许折」破了**
    'S5135_11_fake_only_ignores_mixed': (
        "                              and GATE_MIXED not in entry['buckets'])",
        '                              and True)',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑫ 「旗标齐全」这条被摘掉** ⇒ ⇒ **没钉住形状的也算钉住了**
    'S5135_12_pinned_flag_check_dropped': (
        '            if flags and not all(flag in block for flag in flags):\n                continue',
        '            if False:\n                continue',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑬ 「这个函数在跑那个探针」这条被摘掉** ⇒ ⇒ **跨文件假阳**
    'S5135_13_pinned_probe_check_dropped': (
        '            if script not in block and name != canonical:\n                continue',
        '            if False:\n                continue',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑭ 「含假树哨兵」这条被摘掉** ⇒ ⇒ **别的形状也被算成钉住**
    'S5135_14_pinned_sentinel_check_dropped': (
        "            if '/nonexistent' not in block:\n                continue",
        '            if False:\n                continue',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑮ 「只对假树闸求钉住者」这条被摘掉** ⇒ ⇒ **真树闸也开始求** ⇒ ⇒ 噪声
    'S5135_15_pinned_scope_condition_dropped': (
        "            if GATE_FAKE in entry['buckets'] else [])",
        '            if True else [])',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑯ 测试函数块的边界认不出来** ⇒ ⇒ **「钉住者」一个都报不出来**
    'S5135_16_test_function_boundary_broken': (
        "        if line.startswith('def test_') or line.startswith('    def test_'):",
        '        if False:',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑰ 「CI 那组旗标」被摘掉** ⇒ ⇒ **「旗标齐全」那条退化成空条件** ⇒ ⇒ 假绿
    'S5135_17_ci_shape_flags_dropped': (
        "    return sorted(set(re.findall(r'--(fail-on-[a-z-]+)', command)))",
        '    return []',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑱ 桶的计数不累加** ⇒ ⇒ **规模对不上**
    'S5135_18_bucket_count_not_accumulated': (
        "        counts[info['bucket']] += 1",
        "        counts[info['bucket']] = 1",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑲ 稳定读数被写死成 False** ⇒ ⇒ **结论被洗掉**
    'S5135_19_stable_reading_hardcoded_false': (
        "        'a_gate_runs_only_on_a_fake_tree_exists': bool(fake_only),",
        "        'a_gate_runs_only_on_a_fake_tree_exists': False,",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑳ 稳定读数被写死成 True** ⇒ ⇒ **假绿**
    'S5135_20_stable_reading_hardcoded_true': (
        "        'a_fake_shape_is_pinned_by_a_contract_test_exists': bool(pinned),",
        "        'a_fake_shape_is_pinned_by_a_contract_test_exists': True,",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉑ 判决被写死** ⇒ ⇒ **读不出来时也说是读到了**
    'S5135_21_verdict_hardcoded': (
        "    out['verdict'] = 'READ'",
        "    out['verdict'] = 'UNVERIFIABLE'",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉒ 读数的出处被抹掉** ⇒ ⇒ **读数没有时刻 ＋ 没有机器**
    'S5135_22_provenance_dropped': (
        "    out['provenance'] = provenance(now)\n    return out\n\n\n# ─────",
        "    out['provenance'] = {}\n    return out\n\n\n# ─────",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉓ 路径分类恒真** ⇒ ⇒ **真树被判成假树**
    'S5135_23_classify_path_always_true': (
        '    for sentinel in FAKE_SENTINELS:\n        if sentinel in value:\n            return True\n    return False',
        '    for sentinel in FAKE_SENTINELS:\n        if sentinel in value:\n            return True\n    return True',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉔ 路径分类恒假** ⇒ ⇒ **假树被判成真树**
    'S5135_24_classify_path_always_false': (
        '    for sentinel in FAKE_SENTINELS:\n        if sentinel in value:\n            return True\n    return False',
        '    for sentinel in FAKE_SENTINELS:\n        if sentinel in value:\n            return False\n    return False',
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉕ 工作流读不到被判成【读到了】** ⇒ ⇒ **读不到 ≠ 读到了**
    'S5135_25_unreadable_workflow_folded_into_read': (
        "    if text is None:\n        out['verdict'] = 'UNVERIFIABLE'",
        "    if text is None:\n        out['verdict'] = 'READ'",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉖ 「被闸住的探针数」被写死** ⇒ ⇒ **规模被藏起来**
    'S5135_26_probe_gate_count_wrong': (
        "        'scripts_gated': len(script_gates),",
        "        'scripts_gated': 0,",
        'scripts/ci_scope_audit.py'),
}
PROBE_MAP = {'deploy': 'scripts/model_gateway_probe.py',
             'retract': 'scripts/plan_coverage_probe.py',
             'sheet': 'scripts/plan_coverage_probe.py',
             'declared': 'scripts/model_gateway_probe.py',
             'anchor': 'scripts/plan_coverage_probe.py',
             'shared': 'scripts/_declared_vs_measured.py',
             'claim': 'scripts/plan_coverage_probe.py',
             # ⚠⚠⚥⚠▣⚠▣ **§5.85 的三层**（⚠ **接线层跨 8 个文件**）
             'wiring': 'scripts/plan_coverage_probe.py',
             'conflict': 'scripts/plan_coverage_probe.py',
             'render': 'scripts/_declared_vs_measured.py',
             's586': 'scripts/channel_probe.py',
             's587': 'scripts/memory_layer_probe.py',
             's588': 'scripts/plan_coverage_probe.py',
             's5101': 'scripts/planning_probe.py',
             's5103': 'scripts/plan_coverage_probe.py',
             's5104': 'scripts/planning_probe.py',
             's5108': 'scripts/declaration_drift_sweep.py',
             's5109': 'scripts/_declared_vs_measured.py',
             's5110': 'scripts/planning_probe.py',
             's5111': 'scripts/plan_coverage_probe.py',
             's5112': 'scripts/_bounded_read.py',
             's5113': 'scripts/_bounded_read.py',
             's5114': 'scripts/model_gateway_probe.py',
             's5115': 'scripts/_bounded_read.py',
             's5116': 'scripts/plan_coverage_probe.py',
             's5117': 'scripts/plan_coverage_probe.py',
             's5118': 'scripts/plan_coverage_probe.py',
             's5119': 'tests/test_bounded_subprocess_contract.py',
             's5120': 'scripts/thermal_threshold_audit.py',
             's5121': 'scripts/candidate_source_audit.py',
             's5122': 'scripts/deploy_tree_audit.py',
             's5123': 'scripts/release_manifest_audit.py',
             's5124': 'scripts/fleet_worker_drift_audit.py',
             's5125': 'scripts/release_closure_audit.py',
             's5126': 'scripts/release_unit_audit.py',
             's5127': 'scripts/backup_release_audit.py',
             's5128': 'scripts/backup_scope_audit.py',
             's5129': 'scripts/restore_drill_audit.py',
             's5130': 'scripts/model_residency_audit.py',
             's5131': 'scripts/resident_tick_audit.py',
             's5132': 'scripts/action_page_coverage_audit.py',
             's5133': 'scripts/section_pointer_audit.py',
             's5134': 'scripts/section_number_registry.py',
             's5135': 'scripts/ci_scope_audit.py',
             's5136': 'scripts/ci_gate_reachability_audit.py',
             's5137': 'scripts/rule_registry_scope_audit.py',
             's5138': 'scripts/self_limit_audit.py',
             's5139': 'scripts/pending_item_audit.py',
             's5140': 'scripts/evidence_index_audit.py',
             's5141': 'scripts/invariant_audit.py',
             's5142': 'scripts/data_class_audit.py',
             's5143': 'scripts/gate_semantics_audit.py',
             's5144': 'scripts/domain_boundary_audit.py',
             's5145': 'scripts/declared_count_audit.py',
             's5146': 'scripts/_plist_reader.py',
             's5147': 'scripts/_skip_surface.py',
             's5148': 'scripts/declared_surface_audit.py',
             's5149': 'scripts/accepted_red_link_audit.py',
             's5150': 'scripts/red_attribution_audit.py',
             's5151': 'scripts/declaration_stability_audit.py',
             's5152': 'scripts/declaration_admission.py',
             's5153': 'scripts/runtime_snapshot_audit.py',
             's5154': 'scripts/daily_readings.py',
             's5155': 'scripts/documents_change_audit.py',
             's5156': 'scripts/daily_reading_coverage_audit.py',
             's5157': 'scripts/daily_reading_coverage_audit.py',
             's5158': 'scripts/readings_receipt_audit.py',
             's5159': 'scripts/gate_baseline_audit.py',
             's5160': 'scripts/attribution_readiness_audit.py',
             's5161': 'scripts/readings_trend_audit.py',
             's5162': 'scripts/suite_denominator_audit.py',
             's5163': 'scripts/_provenance.py',
             's5164': 'scripts/rule_registry_scope_audit.py'}


S5126_MUTS = {
    # ⚠⚠⚥⚠▣ **① 累加语义被破坏** ⇒ ⇒ **嵌在【与 `suffix` 无关】的 `if`
    #   里的 `required` 赋值走不到** ⇒ ⇒ **那个单元的清单变成【空】**
    #   ⇒ ⇒ **⇒ 而「空」会被当成「这个单元不需要文件」**
    'S5126_01_accumulate_semantics_dropped': (
        "                    state['branches'] += 1\n"
        "                    walk(st.body)\n"
        "                    walk(st.orelse)\n",
        "                    state['branches'] += 1\n"
        "                    walk(st.body)\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **② `list(模块级常量)` 这个形态认不出来** ⇒ ⇒ **那份清单
    #   被折成【空】** ⇒ ⇒ **⇒ 而「gateway 单元要 6 个文件」变成「要 0 个」**
    'S5126_02_list_of_module_constant_not_recognized': (
        "    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \\\n"
        "            and node.func.id == 'list' and len(node.args) == 1 \\\n"
        "            and isinstance(node.args[0], ast.Name) \\\n"
        "            and node.args[0].id in consts:\n",
        "    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \\\n"
        "            and node.func.id == 'nope' and len(node.args) == 1 \\\n"
        "            and isinstance(node.args[0], ast.Name) \\\n"
        "            and node.args[0].id in consts:\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **③ f-string 里的 `suffix` 被替换成空** ⇒ ⇒ **每个单元的
    #   清单都变成【同一个名字】** ⇒ ⇒ **⇒ 「按单元算」这件事被架空**
    'S5126_03_suffix_in_fstring_dropped': (
        "                        parts.append(str(suffix))\n",
        "                        parts.append('')\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 认不出来的形态 ⇒ ⇒ 猜一个空清单**（⚠ 本该报【不可判】）
    #   ⇒ ⇒ **⇒ 不可判被折成「零个文件」⇒ ⇒ **那是最坏的一种折法**
    #   ⇒ ⇒ **⇒ 而「部分已知」那一支最容易被这样折掉**
    'S5126_04_unknown_expression_guessed_as_empty': (
        "                value = _eval_required_expr(st.value, consts, suffix)\n"
        "                if value is None:\n"
        "                    state['undetermined'] = True\n"
        "                    return\n"
        "                add(value)\n"
        "            elif isinstance(st, ast.AugAssign) \\\n",
        "                value = _eval_required_expr(st.value, consts, suffix)\n"
        "                if value is None:\n"
        "                    value = []\n"
        "                add(value)\n"
        "            elif isinstance(st, ast.AugAssign) \\\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 闭包口径不复用 §5.125 那把尺子** ⇒ ⇒ **自己算一遍**
    #   ⇒ ⇒ **⇒ 「唯一实现不许复制」这条被破坏** ⇒ ⇒ **两份实现会分叉**
    'S5126_05_closure_ruler_not_reused': (
        "            gaps, gap_unknown = closure_gaps(root, files, index)\n",
        "            gaps, gap_unknown = ((), [])\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 缺口总数折成 0** ⇒ ⇒ **「有缺口」这件事从读数里消失**
    #   ⇒ ⇒ **⇒ 而真仓断言靠的正是这个数** ⇒ ⇒ **⇒ 缺口只许缩不许长这条断了**
    'S5126_06_unit_gaps_total_folded_to_zero': (
        "        'unit_gaps_total': sum(len(u['gaps']) for u in units\n"
        "                                if u['state'] == 'READ'),\n",
        "        'unit_gaps_total': 0,\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 差集只算一个方向** ⇒ ⇒ **另一半方向的差异看不见**
    #   ⇒ ⇒ **⇒ 而【包含关系】那一侧恰好是空的 ⇒ ⇒ **差集看起来永远干净**
    'S5126_07_difference_loses_one_direction': (
        "            'in_installer_only': sorted(gateway_set - manifest_set),\n",
        "            'in_installer_only': [],\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ docstring 里提一句文件名 ⇒ ⇒ 被算成「会写」**
    #   ⇒ ⇒ **⇒ 这就是 §5.65 的坑**（⚠ docstring 在 AST 里也是 `Constant`）
    #   ⇒ ⇒ **⇒ 「发布器会不会写出处证明」这个判断变假阳**
    'S5126_08_docstring_counted_as_a_write': (
        "    docs = _docstring_nodes(tree)\n"
        "    for node in ast.walk(tree):\n"
        "        if isinstance(node, ast.Constant) and isinstance(node.value, str):\n"
        "            if id(node) in docs:\n"
        "                continue\n"
        "            if filename in node.value:\n"
        "                return True\n",
        "    docs = set()\n"
        "    for node in ast.walk(tree):\n"
        "        if isinstance(node, ast.Constant) and isinstance(node.value, str):\n"
        "            if filename in node.value:\n"
        "                return True\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 「有缺口的单元」名单折成空** ⇒ ⇒ **缺口从摘要里消失**
    #   ⇒ ⇒ **⇒ 而 CI 上的真闸（真仓断言）靠的正是这个名单**
    'S5126_09_units_with_gaps_folded_to_empty': (
        "        'units_with_gaps': sorted(u['suffix'] for u in units\n"
        "                                  if u['state'] == 'READ' and u['gaps']),\n",
        "        'units_with_gaps': [],\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 「读不到」⇒ ⇒ 不计进【不可判】** ⇒ ⇒ **⇒ 而「读不到」
    #   与「没有单元」长得一模一样** ⇒ ⇒ **⇒ 不可判不许折成 0**
    #   ⇒ ⇒ **⇒ 而真仓断言靠的正是 `units_undetermined`**
    'S5126_10_unreadable_installer_not_counted_as_undetermined': (
        "    else:\n"
        "        undetermined.append('（安装器的清单读不到）')\n",
        "    else:\n"
        "        pass\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 循环 / 异常里藏的 `required` 不报不可判** ⇒ ⇒ **它被静默跳过**
    #   ⇒ ⇒ **⇒ 「查不了」被折成「没有」**
    'S5126_11_loop_hidden_required_not_undetermined': (
        "                if _touches_required(st):\n"
        "                    state['undetermined'] = True\n"
        "                    return\n",
        "                if False:\n"
        "                    state['undetermined'] = True\n"
        "                    return\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 文件去重被去掉** ⇒ ⇒ **同一个文件在清单里出现两次**
    #   ⇒ ⇒ **⇒ 而「清单 ＝ 集合」这个不变量被破坏**
    'S5126_12_duplicate_files_not_deduplicated': (
        "    def add(items):\n"
        "        for item in items:\n"
        "            if item not in state['files']:\n"
        "                state['files'].append(item)\n",
        "    def add(items):\n"
        "        for item in items:\n"
        "            state['files'].append(item)\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ `units_read` 折成 0** ⇒ ⇒ **「读到了几个单元」这个数消失**
    #   ⇒ ⇒ **⇒ 而不可判不许折成 0**
    'S5126_13_units_read_folded_to_zero': (
        "        'units_read': len([u for u in units if u['state'] == 'READ']),\n",
        "        'units_read': 0,\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 安装器那份清单被复制一份** ⇒ ⇒ **「唯一真源」这条被破坏**
    #   ⇒ ⇒ **⇒ 而那份复制品会腐，⚠ 而没人知道它什么时候腐的**
    'S5126_14_installer_list_copied_instead_of_read': (
        "    gateway_files = consts.get('GATEWAY_RELEASE_FILES') if consts else None\n",
        "    gateway_files = ['scripts/model_gateway_probe.py'] if consts else None\n",
        'scripts/release_unit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 出处证明只认【模块级】的字面量** ⇒ ⇒ **⇒ 而真仓那个
    #   字面量在【函数体】里** ⇒ ⇒ **⇒ ⇒ 「会写」被判成「不会写」**
    #   ⇒ ⇒ **⇒ 而这正是 §5.65 那条教训的另一半**（⚠ 不许过窄，⚠ 也不许过宽）
    'S5126_15_evidence_only_module_level_literals': (
        "    docs = _docstring_nodes(tree)\n"
        "    for node in ast.walk(tree):\n"
        "        if isinstance(node, ast.Constant) and isinstance(node.value, str):\n"
        "            if id(node) in docs:\n"
        "                continue\n"
        "            if filename in node.value:\n"
        "                return True\n"
        "    return False\n",
        "    docs = _docstring_nodes(tree)\n"
        "    for node in tree.body:\n"
        "        if isinstance(node, ast.Assign) \\\n"
        "                and isinstance(node.value, ast.Constant) \\\n"
        "                and isinstance(node.value.value, str) \\\n"
        "                and filename in node.value.value:\n"
        "            return True\n"
        "    return False\n",
        'scripts/release_unit_audit.py'),
}


S5127_MUTS = {
    # ⚠⚠⚥⚠▣ **① 归档前缀被去掉** ⇒ ⇒ **归档成员名对不上发布清单的相对路径**
    #   ⇒ ⇒ **⇒ 「备份救不回」这个结论【凭空消失】**（⚠ 而实测它是真的）
    'S5127_01_archive_prefix_dropped': (
        "        in_archive = (member_names is not None\n"
        "                      and (ARCHIVE_PREFIX + rel) in member_names)\n",
        "        in_archive = (member_names is not None\n"
        "                      and rel in member_names)\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **② 部署态那一侧不看文件是否存在** ⇒ ⇒ **「清单要它、⚠ 而部署态里
    #   没有」那一桶【整个消失】** ⇒ ⇒ **⇒ 部署态的缺口就看不见了**
    'S5127_02_release_side_always_true': (
        "        in_release = (chosen is not None\n"
        "                      and (chosen / rel).is_file())\n",
        "        in_release = chosen is not None\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「两边都没有」那一桶被去掉** ⇒ ⇒ **⇒ 备份救不回的文件
    #   【一个都不报】** ⇒ ⇒ **⇒ 而那是本波的主角**
    'S5127_03_neither_bucket_dropped': (
        "        else:\n"
        "            neither.append(rel)\n",
        "        else:\n"
        "            pass\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 归档成员表里的【目录项】也算文件** ⇒ ⇒ **⇒ 「只在归档里」的
    #   目录名被算成文件** ⇒ ⇒ **⇒ 桶的数被污染**
    'S5127_04_directory_entries_counted_as_files': (
        "                names = sorted(m.name for m in tf.getmembers() if m.isfile())\n",
        "                names = sorted(m.name for m in tf.getmembers())\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 读【最旧】那个归档而不是最新的** ⇒ ⇒ **⇒ 读数会随时间
    #   变化** ⇒ ⇒ **⇒ 而判据必须【两台机一样】**
    # ⚠⚠⚥⚠▣ **⑤ 读【最旧】那个归档而不是最新的** ⇒ ⇒ **⇒ 读数会随时间
    #   变化** ⇒ ⇒ **⇒ 而判据必须【两台机一样】**
    'S5127_05_oldest_archive_picked': (
        "    for candidate in reversed(archives):\n",
        "    for candidate in archives:\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ sha256 读成空摘要** ⇒ ⇒ **⇒ 回执自校验【永远对不上】**
    #   ⇒ ⇒ **⇒ 而真机上那个回执【是对得上的】**（⚠ 那是假红）
    'S5127_06_digest_never_matches': (
        "            if _sha256_of(archive) != receipt['sha256']:\n"
        "                return False\n",
        "            if _sha256_of(archive) == receipt['sha256']:\n"
        "                return False\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 回执校验不到任何一份时 ⇒ ⇒ 折成 True** ⇒ ⇒ **⇒ 「没有回执」
    #   会被说成「可自证」** ⇒ ⇒ **⇒ 不可判不许折成 True**
    'S5127_07_no_receipt_folded_to_true': (
        "    return True if checked else None\n",
        "    return True\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 读不到归档时折成空成员表** ⇒ ⇒ **⇒ 「不可判」被折成
    #   「零个成员」** ⇒ ⇒ **⇒ 而那是最坏的一种折法**
    # ⚠⚠⚥⚠▣ **⑧ 坏归档被【静默跳过】⇒ ⇒ 那个归档里的文件【全部消失】**
    #   ⇒ ⇒ **⇒ 而「它其实存在」这件事没人知道** ⇒ ⇒ **⇒ 不可判不许折成空**
    'S5127_08_broken_archive_silently_skipped': (
        "        except (OSError, tarfile.TarError):\n"
        "            continue\n"
        "        return {'archive': candidate.name, 'members': names}\n",
        "        except (OSError, tarfile.TarError):\n"
        "            return {'archive': candidate.name, 'members': []}\n"
        "        return {'archive': candidate.name, 'members': names}\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 「救不回」那个数折成 0** ⇒ ⇒ **⇒ 摘要里那个主角数字消失**
    'S5127_09_unrecoverable_count_folded_to_zero': (
        "        'unrecoverable_from_backup': len(neither),\n",
        "        'unrecoverable_from_backup': 0,\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 回执自证的结果被折成 True** ⇒ ⇒ **⇒ 「对不上」被说成
    #   「可自证」** ⇒ ⇒ **⇒ 备份链的第一道闸就废了**
    'S5127_10_receipt_result_folded_to_true': (
        "        'receipt_self_verified': _receipt_ok(archive_dir),\n",
        "        'receipt_self_verified': True,\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 「两边都有」那个数折成 0** ⇒ ⇒ **⇒ 覆盖度从读数里消失**
    'S5127_11_in_both_count_folded_to_zero': (
        "        'in_both': len(in_both),\n",
        "        'in_both': 0,\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 选 release 时取【最旧】的那个** ⇒ ⇒ **⇒ 读数会随时间
    #   变化** ⇒ ⇒ **⇒ 而判据必须【两台机一样】**
    'S5127_12_oldest_release_picked': (
        "    entries.sort(key=lambda p: p.name)\n"
        "    return entries[-1]\n",
        "    entries.sort(key=lambda p: p.name)\n"
        "    return entries[0]\n",
        'scripts/backup_release_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ release 目录名那个列表读不出来时折成空列表** ⇒ ⇒ **⇒
    #   「读不到」被折成「一个都没有」** ⇒ ⇒ **⇒ 不可判不许折成空**
    'S5127_13_release_ids_folded_to_empty': (
        "        return sorted(p.name for p in Path(releases_root).iterdir() if p.is_dir())\n"
        "    except OSError:\n"
        "        return None\n",
        "        return sorted(p.name for p in Path(releases_root).iterdir() if p.is_dir())\n"
        "    except OSError:\n"
        "        return []\n",
        'scripts/backup_release_audit.py'),
}

S5128_MUTS = {
    # ⚠⚠⚥⚠▣ **① AST 形状认错那个变量名** ⇒ ⇒ **⇒ 白名单永远认不出来**
    #   ⇒ ⇒ **⇒ 「机制跑的是哪份代码」这个读数【整个空掉】**
    'S5128_01_ast_home_name_changed': (
        "                    and element.left.id == 'home'\n",
        "                    and element.left.id == 'HOME'\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **② 形状守卫被去掉** ⇒ ⇒ **⇒ 认不出的列表也会被当成白名单**
    #   ⇒ ⇒ **⇒ docstring 里那个列表会被算进去**（⚠ §5.65 的坑）
    'S5128_02_shape_guard_dropped': (
        "        if shape_ok and values:\n",
        "        if values:\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 源码读不出时折成空列表** ⇒ ⇒ **⇒ 「不可判」被折成
    #   「白名单是空的」** ⇒ ⇒ **⇒ 而空列表会被读成「它没有白名单」**
    'S5128_03_unreadable_source_folded_to_empty': (
        "        if shape_ok and values:\n"
        "            return values\n"
        "    return None\n",
        "        if shape_ok and values:\n"
        "            return values\n"
        "    return []\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 按【错误的 basename】认那支脚本** ⇒ ⇒ **⇒ 「拉取」那个 job
    #   被当成备份调度** ⇒ ⇒ **⇒ 而真的那个备份调度反而不算数**
    'S5128_04_job_matched_by_the_wrong_basename': (
        "            if os.path.basename(argument) == os.path.basename(SNAPSHOT_REL):\n",
        "            if os.path.basename(argument) == 'pull-backups.sh':\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ LaunchAgents 目录【不存在】不再当不可判** ⇒ ⇒ **⇒ 「0 个 job」
    #   被当成读数** ⇒ ⇒ **⇒ 而「没有那个目录」≠「有那个目录但里面没有」**
    'S5128_05_missing_launchd_dir_folded_to_zero': (
        "    base = Path(launchd_dir)\n"
        "    if not base.is_dir():\n"
        "        return None\n",
        "    base = Path(launchd_dir)\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 「读不到」被折成「不在」** ⇒ ⇒ **⇒ 权限错误会被说成
    #   「这台机器上没有那个东西」** ⇒ ⇒ **⇒ 而「读不到」≠「不在」**
    'S5128_06_unreadable_item_folded_to_absent': (
        "    except FileNotFoundError:\n"
        "        return 'absent', False\n",
        "    except OSError:\n"
        "        return 'absent', False\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 归档读不到时被折成「已覆盖」** ⇒ ⇒ **⇒ 「备到了没有」这个
    #   问题被回答成「备到了」** ⇒ ⇒ **⇒ 不可判不许折成 True**
    'S5128_07_unreadable_archive_folded_to_covered': (
        "                coverage_undetermined.append(item)\n",
        "                covered.append(item)\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 【压根不存在】的项被算成「存在却没备」** ⇒ ⇒ **⇒ 本波修掉的
    #   那个假读数又回来了** ⇒ ⇒ **⇒ 一个不存在的路径不可能「没备下来」**
    'S5128_08_absent_item_counted_as_uncovered': (
        "            absent.append(item)\n",
        "            uncovered.append(item)\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 匹配到的成员恒为非空** ⇒ ⇒ **⇒ 「没备下来」那一桶永远是空**
    'S5128_09_missing_file_counted_as_covered': (
        "    return set([item]) if item in members else set()\n",
        "    return set([item])\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 目录项的路径前缀被去掉** ⇒ ⇒ **⇒ 目录成员全都不匹配**
    #   ⇒ ⇒ **⇒ 目录型白名单项永远备不到**
    'S5128_10_directory_prefix_dropped': (
        "        prefix = item.rstrip('/') + '/'\n",
        "        prefix = item\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 「静默少备」的差集方向反了** ⇒ ⇒ **⇒ 报出来的是【多备】的
    #   那些** ⇒ ⇒ **⇒ 而本波那个数整个反了**
    'S5128_11_silent_loss_subtraction_reversed': (
        "        lost = sorted(repo_coverage['_covered_files'] - record_coverage['_covered_files'])\n",
        "        lost = sorted(record_coverage['_covered_files'] - repo_coverage['_covered_files'])\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 「静默少备」那个数折成 0** ⇒ ⇒ **⇒ 摘要里那个主角数字消失**
    'S5128_12_silent_loss_count_folded_to_zero': (
        "        record['silent_loss_file_count'] = len(lost)\n",
        "        record['silent_loss_file_count'] = 0\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 回执里的【路径列表】不算覆盖度** ⇒ ⇒ **⇒ 判据说「回执说得出
    #   备了几个」时它其实没说**
    'S5128_13_receipt_list_not_counted_as_coverage': (
        "            if isinstance(value, (int, list)):\n",
        "            if isinstance(value, int):\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 「同秒挤出来几份」恒为 1** ⇒ ⇒ **⇒ 「那不是备份历史、那是一次
    #   性产物」这个读数消失** ⇒ ⇒ **⇒ 而那是本波的一半证据**
    'S5128_14_burst_always_one': (
        "        'same_second_burst_max': burst,\n",
        "        'same_second_burst_max': 1,\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ LaunchAgents 目录读不到时折成 0** ⇒ ⇒ **⇒ 「不可判」被折成
    #   「一个 job 都没有」**
    'S5128_15_unreadable_launchd_folded_to_zero': (
        "        'scheduler_found': (len(jobs) if jobs is not None else None),\n",
        "        'scheduler_found': (len(jobs) if jobs is not None else 0),\n",
        'scripts/backup_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 「备到了几项」被换成「白名单有几项」** ⇒ ⇒ **⇒ 覆盖度那个数
    #   永远是白名单的全量** ⇒ ⇒ **⇒ 覆盖度从读数里消失**
    'S5128_16_covered_count_replaced_by_whitelist_size': (
        "        'covered_count': repo_coverage['covered_item_count'],\n",
        "        'covered_count': len(repo_coverage['whitelist']),\n",
        'scripts/backup_scope_audit.py'),
}

S5129_MUTS = {
    # ⚠⚠⚥⚠▣ **① shell 一行多键时只看第一个匹配** ⇒ ⇒ **⇒ 那份回执里的
    #   写死值被漏掉** ⇒ ⇒ **⇒ 而那正是本波那个洞本身**
    'S5129_01_shell_only_first_match_per_line': (
        "        for matched in _SHELL_LITERAL.finditer(line):\n",
        "        for matched in [_SHELL_LITERAL.search(line)]:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **② `.get(key, 默认值)` 那种形状被跳过** ⇒ ⇒ **⇒ 默认值里
    #   那个写死的字符串看不见** ⇒ ⇒ **⇒ 「NOT_RUN 被写死了两处」少一处**
    'S5129_02_get_default_shape_skipped': (
        "        if len(node.args) < 2:\n",
        "        if len(node.args) < 3:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **③ `.get` 的默认值被折成「不是常量」** ⇒ ⇒ **⇒ 「写死」那个
    #   判据被废掉** ⇒ ⇒ **⇒ 而那正是本波那个数**
    'S5129_03_get_default_not_counted_as_constant': (
        "found.append({'literal': default_node.value, 'constant': True,\n",
        "found.append({'literal': default_node.value, 'constant': False,\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **④ shell 的字面量规则被废掉** ⇒ ⇒ **⇒ shell 里那个写死的值
    #   不算硬编码** ⇒ ⇒ **⇒ 「唯一被自动化更新的那份在说什么」就看不见了**
    'S5129_04_shell_literal_rule_dropped': (
        "'constant': '$' not in value and '`' not in value})\n",
        "'constant': False})\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 矛盾判定放宽到三个值** ⇒ ⇒ **⇒ 两个值之间的矛盾报不出来**
    #   ⇒ ⇒ **⇒ 本波那个矛盾整个消失**
    'S5129_05_conflict_threshold_loosened': (
        "        if len(rendered) > 1:\n",
        "        if len(rendered) > 2:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 焦点键的过滤被去掉** ⇒ ⇒ **⇒ 每个键都算「声明」**
    #   ⇒ ⇒ **⇒ 那个数变成噪声** ⇒ ⇒ **⇒ 矛盾判定也就没有意义了**
    'S5129_06_focus_key_filter_dropped': (
        "        if focus_key in record['values']:\n",
        "        if record['values']:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 孤儿键的判定被改坏** ⇒ ⇒ **⇒ 「键名不统一」那个读数
    #   永远是空的** ⇒ ⇒ **⇒ 而那正是第三个记账方的形状**
    'S5129_07_orphan_key_rule_broken': (
        "        if len(by_key[key]) == 1:\n",
        "        if len(by_key[key]) == 0:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 「输入表」的元组长度闸被放松** ⇒ ⇒ **⇒ 两元素字符串元组
    #   也会被当成输入** ⇒ ⇒ **⇒ 而那到处都是** ⇒ ⇒ **⇒ 口径失去意义**
    'S5129_08_tuple_length_gate_loosened': (
        "            if isinstance(node, ast.Tuple) and len(node.elts) >= 3:\n",
        "            if isinstance(node, ast.Tuple) and len(node.elts) >= 2:\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 输入路径的后缀判据被换掉** ⇒ ⇒ **⇒ 那三条输入路径全丢**
    #   ⇒ ⇒ **⇒ 「仓内 ops 汇总消费了哪些回执」变成空的**
    'S5129_09_input_path_suffix_changed': (
        "                        and path_node.value.endswith('.json')):\n",
        "                        and path_node.value.endswith('.yaml')):\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 相对 home 的那一种候选串被去掉** ⇒ ⇒ **⇒ 按路径归组退化成
    #   按绝对路径匹配** ⇒ ⇒ **⇒ 仓内脚本引用的是相对写法 ⇒ ⇒ 匹配不上**
    'S5129_10_home_relative_candidate_dropped': (
        "        candidates.append(str(relative))\n",
        "        pass\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 回执年龄恒为不可判** ⇒ ⇒ **⇒ 「哪一份冻结了」那个读数
    #   永远是空的** ⇒ ⇒ **⇒ 而那正是本波的一半证据**
    'S5129_11_age_always_undetermined': (
        "    return int((now_stamp - stamp).total_seconds())\n",
        "    return None\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 读不到回执时折成空字典** ⇒ ⇒ **⇒ 「读不到」被说成
    #   「读到了一份空的」** ⇒ ⇒ **⇒ 不可判不许折成空**
    'S5129_12_unreadable_receipt_folded_to_empty': (
        "    except (OSError, ValueError, UnicodeDecodeError):\n"
        "        return None\n",
        "    except (OSError, ValueError, UnicodeDecodeError):\n"
        "        return {}\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 对端读失败时折成空字典** ⇒ ⇒ **⇒ 对端【不可判】被说成
    #   【读到了一份空的】** ⇒ ⇒ **⇒ 而那会让矛盾少一个来源**
    'S5129_13_unreadable_peer_folded_to_empty': (
        "        except Exception:\n"
        "            peer_payload = None\n",
        "        except Exception:\n"
        "            peer_payload = {}\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 声明方的「提到焦点键」闸被去掉** ⇒ ⇒ **⇒ 每个模块都成
    #   声明方** ⇒ ⇒ **⇒ 那个数变成噪声**
    'S5129_14_declarer_key_gate_dropped': (
        "        if focus_key not in text:\n"
        "            continue\n",
        "        pass\n",
        'scripts/restore_drill_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 「排除自己」那一条被去掉** ⇒ ⇒ **⇒ 判据把自己算成
    #   声明方** ⇒ ⇒ **⇒ 而它自己就写着那个焦点键**
    'S5129_15_self_exclusion_dropped': (
        "        if path.name == self_name:\n"
        "            continue\n",
        "        pass\n",
        'scripts/restore_drill_audit.py'),
}

S5130_MUTS = {
    # ⚠⚠⚥⚠▣ **① 面的判定顺序被换掉** ⇒ ⇒ **⇒ `/v1/models/status` 被 `/v1/models`
    #   吃掉** ⇒ ⇒ **⇒ 「能判常驻的那个面」被读成「清单面」**
    #   ⇒ ⇒ ⇒ 而那正是本波那个洞本身（⚠ 「模型常驻」明明有面可判）
    'S5130_01_face_matched_by_prefix': (
        "        if path.endswith(suffix):\n",
        "        if path.startswith(suffix):\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **② 常驻面那个后缀改坏** ⇒ ⇒ **⇒ 常驻面永远认不出来**
    #   ⇒ ⇒ ⇒ 「health 查的不是能判常驻的面」这个读数【整个消失】
    'S5130_02_resident_face_never_matches': (
        "    ('resident', '/v1/models/status'),\n",
        "    ('resident-never', '/v1/models/status-never'),\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「退出码看没看见 service」被判死** ⇒ ⇒ **⇒ health 的退出码
    #   与后端死活无关** 这个读数【永远是「没看见」】
    'S5130_03_exit_service_check_dropped': (
        "            out['exit_sees_service'] = 'service' in keys or 'service' in names\n",
        "            out['exit_sees_service'] = False\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 下标键不收了** ⇒ ⇒ **⇒ `result['node']` 里的键看不见**
    #   ⇒ ⇒ ⇒ 「退出码只看磁盘」这个读数【空了】
    'S5130_04_exit_subscript_keys_dropped': (
        "                keys.add(sub.slice.value)\n",
        "                pass\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 非零退出码恒空** ⇒ ⇒ **⇒ 「失败落不到退出码上」这个读数
    #   【永远是「没有非零退出码」】** ⇒ ⇒ ⇒ 而那正是本波那个洞
    'S5130_05_nonzero_exit_codes_always_empty': (
        "    out['nonzero_exit_codes'] = sorted(c for c in codes if c != 0)\n",
        "    out['nonzero_exit_codes'] = []\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ `SystemExit(main())` 那个形状不认** ⇒ ⇒ **⇒ 退出码来自
    #   main 返回值的脚本** ⇒ ⇒ **⇒ 会被判成「没有失败出口」**
    'S5130_06_system_exit_main_not_counted': (
        "    if uses_main_exit:\n        codes |= main_returns\n",
        "    if False:\n        codes |= main_returns\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 无界等待恒假** ⇒ ⇒ **⇒ 钥匙串要授权时会挂住** 这个读数消失
    'S5130_07_unbounded_subprocess_never': (
        "                    unbounded = True\n",
        "                    unbounded = False\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 保活名单读不出来** ⇒ ⇒ **⇒ 「它保的是哪几个模型」没了**
    #   ⇒ ⇒ ⇒ 而【哪些模型的 last_access 被保活污染】就判不出来了
    'S5130_08_keeper_models_not_extracted': (
        "                out['models'] = sorted(set(values))\n",
        "                out['models'] = []\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 对端的端点抓不到** ⇒ ⇒ **⇒ 「保活打的是哪个服务」没了**
    #   ⇒ ⇒ ⇒ 而「两个记账方不在同一个服务上」就判不出来了
    'S5130_09_keeper_endpoint_not_collected': (
        "                urls.append(parsed)\n",
        "                pass\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 孤儿判定反了** ⇒ ⇒ **⇒ 「那个保活脚本不在仓内」会被读成
    #   「它在仓内」** ⇒ ⇒ ⇒ 而那正是本波那个洞本身
    'S5130_10_orphan_repo_check_inverted': (
        "    out['orphan']['not_in_repo'] = keeper_name not in repo_basenames(root)\n",
        "    out['orphan']['not_in_repo'] = keeper_name in repo_basenames(root)\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 「不在发布清单」恒真** ⇒ ⇒ **⇒ 那条读数【没有信息量】**
    #   ⇒ ⇒ ⇒ 而仓外孤儿正是靠它才说得清
    'S5130_11_orphan_manifest_always_true': (
        "        out['orphan']['not_in_release_manifest'] = keeper_name not in [\n",
        "        out['orphan']['not_in_release_manifest'] = True or not [\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 「同一个服务吗」恒真** ⇒ ⇒ **⇒ 接缝那个读数【永远是「同一个」】**
    #   ⇒ ⇒ ⇒ 而「两个记账方连在不同服务上」正是本波那个洞
    'S5130_12_seam_same_service_always_true': (
        "                         else health_ep['port'] == keeper_ep['port']),\n",
        "                         else True),\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 「health 查的是常驻面吗」恒假** ⇒ ⇒ **⇒ 「没人去判那个面」
    #   这个读数【永远是「不是」】**
    'S5130_13_health_face_is_resident_inverted': (
        "                                    else health_ep['face'] == 'resident'),\n",
        "                                    else health_ep['face'] != 'resident'),\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 保活模型与非保活模型混进同一桶** ⇒ ⇒ **⇒ 「两类模型的
    #   last_access 不可比」这个读数【整个消失】** ⇒ ⇒ ⇒ 而那正是本波的危害
    'S5130_14_last_access_groups_merged': (
        "            out['other_loaded_last_access'][mid] = m.get('last_access')\n",
        "            out['keeper_last_access'][mid] = m.get('last_access')\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 按全名匹配而不按 basename** ⇒ ⇒ **⇒ `omlx/Qwen…` 对不上
    #   `Qwen…`** ⇒ ⇒ ⇒ 【⇒ 保活污染了哪些模型】就判不出来
    'S5130_15_keeper_side_basename_reduction_dropped': (
        "        keeper_basenames.add(name.rsplit('/', 1)[-1])\n",
        "        keeper_basenames.add(name)\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 状态面那侧的 basename 归约被换掉** ⇒ ⇒ **⇒ 带命名空间前缀的
    #   id 认不出来** ⇒ ⇒ ⇒ **⇒ 保活污染了哪些模型就判不出来**
    'S5130_19_status_side_basename_reduction_dropped': (
        "        if mid.rsplit('/', 1)[-1] in keeper_basenames:\n",
        "        if mid in keeper_basenames:\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 两个面的差集被算成空** ⇒ ⇒ **⇒ 「两个面连模型集都不一样」
    #   这个读数【整个消失】** ⇒ ⇒ ⇒ 而那正是本波最硬的那条
    'S5130_20_face_diff_always_empty': (
        "    out['only_in_resident'] = sorted(res - cat)\n",
        "    out['only_in_resident'] = []\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 差集里的模型路径不报** ⇒ ⇒ **⇒ 「它住在仓内声明的模型根下」
    #   这件事就看不见了** ⇒ ⇒ ⇒ 而那正是那条接缝
    'S5130_21_resident_only_paths_dropped': (
        "            out['resident_only_paths'][mid] = paths[mid]\n",
        "            pass\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 备份白名单认错模块** ⇒ ⇒ **⇒ 别的 `home / '…'` 列表被当白名单**
    #   ⇒ ⇒ ⇒ 而「不在备份白名单」那个读数就是假的
    'S5130_16_whitelist_module_mismatch': (
        "        if not imports_tar:\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 发布清单认不出** ⇒ ⇒ **⇒ 「不在发布清单」恒不可判**
    'S5130_17_manifest_anchor_dropped': (
        "            if anchor_rel in candidate:\n                return candidate\n",
        "            if False:\n                return candidate\n",
        'scripts/model_residency_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 两个健康脚本时随便挑一个** ⇒ ⇒ **⇒ 「认不出」被折成
    #   「随便挑一个」** ⇒ ⇒ ⇒ 而那正是「不可判不许折成猜」那个纪律
    'S5130_18_health_script_ambiguity_ignored': (
        "    return found[0] if len(found) == 1 else None\n",
        "    return found[0] if found else None\n",
        'scripts/model_residency_audit.py'),
}

S5131_MUTS = {
    # ⚠⚠⚥⚠▣ **① 声明面那个 `enabled` 读不出来** ⇒ ⇒ **「声明禁用」那一栏永远空**
    #   ⇒ ⇒ ⇒ 而那正是本波那个洞（⚠ 4 个服务声明关着、⚠ 实际加载着）
    'S5131_01_enabled_never_read': (
        "            'declared_enabled': _as_bool(_top_scalar(block, 'enabled')),\n",
        "            'declared_enabled': None,\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「实际加载」恒假** ⇒ ⇒ **「声明禁用却加载着」那个差集永远空**
    'S5131_02_loaded_always_false': (
        "        row['actual_loaded'] = (label in loaded_labels) if (can_check_loaded and label) else None\n",
        "        row['actual_loaded'] = False\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「实际加载」恒真** ⇒ ⇒ **「声明开着却没加载」那个差集永远空**
    'S5131_03_loaded_always_true': (
        "        row['actual_loaded'] = (label in loaded_labels) if (can_check_loaded and label) else None\n",
        "        row['actual_loaded'] = True\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 不可判被折成「没加载」** ⇒ ⇒ **「读不到」冒充「没加载」**（§5.60 家族）
    'S5131_04_unknown_folded_into_not_loaded': (
        "        row['actual_loaded'] = (label in loaded_labels) if (can_check_loaded and label) else None\n",
        "        row['actual_loaded'] = (label in loaded_labels) if (can_check_loaded and label) else False\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 只看 argv[0]** ⇒ ⇒ **program 是壳的那 6 个 job 认不出脚本**
    #   ⇒ ⇒ ⇒ 代码根分裂塌成一个根（⚠ §5.131 的方法学坑）
    'S5131_05_script_only_from_argv0': (
        "    for element in argv:\n        text = str(element)\n        if text.lower().endswith(SCRIPT_SUFFIXES):\n            return text\n    return None\n",
        "    if argv:\n        text = str(argv[0])\n        if text.lower().endswith(SCRIPT_SUFFIXES):\n            return text\n    return None\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 脚本后缀口径反了** ⇒ ⇒ **真脚本认不出来**
    'S5131_06_script_suffix_prefix_matched': (
        "        if text.lower().endswith(SCRIPT_SUFFIXES):\n",
        "        if text.lower().startswith(SCRIPT_SUFFIXES):\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 第三个桶被塞回安装位** ⇒ ⇒ **「不在两个根里」被读成「在安装位」**
    'S5131_07_outside_bucket_folded_into_install': (
        "    return ROOT_OUTSIDE\n",
        "    return ROOT_INSTALL\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 第三个桶被改名成「孤儿」** ⇒ ⇒ **口径说错**（⚠ §5.131：⚠ 四仓布局下
    #   「不在已声明的两个根里」**不等于「没人审」** ⇒ ⇒ 桶名必须写死口径）
    'S5131_08_outside_bucket_renamed_orphan': (
        "ROOT_OUTSIDE = 'outside_known_roots'\n",
        "ROOT_OUTSIDE = 'orphan'\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 状态根忽略显式声明** ⇒ ⇒ **「状态根共享」那个读数塌掉**
    'S5131_09_state_root_ignores_declared_env': (
        "        if row['actual_env_state_root']:\n",
        "        if False:\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 「状态根共享」恒假** ⇒ ⇒ **代码根分裂 ＋ 状态根共享 读不出来**
    'S5131_10_shared_state_root_always_false': (
        "        out['shared_state_root_across_code_roots'] = (len(state_roots) == 1)\n",
        "        out['shared_state_root_across_code_roots'] = False\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 间隔差集恒空** ⇒ ⇒ **「读了但对不上」读不出来**
    'S5131_11_interval_mismatch_never': (
        "               and row['declared_interval_sec'] != row['actual_interval_sec'])\n",
        "               and False)\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 入口差集恒空** ⇒ ⇒ **「跑了另一个脚本」读不出来**
    'S5131_12_entrypoint_mismatch_never': (
        "               and os.path.basename(row['declared_entrypoint'])\n               != os.path.basename(row['actual_script']))\n",
        "               and False)\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 运行时根差集恒空** ⇒ ⇒ **「声明跑安装位、⚠ 实际跑检出根」读不出来**
    'S5131_13_runtime_root_mismatch_never': (
        "               and row['declared_runtime_root'] != row['actual_code_root'])\n",
        "               and False)\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 「声明的那个文件不存在」恒空** ⇒ ⇒ **替身【声明了却不存在】读不出来**
    'S5131_14_config_source_missing_never': (
        "               and not os.path.exists(os.path.expanduser(item['declared_config_source'])))\n",
        "               and False)\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 守卫的落后数恒「数得出来」** ⇒ ⇒ **守卫那个盲点被抹掉**
    'S5131_15_guard_lag_always_countable': (
        "            lag_countable = False\n",
        "            lag_countable = True\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 守卫的状态恒「一致」** ⇒ ⇒ **它在报警却读成没报警**
    'S5131_16_guard_status_always_aligned': (
        "            status = 'BEHIND' if GUARD_BEHIND_MARK in line else 'ALIGNED'\n",
        "            status = 'ALIGNED'\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 守卫日志按【行】算** ⇒ ⇒ **最后那条读成 UNKNOWN**（⚠ 假读数）
    'S5131_17_guard_records_split_by_line': (
        "        elif records:\n            records[-1]['lines'].append(line)\n",
        "        elif records:\n            records.append({'status': 'UNKNOWN', 'lines': [line]})\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ cron 里的 `--check` 认不出** ⇒ ⇒ **那个只读观察者看不见**
    'S5131_18_check_flag_never_seen': (
        "            'has_check_flag': '--check' in rest,\n",
        "            'has_check_flag': False,\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 「detached」恒假** ⇒ ⇒ **安装位那个【冻住的检出】读不出来**
    'S5131_19_detached_always_false': (
        "        out['detached'] = (branch == 'HEAD')\n",
        "        out['detached'] = False\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 落后数恒 0** ⇒ ⇒ **「落后几个提交」读不出来**
    'S5131_20_behind_always_zero': (
        "            out['behind'] = int(text.strip())\n",
        "            out['behind'] = 0\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 数不出来时折成 0** ⇒ ⇒ **不可判冒充「没落后」**（⚠ 守卫那个盲点）
    'S5131_21_behind_failure_folded_into_zero': (
        "            out['behind_count_error'] = (text.strip() or 'rev-list failed')[:200]\n",
        "            out['behind'] = 0\n            out['behind_count_error'] = None\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 子模块脏度恒 0** ⇒ ⇒ **「检出根那份是脏的」读不出来**
    'S5131_22_submodule_dirty_always_zero': (
        "            sub['dirty'] = len([line for line in text.splitlines() if line.strip()])\n",
        "            sub['dirty'] = 0\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 替身认不出** ⇒ ⇒ **「关着，因为 X 承担」那条接缝断了**
    'S5131_23_named_substitute_never_found': (
        "        if re.search(pattern, text):\n            found.append(label)\n",
        "        if False:\n            found.append(label)\n",
        'scripts/resident_tick_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ 替身的加载状态恒真** ⇒ ⇒ **「替身没跑」那个读数塌掉**
    'S5131_24_substitute_loaded_always_true': (
        "                'substitute_loaded': (\n                    label in loaded_labels) if can_check_loaded else None,\n",
        "                'substitute_loaded': True,\n",
        'scripts/resident_tick_audit.py'),
}


DEPLOY_MUTS = {
    # ── 汇总层（宿主侧纯函数）────────────────────────────────────────
    'D01_missing_to_present': (
        "        if rec.get('state') == 'MISSING':\n            missing.append(name)\n            continue",
        "        if rec.get('state') == 'MISSING':\n            present.append(name)\n            continue"),
    'D02_missing_to_unreadable': (
        "        if rec.get('state') == 'MISSING':\n            missing.append(name)\n            continue",
        "        if rec.get('state') == 'MISSING':\n            unreadable.append(name)\n            continue"),
    'D03_needle_absent_ok': (
        "        if needle and not rec.get('found'):",
        "        if False:"),
    'D04_unreported_is_missing': (
        "        rec = raw.get(name)\n        if not isinstance(rec, dict):",
        "        rec = raw.get(name)\n        if not isinstance(rec, dict):\n            missing.append(name)\n            continue"),
    'D05_illegal_is_present': (
        "        if not rel or (not needle and rel.split('/')[-1] == rel):",
        "        if False:"),
    'D06_len_check_removed': (
        "        if not isinstance(item, (tuple, list)) or len(item) < 3:",
        "        if False:"),
    'D21_features_not_dict_crashes': (
        "    if not isinstance(raw, dict):\n        raw = {}",
        "    if False:\n        raw = {}"),
    'D22_non_read_state_counts_as_read': (
        "        if rec.get('state') != 'READ':\n            unreadable.append(name)\n            continue",
        "        if False:\n            unreadable.append(name)\n            continue"),
    'D23_expected_list_dropped': (
        "    out['expected'] = sorted(\n        (i[0] for i in features\n         if isinstance(i, (tuple, list)) and len(i) >= 1),\n        key=str)",
        "    out['expected'] = []"),
    'D24_unreadable_all_is_ok': (
        "    if unreadable and not (present or missing):",
        "    if False:"),
    'D25_missing_is_ok': (
        "        return out\n    if missing:\n        out['verdict'] = 'DEGRADED'",
        "        return out\n    if False:\n        out['verdict'] = 'DEGRADED'"),
    'D26_ok_is_degraded': (
        "    out['verdict'] = 'OK'\n    out['detail'] = ('✅ **已装运行时的 %s 条特征全部在位**",
        "    out['verdict'] = 'DEGRADED'\n    out['detail'] = ('✅ **已装运行时的 %s 条特征全部在位**"),
    # ── 远端脚本层（唯一实现 DEPLOY_PROBE_BLOCK）────────────────────
    'D07_expanduser_removed': (
        '    DEPLOY_ROOT = os.path.expanduser(DEPLOY_ROOT or "")',
        '    DEPLOY_ROOT = DEPLOY_ROOT'),
    'D08_unpack_four': (
        '        _name, _rel, _needle = _feat[0], _feat[1], _feat[2]',
        '        _name, _rel, _needle = _feat[0], _feat[1], _feat[2], _feat[3]'),
    'D09_placeholder_guard_dropped': (
        "    '__DEPLOY_ROOT__', '__DEPLOY_FEATURES__', '__DEPLOY_BLOCK__',\n)",
        "    '__DEPLOY_ROOT__', '__DEPLOY_FEATURES__',\n)"),
    'D10_features_placeholder_dropped': (
        "    script = script.replace('__DEPLOY_FEATURES__',\n                            json.dumps([list(f) for f in deploy_features]))",
        "    script = script.replace('__DEPLOY_FEATURES__', '[]')"),
    'D11_features_loop_removed': (
        '    for _feat in DEPLOY_FEATURES:',
        '    for _feat in []:'),
    'D12_root_placeholder_dropped': (
        "    script = script.replace('__DEPLOY_ROOT__', json.dumps(deploy_root))",
        "    script = script.replace('__DEPLOY_ROOT__', '\"\"')"),
    'D13_no_install_branch_removed': (
        '    if not _root or not os.path.isdir(_root):',
        '    if False:'),
    'D16_glob_probe_disabled': (
        '        _lib = os.path.dirname(_root)',
        '        _lib = None'),
    'D17_version_pick_lexicographic': (
        '            _cands.sort(key=_py_ver_key)',
        '            _cands.sort()'),
    'D20_candidate_without_package_accepted': (
        '                if os.path.isdir(_try):',
        '                if True:'),
    # ── 接线层（宿主 → 填充器 → 远端脚本）──────────────────────────
    'D18_block_splice_dropped': (
        "    script = script.replace('__DEPLOY_BLOCK__', DEPLOY_PROBE_BLOCK)",
        "    script = script.replace('__DEPLOY_BLOCK__', '')"),
    'D19_callsite_replaced': (
        'out["deploy_features"] = _probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES)',
        'out["deploy_features"] = {"state": "UNDECIDED", "features": {}}'),
    # ── 宿主侧 NO_INSTALL 的两种「不在」─────────────────────────────
    'D14_no_install_counts_as_missing': (
        "                if _st == 'NO_INSTALL'\n                else (data or {}).get('detail', '读不到')",
        "                if False\n                else (data or {}).get('detail', '读不到')"),
    'D15_no_install_is_ok': (
        "        return {'state': _st,",
        "        return {'state': 'READ', 'verdict': 'OK', 'present': [], 'missing': [], 'unreadable': [], 'expected': [], 'detail': 'x'} if True else {'state': _st,"),
}

RETRACT_MUTS = {
    'R01_marker_regex': (
        "r'^[ \\t]*<!--[ \\t]*retracted:[ \\t]*(?P<kw>.+?)[ \\t]*-->[ \\t]*$', re.M)",
        "r'^[ \\t]*<!--[ \\t]*RETRACTED:[ \\t]*(?P<kw>.+?)[ \\t]*-->[ \\t]*$', re.M)"),
    'R02_zone_never_collected': (
        "            current.append(body)",
        "            pass"),
    'R03_never_scan': (
        'if kw and kw in blob:',
        'if False:'),
    'R04_always_drifted': (
        "    if hits:\n        out['still_present'] = hits",
        "    if True:\n        out['still_present'] = hits"),
    'R05_verdict_always_consistent': (
        "        out['verdict'] = 'DRIFTED'\n        out['detail'] = (",
        "        out['verdict'] = 'CONSISTENT'\n        out['detail'] = ("),
    'R06_never_drifted': (
        "out['still_present'] = hits",
        "out['still_present'] = []"),
    'R07_drop_registered': (
        "out['retracted'] = sorted(set(marks))",
        "out['retracted'] = []"),
    'R08_no_marks_returns_empty': (
        "        else:\n            out['detail'] = '没有登记过撤回'",
        "        else:\n            out['verdict'] = 'DRIFTED'\n"
        "            out['detail'] = '没有登记过撤回'"),
    'R09_scan_only_section9': (
        "for label, sp, ep, eof_ok in RETRACTION_ZONES:",
        "for label, sp, ep, eof_ok in RETRACTION_ZONES[1:2]:"),
    'R10_section10_end_anchor_wrong': (
        "    ('§10', r'^##\\s+10\\.', r'^##\\s+11\\.', False),",
        "    ('§10', r'^##\\s+10\\.', r'^##\\s+12\\.', False),"),
    'R11_summary_never_counts': (
        "'retractions_still_present': len(retr.get('still_present', [])),",
        "'retractions_still_present': 0,"),
    'R12_drifted_ignores_retr': (
        'or conv_bad or retr_bad\n',
        'or conv_bad\n'),
    'R13_render_hides_line': (
        'lines.append(f"  撤回登记 vs 当前口径区: **{retr.get(\'verdict\')}** —— "',
        'lines.append(f"  撤回登记 vs 当前口径区: **OK** —— "'),
    'R14_no_section_found_consistent': (
        "    if not current:\n        out['verdict'] = 'UNDECIDED'",
        "    if not current:\n        out['verdict'] = 'CONSISTENT'"),
    # ── §5.82 新增：扫区边界（「不存在」vs「切不干净」vs「扫过了」）──
    'R15_section_0_1_never_scanned': (
        "    ('§0.1', r'^###\\s+0\\.1\\b', r'^##\\s', False),",
        "    ('§0.1', r'^###\\s+9\\.999\\b', r'^##\\s', False),"),
    'R16_unbounded_treated_as_ok': (
        "        return None, 'unbounded'",
        "        return text[m.start():], 'ok'"),
    'R17_absent_treated_as_unbounded': (
        "        return None, 'absent'",
        "        return None, 'unbounded'"),
    'R18_unbounded_not_undecidable': (
        "    elif out['zones_unbounded']:",
        "    elif False:"),
    'R19_absent_also_reported_as_scanned': (
        "        if status == 'absent':\n            out['zones_absent'].append(label)",
        "        if status == 'absent':\n            out['zones_absent'].append(label)\n"
        "            out['zones_scanned'].append(label)"),
    'R20_end_searched_from_the_start': (
        "    m2 = re.search(end_pat, text[head_end:], re.M)",
        "    m2 = re.search(end_pat, text[m.start():], re.M)"),
    'R21_summary_hides_unbounded': (
        "'retractions_zones_unbounded': len(retr.get('zones_unbounded', [])),",
        "'retractions_zones_unbounded': 0,"),
    'R22_render_hides_unbounded': (
        "    for label in retr.get('zones_unbounded') or []:",
        "    for label in []:"),
    'R23_render_hides_absent': (
        "    for label in retr.get('zones_absent') or []:",
        "    for label in []:"),
    # ── §5.82 补测：登记语法本身（行内 ≠ 登记 · 空关键词 ⇒ 不可判）──
    'R24_standalone_requirement_dropped': (
        "r'^[ \\t]*<!--[ \\t]*retracted:[ \\t]*(?P<kw>.+?)[ \\t]*-->[ \\t]*$', re.M)",
        "r'<!--[ \\t]*retracted:[ \\t]*(?P<kw>.+?)[ \\t]*-->', re.M)"),
    'R25_empty_keyword_accepted': (
        "        if kw:\n            marks.append(kw)",
        "        if True:\n            marks.append(kw)"),
    'R26_invalid_mark_not_recorded': (
        "            out['invalid_marks'].append(m.group(0).strip())",
        "            pass"),
    'R27_summary_hides_invalid_marks': (
        "'retractions_invalid_marks': len(retr.get('invalid_marks', [])),",
        "'retractions_invalid_marks': 0,"),
    'R28_render_hides_invalid_marks': (
        "    for raw in retr.get('invalid_marks') or []:",
        "    for raw in []:"),
}

# ⚠⚠⚠⚠⚠ **§5.82 第 14 面（本机读数 vs 方案声明）** —— 变异点
DECLARED_MUTS = {
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.84：这一层现在只管【模型侧特有的那部分】** ——
    #   ⚠⚠⚠ **原来 17 个变异点随着实现搬家而失效**（`POINT_COUNT=0`）
    #   ⇒ ⇒ ⚠ **它们不是「漏网」，是「搬家了」**（规则 227 的第二类）
    #   ⇒ ⇒ ✅ **它们的语义已由【共享层 Y01–Y17】覆盖**（一份字节 ⇒ 只能有一处）
    #   ⇒ ⇒ ✅ **而模型侧【自己的】接线仍要有判据**（它现在只剩一个薄封装）
    'X09_peer_route_still_compared': (
        "if not route_is_local:",
        "if False:"),
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：X15 / X16 的语义已【搬家】到共享渲染** ——
    #   ⚠ **原先它们打在 `model_gateway_probe.py` 的旧渲染块上**
    #   ⇒ ⇒ ⚠ **而那个块在 §5.85 被共享渲染替换了** ⇒ ⇒ ⚠ **点失效了**
    #   ⇒ ⇒ ✅ **重新指向共享模块**（⚠ **编号保留不重排** ⇒ ⇒ **历史可追**）
    'X15_render_hides_drift': (
        "        if state == 'MISMATCH':",
        "        if state == 'NEVER_MISMATCH':",
        'scripts/_declared_vs_measured.py'),
    'X16_render_hides_machine_relative': (
        "    for c in dm.get('machine_relative') or []:",
        "    for c in []:",
        'scripts/_declared_vs_measured.py'),
    'X17_whitelist_entry_dropped': (
        "    'route_table.backends': ('route_table', 'backends'),",
        "    'route_table.backends': ('route_table', 'backend'),"),
    'X22_storage_models_count_pinned_to_zero': (
        "out['models_count'] = len(models)",
        "out['models_count'] = 0"),
    'X23_deploy_expected_count_pinned_to_zero': (
        "out['expected_count'] = len(out['expected'])",
        "out['expected_count'] = 0"),
    # ── §5.84 新增：薄封装那几层接线（规则 203：判据打在调用方 → 被调方）──
    'X24_whitelist_not_passed_to_the_shared_impl': (
        "whitelist=DECLARED_METRICS,",
        "whitelist={},"),
    'X25_not_local_reason_not_passed': (
        "not_local_reason=not_local)",
        "not_local_reason=None)"),
    'X26_sections_dropped': (
        "        sources.update(sections)",
        "        pass"),
    'X27_route_table_source_dropped': (
        "    sources = {'route_table': route}",
        "    sources = {}"),
}

# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：共享实现层** —— 变异点
SHEET_MUTS = {
    # ⚠⚠⚥ **§5.81：底片体量层**
    'S01_sheet_cap_raised': (
        "SHEET_ROW_MAX_CHARS = 420",
        "SHEET_ROW_MAX_CHARS = 4200"),
    # ⚠⚠⚥ **点必须与源码逐字匹配**（§5.84 实测踩到）——
    #   ⚠ 旧点写的是 `if r['reading_chars'] > SHEET_ROW_MAX_CHARS:`（带冒号）
    #   ⇒ ⇒ ⚠ **当前源码是列表推导式**（`for r in rows if ...]`）⇒ ⇒ **点失效**
    #   ⇒ ⇒ ⚠ **而点失效是【静默的】**（`POINT_COUNT=0` 既不算 MISSED 也不算 CAUGHT）
    'S02_never_too_long': (
        "        for r in rows if r['reading_chars'] > SHEET_ROW_MAX_CHARS]",
        "        for r in rows if False]"),
    'S03_measures_verdict_column': (
        "        reading = line.split('|')[0]",
        "        reading = line.split('|')[-1]"),
    'S04_rows_too_long_always_empty': (
        "    out['rows_too_long'] = [\n"
        "        {'angle': r['angle'], 'chars': r['reading_chars']}\n"
        "        for r in rows if r['reading_chars'] > SHEET_ROW_MAX_CHARS]",
        "    out['rows_too_long'] = []"),
    # ⚠⚠⚥ **§5.88：锚点漂移** —— §5.88 给 DRIFTED 条件加了一行
    #   ⇒ ⇒ 上一行从 `or out['rows_too_long']:` 变成 `or out['rows_too_long'] \`
    #   ⇒ ⇒ **旧锚点点选 0 处**（⇒ POINT_COUNT=0 ⇒ 变异没生效 ⇒ 该层 6/7）
    #   ⇒ ⇒ ✅ **锚点必须跟着源码走**（只改指针，不改判据）
    'S05_verdict_ignores_too_long': (
        "            or out['rows_too_long'] \\",
        "            or False \\"),
    'S06_detail_hides_reason': (
        "            parts.append('%d 行太长（读数列 > %d 字符 ⇒ 「一页」名不副实）'\n"
        "                         % (len(out['rows_too_long']), SHEET_ROW_MAX_CHARS))",
        "            pass"),
    'S07_summary_count_renamed': (
        "        'sheet_rows_too_long': len(sheet.get('rows_too_long', [])),",
        "        'sheet_rows_too_long_x': len(sheet.get('rows_too_long', [])),"),
}

ANCHOR_MUTS = {
    # ⚠⚠⚥ **§5.83：§7 重跑锚点判据** —— 变异点
    'A01_label_regex_never_matches': (
        "r'^(?P<label>已接|可接|不可接)(?:\\s*·\\s*(?P<note>.*))?$'",
        "r'^(?P<label>已接|可接|不可接)ZZZ(?:\\s*·\\s*(?P<note>.*))?$'"),
    'A02_label_regex_matches_anything': (
        "r'^(?P<label>已接|可接|不可接)(?:\\s*·\\s*(?P<note>.*))?$'",
        "r'^(?P<label>.+?)(?:\\s*·\\s*(?P<note>.*))?$'"),
    'A03_decl_check_always_true': (
        "row_has_decl = bool(ANCHOR_DECL_RE.search(row))",
        "row_has_decl = True"),
    'A04_timestamp_check_disabled': (
        "        if not ANCHOR_TS_RE.search(cell):",
        "        if False:"),
    'A05_reason_check_disabled': (
        "            if len(note_wo_ts) < 6:",
        "            if False:"),
    'A06_contradiction_check_disabled': (
        "            if row_has_decl:\n                out['anchor_contradicts_decl'].append(",
        "            if False:\n                out['anchor_contradicts_decl'].append("),
    'A07_missing_column_ignored': (
        "        if anchor_idx is None:\n            continue",
        "        if anchor_idx is None:\n            anchor_idx = len(header_cells)"),
    'A08_violations_not_red': (
        "               or out['anchor_missing'] or out['anchor_claimed_but_no_decl']",
        "               or False"),
    'A09_summary_connected_zeroed': (
        "'metrics_anchor_connected': metrics.get('anchor_connected'),",
        "'metrics_anchor_connected': 0,"),
    'A10_connected_counted_as_connectable': (
        "            out['anchor_connected'] += 1",
        "            out['anchor_connectable'] += 1"),
    'A11_render_hides_the_coverage': (
        "    if metrics.get('anchor_column_present'):",
        "    if False:"),
    'A12_exit_summary_drops_the_anchor': (
        "f\"（重跑锚点 已接 {s.get('metrics_anchor_connected')} / \"",
        "f\"（\""),
    # ⚠⚠⚥ **§5.83 补测的两个点**（契约收紧后新增）
    'A13_reason_keeps_the_timestamp': (
        "            note_wo_ts = ANCHOR_TS_RE.sub('', note).strip(' ··')",
        "            note_wo_ts = note"),
    'A14_timestamp_only_for_connected_and_connectable': (
        "        if not ANCHOR_TS_RE.search(cell):",
        "        if label != '不可接' and not ANCHOR_TS_RE.search(cell):"),
}

SHARED_MUTS = {
    'Y01_claims_never_parsed': (
        "    for m in DECLARED_CLAIM_RE.finditer(text or ''):",
        "    for m in []:"),
    'Y02_zone_filter_removed': (
        "    for label, start_pat, end_pat in DECLARATION_ZONES:",
        "    for label, start_pat, end_pat in (('ALL', r'^#', r'\\Z'),):"),
    'Y03_whitelist_not_enforced': (
        "        if path not in known:",
        "        if False:"),
    'Y04_missing_reads_as_zero': (
        "        if isinstance(cur, int):\n            out[path] = cur",
        "        out[path] = cur if isinstance(cur, int) else 0"),
    'Y05_bool_reads_as_int': (
        "        if isinstance(cur, bool):\n            # ⚠⚠⚠ **bool 是 int 的子类** ⇒ 不加这句，`True` 会被读成 1\n            continue",
        "        if False:\n            pass"),
    # ⚠⚠⚥⚠▣ **§5.109：这两条锚点跟着共享实现一起演进**（⚠ **原来比的是
    #   `d.get('value')`；现在比的是局部变量 `declared`** —— ⚠ **同一个意思**，
    #   ⚠ **但锚点必须跟着走**，否则 ⚠ **「点失效」是静默的** ⇒ ⇒ **这一层会白跑**）
    'Y06_mismatch_never_red': (
        "            state = 'MATCH' if measured == declared else 'MISMATCH'\n",
        "            state = 'MATCH'\n"),
    'Y07_match_always_red': (
        "            state = 'MATCH' if measured == declared else 'MISMATCH'\n",
        "            state = 'MISMATCH'\n"),
    'Y08_other_machine_is_compared': (
        "        if d.get('machine') != node:",
        "        if False:"),
    'Y09_unknown_metric_blocks_the_verdict': (
        "    mine = [c for c in out['checks'] if c['state'] != 'UNKNOWN_METRIC']",
        "    mine = [c for c in out['checks']]"),
    'Y10_unreadable_does_not_block': (
        "    elif mine and all(c['state'] == 'MATCH' for c in mine):",
        "    elif mine and all(c['state'] in ('MATCH', 'UNREADABLE') for c in mine):"),
    'Y11_machine_relative_not_reported': (
        "            out['machine_relative'].append({'path': path, 'by_machine': vals})",
        "            pass"),
    'Y12_multi_level_key_path_not_walked': (
        "        for key in keypath[1:]:",
        "        for key in keypath[1:1]:"),
    'Y13_not_local_reason_ignored': (
        "    if not_local_reason:",
        "    if False:"),
    'Y14_unreadable_plan_becomes_consistent': (
        "        out['state'] = 'UNREADABLE'\n        return out",
        "        out['state'] = 'READ'\n        out['verdict'] = 'CONSISTENT'\n        return out"),
    'Y15_no_zone_becomes_consistent': (
        "        out['state'] = 'UNDECIDED'\n        return out\n    decls = parse_declared_claims(zone_text)",
        "        out['state'] = 'READ'\n        out['verdict'] = 'CONSISTENT'\n        return out\n    decls = parse_declared_claims(zone_text)"),
    'Y17_static_fallback_removed': (
        "        static = set(_DECLARED_PATH_KEY_RE.findall(text))",
        "        static = set()"),
    'Y16_float_readings_are_accepted': (
        "        if isinstance(cur, int):\n            out[path] = cur",
        "        if isinstance(cur, (int, float)):\n            out[path] = cur"),
    # ⚠⚠⚥⚠▣⚠▣ **§5.85 收尾：同一份声明只算一次（去重）**
    #   ⚠ **实测抓到过「十个探针 own 计数之和 = 50，而归属图路径总数 = 49」**
    'Y18_dedupe_not_applied': (
        "    decls, duplicates, conflicts = dedupe_declarations(decls)",
        "    decls, duplicates, conflicts = decls, [], []"),
    'Y19_self_conflict_not_named': (
        "    if out['self_conflict']:",
        "    if False:"),
    'Y20_dedupe_key_drops_value': (
        "        key = (d.get('path'), d.get('machine'), d.get('value'),\n"
        "               d.get('kind') or EQUAL_KIND)\n",
        "        key = (d.get('path'), d.get('machine'), None,\n"
        "               d.get('kind') or EQUAL_KIND)\n"),
}

# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：§7 ⑪ 认领判据层** —— 变异点
CLAIM_MUTS = {
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：P01 / P02 的点位已随 §7 ⑫ 的实现改动而移动** ——
    #   ⚠ **原先 P01 打的是「认领表算出来那一句」** ⇒ ⇒ ⚠ **而 §5.85 改成用
    #   【归属图】算的** ⇒ ⇒ ⚠ **那一行没了 ⇒ POINT_COUNT=0（点失效，不是漏网）**
    #   ⇒ ⇒ ✅ **重新指向当前实现的那一行**（⚠ **编号保留不重排**）
    'P01_claim_table_empty': (
        "    claimed = set(claim_map)",
        "    claimed = set()"),
    # ⚠⚠⚥⚠▣⚠▣ **P02 的点位也随 §7 ⑫ 的实现改动而移动** ——
    #   ⚠ **原先那一行末尾带右括号** ⇒ ⇒ ⚠ **而 §5.85 在它后面又加了一条**
    #   ⇒ ⇒ ⚠ **老点位失效** ⇒ ⇒ ✅ **重新指向当前那一行**
    #   ⚠ **（改成 `or False` 依然是合法 Python —— `False or 下一项`）**
    'P02_unclaimed_not_red': (
        "               or out['declared_path_unclaimed']",
        "               or False"),
    'P03_unclaimed_not_counted': (
        "        'metrics_declared_path_unclaimed': len(\n            metrics.get('declared_path_unclaimed', [])),",
        "        'metrics_declared_path_unclaimed': 0,"),
    'P04_summary_counts_renamed': (
        "        'metrics_declared_paths_claimed': metrics.get('declared_paths_claimed'),",
        "        'metrics_declared_paths_claimed_x': metrics.get('declared_paths_claimed'),"),
    'P05_render_hides_the_claim_count': (
        "    lines.append(f\"    · §7 声明路径认领: **{metrics.get('declared_paths_claimed')} / \"",
        "    if False:\n        lines.append(f\"    · §7 声明路径认领: **{metrics.get('declared_paths_claimed')} / \""),
    'P06_exit_summary_drops_the_claim': (
        "              f\"§7 声明路径认领 {s.get('metrics_declared_paths_claimed')}/\"",
        "              f\"\""),
    'P07_claimers_not_counted': (
        "    out['declared_claimers'] = claimers",
        "    out['declared_claimers'] = 0"),
}



# ⚠⚠⚥⚠▣⚠▣ **§5.85：接线层** —— **8 个探针各接一次第 14 面**
#   ⚠ **每个点都打在「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
#   ⚠ **两个点各坏一种**：
#     ① **白名单没递下去** ⇒ ⇒ **那个探针一条声明都认领不到** ⇒ ⇒ **永远判不出 CONSISTENT**
#     ② **读数段没递下去** ⇒ ⇒ **声明在、读数不在** ⇒ ⇒ **UNREADABLE** ⇒ ⇒ **不可判**
WIRING_MUTS = {
    'W01_agent_cell_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/agent_cell_probe.py'),
    'W01_agent_cell_readings_dropped': (
        "        {'liveness': data.get('liveness') or {}},",
        '        {},',
        'scripts/agent_cell_probe.py'),
    'W02_bot_dispatch_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/bot_dispatch_probe.py'),
    'W02_bot_dispatch_readings_dropped': (
        "        {'summary': data.get('summary') or {},\n         'protocol_client': data.get('protocol_client') or {}},",
        '        {},',
        'scripts/bot_dispatch_probe.py'),
    'W03_card_records_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/card_records_probe.py'),
    'W03_card_records_readings_dropped': (
        "        {'adjudication_fuel': data.get('adjudication_fuel') or {},\n         'receipt_chain': data.get('receipt_chain') or {}},",
        '        {},',
        'scripts/card_records_probe.py'),
    'W04_home_domain_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/home_domain_probe.py'),
    'W04_home_domain_readings_dropped': (
        "        {'summary': data.get('summary') or {}},",
        '        {},',
        'scripts/home_domain_probe.py'),
    'W05_kems_pipeline_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/kems_pipeline_probe.py'),
    'W05_kems_pipeline_readings_dropped': (
        "        {'summary': data.get('summary') or {},\n         'evidence': data.get('evidence') or {}},",
        '        {},',
        'scripts/kems_pipeline_probe.py'),
    'W06_memory_layer_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣⚠▣ **锚点漂移修记（§5.87 收尾轮）** —— ⚠ **§5.87 给 memory_layer_probe
    #   加了第四个读数段 `entries`** ⇒ ⇒ ⚠ **旧锚点少了一行 ⇒ POINT_COUNT=0**
    #   ⇒ ⇒ ⚠ **「变异没生效」不是「判据抓不住」**（推广规则第二百三十五版三类分开报）
    #   ⇒ ⇒ ✅ **这里只重新校准尺子的指针** ⇒ ⚠ **设计一个字节都没动**
    'W06_memory_layer_readings_dropped': (
        "        {'fuel': payload.get('fuel') or {},\n         'ingest': payload.get('ingest') or {},\n         'inventory': payload.get('inventory') or {},\n         'entries': payload.get('entries') or {}},",
        '        {},',
        'scripts/memory_layer_probe.py'),
    'W07_plan_coverage_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS)',
        'plan_path=plan_path, whitelist={})',
        'scripts/plan_coverage_probe.py'),
    'W07_plan_coverage_readings_dropped': (
        "        {'summary': data.get('summary') or {}},",
        '        {},',
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠§ **锚点随源码演进同步更新**（§5.111：`declared_section` 加了 `node=node`
    #   ⇒ ⇒ ⚠ **旧锚点命中 0 处 ⇒ 该层会报 POINT_COUNT ⇒ 变异根本没生效**
    #   ⇒ ⇒ ⚠ **「点失效」不是「变异被抓住」** ⇒ ⇒ ⚠ **假绿**）
    'W08_planning_whitelist_not_passed': (
        'plan_path=plan_path, whitelist=DECLARED_METRICS, node=node)',
        'plan_path=plan_path, whitelist={}, node=node)',
        'scripts/planning_probe.py'),
    # ⚠⚠⚥⚠▣ **锚点随源码演进同步更新**（§5.111：`declared_section` 多了一个 `entry` 段
    #   ⇒ ⇒ ⚠ **旧锚点命中 0 处 ⇒ 该层会报 POINT_COUNT ⇒ 变异根本没生效**
    #   ⇒ ⇒ ⚠ **而 POINT_COUNT 是「点失效」，不是「变异被抓住」** ⇒ ⇒ ⚠ **假绿**）
    'W08_planning_readings_dropped': (
        "        {'calendar': report.get('calendar') or {},\n"
        "         'readings': report.get('readings') or {},\n"
        "         'entry': report.get('entry') or {}},",
        '        {},',
        'scripts/planning_probe.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.85：认领冲突层（§7 ⑫「同一路径不许被两个探针认领」）**
CONFLICT_MUTS = {
    'Q01_conflicts_not_computed': (
        "        if len(_v) > 1:",
        "        if False:",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣⚠▣ **Q02 的点位随 §7 ⑬ 的红线而移动** ——
    #   ⚠ **原先那一行末尾带右括号** ⇒ ⇒ ⚠ **而 §5.85 收尾时在它后面又加了一条**
    #   ⇒ ⇒ ⚠ **老点位失效**（`POINT_COUNT=0` ⇒ 点失效，不是漏网）
    #   ⇒ ⇒ ✅ **重新指向当前那一行**（⚠ **编号保留不重排**）
    'Q02_conflicts_not_drifted': (
        "               or out['declared_path_conflicts']",
        "               or False",
        'scripts/plan_coverage_probe.py'),
    'Q03_conflict_count_not_in_summary': (
        "        'metrics_declared_path_conflicts': len(\n"
        "            metrics.get('declared_path_conflicts', [])),",
        "        'metrics_declared_path_conflicts': 0,",
        'scripts/plan_coverage_probe.py'),
    'Q04_conflicts_not_in_report': (
        "    if metrics.get('declared_path_conflicts'):",
        "    if False:",
        'scripts/plan_coverage_probe.py'),
    # ⚠⚠⚥⚠▣⚠▣ **§5.85 收尾：§7 ⑬「同一条声明不许写两个不同的值」**
    'Q05_self_conflict_not_drifted': (
        "               or out['declared_claim_conflicts'])",
        "               or False)",
        'scripts/plan_coverage_probe.py'),
    'Q06_self_conflict_not_computed': (
        "    out['declared_claim_conflicts'] = _conflicts",
        "    out['declared_claim_conflicts'] = []",
        'scripts/plan_coverage_probe.py'),
    'Q07_claim_instances_not_in_summary': (
        "        'metrics_declared_claim_instances': metrics.get('declared_claim_instances'),",
        "        'metrics_declared_claim_instances': 0,",
        'scripts/plan_coverage_probe.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.85：渲染层（共享渲染 —— 一份字节）**
#   ⚠ **判红必须看得见【原因】**（推广规则第二百一十四版）
RENDER_MUTS = {
    'R01_mismatch_not_named': (
        "        if state == 'MISMATCH':",
        "        if state == 'NEVER_MATCH':",
        'scripts/_declared_vs_measured.py'),
    'R02_machine_relative_not_reported': (
        "    for c in dm.get('machine_relative') or []:",
        "    for c in []:",
        'scripts/_declared_vs_measured.py'),
    'R03_matched_count_not_reported': (
        "    if matched:",
        "    if False:",
        'scripts/_declared_vs_measured.py'),
    'R04_unreadable_not_named': (
        "        elif state == 'UNREADABLE':",
        "        elif state == 'NEVER_UNREADABLE':",
        'scripts/_declared_vs_measured.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.86 的层**：两行新契约 ＋「不可接」理由不许含糊
S586_MUTS = {
    # ── 治理层探针接第 14 面 ───────────────────────────────────────────
    'S01_channel_wiring_dropped': (
        "    report['declared_vs_measured'] = declared_section(report, plan)",
        "    report['declared_vs_measured'] = {}",
        'scripts/channel_probe.py'),
    'S02_channel_whitelist_points_nowhere': (
        "    'channel.statically_dead_entries': ('reachability', 'statically_dead_count'),",
        "    'channel.statically_dead_entries': ('reachability', 'no_such_count'),",
        'scripts/channel_probe.py'),
    'S03_channel_not_using_shared_impl': (
        "    return _dvm.declared_vs_measured(\n"
        "        {'reachability': data.get('reachability') or {}},\n"
        "        plan_path=plan_path, whitelist=DECLARED_METRICS)",
        "    return {'verdict': 'CONSISTENT', 'checks': [], 'readings': {},\n"
        "            'detail': '自己留的一份'}",
        'scripts/channel_probe.py'),
    'S04_channel_render_not_shared': (
        "        lines.extend(_dvm.render_declared_section(dm))",
        "        lines.append('  方案声明 vs 本机读数（自己写的一份）')",
        'scripts/channel_probe.py'),
    'S05_channel_gains_a_second_plan_argument': (
        "    parser.add_argument('--plan', default=None,",
        "    parser.add_argument('--plan-doc', default=None,\n"
        "                        help='另一份文档（不许有）')\n"
        "    parser.add_argument('--plan', default=None,",
        'scripts/channel_probe.py'),
    # ── bot 闲置折计数 ─────────────────────────────────────────────────
    'S06_bot_idle_counted_by_target_count': (
        "    idle_declared_bots = len(pool['bots']) - len(targeted_bot_ips)",
        "    idle_declared_bots = len(pool['bots']) - len(\n"
        "        [t for t in targets['targets'] if t['ip'] in set(bot_ips)])",
        'scripts/bot_dispatch_probe.py'),
    'S07_bot_idle_key_renamed_in_summary': (
        "            'idle_declared_bots': idle_declared_bots,",
        "            'idle_declared_bots_renamed': idle_declared_bots,",
        'scripts/bot_dispatch_probe.py'),
    'S08_bot_whitelist_points_at_wrong_field': (
        "    'bot_pool.idle_declared_bots': ('summary', 'idle_declared_bots'),",
        "    'bot_pool.idle_declared_bots': ('summary', 'targeted_declared_bots'),",
        'scripts/bot_dispatch_probe.py'),
    # ──「不可接」的理由不许只是含糊词 ─────────────────────────────────
    'S09_vague_reason_check_disabled': (
        "            if VAGUE_ONLY_REASON_RE.match(note_wo_ts):",
        "            if False:",
        'scripts/plan_coverage_probe.py'),
    'S10_vague_reason_not_in_verdict': (
        "               or out['anchor_vague_reason']",
        "               or False",
        'scripts/plan_coverage_probe.py'),
    'S11_vague_reason_not_in_report': (
        "    for a in metrics.get('anchor_vague_reason') or []:",
        "    for a in []:",
        'scripts/plan_coverage_probe.py'),
    # ── 方案文档里的两行声明 ───────────────────────────────────────────
    # ⚠⚠⚥ **§5.88：这一条现在必须撤【两处】** ——
    #   §5.88 给 §0.1 底片加了「机检」列 ⇒ ⇒ **同一路径在文档里有两处声明**
    #   ⇒ ⇒ 只撤 §7 那一处 ⇒ §0.1 那一处还在 ⇒ ⇒ **等价变异**（规则 235）
    #   ⇒ ⇒ ✅ **撤掉全部出现** ⇒ ⇒ 「路径完全没声明」⇒ ⇒ 判红
    'S12_plan_channel_contract_removed': (
        [("〔机检 `channel.statically_dead_entries=0` "
          "`sheet.rows_without_trace=0` `sheet.missing_angles=0` "
          "`sheet.probe_count_mismatched=0` @Mac-mini〕",
          "〔机检 `sheet.rows_without_trace=0` `sheet.missing_angles=0` "
          "`sheet.probe_count_mismatched=0` @Mac-mini〕"),
         ("〔机检 `channel.statically_dead_entries=0` @Mac-mini〕",
          "（本波接上的声明已撤）")],
        None,
        'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'),
    'S13_plan_bot_contract_removed': (
        "〔机检 `bot_pool.idle_declared_bots=8` @Mac-mini〕",
        "（本波接上的声明已撤）",
        'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.87 的层**：统一召回入口的四态与折计数
S587_MUTS = {
    'S01_registered_count_removed_from_whitelist': (
        "    'memory.recall_registered_entries': ('entries', 'summary', 'registered'),",
        "    # (撤掉这一条)",
        'scripts/memory_layer_probe.py'),
    'S02_fueled_count_removed_from_whitelist': (
        "    'memory.recall_fueled_entries': ('entries', 'summary', 'fueled'),",
        "    # (撤掉这一条)",
        'scripts/memory_layer_probe.py'),
    'S03_entries_section_dropped_from_the_report': (
        "        payload['entries'] = build_recall_entries_report(",
        "        payload['entries'] = {}  # (撤掉这一段)\n"
        "        _unused = build_recall_entries_report(",
        'scripts/memory_layer_probe.py'),
    'S04_missing_store_reported_as_empty': (
        "        entry['detail'] = '落点都不在（⚠ **不是「没内容」，是「连东西都没有」**）'",
        "        entry['fuel'] = 'NO_FUEL'\n"
        "        entry['detail'] = '落点都不在（被报成了「空」）'",
        'scripts/memory_layer_probe.py'),
    'S05_unreadable_store_reported_as_empty': (
        "    if not found_any:\n"
        "        entry['state'] = 'UNREADABLE'\n"
        "        entry['fuel'] = 'UNRESOLVABLE'",
        "    if not found_any:\n"
        "        entry['state'] = 'READ'\n"
        "        entry['fuel'] = 'NO_FUEL'",
        'scripts/memory_layer_probe.py'),
    'S06_registered_read_from_the_env_dict_instead': (
        "    servers = data.get('mcpServers') or {}\n"
        "    return {name for name, spec in servers.items() if isinstance(spec, dict)}",
        "    servers = data.get('mcpServers') or {}\n"
        "    return {name for name, spec in servers.items()\n"
        "            if isinstance(spec, dict) and isinstance(spec.get('env'), dict)}",
        'scripts/memory_layer_probe.py'),
    'S07_kos_fuel_no_longer_uses_the_shared_verdict': (
        "        verdict = (fuel_report or {}).get('verdict') or FUEL_VERDICT_UNRESOLVABLE",
        "        verdict = FUEL_VERDICT_SOME if (fuel_report or {}).get('documents') else FUEL_VERDICT_NONE",
        'scripts/memory_layer_probe.py'),
    'S08_summary_counts_registered_instead_of_fueled': (
        "        'fueled': sum(1 for e in entries if e['fuel'] == 'HAS_FUEL'),",
        "        'fueled': sum(1 for e in entries if e['registered']),",
        'scripts/memory_layer_probe.py'),
    'S09_empty_dataset_reported_as_unresolvable': (
        "        entry['fuel'] = 'NO_FUEL'\n"
        "        entry['detail'] += ' ⇒ **读到了，但是空的**'",
        "        entry['fuel'] = 'UNRESOLVABLE'\n"
        "        entry['detail'] += ' ⇒ **读到了，但是空的（被报成了不可判）**'",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥ **§5.88：同 S12 —— 一条路径现在有两处声明** ⇒ ⇒ 撤一处＝等价变异
    # ⚠⚠⚥ **锚点必须跟着声明的【真值】走**（§5.107）——
    #   ⚠ **声明刷回真读数后（`fuel_documents` 0 → 1102 · `recall_fueled_entries` 1 → 2）**
    #   ⇒ ⇒ ⚠ **旧锚点命中 0 处 ⇒ 该层报 `POINT_COUNT` ⇒ 变异没生效** ⇒ ⇒
    #   ⇒ ✅ **锚点体检当场抓到了它**（⚠ **这正是它存在的理由**：尺子的体检）
    'S10_plan_declaration_removed': (
        [("〔机检 `memory.inventory_paths_present=39` `memory.fuel_documents>=1102` "
          "`memory.recall_registered_entries=4` `memory.recall_fueled_entries=2` "
          "`memory.indexes_declared=3` `memory.indexes_existing=2` "
          "`memory.indexes_readable=2` `memory.indexes_unresolved=0` "
          "`memory.entity_doc_links=0` @Mac-mini〕",
          "〔机检 `memory.inventory_paths_present=39` `memory.fuel_documents>=1102` "
          "`memory.recall_registered_entries=4` "
          "`memory.indexes_declared=3` `memory.indexes_existing=2` "
          "`memory.indexes_readable=2` `memory.indexes_unresolved=0` "
          "`memory.entity_doc_links=0` @Mac-mini〕"),
         ("〔机检 `memory.recall_fueled_entries=2` @Mac-mini〕",
          "（本波接上的声明已撤）")],
        None,
        'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'),
    # ⚠⚠⚥⚠▣ **§5.160 的层**：读不到时【域名单】不许折成空列表 ＋ 【域数】不许折成 0
    'S11_unit_domain_list_folded_into_an_empty_list': (
        "    unit_ids = [d['id'] for d in unit_kept] if readable else None",
        "    unit_ids = [d['id'] for d in unit_kept] if readable else []",
        'scripts/memory_layer_probe.py'),
    'S12_home_domain_list_folded_into_an_empty_list': (
        "    home_ids = [d['id'] for d in home_kept] if readable else None",
        "    home_ids = [d['id'] for d in home_kept] if readable else []",
        'scripts/memory_layer_probe.py'),
    'S13_unit_domain_count_folded_into_zero': (
        "        'unit_restricted_domain_count': (len(unit_kept) if readable else None),",
        "        'unit_restricted_domain_count': (len(unit_kept) if readable else 0),",
        'scripts/memory_layer_probe.py'),
    'S14_home_domain_count_folded_into_zero': (
        "        'home_private_domain_count': (len(home_kept) if readable else None),",
        "        'home_private_domain_count': (len(home_kept) if readable else 0),",
        'scripts/memory_layer_probe.py'),
    'S15_readable_inverted_for_the_domain_lists': (
        "    unit_ids = [d['id'] for d in unit_kept] if readable else None",
        "    unit_ids = [d['id'] for d in unit_kept] if not readable else None",
        'scripts/memory_layer_probe.py'),
    # ⚠⚠⚥⚠▣ **§5.161 的层**：注册表路径的解析顺序 —— 每一条都要被抓住
    'S16_the_fallback_lost_the_documents_root': (
        "    primary = os.path.join(home, DOCUMENTS_ROOT_RELPATH, DEFAULT_REGISTRY_RELPATH)",
        "    primary = os.path.join(home, DEFAULT_REGISTRY_RELPATH)",
        'scripts/memory_layer_probe.py'),
    'S17_the_mcp_entry_branch_dropped': (
        "    if mcp.get('L4_DOMAIN_REGISTRY'):\n        return mcp['L4_DOMAIN_REGISTRY']",
        "    if False:\n        return mcp['L4_DOMAIN_REGISTRY']",
        'scripts/memory_layer_probe.py'),
    'S18_the_override_branch_dropped': (
        "    if override:\n        return override",
        "    if False:\n        return override",
        'scripts/memory_layer_probe.py'),
    'S19_the_legacy_fallback_returns_the_primary': (
        "    legacy = os.path.join(home, DEFAULT_REGISTRY_RELPATH)\n"
        "    if exists(legacy):\n        return legacy",
        "    legacy = os.path.join(home, DEFAULT_REGISTRY_RELPATH)\n"
        "    if exists(legacy):\n        return primary",
        'scripts/memory_layer_probe.py'),
    'S20_the_final_fallback_returns_the_legacy_copy': (
        "        return legacy\n    return primary",
        "        return legacy\n    return legacy",
        'scripts/memory_layer_probe.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.88 的层** —— §0.1 底片的「机检」列 ＋ 算力层探针接第 14 面
#   ⚠ **每个点都打在【判据真正在的那一处】** ⇒ ⇒ **断言必须指到那一处**
#   ⚠ **测一条判据，就得让它是【唯一的】判红理由**（推广规则第二百一十六版）
S588_MUTS = {
    # ── 底片的「机检」列（plan_coverage_probe）────────────────────────
    'S01_machine_column_not_parsed': (
        "        machine_cell = parts[2] if len(parts) > 2 else ''",
        "        machine_cell = ''",
        'scripts/plan_coverage_probe.py'),
    'S02_decl_value_check_removed': (
        "            or out['decl_value_not_in_reading']:",
        "            or out.get('decl_value_not_in_reading_XXX'):",
        'scripts/plan_coverage_probe.py'),
    'S03_decl_value_list_never_filled': (
        "                out['decl_value_not_in_reading'].append(\n"
        "                    {'angle': r['angle'], 'path': d['path'],\n"
        "                     'declared': d['value'], 'machine': d['machine']})",
        "                pass",
        'scripts/plan_coverage_probe.py'),
    'S04_row_declarations_not_reported': (
        "        out['row_declarations'][r['angle']] = [\n"
        "            {'path': d['path'], 'value': d['value'], 'machine': d['machine']}\n"
        "            for d in decls]",
        "        out['row_declarations'][r['angle']] = []",
        'scripts/plan_coverage_probe.py'),
    'S05_rows_without_declaration_not_reported': (
        "            out['rows_without_declaration'].append(r['angle'])",
        "            pass",
        'scripts/plan_coverage_probe.py'),
    'S06_continuation_not_counted': (
        "        reading_chars = len(reading) + len(cont)",
        "        reading_chars = len(reading)",
        'scripts/plan_coverage_probe.py'),
    'S07_continuation_chars_not_reported': (
        "                     'continuation_chars': len(cont)})",
        "                     'continuation_chars': 0})",
        'scripts/plan_coverage_probe.py'),
    # ── 算力层探针接第 14 面（compute_capability_probe）──────────────
    'S08_compute_capability_whitelist_path_dropped': (
        "    'compute_capability.coverage_gap_total': ('summary', 'coverage_gap_total'),\n",
        "",
        'scripts/compute_capability_probe.py'),
    # ⚠⚠⚥⚠▣⚠▣ **第一版这个变异只替换了 `return _dvm.declared_vs_measured(` 一行**
    #   ⇒ ⇒ ⚠ **后面的参数行变成孤儿 ⇒ SyntaxError ⇒ 模块导入不了**
    #   ⇒ ⇒ ⚠ **判据集合整体「收集错误」⇒ harness 报「CAUGHT []」**
    #   ⇒ ⇒ ⚠ **那是【假抓住】** —— ⚠ **它证明的是「语法坏了」，
    #   不是「那条判据真的在盯」**（⚠ 推广规则：判「红」必须区分
    #   **断言失败**与**收集错误**）⇒ ⇒ ✅ **所以这里替换【整个调用】**
    'S09_compute_capability_not_using_shared_impl': (
        "    return _dvm.declared_vs_measured(\n"
        "        {'assets': data.get('assets') or {},\n"
        "         'authorisation': data.get('authorisation') or {},\n"
        "         'coverage_gaps': data.get('coverage_gaps') or {},\n"
        "         'summary': data.get('summary') or {}},\n"
        "        plan_path=plan_path, whitelist=DECLARED_METRICS)",
        "    return {'verdict': 'UNVERIFIABLE', 'checks': [],\n"
        "            'detail': '⚠ **自己的一份实现**'}",
        'scripts/compute_capability_probe.py'),
    'S10_compute_capability_readings_from_the_wrong_section': (
        "         'coverage_gaps': data.get('coverage_gaps') or {},",
        "         'coverage_gaps': data.get('summary') or {},",
        'scripts/compute_capability_probe.py'),

    # ⚠⚠⚥⚠▣⚠▣ **§5.88 补测：§0.1「机检」列的【报告层】也要看得见** ——
    #   ⚠ **§5.83 的锚点层有独立的「render 藏了它」那一个点（A11）**
    #   ⇒ ⇒ ✅ **§5.88 的 render 也要有自己的点**
    #   ⇒ ⇒ 📌 **「表头写什么就得有判据盯着」**（推广规则第二百二十八版）
    'S11_machine_column_coverage_not_rendered': (
        '    lines.append(f"    · §0.1 机检列覆盖率: **{sheet.get(\'machine_column_rows\')} / "\n                 f"{len(sheet.get(\'rows\') or [])}** 行挂了〔机检〕声明"\n                 f"（⚠ **缺口不判红** —— 没有声明的行，它的数就没人核）")',
        '    pass',
        'scripts/plan_coverage_probe.py'),
    'S12_row_gap_not_rendered': (
        '    for a in sheet.get(\'rows_without_declaration\') or []:\n        lines.append(f"    ⚠ §{a} 这一行**没有〔机检〕声明**"\n                     f"⇒ ⇒ **这一行的数没人核**（⚠ 缺口不判红）")',
        '    pass',
        'scripts/plan_coverage_probe.py'),
    'S13_contradiction_not_rendered': (
        '    for d in sheet.get(\'decl_value_not_in_reading\') or []:\n        lines.append(f"    ✗ §{d[\'angle\']} 声明 `{d[\'path\']}={d[\'declared\']}`"\n                     f"（@{d[\'machine\']}）**在同行读数列里找不到**"\n                     f"⇒ ⇒ **散文改了、声明没改**")',
        '    pass',
        'scripts/plan_coverage_probe.py'),
}



# ⚠⚠⚥⚠▣⚠▣ **§5.101 的层：§4.7 三读数【并列】的可比性机检**
#   ⚠ **题眼**：⚠ **§4.7 把三个读数并列写 ⇒ 读者只看到三个数，看不出【哪一个是活的】**
#   ⇒ ⇒ ⚠ **「不同义、不混用」是对的，但「都是读数」是错的**
#   ⇒ ⇒ ✅ **并列必须把【成色 / 出处 / 截至时刻 / 可比性】一起列出来**
#   ⇒ ⇒ ✅ **两两之间能不能比，必须机检**
S5101_MUTS = {
    # ⚠⚠⚥ **删除型变异必须一次删全**（推广规则第二百五十三版）——
    #   ⚠ **同源判据有【对称的两条分支】** ⇒ ⇒ ⚠ **只删一条 ⇒ 另一条照样抓住**
    #   ⇒ ⇒ ⚠ **那是【等价变异】**（推广规则第二百三十五版）⇒ ⇒ ✅ **两条一起撤**
    'S01_same_source_check_removed': (
        [("    if b.get('same_source_as_ledger') is True and a.get('key') == 'ledger':",
          "    if False:"),
         ("    if a.get('same_source_as_ledger') is True and b.get('key') == 'ledger':",
          "    if False:")],
        None),
    'S02_different_meaning_check_removed': (
        "    if ma and mb and ma != mb:",
        "    if ma and mb:",
        'scripts/planning_probe.py'),
    'S03_comparable_count_hardcoded': (
        "        'comparable_pair_count': sum(1 for p in pairs\n"
        "                                     if p['verdict'] == 'COMPARABLE'),",
        "        'comparable_pair_count': 0,",
        'scripts/planning_probe.py'),
    'S04_brief_block_not_built': (
        "    brief_block = []\n    for row in rows:",
        "    brief_block = []\n    for row in []:",
        'scripts/planning_probe.py'),
    'S05_no_comparable_warning_dropped': (
        "    if rows and not comparable:",
        "    if False:",
        'scripts/planning_probe.py'),
    'S06_row_kind_dropped': (
        "            'kind': r.get('source_kind'),",
        "            'kind': None,",
        'scripts/planning_probe.py'),
    'S07_comparison_not_attached': (
        "    out['comparison'] = build_reading_comparison(out['readings'])",
        "    pass  # ⚠ §5.101 变异：并列层没挂上去",
        'scripts/planning_probe.py'),
    'S08_render_block_removed': (
        "        if cmp_.get('readable'):",
        "        if False:",
        'scripts/planning_probe.py'),
    'S09_short_label_not_stripped': (
        "    return str(label).split(' = ')[0]",
        "    return label",
        'scripts/planning_probe.py'),
    'S10_same_reading_guard_removed': (
        "    if a.get('key') == b.get('key'):",
        "    if False:",
        'scripts/planning_probe.py'),
    # ⚠⚠⚥ **口径字典【可注入】本身也要有判据** ——
    #   ⚠ **注入口径是为了让「同义 ⇒ 可比」那条分支可达**（⚠ **否则测不了**）
    #   ⇒ ⇒ ⚠ **一旦注入被忽略 ⇒ 那条分支永远走不到 ⇒ 判据形同虚设**
    'S11_injected_meanings_ignored': (
        [("    meanings = meanings or READING_MEANINGS\n"
          "    if a.get('key') == b.get('key'):",
          "    meanings = READING_MEANINGS\n"
          "    if a.get('key') == b.get('key'):"),
         ("    meanings = meanings or READING_MEANINGS\n    rows = []",
          "    meanings = READING_MEANINGS\n    rows = []")],
        None),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.103 的变异点：编号唯一性体检**（⚠ **§5.103 新增的判据**）
#   ⚠ **三条**：① 结构体检没算 ② 重复的章节号不被报 ③ 规则号的「带说明」形状不被认
S5103_MUTS = {
    'S14_structure_not_computed': (
        "    out['structure'] = audit_structure(plan_text)",
        "    out['structure'] = {'readable': False}  # ⚠ §5.103 变异：体检没算",
        'scripts/plan_coverage_probe.py'),
    'S15_duplicate_sections_not_reported': (
        "            dup_sections.append({",
        "            _ignored_sections.append({",
        'scripts/plan_coverage_probe.py'),
    'S18_out_of_order_not_detected': (
        "        if a is not None and b is not None and a > b:",
        "        if False:",
        'scripts/plan_coverage_probe.py'),
    'S17_duplicate_rules_not_reported': (
        "            dup_rules.append({",
        "            _ignored_rules.append({",
        'scripts/plan_coverage_probe.py'),
    'S16_rule_definition_with_note_not_recognized': (
        r"    r'(?:（[^）]*）)?\s*[：:]')",
        r"    r'\s*[：:]')",
        'scripts/plan_coverage_probe.py'),
}

S5104_MUTS = {
    'S5104_01_launchd_command_not_parsed': (
        "    read = _pr.read_plist(plist_path)\n    if read.get('state') != 'OK':\n"
        "        return None, None",
        "    read = _pr.read_plist(plist_path)\n    if True:\n"
        "        return None, None  # ⚠ S5104 变异：plist 的 ProgramArguments 不解析",
        'scripts/planning_probe.py'),
    'S5104_02_launchd_semantic_filter_drops_all': (
        "        if not (launchd_writes or launchd_refs):",
        "        if True:  # ⚠ S5104 变异：语义过滤把 launchd 条目全丢掉",
        'scripts/planning_probe.py'),
    'S5104_03_first_hop_not_considered': (
        "    first_hop = chain[0] if chain else {}",
        "    first_hop = {}  # ⚠ S5104 变异：不看第一跳写了什么",
        'scripts/planning_probe.py'),
    'S5104_04_best_entry_not_selected': (
        "    judged.sort(key=lambda item: _VERDICT_RANK.get(item['verdict'], 99))",
        "    judged = judged[:1]  # ⚠ S5104 变异：只看第一条（顺序即真相的老毛病）",
        'scripts/planning_probe.py'),
    'S5104_05_interpreter_too_old_never_fires': (
        "        interpreter_verdict = (\n"
        "            'TOO_OLD' if (version[0], version[1]) < (required[0], required[1])\n"
        "            else 'OK')",
        "        interpreter_verdict = 'OK'  # ⚠ S5104 变异：版本太老也不报",
        'scripts/planning_probe.py'),
}

# ⚠⚠⚥⚠⚣⚠▣ **§5.108 的层**：本机声明巡检器 ＋ 两处【假红】修复
#   ⚠ **题眼**：⚠ **上一版巡检器只报「哪个探针漂了」**
#   ⇒ ⇒ ⚠ **「认领了但本机读不到」那条路径不会被点名** ⇒ ⇒ **洞藏在总数里**
#   ⇒ ⇒ ✅ **所以要【按路径粒度】点名**（六态不许混）
#   ⚠ **而这一波还抓到【两处假红】**：⚠ **尺子自己错了 ⇒ 先修尺子，再谈刷声明**
S5108_MUTS = {
    # ── 巡检器层：路径粒度 ─────────────────────────────────────────────
    'S5108_01_unreadable_is_not_a_hole': (
        "HOLE_STATES = (ST_UNREADABLE, ST_UNCLAIMED, ST_PROBE_UNRUN,\n"
        "               ST_NOT_REPORTED, ST_CLAIM_MISMATCH)",
        "HOLE_STATES = (ST_UNCLAIMED, ST_PROBE_UNRUN,\n"
        "               ST_NOT_REPORTED, ST_CLAIM_MISMATCH)",
        'scripts/declaration_drift_sweep.py'),
    'S5108_02_mismatch_is_not_drift': (
        "DRIFT_STATES = (ST_MISMATCH, ST_CONFLICT)",
        "DRIFT_STATES = (ST_CONFLICT,)",
        'scripts/declaration_drift_sweep.py'),
    'S5108_03_probe_unrun_counts_as_match': (
        "                candidates.append((ST_PROBE_UNRUN, owner, None,",
        "                candidates.append((ST_MATCH, owner, None,",
        'scripts/declaration_drift_sweep.py'),
    'S5108_04_unclaimed_counts_as_match': (
        "            row['state'] = ST_UNCLAIMED",
        "            row['state'] = ST_MATCH",
        'scripts/declaration_drift_sweep.py'),
    'S5108_05_worst_becomes_best': (
        "    return min(candidates, key=lambda c: _STATE_RANK.get(c[0], 99))",
        "    return max(candidates, key=lambda c: _STATE_RANK.get(c[0], 99))",
        'scripts/declaration_drift_sweep.py'),
    'S5108_06_drift_exit_code_removed': (
        "        return EXIT_LOCAL_DRIFT",
        "        return EXIT_OK",
        'scripts/declaration_drift_sweep.py'),
    'S5108_07_hole_flag_ignored': (
        "    if args.fail_on_hole and summary['hole_count']:",
        "    if False and args.fail_on_hole and summary['hole_count']:",
        'scripts/declaration_drift_sweep.py'),
    'S5108_08_probe_name_suffix_dropped': (
        "            out.append(fn[:-len('.py')])",
        "            out.append(fn[:-len('_probe.py')])",
        'scripts/declaration_drift_sweep.py'),
    'S5108_09_other_machine_pulled_in': (
        "        if d.get('machine') == node:",
        "        if d.get('machine') != node:",
        'scripts/declaration_drift_sweep.py'),
    'S5108_10_sweep_recomputes_the_judgment': (
        "                candidates.append((found.get('state'), owner,\n"
        "                                   found.get('measured'), ''))",
        "                candidates.append(('MATCH' if found.get('measured') == found.get('declared') else 'MISMATCH', owner, found.get('measured'), ''))",
        'scripts/declaration_drift_sweep.py'),
    'S5108_11_render_hides_the_holes': (
        "    holes = [r for r in (rows or []) if r.get('state') in HOLE_STATES]",
        "    holes = []",
        'scripts/declaration_drift_sweep.py'),
    'S5108_12_not_reported_counts_as_match': (
        "                candidates.append((ST_NOT_REPORTED, owner, None,",
        "                candidates.append((ST_MATCH, owner, None,",
        'scripts/declaration_drift_sweep.py'),
    'S5108_13_claim_mismatch_counts_as_match': (
        "                candidates.append((ST_CLAIM_MISMATCH, owner, None,",
        "                candidates.append((ST_MATCH, owner, None,",
        'scripts/declaration_drift_sweep.py'),
    # ── 尺子层：channel 探针的 `$HOME` 假红 ─────────────────────────────
    'S5108_14_home_not_expanded': (
        "    out = path.replace('${HOME}', home).replace('$HOME', home)",
        "    out = path",
        'scripts/channel_probe.py'),
    # ── 尺子层：kems 探针把「脚本」算成 evidence ───────────────────────
    'S5108_15_non_artifact_counted_as_evidence': (
        "        if not n.endswith('.json'):",
        "        if False:",
        'scripts/kems_pipeline_probe.py'),
    'S5108_16_non_artifact_swallowed': (
        "            non_artifacts.append(n)",
        "            pass",
        'scripts/kems_pipeline_probe.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.109 的层**：「不可判」进声明层 ＋ 巡检器那条跨探针判据
#   ⚠ **题眼**：⚠ **MBP 的两棵 readdir 挂住的树 ⇒ 10 + 6 条声明此刻核不了**
#   ⇒ ⇒ ⚠ **散文里的「不可判」不会自己过期** ⇒ ⇒ ⚠ **机器修好之后它就变成谎言**
#   ⇒ ⇒ ✅ **「不可判」进声明层 ⇒ ⇒ 它会自过期**（⚠ **读到数 ⇒ 判红 ⇒ 有人去刷回真值**）
#   ⚠ **⇒ 而「不可判」+ 读不到【不许】变成 MATCH** —— ⚠ **MATCH 会让探针说「一致」**
#   ⇒ ⇒ ⚠ **而一个数都读不出来的探针不许说「一致」**（§5.60：读不到 ≠ 一致）
S5109_MUTS = {
    # ── 共享实现层 ─────────────────────────────────────────────────
    'S5109_01_undecidable_becomes_match': (
        "            out['checks'].append({'path': path, 'state': 'UNREADABLE',\n"
        "                                  'declared': declared, 'measured': None})",
        "            out['checks'].append({'path': path, 'state': 'MATCH',\n"
        "                                  'declared': declared, 'measured': None})",
        'scripts/_declared_vs_measured.py'),
    # ⚠⚠⚥⚠▣ **这条换过一次** —— ⚠ **原来的「『不可判』永不过期」是【等价变异】**
    #   ⇒ ⇒ **显式分支本来就是多余的** ⇒ ⇒ ✅ **删掉死代码**（⚠ **判据永远只有一份**）
    #   ⇒ ⇒ ⚠ **换成一个【真能抓】的**：⚠ **「探针没跑起来」不许不算洞**
    #   ⇒ ⇒ ⚠ **MBP 的 `card_records_probe` 直接崩 ⇒ 那 5 条路径正是这一类**
    'S5109_02_probe_unrun_is_not_a_hole': (
        "HOLE_STATES = (ST_UNREADABLE, ST_UNCLAIMED, ST_PROBE_UNRUN,\n"
        "               ST_NOT_REPORTED, ST_CLAIM_MISMATCH)",
        "HOLE_STATES = (ST_UNREADABLE, ST_UNCLAIMED,\n"
        "               ST_NOT_REPORTED, ST_CLAIM_MISMATCH)",
        'scripts/declaration_drift_sweep.py'),
    'S5109_03_undecidable_counted_as_machine_relative': (
        "        numeric = {m: v for m, v in vals.items() if v != UNDECIDABLE_VALUE}",
        "        numeric = dict(vals)",
        'scripts/_declared_vs_measured.py'),
    'S5109_04_regex_rejects_undecidable': (
        "    r'`(?P<path>[a-z_][a-z_0-9]*\\.[a-z_][a-z_0-9]*)(?P<op>>?)=(?P<value>\\d+|不可判)`')",
        "    r'`(?P<path>[a-z_][a-z_0-9]*\\.[a-z_][a-z_0-9]*)(?P<op>>?)=(?P<value>\\d+)`')",
        'scripts/_declared_vs_measured.py'),
    # ── 巡检器层 ───────────────────────────────────────────────────
    'S5109_05_unacknowledged_bucket_dropped': (
        "            unacknowledged.append({'path': r.get('path'), 'state': r.get('state'),\n"
        "                                    'declared': value, 'probe': r.get('probe')})",
        "            pass",
        'scripts/declaration_drift_sweep.py'),
    'S5109_06_acknowledged_bucket_dropped': (
        "            acknowledged.append({'path': r.get('path'), 'state': r.get('state'),\n"
        "                                 'probe': r.get('probe')})",
        "            pass",
        'scripts/declaration_drift_sweep.py'),
    'S5109_07_unacknowledged_never_red': (
        "    if summary['drift_count'] or summary.get('unacknowledged_count'):",
        "    if summary['drift_count']:",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥⚠▣ **render 层的「责任方标注」要【自己】的变异点**
    #   ⚠ **为什么**（⚠ **#59 波实测踩到**）：⚠ **S5109_05/06 杀的是【桶算错】**
    #   ⇒ ⇒ ⚠ **而「桶算对了、可是 render 没把责任方标出来」是【另一件事】**
    #   ⇒ ⇒ ⚠ **不配这个点 ⇒ ⇒ 那一半没人守**
    #   ⇒ ⇒ ⚠⚥ **且这条不许退化成等价变异**（⚠ **上一波刚踩过：§5.109 那两段
    #   另起段落点 ⇒ ⇒ render 变成【两处点名】⇒ ⇒ `S5108_11` 从 16/16 掉到 15/16**
    #   ⇒ ⇒ ✅ **⇒ 现在洞只在一段里被点名 ⇒ 那个点又咬得动了**）
    'S5109_08_render_drops_the_duty_split': (
        "                duty = '⚠⚠⚥ **文档没承认这个洞** ⇒ ⇒ **文档在断言一个核不了的数**'",
        "                duty = '⚠ **责任方未分类**（⚠ **不该发生**）'",
        'scripts/declaration_drift_sweep.py'),
}

# ⚠⚠⚥⚠▣⚠▣ **§5.136 的层**：**CI 闸可达性** —— ⚠ **那道闸【能红吗】**
#   ⚠ **判据集合 = `tests.test_ci_gate_reachability_audit`**
#   ⇒ ⇒ ⚠ **L1（哪棵树）引 §5.135 · ⚠ L2（有没有面 / 踩不踩得到）本层 ·
#   ⇒ ⇒ ⚠ L3（这次红过吗）本层报【不可判】**
S5136_MUTS = {
    # ⚠⚠⚥⚠▣ ⚠ **① 旗标口径的归一被摘掉** ⇒ ⇒ **两个来源的形状对不上**
    #   ⇒ ⇒ **交集永远是空** ⇒ ⇒ **一道闸都被说成「没有面」**
    'S5136_01_flag_normalization_dropped': (
        "    return sorted({'--' + str(item).lstrip('-') for item in (flags or [])})",
        "    return sorted(set(str(item) for item in (flags or [])))",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **② 交集被改成并集** ⇒ ⇒ **「命令点了个不存在的面」也变成有效面**
    'S5136_02_intersection_becomes_union': (
        "    effective = (sorted(set(invoked) & set(declared))",
        "    effective = (sorted(set(invoked) | set(declared))",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **③ 「全部旗标」被窄化成「面旗标」** ⇒ ⇒ **`--list` 整个看不见**
    #   ⇒ ⇒ **那道恒绿的闸被判成「判不出来」**
    'S5136_03_all_flags_narrowed_to_faces': (
        "    invoked_bools = sorted(f for f in invoked_flags(command) if f in bools)",
        "    invoked_bools = sorted(f for f in invoked if f in bools)",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **④ `and` 形态的分支认不出来** ⇒ ⇒ **探针点判红面那个形状整个漏掉**
    'S5136_04_and_shape_branch_missed': (
        "        if not _mentions_flag(node.test, attr):",
        "        if not (isinstance(node.test, ast.Attribute)\n"
        "                and isinstance(node.test.value, ast.Name)\n"
        "                and node.test.value.id == 'args'\n"
        "                and node.test.attr == attr):",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑤ 分支永远判不出来** ⇒ ⇒ **恒绿那个桶永远空**
    'S5136_05_branch_always_unresolved': (
        "    if tree is None:\n        return None\n    for node in ast.walk(tree):\n"
        "        if not isinstance(node, ast.If):\n            continue\n"
        "        if not _mentions_flag(node.test, attr):",
        "    if True:\n        return None\n    for node in ast.walk(tree):\n"
        "        if not isinstance(node, ast.If):\n            continue\n"
        "        if not _mentions_flag(node.test, attr):",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑥ 「能不能返回非 0」被恒判成「不能」**
    #   ⇒ ⇒ **靠退出码判红的闸被判成「判不出来」**
    'S5136_06_can_exit_nonzero_always_no': (
        "            if any(_possible_nonzero(item, consts) for item in returns):\n"
        "                return 'yes', 'NONZERO_RETURN'",
        "            if False:\n"
        "                return 'yes', 'NONZERO_RETURN'",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑦ 「能不能返回非 0」被恒判成「能」**
    #   ⇒ ⇒ **那道永远返回 0 的闸被说成「是一道闸」**（⚠ 假绿）
    'S5136_07_can_exit_nonzero_always_yes': (
        "    return 'no', 'ALL_ZERO'",
        "    return 'yes', 'ALL_ZERO'",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑧ 假树闸被折成真树闸** ⇒ ⇒ **「那个面踩不到」这件事消失**
    'S5136_08_fake_tree_folded_into_real': (
        "                bucket = (BUCKET_FACE_FAKE if tree_bucket == _csa.GATE_FAKE\n"
        "                          else BUCKET_FACE_REAL)",
        "                bucket = BUCKET_FACE_REAL",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑨ 真树闸被折成假树闸** ⇒ ⇒ **「CI 上真有一道闸」这件事消失**
    'S5136_09_real_tree_folded_into_fake': (
        "                bucket = (BUCKET_FACE_FAKE if tree_bucket == _csa.GATE_FAKE\n"
        "                          else BUCKET_FACE_REAL)",
        "                bucket = BUCKET_FACE_FAKE",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑩ 恒绿优先于退出码的次序被换掉**
    #   ⇒ ⇒ **那道恒绿的清单闸被说成「靠退出码判红」**
    'S5136_10_constant_green_priority_swapped': (
        "            elif faces['invocation_constant_green'] is True:\n"
        "                bucket = BUCKET_NO_FACE_CONSTANT\n"
        "            elif faces['script_can_exit_nonzero'] == 'yes':\n"
        "                bucket = BUCKET_NO_FACE_EXIT",
        "            elif faces['script_can_exit_nonzero'] == 'yes':\n"
        "                bucket = BUCKET_NO_FACE_EXIT\n"
        "            elif faces['invocation_constant_green'] is True:\n"
        "                bucket = BUCKET_NO_FACE_CONSTANT",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑪ 离线与活体判反**
    'S5136_11_offline_and_live_swapped': (
        "        if value in OFFLINE_MODES:\n            return 'offline'\n"
        "        if value in LIVE_MODES:\n            return 'live'",
        "        if value in OFFLINE_MODES:\n            return 'live'\n"
        "        if value in LIVE_MODES:\n            return 'offline'",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑫ `--mode` 的默认值不读源码** ⇒ ⇒ **默认值那一面判不出来**
    'S5136_12_mode_default_not_read': (
        "    default = _mode_default(tree)\n    if default in OFFLINE_MODES:",
        "    default = None\n    if default in OFFLINE_MODES:",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑬ 活体口径恒判「不可判」** ⇒ ⇒ **「CI 没有一道活体闸」变成瞎话**
    'S5136_13_mode_scope_always_unverifiable': (
        "        if value in OFFLINE_MODES:\n            return 'offline'\n"
        "        if value in LIVE_MODES:\n            return 'live'\n"
        "        return 'unverifiable'",
        "        return 'unverifiable'",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑭ L3：假树闸被说成「不可判」** ⇒ ⇒ **「那个面踩不到」被掩盖**
    'S5136_14_l3_fake_tree_reported_as_unknown': (
        "            if tree_bucket == _csa.GATE_FAKE:\n"
        "                red_history = RED_HISTORY_NOT_REACHABLE",
        "            if tree_bucket == _csa.GATE_FAKE:\n"
        "                red_history = RED_HISTORY_UNKNOWN",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑮ L3：真树闸被说成「那个面踩不到」**
    #   ⇒ ⇒ **「不可判」被折成「不能红」**（⚠ 那正是本波不许犯的错）
    'S5136_15_l3_real_tree_reported_as_not_reachable': (
        "            else:\n                red_history = RED_HISTORY_UNKNOWN",
        "            else:\n                red_history = RED_HISTORY_NOT_REACHABLE",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑯ 「活体闸」那个数被写死成 0**
    #   ⇒ ⇒ **本波最刺的那个读数变成硬编码**（⚠ 假读数比不报更坏）
    'S5136_16_live_gate_count_hardcoded_zero': (
        "        'steps_face_real_and_live': sum(\n            1 for row in rows\n"
        "            if row['bucket'] == BUCKET_FACE_REAL and row['mode_scope'] == 'live'),",
        "        'steps_face_real_and_live': 0,",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑰ 「真树闸」那个数被写死成 0**
    'S5136_17_real_tree_gate_count_hardcoded_zero': (
        "        'steps_face_on_real_tree': sum(\n"
        "            1 for row in rows if row['bucket'] == BUCKET_FACE_REAL),",
        "        'steps_face_on_real_tree': 0,",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **⑱ 源码里声明的面恒为空** ⇒ ⇒ **每道闸都被说成「没有面」**
    'S5136_18_declared_faces_always_empty': (
        "        declared = normalize_flags(_oif.faces_of(script_path(root, script)))",
        "        declared = []",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑲ 源码读不到被折成「没有面」** ⇒ ⇒ **「读不到 ≠ 空」被违反**
    'S5136_19_missing_source_treated_as_empty': (
        "    if tree is None:\n        declared = None\n    else:\n"
        "        declared = normalize_flags(_oif.faces_of(script_path(root, script)))",
        "    if tree is None:\n        declared = []\n    else:\n"
        "        declared = normalize_flags(_oif.faces_of(script_path(root, script)))",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **⑳ 「判不出来」被折成「恒绿」**
    #   ⇒ ⇒ **「读不到 ≠ 绿」被违反**（⚠ 假绿）
    'S5136_20_unknown_branch_folded_into_green': (
        "    if red_flags:\n        constant_green = False\n"
        "    elif green_flags and not unknown_flags:\n        constant_green = True\n"
        "    else:\n        constant_green = None",
        "    if red_flags:\n        constant_green = False\n"
        "    else:\n        constant_green = True",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉑ 非 0 的分支被当成恒绿** ⇒ ⇒ **那道能红的闸被说成「恒绿」**
    'S5136_21_nonzero_branch_treated_as_green': (
        "        if value != 0:\n            return False",
        "        if value != 0:\n            return True",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉒ L1 改成自己重算的那一份** ⇒ ⇒ **「引它」这件事被破坏**
    'S5136_22_l1_scope_not_borrowed': (
        "        'l1_scope': {\n            'detail': scope.get('detail'),\n"
        "            'counts': scope.get('counts'),\n        },",
        "        'l1_scope': {\n            'detail': '⚠ 判据自己重算的那一份',\n"
        "            'counts': {},\n        },",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉓ §5.135 ⑧ 那个读数名被改回去**
    #   ⇒ ⇒ **「探针 8 个」那个错名又回来了**（⚠ 那是本波要订正的）
    'S5136_23_l1_probe_label_reverted': (
        "        '工作流 %d 个 run 块 · %d 个判据步骤 · ⚠CI 里跑的脚本 %d 个'",
        "        '工作流 %d 个 run 块 · %d 个判据步骤 · 探针 %d 个'",
        'scripts/ci_scope_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉔ 工作流读不到被折成「读到了」**
    #   ⇒ ⇒ **「读不到 ≠ 0 ≠ 空 ≠ 不在」被违反**
    'S5136_24_unreadable_workflow_folded_into_read': (
        "    if scope.get('verdict') == 'UNVERIFIABLE':",
        "    if False:",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉕ 「有面那个数」的口径被换成「点了旗标那个数」**
    #   ⇒ ⇒ **两个口径对不上 ⇒ ⇒ 而总数还是自洽的 ⇒ ⇒ 没人看得见**
    'S5136_25_effective_count_uses_invoked': (
        "        'steps_with_effective_face': sum(\n"
        "            1 for row in rows if row['faces']['effective_faces']),",
        "        'steps_with_effective_face': sum(\n"
        "            1 for row in rows if row['faces']['invoked_faces']),",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠⚠⚥ **㉖ 「那个面踩不踩得到」恒判「踩得到」**
    #   ⇒ ⇒ **喂假树的那两道闸被说成「CI 上踩得到」**
    'S5136_26_face_reachable_always_yes': (
        "                'face_reachable_on_ci': ('no' if tree_bucket == _csa.GATE_FAKE\n"
        "                                         else 'yes'),",
        "                'face_reachable_on_ci': 'yes',",
        'scripts/ci_gate_reachability_audit.py'),
    # ⚠⚠⚥⚠▣ ⚠ **㉗ 「判不出来」那个桶被折进「靠退出码」**
    #   ⇒ ⇒ **永远返回 0 的闸被说成「是一道闸」**
    'S5136_27_unverifiable_folded_into_exit': (
        "            else:\n                bucket = BUCKET_UNVERIFIABLE",
        "            else:\n                bucket = BUCKET_NO_FACE_EXIT",
        'scripts/ci_gate_reachability_audit.py'),
}


# ⚠⚠⚥⚠▣ ⚠ **§5.137：推广规则登记面** —— ⚠ 判据 = 推广规则登记面体检的合同测试
#
# ⚠⚠⚥⚠▣ **⚠ 这一层测的是【三个口径】＋【规模与危害分家】** ——
#   ⇒ ⇒ ⚠ **口径混了 ⇒ ⇒ 体检覆盖面就成了假数**
#   ⇒ ⇒ ⚠ **规模与危害折成一个 ⇒ ⇒ 「无害」被藏起来**
#   ⇒ ⇒ ⚠ **同号同话被当成同号两说 ⇒ ⇒ 两层体检都看不见的那个洞被漏掉**
S5137_MUTS = {
# ⚠⚠⚥⚠▣ **① 定义点口径被换成「带标题的号」口径**
    #   ⇒ ⇒ **两个口径看起来一样 ⇒ ⇒ 逃逸号永远是 0**
    'S5137_01_canon_caliber_becomes_titled_caliber': (
        "        CALIBER_CANON: len(canon),",
        "        CALIBER_CANON: len(titled),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「带标题的号」口径被换成定义点口径**
    #   ⇒ ⇒ **覆盖面被算成 100% ⇒ ⇒ 而逃逸的号一个都看不见**
    'S5137_02_titled_number_becomes_canon_count': (
        "        CALIBER_TITLED_NUMBER: len(titled),",
        "        CALIBER_TITLED_NUMBER: len(canon),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 「出现次数」口径被折成「号数」**
    #   ⇒ ⇒ **一个号讲了两遍这件事在口径层就被抹平了**
    'S5137_03_occurrence_caliber_becomes_number_caliber': (
        "        CALIBER_TITLED_OCCURRENCE: sum(len(v) for v in titled.values()),",
        "        CALIBER_TITLED_OCCURRENCE: len(titled),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 差集被改成交集**
    #   ⇒ ⇒ **「逃逸的号」变成「两边都有的号」⇒ ⇒ 体检覆盖面反过来算**
    'S5137_04_escaped_becomes_intersection': (
        "    escaped = sorted(set(titled) - set(canon))",
        "    escaped = sorted(set(titled) & set(canon))",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 逃逸号的个数被换成「定义点 − 逃逸号」**
    #   ⇒ ⇒ **总数还是自洽的 ⇒ ⇒ 而数本身是错的**
    'S5137_05_escaped_count_becomes_canon_minus_escaped': (
        "        'escaped_numbers': len(escaped),",
        "        'escaped_numbers': len(canon) - len(escaped),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 交集被改成并集**
    #   ⇒ ⇒ **「体检看得见的号」被算成全部 ⇒ ⇒ 覆盖率恒为 100%**
    'S5137_06_checked_becomes_union': (
        "    checked_numbers = len(set(canon) & set(titled))",
        "    checked_numbers = len(set(canon) | set(titled))",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 覆盖率被倒过来算**
    #   ⇒ ⇒ **「体检看得见的比例」变成「看不见的比例」⇒ ⇒ 而数还是那个数**
    'S5137_07_coverage_ratio_inverted': (
        "        'coverage_ratio': (float(checked_numbers) / total_numbers) if total_numbers else 0.0,",
        "        'coverage_ratio': (float(total_numbers) / checked_numbers) if checked_numbers else 0.0,",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 口径差的符号被翻过来**
    #   ⇒ ⇒ **「差 110 个」变成「差 −110 个」⇒ ⇒ 读起来像「多了 110 个」**
    'S5137_08_caliber_gap_sign_flipped': (
        "        'caliber_gap': total_numbers - len(canon),",
        "        'caliber_gap': len(canon) - total_numbers,",
        'scripts/rule_registry_scope_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 号空间空洞被翻成「被提过的号」**
    #   ⇒ ⇒ **空洞清单变成「谁被提过」⇒ ⇒ 形态读数被折反**
    'S5137_09_holes_become_mentioned': (
        "        holes = [n for n in range(lo, hi + 1) if n not in mentioned]",
        "        holes = [n for n in range(lo, hi + 1) if n in mentioned]",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 号空间的上界被撑大一号**
    #   ⇒ ⇒ **末尾多出一个假空洞 ⇒ ⇒ 而空洞总数还是自洽的**
    'S5137_10_number_space_max_extended': (
        "        lo, hi = min(mentioned), max(mentioned)",
        "        lo, hi = min(mentioned), max(mentioned) + 1",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 空洞个数被多算一个**
    #   ⇒ ⇒ **清单与个数对不上 ⇒ ⇒ 而两个数都在报**
    'S5137_11_hole_count_off_by_one': (
        "    out['scale']['number_space_holes'] = len(holes)",
        "    out['scale']['number_space_holes'] = len(holes) + 1",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 号空间的下界被挪高一号**
    #   ⇒ ⇒ **「号从几开始」错了 ⇒ ⇒ 空洞的区间也跟着错**
    'S5137_12_number_space_min_off_by_one': (
        "    out['scale']['number_space_min'] = min(mentioned) if mentioned else None",
        "    out['scale']['number_space_min'] = min(mentioned) + 1 if mentioned else None",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 「同号同话」被放宽成「同一个号出现过就报」**
    #   ⇒ ⇒ **同号两说被混进同号同话 ⇒ ⇒ 两个病被折成一个**
    'S5137_13_same_title_accepts_any_norm_count': (
        "        if len(norms) == 1:",
        "        if len(norms) >= 1:",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 「至少两次出现」被改成「至少三次」**
    #   ⇒ ⇒ **同一个号讲两遍这件事被放过 ⇒ ⇒ 危害面少报**
    'S5137_14_same_title_needs_three_occurrences': (
        "        if len(items) < 2:",
        "        if len(items) < 3:",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 标题归一后的去重被摘掉**
    #   ⇒ ⇒ **同一个标题被数成两个 ⇒ ⇒ 「同话」再也认不出来**
    'S5137_15_norm_dedup_dropped': (
        "            if norm not in norms:",
        "            if True:",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 「同号两说」那个数被写死成 0**
    #   ⇒ ⇒ **§5.112 那层体检的结果被丢掉 ⇒ ⇒ 两层之间的接缝看不见**
    'S5137_16_different_title_count_zeroed': (
        "            _pcp.audit_rule_registry(text).get('rule_title_conflicts') or []),",
        "            []),",
        'scripts/rule_registry_scope_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 发布面的正则被改成【只认两位数】**
    #   ⇒ ⇒ **「推广规则定义点 N 个」那个声明面整个消失 ⇒ ⇒ 没人知道它腐了**
    'S5137_17_published_face_regex_narrowed': (
        "PUBLISHED_DEF_COUNT_RE = re.compile(r'推广规则定义点\\s*\\**\\s*(\\d+)')",
        "PUBLISHED_DEF_COUNT_RE = re.compile(r'推广规则定义点\\s*\\**\\s*(\\d\\d+)')",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 表格行被认成散文行**
    #   ⇒ ⇒ **声明面与引用面被折成一个 ⇒ ⇒ 「声明」这个词就不成立了**
    'S5137_18_table_row_detection_flipped': (
        "            'is_table_row': line.lstrip().startswith('|'),",
        "            'is_table_row': line.lstrip().startswith('-'),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 散文引用被算进声明面**
    #   ⇒ ⇒ **「声明面 1 处」变成 2 处 ⇒ ⇒ 而其中一处是引用**
    'S5137_19_declaration_faces_include_prose': (
        "    decl = [f for f in faces if f['is_table_row']]",
        "    decl = faces",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 实测定义点数被换成另一个口径**
    #   ⇒ ⇒ **声明面与实测的对比变成【两个口径在比】⇒ ⇒ 「对得上」是假的**
    'S5137_20_live_definition_count_uses_titled_caliber': (
        "        'live_definition_count': live_canon,",
        "        'live_definition_count': len(titled),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 声明与实测的比较被反过来**
    #   ⇒ ⇒ **对不上的被说成对得上 ⇒ ⇒ 那是纯假绿**
    'S5137_21_declaration_match_inverted': (
        "            bool(decl) and decl[0]['declared'] == live_canon),",
        "            bool(decl) and decl[0]['declared'] != live_canon),",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 章节数被换成行数**
    #   ⇒ ⇒ **同一行的另一个数永远「对不上」⇒ ⇒ 真腐被假腐盖住**
    'S5137_22_live_section_count_becomes_line_count': (
        "    live_section = _pcp.audit_structure(text).get('section_count')",
        "    live_section = len(text.split('\\n'))",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 腐判定的比较被反过来**
    #   ⇒ ⇒ **腐的报成没腐 ⇒ ⇒ 而没腐的报成腐 ⇒ ⇒ 两个都错**
    'S5137_23_stale_section_check_inverted': (
        "        if f['declared_section_count'] != live_section:",
        "        if f['declared_section_count'] == live_section:",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ 报告里的实测值被挪了一号**
    #   ⇒ ⇒ **报出来的数与实测的数差 1 ⇒ ⇒ 而两边都在报**
    'S5137_24_stale_live_value_off_by_one': (
        "                'live': live_section,",
        "                'live': live_section + 1,",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉕ 「读不到」被折成「干净」**
    #   ⇒ ⇒ **不可判被说成没有洞 ⇒ ⇒ 那是纯假绿**
    'S5137_25_unreadable_verdict_becomes_clean': (
        "        'verdict': 'UNREADABLE',",
        "        'verdict': 'CLEAN',",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉖ 「读到了」被恒判成真**
    #   ⇒ ⇒ **文档读不到时也报数 ⇒ ⇒ 假读数比不报更坏**
    'S5137_26_readable_always_true': (
        "        'readable': bool(text),",
        "        'readable': True,",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠▣ **㉗ 下一行前瞻被翻成上一行**
    #   ⇒ ⇒ **「标题在下一行」那个形状认不出来 ⇒ ⇒ 规范定义点失去标题**
    'S5137_27_next_line_lookahead_flipped': (
        "        nxt = lines[idx] if idx < len(lines) else ''",
        "        nxt = lines[idx - 1] if idx > 0 else ''",
        'scripts/rule_registry_scope_audit.py'),
}


S5138_MUTS = {
# ⚠⚠⚥⚠▣ **① 三态里「不可判」被折成「没破」**
    #   ⇒ ⇒ **「不可判 ≠ 零」这条纪律没了** ⇒ ⇒ 不可判的禁令全被报成清白
    'S5138_01_unjudgeable_becomes_intact_in_worst': (
        "    if UNJUDGEABLE in states:\n        return UNJUDGEABLE",
        "    if UNJUDGEABLE in states:\n        return INTACT",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **② 「破了」被折成「不可判」**
    #   ⇒ ⇒ **真被破的那条被藏进不可判里** ⇒ ⇒ 危害面报不出来
    'S5138_02_violated_becomes_unjudgeable_in_worst': (
        "    if VIOLATED in states:\n        return VIOLATED",
        "    if VIOLATED in states:\n        return UNJUDGEABLE",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 上界论证被删（存在 ≠ 新增的那一条）**
    #   ⇒ ⇒ **命中 > 0 也报「没破」** ⇒ ⇒ 假绿
    'S5138_03_absent_drops_the_existence_check': (
        "    if hits:\n        return (UNJUDGEABLE,",
        "    if False:\n        return (UNJUDGEABLE,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 基线类的上界论证被折成「不可判」**
    #   ⇒ ⇒ **命中 0 也不报「没破」** ⇒ ⇒ 可判面被无故收窄
    'S5138_04_baseline_zero_hits_becomes_unjudgeable': (
        "    if not hits:\n        return (INTACT,",
        "    if not hits:\n        return (UNJUDGEABLE,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 跨仓项被折成「没破」**
    #   ⇒ ⇒ **「读不到 ≠ 没破」这条纪律没了**
    'S5138_05_cross_repo_becomes_intact': (
        "    return (UNJUDGEABLE,\n            '⚠ 「%s」在本仓命中 %d 个%s ⇒ ⇒ 但**并进去的那个仓**本仓读不到 '",
        "    return (INTACT,\n            '⚠ 「%s」在本仓命中 %d 个%s ⇒ ⇒ 但**并进去的那个仓**本仓读不到 '",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 「不合并」的顶层键碰撞检查被删**
    #   ⇒ ⇒ **真的合并成一份也报不出来** ⇒ ⇒ 危害面漏报
    'S5138_06_pair_top_key_collision_check_removed': (
        "    if shared:\n        return (VIOLATED,",
        "    if False:\n        return (VIOLATED,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 「不合并」的记录串味检查被删**
    #   ⇒ ⇒ **串味式合并报不出来** ⇒ ⇒ 形状判据只剩一半
    'S5138_07_pair_record_smell_check_removed': (
        "            if isinstance(item, dict) and (set(item) & b_top):",
        "            if False:",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 「有一份读不到」被折成「没破」**
    #   ⇒ ⇒ **读不到 ≠ 没有 ⇒ 这条纪律被破坏**
    'S5138_08_pair_missing_file_becomes_intact': (
        "    if not a_paths or not b_paths:\n        return (UNJUDGEABLE,",
        "    if not a_paths or not b_paths:\n        return (INTACT,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ bet 上限读不到时被折成「没超」**
    #   ⇒ ⇒ **上限不明也报没超** ⇒ ⇒ 假绿
    'S5138_09_bet_cap_without_declared_cap_becomes_intact': (
        "    if cap is None:\n        return (UNJUDGEABLE,",
        "    if cap is None:\n        return (INTACT,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ bet 行数超上限时不判破**
    #   ⇒ ⇒ **上限被破了也报不出来** ⇒ ⇒ 危害面漏报
    'S5138_10_bet_rows_over_cap_not_violated': (
        "    if rows > cap:\n        return (VIOLATED,",
        "    if False:\n        return (VIOLATED,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 「生产脚本里有没有比过」用错口径**
    #   ⇒ ⇒ **测试里的夹具断言被算成闸** ⇒ ⇒ 假绿
    'S5138_11_script_gate_flag_uses_the_test_caliber': (
        "        'cap_enforced_in_scripts': bool(comps_scripts),",
        "        'cap_enforced_in_scripts': bool(comps_tests),",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 「测试里有没有比过」用错口径**
    #   ⇒ ⇒ **两个口径被折成一个** ⇒ ⇒ 「提到 ≠ 会判红」的分层没了
    'S5138_12_test_gate_flag_uses_the_script_caliber': (
        "        'cap_enforced_in_tests': bool(comps_tests),",
        "        'cap_enforced_in_tests': bool(comps_scripts),",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ AST 形状里「要和【一个数】比」这条要求被去掉**
    #   ⇒ ⇒ **提到就当有人守着** ⇒ ⇒ 假绿
    'S5138_13_ast_numeric_requirement_removed': (
        "            if not has_num:\n                continue",
        "            if False:\n                continue",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 桶判定顺序被换（仓内实物优先于授权 / 物理类）**
    #   ⇒ ⇒ **要人拍板的那一条被说成机器能判** ⇒ ⇒ 分类错位
    'S5138_14_bucket_precedence_swapped': (
        "    if any(m in full for m in BUCKET_C_MARKERS):\n        bucket = BUCKET_HUMAN\n    elif keys:",
        "    if keys:\n        bucket = BUCKET_REPO\n    elif any(m in full for m in BUCKET_C_MARKERS):\n        bucket = BUCKET_HUMAN\n    elif False:",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 桶 B 被折成桶 A**
    #   ⇒ ⇒ **机器级状态被说成仓内可判** ⇒ ⇒ 「本来就拦不了」那一面消失
    'S5138_15_machine_bucket_becomes_repo_bucket': (
        "    elif any(m in full for m in BUCKET_B_MARKERS):\n        bucket = BUCKET_MACHINE",
        "    elif any(m in full for m in BUCKET_B_MARKERS):\n        bucket = BUCKET_REPO",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 否定项的切分被去掉**
    #   ⇒ ⇒ **一行里五个否定项被当成一个** ⇒ ⇒ 「一行五词」那条看不出轻重
    'S5138_16_conjunct_split_removed': (
        "    parts = [p.strip() for p in CONJUNCT_SPLIT_RE.split(name) if p.strip()]",
        "    parts = [name]",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 行状态被折成「任一项能判就算整行能判」**
    #   ⇒ ⇒ **不可判的否定项被吞掉** ⇒ ⇒ 假绿
    'S5138_17_row_state_becomes_any_intact': (
        "    state = _worst([c['state'] for c in conjuncts])",
        "    state = INTACT if any(c['state'] == INTACT for c in conjuncts) else _worst([c['state'] for c in conjuncts])",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 「堵在哪」这个分类被抹平**
    #   ⇒ ⇒ **缺基线 / 跨仓 / 人拍板分不出来** ⇒ ⇒ 缺口面的子类全丢
    'S5138_18_reason_class_flattened': (
        "    klass = _worst_class([c['klass'] for c in conjuncts])",
        "    klass = 'no_caliber'",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 缺口面把「提到」当成「有人拦」**
    #   ⇒ ⇒ **只要文件里出现过那个键就算有闸** ⇒ ⇒ 假绿
    'S5138_19_gap_counts_mention_as_enforcement': (
        "    unenforced = [r for r in intact if not r['compared_in_scripts']]",
        "    unenforced = [r for r in intact if not r['mentioned_by']]",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 否定项级的缺口面条件被反转**
    #   ⇒ ⇒ **有人拦的反而被报成没人拦** ⇒ ⇒ 缺口面反着报
    'S5138_20_unenforced_conjunct_condition_inverted': (
        "        if c['state'] == INTACT and not r['compared_in_scripts']]",
        "        if c['state'] == INTACT and r['compared_in_scripts']]",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 「缺基线卡住」这个子类被换掉**
    #   ⇒ ⇒ **缺基线的与没口径的混成一类** ⇒ ⇒ 处置建议跟着错
    'S5138_21_blocked_on_baseline_class_changed': (
        "    blocked = [r for r in unjudge if r['reason_class'] == 'missing_baseline']",
        "    blocked = [r for r in unjudge if r['reason_class'] == 'no_caliber']",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 负向指标被恒判成「能判」**
    #   ⇒ ⇒ **五条都说能判** ⇒ ⇒ 「不可判 ≠ 零」这条纪律没了
    'S5138_22_negative_metric_always_judgeable': (
        "                          'judgeable': state != UNJUDGEABLE,",
        "                          'judgeable': True,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 负向指标的不可判被折成「没破」**
    #   ⇒ ⇒ **不可判的那几条读起来像零** ⇒ ⇒ 假绿
    'S5138_23_negative_metric_unjudgeable_becomes_intact': (
        "                          'state': state, 'reason': why})",
        "                          'state': INTACT if state == UNJUDGEABLE else state,\n                          'reason': why})",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ §7 的负向指标块恒判成「找到了」**
    #   ⇒ ⇒ **读不到也报找到** ⇒ ⇒ 假绿
    'S5138_24_negative_block_always_found': (
        "        'block_found': plan_state.get('negative_block_found'),",
        "        'block_found': True,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉕ 词表外的否定项被折成「没破」**
    #   ⇒ ⇒ **没有口径的那部分被报成清白** ⇒ ⇒ 假绿
    'S5138_25_conjunct_without_key_becomes_intact': (
        "                'text': part, 'keys': [], 'state': UNJUDGEABLE,",
        "                'text': part, 'keys': [], 'state': INTACT,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉖ 「读到」被恒判成真**
    #   ⇒ ⇒ **方案文档读不到也报读到了** ⇒ ⇒ 假读数比不报更坏
    'S5138_26_readable_always_true': (
        "        'readable': bool(text),",
        "        'readable': True,",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉗ 三态结论被折成两态**
    #   ⇒ ⇒ **有不可判的也报「全清」** ⇒ ⇒ 结论面假绿
    'S5138_27_verdict_collapses_to_two_states': (
        "    if violated:\n        out['verdict'] = 'VIOLATED'\n    elif unjudge:",
        "    if violated:\n        out['verdict'] = 'VIOLATED'\n    elif False:",
        'scripts/self_limit_audit.py'),
    # ⚠⚠⚥⚠▣ **㉘ 「没破」把不可判的也算进去**
    #   ⇒ ⇒ **危害面被稀释** ⇒ ⇒ 15 条不可判被报成清白
    'S5138_28_intact_counts_unjudgeable_rows': (
        "    intact = [r for r in rows if r['state'] == INTACT]",
        "    intact = [r for r in rows if r['state'] != VIOLATED]",
        'scripts/self_limit_audit.py'),
}


S5139_MUTS = {
# ⚠⚠⚥⚠▣ **① 「方案文档读不到」被折成「没有待核项」**
    #   ⇒ ⇒ **不可判 ≠ 没有洞** 这条纪律没了
    'S5139_01_unreadable_plan_becomes_no_pending_items': (
        "    if not text:\n        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有待核项**'",
        "    if not text:\n        out['detail'] = '⚠ **没有待核项**'",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **② 待核段读不到被当成「找到了」**
    #   ⇒ ⇒ **形状变了也不报** ⇒ ⇒ 清单悄悄变成空的
    'S5139_02_missing_pending_block_is_treated_as_found': (
        "    if not pending['block_found']:",
        "    if False:",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 条目的分隔符被换**
    #   ⇒ ⇒ **切法一变 ⇒ ⇒ 条数全错** ⇒ ⇒ 规模面直接塌
    'S5139_03_item_separator_changed': (
        "    out['items'] = [p.strip() for p in m.group(1).split(ITEM_SEPARATOR)",
        "    out['items'] = [p.strip() for p in m.group(1).split('，')",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 待核段本身没被排除出搜索面**
    #   ⇒ ⇒ **每一条都「命中自己」** ⇒ ⇒ 依赖面全是假命中
    'S5139_04_pending_block_not_excluded_from_search': (
        "    return text[:m.start()] + text[m.end():]",
        "    return text",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 强指纹不再被收集**
    #   ⇒ ⇒ **全部落成【不可判】** ⇒ ⇒ 可判面归零（⚠ 看着像「没毛病」）
    'S5139_05_strong_targets_never_collected': (
        "        if value and value not in out:\n            out.append(value)\n    return out\n\n\ndef extract_weak",
        "        if False:\n            out.append(value)\n    return out\n\n\ndef extract_weak",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 弱指纹不再被收集**
    #   ⇒ ⇒ **共现窗口永远不成立** ⇒ ⇒ 依赖面归零
    'S5139_06_weak_targets_never_collected': (
        "        value = m.group(0).strip()\n        if value and value not in out:\n            out.append(value)",
        "        value = m.group(0).strip()\n        if False:\n            out.append(value)",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 路径里的 `:行号` 不再被剥掉**
    #   ⇒ ⇒ **`docs/x.md:10` 在仓里找不到** ⇒ ⇒ 桶 A 的实证失效
    'S5139_07_line_number_suffix_not_stripped': (
        "    v = re.sub(r':\\d+$', '', v)",
        "    v = v",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 桶 A 的【实证】被删**
    #   ⇒ ⇒ **桶 A 变成没人给的口头分类** ⇒ ⇒ 假绿
    'S5139_08_repo_bucket_evidence_check_removed': (
        "    if any(r in (repo_files or []) for r in rels):\n        buckets.append('A_repo_judgeable')",
        "    if False:\n        buckets.append('A_repo_judgeable')",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 桶 F（未定位的仓外路径）永不报**
    #   ⇒ ⇒ **有些待核项连「桶」都没有** ⇒ ⇒ 「不知道就不分」
    'S5139_09_unlocated_bucket_never_reported': (
        "    if strong and not buckets:",
        "    if False:",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 桶 E（连核什么都定位不到）永不报**
    #   ⇒ ⇒ **「永远待核」的那一条被藏起来**
    'S5139_10_no_target_bucket_never_reported': (
        "    if not strong and not extract_weak(item_text):\n        buckets.append('E_no_target')",
        "    if False:\n        buckets.append('E_no_target')",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 诚实限定词恒为空**
    #   ⇒ ⇒ **每处引用都被说成「那处没有诚实限定」** ⇒ ⇒ 危害面虚高
    'S5139_11_caveats_always_empty': (
        "            'caveats': [c for c in CAVEAT_TERMS if c in line],",
        "            'caveats': [],",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 共现不再要求「同一行有那个数」**
    #   ⇒ ⇒ **只要提到那个对象就算依赖** ⇒ ⇒ 依赖面虚高
    'S5139_12_co_occurrence_drops_the_number_requirement': (
        "        if not any(w in line for w in weak):\n            continue",
        "        if False:\n            continue",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑬ 共现不再要求那个数**
    #   ⇒ ⇒ **「提到对象」被当成「在用它的数」** ⇒ ⇒ 假命中
    'S5139_13_dependency_drops_the_number_entirely': (
        "        co = find_co_occurrences(surfaces, strong, weak)",
        "        co = find_co_occurrences(surfaces, strong, [])",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 测试夹具被算成生产脚本**
    #   ⇒ ⇒ **夹具里的提及被说成「有机器在核」** ⇒ ⇒ 缺口面被洗白
    'S5139_14_test_fixtures_counted_as_production_scripts': (
        "        mentioned_scripts = [f for f in mentioned if f.startswith('scripts/')]",
        "        mentioned_scripts = list(mentioned)",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 测试里的提及被抹掉**
    #   ⇒ ⇒ **「只有夹具提到」这件事看不见了** ⇒ ⇒ 缺口面被洗白
    'S5139_15_test_mentions_erased': (
        "        mentioned_tests = [f for f in mentioned if f.startswith('tests/')]",
        "        mentioned_tests = []",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 依赖被折成「没被引用」**
    #   ⇒ ⇒ **危害面归零** ⇒ ⇒ 看着像「没有待核的数在被用」
    'S5139_16_dependent_becomes_unreferenced': (
        "        elif co:\n            state = DEPENDENT",
        "        elif False:\n            state = DEPENDENT",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ 「没有诚实限定」的条件被反转**
    #   ⇒ ⇒ **带了限定的反被说成没带** ⇒ ⇒ 危害面指错人
    'S5139_17_without_caveat_condition_inverted': (
        "    without_caveat = [i for i in dependent\n                      if any(not c['caveats'] for c in i['co_occurrences'])]",
        "    without_caveat = [i for i in dependent\n                      if any(c['caveats'] for c in i['co_occurrences'])]",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 缺口面的口径放宽成「整个判据源码」**
    #   ⇒ ⇒ **测试里的提及也被算成「有人在核」** ⇒ ⇒ 缺口面缩小
    'S5139_18_gap_caliber_widened_to_whole_code_surface': (
        "    unwatched = [i for i in unreferenced\n                 if code_readable and not i['mentioned_in_scripts']]",
        "    unwatched = [i for i in unreferenced\n                 if code_readable and not i['mentioned_in_code']]",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 判据源码面被恒判成可读**
    #   ⇒ ⇒ **读不到源码时也报「0 条没人管」** ⇒ ⇒ 假读数比不报更坏
    'S5139_19_code_surface_always_readable': (
        "    code_readable = code_texts is not None",
        "    code_readable = True",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **⑳ 结论面的「有依赖」分支被删**
    #   ⇒ ⇒ **有依赖也报成「部分不可判」** ⇒ ⇒ 结论面失真
    'S5139_20_verdict_dependency_branch_removed': (
        "    if dependent:\n        out['verdict'] = 'DEPENDENT_FOUND'",
        "    if False:\n        out['verdict'] = 'DEPENDENT_FOUND'",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉑ 可判数把不可判的也算进去**
    #   ⇒ ⇒ **「不可判 ≠ 零」在规模面被抹平**
    'S5139_21_judgeable_count_includes_unjudgeable': (
        "        'judgeable': len(dependent) + len(unreferenced),",
        "        'judgeable': len(items),",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉒ 危害面数被换成总条数**
    #   ⇒ ⇒ **「有几条被当事实用」被说成「有几条待核项」** ⇒ ⇒ 两面混淆
    'S5139_22_harm_count_becomes_total_items': (
        "        'dependent': len(dependent),",
        "        'dependent': len(items),",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉓ 危害面不点名**
    #   ⇒ ⇒ **光给数不点名 ⇒ ⇒ 处置时不知道该看哪几行**
    'S5139_23_harm_rows_erased': (
        "        'rows': [i['index'] for i in dependent],",
        "        'rows': [],",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉔ 桶计数被换成「出现过就算一次」**
    #   ⇒ ⇒ **桶计数与逐条口径分叉** ⇒ ⇒ 两处数对不上
    'S5139_24_bucket_counts_become_flags': (
        "            buckets[b] = buckets.get(b, 0) + 1",
        "            buckets[b] = 1",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉕ 待核段被恒判成「找到了」**
    #   ⇒ ⇒ **形状变了也不报** ⇒ ⇒ 清单悄悄变成空的
    'S5139_25_block_found_always_true': (
        "    out['block_found'] = True",
        "    out['block_found'] = False",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉖ 分隔符被换成一个不是分隔符的东西**
    #   ⇒ ⇒ **切法变了 ⇒ ⇒ 条数全错**
    'S5139_26_item_separator_constant_changed': (
        "ITEM_SEPARATOR = '；'",
        "ITEM_SEPARATOR = '，'",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉗ 「自陈不可读」那个桶的词表被清空**
    #   ⇒ ⇒ **自陈不可读的那一条被说成普通项** ⇒ ⇒ 危害面失真
    'S5139_28_self_unreadable_keywords_cleared': (
        "    'D_self_unreadable': ('不可读', '不可判', '无法', '读不到'),",
        "    'D_self_unreadable': (),",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉘ launchd label 不再算强指纹**
    #   ⇒ ⇒ **机器上真实存在的那个名字被降级成弱指纹** ⇒ ⇒ 依赖面漏报
    'S5139_29_launchd_label_not_a_strong_target': (
        "    r'`([^`]+)`|\\b([0-9a-f]{10,})\\b|\\b(com\\.[A-Za-z0-9_.\\-]+)')",
        "    r'`([^`]+)`|\\b([0-9a-f]{10,})\\b')",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉚ 本审计自己那一节没被剔出声明面**
    #   ⇒ ⇒ **报告自己的引文被算成「有人在当事实用」** ⇒ ⇒ 读数随本节写法变
    'S5139_30_self_reference_section_not_excluded': (
        "    return base.replace(section, '', 1)",
        "    return base",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉛ 剔的范围被放宽**
    #   ⇒ ⇒ **别的节的引用被一起剔掉** ⇒ ⇒ 依赖面漏报
    'S5139_31_self_reference_carve_out_widened': (
        "    start_pat = r'^###\\s+' + re.escape(SELF_SECTION_NUM) + r'\\b'",
        "    start_pat = r'^###\\s+'",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉜ 代码面的共现不按【生产脚本 / 测试夹具】分开**
    #   ⇒ ⇒ **夹具抄下的原句被算成「有人在核」** ⇒ ⇒ 那个数被自己撑起来
    'S5139_32_code_co_occurrences_not_split': (
        "        code_co_scripts = [c for c in code_co\n"
        "                           if c['locator'].startswith('scripts/')]",
        "        code_co_scripts = list(code_co)",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉝ 「在核面」恒报零**
    #   ⇒ ⇒ **一个真的在核的也看不出来** ⇒ ⇒ 那个 0 变成「恒零」（⚠ 假绿）
    'S5139_33_watched_by_number_always_zero': (
        "    watched = [i for i in items if i['code_co_occurrences_scripts']]",
        "    watched = []",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉞ 读不到源码时行号清单报成空清单**
    #   ⇒ ⇒ **`[]` 会被读成「一条都没有」** ⇒ ⇒ **不可判被折成零** ⇒ ⇒ 假绿
    'S5139_34_gap_rows_reported_as_empty_when_unreadable': (
        "        'rows': ([i['index'] for i in unwatched]\n"
        "                 if code_readable else None),",
        "        'rows': [i['index'] for i in unwatched],",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㉟ 在核面的行号清单报成空清单**
    #   ⇒ ⇒ **同款**：⚠ 不可判被折成零
    'S5139_35_watched_rows_reported_as_empty_when_unreadable': (
        "        'watched_by_number_rows': ([i['index'] for i in watched]\n"
        "                             if code_readable else None),",
        "        'watched_by_number_rows': [i['index'] for i in watched],",
        'scripts/pending_item_audit.py'),
    # ⚠⚠⚥⚠▣ **㊱ 摘要里的占位符错位**
    #   ⇒ ⇒ **「判据源码面0」**（⚠ 那是「在核面」的数）⇒ ⇒ **两个数对调了位置**
    #   ⇒ ⇒ **结构化字段全对，⚠ 人读的那一句却是错的** ⇒ ⇒ **假绿**
    'S5139_36_detail_summary_placeholders_swapped': (
        "           (str(len(unwatched)) if code_readable else '不可判'),\n"
        "           '可读' if code_readable else '**读不到 ⇒ 不可判**',\n"
        "           (str(len(watched)) if code_readable else '不可判')))",
        "           (str(len(unwatched)) if code_readable else '不可判'),\n"
        "           (str(len(watched)) if code_readable else '不可判'),\n"
        "           '可读' if code_readable else '**读不到 ⇒ 不可判**'))",
        'scripts/pending_item_audit.py'),
}

S5140_MUTS = {
# ⚠⚠⚥⚠▣ **① §11 读不到被当成「找到了」**
#   ⇒ ⇒ **不可判被折成「有索引」** ⇒ ⇒ **那 0 行会被当成「真的没有」**
    'S5140_01_index_section_always_found': (
        "out['index'] = {'section_found': bool(section), 'rows_total': 0}",
        "out['index'] = {'section_found': True, 'rows_total': 0}",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **② 表头被当成数据行**
#   ⇒ ⇒ **每读一次表，就多一行假数据**
    'S5140_02_header_row_counted_as_data': (
        "    if rows and rows[0]['conclusion'] == TABLE_HEADER_CELL:\n        rows = rows[1:]",
        "    if rows:\n        rows = rows[1:]",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **③ 行号后缀不被洗掉**
#   ⇒ ⇒ **`scripts/x.py:12` 找不着** ⇒ ⇒ **可达面塌成空**
    'S5140_03_line_suffix_not_stripped': (
        "LINE_SUFFIX_RE = re.compile(r'[:：]\\d[\\d\\-–]*(?:[/,]\\d[\\d\\-–]*)*$')",
        "LINE_SUFFIX_RE = re.compile(r'$^')",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **④ 尾斜杠目录被洗成光杆名**
#   ⇒ ⇒ **一条指向目录的引用被丢掉** ⇒ ⇒ **可达面漏报**
    'S5140_04_directory_shape_checked_after_strip': (
        "    if ('/' not in c) and not c.endswith(KNOWN_EXTS):",
        "    if ('/' not in c.rstrip('/')) and not c.endswith(KNOWN_EXTS):",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 带参数的那一条被当成一个路径**
#   ⇒ ⇒ **`scripts/x.py --mode liveness` 找不着** ⇒ ⇒ **被误报成「落空」**
    'S5140_05_command_with_flags_treated_as_one_path': (
        "    if ' ' in t or '\\t' in t:",
        "    if False:",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 机器上的路径被当成本仓路径**
#   ⇒ ⇒ **`~/.config/…` 被算成「首段同名 ⇒ 落空」** ⇒ ⇒ **假阳性**
    'S5140_06_machine_path_not_recognized': (
        "    if t.startswith(('~', '/')):",
        "    if False:",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ 模式被当成可解析的路径**
#   ⇒ ⇒ **`tests/unit/x_*.py` 变成「打不开」** ⇒ ⇒ **模式不是路径**
    'S5140_07_glob_treated_as_resolvable': (
        "    if '*' in t:",
        "    if False:",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ 存在性判定被抹掉**
#   ⇒ ⇒ **所有路径都变成「打不开」** ⇒ ⇒ **危害面被撑爆**
    'S5140_08_existence_check_removed': (
        "                if p in files or p in dirs:",
        "                if False:",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 首段判据被放宽**
#   ⇒ ⇒ **别的仓的路径全被算成「看着像本仓却打不开」** ⇒ ⇒ **假阳性**
    'S5140_09_top_level_check_widened': (
        "                elif p.split('/')[0] in top:",
        "                elif True:",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 节号不再校验存不存在**
#   ⇒ ⇒ **指向幽灵号的行也算「指路」** ⇒ ⇒ **连线面被洗绿**
    'S5140_10_section_pointer_existence_not_checked': (
        "                                   + SECTION_REF_RE.findall(src))\n                       if x in heads})",
        "                                   + SECTION_REF_RE.findall(src))\n                       if True})",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 标题的号后面要求有空白**
#   ⇒ ⇒ **光杆标题 `## 6.` 的号丢了** ⇒ ⇒ **指向它的引用变成落空**
    'S5140_11_bare_heading_number_dropped': (
        "HEADING_NUM_RE = re.compile(r'^#{2,4}\\s*(\\d+(?:\\.\\d+)*)', re.M)",
        "HEADING_NUM_RE = re.compile(r'^#{2,4}\\s*(\\d+(?:\\.\\d+)*)\\s', re.M)",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 危害面恒为零**
#   ⇒ ⇒ **「一个都打不开」被报成「零」** ⇒ ⇒ **假绿**
    'S5140_12_harm_face_always_zero': (
        "    harm = [r for r in per_row if r['unreachable']]",
        "    harm = []",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 危害面被报成总行数**
#   ⇒ ⇒ **规模面被折进危害面** ⇒ ⇒ **两个面不许折成一个数**
    'S5140_13_harm_count_becomes_total_rows': (
        "        'unreachable_rows': len(harm),",
        "        'unreachable_rows': len(per_row),",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ 可达面被报成「有路径指路」**
#   ⇒ ⇒ **「本仓打得开」被换成「有个路径形状」** ⇒ ⇒ **覆盖面被吹大**
    'S5140_14_reachable_count_becomes_path_count': (
        "        'rows_with_reachable': len(with_reach),",
        "        'rows_with_reachable': len(with_path),",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 不可判面恒为零**
#   ⇒ ⇒ **「本仓复核不了」被报成「零」** ⇒ ⇒ **不可判 ≠ 零**
    'S5140_15_unjudgeable_face_always_zero': (
        "    off_repo = [r for r in per_row\n                if not r['reachable'] and not r['unreachable']\n                and (r['foreign'] or r['machine'])]",
        "    off_repo = []",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 连线面恒为零**
#   ⇒ ⇒ **「按号找节落空」被报成「零」** ⇒ ⇒ **假绿**
    'S5140_16_links_face_always_zero': (
        "    no_section = [r for r in per_row if not r['section_pointers']]",
        "    no_section = []",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 摘要里的占位符错位**
#   ⇒ ⇒ **结构化字段全对，⚠ 人读那一句是错的** ⇒ ⇒ **假绿**
    'S5140_17_detail_summary_placeholders_swapped': (
        "           len(with_reach), len(harm), len(off_repo), len(no_locator)))",
        "           len(harm), len(with_reach), len(off_repo), len(no_locator)))",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑱ 「部分可达」被折进「打不开」**
#   ⇒ ⇒ **两问被折成一问** ⇒ ⇒ **那几行的真相没了**
    'S5140_18_partially_reachable_erased': (
        "    partial = [r for r in harm if r['reachable']]",
        "    partial = []",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ §11 那一节越界吃下一节**
#   ⇒ ⇒ **别的节的表格行被算进索引** ⇒ ⇒ **行数与落空数全错**
    'S5140_19_index_section_runs_into_the_next_one': (
        "    m = re.search(r'^##\\s', rest, re.M)\n    return rest[:m.start()] if m else rest",
        "    return rest",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ 结论面不看危害面**
#   ⇒ ⇒ **有落空也报「全部可追溯」** ⇒ ⇒ **假绿**
    'S5140_20_verdict_ignores_the_harm_face': (
        "    if harm:\n        out['verdict'] = 'UNREACHABLE_FOUND'",
        "    if False:\n        out['verdict'] = 'UNREACHABLE_FOUND'",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 逐行状态被拍死**
#   ⇒ ⇒ **每一行都报「可达」** ⇒ ⇒ **状态面全错**
    'S5140_21_row_state_hardcoded': (
        "        if reachable:\n            state = 'REACHABLE'",
        "        if True:\n            state = 'REACHABLE'",
        'scripts/evidence_index_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ 「两样都没有」恒为零**
#   ⇒ ⇒ **那些纯叙述的行被抹掉** ⇒ ⇒ **机器指不到的被报成零**
    'S5140_22_neither_face_always_zero': (
        "    neither = [r for r in per_row if not r['section_pointers'] and not _has_path(r)]",
        "    neither = []",
        'scripts/evidence_index_audit.py'),
}


S5141_MUTS = {
# ⚠⚠⚥⚠▣ **① §3.1 读不到被当成「找到了」**
#   ⇒ ⇒ **不可判被折成「一条不变量都没有」** ⇒ ⇒ **那个 0 会被当成「真的没有」**
    'S5141_01_section_missing_treated_as_found': (
        "    if not invariants:",
        "    if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **② 待点头那条的正文吃掉了后面的条目**
#   ⇒ ⇒ **别的条目的锚点混进来** ⇒ ⇒ **锚点多重** ⇒ ⇒ **假不可判**
    'S5141_02_pending_body_bleeds_into_later_items': (
        "                    'body': tail, 'pending': True})",
        "                    'body': body[pend.end():], 'pending': True})",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **③ 「不只读」被当成「只读」**
#   ⇒ ⇒ **声明面多了一条没声明只读的工具** ⇒ ⇒ **那个数是【假的】**
    'S5141_03_negated_readonly_accepted': (
        "            ok = ('只读' in row) and not NEGATION_RE.search(row)",
        "            ok = ('只读' in row)",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **④ 严格口径被放宽成宽松**
#   ⇒ ⇒ **「独立 token」这个口径就没了** ⇒ ⇒ **差出来的那些看不出来**
    'S5141_04_strict_marker_widened': (
        "            ok = bool(READONLY_MARK_RE.search(row))",
        "            ok = ('只读' in row) and not NEGATION_RE.search(row)",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 并集退化成严格集**
#   ⇒ ⇒ **声明面漏掉的那些根本没扫** ⇒ ⇒ **那个数就是【下界】⇒ ⇒ 而文档没这么说**
    'S5141_05_union_degrades_to_strict': (
        "    declared = list(strict_list)\n    for rel in loose_list:\n        if rel not in declared:\n            declared.append(rel)",
        "    declared = list(strict_list)",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 自指剔除被去掉**
#   ⇒ ⇒ **「登记本判据进 AGENTS.md」这件事本身会改变读数** ⇒ ⇒ **那不是读数**
    'S5141_06_self_exclusion_removed': (
        "            if os.path.basename(rel) == SELF_BASENAME:\n                continue",
        "            if False:\n                continue",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ `.replace` 的签名判定放宽**
#   ⇒ ⇒ **`str.replace`（2 个位置参数）被当成写** ⇒ ⇒ **文本操作全变写能力**
    'S5141_07_replace_signature_widened': (
        "            elif f.attr == 'replace' and len(node.args) == 1:",
        "            elif f.attr == 'replace' and len(node.args) >= 1:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ `.replace` 的签名判定收窄**
#   ⇒ ⇒ **`Path.replace`（1 个位置参数）不再是写** ⇒ ⇒ **真写能力漏掉**
    'S5141_08_replace_signature_narrowed': (
        "            elif f.attr == 'replace' and len(node.args) == 1:",
        "            elif f.attr == 'replace' and len(node.args) == 2:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 临时目录不传递**
#   ⇒ ⇒ **副本被当成业务状态** ⇒ ⇒ **形态当危害** ⇒ ⇒ **假红**
    'S5141_09_temp_not_propagated': (
        "            if _base_names(value) & temps:\n                temps.add(name)\n                changed = True",
        "            if False:\n                temps.add(name)\n                changed = True",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 临时名收不到（⚠ `ast.walk(call)` 看不到父节点的 Assign）**
#   ⇒ ⇒ **直接由 tempfile 造出来的名字也认不出** ⇒ ⇒ **副本又变业务状态**
    'S5141_10_direct_temp_names_not_collected': (
        "                if isinstance(tgt, ast.Name) and isinstance(node.value, ast.Call) \\\n                        and _is_temp_call(node.value):\n                    direct.add(tgt.id)",
        "                if False:\n                    direct.add(tgt.id)",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 复制类的写目标取错（⚠ 来源当成目的地）**
#   ⇒ ⇒ **副本被当成业务状态** ⇒ ⇒ **假红**
    'S5141_11_copy_target_is_the_source': (
        "                if f.attr in ('copy', 'copy2', 'copyfile', 'copytree', 'move'):\n                    target = node.args[1] if len(node.args) >= 2 else base\n                else:\n                    target = node.args[0] if node.args else base",
        "                target = node.args[0] if node.args else base",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 业务状态与副本不分**
#   ⇒ ⇒ **形态当危害** ⇒ ⇒ **声明里写着的纪律被当成破**
    'S5141_12_temporary_collapsed_into_business': (
        "        kind = 'TEMPORARY' if (names & temps) else 'BUSINESS'",
        "        kind = 'BUSINESS'",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 开放模式判定漏掉 `a`**
#   ⇒ ⇒ **追加写不算写** ⇒ ⇒ **真写能力漏掉**
    'S5141_13_append_mode_ignored': (
        "    if any(c in mode for c in ('w', 'a', 'x', '+')):",
        "    if any(c in mode for c in ('w', 'x', '+')):",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ `open(mode=…)` 的关键字写法不看**
#   ⇒ ⇒ **另一种写法的写能力漏掉**
    'S5141_14_keyword_mode_ignored': (
        "    for kw in node.keywords:\n        if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):\n            mode = kw.value.value",
        "    for kw in node.keywords:\n        if False:\n            mode = kw.value.value",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 越域域名单被写死**
#   ⇒ ⇒ **口径不跟着文件走** ⇒ ⇒ **换个域名单就判错**
    'S5141_15_out_of_scope_domains_hardcoded': (
        "    out_of_scope = [d for d in (coverage.get('out_of_scope_domains') or [])\n                    if isinstance(d, str)]",
        "    out_of_scope = ['work_lab']",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 缺「采集授权」字段被折成「没破」**
#   ⇒ ⇒ **不可判被折成 INTACT** ⇒ ⇒ **假绿**
    'S5141_16_missing_authorization_collapsed_to_intact': (
        "    if missing:\n        return _verdict(UNJUDGEABLE, BUCKET_REPO,\n                        '⚠ %d 条记录没有把「登记态」与「采集授权」分成两个字段 ⇒ ⇒ 不可判'",
        "    if False:\n        return _verdict(UNJUDGEABLE, BUCKET_REPO,\n                        '⚠ %d 条记录没有把「登记态」与「采集授权」分成两个字段 ⇒ ⇒ 不可判'",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 两份台账的合并检查去掉**
#   ⇒ ⇒ **「合成一份」那条不变量没人看** ⇒ ⇒ **假绿**
    'S5141_17_merged_ledger_check_removed': (
        "    if merged:",
        "    if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑱ 锚点只搜正文不搜标题**
#   ⇒ ⇒ **锚点写在标题里的那条认不出来** ⇒ ⇒ **假不可判**
    'S5141_18_anchor_searched_in_body_only': (
        "        haystack = inv['title'] + '\\n' + inv['body']",
        "        haystack = inv['body']",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ 锚点失配被折成「守住」**
#   ⇒ ⇒ **判据失配 ⇒ ⇒ 报「没问题」** ⇒ ⇒ **假绿**（⚠ 最坏的一种）
    'S5141_19_anchor_miss_collapsed_to_intact': (
        "        if not matched:\n            v = _verdict(UNJUDGEABLE, BUCKET_REPO,",
        "        if not matched:\n            v = _verdict(INTACT, BUCKET_REPO,",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ 锚点多重那条分支不可达**
#   ⇒ ⇒ **认不出是哪条 ⇒ ⇒ 硬选第一条** ⇒ ⇒ **判错**
    'S5141_20_multiple_anchor_branch_unreachable': (
        "        elif len(matched) > 1:",
        "        elif len(matched) > 99:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 判定面不算「不可判」**
#   ⇒ ⇒ **不可判被折成零** ⇒ ⇒ **假绿**
    'S5141_21_unjudgeable_not_counted': (
        "    unjudge = [r for r in rows if r['state'] == UNJUDGEABLE]",
        "    unjudge = []",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ 危害面与规模面折成一个**
#   ⇒ ⇒ **形态当危害**（⚠ 推广规则第三百零二号）⇒ ⇒ **两个数不许折**的纪律破
    'S5141_22_harm_face_collapses_into_scale': (
        "        'business_write_sites': sum(len(r['business_writes']) for r in cap_rows),",
        "        'business_write_sites': sum(len(r['temporary_writes']) for r in cap_rows),",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉓ 跨仓那条被算成仓内可判**
#   ⇒ ⇒ **本仓判不了的被算成判得了** ⇒ ⇒ **假绿**
    'S5141_23_cross_repo_bucket_widened': (
        "    return _verdict(UNJUDGEABLE, BUCKET_CROSS,",
        "    return _verdict(UNJUDGEABLE, BUCKET_REPO,",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉔ verdict 不看危害面**
#   ⇒ ⇒ **破了也报「没破」** ⇒ ⇒ **假绿**
    'S5141_24_verdict_ignores_the_harm_face': (
        "    if violated:\n        out['verdict'] = 'VIOLATED'",
        "    if False:\n        out['verdict'] = 'VIOLATED'",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉕ 「本仓会写 port-registry」那条检查去掉**
#   ⇒ ⇒ **并入了没人看** ⇒ ⇒ **假绿**
    'S5141_25_port_registry_writer_check_removed': (
        "    if writers:",
        "    if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉖ 「只引用不内嵌」那条关系检查去掉**
#   ⇒ ⇒ **并入了没人看** ⇒ ⇒ **假绿**
    'S5141_26_reference_only_relationship_check_removed': (
        "        if rel != 'reference-only':",
        "        if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉗ 「本仓没有 home-agent 副本」那条检查去掉**
#   ⇒ ⇒ **两仓被并成一份没人看** ⇒ ⇒ **假绿**
    'S5141_27_home_agent_vendoring_check_removed': (
        "    if vendored:",
        "    if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉘ 家庭域记录的寻址锚点检查去掉**
#   ⇒ ⇒ **分不出「登记」与「内嵌」也没人看** ⇒ ⇒ **假绿**
    'S5141_28_addressing_anchor_check_removed': (
        "    if missing:\n        return _verdict(UNJUDGEABLE, BUCKET_REPO,\n                        '⚠ %d 条家庭域记录没有寻址锚点",
        "    if False:\n        return _verdict(UNJUDGEABLE, BUCKET_REPO,\n                        '⚠ %d 条家庭域记录没有寻址锚点",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉙ 端口索引自己的「不复制」声明检查去掉**
#   ⇒ ⇒ **声明面没了没人看** ⇒ ⇒ **假绿**
    'S5141_29_scope_note_check_removed': (
        "    if not any(w in note for w in ('不覆盖', '不复制', '不替代')):",
        "    if False:",
        'scripts/invariant_audit.py'),
# ⚠⚠⚥⚠▣ **㉚ 摘要里的两个数对调**
#   ⇒ ⇒ **结构化字段对、⚠ 摘要对** ⇒ ⇒ **摘要那一行骗人**（⚠ §5.139 同款坑）
    'S5141_30_summary_numbers_swapped': (
        "           out['write_capability']['business_write_sites'],\n           out['write_capability']['temporary_write_sites']))",
        "           out['write_capability']['temporary_write_sites'],\n           out['write_capability']['business_write_sites']))",
        'scripts/invariant_audit.py'),
}



S5142_MUTS = {
# ⚠⚠⚥⚠▣ **① 协议那节的结束锚匹配到起点** ⇒ ⇒ **切出空段** ⇒ ⇒ 词表读成「没有」
    'S5142_01_slicer_end_anchor_matches_the_start': (
        "        r'^##\\s+(?!%s\\.)[0-9]+\\.' % re.escape(number))",
        "        r'^##\\s+%s\\.' % re.escape(number))",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **② 分级表的行过滤被去掉** ⇒ ⇒ 抽出来的不是分级表 ⇒ ⇒ 词表是垃圾
    'S5142_02_taxonomy_row_filter_dropped': (
        "        if not TAXONOMY_ROW_RE.match(line):\n            continue",
        "        if False:\n            continue",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **③ 放行与拒收读反** ⇒ ⇒ 拒收类变成放行类 ⇒ ⇒ 红线判定整个倒过来
    'S5142_03_allow_and_refuse_words_swapped': (
        "        if STRATEGY_REFUSE in strategy:\n            forbidden.append(name)",
        "        if STRATEGY_ALLOW in strategy:\n            forbidden.append(name)",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **④ 必填键判定失效** ⇒ ⇒ 锚点立不住 ⇒ ⇒ 判据说「没有站点」
    'S5142_04_required_marker_ignored': (
        "        if REQUIRED_MARK in comment and key not in required:",
        "        if False and key not in required:",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 锚点用了被审的那个键** ⇒ ⇒ **判据自证** ⇒ ⇒ 构造上就循环了
    'S5142_05_anchor_is_the_audited_key': (
        "    required = [k for k in envelope['required'] if k != CLASS_KEY]\n"
        "    anchor = required[0] if required else None",
        "    required = [k for k in envelope['required']]\n"
        "    anchor = CLASS_KEY if CLASS_KEY in envelope['required'] else None",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 信封形状判定放宽** ⇒ ⇒ 「长得像信封」的东西混进来 ⇒ ⇒ 站点数变了
    'S5142_06_envelope_shape_filter_widened': (
        "                if not [k for k in others if k in kset]:\n                    continue",
        "                if False:\n                    continue",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ 声明 vs 实到把【载体】也算进去** ⇒ ⇒ 载体没声明 ⇒ ⇒ 假不可判
    'S5142_07_carrier_counted_in_declaration_reconciliation': (
        "    sites = [s for s in ctx['sites'] if not s['dynamic']]\n"
        "    declared = ctx['declared']",
        "    sites = [s for s in ctx['sites']]\n"
        "    declared = ctx['declared']",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ 动态站点不被上游守卫兜住** ⇒ ⇒ 判不了却报「在词表内」
    'S5142_08_dynamic_site_not_covered_by_the_guard': (
        "            if guard and guard['guarded']:\n                guarded.append(",
        "            if False:\n                guarded.append(",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 执行面定位不退回 basename** ⇒ ⇒ **登记的是部署路径** ⇒ ⇒ 仓里找不到
    'S5142_09_worker_lookup_does_not_fall_back': (
        "        base_name = impl_rel.rsplit('/', 1)[-1]\n"
        "        hits = sorted(str(p.relative_to(base)) for p in base.glob('**/' + base_name)\n"
        "                      if p.is_file())",
        "        base_name = impl_rel.rsplit('/', 1)[-1]\n        hits = []",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 拒收集合的差集算反** ⇒ ⇒ 交集被当成差集 ⇒ ⇒ 拒收类没盖住也报守住
    'S5142_10_forbidden_difference_computed_as_intersection': (
        "        missing = sorted(need - set(value))",
        "        missing = sorted(need & set(value))",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 分级集合对账反了** ⇒ ⇒ 对不上反被当成对得上
    'S5142_11_partition_comparison_inverted': (
        "        if have != need:",
        "        if have == need:",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 执行面的归属判断认不出** ⇒ ⇒ 缺失到底拒不收没人知道
    'S5142_12_membership_guard_not_recognised': (
        "        if not names & {ALLOWED_CONST, FORBIDDEN_CONST}:",
        "        if True:",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 仓外那半被折成【守住】** ⇒ ⇒ **不可判 ≠ 没破**被破了
    'S5142_13_cross_repo_collapsed_to_intact': (
        "        rows.append(_check(c['surface'], '跨仓面', c['state'], c['reason'],",
        "        rows.append(_check(c['surface'], '跨仓面', INTACT, c['reason'],",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ 跨仓清单的正则吃不掉括号前的加粗标记** ⇒ ⇒ 「0 条」冒充「没问题」
    'S5142_14_cross_repo_regex_rejects_bold_markers': (
        "CROSS_SECTION_RE = re.compile(r'仓外那半[^（(]{0,4}[（(]([^）)]*)[）)]')",
        "CROSS_SECTION_RE = re.compile(r'仓外那半[（(]([^）)]*)[）)]')",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 机器级读数混进仓内确定性读数** ⇒ ⇒ 两机对账造出假差异
    'S5142_15_machine_reading_mixed_into_the_repo_reading': (
        "    stable = [r for r in rows if not r.get('machine_dependent')]",
        "    stable = [r for r in rows]",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 聚合态被【守住】盖住** ⇒ ⇒ 有一条破了也报整体还行
    'S5142_16_aggregate_state_hides_the_broken_one': (
        "    if VIOLATED in states:\n        return VIOLATED",
        "    if False:\n        return VIOLATED",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 词表读不出拒收类** ⇒ ⇒ 空集交出来 ⇒ ⇒ 「没破」是假的
    'S5142_18_empty_forbidden_set_makes_the_curation_check_green': (
        "    if not forbidden:\n"
        "        # ⚠⚠⚥ **词表立不住 ⇒ ⇒ 空集 ⇒ ⇒ 「交集为空」⇒ ⇒ 假绿**\n"
        "        return _check('curation_default', '索引面', UNJUDGEABLE,",
        "    if False:\n"
        "        return _check('curation_default', '索引面', UNJUDGEABLE,",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ 声明只认注释变成认所有行** ⇒ ⇒ 代码里的赋值被当成声明
    'S5142_19_declaration_reads_code_lines_too': (
        "    for line in _comment_lines(text, is_python):",
        "    for line in text.split('\\n'):",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ shell 里的 heredoc 没解析** ⇒ ⇒ 投递面那个站点凭空消失
    'S5142_20_shell_heredoc_not_parsed': (
        "HEREDOC_RE = re.compile(r\"<<\\s*'PY'\\s*\\n(.*?)\\nPY\\b\", re.S)",
        "HEREDOC_RE = re.compile(r\"<<\\s*'ZZ'\\s*\\n(.*?)\\nZZ\\b\", re.S)",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 索引面产出的分级判定反转** ⇒ ⇒ 词表外的分级被当成词表内的
    'S5142_21_index_output_taxonomy_membership_inverted': (
        "    bad = sorted(v for v in produced if v not in classes)",
        "    bad = sorted(v for v in produced if v in classes)",
        'scripts/data_class_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ `.get()` 与下标分不出来** ⇒ ⇒ **下标取值被当成拒收** ⇒ ⇒ 假绿
    'S5142_22_get_and_subscript_not_distinguished': (
        "'from_get': left.id in from_get,",
        "'from_get': True,",
        'scripts/data_class_audit.py'),
    # ⚠⚠⚥⚠▣ **§5.160 的层**：审计层不许把 `None` 折回空名单 ＋ 家庭域那一条判据不许消失
    'S5142_23_unit_domains_folded_back_into_an_empty_list': (
        "        'unit_restricted_domains': exposure.get('unit_restricted_domains'),",
        "        'unit_restricted_domains': exposure.get('unit_restricted_domains') or [],",
        'scripts/data_class_audit.py'),
    'S5142_24_home_domains_folded_back_into_an_empty_list': (
        "        'home_private_domains': exposure.get('home_private_domains'),",
        "        'home_private_domains': exposure.get('home_private_domains') or [],",
        'scripts/data_class_audit.py'),
    'S5142_25_home_private_check_dropped_from_the_assembly': (
        "               check_curation_rows, check_unit_exposure,\n"
        "               check_home_private_exposure):",
        "               check_curation_rows, check_unit_exposure):",
        'scripts/data_class_audit.py'),
    'S5142_26_the_unreadable_branch_dropped': (
        "    n = mf.get('home_private_domain_count')\n"
        "    doms = mf.get('home_private_domains')\n"
        "    if n is None or doms is None:",
        "    n = mf.get('home_private_domain_count')\n"
        "    doms = mf.get('home_private_domains')\n"
        "    if False:",
        'scripts/data_class_audit.py'),
}


S5143_MUTS = {
# ⚠⚠⚥⚠▣ **① 负面命中被当成正面** ⇒ ⇒ `if not args.flag:` 那条路被算成【它守着的】
    'S5143_01_negated_mention_counted_as_positive': (
        "            if negated:\n"
        "                negative += 1\n"
        "            else:\n"
        "                positive += 1",
        "            if negated:\n"
        "                positive += 1\n"
        "            else:\n"
        "                negative += 1",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **② `not` 不再翻转语义** ⇒ ⇒ 负面命中被当成正面命中
    'S5143_02_not_does_not_flip_the_negation': (
        "            walk(node.operand, not negated)",
        "            walk(node.operand, negated)",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **③ `orelse` 那一侧不再算作【不在守卫里】** ⇒ ⇒ **`elif` 的码被算给上一条旗标**
    'S5143_03_orelse_side_treated_as_guarded': (
        "            if not in_orelse:\n"
        "                out.append(parent)",
        "            if True:\n"
        "                out.append(parent)",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **④ `orelse` 那一侧永远判不出来** ⇒ ⇒ **同一个错**（⚠ 换一种写法）
    'S5143_04_orelse_side_never_detected': (
        "            in_orelse = any(stmt is cur for stmt in parent.orelse)",
        "            in_orelse = False",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 红码与非红码【装反了】** ⇒ ⇒ 每个面都变成「守不住任何码」
    'S5143_05_red_and_free_swapped': (
        "        if owners:\n"
        "            for flag in owners:\n"
        "                red[flag].add(code)\n"
        "        else:\n"
        "            free.add(code)",
        "        if owners:\n"
        "            for flag in owners:\n"
        "                free.add(code)\n"
        "        else:\n"
        "            free.add(code)",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 推不出的码被当成 0** ⇒ ⇒ **不可判被折成「有红码」**（⚠ 假绿）
    'S5143_06_unknown_code_becomes_zero': (
        "        return node.value\n"
        "    return None",
        "        return node.value\n"
        "    return 0",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ 语义栏按整格扫数字** ⇒ ⇒ **正文里的数字被当成码**（⚠ 「读数被当成 0」）
    'S5143_07_semantics_cell_scanned_as_one_segment': (
        "    segments = [seg for seg in re.split(r'[·・]', text or '') if seg.strip()]",
        "    segments = [text or '']",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ 段首没有码时返回空集合** ⇒ ⇒ **判不出来被折成「一个码都没有」**
    'S5143_08_unjudgeable_semantics_becomes_empty': (
        "    if not codes:\n"
        "        return None",
        "    if not codes:\n"
        "        return []",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 单元格里读不出码时被当成 0** ⇒ ⇒ **「读不到」被折成「绿」**
    'S5143_09_unreadable_cell_becomes_zero': (
        "        return int(raw)\n"
        "    except ValueError:\n"
        "        return None",
        "        return int(raw)\n"
        "    except ValueError:\n"
        "        return 0",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 人工表的【观测码】那一段不解析** ⇒ ⇒ 交叉验证形同虚设
    'S5143_10_observed_rows_not_parsed': (
        "        match = _pcp.INVENTORY_ROW_RE.match(line)\n"
        "        if match:",
        "        match = _pcp.INVENTORY_ROW_RE.match(line)\n"
        "        if False:",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 语义行解析不出来时被当成空集合** ⇒ ⇒ **人工表那一栏形同虚设**
    'S5143_11_semantics_rows_become_empty': (
        "        codes = _semantics_codes(cells[2])\n"
        "        if codes is None:\n"
        "            continue",
        "        codes = _semantics_codes(cells[2])\n"
        "        if codes is None:\n"
        "            codes = []",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 人工表里的码不再与源码对账** ⇒ ⇒ **表腐了没人知道**
    'S5143_12_manual_universe_never_checked': (
        "            if missing or extra:\n"
        "                manual_state = 'MISMATCH'",
        "            if False:\n"
        "                manual_state = 'MISMATCH'",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 观测码不再要求落在【红码 ∪ 非红码】里** ⇒ ⇒ 对不上也没人知道
    'S5143_13_observed_code_crosscheck_removed': (
        "            if code not in allowed:\n"
        "                inventory_mismatch.append({",
        "            if False:\n"
        "                inventory_mismatch.append({",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ 源码摘要变了也不报漂** ⇒ ⇒ **「红码没变」被当成「面还是那个面」**
    'S5143_14_probe_digest_change_not_detected': (
        "    if digest is not None and entry.get('probe_sha256') not in (None, digest):\n"
        "        return BASELINE_DRIFT",
        "    if False:\n"
        "        return BASELINE_DRIFT",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 基线红码的对账被反过来** ⇒ ⇒ **漂了反而报「对得上」**
    'S5143_15_baseline_red_codes_comparison_inverted': (
        "    if sorted(entry.get('red_codes') or []) != sorted(derived_codes):\n"
        "        return BASELINE_DRIFT",
        "    if sorted(entry.get('red_codes') or []) == sorted(derived_codes):\n"
        "        return BASELINE_DRIFT",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 「漂了」这个条件被去掉** ⇒ ⇒ **基线腐了没人知道**
    'S5143_16_drifted_condition_removed': (
        "    if (baseline is not None\n"
        "            and (counts['baseline_drift'] or counts['baseline_missing']\n"
        "                 or baseline_out['faces_extra'])):\n"
        "        conditions.append('DRIFTED')",
        "    if False:\n"
        "        conditions.append('DRIFTED')",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 「不可判」这个条件被去掉** ⇒ ⇒ **推不出的面被折成「没问题」**
    'S5143_17_unjudgeable_condition_removed': (
        "    if counts['unjudgeable']:\n"
        "        conditions.append('UNJUDGEABLE')",
        "    if False:\n"
        "        conditions.append('UNJUDGEABLE')",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑱ 「在册红」被换成「非零」** ⇒ ⇒ **「没跑起来」被当成红**（⚠ 形态当危害）
    'S5143_19_accepted_red_becomes_nonzero': (
        "        if code in (entry.get('red_codes') or []):\n"
        "            out.append(key)",
        "        if code not in (0, None):\n"
        "            out.append(key)",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ 「新出现的红」被算成「此刻红」** ⇒ ⇒ **在册红完全失效**
    'S5143_20_new_red_becomes_now_red': (
        "        out['new_red'] = sorted(set(now_red) - set(known))",
        "        out['new_red'] = sorted(set(now_red))",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ 「已经不红」算反了** ⇒ ⇒ **基线该收窄的时候反而不报**
    'S5143_21_no_longer_red_computation_swapped': (
        "        out['no_longer_red'] = sorted(set(known) - set(now_red))",
        "        out['no_longer_red'] = sorted(set(now_red) - set(known))",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 观测快照里【取不出旗标】** ⇒ ⇒ 「在册红」根本认不出是哪个面
    'S5143_22_flag_not_extracted_from_observed_args': (
        "            if arg.startswith('--fail-on-'):\n"
        "                flag = arg\n"
        "                break",
        "            if False:\n"
        "                flag = arg\n"
        "                break",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ 机器段不写进基线** ⇒ ⇒ **「在册红」无处可查**
    'S5143_23_observed_segment_dropped_from_baseline': (
        "        'observed': observed,",
        "        'observed': {},",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **㉓ 非红码不写进基线** ⇒ ⇒ **「没跑起来」在基线里没有定义**
    'S5143_24_non_red_codes_dropped_from_baseline': (
        "                'non_red_codes': info.get('non_red_codes') or [],",
        "                'non_red_codes': [],",
        'scripts/gate_semantics_audit.py'),
# ⚠⚠⚥⚠▣ **㉔ 「这个码没有定义」不再报** ⇒ ⇒ **观测到野码也没人知道**
    'S5143_25_unknown_code_check_removed': (
        "        allowed = set(entry.get('red_codes') or [])\n"
        "        allowed |= set(entry.get('non_red_codes') or [])\n"
        "        if code not in allowed and code != 0:",
        "        allowed = set(entry.get('red_codes') or [])\n"
        "        if False:",
        'scripts/gate_semantics_audit.py'),
}

S5144_MUTS = {

# ⚠⚠⚥⚠▣ **① 面级优先序被换掉** ⇒ ⇒ 「破」不再压过「不可判」
    'S5144_01_state_priority_swapped': (
        "STATE_PRIORITY = (STATE_BROKEN, STATE_UNJUDGEABLE, STATE_DRIFT, STATE_INTACT)",
        "STATE_PRIORITY = (STATE_UNJUDGEABLE, STATE_BROKEN, STATE_DRIFT, STATE_INTACT)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **② 取最坏的那个变成恒真** ⇒ ⇒ 四态被折成一个
    'S5144_02_worst_state_always_returns_first': (
        "    for state in STATE_PRIORITY:\n"
        "        if state in states:\n"
        "            return state",
        "    for state in STATE_PRIORITY:\n"
        "        if True:\n"
        "            return state",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **③ 越域集合不再按域挑** ⇒ ⇒ 在域资产被当成越域
    'S5144_03_out_of_scope_assets_ignore_the_domain': (
        "    return [a for a in assets_of(data)\n"
        "            if isinstance(a, dict) and a.get('domain') in out_set]",
        "    return [a for a in assets_of(data)\n"
        "            if isinstance(a, dict)]",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **④ 域集合里的非字符串被放行** ⇒ ⇒ 域集合不再可比
    'S5144_04_domain_names_allow_non_strings': (
        "        return [v for v in value if isinstance(v, str)]",
        "        return list(value)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 两域集合的交集被换成并集** ⇒ ⇒ 「不相交」恒假
    'S5144_05_scope_disjoint_turned_into_union': (
        "    overlap = sorted(set(in_dom) & set(out_dom))",
        "    overlap = sorted(set(in_dom) | set(out_dom))",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 越域域为空不再算破** ⇒ ⇒ 「边界没声明」被放过
    'S5144_06_empty_out_of_scope_domains_not_broken': (
        "        STATE_BROKEN if not out_dom else STATE_INTACT,",
        "        STATE_INTACT,",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ 越域台账「不许指向注册表自己」的判定被摘掉**
    'S5144_07_out_of_scope_registry_may_be_the_registry_itself': (
        "    if registry.strip() == self_rel:",
        "    if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ 越域台账「必须解析得到一个文件」的判定被摘掉**
    'S5144_08_out_of_scope_registry_need_not_exist': (
        "    elif not resolved['path'] or not os.path.isfile(resolved['path']):",
        "    elif not resolved['path']:",
        'scripts/domain_boundary_audit.py'),

# ⚠⚠⚥⚠▣ **⑨ 观测时刻「不在」不再算破**
    'S5144_09_missing_observed_at_not_broken': (
        "        if not isinstance(observed, str) or not observed.strip():",
        "        if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 观测时刻「解析不了」不再算破**
    'S5144_10_unparsable_observed_at_not_broken': (
        "        elif not parse_moment_value(observed):",
        "        elif False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 坏时刻被当成好时刻** ⇒ ⇒ 「时刻可解析」这一格失效
    'S5144_11_bad_moment_accepted': (
        "    except ValueError:\n"
        "        return False",
        "    except ValueError:\n"
        "        return True",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 权威出处「空串」不再算缺**（⚠ ⚠ **不许整条判掉** —— ⚠ 那样会崩 ⇒ ⇒ **崩溃型不算抓住**）
    'S5144_12_empty_authority_path_not_broken': (
        "        if not isinstance(pointer, str) or not pointer.strip():",
        "        if not isinstance(pointer, str):",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 权威出处「不许是注册表自己」的判定被摘掉**
    'S5144_13_authority_may_be_the_registry_itself': (
        "        if pointer.strip() == registry_rel_string():",
        "        if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ 回执面的越域集合为空不再算「不可判」**
    'S5144_14_receipt_empty_out_of_scope_set_unjudgeable_removed': (
        "    if not out_assets:\n"
        "        conds.append(condition('RECEIPT_NO_OUT_OF_SCOPE_ASSET', STATE_UNJUDGEABLE,",
        "    if False:\n"
        "        conds.append(condition('RECEIPT_NO_OUT_OF_SCOPE_ASSET', STATE_UNJUDGEABLE,",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 尺子「够不着」的早退被摘掉** ⇒ ⇒ 假绿回来了
    'S5144_15_ruler_unreachable_early_return_removed': (
        "    if not ruler_reaches_assets(data):",
        "    if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 尺子的全局否决被算到越域资产头上**
    'S5144_16_bare_ruler_errors_attributed_to_out_of_scope_assets': (
        "        hits = [e for e in errors if e.startswith(prefix)]",
        "        hits = list(errors)",
        'scripts/domain_boundary_audit.py'),

# ⚠⚠⚥⚠▣ **⑰ 回执的权威文件「必须存在」的判定被摘掉**
    'S5144_17_receipt_authority_file_need_not_exist': (
        "        if not resolved['path'] or not os.path.isfile(resolved['path']):",
        "        if not resolved['path']:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑱ 两域「不共用一份台账」的判定被换成并集** ⇒ ⇒ 恒判共用
    'S5144_18_domain_separation_turned_into_union': (
        "    shared = sorted(set(out_ptrs) & set(in_ptrs))",
        "    shared = sorted(set(out_ptrs) | set(in_ptrs))",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ 台账「声明了却不在」不再算破** ⇒ ⇒ 漂与破混成一类
    'S5144_19_unreadable_ledger_not_broken': (
        "        if text is None:\n"
        "            broken_ledger.append(aid)",
        "        if False:\n"
        "            broken_ledger.append(aid)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ 台账「点不到它」不再算漂**
    'S5144_20_ledger_not_naming_the_asset_not_drift': (
        "        if not token_present(text, aid):\n"
        "            unnamed.append(aid)",
        "        if False:\n"
        "            unnamed.append(aid)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 域级台账「覆盖全部越域资产」的判定被摘掉**
    'S5144_21_unit_ledger_coverage_check_removed': (
        "                    if not token_present(text, aid):\n"
        "                        coverage_missing.append(aid)",
        "                    if False:\n"
        "                        coverage_missing.append(aid)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ token 边界被摘掉** ⇒ ⇒ 「macmini」会当成点名了「mini」
    'S5144_22_token_boundary_removed': (
        "        pat = re.compile(r'(?<![0-9A-Za-z_-])' + re.escape(token) + r'(?![0-9A-Za-z_-])',",
        "        pat = re.compile(re.escape(token),",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉓ token 的大小写不敏感被摘掉** ⇒ ⇒ 「NAS」≠「nas」
    'S5144_24_token_case_insensitivity_removed': (
        "                         re.IGNORECASE)",
        "                         0)",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉔ 仓根落点的「目录必须存在」被摘掉** ⇒ ⇒ 「仓不在本机」被误报成「台账不存在」
    'S5144_23_repo_root_existence_check_removed': (
        "        if candidate and os.path.isdir(candidate):",
        "        if candidate:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉕ 寻址型指针不再被单独判** ⇒ ⇒ 寻址条目被当台账
    'S5144_25_addressing_pointer_not_treated_separately': (
        "    if resolved['kind'] == 'addressing':",
        "    if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉖ 裁决不再取最坏的面** ⇒ ⇒ 四态被折成一个
    'S5144_26_verdict_not_the_worst_face': (
        "    base['verdict'] = worst_state([f['state'] for f in faces])",
        "    base['verdict'] = STATE_INTACT",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉗ 缺哪些仓根不再被点名** ⇒ ⇒ 「真机跑那条路」那条提示消失
    'S5144_27_missing_repo_roots_not_named': (
        "            if repo_root_for(head, roots, repo_roots, root) is None:",
        "            if False:",
        'scripts/domain_boundary_audit.py'),
# ⚠⚠⚥⚠▣ **㉘ 汇总计数被清零** ⇒ ⇒ 「几面各是什么态」失去意义
    'S5144_28_summary_counts_cleared': (
        "        states[face['state']] = states.get(face['state'], 0) + 1",
        "        states[face['state']] = 0",
        'scripts/domain_boundary_audit.py'),
}

S5145_MUTS = {

# ⚠⚠⚥⚠▣ **① 面级优先序被换掉** ⇒ ⇒ 「破」不再压过「不可判」
    'S5145_01_state_priority_swapped': (
        "STATE_PRIORITY = (STATE_BROKEN, STATE_UNJUDGEABLE, STATE_DRIFT, STATE_INTACT)",
        "STATE_PRIORITY = (STATE_UNJUDGEABLE, STATE_BROKEN, STATE_DRIFT, STATE_INTACT)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **② 取最坏的那个变成恒真** ⇒ ⇒ 四态被折成一个
    'S5145_02_worst_state_always_returns_first': (
        "        if state in states:",
        "        if True:",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **③ 实物读不到被当成 0** ⇒ ⇒ 「读不到 ≠ 0」这条被抹掉
    'S5145_03_unreadable_source_treated_as_zero': (
        "    data = _read_json(root, rel)\n"
        "    if not isinstance(data, dict):\n"
        "        return None",
        "    data = _read_json(root, rel)\n"
        "    if not isinstance(data, dict):\n"
        "        return 0",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **④ 实物读不到被判成【守住】** ⇒ ⇒ 不可判被折成没坏
    'S5145_04_unreadable_source_treated_as_intact': (
        "            state = STATE_UNJUDGEABLE",
        "            state = STATE_INTACT",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑤ 同量两个数被判成【漂】** ⇒ ⇒ 自相矛盾不再是破
    'S5145_05_two_numbers_treated_as_drift': (
        "            state = STATE_BROKEN",
        "            state = STATE_DRIFT",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑥ 声明腐了被判成【守住】** ⇒ ⇒ 漂被折成没漂
    'S5145_06_stale_claim_treated_as_intact': (
        "            state = STATE_DRIFT",
        "            state = STATE_INTACT",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑦ 历史叙述又进对账面了** ⇒ ⇒ 过去的声明污染实物对账
    'S5145_07_historical_units_enter_the_anchored_face': (
        "        if is_historical(unit['text']):\n"
        "            continue\n"
        "        # ⚠⚠⚥ **过程记录区也不参与对账**（⚠ §5.x 小节记的是【当时】的数）\n"
        "        if unit['line'] in proc_lines:\n"
        "            continue\n"
        "        found = claims_in(unit, root)",
        "        if False:\n"
        "            continue\n"
        "        # ⚠⚠⚥ **过程记录区也不参与对账**（⚠ §5.x 小节记的是【当时】的数）\n"
        "        # ⚠ **⚠ 理由与「历史叙述」分开**（⚠ 一个是【文字说的】· 一个是【位置说的】）\n"
        "        if unit['line'] in proc_lines:\n"
        "            continue\n"
        "        found = claims_in(unit, root)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑧ 历史标记被忽略** ⇒ ⇒ 过去的声明被当成现役声明
    'S5145_08_historical_markers_are_ignored': (
        "    return any(marker in text for marker in HISTORICAL_MARKERS)",
        "    return False",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑨ 历史标记变宽** ⇒ ⇒ 「旧」一个字就能吃掉现役声明
    'S5145_09_historical_markers_are_too_wide': (
        "HISTORICAL_MARKERS = ('曾', '原先', '改前', '旧版', '前的', '前连续')",
        "HISTORICAL_MARKERS = ('曾', '原先', '改前', '旧版', '前的', '前连续', '旧')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑩ 没人认领被判成【守住】** ⇒ ⇒ 不可判被折成没坏
    'S5145_10_unanchored_rows_treated_as_intact': (
        "    state = STATE_INTACT if not rows else STATE_UNJUDGEABLE",
        "    state = STATE_INTACT",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑪ 【仓内相对路径】的过滤被摘掉** ⇒ ⇒ 叙事也进对账面
    'S5145_11_repo_path_filter_is_dropped': (
        "    for token in REPO_PATH_RE.findall(text):\n"
        "        inner = token.strip('`')\n"
        "        if inner.startswith('/') or inner.startswith('~/'):\n"
        "            continue\n"
        "        return True\n"
        "    return False",
        "    return True",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑫ 绝对路径被当成仓内相对路径** ⇒ ⇒ 系统路径涌进来
    'S5145_12_absolute_paths_count_as_repo_paths': (
        "        if inner.startswith('/') or inner.startswith('~/'):",
        "        if False:",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑬ 中文数字不再被读懂** ⇒ ⇒ 「二项」这种声明静默消失
    'S5145_13_chinese_numerals_are_not_understood': (
        "            num = _pcp.cn_to_int(m.group('num'))",
        "            num = int(m.group('num')) if m.group('num').isdigit() else None",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑭ 不观测域的条数不再按域挑** ⇒ ⇒ 全部资产都被算进去
    'S5145_14_out_of_scope_count_ignores_the_domain': (
        "        return sum(1 for a in assets\n"
        "                   if isinstance(a, dict) and a.get('domain') in out_set)",
        "        return sum(1 for a in assets if isinstance(a, dict))",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑮ 某一族的条数不再按前缀挑** ⇒ ⇒ 族这个维度没了
    'S5145_15_group_count_ignores_the_prefix': (
        "        return sum(1 for a in assets\n"
        "                   if isinstance(a, dict) and isinstance(a.get('asset_id'), str)\n"
        "                   and a['asset_id'].startswith(group))",
        "        return sum(1 for a in assets if isinstance(a, dict))",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑯ 锚点表取错了键** ⇒ ⇒ 实物读不到
    'S5145_16_anchor_table_reads_the_wrong_key': (
        "        anchors = data.get('anchors')",
        "        anchors = data.get('anchor')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑰ 节点清单不再加上 bot 舰队** ⇒ ⇒ 实物少算
    'S5145_17_ops_nodes_excludes_the_fleet': (
        "        return len(nodes) + len(fleet)",
        "        return len(nodes)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑱ 端口索引取错了键** ⇒ ⇒ 实物读不到
    'S5145_18_ports_read_the_wrong_key': (
        "        ports = data.get('ports')",
        "        ports = data.get('port')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑲ 表格不再按单元格切** ⇒ ⇒ 历史标记会吃掉同行的现役声明
    'S5145_19_table_cells_are_not_split': (
        "        if stripped.startswith('|') and stripped.endswith('|'):\n"
        "            for idx, cell in enumerate(stripped.strip('|').split('|')):\n"
        "                cell = cell.strip()\n"
        "                if cell:\n"
        "                    out.append({'line': lineno, 'cell': idx, 'text': cell,\n"
        "                               'line_text': line})\n"
        "            continue",
        "        if stripped.startswith('|') and stripped.endswith('|'):\n"
        "            out.append({'line': lineno, 'cell': None, 'text': stripped,\n"
        "                           'line_text': line})\n"
        "            continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **⑳ 散文不再按句切** ⇒ ⇒ 同一行里的历史叙述吃掉现役声明
    'S5145_20_sentences_are_not_split': (
        "        for sentence in re.split(r'[。；;]', stripped):\n"
        "            sentence = sentence.strip()\n"
        "            if sentence:\n"
        "                out.append({'line': lineno, 'cell': None, 'text': sentence,\n"
        "                           'line_text': line})",
        "        if stripped:\n"
        "            out.append({'line': lineno, 'cell': None, 'text': stripped,\n"
        "                           'line_text': line})",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉑ 加粗不再被当成条数形状** ⇒ ⇒ 加粗的声明静默漏网
    'S5145_21_bold_numbers_are_not_count_tokens': (
        "COUNT_TOKEN_RE = re.compile(\n"
        "    r'\\**\\s*\\d+\\s*\\**\\s*[项条]|\\**\\s*[一二三四五六七八九十]+\\s*\\**\\s*[项条]')",
        "COUNT_TOKEN_RE = re.compile(\n"
        "    r'\\d+\\s*[项条]|[一二三四五六七八九十]+\\s*[项条]')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉒ 文档不在的理由被改写** ⇒ ⇒ 「读不到」与「不在」分不开
    'S5145_22_missing_document_not_reported_as_missing': (
        "        state = 'DOC_MISSING'",
        "        state = 'DOC_OK'",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉓ 退出码不再恒 0** ⇒ ⇒ 只产读数变成了会红
    'S5145_23_the_exit_code_is_not_zero': (
        "        print(text_report(result))\n    return 0",
        "        print(text_report(result))\n    return 2",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉔ 资产总数取错了键** ⇒ ⇒ 实物读不到
    'S5145_24_asset_total_reads_the_wrong_key': (
        "    if kind == 'assets_len':\n"
        "        assets = data.get('assets')\n"
        "        return len(assets) if isinstance(assets, list) else None",
        "    if kind == 'assets_len':\n"
        "        assets = data.get('asset')\n"
        "        return len(assets) if isinstance(assets, list) else None",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉕ 已认领的单位又被报成【没人认领】** ⇒ ⇒ 面 ② 变成噪声堆
    'S5145_25_claimed_units_are_reported_as_unanchored': (
        "        if found:\n            claimed_ids.add(id(unit))",
        "        if found:\n            pass",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉖ 锚点的【主语闸】被摘掉** ⇒ ⇒ 形状太泛的锚点认领了【别的量的数】
    'S5145_26_port_context_gate_dropped': (
        "        if context and not any(word in line_text for word in context):\n"
        "            continue",
        "        if False:\n"
        "            continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉗ 族名的【登记闸】被摘掉** ⇒ ⇒ 拿「实物 0」去对账
    'S5145_27_group_registration_gate_dropped': (
        "                if group_registered(group, root) is False:\n"
        "                    continue",
        "                if False:\n"
        "                    continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉘ 过程记录区的闸被摘掉** ⇒ ⇒ 「当时」的数被当成现役声明
    'S5145_28_process_record_gate_dropped': (
        "        if unit['line'] in proc_lines:\n"
        "            continue",
        "        if False:\n"
        "            continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉙ 过程记录区不再被报出来** ⇒ ⇒ 它被悄悄丢掉了
    'S5145_29_process_record_face_not_reported': (
        "        if unit['line'] not in proc_lines:\n"
        "            continue",
        "        if False:\n"
        "            continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉚ 族形状的收录闸被摘掉** ⇒ ⇒ 不在册的族【静默消失】了
    'S5145_30_family_shape_gate_dropped': (
        "        if not (_mentions_repo_path(unit['text'])\n"
        "                or _looks_like_family_claim(unit['text'])):\n"
        "            continue",
        "        if not _mentions_repo_path(unit['text']):\n"
        "            continue",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉛ **新族整个没接上** ⇒ ⇒ 「实物主语」那六个形状一条都不认领 ⇒ ⇒ 声明静默消失**
    'S5145_31_source_family_not_wired': (
        'ALL_ANCHORS = ANCHORS + SOURCE_ANCHORS\n'
        '',
        'ALL_ANCHORS = ANCHORS\n'
        '',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉜ **规格为空的实物只数「键缺失」** ⇒ ⇒ 值是空的那些不算 ⇒ ⇒ 实物被低估**
    'S5145_32_specs_empty_counts_missing_keys_only': (
        '        return sum(1 for a in assets\n'
        "                   if isinstance(a, dict) and not a.get('observed_specs'))",
        '        return sum(1 for a in assets\n'
        "                   if isinstance(a, dict) and 'observed_specs' not in a)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉝ **没观测时间的实物只数「键缺失」** ⇒ ⇒ 同上**
    'S5145_33_observed_null_counts_missing_keys_only': (
        '        return sum(1 for a in assets\n'
        "                   if isinstance(a, dict) and a.get('observed_at') is None)",
        '        return sum(1 for a in assets\n'
        "                   if isinstance(a, dict) and 'observed_at' not in a)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉞ **bot 池的实物读错键** ⇒ ⇒ 拿 `nodes` 的条数去对账**
    'S5145_34_bots_fleet_reads_the_wrong_key': (
        "        fleet = data.get('bots_fleet')\n"
        '        return len(fleet) if isinstance(fleet, list) else None',
        "        fleet = data.get('nodes')\n"
        '        return len(fleet) if isinstance(fleet, list) else None',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㉟ **没观测时间的实物判据被换掉** ⇒ ⇒ 空串也被算成「没观测」**
    'S5145_35_observed_null_uses_a_wrong_predicate': (
        "                   if isinstance(a, dict) and a.get('observed_at') is None)",
        "                   if isinstance(a, dict) and a.get('observed_at') == '')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊱ **括注形状失配** ⇒ ⇒ 主语还在，形状坏了 ⇒ ⇒ 那一条认领不到**
    'S5145_36_assets_paren_shape_broken': (
        '`(?:config/)?assets\\.json`\\s*（',
        '`(?:config/)?assets\\.json`\\s*（\\*\\*\\*\\*',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊲ **行文形状失配** ⇒ ⇒ 同上**
    'S5145_37_assets_inline_shape_broken': (
        '`(?:config/)?assets\\.json`\\s*\\**\\s*(?P<num>',
        '`(?:config/)?assets\\.json`\\s*(?P<num>',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊳ **规格为空的形状失配** ⇒ ⇒ 同上**
    'S5145_38_specs_empty_shape_broken': (
        '`observed_specs`\\**\\s*(?:为\\s*)?空',
        '`observed_specs`\\**\\s*空',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊴ **没观测时间的形状失配** ⇒ ⇒ 同上**
    'S5145_39_observed_null_shape_broken': (
        '`observed_at`\\**\\s*为\\s*\\**\\s*null',
        'observed_at\\**\\s*为\\s*\\**\\s*null',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊵ **端口的形状失配** ⇒ ⇒ 同上**
    'S5145_40_ports_shape_broken': (
        '`(?:config/)?ports\\.json`\\s*（',
        '`(?:config/)?ports\\.json`\\s*（\\*\\*\\*\\*',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊶ **bot 池的形状失配** ⇒ ⇒ 同上**
    'S5145_41_bots_fleet_shape_broken': (
        '\\s*台\\s*bot\\s*已登记在\\s*`ops_config\\.json`',
        '\\s*台\\s*bot\\s*`ops_config\\.json`',
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊷ **资产条数的实物读错键** ⇒ ⇒ 实物直接读不到**
    'S5145_42_assets_len_reads_the_wrong_key': (
        "    if kind == 'assets_len':\n"
        "        assets = data.get('assets')",
        "    if kind == 'assets_len':\n"
        "        assets = data.get('items')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊸ **射程闸被关掉** ⇒ ⇒ 射程外的册不再被拒判**
    'S5145_43_the_scope_gate_is_disabled': (
        "    if scope != 'IN':",
        "    if False:",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊹ **锚点的主语闸被关掉** ⇒ ⇒ 「N 项资产静态检查」又被认领**
    'S5145_44_the_anchor_subject_gate_is_disabled': (
        "     'context': ('资产注册表', 'assets.json'),",
        "     'context': (),",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊺ **射程外的册被当成在射程内** ⇒ ⇒ 台账里的旧值又进对账面**
    'S5145_45_a_non_surface_is_treated_as_unknown': (
        "            return ('OUT', why)",
        "            return ('UNKNOWN', why)",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊻ **未登记的册被当成在射程内** ⇒ ⇒ 漏登记的一册照样被对账**
    'S5145_46_an_unregistered_document_is_treated_as_in_scope': (
        "    return ('UNKNOWN', '这一册没有登记在任何一张清单里 ⇒ ⇒ 不可判（⚠ 未登记 ≠ 没坏）')",
        "    return ('IN', '这一册没有登记在任何一张清单里 ⇒ ⇒ 不可判（⚠ 未登记 ≠ 没坏）')",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊼ **射程体检也开始报判定** ⇒ ⇒ 射程外的册被报出假红**
    'S5145_47_the_survey_judges_out_of_scope_documents': (
        "            if scope == 'IN':",
        "            if True:",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊽ **拒判被报成【正常】** ⇒ ⇒ 射程外与读不到混成一个形状**
    'S5145_48_the_refusal_is_reported_as_ok': (
        "        base['doc'] = {'path': rel_str(rel), 'state': 'OUT_OF_SCOPE',",
        "        base['doc'] = {'path': rel_str(rel), 'state': 'OK',",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊾ **「`nodes` N 项」这个形状失配** ⇒ ⇒ 同上**
    'S5145_49_nodes_shape_broken': (
        "     'pattern': r'`nodes`\\s*\\**\\s*(?P<num>\\d+|[一二三四五六七八九十]+)\\s*\\**\\s*项',",
        "     'pattern': r'`node`\\s*\\**\\s*(?P<num>\\d+|[一二三四五六七八九十]+)\\s*\\**\\s*项',",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **㊿ **节点条数的实物读错键** ⇒ ⇒ 实物直接读成 bot 池**
    'S5145_50_nodes_len_reads_the_wrong_key': (
        "    if kind == 'nodes_len':\n"
        "        nodes = data.get('nodes')\n"
        "        return len(nodes) if isinstance(nodes, list) else None",
        "    if kind == 'nodes_len':\n"
        "        nodes = data.get('bots_fleet')\n"
        "        return len(nodes) if isinstance(nodes, list) else None",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **51 **字段名主语的闸被拧死** ⇒ ⇒ 「`nodes` N 项」再也认领不到**
    'S5145_51_the_field_subject_gate_is_dead': (
        "     'context': ('ops_config.json', 'ops_config'),",
        "     'context': ('ops_config.jsonXXX',),",
        'scripts/declared_count_audit.py'),
# ⚠⚠⚥⚠▣ **52 **在册声明面一律认不出来** ⇒ ⇒ 射程闸把在册的都当射程外**
    'S5145_52_declared_surfaces_are_never_matched': (
        "        if tuple(known) == rel:\n            return ('IN', why)",
        "        if False:\n            return ('IN', why)",
        'scripts/declared_count_audit.py'),
}


S5146_MUTS = {

# ⚠⚠⚥⚠▣ **XML 声明那处【缺引号】的写法不被补 ⇒ ⇒ expat 读不动 ⇒ ⇒ 整条读数链崩**
    'S5146_01_xml_declaration_normalisation_disabled': (
        "_XML_DECL_RE = re.compile(\n    rb'^<\\?xml\\s+version=([0-9]+(?:\\.[0-9]+)*)\\s+encoding=([A-Za-z0-9_.\\-]+)\\s*\\?>$')\n#: ⚠ **② DOCTYPE**（⚠ PUBLIC 的两个标识符不加引号）\n_DOCTYPE_RE = re.compile(rb'^<!DOCTYPE\\s+(\\S+)\\s+(PUBLIC|SYSTEM)\\s+(.*)$')\n#: ⚠ **③ `<plist>` 的版本属性**（⚠ 属性值缺引号）\n_PLIST_OPEN_RE = re.compile(rb'^<plist\\s+version=([0-9]+(?:\\.[0-9]+)*)\\s*>$')",
        '_XML_DECL_RE = re.compile(\n    rb\'^<\\?xml\\s+version="([0-9]+(?:\\.[0-9]+)*)"\\s+encoding="([A-Za-z0-9_.\\-]+)"\\s*\\?>$\')\n#: ⚠ **② DOCTYPE**（⚠ PUBLIC 的两个标识符不加引号）\n_DOCTYPE_RE = re.compile(rb\'^<!DOCTYPE\\s+(\\S+)\\s+(PUBLIC|SYSTEM)\\s+(.*)$\')\n#: ⚠ **③ `<plist>` 的版本属性**（⚠ 属性值缺引号）\n_PLIST_OPEN_RE = re.compile(rb\'^<plist\\s+version=([0-9]+(?:\\.[0-9]+)*)\\s*>$\')',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **DOCTYPE 的标识符【不加引号】那处不被补 ⇒ ⇒ expat 读不动**
    'S5146_02_doctype_normalisation_disabled': (
        '    return _normalise_doctype(line)',
        '    return line',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **<plist> 标签的版本属性【缺引号】那处不被补 ⇒ ⇒ expat 读不动**
    'S5146_03_plist_open_tag_normalisation_disabled': (
        "_PLIST_OPEN_RE = re.compile(rb'^<plist\\s+version=([0-9]+(?:\\.[0-9]+)*)\\s*>$')",
        '_PLIST_OPEN_RE = re.compile(rb\'^<plist\\s+version="([0-9]+(?:\\.[0-9]+)*)"\\s*>$\')',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **二进制闸被摘掉 ⇒ ⇒ 二进制那一件也被报成【被补过】⇒ ⇒ 归一化会碰二进制**
    'S5146_04_binary_guard_removed': (
        "    if not blob.startswith(b'<?xml'):\n        return blob, 0",
        "    if not blob.startswith(b'<?xml'):\n        return blob, 1",
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **归一化整个没接上 ⇒ ⇒ 宽松口径形同虚设 ⇒ ⇒ expat 读不动**
    'S5146_05_normalisation_not_wired': (
        '    fixed, repaired = normalise_apple_lenient(raw)',
        '    fixed, repaired = raw, 0',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **⚠ 兜底收窄成 ValueError ⇒ ⇒ expat 的错【逃出去】⇒ ⇒ 整条读数链崩（⚠ 崩溃型）**
    'S5146_06_broad_except_narrowed': (
        '    except Exception as exc:',
        '    except ValueError as exc:',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **三态被折成两态 ⇒ ⇒ 「那一件不在」被报成「那一件坏掉」**
    'S5146_07_missing_folded_into_unreadable': (
        "    except FileNotFoundError:\n        return {'state': 'MISSING', 'path': target}",
        "    except FileNotFoundError:\n        return {'state': 'UNREADABLE', 'path': target}",
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **三态被折成两态 ⇒ ⇒ 「那一件坏掉」被报成「那一件不在」⇒ ⇒ 坏件静默消失**
    'S5146_08_unreadable_folded_into_missing': (
        "    except Exception as exc:\n        return {'state': 'UNREADABLE', 'path': target,\n                'error': type(exc).__name__, 'repaired': repaired}",
        "    except Exception as exc:\n        return {'state': 'MISSING', 'path': target,\n                'error': type(exc).__name__, 'repaired': repaired}",
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **「这一件被补过」看不见 ⇒ ⇒ 归一化成了静默行为**
    'S5146_09_repaired_count_cleared': (
        '        if new != line:\n            count += 1',
        '        if new != line:\n            count += 0',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **⚠「读不到」被折成「空的」⇒ ⇒ 调用方把两件事当成一件**
    'S5146_10_none_folded_into_empty_list': (
        '    if not isinstance(data, dict):\n        return None',
        '    if not isinstance(data, dict):\n        return []',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **⚠「空的 ProgramArguments」被当成「有」⇒ ⇒ 那一条 launchd 被说成写了命令**
    'S5146_11_empty_args_treated_as_present': (
        '    if not isinstance(args, list) or not args:\n        return None',
        '    if not isinstance(args, list) :\n        return None',
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **⚠ 归一化写回盘上 ⇒ ⇒ 盘上那一件被改掉了（⚠ 越权改实物）**
    'S5146_12_reader_writes_to_disk': (
        '    fixed, repaired = normalise_apple_lenient(raw)',
        "    fixed, repaired = normalise_apple_lenient(raw)\n    with open(target, 'wb') as _w:\n        _w.write(fixed)",
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **三态被折 ⇒ ⇒ 读到了的那一件被报成「不在」**
    'S5146_13_ok_folded_into_missing': (
        "    return {'state': 'OK', 'path': target, 'data': data, 'repaired': repaired}",
        "    return {'state': 'MISSING', 'path': target, 'data': data, 'repaired': repaired}",
        'scripts/_plist_reader.py'),
# ⚠⚠⚥⚠▣ **⚠ public 标识符与 system 标识符被拆错 ⇒ ⇒ 补出来的 DOCTYPE 是错的**
    'S5146_14_doctype_public_identifier_split_wrong': (
        "    public = b' '.join(parts[:-1])",
        "    public = b' '.join(parts[1:])",
        'scripts/_plist_reader.py'),
}

S5147_MUTS = {

# ⚠⚠⚥⚠▣ **有默认值的 `os.environ.get('X', 默认)` 也被算成「必须有 X」⇒ ⇒ 【够用】的面被误判成不可达**
    'S5147_01_defaulted_get_counted_as_required': (
        "                    and len(node.args) == 1\n",
        "                    and len(node.args) >= 1\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **下标式 `os.environ['X']` 不被认出 ⇒ ⇒ 那一类面【整个漏掉】**
    'S5147_02_subscript_env_access_not_detected': (
        "                    and isinstance(node.slice, ast.Constant)\n",
        "                    and isinstance(node.slice, ast.Constant) and False\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **别名式装饰器不解析 ⇒ ⇒ `@requires_yaml` 那类面【整个漏掉】⇒ ⇒ 枚举不全**
    'S5147_03_alias_decorator_not_resolved': (
        "        expr = dec\n        if isinstance(expr, ast.Name) and consts:\n            expr = _resolve(expr, consts)\n",
        "        expr = dec\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **条件里藏的名字不解析 ⇒ ⇒ 环境变量藏在 `B` 后面就看不见 ⇒ ⇒ 漏报不可达**
    'S5147_04_names_inside_the_condition_not_resolved': (
        "        if isinstance(node, ast.Name):\n            if node.id in consts and node.id not in seen:\n                seen.add(node.id)\n                stack.append(consts[node.id])\n            continue\n",
        "        if isinstance(node, ast.Name):\n            continue\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **「CI 上恒跳过」被折成「不可判」⇒ ⇒ 那把刀被收起来 ⇒ ⇒ 没人知道闸上有洞**
    'S5147_05_unreachable_folded_into_unknown': (
        "        item['ci_state'] = 'CI_UNREACHABLE' if (face['env_vars'] and missing) else 'UNKNOWN'\n",
        "        item['ci_state'] = 'UNKNOWN'\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **「CI 上缺哪个环境变量」算成空 ⇒ ⇒ 没有任何面被判不可达**
    'S5147_06_missing_env_computed_as_empty': (
        "        missing = [name for name in face['env_vars'] if name not in ci_env]\n",
        "        missing = []\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **工作流里显式设的环境变量不收 ⇒ ⇒ 「CI 设了什么」永远是空 ⇒ ⇒ 面全被判不可达**
    'S5147_07_workflow_env_vars_not_collected': (
        "                        names.add(match.group(1))\n",
        "                        pass\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **版本要求推不出来 ⇒ ⇒ 被测脚本的硬要求变成「没有要求」⇒ ⇒ 门槛漂了没人知道**
    'S5147_08_runner_version_requirement_not_derived': (
        "                    return tuple(el.value for el in comp.elts)\n",
        "                    return None\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **只扫类不扫方法 ⇒ ⇒ 一半的面【整个漏掉】⇒ ⇒ 登记的数对不上**
    'S5147_09_methods_not_scanned': (
        "            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):\n",
        "            if not isinstance(node, ast.ClassDef):\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **版本门槛不被标出 ⇒ ⇒ 「这个面卡在版本上」这件事看不见**
    'S5147_10_version_gate_not_flagged': (
        "        if isinstance(node, ast.Attribute) and node.attr == 'version_info':\n            return True\n",
        "        if False:\n            return True\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **跳过理由不被捕获 ⇒ ⇒ 报告里只剩「有个面跳了」⇒ ⇒ 说不清为什么跳**
    'S5147_11_skip_reason_not_captured': (
        "        reason_text = reason.value if (isinstance(reason, ast.Constant)\n                                       and isinstance(reason.value, str)) else ''\n",
        "        reason_text = ''\n",
        'scripts/_skip_surface.py'),
# ⚠⚠⚥⚠▣ **CLI 扫不到面 ⇒ ⇒ 摘要里的数是 0 ⇒ ⇒ 「闸上有几个洞」看不见**
    'S5147_12_cli_scans_no_faces': (
        "    faces = scan_faces(root)\n",
        "    faces = []\n",
        'scripts/skip_surface_audit.py'),
}


# ⚠⚠⚥⚠⚣ **§5.155 的层**：声明腐的【稳定性】—— 追一次就稳 / 追完立刻又腐
#   ⚠ **这一层测的是【两类形态能不能分开】** —— ⚠ **不是「有没有不一致」**
#   ⇒ ⇒ ⚠ **分不开 ⇒ 处置就错**（⚠ 「改声明」vs「该不该进声明面」⇒ ⇒ **两件相反的事**）
S5151_MUTS = {

# ⚠⚠⚥⚠⚣ **⚠ 「声明 ≠ 实测」被折成空** ⇒ ⇒ 声明腐判不出来
    'S5151_01_mismatch_folded_into_empty': (
        "        if state == MISMATCH_STATE:\n            out['mismatches'][path] = chk.get('measured')\n",
        "        if False:\n            out['mismatches'][path] = chk.get('measured')\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「两次读实测值相同」被当成「在动」** ⇒ ⇒ 稳的那类被误判成会再腐
    'S5151_02_same_value_treated_as_moving': (
        "            kind = STABLE_DRIFT if mv_e == mv_l else MOVING_DRIFT\n",
        "            kind = MOVING_DRIFT\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「两次读实测值不同」被当成「稳」** ⇒ ⇒ 会再腐的那类被误判成追一次就稳
    'S5151_03_different_value_treated_as_stable': (
        "            kind = STABLE_DRIFT if mv_e == mv_l else MOVING_DRIFT\n",
        "            kind = STABLE_DRIFT\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 两台机的读数被允许互比** ⇒ ⇒ 「配置是机器相对的」被误说成「在动」
    'S5151_04_cross_machine_compared': (
        "    if not out['same_machine']:\n",
        "    if False:\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「归别的探针管」被算成声明腐** ⇒ ⇒ 形态被猜
    'S5151_05_unknown_metric_counted_as_mismatch': (
        "        if state == MISMATCH_STATE:\n",
        "        if state != UNKNOWN_STATE and state != UNREADABLE_STATE:\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「读不到」被算成声明腐** ⇒ ⇒ 读不到 ≠ 0 被折
    'S5151_06_unreadable_counted_as_mismatch': (
        "        if state == MISMATCH_STATE:\n",
        "        if state in (MISMATCH_STATE, UNREADABLE_STATE):\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「只有第一次读是 MISMATCH」被当成会再腐** ⇒ ⇒ 「它自己追上来了」被说成在动
    'S5151_07_only_earlier_treated_as_moving': (
        "        elif in_e:\n            kind = STABLE_DRIFT\n",
        "        elif in_e:\n            kind = MOVING_DRIFT\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 形态对但名单被丢掉** ⇒ ⇒ 「哪一条是哪一类」不知道
    'S5151_08_items_dropped': (
        "        out['items'].append({'path': path, 'kind': kind, 'note': note,\n",
        "        out['items'].append({'path': path, 'kind': kind, 'note': '',\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 「读不到节点」被说成「不是同一台机」** ⇒ ⇒ 不知道被说成知道
    'S5151_09_unknown_node_reported_as_other_machine': (
        "        if not (e['node'] and l['node']):\n",
        "        if False:\n",
        'scripts/declaration_stability_audit.py'),
# ⚠⚠⚥⚠⚣ **⚠ 读不到观测产物被折成「全好」** ⇒ ⇒ 静悄悄的假绿
    'S5151_10_unreadable_file_folded_into_ok': (
        "    if err_e or err_l:\n",
        "    if False:\n",
        'scripts/declaration_stability_audit.py')}


S5152_MUTS = {

# ⚠⚠⚥⚠⚣ **§5.157：未准入的路径不报** ⇒ ⇒ 绕过准入没人知道
    'S5152_01_not_admitted_dropped': (
        "            out['not_admitted'].append({'path': p, 'declared_kinds': sorted(kinds)})\n",
        "            out['not_admitted']  # 变异：漏项不报\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **形态不符不报** ⇒ ⇒ 累计量被偷换成等值声明
    'S5152_02_kind_mismatch_dropped': (
        "        if want not in kinds:\n",
        "        if False:\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **读不到准入册被折成「合规」** ⇒ ⇒ 静悄悄的假绿
    'S5152_03_missing_registry_folded_into_green': (
        "    if not isinstance(admission, dict):\n        out['verdict'] = 'UNREADABLE'\n",
        "    if not isinstance(admission, dict):\n        out['verdict'] = 'CONSISTENT'\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **空册子被折成「合规」** ⇒ ⇒ 空 ≠ 全都合规
    'S5152_04_empty_registry_folded_into_green': (
        "        out['verdict'] = 'UNREADABLE'\n        out['detail'] = ('\u26a0 **\u51c6\u5165\u518c\u91cc\u6ca1\u6709\u8def\u5f84\u8868** \u21d2 \u21d2 **\u4e0d\u53ef\u5224**'\n",
        "        out['verdict'] = 'CONSISTENT'\n        out['detail'] = ('\u26a0 **\u51c6\u5165\u518c\u91cc\u6ca1\u6709\u8def\u5f84\u8868** \u21d2 \u21d2 **\u4e0d\u53ef\u5224**'\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **「不可判」开始约束形态** ⇒ ⇒ 「这台机读不到」被当成等值主张
    'S5152_05_undecidable_constrains_the_kind': (
        "        if d.get('value') == UNDECIDABLE_VALUE:\n            continue\n",
        "        if False:\n            continue\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **已退出被当成红** ⇒ ⇒ 正常的退出动作被误判成事故
# ⚠ §5.157: 已退出被当成红 ⇒ ⇒ 正常的退出动作被误判成事故
    'S5152_06_retired_treated_as_red': (
        "    bad = bool(out['not_admitted'] or out['kind_mismatch']\n               or out['class_mismatch'] or out['companion_missing']\n               or out['companion_mismatch'])\n",
        "    bad = bool(out['not_admitted'] or out['kind_mismatch']\n               or out['class_mismatch'] or out['companion_missing']\n               or out['companion_mismatch'] or out['retired'])\n",
        'scripts/declaration_admission.py'),
# ⚠⚠⚥⚠⚣ **下限被当成等值** ⇒ ⇒ 只增就红（下限机制整个失效）
    'S5152_07_floor_treated_as_equal': (
        "            state = 'MATCH' if measured >= declared else REGRESSED_STATE\n",
        "            state = 'MATCH' if measured == declared else 'MISMATCH'\n",
        'scripts/_declared_vs_measured.py'),
# ⚠⚠⚥⚠⚣ **跌破下限被折成一致** ⇒ ⇒ 缩水（真事故）没人知道
    'S5152_08_regression_folded_into_match': (
        "            state = 'MATCH' if measured >= declared else REGRESSED_STATE\n",
        "            state = 'MATCH'\n",
        'scripts/_declared_vs_measured.py'),
# ⚠⚠⚥⚠⚣ **下限恰好等于时也判红** ⇒ ⇒ 下限的语义被做成了严格大于
    'S5152_09_floor_boundary_becomes_strict': (
        "            state = 'MATCH' if measured >= declared else REGRESSED_STATE\n",
        "            state = 'MATCH' if measured > declared else REGRESSED_STATE\n",
        'scripts/_declared_vs_measured.py'),
# ⚠⚠⚥⚠⚣ **形态在解析时被丢掉** ⇒ ⇒ 下限被当成等值
    'S5152_10_floor_marker_ignored_in_the_parser': (
        "            if it.group('op') == FLOOR_PREFIX:\n                kind = FLOOR_KIND\n",
        "            if False:\n                kind = FLOOR_KIND\n",
        'scripts/_declared_vs_measured.py'),
# ⚠⚠⚥⚠⚣ **折叠的键不带形态** ⇒ ⇒ 同一路径同一机器两种形态不判自相矛盾
    'S5152_11_kind_dropped_from_the_conflict_key': (
        "        by_pm.setdefault((k[0], k[1]), set()).add((k[2], k[3]))\n",
        "        by_pm.setdefault((k[0], k[1]), set()).add((k[2], k[2]))\n",
        'scripts/_declared_vs_measured.py'),
# ⚠ §5.158: 形态与语义对不上不报 ⇒ ⇒ 「下限只许给累计量」被绕过
    'S5152_12_class_mismatch_dropped': (
        "        if not isinstance(cls, str) or cls not in allowed:\n",
        "        if False:\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.158: 没写语义分类被折成合规 ⇒ ⇒ 不可判被说成没问题
    'S5152_13_missing_class_folded_into_green': (
        "        cls = entry.get('class')\n",
        "        cls = entry.get('class')\n        cls = cls or ('累计事件' if want == FLOOR_KIND else '存在量状态')\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.158: 所有语义分类都放行 ⇒ ⇒ 形态校核整个失效
    'S5152_14_every_class_allowed': (
        "        allowed = FLOOR_CLASSES if want == FLOOR_KIND else EQUAL_CLASSES\n",
        "        allowed = FLOOR_CLASSES + EQUAL_CLASSES\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.158: 形态与语义不符不判红 ⇒ ⇒ 只报不判 ⇒ 没人管
# ⚠ §5.158: 形态与语义不符不判红 ⇒ ⇒ 只报不判 ⇒ 没人管
    'S5152_15_class_mismatch_not_red': (
        "    bad = bool(out['not_admitted'] or out['kind_mismatch']\n               or out['class_mismatch'] or out['companion_missing']\n               or out['companion_mismatch'])\n",
        "    bad = bool(out['not_admitted'] or out['kind_mismatch']\n               or out['companion_missing']\n               or out['companion_mismatch'])\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.159: 同伴缺项不报 ⇒ ⇒ 「变了怎么办没人定」没人知道
    'S5152_16_companion_missing_dropped': (
        "            out['companion_missing'].append(p)\n",
        "            pass  # 变异：缺项不报\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.159: 同伴不同族不判红 ⇒ ⇒ 并排看看不出病因也没人管
    'S5152_17_companion_family_check_removed': (
        "            if fam != cfam:\n",
        "            if False:\n",
        'scripts/declaration_admission.py'),
# ⚠ §5.159: 没有同伴表被折成「有同伴」 ⇒ ⇒ 不可判被说成合规
    'S5152_18_companion_table_folded_into_green': (
        "        out['companion_state'] = 'UNREADABLE'\n",
        "        out['companion_state'] = 'READ'\n",
        'scripts/declaration_admission.py')}

S5150_MUTS = {

# ⚠⚠⚥⚠▣ **⚠ 「声明与实测不一致」被折成空** ⇒ ⇒ 声明腐判不出来
    'S5150_01_mismatch_folded_into_empty': (
        "        if check.get('state') == MISMATCH_STATE:\n            out.append(check.get('path'))\n",
        "        if False:\n            out.append(check.get('path'))\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「归别的探针管」被当成「判过的」** ⇒ ⇒ 全不可判被误判成「没漂」
    'S5150_02_unknown_metric_counted_as_judged': (
        "        if check.get('state') != UNKNOWN_STATE:\n            judged += 1\n",
        "        if True:\n            judged += 1\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「声明腐」被降级成「不是声明腐」** ⇒ ⇒ 形态被折
    'S5150_03_declaration_drift_downgraded': (
        "        return ATTR_DECLARATION, '这个探针的声明面有 %d 条声明与实测不一致' % len(mismatches), mismatches\n",
        "        return ATTR_NOT_DECLARATION, '这个探针的声明面有 %d 条声明与实测不一致' % len(mismatches), mismatches\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「不是声明腐」被降级成「不可判」** ⇒ ⇒ 说得清的那部分被折掉
    'S5150_04_not_declaration_downgraded': (
        "    return ATTR_NOT_DECLARATION, '这个探针的声明面没有不一致 ⇒ 红不在声明侧', []\n",
        "    return ATTR_UNJUDGEABLE, '这个探针的声明面没有不一致 ⇒ 红不在声明侧', []\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「全是归别的探针管」被折成「不是声明腐」** ⇒ ⇒ 「判不了」被说成「没漂」
    'S5150_05_all_unknown_folded_into_not_declaration': (
        "    if not judged:\n        return ATTR_UNJUDGEABLE, REASON_ALL_UNKNOWN, []\n",
        "    if not judged:\n        return ATTR_NOT_DECLARATION, REASON_ALL_UNKNOWN, []\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 非声明漂移面被当成声明腐** ⇒ ⇒ 形态被猜
    'S5150_06_non_drift_face_treated_as_declaration': (
        "        return ATTR_UNJUDGEABLE, REASON_NOT_DRIFT_FACE, []\n",
        "        return ATTR_DECLARATION, REASON_NOT_DRIFT_FACE, []\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 采集键拼错** ⇒ ⇒ 全部被判成「采不到」
    'S5150_07_collect_key_mismatch': (
        "        body = collected.get('%s.py' % probe)\n",
        "        body = collected.get(probe)\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 观测读不到被折成「不可判」** ⇒ ⇒ 读不到被藏掉
    'S5150_08_unreadable_observations_folded_into_readable': (
        "        out['error'] = '观测快照读不到：%s' % reason\n",
        "        out['error'] = ''\n        out['readable'] = True\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 可归因率被折成 100%** ⇒ ⇒ 「说不清」部分被藏掉
    'S5150_09_attributable_rate_folded_to_full': (
        "        'attributable_rate': (judged / len(faces)) if faces else None,\n",
        "        'attributable_rate': 1.0 if faces else None,\n",
        'scripts/red_attribution_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 形态对但名单被丢掉** ⇒ ⇒ 「哪一条声明腐」不知道
    'S5150_10_mismatched_paths_dropped': (
        "        return ATTR_DECLARATION, '这个探针的声明面有 %d 条声明与实测不一致' % len(mismatches), mismatches\n",
        "        return ATTR_DECLARATION, '这个探针的声明面有 %d 条声明与实测不一致' % len(mismatches), []\n",
        'scripts/red_attribution_audit.py')}


S5149_MUTS = {

# ⚠⚠⚥⚠▣ **⚠ 直查活表查空被折成空** ⇒ ⇒ 「人查会查空」的规模不看见
    'S5149_01_direct_lookup_miss_folded_into_empty': (
        "        direct_miss = [k for k in keys if k not in sem_keys]\n",
        "        direct_miss = []\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 真断链被折成空** ⇒ ⇒ 断链没人看见
    'S5149_02_mapped_miss_folded_into_empty': (
        "            if face not in sem_keys:\n                mapped_miss.append(key)\n",
        "            if False:\n                mapped_miss.append(key)\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 断链被降级成「只是拼法不同」** ⇒ ⇒ 假绿
    'S5149_03_break_state_downgraded_to_split': (
        "        if mapped_miss:\n            state = KEY_BROKEN\n",
        "        if mapped_miss:\n            state = KEY_SPLIT\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「无观测记录」被折成「只是拼法不同」** ⇒ ⇒ 登记了却从未观测过没人看见
    'S5149_04_no_observation_folded_into_split': (
        "        elif no_obs:\n            state = KEY_NO_OBS\n",
        "        elif no_obs:\n            state = KEY_SPLIT\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 假账（登记了但算不红）被折成空** ⇒ ⇒ 已修未销账不看见
    'S5149_05_stale_entry_folded_into_empty': (
        "        stale = sorted(set(stored) - set(recomputed))\n",
        "        stale = []\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 漏登的真红被折成空** ⇒ ⇒ 真事故被藏掉
    'S5149_06_unregistered_red_folded_into_empty': (
        "        unregistered = sorted(set(recomputed) - set(stored))\n",
        "        unregistered = []\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 守恒漂被折成「一致」** ⇒ ⇒ 假绿
    'S5149_07_drift_state_downgraded_to_consistent': (
        "        state = CONSISTENT if not stale and not unregistered else DRIFT\n",
        "        state = CONSISTENT\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 从没被测过的面被折成空** ⇒ ⇒ 盲区不看见
    'S5149_08_uncovered_face_folded_into_empty': (
        "        uncovered = sorted(sem_keys - covered)\n",
        "        uncovered = []\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「测观指纹缺失」被折成「可核」** ⇒ ⇒ 「已知红缺必要字段」这件事消失
    'S5149_09_missing_fingerprint_counted_as_verifiable': (
        "            if isinstance(call, dict) and call.get(FINGERPRINT_FIELD):\n",
        "            if True:\n",
        'scripts/accepted_red_link_audit.py'),
# ⚠⚠⚥⚠▣ **⚠ 「调用次数」被当成「覆盖的面数」** ⇒ ⇒ 两个数被折成一个
    'S5149_10_call_count_used_as_face_count': (
        "        covered = set()\n",
        "        covered = set(calls.keys())\n",
        'scripts/accepted_red_link_audit.py')}


S5148_MUTS = {

# ⚠⚠⚥⚠▣ **同一个路径的多处声明被「后写的盖掉先写的」⇒ ⇒ 声明面自相矛盾检不出来**
    'S5148_01_later_declaration_overwrites_earlier': (
        "        slot = out.setdefault(claim['path'], {})\n"
        "        slot.setdefault(claim['machine'], []).append(claim['value'])\n",
        "        out[claim['path']] = {claim['machine']: [claim['value']]}\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **「不可判」这个声明值被当成漂 ⇒ ⇒ 合法的「这台机读不到」被误判成腐**
    'S5148_02_undecidable_value_counted_as_drift': (
        "            if value != UNDECIDABLE_VALUE and value != measured:\n",
        "            if value != measured:\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **实测读不到被折成「一致」⇒ ⇒ 假绿（⚠ 读不到 ≠ 一致，§5.60）**
    'S5148_03_unmeasurable_folded_into_intact': (
        "    if measured is None:\n        return 'UNJUDGEABLE', detail\n",
        "    if measured is None:\n        return 'INTACT', detail\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **漂移被折成「一致」⇒ ⇒ 那条真腐就被放过**
    'S5148_04_drift_folded_into_intact': (
        "    if detail['drift_machines']:\n        return 'DRIFT', detail\n",
        "    if detail['drift_machines']:\n        return 'INTACT', detail\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **登记项里那个「谁算」的函数被忽略 ⇒ ⇒ 一条都算不出来 ⇒ ⇒ 那面没人守**
    'S5148_05_registered_function_ignored': (
        "    fn = getattr(mod, func_name, None)\n",
        "    fn = None\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **「没人认领」的声明被折成空 ⇒ ⇒ 拼错的路径没人看见**
    'S5148_06_unclaimed_reported_as_empty': (
        "    unclaimed = sorted(declared_paths - claimed)\n",
        "    unclaimed = []\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **「被两个探针认领」被折成没有 ⇒ ⇒ 静默错配没人看见**
    'S5148_07_double_claim_reported_as_none': (
        "    double_claimed = sorted(p for p, owners in claim_map.items() if len(owners) > 1)\n",
        "    double_claimed = sorted(p for p, owners in claim_map.items() if len(owners) > 99)\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **在册红的「声明漂移类」不算 ⇒ ⇒ 那条真腐（在册红里）就看不见了**
    'S5148_08_accepted_red_declaration_class_dropped': (
        "        drift = [f for f in faces if '--fail-on-declaration-drift' in f]\n",
        "        drift = []\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **认领探针数被折成 0 ⇒ ⇒ 归属面看着像「没人管」**
    'S5148_09_claimer_count_reported_as_zero': (
        "            'claimer_probes': claimers,\n",
        "            'claimer_probes': 0,\n",
        'scripts/declared_surface_audit.py'),
# ⚠⚠⚥⚠▣ **实测读不到被折成 0 ⇒ ⇒ 假红（⚠ 读不到 ≠ 0，§5.60）**
    'S5148_10_unmeasurable_folded_into_zero': (
        "        return (None, err) if err else (value, None)\n",
        "        return (0, None) if err else (value, None)\n",
        'scripts/declared_surface_audit.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.163 的层**：本机运行态快照的体检
#   ⚠ **这一层测的是【机器相对 ＋ 四态不许折 ＋ 瞬时量不判漂】** ——
#   ⚠ **不是「数字对不对」** ⇒ ⇒ **数字会自己变** ⇒ ⇒ **判据只能管【形状与纪律】**
S5153_MUTS = {
    # ⚠⚠⚥⚠▣ **不可判被折成别的** —— ⚠ 声明缺字段 / 实测读不到
    #   ⇒ ⇒ ⚠ 那两种情况**本来是 UNJUDGEABLE** ⇒ ⇒ ⚠ 被折成别的 ⇒ ⇒ ⚠ **假绿**
    'S5153_01_the_unjudgeable_branch_dropped': (
        "    if declared is None or measured is None:",
        "    if False:",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **机器归属被忽略** —— ⚠ 拿【第一台机】的那一份去对账
    #   ⇒ ⇒ ⚠ **跨机对账** ⇒ ⇒ ⚠ §5.149 的射程纪律被破
    'S5153_02_the_machine_lookup_ignores_the_node': (
        "    entry = machines.get(node)",
        "    entry = next(iter(machines.values()), None)",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **余量被写死** —— ⚠ `other` 那一格恒为 0 ⇒ ⇒ ⚠ **不归类的调度看不见了**
    'S5153_03_the_unclassified_crontab_count_hardcoded_to_zero': (
        "    out['other'] = out['total'] - sum(out[k] for k, _ in CRONTAB_BUCKETS)",
        "    out['other'] = 0",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **前缀写错** —— ⚠ `com.local.` 数成了 `com.fleetops.`
    #   ⇒ ⇒ ⚠ 那一格恒为 0 ⇒ ⇒ ⚠ **「本机装了几个自己的 LaunchAgent」判不出来**
    'S5153_04_the_com_local_prefix_mixed_up': (
        "        'com_local_count': sum(1 for n in names if n.startswith('com.local.')),",
        "        'com_local_count': sum(1 for n in names if n.startswith('com.fleetops.')),",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **名录比的是顺序** —— ⚠ 同一组名字换个顺序就判漂 ⇒ ⇒ ⚠ **假红**
    'S5153_05_the_name_set_comparison_became_order_sensitive': (
        "                         sorted(dec_names), sorted(mea_names),",
        "                         dec_names, mea_names,",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **注释被算成调度** —— ⚠ crontab 的注释行也进计数 ⇒ ⇒ ⚠ **条数虚高**
    'S5153_06_the_crontab_comments_counted_as_jobs': (
        "    return [ln for ln in text.split('\\n') if ln.strip() and not ln.strip().startswith('#')]",
        "    return [ln for ln in text.split('\\n') if ln.strip()]",
        'scripts/runtime_snapshot_audit.py'),
    # ⚠⚠⚥⚠▣ **漂了不报** —— ⚠ 整体裁决里 DRIFT 那一支被去掉
    #   ⇒ ⇒ ⚠ **漂了也说成好** ⇒ ⇒ ⚠ 整个体检变成恒绿
    'S5153_07_the_drift_branch_dropped_from_the_verdict': (
        "    if any(r['state'] == DRIFT for r in rows):",
        "    if False:",
        'scripts/runtime_snapshot_audit.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.164 的层**：只读体检的读数包
#   ⚠ **这一层测的是【四态不许折 ＋ 退出码不承载红不红 ＋ 清单不许带判红旗标】** ——
#   ⚠ **不是「读数对不对」** ⇒ ⇒ **读数会自己变** ⇒ ⇒ **判据只能管【形状与纪律】**
S5154_MUTS = {
    # ⚠⚠⚥⚠▣ **「退出码非 0」被折成「有读数」** —— ⚠ 那是【有话要说】
    #   ⇒ ⇒ ⚠ 被折成 READING ⇒ ⇒ ⚠ **那件话就没人看见了** ⇒ ⇒ ⚠ **假绿**
    'S5154_01_the_nonzero_state_folded_into_reading': (
        "        out['state'] = NONZERO",
        "        out['state'] = READING",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **「不可判」被折成「有读数」** —— ⚠ 起不来 / 超时
    #   ⇒ ⇒ ⚠ **不可判 ≠ 没坏** ⇒ ⇒ ⚠ 被折成 READING ⇒ ⇒ ⚠ **假绿**
    'S5154_02_the_unjudgeable_branch_dropped': (
        "        out['state'] = UNJUDGEABLE",
        "        out['state'] = READING",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **「本次没跑」被折成「有读数」** —— ⚠ 需要额外参数的那一条
    #   ⇒ ⇒ ⚠ 被折成 READING ⇒ ⇒ ⚠ **「没跑」被读成「跑了且没问题」**
    'S5154_03_the_skipped_branch_dropped': (
        "        out['state'] = SKIPPED",
        "        out['state'] = READING",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **跳过的原因被丢掉** —— ⚠ 「本次没跑」必须说清为什么
    #   ⇒ ⇒ ⚠ 原因没了 ⇒ ⇒ ⚠ **「没跑」与「跑不动」分不开**
    'S5154_04_the_skip_reason_dropped': (
        "        out['note'] = entry.get('skip_reason') or '⚠ 本次没跑'",
        "        out['note'] = None",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **输出解不开被折成【空读数】** —— ⚠ 那不是「没有读数」
    #   ⇒ ⇒ ⚠ 是【读数解不开】⇒ ⇒ ⚠ **解不开 ≠ 空** ⇒ ⇒ ⚠ 原文必须留着
    'S5154_05_the_unparseable_output_folded_into_an_empty_payload': (
        "    payload = _parse_json(stdout)",
        "    payload = {}",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **`--only` 过滤被忽略** —— ⚠ 挑一个跑变成了全跑
    #   ⇒ ⇒ ⚠ 「只想看一条」的人拿到的是【另一台机上的另一次读数】
    'S5154_06_the_only_filter_ignored': (
        "        if only and name not in only:",
        "        if False:",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **计数没累加** —— ⚠ 四态各数各的
    #   ⇒ ⇒ ⚠ 计数为 0 ⇒ ⇒ ⚠ **「29 条读数」被读成「一条都没有」**
    'S5154_07_the_counts_are_not_accumulated': (
        "    for row in results:\n        counts[row['state']] = counts.get(row['state'], 0) + 1",
        "    for row in results:\n        pass",
        'scripts/daily_readings.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.165：知识域的变更对账**（⚠ 判据 = 变更对账体检的合同测试）
#   ⚠ **这一层测的是「四态不许折」** —— ⚠ 尤其是
#   ⚠ **「第一次」不许折成「对上了」**（⚠ 没有上一次时那句话是**假的**）
S5155_MUTS = {
    # ⚠⚠⚥⚠▣ **「第一次」被折成「对上了」** —— ⚠ 文件侧的状态
    #   ⇒ ⇒ ⚠ 没有上一次时 `COMPARED` 是一句**假话**
    'S5155_01_the_first_run_folded_into_compared': (
        "report['files_state'] = COMPARED if previous is not None else BASELINE_WRITTEN",
        "report['files_state'] = COMPARED",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **整体裁决把「第一次」折成「对上了」** —— ⚠ 顶层那一层
    #   ⇒ ⇒ ⚠ 于是「没有可比的上一次」被读成「对上了」
    'S5155_02_the_overall_state_folded_baseline_written_into_compared': (
        "    if files_state == BASELINE_WRITTEN:\n        return BASELINE_WRITTEN",
        "    if files_state == BASELINE_WRITTEN:\n        return COMPARED",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **两侧都不可判被折成「没变」** —— ⚠ 那是最贵的一种折
    #   ⇒ ⇒ ⚠ **不可判 ≠ 没变** ⇒ ⇒ ⚠ 被折成 COMPARED ⇒ ⇒ **假绿**
    'S5155_03_the_unjudgeable_on_both_sides_folded_into_compared': (
        "    if files_state == UNJUDGEABLE and ledger_state == UNJUDGEABLE:\n"
        "        return UNJUDGEABLE",
        "    if files_state == UNJUDGEABLE and ledger_state == UNJUDGEABLE:\n"
        "        return COMPARED",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **一侧不可判被折成「对上了」** —— ⚠ 降级那一支
    #   ⇒ ⇒ ⚠ **算出了差也不许说成「对上了」**
    'S5155_04_the_degraded_branch_dropped': (
        "    if UNJUDGEABLE in (files_state, ledger_state):\n        return DEGRADED",
        "    if UNJUDGEABLE in (files_state, ledger_state):\n        return COMPARED",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **账本读不到被折成「0 条变更」** —— ⚠ 那是最像真的那个假
    #   ⇒ ⇒ ⚠ 「读不到」⇒ ⇒ 不可判 ⇒ ⇒ **不许报 0**
    'S5155_05_the_unreadable_ledger_folded_into_zero_changes': (
        "    if not path.is_file():\n        return None, '⚠ 账本不存在：%s' % path",
        "    if not path.is_file():\n"
        "        return {'entries': [], 'count': 0, 'domains': {}, 'statuses': {},\n"
        "                'last': None}, None",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **域清单读不到被折成空列表** —— ⚠ 空列表会被读成「一个域都没有」
    #   ⇒ ⇒ ⚠ **空列表 ≠ 读不到** ⇒ ⇒ ⚠ 那是 §5.160 刚治过的形状
    'S5155_06_the_unreadable_domain_list_folded_into_an_empty_list': (
        "    if not dirs:\n        return None, '⚠ 注册表读到了，但一个单位域都没有'",
        "    if not dirs:\n        return [], None",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **只取单位域那一族被破坏** —— ⚠ 家庭域 / 个人域被算进来
    #   ⇒ ⇒ ⚠ 这一本账就**混进了别的域的文件** ⇒ ⇒ 差值全是假的
    'S5155_07_the_unit_domain_filter_dropped': (
        "        if data_class != UNIT_CLASS:\n            continue",
        "        if data_class != UNIT_CLASS:\n            pass",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **「新增」算成了「两边都有」** —— ⚠ 差值方向反了
    #   ⇒ ⇒ ⚠ 加了什么被读成「没加什么」
    'S5155_08_the_added_set_computed_as_the_intersection': (
        "    added = sorted(set(new) - set(old))",
        "    added = sorted(set(new) & set(old))",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **基线解不开被折成「上一次存在」** —— ⚠ 于是「什么都没变」
    #   ⇒ ⇒ ⚠ 一份解不开的基线 ⇒ ⇒ 不许被当成「空的基线」
    'S5155_09_the_unreadable_baseline_folded_into_an_empty_previous_one': (
        "    except (ValueError, TypeError, OSError):\n        return None, None",
        "    except (ValueError, TypeError, OSError):\n        return {}, {}",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **退出码开始承载「红不红」** —— ⚠ 体检只产读数
    #   ⇒ ⇒ ⚠ 退出码一红 ⇒ ⇒ cron 会因为某个体检失败而报警 ⇒ ⇒ 越权
    'S5155_10_the_exit_code_started_carrying_red_or_not_red': (
        "    return 0\n",
        "    return 1\n",
        'scripts/documents_change_audit.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.168 的层**：⚠ 「日常入口的覆盖面」
#   ＋ ⚠ **五态不许折**（⚠ `COVERED` / `COVERED_SKIPPED` / `MISSING` / `OUT_OF_RULE` / `EXTRA`）
#   ＋ ⚠ **「跳过了」必须写清原因**（⚠ 空原因不算认领）
#   ＋ ⚠ **「调到了」≠「读到了」**（⚠ 退出码 0 而没给机读读数 ⇒ ⇒ 有自己的状态）
#   ＋ ⚠ **候选集不许从清单反推**（⚠ 否则它自证清白 ⇒ ⇒ 永远抓不到洞）
#   ＋ ⚠ **差值清单封顶而计数不封顶**（⚠ 截断必须看得见）
# ⚠ **一层跨三个文件**（⚠ 覆盖面体检 ＋ 读数包 ＋ 差值对账）
S5156_MUTS = {
    # ⚠⚠⚥⚠▣ **「没被认领」被折成「覆盖」** —— ⚠ 那就是那个洞本身
    #   ⇒ ⇒ ⚠ 清单里少一条 ⇒ ⇒ 读数永远不刷新 ⇒ ⇒ 而判据说「全覆盖」
    'S5156_01_the_missing_folded_into_covered': (
        "                'state': MISSING,",
        "                'state': COVERED,",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「登记跳过」被折成「覆盖」** —— ⚠ 「跳过」与「跑过」是两件事
    #   ⇒ ⇒ ⚠ 归因读数不会每天刷新 ⇒ ⇒ 而包里说它跑过了
    'S5156_02_the_declared_skip_folded_into_covered': (
        "            state = COVERED_SKIPPED",
        "            state = COVERED",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **空原因也算了认领** —— ⚠ 「跳过了」却说不出为什么
    #   ⇒ ⇒ ⚠ 那个跳过的理由没了 ⇒ ⇒ 而清单看起来是齐的
    'S5156_03_an_empty_skip_reason_counted_as_acknowledged': (
        "            'skip_reason_present': bool(reason),",
        "            'skip_reason_present': True,",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「读没读到」恒为真** —— ⚠ **「调到了却读不到」彻底隐形**
    #   ⇒ ⇒ ⚠ 清单里一条都不带 `--json` ⇒ ⇒ 包里 payload 全是 `null`
    #   ⇒ ⇒ ⚠ 而判据说「读数都落进包里了」
    'S5156_04_the_reading_capture_always_true': (
        "    return JSON_FLAG in [str(a) for a in args]",
        "    return True",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **陈旧条目被折成「规则盲区」** —— ⚠ 一个是【指错了】，一个是【规则没覆盖】
    #   ⇒ ⇒ ⚠ 清单指向的文件没了 ⇒ ⇒ 而它报成「盲区」⇒ ⇒ 没人去清
    'S5156_05_the_stale_entry_folded_into_out_of_rule': (
        "        state = OUT_OF_RULE if exists else EXTRA",
        "        state = OUT_OF_RULE",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **额外候选不并进候选集** —— ⚠ 规则 2 变成一句空话
    #   ⇒ ⇒ ⚠ 靠命名兜底的那些（⚠ `declaration_admission`）⇒ ⇒ 又漏了
    'S5156_06_the_extra_candidates_dropped': (
        "    return (set(candidate_paths(root, globs)) | set(extra_candidate_paths())) - non_candidates",
        "    return (set(candidate_paths(root, globs))) - non_candidates",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「本次不跑」的适用性被折成「没读到」** —— ⚠ 三态折成两态
    #   ⇒ ⇒ ⚠ 本次不跑 ⇒ ⇒ 不适用 ⇒ ⇒ 而它被说成「读了但没有」
    'S5156_07_the_not_applicable_folded_into_not_captured': (
        "    if args is None:\n        return None\n",
        "    if args is None:\n        return False\n",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **裁决不看形状面** —— ⚠ 「调到了却读不到」不影响裁决
    #   ⇒ ⇒ ⚠ 那个洞存在时判据仍然说 `COMPLETE`
    'S5156_08_the_verdict_ignores_the_reading_shape': (
        "                                  and not acknowledged_without_reading\n",
        "",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「退出码 0 而没有读数」被折回「有读数」** —— ⚠ §5.164 那个折回来了
    #   ⇒ ⇒ ⚠ 一个什么都没吐的工具又会被算成「有读数」
    'S5156_09_the_no_reading_state_folded_back_into_reading': (
        "        out['state'] = NO_READING",
        "        out['state'] = READING",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **截断被藏起来** —— ⚠ 清单短了却不说
    #   ⇒ ⇒ ⚠ 差了几万个条目 ⇒ ⇒ 而读数说「没截」
    'S5156_10_the_truncation_hidden': (
        "            'truncated': {'added': len(cut_added) < len(added),",
        "            'truncated': {'added': False,",
        'scripts/documents_change_audit.py'),
    # ⚠⚠⚥⚠▣ **计数跟着截断一起变小** —— ⚠ 计数必须永远精确
    #   ⇒ ⇒ ⚠ 「变了 19,535 个」会被读成「变了 200 个」
    'S5156_11_the_counts_followed_the_truncation': (
        "            'added_count': len(added), 'removed_count': len(removed),",
        "            'added_count': len(cut_added), 'removed_count': len(cut_removed),",
        'scripts/documents_change_audit.py'),
}



# ⚠⚠⚥⚠▣⚠▣ **§5.169 的层**：⚠ 「归属不许是隐式的」
#   ＋ ⚠ **四类要盖住整个 `scripts/` 目录**（⚠ 候选 · 探针 · 私有实现 · 显式射程外）
#   ＋ ⚠ **「射程外」优先于命名约定**（⚠ 否则那张表形同虚设）
#   ＋ ⚠ **留存封顶**（⚠ 剪最旧的 · 不许碰 `latest.json` · 剪了要写出来）
#   ＋ ⚠ **回执四态**（⚠ `COMPARED` / `FIRST_RUN` / `UNJUDGEABLE` / `DEGRADED`）
# ⚠ **一层跨三个文件**（⚠ 覆盖面体检 ＋ 读数包 ＋ 回执）
S5157_MUTS = {
    # ⚠⚠⚥⚠▣ **「归属没人判」被折成「不在射程内」** —— ⚠ 那是最贵的一种折
    #   ⇒ ⇒ ⚠ 一个谁都没盖住的脚本 ⇒ ⇒ 而它报成「故意排除」⇒ ⇒ **没人会去登记它**
    'S5157_01_the_unclassified_folded_into_non_candidate': (
        "            kind = UNCLASSIFIED",
        "            kind = 'NON_CANDIDATE'",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「射程外」不再推翻命名约定** —— ⚠ 于是同一个脚本两头都算
    #   ⇒ ⇒ ⚠ 它既是候选、又是射程外 ⇒ ⇒ **清单到底该不该有它 ⇒ ⇒ 没人说得清**
    'S5157_02_the_non_candidate_table_stopped_overriding_the_convention': (
        "    non_candidates = {rel for rel, _ in DECLARED_NON_CANDIDATES}\n"
        "    return (set(candidate_paths(root, globs)) | set(extra_candidate_paths())) - non_candidates",
        "    non_candidates = {rel for rel, _ in DECLARED_NON_CANDIDATES}\n"
        "    return (set(candidate_paths(root, globs)) | set(extra_candidate_paths()))",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **裁决不看「归属没人判」** —— ⚠ 于是漏登记的脚本不影响裁决
    #   ⇒ ⇒ ⚠ 目录面漏一个 ⇒ ⇒ 而判据说「全覆盖」
    'S5157_03_the_verdict_ignores_the_unclassified_scripts': (
        "                                  and not unclassified\n",
        "",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **留存被折成空操作** —— ⚠ 于是包还是一天比一天大
    #   ⇒ ⇒ ⚠ 「留存策略已落地」这句话是**假话**
    # ⚠⚠⚥ **⚠ §5.171：这一步提为共享实现**（⚠ `scripts/_retention.py`）
    #   ⇒ ⇒ **⇒ 锚点跟着真值走**（⚠ 否则点失效＝假绿）
    # ⚠⚠⚥ **⚠ §5.172：剪枝内核提成 `_prune`（⚠ 文件与目录共用那一套）**
    #   ⇒ ⇒ **⇒ 变量名跟着真值走**（⚠ `files` → `entries`）⇒ ⇒ **锚点也必须跟着走**
    'S5157_04_the_prune_folded_into_a_no_op': (
        "    doomed = entries[:max(0, len(entries) - limit)]",
        "    doomed = []",
        'scripts/_retention.py'),
    # ⚠⚠⚥⚠▣ **剪的范围扩大成【整个目录】** —— ⚠ `latest.json` 会被剪掉
    #   ⇒ ⇒ ⚠ 那是最新的那一份的另一个名字 ⇒ ⇒ **剪掉它就等于剪掉今天**
    # ⚠⚠⚥ **⚠ §5.171：族名由调用方给出**（⚠ 共享实现不再自己写死 `readings-*.json`）
    #   ⇒ ⇒ **⇒ 锚点跟着真值走**
    'S5157_05_the_prune_widened_to_the_whole_directory': (
        "    return _retention.prune_family(out_dir, 'readings-*.json', keep, incoming_name)",
        "    return _retention.prune_family(out_dir, '*.json', keep, incoming_name)",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **「剪了几份」被写成 0** —— ⚠ 剪了却不说
    #   ⇒ ⇒ ⚠ 留存回执在撒谎 ⇒ ⇒ **而它是那份回执的一部分**
    # ⚠⚠⚥ **⚠ §5.171：这一步提为共享实现**（⚠ `scripts/_retention.py`）
    'S5157_06_the_pruned_count_lies': (
        "            'pruned_count': len(pruned['pruned']),",
        "            'pruned_count': 0,",
        'scripts/_retention.py'),
    # ⚠⚠⚥⚠▣ **回执那一步被拆掉** —— ⚠ **「有读数、没回执」原样回来**
    #   ⇒ ⇒ ⚠ §5.164 ⑤ 那句话又成立了
    'S5157_07_the_receipt_step_dropped': (
        "        receipt = run_receipt(args.out)",
        "        receipt = None",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **「只有一份」被折成「对上了」** —— ⚠ 那是一句**假话**
    #   ⇒ ⇒ ⚠ 没有上一次可比 ⇒ ⇒ 而它说「没变」
    'S5157_08_the_first_run_folded_into_compared': (
        "        base['state'] = FIRST_RUN",
        "        base['state'] = COMPARED",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「读不到」被折成「对上了」** —— ⚠ **不可判 ≠ 没变**
    'S5157_09_the_unreadable_folded_into_compared': (
        "        base['state'] = UNJUDGEABLE\n"
        "        base['note'] = '⚠ 读不到新那一份 ⇒ ⇒ **不可判** ≠ 没变'",
        "        base['state'] = COMPARED\n"
        "        base['note'] = '⚠ 读不到新那一份 ⇒ ⇒ **不可判** ≠ 没变'",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「读数变了」恒为假** —— ⚠ 状态没变、载荷变了 ⇒ ⇒ **看不见**
    #   ⇒ ⇒ ⚠ 那是最容易漏的一类 ⇒ ⇒ 而 §5.168 那个洞正好在这一类
    'S5157_10_the_payload_change_always_false': (
        # ⚠⚠⚥ **⚠ §5.170：这一行的形状变了**（⚠ 原来内联算、现在提成 `full_changed`）
        # ⇒ ⇒ ⚠ **旧锚点必须跟着真值走**（⚠ 否则点失效 ⇒ ⇒ 假绿）
        "        'payload_changed': full_changed,",
        "        'payload_changed': False,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「新增」恒为 0** —— ⚠ 清单多了一条 ⇒ ⇒ **没人看见**
    'S5157_11_the_added_count_always_zero': (
        "        'added': len([r for r in rows if r['change'] == 'ADDED']),",
        "        'added': 0,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「目录面」被缩回【仓顶层】** —— ⚠ 子目录里的脚本从此【没人看得见】
    #   ⇒ ⇒ ⚠ 而「没人看得见」正是这一面要消灭的东西
    'S5157_12_the_inventory_shrank_to_the_top_level_only': (
        "    for path in sorted(scripts_dir.rglob('*.py')):",
        "    for path in sorted(scripts_dir.glob('*.py')):",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「子目录那一族」被折成「归属没人判」** —— ⚠ 子包里每一个模块都成了红
    'S5157_13_the_subpackage_layer_folded_into_unclassified': (
        "        elif not top_level and not name.endswith(CANDIDATE_NAME_SUFFIX):\n"
        "            kind = SUBDIR",
        "        elif not top_level and not name.endswith(CANDIDATE_NAME_SUFFIX):\n"
        "            kind = UNCLASSIFIED",
        'scripts/daily_reading_coverage_audit.py'),
    # ⚠⚠⚥⚠▣ **「名字像体检的」那条例外被摘掉** —— ⚠ 子目录里那个像体检的就悄悄归了子包
    #   ⇒ ⇒ ⚠ 而「名字像体检却没人管」这件事就看不见了
    'S5157_14_the_audit_like_exception_dropped': (
        "        elif not top_level and not name.endswith(CANDIDATE_NAME_SUFFIX):",
        "        elif not top_level:",
        'scripts/daily_reading_coverage_audit.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.170 的层**：⚠ 「变了」必须能拆开
#   ＋ ⚠ **比之前先判【可比】**（⚠ 不可比 ≠ 没变）
#   ＋ ⚠ **hermetic 要靠隔离**（⚠ 合同测试不许写真机状态目录）
# ⚠ **一层跨三个文件**（⚠ 回执 ＋ 读数包 ＋ 形状判据）
S5158_MUTS = {
    # ⚠⚠⚥⚠▣ **「语义变了」恒为假** —— ⚠ 于是真变化被折成「没变」
    #   ⇒ ⇒ ⚠ 而上一版的恒真数就是被这个折出来的
    'S5158_01_the_semantic_change_is_always_false': (
        "        'semantic_changed': semantic_changed,",
        "        'semantic_changed': False,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「只有钟走了」恒为假** —— ⚠ 于是那 12 条被折成「没变」
    #   ⇒ ⇒ ⚠ **不许折成「没变」**（⚠ 那是一句假话）
    'S5158_02_the_volatile_only_flag_is_always_false': (
        "            'volatile_only': bool(full_changed and not semantic_changed),",
        "            'volatile_only': False,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **易变字段表被清空** —— ⚠ 于是回到「整包摘要」那个恒真口径
    'S5158_03_the_volatile_table_was_emptied': (
        "VOLATILE_PATHS = frozenset(path for path, _reason in VOLATILE_FIELDS)",
        "VOLATILE_PATHS = frozenset()",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **剥易变字段那一步被摘掉** —— ⚠ 语义摘要 == 整包摘要
    # ⚠⚠⚥ **⚠ §5.173：这一行的形状变了**（⚠ 现在还要剥【出处面】）
    #   ⇒ ⇒ **旧锚点必须跟着真值走**（⚠ 否则点失效 ⇒ ⇒ 假绿）
    'S5158_04_the_volatile_stripping_was_removed': (
        "            if path in VOLATILE_PATHS or path in extra_paths:\n                continue",
        "            if False:\n                continue",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **缺身份被当成「一样」** —— ⚠ 于是旧包（没身份）与新包可比
    #   ⇒ ⇒ ⚠ 那正是 §5.169 踩到的那次跨树比较
    'S5158_05_a_missing_identity_counts_as_the_same': (
        "    if not e_root or not l_root:",
        "    if False:",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「不可比」被判成「可比」** —— ⚠ 跨树比较又回来了
    # ⚠⚠⚥ **⚠ §5.173：可比性现在返回三态**（⚠ `kind`）⇒ ⇒ **锚点跟着真值走**
    'S5158_06_the_incomparable_folded_into_comparable': (
        "    return (not reasons), reasons, kind",
        "    return True, reasons, kind",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **指名要比的那两份不可比 ⇒ ⇒ 被折成「对上了」**
    #   ⇒ ⇒ ⚠ 那就是拿不可比的两份说「没变」
    # ⚠⚠⚥ **⚠ §5.173：指名要比的那两份 ⇒ ⇒ 状态由【三态】决定**（⚠ 不许折）
    'S5158_07_the_named_incomparable_folded_into_compared': (
        "        base['state'] = kind",
        "        base['state'] = COMPARED",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **跳过的包被静默丢掉** —— ⚠ 于是没人知道它在那
    'S5158_08_the_skipped_bundle_was_dropped_silently': (
        "            base['skipped'].append({'path': str(candidate),\n"
        "                                    'reason': '；'.join(reasons)})",
        "            pass",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **疑似漏登记的易变字段不被点名** —— ⚠ 于是尺子自己悄悄退化没人知道
    'S5158_09_the_unregistered_volatile_suspect_was_dropped': (
        "            if VOLATILE_SUSPECT_RE.search(leaf):\n"
        "                suspects.add(path)",
        "            if False:\n"
        "                suspects.add(path)",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「变了的字段路径」不记** —— ⚠ 于是真变化只剩一个数、点不出名
    # ⚠⚠⚥ **⚠ §5.173：这一行的缩进变了**（⚠ 现在要分【出处路径】与【真变化路径】）
    #   ⇒ ⇒ **旧锚点必须跟着真值走**
    'S5158_10_the_changed_paths_were_dropped': (
        "                        changed_paths.append(path)",
        "                        pass",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **包不带身份** —— ⚠ 于是回执永远判不了可比性
    'S5158_11_the_bundle_stopped_carrying_its_identity': (
        "        'tree_root': str(tree_root if tree_root is not None else ROOT),",
        "        'tree_root': '',",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **⚠ 声明里的时间戳被登记成易变** —— ⚠ 于是【声明腐】被折成「没变」
    #   ⇒ ⇒ ⚠ **那是假绿**（⚠ 比恒真更坏）
    # ⚠⚠⚥ **⚠ §5.173：易变面搬进了真源**（⚠ `_provenance.py`）⇒ ⇒ **锚点跟着真值走**
    #   ⇒ ⇒ **⚠ 而回执从真源引 ⇒ ⇒ 这一改照样传播到回执 ⇒ ⇒ 假绿照样被抓**
    'S5158_12_a_declared_timestamp_was_registered_as_volatile': (
        "VOLATILE_FIELDS = (\n    ('provenance.measured_from',",
        "VOLATILE_FIELDS = (\n    ('baseline.declared_at',\n"
        "     '⚠ ⚠ 故意登记错：⚠ 声明里的时间戳被当成易变'),\n"
        "    ('provenance.measured_from',",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠▣ **合同测试又敢写真机状态目录了** —— ⚠ 那个破口复活
    #   ⇒ ⇒ ⚠ 于是变异跑又把临时树的包装进真包目录
    'S5158_13_the_no_write_guard_was_removed_from_the_test': (
        "                code = READINGS.main(['--only', 'no-such-audit',\n"
        "                                      '--no-write', '--out', tmp])",
        "                code = READINGS.main(['--only', 'no-such-audit'])",
        'tests/test_daily_readings.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.171 的层**：「基线腐了没人知道」⇒ ⇒ **「今天」这个输入必须真的存在**
#   ⚠ **这一层测的是【四态不许折 ＋ 两个数不许折 ＋ 陈旧度不改变裁决】** ——
#   ⚠ **不是「基线对不对」** ⇒ ⇒ **读数会自己变** ⇒ ⇒ **判据只能管【形状与纪律】**
S5159_MUTS = {
    # ⚠⚠⚥⚠▣ **「比基线更新的才算今天」被折成「都算」** —— ⚠ 于是基线自己那一份
    #   ⇒ ⇒ **比的是它自己** ⇒ ⇒ **⇒ 那个绿灯不作数**（⚠ 假绿）
    'S5159_01_the_older_observation_counted_as_today': (
        "    return new > base",
        "    return True",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **「不可判」被折成「没腐」** —— ⚠ 那是一句假话
    #   ⇒ ⇒ ⚠ 没有今天的观测 ⇒ ⇒ **不许折成「基线还好」**
    'S5159_02_the_unjudgeable_folded_into_intact': (
        "        out['verdict'] = UNJUDGEABLE",
        "        out['verdict'] = INTACT",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **基线读不到被折成「还好」** —— ⚠ 「在册红」无据 ⇒ ⇒ 闸不能上线
    'S5159_03_the_broken_baseline_folded_into_intact': (
        "        out['verdict'] = BROKEN",
        "        out['verdict'] = INTACT",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **「新出现的红」被折成 0** —— ⚠ 于是真事故候选被吞掉
    #   ⇒ ⇒ ⚠ 那正是 §5.171 实测到的 **3 条新红**（⚠ mini）
    'S5159_04_the_new_red_count_folded_into_zero': (
        "        new_red_total += len(today['machines'][machine]['new_red'])",
        "        new_red_total += 0",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **「已经不红」被折成 0** —— ⚠ 于是那 5 条假账没人销
    'S5159_05_the_stale_accounts_count_folded_into_zero': (
        "        stale_accounts_total += len(today['machines'][machine]['no_longer_red'])",
        "        stale_accounts_total += 0",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **「该销账」那个条件被摘掉** —— ⚠ 于是账务卫生与事故候选分不开
    #   ⇒ ⇒ ⚠ **两个数不许折**（⚠ §5.153 的老教训）
    'S5159_06_the_accounts_stale_condition_dropped': (
        "        if stale_accounts_total:\n"
        "            conditions.append('ACCOUNTS_STALE')",
        "        if False:\n"
        "            conditions.append('ACCOUNTS_STALE')",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **悬空的调用被折成「没有」** —— ⚠ 观测里有、语义段里没有的那条被吞掉
    'S5159_07_the_dangling_calls_folded_into_none': (
        "        if face not in (semantics or {}):",
        "        if False:",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **`--mode` 变体被当成悬空** —— ⚠ 同一个面的两种拼法是同一件事
    #   ⇒ ⇒ ⚠ 把它当两件事 ⇒ ⇒ **就是 §5.153 那个老坑**
    'S5159_08_the_mode_variant_treated_as_dangling': (
        "        face = gsa.face_key(call.get('probe'), call.get('flag'))",
        "        face = key",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **「陈旧」被折成「新鲜」** —— ⚠ 于是该刷新时没人知道
    'S5159_09_the_stale_baseline_folded_into_fresh': (
        "        return FRESH if age <= max_age else STALE",
        "        return FRESH",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **读不到时刻被折成 0 天** —— ⚠ 「不知道」被折成「刚刚」
    #   ⇒ ⇒ ⚠ **不知道 ≠ 0**（⚠ §5.60）
    'S5159_10_the_unknown_age_folded_into_zero': (
        "    if moment is None:\n        return None",
        "    if moment is None:\n        return 0.0",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **静态段漂了被折成「对得上」** —— ⚠ 源码改了、基线没跟 ⇒ 没人看见
    'S5159_11_the_static_drift_folded_into_match': (
        "    state = MATCH if not (drifted or missing or extra) else DRIFT",
        "    state = MATCH",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **内部不自洽被折成自洽** —— ⚠ 账本自己坏了 ⇒ 没人看见
    'S5159_12_the_internal_drift_folded_into_consistent': (
        "    state = arl.CONSISTENT if all(s == arl.CONSISTENT for s in states) else DRIFT",
        "    state = arl.CONSISTENT",
        'scripts/gate_baseline_audit.py'),
    # ⚠⚠⚥⚠▣ **观测产物不落盘** —— ⚠ 于是「今天」这个输入根本不存在
    #   ⇒ ⇒ ⚠ **根因就在这一步** ⇒ ⇒ 断链原样回来
    'S5159_13_the_observation_artifact_was_not_written': (
        "        with open(path, 'w', encoding='utf-8') as fh:\n"
        "            fh.write(body)",
        "        with open(path, 'w', encoding='utf-8') as fh:\n"
        "            pass",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **`latest.json` 不写** —— ⚠ 读者一眼看不到今天那一份
    'S5159_14_the_latest_pointer_stopped_being_written': (
        "        with open(latest, 'w', encoding='utf-8') as fh:\n"
        "            fh.write(body)",
        "        with open(latest, 'w', encoding='utf-8') as fh:\n"
        "            pass",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **观测产物的剪枝范围扩大成【整个目录】** —— ⚠ `latest.json` 会被剪掉
    'S5159_15_the_observation_prune_widened_to_the_whole_directory': (
        "    pruned = _retention.prune_family(base, 'faces-*.json', keep, incoming_name=name)",
        "    pruned = _retention.prune_family(base, '*.json', keep, incoming_name=name)",
        'scripts/opt_in_faces.py'),
    # ⚠⚠⚥⚠▣ **观测产物的落点搬进仓内** —— ⚠ 读数变成了「未复核报告入库」
    'S5159_16_the_observation_artifact_landed_inside_the_repo': (
        "DEFAULT_OBS_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',\n"
        "                               'work-agent', 'face-observations')",
        "DEFAULT_OBS_DIR = os.path.join(os.path.expanduser('~'), 'Project',\n"
        "                               'work-agent', 'face-observations')",
        'scripts/opt_in_faces.py'),
}


# ⚠⚠⚥⚠▣⚠▣ **§5.172 的层**：
#   ⚠ **「落了产物」≠「产物里有那味原料」**
#   ⚠ ＋ ⚠ **四态不许折** ＋ ⚠ **天花板是【上限】不是【实际可归因数】**
#   ⚠ ＋ ⚠ **缺哪几个要逐个点名** ＋ ⚠ **两种缺口不许折**（⚠ 采集侧 / 形态侧）
#   ⚠ ＋ ⚠ **【生产者 ↔ 消费者】的形状必须真的对得上**（⚠ 夹具不许验虚构形状）
S5160_MUTS = {
    # ⚠⚠⚥⚠▣ **「不可判」被折成「就绪」** —— ⚠ 那是一句假话
    #   ⇒ ⇒ **⇒ 观测读不到 ⇒ ⇒ 归因链明明跑不起来 ⇒ ⇒ 判据说「跑得通」**
    'S5160_01_the_unjudgeable_folded_into_ready': (
        "        out['verdict'] = UNJUDGEABLE",
        "        out['verdict'] = READY",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **「跑不起来」被折成「跑得通、只是有缺口」** —— ⚠ 责任方不一样
    'S5160_02_the_blocked_folded_into_partial': (
        "        out['verdict'] = BLOCKED",
        "        out['verdict'] = PARTIAL",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **缺哪几个探针被折成「一个不缺」** —— ⚠ 洞藏在角落 ⇒ ⇒ 没人看见
    'S5160_03_the_missing_probes_were_folded_into_none': (
        "    missing = sorted(p for p in expected if p not in collected)",
        "    missing = []",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **采集有洞被折成「采全了」** —— ⚠ 差被藏起来
    'S5160_04_the_collection_holes_folded_into_complete': (
        "    elif missing or misshaped:",
        "    elif False:",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **采到了空气没被点名** —— ⚠ 那份里没有声明面 ⇒ ⇒ 归因读它等于读空气
    'S5160_05_the_misshaped_probe_was_not_named': (
        "        if found is None:\n            misshaped.append(name)",
        "        if False:\n            misshaped.append(name)",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **天花板被折成【全部红面】** —— ⚠ 缺口被藏起来
    #   ⇒ ⇒ **⇒ 「够不着」的那些被算成「够得着」⇒ ⇒ 归因率被吹高**
    'S5160_06_the_ceiling_counted_every_red_face': (
        "        gap = None",
        "        gap = GAP_SHAPE",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **「没有红面」被折成「全部够得着」** —— ⚠ 分母是 0 ⇒ ⇒ 不可判
    'S5160_07_the_no_red_faces_folded_into_reachable': (
        "        state = NO_REDS",
        "        state = REACHABLE",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **采集侧的缺口被折成 0** —— ⚠ 责任方被藏起来
    'S5160_08_the_collection_gap_count_folded_into_zero': (
        "        'by_collection': len(by_collection),",
        "        'by_collection': 0,",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **「读不到」被折成「没有」** —— ⚠ 那是一句假话（⚠ §5.60）
    'S5160_09_the_unreadable_folded_into_missing': (
        "        states.append(UNREADABLE)",
        "        states.append(MISSING)",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **「该有几个探针」被折成 0** —— ⚠ 清单从实物推导这条被废掉了
    'S5160_10_the_expected_probe_list_folded_into_empty': (
        "    expected = expected_probe_names(root)",
        "    expected = []",
        'scripts/attribution_readiness_audit.py'),
    # ⚠⚠⚥⚠▣ **采集产物不落盘** —— ⚠ 于是「声明面」这个输入根本不存在
    #   ⇒ ⇒ **⇒ 根因原样回来**（⚠ 这正是 §5.172 实测到的那条病）
    'S5160_11_the_collect_artifact_was_not_written': (
        "                json.dump(body, fh, ensure_ascii=False)",
        "                pass",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥⚠▣ **文件名丢了 `.py`** —— ⚠ 消费者按 `探针名 + '.py'` 找 ⇒ ⇒ 全部采不到
    'S5160_12_the_probe_filename_lost_its_py_suffix': (
        "        filename = '%s.py.json' % probe",
        "        filename = '%s.json' % probe",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥⚠▣ **原始载荷被丢掉** —— ⚠ 于是那份采集产物里【没有声明面】
    'S5160_13_the_raw_payload_was_dropped': (
        "    if keep_payload:",
        "    if False:",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥⚠▣ **每次都写同一个目录** —— ⚠ 昨天那份会冒充今天 ⇒ ⇒ 假绿
    'S5160_14_every_run_shared_one_snapshot_dir': (
        "    name = collect_snapshot_name(stamp)",
        "    name = 'faces-fixed'",
        'scripts/declaration_drift_sweep.py'),
    # ⚠⚠⚥⚠▣ **「整个采集目录都不在」被折成「这个探针没采到」**
    #   ⇒ ⇒ **两种理由被折成一种**（⚠ 责任方不一样）
    'S5160_15_the_missing_collect_dir_folded_into_the_per_probe_reason': (
        "                and not collect_present:",
        "                and True:",
        'scripts/red_attribution_audit.py'),
    # ⚠⚠⚥⚠▣ **剪目录被改成剪文件** —— ⚠ 于是那一族快照一天比一天大
    'S5160_16_the_dir_pruning_folded_into_file_pruning': (
        "                  lambda p: p.is_dir(),",
        "                  lambda p: p.is_file(),",
        'scripts/_retention.py'),

}

# ⚠⚠⚥⚠▣⚠▣ **§5.173 的层**：「回执报的『变了』还是≈恒真的」
#   ⇒ ⇒ **【真源单一化 ＋ 出处面 ＋ 六态 ＋ 四面趋势体检】**
#   ⚠ **这一层测的是【变化不许折】** —— ⚠ 不是「数得对不对」
#   ⇒ ⇒ **真变了 / 只因出处变了 / 只有钟走了 / 自指** ⇒ ⇒ **四种不许折**
#   ⇒ ⇒ **【没带身份】与【不可比】⇒ ⇒ 两种原因不许折**
#   ⇒ ⇒ **【状态】与【能不能当趋势看】⇒ ⇒ 两个维度不许折**
S5161_MUTS = {
    # ⚠⚠⚥⚠▣ **「只因出处变了」恒为假** —— ⚠ 于是那 23 条被折进「真变了」
    #   ⇒ ⇒ **⇒ 那个数又是≈恒真的**（⚠ 真机实测踩到过的那条病）
    'S5161_01_the_environment_only_is_always_false': (
        "            'environment_only': bool(semantic_changed and not content_changed),",
        "            'environment_only': False,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「真变了」恒为假** —— ⚠ 于是真变化被折成「没变」⇒ ⇒ 假绿
    'S5161_02_the_content_change_is_always_false': (
        "            'content_changed': content_changed,",
        "            'content_changed': False,",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **出处面被清空** —— ⚠ 于是剥不掉出处 ⇒ ⇒ 那 23 条又回来了
    'S5161_03_the_environment_table_was_emptied': (
        "ENVIRONMENT_PATHS = frozenset(path for path, _reason in ENVIRONMENT_FIELDS)",
        "ENVIRONMENT_PATHS = frozenset()",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **「没带身份」被折成「不可比」** —— ⚠ 两种原因折成一个 ⇒ ⇒ 理由与事实不符
    'S5161_04_the_unidentified_folded_into_incomparable': (
        "            base['state'] = UNIDENTIFIED",
        "            base['state'] = INCOMPARABLE",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **缺身份的那一份被跳过了** —— ⚠ 于是往前找更早的
    #   ⇒ ⇒ **⇒ 中间那一截的差异就瞎了**（⚠ 真机实测：升级换版那天趋势断掉）
    'S5161_05_the_unidentified_candidate_was_skipped': (
        "                unidentified_skipped += 1",
        "                unidentified_skipped += 0",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **环境变了恒为假** —— ⚠ 于是「换环境」被悄悄吃掉 ⇒ ⇒ 剥了就忘
    'S5161_06_the_environment_change_is_always_false': (
        "    changed = bool(e and l and e != l)",
        "    changed = False",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **自指清单被清空** —— ⚠ 于是趋势体检自己的变化被算成「真变了」
    'S5161_07_the_self_referential_list_was_emptied': (
        "RECEIPT_DERIVED = ('readings_trend_audit',)",
        "RECEIPT_DERIVED = ()",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **漏登记面的 `_raw` 约定被摘掉** —— ⚠ 于是漂移不再被点名
    'S5161_08_the_raw_suffix_convention_was_dropped': (
        "RAW_SUFFIX = '_raw'",
        "RAW_SUFFIX = '_nothing'",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **漏登记面不再点名** —— ⚠ 于是尺子自己悄悄退化没人知道
    'S5161_09_the_unregistered_raw_was_never_named': (
        "        if leaf.endswith(RAW_SUFFIX):",
        "        if False:",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **环境面只看包级** —— ⚠ 于是条目级那 22 条假变化看不见
    'S5161_10_the_environment_face_ignored_the_entry_level': (
        "        'changed': bool(bundle_changed or entry_changed),",
        "        'changed': bundle_changed,",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **信任恒为「可信」** —— ⚠ 于是「不能直接当趋势看」这句话没了
    'S5161_11_the_trust_is_always_trusted': (
        "        base['trust'] = NOISY",
        "        base['trust'] = TRUSTED",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **信任恒为「不可信」** —— ⚠ 于是干净的那一轮也被说成脏
    'S5161_12_the_trust_is_always_noisy': (
        "        base['trust'] = TRUSTED",
        "        base['trust'] = NOISY",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **状态恒为「对上了」** —— ⚠ 于是不可判 / 不可比都被折掉
    'S5161_13_the_state_is_always_compared': (
        "    base['state'] = receipt.get('state') or rra.UNJUDGEABLE",
        "    base['state'] = rra.COMPARED",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **理由面永远不抓折了的那种** —— ⚠ 于是「把缺口说成事实」没人看见
    'S5161_14_the_folded_gap_was_never_flagged': (
        "        if state != rra.INCOMPARABLE:",
        "        if False:",
        'scripts/readings_trend_audit.py'),
    # ⚠⚠⚥⚠▣ **尺子咬不住 `_raw`** —— ⚠ 于是「疑似漏登记」一条都点不出来
    #   ⇒ ⇒ **⇒ 这就是 §5.173 真机实测到的那条尺子缺牙**
    'S5161_15_the_ruler_could_not_bite_the_raw_suffix': (
        "    r'|_raw$', re.I)",
        "    r'|$', re.I)",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠▣ **真源里的出处面被清空** —— ⚠ 于是回执剥不掉出处
    #   ⇒ ⇒ **⇒ 而消费者与真源共用一张表 ⇒ ⇒ 这就是「抄一份」的下场**
    'S5161_16_the_source_environment_table_was_emptied': (
        "ENVIRONMENT_FIELDS = (\n    ('provenance.python_version_raw',",
        "ENVIRONMENT_FIELDS = (\n    ('nothing.python_version_raw',",
        'scripts/_provenance.py'),

}



S5162_MUTS = {
    # ⚠⚠⚥⚠▣ **⚠ §5.174：「套件全绿」这句话的【分母】** ——
    #   ⚠ **尺子缺口那一族**（⚠ 方法级 skip ＋ 运行时 skip ＋ 分母区间 ＋ 依赖面 ＋ 环境面）
    #   ⚠ **一层跨三个文件**（⚠ 判据 ＋ 每日清单 ＋ CI 工作流）
    # ⚠⚠⚥⚠▣ **① 方法级 skip 不被数到** —— ⚠ 那正是 §5.151 结构上看不见的那一族
    #   ⇒ ⇒ **⇒ 分母会少一截 ⇒ ⇒ 「全绿」又是分母不明的绿**
    'S5162_01_the_method_level_skip_was_not_counted': (
        "    if method is not None and getattr(method, '__unittest_skip__', False):",
        "    if False:",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **② 方法级的理由被丢掉** —— ⚠ 「跳过了」不是一个结论，⚠「为什么跳」才是
    'S5162_02_the_method_level_reason_was_dropped': (
        "        reason = (getattr(method, '__unittest_skip_why__', '') or '') or reason",
        "        reason = ''",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **③ 运行时 skip 点恒空** —— ⚠ 那一族整个不见了 ⇒ ⇒ 尺子缺口看不见了
    'S5162_03_the_runtime_skip_points_were_never_found': (
        "                if not reasons:",
        "                if True:",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **④ 尺子缺口恒 NONE** —— ⚠ 于是「两把尺子有差」这件事被说成「没差」
    'S5162_04_the_ruler_gap_was_always_none': (
        "                'state': 'GAP' if runtime else 'NONE',",
        "                'state': 'NONE',",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑤ 分母给一个数** —— ⚠ 「区间」被折成「一个数」⇒ ⇒ 覆盖面又被藏起来
    'S5162_05_the_denominator_gave_one_number_instead_of_an_interval': (
        "    ran_lower = ran_upper - len(runtime_extra)",
        "    ran_lower = ran_upper",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑥ 同一处跳两次** —— ⚠ 装饰器已经跳了的那条又被扣一次 ⇒ ⇒ 下界不是下界
    'S5162_06_the_already_skipped_point_was_counted_twice': (
        "    for point in runtime:\n"
        "        if '%s::%s' % (point['file'], point['scope']) in skipped_ids:\n"
        "            continue\n"
        "        runtime_extra.append(point)",
        "    for point in runtime:\n"
        "        runtime_extra.append(point)",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑦ 版本漂折成 OK** —— ⚠ 「装上了」不等于「装的是那个版本」
    #   ⚠ **这正是两台机今天的状态**（⚠ 6.0.3 vs 声明 `==6.0.2`）
    'S5162_07_the_version_drift_was_folded_into_ok': (
        "        return 'OK' if want == installed_version else 'VERSION_MISMATCH'",
        "        return 'OK'",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑧ 没钉版折成 OK** —— ⚠ 「不可判 ≠ 没变」
    'S5162_08_the_unpinned_spec_was_folded_into_ok': (
        "    # ⚠ **不是精确钉版 ⇒ ⇒ 判不了「对不对」⇒ ⇒ 报【不可判】，不许当对**\n"
        "    return 'UNPINNED'",
        "    # ⚠ **不是精确钉版 ⇒ ⇒ 判不了「对不对」⇒ ⇒ 报【不可判】，不许当对**\n"
        "    return 'OK'",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑨ 没装折成 OK** —— ⚠ mini 的 `python3.13` 今天就是没装
    'S5162_09_the_missing_install_was_folded_into_ok': (
        "        if not state.get('importable'):\n"
        "            verdict = 'MISSING'",
        "        if not state.get('importable'):\n"
        "            verdict = 'OK'",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑩ 环境漂折成匹配** —— ⚠ 「本机 3.15 vs CI 钉 3.13」被说成「一样」
    'S5162_10_the_environment_drift_was_folded_into_a_match': (
        "    else:\n"
        "        state = 'DRIFT'",
        "    else:\n"
        "        state = 'MATCHES_CI'",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑪ 读不到 CI 钉版折成匹配** —— ⚠ 不可判不许折成「匹配」
    'S5162_11_the_unreadable_ci_pin_was_folded_into_a_match': (
        "    if not pins:\n"
        "        state = 'UNKNOWN'",
        "    if not pins:\n"
        "        state = 'MATCHES_CI'",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑫ 分母总数恒 0** —— ⚠ 于是「跑了几条」永远是 0
    'S5162_12_the_total_was_always_zero': (
        "            total += suite.countTestCases()",
        "            total += 0",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑭ 跳过的理由恒空** —— ⚠ 只剩「跳过了」⇒ ⇒ 说不清为什么
    'S5162_13_the_skip_reason_was_always_empty': (
        "                        'reason': reason,",
        "                        'reason': '',",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑮ 装饰器面恒 0** —— ⚠ 于是共享尺子那一族也不见了
    'S5162_14_the_decorator_face_count_was_always_zero': (
        "                'faces_total': len(faces),",
        "                'faces_total': 0,",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑯ 声明面被清空** —— ⚠ 于是「声明了什么」变成空
    'S5162_15_the_declared_items_were_emptied': (
        "                'items': declared,",
        "                'items': [],",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑰ `sys.path` 不还原** —— ⚠ hermetic 靠隔离 ⇒ ⇒ 隔离没了
    'S5162_16_the_sys_path_was_not_restored': (
        "        sys.path[:] = saved_path",
        "        pass",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑱ 分发名⇒模块名那张表被清空** —— ⚠ 于是两边不再互为逆
    'S5162_17_the_distribution_to_module_map_was_emptied': (
        "DIST_TO_MODULE = {\n"
        "    'pyyaml': 'yaml',\n"
        "}",
        "DIST_TO_MODULE = {\n"
        "}",
        'scripts/suite_denominator_audit.py'),
    # ⚠⚠⚥⚠▣ **⑲ 每日清单那一行被改** —— ⚠ 读数落不进包里 ⇒ ⇒ 「调到了」≠「读到了」
    'S5162_18_the_daily_manifest_entry_pointed_at_another_file': (
        "    ('suite_denominator_audit', 'scripts/suite_denominator_audit.py', ('--json',), None),",
        "    ('suite_denominator_audit', 'scripts/suite_denominator_audit_typo.py', ('--json',), None),",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠▣ **⑳ CI 接线被摘掉** —— ⚠ 判据写了没人跑 ⇒ ⇒ 等于没写
    'S5162_19_the_ci_wiring_was_removed': (
        "        run: python3 -B -m unittest discover -s tests -p test_suite_denominator_audit.py -v",
        "        run: python3 -B -m unittest discover -s tests -p test_skip_surface_audit.py -v",
        '.github/workflows/project-check.yml'),
}


S5163_MUTS = {
    # ⚠⚠⚥⚠▣ **⚠ §5.175：「读数对应哪一份代码」** ——
    #   ⚠ **身份面**（⚠ 与 `tree_root` 同级 ⇒ ⇒ **不进 `provenance()`**）
    #   ⚠ **三态不许折**（⚠ `CLEAN` / ⚠ **`DIRTY` ＝ 不可判** / ⚠ `UNKNOWN`）
    #   ⚠ **一层跨三个文件**（⚠ 真源 ＋ 读数包 ＋ 回执）
    #
    # ⚠⚠⚥⚠§ **① `DIRTY` 被折成 `CLEAN`** —— ⚠ 那正是「代码判不出来」被折成「代码一样」
    #   ⇒ ⇒ **⇒ 而读数对应的到底是哪一提交，就没人知道了**
    'S5163_01_the_dirty_state_was_folded_into_clean': (
        "        'code_state': CODE_STATE_DIRTY if dirty else CODE_STATE_CLEAN,",
        "        'code_state': CODE_STATE_CLEAN,",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **② `UNKNOWN` 被折成 `CLEAN`** —— ⚠ 「读不到」被折成「一样」
    'S5163_02_the_unknown_state_was_folded_into_clean': (
        "CODE_STATE_UNKNOWN = 'UNKNOWN'",
        "CODE_STATE_UNKNOWN = 'CLEAN'",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **③ 脏标志恒为假** —— ⚠ 于是工作树再脏也报「干净」
    'S5163_03_the_dirty_flag_was_always_false': (
        "        'git_dirty': dirty,\n",
        "        'git_dirty': False,\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **④ 提交号恒为 `None`** —— ⚠ 那份读数就永远「对应不了一份代码」
    'S5163_04_the_head_was_always_none': (
        "    return {\n        'git_head': head,\n        'git_dirty': dirty,\n",
        "    return {\n        'git_head': None,\n        'git_dirty': dirty,\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑤ reader 抛异常时被折成 `CLEAN`** —— ⚠ 「读不出来」不许折成「一样」
    'S5163_05_the_reader_exception_was_folded_into_clean': (
        "    except Exception:\n        return dict(UNKNOWN_CODE_IDENTITY)\n    head = ''\n",
        "    except Exception:\n        return {'git_head': 'x', 'git_dirty': False, "
        "'code_state': CODE_STATE_CLEAN}\n    head = ''\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑥ 退出码非 0 也当有效 HEAD** —— ⚠ `git` 失败时给出的 sha 不算数
    'S5163_06_the_non_zero_exit_was_treated_as_a_valid_head': (
        "    if getattr(head_proc, 'returncode', 1) != 0 or not head:\n",
        "    if not head:\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑦ `status` 读不出来时被折成 `CLEAN`** —— ⚠ 「工作树脏不脏」读不出来
    #   ⇒ ⇒ **⇒ 那份读数对应哪一提交仍然判不出来** ⇒ ⇒ ⇒ **⇒ 不可判**
    'S5163_07_the_status_failure_was_folded_into_clean': (
        "    except Exception:\n        return {'git_head': head, 'git_dirty': None, "
        "'code_state': CODE_STATE_UNKNOWN}\n",
        "    except Exception:\n        return {'git_head': head, 'git_dirty': False, "
        "'code_state': CODE_STATE_CLEAN}\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑧ 读数包不再带代码身份** —— ⚠ 那份包就答不出「对应哪一份代码」
    'S5163_08_the_bundle_stopped_carrying_the_code_identity': (
        "        'code_identity': (dict(code_identity) if code_identity\n"
        "                          else dict(UNKNOWN_CODE_IDENTITY)),\n",
        "        'code_identity': {},\n",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠§ **⑨ 读数包默认按「干净」记** —— ⚠ 「没带身份」被折成「代码是干净的那个」
    'S5163_09_the_bundle_defaulted_to_clean_instead_of_unknown': (
        "                          else dict(UNKNOWN_CODE_IDENTITY)),\n",
        "                          else {'git_head': 'x', 'git_dirty': False, "
        "'code_state': 'CLEAN'}),\n",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠§ **⑩ 代码身份被塞进 `provenance()`** —— ⚠ 那里的字段会被回执逐条比对
    #   ⇒ ⇒ ⇒ 而 `git_head` / `git_dirty` **既不是「钟走了」、也不是「换解释器了」**
    #   ⇒ ⇒ ⇒ **⇒ 放进去就变成【假变化】**（⚠ §5.173 抓到的那个病）
    'S5163_10_the_code_identity_was_put_inside_provenance': (
        "        'provenance': provenance(),\n",
        "        'provenance': dict(provenance(), "
        "**dict(code_identity or UNKNOWN_CODE_IDENTITY)),\n",
        'scripts/daily_readings.py'),
    # ⚠⚠⚥⚠§ **⑪ 回执不再报出两份包的代码身份** —— ⚠ ⇒ ⇒ 那份差异就没人看得见了
    'S5163_11_the_receipt_stopped_carrying_the_code_identity': (
        "                     'code_identity': (later or {}).get('code_identity'),\n",
        "                     'code_identity': None,\n",
        'scripts/readings_receipt_audit.py'),
    # ⚠⚠⚥⚠§ **⑫ `code_state` 这个键被摘掉** —— ⚠ 三态少了一态 ⇒ ⇒ 「可判不可判」没人判
    'S5163_12_the_code_state_key_was_dropped': (
        "    return {\n        'git_head': head,\n        'git_dirty': dirty,\n"
        "        'code_state': CODE_STATE_DIRTY if dirty else CODE_STATE_CLEAN,\n    }\n",
        "    return {\n        'git_head': head,\n        'git_dirty': dirty,\n    }\n",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑬ 「读不到代码身份」那一份被清空** —— ⚠ 「没带身份」连形状都没有了
    'S5163_13_the_unknown_identity_constant_was_emptied': (
        "UNKNOWN_CODE_IDENTITY = {\n    'git_head': None,\n    'git_dirty': None,\n"
        "    'code_state': CODE_STATE_UNKNOWN,\n}\n",
        "UNKNOWN_CODE_IDENTITY = {}\n",
        'scripts/_provenance.py'),
}


S5164_MUTS = {
    # ⚠⚠⚥⚠▣ **§5.177：「出处」只许有一种形状** ——
    #   ⚠ 真机实测（§5.173 抓到 · §5.177 复测确认）：⚠ 全仓读数里 **397** 条用块形状
    #   ⚠ ⚠ **只有 `rule_registry_scope_audit` 一家把出处平铺在顶层**
    #   ⚠ ⇒ ⇒ 登记是【**精确路径**匹配】⇒ ⇒ `provenance.python_version_raw`
    #   ⚠ **盖不住**平铺的那条 ⇒ ⇒ 那一条读数被算成「真变化」
    #   ⚠ ⇒ ⇒ **⇒ 形状统一（#128②）**
    # ⚠ **一层跨三个文件**（⚠ 体检 ＋ 真源 ＋ 出处面登记）
    #
    # ⚠⚠⚥⚠§ **① 平铺回来了** —— ⚠ 那个「精确路径盖不住」的病就回来了
    'S5164_01_the_provenance_was_flattened_again': (
        "    out['provenance'] = provenance(now)",
        "    out.update(provenance(now))",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠§ **② 出处块被清空** —— ⚠ 「有出处」变成「有一个空壳」
    'S5164_02_the_provenance_block_was_emptied': (
        "    out['provenance'] = provenance(now)",
        "    out['provenance'] = {}",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠§ **③ 漏了一个平铺键** —— ⚠ 只漏一个也盖不住
    'S5164_03_one_flat_key_leaked_to_the_top_level': (
        "    out['provenance'] = provenance(now)\n    return out",
        "    out['provenance'] = provenance(now)\n"
        "    out['measured_from'] = out['provenance'].get('measured_from')\n"
        "    return out",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠§ **④ 入口不再走那一份实现** —— ⚠ 形状就分叉了
    'S5164_04_the_main_path_stopped_going_through_the_one_implementation': (
        "    data = with_provenance(audit(text), _parse_now(args.now))",
        "    data = audit(text)",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠§ **⑤ 出处整个掉了** —— ⚠ 「读数必须自带出处」就没了
    'S5164_05_the_provenance_was_dropped_entirely': (
        "    out = dict(data)\n    out['provenance'] = provenance(now)\n    return out",
        "    out = dict(data)\n    return out",
        'scripts/rule_registry_scope_audit.py'),
    # ⚠⚠⚥⚠§ **⑥ 平铺形状回到登记里** —— ⚠ 「两种形状」又被允许了
    'S5164_06_the_flat_shape_came_back_into_the_registry': (
        "ENVIRONMENT_FIELDS = (\n    ('provenance.python_version_raw',",
        "ENVIRONMENT_FIELDS = (\n    ('python_version_raw',\n"
        "     '\u26a0 \u26a0 \u5e73\u94fa\u56de\u5f52'),\n"
        "    ('provenance.python_version_raw',",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑦ 出处块少一个键** —— ⚠ 少一个就少一份可对账的出处
    'S5164_07_the_machine_node_key_was_dropped_from_the_provenance': (
        "        'machine_node': node or 'unknown-host',\n",
        "",
        'scripts/_provenance.py'),
    # ⚠⚠⚥⚠§ **⑧ 解释器那个键被改名** —— ⚠ 出处面登记立刻对不上
    'S5164_08_the_python_version_key_was_renamed': (
        "        'python_version_raw': platform.python_version(),",
        "        'python_version': platform.python_version(),",
        'scripts/_provenance.py'),
}


MUTS_MAP = {'deploy': DEPLOY_MUTS, 'retract': RETRACT_MUTS,
            'sheet': SHEET_MUTS, 'declared': DECLARED_MUTS,
            'anchor': ANCHOR_MUTS, 'shared': SHARED_MUTS,
            'claim': CLAIM_MUTS,
            'wiring': WIRING_MUTS, 'conflict': CONFLICT_MUTS,
            'render': RENDER_MUTS, 's586': S586_MUTS,
            's587': S587_MUTS, 's588': S588_MUTS,
            's5101': S5101_MUTS,
            's5103': S5103_MUTS,
            's5104': S5104_MUTS,
            's5108': S5108_MUTS,
            's5109': S5109_MUTS,
            's5110': S5110_MUTS,
            's5111': S5111_MUTS,
            's5112': S5112_MUTS,
            's5113': S5113_MUTS,
            's5114': S5114_MUTS,
            's5115': S5115_MUTS,
            's5116': S5116_MUTS,
            's5117': S5117_MUTS,
            's5118': S5118_MUTS,
            's5119': S5119_MUTS,
            's5120': S5120_MUTS,
            's5121': S5121_MUTS,
            's5122': S5122_MUTS,
            's5123': S5123_MUTS,
            's5124': S5124_MUTS,
            's5125': S5125_MUTS,
            's5126': S5126_MUTS,
            's5127': S5127_MUTS,
            's5128': S5128_MUTS,
            's5129': S5129_MUTS,
            's5130': S5130_MUTS,
            's5131': S5131_MUTS,
            's5132': S5132_MUTS,
            's5133': S5133_MUTS,
            's5134': S5134_MUTS,
            's5135': S5135_MUTS,
            's5136': S5136_MUTS,
            's5137': S5137_MUTS,
            's5138': S5138_MUTS,
            's5139': S5139_MUTS,
    's5140': S5140_MUTS,
    's5141': S5141_MUTS,
    's5142': S5142_MUTS,
    's5143': S5143_MUTS,
    's5144': S5144_MUTS,
    's5145': S5145_MUTS,
    's5146': S5146_MUTS,
    's5147': S5147_MUTS,
    's5148': S5148_MUTS,
    's5149': S5149_MUTS,
    's5150': S5150_MUTS,
    's5151': S5151_MUTS,
    's5152': S5152_MUTS,
    's5153': S5153_MUTS,
    's5154': S5154_MUTS,
    's5155': S5155_MUTS,
    's5156': S5156_MUTS,
    's5157': S5157_MUTS,
    's5158': S5158_MUTS,
    's5159': S5159_MUTS,
    's5160': S5160_MUTS,
    's5161': S5161_MUTS,
    's5162': S5162_MUTS,
    's5163': S5163_MUTS,
    's5164': S5164_MUTS}




def run_guards(root, modules):
    if modules == ['ALL']:
        cmd = [sys.executable, '-B', '-m', 'unittest', 'discover',
               '-s', 'tests', '-p', 'test_*.py']
    else:
        cmd = [sys.executable, '-B', '-m', 'unittest'] + list(modules)
    pr = _br.run_compat(cmd, cwd=root, capture_output=True, text=True, timeout=3600)
    return pr.returncode, (pr.stdout or '') + (pr.stderr or '')


def sha_of(root, rel):
    return hashlib.sha256(open(os.path.join(root, rel), 'rb').read()).hexdigest()


def clone(prefix):
    work = tempfile.mkdtemp(prefix=prefix)
    shutil.rmtree(work)
    shutil.copytree(SRC, work, symlinks=True,
                    ignore=shutil.ignore_patterns('.git', '__pycache__'))
    return work


def one_mutation(name, old, new, rel=None):
    """⚠⚠⚥⚠▣⚠▣ **§5.85：点可以自带目标文件**（接线层跨 8 个探针）。

    ⚠⚠⚥⚠⚥ **§5.88 修尺子（两处）** —— ⚠ **只改指针与判定口径，不改设计**：

    ① **多锚点形态**：⚠ **§5.88 让同一路径在方案文档里有【两处声明】**
       （§0.1 底片的「机检」列 ＋ §7 的行）⇒ ⇒ 「撤掉其中一处」成了
       ⚠⚠⚥ **等价变异**（推广规则第二百三十五版：等价变异是第三类 MISSED）
       ⇒ ⇒ **变异点必须能同时撤掉全部出现**
       ⇒ ⇒ 新形态：``old`` 是一个 ``[(old1, new1), (old2, new2)]`` 列表。

    ② **语法有效性检查**：⚠⚠⚥⚠⚥ **变异把文件改成语法无效时，unittest 报的是
       【收集错误】不是【断言失败】** ⇒ ⇒ harness 原先把它算成「抓住了」
       ⇒ ⇒ **假抓住**（§5.88 实测踩到：S09 只替换一行 ⇒ SyntaxError
       ⇒ ⇒ harness 报「CAUGHT []」）
       ⇒ ⇒ **现在先 py_compile：语法无效一律报 INVALID，不算抓住**
       （⇒ 尺子只收紧，不放松）。
    """
    work = clone('%s-%s-' % (TARGET[:3], name))
    try:
        # ⚠⚠⚥ **§5.99：三级解析** —— ⚠ **别只靠那个「必须有人记得赋 global」的变量**
        #   ① `rel`（变异点自带的其它文件）② `PROBE`（本轮运行的探针路径）
        #   ③ `PROBE_MAP[TARGET]`（结构兜底：⚠ **同一个值** —— ⚠ **探针路径本来就是
        #      「当前层 ⇒ 哪个探针文件」这张表的查表结果**）
        p = os.path.join(work, rel or PROBE or PROBE_MAP[TARGET])
        with open(p, encoding='utf-8') as fh:
            src = fh.read()
        if isinstance(old, (list, tuple)):
            # ⚠ **多锚点**：每个 old 都必须命中 ≥1 处；命中处**全部替换**
            pairs = [(o, n) for o, n in old]
            for o, _n in pairs:
                c = src.count(o)
                if c < 1:
                    return (name, 'POINT_COUNT=%d' % c, [])
            for o, n in pairs:
                src = src.replace(o, n)
        else:
            n = src.count(old)
            if n != 1:
                return (name, 'POINT_COUNT=%d' % n, [])
            src = src.replace(old, new, 1)
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(src)
        # ⚠⚠⚥ **假抓住的闸门**：变异后的文件必须仍然语法有效
        if p.endswith('.py'):
            prc = subprocess.call(
                [sys.executable, '-m', 'py_compile', p],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if prc != 0:
                return (name, 'INVALID (变异使文件语法无效 ⇒ 假抓住)', [])
        rc, out = run_guards(work, ACTIVE_GUARDS)
        if rc == 0:
            return (name, 'MISSED (判据集合全绿)', [])
        # ⚠⚠⚥⚠▣ **⚠ 断言失败与【崩溃】必须分开看** ——
        #   ⚠ **崩溃（ERROR）也会让退出码非 0** ⇒ ⇒ ⚠ **旧判定一律算成「抓住了」**
        #   ⇒ ⇒ ⚠ **但「崩溃」有两种，性质相反**（⚠ §5.115 实测）：
        #   ⚠ **① 测试【跑了】⇒ 变异坏了被测路径 ⇒ ✅ 算抓住**（⚠ 只是以异常形式发现）
        #   ⚠ **② 判据集合【收集失败】⇒ 一个测试都没跑 ⇒ ❌ 假抓住**（⚠ §5.88 的教训）
        fails = re.findall(r'^FAIL: (\w+)', out, re.M)
        errors = re.findall(r'^ERROR: (\w+)', out, re.M)
        if fails:
            return (name, 'CAUGHT', fails[:2])
        if errors:
            # ⚠⚠⚥ **判别：traceback 里有没有测试方法的帧**（⚠ `, in test_…`）
            #   ⚠ **有 ⇒ 测试真的跑了** ⇒ ⇒ **变异坏了被测路径 ⇒ 算抓住**
            #   ⚠ **没有 ⇒ 模块收集就炸了** ⇒ ⇒ **一个测试都没跑 ⇒ 假抓住**
            if re.search(r', in test_\w+', out):
                return (name, 'CAUGHT (崩溃型：测试跑了，变异坏了被测路径)', errors[:2])
            return (name, 'CRASH (判据集合收集失败 ⇒ 一个测试都没跑 ⇒ 假抓住)', errors[:2])
        return (name, 'MISSED (判据集合全绿)', [])
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    args = sys.argv[1:]
    global SRC
    global TARGET
    global BASE_SHA
    global PROBE
    positional = []
    only = None
    target = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--only':
            only = set(args[i + 1].split(','))
            i += 2
        elif a == '--guards':
            guard_key = args[i + 1]
            i += 2
        else:
            positional.append(a)
            i += 1
    repo = positional[0]
    target = positional[1]
    base_sha = positional[2] if len(positional) > 2 else None
    SRC = repo
    TARGET = target
    BASE_SHA = base_sha
    guard_key = target
    # ⚠⚠⚥ **§5.99：这里赋的是【模块级全局】** ——
    #   ⚠ **局部赋值会让 `one_mutation()` 里的 `rel or PROBE` NameError**
    #   ⇒ ⇒ ⚠ **实测：收编版 harness 每一层都崩（`global` 在函数顶部）**
    PROBE = PROBE_MAP[target]
    MUTS = MUTS_MAP[target]
    global ACTIVE_GUARDS
    mods = GUARDS[guard_key]
    ACTIVE_GUARDS = mods
    muts = {k: v for k, v in MUTS.items()
            if only is None or any(k.startswith(t) for t in only)}
    base = clone('%sbase-' % target[:3])
    if BASE_SHA:
        got = sha_of(base, PROBE)
        if got != BASE_SHA:
            print('BASELINE_SHA_MISMATCH', got, '!=', BASE_SHA)
            shutil.rmtree(base, ignore_errors=True)
            return 3
    print('冻结 sha (%s) = %s' % (PROBE, BASE_SHA or '(未指定)'))
    print('判据集合 [%s]: %s' % (guard_key, ' '.join(mods)))
    rc, out = run_guards(base, mods)
    if rc != 0:
        print('BASELINE_NOT_GREEN —— 整轮拒绝出结果')
        print(out[-3000:])
        shutil.rmtree(base, ignore_errors=True)
        return 4
    print('BASELINE GREEN（判据集合全绿）\n')
    shutil.rmtree(base, ignore_errors=True)

    results = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(one_mutation, k, v[0], v[1],
                       (v[2] if len(v) > 2 else None))
            for k, v in muts.items()]
        for f in futs:
            results.append(f.result())

    caught = 0
    missed = []
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：三类结果必须分开**（推广规则第二百三十五版：
    #   ⚠ **「MISSED」有三种** —— ① 判据没接住 ② **变异没生效** ③ 等价变异）
    #   ⚠⚠⚥ **而这个 harness 原先只分了两类** ⇒ ⇒ ⚠ **「POINT_COUNT=0」（点选错了
    #   位置 ⇒ 变异压根没生效）被当成了「漏网」** ⇒ ⇒ ⚠ **假漏网**
    #   ⇒ ⇒ ✅ **现在三类分开报**（⚠ **这本身是本波的一个发现**）
    ineffective = []
    invalid = []
    crashed = []
    crash_caught = []
    for name, verdict, failed in sorted(results):
        print('%-42s %s %s' % (name, verdict, failed))
        if verdict.startswith('CAUGHT'):
            caught += 1
            if '崩溃型' in verdict:
                crash_caught.append(name)
        elif verdict.startswith('INVALID'):
            invalid.append((name, verdict))
        elif verdict.startswith('POINT_COUNT'):
            ineffective.append((name, verdict))
        elif verdict.startswith('CRASH'):
            crashed.append((name, verdict))
        else:
            missed.append(name)
    print('\n== caught %d / %d ==' % (caught, len(muts)))
    if crash_caught:
        print('⚠⚠⚥ **其中 %d 个是「崩溃型抓住」（⚠ 测试跑了、变异坏了被测路径，'
              '⚠ 但判据是以异常形式发现的）**: %s'
              % (len(crash_caught), ', '.join(crash_caught)))
    if ineffective:
        print('⚠⚠⚥ **变异没生效（点选错了位置 —— 不算漏网，但要查）**:',
              ', '.join('%s(%s)' % (n, v) for n, v in ineffective))
    if invalid:
        print('⚠⚠⚥⚠⚥ **变异使文件语法无效（假抓住 —— 不算抓住）**:',
              ', '.join('%s(%s)' % (n, v) for n, v in invalid))
    if crashed:
        print('⚠⚠⚥⚠▣ **判据集合【收集失败】（一个测试都没跑 ⇒ 假抓住 —— 不算抓住）**:',
              ', '.join('%s(%s)' % (n, v) for n, v in crashed))
    if missed:
        print('MISSED:', ', '.join(missed))
    return 0 if not (missed or ineffective or invalid or crashed) else 1


if __name__ == '__main__':
    sys.exit(main())

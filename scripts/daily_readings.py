#!/usr/bin/env python3
"""**只读体检的读数包**（§5.164）

⚠⚠⚥⚠▣ **为什么有这个东西**（⚠ #80 / #81 / #86 那个洞）——
⚠ 仓里有一大批**只产读数、不判红**的体检（`scripts/*_audit.py`）
⚠ ⇒ ⇒ ⚠ **它们没有一个被任何日常入口调过** ⇒ ⇒ ⚠ **跑器没人调 ⇒ ⇒ 读数不存在**
⚠ ⇒ ⇒ ⚠ **「判据写了但从不起作用」**（⚠ §5.52 踩过一次的那个形状）
⇒ ⇒ ✅ **⇒ 本脚本是那个「日常入口」**：⚠ **把仓内只读体检各跑一遍**
⇒ ⇒ ⚠ **把读数收成一份带时间戳的包** ⇒ ⇒ ⚠ **落在仓外**（⚠ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）

⚠⚠⚥⚠▣ **本脚本的硬边界**（⚠ 改任何一条都要重想）——
① ⚠ **只产读数、不判红** ⇒ ⇒ ⚠ **退出码不承载「红不红」** ⇒ ⇒ ⚠ **退出码只说「这个工具本身跑没跑起来」**
② ⚠ **不加任何 `--fail-on-*`** ⇒ ⇒ ⚠ **门禁面仍 41**（⚠ 面只从 `scripts/*_probe.py` 的 `add_argument('--fail-on-…')` 推导）
③ ⚠ **文件名不是 `*_probe.py`** ⇒ ⇒ ⚠ **探针数仍 13**
④ ⚠ **§4.9：体检不读别的体检的输出** ⇒ ⇒ ⚠ **这里只【并排】各体检自己的读数，不做跨体检的推论**

⚠⚠⚥⚠▣ **五态不许折**（⚠ 仓里的老规矩）——
⚠ `READING`（⚠ 跑起来了 ＋ **真的给出了机读读数**）· ⚠ `NONZERO`（⚠ 跑起来了 ＋ 退出码非 0 ⇒ ⇒ **有话要说**，⚠ 不是「读不到」）
⚠ `UNJUDGEABLE`（⚠ 起不来 / 超时 ⇒ ⇒ **不可判** ≠ 没坏）· ⚠ `SKIPPED`（⚠ 这一条本次没跑，⚠ **原因必须写出来**）
⚠ `NO_READING`（⚠ **§5.168 新增**：⚠ 跑起来了 ＋ 退出码 0 ＋ **但没给出机读读数** ⇒ ⇒ 「调到了」≠「读到了」）

用法：
    python3 scripts/daily_readings.py                # 跑一遍并落盘
    python3 scripts/daily_readings.py --list         # 只列会跑哪些
    python3 scripts/daily_readings.py --json         # 机读输出（同时落盘）
    python3 scripts/daily_readings.py --no-write     # 不落盘
    python3 scripts/daily_readings.py --only runtime_snapshot_audit
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import _bounded_read as _br  # noqa: E402 —— §5.115 的唯一真源（不许 subprocess.run(timeout=)）
import _retention  # noqa: E402 —— §5.171：留存策略的唯一真源（不许两份实现）
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源
# ⚠⚠⚥⚠§ **§5.175：代码身份**（⚠ **身份面**，⚠ 与 `tree_root` 同族 ⇒ ⇒ **不进 `provenance()`**）
from _provenance import code_identity as compute_code_identity  # noqa: E402
from _provenance import UNKNOWN_CODE_IDENTITY  # noqa: E402

#: ⚠ **每个体检的超时秒数**（⚠ 有界 ⇒ ⇒ 不许挂住整轮）
DEFAULT_TIMEOUT = 120

#: ⚠ **读数包的落盘目录**（⚠ **仓外** ⇒ ⇒ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
DEFAULT_OUT_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                               'work-agent', 'daily-readings')

#: ⚠⚠⚥⚠▣ **留存份数**（⚠ §5.169）——
#: ⚠ **每天落一份 ⇒ ⇒ 不封顶 ⇒ ⇒ 包会一天比一天大**（⚠ 实测：⚠ 一份 ≈ 394 KB ⇒ ⇒ 一年 ≈ 140 MB）
#: ⇒ ⇒ ⚠ **⇒ ⇒ 所以要留一个数**：⚠ **保留最近 14 份 ＋ `latest.json`**（⚠ 两周）
#: ⇒ ⇒ ⚠ **为什么是 14**：⚠ **⇒ 至少要留得下【两次读】**（⚠ 「声明腐稳定性」那条判据要两份观测产物）
#: ⇒ ⇒ ⚠ **⇒ 而两周够看【两周的趋势】** ⇒ ⇒ ⚠ **且封顶在 ≈ 5.5 MB**
DEFAULT_KEEP_DAYS = 14

#: ⚠ **五态不许折**（⚠ 仓里的老规矩）
#: ⚠ `READING`（⚠ 跑起来了 ＋ **真的给出了机读读数**）· ⚠ `NONZERO`（⚠ 跑起来了 ＋ 退出码非 0 ⇒ ⇒ **有话要说**，⚠ 不是「读不到」）
#: ⚠ `UNJUDGEABLE`（⚠ 起不来 / 超时 ⇒ ⇒ **不可判** ≠ 没坏）· ⚠ `SKIPPED`（⚠ 这一条本次没跑，⚠ **原因必须写出来**）
#: ⚠⚠⚥⚠▣ **⚠ §5.168 新增第五态 `NO_READING`**（⚠ **「调到了」≠「读到了」**）——
#: ⚠ 原来 `READING` 的判据只是「退出码 0」⇒ ⇒ ⚠ **一个什么都没吐的工具也会被算成「有读数」**
#: ⇒ ⇒ ⚠ 而**清单里没带 `--json`** ⇒ ⇒ 每一条的 `payload` 都是 `null`
#: ⇒ ⇒ ⚠ ⇒ **包里其实一行机读读数都没有** ⇒ ⇒ 「有读数 28」那个数只是「退出码是 0」
#: ⇒ ⇒ ⚠ **这一态就是那个折的地方** ⇒ ⇒ 现在它有自己的位置了
READING = 'READING'
NONZERO = 'NONZERO'
UNJUDGEABLE = 'UNJUDGEABLE'
SKIPPED = 'SKIPPED'
NO_READING = 'NO_READING'

#: ⚠⚠⚥⚠▣ **仓内只读体检的清单**（⚠ **这就是「日常入口调哪些」的声明**）
#: ⚠ 形状：`(名字, 相对路径, 额外参数或 None, 跳过理由)`
#: ⚠ ⚠ **不许把探针放进来**（⚠ 探针由 `declaration_drift_sweep.py` 那一层收）
#: ⚠ ⚠ **不许在这里写 `--fail-on-*`**（⚠ 那是门禁面 ⇒ ⇒ 门禁面会动）
#: ⚠⚠⚥⚠▣ **⚠ §5.173：【哪些条目的读数是由回执派生的】** ——
#: ⚠ **唯一真源**（⚠ 回执从这儿引 ⇒ ⇒ 不许各写一份）
#: ⚠ ⇒ ⇒ **为什么要知道它**：⚠ 那些条目的读数**每轮都变**（⚠ 它读的是上一轮）
#:   ⇒ ⇒ **⇒ 它们变了【不是】体检结论变了** ⇒ ⇒ **⇒ 自指要单独报**（⚠ 不许折）
RECEIPT_DERIVED = ('readings_trend_audit',)

#: ⚠⚠⚥⚠▣ **⚠ §5.168：每一条【可跑的】都必须带 `--json`** ——
#: ⚠ 原来一条都没带 ⇒ ⇒ **包里每一条的 `payload` 都是 `null`**
#: ⇒ ⇒ ⚠ ⇒ **「调到了」≠「读到了」** ⇒ ⇒ 那是第五态 `NO_READING` 要管的事
#: ⇒ ⇒ ⚠ **覆盖面由 `daily_reading_coverage_audit.py` 机检**（⚠ 本清单不许腐）
AUDIT_REGISTRY = (
    ('accepted_red_link_audit', 'scripts/accepted_red_link_audit.py', ('--json',), None),
    ('action_page_coverage_audit', 'scripts/action_page_coverage_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ §5.172：归因链就绪**（⚠ 「红的归因」那条链此刻跑不跑得通）
    #   ⚠ **它要两半输入**：⚠ 观测产物（⚠ §5.171 落的）＋ 采集产物（⚠ §5.172 落的）
    #   ⇒ ⇒ **⇒ 缺哪一半 ⇒ ⇒ 它就报「不可判」**（⚠ 不许折成「跑得通」）
    ('attribution_readiness_audit', 'scripts/attribution_readiness_audit.py', ('--json',), None),
    ('backup_release_audit', 'scripts/backup_release_audit.py', ('--json',), None),
    ('backup_scope_audit', 'scripts/backup_scope_audit.py', ('--json',), None),
    # ⚠⚠⚥ closeout 收尾快照超龄只读审计（2026-12-09 治理波次立项，非探针定位）
    #   ⇒ ⇒ ⚠ **COVERED_SKIPPED**：它产读数但未排每日链——超龄读数按需手动触发，
    #   清理动作必须人工批准（2026-12-09 的 11 月 161 份清理即人工批准后执行）。
    ('closeout_retention_audit', 'scripts/closeout_retention_audit.py', ('--json',),
     '未排每日链：治理读数按需手动触发（清理必须人工批准）'),
    ('decision_sync_audit', 'scripts/decision_sync_audit.py', ('--json',),
     '未排每日链：跨仓对账读数按需手动触发（看板漂移供人裁决）'),
    ('candidate_source_audit', 'scripts/candidate_source_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ 外置卷角色与依赖**（⚠ 2026-11-10 新增）：⚠ 卷名不是身份、UUID 才是
    #   ⇒ ⇒ **改名没改声明**判红 · ⚠ **读不到 ≠ 坏了**判不可判 · ⚠ 只读
    ('volume_role_audit', 'scripts/volume_role_audit.py', ('--json',), None),
    ('ci_gate_reachability_audit', 'scripts/ci_gate_reachability_audit.py', ('--json',), None),
    ('ci_scope_audit', 'scripts/ci_scope_audit.py', ('--json',), None),
    ('data_class_audit', 'scripts/data_class_audit.py', ('--json',), None),
    ('daily_reading_coverage_audit', 'scripts/daily_reading_coverage_audit.py', ('--json',), None),
    ('declaration_admission', 'scripts/declaration_admission.py', ('--json',), None),
    ('declared_count_audit', 'scripts/declared_count_audit.py', ('--json',), None),
    ('declared_surface_audit', 'scripts/declared_surface_audit.py', ('--json',), None),
    # ⚠ 部署副本漂移体检（2026-12-06）—— 只读 git 读命令，不 fetch/不改仓；
    #   部署根不存在时报 undecidable（不可判 ≠ 没漂）。
    ('deploy_drift_audit', 'scripts/deploy_drift_audit.py', ('--json', '--superroot-face'), None),
    ('deploy_tree_audit', 'scripts/deploy_tree_audit.py', ('--json',), None),
    ('documents_change_audit', 'scripts/documents_change_audit.py', ('--json', '--no-write'), None),
    ('domain_boundary_audit', 'scripts/domain_boundary_audit.py', ('--json',), None),
    ('evidence_index_audit', 'scripts/evidence_index_audit.py', ('--json',), None),
    ('fleet_worker_drift_audit', 'scripts/fleet_worker_drift_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ §5.171：门禁基线体检**（⚠ 「这份基线此刻还成不成立」）
    #   ⚠ **它要吃一份【今天的观测产物】**（⚠ `opt_in_faces.py --out-dir` 落的那份）
    #   ⇒ ⇒ **⇒ 没有那份 ⇒ ⇒ 它报 `UNJUDGEABLE`**（⚠ 不许折成「没腐」）
    #   ⇒ ⇒ **⇒ 而那份产物由每日编排前置产出（⚠ mini 的 cron ＋ MBP 的包装脚本）**
    ('gate_baseline_audit', 'scripts/gate_baseline_audit.py', ('--json',), None),
    ('gate_semantics_audit', 'scripts/gate_semantics_audit.py', ('--json',), None),
    ('invariant_audit', 'scripts/invariant_audit.py', ('--json',), None),
    ('model_residency_audit', 'scripts/model_residency_audit.py', ('--json',), None),
    ('pending_item_audit', 'scripts/pending_item_audit.py', ('--json',), None),
    # ⚠ PVE 异机备份完整性体检（2026-12-08）—— 只读检查两端备份哈希、抽样覆盖与新鲜度
    ('pve_backup_integrity_audit', 'scripts/pve_backup_integrity_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠§ **端口漂移的那条链**（2026-11-08）
    #   ⚠ **端点/端口的唯一真源在 fleet-ops**（`inventory/hosts.toml`）⇒ 本仓 `config/ports.json`
    #     退成语义层（域 / 转发 / 同名异服消歧）+ 指针 ⇒ ⇒ **两份事实的漂移必须机器判**
    #   ⚠ 它读的是**兄弟仓的 JSON 投影**（不碰 TOML）⇒ 解释器 3.9 也能跑
    #   ⚠ 台账读不到 ⇒ 它报「不可判」（`verdict=unjudgeable`）⇒ ⇒ **不许折成「没漂移」**
    ('ports_ledger_reconcile_audit', 'scripts/ports_ledger_reconcile_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ §5.173：回执的『变了』能不能当趋势看**（⚠ 「有读数、没回执」那半的治法）
    #   ⚠ **它要吃那本包**（⚠ 仓外）⇒ ⇒ **⇒ 没有那份 ⇒ ⇒ 它报「不可判」**
    #   ⚠ ⇒ ⇒ **不许折成「没发现问题」**（⚠ §5.171 的同一条纪律）
    #   ⚠ ⚠⚠⚥ **⚠ 它是【回执的消费者】** ⇒ ⇒ **⇒ 「回执没有消费方」那条遗留结项**
    ('readings_trend_audit', 'scripts/readings_trend_audit.py', ('--json',), None),
    ('release_closure_audit', 'scripts/release_closure_audit.py', ('--json',), None),
    ('release_manifest_audit', 'scripts/release_manifest_audit.py', ('--json',), None),
    ('release_unit_audit', 'scripts/release_unit_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ §5.172：红的归因**（⚠ §5.154 立的那条 ⇒ ⇒ **今天解冻了**）
    #   ⚠ **⚠ 为什么现在能跑**：⚠ 它的两半输入**终于都有了**
    #   ⇒ ⇒ **观测那一半**：⚠ §5.171 落的产物（⚠ 每天一份）
    #   ⇒ ⇒ **采集那一半**：⚠ §5.172 落的采集快照（⚠ 每探针一份声明面）
    #   ⇒ ⇒ **⇒ 而此前它是【永远 SKIPPED】**（⚠ 因为那半采集产物【谁都不产出】）
    #   ⚠ **⚠ 缺输入时它报「不可判」**（⚠ 不许折成「没有红」⇒ ⇒ 不许折成「没问题」）
    ('red_attribution_audit', 'scripts/red_attribution_audit.py', ('--json',), None),
    ('resident_tick_audit', 'scripts/resident_tick_audit.py', ('--json',), None),
    ('restore_drill_audit', 'scripts/restore_drill_audit.py', ('--json',), None),
    ('rule_registry_scope_audit', 'scripts/rule_registry_scope_audit.py', ('--json',), None),
    ('runtime_snapshot_audit', 'scripts/runtime_snapshot_audit.py', ('--json', '--no-ssh'), None),
    ('section_number_registry', 'scripts/section_number_registry.py', ('--json',), None),
    ('section_pointer_audit', 'scripts/section_pointer_audit.py', ('--json',), None),
    ('self_limit_audit', 'scripts/self_limit_audit.py', ('--json',), None),
    ('skip_surface_audit', 'scripts/skip_surface_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠§ **§5.178：两台 studio 的【只读事实采集器】**（2026-11-08）
    #   ⚠ **它只产读数、不判红**（⚠ 退出码恒 0 ⇒ 判定写在 payload 里）
    #   ⚠ **远端只读**（⚠ `hostname` / `sysctl` / `ioreg` / `netstat` / `launchctl` /
    #     `crontab` / `git rev-parse`）⇒ ⇒ **不改两台 studio 的任何状态**
    #   ⚠⚠⚥ **⚠ 凭据边界**：⚠ 只采【存在性 ＋ 权限 ＋ 大小】⇒ ⇒ **永不回显任何凭据值**
    #   ⚠ **远端脚本走 stdin**（⚠ 不进 argv ⇒ ⇒ 不落在任何进程的命令行里）
    #   ⚠ **四态不许折**：⚠ 不可达 ⇒ `UNREACHABLE` ⇒ ⇒ **不许折成「它没有这些服务」**
    ('studio_facts_collect', 'scripts/studio_facts_collect.py', ('--json',), None),
    # ⚠⚠⚥⚠§ **§5.178：「台账锚点 vs 实测」的对账体检**（2026-11-08）
    #   ⚠ **它补的是既有链条上缺的那一环**：⚠ 前两条对账链比的都是【声明 × 声明】
    #   ⚠ ⇒ ⇒ **实物一直不在链里** ⇒ ⇒ 本条是【台账 × 机器上的实测事实】
    #   ⚠ **红＝台账标 active 的端点实测不在听**（⚠ 真漂移）· ⚠ **黄＝需人工裁决**
    #   ⚠ **实测多出来的端口只作信息**（⚠ 台账不必穷举 ⇒ ⇒ **不判红**）
    ('studio_ledger_anchor_audit', 'scripts/studio_ledger_anchor_audit.py', ('--json',), None),
    # ⚠⚠⚥⚠▣ **⚠ §5.174：「套件全绿」这句话的【分母】**（⚠ 绿是真的 ⇒ ⇒ 覆盖面是未知的）
    #   ⚠ **它量的是【这台机这个解释器下】实际跑了几条 / 跳了几条**（⚠ 机器相关）
    #   ⇒ ⇒ **⇒ CI 上那份【分母最确定】**（⚠ 钉 3.13 ＋ 装声明那份依赖）
    #   ⇒ ⇒ **⇒ 而本机那份【分母最小】**（⚠ mini 的 `python3.13` 没装声明过的 PyYAML）
    #   ⚠ **它只产读数、不判红**（⚠ ⇒ ⇒ 门禁面仍 41 · 探针数仍 13）
    ('suite_denominator_audit', 'scripts/suite_denominator_audit.py', ('--json',), None),
    ('thermal_threshold_audit', 'scripts/thermal_threshold_audit.py', ('--json',), None),
    # ⚠ **这一条要两份观测产物才能跑**（⚠ `--earlier/--later`）⇒ ⇒ 本次跑不了
    # ⚠ ⇒ ⇒ **写成 SKIPPED ＋ 把原因写出来**（⚠ 不许假装它跑过 ⇒ ⇒ 不许折成「没发现问题」）
    ('declaration_stability_audit', 'scripts/declaration_stability_audit.py', None,
     '⚠ 需要两份已存在的观测产物（`--earlier/--later`）⇒ ⇒ 本次没有 ⇒ ⇒ 不可判'),
    # ⚠⚠⚥⚠▣ **⚠ §5.172：`red_attribution_audit` 从这里【搬走了】** ——
    #   ⚠ 原来它在下面 ⇒ ⇒ 永远 `SKIPPED`（⚠ 理由写着「需要两份已存在的观测产物」）
    #   ⇒ ⇒ **⚠ 而那个理由只对了一半**（⚠ 观测产物 §5.171 之后有了）
    #   ⇒ ⇒ **⇒ 真正缺的是【采集产物】**（⚠ 没人产出）⇒ ⇒ **⇒ §5.172 补上了**
    #   ⇒ ⇒ **⇒ 所以它现在【能跑】了 ⇒ ⇒ 挪到上面那一段去**
)


def registry_entries(only=None):
    """⚠ **清单条目**（⚠ `only` 非空 ⇒ ⇒ 只留那几个）。"""
    entries = []
    for name, rel, args, skip_reason in AUDIT_REGISTRY:
        if only and name not in only:
            continue
        entries.append({
            'name': name,
            'path': rel,
            'args': list(args) if args is not None else None,
            'skip_reason': skip_reason,
        })
    return entries


def _parse_json(text):
    """⚠ **输出解不开 ⇒ ⇒ 返回 `None`**（⚠ 不许把解不开折成「空」）。"""
    if text is None:
        return None
    stripped = text.strip()
    if not stripped:
        return None
    try:
        return json.loads(stripped)
    except (ValueError, TypeError):
        return None


def run_one(entry, timeout=DEFAULT_TIMEOUT, runner=None):
    """⚠ **跑一个体检**（⚠ 只读 ⇒ ⇒ 不许有副作用）。"""
    run = runner or _default_runner
    out = {
        'name': entry['name'],
        'path': entry['path'],
        'state': READING,
        'exit_code': None,
        'seconds': None,
        'payload': None,
        'text': None,
        'note': None,
    }
    if entry.get('args') is None:
        out['state'] = SKIPPED
        out['note'] = entry.get('skip_reason') or '⚠ 本次没跑'
        return out
    argv = [sys.executable, str(ROOT / entry['path'])] + list(entry['args'])
    started = time.time()
    try:
        proc = run(argv, timeout=timeout)
    except Exception as exc:  # noqa: BLE001 —— 起不来 / 超时 ⇒ ⇒ 不可判
        out['state'] = UNJUDGEABLE
        out['seconds'] = round(time.time() - started, 3)
        out['note'] = '⚠ 跑不起来或超时：%s: %s' % (type(exc).__name__, exc)
        return out
    out['seconds'] = round(time.time() - started, 3)
    out['exit_code'] = proc.returncode
    stdout = proc.stdout or ''
    payload = _parse_json(stdout)
    if payload is not None:
        out['payload'] = payload
    else:
        out['text'] = stdout[-4000:]
    if proc.returncode != 0:
        out['state'] = NONZERO
        out['note'] = '⚠ 跑起来了但退出码非 0 ⇒ ⇒ **有话要说**（⚠ 不是「读不到」）'
        stderr = (proc.stderr or '').strip()
        if stderr:
            out['text'] = (stderr[-2000:] + '\n' + (out['text'] or '')).strip()
        return out
    if payload is None:
        # ⚠⚠⚥⚠▣ **§5.168：「退出码 0」≠「有读数」** —— ⚠ 这一条自己有自己的位置
        # ⚠ ⇒ ⇒ 原来这里直接落回 `READING` ⇒ ⇒ **一个什么都没吐的工具也算「有读数」**
        # ⚠ ⇒ ⇒ 而**清单里没带 `--json`** ⇒ ⇒ 每一条都会落到这里 ⇒ ⇒ **包里其实一行读数都没有**
        out['state'] = NO_READING
        out['note'] = ('⚠ 跑起来了、退出码 0，但【没给出机读读数】⇒ ⇒ '
                       '「调到了」≠「读到了」⇒ ⇒ 清单里多半该带 `--json`')
        return out
    return out


def _default_runner(argv, timeout=None):
    # ⚠⚠⚥ **不许用 `subprocess.run(timeout=)`**（⚠ 那是 POSIX 陷阱形状）
    return _br.run_compat(argv, capture_output=True, text=True,
                           timeout=timeout or DEFAULT_TIMEOUT, check=False)


def build_bundle(entries, timeout=DEFAULT_TIMEOUT, runner=None, tree_root=None,
                 code_identity=None):
    """⚠ **读数包**（⚠ 一条一条跑 ⇒ ⇒ 每条各自的状态）。

    ⚠⚠⚥⚠§ **§5.175：包带上【代码身份】** ——
    ⚠ `code_identity` **默认不填** ⇒ ⇒ `UNKNOWN` ⇒ ⇒ 「**没带身份**」⇒ ⇒ **不可判**
    （⚠ §5.173 的第六态 `UNIDENTIFIED` 的同一种口径 ⇒ ⇒ **不许折成「没变」**）
    ⇒ ⇒ ⇒ **而填它的是 CLI**（⚠ 那是真机上的那一次）⇒ ⇒ ⇒ **合同测试因此还是 hermetic**
    """
    results = [run_one(e, timeout=timeout, runner=runner) for e in entries]
    counts = {READING: 0, NONZERO: 0, UNJUDGEABLE: 0, SKIPPED: 0, NO_READING: 0}
    for row in results:
        counts[row['state']] = counts.get(row['state'], 0) + 1
    return {
        'tool': 'daily_readings',
        'generated_at': provenance().get('measured_from'),
        'provenance': provenance(),
        # ⚠⚠⚥⚠▣ **包要自报身份**（⚠ §5.170）——
        # ⚠ **「这份包是哪台机、哪棵树跑出来的」** ⇒ ⇒ **回执才知道两份包【可比不可比】**
        # ⇒ ⇒ ⚠ **⇒ 而「可比」这件事从来没人判过** ⇒ ⇒ **⇒ 跨树比较会把路径差异算成「读数变了」**
        'tree_root': str(tree_root if tree_root is not None else ROOT),
        # ⚠⚠⚥⚠§ **§5.175：再加一维——「哪一份代码」**（⚠ **身份面**，⚠ **不进 `provenance()`**）
        # ⇒ ⇒ ⚠ **不进 `provenance()` 的理由**：⚠ 那里的字段会被回执逐条比对
        # ⇒ ⇒ ⇒ 而 `git_head` / `git_dirty` **既不是「钟走了」、也不是「换解释器了」**
        # ⇒ ⇒ ⇒ 放进去会变成**假变化**（⚠ §5.173 抓到的那个病）⇒ ⇒ ⇒ **所以是独立一块**
        'code_identity': (dict(code_identity) if code_identity
                          else dict(UNKNOWN_CODE_IDENTITY)),
        'counts': counts,
        'entries': results,
    }


def bundle_stamp(bundle):
    """⚠ **包名里的那个时刻戳**（⚠ `2026-11-01T11:46:55Z` ⇒ ⇒ `20261101T114655Z`）。"""
    return (bundle.get('generated_at') or 'unknown').replace(':', '').replace('-', '')


def bundle_path(out_dir, stamp):
    """⚠ **包落在哪**（⚠ 仓外）。"""
    base = Path(os.path.expanduser(out_dir))
    base.mkdir(parents=True, exist_ok=True)
    return base / ('readings-%s.json' % stamp)


def prune_bundles(out_dir=DEFAULT_OUT_DIR, keep=DEFAULT_KEEP_DAYS, incoming_name=None):
    """⚠⚠⚥⚠▣ **剪掉过期的读数包**（⚠ §5.169）—— ⇒ ⇒ **封顶**。

    ⚠⚠⚥ **⚠ §5.171：留存策略提为共享实现**（⚠ `scripts/_retention.py`）
      ⇒ ⇒ **⚠ 唯一实现不许复制**（⚠ 观测产物那一族用同一条规矩 ⇒ ⇒ 两族不许各写一份）
      ⇒ ⇒ **⇒ 而 s5157 那三个锚点也一起搬到了共享实现那边**（⚠ 锚点必须跟着真值走）
    """
    return _retention.prune_family(out_dir, 'readings-*.json', keep, incoming_name)


def retention_receipt(pruned, keep):
    """⚠⚠⚥⚠▣ **留存回执**（⚠ §5.169）—— ⚠ **剪了什么、还剩多少 ⇒ ⇒ 必须写出来**。

    ⚠ **不许静默删**（⚠ 剪掉的那几个文件名要进包）
    ⚠ ⇒ ⇒ ⚠ 这就是「留存策略」的那份**可复核的回执**
    ⚠⚠⚥ **⚠ §5.171：实现提为共享**（⚠ `scripts/_retention.py`）
    """
    return _retention.retention_receipt(pruned, keep)


def run_receipt(out_dir=DEFAULT_OUT_DIR, timeout=60):
    """⚠⚠⚥⚠▣ **跑那份包的【回执】**（⚠ §5.169）—— ⇒ ⇒ **比【刚写的这一份】与上一份**。

    ⚠ **为什么是【跑完之后再比】**：⚠ 回执要读的就是刚落盘的那一份
    ⇒ ⇒ ⚠ **⇒ ⇒ 所以它是【收尾那一步】** ⇒ ⇒ **⇒ 不在体检清单里**
    ⇒ ⇒ ⚠ **⇒ ⇒ 而且【回执不与自己比】**（⚠ 它不进清单 ⇒ ⇒ 清单里没有它 ⇒ ⇒ 没有自指）

    ⚠ **只读**（⚠ 子进程只读那两包 ⇒ ⇒ 不写、不剪）⇒ ⇒ ⚠ 跑不起来 ⇒ ⇒ 返回 `None`
    """
    script = ROOT / 'scripts' / 'readings_receipt_audit.py'
    argv = [sys.executable, str(script), '--dir', str(out_dir), '--json']
    try:
        proc = _br.run_compat(argv, capture_output=True, text=True,
                              timeout=timeout, check=False)
    except Exception:  # noqa: BLE001 —— 回执跑不起来 ⇒ ⇒ 不许毁掉这一轮读数
        return None
    if proc.returncode != 0:
        return None
    return _parse_json(proc.stdout)


def write_bundle(bundle, out_dir=DEFAULT_OUT_DIR):
    """⚠ **落盘**（⚠ 仓外 ＋ 同时更新 `latest.json`）。"""
    path = bundle_path(out_dir, bundle_stamp(bundle))
    path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2,
                                sort_keys=True), encoding='utf-8')
    latest = Path(os.path.expanduser(out_dir)) / 'latest.json'
    latest.write_text(json.dumps(bundle, ensure_ascii=False, indent=2,
                                  sort_keys=True), encoding='utf-8')
    return path


def render(bundle):
    """⚠ **人看的摘要**（⚠ 四态分开报）。"""
    counts = bundle.get('counts') or {}
    lines = ['只读体检读数包（§5.164 · 只产读数 · 不判红）']
    prov = bundle.get('provenance') or {}
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    # ⚠⚠⚥⚠§ **§5.175：代码身份也要说人话**（⚠ **DIRTY ⇒ ⇒ 「对应哪一提交」不可判**）
    ident = bundle.get('code_identity') or {}
    lines.append('代码身份：%s · git_head=%s%s'
                 % (ident.get('code_state') or 'UNKNOWN',
                    (ident.get('git_head') or '?')[:12],
                    ' · ⚠ 工作树脏 ⇒ ⇒ 这份读数对应哪一提交【不可判】'
                    if ident.get('code_state') == 'DIRTY' else ''))
    lines.append('读数 %d 条 · 有读数 %d · 退出码非 0 %d · 不可判 %d · 本次没跑 %d · '
                 '⚠ 调到了却没读数 %d'
                 % (len(bundle.get('entries') or []), counts.get(READING, 0),
                    counts.get(NONZERO, 0), counts.get(UNJUDGEABLE, 0),
                    counts.get(SKIPPED, 0), counts.get(NO_READING, 0)))
    for row in bundle.get('entries') or []:
        lines.append('   · %-34s %-12s exit=%-5s %ss'
                     % (row.get('name'), row.get('state'),
                        row.get('exit_code'), row.get('seconds')))
    retention = bundle.get('retention') or {}
    if retention:
        lines.append('留存：保留最近 %s 份 · 这次剪掉 %s 份 · 剪完剩 %s 份'
                     % (retention.get('keep'), retention.get('pruned_count', 0),
                        retention.get('remaining')))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='只读体检的读数包（只产读数 · 不判红 · §5.164）')
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--list', action='store_true', help='只列会跑哪些体检')
    parser.add_argument('--only', action='append', dest='only',
                        help='只跑指定的体检（可重复）')
    parser.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT,
                        help='每个体检的超时秒数（默认 %d）' % DEFAULT_TIMEOUT)
    parser.add_argument('--out', default=DEFAULT_OUT_DIR, help='读数包落盘目录')
    parser.add_argument('--keep', type=int, default=DEFAULT_KEEP_DAYS,
                        help='保留最近几份读数包（默认 %d）' % DEFAULT_KEEP_DAYS)
    parser.add_argument('--no-write', action='store_true', help='不落盘')
    args = parser.parse_args(argv)

    entries = registry_entries(only=args.only)
    if args.list:
        for entry in entries:
            print(entry['name'])
        return 0
    if not entries:
        print('⚠ 没有匹配的体检', file=sys.stderr)
        return 2
    bundle = build_bundle(entries, timeout=args.timeout,
                          # ⚠⚠⚥⚠§ **§5.175：CLI 这一步才填【代码身份】**（⚠ 合同测试不填 ⇒ ⇒ hermetic）
                          code_identity=compute_code_identity(ROOT))
    if not args.no_write:
        incoming = 'readings-%s.json' % bundle_stamp(bundle)
        pruned = prune_bundles(args.out, keep=args.keep, incoming_name=incoming)
        bundle['retention'] = retention_receipt(pruned, args.keep)
        bundle['bundle_path'] = str(write_bundle(bundle, args.out))
        # ⚠⚠⚥⚠▣ **收尾：把回执写进包里**（⚠ §5.169）
        # ⚠ ⇒ ⇒ ⚠ **先落盘**（⚠ 回执要读的就是刚落盘的那一份）
        # ⚠ ⇒ ⇒ ⚠ **再算回执**（⚠ 比【刚写的这一份】与上一份）⇒ ⇒ **⇒ 这就是「有回执」**
        # ⚠ ⇒ ⇒ ⚠ **然后再写一次**（⚠ 带上回执）⇒ ⇒ ⚠ 回执是**包级字段**、不是清单里的一条
        # ⚠ ⇒ ⇒ ⚠ **⇒ ⇒ 「回执不与自己比」**（⚠ 它不在清单里 ⇒ ⇒ 没有自指）
        receipt = run_receipt(args.out)
        if receipt is not None:
            bundle['receipt'] = receipt
            write_bundle(bundle, args.out)
    if args.json:
        print(json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(bundle))
    return 0


if __name__ == '__main__':
    sys.exit(main())

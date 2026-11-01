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
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠ **每个体检的超时秒数**（⚠ 有界 ⇒ ⇒ 不许挂住整轮）
DEFAULT_TIMEOUT = 120

#: ⚠ **读数包的落盘目录**（⚠ **仓外** ⇒ ⇒ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
DEFAULT_OUT_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                               'work-agent', 'daily-readings')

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
#: ⚠⚠⚥⚠▣ **⚠ §5.168：每一条【可跑的】都必须带 `--json`** ——
#: ⚠ 原来一条都没带 ⇒ ⇒ **包里每一条的 `payload` 都是 `null`**
#: ⇒ ⇒ ⚠ ⇒ **「调到了」≠「读到了」** ⇒ ⇒ 那是第五态 `NO_READING` 要管的事
#: ⇒ ⇒ ⚠ **覆盖面由 `daily_reading_coverage_audit.py` 机检**（⚠ 本清单不许腐）
AUDIT_REGISTRY = (
    ('accepted_red_link_audit', 'scripts/accepted_red_link_audit.py', ('--json',), None),
    ('action_page_coverage_audit', 'scripts/action_page_coverage_audit.py', ('--json',), None),
    ('backup_release_audit', 'scripts/backup_release_audit.py', ('--json',), None),
    ('backup_scope_audit', 'scripts/backup_scope_audit.py', ('--json',), None),
    ('candidate_source_audit', 'scripts/candidate_source_audit.py', ('--json',), None),
    ('ci_gate_reachability_audit', 'scripts/ci_gate_reachability_audit.py', ('--json',), None),
    ('ci_scope_audit', 'scripts/ci_scope_audit.py', ('--json',), None),
    ('data_class_audit', 'scripts/data_class_audit.py', ('--json',), None),
    ('daily_reading_coverage_audit', 'scripts/daily_reading_coverage_audit.py', ('--json',), None),
    ('declaration_admission', 'scripts/declaration_admission.py', ('--json',), None),
    ('declared_count_audit', 'scripts/declared_count_audit.py', ('--json',), None),
    ('declared_surface_audit', 'scripts/declared_surface_audit.py', ('--json',), None),
    ('deploy_tree_audit', 'scripts/deploy_tree_audit.py', ('--json',), None),
    ('documents_change_audit', 'scripts/documents_change_audit.py', ('--json', '--no-write'), None),
    ('domain_boundary_audit', 'scripts/domain_boundary_audit.py', ('--json',), None),
    ('evidence_index_audit', 'scripts/evidence_index_audit.py', ('--json',), None),
    ('fleet_worker_drift_audit', 'scripts/fleet_worker_drift_audit.py', ('--json',), None),
    ('gate_semantics_audit', 'scripts/gate_semantics_audit.py', ('--json',), None),
    ('invariant_audit', 'scripts/invariant_audit.py', ('--json',), None),
    ('model_residency_audit', 'scripts/model_residency_audit.py', ('--json',), None),
    ('pending_item_audit', 'scripts/pending_item_audit.py', ('--json',), None),
    ('release_closure_audit', 'scripts/release_closure_audit.py', ('--json',), None),
    ('release_manifest_audit', 'scripts/release_manifest_audit.py', ('--json',), None),
    ('release_unit_audit', 'scripts/release_unit_audit.py', ('--json',), None),
    ('resident_tick_audit', 'scripts/resident_tick_audit.py', ('--json',), None),
    ('restore_drill_audit', 'scripts/restore_drill_audit.py', ('--json',), None),
    ('rule_registry_scope_audit', 'scripts/rule_registry_scope_audit.py', ('--json',), None),
    ('runtime_snapshot_audit', 'scripts/runtime_snapshot_audit.py', ('--json',), None),
    ('section_pointer_audit', 'scripts/section_pointer_audit.py', ('--json',), None),
    ('self_limit_audit', 'scripts/self_limit_audit.py', ('--json',), None),
    ('skip_surface_audit', 'scripts/skip_surface_audit.py', ('--json',), None),
    ('thermal_threshold_audit', 'scripts/thermal_threshold_audit.py', ('--json',), None),
    # ⚠ **这一条要两份观测产物才能跑**（⚠ `--earlier/--later`）⇒ ⇒ 本次跑不了
    # ⚠ ⇒ ⇒ **写成 SKIPPED ＋ 把原因写出来**（⚠ 不许假装它跑过 ⇒ ⇒ 不许折成「没发现问题」）
    ('declaration_stability_audit', 'scripts/declaration_stability_audit.py', None,
     '⚠ 需要两份已存在的观测产物（`--earlier/--later`）⇒ ⇒ 本次没有 ⇒ ⇒ 不可判'),
    # ⚠⚠⚥ **这一条与上面那条同型**（⚠ `--observations/--collect-dir` ⇒ ⇒ 要两份已有产物）
    # ⚠ ⇒ ⇒ **它是 §5.154 立的那条「红的归因」** ⇒ ⇒ 不跑 ⇒ ⇒ 归因读数不会每天刷新
    ('red_attribution_audit', 'scripts/red_attribution_audit.py', None,
     '⚠ 需要两份已存在的观测产物（`--observations/--collect-dir`）⇒ ⇒ 本次没有 ⇒ ⇒ 不可判'),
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


def build_bundle(entries, timeout=DEFAULT_TIMEOUT, runner=None):
    """⚠ **读数包**（⚠ 一条一条跑 ⇒ ⇒ 每条各自的状态）。"""
    results = [run_one(e, timeout=timeout, runner=runner) for e in entries]
    counts = {READING: 0, NONZERO: 0, UNJUDGEABLE: 0, SKIPPED: 0, NO_READING: 0}
    for row in results:
        counts[row['state']] = counts.get(row['state'], 0) + 1
    return {
        'tool': 'daily_readings',
        'generated_at': provenance().get('measured_from'),
        'provenance': provenance(),
        'counts': counts,
        'entries': results,
    }


def bundle_path(out_dir, stamp):
    """⚠ **包落在哪**（⚠ 仓外）。"""
    base = Path(os.path.expanduser(out_dir))
    base.mkdir(parents=True, exist_ok=True)
    return base / ('readings-%s.json' % stamp)


def write_bundle(bundle, out_dir=DEFAULT_OUT_DIR):
    """⚠ **落盘**（⚠ 仓外 ＋ 同时更新 `latest.json`）。"""
    stamp = (bundle.get('generated_at') or 'unknown').replace(':', '').replace('-', '')
    path = bundle_path(out_dir, stamp)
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
    lines.append('读数 %d 条 · 有读数 %d · 退出码非 0 %d · 不可判 %d · 本次没跑 %d · '
                 '⚠ 调到了却没读数 %d'
                 % (len(bundle.get('entries') or []), counts.get(READING, 0),
                    counts.get(NONZERO, 0), counts.get(UNJUDGEABLE, 0),
                    counts.get(SKIPPED, 0), counts.get(NO_READING, 0)))
    for row in bundle.get('entries') or []:
        lines.append('   · %-34s %-12s exit=%-5s %ss'
                     % (row.get('name'), row.get('state'),
                        row.get('exit_code'), row.get('seconds')))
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
    bundle = build_bundle(entries, timeout=args.timeout)
    if not args.no_write:
        bundle['bundle_path'] = str(write_bundle(bundle, args.out))
    if args.json:
        print(json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(bundle))
    return 0


if __name__ == '__main__':
    sys.exit(main())

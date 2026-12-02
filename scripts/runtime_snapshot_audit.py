#!/usr/bin/env python3
"""**本机运行态快照**的体检（只读 · 非探针 · §5.163）

⚠⚠⚥⚠▣ **主题**（⚠ §5.162 之后的实测）——
⚠ **「快照必腐」**（⚠ 这句是 AGENTS.md 自己写着的规矩）⇒ ⇒ **文档正文里放运行态数字**
⇒ ⇒ **那个数一定会腐** ⇒ ⇒ ⚠ §5.162 只订正了一次 ⇒ ⇒ ⚠ **下一次还会腐**（⚠ 那个洞）
⇒ ⇒ ✅ **§5.163 的做法**：⚠ **数字搬进册子**（⚠ `config/runtime-snapshot.json`
· ⚠ 带 `measured_from` ＋ **机器归属**）⇒ ⇒ **AGENTS.md 正文只留【指针 ＋ 自查命令】**
⇒ ⇒ **正文里不再有会腐的数** ⇒ ⇒ **这个病从结构上没了**
⇒ ⇒ 而 **册子里的数**仍会腐 ⇒ ⇒ **这份体检就是给它们对账的**（⚠ 只产读数 · 不判红）

⚠⚠⚥⚠▣ **机器相对**（⚠ 不是跨机对账）——
⚠ 本册的每个数**属于一台机器** ⇒ ⇒ **拿 mini 的数去判 MBP 就是假红**（⚠ §5.149 的射程纪律）
⇒ ⇒ ⚠ **审计只对账「当前这台机」的那一份** ⇒ ⇒ **对不上机器 ⇒ ⇒ 报「不可判」**
⇒ ⇒ ⚠ **不是「没坏」**（⚠ 不可判 ≠ 没坏）

⚠⚠⚥⚠▣ **可达性【不许判漂】**（⚠ 本波当场想到的那一处）——
⚠ SSH 可达性是**瞬时**的 ⇒ ⇒ **对面机器可能只是睡着了** ⇒ ⇒ ⚠ 拿它判漂
⇒ ⇒ **对睡着的那台机报「文档说错了」** ⇒ ⇒ ⚠ **那是假红**（⚠ 假红比不判更坏）
⇒ ⇒ ✅ **所以 SSH 那一族只出【读数】，不出判定**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/runtime_snapshot_audit.py
    python3 scripts/runtime_snapshot_audit.py --json
    python3 scripts/runtime_snapshot_audit.py --no-ssh          # 不做连通性探测
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import _bounded_read as _br  # noqa: E402 —— §5.115 的唯一真源（子进程不许有 timeout 陷阱）
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠ **快照册**（⚠ 相对仓根）
REGISTRY_REL = ('config', 'runtime-snapshot.json')

# ⚠⚠⚥⚠▣ **四态不许折**（⚠ 跟仓里其他判据一个口径）
INTACT = 'INTACT'
DRIFT = 'DRIFT'
UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **crontab 行的归类**（⚠ 顺序有意义 ⇒ ⇒ 先命中先算）
CRONTAB_BUCKETS = (
    ('to_work_agent_repo', 'Project/work-agent'),
    ('to_workspace', 'Workspace'),
    ('to_local_bin', '/.local/bin/'),
)

#: ⚠ **SSH 连通性探测的超时秒数**（⚠ 有界 ⇒ ⇒ 不许挂住）
SSH_TIMEOUT = 5


def load_registry(root=None):
    """⚠ **读快照册**（⚠ 读不到 ⇒ ⇒ 不可判，不许折成「没有快照」）。"""
    base = Path(root or ROOT)
    path = base.joinpath(*REGISTRY_REL)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception as exc:  # noqa: BLE001 —— 读失败就是读不到
        return None, str(exc)
    if not isinstance(data, dict):
        return None, '快照册不是一个对象'
    return data, None


def machine_entry(registry, node):
    """⚠ **取【当前这台机】的那一份**（⚠ 对不上机器 ⇒ ⇒ `None` ⇒ ⇒ 不可判）。"""
    machines = (registry or {}).get('machines') or {}
    entry = machines.get(node)
    if not isinstance(entry, dict):
        return None
    return entry


def measure_launchagents(launch_dir):
    """⚠ **实测：LaunchAgent**（⚠ 读不到 ⇒ ⇒ `None`，⚠ 不许折成 0）。"""
    try:
        with os.scandir(launch_dir) as entries:
            names = sorted(
                entry.name[:-len('.plist')]
                for entry in entries
                if entry.name.endswith('.plist') and entry.is_file(follow_symlinks=True)
            )
    except OSError:
        return None
    return {
        'total': len(names),
        'com_local_count': sum(1 for n in names if n.startswith('com.local.')),
        'com_local_names': [n for n in names if n.startswith('com.local.')],
        'com_fleetops_count': sum(1 for n in names if n.startswith('com.fleetops.')),
    }


def measure_crontab(lines):
    """⚠ **实测：crontab 条数与归类**（⚠ 行是已过滤掉注释与空行的）。"""
    out = {'total': len(lines)}
    for key, needle in CRONTAB_BUCKETS:
        out[key] = sum(1 for line in lines if needle in line)
    out['other'] = out['total'] - sum(out[k] for k, _ in CRONTAB_BUCKETS)
    return out


def read_crontab_lines(runner=None):
    """⚠ **读 crontab**（⚠ 读不到 ⇒ ⇒ `None`，⚠ 不许折成「一条都没有」）。"""
    run = runner or _default_crontab_runner
    try:
        text = run()
    except Exception:  # noqa: BLE001 —— 读失败就是读不到
        return None
    if text is None:
        return None
    return [ln for ln in text.split('\n') if ln.strip() and not ln.strip().startswith('#')]


def _default_crontab_runner(command_runner=None):
    # ⚠⚠⚥ **不许用 `subprocess.run(timeout=)`**（⚠ 那是 POSIX 陷阱形状）
    #   ⇒ ⇒ **唯一的硬边界是【进程边界】**（⚠ 实现见 `scripts/_bounded_read.py`）
    run = command_runner or _br.run_compat
    proc = run(['crontab', '-l'], capture_output=True, text=True,
               timeout=SSH_TIMEOUT, check=False)
    if proc.returncode == 0:
        return proc.stdout or ''
    # macOS reports an explicitly absent per-user crontab as exit 1 plus this
    # message. Other failures (including an unresolvable uid) are unreadable.
    error = (proc.stderr or '').strip().lower()
    if error.startswith('crontab: no crontab for '):
        return ''
    raise RuntimeError('crontab read failed')


def measure_ssh(aliases, runner=None):
    """⚠ **实测：SSH 可达性**（⚠ 只出读数 ⇒ ⇒ **不许拿它判漂**，⚠ 见文首）。

    ⚠⚠⚥ **三桶不许折成两桶**（⚠ 仓里的老规矩）——
    ⚠ **探测失败（超时 / 进程起不来）** ⇒ ⇒ **不许说成「不可达」**
    ⇒ ⇒ **那是「读不到」** ⇒ ⇒ 单独一桶 `unreadable`
    """
    run = runner or _default_ssh_runner
    reachable, unreachable, unreadable = [], [], []
    for alias in aliases:
        try:
            ok = run(alias)
        except Exception:  # noqa: BLE001 —— 探测失败就是不可判，不许折成「不可达」
            unreadable.append(alias)
            continue
        (reachable if ok else unreachable).append(alias)
    return {'reachable': sorted(reachable), 'unreachable': sorted(unreachable),
            'unreadable': sorted(unreadable)}


def _default_ssh_runner(alias):
    # ⚠⚠⚥ **不许用 `subprocess.run(timeout=)`**（⚠ 那是 POSIX 陷阱形状）
    proc = _br.run_compat(
        ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=%d' % SSH_TIMEOUT,
         '-o', 'StrictHostKeyChecking=no', alias, 'true'],
        capture_output=True, text=True, timeout=SSH_TIMEOUT + 5, check=False)
    return proc.returncode == 0


def _row(field, declared, measured, note=None):
    """⚠ **一行判定**（⚠ 三态：INTACT / DRIFT / UNJUDGEABLE）。"""
    if declared is None or measured is None:
        state = UNJUDGEABLE
    elif declared == measured:
        state = INTACT
    else:
        state = DRIFT
    row = {'field': field, 'declared': declared, 'measured': measured,
           'state': state}
    if note:
        row['note'] = note
    return row


def compare_launchagents(declared, measured):
    """⚠ **LaunchAgent 那一族对账**（⚠ 声明里没有的字段 ⇒ ⇒ 不可判）。"""
    rows = []
    dec = declared or {}
    mea = measured or {}
    for field in ('total', 'com_local_count', 'com_fleetops_count'):
        rows.append(_row('launchagents.%s' % field, dec.get(field), mea.get(field)))
    dec_names = dec.get('com_local_names')
    mea_names = mea.get('com_local_names')
    if dec_names is None or mea_names is None:
        rows.append(_row('launchagents.com_local_names', dec_names, mea_names,
                         '⚠ 名录有一边没登记 ⇒ ⇒ 不可判'))
    else:
        rows.append(_row('launchagents.com_local_names',
                         sorted(dec_names), sorted(mea_names),
                         '⚠ 名字集合（⚠ 排序后比）'))
    return rows


def compare_crontab(declared, measured):
    """⚠ **crontab 那一族对账**（⚠ 声明里没有的字段 ⇒ ⇒ 不可判）。"""
    rows = []
    dec = declared or {}
    mea = measured or {}
    for field in ('total', 'to_workspace', 'to_local_bin', 'to_work_agent_repo',
                  'other'):
        rows.append(_row('crontab.%s' % field, dec.get(field), mea.get(field)))
    return rows


def audit(root=None, launch_dir=None, crontab_lines=None, ssh_runner=None,
          with_ssh=True, node=None):
    """⚠ **体检主体**（⚠ 只读）。"""
    registry, err = load_registry(root)
    node = node or provenance()['machine_node']
    result = {
        'registry': '/'.join(REGISTRY_REL),
        'machine_node': node,
        'provenance': provenance(),
        'rows': [],
        'readings': {},
        'errors': [],
    }
    if registry is None:
        result['errors'].append('快照册读不到：%s' % err)
        result['verdict'] = UNJUDGEABLE
        return result

    entry = machine_entry(registry, node)
    if entry is None:
        result['errors'].append(
            '⚠ 快照册里没有【%s】这一份 ⇒ ⇒ 本机无快照可比 ⇒ ⇒ 不可判' % node)
        result['verdict'] = UNJUDGEABLE
        return result

    result['measured_from'] = entry.get('measured_from')
    result['self_check_command'] = registry.get('self_check_command')

    mea_la = measure_launchagents(launch_dir) if launch_dir else None
    mea_cron = measure_crontab(crontab_lines) if crontab_lines is not None else None
    result['rows'].extend(compare_launchagents(entry.get('launchagents'), mea_la))
    result['rows'].extend(compare_crontab(entry.get('crontab'), mea_cron))

    if with_ssh:
        declared_ssh = entry.get('ssh') or {}
        aliases = sorted(set(declared_ssh.get('reachable') or [])
                         | set(declared_ssh.get('unreachable') or []))
        reading = measure_ssh(aliases, ssh_runner) if aliases else {}
        result['readings']['ssh'] = reading
        result['ssh_note'] = ('⚠ **可达性是瞬时的** ⇒ ⇒ **不判漂**'
                              '（⚠ 对面可能只是睡着了）⇒ ⇒ 只出读数')
    return result


def verdict_of(rows):
    """⚠ **整体裁决**（⚠ 四态不许折：⚠ 只要有一行不可判就报不可判）。"""
    if not rows:
        return UNJUDGEABLE
    if any(r['state'] == DRIFT for r in rows):
        return DRIFT
    if any(r['state'] == UNJUDGEABLE for r in rows):
        return UNJUDGEABLE
    return INTACT


def text_report(result):
    lines = ['本机运行态快照体检（只读 · 不判红 · §5.163）']
    prov = result.get('provenance') or {}
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    if result.get('errors'):
        for e in result['errors']:
            lines.append('⚠ %s' % e)
    lines.append('裁决：%s' % result.get('verdict', verdict_of(result.get('rows') or [])))
    if result.get('measured_from'):
        lines.append('快照册里那一份的测量时刻：%s' % result['measured_from'])
    for r in result.get('rows') or []:
        lines.append('   · %-36s 声明 %s / 实测 %s ⇒ %s'
                     % (r['field'], r['declared'], r['measured'], r['state']))
    ssh = (result.get('readings') or {}).get('ssh')
    if ssh:
        lines.append('   · SSH 可达：%s · 不可达：%s · 读不到：%s %s'
                     % (', '.join(ssh.get('reachable') or []),
                        ', '.join(ssh.get('unreachable') or []),
                        ', '.join(ssh.get('unreadable') or []),
                        result.get('ssh_note') or ''))
    if result.get('self_check_command'):
        lines.append('自查命令：%s' % result['self_check_command'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='本机运行态快照体检（只读 · 不判红）')
    parser.add_argument('--root', default=None, help='仓根（默认本仓）')
    parser.add_argument('--launch-dir', default=None,
                        help='LaunchAgent 目录（默认 ~/Library/LaunchAgents）')
    parser.add_argument('--no-ssh', action='store_true', help='不做连通性探测')
    parser.add_argument('--json', action='store_true', help='机读输出')
    args = parser.parse_args(argv)

    home = os.path.expanduser('~')
    launch_dir = args.launch_dir or os.path.join(home, 'Library', 'LaunchAgents')
    lines = read_crontab_lines()
    result = audit(root=args.root, launch_dir=launch_dir, crontab_lines=lines,
                   with_ssh=not args.no_ssh)
    result['verdict'] = verdict_of(result.get('rows') or [])
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(text_report(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""**知识域的变更对账**（§5.165 · USER-ACTIONS #117）

⚠⚠⚥⚠▣ **这一波在补什么**（⚠ #116 / #117）——
⚠ §5.159 实测：⚠ 2026-10-31 **08:52** ＋ **15:05** 两次作业改了 `~/Documents/@工作文档`
⚠ ⇒ ⇒ ⚠ **omostation 事件账本 0 行** ⇒ ⇒ ⚠ **那些改动一笔都没进账**
⚠ ⇒ ⇒ ⚠ **没有账 ⇒ 任何「变了」都只能靠【快照 / 时间戳 / 目录 mtime】反推**
⇒ ⇒ ✅ **⇒ 本脚本是那本「逐文件可对账的清单」**（⚠ USER-ACTIONS #117 的 ②）

⚠⚠⚥⚠▣ **两半，各管一件事**（⚠ **并排看才「逐条对得上」**）——
① ⚠ **omostation 那一侧**：⚠ **谁在什么时候动了这个域**（⚠ 作业身份 ＋ 声明写入面 ＋ 状态）
   ⇒ ⇒ ⚠ 读法：`runtime/omo/event-ledger.sqlite3` 里 `Documents.DomainChange.v1` 那一族
② ⚠ **本仓这一侧**：⚠ **到底哪些文件变了**（⚠ 路径 ＋ 大小 ＋ mtime 的逐文件基线 ＋ 与上一次的差）
   ⇒ ⇒ ⚠ 基线落在**仓外** `~/.local/state/work-agent/baselines/unit-domain/`

⚠⚠⚥⚠▣ **四态不许折**（⚠ 仓里的老规矩）——
⚠ `COMPARED`（⚠ 有基线 ＋ 算出了差）· ⚠ `BASELINE_WRITTEN`（⚠ **第一次** ⇒ ⇒ 没有可比的上一次）
⚠ `UNJUDGEABLE`（⚠ 读不到域 / 读不到账本 ⇒ ⇒ **不可判 ≠ 没坏 ≠ 没变**）· ⚠ `DEGRADED`（⚠ 算出了差 ＋ 但有一侧读不到）

⚠⚠⚥⚠▣ **整体裁决不许把「第一次」折成「对上了」**（⚠ 本脚本自己踩过这个形状）——
⚠ **第一次跑 ⇒ ⇒ 没有可比的上一次** ⇒ ⇒ ⚠ 整体是 `BASELINE_WRITTEN`
⚠ ⇒ ⇒ ⚠ **不是 `COMPARED`**（⚠ 「对上了」这句话在没有上一次时是**假的**）

用法：
    python3 scripts/documents_change_audit.py            # 对账 ＋ 写新基线
    python3 scripts/documents_change_audit.py --json
    python3 scripts/documents_change_audit.py --no-write  # 不落盘
    python3 scripts/documents_change_audit.py --ledger <omostation 账本路径>
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import _bounded_read as _br  # noqa: E402 —— §5.115 的唯一真源
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠ **基线落盘目录**（⚠ **仓外** ⇒ ⇒ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
DEFAULT_BASELINE_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                                    'work-agent', 'baselines', 'unit-domain')

#: ⚠ **omostation 事件账本**（⚠ ADR-0456 那个 state root 下的同名文件）
DEFAULT_LEDGER = os.path.join(os.path.expanduser('~'), '.local', 'opt', 'omostation',
                              'runtime', 'omo', 'event-ledger.sqlite3')

#: ⚠ **留痕事件类型**（⚠ 与 omostation 侧那一份同源）
LEDGER_EVENT_TYPE = 'Documents.DomainChange.v1'

#: ⚠ **单位域的 data_class**（⚠ 与 `memory_layer_probe` 的分类口径同源）
UNIT_CLASS = 'unit-restricted'

#: ⚠ **四态**（⚠ 不许折）
COMPARED = 'COMPARED'
BASELINE_WRITTEN = 'BASELINE_WRITTEN'
UNJUDGEABLE = 'UNJUDGEABLE'
DEGRADED = 'DEGRADED'


# --------------------------------------------------------------------------
# ① 本仓这一侧：逐文件基线
# --------------------------------------------------------------------------
def unit_domain_dirs(registry_path=None, mcp_envs=None, timeout=None):
    """⚠ **单位域的目录清单**（⚠ **引 `memory_layer_probe` 那几份实现** ⇒ ⇒ 不许复制）。

    ⚠⚠⚥ **只借三样纯函数**（⚠ `parse_domain_registry` / `resolve_domain_dir` /
    `classify_domain`）—— ⚠ **不借 `build_ingest_report`**：
    ⚠ 那一份会去**量体量**（⚠ 子进程）＋ **读 `~/.claude.json`**（⚠ 摄入根）
    ⇒ ⇒ ⚠ 那些与「哪些文件变了」无关 ⇒ ⇒ ⚠ 而它们会让读数**依赖本机是谁**
    ⇒ ⇒ ⚠ **hermetic 的判据是「两台机跑出来的数必须一样」**

    :returns: `(dirs, error)` —— ⚠ **读不到 ⇒ ⇒ `dirs` 是 `None`**（⚠ 不许折成空列表）
    """
    import memory_layer_probe as mlp

    path = mlp.resolve_registry_path(
        os.path.expanduser('~'), mcp_envs or {}, override=registry_path)
    if not path:
        return None, '⚠ 注册表路径解析不出来'
    status, text = _br.read_text_bounded(path, timeout=timeout or _br.DEFAULT_TIMEOUT)
    if status != _br.STATUS_OK:
        return None, '⚠ 注册表读不到：%s（%s）' % (path, status)
    dirs = []
    for entry in mlp.parse_domain_registry(text or ''):
        data_class = mlp.classify_domain(entry.get('id'), entry.get('path'))
        if data_class != UNIT_CLASS:
            continue
        domain_dir = mlp.resolve_domain_dir(path, entry.get('path'))
        if domain_dir:
            dirs.append({'id': entry.get('id'), 'dir': domain_dir})
    if not dirs:
        return None, '⚠ 注册表读到了，但一个单位域都没有'
    return dirs, None


def scan_files(domain_dirs, timeout=120):
    """⚠ **逐文件扫一遍**（⚠ 路径 ＋ 大小 ＋ mtime）—— ⚠ 读不到 ⇒ ⇒ 返回 `(None, error)`。

    ⚠⚠⚥ **为什么不许折成空列表**：⚠ 「一个文件都没有」与「读不到」是两句不同的话。

    ⚠⚠⚥ **嵌套域天然去重**（⚠ 单位域 5 个里有 4 个**嵌在** `work-docs` 里面
    ⇒ ⇒ ⚠ 同一份文件会被扫两遍）—— ⚠ **但本函数以【路径】为键**
    ⇒ ⇒ ⚠ **同一个路径只留一份** ⇒ ⇒ ⚠ 不许再手动剔一次（⚠ 那会剔错）
    """
    out = {}
    for entry in domain_dirs:
        base = Path(entry['dir'])
        try:
            for path in base.rglob('*'):
                # ⚠⚠⚥ **单个条目读不到 ⇒ ⇒ 跳过它**（⚠ 坏链接 / 过长路径 / 权限）
                #   ⇒ ⇒ **不许让一个坏条目把整轮扫废掉**（⚠ 那会把「读不到」升级成「全废」）
                try:
                    stat = path.lstat()
                    kind = 'link' if path.is_symlink() else ('file' if path.is_file() else None)
                except OSError:
                    continue
                if kind:
                    out[str(path)] = {'size': stat.st_size, 'mtime': int(stat.st_mtime),
                                      'kind': kind}
        except Exception as exc:  # noqa: BLE001 —— 读不到就是读不到
            return None, '%s: %s' % (type(exc).__name__, exc)
    return out, None


#: ⚠⚠⚥ **差值清单的单侧上限**（⚠ §5.168）——
#: ⚠ **计数永远精确 · 清单可以截断**（⚠ 截断必须**看得见** ⇒ ⇒ 不许静默截）
#: ⇒ ⇒ ⚠ 「逐文件本体进 report」⇒ ⇒ 几万个条目 ⇒ ⇒ 几 MB ⇒ ⇒ **JSON 载荷会炸**
#: ⇒ ⇒ ⚠ 而这份读数每天要落一份包 ⇒ ⇒ 不封顶 ⇒ ⇒ **包会一天比一天大**
DEFAULT_MAX_DIFF_ITEMS = 200


def diff_baselines(old, new, max_items=DEFAULT_MAX_DIFF_ITEMS):
    """⚠ **逐条差**（⚠ 加了什么 / 少了什么 / 变了什么）。

    ⚠ **只比路径与（大小 · mtime）**（⚠ 内容哈希太贵 ⇒ ⇒ 那是另一个量级的账）。

    ⚠⚠⚥⚠▣ **⚠ §5.168 补的一条硬边界：清单封顶、计数不封顶** ——
    ⚠ §5.165 写的是「⚠ **逐文件本体不进 report** ⇒ ⇒ 只留计数 ＋ 差」
    ⇒ ⇒ ⚠ **而那条只对【人看的渲染】成立**（⚠ 渲染只打计数）
    ⇒ ⇒ ⚠ **机读载荷里那份是【全量逐文件清单】** ⇒ ⇒ ⚠ **那句话当时是假的**
    ⇒ ⇒ ⚠ **本函数现在把清单截断，并逐项写明「截了没有」**（⚠ 不许静默截）
    ⇒ ⇒ ⚠ `max_items=None` ⇒ ⇒ **不封顶**（⚠ 那是【显式选择】，不是默认）
    """
    old = old or {}
    new = new or {}
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = []
    for path in sorted(set(old) & set(new)):
        a, b = old[path], new[path]
        if a.get('size') != b.get('size') or a.get('mtime') != b.get('mtime'):
            changed.append({'path': path,
                            'old_size': a.get('size'), 'new_size': b.get('size'),
                            'old_mtime': a.get('mtime'), 'new_mtime': b.get('mtime')})
    if max_items is None:
        cut_added, cut_removed, cut_changed = added, removed, changed
    else:
        cut_added, cut_removed, cut_changed = (added[:max_items], removed[:max_items],
                                              changed[:max_items])
    return {'added': cut_added, 'removed': cut_removed, 'changed': cut_changed,
            'added_count': len(added), 'removed_count': len(removed),
            'changed_count': len(changed),
            'truncated': {'added': len(cut_added) < len(added),
                          'removed': len(cut_removed) < len(removed),
                          'changed': len(cut_changed) < len(changed)},
            'max_items': max_items}


# --------------------------------------------------------------------------
# ② omostation 那一侧：变更账
# --------------------------------------------------------------------------
def read_change_ledger(ledger_path=DEFAULT_LEDGER):
    """⚠ **读变更账**（⚠ 读不到 ⇒ ⇒ 返回 `None` ⇒ ⇒ **不可判 ≠ 没有变更**）。"""
    path = Path(os.path.expanduser(ledger_path))
    if not path.is_file():
        return None, '⚠ 账本不存在：%s' % path
    uri = 'file:%s?mode=ro' % urllib.parse.quote(str(path))
    try:
        conn = sqlite3.connect(uri, uri=True)
    except Exception as exc:  # noqa: BLE001
        return None, '⚠ 账本打不开：%s: %s' % (type(exc).__name__, exc)
    try:
        rows = list(conn.execute(
            "SELECT sequence, recorded_at, producer, payload_json FROM event_log "
            "WHERE event_type = ? ORDER BY sequence", (LEDGER_EVENT_TYPE,)))
    except Exception as exc:  # noqa: BLE001 —— 表不在 / 读不了 ⇒ ⇒ 不可判
        return None, '⚠ 账本读不了：%s: %s' % (type(exc).__name__, exc)
    finally:
        conn.close()
    entries = []
    for sequence, recorded_at, producer, payload_json in rows:
        try:
            payload = json.loads(payload_json)
        except (ValueError, TypeError):
            payload = {}
        entries.append({'sequence': sequence, 'recorded_at': recorded_at,
                        'producer': producer, 'payload': payload})
    domains = {}
    statuses = {}
    for entry in entries:
        payload = entry.get('payload') or {}
        key = str(payload.get('domain_id') or 'unknown-domain')
        domains[key] = domains.get(key, 0) + 1
        status = str(payload.get('status') or 'unknown-status')
        statuses[status] = statuses.get(status, 0) + 1
    return {'entries': entries, 'count': len(entries), 'domains': domains,
            'statuses': statuses, 'last': entries[-1] if entries else None}, None


# --------------------------------------------------------------------------
# 基线落盘
# --------------------------------------------------------------------------
def baseline_paths(baseline_dir):
    """⚠ **基线在哪**（⚠ 仓外）。"""
    base = Path(os.path.expanduser(baseline_dir))
    base.mkdir(parents=True, exist_ok=True)
    return base, base / 'latest.json'


def load_previous_baseline(baseline_dir):
    """⚠ **上一次那本**（⚠ 没有 ⇒ ⇒ `None` ⇒ ⇒ **「第一次」不许折成「没变」**）。"""
    _base, latest = baseline_paths(baseline_dir)
    if not latest.is_file():
        return None, None
    try:
        data = json.loads(latest.read_text(encoding='utf-8'))
    except (ValueError, TypeError, OSError):
        return None, None
    if not isinstance(data, dict):
        return None, None
    return data.get('files') or None, data


def write_baseline(baseline, baseline_dir, stamp):
    """⚠ **写新的一本**（⚠ 仓外）。"""
    base, latest = baseline_paths(baseline_dir)
    path = base / ('unit-domain-%s.json' % stamp)
    payload = json.dumps(baseline, ensure_ascii=False, indent=2, sort_keys=True)
    path.write_text(payload, encoding='utf-8')
    latest.write_text(payload, encoding='utf-8')
    return path


# --------------------------------------------------------------------------
# 主体
# --------------------------------------------------------------------------
def build_report(registry_path=None, ledger_path=DEFAULT_LEDGER,
                 baseline_dir=DEFAULT_BASELINE_DIR, mcp_envs=None, write=True):
    """⚠ **对账主体**（⚠ 只读 + 落盘仓外）。"""
    prov = provenance()
    report = {
        'tool': 'documents_change_audit',
        'provenance': prov,
        'baseline_dir': os.path.expanduser(baseline_dir),
        'ledger_path': os.path.expanduser(ledger_path),
        'files_state': UNJUDGEABLE,
        'ledger_state': UNJUDGEABLE,
        'errors': [],
    }
    # ⚠ **① 本仓这一侧**
    dirs, err = unit_domain_dirs(registry_path=registry_path, mcp_envs=mcp_envs)
    if dirs is None:
        report['errors'].append(err or '⚠ 单位域清单读不到')
    else:
        report['unit_domains'] = dirs
        scanned, scan_err = scan_files(dirs)
        if scanned is None:
            report['errors'].append('⚠ 单位域逐文件扫描失败：%s' % (scan_err or '未知'))
        else:
            previous, _raw = load_previous_baseline(baseline_dir)
            report['files_count'] = len(scanned)
            report['diff'] = diff_baselines(previous, scanned)
            report['has_previous'] = previous is not None
            report['files_state'] = COMPARED if previous is not None else BASELINE_WRITTEN
            # ⚠⚠⚥ **逐文件本体不进 report**（⚠ 几万条 ⇒ ⇒ 几 MB ⇒ ⇒ JSON 输出会炸）
            #   ⇒ ⇒ **只留计数 ＋ 差**（⚠ 差是【要看的】· 本体在仓外的基线文件里）
            if write:
                stamp = (prov.get('measured_from') or 'unknown').replace(':', '').replace('-', '')
                baseline = {'measured_from': prov.get('measured_from'),
                            'machine_node': prov.get('machine_node'),
                            'files': scanned}
                path = write_baseline(baseline, baseline_dir, stamp)
                report['baseline_path'] = str(path)

    # ⚠ **② omostation 那一侧**
    ledger, err = read_change_ledger(ledger_path)
    if ledger is None:
        report['errors'].append(err or '⚠ 变更账读不到')
        report['ledger'] = None
    else:
        report['ledger'] = {'count': ledger['count'], 'domains': ledger['domains'],
                            'statuses': ledger.get('statuses') or {},
                            'last': ledger['last']}
        report['ledger_state'] = COMPARED
    return report


def overall_state(report):
    """⚠ **整体裁决**（⚠ 四态不许折）。

    ⚠ **两侧都不可判 ⇒ ⇒ 不可判**（⚠ 不是「没变」）
    ⚠ **一侧不可判 ⇒ ⇒ 降级**（⚠ 算出了差也不许说成「对上了」）
    ⚠ **「第一次」⇒ ⇒ `BASELINE_WRITTEN`**（⚠ **不许折成 `COMPARED`**
    ⇒ ⇒ ⚠ 没有上一次时「对上了」是一句**假话**）
    """
    files_state = report.get('files_state')
    ledger_state = report.get('ledger_state')
    if files_state == UNJUDGEABLE and ledger_state == UNJUDGEABLE:
        return UNJUDGEABLE
    if UNJUDGEABLE in (files_state, ledger_state):
        return DEGRADED
    if files_state == BASELINE_WRITTEN:
        return BASELINE_WRITTEN
    return COMPARED


def render(report):
    lines = ['知识域变更对账（§5.165 · 只读 · 不判红）']
    prov = report.get('provenance') or {}
    lines.append('出处：measured_from=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_node')))
    lines.append('整体：%s' % overall_state(report))
    if report.get('unit_domains'):
        lines.append('单位域：%s'
                     % ', '.join('%s(%s)' % (d['id'], d['dir'])
                                 for d in report['unit_domains']))
    if report.get('files_state') == UNJUDGEABLE:
        lines.append('逐文件基线：不可判')
    else:
        diff = report.get('diff') or {}
        lines.append('逐文件基线：%s · 文件 %d 个 · ＋%d / －%d / 变 %d'
                     % (report.get('files_state'), report.get('files_count', 0),
                        diff.get('added_count', 0), diff.get('removed_count', 0),
                        diff.get('changed_count', 0)))
        # ⚠⚠⚥⚠▣ **§5.168：截断必须看得见**（⚠ 上面三个计数**永远精确** ⇒ ⇒ 不受截断影响）
        # ⚠ ⇒ ⇒ ⚠ 但**逐文件清单**被封顶了 ⇒ ⇒ 人看的那一面必须说清
        truncated = diff.get('truncated') or {}
        if any(truncated.values()):
            lines.append('   ⚠ 逐文件清单已封顶（上限 %s 条）⇒ ⇒ 上面是精确计数、下面是清单的前一段'
                         % diff.get('max_items'))
    ledger = report.get('ledger')
    if ledger is None:
        lines.append('omostation 变更账：不可判')
    else:
        lines.append('omostation 变更账：%s · %d 条 · 逐域 %s · 逐状态 %s'
                     % (report.get('ledger_state'), ledger.get('count', 0),
                        ledger.get('domains') or {},
                        ledger.get('statuses') or {}))
    for err in report.get('errors') or []:
        lines.append('   · %s' % err)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='知识域变更对账（只读 · 不判红）')
    parser.add_argument('--registry', default=None, help='域注册表路径（默认按仓内那份解析）')
    parser.add_argument('--ledger', default=DEFAULT_LEDGER, help='omostation 事件账本路径')
    parser.add_argument('--baseline-dir', default=DEFAULT_BASELINE_DIR, help='基线落盘目录')
    parser.add_argument('--no-write', action='store_true', help='不落盘')
    parser.add_argument('--json', action='store_true', help='机读输出')
    args = parser.parse_args(argv)

    report = build_report(registry_path=args.registry, ledger_path=args.ledger,
                          baseline_dir=args.baseline_dir, write=not args.no_write)
    report['verdict'] = overall_state(report)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())

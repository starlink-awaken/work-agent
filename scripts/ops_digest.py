#!/usr/bin/env python3
"""被动本地运维摘要；默认帮助，显式 --refresh 才生成私有新报告。"""
# ruff: noqa: UP017  # macOS system Python 3.9 compatibility.
import argparse
import hashlib
import json
import math
import os
import re
import stat
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
IDS = frozenset('mini mbp studio y7000p embp2014 um870 intel-mini-01 intel-mini-02 intel-mini-03 intel-mini-04 intel-mini-05 nas tencent-sh tencent-sv gcp aly bj-aly bd-bj bwg2 bwg3 hk-vm um870-vm101 um870-vm102 mac-mini'.split())
CLOUD_IDS = frozenset('tencent-sh tencent-sv gcp aly bj-aly bd-bj bwg2 bwg3 hk-vm'.split())
UNIT_NAMES = frozenset('sshd ssh tailscaled firewalld ufw nftables docker'.split())
UNIT_STATES = frozenset('active inactive failed activating deactivating reloading not-found unknown'.split())
ATTEMPT_STATUSES = frozenset('OK TIMEOUT HOSTKEY UNAUTHORIZED UNKNOWN'.split())
POSTURE_SCOPE = 'guest OS, listening sockets and selected unit states only'
HEX = re.compile(r'[0-9a-f]{40,64}\Z')
ALIASES = re.compile(r'[a-z][a-z0-9-]{0,40}\Z')
SCHEMAS = {'sources': ('schema', 'reports-source-catalog/v1', 'sources'),
           'tasks': ('schema_version', 'work-agent.plan/v1', 'tasks'),
           'assets': ('schema_version', 'work-agent.assets/v1', 'assets'),
           'fleet': ('schema_version', 'work-agent.fleet-observations/v1', 'observations')}
REASONS = frozenset('NOT_AUTHORIZED SSH_TIMEOUT SSH_ROUTE_REQUIRES_REVIEW SSH_FAILED UNKNOWN_HOST MISSING_ALIAS COLLECTION_FAILED INVALID_OUTPUT CAPTURE_FAILED LOCAL_HOST_IDENTITY_MISMATCH EXPLICIT_SSH_ALIAS_NOT_FOUND TOTAL_COMMAND_TIMEOUT PROCESS_START_FAILED INCOMPLETE_SYSTEM_FACTS SSH_UNKNOWN SSH_HOSTKEY SSH_UNAUTHORIZED DUPLICATE_ENDPOINT RECENT_TIMEOUT_NO_RETRY NONE'.split())
STATUSES = frozenset('OK SKIP SKIPPED TIMEOUT UNKNOWN HOSTKEY UNAUTHORIZED'.split())


def stamp(value):
    if not isinstance(value, str) or len(value) > 40 or 'T' not in value:
        return None
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return result.astimezone(timezone.utc) if result.tzinfo else None
    except ValueError:
        return None


def freshness(value, now, ttl):
    when = stamp(value)
    if when is None:
        return {'actual_time': None, 'ttl_seconds': ttl, 'age_seconds': None, 'state': 'UNKNOWN'}
    age = (now - when).total_seconds()
    state = 'FUTURE' if age < 0 else ('STALE' if ttl is not None and age > ttl else 'CURRENT')
    return {'actual_time': when.isoformat(), 'ttl_seconds': ttl, 'age_seconds': round(age, 1), 'state': state}


def checked_path(root, relative):
    current = root
    for part in Path(relative).parts:
        if part in {'..', '.'} or Path(relative).is_absolute():
            raise ValueError('UNSAFE_PATH')
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('SYMLINK_REJECTED')
    return current


def reject_constant(_):
    raise ValueError('NON_FINITE_JSON')


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('DUPLICATE_JSON_KEY')
        result[key] = value
    return result


def read_json(root, relative):
    path = checked_path(root, relative)
    fd = os.open(str(path), os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_BYTES:
            raise ValueError('INPUT_TYPE_OR_SIZE')
        raw = stream.read(MAX_BYTES + 1)
        after = os.fstat(stream.fileno())
    if len(raw) > MAX_BYTES or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('INPUT_CHANGED_OR_TOO_LARGE')
    obj = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject_constant)
    if not isinstance(obj, dict):
        raise ValueError('EXPECTED_OBJECT')
    return obj


def records(obj, key, limit=1000):
    value = obj.get(key)
    if not isinstance(value, list) or len(value) > limit or any(not isinstance(x, dict) for x in value):
        raise ValueError('INVALID_RECORDS')
    return value


def validate(kind, obj):
    if kind in SCHEMAS:
        field, expected, key = SCHEMAS[kind]
        if obj.get(field) != expected:
            raise ValueError('UNSUPPORTED_SCHEMA')
        rows = records(obj, key)
        if kind == 'sources' and any(not isinstance(x.get('relative_path'), str) or x.get('review_status') not in {'REVIEWED', 'UNREVIEWED'} for x in rows):
            raise ValueError('INVALID_SOURCE_RECORD')
        if kind == 'tasks' and any(not isinstance(x.get('id'), str) or not re.fullmatch(r'[A-Z][A-Z0-9-]{0,63}', x['id']) or x.get('status') not in {'planned', 'hold', 'in_progress', 'verified'} for x in rows):
            raise ValueError('INVALID_TASK_RECORD')
        if kind == 'tasks' and any(x.get('status') == 'verified' and not all(isinstance(x.get(k), str) and bool(x[k]) for k in ['runtime_task_ref', 'evidence_ref']) for x in rows):
            raise ValueError('VERIFIED_CANDIDATE_REQUIRES_REFERENCES')
        if kind in {'assets', 'fleet'}:
            if any(x.get('asset_id') not in IDS for x in rows):
                raise ValueError('UNREGISTERED_ASSET')
            if len({x['asset_id'] for x in rows}) != len(rows):
                raise ValueError('DUPLICATE_ASSET')
        if kind == 'fleet' and any(x.get('status') not in STATUSES for x in rows):
            raise ValueError('INVALID_COLLECTOR_STATUS')
    elif kind == 'posture':
        if obj.get('schema') != 'work-agent.cloud-posture/v1':
            raise ValueError('UNSUPPORTED_SCHEMA')
        rows = records(obj, 'observations', 9)
        if any(x.get('asset_id') not in CLOUD_IDS or x.get('status') not in STATUSES or x.get('scope') != POSTURE_SCOPE for x in rows):
            raise ValueError('INVALID_POSTURE_RECORD')
        if len({x['asset_id'] for x in rows}) != len(rows):
            raise ValueError('DUPLICATE_POSTURE_ASSET')
        for x in rows:
            facts = x.get('facts', {})
            if not isinstance(facts, dict):
                raise ValueError('INVALID_POSTURE_FACTS')
            if 'listeners' in facts and (not isinstance(facts['listeners'], list) or len(facts['listeners']) > 1000):
                raise ValueError('INVALID_LISTENERS')
            if 'units' in facts and not isinstance(facts['units'], dict):
                raise ValueError('INVALID_UNITS')
    elif kind == 'native':
        if obj.get('scope') != 'passive-cache-only':
            raise ValueError('INVALID_NATIVE_SCOPE')
        for x in records(obj, 'assets', 100):
            if x.get('asset_id') not in IDS or not isinstance(x.get('alias'), str) or not ALIASES.fullmatch(x['alias']) or x['alias'] not in IDS:
                raise ValueError('INVALID_NATIVE_ASSET')
            if not isinstance(x.get('maintenance'), bool) or not isinstance(x.get('optional'), bool):
                raise ValueError('INVALID_NATIVE_FLAGS')
            if x.get('cached_status') not in {'up', 'down', 'unknown'}:
                raise ValueError('INVALID_NATIVE_STATUS')
        for name in ['fleet_states_file', 'fleet_metrics_file']:
            meta = obj.get(name)
            if not isinstance(meta, dict) or not isinstance(meta.get('exists'), bool):
                raise ValueError('INVALID_CACHE_METADATA')
    elif kind == 'studio':
        if obj.get('schema') != 'work-agent.ops-studio-health/v1':
            raise ValueError('UNSUPPORTED_SCHEMA')
        records(obj, 'services', 100)
    elif kind == 'backup':
        if obj.get('schema') != 'work-agent.ops-second-host-backup/v1' or obj.get('scope') != 'configuration':
            raise ValueError('INVALID_BACKUP_SCOPE_OR_SCHEMA')
    elif kind == 'acceptance':
        if obj.get('schema_version', obj.get('schema')) != 'work-agent.acceptance-registry/v1':
            raise ValueError('UNSUPPORTED_SCHEMA')
        records(obj, 'entries')
    return obj


def load(root, relative, kind, now, ttl, time_key):
    meta = {'source': relative, 'kind': kind}
    try:
        obj = validate(kind, read_json(root, relative))
        meta.update(freshness(obj.get(time_key), now, ttl))
        return obj, meta
    except FileNotFoundError:
        meta.update({'actual_time': None, 'ttl_seconds': ttl, 'age_seconds': None, 'state': 'MISSING'})
    except (OSError, ValueError, TypeError, RecursionError):
        meta.update({'actual_time': None, 'ttl_seconds': ttl, 'age_seconds': None, 'state': 'INVALID'})
    return None, meta


def number(value, upper=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, int) and value > 10 ** 12:
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return value if upper is None or value <= upper else None


def safe_sha(value):
    return value if isinstance(value, str) and HEX.fullmatch(value) else 'UNKNOWN'


def posture_snapshots(root, now):
    candidates, rejected, failed = [], 0, False
    files = []
    relative = 'reports/local/cloud-posture'
    try:
        folder = checked_path(root, relative)
        if folder.exists() and not folder.is_dir():
            raise ValueError('INPUT_DIRECTORY_REQUIRED')
        if folder.is_dir():
            for path in folder.glob('*.json'):
                files.append(path)
                if len(files) > 1000:
                    raise ValueError('TOO_MANY_INPUTS')
            for path in sorted(files):
                obj, meta = load(root, path.relative_to(root).as_posix(), 'posture', now, 86400, 'observed_at')
                if obj is not None and stamp(obj.get('observed_at')) is not None:
                    candidates.append((stamp(obj['observed_at']), obj, meta))
                else:
                    rejected += 1
    except (OSError, ValueError):
        failed = True
    meta = {'source': relative + '/[latest-valid-json]', 'kind': 'posture',
            'actual_time': None, 'ttl_seconds': 86400, 'age_seconds': None,
            'state': 'INVALID' if failed or files else 'MISSING'}
    selected = None
    if candidates:
        _, selected, original_meta = max(candidates, key=lambda x: x[0])
        meta.update({k: v for k, v in original_meta.items() if k != 'source'})
        meta['selected_snapshot_state'] = meta['state']
    if rejected or failed:
        meta['state'] = 'INVALID'
    ingestion = {'accepted_count': len(candidates), 'rejected_count': rejected,
                 'degraded': bool(rejected or failed), 'overall_state': meta['state']}
    return candidates, selected, meta, ingestion


def posture_facts(raw):
    kernel = raw.get('kernel')
    kernel = kernel if (isinstance(kernel, str)
                        and re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,4}(?:[-+][A-Za-z0-9._+~-]{1,80})?', kernel)
                        and not re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', kernel)) else 'UNKNOWN'
    units = raw.get('units', {})
    return {'kernel': kernel,
            'effective_root': raw.get('effective_root') if isinstance(raw.get('effective_root'), bool) else None,
            'units': {name: units.get(name) if isinstance(units.get(name), str) and units.get(name) in UNIT_STATES else 'UNKNOWN' for name in sorted(UNIT_NAMES)},
            'listening_record_count': len(raw['listeners']) if isinstance(raw.get('listeners'), list) else None}


def connection_evidence(basic, posture, now, degraded):
    evidence = {asset: [] for asset in CLOUD_IDS}
    undated = {asset: 0 for asset in CLOUD_IDS}
    for source, snapshots, time_key, scope in [('basic_fleet', basic, 'generated_at', 'read_system_facts'),
                                               ('cloud_posture', posture, 'observed_at', POSTURE_SCOPE)]:
        for _, obj, _ in snapshots:
            snapshot_state = freshness(obj.get(time_key), now, 86400)['state']
            for item in obj['observations']:
                asset, status = item['asset_id'], item['status']
                when = stamp(item.get('observed_at'))
                # A skip is policy metadata, never a connection attempt.
                if asset not in CLOUD_IDS or status not in ATTEMPT_STATUSES:
                    continue
                if when is None:
                    undated[asset] += 1
                    continue
                temporal = freshness(item.get('observed_at'), now, 86400)
                evidence[asset].append((when, {'asset_id': asset, 'source': source,
                    'scope': scope, 'observed_at': when.isoformat(), 'status': status,
                    'snapshot_freshness': snapshot_state, **temporal}))
    result = []
    severity = {'OK': 0, 'UNKNOWN': 1, 'UNAUTHORIZED': 2, 'HOSTKEY': 3, 'TIMEOUT': 4}
    for asset in sorted(CLOUD_IDS):
        if not evidence[asset]:
            result.append({'asset_id': asset, 'source': None, 'scope': None, 'observed_at': None,
                           'status': 'UNKNOWN', 'state': 'UNKNOWN', 'connection': 'UNKNOWN',
                           'reason': 'NO_TIMESTAMPED_CONNECTION_ATTEMPT'})
            continue
        _, item = max(evidence[asset], key=lambda x: (x[0], severity[x[1]['status']]))
        item['degraded'] = degraded
        item['undated_attempt_count'] = undated[asset]
        item['connection'] = ('SSH_OBSERVATION_ONLY_NOT_BUSINESS_HEALTH'
                              if not degraded and not undated[asset] and item['state'] == 'CURRENT'
                              and item['snapshot_freshness'] == 'CURRENT' and item['status'] == 'OK' else 'UNKNOWN')
        result.append(item)
    return result


def build(root, now):
    inputs, data = [], {}
    configs = [('sources', 'reports/source-catalog.json', None, 'observed_at'),
               ('tasks', '.omo/task-pool.json', None, 'imported_at'),
               ('acceptance', '.omo/acceptance-registry.json', None, 'generated_at'),
               ('assets', 'config/assets.json', None, 'updated_at'),
               ('native', 'reports/local/ops-inputs/native-fleet.json', 7200, 'observed_at'),
               ('studio', 'reports/local/ops-inputs/studio-health.json', 2700, 'observed_at'),
               ('backup', 'reports/local/ops-inputs/second-host-backup.json', 172800, 'observed_at')]
    for kind, path, ttl, key in configs:
        data[kind], meta = load(root, path, kind, now, ttl, key)
        inputs.append(meta)
    candidates = []
    scan_invalid = False
    rejected_count = 0
    try:
        folder = checked_path(root, 'reports/local/fleet')
        files = sorted(folder.glob('*.json')) if folder.is_dir() else []
        if len(files) > 1000:
            raise ValueError('TOO_MANY_INPUTS')
        for path in files:
            obj, meta = load(root, path.relative_to(root).as_posix(), 'fleet', now, 86400, 'generated_at')
            if obj is not None and stamp(obj.get('generated_at')) is not None:
                candidates.append((stamp(obj['generated_at']), obj, meta))
            else:
                rejected_count += 1
    except (OSError, ValueError):
        files = None
        scan_invalid = True
    if candidates:
        _, data['fleet'], meta = max(candidates, key=lambda x: x[0])
        # Only sanitized filename identifiers; arbitrary input names never enter reports.
        chosen_name = Path(meta['source']).name
        meta['source'] = ('reports/local/fleet/' + chosen_name if re.fullmatch(r'[0-9]{8}T[0-9]{6}\.[0-9]{6}Z-[0-9a-f]{32}\.json', chosen_name) else 'reports/local/fleet/[latest-valid-json]')
        meta['selected_snapshot_state'] = meta['state']
        if rejected_count or scan_invalid:
            meta['state'] = 'INVALID'
        inputs.append(meta)
    else:
        data['fleet'] = None
        inputs.append({'source': 'reports/local/fleet/[latest-valid-json]', 'kind': 'fleet', 'actual_time': None,
                       'ttl_seconds': 86400, 'age_seconds': None, 'state': 'INVALID' if scan_invalid or files else 'MISSING'})
    basic_candidates = candidates
    cloud_candidates, cloud_selected, cloud_meta, cloud_ingestion = posture_snapshots(root, now)
    inputs.append(cloud_meta)
    states = {m['kind']: m['state'] for m in inputs}
    source_rows = data['sources']['sources'] if data['sources'] else []
    task_rows = data['tasks']['tasks'] if data['tasks'] else []
    asset_rows = data['assets']['assets'] if data['assets'] else []
    result = {'schema': 'work-agent.ops-digest/v1', 'generated_at': now.isoformat(),
              'scope': 'passive-local-summary-only', 'inputs': inputs,
              'materials': {'source_count': len(source_rows) if data['sources'] else None,
                            'candidate_task_count': len(task_rows) if data['tasks'] else None,
                            'planned_count': sum(x.get('status') == 'planned' for x in task_rows),
                            'candidate_status_counts': {k: sum(x.get('status') == k for x in task_rows) for k in ['planned', 'hold', 'in_progress', 'verified']},
                            'business_adoption': 'UNKNOWN', 'business_success': 'UNKNOWN'},
              'assets': {'registered_count': len(asset_rows) if data['assets'] else None,
                         'backup': 'UNKNOWN', 'billing': 'UNKNOWN', 'control': 'UNKNOWN'},
              'acceptance': {'status': 'UNKNOWN' if data['acceptance'] is None else 'UNRESOLVED',
                             'count': len(data['acceptance']['entries']) if data['acceptance'] else None},
              'collector_ingestion': {'accepted_count': len(candidates), 'rejected_count': rejected_count,
                                      'degraded': bool(rejected_count or scan_invalid), 'overall_state': states['fleet']},
              'safe_collector': [], 'native_fleet': [], 'studio': {'service_semantics': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED', 'services': []},
              'configuration_backup': {'scope': 'configuration', 'status': 'UNKNOWN', 'whole_machine_restore': 'UNKNOWN'},
              'next_steps': []}
    if data['acceptance']:
        entries = data['acceptance']['entries']
        result['acceptance'].update({
            'binding_unresolved': sum(x.get('binding_status') == 'UNRESOLVED' for x in entries),
            'implementation_unresolved': sum(x.get('implementation_status') == 'UNRESOLVED' for x in entries),
            'native_gate_unresolved': sum(x.get('native_gate_status') == 'UNRESOLVED' for x in entries),
            'oracle_not_run': sum(x.get('oracle_status') == 'NOT_RUN' for x in entries),
            'execution_not_run': sum(x.get('execution_status') == 'NOT_RUN' for x in entries),
            'execution_authorization': 'UNKNOWN'})
    if data['fleet']:
        for x in data['fleet']['observations']:
            status = 'SKIP' if x['status'] == 'SKIPPED' else x['status']
            entry = {'asset_id': x['asset_id'], 'collector_status': status,
                     'reason': ('NONE' if status == 'OK' and x.get('reason') is None
                                else x.get('reason') if x.get('reason') in REASONS else 'UNKNOWN'),
                     'scope': 'read_system_facts', 'reachability': 'UNKNOWN', **freshness(x.get('observed_at'), now, 86400)}
            if entry['state'] == 'CURRENT' and states['fleet'] == 'CURRENT' and status == 'OK':
                entry['reachability'] = 'SSH_OBSERVATION_ONLY_NOT_BUSINESS_HEALTH'
            result['safe_collector'].append(entry)
            if status == 'TIMEOUT':
                result['next_steps'].append({'asset_id': x['asset_id'], 'reason': 'TIMEOUT', 'action': '核对指定主机控制台/电源/网络与授权；不重试或修复'})
            if entry['reason'] == 'SSH_ROUTE_REQUIRES_REVIEW':
                result['next_steps'].append({'asset_id': x['asset_id'], 'reason': entry['reason'], 'action': '审阅该主机既有SSH路由；不绕过跳板或改配置'})
    result['cloud_posture'] = {'scope': POSTURE_SCOPE, 'ingestion': cloud_ingestion,
                               'observations': [], 'provider_identity': 'UNKNOWN',
                               'billing': 'UNKNOWN', 'backups': 'UNKNOWN',
                               'filtering_or_cve_verdict': 'UNKNOWN'}
    if cloud_selected:
        for item in cloud_selected['observations']:
            status = 'SKIP' if item['status'] == 'SKIPPED' else item['status']
            row = {'asset_id': item['asset_id'], 'status': status, 'scope': POSTURE_SCOPE,
                   'reason': ('NONE' if status == 'OK' else item.get('reason') if item.get('reason') in REASONS else 'UNKNOWN'),
                   **freshness(item.get('observed_at'), now, 86400),
                   'facts': posture_facts(item.get('facts', {})) if status == 'OK' else None}
            result['cloud_posture']['observations'].append(row)
    degraded = result['collector_ingestion']['degraded'] or cloud_ingestion['degraded']
    result['latest_connection_evidence'] = connection_evidence(basic_candidates, cloud_candidates, now, degraded)
    latest = {x['asset_id']: x for x in result['latest_connection_evidence']}
    for row in result['safe_collector']:
        if row['asset_id'] in latest:
            row['latest_connection_status'] = latest[row['asset_id']]['status']
            if latest[row['asset_id']]['connection'] == 'UNKNOWN':
                row['reachability'] = 'UNKNOWN'
    for row in result['latest_connection_evidence']:
        if row['status'] == 'TIMEOUT' and not any(x['asset_id'] == row['asset_id'] and x['reason'] == 'TIMEOUT' for x in result['next_steps']):
            result['next_steps'].append({'asset_id': row['asset_id'], 'reason': 'TIMEOUT',
                                         'action': '较新连接尝试超时；核对该主机控制台/电源/网络，不以较早OK覆盖或自动重试'})
    if data['native']:
        native = data['native']
        cache = {}
        for key in ['fleet_states_file', 'fleet_metrics_file']:
            meta = native[key]
            cache[key] = freshness(meta.get('mtime'), now, 7200)
            if not meta['exists']:
                cache[key]['state'] = 'MISSING'
            result['inputs'].append({'source': 'native-fleet.json:' + key, 'kind': 'native-cache', **cache[key]})
        result['native_cache'] = {'source_sha': safe_sha(native.get('source_sha')), 'fleet_sha256': safe_sha(native.get('fleet_sha256')), **cache}
        for x in native['assets']:
            current = states['native'] == 'CURRENT' and cache['fleet_states_file']['state'] == 'CURRENT'
            if x['maintenance']:
                effective = 'MAINTENANCE'
            elif not current:
                effective = 'UNKNOWN_NONCURRENT'
            else:
                effective = 'OPTIONAL_OFFLINE' if x['optional'] and x['cached_status'] != 'up' else x['cached_status'].upper()
            metrics = {}
            if states['native'] == 'CURRENT' and cache['fleet_metrics_file']['state'] == 'CURRENT' and isinstance(x.get('metrics'), dict):
                raw = x['metrics']
                if raw.get('status') == 'ok':
                    metrics = {'load_per_cpu_percent': number(raw.get('load_per_cpu_percent')),
                               'memory_percent': number(raw.get('memory_percent'), 100),
                               'root_disk_percent': number(raw.get('root_disk_percent'), 100)}
            result['native_fleet'].append({'asset_id': x['asset_id'], 'alias': x['alias'], 'maintenance': x['maintenance'],
                                           'optional': x['optional'], 'cached_status': x['cached_status'] if current else 'unknown',
                                           'effective_status': effective, 'snapshot_freshness': states['native'],
                                           'cache_freshness': cache['fleet_states_file']['state'], 'metrics': metrics or None})
    if data['studio']:
        allowed = {'omlx', 'proxy', 'health', 'snapshot', 'docker', 'colima', 'lmstudio'}
        for x in data['studio']['services']:
            name = x.get('name')
            if name in allowed:
                reachable = x.get('status') in {'OK', 'REACHABLE', 'RUNNING', 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED'}
                result['studio']['services'].append({'name': name, 'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED' if reachable and states['studio'] == 'CURRENT' else 'UNKNOWN'})
    if data['backup'] and states['backup'] == 'CURRENT':
        b = data['backup']
        result['configuration_backup']['status'] = b.get('status') if b.get('status') in {'VERIFIED', 'PASS', 'CONFIGURATION_RESTORE_VERIFIED'} else 'UNKNOWN'
        for key in ['host', 'source_host', 'target_host']:
            if b.get(key) in IDS:
                result['configuration_backup'][key] = b[key]
    result['next_steps'].extend([
        {'asset_id': 'mini', 'reason': 'WHOLE_MACHINE_BACKUP_UNKNOWN', 'action': '核对mini独立整机备份目标与恢复窗口；配置副本不能代替全机恢复'},
        {'asset_id': 'studio', 'reason': 'WHOLE_MACHINE_BACKUP_UNKNOWN', 'action': '核对Studio独立备份/外盘挂载与FileVault冷启动恢复'},
        {'asset_id': 'mini', 'reason': 'ACCEPTANCE_UNRESOLVED', 'action': '由正式OMO权威核对验收/Claim；候选planned与资料数不证明业务采纳'}])
    return result


def render(report):
    rows = ['# 被动运维摘要', '', '生成时间：' + report['generated_at'], '',
            '只消费已有本地JSON；不采集、不修复、不发通知。资料和候选任务不代表业务成功。', '',
            '来源HEAD：`' + report['source_head'] + '`；脚本SHA-256：`' + report['script_sha256'] + '`。', '',
            '| 输入 | 事件/声明时间 | TTL秒 | 状态 |', '|---|---|---|---|']
    for item in report['inputs']:
        rows.append('| {} | {} | {} | {} |'.format(item['source'], item['actual_time'] or 'UNKNOWN', item['ttl_seconds'] if item['ttl_seconds'] is not None else '不适用', item['state']))
    rows.extend(['', '资料数：{}；候选任务数：{}；planned：{}。业务采纳与业务成功：UNKNOWN。'.format(report['materials']['source_count'], report['materials']['candidate_task_count'], report['materials']['planned_count']),
                 '', '资产登记数：{}；backup / billing / control：UNKNOWN。'.format(report['assets']['registered_count']), '',
                 '## 安全采集回执', '', '| 机器 | collector | 原因 | 时效 |', '|---|---|---|---|'])
    for item in report['safe_collector']:
        rows.append('| {} | {} | {} | {} |'.format(item['asset_id'], item['collector_status'], item['reason'], item['state']))
    ingestion = report['collector_ingestion']
    rows.extend(['', '采集输入整体：{}；有效快照{}；拒绝{}；degraded={}。存在被拒绝文件时旧有效快照仅作历史，不据此判当前可达。'.format(ingestion['overall_state'], ingestion['accepted_count'], ingestion['rejected_count'], ingestion['degraded'])])
    rows.extend(['', 'SKIP表示授权/路由等条件未满足，不表示离线；OK只支持该次SSH系统观测，TIMEOUT不证明主机关机。'])
    rows.extend(['', '## 云端posture与最新连接证据', '',
                 'posture仅读Guest OS/选定unit/监听数量；不推断无防火墙过滤或CVE结论。费用/身份/备份保持UNKNOWN。', '',
                 'cloud-posture输入整体：{}；拒绝{}；degraded={}。'.format(report['cloud_posture']['ingestion']['overall_state'], report['cloud_posture']['ingestion']['rejected_count'], report['cloud_posture']['ingestion']['degraded']), '',
                 '| 云资产 | 最新实际尝试 | 来源/时间 | 时效 | 当前连接证据 |', '|---|---|---|---|---|'])
    for item in report['latest_connection_evidence']:
        rows.append('| {} | {} | {}/{} | {} | {} |'.format(item['asset_id'], item['status'], item['source'] or 'UNKNOWN', item['observed_at'] or 'UNKNOWN', item['state'], item['connection']))
    rows.extend(['', '| posture资产 | 状态/时效 | kernel | effective_root | 监听记录数 | 指定unit |', '|---|---|---|---|---|---|'])
    for item in report['cloud_posture']['observations']:
        facts = item['facts'] or {}
        units = ', '.join(k + '=' + v for k, v in facts.get('units', {}).items()) or 'UNKNOWN'
        rows.append('| {} | {}/{} | {} | {} | {} | {} |'.format(item['asset_id'], item['status'], item['state'], facts.get('kernel', 'UNKNOWN'), facts.get('effective_root', 'UNKNOWN'), facts.get('listening_record_count', 'UNKNOWN'), units))
    rows.extend(['', 'SKIP不产生新连接尝试；两类scope/时间分别保留。较新TIMEOUT不能被较早OK覆盖；缺时间、过期、未来或degraded不能判当前可用。', '', '## 原生fleet缓存', '', '| 机器/别名 | 缓存语义 | load_per_cpu_percent |', '|---|---|---|'])
    for item in report['native_fleet']:
        metrics = item['metrics'] or {}
        rows.append('| {}/{} | {} | {} |'.format(item['asset_id'], item['alias'], item['effective_status'] + ' (snapshot=' + item['snapshot_freshness'] + ', cache=' + item['cache_freshness'] + ')', metrics.get('load_per_cpu_percent', 'UNKNOWN')))
    rows.extend(['', 'maintenance/optional按维护和可选离线解释；缺失或过期缓存为UNKNOWN。load_per_cpu_percent可超100，是单位CPU负载指标，不是真实CPU利用率。', '', '## Studio与备份', '', 'Studio服务语义：REACHABLE_NOT_FUNCTIONALLY_VERIFIED，不能证明模型、容器或业务功能。', ''])
    for item in report['studio']['services']:
        rows.append('- {}：{}'.format(item['name'], item['status']))
    acceptance = report['acceptance']
    rows.extend(['', '验收：{}；条目{}；绑定UNRESOLVED={}；执行NOT_RUN={}；oracle NOT_RUN={}；不证明执行授权。'.format(acceptance['status'], acceptance['count'], acceptance.get('binding_unresolved', 'UNKNOWN'), acceptance.get('execution_not_run', 'UNKNOWN'), acceptance.get('oracle_not_run', 'UNKNOWN'))])
    rows.extend(['', '配置恢复：{}；scope=configuration；整机恢复=UNKNOWN。'.format(report['configuration_backup']['status']), '', '## 下一步（仅建议）', ''])
    for item in report['next_steps']:
        rows.append('- {} / {}：{}'.format(item['asset_id'], item['reason'], item['action']))
    return '\n'.join(rows) + '\n'


def output_directory(root):
    path = checked_path(root, 'reports/local/ops-digests')
    current = root
    for part in ['reports', 'local', 'ops-digests']:
        current = current / part
        try:
            current.mkdir(mode=0o700)
        except FileExistsError:
            pass
        info = current.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError('UNSAFE_OUTPUT_DIRECTORY')
    if stat.S_IMODE(path.stat().st_mode) != 0o700:
        raise ValueError('OUTPUT_DIRECTORY_MUST_BE_0700')
    return path


def write_exclusive(path, text):
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', type=Path, default=Path(__file__).absolute().parents[1])
    parser.add_argument('--refresh', action='store_true', help='仅汇总本地已有输入，排他创建私有新报告')
    args = parser.parse_args(argv)
    if not args.refresh:
        parser.print_help()
        return 0
    root = args.repo_root.absolute()
    if root.is_symlink() or not root.is_dir():
        parser.error('repo-root必须是现有非符号链接目录')
    try:
        report = build(root, datetime.now(timezone.utc))
        proc = subprocess.run(['/usr/bin/git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=5, check=False)
        report['source_head'] = safe_sha(proc.stdout.strip()) if proc.returncode == 0 else 'UNKNOWN'
        report['script_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        output = output_directory(root)
        base = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ') + '-' + uuid.uuid4().hex
        write_exclusive(output / (base + '.json'), json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        write_exclusive(output / (base + '.md'), render(report))
        print('已生成本地私有摘要：reports/local/ops-digests/' + base + '.json / .md')
        return 0
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError):
        print('摘要失败：输入或输出路径/权限/格式不符合合同；未执行采集或修复。', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

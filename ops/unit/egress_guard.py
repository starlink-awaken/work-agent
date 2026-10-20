"""单位 omo-public 出站 guard：纯合同、注入式状态机与显式 Linux CLI。

输入均为精确的内建 dict/list/str/int，拒绝额外字段；示例见相关测试。
Binding: target, machine_id_sha256, boot_id_sha256, source_sha256,
operation_id, expected_uid, expected_gid, validated_at, basis。
Observation: target/machine/boot/source 摘要、observed_at、euid、basis、
accounts（唯一账户，含唯一 groups 主组）、thread_scan（完整 /proc/task 四 UID
扫描的 counts/errors/method/target_uid）、table_list（完整 tables/rc/errors）。
摘要必须由受信任 adapter 实际计算；纯函数不能证明采集或原生能力发生过。

validate_identity/build_contract 强制由可信调用侧传入 UTC now；不可把不可信
binding/observation 的时间传成 now。validated_at 只是一项受检输入。
返回合同只是构建时快照，不能代表下一次操作前的现场 freshness。
parse_owned_table 只接收原始 JSON 文本以发现重复键；不刷新身份或时间。

固定依据分别 pin bot01 与 bot02 已独审的历史 CLI→JSON/固定失败 batch/handle 删除案例。
JSON 输入、通用原子性与独立内核提交均 UNKNOWN；默认只读，不授予完整 unit_zone 准入。
只有显式构造 LinuxNative/执行 main 才观察系统；纯接口及 import 本身不做 I/O。
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re


MACHINE_PINS = {
    'bot01': '7f81d08a2d245c91937f203b854516563a3fd0753c9b9c3d66fa351bc52ce716',
    'bot02': '371d7478ef64036911a6bb36858b7992294924803ee188d11a148e9f46b1209a',
}
BASIS_PINS = {
    'nft_version': '1.1.3',
    'nft_man_sha256': '4e7aec38c118e2426470113758865c16d08c4de9b7fb562c211df11d0ea7f23b',
    'json_man_sha256': '64837e17407dbe43f8856f24b737a2129798dd5383a4882b22ec142590e0d38a',
    'manual_evidence_sha256': 'dab403b44034893e2cde170bc09efbd2605b2907748d6470bd2dc6296b76875d',
    'bot01_native_schema_sha256': 'b562b21671222bc9142129823b2cd247da635bcf46e470cd33b85d829f848461',
    'independent_review_sha256': '7f08e2347bfe662da26113f250cf4d5830036c3f0cdd1a5629411ee138d00609',
    'bot02_native_schema_sha256': 'b562b21671222bc9142129823b2cd247da635bcf46e470cd33b85d829f848461',
    'bot02_independent_review_sha256': '78d915be1582bdc5bfc4504feccce57895b81c7e01ad49f94eece11fa3ce98dc',
    'nft_binary_sha256': '57bdb96c8a48844ddd6dd469c267cda951b9a466be93d254c928891ed8c3b7f0',
}
REFUSAL_CODES = frozenset({
    'SCHEMA', 'BINDING', 'BASIS', 'IDENTITY', 'TIME', 'ACCOUNT', 'THREAD_SCAN',
    'TABLE_LIST', 'TABLE_CONFLICT', 'JSON', 'DUPLICATE', 'CONTRACT', 'SEMANTICS',
    'NATIVE', 'FILE', 'SOURCE', 'PARAMETERS', 'RECEIPT', 'CHECK',
})
TABLE = 'omo_public_egress_v1'
FAMILIES = frozenset({'inet', 'ip', 'ip6', 'arp', 'bridge', 'netdev'})
BINDING_FIELDS = frozenset({'target', 'machine_id_sha256', 'boot_id_sha256',
                            'source_sha256', 'operation_id', 'expected_uid',
                            'expected_gid', 'validated_at', 'basis'})


class GuardRefusal(ValueError):
    """稳定拒绝码；异常不包含原始输入或凭据。"""

    def __init__(self, code: str):
        if code not in REFUSAL_CODES:
            raise ValueError('unknown refusal code')
        self.code = code
        super().__init__(code)


def _require(condition, code):
    if not condition:
        raise GuardRefusal(code)


def _schema(value, fields):
    _require(type(value) is dict and set(value) == set(fields), 'SCHEMA')


def _integer(value, minimum=0):
    return type(value) is int and value >= minimum


def _same(left, right):
    """Python 的 True == 1 不适用于合同语义比较。"""
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return left.keys() == right.keys() and all(_same(left[k], right[k]) for k in left)
    if type(left) is list:
        return len(left) == len(right) and all(_same(a, b) for a, b in zip(left, right))
    return left == right


def _utc(value):
    _require(type(value) is str and re.fullmatch(
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)', value), 'TIME')
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise GuardRefusal('TIME') from None


def _clock(now):
    if type(now) is datetime:
        _require(now.tzinfo is not None and now.utcoffset() == timedelta(0), 'TIME')
        return now.astimezone(timezone.utc)
    return _utc(now)


def _fresh(value, now):
    age = now - _utc(value)
    _require(timedelta(0) <= age <= timedelta(seconds=300), 'TIME')


def _binding(binding):
    _schema(binding, BINDING_FIELDS)
    _require(type(binding['target']) is str and binding['target'] in MACHINE_PINS, 'BINDING')
    for key in ('machine_id_sha256', 'boot_id_sha256', 'source_sha256', 'operation_id'):
        size = 32 if key == 'operation_id' else 64
        _require(type(binding[key]) is str and re.fullmatch('[0-9a-f]{' + str(size) + '}', binding[key]), 'BINDING')
    _require(binding['machine_id_sha256'] == MACHINE_PINS[binding['target']], 'BINDING')
    _require(all(_integer(binding[k], 1) for k in ('expected_uid', 'expected_gid')), 'BINDING')
    _utc(binding['validated_at'])
    _require(_same(binding['basis'], BASIS_PINS), 'BASIS')


def validate_identity(observation, binding, *, now):
    """验证调用侧提供的合成/现场观察；成功返回 None，拒绝抛 GuardRefusal。"""
    _binding(binding)
    clock = _clock(now)
    _fresh(binding['validated_at'], clock)
    _schema(observation, {'target', 'machine_id_sha256', 'boot_id_sha256', 'source_sha256',
                          'observed_at', 'euid', 'basis', 'accounts', 'thread_scan', 'table_list'})
    for key in ('target', 'machine_id_sha256', 'boot_id_sha256', 'source_sha256'):
        _require(_same(observation[key], binding[key]), 'IDENTITY')
    _require(type(observation['euid']) is int and observation['euid'] == 0, 'IDENTITY')
    _require(_same(observation['basis'], BASIS_PINS), 'BASIS')
    _fresh(observation['observed_at'], clock)
    accounts = observation['accounts']
    _require(type(accounts) is list and len(accounts) == 1, 'ACCOUNT')
    account = accounts[0]
    _schema(account, {'name', 'uid', 'gid', 'home', 'shell', 'password_state', 'groups'})
    _require(_same(account, dict(name='omo-public', uid=binding['expected_uid'],
                                gid=binding['expected_gid'], home='/var/lib/omo-public',
                                shell='/usr/sbin/nologin', password_state='L',
                                groups=[dict(name='omo-public', gid=binding['expected_gid'])])), 'ACCOUNT')
    scan = observation['thread_scan']
    _schema(scan, {'complete', 'errors', 'target_uid', 'method', 'counts'})
    _require(_same(scan, dict(complete=True, errors=[], target_uid=binding['expected_uid'],
                             method='proc-task-status-four-uids',
                             counts=dict(real=0, effective=0, saved=0, filesystem=0))), 'THREAD_SCAN')
    inventory = observation['table_list']
    _schema(inventory, {'complete', 'rc', 'errors', 'tables'})
    _require(inventory['complete'] is True and type(inventory['rc']) is int
             and inventory['rc'] == 0 and _same(inventory['errors'], [])
             and type(inventory['tables']) is list, 'TABLE_LIST')
    seen = set()
    for item in inventory['tables']:
        _schema(item, {'family', 'name'})
        _require(type(item['family']) is str and item['family'] in FAMILIES
                 and type(item['name']) is str
                 and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,254}', item['name']), 'TABLE_LIST')
        identity = (item['family'], item['name'])
        _require(identity not in seen, 'DUPLICATE')
        seen.add(identity)
        _require(item['name'] != TABLE, 'TABLE_CONFLICT')


def _contract(binding):
    identity = {key: binding[key] for key in ('target', 'machine_id_sha256', 'boot_id_sha256',
                                             'source_sha256', 'operation_id', 'expected_uid', 'expected_gid')}
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':'),
                                       ensure_ascii=True).encode('ascii')).hexdigest()
    return dict(schema='unit-egress-contract/v1', binding=copy.deepcopy(binding),
                semantics=dict(family='inet', table=TABLE, chain='output', type='filter',
                               hook='output', priority=-10, policy='accept', uid=binding['expected_uid'],
                               expression='meta-skuid-eq-counter-drop'),
                comments={role: 'omo-egress-v1-' + role + '-' + digest for role in ('table', 'chain', 'rule')})


def build_contract(binding, observation, *, now):
    """构建语义快照；不创建规则，重用快照不等于重新检查现场。"""
    validate_identity(observation, binding, now=now)
    return _contract(binding)


def _pairs(pairs):
    obj = {}
    for key, value in pairs:
        _require(key not in obj, 'DUPLICATE')
        obj[key] = value
    return obj


def _constant(_value):
    raise GuardRefusal('JSON')


def parse_owned_table(raw_json, contract):
    """逐字段检查恰好一表一链一规则，返回动态 handles 和 counter。

    metainfo 可省略；存在时只允许固定 1.1.3 输出三字段 schema，且不用于归属。
    counter 与 handle 是动态字段，不加入身份摘要；不声明跨次读取 CAS。
    """
    _schema(contract, {'schema', 'binding', 'semantics', 'comments'})
    _binding(contract['binding'])
    _require(_same(contract, _contract(contract['binding'])), 'CONTRACT')
    _require(type(raw_json) is str, 'JSON')
    try:
        root = json.loads(raw_json, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, GuardRefusal):
            raise
        raise GuardRefusal('JSON') from None
    _schema(root, {'nftables'})
    objects = root['nftables']
    _require(type(objects) is list, 'SCHEMA')
    if objects and type(objects[0]) is dict and 'metainfo' in objects[0]:
        _schema(objects[0], {'metainfo'})
        _require(_same(objects[0]['metainfo'], dict(version='1.1.3',
                     release_name='Commodore Bullmoose #4', json_schema_version=1)), 'SCHEMA')
        objects = objects[1:]
    _require(len(objects) == 3, 'SCHEMA')
    bodies = {}
    for obj in objects:
        _require(type(obj) is dict and len(obj) == 1, 'SCHEMA')
        kind = next(iter(obj))
        _require(kind in {'table', 'chain', 'rule'}, 'SCHEMA')
        _require(kind not in bodies, 'DUPLICATE')
        bodies[kind] = obj[kind]
    comments = contract['comments']
    expected = {
        'table': dict(family='inet', name=TABLE, comment=comments['table']),
        'chain': dict(family='inet', table=TABLE, name='output', comment=comments['chain'],
                      type='filter', hook='output', prio=-10, policy='accept'),
        'rule': dict(family='inet', table=TABLE, chain='output', comment=comments['rule']),
    }
    handles = {}
    for kind, fields in expected.items():
        body = bodies[kind]
        _schema(body, set(fields) | {'handle'} | ({'expr'} if kind == 'rule' else set()))
        _require(_integer(body['handle'], 1), 'SEMANTICS')
        handles[kind + '_handle'] = body['handle']
        _require(all(_same(body[key], value) for key, value in fields.items()), 'SEMANTICS')
    expr = bodies['rule']['expr']
    _require(type(expr) is list and len(expr) == 3, 'SEMANTICS')
    _require(_same(expr[0], {'match': {'op': '==', 'left': {'meta': {'key': 'skuid'}},
                                     'right': contract['binding']['expected_uid']}}), 'SEMANTICS')
    _require(_same(expr[2], {'drop': None}), 'SEMANTICS')
    _schema(expr[1], {'counter'})
    counter = expr[1]['counter']
    _schema(counter, {'packets', 'bytes'})
    _require(all(_integer(value) for value in counter.values()), 'SEMANTICS')
    return dict(handles, **counter)


# The pure Task1 API above deliberately remains independent from these adapters.
# No system I/O occurs at import time.
import argparse
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time


SUCCESS = 'HOST_UID_INET_OUTPUT_GUARD_CONFIGURED_TRAFFIC_NOT_VERIFIED'
REMOVED = 'HOST_UID_INET_OUTPUT_GUARD_REMOVED_TRAFFIC_NOT_VERIFIED'
UNKNOWN = 'EFFECT_UNKNOWN_OR_POSTVERIFY_FAILED'
SEVEN_FIELDS = frozenset({'source', 'observed_at', 'code_sha', 'scope', 'evidence', 'expiry', 'outcome'})
MAX_FILE = 1024 * 1024
MAX_OUTPUT = 1024 * 1024
COMMAND_TIMEOUT = 10
NATIVE_REVIEWS = {
    'bot01': ('bot01_native_schema_sha256', 'independent_review_sha256'),
    'bot02': ('bot02_native_schema_sha256', 'bot02_independent_review_sha256'),
}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json_text(raw):
    _require(type(raw) is str, 'JSON')
    try:
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, RecursionError):
        raise GuardRefusal('JSON') from None


def render_batch(contract):
    """One exclusive CLI transaction; only fixed names, positive UID and digest comments."""
    _schema(contract, {'schema', 'binding', 'semantics', 'comments'})
    _binding(contract['binding'])
    _require(_same(contract, _contract(contract['binding'])), 'CONTRACT')
    c = contract['comments']
    uid = contract['binding']['expected_uid']
    return (f'create table inet {TABLE} {{ comment "{c["table"]}"; }}\n'
            f'add chain inet {TABLE} output {{ type filter hook output priority -10; '
            f'policy accept; comment "{c["chain"]}"; }}\n'
            f'add rule inet {TABLE} output meta skuid {uid} counter drop comment "{c["rule"]}"\n')


def _command_ok(result, *, empty=False):
    return (type(result) is dict and result.get('known') is True
            and type(result.get('rc')) is int and result['rc'] == 0
            and type(result.get('stdout')) is str and result.get('stderr') == ''
            and (not empty or result['stdout'] == ''))


def _validate_rollback_observation(observation, binding, now):
    """Keep public identity checks strict; permit only owned-name inet metadata here."""
    _require(type(observation) is dict, 'SCHEMA')
    safe = copy.deepcopy(observation)
    inventory = safe.get('table_list')
    _schema(inventory, {'complete', 'rc', 'errors', 'tables'})
    _require(type(inventory['tables']) is list, 'TABLE_LIST')
    present = False
    filtered = []
    for item in inventory['tables']:
        _schema(item, {'family', 'name'})
        if _same(item, dict(family='inet', name=TABLE)):
            _require(not present, 'DUPLICATE')
            present = True
        else:
            filtered.append(item)
    inventory['tables'] = filtered
    validate_identity(safe, binding, now=now)
    return present


def _creation_contract(raw, digest, binding, now, metadata):
    _require(type(raw) is bytes and len(raw) <= MAX_FILE, 'RECEIPT')
    _require(type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest)
             and _sha(raw) == digest, 'RECEIPT')
    try:
        receipt = _json_text(raw.decode('utf-8'))
    except UnicodeError:
        raise GuardRefusal('RECEIPT') from None
    _schema(receipt, SEVEN_FIELDS)
    expected_source = dict(kind=metadata['kind'], native_basis={
        t: {k: BASIS_PINS[k] for k in keys} for t, keys in NATIVE_REVIEWS.items()})
    _require(_same(receipt['source'], expected_source), 'RECEIPT')
    _require(type(receipt['outcome']) is dict and receipt['outcome'].get('status') == SUCCESS, 'RECEIPT')
    # Creation time proves a past event, never current operation freshness.
    created_at = _utc(receipt['observed_at'])
    _require(created_at <= _clock(now), 'TIME')
    _require(_same(receipt['scope'], dict(target=binding['target'], mode='apply',
                                         unit_zone='NOT_GRANTED')), 'RECEIPT')
    _require(type(receipt['code_sha']) is dict
             and receipt['code_sha'].get('source_sha256') == binding['source_sha256'], 'RECEIPT')
    evidence = receipt['evidence']
    _require(type(evidence) is dict, 'RECEIPT')
    contract = evidence.get('contract')
    _schema(contract, {'schema', 'binding', 'semantics', 'comments'})
    historical = contract['binding']
    _binding(historical)
    _require(_same(contract, _contract(historical)), 'RECEIPT')
    _require(all(_same(historical[k], binding[k]) for k in BINDING_FIELDS
                 - {'operation_id', 'validated_at'}), 'RECEIPT')
    _require(_utc(historical['validated_at']) <= created_at, 'TIME')
    if historical['operation_id'] == binding['operation_id']:
        # Immediate rollback is compatible only with the exact original binding.
        _require(_same(historical, binding), 'RECEIPT')
    else:
        _require(created_at <= _utc(binding['validated_at']), 'TIME')
    _require(evidence.get('batch_sha256') == _sha(render_batch(contract).encode('ascii'))
             and type(evidence.get('create_exit')) is int and evidence['create_exit'] == 0,
             'RECEIPT')
    _schema(evidence.get('postverify'), {'table_handle', 'chain_handle', 'rule_handle', 'packets', 'bytes'})
    _require(all(_integer(evidence['postverify'][k], 1 if k.endswith('handle') else 0)
                 for k in evidence['postverify']), 'RECEIPT')
    _require(type(evidence.get('postverify_sha256')) is str
             and re.fullmatch('[0-9a-f]{64}', evidence['postverify_sha256']), 'RECEIPT')
    return dict(contract=contract, observed_at=receipt['observed_at'], receipt_sha256=digest)


# Evidence is a fixed projection, never a copy of arbitrary adapter/exception data.
SCAN_ERRORS = frozenset({'PERMISSION', 'MALFORMED_UIDS', 'DEADLINE', 'EMPTY_TASKS',
                         'MISSING_REQUIRED_THREADS', 'IO', 'UNCLASSIFIED'})
COMPONENTS = ('identity', 'accounts', 'thread_scan', 'table_list')


def _safe_time(value):
    try:
        _utc(value)
        return value
    except GuardRefusal:
        return None


def _safe_int(value, minimum=0):
    return value if _integer(value, minimum) else None


def _safe_errors(value):
    if type(value) is not list:
        return ['UNCLASSIFIED']
    return sorted({v if type(v) is str and v in SCAN_ERRORS else 'UNCLASSIFIED' for v in value})


def _observation_summary(value):
    """Allowlisted nonsecret types only, including incomplete Native collections."""
    value = value if type(value) is dict else {}
    result = dict(observed_at=_safe_time(value.get('observed_at')))
    for key in ('machine_id_sha256', 'boot_id_sha256', 'source_sha256'):
        v = value.get(key)
        result[key] = v if type(v) is str and re.fullmatch('[0-9a-f]{64}', v) else None
    target = value.get('target')
    result['target'] = target if type(target) is str and target in MACHINE_PINS else None
    result['euid'] = _safe_int(value.get('euid'))
    result['basis_matches'] = _same(value.get('basis'), BASIS_PINS)
    accounts = value.get('accounts')
    selected = []
    if type(accounts) is list:
        for a in accounts:
            if type(a) is dict:
                groups = a.get('groups')
                selected.append(dict(name_matches=_same(a.get('name'), 'omo-public'),
                    uid=_safe_int(a.get('uid'), 1), gid=_safe_int(a.get('gid'), 1),
                    home_matches=_same(a.get('home'), '/var/lib/omo-public'),
                    shell_matches=_same(a.get('shell'), '/usr/sbin/nologin'),
                    locked=_same(a.get('password_state'), 'L'),
                    group_count=len(groups) if type(groups) is list else None,
                    group_gids=[_safe_int(g.get('gid'), 1) if type(g) is dict else None
                                for g in groups] if type(groups) is list else None))
    result['accounts'] = dict(count=len(accounts) if type(accounts) is list else None,
                              target_accounts=selected)
    scan = value.get('thread_scan')
    scan = scan if type(scan) is dict else {}
    counts = scan.get('counts')
    counts = counts if type(counts) is dict else {}
    result['thread_scan'] = dict(complete=scan.get('complete') if type(scan.get('complete')) is bool else None,
        errors=_safe_errors(scan.get('errors')), target_uid=_safe_int(scan.get('target_uid'), 1),
        method='proc-task-status-four-uids' if _same(scan.get('method'), 'proc-task-status-four-uids') else None,
        counts={k: _safe_int(counts.get(k)) for k in ('real', 'effective', 'saved', 'filesystem')})
    for key in ('listed_processes', 'listed_threads', 'readable_threads', 'disappeared'):
        result['thread_scan'][key] = _safe_int(scan.get(key))
    inv = value.get('table_list')
    inv = inv if type(inv) is dict else {}
    tables = inv.get('tables')
    valid = type(tables) is list
    targets = {f: 0 for f in sorted(FAMILIES)}
    if type(tables) is list:
        for t in tables:
            if (type(t) is not dict or set(t) != {'family', 'name'}
                    or type(t.get('family')) is not str or t['family'] not in FAMILIES
                    or type(t.get('name')) is not str):
                valid = False
                continue
            if t['name'] == TABLE:
                targets[t['family']] += 1
    result['table_list'] = dict(complete=inv.get('complete') if type(inv.get('complete')) is bool else None,
        rc=_safe_int(inv.get('rc'), -2147483648), errors=_safe_errors(inv.get('errors')),
        total_tables=len(tables) if type(tables) is list else None,
        target_present=True if any(targets.values()) else False if valid else None,
        target_counts=targets if type(tables) is list else {f: None for f in sorted(FAMILIES)})
    components = value.get('components')
    result['components'] = {k: (components.get(k) if type(components) is dict
        and type(components.get(k)) is str and components[k] in {'NOT_STARTED', 'COMPLETED', 'FAILED'}
        else 'COMPLETED' if k in value or (k == 'identity' and all(v in value for v in
             ('target', 'machine_id_sha256', 'boot_id_sha256', 'source_sha256', 'euid', 'basis')))
        else 'UNKNOWN') for k in COMPONENTS}
    return result


def _collect(adapter, binding, stage, evidence):
    event = dict(stage=stage, started_at=_safe_time(adapter.now()), status='STARTED')
    evidence.setdefault('observations', []).append(event)
    try:
        observation = adapter.collect(binding)
        event['observation'] = _observation_summary(observation)
        # Native progress was produced by this collect call, never an external fixture fallback.
        if type(adapter) is LinuxNative:
            event['observation'] = _observation_summary(adapter.collection_progress)
        event['status'] = 'COLLECTED'
        return observation
    except (GuardRefusal, OSError, TimeoutError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        partial = getattr(adapter, 'collection_progress', None)
        event['observation'] = _observation_summary(partial)
        event['status'] = 'FAILED'
        failed = partial.get('failed_stage') if type(partial) is dict else None
        event['failed_stage'] = failed if type(failed) is str and failed in COMPONENTS else 'UNKNOWN'
        event['reason'] = exc.code if isinstance(exc, GuardRefusal) else 'NATIVE'
        raise
    finally:
        event['finished_at'] = _safe_time(adapter.now())


def _read_owned(adapter, contract, stage, evidence):
    event = dict(stage=stage, started_at=_safe_time(adapter.now()), status='STARTED')
    evidence.setdefault('owned_reads', []).append(event)
    try:
        raw = adapter.read_owned(contract)
        proof = parse_owned_table(raw, contract)
        event.update(status='VERIFIED', proof=proof, raw_sha256=_sha(raw.encode('utf-8')),
                     structure='STRICT_ONE_TABLE_ONE_OUTPUT_CHAIN_ONE_SKUID_COUNTER_DROP_RULE')
        return proof, raw
    except (GuardRefusal, OSError, TimeoutError, UnicodeError, ValueError, TypeError, KeyError) as exc:
        event.update(status='FAILED', reason=exc.code if isinstance(exc, GuardRefusal) else 'NATIVE')
        raise
    finally:
        event['finished_at'] = _safe_time(adapter.now())


def _safe_commands(commands):
    """Only fixed public argv and typed result metadata; no arbitrary stderr/fields."""
    if type(commands) is not list:
        return []
    public = (r'/usr/sbin/nft (?:--version|-c -f -|-f -|-j -a list tables|'
              r'-j -a list table inet omo_public_egress_v1|delete table inet handle [1-9][0-9]*)',
              r'/usr/bin/getent -s files (?:passwd|group) (?:omo-public|[1-9][0-9]*)',
              r'/usr/bin/id -G omo-public', r'/usr/bin/passwd -S omo-public')
    diagnostics = {'TRANSPORT_UNKNOWN', 'TIMEOUT', 'OUTPUT_LIMIT', 'EMPTY',
                   'NONEMPTY_UNCLASSIFIED', 'KILL_UNKNOWN', 'REAP_UNKNOWN', 'CLEANUP_UNKNOWN'}
    result = []
    for c in commands:
        if type(c) is not dict:
            continue
        argv = c.get('argv')
        if (type(argv) is not list or not all(type(a) is str for a in argv)
                or not any(re.fullmatch(p, ' '.join(argv)) for p in public)):
            continue
        diagnostic = c.get('diagnostic')
        result.append(dict(argv=list(argv), started_at=_safe_time(c.get('started_at')),
            finished_at=_safe_time(c.get('finished_at')), exit=_safe_int(c.get('exit'), -2147483648),
            known=c.get('known') if type(c.get('known')) is bool else None,
            process_started=c.get('process_started') if type(c.get('process_started')) is bool else None,
            diagnostic=diagnostic if type(diagnostic) is str and diagnostic in diagnostics else 'TRANSPORT_UNKNOWN'))
    return result


def _receipt(binding, adapter, mode, status, reason, evidence):
    metadata = adapter.describe() if adapter is not None else {}
    metadata = metadata if type(metadata) is dict else {}
    observed_at = adapter.now() if adapter is not None else datetime.now(timezone.utc).isoformat()
    evidence = copy.deepcopy(evidence)
    evidence['commands'] = _safe_commands(getattr(adapter, 'commands', []))
    target = binding.get('target') if type(binding) is dict else None
    target = target if type(target) is str and target in MACHINE_PINS else None
    mode = mode if type(mode) is str and mode in {'check-only', 'apply', 'rollback'} else 'UNKNOWN'
    kind = metadata.get('kind')
    kind = kind if type(kind) is str and kind in {'LINUX_NATIVE', 'FAKE_NATIVE_SYNTHETIC_ONLY'} else 'NO_NATIVE_EXECUTION'
    source_sha = metadata.get('source_sha256')
    source_sha = source_sha if type(source_sha) is str and re.fullmatch('[0-9a-f]{64}', source_sha) else None
    tools = metadata.get('tools')
    safe_tools = {}
    if type(tools) is dict:
        for path in ('/usr/sbin/nft', '/usr/bin/getent', '/usr/bin/id', '/usr/bin/passwd'):
            item = tools.get(path)
            digest = item.get('sha256') if type(item) is dict else None
            if type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest):
                safe_tools[path] = dict(sha256=digest)
    return dict(source=dict(kind=kind, native_basis={
                    t: {k: BASIS_PINS[k] for k in keys} for t, keys in NATIVE_REVIEWS.items()}),
                observed_at=_safe_time(observed_at),
                code_sha=dict(source_sha256=source_sha, tools=safe_tools),
                scope=dict(target=target, mode=mode, unit_zone='NOT_GRANTED'), evidence=evidence,
                expiry=dict(ttl_seconds=300, status='CURRENT_AUTHORIZATION_AND_OBSERVATIONS_ONLY',
                            historical_creation='IMMUTABLE_PAST_PROOF_NOT_CURRENT_HEALTH',
                            reverify_on=['source/tool/kernel/host/boot/binding changes']),
                outcome=dict(status=status, reason=reason, traffic='NOT_VERIFIED',
                             general_atomicity='UNKNOWN', kernel_submission='UNKNOWN'))


def _result_summary(result):
    result = result if type(result) is dict else {}
    return dict(known=result.get('known') if type(result.get('known')) is bool else None,
                rc=_safe_int(result.get('rc'), -2147483648),
                stdout_empty=_same(result.get('stdout'), ''),
                stderr_empty=_same(result.get('stderr'), ''))


def _syntax_check(adapter, batch, evidence):
    event = dict(started_at=_safe_time(adapter.now()), call_attempted=True)
    evidence['syntax_check'] = event
    try:
        result = adapter.syntax_check(batch)
        event['result'] = _result_summary(result)
        return result
    finally:
        event['finished_at'] = _safe_time(adapter.now())


def _mutate(adapter, action, argument, evidence):
    mutation = dict(action=action, call_attempted=True, transport='POSSIBLY_SENT',
                    started_at=_safe_time(adapter.now()), kernel_submission='UNKNOWN')
    evidence['mutation'] = mutation
    try:
        result = getattr(adapter, action)(argument)
        mutation['result'] = _result_summary(result)
        return result
    except MutationNotSent:
        mutation['transport'] = 'NOT_SENT'
        raise
    finally:
        mutation['finished_at'] = _safe_time(adapter.now())


def run_guard(binding, adapter, *, mode='check-only', creation_receipt=None,
              creation_receipt_sha256=None):
    """One-shot state machine; historical ownership never becomes fresh authority.

    Adapter.now/collect must be trusted. Fake adapters prove synthetic ordering only.
    No retries, automatic cleanup, persistence or workers.
    """
    evidence = dict(mutation=dict(call_attempted=False, transport='NOT_ATTEMPTED',
                                  kernel_submission='UNKNOWN'))
    try:
        _require(type(mode) is str and mode in {'check-only', 'apply', 'rollback'}, 'PARAMETERS')
        _binding(binding)
        binding = copy.deepcopy(binding)
        _fresh(binding['validated_at'], _clock(adapter.now()))
        if mode != 'rollback':
            _require(creation_receipt is None and creation_receipt_sha256 is None, 'PARAMETERS')
        if mode == 'rollback':
            proof = _creation_contract(creation_receipt, creation_receipt_sha256, binding,
                                       adapter.now(), adapter.describe())
            contract = proof['contract']
            evidence.update(creation_receipt_sha256=creation_receipt_sha256,
                            creation_proof=proof, authorization=copy.deepcopy(binding))
            observation = _collect(adapter, binding, 'rollback_fresh_1', evidence)
            if not _validate_rollback_observation(observation, binding, adapter.now()):
                return _receipt(binding, adapter, mode, 'ALREADY_ABSENT_NOT_PROVEN_ROLLBACK', None, evidence)
            _read_owned(adapter, contract, 'rollback_owned_1', evidence)
            observation = _collect(adapter, binding, 'rollback_fresh_2', evidence)
            _require(_validate_rollback_observation(observation, binding, adapter.now()), 'TABLE_LIST')
            owned, _ = _read_owned(adapter, contract, 'rollback_owned_final', evidence)
            evidence['delete_handle'] = owned['table_handle']
            result = _mutate(adapter, 'delete_handle', owned['table_handle'], evidence)
            _require(_command_ok(result, empty=True), 'NATIVE')
            observation = _collect(adapter, binding, 'rollback_absence', evidence)
            _require(not _validate_rollback_observation(observation, binding, adapter.now()), 'TABLE_CONFLICT')
            return _receipt(binding, adapter, mode, REMOVED, None, evidence)
        observation = _collect(adapter, binding, 'check', evidence)
        contract = build_contract(binding, observation, now=adapter.now())
        evidence['contract'] = contract
        if mode == 'check-only':
            return _receipt(binding, adapter, mode, 'CHECK_ONLY_READY_NO_MUTATION', None, evidence)
        batch = render_batch(contract)
        evidence['batch_sha256'] = _sha(batch.encode('ascii'))
        _require(_command_ok(_syntax_check(adapter, batch, evidence), empty=True), 'CHECK')
        build_contract(binding, _collect(adapter, binding, 'pre_mutation', evidence), now=adapter.now())
        result = _mutate(adapter, 'create', batch, evidence)
        _require(_command_ok(result, empty=True), 'NATIVE')
        evidence['create_exit'] = 0
        evidence['postverify'], raw = _read_owned(adapter, contract, 'apply_postverify', evidence)
        evidence['postverify_sha256'] = _sha(raw.encode('utf-8'))
        return _receipt(binding, adapter, mode, SUCCESS, None, evidence)
    except (GuardRefusal, OSError, TimeoutError, UnicodeError, ValueError, TypeError, KeyError) as reason:
        code = reason.code if isinstance(reason, GuardRefusal) else 'NATIVE'
        mutation = evidence.get('mutation', {})
        unknown = mutation.get('call_attempted') is True and mutation.get('transport') != 'NOT_SENT'
        return _receipt(binding, adapter, mode, UNKNOWN if unknown else 'REFUSED', code, evidence)


class MutationNotSent(GuardRefusal):
    """Only native local gates may assert that no mutation was sent."""


def _path_parts(path):
    _require(type(path) is str and path.startswith('/') and '\x00' not in path
             and os.path.normpath(path) == path and path != '/' and '//' not in path, 'FILE')
    parts = path.split('/')[1:]
    _require(all(part not in {'', '.', '..'} for part in parts), 'FILE')
    return parts


def _trusted_stat(st, *, directory):
    _require(st.st_uid == 0 and not (st.st_mode & 0o022)
             and (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)), 'FILE')


def _open_parent(path):
    """Walk root-controlled ancestors descriptor-relative; never follow a symlink."""
    parts = _path_parts(path)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open('/', flags)
    try:
        _trusted_stat(os.fstat(fd), directory=True)
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            _trusted_stat(os.fstat(fd), directory=True)
        result, fd = fd, None
        return result
    finally:
        if fd is not None:
            os.close(fd)


def _file_identity(st):
    return st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_size, st.st_mtime_ns


def read_controlled(path, digest=None):
    """Only explicit nonsecret operation materials / fixed trusted source and tools.

    No creation, symlinks, group/other-writable file or ancestor, and bounded bytes.
    Caller supplies exact original-byte SHA for binding and creation receipt.
    """
    _path_parts(path)
    if digest is not None:
        _require(type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest), 'FILE')
    parent = fd = None
    try:
        parent = _open_parent(path)
        fd = os.open(path.rsplit('/', 1)[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                     dir_fd=parent)
        first = os.fstat(fd)
        _trusted_stat(first, directory=False)
        _require(first.st_size <= MAX_FILE, 'FILE')
        data = bytearray()
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            data.extend(chunk)
            _require(len(data) <= MAX_FILE, 'FILE')
        _require(_file_identity(first) == _file_identity(os.fstat(fd)) and len(data) == first.st_size, 'FILE')
        raw = bytes(data)
        _require(digest is None or _sha(raw) == digest, 'FILE')
        return raw
    except OSError:
        raise GuardRefusal('FILE') from None
    finally:
        if fd is not None:
            os.close(fd)
        if parent is not None:
            os.close(parent)


def parse_account(passwd, uid_lookup, group, gid_lookup, id_groups, password_status):
    """id -G is the observed primary+supplementary set; initgroups is not used."""
    _require(all(type(v) is str for v in (passwd, uid_lookup, group, gid_lookup,
                                        id_groups, password_status)), 'ACCOUNT')
    _require(passwd == uid_lookup and group == gid_lookup, 'ACCOUNT')
    plines, glines = passwd.splitlines(), group.splitlines()
    _require(len(plines) == 1 and len(glines) == 1, 'ACCOUNT')
    p, g = plines[0].split(':'), glines[0].split(':')
    _require(len(p) == 7 and p[0] == 'omo-public' and p[1] == 'x'
             and re.fullmatch('[1-9][0-9]*', p[2]) and re.fullmatch('[1-9][0-9]*', p[3])
             and p[5:] == ['/var/lib/omo-public', '/usr/sbin/nologin'], 'ACCOUNT')
    uid, gid = int(p[2]), int(p[3])
    _require(len(g) == 4 and g[0] == 'omo-public' and g[1] == 'x'
             and g[2] == str(gid) and g[3] in {'', 'omo-public'}, 'ACCOUNT')
    _require(re.fullmatch(r'[1-9][0-9]*(?:[ \t]+[1-9][0-9]*)*[ \t]*\n?', id_groups), 'ACCOUNT')
    gids = [int(x) for x in id_groups.split()]
    _require(len(gids) == len(set(gids)) and set(gids) == {gid}, 'ACCOUNT')
    # Never export the password placeholder, GECOS, or raw status command output.
    _require(re.fullmatch(r'omo-public L [0-9]{4}-[0-9]{2}-[0-9]{2} '
                         r'-?[0-9]+ -?[0-9]+ -?[0-9]+ -?[0-9]+\n?', password_status), 'ACCOUNT')
    return dict(name='omo-public', uid=uid, gid=gid, home=p[5], shell=p[6],
                password_state='L', groups=[dict(name='omo-public', gid=gid)])


def parse_inventory(raw):
    """nft list tables only; discard other table comments/handles before any receipt."""
    root = _json_text(raw)
    _schema(root, {'nftables'})
    _require(type(root['nftables']) is list, 'TABLE_LIST')
    tables = []
    seen = set()
    for index, obj in enumerate(root['nftables']):
        _require(type(obj) is dict and len(obj) == 1, 'TABLE_LIST')
        if 'metainfo' in obj:
            _require(index == 0 and _same(obj['metainfo'], dict(version='1.1.3',
                         release_name='Commodore Bullmoose #4', json_schema_version=1)), 'TABLE_LIST')
            continue
        _schema(obj, {'table'})
        table = obj['table']
        _require(type(table) is dict and {'family', 'name'} <= set(table)
                 and set(table) <= {'family', 'name', 'handle', 'comment'}, 'TABLE_LIST')
        family, name = table['family'], table['name']
        _require(type(family) is str and family in FAMILIES and type(name) is str
                 and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,254}', name), 'TABLE_LIST')
        if 'handle' in table:
            _require(_integer(table['handle'], 1), 'TABLE_LIST')
        if 'comment' in table:
            _require(type(table['comment']) is str, 'TABLE_LIST')
        _require((family, name) not in seen, 'DUPLICATE')
        seen.add((family, name))
        tables.append(dict(family=family, name=name))
    return dict(complete=True, rc=0, errors=[], tables=tables)


class LinuxNative:
    """Thin synchronous Linux adapter; creation/installation/execution is separately governed.

    Fixed observations only. Trusted source must be a controlled real .py file, not stdin.
    Root writers and nft's dynamic dependencies are outside a Python filesystem CAS.
    """
    def __init__(self, binding, *, binding_path, binding_sha256):
        _require(sys.platform == 'linux' and os.geteuid() == 0, 'NATIVE')
        _binding(binding)
        self.binding = copy.deepcopy(binding)
        self.binding_path = binding_path
        self.binding_sha256 = binding_sha256
        self.commands = []
        self.tools = {}
        self.source_sha256 = None
        self._create_sent = self._delete_sent = False
        self._last_handle = None
        # First I/O happens in collect, after the caller can retain this adapter's
        # actual source/tool/command evidence even when preflight refuses.

    def now(self):
        return datetime.now(timezone.utc).isoformat()

    def describe(self):
        return dict(kind='LINUX_NATIVE', source_sha256=self.source_sha256,
                    tools=copy.deepcopy(self.tools))

    def _tool(self, path, expected=None):
        # Distribution tool paths may resolve through root-controlled symlinks.
        # Check both original ancestor chains and resolved controlled target bytes.
        parent = _open_parent(path)
        try:
            st = os.stat(path.rsplit('/', 1)[1], dir_fd=parent, follow_symlinks=False)
            _require(st.st_uid == 0, 'FILE')
            if not stat.S_ISLNK(st.st_mode):
                _require(not (st.st_mode & 0o022), 'FILE')
        finally:
            os.close(parent)
        resolved = os.path.realpath(path)
        raw = read_controlled(resolved, expected)
        self.tools[path] = dict(resolved=resolved, sha256=_sha(raw))
        return resolved

    def _run(self, path, args, input_text=None, *, mutating=False):
        """Fixed internal callers; signal only an unreaped, owned direct-child group.

        Requires single-threaded execution, no external reaper and default SIGCHLD.
        A poll/wait call may reap before raising: it irrevocably drops the anchor.
        Logs contain no raw stdout/stderr. Unknown stderr remains unclassified.
        """
        expected = BASIS_PINS['nft_binary_sha256'] if path == '/usr/sbin/nft' else None
        try:
            executable = self._tool(path, expected)
        except (GuardRefusal, OSError) as exc:
            if mutating:
                raise MutationNotSent(exc.code if isinstance(exc, GuardRefusal) else 'NATIVE') from None
            raise
        argv = [path] + list(args)
        started = self.now()
        proc = None
        result = dict(known=False, rc=None, stdout=None, stderr=None)
        classification = 'TRANSPORT_UNKNOWN'
        selector = None
        anchored = needs_reap = False
        try:
            # Do not change process-wide handlers. SIG_IGN/custom reapers invalidate
            # the zombie anchor even without a concurrent Python waiter.
            _require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL, 'NATIVE')
            payload = input_text.encode('ascii') if input_text is not None else None
            _require(payload is None or len(payload) <= 4096, 'NATIVE')
            proc = subprocess.Popen(argv, executable=executable, stdin=subprocess.PIPE if payload is not None else subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True,
                                    env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'LANG': 'C'},
                                    cwd='/', start_new_session=True)
            anchored = needs_reap = True
            selector = selectors.DefaultSelector()
            buffers = {'stdout': bytearray(), 'stderr': bytearray()}
            for name in buffers:
                stream = getattr(proc, name)
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, name)
            if payload is not None:
                os.set_blocking(proc.stdin.fileno(), False)
                selector.register(proc.stdin, selectors.EVENT_WRITE, 'stdin')
            offset = 0
            deadline = time.monotonic() + COMMAND_TIMEOUT
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    classification = 'TIMEOUT'
                    raise TimeoutError()
                for key, mask in selector.select(min(remaining, 0.1)):
                    if key.data == 'stdin':
                        count = os.write(key.fd, payload[offset:])
                        offset += count
                        if offset == len(payload):
                            selector.unregister(key.fileobj)
                            key.fileobj.close()
                    else:
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            selector.unregister(key.fileobj)
                        else:
                            buffers[key.data].extend(chunk)
                            if len(buffers[key.data]) > MAX_OUTPUT:
                                classification = 'OUTPUT_LIMIT'
                                raise GuardRefusal('NATIVE')
            anchored = False
            rc = proc.wait(timeout=max(0.001, deadline - time.monotonic()))
            needs_reap = False
            out, err = (bytes(buffers[n]).decode('utf-8', errors='strict') for n in ('stdout', 'stderr'))
            result = dict(known=True, rc=rc, stdout=out, stderr=err)
            classification = 'EMPTY' if not err else 'NONEMPTY_UNCLASSIFIED'
        except Exception:
            # This fixed transport boundary exports only a safe classification.
            # It must also contain initialization/selector and poll/wait failures.
            pass
        finally:
            if selector is not None:
                try:
                    selector.close()
                except Exception:
                    result = dict(known=False, rc=None, stdout=None, stderr=None)
                    classification = 'CLEANUP_UNKNOWN'
            if proc is not None:
                if anchored:
                    anchored = False
                    try:
                        live = proc.poll() is None
                    except Exception:
                        live = False
                        classification = 'REAP_UNKNOWN'
                    else:
                        if not live:
                            needs_reap = False
                    if live:
                        # With no other waiter/default SIGCHLD, exit after poll
                        # leaves an unreaped direct child holding this numeric PID.
                        # Never poll/wait (or probe signal 0) between this and kill.
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except Exception:
                            classification = 'KILL_UNKNOWN'
                if needs_reap:
                    try:
                        proc.wait(timeout=1)
                    except Exception:
                        result = dict(known=False, rc=None, stdout=None, stderr=None)
                        classification = 'REAP_UNKNOWN'
                for stream in (proc.stdin, proc.stdout, proc.stderr):
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception:
                            result = dict(known=False, rc=None, stdout=None, stderr=None)
                            classification = 'CLEANUP_UNKNOWN'
            self.commands.append(dict(argv=argv, started_at=started, finished_at=self.now(),
                                      exit=result['rc'], known=result['known'], diagnostic=classification,
                                      process_started=proc is not None))
        if mutating and proc is None:
            raise MutationNotSent('NATIVE')
        return result

    def _text(self, path, args):
        result = self._run(path, args)
        _require(_command_ok(result), 'NATIVE')
        return result['stdout']

    @staticmethod
    def _fixed_bytes(path, maximum=4096):
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            raw = os.read(fd, maximum + 1)
            _require(len(raw) <= maximum, 'NATIVE')
            return raw
        finally:
            os.close(fd)

    def _gate(self):
        _require(sys.platform == 'linux' and os.geteuid() == 0, 'NATIVE')
        _fresh(self.binding['validated_at'], _clock(self.now()))
        supplied = read_controlled(self.binding_path, self.binding_sha256)
        _require(_same(_json_text(supplied.decode('utf-8')), self.binding), 'BINDING')
        _require(type(__file__) is str and not __file__.startswith('<') and __file__.endswith('.py'), 'SOURCE')
        self.source_sha256 = _sha(read_controlled(os.path.abspath(__file__), self.binding['source_sha256']))
        machine = read_controlled('/etc/machine-id').strip()
        boot = self._fixed_bytes('/proc/sys/kernel/random/boot_id').strip()
        _require(re.fullmatch(b'[0-9a-f]{32}', machine)
                 and re.fullmatch(b'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', boot), 'IDENTITY')
        _require(_sha(machine) == self.binding['machine_id_sha256'] == MACHINE_PINS[self.binding['target']]
                 and _sha(boot) == self.binding['boot_id_sha256'], 'IDENTITY')
        current, init = os.stat('/proc/self/ns/net'), os.stat('/proc/1/ns/net')
        _require((current.st_dev, current.st_ino) == (init.st_dev, init.st_ino), 'IDENTITY')
        read_controlled('/usr/share/man/man8/nft.8.gz', BASIS_PINS['nft_man_sha256'])
        read_controlled('/usr/share/man/man5/libnftables-json.5.gz', BASIS_PINS['json_man_sha256'])
        version = self._text('/usr/sbin/nft', ['--version'])
        _require(version == 'nftables v1.1.3 (Commodore Bullmoose #4)\n', 'BASIS')

    def _account(self):
        p = self._text('/usr/bin/getent', ['-s', 'files', 'passwd', 'omo-public'])
        u = self._text('/usr/bin/getent', ['-s', 'files', 'passwd', str(self.binding['expected_uid'])])
        g = self._text('/usr/bin/getent', ['-s', 'files', 'group', 'omo-public'])
        i = self._text('/usr/bin/getent', ['-s', 'files', 'group', str(self.binding['expected_gid'])])
        groups = self._text('/usr/bin/id', ['-G', 'omo-public'])
        locked = self._text('/usr/bin/passwd', ['-S', 'omo-public'])
        return parse_account(p, u, g, i, groups, locked)

    def _scan_threads(self):
        counts = dict(real=0, effective=0, saved=0, filesystem=0)
        progress = dict(complete=False, errors=[], target_uid=self.binding['expected_uid'],
                        method='proc-task-status-four-uids', counts=counts,
                        listed_processes=0, listed_threads=0, readable_threads=0, disappeared=0)
        self.scan_progress = progress
        observed_self = observed_init = False
        deadline = time.monotonic() + COMMAND_TIMEOUT
        failure = 'IO'
        try:
            with os.scandir('/proc') as entries:
                pids = sorted(e.name for e in entries if re.fullmatch('[1-9][0-9]*', e.name))
            progress['listed_processes'] = len(pids)
            failure = 'MISSING_REQUIRED_THREADS'
            _require('1' in pids and str(os.getpid()) in pids, 'THREAD_SCAN')
            for pid in pids:
                failure = 'DEADLINE'
                _require(time.monotonic() <= deadline, 'THREAD_SCAN')
                try:
                    with os.scandir('/proc/' + pid + '/task') as entries:
                        tids = sorted(e.name for e in entries if re.fullmatch('[1-9][0-9]*', e.name))
                    progress['listed_threads'] += len(tids)
                    failure = 'EMPTY_TASKS'
                    _require(tids, 'THREAD_SCAN')
                    for tid in tids:
                        failure = 'DEADLINE'
                        _require(time.monotonic() <= deadline, 'THREAD_SCAN')
                        try:
                            raw = self._fixed_bytes('/proc/' + pid + '/task/' + tid + '/status', 65536)
                        except FileNotFoundError:
                            progress['disappeared'] += 1
                            continue
                        failure = 'MALFORMED_UIDS'
                        lines = [line for line in raw.splitlines() if line.startswith(b'Uid:')]
                        _require(len(lines) == 1 and re.fullmatch(rb'Uid:[ \t]+[0-9]+[ \t]+[0-9]+[ \t]+[0-9]+[ \t]+[0-9]+[ \t]*', lines[0]), 'THREAD_SCAN')
                        values = [int(x) for x in lines[0].split()[1:]]
                        progress['readable_threads'] += 1
                        observed_self |= int(pid) == os.getpid()
                        observed_init |= pid == '1'
                        for key, uid in zip(counts, values):
                            counts[key] += uid == self.binding['expected_uid']
                except FileNotFoundError:
                    progress['disappeared'] += 1
                    continue
            failure = 'MISSING_REQUIRED_THREADS'
            _require(progress['readable_threads'] > 0 and observed_self and observed_init, 'THREAD_SCAN')
            progress['complete'] = True
        except (GuardRefusal, OSError) as exc:
            progress['errors'] = ['PERMISSION' if isinstance(exc, PermissionError)
                                  else failure if isinstance(exc, GuardRefusal) else 'IO']
            raise GuardRefusal('THREAD_SCAN') from None
        # Keep the pure identity input schema unchanged. Extra scan progress is evidence only.
        return {k: copy.deepcopy(progress[k]) for k in ('complete', 'errors', 'target_uid', 'method', 'counts')}

    def _inventory(self):
        return parse_inventory(self._text('/usr/sbin/nft', ['-j', '-a', 'list', 'tables']))

    def collect(self, binding):
        # Reset on EVERY call so a failed second collection cannot reuse first-call facts.
        partial = dict(observed_at=self.now(), components={k: 'NOT_STARTED' for k in COMPONENTS})
        self.collection_progress = partial
        self.scan_progress = None
        stage = 'identity'
        try:
            _require(_same(binding, self.binding), 'BINDING')
            self._gate()
            partial.update(target=self.binding['target'], machine_id_sha256=self.binding['machine_id_sha256'],
                           boot_id_sha256=self.binding['boot_id_sha256'], source_sha256=self.source_sha256,
                           euid=os.geteuid(), basis=copy.deepcopy(BASIS_PINS))
            partial['components'][stage] = 'COMPLETED'
            stage = 'accounts'
            account = self._account()
            partial['accounts'] = [account]
            partial['components'][stage] = 'COMPLETED'
            stage = 'thread_scan'
            scan = self._scan_threads()
            partial['thread_scan'] = self.scan_progress if type(self.scan_progress) is dict else scan
            partial['components'][stage] = 'COMPLETED'
            stage = 'table_list'
            inventory = self._inventory()
            partial['table_list'] = inventory
            partial['components'][stage] = 'COMPLETED'
            partial['observed_at'] = self.now()
            return dict(target=partial['target'], machine_id_sha256=partial['machine_id_sha256'],
                        boot_id_sha256=partial['boot_id_sha256'], source_sha256=partial['source_sha256'],
                        observed_at=partial['observed_at'], euid=partial['euid'], basis=copy.deepcopy(BASIS_PINS),
                        accounts=[account], thread_scan=scan, table_list=inventory)
        except (GuardRefusal, OSError, TimeoutError, UnicodeError, ValueError, TypeError, KeyError):
            partial['components'][stage] = 'FAILED'
            partial['failed_stage'] = stage
            if stage == 'thread_scan' and type(self.scan_progress) is dict:
                partial['thread_scan'] = self.scan_progress
            partial['observed_at'] = self.now()
            raise

    def syntax_check(self, batch):
        _require(batch == render_batch(_contract(self.binding)), 'CONTRACT')
        self._gate()
        return self._run('/usr/sbin/nft', ['-c', '-f', '-'], batch)

    def create(self, batch):
        try:
            _require(not self._create_sent and batch == render_batch(_contract(self.binding)), 'CONTRACT')
            self._gate()
        except (GuardRefusal, OSError) as exc:
            raise MutationNotSent(exc.code if isinstance(exc, GuardRefusal) else 'NATIVE') from None
        self._create_sent = True
        return self._run('/usr/sbin/nft', ['-f', '-'], batch, mutating=True)

    def read_owned(self, contract=None):
        self._last_handle = None
        self._gate()  # Always gates the CURRENT controlled operation binding.
        contract = _contract(self.binding) if contract is None else contract
        _schema(contract, {'schema', 'binding', 'semantics', 'comments'})
        historical = contract['binding']
        _binding(historical)
        _require(all(_same(historical[k], self.binding[k]) for k in BINDING_FIELDS
                     - {'operation_id', 'validated_at'}), 'CONTRACT')
        _require(_same(contract, _contract(historical)), 'CONTRACT')
        raw = self._text('/usr/sbin/nft', ['-j', '-a', 'list', 'table', 'inet', TABLE])
        self._last_handle = parse_owned_table(raw, contract)['table_handle']
        return raw

    def delete_handle(self, handle):
        try:
            _require(_integer(handle, 1) and handle == self._last_handle and not self._delete_sent, 'SEMANTICS')
            self._gate()
        except (GuardRefusal, OSError) as exc:
            raise MutationNotSent(exc.code if isinstance(exc, GuardRefusal) else 'NATIVE') from None
        self._delete_sent = True
        self._last_handle = None
        return self._run('/usr/sbin/nft', ['delete', 'table', 'inet', 'handle', str(handle)], mutating=True)


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise GuardRefusal('PARAMETERS')


def parse_cli(argv):
    parser = _ArgumentParser(description='Fixed host UID inet output guard; default read-only.',
                             allow_abbrev=False, add_help=False)
    parser.add_argument('--target', choices=sorted(MACHINE_PINS), required=True)
    parser.add_argument('--binding', required=True)
    parser.add_argument('--binding-sha256', required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--rollback', action='store_true')
    parser.add_argument('--creation-receipt')
    parser.add_argument('--creation-receipt-sha256')
    # Reject duplicates too; no later value may silently override an explicit target.
    options = [word for word in argv if word.startswith('--')]
    _require(len(options) == len(set(word.split('=', 1)[0] for word in options)), 'PARAMETERS')
    args = parser.parse_args(argv)
    args.mode = 'rollback' if args.rollback else 'apply' if args.apply else 'check-only'
    for name in ('binding_sha256', 'creation_receipt_sha256'):
        value = getattr(args, name)
        if value is not None:
            _require(re.fullmatch('[0-9a-f]{64}', value), 'PARAMETERS')
    _path_parts(args.binding)
    if args.rollback:
        _require(args.creation_receipt is not None and args.creation_receipt_sha256 is not None, 'PARAMETERS')
        _path_parts(args.creation_receipt)
    else:
        _require(args.creation_receipt is None and args.creation_receipt_sha256 is None, 'PARAMETERS')
    return args


def main(argv=None):
    binding = None
    adapter = None
    mode = 'check-only'
    try:
        args = parse_cli(list(sys.argv[1:] if argv is None else argv))
        mode = args.mode
        # Native capability is checked before any operation material path is opened.
        _require(sys.platform == 'linux' and os.geteuid() == 0, 'NATIVE')
        binding = _json_text(read_controlled(args.binding, args.binding_sha256).decode('utf-8'))
        _binding(binding)
        _require(binding['target'] == args.target, 'BINDING')
        raw = read_controlled(args.creation_receipt, args.creation_receipt_sha256) if args.rollback else None
        adapter = LinuxNative(binding, binding_path=args.binding, binding_sha256=args.binding_sha256)
        result = run_guard(binding, adapter, mode=mode, creation_receipt=raw,
                           creation_receipt_sha256=args.creation_receipt_sha256)
    except (GuardRefusal, OSError, ValueError, TypeError, UnicodeError):
        exc = sys.exc_info()[1]
        result = _receipt(binding, adapter, mode, 'REFUSED',
                          exc.code if isinstance(exc, GuardRefusal) else 'NATIVE', {})
    print(json.dumps(result, sort_keys=True, ensure_ascii=True, separators=(',', ':')))
    return 0 if result['outcome']['status'] in {SUCCESS, REMOVED, 'CHECK_ONLY_READY_NO_MUTATION'} else 2


if __name__ == '__main__':
    raise SystemExit(main())

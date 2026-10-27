#!/usr/bin/env python3
"""**恢复演练回执对账** —— 「恢复演练」这个事实，被几个来源声明着？它们说的值一致吗？（只读 · §5.129）

⚠⚠⚥⚠▣ **这一波问的是「恢复演练这件事，回执说的是不是真相」** ——

⚠ §5.127 / §5.128 查的是「备份存的是哪棵树」＋「备份覆盖了什么」
⚠ **⇒ ⇒ 而这一波查的是【回执本身】：⚠ 它说的那件事，是它【测出来的】还是它【写死的】**

⚠⚠⚥ **⚠ 实测答案是：⚠「恢复演练」有三个记账方**
⚠ ⇒ ⇒ 两条说【做过】且【冻结在 10-19】· 一条说【没做过】且【每日刷新】
⚠ ⇒ ⇒ ⇒ **⇒ 而每日刷新那一条的值，是【硬编码常量】**
⚠ ⇒ ⇒ ⇒ **⇒ ⇒ 唯一被自动化更新的那份回执，⚠ 恰恰是唯一说假话的那份**
⚠ ⇒ ⇒ ⇒ **⇒ ⇒ 而同一台机上的那两份，⚠ 连键名都不统一 ⇒ ⇒ 机器上判不出它们一致**

⚠ **只读**：⚠ 只读回执 json ＋ 仓内脚本源码（⚠ Python 侧按 AST 读）＋ 对端机器的一份回执（⚠ ssh 读文件）
⚠ **不写任何文件、不改任何回执、不跑任何演练**（⚠ §5.122 纪律）。

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/restore_drill_audit.py
    python3 scripts/restore_drill_audit.py --peer studio --peer-receipt <path>
    python3 scripts/restore_drill_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import io
import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
from _bounded_read import run_compat  # noqa: E402  —— 共享实现唯一一份字节

#: ⚠ **仓内脚本的扫描范围**（⚠ 相对仓根）
SCAN_DIRS = ('scripts', 'ops/studio')

#: ⚠ **默认的本机回执候选路径**（⚠ 相对 home；⚠ 全部可注入）
DEFAULT_RECEIPTS = (
    '.local/share/work-agent/second-host-backup.json',
    'Backups/studio-work-agent/last-sync.json',
)

#: ⚠ **默认的关注键名**（⚠ **矛盾判定与硬编码判定都只在这个键上**）
#: ⚠ **⇒ 为什么不能拿 `observed_at` / `schema` / `scope` 判矛盾**：⚠ 那些字段
#: ⚠ 【本来就该不同】（⚠ 不同机器 · 不同 schema · 不同 scope）⇒ ⇒ 拿它们判
#: ⚠ 矛盾 ⇒ ⇒ **那是噪声，不是缺陷**
DEFAULT_FOCUS_KEY = 'restore_drill'

#: ⚠ **默认的 TTL**（⚠ 秒；⚠ 与 `scripts/ops_digest.py` 的口径一致）
DEFAULT_TTL = 172800

#: ⚠ shell 里的字面量赋值（⚠ 值必须是纯引号字面量）
_SHELL_LITERAL = re.compile(
    r"""(?P<key>['"]?[A-Za-z_][A-Za-z0-9_]*['"]?)\s*:\s*"""
    r"""(?P<quote>['"])(?P<value>[^'"]*)(?P=quote)""")


def receipt_candidates(path, home):
    """⇒ 一份回执在脚本里【会被怎么引用】的候选串（⚠ 路径口径，⚠ **不是 basename**）。

    ⚠⚠⚥⚠▣ **⚠ 为什么不能按文件名归组** —— ⚠ `~/.local/share/work-agent/
    second-host-backup.json` 与 `reports/local/ops-inputs/second-host-backup.json`
    ⚠ **文件名完全相同**，⚠ 而它们是【两份不同的回执】⇒ ⇒ **⇒ 按 basename
    归组 ⇒ ⇒ 两个回执被当成一个 ⇒ ⇒ **⇒ 那是假读数**（⚠ §5.116 的坑）。
    """
    path = Path(path)
    candidates = []
    text = str(path)
    if text not in candidates:
        candidates.append(text)
    try:
        relative = path.relative_to(home)
        candidates.append(str(relative))
    except ValueError:
        pass
    return candidates


def _read_json(path):
    """⇒ 一份回执（⚠ 读不到 ⇒ None，⚠ **不是空**）。"""
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _age_seconds(observed_at, now):
    """⇒ 回执有多旧（⚠ 读不到时间 ⇒ None，⚠ **不是 0**）。"""
    if not isinstance(observed_at, str):
        return None
    try:
        stamp = dt.datetime.fromisoformat(observed_at)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    try:
        now_stamp = dt.datetime.fromisoformat(now)
    except ValueError:
        return None
    if now_stamp.tzinfo is None:
        now_stamp = now_stamp.replace(tzinfo=dt.timezone.utc)
    return int((now_stamp - stamp).total_seconds())


def _record(path, source, payload, now, ttl):
    """⇒ 一份回执的读数（⚠ 读不到 ⇒ **一条【读不到】的记录**，⚠ 不是 0）。"""
    if payload is None:
        return {'path': str(path), 'source': source, 'read': False,
                'schema': None, 'keys': None, 'values': None,
                'observed_at': None, 'age_seconds': None, 'stale': None}
    is_dict = isinstance(payload, dict)
    keys = sorted(payload.keys()) if is_dict else None
    values = dict((k, payload[k]) for k in keys) if keys else None
    observed_at = payload.get('observed_at') if is_dict else None
    age = _age_seconds(observed_at, now)
    return {
        'path': str(path),
        'source': source,
        'read': True,
        'schema': payload.get('schema') if is_dict else None,
        'keys': keys,
        'values': values,
        'observed_at': observed_at,
        'age_seconds': age,
        'stale': (None if age is None else age > ttl),
    }


def _python_modules(root):
    """⇒ 仓内所有 Python 源码路径（⚠ 读不到 ⇒ 跳过）。"""
    for directory in SCAN_DIRS:
        base = Path(root) / directory
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*.py')):
            yield path


def _shell_modules(root):
    """⇒ 仓内所有 shell 源码路径（⚠ 读不到 ⇒ 跳过）。"""
    for directory in SCAN_DIRS:
        base = Path(root) / directory
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*.sh')):
            yield path


def _python_readers(root, candidates):
    """⇒ 哪些 Python 模块【提到】了这些回执（⚠ **按 AST 读** ⇒ 权威）。

    ⚠⚠⚥ **⚠ 为什么必须用 AST**：⚠ 扫文本会把注释和 docstring 里的提及算进去
    ⚠ ⇒ ⇒ **⇒ 那会数出【根本没提到】的模块**（⚠ §5.65 的坑）。
    """
    found = []
    for path in _python_modules(root):
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        hits = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for label, names in candidates.items():
                    for name in names:
                        if name and name in node.value:
                            hits.add(label)
        if hits:
            found.append({'module': str(path.relative_to(root)),
                          'receipts': sorted(hits), 'kind': 'ast'})
    return found


def _shell_readers(root, candidates):
    """⇒ 哪些 shell 脚本【提到】这些回执（⚠ **文本辅助** ⇒ ⚠ 明确标注）。

    ⚠⚠⚥ **⚠ 为什么这里只能是文本**：⚠ shell 没有 Python 那样的 AST ⇒ ⇒
    ⚠ **⇒ 所以这一项【只是辅助】⇒ ⇒ 【权威口径是 Python 侧那一份】**。
    """
    found = []
    for path in _shell_modules(root):
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        hits = set()
        for label, names in candidates.items():
            for name in names:
                if name and name in text:
                    hits.add(label)
        if hits:
            found.append({'module': str(path.relative_to(root)),
                          'receipts': sorted(hits), 'kind': 'text'})
    return found


def _hardcoded_in_python(root, module, key):
    """⇒ 那个键在这个 Python 模块里的值是不是【写死的字面量】（⚠ 认不出 ⇒ None）。

    ⚠⚠⚥ **⚠ 只认「dict 字面量里的键 → 常量值」这一种形状** ⇒ ⇒
    ⚠ **⇒ 认不出 ⇒ 返回 None（不可判）** ⇒ ⚠ **不许折成 False**
    （⚠ 折成 False ⇒ ⇒ 【不可判】会被说成【不是硬编码】⇒ ⇒ **那是假读数**）。
    """
    path = Path(root) / module
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, SyntaxError):
        return None
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key_node, value_node in zip(node.keys, node.values):
            if not isinstance(key_node, ast.Constant):
                continue
            if key_node.value != key:
                continue
            if isinstance(value_node, ast.Constant) and isinstance(value_node.value, str):
                found.append({'literal': value_node.value, 'constant': True,
                              'shape': 'dict'})
            else:
                found.append({'literal': None, 'constant': False, 'shape': 'dict'})
    # ⚠⚠⚥⚠▣ **⚠ 第二种形状：`.get(key, <常量>)`** ——
    # ⚠ **⚠ 那也是一个【写死的值】** ⇒ ⇒ **⚠ 而它在【记录缺这个字段】时
    # ⚠ 会被当成事实报出来** ⇒ ⇒ **⇒ 那种默认值必须被点名**
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == 'get'):
            continue
        if len(node.args) < 2:
            continue
        key_node = node.args[0]
        default_node = node.args[1]
        if not isinstance(key_node, ast.Constant) or key_node.value != key:
            continue
        if (isinstance(default_node, ast.Constant)
                and isinstance(default_node.value, str)):
            found.append({'literal': default_node.value, 'constant': True,
                          'shape': 'get-default'})
        else:
            found.append({'literal': None, 'constant': False,
                          'shape': 'get-default'})
    return found or None


def _hardcoded_in_shell(root, module, key):
    """⇒ 那个键在这个 shell 脚本里的值是不是【写死的字面量】（⚠ 读不出 ⇒ None）。

    ⚠⚠⚥ **⚠ 判据**：⚠ 值必须是【纯引号字面量】⇒ ⇒ **含变量展开或命令替换的
    ⚠ 就不算硬编码**（⚠ 那种是【算出来的】⇒ ⇒ 是读数不是常量）。
    """
    path = Path(root) / module
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('#'):
            continue
        # ⚠⚠⚥⚠▣ **⚠ 必须按【写法/调用点】全管** —— ⚠ 一行里可能有【好几个键】
        # ⚠ ⇒ ⇒ **⇒ 只看第一个匹配 ⇒ ⇒ 会漏**（⚠ 合同测试抓到的真 bug）
        for matched in _SHELL_LITERAL.finditer(line):
            if matched.group('key').strip('"\'') != key:
                continue
            value = matched.group('value')
            found.append({'literal': value,
                          'constant': '$' not in value and '`' not in value})
    return found or None


def _consumed_paths(root):
    """⇒ 仓内判据【消费】了哪些回执路径（⚠ **完全机械**：⚠ AST 抽字面量）。

    ⚠⚠⚥⚠▣ **⚠ 为什么换这个口径** —— ⚠ 「谁在读它」在 shell-嵌-python 的形态下
    ⚠ 本来就模糊（⚠ 写方与读方都用同一个路径字面量）⇒ ⇒ **⇒ 所以本判据
    ⚠ 不判「读写」⇒ ⇒ ⇒ **⇒ 改判一个可判的**：【仓内判据的输入清单里，
    ⚠ 有没有那份回执】** ⇒ ⇒ ⇒ **⇒ 缺了它 ⇒ ⇒ 就是「没人消费它」** ✅

    ⚠ **只认一种形状**：⚠ tuple 的第 0 项是【类别】、第 1 项是【路径】
    ⚠ （⚠ `('backup', 'reports/...', ttl, 'observed_at')`）⇒ ⇒ **⇒ 那是窄的**
    """
    found = set()
    for path in _python_modules(root):
        try:
            tree = ast.parse(path.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        for node in ast.walk(tree):
            # ⚠⚠⚥ **⚠ 只认【输入表】那一种形状** —— ⚠ tuple 的第 0 项是
            # ⚠ 【类别】、第 1 项是【路径】⇒ ⇒ **⇒ 那是窄的、可判的**
            # ⚠ ⇒ ⇒ **⇒ 而 `home / '...'` 那种【到处都有】的形状不收**
            # ⚠ ⇒ ⇒ **⇒ 否则白名单里的每一项都会进来 ⇒ ⇒ 那是噪声**
            # ⚠⚠⚥ **⚠ 长度必须 ≥ 3** —— ⚠ 两元素的字符串元组【到处都是】
            # ⚠ （⚠ 连判据自己的 `DEFAULT_RECEIPTS` 都是两元组）⇒ ⇒ **⇒ 收紧**
            if isinstance(node, ast.Tuple) and len(node.elts) >= 3:
                kind_node = node.elts[0]
                path_node = node.elts[1]
                if (isinstance(kind_node, ast.Constant)
                        and isinstance(kind_node.value, str)
                        and isinstance(path_node, ast.Constant)
                        and isinstance(path_node.value, str)
                        and path_node.value.endswith('.json')):
                    found.add(path_node.value)
    return sorted(found)


def default_peer_reader(peer, remote_path, timeout=20):
    """⇒ 读对端机器上的一份回执（⚠ 读不到 ⇒ None，⚠ **不是空**）。

    ⚠⚠⚥ **⚠ 有界**：⚠ 一律走 `scripts/_bounded_read.py::run_compat`
    （⚠ §5.115 的 POSIX 陷阱纪律）⇒ ⇒ **不许用 `subprocess.run(timeout=)`**。
    """
    argv = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
            peer, 'cat %s' % shlex.quote(remote_path)]
    try:
        completed = run_compat(argv, timeout=timeout, capture_output=True, text=True)
    except Exception:
        return None
    if completed.returncode != 0 or not completed.stdout:
        return None
    try:
        return json.loads(completed.stdout)
    except ValueError:
        return None


def audit(root=ROOT, home=None, receipts=None, now=None, ttl=DEFAULT_TTL,
          focus_key=DEFAULT_FOCUS_KEY, peer=None, peer_receipt=None,
          peer_reader=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    home = Path(home) if home is not None else Path.home()
    now = now or dt.datetime.now(dt.timezone.utc).isoformat()

    if receipts is None:
        receipts = [home / name for name in DEFAULT_RECEIPTS]
    receipts = [Path(p) for p in receipts]

    records = []
    for path in receipts:
        records.append(_record(path, 'local', _read_json(path), now, ttl))

    peer_payload = None
    peer_path = None
    if peer and peer_receipt:
        peer_path = str(peer_receipt)
        reader = peer_reader if peer_reader is not None else default_peer_reader
        try:
            peer_payload = reader(peer, peer_path)
        except Exception:
            peer_payload = None
        records.append(_record(peer_path, 'peer:%s' % peer, peer_payload, now, ttl))

    # ⚠⚠⚥⚠▣ **⚠ 焦点键下的说法** —— ⚠ **只有同一个键名才谈得上【矛盾】**
    focus_values = []
    for record in records:
        if not record['read'] or not record['values']:
            continue
        if focus_key in record['values']:
            focus_values.append({'path': record['path'],
                                 'source': record['source'],
                                 'value': record['values'][focus_key]})

    conflicts = []
    if len(focus_values) > 1:
        rendered = set(json.dumps(entry['value'], sort_keys=True, ensure_ascii=False)
                       for entry in focus_values)
        if len(rendered) > 1:
            conflicts.append({'key': focus_key, 'entries': focus_values})

    # ⚠ **孤儿键**（⚠ 只出现在一份里 ⇒ ⇒ **机器上无法与别家对账**）
    by_key = {}
    for record in records:
        if not record['read'] or not record['values']:
            continue
        for key, value in record['values'].items():
            by_key.setdefault(key, []).append((record['path'], value))
    orphan_keys = []
    for key in sorted(by_key):
        if len(by_key[key]) == 1:
            orphan_keys.append({'key': key,
                                'path': by_key[key][0][0],
                                'value': by_key[key][0][1]})

    candidates = {}
    for record in records:
        label = record['path']
        candidates[label] = receipt_candidates(label, home)
    py_readers = _python_readers(root, candidates)
    sh_readers = _shell_readers(root, candidates)

    # ⚠⚠⚥⚠▣ **⚠ 声明方 ＝ 提到【焦点键】的模块** —— ⚠ **完全机械**
    # ⚠ ⇒ ⇒ **⇒ 而【谁在声明这个字段】与【它给的值是不是写死的】直接连上**
    # ⚠ ⇒ ⇒ **⇒ 这才是本波的核心读数**（⚠ 而不是「谁在读」那个判不准的口径）
    self_name = Path(__file__).name
    declarers = []
    for path in list(_python_modules(root)) + list(_shell_modules(root)):
        if path.name == self_name:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        if focus_key not in text:
            continue
        kind = 'ast' if path.suffix == '.py' else 'text'
        if kind == 'ast':
            found = _hardcoded_in_python(root, str(path.relative_to(root)), focus_key)
        else:
            found = _hardcoded_in_shell(root, str(path.relative_to(root)), focus_key)
        literals = []
        for entry in (found or []):
            literals.append({'literal': entry['literal'],
                            'constant': entry['constant'],
                            'shape': entry.get('shape', 'unknown')})
        # ⚠ **这个声明方写在哪份回执上**（⚠ **basename 口径**，⚠ 明确标注）
        targets = sorted(set(
            Path(label).name for label in candidates
            if Path(label).name and Path(label).name in text))
        declarers.append({'module': str(path.relative_to(root)),
                          'kind': kind,
                          'literals': literals,
                          'targets': targets})

    hardcoded = []
    for declarer in declarers:
        for entry in declarer['literals']:
            hardcoded.append({'module': declarer['module'], 'kind': declarer['kind'],
                              'key': focus_key, 'literal': entry['literal'],
                              'constant': entry['constant'],
                              'shape': entry['shape'],
                              'targets': declarer['targets']})

    # ⚠⚠⚥ **⚠ 仓内判据【消费】了哪些回执** —— ⚠ **完全机械**（⚠ AST 抽字面量）
    consumed = _consumed_paths(root)

    # ⚠⚠⚥ **⚠ 口径必须写死**：⚠ 这一项只回答【不在【仓内 ops 汇总】的输入里】
    # ⚠ ⇒ ⇒ **⚠ 它【不等于】「没人看它」】**（⚠ 运行时的读取不在这个口径里）
    # ⚠ ⇒ ⇒ ⚠ **所以名字不许叫「unread」** ⇒ ⇒ **⇒ 叫 `not_in_digest_inputs`**
    not_in_digest_inputs = []
    for record in records:
        if not record['read']:
            continue
        names = receipt_candidates(record['path'], home)
        if not any(name in consumed for name in names):
            not_in_digest_inputs.append(record['path'])

    summary = {
        'receipt_total': len(records),
        'receipt_read': len([r for r in records if r['read']]),
        'focus_key': focus_key,
        'focus_claim_count': len(focus_values),
        'conflict_count': len(conflicts),
        'orphan_key_count': len(orphan_keys),
        'hardcoded_count': len([h for h in hardcoded if h['constant']]),
        'not_in_digest_inputs_count': len(not_in_digest_inputs),
        'digest_input_path_count': len(consumed),
        'stale_count': len([r for r in records if r['stale'] is True]),
        'fresh_count': len([r for r in records if r['stale'] is False]),
        'declarer_count': len(declarers),
        'hardcoded_declarer_count': len(
            [d for d in declarers if any(l['constant'] for l in d['literals'])]),
        'reader_count': len(py_readers) + len(sh_readers),
        'peer_read': (peer_payload is not None) if (peer and peer_receipt) else None,
    }

    return {
        'provenance': provenance(),
        'audit': 'restore_drill_audit',
        'root': str(root),
        'home': str(home),
        'now': now,
        'ttl': ttl,
        'receipts': records,
        'focus_values': focus_values,
        'conflicts': conflicts,
        'orphan_keys': orphan_keys,
        'hardcoded': hardcoded,
        'declarers': declarers,
        'readers_ast': py_readers,
        'readers_text': sh_readers,
        'not_in_digest_inputs': not_in_digest_inputs,
        'digest_input_paths': consumed,
        'summary': summary,
    }


def render(data):
    """⇒ 人读的读数（⚠ **不可判不许折成 0**）。"""
    lines = []
    s = data['summary']
    lines.append('恢复演练回执对账（§5.129）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (
        data['provenance'].get('measured_from'),
        data['provenance'].get('machine_id')))
    lines.append('')
    lines.append('【记账方】%d 份（读到 %d 份）' % (s['receipt_total'], s['receipt_read']))
    for record in data['receipts']:
        if not record['read']:
            lines.append('  ⚠ %s（%s）—— ⚠ 读不到' % (record['path'], record['source']))
            continue
        age = record['age_seconds']
        lines.append('  %s（%s）' % (record['path'], record['source']))
        lines.append('     键：%s' % ' · '.join(record['keys'] or []))
        lines.append('     observed_at=%s ｜ %s 秒前 ｜ %s' % (
            record['observed_at'],
            age if age is not None else '⚠ 不可判',
            '⚠ 已超 TTL' if record['stale'] else '在 TTL 内'))
    lines.append('')
    lines.append('【焦点键 `%s` 下的说法】%d 个来源' % (s['focus_key'], s['focus_claim_count']))
    for entry in data['focus_values']:
        lines.append('  · %s' % json.dumps(entry['value'], ensure_ascii=False))
    if data['conflicts']:
        lines.append('  ⚠⚠⚥ **矛盾**')
    else:
        lines.append('  ✅ 一致（或不足两份可比）')
    lines.append('')
    lines.append('【⚠ 只出现在一份里的键】（⚠ 机器上无法与别家对账）')
    for entry in data['orphan_keys']:
        lines.append('  ⚠ %s = %s  ← %s' % (
            entry['key'],
            json.dumps(entry['value'], ensure_ascii=False),
            entry['path']))
    lines.append('')
    lines.append('【⚠ 声明方与硬编码】声明方 %d 个（⚠ 写死的有 %d 个）'
                 % (s['declarer_count'], s['hardcoded_declarer_count']))
    for entry in data['hardcoded']:
        lines.append('  %s %s `%s` = %s（%s）' % (
            entry['module'], entry['kind'], entry['key'],
            json.dumps(entry['literal'], ensure_ascii=False)
            if entry['constant'] else '⚠ 算出来的（不是常量）',
            ' · '.join(entry['targets']) if entry['targets'] else '⚠ 落在哪份回执上不可判'))
    lines.append('')
    lines.append('【谁【提到】它】（⚠ ⚠ 提到 ≠ 读 · Python 侧 AST 权威 · shell 侧文本辅助）')
    for reader in data['readers_ast']:
        lines.append('  ✅ %s（AST）' % reader['module'])
    for reader in data['readers_text']:
        lines.append('  · %s（文本辅助）' % reader['module'])
    lines.append('  ⚠ 仓内 ops 汇总的输入路径：%d 条' % s['digest_input_path_count'])
    for path in data['digest_input_paths']:
        lines.append('     · %s' % path)
    lines.append('  ⚠⚠⚥ **不在【仓内 ops 汇总】输入里的**：%d'
                 % s['not_in_digest_inputs_count'])
    for path in data['not_in_digest_inputs']:
        lines.append('     ⚠ %s' % path)
    lines.append('')
    lines.append('【结论】')
    if s['conflict_count']:
        lines.append('  ⚠⚠⚥ **同一个键名下有 %d 处矛盾**' % s['conflict_count'])
    if s['hardcoded_count']:
        lines.append('  ⚠⚠⚥ **⚠ %d 个「演练状态」的值是【硬编码常量】**' % s['hardcoded_count'])
    if s['hardcoded_declarer_count']:
        lines.append('  ⚠⚠⚥ **⚠ 「%s」这个值在仓里被【写死】在 %d 处**'
                     % (s['focus_key'], s['hardcoded_declarer_count']))
    if s['not_in_digest_inputs_count']:
        lines.append('  ⚠⚠⚥ **⚠ %d 份回执【不在仓内 ops 汇总的输入里】**'
                     '（⚠ ⚠ 这【不等于】「没人看它」—— ⚠ 运行时读取不在这个口径里）'
                     % s['not_in_digest_inputs_count'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='恢复演练回执对账（只读，§5.129）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--home', default=None, help='家目录（可注入）')
    parser.add_argument('--receipt', action='append', default=None,
                        help='本机回执路径（可重复 · 可注入）')
    parser.add_argument('--now', default=None, help='测量时刻（ISO · 可注入）')
    parser.add_argument('--ttl', type=int, default=DEFAULT_TTL, help='TTL 秒')
    parser.add_argument('--focus-key', default=DEFAULT_FOCUS_KEY,
                        help='关注的键名（矛盾与硬编码判定只看它）')
    parser.add_argument('--peer', default=None, help='对端主机名（ssh 别名）')
    parser.add_argument('--peer-receipt', default=None, help='对端机器上的回执路径')
    args = parser.parse_args(argv)

    receipts = args.receipt if args.receipt else None
    data = audit(root=args.root, home=args.home, receipts=receipts,
                 now=args.now, ttl=args.ttl, focus_key=args.focus_key,
                 peer=args.peer, peer_receipt=args.peer_receipt)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())

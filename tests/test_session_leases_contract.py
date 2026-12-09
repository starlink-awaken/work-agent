# -*- coding: utf-8 -*-
"""会话占用租约的合同测试（2026-12-09 治理波次 B3 立项）。

盯三件事：
① 真仓 `config/session-leases.json` 的 schema 与形状（解析不开裂 = 登记面健康）；
② 冲突读数：两个**未过期**租约声明同一路径 ⇒ 报告（供人裁决，不判红、不拦截）；
③ 过期识别：expires_at 已过 ⇒ stale 读数（同样只报告——过期不等于该删，
   那个会话可能只是忘了自清，谁看见谁提醒）。

⚠ 语义边界：本合同是**读数不是锁**——没有进程级强制，占用的执行纪律仍在
AGENTS.md「多会话并发提交纪律」（显式 pathspec / 先看 branch / 不裹别人的活儿）。
⚠ hermetic：冲突与过期判定用字符串/夹具假数据验证；真仓文件只做 schema 校验。
⚠ 零 skip：不写任何 skipUnless 面。
"""
from __future__ import annotations

import datetime as _dt
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEASES_PATH = ROOT / 'config' / 'session-leases.json'
SCHEMA = 'session-leases/v1'
ISO_CUT = len('2026-12-09T23:59:00+08:00')  # 形状自检的长度口径


def load(path: Path):
    data = json.loads(path.read_text(encoding='utf-8'))
    return data


def validate_schema(data):
    """返回错误清单；空 = 健康。**只验形状，不拒绝未知键**（向后兼容）。"""
    errors = []
    if data.get('schema') != SCHEMA:
        errors.append('schema 应为 %s' % SCHEMA)
    leases = data.get('leases')
    if not isinstance(leases, list):
        errors.append('leases 应为数组')
        return errors
    for i, lease in enumerate(leases):
        if not isinstance(lease, dict):
            errors.append('leases[%d] 应为对象' % i)
            continue
        for key in ('session', 'paths', 'started_at', 'expires_at'):
            if key not in lease:
                errors.append('leases[%d] 缺 %s' % (i, key))
        if not isinstance(lease.get('paths'), list) or not lease.get('paths'):
            errors.append('leases[%d].paths 应为非空数组' % i)
    return errors


def active_conflicts(data, now_iso):
    """未过期租约间的同路径占用清单。"""
    conflicts, actives = [], []
    for lease in data.get('leases', []):
        if lease.get('expires_at', '') > now_iso:
            actives.append(lease)
    seen = {}
    for lease in actives:
        for p in lease.get('paths', []):
            if p in seen:
                conflicts.append(
                    {'path': p, 'sessions': [seen[p], lease['session']]})
            else:
                seen[p] = lease['session']
    return conflicts


def stale_leases(data, now_iso):
    return [l.get('session') for l in data.get('leases', [])
            if l.get('expires_at', '') <= now_iso]


class RealFileContract(unittest.TestCase):
    """真仓 config/session-leases.json 的只读形状校验。"""

    def test_real_file_parses_and_is_healthy(self):
        self.assertTrue(LEASES_PATH.is_file(), 'config/session-leases.json 不存在')
        data = load(LEASES_PATH)
        self.assertEqual(validate_schema(data), [],
                         '真仓租约文件形状错误')

    def test_real_file_dates_are_iso_shaped(self):
        data = load(LEASES_PATH)
        for lease in data.get('leases', []):
            self.assertEqual(len(lease['started_at']), ISO_CUT)
            self.assertEqual(len(lease['expires_at']), ISO_CUT)
            _dt.datetime.fromisoformat(lease['started_at'])
            _dt.datetime.fromisoformat(lease['expires_at'])


class SemanticsContract(unittest.TestCase):
    """冲突与过期判定（字符串夹具，hermetic）。"""

    def test_overlapping_active_paths_are_conflicts(self):
        data = {'schema': SCHEMA, 'leases': [
            {'session': 'a', 'paths': ['AGENTS.md'],
             'started_at': '2026-12-09T10:00:00+08:00',
             'expires_at': '2026-12-09T20:00:00+08:00'},
            {'session': 'b', 'paths': ['AGENTS.md', 'docs/X.md'],
             'started_at': '2026-12-09T11:00:00+08:00',
             'expires_at': '2026-12-09T21:00:00+08:00'}]}
        conflicts = active_conflicts(data, '2026-12-09T12:00:00+08:00')
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]['path'], 'AGENTS.md')
        self.assertEqual(sorted(conflicts[0]['sessions']), ['a', 'b'])

    def test_expired_lease_does_not_conflict(self):
        data = {'schema': SCHEMA, 'leases': [
            {'session': 'a', 'paths': ['AGENTS.md'],
             'started_at': '2026-12-09T10:00:00+08:00',
             'expires_at': '2026-12-09T11:00:00+08:00'},
            {'session': 'b', 'paths': ['AGENTS.md'],
             'started_at': '2026-12-09T11:00:00+08:00',
             'expires_at': '2026-12-09T21:00:00+08:00'}]}
        self.assertEqual(
            active_conflicts(data, '2026-12-09T12:00:00+08:00'), [])

    def test_expired_leases_are_reported_as_stale(self):
        data = {'schema': SCHEMA, 'leases': [
            {'session': 'gone', 'paths': ['X.md'],
             'started_at': '2026-12-08T10:00:00+08:00',
             'expires_at': '2026-12-08T23:59:00+08:00'}]}
        self.assertEqual(
            stale_leases(data, '2026-12-09T12:00:00+08:00'), ['gone'])

    def test_disjoint_active_paths_do_not_conflict(self):
        data = {'schema': SCHEMA, 'leases': [
            {'session': 'a', 'paths': ['A.md'],
             'started_at': '2026-12-09T10:00:00+08:00',
             'expires_at': '2026-12-09T20:00:00+08:00'},
            {'session': 'b', 'paths': ['B.md'],
             'started_at': '2026-12-09T10:00:00+08:00',
             'expires_at': '2026-12-09T20:00:00+08:00'}]}
        self.assertEqual(
            active_conflicts(data, '2026-12-09T12:00:00+08:00'), [])

    def test_bad_schema_is_reported_not_crashed(self):
        errors = validate_schema({'schema': 'other', 'leases': 'nope'})
        self.assertEqual(len(errors), 2)

    def test_unknown_keys_are_allowed_for_backward_compat(self):
        errors = validate_schema(
            {'schema': SCHEMA, 'leases': [
                {'session': 'a', 'paths': ['X'], 'started_at': 's',
                 'expires_at': 'e', 'future_field': 1}]})
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()

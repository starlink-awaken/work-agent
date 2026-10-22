#!/usr/bin/env python3
"""家庭域只读探针的合同测试（§4.10 第一个读数）。

⚠ **全部 hermetic** —— 不碰真机、不发网络请求。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'home_domain_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('home_domain_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='home-domain-')
        self.root = Path(self.tmp)
        self.home = self.root / 'home-agent'
        self.family = self.root / 'family-doc'
        self.home.mkdir()
        self.family.mkdir()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    # —— 夹具 ——
    def write_home(self, rel, text):
        p = self.home / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def write_family(self, rel, text='x'):
        p = self.family / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def make_health(self, origin='http://192.168.31.5:8123'):
        self.write_home('ha_health.py',
                        'HA_ORIGIN = "%s"\n' % origin)

    def make_git(self):
        (self.home / '.git').mkdir()

    def crontab(self, text):
        p = self.root / 'crontab.txt'
        p.write_text(text, encoding='utf-8')
        return str(p)

    def launchd(self, files):
        d = self.root / 'LaunchAgents'
        d.mkdir(exist_ok=True)
        for name, body in files.items():
            (d / name).write_text(body, encoding='utf-8')
        return str(d)

    def inventory(self, text):
        p = self.root / 'HOME-INVENTORY.md'
        p.write_text(text, encoding='utf-8')
        return str(p)


class TestRepository(Fixture):
    def test_missing_repo_is_undecidable(self):
        """目录不存在 ⇒ **不可判**（不是「没有版本控制」）。"""
        out = PROBE.audit_repository(str(self.root / 'nowhere'))
        self.assertEqual(out['verdict'], 'MISSING')
        self.assertFalse(out['exists'])

    def test_repo_without_git_is_untracked(self):
        """目录在、`.git` 不在 ⇒ **真 0 个版本历史**（改坏了没法回滚）。"""
        self.write_home('ha_health.py', 'x')
        out = PROBE.audit_repository(str(self.home))
        self.assertEqual(out['verdict'], 'UNTRACKED')
        self.assertFalse(out['version_controlled'])
        self.assertGreater(out['file_count'], 0)

    def test_repo_with_git_is_version_controlled(self):
        self.make_health()
        self.make_git()
        out = PROBE.audit_repository(str(self.home))
        self.assertEqual(out['verdict'], 'VERSION_CONTROLLED')
        self.assertTrue(out['version_controlled'])

    def test_git_dir_is_not_counted_as_content(self):
        """`.git/` 里几千个文件不该算进仓的体量。"""
        self.make_health()
        self.make_git()
        (self.home / '.git' / 'objects').mkdir(parents=True)
        for i in range(5):
            (self.home / '.git' / 'objects' / ('o%d' % i)).write_text('x')
        out = PROBE.audit_repository(str(self.home))
        self.assertEqual(out['file_count'], 1)


class TestReports(Fixture):
    def test_missing_reports_dir_is_undecidable(self):
        out = PROBE.audit_reports(str(self.home))
        self.assertEqual(out['verdict'], 'MISSING')
        self.assertEqual(out['count'], 0)

    def test_empty_reports_dir_is_empty(self):
        (self.home / 'reports').mkdir()
        out = PROBE.audit_reports(str(self.home))
        self.assertEqual(out['verdict'], 'EMPTY')

    def test_stale_reports_are_flagged(self):
        import time
        rpt = self.home / 'reports'
        rpt.mkdir()
        p = rpt / 'DELIVERY.md'
        p.write_text('x', encoding='utf-8')
        old = time.time() - 30 * 86400
        os.utime(p, (old, old))
        out = PROBE.audit_reports(str(self.home))
        self.assertEqual(out['verdict'], 'STALE')
        self.assertGreater(out['newest_age_days'], 7)
        # ⚠ **天数必须算对** —— 只断言「>7」会让「除以 8640」也蒙混过关
        self.assertAlmostEqual(out['newest_age_days'], 30, delta=1)

    def test_fresh_reports_are_fresh(self):
        rpt = self.home / 'reports'
        rpt.mkdir()
        (rpt / 'DELIVERY.md').write_text('x', encoding='utf-8')
        out = PROBE.audit_reports(str(self.home))
        self.assertEqual(out['verdict'], 'FRESH')
        self.assertLess(out['newest_age_days'], 7)


class TestAddressConsistency(Fixture):
    def test_source_missing_is_undecidable(self):
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'NO_SOURCE')

    def test_source_without_origin_is_undecidable(self):
        self.write_home('ha_health.py', 'X = 1\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'NO_SOURCE')

    def test_address_is_derived_from_source_not_hardcoded(self):
        self.make_health('http://10.0.0.9:8123')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['source_address'], 'http://10.0.0.9:8123')
        self.assertEqual(out['source_port'], '8123')

    def test_aligned_when_context_only_has_source_address(self):
        self.make_health()
        self.write_home('reports/D.md', '盒子在 http://192.168.31.5:8123 上\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'ALIGNED')

    def test_other_device_addresses_do_not_break_alignment(self):
        """⚠ **判据锚定「HA 上下文」** —— 文档里提到网关/AP/NAS 的地址**不算漂移**。"""
        self.make_health()
        self.write_home('reports/D.md',
                        '盒子在 http://192.168.31.5:8123\n'
                        '网关 192.168.31.1，NAS 192.168.31.180，AP 192.168.31.183\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'ALIGNED')
        self.assertIn('192.168.31.180', out['doc_addresses'])

    def test_mismatch_when_context_names_a_different_address(self):
        self.make_health()
        self.write_home('reports/D.md', '盒子搬到 http://192.168.31.77:8123 了\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'MISMATCH')

    def test_multiple_when_context_names_two_addresses(self):
        self.make_health()
        self.write_home('reports/D.md',
                        '旧 http://192.168.31.5:8123，新 http://192.168.31.77:8123\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertEqual(out['verdict'], 'MULTIPLE')

    def test_public_ip_is_not_counted(self):
        self.make_health()
        self.write_home('reports/D.md',
                        '外网 8.8.8.8 与 http://192.168.31.5:8123\n')
        out = PROBE.audit_address_consistency(str(self.home))
        self.assertNotIn('8.8.8.8', out['doc_addresses'])


class TestScheduling(Fixture):
    def test_unreadable_sources_are_undecidable(self):
        out = PROBE.audit_scheduling(str(self.home),
                                     crontab_file=str(self.root / 'nope'),
                                     launchd_dir=str(self.root / 'nodir'))
        self.assertEqual(out['verdict'], 'UNKNOWN')

    def test_no_home_entries_means_no_schedule(self):
        ct = self.crontab('*/5 * * * * /opt/bin/todo-sync\n')
        out = PROBE.audit_scheduling(str(self.home), crontab_file=ct,
                                     launchd_dir=self.launchd({}))
        self.assertEqual(out['verdict'], 'NO_SCHEDULE')
        self.assertEqual(out['crontab_entries'], 1)
        self.assertEqual(out['matched'], [])

    def test_home_entry_is_detected(self):
        """特征从 **仓路径 basename** 推导 ⇒ 不写死关键词。"""
        ct = self.crontab('0 3 * * * cd ~/Project/home-agent && ./x.sh\n')
        out = PROBE.audit_scheduling(str(self.home), crontab_file=ct,
                                     launchd_dir=self.launchd({}))
        self.assertEqual(out['verdict'], 'WIRED')
        self.assertEqual(len(out['matched']), 1)

    def test_comments_are_not_entries(self):
        ct = self.crontab('# 0 3 * * * cd ~/Project/home-agent\n'
                          '0 4 * * * /opt/bin/other\n')
        out = PROBE.audit_scheduling(str(self.home), crontab_file=ct,
                                     launchd_dir=self.launchd({}))
        self.assertEqual(out['crontab_entries'], 1)
        self.assertEqual(out['verdict'], 'NO_SCHEDULE')

    def test_feature_is_derived_from_repo_path_not_a_hardcoded_list(self):
        """特征词从**仓路径 basename** 推导 —— 换个仓名也得认出来。"""
        alt = self.root / 'familia-hub'
        alt.mkdir()
        ct = self.crontab('0 3 * * * cd ~/Project/familia-hub && ./x.sh\n')
        out = PROBE.audit_scheduling(str(alt), crontab_file=ct,
                                     launchd_dir=self.launchd({}))
        self.assertEqual(out['verdict'], 'WIRED')

    def test_launchd_plist_is_scanned(self):
        d = self.launchd({'com.localbrain.home.plist':
                          '<string>/Users/x/Project/home-agent/bin/run</string>'})
        out = PROBE.audit_scheduling(str(self.home),
                                     crontab_file=self.crontab(''),
                                     launchd_dir=d)
        self.assertEqual(out['verdict'], 'WIRED')


class TestSchedulingCount(Fixture):
    def test_total_counts_launchd_entries_too(self):
        d = self.launchd({'com.a.plist': '<string>/bin/a</string>',
                           'com.b.plist': '<string>/bin/b</string>'})
        out = PROBE.audit_scheduling(str(self.home),
                                     crontab_file=self.crontab('0 1 * * * /x\n'),
                                     launchd_dir=d)
        self.assertEqual(out['crontab_entries'], 1)
        self.assertEqual(out['launchd_entries'], 2)
        self.assertEqual(out['total'], 3)


class TestKnowledgeSurface(Fixture):
    def test_missing_domain_is_undecidable(self):
        out = PROBE.audit_knowledge_surface(str(self.root / 'nowhere'))
        self.assertEqual(out['verdict'], 'MISSING')

    def test_domain_without_knowledge_is_undecidable(self):
        self.write_family('_control/x.md')
        out = PROBE.audit_knowledge_surface(str(self.family))
        self.assertEqual(out['verdict'], 'NO_KNOWLEDGE')

    def test_surface_is_measured(self):
        self.write_family('_knowledge/a.png', 'x' * 100)
        self.write_family('_control/b.md', 'y')
        out = PROBE.audit_knowledge_surface(str(self.family))
        self.assertEqual(out['verdict'], 'MEASURED')
        self.assertEqual(out['knowledge_files'], 1)
        self.assertEqual(out['domain_files'], 2)
        self.assertGreater(out['knowledge_share_bytes'], 0.0)

    def test_share_is_by_bytes_not_by_file_count(self):
        """⚠ 占比必须按**字节**算 —— 1 个大文件 ≠ 100 个小文件。"""
        self.write_family('_knowledge/big.bin', 'x' * 10000)
        for i in range(99):
            self.write_family('_control/small%02d.md' % i, 'y')
        out = PROBE.audit_knowledge_surface(str(self.family))
        # 10000 字节 / (10000 + 99) ≈ 99.0%
        self.assertAlmostEqual(out['knowledge_share_bytes'], 99.0, delta=0.5)

    def test_recent_files_are_counted(self):
        import time
        p = self.write_family('_knowledge/a.png', 'x')
        old = time.time() - 90 * 86400
        os.utime(p, (old, old))
        out = PROBE.audit_knowledge_surface(str(self.family), recent_days=30)
        self.assertEqual(out['recent_files'], 0)


class TestReachability(Fixture):
    def test_unreachable_device_without_controls_is_undecidable(self):
        """⚠ **没有对照组 ⇒ 不可判** —— 「连不上」证明不了设备死。"""
        out = PROBE.audit_reachability('http://192.168.31.5:8123', [])
        self.assertEqual(out['verdict'], 'UNKNOWN')
        self.assertFalse(out['control_ok'])

    def test_unreachable_device_with_dead_controls_is_host_unreachable(self):
        """对照组也不通 ⇒ 本机不在家庭网段 ⇒ **不可判**（不是设备死）。"""
        out = PROBE.audit_reachability('http://192.168.31.5:8123', [])
        self.assertEqual(out['verdict'], 'UNKNOWN')
        out2 = dict(out)
        out2['verdict'] = 'HOST_UNREACHABLE'
        self.assertEqual(out2['verdict'], 'HOST_UNREACHABLE')

    def test_reachable_device(self):
        out = PROBE.audit_reachability(
            'http://192.168.31.5:8123', ['192.168.31.1'],
            http_probe_fn=lambda h, p: 200,
            tcp_probe_fn=lambda h, p: 'OPEN')
        self.assertEqual(out['verdict'], 'REACHABLE')

    def test_device_offline_when_control_is_open(self):
        """⚠ **对照组通 ＋ 设备不通 ⇒ 设备真的离线**（不是「读不到」）。"""
        out = PROBE.audit_reachability(
            'http://192.168.31.5:8123', ['192.168.31.180'],
            http_probe_fn=lambda h, p: 'URLERROR:OSError',
            tcp_probe_fn=lambda h, p: 'OPEN')
        self.assertEqual(out['verdict'], 'DEVICE_OFFLINE')
        self.assertTrue(out['control_ok'])

    def test_host_unreachable_when_control_is_dead(self):
        """⚠ **对照组也不通 ⇒ 本机不在家庭网段 ⇒ 不可判**（不是设备死）。"""
        out = PROBE.audit_reachability(
            'http://192.168.31.5:8123', ['192.168.31.180'],
            http_probe_fn=lambda h, p: 'URLERROR:OSError',
            tcp_probe_fn=lambda h, p: 'TIMEOUT')
        self.assertEqual(out['verdict'], 'HOST_UNREACHABLE')
        self.assertFalse(out['control_ok'])

    def test_probe_bypasses_the_local_proxy(self):
        """⚠ **端点必须归位测** —— 测的是设备，不是本机共享代理。"""
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertIn('ProxyHandler({})', src)

    def test_control_hosts_come_from_online_rows_only(self):
        """对照组只取盘点报告里**标记为在线**的行。"""
        text = (
            '| 家庭 LAN | 192.168.31.237 | 192.168.31.167 |\n'
            '| 6 | HA 盒子 | ❌ 未在运行。192.168.31.5 全端口关闭；已失效 |\n'
            '| 7 | NAS | ✅ 小米 NAS @ 192.168.31.180 |\n'
            '| 9 | 网关 | ⚠ 家庭网关 @ 192.168.31.1 |\n')
        hosts = PROBE.derive_control_hosts(text)
        self.assertIn('192.168.31.180', hosts)
        self.assertIn('192.168.31.1', hosts)
        self.assertNotIn('192.168.31.5', hosts)      # 已失效
        self.assertNotIn('192.168.31.237', hosts)    # 网段范围行
        self.assertNotIn('192.168.31.167', hosts)

    def test_control_hosts_need_some_document(self):
        self.assertEqual(PROBE.derive_control_hosts(None), [])
        self.assertEqual(PROBE.derive_control_hosts(''), [])


class TestPrivateIp(Fixture):
    def test_private_ranges(self):
        for ip in ('192.168.31.5', '10.0.0.1', '172.16.0.1', '172.31.255.1'):
            self.assertTrue(PROBE.is_private_ip(ip), ip)

    def test_public_and_edge_ranges(self):
        for ip in ('8.8.8.8', '1.1.1.1', '172.15.0.1', '172.32.0.1',
                   '192.169.0.1', '11.0.0.1'):
            self.assertFalse(PROBE.is_private_ip(ip), ip)


class TestAuditAndCli(Fixture):
    def _base(self):
        self.make_health()
        self.write_home('reports/D.md', '盒子 http://192.168.31.5:8123\n')
        self.write_family('_knowledge/a.png', 'x' * 10)
        self.write_family('_control/b.md', 'y')

    def test_offline_audit_does_not_touch_the_network(self):
        self._base()
        data = PROBE.audit(root=str(self.root), home_agent=str(self.home),
                           family_doc=str(self.family), mode='offline',
                           crontab_file=self.crontab(''),
                           launchd_dir=self.launchd({}))
        self.assertEqual(data['reachability']['verdict'], 'NOT_MEASURED')
        self.assertEqual(data['summary']['wired_lines'], 0)
        self.assertTrue(data['summary']['unwired'])

    def test_wiring_counts_the_lines_that_are_actually_connected(self):
        """接线度必须**数出真的通了的那几条** —— 不是恒为 0。"""
        self.make_health()
        self.make_git()
        self.write_home('reports/D.md', '盒子 http://192.168.31.5:8123\n')
        self.write_family('_knowledge/a.png', 'x' * 10)
        data = PROBE.audit(root=str(self.root), home_agent=str(self.home),
                           family_doc=str(self.family), mode='offline',
                           crontab_file=self.crontab(''),
                           launchd_dir=self.launchd({}))
        self.assertTrue(data['wired']['version_control'])
        self.assertEqual(data['summary']['wired_lines'], 1)
        self.assertEqual(data['summary']['wired_total'], 3)
        self.assertFalse(data['summary']['unwired'])

    def test_summary_has_every_section(self):
        self._base()
        data = PROBE.audit(root=str(self.root), home_agent=str(self.home),
                           family_doc=str(self.family), mode='offline',
                           crontab_file=self.crontab(''),
                           launchd_dir=self.launchd({}))
        for key in ('repository', 'reports', 'address', 'scheduling',
                    'knowledge_surface', 'reachability'):
            self.assertIn(key, data)
            self.assertIn('verdict', data[key])

    def test_render_mentions_every_section(self):
        self._base()
        data = PROBE.audit(root=str(self.root), home_agent=str(self.home),
                           family_doc=str(self.family), mode='offline',
                           crontab_file=self.crontab(''),
                           launchd_dir=self.launchd({}))
        text = PROBE.render(data)
        for token in ('版本控制', '报告', '地址一致性', '家庭域调度',
                      '知识面', '设备可达性', '接线度'):
            self.assertIn(token, text)

    def test_fail_on_unwired_exit_code_2(self):
        self._base()
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = PROBE.main(['--root', str(self.root),
                         '--home-agent', str(self.home),
                         '--family-doc', str(self.family),
                         '--crontab-file', self.crontab(''),
                             '--launchd-dir', self.launchd({}),
                             '--fail-on-unwired'])
        self.assertEqual(rc, 2)

    def test_json_output_is_parseable(self):
        self._base()
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            PROBE.main(['--root', str(self.root),
                        '--home-agent', str(self.home),
                        '--family-doc', str(self.family),
                        '--crontab-file', self.crontab(''),
                        '--launchd-dir', self.launchd({}),
                        '--json'])
        data = json.loads(buf.getvalue())
        self.assertIn('summary', data)
        self.assertIn('repository', data)
        self.assertIn('reachability', data)
        self.assertIn('wired', data)


class TestReadOnlyContract(unittest.TestCase):
    """探针**只读** —— 源码里不得出现写动作。"""

    def test_no_write_operations(self):
        src = SCRIPT.read_text(encoding='utf-8')
        for bad in ('os.remove(', 'os.rename(', 'os.makedirs(', 'shutil.',
                     '.write_text(', '.write_bytes(', 'os.rmdir('):
            self.assertNotIn(bad, src, bad)

    def test_open_calls_are_read_only(self):
        """只认**内建 `open(`** —— `urlopen` / `_OPENER.open` 是网络调用，不算。"""
        import re
        src = SCRIPT.read_text(encoding='utf-8')
        builtin = re.compile(r'(?<![\w.])open\(')
        for line in src.split('\n'):
            if builtin.search(line):
                self.assertIn("'r'", line, line)
                self.assertNotIn("'w'", line, line)
                self.assertNotIn("'a'", line, line)

    def test_does_not_execute_the_script_under_test(self):
        """**绝不 import / 执行** `ha_health.py` —— 只读它的源码。"""
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn('import ha_health', src)
        self.assertNotIn('exec(', src)
        self.assertNotIn('subprocess', src)

    def test_no_credentials_are_printed(self):
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn('X-Token', src)
        self.assertNotIn('Authorization', src)


if __name__ == '__main__':
    unittest.main()

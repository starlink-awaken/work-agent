"""本机运行态快照体检的合同测试（§5.163）。

⚠⚠⚥ **主题**（§5.162 之后的实测）——
⚠ **「快照必腐」**：⚠ 文档正文里放运行态数字 ⇒ ⇒ **那个数一定会腐**
⇒ ⇒ ⚠ §5.162 订正完 **18 分钟**就被装了个新 LaunchAgent（⚠ `com.fleetops.magpie-audit`）
⇒ ⇒ ⚠ **所以数字只能放册子**（⚠ `config/runtime-snapshot.json`）⇒ ⇒ ⚠ **正文只留指针**
⇒ ⇒ 而**册子里的数**仍会腐 ⇒ ⇒ ⚠ **由体检报漂**（⚠ 只产读数 · 不判红）

⚠⚠⚥⚠▣ **三条纪律**（⚠ 本测试逐条钉住）——
① **机器相对**（⚠ 本册的数属于一台机器 ⇒ ⇒ **不许跨机对账** ⇒ ⇒ **对不上机器 ⇒ ⇒ 不可判**）
② **不可判不许折成「没坏」**（⚠ 声明缺字段 / 实测读不到 ⇒ ⇒ **UNJUDGEABLE**）
③ **可达性不许判漂**（⚠ SSH 是瞬时的 ⇒ ⇒ **只出读数**）
"""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'runtime_snapshot_audit.py'
REGISTRY = ROOT / 'config' / 'runtime-snapshot.json'
AGENTS = ROOT / 'AGENTS.md'


def load_module():
    spec = importlib.util.spec_from_file_location('runtime_snapshot_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


def _write_fake_registry(root, node):
    """⚠ **夹具自带假册子**（⚠ 不读真仓 ⇒ ⇒ **不依赖「本机是谁」**）。"""
    registry = {
        'schemaVersion': 1,
        'self_check_command': 'true',
        'caliber': {'launchagents': '*.plist', 'crontab': '非注释非空行'},
        'machines': {node: {
            'measured_from': '2026-10-31T12:00:00Z',
            'launchagents': {'total': 1, 'com_local_count': 1,
                             'com_local_names': ['com.local.a'],
                             'com_fleetops_count': 0},
            'crontab': {'total': 0, 'to_workspace': 0, 'to_local_bin': 0,
                        'to_work_agent_repo': 0, 'other': 0},
            'ssh': {'reachable': ['peer-a'], 'unreachable': ['peer-b']},
        }},
    }
    config = Path(root) / 'config'
    config.mkdir(parents=True, exist_ok=True)
    (config / 'runtime-snapshot.json').write_text(
        json.dumps(registry), encoding='utf-8')
    return registry

#: ⚠ **AGENTS.md 里凡是讲【运行态事实】的行 ⇒ ⇒ 必须指向快照册**（⚠ 形状不变式）
RUNTIME_SUBJECT_MARKERS = (
    '已安装 LaunchAgent 总数',
    'crontab 条目',
    '可连 SSH 别名',
    '本机调度是',
)


class RegistryShapeContract(unittest.TestCase):
    """⚠ **快照册本身的形状**（⚠ 不读机器 ⇒ ⇒ hermetic）。"""

    def test_the_registry_file_exists_and_parses(self):
        data = json.loads(REGISTRY.read_text(encoding='utf-8'))
        self.assertIsInstance(data, dict)
        self.assertEqual(data.get('schemaVersion'), 1)

    def test_every_machine_entry_carries_a_measured_from(self):
        data = json.loads(REGISTRY.read_text(encoding='utf-8'))
        for node, entry in (data.get('machines') or {}).items():
            self.assertTrue(entry.get('measured_from'),
                            '%s 这一份没有测量时刻' % node)

    def test_the_registry_declares_more_than_one_machine(self):
        """⚠ **机器相对** ⇒ ⇒ 册子里必须**不止一台机**（⚠ 否则「跨机对账」的错没人挡）。"""
        data = json.loads(REGISTRY.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(data.get('machines') or {}), 2)

    def test_the_registry_carries_the_self_check_command(self):
        data = json.loads(REGISTRY.read_text(encoding='utf-8'))
        self.assertTrue(data.get('self_check_command'))

    def test_the_registry_says_which_layer_it_counts(self):
        """⚠ **口径必须写在册子里**（⚠ 数字本身没错，错的是没说是哪一层）。

        ⚠⚠⚥ **实测撞上的**：⚠ **MBP 上「已安装 LaunchAgent」= 83**（`*.plist`）
        ⚠ **≠ 87**（⚠ 目录条目数）⇒ ⇒ ⚠ **不写口径 ⇒ 下一个人还会写 87**
        """
        data = json.loads(REGISTRY.read_text(encoding='utf-8'))
        caliber = data.get('caliber') or {}
        self.assertTrue(caliber.get('launchagents'),
                        '⚠ 册子没写「LaunchAgent 判的是哪一层」')
        self.assertTrue(caliber.get('crontab'),
                        '⚠ 册子没写「crontab 判的是哪一层」')


class ResolutionContract(unittest.TestCase):
    """⚠ **解析顺序与机器归属**。"""

    def test_a_missing_registry_is_reported_as_unreadable(self):
        """⚠ 读不到 ⇒ ⇒ 返回 `None` ＋ 错误 ⇒ ⇒ **不许折成空册子**。"""
        reg, err = AUDIT.load_registry(root='/nonexistent-root-xyz')
        self.assertIsNone(reg)
        self.assertTrue(err)

    def test_a_machine_that_is_not_in_the_registry_is_unjudgeable(self):
        """⚠ **对不上机器 ⇒ ⇒ 不可判**（⚠ 不是「没坏」）。"""
        reg = {'machines': {'Mac-mini': {}}}
        self.assertIsNone(AUDIT.machine_entry(reg, 'some-other-box'))

    def test_the_machine_entry_is_picked_by_node(self):
        reg = {'machines': {'Mac-mini': {'a': 1}, 'mbp': {'a': 2}}}
        self.assertEqual(AUDIT.machine_entry(reg, 'mbp')['a'], 2)

    def test_an_unreadable_registry_makes_the_whole_audit_unjudgeable(self):
        result = AUDIT.audit(root='/nonexistent-root-xyz', launch_dir=None,
                             crontab_lines=None, with_ssh=False)
        self.assertEqual(result['verdict'], AUDIT.UNJUDGEABLE)
        self.assertTrue(result['errors'])


class MeasureContract(unittest.TestCase):
    """⚠ **实物测量**（⚠ 用夹具 ⇒ ⇒ 不读真机）。"""

    def test_launchagents_are_counted_by_prefix(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('com.local.a', 'com.local.b', 'com.fleetops.cycle',
                         'other.thing'):
                (Path(tmp) / (name + '.plist')).write_text('x', encoding='utf-8')
            got = AUDIT.measure_launchagents(tmp)
        self.assertEqual(got['total'], 4)
        self.assertEqual(got['com_local_count'], 2)
        self.assertEqual(got['com_local_names'], ['com.local.a', 'com.local.b'])
        self.assertEqual(got['com_fleetops_count'], 1)

    def test_directories_and_backups_are_not_counted_as_installed_agents(self):
        """⚠ **口径只认 `*.plist`**（⚠ 目录条目数 ≠ 已安装数）。

        ⚠⚠⚥ **这不是洁癖**（⚠ 是实测撞上的）——
        ⚠ **MBP 上 `~/Library/LaunchAgents/` 里有 `archived/`（**19** 个）＋ `disabled/`（**8** 个）
        两个目录 ＋ 两个备份文件** ⇒ ⇒ **目录条目数 87 ≠ 已安装数 83**
        ⇒ ⇒ ⚠ **§5.162 记的「87」量的是另一层** ⇒ ⇒ **口径必须钉死**
        """
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('com.local.a', 'other.thing'):
                (Path(tmp) / (name + '.plist')).write_text('x', encoding='utf-8')
            (Path(tmp) / 'archived').mkdir()
            (Path(tmp) / 'disabled').mkdir()
            (Path(tmp) / 'com.local.b.plist.bak-20261028T1745').write_text(
                'x', encoding='utf-8')
            got = AUDIT.measure_launchagents(tmp)
        self.assertEqual(got['total'], 2)
        self.assertEqual(got['com_local_count'], 1)

    def test_crontab_lines_are_bucketed(self):
        lines = [
            '0 9 * * * /Users/x/Workspace/bin/a.py',
            '0 9 * * * /Users/x/.local/bin/b.sh',
            '0 9 * * * /Users/x/Project/work-agent/scripts/c.py',
            '0 9 * * * /usr/bin/true',
        ]
        got = AUDIT.measure_crontab(lines)
        self.assertEqual(got['total'], 4)
        self.assertEqual(got['to_workspace'], 1)
        self.assertEqual(got['to_local_bin'], 1)
        self.assertEqual(got['to_work_agent_repo'], 1)
        self.assertEqual(got['other'], 1)

    def test_comment_and_blank_lines_are_not_counted(self):
        lines = AUDIT.read_crontab_lines(
            runner=lambda: '# comment\n\n0 9 * * * /x/y.sh\n')
        self.assertEqual(lines, ['0 9 * * * /x/y.sh'])


class VerdictContract(unittest.TestCase):
    """⚠ **四态不许折**（⚠ INTACT / DRIFT / UNJUDGEABLE）。"""

    def test_a_matching_value_is_intact(self):
        row = AUDIT._row('f', 3, 3)
        self.assertEqual(row['state'], AUDIT.INTACT)

    def test_a_different_value_is_drift(self):
        row = AUDIT._row('f', 3, 4)
        self.assertEqual(row['state'], AUDIT.DRIFT)

    def test_a_missing_declared_value_is_unjudgeable_not_intact(self):
        """⚠ **声明缺字段 ⇒ ⇒ 不可判**（⚠ 不许折成「没坏」）。"""
        self.assertEqual(AUDIT._row('f', None, 4)['state'], AUDIT.UNJUDGEABLE)

    def test_a_missing_measured_value_is_unjudgeable_not_drift(self):
        """⚠ **实测读不到 ⇒ ⇒ 不可判**（⚠ 不许折成「漂了」）。"""
        self.assertEqual(AUDIT._row('f', 3, None)['state'], AUDIT.UNJUDGEABLE)

    def test_the_overall_verdict_is_drift_when_any_row_drifted(self):
        rows = [AUDIT._row('a', 1, 1), AUDIT._row('b', 1, 2)]
        self.assertEqual(AUDIT.verdict_of(rows), AUDIT.DRIFT)

    def test_the_overall_verdict_falls_back_to_unjudgeable(self):
        rows = [AUDIT._row('a', 1, 1), AUDIT._row('b', None, 2)]
        self.assertEqual(AUDIT.verdict_of(rows), AUDIT.UNJUDGEABLE)

    def test_no_rows_means_unjudgeable_not_intact(self):
        self.assertEqual(AUDIT.verdict_of([]), AUDIT.UNJUDGEABLE)


class NameSetContract(unittest.TestCase):
    """⚠ **名录也要对**（⚠ 数量对、名字对不上也是漂）。"""

    def test_the_same_set_in_another_order_is_intact(self):
        rows = AUDIT.compare_launchagents(
            {'com_local_names': ['b', 'a']}, {'com_local_names': ['a', 'b']})
        self.assertEqual(rows[-1]['state'], AUDIT.INTACT)

    def test_a_different_set_is_drift(self):
        rows = AUDIT.compare_launchagents(
            {'com_local_names': ['a']}, {'com_local_names': ['a', 'b']})
        self.assertEqual(rows[-1]['state'], AUDIT.DRIFT)

    def test_a_one_sided_name_list_is_unjudgeable(self):
        rows = AUDIT.compare_launchagents({'com_local_names': ['a']},
                                          {'com_local_names': None})
        self.assertEqual(rows[-1]['state'], AUDIT.UNJUDGEABLE)


class SshIsNeverJudgedContract(unittest.TestCase):
    """⚠ **可达性不许判漂**（⚠ 瞬时量）。"""

    def test_the_ssh_reading_is_a_reading_not_a_row(self):
        """⚠ SSH 那一族**不进 rows** ⇒ ⇒ 不参与裁决。

        ⚠⚠⚥⚠▣ **⚠⚠⚥ 这条测试被 CI 抓到过一次**（⚠ §5.163）——
        ⚠ 原来它 `audit(root=真仓)` ⇒ ⇒ **机器归属靠 `provenance()` 猜「本机是谁」**
        ⇒ ⇒ **mini 绿（⚠ `Mac-mini` 在册子里）＋ MBP 绿（⚠ `mbp` 在册子里）**
        ⇒ ⇒ **CI 上本机是 runner、不在册子里 ⇒ ⇒ 直接炸**
        ⇒ ⇒ ⚠ **判据不许拿「本机是谁」当隐含前提** ⇒ ⇒ 改成自带夹具 ＋ 显式传 `node`
        """
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            _write_fake_registry(tmp, 'fake-node')
            result = AUDIT.audit(root=tmp, launch_dir=None, crontab_lines=[],
                                 ssh_runner=lambda a: False, with_ssh=True,
                                 node='fake-node')
        self.assertIn('ssh', result.get('readings') or {})
        self.assertFalse([r for r in (result.get('rows') or [])
                          if r['field'].startswith('ssh')])

    def test_the_audit_follows_the_given_node_not_the_host(self):
        """⚠ **机器归属由入参决定**（⚠ 不看「本机是谁」⇒ ⇒ 三台机行为一致）。"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            _write_fake_registry(tmp, 'fake-node')
            hit = AUDIT.audit(root=tmp, launch_dir=None, crontab_lines=[],
                              with_ssh=False, node='fake-node')
            miss = AUDIT.audit(root=tmp, launch_dir=None, crontab_lines=[],
                               with_ssh=False, node='a-different-box')
        self.assertEqual(hit['machine_node'], 'fake-node')
        self.assertEqual(hit['errors'], [],
                         '⚠ 给了册子里有的那一份 ⇒ ⇒ 不该报「不在册子里」')
        self.assertEqual(miss['verdict'], AUDIT.UNJUDGEABLE)
        self.assertTrue(miss['errors'])

    def test_a_failed_probe_is_not_reported_as_unreachable(self):
        """⚠ **探测失败 ⇒ ⇒ 不可判**（⚠ 不许折成「不可达」⇒ ⇒ 那是「读不到」）。"""
        def runner(alias):
            if alias == 'boom':
                raise RuntimeError('探测失败')
            return alias == 'ok'

        reading = AUDIT.measure_ssh(['ok', 'down', 'boom'], runner=runner)
        self.assertEqual(reading['reachable'], ['ok'])
        self.assertEqual(reading['unreachable'], ['down'])
        self.assertEqual(reading['unreadable'], ['boom'])


class AgentsMdShapeContract(unittest.TestCase):
    """⚠ **形状不变式**：⚠ **AGENTS.md 讲运行态事实 ⇒ ⇒ 必须指向快照册**。"""

    def test_every_runtime_fact_line_points_at_the_registry(self):
        text = AGENTS.read_text(encoding='utf-8')
        offenders = []
        for i, line in enumerate(text.split('\n'), 1):
            if any(m in line for m in RUNTIME_SUBJECT_MARKERS):
                if '快照册' not in line:
                    offenders.append(i)
        self.assertEqual(offenders, [],
                         '第 %s 行讲了运行态事实却没指向快照册' % offenders)

    def test_the_agents_md_points_at_the_registry_path(self):
        text = AGENTS.read_text(encoding='utf-8')
        self.assertIn('config/runtime-snapshot.json', text)


if __name__ == '__main__':
    unittest.main()

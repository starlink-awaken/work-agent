"""**知识域变更对账**的合同测试（§5.165 · USER-ACTIONS #117）。

⚠⚠⚥⚠▣ **主题**（⚠ #116 / #117 那个洞）——
⚠ 知识域的存量变动**没有账** ⇒ ⇒ ⚠ §5.159 实测两次作业改了 `~/Documents/@工作文档`
⇒ ⇒ ⚠ **omostation 事件账本 0 行** ⇒ ⇒ ⚠ 那些改动一笔都没进账
⇒ ⇒ ⚠ **没有账 ⇒ 任何「变了」都只能靠【快照 / 时间戳 / 目录 mtime】反推**
⇒ ⇒ ⚠ 本测试钉住那个「逐文件可对账的清单」的**形状**

⚠⚠⚥⚠▣ **六条纪律**（⚠ 本测试逐条钉住）——
① ⚠ **四态不许折**（`COMPARED` / `BASELINE_WRITTEN` / `UNJUDGEABLE` / `DEGRADED`）
② ⚠ **「第一次」不许折成「对上了」**（⚠ 没有上一次时 `COMPARED` 是一句**假话**）
③ ⚠ **「读不到」不许折成「没变」**（⚠ 读不到 ⇒ ⇒ 不可判 ⇒ ⇒ 不许报 0 变化）
④ ⚠ **嵌套域不许被数两遍**（⚠ 单位域 5 个里有 4 个**嵌在** `work-docs` 里面）
⑤ ⚠ **基线落在仓外**（⚠ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
⑥ ⚠ **退出码不承载「红不红」**（⚠ 只产读数）

⚠ **hermetic**：⚠ 夹具自带**假注册表 ＋ 假域目录 ＋ 假账本** ⇒ ⇒
⚠ **不读真仓、不读真机器** ⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'documents_change_audit.py'
AGENTS = ROOT / 'AGENTS.md'


def load_module():
    spec = importlib.util.spec_from_file_location('documents_change_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


#: ⚠ **假注册表**（⚠ 四个域 ⇒ ⇒ 四种分级各一个 ⇒ ⇒ 「取错了」会被看见）
FAKE_REGISTRY = """apiVersion: l4/v1
kind: DomainRegistry
id: fake-domains
display_name: Fake
status: active
path_base: registry_file_parent
manifests:
  - id: work-docs
    path: ../../@工作文档/DOMAIN.yaml
  - id: work-weijian
    path: ../../@工作文档/卫健委/DOMAIN.yaml
  - id: family
    path: ../../@家庭生活/DOMAIN.yaml
  - id: creative
    path: ../../@创意创作/DOMAIN.yaml
"""


def _make_fixture(tmp, unit_files=('a.txt', 'b.txt'), nested_files=('c.txt',),
                  with_ledger=True, ledger_rows=()):
    """⚠ **夹具自带假注册表 ＋ 假域目录 ＋ 假账本**（⚠ 不读真机）。"""
    base = Path(tmp)
    control = base / '@公共' / '_control'
    control.mkdir(parents=True, exist_ok=True)
    registry = control / 'L4-DOMAIN-REGISTRY.yaml'
    registry.write_text(FAKE_REGISTRY, encoding='utf-8')

    work = base / '@工作文档'
    (work / '卫健委').mkdir(parents=True, exist_ok=True)
    for name in unit_files:
        (work / name).write_text('x' * 3, encoding='utf-8')
    for name in nested_files:
        (work / '卫健委' / name).write_text('y' * 5, encoding='utf-8')
    (base / '@家庭生活').mkdir(parents=True, exist_ok=True)
    (base / '@家庭生活' / 'private.txt').write_text('z', encoding='utf-8')
    (base / '@创意创作').mkdir(parents=True, exist_ok=True)
    (base / '@创意创作' / 'art.txt').write_text('w', encoding='utf-8')

    ledger = base / 'event-ledger.sqlite3'
    if with_ledger:
        conn = sqlite3.connect(str(ledger))
        conn.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY, '
            'event_type TEXT, recorded_at TEXT, producer TEXT, payload_json TEXT)')
        for index, (event_type, payload) in enumerate(ledger_rows, 1):
            conn.execute(
                'INSERT INTO event_log VALUES (?, ?, ?, ?, ?)',
                (index, event_type, '2026-10-31T08:52:13Z',
                 'omo-documents-domain-owner-job', json.dumps(payload)))
        conn.commit()
        conn.close()
    return {'root': base, 'registry': registry, 'ledger': ledger,
            'work': work, 'nested': work / '卫健委'}


def _unit_dirs(fixture):
    dirs, err = AUDIT.unit_domain_dirs(registry_path=str(fixture['registry']))
    return dirs, err


class RegistryContract(unittest.TestCase):
    """⚠ **单位域清单的取法**（⚠ 复用仓内那几份实现 ⇒ ⇒ 不许复制）。"""

    def test_only_unit_restricted_domains_are_taken(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            dirs, err = _unit_dirs(fixture)
        self.assertIsNone(err)
        ids = sorted(d['id'] for d in dirs)
        self.assertEqual(ids, ['work-docs', 'work-weijian'])

    def test_the_home_private_domain_is_not_taken(self):
        """⚠ **家庭域不在这一本账里**（⚠ 它的读法是另一层 ⇒ ⇒ 不许混进来）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            dirs, _err = _unit_dirs(fixture)
        for row in dirs:
            self.assertNotIn('@家庭生活', row['dir'])

    def test_a_missing_registry_is_unjudgeable_not_an_empty_list(self):
        """⚠ **读不到 ⇒ ⇒ `None`**（⚠ 不许折成空列表 ⇒ ⇒ 那会被读成「一个域都没有」）。"""
        dirs, err = AUDIT.unit_domain_dirs(registry_path='/nonexistent-registry-xyz.yaml')
        self.assertIsNone(dirs)
        self.assertTrue(err)

    def test_a_registry_without_any_unit_domain_is_unjudgeable(self):
        """⚠ **「读到但一个单位域都没有」⇒ ⇒ 也是不可判**（⚠ 不是「那就没有文件」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            control = base / '@公共' / '_control'
            control.mkdir(parents=True)
            registry = control / 'L4-DOMAIN-REGISTRY.yaml'
            registry.write_text(
                'manifests:\n  - id: creative\n    path: ../../@创意创作/DOMAIN.yaml\n',
                encoding='utf-8')
            dirs, err = AUDIT.unit_domain_dirs(registry_path=str(registry))
        self.assertIsNone(dirs)
        self.assertTrue(err)

    def test_the_explicit_registry_path_wins(self):
        """⚠ **`--registry` 必须真的生效**（⚠ 不许「传了但没用」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            dirs, _err = _unit_dirs(fixture)
        self.assertTrue(dirs)
        self.assertTrue(all(str(fixture['root']) in d['dir'] for d in dirs))


class ScanContract(unittest.TestCase):
    """⚠ **逐文件扫**（⚠ 路径 ＋ 大小 ＋ mtime）。"""

    def test_files_are_scanned_with_size_and_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            dirs, _err = _unit_dirs(fixture)
            scanned, err = AUDIT.scan_files(dirs)
        self.assertIsNone(err)
        self.assertIsNotNone(scanned)
        names = sorted(Path(p).name for p in scanned)
        self.assertEqual(names, ['a.txt', 'b.txt', 'c.txt'])
        entry = scanned[str(fixture['work'] / 'a.txt')]
        self.assertEqual(entry['size'], 3)
        self.assertIsInstance(entry['mtime'], int)
        self.assertEqual(entry['kind'], 'file')

    def test_a_nested_domain_is_not_counted_twice(self):
        """⚠ **嵌套域天然去重**（⚠ 4 个子域嵌在 `work-docs` 里面 ⇒ ⇒ 同一份文件会扫两遍）。

        ⚠ **但本函数以【路径】为键** ⇒ ⇒ **同一个路径只留一份** ⇒ ⇒ **不许再手动剔一次**
        """
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            dirs, _err = _unit_dirs(fixture)
            scanned, _err = AUDIT.scan_files(dirs)
        nested = str(fixture['nested'] / 'c.txt')
        self.assertEqual(len([p for p in scanned if p == nested]), 1)

    def test_a_broken_symlink_does_not_kill_the_round(self):
        """⚠ **一个坏条目不许把整轮扫废掉**（⚠ 那会把「读不到」升级成「全废」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            (fixture['work'] / 'dangling').symlink_to(fixture['work'] / 'nowhere')
            dirs, _err = _unit_dirs(fixture)
            scanned, err = AUDIT.scan_files(dirs)
        self.assertIsNone(err)
        self.assertIsNotNone(scanned)
        self.assertTrue(any(p.endswith('a.txt') for p in scanned))

    def test_a_symlink_is_recorded_as_a_link(self):
        """⚠ **符号链接不跟随**（⚠ 跟随 ⇒ ⇒ 同一份文件被数两遍）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            (fixture['work'] / 'link').symlink_to(fixture['work'] / 'a.txt')
            dirs, _err = _unit_dirs(fixture)
            scanned, _err = AUDIT.scan_files(dirs)
        entry = scanned.get(str(fixture['work'] / 'link'))
        self.assertIsNotNone(entry)
        self.assertEqual(entry['kind'], 'link')


class DiffContract(unittest.TestCase):
    """⚠ **逐条差**（⚠ 加了什么 / 少了什么 / 变了什么）。"""

    def test_added_removed_and_changed_are_separated(self):
        old = {'/x/a': {'size': 1, 'mtime': 1}, '/x/b': {'size': 2, 'mtime': 2}}
        new = {'/x/a': {'size': 9, 'mtime': 1}, '/x/c': {'size': 3, 'mtime': 3}}
        got = AUDIT.diff_baselines(old, new)
        self.assertEqual(got['added'], ['/x/c'])
        self.assertEqual(got['removed'], ['/x/b'])
        self.assertEqual(got['changed_count'], 1)
        self.assertEqual(got['changed'][0]['path'], '/x/a')
        self.assertEqual(got['changed'][0]['old_size'], 1)
        self.assertEqual(got['changed'][0]['new_size'], 9)

    def test_an_unchanged_file_is_not_reported(self):
        base = {'/x/a': {'size': 1, 'mtime': 1}}
        got = AUDIT.diff_baselines(base, dict(base))
        self.assertEqual(got['added_count'], 0)
        self.assertEqual(got['removed_count'], 0)
        self.assertEqual(got['changed_count'], 0)

    def test_a_missing_previous_baseline_is_not_a_zero_diff(self):
        """⚠ **没有上一次 ⇒ ⇒ 全部算「新增」**（⚠ 不是「什么都没变」）。"""
        got = AUDIT.diff_baselines(None, {'/x/a': {'size': 1, 'mtime': 1}})
        self.assertEqual(got['added_count'], 1)
        self.assertEqual(got['changed_count'], 0)


class DiffPayloadBoundContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.168：差值清单封顶、计数不封顶** ——
    ⚠ §5.165 写的是「⚠ **逐文件本体不进 report** ⇒ ⇒ 只留计数 ＋ 差」
    ⇒ ⇒ ⚠ **而那句话只对【人看的渲染】成立**（⚠ 渲染只打计数）
    ⇒ ⇒ ⚠ **机读载荷里那份是【全量逐文件清单】** ⇒ ⇒ ⚠ **那句话当时是假的**
    ⇒ ⇒ ⚠ 而这份读数每天要落一份包 ⇒ ⇒ 不封顶 ⇒ ⇒ **包会一天比一天大**
    """

    def _many(self, count):
        return {'/x/f%03d' % i: {'size': i, 'mtime': 1} for i in range(count)}

    def test_the_list_is_capped(self):
        """⚠ **清单有上限**（⚠ 几万个条目 ⇒ ⇒ 几 MB ⇒ ⇒ JSON 载荷会炸）。"""
        got = AUDIT.diff_baselines({}, self._many(50), max_items=10)
        self.assertEqual(len(got['added']), 10)

    def test_the_count_stays_exact(self):
        """⚠⚠⚥ **计数永远精确**（⚠ 截断的是清单 ⇒ ⇒ 不是计数）。"""
        got = AUDIT.diff_baselines({}, self._many(50), max_items=10)
        self.assertEqual(got['added_count'], 50)

    def test_the_truncation_is_visible(self):
        """⚠⚠⚥⚠▣ **截断必须看得见**（⚠ 不许静默截 ⇒ ⇒ 那就是一句假话）。"""
        got = AUDIT.diff_baselines({}, self._many(50), max_items=10)
        self.assertTrue(got['truncated']['added'])
        self.assertFalse(got['truncated']['removed'])
        self.assertFalse(got['truncated']['changed'])

    def test_a_short_diff_is_not_marked_as_truncated(self):
        """⚠ **没截断不许说截了**（⚠ 那也是一句假话）。"""
        got = AUDIT.diff_baselines({}, self._many(3), max_items=10)
        self.assertFalse(got['truncated']['added'])
        self.assertEqual(len(got['added']), 3)

    def test_the_changed_list_is_capped_too(self):
        """⚠ **「变了」那一族同样要封顶**（⚠ 它带路径 ＋ 两个大小 ＋ 两个时刻 ⇒ ⇒ 最肥）。"""
        old = self._many(30)
        new = {k: {'size': v['size'] + 1, 'mtime': 1} for k, v in old.items()}
        got = AUDIT.diff_baselines(old, new, max_items=5)
        self.assertEqual(len(got['changed']), 5)
        self.assertEqual(got['changed_count'], 30)
        self.assertTrue(got['truncated']['changed'])

    def test_the_default_cap_is_bounded(self):
        """⚠ **默认上限不许是「无上限」**（⚠ 那等于没封）。"""
        self.assertIsInstance(AUDIT.DEFAULT_MAX_DIFF_ITEMS, int)
        self.assertGreater(AUDIT.DEFAULT_MAX_DIFF_ITEMS, 0)
        self.assertLessEqual(AUDIT.DEFAULT_MAX_DIFF_ITEMS, 1000)

    def test_no_cap_is_an_explicit_choice(self):
        """⚠ **`max_items=None` ⇒ ⇒ 不封顶**（⚠ 那是显式选择 ⇒ ⇒ 不是默认）。"""
        got = AUDIT.diff_baselines({}, self._many(50), max_items=None)
        self.assertEqual(len(got['added']), 50)
        self.assertFalse(got['truncated']['added'])

    def _report(self, diff):
        return {
            'provenance': {'measured_from': '2026-11-01T00:00:00Z', 'machine_node': 'Mac-mini'},
            'files_state': 'COMPARED',
            'ledger_state': 'COMPARED',
            'files_count': 100,
            'diff': diff,
            'ledger': None,
            'errors': [],
        }

    def test_the_render_says_so_when_the_list_was_truncated(self):
        """⚠⚠⚥ **截断必须看得见**（⚠ 人看的那一面也得说 ⇒ ⇒ 不许只有 JSON 里说）。"""
        diff = {'added_count': 50, 'removed_count': 0, 'changed_count': 0,
                'truncated': {'added': True, 'removed': False, 'changed': False},
                'max_items': 200}
        text = AUDIT.render(self._report(diff))
        self.assertIn('封顶', text)
        self.assertIn('＋50', text)

    def test_the_render_says_nothing_when_nothing_was_truncated(self):
        """⚠ **没截断不许说截了**（⚠ 那也是一句假话）。"""
        diff = {'added_count': 3, 'removed_count': 0, 'changed_count': 0,
                'truncated': {'added': False, 'removed': False, 'changed': False},
                'max_items': 200}
        text = AUDIT.render(self._report(diff))
        self.assertNotIn('封顶', text)


class LedgerContract(unittest.TestCase):
    """⚠ **omostation 那一侧**（⚠ 读不到 ⇒ ⇒ 不可判 ≠ 没有变更）。"""

    ROWS = (
        (AUDIT.LEDGER_EVENT_TYPE, {'job_id': 'j1', 'domain_id': 'work-weijian',
                                   'status': 'succeeded', 'exit_code': 0}),
        (AUDIT.LEDGER_EVENT_TYPE, {'job_id': 'j2', 'domain_id': 'work-weijian',
                                   'status': 'failed', 'exit_code': 2}),
        ('Some.Other.Event.v1', {'job_id': 'j3', 'domain_id': 'work-docs',
                                 'status': 'succeeded'}),
    )

    def test_the_ledger_rows_are_bucketed_by_domain_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp, ledger_rows=self.ROWS)
            ledger, err = AUDIT.read_change_ledger(str(fixture['ledger']))
        self.assertIsNone(err)
        self.assertEqual(ledger['count'], 2)
        self.assertEqual(ledger['domains'], {'work-weijian': 2})
        self.assertEqual(ledger['statuses'], {'succeeded': 1, 'failed': 1})

    def test_rows_of_another_event_type_are_not_counted(self):
        """⚠ **只取自己那一族**（⚠ 别的事件类型不是「域变更」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp, ledger_rows=self.ROWS)
            ledger, _err = AUDIT.read_change_ledger(str(fixture['ledger']))
        self.assertEqual(ledger['count'], 2)

    def test_a_missing_ledger_is_unjudgeable_not_zero_changes(self):
        """⚠ **账本不在 ⇒ ⇒ 不可判**（⚠ 不许折成「0 条变更」）。"""
        ledger, err = AUDIT.read_change_ledger('/nonexistent-ledger-xyz.sqlite3')
        self.assertIsNone(ledger)
        self.assertTrue(err)

    def test_a_corrupt_ledger_is_unjudgeable(self):
        """⚠ **账本读不了 ⇒ ⇒ 不可判**（⚠ 表不在 / 不是库 ⇒ 一律不可判）。"""
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'bad-ledger.sqlite3'
            bad.write_text('this is not a database', encoding='utf-8')
            ledger, err = AUDIT.read_change_ledger(str(bad))
        self.assertIsNone(ledger)
        self.assertTrue(err)


class FourStateContract(unittest.TestCase):
    """⚠ **四态不许折**。"""

    def test_the_first_run_is_baseline_written_not_compared(self):
        """⚠ **「第一次」不许折成「对上了」**（⚠ 没有上一次 ⇒ ⇒ 那句话是假的）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            report = AUDIT.build_report(
                registry_path=str(fixture['registry']),
                ledger_path=str(fixture['ledger']),
                baseline_dir=str(fixture['root'] / 'baselines'),
                write=True)
        self.assertEqual(report['files_state'], AUDIT.BASELINE_WRITTEN)
        self.assertEqual(AUDIT.overall_state(report), AUDIT.BASELINE_WRITTEN)

    def test_the_second_run_is_compared(self):
        """⚠ **有了上一次 ⇒ ⇒ 才谈得上「对上了」**。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            baseline_dir = str(fixture['root'] / 'baselines')
            AUDIT.build_report(registry_path=str(fixture['registry']),
                               ledger_path=str(fixture['ledger']),
                               baseline_dir=baseline_dir, write=True)
            report = AUDIT.build_report(registry_path=str(fixture['registry']),
                                        ledger_path=str(fixture['ledger']),
                                        baseline_dir=baseline_dir, write=True)
        self.assertEqual(report['files_state'], AUDIT.COMPARED)
        self.assertEqual(AUDIT.overall_state(report), AUDIT.COMPARED)

    def test_both_sides_unreadable_is_unjudgeable(self):
        """⚠ **两侧都读不到 ⇒ ⇒ 不可判**（⚠ 不是「没变」）。"""
        report = AUDIT.build_report(registry_path='/nonexistent-registry-xyz.yaml',
                                    ledger_path='/nonexistent-ledger-xyz.sqlite3',
                                    baseline_dir='/nonexistent-baseline-dir-xyz',
                                    write=False)
        self.assertEqual(AUDIT.overall_state(report), AUDIT.UNJUDGEABLE)
        self.assertTrue(report['errors'])

    def test_one_side_unreadable_is_degraded(self):
        """⚠ **一侧读不到 ⇒ ⇒ 降级**（⚠ 算出了差也不许说成「对上了」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            report = AUDIT.build_report(
                registry_path=str(fixture['registry']),
                ledger_path='/nonexistent-ledger-xyz.sqlite3',
                baseline_dir=str(fixture['root'] / 'baselines'),
                write=True)
        self.assertEqual(AUDIT.overall_state(report), AUDIT.DEGRADED)

    def test_the_four_states_are_four_different_strings(self):
        states = {AUDIT.COMPARED, AUDIT.BASELINE_WRITTEN,
                  AUDIT.UNJUDGEABLE, AUDIT.DEGRADED}
        self.assertEqual(len(states), 4)

    def test_the_overall_state_never_says_compared_on_the_first_run(self):
        """⚠ **形状不变式**（⚠ 不许被改成「第一次也算对上了」）。"""
        self.assertEqual(
            AUDIT.overall_state({'files_state': AUDIT.BASELINE_WRITTEN,
                                 'ledger_state': AUDIT.COMPARED}),
            AUDIT.BASELINE_WRITTEN)


class BaselineContract(unittest.TestCase):
    """⚠ **基线落盘**（⚠ 仓外 · 不进仓）。"""

    def test_the_default_baseline_dir_is_outside_the_repo(self):
        default = Path(os.path.expanduser(AUDIT.DEFAULT_BASELINE_DIR))
        try:
            default.relative_to(ROOT)
        except ValueError:
            return
        self.fail('⚠ 基线默认落在仓内：%s' % default)

    def test_the_default_ledger_is_outside_the_repo(self):
        default = Path(os.path.expanduser(AUDIT.DEFAULT_LEDGER))
        try:
            default.relative_to(ROOT)
        except ValueError:
            return
        self.fail('⚠ 账本默认路径落在仓内：%s' % default)

    def test_the_baseline_holds_the_file_map_and_can_be_read_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            baseline_dir = str(fixture['root'] / 'baselines')
            AUDIT.build_report(registry_path=str(fixture['registry']),
                               ledger_path=str(fixture['ledger']),
                               baseline_dir=baseline_dir, write=True)
            previous, raw = AUDIT.load_previous_baseline(baseline_dir)
        self.assertIsNotNone(previous)
        self.assertEqual(len(previous), 3)
        self.assertEqual(raw['machine_node'], raw['machine_node'])

    def test_the_report_does_not_carry_the_whole_file_list(self):
        """⚠ **逐文件本体不进 report**（⚠ 几万条 ⇒ ⇒ 几 MB ⇒ ⇒ JSON 输出会炸）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            report = AUDIT.build_report(
                registry_path=str(fixture['registry']),
                ledger_path=str(fixture['ledger']),
                baseline_dir=str(fixture['root'] / 'baselines'),
                write=True)
        self.assertNotIn('files', report)
        self.assertEqual(report['files_count'], 3)

    def test_a_tampered_baseline_is_treated_as_no_previous_one(self):
        """⚠ **基线解不开 ⇒ ⇒ 当作「没有上一次」**（⚠ 不许折成「什么都没变」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            baseline_dir = Path(tmp) / 'baselines'
            baseline_dir.mkdir(parents=True)
            (baseline_dir / 'latest.json').write_text('{ not json', encoding='utf-8')
            previous, _raw = AUDIT.load_previous_baseline(str(baseline_dir))
        self.assertIsNone(previous)


class RepoContract(unittest.TestCase):
    """⚠ **真仓断言**（⚠ 只钉关系 ⇒ ⇒ 不钉绝对数）。"""

    def test_the_script_exists(self):
        self.assertTrue(SCRIPT.is_file())

    def test_the_exit_code_does_not_carry_red_or_not_red(self):
        """⚠ **退出码永远是 0**（⚠ 体检各自的状态在读数里 ⇒ ⇒ 不承载红不红）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _make_fixture(tmp)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = AUDIT.main(['--registry', str(fixture['registry']),
                                    '--ledger', str(fixture['ledger']),
                                    '--baseline-dir', str(fixture['root'] / 'baselines'),
                                    '--no-write', '--json'])
            payload = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertIn(payload['verdict'],
                      (AUDIT.COMPARED, AUDIT.BASELINE_WRITTEN,
                       AUDIT.UNJUDGEABLE, AUDIT.DEGRADED))

    def test_an_unreadable_world_still_exits_zero(self):
        """⚠ **读不到 ⇒ ⇒ 退出码仍是 0**（⚠ 那是读数的事 ⇒ ⇒ 不是退出码的事）。"""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = AUDIT.main(['--registry', '/nonexistent-registry-xyz.yaml',
                                '--ledger', '/nonexistent-ledger-xyz.sqlite3',
                                '--baseline-dir', '/nonexistent-baseline-dir-xyz',
                                '--no-write', '--json'])
        payload = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload['verdict'], AUDIT.UNJUDGEABLE)

    def test_both_paths_are_registered_in_the_agents_md_contract_table(self):
        """⚠ **新增路径先加契约表再写正文**（⚠ 那条规则是防止「文档说谎」的闸）。"""
        text = AGENTS.read_text(encoding='utf-8')
        for rel in ('scripts/documents_change_audit.py',
                    'tests/test_documents_change_audit.py'):
            self.assertIn('`%s`' % rel, text,
                          '⚠⚠ %s 没在 AGENTS.md 的契约表里登记' % rel)

    def test_the_mutation_layer_is_declared(self):
        """⚠ **变异层必须登记**（⚠ 否则那些断言可以被悄悄废掉）。"""
        text = AGENTS.read_text(encoding='utf-8')
        self.assertIn('s5155', text)


if __name__ == '__main__':
    unittest.main()

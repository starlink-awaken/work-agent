"""**「读数包」的回执**的合同测试（§5.169）。

⚠⚠⚥⚠▣ **主题**（⚠ §5.164 之后）——
⚠ 日常入口每天落一份读数包（⚠ 落在仓外）⇒ ⇒ ⚠ **但「有读数、没回执」**
⇒ ⇒ ⚠ **没有任何东西读那份包** ⇒ ⇒ ⚠ 「今天和昨天有什么不同」没人知道
⇒ ⇒ ⚠ **§5.169 的落点**：⚠ **留存 ＋ 回执是一件事**（⚠ 留着的意义就是【能比】）

⚠⚠⚥⚠▣ **⚠ 本测试钉住五件事**——
① ⚠ **四态不许折**（⚠ `COMPARED` / `FIRST_RUN` / `UNJUDGEABLE` / `DEGRADED`）
② ⚠ **「只有一份」不许折成「没变」**（⚠ 那是一句**假话** ⇒ ⇒ `FIRST_RUN`）
③ ⚠ **「读不到」不许折成「没变」**（⚠ `UNJUDGEABLE` / `DEGRADED`）
④ ⚠ **逐条点名**（⚠ 状态变了 / 读数变了 / 新增 / 消失 ⇒ ⇒ 四类分开报）
⑤ ⚠ **状态变了与读数变了是两件事**（⚠ 载荷变了但状态没变 ⇒ ⇒ 也要看得见）

⚠ **hermetic**：⚠ 夹具自带假包（⚠ 落在临时目录 ⇒ ⇒ **不读真包、不读机器状态**）
⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'readings_receipt_audit.py'


def load_module():
    spec = importlib.util.spec_from_file_location('readings_receipt_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECEIPT = load_module()


def bundle(generated_at, entries, retention=None, tree_root='/fake/tree',
           machine_id='Fake-machine', python_version='3.13.18',
           code_identity=None):
    """⚠ **造一份假包**（⚠ 形状对齐 `daily_readings` 的读数包）。

    ⚠⚠⚥ **⚠ §5.170：包要带身份**（⚠ `tree_root` ＋ `machine_id`）
    ⇒ ⇒ **回执才知道两份包【可比不可比】**（⚠ 缺身份 ⇒ ⇒ 不可判 ⇒ ⇒ 不许当成「一样」）

    ⚠⚠⚥⚠§ **§5.175：包还要带【代码身份】**（⚠ 与 `tree_root` 同级 ⇒ ⇒ **不进 `provenance()`**）
    ⇒ ⇒ **默认给一份【脏】的**（⚠ 那是最能显形的一种 ⇒ ⇒ 「对应哪一提交」不可判）
    """
    counts = {}
    for row in entries:
        counts[row.get('state')] = counts.get(row.get('state'), 0) + 1
    out = {
        'tool': 'daily_readings',
        'generated_at': generated_at,
        'provenance': {'machine_id': machine_id, 'machine_node': 'fake',
                        # ⚠⚠⚥ **⚠ §5.173：包级出处要带解释器版本**
                        #   ⇒ ⇒ **⇒ 回执才判得了「环境变了」**（⚠ 真机的包就是带的）
                        'python_version_raw': python_version},
        'tree_root': tree_root,
        'code_identity': (code_identity if code_identity is not None
                          else {'git_head': 'b' * 40, 'git_dirty': True,
                                'code_state': 'DIRTY'}),
        'counts': counts,
        'entries': entries,
    }
    if retention is not None:
        out['retention'] = retention
    return out


def entry(name, state='READING', payload=None):
    return {'name': name, 'state': state, 'payload': payload,
            'exit_code': 0, 'seconds': 0.1}


class StateContract(unittest.TestCase):
    """⚠ **四态不许折**。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        path = self.dir / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        return path

    def test_two_bundles_are_compared(self):
        """⚠ **两份都在 ⇒ ⇒ 逐条对得上**。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.COMPARED)
        self.assertEqual(data['summary']['compared'], 1)

    def test_one_bundle_is_first_run_not_unchanged(self):
        """⚠⚠⚥ **只有一份 ⇒ ⇒ 不是「没变」**（⚠ 那是一句**假话** ⇒ ⇒ `FIRST_RUN`）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.FIRST_RUN)
        self.assertTrue(data['note'])
        self.assertEqual(data['summary']['compared'], 0)

    def test_no_bundle_is_unjudgeable(self):
        """⚠⚠⚥ **读不到 ⇒ ⇒ 不可判**（⚠ 不许折成「没变」）。"""
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNJUDGEABLE)
        self.assertTrue(data['note'])

    def test_an_unreadable_earlier_bundle_is_degraded(self):
        """⚠⚠⚥ **半截的比对不许当完整比对**（⚠ 读得到新的、读不到旧的）。"""
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            '这不是 JSON', encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.DEGRADED)
        self.assertEqual(data['summary']['compared'], 0)

    def test_an_unreadable_later_bundle_is_unjudgeable(self):
        """⚠⚠⚥⚠▣ **新那一份读不到 ⇒ ⇒ 不可判**（⚠ 不许折成「对上了」）。"""
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            '这不是 JSON', encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNJUDGEABLE)
        self.assertTrue(data['note'])

    def test_the_five_states_are_five_different_strings(self):
        """⚠⚠⚥ **§5.170：五态**（⚠ 新增 `INCOMPARABLE` —— ⚠ 不可比 ≠ 没变）。"""
        states = {RECEIPT.COMPARED, RECEIPT.FIRST_RUN,
                  RECEIPT.UNJUDGEABLE, RECEIPT.DEGRADED, RECEIPT.INCOMPARABLE}
        self.assertEqual(len(states), 5)


class CompareContract(unittest.TestCase):
    """⚠ **逐条点名**（⚠ 四类分开报）。"""

    def _two(self, before, after):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_a_state_change_is_reported(self):
        """⚠ **状态变了要点名**（⚠ `SKIPPED` → `READING` ⇒ ⇒ 那是「变了」）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', state='SKIPPED')]),
            bundle('2026-11-02T01:00:00Z', [entry('a', state='READING')]))
        self.assertEqual(data['summary']['state_changed'], 1)
        row = data['entries'][0]
        self.assertEqual(row['before_state'], 'SKIPPED')
        self.assertEqual(row['after_state'], 'READING')

    def test_a_payload_change_is_reported_separately(self):
        """⚠⚠⚥ **状态没变、读数变了 ⇒ ⇒ 也要看得见**（⚠ 那是最容易漏的一类）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 2})]))
        self.assertEqual(data['summary']['state_changed'], 0)
        self.assertEqual(data['summary']['payload_changed'], 1)

    def test_a_null_payload_becoming_real_is_a_change(self):
        """⚠⚠⚥⚠▣ **§5.168 那个洞在这里会显形**：⚠ `null` → 真载荷 ⇒ ⇒ **读数变了**。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload=None)]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})]))
        self.assertEqual(data['summary']['payload_changed'], 1)

    def test_an_added_entry_is_named(self):
        """⚠ **清单多了一条 ⇒ ⇒ 要点名**（⚠ 那不是「读数变了」）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')]),
            bundle('2026-11-02T01:00:00Z', [entry('a'), entry('b')]))
        self.assertEqual(data['summary']['added'], 1)
        self.assertEqual(data['summary']['removed'], 0)

    def test_a_removed_entry_is_named(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a'), entry('b')]),
            bundle('2026-11-02T01:00:00Z', [entry('a')]))
        self.assertEqual(data['summary']['removed'], 1)

    def test_an_unchanged_entry_is_not_counted_as_changed(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})]))
        self.assertEqual(data['summary']['state_changed'], 0)
        self.assertEqual(data['summary']['payload_changed'], 0)

    def test_the_digest_ignores_key_order(self):
        """⚠ **摘要要规范化**（⚠ 键序不同不算变）。"""
        self.assertEqual(RECEIPT.digest({'a': 1, 'b': 2}),
                         RECEIPT.digest({'b': 2, 'a': 1}))

    def test_the_digest_differs_for_different_content(self):
        self.assertNotEqual(RECEIPT.digest({'a': 1}), RECEIPT.digest({'a': 2}))


class RetentionReceiptContract(unittest.TestCase):
    """⚠ **留存要进回执**（⚠ 剪了多少、还剩多少 ⇒ ⇒ 得看得见）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_the_retention_of_the_new_bundle_is_reported(self):
        retention = {'keep': 14, 'pruned': ['readings-20261001T000000Z.json'],
                     'pruned_count': 1, 'remaining': 14}
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(bundle('2026-11-01T01:00:00Z', [entry('a')])),
            encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(bundle('2026-11-02T01:00:00Z', [entry('a')], retention)),
            encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['later']['retention']['remaining'], 14)
        self.assertEqual(data['later']['retention']['pruned_count'], 1)


class ExitCodeContract(unittest.TestCase):
    """⚠ **退出码不承载红不红**（⚠ 只产读数 ⇒ ⇒ 恒 0）。"""

    def test_the_audit_never_exits_red(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = RECEIPT.main(['--dir', tempfile.mkdtemp(), '--json'])
        self.assertEqual(code, 0)


class BoundaryContract(unittest.TestCase):
    """⚠ **硬边界**（⚠ 改任何一条都要重想）。"""

    def test_it_is_not_a_probe(self):
        """⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 探针数仍 13）。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_it_adds_no_fail_on_flag(self):
        """⚠ **不加判红面**（⚠ ⇒ ⇒ 门禁面仍 41）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn("add_argument('--fail-on", text)

    def test_it_writes_nothing(self):
        """⚠⚠⚥ **只读**（⚠ 不许写、不许剪、不许改任何东西）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('write_text', 'unlink', 'rmtree', 'mkdir'):
            self.assertNotIn(forbidden, text,
                             '⚠ 只读判据里不许出现 %s' % forbidden)



class VolatileContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.170：「变了」必须能拆开**（⚠ 钟走了 ≠ 读数变了）。

    ⚠ **实测的由来**：⚠ 上一版报「读数变了 33/35」⇒ ⇒ **12 条只因
    `provenance.measured_from`** ⇒ ⇒ **⇒ 那个数是恒真的** ⇒ ⇒ **⇒ 不许当趋势看**
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _two(self, before, after):
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_only_the_clock_moved_is_not_a_reading_change(self):
        """⚠⚠⚥ **只有时间戳变了 ⇒ ⇒ 不是「读数变了」**（⚠ 但也**不许说「没变」**）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T1'}, 'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T2'}, 'v': 1})]))
        self.assertEqual(data['state'], RECEIPT.COMPARED)
        self.assertEqual(data['summary']['payload_changed'], 1)
        # ⚠⚠⚥ **⚠ §5.173：主数字是【真变了】**（⚠ 剥钟＋剥出处后仍不同）
        self.assertEqual(data['summary']['content_changed'], 0)
        self.assertEqual(data['summary']['volatile_only'], 1)
        # ⚠⚠⚥ **⚠ 那个≈恒真的数不许再出现在 summary 里**（⚠ §5.173 的教训）
        self.assertNotIn('semantic_changed', data['summary'])

    def test_a_real_change_is_still_a_real_change(self):
        """⚠ **剥易变字段不许把真变化也剥掉**（⚠ 那就成了假绿）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T1'}, 'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T2'}, 'v': 2})]))
        self.assertEqual(data['summary']['content_changed'], 1)
        self.assertEqual(data['summary']['volatile_only'], 0)
        self.assertEqual(data['entries'][0]['changed_paths'], ['v'])

    def test_the_volatile_table_carries_a_reason_per_entry(self):
        """⚠ **易变字段必须逐条写明理由**（⚠ 排除不许是隐式的）。"""
        self.assertGreater(len(RECEIPT.VOLATILE_FIELDS), 0)
        for path, reason in RECEIPT.VOLATILE_FIELDS:
            with self.subTest(path=path):
                self.assertTrue(reason.strip(), '⚠ %s 没写理由' % path)

    def test_a_declared_timestamp_is_not_treated_as_volatile(self):
        """⚠⚠⚥ **声明里的时间戳不许被剥**（⚠ 声明改了就是**真变化**）。

        ⚠ **⚠ 「易变」是【读数自己量的时刻】，不是【声明里写死的时刻】**
        ⇒ ⇒ 剥错了 ⇒ ⇒ **声明腐会被折成「没变」** ⇒ ⇒ **假绿**
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'baseline': {'declared_at': 'X'}})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'baseline': {'declared_at': 'Y'}})]))
        self.assertEqual(data['summary']['content_changed'], 1)

    def test_an_unregistered_volatile_field_is_named(self):
        """⚠⚠⚥ **疑似漏登记的易变字段要点名**（⚠ 不判红、⚠ 但不许藏）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'updated_at': 'T1'})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'updated_at': 'T2'})]))
        self.assertIn('updated_at', data['summary']['volatile_suspects'])

    def test_each_entry_carries_its_own_verdicts(self):
        """⚠⚠⚥⚠▣ **每一条上的判据必须是真的摘要算出来的**（⚠ §5.173 的尺子补牙）。

        ⚠ **⚠ 变异层抓到的 MISSED**：⚠ 变异把 `semantic_changed` 这个**字段**改成恒假
        ⇒ ⇒ **⇒ 而没有任何一条测试读它** ⇒ ⇒ **⇒ 尺子缺牙**
        ⇒ ⇒ **⇒ 「先问尺子够不够用」的答案：不够** ⇒ ⇒ **⇒ 这里补上**
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T1'}, 'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T2'}, 'v': 2})]))
        row = data['entries'][0]
        # ⚠ 剥钟后变了 ⇒ ⇒ 「语义变了」必须是真的 ⇒ ⇒ 不许是恒假
        self.assertTrue(row['semantic_changed'])
        # ⚠ 剥钟＋剥出处后仍变了 ⇒ ⇒ 「真变了」
        self.assertTrue(row['content_changed'])
        self.assertFalse(row['volatile_only'])

    def test_an_ordinary_path_is_not_named_as_a_volatile_suspect(self):
        """⚠⚠⚥⚠▣ **尺子不许瞎报**（⚠ §5.173 的尺子补牙的【另一半】）。

        ⚠ **⚠ 变异层抓到的 MISSED**：⚠ 那条尺子只钉住「要点名」
        ⇒ ⇒ **⇒ 咬得越狠（什么都点名）它越满意** ⇒ ⇒ **⇒ 那一侧没有牙**
        ⇒ ⇒ **⇒ 所以这里补上「不许瞎报」那一侧**（⚠ 尺子缺牙 ⇒ 先补尺子）
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'counts': {'declared_total': 1}})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'counts': {'declared_total': 2}})]))
        self.assertEqual(data['summary']['volatile_suspects'], [])

    def test_the_machine_identity_is_not_volatile(self):
        """⚠ **换了机器 ⇒ ⇒ 是【真变化】**（⚠ 那不是钟走了）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'machine_id': 'M1'}})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'machine_id': 'M2'}})]))
        self.assertEqual(data['summary']['content_changed'], 1)


class EnvironmentContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.173：换环境 ≠ 换结论**（⚠ 出处面是【独立一面】）。

    ⚠ **实测的由来**（⚠ 真机 · §5.173）：⚠ **mini 与 MBP 同一天、同一个数
    「变了 33/35」** ⇒ ⇒ **成因完全相反**：
    ⚠ - ⚠ mini：33 = **10 条真变化 ＋ 23 条只因换解释器**
    ⚠ - ⚠ MBP：33 = **5 条真变化 ＋ 28 条只因钟走了**
    ⇒ ⇒ **⇒ 那个数≈恒真** ⇒ ⇒ **⇒ 而真源早就写着 `python_version_raw` 会变**
    ⇒ ⇒ **⇒ 根因不是回执算错了，是「什么东西易变」被复制成了第二份手抄清单**
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _two(self, before, after):
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_only_the_environment_changed_is_not_a_reading_change(self):
        """⚠⚠⚥ **换了解释器 ⇒ ⇒ 不是「读数变了」**（⚠ 但也**不许说「没变」**）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T1',
                                                      'python_version_raw': '3.13.18'},
                                        'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'measured_from': 'T2',
                                                      'python_version_raw': '3.15.2'},
                                        'v': 1})]))
        self.assertEqual(data['state'], RECEIPT.COMPARED)
        self.assertEqual(data['summary']['content_changed'], 0)
        self.assertEqual(data['summary']['environment_only'], 1)

    def test_the_environment_change_is_not_folded_into_the_clock(self):
        """⚠⚠⚥⚠▣ **「环境变了」不许折进「钟走了」**（⚠ 那是两句不同的话）。

        ⚠ **真机实测**：⚠ 换解释器那天 23 条只差 `provenance.python_version_raw`
        ⇒ ⇒ **⇒ 而把它折进「钟走了」就等于骗人**
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.13.18'}})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.15.2'}})]))
        self.assertEqual(data['summary']['environment_only'], 1)
        self.assertEqual(data['summary']['volatile_only'], 0)

    def test_the_environment_facts_are_reported(self):
        """⚠⚠⚥ **换环境必须被报出来**（⚠ 剥了就忘 ⇒ ⇒ 那是骗人）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.13.18'}})],
                   python_version='3.13.18'),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.15.2'}})],
                   python_version='3.15.2'))
        env = data['environment']
        self.assertTrue(env['changed'])
        self.assertEqual(env['earlier_python_version'], '3.13.18')
        self.assertEqual(env['later_python_version'], '3.15.2')
        self.assertTrue(env['note'])

    def test_the_real_change_survives_an_environment_change(self):
        """⚠⚠⚥ **剥出处不许把真变化也剥掉**（⚠ 那就成了假绿）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.13.18'},
                                        'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.15.2'},
                                        'v': 2})]))
        self.assertEqual(data['summary']['content_changed'], 1)
        self.assertEqual(data['summary']['environment_only'], 0)
        self.assertEqual(data['entries'][0]['changed_paths'], ['v'])

    def test_the_environment_table_carries_a_reason_per_entry(self):
        """⚠ **出处面必须逐条写明理由**（⚠ 排除不许是隐式的）。"""
        self.assertGreater(len(RECEIPT.ENVIRONMENT_FIELDS), 0)
        for path, reason in RECEIPT.ENVIRONMENT_FIELDS:
            with self.subTest(path=path):
                self.assertTrue(reason.strip(), '⚠ %s 没写理由' % path)

    def test_the_provenance_table_has_only_one_shape(self):
        """⚠⚠⚥⚠§ **§5.177：出处面只许有一种形状** —— ⇒ ⇒ **不许再有平铺路径**。

        ⚠⚠⚥⚠§ **⚠ 为什么**（⚠ §5.173 真机实测 ＋ §5.177 真机复测）：
          ⚠ 登记是【**精确路径**匹配】⇒ ⇒ `provenance.python_version_raw`
          ⚠ **盖不住**平铺在顶层的那条 ⇒ ⇒ 那一条读数会被算成「真变化」
          ⚠ ⇒ ⇒ ⚠ §5.173 当时**登记**了平铺那条（治标）⇒ ⇒ **§5.177 把它拉齐成块**
          ⚠ ⇒ ⇒ **⇒ 这一条登记随之作废** ⇒ ⇒ **⇒ 谁再平铺 ⇒ ⇒ 漏登记面当场抓到它**
        """
        flat = [path for path, _reason in RECEIPT.ENVIRONMENT_FIELDS
                if not path.startswith('provenance.')]
        self.assertEqual(flat, [], '⚠⚠ 出处面登记里还有平铺路径：%s' % flat)

    def test_the_tables_come_from_the_single_source(self):
        """⚠⚠⚥⚠▣ **易变面 / 出处面必须来自真源**（⚠ §5.173 的病根）。

        ⚠ **⚠ 抄一份 ⇒ ⇒ 就会分叉** ⇒ ⇒ **⇒ 而分叉的后果是【那个数≈恒真】**
        ⇒ ⇒ **⇒ 真机实测**：⚠ 回执手抄的那份漏了 `python_version_raw`
        ⇒ ⇒ **⇒ 换解释器那天 ⇒ ⇒ 「变了」报 33/35 ⇒ ⇒ **⇒ 那个数是恒真的**
        """
        import _provenance
        self.assertIs(RECEIPT.VOLATILE_FIELDS, _provenance.VOLATILE_FIELDS)
        self.assertIs(RECEIPT.ENVIRONMENT_FIELDS, _provenance.ENVIRONMENT_FIELDS)

    def test_a_raw_key_is_a_volatile_suspect(self):
        """⚠⚠⚥⚠▣ **尺子补牙**：⚠ `_raw` 后缀的键算成了真变化 ⇒ ⇒ 要被点名。

        ⚠ **⚠ §5.173 的尺子有缺牙**：⚠ 原先那条正则咬不住 `_raw`
        ⇒ ⇒ **⇒ 23 条假变化它一条都没点名**（⚠ 真机实测）
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'x_raw': 'A'})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'x_raw': 'B'})]))
        self.assertIn('x_raw', data['summary']['volatile_suspects'])


class UnidentifiedContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.173：「没带身份」不许折进「不可比」**（⚠ 两个原因不许折）。

    ⚠ **真机实测**：⚠ 11-01 14:28 那轮回执报 `INCOMPARABLE`
    ⇒ ⇒ **而它跳过的 6 份其实都是同一台机、同一棵树 —— 只是旧版格式没带 `tree_root`**
    ⇒ ⇒ **⇒ 「不是同一棵树」这句话是假的**
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        (self.dir / name).write_text(json.dumps(payload, ensure_ascii=False),
                                      encoding='utf-8')

    def test_the_two_states_are_not_the_same(self):
        """⚠⚠⚥ **第六态不许是第五态的别名**（⚠ 那就是折）。"""
        self.assertNotEqual(RECEIPT.UNIDENTIFIED, RECEIPT.INCOMPARABLE)

    def test_the_latest_bundle_is_not_skipped_when_it_lacks_identity(self):
        """⚠⚠⚥⚠▣ **缺身份的那一份【不许被跳过】**（⚠ §5.173 的第三个洞）。

        ⚠ **⚠ 跳过它去看更早的 ⇒ ⇒ 中间那一截的差异就瞎了**
        ⚠ ⇒ ⇒ **⇒ 而那正是升级换版那天趋势断掉的原因**
        """
        broken = bundle('2026-11-02T01:00:00Z', [entry('a')])
        broken.pop('tree_root')
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        self._write('readings-20261102T010000Z.json', broken)
        self._write('readings-20261103T010000Z.json',
                    bundle('2026-11-03T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNIDENTIFIED)
        self.assertIsNone(data['earlier'])
        self.assertTrue(data['note'])

    def test_comparability_returns_three_kinds(self):
        """⚠⚠⚥ **可比性要分三态**（⚠ 两种原因不许折成一个）。"""
        broken = bundle('2026-11-01T01:00:00Z', [entry('a')])
        broken.pop('tree_root')
        _ok, _reasons, kind = RECEIPT.comparability(
            broken, bundle('2026-11-02T01:00:00Z', [entry('a')]))
        self.assertEqual(kind, RECEIPT.UNIDENTIFIED)
        _ok, _reasons, kind = RECEIPT.comparability(
            bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'),
            bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        self.assertEqual(kind, RECEIPT.INCOMPARABLE)
        _ok, _reasons, kind = RECEIPT.comparability(
            bundle('2026-11-01T01:00:00Z', [entry('a')]),
            bundle('2026-11-02T01:00:00Z', [entry('a')]))
        self.assertEqual(kind, RECEIPT.COMPARED)


class SelfReferentialContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.173：自指要单独报**（⚠ 趋势体检自己每轮都变）。

    ⚠ **⚠ 为什么**：⚠ 趋势体检的读数**依赖上一轮** ⇒ ⇒ **它变是必然的**
    ⇒ ⇒ **⇒ 它变了【不是】体检结论变了** ⇒ ⇒ **⇒ 不许折进「真变了」**
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _two(self, before, after):
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_the_trend_audit_is_marked_self_referential(self):
        """⚠⚠⚥ **趋势体检那一条要标出自指**（⚠ 否则每轮都有「假变化」）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('readings_trend_audit', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('readings_trend_audit', payload={'v': 2})]))
        self.assertTrue(data['entries'][0]['self_referential'])
        self.assertEqual(data['summary']['self_referential'], 1)

    def test_the_self_referential_source_is_the_single_source(self):
        """⚠⚠⚥ **自指清单的唯一真源在 `daily_readings`**（⚠ 不许各写一份）。"""
        import daily_readings
        self.assertIs(RECEIPT.RECEIPT_DERIVED, daily_readings.RECEIPT_DERIVED)
        self.assertIn('readings_trend_audit', daily_readings.RECEIPT_DERIVED)


class ComparabilityContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.170：比之前先判【可比】**（⚠ 不可比 ≠ 没变）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        (self.dir / name).write_text(json.dumps(payload, ensure_ascii=False),
                                      encoding='utf-8')

    def test_a_different_tree_is_incomparable(self):
        """⚠⚠⚥ **不是同一棵树 ⇒ ⇒ 不可比**（⚠ 那不是「读数变了」）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.INCOMPARABLE)
        self.assertEqual(data['summary']['compared'], 0)
        self.assertTrue(data['note'])

    def test_a_different_machine_is_incomparable(self):
        """⚠ **不是同一台机 ⇒ ⇒ 不可比**（⚠ 读数可能天生就不同）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], machine_id='M1'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], machine_id='M2'))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.INCOMPARABLE)

    def test_a_bundle_without_identity_is_unjudgeable_not_equal(self):
        """⚠⚠⚥ **缺身份 ⇒ ⇒ 不可判**（⚠ 不许当成「一样」）。"""
        broken = bundle('2026-11-01T01:00:00Z', [entry('a')])
        broken.pop('tree_root')
        self._write('readings-20261101T010000Z.json', broken)
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        # ⚠⚠⚥ **⚠ §5.173：缺身份是【不可判】、不是【不可比】**（⚠ 两种原因不许折）
        self.assertEqual(data['state'], RECEIPT.UNIDENTIFIED)

    def test_the_latest_comparable_pair_is_used(self):
        """⚠⚠⚥ **取最近两份【可比的】**（⚠ 不是最近两份）⇒ ⇒ 中间那份不可比的被跳过。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        self._write('readings-20261103T010000Z.json',
                    bundle('2026-11-03T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.COMPARED)
        self.assertTrue(data['earlier']['path'].endswith('readings-20261101T010000Z.json'))
        self.assertEqual(len(data['skipped']), 1)
        self.assertTrue(data['skipped'][0]['path'].endswith('readings-20261102T010000Z.json'))

    def test_a_skipped_bundle_is_named_not_silently_dropped(self):
        """⚠ **跳过了就要点名**（⚠ 静默跳过 ⇒ ⇒ 没人知道它在那）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        self._write('readings-20261103T010000Z.json',
                    bundle('2026-11-03T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertTrue(data['skipped'][0]['reason'])

    def test_the_bundle_carries_its_own_identity(self):
        """⚠ **包要自报身份**（⚠ §5.170）⇒ ⇒ 不然回执永远判不了可比性。"""
        import daily_readings
        built = daily_readings.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=_boom)
        self.assertIn('tree_root', built)
        self.assertTrue(built['tree_root'])
        self.assertIn('machine_id', built['provenance'])


def _boom(argv, timeout=None):
    raise RuntimeError('boom')




class ComparabilityReasonContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **不可比的【理由】要逐条点名**（⚠ §5.170 的尺子补牙）。

    ⚠ **⚠ 为什么「理由」也要测** —— ⚠ 变异层抓到过两条 MISSED：
    ⚠ ① ⚠ **缺身份**与**不是同一棵树**虽然都判「不可比」，⚠ **理由不一样**
    ⚠ ⇒ ⇒ ⚠ 只断言「不可比」⇒ ⇒ **尺子就抓不住「把缺身份当成同一棵树」那个折**
    ⚠ ⇒ ⇒ ⚠ **⇒ 断言必须落到【理由文本】上**
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        (self.dir / name).write_text(json.dumps(payload, ensure_ascii=False),
                                      encoding='utf-8')

    def test_a_missing_identity_is_named_as_such(self):
        """⚠⚠⚥ **缺身份 ⇒ ⇒ 理由必须写「没带身份」**（⚠ 不许混成「不是同一棵树」）。"""
        broken = bundle('2026-11-01T01:00:00Z', [entry('a')])
        broken.pop('tree_root')
        self._write('readings-20261101T010000Z.json', broken)
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        # ⚠⚠⚥ **⚠ §5.173**：⚠ 缺身份 ⇒ ⇒ 报【没带身份】、不报【不可比】
        self.assertEqual(data['state'], RECEIPT.UNIDENTIFIED)
        reasons = ' '.join(row.get('reason', '') for row in data['skipped'])
        self.assertIn('没带身份', reasons)

    def test_a_different_tree_is_named_as_such(self):
        """⚠⚠⚥ **不同树 ⇒ ⇒ 理由必须写「不是同一棵树」**（⚠ 不许混成别的理由）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        data = RECEIPT.audit(out_dir=str(self.dir))
        reasons = ' '.join(row.get('reason', '') for row in data['skipped'])
        self.assertIn('不是同一棵树', reasons)
        self.assertNotIn('没带身份', reasons)

    def test_a_named_incomparable_pair_is_still_incomparable(self):
        """⚠⚠⚥⚠▣ **指名要比的那两份不可比 ⇒ ⇒ 也得报「不可比」**（⚠ 那是用户点名的）。

        ⚠ **⚠ 尺子补牙的第二处**：⚠ 变异层有一条「指名不可比 ⇒ ⇒ 被折成对上了」
        ⚠ ⇒ ⇒ ⚠ **自动挑选那一条路**抓不住它（⚠ 那条路本来就该自己挑可比的）
        ⇒ ⇒ ⚠ **⇒ 必须有一处测试【显式指名】**
        """
        earlier = self.dir / 'readings-20261101T010000Z.json'
        later = self.dir / 'readings-20261102T010000Z.json'
        self._write(earlier.name,
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write(later.name,
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        data = RECEIPT.audit(out_dir=str(self.dir), earlier_path=str(earlier),
                             later_path=str(later))
        self.assertEqual(data['state'], RECEIPT.INCOMPARABLE)
        self.assertEqual(data['summary']['compared'], 0)
        self.assertIn('不是同一棵树', data.get('note') or '')


if __name__ == '__main__':
    unittest.main()


class CodeIdentityContract(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.175：回执要报出两份包的【代码身份】** ——

    ⚠⚠⚥ **⚠ 而它【不参与可比性判定】**（⚠ **「代码变了算不算【不可比】」⇒ ⇒ 那是一条语义决策
    ⇒ ⇒ ⇒ 裁决在用户手上** ⇒ ⇒ ⇒ 本波只报、只让人看见）
    ⚠⚠⚥⚠§ **⚠ 三态不许折**（⚠ `CLEAN` / `DIRTY` / `UNKNOWN` ⇒ ⇒ **DIRTY 是【不可判】**）
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        path = self.dir / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        return path

    def _two(self, earlier, later):
        self._write('readings-20261101T010000Z.json', earlier)
        self._write('readings-20261102T010000Z.json', later)
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_the_receipt_carries_the_code_identity_of_both_packages(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'a' * 40, 'git_dirty': False,
                                  'code_state': 'CLEAN'}),
            bundle('2026-11-02T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'b' * 40, 'git_dirty': True,
                                  'code_state': 'DIRTY'}))
        self.assertEqual(data['earlier']['code_identity']['git_head'], 'a' * 40)
        self.assertEqual(data['later']['code_identity']['git_head'], 'b' * 40)
        self.assertEqual(data['later']['code_identity']['code_state'], 'DIRTY')

    def test_the_render_names_the_code_identity(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'a' * 40, 'git_dirty': False,
                                  'code_state': 'CLEAN'}),
            bundle('2026-11-02T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'b' * 40, 'git_dirty': True,
                                  'code_state': 'DIRTY'}))
        text = RECEIPT.render(data)
        self.assertIn('代码身份', text)
        self.assertIn('DIRTY', text)

    def test_a_different_code_identity_is_reported_not_folded(self):
        """⚠⚠⚥ **⚠ 代码身份不同 ⇒ ⇒ 那是【报出来】，不是【折进「变了」或「没变」】**。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'a' * 40, 'git_dirty': False,
                                  'code_state': 'CLEAN'}),
            bundle('2026-11-02T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'b' * 40, 'git_dirty': False,
                                  'code_state': 'CLEAN'}))
        self.assertIn('代码身份不同', RECEIPT.render(data))

    def test_the_code_identity_does_not_change_the_verdict(self):
        """⚠⚠⚥⚠§ **⚠ 本波【不判不可比】**（⚠ 那条语义决策还在用户手上）⇒ ⇒ **判定不许变**。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'a' * 40, 'git_dirty': False,
                                  'code_state': 'CLEAN'}),
            bundle('2026-11-02T01:00:00Z', [entry('a')],
                   code_identity={'git_head': 'b' * 40, 'git_dirty': True,
                                  'code_state': 'DIRTY'}))
        self.assertEqual(data['state'], RECEIPT.COMPARED)

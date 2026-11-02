"""**「回执报的『变了』能不能当趋势看」**的合同测试（§5.173）。

⚠⚠⚥⚠▣ **主题**（⚠ §5.173）——
⚠ §5.170 立过一句：「**那个数≈恒真 ⇒ ⇒ 它不能当趋势看**」
⚠ ⇒ ⇒ ⚠ **真机实测（§5.173）**：⚠ 那句话在真机上又成立了
⚠ ⇒ ⇒ ⚠ **mini 与 MBP 同一天、同一个数「变了 33/35」⇒ ⇒ 成因完全相反**
⚠   （⚠ mini：23 条只因换解释器 · ⚠ MBP：28 条只因钟走了）
⚠ ⇒ ⇒ ⚠ **⇒ 那个数连「变了」这件事本身都分不清** ⇒ ⇒ **⇒ 它不是读数，是恒真**

⚠⚠⚥⚠▣ **⚠ 本测试钉住五件事**——
① ⚠ **两个维度不许折**（⚠ `state` 继承回执 · ⚠ `trust` 判能不能当趋势看）
② ⚠ **四面不许折**（⚠ 信号面 / 漏登记面 / 环境面 / 理由面 ⇒ ⇒ 各自报结论）
③ ⚠ **「换环境」不许折进「钟走了」**（⚠ §5.173 的核心 ⇒ ⇒ 环境变了 ≠ 读数变了）
④ ⚠ **「没带身份」不许折进「不可比」**（⚠ 两种原因 ⇒ ⇒ 两种状态）
⑤ ⚠ **漏登记要点名**（⚠ `_raw` 键混进「真变化」⇒ ⇒ 那是漂移 ⇒ ⇒ 不许藏）

⚠ **hermetic**：⚠ 夹具自带假包（⚠ 落在临时目录 ⇒ ⇒ **不读真包、不读机器状态**）
⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'readings_trend_audit.py'


def load_module():
    spec = importlib.util.spec_from_file_location('readings_trend_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TREND = load_module()
RECEIPT = sys.modules.get('readings_receipt_audit')


def bundle(generated_at, entries, tree_root='/fake/tree', machine_id='Fake-machine',
           python_version='3.13.18'):
    """⚠ **造一份假包**（⚠ 形状对齐 `daily_readings` 的读数包）。"""
    counts = {}
    for row in entries:
        counts[row.get('state')] = counts.get(row.get('state'), 0) + 1
    return {
        'tool': 'daily_readings',
        'generated_at': generated_at,
        'provenance': {'machine_id': machine_id, 'machine_node': 'fake',
                       'python_version_raw': python_version},
        'tree_root': tree_root,
        'counts': counts,
        'entries': entries,
    }


def entry(name, state='READING', payload=None):
    return {'name': name, 'state': state, 'payload': payload,
            'exit_code': 0, 'seconds': 0.1}


class HardBoundaryContract(unittest.TestCase):
    """⚠ **硬边界**：⚠ 只读 · ⚠ 非探针 · ⚠ 不加判红面 · ⚠ 退出码恒 0。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_it_is_not_a_probe(self):
        """⚠⚠⚥ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_it_has_no_fail_on_switch(self):
        """⚠⚠⚥ **它不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn("add_argument('--fail-on", text)

    def test_it_writes_nothing(self):
        """⚠⚠⚥ **它不许写**（⚠ 只读层 ⇒ ⇒ 不许落任何东西）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('write_text', 'unlink', 'rmtree', 'mkdir'):
            self.assertNotIn(forbidden, text,
                             '⚠ 只读判据里不许出现 %s' % forbidden)

    def test_the_exit_code_is_always_zero(self):
        """⚠ **退出码恒 0**（⚠ 它只产读数 ⇒ ⇒ 不判红）。"""
        self.assertEqual(TREND.main(['--dir', str(self.dir), '--json']), 0)


class StateContract(unittest.TestCase):
    """⚠⚠⚥ **两个维度不许折**：⚠ `state` 继承回执 · ⚠ `trust` 判趋势。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        (self.dir / name).write_text(json.dumps(payload, ensure_ascii=False),
                                      encoding='utf-8')

    def test_an_empty_dir_is_unjudgeable(self):
        """⚠⚠⚥ **目录里没有包 ⇒ ⇒ 不可判**（⚠ 不可判 ≠ 没变）。"""
        data = TREND.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNJUDGEABLE)
        self.assertEqual(data['trust'], TREND.NOT_APPLICABLE)

    def test_one_bundle_only_is_first_run(self):
        """⚠⚠⚥ **只有一份包 ⇒ ⇒ 「没变」是假话**（⚠ `FIRST_RUN`）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        data = TREND.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.FIRST_RUN)
        self.assertEqual(data['trust'], TREND.NOT_APPLICABLE)

    def test_a_different_tree_is_incomparable(self):
        """⚠⚠⚥ **不是同一棵树 ⇒ ⇒ 不可比**（⚠ 不可比 ≠ 没变）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')], tree_root='/tree/a'))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')], tree_root='/tree/b'))
        data = TREND.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.INCOMPARABLE)
        self.assertEqual(data['trust'], TREND.NOT_APPLICABLE)

    def test_the_trust_values_are_not_folded(self):
        """⚠⚠⚥ **信任态不许折**（⚠ `TRUSTED` 与 `NOISY` 是两件事）。"""
        self.assertNotEqual(TREND.TRUSTED, TREND.NOISY)
        self.assertNotEqual(TREND.NOT_APPLICABLE, TREND.TRUSTED)


class FaceContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **四面不许折**（⚠ 每面各自报结论）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _two(self, before, after):
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return TREND.audit(out_dir=str(self.dir))

    def test_the_four_faces_are_all_present(self):
        """⚠⚠⚥ **四面一个都不许少**（⚠ 少一面 ⇒ ⇒ 那一面就没人判了）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})]))
        for face in ('signal', 'registration', 'environment', 'reasons'):
            self.assertIn(face, data['faces'])
        self.assertEqual(data['trust'], TREND.TRUSTED)

    def test_the_signal_face_splits_the_noise(self):
        """⚠⚠⚥ **信号面：真变了 / 钟走了 / 出处变了 要分开**（⚠ 不许折成一个数）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('clock', payload={'provenance': {'measured_from': 'T1'}}),
                    entry('env', payload={'provenance': {'python_version_raw': '3.13.18'}}),
                    entry('real', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('clock', payload={'provenance': {'measured_from': 'T2'}}),
                    entry('env', payload={'provenance': {'python_version_raw': '3.15.2'}}),
                    entry('real', payload={'v': 2})]))
        signal = data['faces']['signal']
        self.assertEqual(signal['content_changed'], 1)
        self.assertEqual(signal['clock_only'], 1)
        self.assertEqual(signal['environment_only'], 1)
        self.assertEqual(signal['noise'], 2)
        # ⚠⚠⚥ **⚠ 那个≈恒真的数不许被当成信号**（⚠ 它含钟走了）
        self.assertEqual(signal['whole_payload_changed'], 3)
        self.assertEqual(data['trust'], TREND.NOISY)

    def test_the_environment_face_reports_the_interpreter_change(self):
        """⚠⚠⚥ **环境面：换了解释器必须被报出来**（⚠ 剥了就忘 ⇒ ⇒ 那是骗人）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})],
                   python_version='3.13.18'),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})],
                   python_version='3.15.2'))
        env = data['faces']['environment']
        self.assertTrue(env['changed'])
        self.assertEqual(env['earlier_python_version'], '3.13.18')
        self.assertEqual(env['later_python_version'], '3.15.2')
        self.assertTrue(env['note'])
        self.assertEqual(data['trust'], TREND.NOISY)

    def test_the_registration_face_names_an_unregistered_raw_key(self):
        """⚠⚠⚥⚠▣ **漏登记面：`_raw` 键混进「真变化」要���名**（⚠ §5.173 的尺子补牙）。

        ⚠ **⚠ 真机实测**：⚠ `rule_registry_scope_audit` 把出处**平铺在顶层**
        ⇒ ⇒ **⇒ `python_version_raw` 混进了「真变化」** ⇒ ⇒ **⇒ 被这一面当场抓到**
        """
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'x_raw': 'A'})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'x_raw': 'B'})]))
        reg = data['faces']['registration']
        self.assertEqual(reg['count'], 1)
        self.assertEqual(reg['unregistered_raw'][0]['path'], 'x_raw')
        self.assertEqual(data['trust'], TREND.NOISY)

    def test_the_registration_face_is_clean_when_the_table_keeps_up(self):
        """⚠⚠⚥ **登记跟得上真源时 ⇒ ⇒ 这一面必须干净**（⚠ 不许瞎报）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.13.18'},
                                        'v': 1})]),
            bundle('2026-11-02T01:00:00Z',
                   [entry('a', payload={'provenance': {'python_version_raw': '3.15.2'},
                                        'v': 2})]))
        self.assertEqual(data['faces']['registration']['count'], 0)

    def test_the_reasons_face_catches_a_gap_reported_as_a_fact(self):
        """⚠⚠⚥⚠▣ **理由面：把「没带身份」说成「不可比」要点名**（⚠ §5.173 的第三个洞）。

        ⚠ **⚠ 真机实测**：⚠ 11-01 14:28 那轮回执报 `INCOMPARABLE`
        ⇒ ⇒ **而它跳过的 6 份其实都是同一台机、同一棵树 —— 只是旧版格式没带 `tree_root`**
        """
        broken = bundle('2026-11-01T01:00:00Z', [entry('a')])
        broken.pop('tree_root')
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(broken, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(bundle('2026-11-02T01:00:00Z', [entry('a')]),
                       ensure_ascii=False), encoding='utf-8')
        data = TREND.audit(out_dir=str(self.dir))
        # ⚠⚠⚥ **⚠ 修完之后回执报的是【没带身份】⇒ ⇒ 那一面就不算错**
        self.assertEqual(data['state'], RECEIPT.UNIDENTIFIED)
        # ⚠⚠⚥ **⚠ 上游不是 `COMPARED` ⇒ ⇒ 本判据不另起四面**（⚠ 不可判 ≠ 没变）
        self.assertEqual(data['faces'], {})
        self.assertEqual(data['trust'], TREND.NOT_APPLICABLE)

    def test_the_reasons_face_flags_a_folded_gap(self):
        """⚠⚠⚥ **理由面：真的折了就要被抓**（⚠ 抓未来回归）。"""
        receipt = {'state': RECEIPT.INCOMPARABLE,
                   'skipped': [{'path': '/x/readings-1.json',
                                'reason': '⚠ 两份包里有没带身份的（⚠ `tree_root` 缺）⇒ ⇒ 不可判'}],
                   'entries': [], 'summary': {}}
        faces = TREND.reasons_face(receipt)
        self.assertEqual(faces['count'], 1)
        self.assertEqual(faces['misreported_as_incomparable'][0]['path'],
                         '/x/readings-1.json')

    def test_the_reasons_face_does_not_flag_an_honest_gap(self):
        """⚠⚠⚥ **回执自己报【没带身份】时 ⇒ ⇒ 那一面不算错**（⚠ 不许瞎报）。"""
        receipt = {'state': RECEIPT.UNIDENTIFIED,
                   'skipped': [{'path': '/x/readings-1.json',
                                'reason': '⚠ 两份包里有没带身份的（⚠ `tree_root` 缺）⇒ ⇒ 不可判'}],
                   'entries': [], 'summary': {}}
        faces = TREND.reasons_face(receipt)
        self.assertEqual(faces['count'], 0)


class ConsumerContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **它是【回执的消费者】**（⚠ §5.170 那条遗留的治法）。"""

    def test_it_consumes_the_receipt(self):
        """⚠⚠⚥ **它必须真的调回执**（⚠ 不许自己重算一遍 ⇒ ⇒ 那是复制）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertIn('rra.audit(', text)
        self.assertIn('import readings_receipt_audit', text)

    def test_the_receipt_derived_list_is_the_single_source(self):
        """⚠⚠⚥ **自指清单的唯一真源在 `daily_readings`**（⚠ 不许各写一份）。"""
        import daily_readings
        self.assertIn('readings_trend_audit', daily_readings.RECEIPT_DERIVED)
        self.assertIn('readings_trend_audit',
                      [row[0] for row in daily_readings.AUDIT_REGISTRY])


if __name__ == '__main__':
    unittest.main()

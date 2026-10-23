"""Agent Cell / W1 验收线只读探针的合同测试。

核心断言只有一条，但它就是这一整轮的价值：

    **「读不到」不等于「真的是 0」。**

W1 的验收线要拿 `persistent_roles.total ≥ 1`、`agent_cells.active ≥ 1` 做门禁。
2026-10-22 实测发现，方案记录的「现在 = 0」其实来自一份一个月前、采集器
fail-closed 拒绝刷新的产物 —— 是「读不到」被当成了「空」。如果探针也把两者
混为一谈，它就会成为下一个制造假读数的东西。

另外锁住只读性：探针不写任何文件（守不变量 ③「只读报告器不获得写能力」）。
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'agent_cell_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('agent_cell_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()


def brief(generated_at, agent_cells=None, persistent_roles=None, semantic_lifecycle=None):
    """造一份 agent-brief.json 的内容（缺省即采集器的「读不到」形态）。"""
    health = {
        'agent_cells': agent_cells if agent_cells is not None else {
            'available': False, 'total': 0, 'active': 0, 'failed': 0},
        'persistent_roles': persistent_roles if persistent_roles is not None else {
            'available': False, 'total': 0, 'admitted': 0, 'verdict': 'UNAVAILABLE'},
        'semantic_lifecycle': semantic_lifecycle if semantic_lifecycle is not None else {
            'available': True, 'verdict': 'EMPTY', 'latest_run_id': None},
    }
    return {'generated_at': generated_at, 'available': True, 'health': health}


class WorkspaceFixture(unittest.TestCase):
    """临时工作区。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ws = Path(self._tmp.name)

    def write_brief(self, payload):
        d = self.ws / 'runtime' / 'dashboard'
        d.mkdir(parents=True, exist_ok=True)
        (d / 'agent-brief.json').write_text(json.dumps(payload), encoding='utf-8')

    def write_writer_state(self, cell_states='{}', published=(), subs=None):
        base = self.ws / 'projects' / 'omo' / '.omo' / 'state' / 'agent-cell'
        base.mkdir(parents=True, exist_ok=True)
        (base / 'cell_states.json').write_text(cell_states, encoding='utf-8')
        if published:
            mn = base / 'memory-network'
            mn.mkdir(parents=True, exist_ok=True)
            with (mn / 'published.jsonl').open('w', encoding='utf-8') as fh:
                for rec in published:
                    fh.write(json.dumps(rec) + '\n')
        if subs is not None:
            mn = base / 'memory-network'
            mn.mkdir(parents=True, exist_ok=True)
            (mn / 'subscriptions.json').write_text(json.dumps(subs), encoding='utf-8')

    def write_runtime_src(self, parents_n=3):
        """运行时写方的**源码** —— 目录是从它推导出来的，不许写死。"""
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            'from pathlib import Path\n'
            f'ROOT = Path(__file__).resolve().parents[{parents_n}]\n'
            'STATE_DIR = ROOT / ".omo/state/agent-cell"\n', encoding='utf-8')
        return src

    def write_reader_state(self, cells=None, roles=None):
        """采集器读的目录（写方 ≠ 读方，这是本轮的核心事实）。"""
        base = self.ws / '.omo' / 'state' / 'agent-cell'
        base.mkdir(parents=True, exist_ok=True)
        if cells is not None:
            (base / 'cell_states.json').write_text(json.dumps(cells), encoding='utf-8')
        if roles is not None:
            sem = base / 'semantic'
            sem.mkdir(parents=True, exist_ok=True)
            with (sem / 'roles.jsonl').open('w', encoding='utf-8') as fh:
                for rec in roles:
                    fh.write(json.dumps(rec) + '\n')

    @staticmethod
    def smoke_cell(cell_id='cell-0ae88a78b6bc'):
        """实测形态的冒烟 cell：`context.intent.schema` 带 smoke 字样。"""
        return {
            'cell_id': cell_id,
            'state': 'idle',
            'episode_id': None,
            'context': {
                'intent': {'schema': 'agent-cell-smoke-intent/v1'},
                'plan': {'schema': 'agent-cell-smoke-plan/v1'},
                'result': {'schema': 'agent-cell-smoke-result/v1'},
            },
        }

    @staticmethod
    def live_cell(cell_id='cell-9f2b1c7d40ae'):
        """正常 cell：schema 不含 smoke。"""
        return {
            'cell_id': cell_id,
            'state': 'busy',
            'episode_id': 'episode-real-20261022T000000Z-aaaaaa',
            'context': {
                'intent': {'schema': 'agent-cell-intent/v1'},
                'plan': {'schema': 'agent-cell-plan/v1'},
            },
        }

    def snapshot_tree(self):
        """目录树快照：相对路径 → (大小, mtime_ns)。"""
        out = {}
        for p in sorted(self.ws.rglob('*')):
            if p.is_file():
                st = p.stat()
                out[str(p.relative_to(self.ws))] = (st.st_size, st.st_mtime_ns)
        return out


class ReadingStateTests(WorkspaceFixture):
    """「真 0」与「读不到」必须分开。"""

    def test_unreadable_is_not_zero(self):
        self.write_brief(brief('2026-10-22T00:00:00+00:00'))
        r = PROBE.collect_readings(str(self.ws))
        for name in ('agent_cells', 'persistent_roles'):
            self.assertEqual(r['readings'][name]['state'], PROBE.STATE_UNREADABLE,
                             f'{name} 必须判为读不到, 不能判成 0')
            self.assertNotEqual(r['readings'][name]['state'], PROBE.STATE_ZERO)

    def test_genuine_zero_is_zero(self):
        self.write_brief(brief(
            '2026-10-22T00:00:00+00:00',
            agent_cells={'available': True, 'total': 0, 'active': 0},
            persistent_roles={'available': True, 'total': 0, 'verdict': 'EMPTY'},
        ))
        r = PROBE.collect_readings(str(self.ws))
        self.assertEqual(r['readings']['agent_cells']['state'], PROBE.STATE_ZERO)
        self.assertEqual(r['readings']['persistent_roles']['state'], PROBE.STATE_ZERO)

    def test_present_is_present(self):
        self.write_brief(brief(
            '2026-10-22T00:00:00+00:00',
            agent_cells={'available': True, 'total': 3, 'active': 2},
            persistent_roles={'available': True, 'total': 1, 'verdict': 'OK'},
        ))
        r = PROBE.collect_readings(str(self.ws))
        self.assertEqual(r['readings']['agent_cells']['state'], PROBE.STATE_PRESENT)
        self.assertEqual(r['readings']['agent_cells']['active'], 2)
        self.assertEqual(r['readings']['persistent_roles']['state'], PROBE.STATE_PRESENT)

    def test_absent_brief_is_not_zero(self):
        """产物文件都不在 —— 那也是「读不到」，不是 0。"""
        r = PROBE.collect_readings(str(self.ws))
        self.assertFalse(r['brief_present'])
        for name in ('agent_cells', 'persistent_roles', 'semantic_lifecycle'):
            self.assertEqual(r['readings'][name]['state'], PROBE.STATE_ABSENT)


class FreshnessTests(WorkspaceFixture):
    """读数必须带新鲜度，否则不能当验收基线。"""

    def test_stale_detection(self):
        self.write_brief(brief('2020-01-01T00:00:00+00:00'))
        r = PROBE.collect_readings(str(self.ws))
        self.assertTrue(r['stale'])
        self.assertGreater(r['age_hours'], 24)

    def test_fresh_detection(self):
        self.write_brief(brief('2999-01-01T00:00:00+00:00'))
        r = PROBE.collect_readings(str(self.ws))
        self.assertFalse(r['stale'])

    def test_unparseable_timestamp_is_not_fresh_claim(self):
        self.write_brief(brief('not-a-timestamp'))
        r = PROBE.collect_readings(str(self.ws))
        self.assertIsNone(r['age_hours'])
        self.assertIsNone(r['stale'])


class WiringTests(WorkspaceFixture):
    """写方 / 读方 / verifier 三处路径的接线状态。"""

    def test_writer_and_reader_are_separate_paths(self):
        self.write_writer_state(published=[{'cell_id': 'cell-001', 'content': 'x'}])
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['writer_dir_exists'])
        self.assertFalse(w['reader_dir_exists'])
        self.assertFalse(w['reader_roles_jsonl_exists'])
        self.assertEqual(w['writer_published_cell_ids'], ['cell-001'])

    def test_writer_side_cell_ids_are_visible(self):
        """写方侧若已有 cell_id, 说明机制活着 —— 不能只报读方读不到。"""
        self.write_writer_state(published=[
            {'cell_id': 'cell-001', 'content': 'a'},
            {'cell_id': 'cell-002', 'content': 'b'},
            {'cell_id': 'cell-001', 'content': 'c'},
        ])
        w = PROBE.collect_wiring(str(self.ws))
        self.assertEqual(w['writer_published_cell_ids'], ['cell-001', 'cell-002'])

    def test_verifiers_live_in_ssot_not_panorama(self):
        ssot = self.ws / 'bin' / 'ssot'
        ssot.mkdir(parents=True)
        (ssot / 'agent-cell-semantic-smoke.py').write_text('# v\n', encoding='utf-8')
        (ssot / 'agent-cell-pool-live-smoke.py').write_text('# v\n', encoding='utf-8')
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['verifiers'][os.path.join('bin', 'ssot', 'agent-cell-semantic-smoke.py')])
        self.assertFalse(w['verifier_fallbacks_in_panorama_dir'][
            os.path.join('bin', 'panorama', 'agent-cell-semantic-smoke.py')])

    def test_collector_gate_reports_blocked_when_not_on_origin_main(self):
        w = PROBE.collect_wiring(str(self.ws))
        self.assertFalse(w['collector_gate']['collector_would_run'])

    def test_reader_side_cell_count_is_visible(self):
        """采集器的读数源在读方目录 —— verifier 跑过之后探针能直接数出 cell 数。

        这条让「跑一次 verifier」的结果**不必等采集器刷新**就能被读出来。
        """
        reader = self.ws / '.omo' / 'state' / 'agent-cell'
        reader.mkdir(parents=True)
        (reader / 'cell_states.json').write_text(json.dumps({
            'cell-a': {'cell_id': 'cell-a', 'state': 'idle'},
            'cell-b': {'cell_id': 'cell-b', 'state': 'busy'},
        }), encoding='utf-8')
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['reader_dir_exists'])
        self.assertTrue(w['reader_cell_states_exists'])
        self.assertEqual(w['reader_cell_count'], 2)

    def test_reader_side_roles_and_receipts_are_counted(self):
        sem = self.ws / '.omo' / 'state' / 'agent-cell' / 'semantic'
        sem.mkdir(parents=True)
        (sem / 'roles.jsonl').write_text('{"role_id":"r1"}\n{"role_id":"r2"}\n', encoding='utf-8')
        (sem / 'semantic-smoke-receipts.jsonl').write_text('{"run_id":"x"}\n', encoding='utf-8')
        w = PROBE.collect_wiring(str(self.ws))
        self.assertEqual(w['reader_roles_jsonl_lines'], 2)
        self.assertEqual(w['reader_receipt_lines'], 1)

    def test_absent_reader_products_count_as_none_not_zero(self):
        """产物不在 —— 是「读不到」，不是「0 个」。"""
        w = PROBE.collect_wiring(str(self.ws))
        self.assertIsNone(w['reader_cell_count'])
        self.assertIsNone(w['reader_roles_jsonl_lines'])
        self.assertIsNone(w['reader_receipt_lines'])


class RuntimeStateDerivationTests(WorkspaceFixture):
    """运行时到底写哪个目录 —— 必须**从源码推导**，不能写死。"""

    def _write_cell_state_src(self, parents_n=3):
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            'from pathlib import Path\n'
            f'ROOT = Path(__file__).resolve().parents[{parents_n}]\n'
            'STATE_DIR = ROOT / ".omo/state/agent-cell"\n', encoding='utf-8')
        return src

    def test_derivation_matches_python_parents_semantics(self):
        """`Path(file).parents[n]` = 从文件路径上跳 n+1 级 —— 差一级就全错。"""
        src = self._write_cell_state_src(parents_n=3)
        d = PROBE.derive_runtime_state_dir(str(self.ws))
        expected_root = str(src.resolve().parents[3])
        self.assertEqual(d['runtime_root'], expected_root)
        self.assertEqual(d['runtime_state_dir'],
                         os.path.join(expected_root, '.omo', 'state', 'agent-cell'))

    def test_parents_n_changes_the_derived_root(self):
        """ROOT 的 parents 下标变了，推导结果必须跟着变。"""
        self._write_cell_state_src(parents_n=3)
        d3 = PROBE.derive_runtime_state_dir(str(self.ws))
        self._write_cell_state_src(parents_n=4)
        d4 = PROBE.derive_runtime_state_dir(str(self.ws))
        self.assertNotEqual(d3['runtime_root'], d4['runtime_root'])

    def test_missing_source_is_not_a_claim(self):
        d = PROBE.derive_runtime_state_dir(str(self.ws))
        self.assertFalse(d['source_present'])
        self.assertIsNone(d['runtime_state_dir'])

    def test_symlinked_workspace_is_resolved(self):
        """运行时用 `Path(__file__).resolve()` —— **解析符号链接**。
        探针若用 abspath，路径就会与运行时实际写入的位置不一致。"""
        real = self.ws / 'real'
        src = real / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text('ROOT = Path(__file__).resolve().parents[3]\n', encoding='utf-8')
        link = self.ws / 'link'
        try:
            os.symlink(str(real), str(link))
        except (OSError, NotImplementedError):
            self.skipTest('本机不支持符号链接')
        d = PROBE.derive_runtime_state_dir(str(link))
        self.assertEqual(d['runtime_root'],
                         str(src.resolve().parents[3]))
        self.assertTrue(os.path.isabs(d['runtime_root']))
        self.assertNotIn(str(self.ws / 'link'), d['runtime_root'])

    def test_divergence_is_detected(self):
        """运行时写方 ≠ 采集器读方 → 必须报出来（否则读数永远读不到真 cell）。"""
        self._write_cell_state_src(parents_n=3)
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['state_dir_divergent'])

    def test_same_root_is_not_divergent(self):
        """ROOT 指向 workspace 根时，写方与读方一致 → 不得误报分叉。"""
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        # parents[5] = workspace 根 → 状态目录正好落在采集器读的位置
        src.write_text('ROOT = Path(__file__).resolve().parents[5]\n', encoding='utf-8')
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['runtime_state_derivation']['source_present'])
        self.assertFalse(w['state_dir_divergent'])

    def test_state_root_resolver_matches_workspace_collector(self):
        """新写方 resolver 未声明 profile 时，必须与 workspace 根采集器同址。"""
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            'from pathlib import Path\n'
            'from omo.omo_paths import state_root\n'
            'STATE_DIR_RELPATH = Path(".omo") / "state" / "agent-cell"\n',
            encoding='utf-8')
        self.assertEqual(
            PROBE.derive_runtime_state_dir(str(self.ws))['runtime_root'],
            str(self.ws.resolve()))
        self.assertFalse(PROBE.collect_wiring(str(self.ws))['state_dir_divergent'])

    def test_runtime_cell_states_empty_is_reported(self):
        base = self.ws / 'projects' / 'omo' / '.omo' / 'state' / 'agent-cell'
        base.mkdir(parents=True, exist_ok=True)
        (base / 'cell_states.json').write_text('{}', encoding='utf-8')
        self._write_cell_state_src(parents_n=3)
        w = PROBE.collect_wiring(str(self.ws))
        self.assertTrue(w['runtime_cell_states_empty'])


class LivenessTests(WorkspaceFixture):
    """「真在跑的 agent cell」—— 权威口径：**写方 ＋ 剔掉冒烟**。

    2026-10-22 实测踩到的坑，锁在这里：

      · 采集器读的目录里有 1 个 cell，但它的 schema 全带 `agent-cell-smoke-*`
        ⇒ 那是**冒烟测试**产的，不是运行时产的；
      · 写方（源码推导的那个目录）的 `cell_states.json` 存在且是**空对象**
        ⇒ 这是**真 0**，不是「读不到」。

    ⚠ 「文件不存在」与「空对象」是两件事 —— 混起来就会造出一个假 0。
    """

    def test_absent_writer_state_is_unresolvable_not_zero(self):
        """写方文件**不存在** ⇒ 读不到 ⇒ 不可判，**不是 0**。"""
        self.write_runtime_src()
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_state'], 'ABSENT')
        self.assertEqual(lv['verdict'], PROBE.VERDICT_UNRESOLVABLE)
        self.assertNotEqual(lv['verdict'], PROBE.VERDICT_ZERO)

    def test_empty_object_writer_state_is_genuine_zero(self):
        """写方文件**存在且是空对象** ⇒ 真 0（与上面那条严格分开）。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_state'], 'READ')
        self.assertEqual(lv['runtime_cells_total'], 0)
        self.assertEqual(lv['runtime_cells_non_smoke'], 0)
        self.assertEqual(lv['verdict'], PROBE.VERDICT_ZERO)

    def test_unreadable_writer_state_is_unresolvable(self):
        """写方文件坏掉 ⇒ 读不懂 ⇒ 不可判。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{not json')
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_state'], 'UNREADABLE')
        self.assertEqual(lv['verdict'], PROBE.VERDICT_UNRESOLVABLE)

    def test_non_mapping_states_file_is_unreadable(self):
        """写方不是 `{cell_id: {...}}` 结构 ⇒ 读不懂 ⇒ 不可判（不能当 0）。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='[]')
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_state'], 'UNREADABLE')
        self.assertEqual(lv['verdict'], PROBE.VERDICT_UNRESOLVABLE)

    def test_non_cell_entries_are_not_counted_as_cells(self):
        """cell_states 里混入非 cell 的项（metadata）时不能虚增 cell 数。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps({
            '__meta__': {'note': 'x'},
            'cell-9f2b1c7d40ae': self.live_cell(),
        }))
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_cells_total'], 1)
        self.assertEqual(lv['runtime_non_cell_entries'], 1)

    def test_cell_id_falls_back_to_the_map_key(self):
        """cell 体内没有 cell_id 时，用键名补 —— 否则追不到是哪一个。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps(
            {'cell-abc123': {'state': 'busy'}}))
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['active_cell_ids'], ['cell-abc123'])

    def test_missing_source_cannot_be_judged(self):
        """推不出运行时写哪儿 ⇒ 不可判；**不能**退回写死路径假装有答案。"""
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertIsNone(lv['runtime_state_dir'])
        self.assertEqual(lv['verdict'], PROBE.VERDICT_UNRESOLVABLE)
        self.assertIn('推导不出', lv['detail'])

    def test_smoke_cell_in_writer_is_not_counted_as_live(self):
        """写方里就算有冒烟 cell，也**不算**在跑。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps(
            {'cell-0ae88a78b6bc': self.smoke_cell()}))
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_cells_total'], 1)
        self.assertEqual(lv['runtime_smoke_cells'], 1)
        self.assertEqual(lv['runtime_cells_non_smoke'], 0)
        self.assertEqual(lv['active_cell_ids'], [])
        self.assertEqual(lv['verdict'], PROBE.VERDICT_ZERO)

    def test_detail_reports_totals_and_non_smoke_separately(self):
        """detail 里的两个数不能互相顶替 —— 「共几个」和「几个是活的」是两回事。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps({
            'cell-0ae88a78b6bc': self.smoke_cell(),
            'cell-9f2b1c7d40ae': self.live_cell(),
        }))
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertIn('2 个 cell', lv['detail'])
        self.assertIn('**1 个**', lv['detail'])

    def test_live_cell_counts_as_active(self):
        """正常 cell ⇒ 判定 RUNTIME_ACTIVE，且 id 要能追到。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps(
            {'cell-9f2b1c7d40ae': self.live_cell()}))
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['runtime_cells_non_smoke'], 1)
        self.assertEqual(lv['runtime_smoke_cells'], 0)
        self.assertEqual(lv['active_cell_ids'], ['cell-9f2b1c7d40ae'])
        self.assertEqual(lv['verdict'], PROBE.VERDICT_ACTIVE)

    def test_verdict_never_comes_from_the_reader_dir(self):
        """读方有**正常** cell、写方是空的 ⇒ 仍必须判真 0。

        这是本轮最核心的一条：判据只看写方。
        读方那个 cell 只可能来自 verifier/冒烟脚本。
        """
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        self.write_reader_state(cells={'cell-9f2b1c7d40ae': self.live_cell()})
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_cells_non_smoke'], 1)
        self.assertEqual(lv['runtime_cells_non_smoke'], 0)
        self.assertEqual(lv['verdict'], PROBE.VERDICT_ZERO)

    def test_reader_smoke_only_is_called_out(self):
        """读方全是冒烟 ⇒ 必须在 detail 里喊「看着有东西，实际是 0」。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        self.write_reader_state(cells={'cell-0ae88a78b6bc': self.smoke_cell()})
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_cells_total'], 1)
        self.assertEqual(lv['reader_smoke_cells'], 1)
        self.assertEqual(lv['reader_cells_non_smoke'], 0)
        self.assertIn('全是冒烟', lv['detail'])
        self.assertEqual(lv['smoke_cell_ids'], ['cell-0ae88a78b6bc'])

    def test_reader_roles_all_smoke_breaks_the_acceptance_line(self):
        """读方 persistent role 全是冒烟 ⇒ `persistent_roles.total ≥ 1` 不成立。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        self.write_reader_state(roles=[
            {'role_id': 'role:agent-cell-semantic-planner'},
            {'role_id': 'role:agent-cell-semantic-executor'},
        ])
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_roles_total'], 2)
        self.assertEqual(lv['reader_smoke_roles'], 2)
        self.assertIn('persistent_roles', lv['detail'])

    def test_reader_roles_non_smoke_is_not_counted_as_smoke(self):
        """正常角色不能被误判成冒烟角色。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        self.write_reader_state(roles=[{'role_id': 'role:planner'}])
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_roles_total'], 1)
        self.assertEqual(lv['reader_smoke_roles'], 0)

    def test_malformed_role_lines_are_counted(self):
        """坏行必须被算出来 —— 不能悄悄少算然后当成「就 1 条」。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        sem = self.ws / '.omo' / 'state' / 'agent-cell' / 'semantic'
        sem.mkdir(parents=True)
        (sem / 'roles.jsonl').write_text(
            '{"role_id":"role:planner"}\nnot-json\n', encoding='utf-8')
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_roles_total'], 1)
        self.assertEqual(lv['reader_roles_malformed'], 1)

    def test_reader_roles_absent_is_not_zero(self):
        """roles.jsonl 不在 ⇒ 读不到，不是「0 条角色」。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['reader_roles_state'], 'ABSENT')
        self.assertIsNone(lv['reader_roles_total'])

    def test_published_cells_absent_from_states_are_flagged(self):
        """旁证（published）提到 cell，主账里却没有 ⇒ 对不上，必须报出来。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}',
                                published=[{'cell_id': 'cell-001', 'content': 'x'}])
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['published_cell_ids'], ['cell-001'])
        self.assertEqual(lv['published_cells_not_in_states'], ['cell-001'])
        self.assertIn('旁证与实物对不上', lv['detail'])

    def test_published_cell_ids_are_deduplicated(self):
        """同一个 cell 发布多条记忆 —— 旁证里只能算一个 cell。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}', published=[
            {'cell_id': 'cell-001', 'content': 'a'},
            {'cell_id': 'cell-001', 'content': 'b'},
        ])
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['published_cell_ids'], ['cell-001'])

    def test_published_cell_present_in_states_is_not_flagged(self):
        """旁证与主账一致时不该误报。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states=json.dumps(
            {'cell-9f2b1c7d40ae': self.live_cell()}),
            published=[{'cell_id': 'cell-9f2b1c7d40ae', 'content': 'x'}])
        lv = PROBE.collect_liveness(str(self.ws))
        self.assertEqual(lv['published_cells_not_in_states'], [])

    def test_smoke_marker_only_matches_on_schema(self):
        """cell_id 里带 smoke 也算冒烟（自证信号之一）。"""
        cell = self.live_cell()
        cell['cell_id'] = 'cell-smoke-0001'
        self.assertTrue(PROBE._is_smoke_cell(cell))

    def test_live_cell_is_not_mistaken_for_smoke(self):
        """正常 cell 不能被误判成冒烟。"""
        self.assertFalse(PROBE._is_smoke_cell(self.live_cell()))

    def test_smoke_detection_does_not_look_into_handoff_log(self):
        """handoff_log 里带 smoke 字样**不足以**判定 —— 只看 cell 自身的 schema。"""
        cell = self.live_cell()
        cell['handoff_log'] = [{'context': {'intent': {
            'schema': 'agent-cell-smoke-intent/v1'}}}]
        self.assertFalse(PROBE._is_smoke_cell(cell))


class LivenessModeTests(WorkspaceFixture):
    """`--mode liveness` 的接线与渲染。"""

    def _run(self, extra):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--workspace-root', str(self.ws)] + extra)
        return rc, out.getvalue(), err.getvalue()

    def test_liveness_mode_emits_the_verdict(self):
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        rc, out, _e = self._run(['--mode', 'liveness'])
        self.assertEqual(rc, 0)
        self.assertIn('RUNTIME_ZERO', out)
        self.assertIn('真 0', out)

    def test_liveness_mode_does_not_claim_missing_readings(self):
        """liveness 模式没读读数产物 —— 不能说成「读数产物：缺失」。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        _rc, out, _e = self._run(['--mode', 'liveness'])
        self.assertNotIn('读数产物：缺失', out)

    def test_json_has_liveness_section(self):
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}')
        _rc, out, _e = self._run(['--mode', 'liveness', '--json'])
        data = json.loads(out)
        self.assertIn('liveness', data)
        self.assertEqual(data['liveness']['verdict'], PROBE.VERDICT_ZERO)

    def test_liveness_leaves_no_write_side_effects(self):
        """只读性：liveness 路径也不能落任何文件（守不变量 ③）。"""
        self.write_runtime_src()
        self.write_writer_state(cell_states='{}',
                                published=[{'cell_id': 'cell-001', 'content': 'x'}])
        before = self.snapshot_tree()
        self._run(['--mode', 'liveness', '--json'])
        self.assertEqual(self.snapshot_tree(), before, "liveness 留下了写副作用")


class PathDivergenceExitCodeTests(WorkspaceFixture):
    def _run(self, extra):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--workspace-root', str(self.ws)] + extra)
        return rc, out.getvalue(), err.getvalue()

    def test_divergence_returns_5(self):
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text('ROOT = Path(__file__).resolve().parents[3]\n', encoding='utf-8')
        rc, _o, err = self._run(['--fail-on-path-divergence'])
        self.assertEqual(rc, 5)
        self.assertIn('分叉', err)

    def test_no_divergence_returns_0(self):
        rc, _o, _e = self._run(['--fail-on-path-divergence'])
        self.assertEqual(rc, 0)

    def test_render_calls_out_the_divergence(self):
        """分叉必须在人读的输出里喊出来 —— 只有 JSON 里的一个布尔值没人会看。"""
        src = self.ws / 'projects' / 'omo' / 'src' / 'omo' / 'resident' / 'cell_state.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text('ROOT = Path(__file__).resolve().parents[3]\n', encoding='utf-8')
        rc, out, _e = self._run([])
        self.assertEqual(rc, 0)
        self.assertIn('分叉', out)
        self.assertIn('运行时状态目录', out)


class ExitCodeTests(WorkspaceFixture):
    """CI 闸：过期 → 2；读不到 → 3。"""

    def _run(self, argv):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            rc = PROBE.main(argv + ['--workspace-root', str(self.ws)])
        return rc, buf_out.getvalue(), buf_err.getvalue()

    def test_fail_on_stale_returns_2(self):
        self.write_brief(brief('2020-01-01T00:00:00+00:00'))
        rc, _o, err = self._run(['--fail-on-stale'])
        self.assertEqual(rc, 2)
        self.assertIn('过期', err)

    def test_fail_on_unreadable_returns_3(self):
        self.write_brief(brief('2026-10-22T00:00:00+00:00'))
        rc, _o, err = self._run(['--fail-on-unreadable'])
        self.assertEqual(rc, 3)
        self.assertIn('读不到', err)

    def test_clean_readings_return_0(self):
        self.write_brief(brief(
            '2026-10-22T00:00:00+00:00',
            agent_cells={'available': True, 'total': 2, 'active': 1},
            persistent_roles={'available': True, 'total': 1, 'verdict': 'OK'},
        ))
        rc, _o, _e = self._run(['--fail-on-unreadable'])
        self.assertEqual(rc, 0)

    def test_json_output_is_machine_readable(self):
        self.write_brief(brief('2026-10-22T00:00:00+00:00'))
        rc, out, _e = self._run(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('readings', data)
        self.assertIn('wiring', data)


class ReadOnlyTests(WorkspaceFixture):
    """只读性：探针跑完不能留下任何写副作用（守不变量 ③）。"""

    def test_probe_writes_nothing(self):
        self.write_brief(brief('2026-10-22T00:00:00+00:00'))
        self.write_writer_state(published=[{'cell_id': 'cell-001', 'content': 'x'}])
        before = self.snapshot_tree()
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            PROBE.main(['--workspace-root', str(self.ws), '--json'])
        self.assertEqual(self.snapshot_tree(), before, "探针留下了写副作用")

    def test_probe_does_not_invoke_verifiers(self):
        """verifier 会写状态 —— 探针绝不能调它。"""
        ssot = self.ws / 'bin' / 'ssot'
        ssot.mkdir(parents=True)
        marker = ssot / 'agent-cell-semantic-smoke.py'
        marker.write_text('#!/bin/sh\ntouch "$PWD/VERIFIER_WAS_RUN"\n', encoding='utf-8')
        self.write_brief(brief('2026-10-22T00:00:00+00:00'))
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
            PROBE.main(['--workspace-root', str(self.ws), '--json'])
        self.assertFalse((self.ws / 'VERIFIER_WAS_RUN').exists(),
                         "探针调用了会写状态的 verifier")


if __name__ == '__main__':
    unittest.main()

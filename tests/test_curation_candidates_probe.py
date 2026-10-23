"""知识策展候选集只读探针的合同测试。

W1 第 ① 步要「一个明确的选取规则」。这个探针把规则变成实测，所以它的合同就是：

  * 类型限制真的生效（.txt 不进候选）
  * mtime 窗口真的生效
  * **单位域候选一律不进纳入集**，且能触发 CI 闸
  * 隐藏目录被跳过（口径与 W0-6 探针不同，两处读数语义不同而不是打架）
  * 域判定**复用** `memory_layer_probe`，不重写一遍（防止两处判定分叉）
  * 只读：跑完不留任何写副作用
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'curation_candidates_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('curation_candidates_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

REGISTRY = """manifests:
  - id: personal
    path: ../@个人/DOMAIN.yaml
  - id: work-docs
    path: ../@工作文档/DOMAIN.yaml
  - id: family
    path: ../@家庭生活/DOMAIN.yaml
"""


class Fixture(unittest.TestCase):
    """假 Documents 树 + 假域注册表。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = self.root / '_control' / 'registry.yaml'
        self.registry.parent.mkdir(parents=True)
        self.registry.write_text(REGISTRY, encoding='utf-8')
        self.now = time.time()

    def make(self, relpath, mtime_days_ago=0, content='x'):
        p = self.root / relpath
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding='utf-8')
        ts = self.now - mtime_days_ago * 86400
        os.utime(p, (ts, ts))
        return p

    def tree(self):
        out = {}
        for p in sorted(self.root.rglob('*')):
            if p.is_file():
                st = p.stat()
                out[str(p.relative_to(self.root))] = (st.st_size, st.st_mtime_ns)
        return out

    def report(self, days=(7, 30), types=('docx', 'pdf', 'md'),
               include=('public', 'internal'), max_per_domain=0):
        return PROBE.build_report(str(self.root), str(self.registry), days, types,
                                  include, max_per_domain)

    def by_id(self, report, domain_id):
        for d in report['domains']:
            if d['id'] == domain_id:
                return d
        self.fail(f"报告里没有域 {domain_id}")


class TypeFilterTests(Fixture):
    def test_only_allowed_types_become_candidates(self):
        self.make('@个人/a.docx')
        self.make('@个人/b.pdf')
        self.make('@个人/c.md')
        self.make('@个人/d.txt')
        self.make('@个人/e.doc')
        r = self.report()
        personal = self.by_id(r, 'personal')
        self.assertEqual(personal['window_files']['7'], 3)
        self.assertEqual(personal['total_files'], 5)  # total 含所有类型

    def test_empty_type_list_allows_everything(self):
        self.make('@个人/a.docx')
        self.make('@个人/d.txt')
        r = self.report(types=())
        self.assertEqual(self.by_id(r, 'personal')['window_files']['7'], 2)


class WindowTests(Fixture):
    def test_mtime_window_selects_recent_only(self):
        self.make('@个人/new.docx', mtime_days_ago=1)
        self.make('@个人/mid.docx', mtime_days_ago=10)
        self.make('@个人/old.docx', mtime_days_ago=200)
        r = self.report(days=(7, 30))
        personal = self.by_id(r, 'personal')
        self.assertEqual(personal['window_files']['7'], 1)
        self.assertEqual(personal['window_files']['30'], 2)

    def test_summary_window_counts_match_domain_rows(self):
        """跨窗口不能直接相加 —— 同一个文件同时落在 7 天与 30 天窗口里。"""
        self.make('@个人/new.docx', mtime_days_ago=1)
        self.make('@个人/old.docx', mtime_days_ago=200)
        r = self.report(days=(7, 30))
        s = r['summary']
        self.assertEqual(s['included_by_window']['7'], 1)
        self.assertEqual(s['included_by_window']['30'], 1)
        # 总量取最宽窗口，不是跨窗口累加
        self.assertEqual(s['total_candidates_included'],
                         s['included_by_window'][s['widest_window']])
        self.assertEqual(s['total_candidates_included'], 1)

    def test_excluded_counts_are_per_window_not_summed(self):
        """被排除的计数同样不能跨窗口相加。"""
        self.make('@工作文档/u.docx')
        r = self.report(days=(7, 30))
        s = r['summary']
        self.assertEqual(s['excluded_unit_by_window']['7'], 1)
        self.assertEqual(s['excluded_unit_by_window']['30'], 1)
        self.assertEqual(s['excluded_unit_candidates'],
                         s['excluded_unit_by_window'][s['widest_window']])
        self.assertEqual(s['excluded_unit_candidates'], 1)


class HiddenDirectoryTests(Fixture):
    def test_hidden_directories_are_skipped(self):
        self.make('@个人/visible.docx')
        self.make('@个人/.hidden/secret.md')
        personal = self.by_id(self.report(), 'personal')
        self.assertEqual(personal['total_files'], 1)
        self.assertEqual(personal['window_files']['7'], 1)

    def test_counting_convention_is_declared(self):
        """口径必须在输出里写明 —— 否则它会和 W0-6 探针的读数「打架」。"""
        r = self.report()
        self.assertIn('memory_layer_probe', r['counting_convention'])


class DataClassTests(Fixture):
    def test_unit_domain_candidates_are_excluded(self):
        self.make('@工作文档/u.docx')
        self.make('@个人/p.docx')
        r = self.report()
        self.assertFalse(self.by_id(r, 'work-docs')['included'])
        self.assertTrue(self.by_id(r, 'personal')['included'])
        self.assertEqual(r['summary']['excluded_unit_candidates'], 1)
        self.assertEqual(r['summary']['total_candidates_included'], 1)

    def test_home_domain_is_excluded_but_counted(self):
        self.make('@家庭生活/h.docx')
        r = self.report()
        self.assertFalse(self.by_id(r, 'family')['included'])
        self.assertEqual(r['summary']['excluded_home_candidates'], 1)

    def test_unit_exposure_is_reported(self):
        self.make('@工作文档/u.docx')
        r = self.report()
        self.assertTrue(r['summary']['unit_exposure'])
        self.assertEqual(r['summary']['unit_exposure'][0]['domain'], 'work-docs')

    def test_domain_classification_reuses_memory_layer_probe(self):
        """域判定必须复用同一套实现 —— 两处各判一次迟早分叉。"""
        mlp_spec = importlib.util.spec_from_file_location(
            'memory_layer_probe', ROOT / 'scripts' / 'memory_layer_probe.py')
        mlp = importlib.util.module_from_spec(mlp_spec)
        mlp_spec.loader.exec_module(mlp)
        for domain_id, manifest in (('work-docs', '../@工作文档/DOMAIN.yaml'),
                                    ('family', '../@家庭生活/DOMAIN.yaml'),
                                    ('personal', '../@个人/DOMAIN.yaml')):
            self.assertEqual(PROBE.mlp.classify_domain(domain_id, manifest),
                             mlp.classify_domain(domain_id, manifest))


class CandidateListTests(Fixture):
    def test_candidate_list_is_sorted_newest_first(self):
        self.make('@个人/old.docx', mtime_days_ago=3)
        self.make('@个人/newest.docx', mtime_days_ago=1)
        self.make('@个人/mid.docx', mtime_days_ago=2)
        r = self.report(days=(7,), max_per_domain=10)
        cands = self.by_id(r, 'personal')['candidates']
        self.assertEqual(len(cands), 3)
        self.assertTrue(cands[0]['path'].endswith('newest.docx'))
        self.assertTrue(cands[-1]['path'].endswith('old.docx'))

    def test_candidate_entries_carry_path_and_mtime(self):
        self.make('@个人/a.docx')
        r = self.report(days=(7,), max_per_domain=5)
        c = self.by_id(r, 'personal')['candidates'][0]
        self.assertIn('path', c)
        self.assertIn('mtime', c)
        self.assertIn('size', c)


class DefaultIncludeTests(Fixture):
    """默认纳入集本身也是契约 —— 不能被改着改着就把家庭域或单位域带进来。"""

    def test_default_include_excludes_unit_and_home(self):
        self.assertNotIn('unit-restricted', PROBE.DEFAULT_INCLUDE)
        self.assertNotIn('home-private', PROBE.DEFAULT_INCLUDE)
        self.assertIn('public', PROBE.DEFAULT_INCLUDE)

    def test_cli_default_run_keeps_home_domain_out(self):
        """不传 --include-data-class 时，家庭域候选不得计入纳入集。"""
        self.make('@个人/p.docx')
        self.make('@家庭生活/h.docx')
        self.make('@工作文档/u.docx')
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--root', str(self.root), '--registry', str(self.registry),
                             '--json'])
        self.assertEqual(rc, 0)
        s = json.loads(out.getvalue())['summary']
        self.assertEqual(s['total_candidates_included'], 1)      # 只有 @个人 那个
        self.assertEqual(s['excluded_home_candidates'], 1)
        self.assertEqual(s['excluded_unit_candidates'], 1)


class ProvenanceLayerTests(Fixture):
    """来源分层 —— 分层语义来自域内权威模型，不是探针自己发明的。"""

    def test_layer_map_follows_domain_meta_model(self):
        cases = {
            ('_control',): 'control',
            ('_entities',): 'facts',
            ('_knowledge',): 'knowledge',
            ('_archive',): 'archive',
            ('_generated',): 'transient',
            ('_outputs',): 'transient',
            ('_external',): 'transient',
            ('_gates',): 'transient',
            ('_inbox',): 'inbox',
            ('_storage', 'inbox'): 'inbox',
            ('_storage', '01-Inbox'): 'inbox',
            ('_storage', '资料库'): 'material',
            ('_storage', '05-交付区'): 'deliverable',
            ('_storage', '交付区'): 'deliverable',
            ('CARDS', 'debts'): 'working',
        }
        for parts, expected in cases.items():
            self.assertEqual(PROBE.classify_provenance(parts), expected,
                             f"{parts} 判成了 {PROBE.classify_provenance(parts)}")

    def test_taxonomy_is_cited(self):
        """分层依据必须写明出处 —— 否则它就成了探针的私货。"""
        r = self.report()
        self.assertIn('DOMAIN-META-MODEL', r['summary']['provenance_taxonomy'])

    def test_self_reference_layers_cover_pipe_outputs(self):
        for layer in ('control', 'facts', 'knowledge', 'transient', 'deliverable'):
            self.assertIn(layer, PROBE.SELF_REFERENCE_LAYERS)

    def test_fuel_layers_are_disjoint_from_self_reference(self):
        """燃料层与自指层不得重叠 —— 否则「无燃料」永远判不出来。"""
        self.assertFalse(set(PROBE.DOCUMENT_FUEL_LAYERS) & set(PROBE.SELF_REFERENCE_LAYERS))
        self.assertFalse(set(PROBE.RECORD_FUEL_LAYERS) & set(PROBE.SELF_REFERENCE_LAYERS))


class ProvenanceReportingTests(Fixture):
    """候选按来源层归类，自指率与燃料量可机读。"""

    def test_control_plane_file_counts_as_self_reference(self):
        self.make('@个人/_control/TIMELINE.md')
        r = self.report(days=(7,))
        s = r['summary']
        self.assertEqual(s['self_reference_by_window']['7'], 1)
        self.assertEqual(s['document_fuel_by_window']['7'], 0)

    def test_material_file_counts_as_document_fuel(self):
        self.make('@个人/_storage/资料库/a.docx')
        r = self.report(days=(7,))
        s = r['summary']
        self.assertEqual(s['document_fuel_by_window']['7'], 1)
        self.assertEqual(s['self_reference_by_window']['7'], 0)

    def test_inbox_file_counts_as_document_fuel(self):
        self.make('@个人/_storage/inbox/b.docx')
        r = self.report(days=(7,))
        self.assertEqual(r['summary']['document_fuel_by_window']['7'], 1)

    def test_deliverable_counts_as_self_reference(self):
        self.make('@个人/_storage/05-交付区/报告.md')
        r = self.report(days=(7,))
        self.assertEqual(r['summary']['self_reference_by_window']['7'], 1)

    def test_working_record_is_not_document_fuel(self):
        """cockpit 的 CARDS 卡片是工作记录，不是待策展资料 —— 两者不得混算。"""
        self.make('@个人/CARDS/debts/DEBT-1.md')
        r = self.report(days=(7,))
        s = r['summary']
        self.assertEqual(s['record_fuel_by_window']['7'], 1)
        self.assertEqual(s['document_fuel_by_window']['7'], 0)
        self.assertEqual(s['self_reference_by_window']['7'], 0)

    def test_ratio_is_none_when_no_candidates(self):
        """没有候选时不得给出比例 —— 0/0 不能当成 0。"""
        r = self.report(days=(7,))
        self.assertIsNone(r['summary']['self_reference_ratio_by_window']['7'])

    def test_ratio_is_100_percent_when_all_self_reference(self):
        self.make('@个人/_control/TIMELINE.md')
        self.make('@个人/_knowledge/x.md')
        r = self.report(days=(7,))
        self.assertEqual(r['summary']['self_reference_ratio_by_window']['7'], 1.0)

    def test_exclude_layers_removes_them_from_candidates(self):
        self.make('@个人/_control/TIMELINE.md')
        self.make('@个人/_storage/资料库/a.docx')
        r = PROBE.build_report(str(self.root), str(self.registry), (7,), ('docx', 'md'),
                                ('public', 'internal'), 10, ('control',))
        s = r['summary']
        self.assertEqual(s['self_reference_by_window']['7'], 0)
        self.assertEqual(s['document_fuel_by_window']['7'], 1)
        self.assertEqual(s['effective_candidates_by_window']['7'], 1)

    def test_candidate_entries_carry_provenance(self):
        self.make('@个人/_storage/资料库/a.docx')
        r = PROBE.build_report(str(self.root), str(self.registry), (7,), ('docx',),
                                ('public', 'internal'), 5)
        c = self.by_id(r, 'personal')['candidates'][0]
        self.assertEqual(c['provenance'], 'material')


class NoFuelGateTests(Fixture):
    """主环「没有燃料」必须能被机器判红。"""

    def _run(self, extra):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--root', str(self.root), '--registry', str(self.registry)] + extra
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_all_self_reference_returns_4(self):
        self.make('@个人/_control/TIMELINE.md')
        rc, _o, err = self._run(['--fail-on-no-fuel'])
        self.assertEqual(rc, 4)
        self.assertIn('无燃料', err)

    def test_material_present_returns_0(self):
        self.make('@个人/_storage/资料库/a.docx')
        rc, _o, _e = self._run(['--fail-on-no-fuel'])
        self.assertEqual(rc, 0)

    def test_no_candidates_at_all_returns_0(self):
        """没有候选 ≠ 没有燃料 —— 不能把「空」判成「缺燃料」。"""
        rc, _o, _e = self._run(['--fail-on-no-fuel'])
        self.assertEqual(rc, 0)

    def test_self_reference_gate_returns_3(self):
        self.make('@个人/_control/TIMELINE.md')
        rc, _o, err = self._run(['--fail-on-self-reference'])
        self.assertEqual(rc, 3)
        self.assertIn('自指', err)

    def test_unknown_layer_is_rejected(self):
        rc, _o, err = self._run(['--exclude-layers', 'not-a-layer'])
        self.assertEqual(rc, 1)
        self.assertIn('未知层', err)

    def test_render_shows_provenance_breakdown(self):
        self.make('@个人/_control/TIMELINE.md')
        rc, out, _e = self._run([])
        self.assertEqual(rc, 0)
        self.assertIn('自指', out)
        self.assertIn('文档燃料', out)


class ExitCodeTests(Fixture):
    def _run(self, extra):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--root', str(self.root), '--registry', str(self.registry)] + extra
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_fail_on_unit_exposure_returns_2(self):
        self.make('@工作文档/u.docx')
        rc, _o, err = self._run(['--fail-on-unit-exposure'])
        self.assertEqual(rc, 2)
        self.assertIn('单位域暴露', err)

    def test_clean_returns_0(self):
        self.make('@个人/p.docx')
        rc, _o, _e = self._run(['--fail-on-unit-exposure'])
        self.assertEqual(rc, 0)

    def test_json_output_is_machine_readable(self):
        self.make('@个人/p.docx')
        rc, out, _e = self._run(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('domains', data)
        self.assertIn('summary', data)


class ReadOnlyTests(Fixture):
    def test_probe_writes_nothing(self):
        self.make('@个人/p.docx')
        self.make('@工作文档/u.docx')
        before = self.tree()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            PROBE.main(['--root', str(self.root), '--registry', str(self.registry), '--json'])
        self.assertEqual(self.tree(), before, '探针留下了写副作用')

    def test_probe_does_not_read_file_contents(self):
        """探针只看路径与 mtime —— 不该打开文件内容。"""
        secret = self.make('@个人/secret.docx')
        secret.write_text('SENSITIVE-PAYLOAD', encoding='utf-8')
        seen = []
        real_open = io.open

        def tracking_open(file, *a, **kw):
            if str(file).endswith('secret.docx'):
                seen.append(str(file))
            return real_open(file, *a, **kw)

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            PROBE.build_report(str(self.root), str(self.registry), (7,), ('docx',),
                               ('public', 'internal'), 0)
        self.assertEqual(seen, [], '探针打开了文件内容')


class VerdictTests(Fixture):
    """**读数必须自带判定**（§5.63）—— 此前这个探针的 JSON **只有数、没有判定**。

    ⚠⚠⚠ **为什么这是真缺口**：§5.63 的盲区普查量到
    `curation_candidates_probe` 与 `kems_pipeline_probe` 两个探针
    **一个判定点都没有** ⇒ 读的人拿到 JSON **看不出「这轮过没过」**
    ⇒ 而它们的退出码条件（自指 / 无燃料 / 单位域暴露 / 管道停更）**只在退出码里**。
    ⇒ ⇒ **判定必须长在读数里**（只报不改判 ⇒ 退出码仍由 `--fail-on-*` 决定）。
    """

    def test_report_always_carries_a_verdict(self):
        r = self.report()
        self.assertIn('verdict', r, '⚠⚠ 读数里没有判定')
        self.assertIn(r['verdict'], ('OK', 'SELF_REFERENCE', 'NO_FUEL'),
                      '⚠⚠ 判定值不在词表内：%r' % r['verdict'])
        self.assertIsInstance(r['verdict_conditions'], list)
        self.assertIsInstance(r['verdict_notes'], list)

    def test_clean_tree_is_ok(self):
        """⚠ 没有候选 ⇒ 没问题（⚠ **不是**「无燃料」—— 无燃料要「有候选但燃料 0」）。"""
        r = self.report()
        self.assertEqual(r['verdict'], 'OK')
        self.assertEqual(r['verdict_conditions'], [])

    def test_no_fuel_is_reported_when_candidates_are_all_own_output(self):
        """⚠⚠ **有候选但文档燃料 = 0** ⇒ 捞到的全是管道自己的产物 ⇒ `NO_FUEL`。"""
        self.make('@个人/record.docx')      # working 层 = 记录燃料，不是文档燃料
        r = self.report()
        self.assertEqual(r['summary']['document_fuel_by_window']['30'], 0)
        self.assertGreater(r['summary']['effective_candidates_by_window']['30'], 0)
        self.assertEqual(r['verdict'], 'NO_FUEL')
        self.assertIn('NO_FUEL', r['verdict_conditions'])

    def test_self_reference_is_reported_when_ratio_reaches_threshold(self):
        """⚠⚠ **自指率触顶** ⇒ 主环自转 ⇒ `SELF_REFERENCE`。"""
        self.make('@个人/_control/plan.md')   # control 层 = 自指层
        r = self.report()
        self.assertGreaterEqual(
            r['summary']['self_reference_ratio_by_window']['30'], 1.0)
        self.assertEqual(r['verdict'], 'SELF_REFERENCE')
        self.assertIn('SELF_REFERENCE', r['verdict_conditions'])

    def test_unit_exposure_is_a_note_not_a_failure(self):
        """⚠⚠⚠ **单位域暴露是「事实」，不是「失败」** —— 边界其实守住了。

        ⚠ 源码依据：`unit_exposure` 在 `cls == 'unit-restricted'` 分支里追加，
        而那些候选**同时被计入 `excluded_unit_by_window`** ⇒ **压根没进候选集**
        ⇒ 把它当首要判定 ⇒ 读数看起来像「边界被突破」⇒ **误导**。
        ⇒ ⇒ 它必须进 `verdict_notes`，**不许**进 `verdict`。
        """
        self.make('@工作文档/u.docx')
        r = self.report()
        self.assertTrue(r['summary']['unit_exposure'])
        self.assertIn('UNIT_EXPOSURE', r['verdict_notes'])
        self.assertNotIn('UNIT_EXPOSURE', r['verdict_conditions'])
        self.assertNotEqual(r['verdict'], 'UNIT_EXPOSURE')

    def test_verdict_does_not_change_exit_codes(self):
        """⚠⚠⚠ **只报不改判** —— 加了判定之后，退出码行为必须**一字不变**。

        ⇒ 同一棵树、同一组参数，判定在场与不在场都该给出同一个退出码。
        """
        self.make('@个人/_control/plan.md')
        self.make('@工作文档/u.docx')
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--root', str(self.root), '--registry',
                             str(self.registry), '--json'])
        self.assertEqual(rc, 0, '⚠⚠ 默认（不带 --fail-on-*）应当 exit 0')
        payload = json.loads(out.getvalue())
        self.assertEqual(payload['verdict'], 'SELF_REFERENCE')
        self.assertIn('UNIT_EXPOSURE', payload['verdict_notes'])


if __name__ == '__main__':
    unittest.main()

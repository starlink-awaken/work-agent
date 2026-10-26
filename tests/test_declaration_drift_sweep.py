"""**本机声明巡检器**（§5.108）的合同测试 —— ⚠ **hermetic**。

⚠⚠⚥ **这一份测试钉住的是什么**（§5.108 的实测踩过的坑）：

① ⚠ **探针名 → 文件名** —— ⚠⚠⚥ **实测：去掉了 `_probe.py` 后缀却没补回去**
   ⇒ ⇒ **拼出 `agent_cell.py` 这种不存在的文件** ⇒ ⇒ **13 个探针全「没跑起来」**
   ⇒ ⇒ ⚠ **而巡检器还「跑完了」（28 秒）⇒ 报告还挺像样** ⇒ ⇒ **假绿**。

② ⚠ **路径粒度** —— ⚠⚠⚥ **上一版只报「哪个探针漂了」**
   ⇒ ⇒ **「认领了但本机读不到」那条路径不会被点名** ⇒ ⇒ **洞藏在总数里**。

③ ⚠ **洞不许被算成「一致」** —— ⚠⚠⚥ **探针跑不起来 = 不可判**（§5.60）
   ⇒ ⇒ **不许进 `match_count`**。

④ ⚠ **别台的声明不许在这里判红**（§5.80 ③-2）。

⑤ ⚠ **巡检器不许自己重算判定** —— ⚠ **判定只有一份**（共享实现那份）
   ⇒ ⇒ **它只搬运探针自己算出来的状态**。

⚠⚠⚥⚠⚣ **全程 hermetic**：⚠ **不跑真探针**（runner 可注入）、⚠ **不读真方案文档**
（plan_path 可注入）、⚠ **不扫真仓**（claim_map 可注入）、⚠ **不碰主机**。
"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'scripts')
sys.path.insert(0, SCRIPTS)

import declaration_drift_sweep as SWEEP  # noqa: E402

NODE = 'Mac-mini'
OTHER = 'mbp'


def _check(path, state, declared=None, measured=None):
    return {'path': path, 'state': state, 'declared': declared, 'measured': measured}


def _result(name, checks=(), status='ok', verdict='CONSISTENT', error='',
            drift=False):
    return {'probe': name, 'status': status, 'verdict': verdict, 'drift': drift,
            'detail': '', 'error': error, 'checks': list(checks),
            'other_machine': [], 'not_mine': []}


# ⚠⚠⚥ **形状必须与真文档一致**（§5.82）：§0.1 是 `### 0.1`（三级标题）
#   ⇒ ⇒ **结束锚是下一个 `## `**；§7 是 `## 7.` ⇒ ⇒ **结束锚是 `## 8.`**
PLAN = "\n".join([
    "# 方案",
    "",
    "### 0.1 一页底片",
    "",
    "〔机检 `alpha.one=1` `alpha.two=2` @Mac-mini〕"
    "〔机检 `beta.only=3` @mbp〕",
    "",
    "## 5.99 过程记录（**不在口径区**）",
    "",
    "〔机检 `ghost.path=999` @Mac-mini〕",
    "",
    "## 7. 度量表",
    "",
    "| 指标 | 现在 |",
    "|---|---|",
    "| α | 〔机检 `alpha.one=1` @Mac-mini〕 |",
    "",
    "## 8. 不做什么",
    "",
])


class TestProbeInventory(unittest.TestCase):
    """① ⚠ **探针清单必须与实物逐字对得上**（否则整轮全是「没跑起来」）。"""

    def test_every_probe_name_maps_to_a_real_file(self):
        names = SWEEP.probe_names(SCRIPTS)
        self.assertTrue(names, '⚠⚠⚥ 探针清单是空的')
        missing = [n for n in names
                   if not os.path.exists(os.path.join(SCRIPTS, n + '.py'))]
        self.assertEqual(
            missing, [],
            '⚠⚠⚥ **这些探针名拼不出真文件** ⇒ ⇒ 整轮全是「没跑起来」'
            '（⚠ **实测踩过：去掉了 `_probe.py` 却没补回去**）\n%s' % missing)

    def test_probe_list_equals_the_real_probe_files(self):
        on_disk = sorted(fn[:-len('.py')] for fn in os.listdir(SCRIPTS)
                         if fn.endswith('_probe.py'))
        self.assertEqual(SWEEP.probe_names(SCRIPTS), on_disk)

    def test_script_that_executes_the_code_under_test_is_excluded(self):
        names = SWEEP.probe_names(SCRIPTS)
        self.assertNotIn('rehearse_card_migration', names,
                         '⚠⚠⚥ **它会执行被检查的代码** ⇒ 绝不进巡检清单')

    def test_the_sweep_itself_is_not_counted_as_a_probe(self):
        """⚠ **巡检器是元工具，不是探针** ⇒ ⇒ **探针数不许因为它变成 14**。"""
        names = SWEEP.probe_names(SCRIPTS)
        self.assertNotIn('declaration_drift_sweep', names)


class TestDeclaredUniverse(unittest.TestCase):
    """② ⚠ **声明的解析走共享实现**（§5.82/§5.84）⇒ 只扫「当前口径区」。"""

    def _universe(self, text=PLAN, node=NODE):
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False,
                                         encoding='utf-8') as fh:
            fh.write(text)
            path = fh.name
        try:
            return SWEEP.declared_universe(path, node)
        finally:
            os.unlink(path)

    def test_mine_and_other_are_split_by_machine(self):
        uni = self._universe()
        self.assertEqual(sorted(uni['mine']), ['alpha.one', 'alpha.two'])
        self.assertEqual(sorted(uni['other']), ['beta.only'])

    def test_process_section_is_not_scanned(self):
        uni = self._universe()
        self.assertNotIn('ghost.path', uni['mine'])

    def test_conflicting_declaration_is_detected(self):
        # ⚠ **冲突必须写在「当前口径区」里**（§7 的表内）⇒ ⇒ **写在外面不算数**
        text = PLAN.replace(
            '| α | 〔机检 `alpha.one=1` @Mac-mini〕 |',
            '| α | 〔机检 `alpha.one=1` @Mac-mini〕 |\n'
            '| β | 〔机检 `alpha.one=7` @Mac-mini〕 |')
        self.assertNotEqual(text, PLAN, '⚠ **夹具必须真的插进去了一行**')
        uni = self._universe(text)
        self.assertEqual([c['path'] for c in uni['conflicts']], ['alpha.one'])

    def test_unreadable_plan_document_is_reported_not_swallowed(self):
        uni = SWEEP.declared_universe('/nonexistent/plan.md', NODE)
        self.assertEqual(uni['mine'], {})
        self.assertTrue(uni['error'], '⚠⚠⚥ **读不到方案文档必须被报出来**')


class TestClassifyPaths(unittest.TestCase):
    """③ ⚠ **路径粒度** —— 六态，一个都不许混。"""

    def _rows(self, checks_by_probe, claim_map, universe=None):
        uni = universe or {'mine': {'alpha.one': [1], 'alpha.two': [2]},
                           'other': {}, 'duplicates': [], 'conflicts': []}
        results = [_result(name, checks) for name, checks in checks_by_probe.items()]
        return {r['path']: r for r in
                SWEEP.classify_paths(uni, results, claim_map, NODE)}

    def test_matching_path(self):
        rows = self._rows(
            {'p': [_check('alpha.one', 'MATCH', 1, 1)]},
            {'alpha.one': ['p.py']})
        self.assertEqual(rows['alpha.one']['state'], 'MATCH')
        self.assertEqual(rows['alpha.one']['measured'], 1)

    def test_drifted_path(self):
        rows = self._rows(
            {'p': [_check('alpha.one', 'MISMATCH', 1, 7)]},
            {'alpha.one': ['p.py']})
        self.assertEqual(rows['alpha.one']['state'], 'MISMATCH')

    def test_unreadable_path_is_named(self):
        """⚠⚠⚥ **这条是本波的核心**：认领了、但本机读不到 ⇒ **必须点名到路径**。"""
        rows = self._rows(
            {'p': [_check('alpha.one', 'UNREADABLE', 1, None)]},
            {'alpha.one': ['p.py']})
        self.assertEqual(rows['alpha.one']['state'], 'UNREADABLE')
        self.assertEqual(rows['alpha.one']['probe'], 'p')

    def test_unclaimed_path(self):
        rows = self._rows({'p': []}, {})
        self.assertEqual(rows['alpha.one']['state'], 'UNCLAIMED')

    def test_probe_that_never_ran_is_not_green(self):
        """⚠⚠⚥ **探针跑不起来 = 不可判**（§5.60）⇒ ⇒ **不许算成「一致」**。"""
        results = [_result('p', status='undecidable', error='timeout')]
        uni = {'mine': {'alpha.one': [1]}, 'other': {}, 'duplicates': [],
               'conflicts': []}
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'PROBE_UNRUN')

    def test_probe_that_ran_without_reporting_the_path(self):
        results = [_result('p', [])]
        uni = {'mine': {'alpha.one': [1]}, 'other': {}, 'duplicates': [],
               'conflicts': []}
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'NOT_REPORTED')

    def test_claim_map_and_probe_disagree(self):
        results = [_result('p', [_check('alpha.one', 'UNKNOWN_METRIC', 1, None)])]
        uni = {'mine': {'alpha.one': [1]}, 'other': {}, 'duplicates': [],
               'conflicts': []}
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'CLAIM_MISMATCH')

    def test_worst_state_wins(self):
        """⚠⚠⚥ **一条路径上只要有人说「读不到」，它就不许被报成「对上了」**。"""
        results = [_result('p', [_check('alpha.one', 'MATCH', 1, 1)]),
                   _result('q', [_check('alpha.one', 'UNREADABLE', 1, None)])]
        uni = {'mine': {'alpha.one': [1]}, 'other': {}, 'duplicates': [],
               'conflicts': []}
        rows = SWEEP.classify_paths(uni, results,
                                    {'alpha.one': ['p.py', 'q.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'UNREADABLE')

    def test_conflicting_declaration_is_its_own_state(self):
        uni = {'mine': {'alpha.one': [1, 7]}, 'other': {}, 'duplicates': [],
               'conflicts': [{'path': 'alpha.one', 'machine': NODE,
                              'values': [1, 7]}]}
        results = [_result('p', [_check('alpha.one', 'MATCH', 1, 1)])]
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'CONFLICT')

    def test_other_machine_declaration_never_becomes_a_row(self):
        """⚠⚠⚥ **别台的声明在本机不可判**（§5.80 ③-2）⇒ ⇒ **不许进路径行**。"""
        uni = {'mine': {'alpha.one': [1]}, 'other': {'beta.only': {OTHER: 3}},
               'duplicates': [], 'conflicts': []}
        results = [_result('p', [_check('alpha.one', 'MATCH', 1, 1)])]
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual([r['path'] for r in rows], ['alpha.one'])

    def test_sweep_copies_the_probe_verdict_instead_of_recomputing(self):
        """⚠⚠⚥⚠⚣ **判定只有一份**（共享实现那份）⇒ ⇒ **本文件不许自己重算**。

        ⚠ **这条判据故意用「探针说 MATCH、但声明与实测不等」的夹具**
        ⇒ ⇒ **如果巡检器自己重算，它会报 MISMATCH** ⇒ ⇒ **那就分叉了**。
        """
        results = [_result('p', [_check('alpha.one', 'MATCH', 1, 99)])]
        uni = {'mine': {'alpha.one': [1]}, 'other': {}, 'duplicates': [],
               'conflicts': []}
        rows = SWEEP.classify_paths(uni, results, {'alpha.one': ['p.py']}, NODE)
        self.assertEqual(rows[0]['state'], 'MATCH')
        self.assertEqual(rows[0]['measured'], 99)


class TestSummary(unittest.TestCase):
    """④ ⚠ **漂移 / 洞 / 一致** 三个数必须分开。"""

    def _summary(self, states):
        rows = [{'path': 'p%d' % i, 'state': s, 'declared': 1, 'measured': 1,
                 'probe': 'x', 'owners': ['x'], 'machine': NODE, 'reason': ''}
                for i, s in enumerate(states)]
        return SWEEP.summarise(rows, universe={'other': {}}, results=[])

    def test_three_counters_are_separate(self):
        s = self._summary([SWEEP.ST_MATCH, SWEEP.ST_MATCH, SWEEP.ST_MISMATCH,
                            SWEEP.ST_UNREADABLE, SWEEP.ST_UNCLAIMED])
        self.assertEqual(s['match_count'], 2)
        self.assertEqual(s['drift_count'], 1)
        self.assertEqual(s['hole_count'], 2)

    def test_conflict_counts_as_drift_not_as_hole(self):
        s = self._summary([SWEEP.ST_CONFLICT])
        self.assertEqual(s['drift_count'], 1)
        self.assertEqual(s['hole_count'], 0)

    def test_probe_failure_is_not_counted_as_match(self):
        s = self._summary([SWEEP.ST_PROBE_UNRUN, SWEEP.ST_NOT_REPORTED])
        self.assertEqual(s['match_count'], 0)
        self.assertEqual(s['hole_count'], 2)


class TestRender(unittest.TestCase):
    """⑤ ⚠ **洞与漂移必须被点名到路径**（不许藏在总数里）。"""

    def test_render_names_the_unreadable_path(self):
        rows = [{'path': 'dispatch.fleet_token_gap', 'state': SWEEP.ST_UNREADABLE,
                 'declared': 2, 'measured': None, 'probe': 'bot_dispatch_probe',
                 'owners': ['bot_dispatch_probe'], 'machine': NODE, 'reason': ''}]
        s = SWEEP.summarise(rows, universe={'other': {}}, results=[])
        text = SWEEP.render(s, rows)
        self.assertIn('dispatch.fleet_token_gap', text)
        self.assertIn('洞', text)

    def test_render_names_the_drifted_path(self):
        rows = [{'path': 'alpha.one', 'state': SWEEP.ST_MISMATCH, 'declared': 1,
                 'measured': 7, 'probe': 'x', 'owners': ['x'], 'machine': NODE,
                 'reason': ''}]
        s = SWEEP.summarise(rows, universe={'other': {}}, results=[])
        text = SWEEP.render(s, rows)
        self.assertIn('alpha.one', text)
        self.assertIn('漂了', text)


class TestExitCodes(unittest.TestCase):
    """⑥ ⚠ **退出码的形状**：0 / 3 / 4。"""

    def _run(self, argv, checks, claim_map=None, universe_text=PLAN):
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False,
                                         encoding='utf-8') as fh:
            fh.write(universe_text)
            path = fh.name
        try:
            out, err = io.StringIO(), io.StringIO()
            import contextlib
            # ⚠⚠⚥ **必须点名要跑哪个探针** —— ⚠ **否则 `main` 会按实物列出 13 个探针**
            #   ⇒ ⇒ **注入的 runner 会被叫 13 次、探针名却对不上认领图**
            #   ⇒ ⇒ **全部落成「探针没跑起来」⇒ 断言全部落空（假绿）**
            argv = list(argv) + ['--probe', 'p']
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = SWEEP.main(
                    argv,
                    runner=lambda name: _result(name, checks),
                    plan_path=path,
                    claim_map=claim_map if claim_map is not None else {},
                    node=NODE)
            return rc, out.getvalue(), err.getvalue()
        finally:
            os.unlink(path)

    def test_clean_run_exits_zero(self):
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'MATCH', 1, 1),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        self.assertEqual(rc, SWEEP.EXIT_OK)

    def test_drift_exits_three(self):
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'MISMATCH', 1, 7),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        self.assertEqual(rc, SWEEP.EXIT_LOCAL_DRIFT)
        self.assertIn('漂', err)

    def test_hole_alone_is_not_red_by_default(self):
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'UNREADABLE', 1, None),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        self.assertEqual(rc, SWEEP.EXIT_OK)

    def test_hole_is_red_when_explicitly_asked(self):
        rc, out, err = self._run(
            ['--json', '--fail-on-hole'],
            [_check('alpha.one', 'UNREADABLE', 1, None),
             _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        self.assertEqual(rc, SWEEP.EXIT_HOLE)

    def test_json_output_carries_paths_and_summary(self):
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'MATCH', 1, 1),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('paths', data)
        self.assertEqual(sorted(p['path'] for p in data['paths']),
                         ['alpha.one', 'alpha.two'])
        self.assertEqual(data['summary']['machine_node'], NODE)

    def test_list_mode_prints_probe_names_and_exits_zero(self):
        out = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(out):
            rc = SWEEP.main(['--list'])
        self.assertEqual(rc, SWEEP.EXIT_OK)
        self.assertIn('plan_coverage_probe', out.getvalue())


if __name__ == '__main__':
    unittest.main()

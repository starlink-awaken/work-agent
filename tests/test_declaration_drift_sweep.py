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

import ast
import io
import json
import os
import shutil
import sys
import tempfile
import time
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


class TestUndecidableVerdicts(unittest.TestCase):
    """⚠⚠⚥⚠⚣ **§5.109：文档有没有承认本机这些洞** —— ⚠ **逐路径、逐机器**。

    ⚠⚥⚠ **它把「文档的错」与「机器的错」分开**：
    ⚠ **文档写着一个核不了的数 ⇒ 文档的错**（⇒ 判红）
    ⚠ **文档写着「不可判」⇒ 机器的错**（⇒ 洞 ⇒ 该修机器）
    """

    def _rows(self, path='a.b', state=SWEEP.ST_UNREADABLE):
        return [{'path': path, 'state': state, 'declared': 36, 'measured': None,
                 'probe': 'p', 'owners': ['p'], 'machine': NODE, 'reason': ''}]

    def test_a_hole_the_document_denies_is_unacknowledged(self):
        out = SWEEP.undecidable_verdicts(self._rows(), {'mine': {'a.b': [36]}})
        self.assertEqual(out['count_unacknowledged'], 1)
        self.assertEqual(out['unacknowledged'][0]['path'], 'a.b')

    def test_a_hole_the_document_admits_is_acknowledged(self):
        out = SWEEP.undecidable_verdicts(self._rows(),
                                          {'mine': {'a.b': [SWEEP.UNDECIDABLE_VALUE]}})
        self.assertEqual(out['count_unacknowledged'], 0)
        self.assertEqual(out['count_acknowledged'], 1)
        self.assertEqual(out['acknowledged'][0]['path'], 'a.b')

    def test_a_probe_that_never_ran_is_a_hole_too(self):
        """⚠⚠⚥ **探针没跑起来 ⇒ 那也是一个洞**（⚠ **MBP 的 `card_records_probe`
        直接崩 ⇒ 那 5 条路径正是这一类**）⇒ ⇒ **文档没承认它 ⇒ 照样要报**。

        ⚠⚥ **少了这一条 ⇒ ⇒ 崩掉的探针所声明的那些路径 ⇒ 文档可以一直撒谎**。
        """
        rows = [{'path': 'a.b', 'state': SWEEP.ST_PROBE_UNRUN, 'declared': 36,
                 'measured': None, 'probe': 'p', 'owners': ['p'],
                 'machine': NODE, 'reason': ''}]
        out = SWEEP.undecidable_verdicts(rows, {'mine': {'a.b': [36]}})
        self.assertEqual(out['count_unacknowledged'], 1)
        self.assertEqual(out['unacknowledged'][0]['state'], SWEEP.ST_PROBE_UNRUN)

    def test_a_consistent_path_is_not_a_hole_at_all(self):
        rows = [{'path': 'a.b', 'state': SWEEP.ST_MATCH, 'declared': 36,
                 'measured': 36, 'probe': 'p', 'owners': ['p'],
                 'machine': NODE, 'reason': ''}]
        out = SWEEP.undecidable_verdicts(rows, {'mine': {'a.b': [36]}})
        self.assertEqual(out['count_unacknowledged'], 0)
        self.assertEqual(out['count_acknowledged'], 0)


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

    def test_render_splits_the_duty_of_every_hole(self):
        """⚠⚠⚥⚠⚣ **§5.109：责任方必须【逐路径】标在洞那一段里**。

        ⚠⚠⚥ **为什么不许另起一段标责任方**（⚠ **#59 波实测踩到**）：
        ⚠ **两处点名 ⇒ ⇒ 尺子只钉住其中一处 ⇒ ⇒ 杀了一处还有一处 ⇒ ⇒ 漏网**
        ⇒ ⇒ ⚠ **实测：`S5108_11`（render 藏起洞）从 16/16 掉到 15/16**
        ⇒ ⇒ ✅ **⇒ 洞只在一段里被点名**（路径 ＋ 原因 ＋ 认领 ＋ 责任方）
        """
        rows = [{'path': 'alpha.one', 'state': SWEEP.ST_UNREADABLE,
                 'declared': 1, 'measured': None, 'probe': 'x',
                 'owners': ['x'], 'machine': NODE, 'reason': '读不到'},
                {'path': 'alpha.two', 'state': SWEEP.ST_UNREADABLE,
                 'declared': SWEEP.UNDECIDABLE_VALUE, 'measured': None,
                 'probe': 'x', 'owners': ['x'], 'machine': NODE,
                 'reason': '读不到'}]
        s = SWEEP.summarise(
            rows, universe={'mine': {'alpha.one': [1],
                                     'alpha.two': [SWEEP.UNDECIDABLE_VALUE]}},
            results=[])
        text = SWEEP.render(s, rows)
        self.assertIn('alpha.one', text)
        self.assertIn('alpha.two', text)
        self.assertIn('文档没承认这个洞', text)
        self.assertIn('文档已承认', text)
        # ⚠⚠⚥ **逐路径 ⇒ ⇒ 责任方不许张冠李戴**
        for line in text.splitlines():
            if 'alpha.one' in line:
                self.assertIn('文档没承认', line)
            if 'alpha.two' in line:
                self.assertIn('文档已承认', line)

    def test_render_still_shows_the_reason_and_the_owner(self):
        """⚠ **合并成一段之后，「原因」与「认领」不许丢**。

        ⚠⚠⚥ **§5.109 那两段只印了路径与声明值** ⇒ ⇒ ⚠ **若照抄，就会把
        「为什么读不到」「谁认领的」弄丢** ⇒ ⇒ ⚠ **那是信息损失**
        ⇒ ⇒ ✅ **⇒ 合并之后必须把这两样一起带上来**。
        """
        rows = [{'path': 'alpha.one', 'state': SWEEP.ST_UNREADABLE,
                 'declared': 1, 'measured': None, 'probe': 'x',
                 'owners': ['x_probe'], 'machine': NODE,
                 'reason': '目录不可读'}]
        s = SWEEP.summarise(rows, universe={'other': {}}, results=[])
        text = SWEEP.render(s, rows)
        self.assertIn('目录不可读', text)
        self.assertIn('x_probe', text)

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
                # ⚠⚠⚥⚠▣ **⚠ §5.172：必须带 `--no-write`** ——
                #   ⚠ 巡检器现在也是【采集器】⇒ ⇒ **会写仓外状态目录**
                #   ⇒ ⇒ **⇒ 合同测试不许写真机**（⚠ §5.170 的形状判据认它）
                rc = SWEEP.main(
                    argv + ['--no-write'],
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
        """⚠ **文档承认了（声明写着「不可判」）⇒ ⇒ 那是【机器】的错 ⇒ ⇒ 默认不判红**。

        ⚠⚥⚠ **对照**：⚠ **文档没承认 ⇒ 判红（exit 3）** —— ⚠ **那是【文档】的错**。
        """
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'UNREADABLE', 1, None),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']},
            universe_text=PLAN.replace(
                '`alpha.one=1`', '`alpha.one=%s`' % SWEEP.UNDECIDABLE_VALUE))
        self.assertEqual(rc, SWEEP.EXIT_OK)

    def test_hole_is_red_when_explicitly_asked(self):
        rc, out, err = self._run(
            ['--json', '--fail-on-hole'],
            [_check('alpha.one', 'UNREADABLE', 1, None),
             _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']},
            universe_text=PLAN.replace(
                '`alpha.one=1`', '`alpha.one=%s`' % SWEEP.UNDECIDABLE_VALUE))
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

    def test_an_unacknowledged_hole_exits_three(self):
        """⚠⚠⚥ **文档在断言一个本机核不了的数 ⇒ 判红**（§5.109）。

        ⚠ **与「洞」分开**：⚠ **洞（exit 4）是机器的错**，
        ⚠ **而这一条是【文档】的错** ⇒ ⇒ **两件事、两把尺子**。
        """
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'UNREADABLE', 1, None),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']})
        self.assertEqual(rc, SWEEP.EXIT_LOCAL_DRIFT,
                         '⚠⚠⚥ **文档没承认这个洞 ⇒ 必须判红**')
        self.assertIn('alpha.one', err)

    def test_an_acknowledged_hole_is_not_red_by_default(self):
        """⚠ **文档写了「不可判」⇒ ⇒ 那是【机器】的错** ⇒ ⇒ **默认不判红**。"""
        rc, out, err = self._run(
            ['--json'], [_check('alpha.one', 'UNREADABLE', 1, None),
                         _check('alpha.two', 'MATCH', 2, 2)],
            claim_map={'alpha.one': ['p.py'], 'alpha.two': ['p.py']},
            universe_text=PLAN.replace(
                '`alpha.one=1`', '`alpha.one=%s`' % SWEEP.UNDECIDABLE_VALUE))
        self.assertEqual(rc, SWEEP.EXIT_OK)

    def test_list_mode_prints_probe_names_and_exits_zero(self):
        out = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(out):
            # ⚠⚠⚥⚠▣ **⚠ §5.172：带 `--no-write`**（⚠ 巡检器也是采集器 ⇒ ⇒ 会写真机）
            rc = SWEEP.main(['--list', '--no-write'])
        self.assertEqual(rc, SWEEP.EXIT_OK)
        self.assertIn('plan_coverage_probe', out.getvalue())


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.115：探针跑过了 ⇒ 它的报告就是真相**
# ══════════════════════════════════════════════════════════════════════
#
# ⚠ **探针是【先打印报告、再按门禁退出】的** ⇒ ⇒ **退出码非 0 ≠ 「它没跑起来」**
# ⇒ ⇒ ⚠ **旧行为**：退出码非 0 ⇒ ⇒ **整份报告被丢掉**
# ⇒ ⇒ ⚠ **⇒ 那些它【明明读到了】的声明也跟着变成「洞」**
# ⇒ ⇒ ⚠ **⇒ 而这恰好发生在【挂载又挂了】的时候** ⇒ ⇒ **最需要读数的时候读数没了**


class TestProbeReportSurvivesExitCode(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.115：退出码只是【门禁标志】，不是【丢弃报告的借口】**。"""

    def _fake_probe(self, body):
        import tempfile
        d = tempfile.mkdtemp(prefix='s5115-')
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        path = os.path.join(d, 'fake_probe.py')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(body)
        return d

    REPORT = (
        'import json\n'
        'print(json.dumps({"declared_vs_measured": {'
        '"verdict": "CONSISTENT", "detail": "", "checks": ['
        '{"path": "alpha.one", "state": "MATCH", "declared": 1, "measured": 1}'
        '], "other_machine": [], "not_mine": []}}))\n'
        'raise SystemExit(%d)\n'
    )

    def test_nonzero_exit_keeps_the_report(self):
        """⚠⚠⚥⚠▣ **退出码 5（不可判）⇒ 报告照样算数**。"""
        d = self._fake_probe(self.REPORT % 5)
        res = SWEEP.run_probe('fake_probe', d)
        self.assertEqual(res['status'], 'ok',
                         '⚠⚠⚥ **探针跑过了 ⇒ 它的报告就是真相**')
        self.assertTrue(res['undecidable'],
                        '⚠⚠⚥ **「跑了但说不可判」必须被单独记**')
        self.assertEqual(res['exit_code'], 5)
        self.assertEqual(len(res['checks']), 1,
                         '⚠⚠⚥⚠▣ **那些它【明明读到了】的声明不许跟着变成「洞」**')
        self.assertEqual(res['checks'][0]['state'], 'MATCH')

    def test_zero_exit_is_not_flagged_undecidable(self):
        d = self._fake_probe(self.REPORT % 0)
        res = SWEEP.run_probe('fake_probe', d)
        self.assertEqual(res['status'], 'ok')
        self.assertFalse(res['undecidable'])
        self.assertEqual(res['exit_code'], 0)

    def test_a_crash_still_counts_as_not_run(self):
        """⚠⚠⚥ **真的没有报告 ⇒ 那是「没跑起来」**（⚠ 不许被这次改动带坏）。"""
        d = self._fake_probe('raise SystemExit(1)\n')
        res = SWEEP.run_probe('fake_probe', d)
        self.assertNotEqual(res['status'], 'ok')
        self.assertIn('not_json', res['error'])

    def test_summary_separates_undecidable_from_failed(self):
        """⚠⚠⚥⚠▣ **「没跑起来」与「跑了但说不可判」责任方不一样**（§5.109）。"""
        results = [
            _result('ok_probe', [_check('alpha.one', 'MATCH', 1, 1)]),
            dict(_result('slow_probe'), status='ok', undecidable=True,
                 exit_code=5),
            _result('dead_probe', [], status='undecidable', error='timeout'),
        ]
        s = SWEEP.summarise([], universe={'other': {}}, results=results)
        self.assertEqual(s['probes_ran'], 2)
        self.assertEqual(s['probes_failed'], 1)
        self.assertEqual(s['probes_undecidable'], 1)
        self.assertEqual(s['undecidable_probes'][0]['probe'], 'slow_probe')
        self.assertEqual(s['undecidable_probes'][0]['exit_code'], 5)

    def test_render_names_the_undecidable_probe(self):
        """⚠⚠⚥⚠▣ **「它说不可判」必须被点名**（⚠ 混进「没跑起来」⇒ 责任方就错了）。"""
        results = [dict(_result('slow_probe'), status='ok', undecidable=True,
                        exit_code=5)]
        s = SWEEP.summarise([], universe={'other': {}}, results=results)
        text = SWEEP.render(s, [])
        self.assertIn('slow_probe', text)
        self.assertIn('不可判', text)

    def test_a_reported_path_is_still_evaluated(self):
        """⚠⚠⚥⚠▣ **探针说不可判 ⇒ 它【读到的那几条】照常核**。"""
        d = self._fake_probe(self.REPORT % 5)
        res = SWEEP.run_probe('fake_probe', d)
        rows = SWEEP.classify_paths(
            {'mine': {'alpha.one': [1]}, 'other': {}, 'conflicts': []},
            [res], {'alpha.one': ['fake_probe.py']}, NODE)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['state'], SWEEP.ST_MATCH,
                         '⚠⚠⚥⚠▣ **读到的那一条必须是 MATCH**'
                         '（⚠ 旧行为：整条变成「洞」）')


if __name__ == '__main__':
    unittest.main()


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.113：巡检器跑探针这一层也必须有界**
# ══════════════════════════════════════════════════════════════════════
#
# ⚠ **实测（2026-10-27 · MBP）**：`curation_candidates_probe` 卡在
# ⚠ `~/Documents` 的 readdir 上 ⇒ ⇒ ⚠ **`subprocess.run(timeout=)` 杀不掉它**
# ⇒ ⇒ ⚠ **POSIX 上 `subprocess.run` 超时后调 `process.wait()`（无限等）**
# ⇒ ⇒ ⚠⚠⚥ **⇒ 巡检器自己跟着挂死**（⚠ **实测挂了 17 分钟没返回**）
# ⇒ ⇒ ✅ **⇒ 改用共享实现 `scripts/_bounded_read.py`**（⚠ **杀完就走，放弃回收**）

HAS_FIFO = hasattr(os, 'mkfifo')


class BoundedRunnerContract(unittest.TestCase):
    """**「读探针的那一层」也得有界**（§5.113）。"""

    def test_the_sweep_uses_the_shared_bounded_runner(self):
        """⚠⚠⚥⚠▣⚠▣ **⚠ 这条判据在 CI 上【只能靠形状】** ——
        ⚠ **「不可中断的 I/O」在 CI 上造不出来**（⚠ **`SIGKILL` 打得动 FIFO 读**）
        ⇒ ⇒ ⚠ **⇒ 只能钉住【不许用那个形状】**（⚠ **而那个形状已被实测证伪**）。

        ⚠ **实测**：⚠ **`subprocess.run(timeout=)` 在 POSIX 上超时后
        ⚠ `process.wait()`（无限等）** ⇒ ⇒ ⚠ **探针卡死 ⇒ 巡检器一起挂死**
        （⚠ **实测 17 分钟**）⇒ ⇒ ⚠ **所以它不许再出现**。
        """
        with open(os.path.join(SCRIPTS, 'declaration_drift_sweep.py'),
                  encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('_br.run_bounded(',
                      source,
                      '⚠⚠⚥ **巡检器跑探针必须走共享实现** —— ⚠ '
                      '**`subprocess.run(timeout=)` 会把巡检器一起拖死**'
                      '（⚠ 实测 17 分钟）')
        # ⚠⚠⚥ **判据要看【真实调用】，不是看文本** ——
        #   ⚠ **注释里写着 `subprocess.run(timeout=)` 是【解释为什么不用它】**
        #   ⇒ ⇒ ⚠ **按文本判 ⇒ 那条解释自己会把判据弄红** ⇒ ⇒ ⚠ **那就假红了**
        #   ⇒ ⇒ ✅ **⇒ 用 AST 只数【真的调用】**
        calls = [node for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute)
                 and node.func.attr == 'run'
                 and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'subprocess']
        self.assertEqual(calls, [],
                         '⚠⚠⚥⚠▣ **不许再用 `subprocess.run(timeout=)`** —— ⚠ '
                         '**POSIX 上它超时后 `process.wait()`（无限等）** ⇒ ⇒ '
                         '**探针卡在不可中断 I/O 里时，巡检器跟着挂死**'
                         '（⚠ 实测 17 分钟）')

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的探针」')
    def test_a_hanging_probe_comes_back_as_undecidable(self):
        """⚠⚠⚥⚠▣ **探针卡死 ⇒ 巡检器必须【有界地返回】，并报「不可判」** ——
        ⚠ **不许把「探针没跑起来」说成「没事」**（⚠ §5.60）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, 'hang.fifo')
            os.mkfifo(fifo)
            probe = os.path.join(tmp, 'hangprobe.py')
            with open(probe, 'w', encoding='utf-8') as handle:
                handle.write('import os, sys\n'
                             'fd = os.open(%r, os.O_RDONLY)\n'
                             'os.close(fd)\n' % fifo)
            started = time.time()
            res = SWEEP.run_probe('hangprobe', tmp, timeout=2)
            elapsed = time.time() - started
            self.assertEqual(res['status'], 'undecidable')
            self.assertEqual(res['error'], 'timeout')
            self.assertLess(elapsed, 30,
                            '⚠ **巡检器不许被一个卡死的探针拖住** ⇒ ⇒ '
                            '**它必须自己回来**')


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.172：采集产物** —— ⚠ 「声明面」这个输入第一次真的存在
# ══════════════════════════════════════════════════════════════════════
#
# ⚠⚠⚥⚠▣ **⚠ 为什么这一族要单测** ——
#   ⚠ **实测（§5.172）**：⚠ `red_attribution_audit` 要的那份采集产物
#   ⇒ ⇒ **全仓没有任何一处产出它** ⇒ ⇒ **⇒ 那条判据永远 `SKIPPED`**
#   ⇒ ⇒ **⇒ 而它的合同测试的夹具注释写着「同实际采集器一致」**
#   ⇒ ⇒ **⇒ 而那个【实际采集器】此前不存在** ⇒ ⇒ **⇒ 夹具验的是一个虚构的形状**
#   ⇒ ⇒ **⇒ 所以本族测的就是「生产者真的产出【消费者要的那个形状】」**
class TestCollectArtifact(unittest.TestCase):
    """⚠ **落一份采集快照**（⚠ 仓外 · 按次分目录 · 留存引 `_retention`）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa172-collect-')
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _results(self):
        """⚠ **一轮跑完的结果**（⚠ 带上原始载荷 ⇒ ⇒ 那就是采集产物的原料）。"""
        payload = {'declared_vs_measured': {
            'verdict': 'CONSISTENT',
            'checks': [{'path': 'alpha.one', 'state': 'MATCH',
                        'declared': 1, 'measured': 1}]},
            'provenance': {'measured_from': '2026-11-02T00:00:00Z'}}
        return [{'probe': 'alpha_probe', 'status': 'ok', 'verdict': 'CONSISTENT',
                 'drift': False, 'detail': '', 'error': '', 'checks': [],
                 'other_machine': [], 'not_mine': [],
                 'argv': ['python', 'scripts/alpha_probe.py', '--json'],
                 'exit_code': 0, 'payload': payload}]

    def test_snapshot_dir_name_carries_the_stamp(self):
        """⚠ **目录名带时刻戳**（⚠ 靠名字就能排出「最新那一份」）。"""
        out = SWEEP.write_collect(self._results(), self.tmp,
                                  stamp='2026-11-02T00:00:00Z')
        self.assertEqual(out['name'], 'faces-20261102T000000Z')
        self.assertTrue(os.path.isdir(out['path']))

    def test_one_file_per_probe_named_after_the_probe(self):
        """⚠⚠⚥ **文件名口径 = `<探针名>.py.json`**（⚠ 消费者按 `探针名 + '.py'` 找）。"""
        out = SWEEP.write_collect(self._results(), self.tmp,
                                  stamp='2026-11-02T00:00:00Z')
        path = os.path.join(out['path'], 'alpha_probe.py.json')
        self.assertTrue(os.path.isfile(path), '⚠ 采集产物没落成 %s' % path)

    def test_the_file_carries_the_shape_the_consumer_expects(self):
        """⚠⚠⚥⚠▣ **形状必须与消费者对齐**（⚠ `argv` / `returncode` / `payload`）。"""
        out = SWEEP.write_collect(self._results(), self.tmp,
                                  stamp='2026-11-02T00:00:00Z')
        path = os.path.join(out['path'], 'alpha_probe.py.json')
        with open(path, encoding='utf-8') as fh:
            body = json.load(fh)
        self.assertEqual(sorted(body.keys()), ['argv', 'payload', 'returncode'])
        self.assertEqual(body['returncode'], 0)
        self.assertIn('declared_vs_measured', body['payload'])
        self.assertTrue(body['payload']['declared_vs_measured']['checks'])

    def test_the_consumer_can_read_what_the_producer_wrote(self):
        """⚠⚠⚥⚠▣⚠▣ **本波最关键的一条** ——
        ⚠ **生产者产出的那份 ⇒ ⇒ 消费者读得出来**
        ⇒ ⇒ **⇒ 于是 §5.154 那条合同测试的夹具【第一次真的像生产里的东西】**
        """
        import red_attribution_audit as RAA
        out = SWEEP.write_collect(self._results(), self.tmp,
                                  stamp='2026-11-02T00:00:00Z')
        collected = RAA._collect_payloads(out['path'])
        self.assertIn('alpha_probe.py', collected)
        found = RAA._mismatch_paths(collected['alpha_probe.py'])
        self.assertIsNotNone(found, '⚠ 消费者读不出声明面')
        self.assertEqual(found[0], [])

    def test_a_probe_without_a_payload_is_skipped_not_faked(self):
        """⚠⚠⚥ **采不到的那一个 ⇒ ⇒ 跳过并写出来**（⚠ 不许造一份空的）。"""
        results = self._results()
        results.append({'probe': 'beta_probe', 'status': 'undecidable',
                        'error': 'timeout', 'checks': []})
        out = SWEEP.write_collect(results, self.tmp, stamp='2026-11-02T00:00:00Z')
        self.assertEqual(out['written'], ['alpha_probe.py.json'])
        self.assertEqual(out['skipped'][0]['probe'], 'beta_probe')
        self.assertFalse(os.path.isfile(
            os.path.join(out['path'], 'beta_probe.py.json')))

    def test_each_run_gets_its_own_directory(self):
        """⚠⚠⚥⚠▣ **每次一份、各自一份目录** ——
        ⚠ **为什么**：⚠ 「今天没采到某个探针」⇒ ⇒ **必须是【今天那份里就没有它】**
        ⇒ ⇒ **⇒ 若平铺 ⇒ ⇒ 昨天那个文件会被当成今天的** ⇒ ⇒ **假绿**
        """
        first = SWEEP.write_collect(self._results(), self.tmp,
                                    stamp='2026-11-02T00:00:00Z')
        second = SWEEP.write_collect(self._results(), self.tmp,
                                     stamp='2026-11-03T00:00:00Z')
        self.assertNotEqual(first['path'], second['path'])
        self.assertTrue(os.path.isdir(first['path']))

    def test_old_snapshots_are_pruned_and_the_pruning_is_reported(self):
        """⚠⚠⚥ **留存封顶 ＋ 剪了哪几个必须写出来**（⚠ 不许静默删）。"""
        for stamp in ('2026-10-30T00:00:00Z', '2026-10-31T00:00:00Z',
                      '2026-11-01T00:00:00Z'):
            SWEEP.write_collect(self._results(), self.tmp, stamp=stamp)
        out = SWEEP.write_collect(self._results(), self.tmp,
                                  stamp='2026-11-02T00:00:00Z', keep=2)
        self.assertTrue(out['retention']['pruned'])
        self.assertEqual(out['retention']['keep'], 2)
        remaining = [n for n in os.listdir(self.tmp) if n.startswith('faces-')]
        self.assertEqual(len(remaining), 2)

    def test_unwritable_out_dir_is_reported_not_swallowed(self):
        """⚠⚠⚥ **写不了 ⇒ ⇒ 把原因写出来**（⚠ 不许假装写了）。"""
        # ⚠ **造一个【不可能建出来】的落点**（⚠ 它的爹是一个文件）
        blocker = os.path.join(self.tmp, 'blocker')
        with open(blocker, 'w', encoding='utf-8') as fh:
            fh.write('not a directory')
        out = SWEEP.write_collect(self._results(),
                                  os.path.join(blocker, 'collect'),
                                  stamp='2026-11-02T00:00:00Z')
        self.assertIsNone(out['path'])
        self.assertTrue(out['reason'])

    def test_the_no_write_flag_writes_nothing(self):
        """⚠⚠⚥⚠▣ **`--no-write` ⇒ ⇒ 一个字节都不许落**（⚠ §5.170 的形状判据）。"""
        out = io.StringIO()
        import contextlib
        with contextlib.redirect_stdout(out):
            rc = SWEEP.main(['--list', '--probe', 'p', '--no-write',
                             '--collect-dir', self.tmp])
        self.assertEqual(rc, SWEEP.EXIT_OK)
        self.assertEqual([n for n in os.listdir(self.tmp)
                          if n.startswith('faces-')], [])


class TestProbeKeepsItsRawPayload(unittest.TestCase):
    """⚠⚠⚥⚠▣⚠▣ **§5.172：探针跑完之后，【原始载荷】必须留下来** ——

    ⚠⚠⚥ **⚠ 为什么这一族单独测** ——
      ⚠ **实测（变异层 `s5160`）**：⚠ `S5160_13`（⚠「原始载荷被丢掉」）**MISSED**
      ⇒ ⇒ **⇒ 尺子缺牙**：⚠ 上一族的测试都是**直接手搓结果**喂给 `write_collect`
      ⇒ ⇒ **⇒ 于是【探针 → 载荷 → 落盘】那一段根本没人走**
      ⇒ ⇒ **⇒ 而那一段正是根因所在**
      ⇒ ⇒ **⇒ MISSED 先问「尺子够不够用」⇒ ⇒ **尺子补一颗牙**
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa172-payload-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.script = os.path.join(self.tmp, 'fake_probe.py')
        with open(self.script, 'w', encoding='utf-8') as fh:
            fh.write('import json, sys\n'
                     'print(json.dumps({"declared_vs_measured": '
                     '{"verdict": "CONSISTENT", "checks": '
                     '[{"path": "a.one", "state": "MATCH"}]}, '
                     '"provenance": {"measured_from": "2026-11-02T00:00:00Z"}}))\n')

    def test_the_raw_payload_is_kept_when_asked(self):
        """⚠⚠⚥ **要落采集产物 ⇒ ⇒ 原始载荷必须留着**（⚠ 不许只留重塑过的结论）。"""
        res = SWEEP.run_probe('fake_probe', self.tmp, keep_payload=True)
        self.assertEqual(res['status'], 'ok')
        self.assertIn('payload', res)
        self.assertIn('declared_vs_measured', res['payload'])
        self.assertTrue(res['payload']['declared_vs_measured']['checks'])

    def test_the_payload_is_not_kept_by_default(self):
        """⚠ **默认不留**（⚠ 报告保持轻 ⇒ ⇒ 载荷只落盘那一次）。"""
        res = SWEEP.run_probe('fake_probe', self.tmp)
        self.assertNotIn('payload', res)

    def test_the_kept_payload_is_what_the_collect_writer_writes(self):
        """⚠⚠⚥⚠▣ **【探针 → 载荷 → 落盘】那一段要真的走得通**（⚠ 变异层 `s5160` 的那颗牙）。"""
        res = SWEEP.run_probe('fake_probe', self.tmp, keep_payload=True)
        results = [dict(res, argv=['python', 'fake_probe.py', '--json'])]
        out = SWEEP.write_collect(results, self.tmp, stamp='2026-11-02T00:00:00Z')
        path = os.path.join(out['path'], 'fake_probe.py.json')
        self.assertTrue(os.path.isfile(path), '⚠ 采集产物没落成 %s' % path)
        with open(path, encoding='utf-8') as fh:
            body = json.load(fh)
        self.assertTrue(body['payload']['declared_vs_measured']['checks'])
        # ⚠⚠⚥ **⇒ ⇒ 消费者读得出来**（⚠ 这一段此前【没人走】⇒ ⇒ 就是根因）
        import red_attribution_audit as RAA
        collected = RAA._collect_payloads(out['path'])
        self.assertIn('fake_probe.py', collected)
        self.assertIsNotNone(RAA._mismatch_paths(collected['fake_probe.py']))

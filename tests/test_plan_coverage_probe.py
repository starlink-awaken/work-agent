"""方案自审探针的合同测试。

这个探针把「**声明与执行之间的缝隙**」用在**方案自身** ——
所以它自己的合同测试必须格外严：**它一旦误报，方案就会开始骗人**。

要守住的不变量：
  * 归属必须**可靠**（散文里按「最近提及」归属不可靠 ——
    策展条目里**复用**了记忆层探针，会把退出码记到别人头上）
  * 「读不到」与「真的是 0」必须分开
  * 只读：不写任何文件、不执行任何被检查的脚本、不跑测试
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'plan_coverage_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('plan_coverage_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

# §5.x → 它服务的 §4.y（**照抄方案里的真实归属**；None = 不归属任何角度）
REAL_S5 = {
    '5.13': None, '5.14': '4.5', '5.15': '4.1', '5.16': '4.4',
    '5.17': '4.8', '5.18': '4.8', '5.19': '4.1', '5.20': '4.3',
    '5.21': '4.8', '5.22': '4.2', '5.23': '4.6', '5.24': '4.3',
    '5.25': '4.8', '5.26': '4.7', '5.27': '4.9', '5.28': '4.5',
    '5.30': '4.10',
}

# §4 角度 → 它的「主读数」小节（**照抄方案里的真实归属**）
ANGLE_PRIMARY = {
    '4.1': '5.15', '4.2': '5.22', '4.3': '5.20', '4.4': '5.16',
    '4.5': '5.28', '4.6': '5.23', '4.7': '5.26', '4.8': '5.25',
    '4.9': '5.27', '4.10': '5.30',
}


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.repo = self.base / 'repo'
        (self.repo / 'scripts').mkdir(parents=True)
        (self.repo / 'tests').mkdir(parents=True)
        (self.repo / 'docs').mkdir(parents=True)

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def make_probe(self, name='x_probe', tests=3, exit_codes=(2,)):
        """造一个探针（脚本 + 测试文件）。"""
        body = '\n'.join('    return %d' % c for c in exit_codes)
        self.write('scripts/%s.py' % name, 'def main():\n%s\n' % body)
        self.write('tests/test_%s.py' % name,
                   '\n'.join('def test_%d():\n    assert True\n' % i
                             for i in range(tests)))

    def make_agents(self, text):
        self.write('AGENTS.md', text)

    def _plan(self, body):
        return ('## 4. 九个角度\n\n'
                '### 4.1 模型\n%s\n\n'
                '### 4.2 Agent\n%s\n\n'
                '## 5. 三个波次\n\n### 5.1 x\n这里提到 `scripts/other_probe.py`\n'
                % body)

    def make_plan(self, body=('- 纯文字\n', '- 纯文字\n')):
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', self._plan(body))

    def audit(self):
        return PROBE.audit(str(self.repo))

    def run_cli(self, extra=()):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--root', str(self.repo)] + list(extra))
        return rc, out.getvalue(), err.getvalue()


class ReferenceTests(Fixture):
    def test_missing_reference_is_reported(self):
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - `python3 scripts/gone_probe.py` —— 说明\n')
        self.make_probe()
        r = self.audit()
        self.assertEqual(len(r['missing_references']), 1)
        self.assertEqual(r['missing_references'][0]['path'], 'scripts/gone_probe.py')

    def test_existing_reference_is_ok(self):
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.make_probe()
        self.assertEqual(self.audit()['summary']['missing_references'], 0)

    def test_cross_repo_path_is_not_checked(self):
        """跨仓引用（`projects/runtime/scripts/...`）机器判定不了 —— 不该报错。"""
        self.make_agents('- 条目：\n'
                         '  - `projects/runtime/scripts/kems-v3/kems-follow.py:163` —— 说明\n'
                         '  - `local-ops/lib/test_all.py` —— 说明\n')
        self.make_probe()
        self.assertEqual(self.audit()['summary']['missing_references'], 0)


class RegistrationTests(Fixture):
    def test_unregistered_probe_is_reported(self):
        """存在但没登记 = 幽灵能力（没人知道怎么用）。"""
        self.make_probe('x_probe')
        self.make_probe('y_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        r = self.audit()
        self.assertEqual([u['probe'] for u in r['unregistered_probes']],
                         ['y_probe'])

    def test_registered_probe_is_ok(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.assertEqual(self.audit()['summary']['unregistered_probes'], 0)

    def test_probe_without_contract_test_is_reported(self):
        """**没有合同测试的探针是静默的洞** —— 它照样能跑、照样出读数，
        但没人守着它的行为。"""
        self.make_probe('x_probe')
        self.write('scripts/y_probe.py', 'def main():\n    return 2\n')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        r = self.audit()
        self.assertEqual(r['probes_without_test'], ['y_probe'])
        self.assertTrue(r['summary']['drifted'])

    def test_probe_with_contract_test_is_ok(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        r = self.audit()
        self.assertEqual(r['summary']['probes_without_test'], 0)


class CountClaimTests(Fixture):
    def test_matching_count_is_not_drift(self):
        self.make_probe('x_probe', tests=7)
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **7 项** · 退出码 2\n')
        r = self.audit()
        self.assertEqual(r['summary']['current_claims_mismatched'], 0)

    def test_mismatched_count_is_drift(self):
        self.make_probe('x_probe', tests=7)
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **9 项** · 退出码 2\n')
        r = self.audit()
        self.assertEqual(r['summary']['current_claims_mismatched'], 1)
        self.assertTrue(r['summary']['drifted'])

    def test_overstated_count_is_flagged(self):
        """方案说多了 = 有人删了测试或探针退化 —— 危险方向，必须单独标出来。"""
        self.make_probe('x_probe', tests=7)
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **99 项** · 退出码 2\n')
        r = self.audit()
        self.assertEqual(r['summary']['count_claims_overstated'], 1)

    def test_claim_is_attributed_to_the_blocks_probe(self):
        """声明归**块内第一个**探针 —— 不能被块里提到的其他探针抢走。"""
        self.make_probe('x_probe', tests=3)
        self.make_probe('y_probe', tests=99)
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - 复用 `scripts/y_probe.py` 做判定\n'
                         '  - **登记**：合同测试 **3 项**\n')
        r = self.audit()
        claims = [c for c in r['test_count_claims'] if c['probe'] == 'x_probe']
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]['actual'], 3)

    def test_module_current_count_is_checked(self):
        """非探针模块的「当前 N 项」也必须和静态实物对账。"""
        self.make_probe('x_probe')
        self.write('tests/test_studio.py',
                   'def test_one():\n    assert True\n' * 7)
        self.make_agents('- 条目：\n'
                         '  - `python3 -m unittest tests.test_studio` 当前 **7 项**\n')
        r = self.audit()
        claims = [c for c in r['test_count_claims']
                  if c['subject'] == 'tests.test_studio']
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]['claimed'], 7)
        self.assertEqual(claims[0]['actual'], 7)
        self.assertEqual(r['summary']['current_claims_mismatched'], 0)

    def test_module_count_drift_is_drift(self):
        self.make_probe('x_probe')
        self.write('tests/test_studio.py',
                   'def test_one():\n    assert True\n' * 7)
        self.make_agents('- 条目：\n'
                         '  - `python3 -m unittest tests.test_studio` 当前 **9 项**\n')
        r = self.audit()
        self.assertEqual(r['summary']['current_claims_mismatched'], 1)
        self.assertTrue(r['summary']['drifted'])

    def test_module_subcomponent_count_is_checked_separately(self):
        """总数与其中一部分各自对账，不能用正确总数遮住错的小计数。"""
        self.make_probe('x_probe')
        self.write('tests/test_studio.py',
                   'def test_one():\n    assert True\n' * 9)
        self.make_agents('- 条目：\n'
                         '  - `python3 -m unittest tests.test_studio` 当前 **9 项**；'
                         '其中 builder 合同 **7 项**\n')
        r = self.audit()
        self.assertEqual(
            [c['claimed'] for c in r['test_count_claims']
             if c['subject'].startswith('tests.test_studio')],
            [9, 7])
        self.assertEqual(r['summary']['current_claims_mismatched'], 1)
        self.assertTrue(r['summary']['drifted'])

    def test_missing_module_claim_is_not_silent(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n'
                         '  - `python3 -m unittest tests.test_gone` 当前 **7 项**\n')
        r = self.audit()
        claims = [c for c in r['test_count_claims']
                  if c['subject'] == 'tests.test_gone']
        self.assertEqual(claims[0]['actual'], None)
        self.assertFalse(claims[0]['matches'])
        self.assertEqual(r['summary']['current_claims_mismatched'], 1)


class ExitCodeTests(Fixture):
    def test_declared_exit_code_is_checked_in_source(self):
        self.make_probe('x_probe', exit_codes=(2, 5))
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - `--fail` 退出码 2 / `--other` 退出码 5\n')
        r = self.audit()
        self.assertEqual(len(r['exit_code_claims']), 2)
        self.assertEqual(r['summary']['exit_code_claims_mismatched'], 0)

    def test_missing_exit_code_is_drift(self):
        self.make_probe('x_probe', exit_codes=(2,))
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - `--fail` 退出码 2 / `--ghost` 退出码 9\n')
        r = self.audit()
        self.assertEqual(r['summary']['exit_code_claims_mismatched'], 1)

    def test_exit_code_list_is_split(self):
        """「退出码 2 / 3 / 5」这种列表要全抽出来，不能只取第一个。"""
        self.make_probe('x_probe', exit_codes=(2, 3, 5))
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：退出码 2 / 3 / 5\n')
        r = self.audit()
        self.assertEqual(len(r['exit_code_claims']), 3)
        self.assertEqual(r['summary']['exit_code_claims_mismatched'], 0)


class AngleTests(Fixture):
    def test_angle_without_probe_is_reported(self):
        self.make_plan(('- 一条纯文字声明\n', '- 另一条纯文字声明\n'))
        r = self.audit()
        self.assertEqual(r['summary']['angles_total'], 2)
        self.assertEqual(r['summary']['angles_without_probe'], ['4.1', '4.2'])

    def test_angle_with_probe_is_not_reported(self):
        self.make_plan(('- 读数：`scripts/x_probe.py`\n', '- 纯文字\n'))
        r = self.audit()
        self.assertEqual(r['summary']['angles_without_probe'], ['4.2'])

    def test_angle_boundary_does_not_swallow_later_sections(self):
        """§4 的最后一节**不能**把 §5 的内容算进来（否则会假报「有探针」）。"""
        self.make_plan(('- 纯文字\n', '- 纯文字\n'))
        r = self.audit()
        self.assertEqual(r['summary']['angles_without_probe'], ['4.1', '4.2'])

    def test_angle_coverage_is_reported_but_not_gated(self):
        """角度缺口是**地图**，不是漂移 —— 不该把门禁判红（否则永远红＝无效门禁）。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **3 项** · 退出码 2\n')
        self.make_plan(('- 纯文字\n', '- 纯文字\n'))
        r = self.audit()
        self.assertEqual(len(r['summary']['angles_without_probe']), 2)
        self.assertFalse(r['summary']['drifted'])


class ReadOnlyTests(Fixture):
    def test_probe_writes_nothing(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **3 项** · 退出码 2\n')
        self.make_plan()
        before = {}
        for p in sorted(self.repo.rglob('*')):
            if p.is_file():
                st = p.stat()
                before[str(p.relative_to(self.repo))] = (st.st_size, st.st_mtime_ns)
        self.run_cli(['--json'])
        after = {}
        for p in sorted(self.repo.rglob('*')):
            if p.is_file():
                st = p.stat()
                after[str(p.relative_to(self.repo))] = (st.st_size, st.st_mtime_ns)
        self.assertEqual(before, after, '探针留下了写副作用')

    def test_probe_never_executes_the_scripts_it_checks(self):
        """被检查的脚本**绝不能被执行** —— 只能读文本。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('os.system', 'os.popen', 'subprocess', 'runpy',
                          'exec(', 'eval('):
            self.assertNotIn(forbidden, src,
                             f'探针出现了执行外部代码的手段: {forbidden}')

    def test_probe_does_not_import_the_scripts_it_checks(self):
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn('import omo_cards', src)
        self.assertNotIn('from omo_cards', src)


class GateTests(Fixture):
    def test_gate_returns_0_when_everything_matches(self):
        self.make_probe('x_probe', tests=3, exit_codes=(2,))
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **3 项** · 退出码 2\n')
        self.make_plan()
        rc, _o, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    def test_gate_returns_2_on_drift(self):
        self.make_probe('x_probe', tests=3, exit_codes=(2,))
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '  - **登记**：合同测试 **99 项** · 退出码 2\n')
        self.make_plan()
        rc, _o, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('方案漂移', err)

    def test_json_output_is_machine_readable(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('angles', data)


class _SheetFixture(Fixture):
    """§0.1 底片夹具的共用零件（§5.88 抽成 mixin）。

    ⚠⚠⚥ **为什么抽**：⚠ **新测试类若继承 `SheetConsistencyTests`**
    ⇒ ⇒ ⚠ **父类的测试会被【再跑一遍】** ⇒ ⇒ ⚠ **登记的测试项数会翻倍**
    ⇒ ⇒ ✅ **所以只抽这两个小方法**。
    """

    def _sheet_rows(self, overrides=None):
        rows = {}
        for ang, sec in ANGLE_PRIMARY.items():
            # ⚠ §5.58：**每个角度行都必须带测量时刻** ——
            #   「这个数是什么时候、在哪台机器上测的」是 §0.1 最容易漏、
            #   又最要命的东西（实测：同一行「入口层停更 31 天」在 mini 上成立、
            #   在 MBP 上是活的）⇒ 夹具里**默认就带** `measured_from`。
            rows[ang] = '**§%s** —— 读数 **7**（`measured_from 2026-10-24`）' % sec
        if overrides:
            for k, v in overrides.items():
                if v is None:
                    rows.pop(k, None)
                else:
                    rows[k] = v
        return rows

    def _sec5_titles(self):
        titles = {}
        for key, owner in REAL_S5.items():
            if owner is None:
                titles[key] = '不归属任何角度的读数'
            else:
                titles[key] = '§%s 的读数：标题' % owner
        return titles

    def sheet(self):
        return self.audit()['sheet']


class SheetConsistencyTests(_SheetFixture):
    """§0.1「一页底片」的一致性（§5.29）。

    ⚠ **这一页是人唯一会整页读的** —— 它落后了没人会发现。
    三条判据：① 探针数声明 == 实物 ② 九角度齐备
    ③ 每行都能追到**属于它自己**的 §5.x（角度串味检查）。
    """

    # —— 夹具：造一份带 §0.1 底片的方案文档 ——

    def make_sheet_plan(self, rows=None, sec5_titles=None, current_extra='',
                        probe_claims=None, verdict='判定'):
        rows = self._sheet_rows() if rows is None else rows
        titles = self._sec5_titles() if sec5_titles is None else sec5_titles
        probe_claims = ([1] if probe_claims is None else probe_claims)

        out = ['### 0.1 一页底片：九个角度\n\n',
               '> 数字全部来自**%s 个只读探针**。\n\n' % '、'.join(
                   str(c) for c in probe_claims),
               '| 角度 | 读数 | 判定 |\n|---|---|---|\n']
        for ang in sorted(rows):
            out.append('| **§%s** | %s | %s |\n' % (ang, rows[ang], verdict))
        out.append('\n## 1. 诊断\n\n正文\n\n')

        out.append('## 4. 九个角度\n\n')
        for i in range(1, 10):
            out.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n' % (i, i))
        out.append('## 5. 三个波次\n\n')
        out.append('### 5.1 不归属任何角度的读数\n这里提过 **10 个探针**，'
                   '但它是**过程记录**，不该被当成现状核对。\n\n')
        for key in sorted(titles, key=lambda s: float(s.split('.')[1])):
            out.append('### %s %s\n正文\n\n' % (key, titles[key]))
        out.append('## 7. 度量\n\n| 指标 | 现在 |\n|---|---|\n')
        out.append('| 探针数 | %d 个探针 |\n' % len(probe_claims))
        out.append(current_extra)
        # ⚠ §5.35 起，§7 末尾必须带**负向指标段**、§8 必须带**负向清单** ——
        # 否则这两页在新的对账段里是漂移的（负向指标是空的 ⇒ 没人约束）
        out.append('\n> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                   '新增的台账数、新增的 bet 数。\n'
                   '> **v2 追加**：**新增的「治理表格」数**。\n')
        out.append('\n## 8. 不做什么\n\n| 不做 | 理由 |\n|---|---|\n')
        out.append('| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | §4.1 |\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(out))

    # —— ① 判据本身 ——

    def test_cn_to_int(self):
        self.assertEqual(PROBE.cn_to_int('十'), 10)
        self.assertEqual(PROBE.cn_to_int('十一'), 11)
        self.assertEqual(PROBE.cn_to_int('十二'), 12)
        self.assertEqual(PROBE.cn_to_int('二十'), 20)
        self.assertEqual(PROBE.cn_to_int('二十二'), 22)
        self.assertEqual(PROBE.cn_to_int('9'), 9)
        self.assertIsNone(PROBE.cn_to_int('零'))

    def test_section5_angles_come_from_the_title(self):
        """归属必须锚定**标题**（声明处），不是正文里的提及。"""
        text = ('### 5.28 §4.5 的第二个读数：标题\n'
                '正文里提到 §4.9 与 §4.7，但标题才是声明处。\n')
        out = PROBE.collect_section5_angles(text)
        self.assertEqual(out['5.28'], '4.5')

    def test_section5_without_angle_has_no_owner(self):
        out = PROBE.collect_section5_angles('### 5.1 W0-2 的订正\n正文\n')
        self.assertIsNone(out['5.1'])

    # —— ② 整体判定 ——

    def test_consistent_sheet_is_consistent(self):
        self.make_probe('x_probe')
        self.make_sheet_plan()
        out = self.sheet()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['missing_angles'], [])
        self.assertEqual(out['trace_mismatches'], [])
        self.assertEqual(out['rows_without_trace'], [])

    def test_missing_sheet_is_reported(self):
        self.make_probe('x_probe')
        self.make_plan()
        out = self.sheet()
        self.assertEqual(out['verdict'], 'NO_SHEET')

    # —— ④ **每个角度行都必须带测量时刻**（§5.58）——

    def test_consistent_sheet_carries_no_missing_measured_from(self):
        """全带 `measured_from` ⇒ 不报缺失。"""
        self.make_probe('x_probe')
        self.make_sheet_plan()
        out = self.sheet()
        self.assertEqual(out['rows_without_measured_from'], [])

    def test_row_without_measured_from_is_drift(self):
        """⚠ **不带测量时刻的读数 = 无法判断它是不是已经腐了** ⇒ 判红。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 读数'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['rows_without_measured_from'], ['4.4'])
        self.assertIn('测量时刻', out['detail'])

    def test_measured_from_without_a_date_is_still_drift(self):
        """⚠⚠ **只写「measured_from」三个字而没有日期，等于没写。**"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 读数（measured_from）'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['rows_without_measured_from'], ['4.4'])

    def test_measured_from_with_a_date_is_accepted(self):
        """带日期才算数。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 读数（measured_from 2026-10-24）'}))
        out = self.sheet()
        self.assertEqual(out['rows_without_measured_from'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_json_output_carries_the_measured_from_misses(self):
        """摘要里也要能看见「几行没写测量时刻」。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 读数'}))
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertEqual(
            data['summary']['sheet_rows_without_measured_from'], 1)

    # —— ⑤ **窗口词必须带窗口定义**（§5.59）——

    def test_undefined_window_label_is_drift(self):
        """⚠ 「近 24h」是 §5.42 点名的**老标签**（指的是日历窗）⇒ 判红。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.1': '**§5.15** —— 近 24h 端到端成功率 98/653 = 15.0%'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['rows_with_undefined_window'], ['4.1'])
        self.assertIn('窗口', out['detail'])

    def test_defined_window_label_is_accepted(self):
        """写清是哪个窗就算数（日历窗 / 真滚动窗 都行）。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.1': '**§5.15** —— 日历窗 24h 端到端成功率 170/1166 = 14.6%'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['rows_with_undefined_window'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_window_defined_elsewhere_in_the_row_counts(self):
        """同一行里只要**写了窗口定义**，就不算「没定义窗口」。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.1': '**§5.15** —— 近 24h 成功率（**真滚动窗**口径）'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['rows_with_undefined_window'], [])

    def test_json_output_carries_the_undefined_window_rows(self):
        """摘要里也要能看见「几行用了没定义窗口的『近 24h』」。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.1': '**§5.15** —— 近 24h 端到端成功率 98/653 = 15.0%'
                              '（`measured_from 2026-10-24`）'}))
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertEqual(data['summary']['sheet_rows_with_undefined_window'], 1)

    # —— ⑥ **「不可判」必须分清尺子问题与数据问题**（§5.60）——

    def test_bare_undecidable_is_drift(self):
        """⚠ 只写「不可判」而**不说是哪一种** ⇒ 判红。

        ⚠⚠ **为什么**（§5.60 实测）：同一台机器、同一个文件，
        用系统 `python3`（3.9，无 tomllib）⇒ `NO_TOMLLIB`（**尺子问题**），
        用 `python3.13` ⇒ `READ` / 6 条（**数据问题**：文件真在）。
        ⇒ 两种都叫「不可判」⇒ 读者不知道该信几分
        ⇒ ⇒ **必须写清是哪一种**。
        """
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 某处不可判'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['rows_with_unclassified_undecidable'], ['4.4'])
        self.assertIn('不可判', out['detail'])

    def test_undecidable_with_a_cause_is_accepted(self):
        """写清是**哪一种**不可判 ⇒ 算数（尺子侧与数据侧都认）。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 不可判（**尺子问题**：解释器无 tomllib）'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['rows_with_unclassified_undecidable'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_undecidable_with_a_data_cause_is_accepted(self):
        """**数据问题**侧也要认（文件不存在 / 目录不存在 / MISSING …）。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 不可判（**数据问题**：文件不存在）'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['rows_with_unclassified_undecidable'], [])

    def test_json_output_carries_the_unclassified_undecidable_rows(self):
        """摘要里也要能看见「几行只写不可判却没分清原因」。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 某处不可判'
                              '（`measured_from 2026-10-24`）'}))
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertEqual(
            data['summary']['sheet_rows_with_unclassified_undecidable'], 1)

    def test_ordinal_probe_count_is_not_a_count_claim(self):
        """⚠⚠ **序数不是计数**（§5.60 实测踩到）。

        ⇒ 「**第二个**探针上复发」里的「二个探针」被当成了
        「声明有 2 个探针」⇒ **假红**。
        ⚠ 这条是**假红**，不是漏检 ⇒ 与「漏检」相反的方向，也必须守住。
        """
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 病在第二个探针上复发'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'CONSISTENT',
                         '序数「第二个探针」不该被当成探针数声明 ⇒ 假红')
        # ⚠ **不得出现 claimed == 2 的声明**（夹具自带的那些是 1）
        self.assertNotIn(2, [c['claimed'] for c in out['probe_count_claims']])

    def test_real_probe_count_claim_is_still_checked(self):
        """⚠ **修假红不许把真检漏掉** —— 「10 个探针」仍要照常核对。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows(
            overrides={'4.4': '**§5.16** —— 本仓共 10 个探针'
                              '（`measured_from 2026-10-24`）'}))
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        bad = [c for c in out['probe_count_claims'] if not c['matches']]
        self.assertTrue(bad)
        self.assertEqual(bad[0]['claimed'], 10)

    def test_probe_count_mismatch_is_reported(self):
        self.make_probe('x_probe')
        self.make_sheet_plan(probe_claims=[10])
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        bad = [c for c in out['probe_count_claims'] if not c['matches']]
        self.assertTrue(bad)
        self.assertEqual(bad[0]['claimed'], 10)
        self.assertEqual(bad[0]['actual'], 1)

    def test_chinese_numeral_probe_count_is_understood(self):
        """「十个只读探针」必须被读成 10 —— 不能因为是中文就漏掉。"""
        self.make_probe('x_probe')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 0.1 底片\n\n> 来自**十个只读探针**。\n\n'
                   '## 1. 诊断\n\n正文\n')
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['probe_count_claims'][0]['claimed'], 10)

    def test_historical_section5_count_is_not_drift(self):
        """⚠ **§5.x 是过程记录** —— 当年写「10 个探针」是对的，**不许**报漂移。"""
        self.make_probe('x_probe')
        self.make_sheet_plan()
        out = self.sheet()
        bad = [c for c in out['probe_count_claims'] if not c['matches']]
        self.assertEqual(bad, [])

    def test_stale_count_in_section7_is_caught(self):
        """**§7 也是「当前口径区」** —— 它的过期声明同样要被抓。"""
        self.make_probe('x_probe')
        self.make_sheet_plan(current_extra='\n| 另一个指标 | 3 个探针 |\n')
        out = self.sheet()
        bad = [c for c in out['probe_count_claims'] if not c['matches']]
        self.assertTrue(bad)
        self.assertIn('§7', [c['section'] for c in bad])

    def test_missing_angle_is_reported(self):
        self.make_probe('x_probe')
        rows = self._sheet_rows()
        rows.pop('4.7')
        self.make_sheet_plan(rows=rows)
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['missing_angles'], ['4.7'])

    def test_angle_trace_mismatch_is_reported(self):
        """**角度串味**：§4.5 的行引用了 §5.27（那是 §4.9 的读数）。"""
        self.make_probe('x_probe')
        rows = self._sheet_rows({'4.5': '**§5.27** —— 读数'})
        self.make_sheet_plan(rows=rows)
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['trace_mismatches']), 1)
        self.assertEqual(out['trace_mismatches'][0]['angle'], '4.5')
        self.assertEqual(out['trace_mismatches'][0]['ref'], '5.27')
        self.assertEqual(out['trace_mismatches'][0]['owner'], '4.9')

    def test_row_without_trace_is_reported(self):
        """追不到出处的行 —— 底片里的话没有来源。"""
        self.make_probe('x_probe')
        rows = self._sheet_rows({'4.5': '没有引用任何 §5.x'})
        self.make_sheet_plan(rows=rows)
        out = self.sheet()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['rows_without_trace'], ['4.5'])

    def test_ref_without_owner_does_not_count_as_mismatch(self):
        """§5.13 这类**不归属任何角度**的小节，被行引用**不算串味**。"""
        self.make_probe('x_probe')
        rows = self._sheet_rows({'4.5': '**§5.13** 与 **§5.28** —— 读数'})
        self.make_sheet_plan(rows=rows)
        out = self.sheet()
        self.assertEqual(out['trace_mismatches'], [])
        self.assertNotIn('4.5', out['rows_without_trace'])

    # —— ③ 接进门禁与渲染 ——

    def test_sheet_drift_makes_the_gate_fail(self):
        self.make_probe('x_probe')
        self.make_sheet_plan(probe_claims=[99])
        rc, _o, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('方案漂移', err)

    def test_consistent_sheet_keeps_the_gate_green(self):
        self.make_probe('x_probe')
        self.make_sheet_plan()
        rc, _o, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    def test_render_shows_the_sheet_line(self):
        self.make_probe('x_probe')
        self.make_sheet_plan()
        _rc, out, _e = self.run_cli([])
        self.assertIn('§0.1 一页底片', out)
        self.assertIn('CONSISTENT', out)

    def test_json_output_carries_the_sheet(self):
        self.make_probe('x_probe')
        self.make_sheet_plan()
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertIn('sheet', data)
        self.assertEqual(data['sheet']['verdict'], 'CONSISTENT')
        self.assertIn('sheet_verdict', data['summary'])

    # —— ⑦ **「一页」不许无限长**（§5.81）——

    def test_a_sheet_row_that_is_too_long_is_drifted(self):
        """⚠⚠⚠⚠⚠⚠ **一行太长 ⇒ 判红**（§5.81）。

        ⚠ **§0.1 是给「还没完全想清楚」的读者准备的那一页**
        ⇒ ⇒ **它一旦长到几千字，这一页就没有读者了**
        ⇒ ⇒ ⚠ **而它是被「就地追加」长大的**（每波都把订正史塞进同一个单元）
        ⇒ ⇒ ⇒ **必须给它上限**（否则它自己成了那个「会腐的东西」）。
        """
        # ⚠⚠⚠⚠⚠ **只加长、不能弄丢 §5.x 指针** ——
        #   ⚠ 第一版把整行换成没有指针的长文本 ⇒ ⇒ **「追不到出处」先判红**
        #   ⇒ ⇒ **遮住了「太长」这条判据** ⇒ ⇒ **变异「判据不参与判定」抓不住**
        #   ⇒ ⇒ **测一条判据，就得让它是【唯一的】判红理由**
        long_row = self._sheet_rows()['4.1'] + '· 逐波订正追加' * 60
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows({'4.1': long_row}))
        sheet = self.sheet()
        self.assertEqual(sheet.get('verdict'), 'DRIFTED')
        too_long = sheet.get('rows_too_long') or []
        self.assertTrue(any(r['angle'] == '4.1' for r in too_long),
                        '太长的那一行没被点名：%r' % too_long)
        self.assertGreater(too_long[0]['chars'], PROBE.SHEET_ROW_MAX_CHARS)
        # ⚠⚠⚠ **判红必须看得见【原因】**（推广规则第二百一十四版）
        self.assertIn('太长', sheet.get('detail') or '')

    def test_the_limit_measures_the_reading_column_not_the_verdict_column(self):
        """⚠⚠⚠⚠⚥⚠⚠ **量的是【读数列】，不是整行**（§5.81）。

        ⚠ **判定列是「结论」**，它带解释、本来就该长一点
        ⇒ ⇒ ⚠ **不该被这条判据打中**（否则会逼着把结论也砍成短句）
        ⇒ ⇒ ⇒ **只量「读数列」**（只有它会变成过程记录的堆放处）。
        """
        self.make_probe('x_probe')
        self.make_sheet_plan(verdict='结论与解释' * 300)
        sheet = self.sheet()
        self.assertEqual(sheet.get('rows_too_long'), [])
        self.assertEqual(sheet.get('verdict'), 'CONSISTENT')

    def test_the_reading_column_is_the_one_before_the_first_pipe(self):
        """⚠⚠⚠⚠⚠ **读数列要取【第一个竖线之前】的部分**（实现陷阱）。

        ⚠ 若实现取「最后一个竖线之后」⇒ ⇒ **量到的其实是判定列**
        ⇒ ⇒ **判据会假绿**（真正的超长行反而不报）。
        """
        rows = self._sheet_rows({
            '4.1': '**§4.1** —— 读数（`measured_from 2026-10-24`）| 夹带竖线'})
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=rows)
        sheet = self.sheet()
        self.assertEqual(sheet.get('rows_too_long'), [],
                         '读数列被竖线切错了：%r' % (sheet.get('rows_too_long'),))

    def test_the_real_sheet_is_within_the_size_limit(self):
        """⚠⚠⚠⚠⚥⚠⚠ **方案自己的一页底片必须在下限内**（§5.81）。

        ⚠⚠⚠ **这条测的是【方案文档自身】** ⇒ ⇒ **「一页底片」以后不许再悄悄长回去**
        ⇒ ⇒ ⚠ **实测（§5.81）**：压缩前读数列合计 **11066 字符**
        （模型那一行独占 **5460**、**19 个分句**）⇒ ⇒ **「一页」名不副实**
        ⇒ ⇒ ✅ **压缩后 3676 字符（压到 33%）**。
        """
        sheet = PROBE.audit(str(ROOT))['sheet']
        self.assertEqual(sheet.get('rows_too_long'), [],
                         '§0.1 的读数列又变长了：%r' % (sheet.get('rows_too_long'),))
        self.assertEqual(sheet.get('verdict'), 'CONSISTENT')

    def test_the_sheet_reports_its_own_reading_total(self):
        """⚠⚠⚠ **「这一页现在有多长」必须能报出来**（可复跑的数，不是感觉）。"""
        self.make_probe('x_probe')
        self.make_sheet_plan()
        sheet = self.sheet()
        self.assertIsInstance(sheet.get('reading_chars_total'), int)
        self.assertGreater(sheet.get('reading_chars_total') or 0, 0)
        self.assertIn('读数列合计', sheet.get('detail') or '')

    def test_the_cli_exit_code_is_2_when_a_sheet_row_is_too_long(self):
        """⚠⚠⚠⚠⚠ **判红必须真的挡住 CI**（退出码 2）—— §5.81。

        ⚠⚠⚠ **而且「太长几行」必须进汇总**（推广规则第二百一十四版：
        **判红要看得见原因**，不只是「红」）。
        """
        # ⚠⚠⚠⚠⚠ **只加长、不能弄丢 §5.x 指针** ——
        #   ⚠ 第一版把整行换成没有指针的长文本 ⇒ ⇒ **「追不到出处」先判红**
        #   ⇒ ⇒ **遮住了「太长」这条判据** ⇒ ⇒ **变异「判据不参与判定」抓不住**
        #   ⇒ ⇒ **测一条判据，就得让它是【唯一的】判红理由**
        long_row = self._sheet_rows()['4.1'] + '· 逐波订正追加' * 60
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows({'4.1': long_row}))
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('太长', err)
        _rc2, out2, _e2 = self.run_cli(['--json'])
        self.assertEqual(json.loads(out2)['summary']['sheet_rows_too_long'], 1)

    def test_the_report_names_the_too_long_row_with_its_length(self):
        """⚠⚠⚠⚠⚥ **报告里要点名那一行并带【长度】**（不然不知道该砍多少）。"""
        # ⚠⚠⚠⚠⚠ **只加长、不能弄丢 §5.x 指针** ——
        #   ⚠ 第一版把整行换成没有指针的长文本 ⇒ ⇒ **「追不到出处」先判红**
        #   ⇒ ⇒ **遮住了「太长」这条判据** ⇒ ⇒ **变异「判据不参与判定」抓不住**
        #   ⇒ ⇒ **测一条判据，就得让它是【唯一的】判红理由**
        long_row = self._sheet_rows()['4.1'] + '· 逐波订正追加' * 60
        self.make_probe('x_probe')
        self.make_sheet_plan(rows=self._sheet_rows({'4.1': long_row}))
        _rc, out, _e = self.run_cli([])
        self.assertIn('§4.1', out)
        self.assertIn('字符', out)
        self.assertIn(str(PROBE.SHEET_ROW_MAX_CHARS), out)


class LayerConsistencyTests(Fixture):
    """§2 拍板层 与 §6 bet 层：出处 ＋ 角度个数一致性（§5.31）。

    ⚠ §5.29 证明了「总览页会腐」—— §0.1 之外，
    **方案还有两层当前口径区**：**§2 的工作假设**与 **§6 的验收判据**。
    """

    def _plan_with_layers(self, a_rows=None, b_rows=None, extra='',
                          angle_claims=()):
        a_rows = a_rows if a_rows is not None else [
            '| **A1** | 问题 | 采用 | **§5.26** 实测 |',
            '| **A2** | 问题 | 采用 | **§5.27** + **§5.28** 实测 |',
        ]
        b_rows = b_rows if b_rows is not None else [
            '| **B1** | bet | A1 | 大脑侧 | 门槛 **§5.26** |',
            '| **B2** | bet | A2 | 大脑侧 | 门槛 **§5.27** |',
        ]
        body = []
        body.append('### 0.1 一页底片\n\n| 角度 | 读数 | 判定 |\n|---|---|---|\n')
        # ⚠ 底片必须**九个/十个角度都在** —— 否则 §0.1 那一段自己就漂了
        # ⚠ §5.58：每个角度行还要带**测量时刻**
        for ang, sec in ANGLE_PRIMARY.items():
            body.append('| **§%s** | **§%s** —— 读数（`measured_from 2026-10-24`）'
                        ' | 判定 |\n' % (ang, sec))
        body.append('\n## 4. 十个角度的落位\n\n')
        for i in range(1, 11):
            body.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n'
                        % (i, i))
        body.append('## 5. 三个波次\n\n')
        body.append('### 5.9 历史记录\n\n| 那时候 | 九个角度 |\n|---|---|\n\n')
        for key in sorted(REAL_S5, key=lambda s: float(s.split('.')[1])):
            owner = REAL_S5[key]
            title = ('不归属任何角度的读数' if owner is None
                     else '§%s 的读数：标题' % owner)
            body.append('### %s %s\n正文\n\n' % (key, title))
        body.append('\n## 2. 四项拍板\n\n| # | 问题 | 采用 | 出处 |\n|---|---|---|---|\n')
        body.extend(r + '\n' for r in a_rows)
        body.append('\n## 6. 只开 5 个 bet\n\n'
                    '| # | bet | 验收问题 | owner | 门槛 |\n|---|---|---|---|---|\n')
        body.extend(r + '\n' for r in b_rows)
        body.append('\n## 7. 度量\n\n| 指标 | 现在 |\n|---|---|\n')
        for claim in angle_claims:
            body.append('| 指标 | %s |\n' % claim)
        # ⚠ §5.35 起：§7 末尾必须带**负向指标段**、§8 必须带**负向清单**
        body.append('\n> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                    '新增的台账数、新增的 bet 数。\n'
                    '> **v2 追加**：**新增的「治理表格」数**。\n')
        body.append('\n## 8. 不做什么\n\n| 不做 | 理由 |\n|---|---|\n'
                    '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | §4.1 |\n')
        # ⚠ `extra` 必须留在**文档末尾** —— 它落在 §2 区段内（§2 一直延伸到文末），
        #    正是「散文不参与核对」那条测试的**前提**（删掉它 ⇒ 测试变成恒真）
        body.append(extra)
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(body))

    def layers(self):
        return self.audit()['layers']

    # —— ① 出处 ——

    def test_assumption_without_source_is_reported(self):
        self._plan_with_layers(a_rows=['| **A1** | 问题 | 采用 | 无出处 |'])
        out = self.layers()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('A1', out['rows_without_source'])

    def test_bet_without_source_is_reported(self):
        self._plan_with_layers(b_rows=['| **B1** | bet | A1 | 大脑侧 | 门槛 |'])
        out = self.layers()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('B1', out['rows_without_source'])

    def test_rows_with_source_pass(self):
        self._plan_with_layers()
        out = self.layers()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['rows_without_source'], [])
        self.assertEqual(len(out['assumptions']), 2)
        self.assertEqual(len(out['bets']), 2)

    def test_all_four_assumptions_and_five_bets_are_seen(self):
        a = ['| **A%d** | 问题 | 采用 | **§5.26** |' % i for i in range(1, 5)]
        b = ['| **B%d** | bet | A1 | 大脑侧 | 门槛 **§5.26** |' % i
             for i in range(1, 6)]
        self._plan_with_layers(a_rows=a, b_rows=b)
        out = self.layers()
        self.assertEqual(len(out['assumptions']), 4)
        self.assertEqual(len(out['bets']), 5)
        self.assertEqual(out['rows_without_source'], [])

    # —— ② 角度个数 ——

    def test_angle_count_mismatch_is_reported(self):
        self._plan_with_layers(angle_claims=['九个角度齐备'])
        out = self.layers()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertTrue(out['angle_count_mismatched'])
        self.assertEqual(out['angle_count_mismatched'][0]['claimed'], 9)

    def test_angle_count_uses_the_actual_number_not_a_constant(self):
        """⚠ 角度个数必须**从实际角度推导** —— 不是写死 9 或 10。"""
        self._plan_with_layers(angle_claims=['九个角度齐备'])
        out = self.layers()
        self.assertEqual(out['angle_count_mismatched'][0]['actual'],
                         len(self.audit()['angles']))

    def test_matching_angle_count_passes(self):
        # ⚠ 角度数必须**从写好的方案里读**，不能先算（那时方案还不存在）
        self._plan_with_layers()
        n = len(self.audit()['angles'])
        self._plan_with_layers(angle_claims=['%d 个角度齐备' % n])
        out = self.layers()
        self.assertEqual(out['angle_count_mismatched'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_history_sections_are_not_scanned(self):
        """⚠ **§5.x 是过程记录** —— 当年写「九个角度」是对的，**不许**报漂移。"""
        self._plan_with_layers()
        out = self.layers()
        self.assertEqual(out['angle_count_mismatched'], [])

    def test_prose_is_not_scanned(self):
        """⚠ **散文不参与核对** —— 那里常有历史叙述（「当时有九个角度」）。"""
        self._plan_with_layers(
            extra='> 那时候方案里只有九个角度，后来才补上的。\n')
        out = self.layers()
        self.assertEqual(out['angle_count_mismatched'], [])

    def test_headings_and_table_rows_are_scanned(self):
        """**标题行**与**表格行**都参与核对（散文不参与）。"""
        self._plan_with_layers(angle_claims=['九个角度齐备'])
        out = self.layers()
        self.assertTrue(out['angle_count_mismatched'])

    # —— ③ 接进门禁 ——

    def test_layers_drift_makes_the_gate_fail(self):
        self._plan_with_layers(a_rows=['| **A1** | 问题 | 采用 | 无出处 |'])
        rc, _o, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('方案漂移', err)

    def test_consistent_layers_keep_the_gate_green(self):
        self._plan_with_layers()
        rc, _o, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    def test_json_output_carries_the_layers(self):
        self._plan_with_layers()
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertIn('layers', data)
        self.assertEqual(data['layers']['verdict'], 'CONSISTENT')
        self.assertIn('layers_verdict', data['summary'])


class ActionPageTests(Fixture):
    """§9「行动页」一致性（§5.32）。

    ⚠ §9 是**用户唯一会照着做的入口** —— 它漏一条待办，
    用户就少看到一件事；而它**没有第二道保险**（没有第二页会提醒）。
    """

    PLAN = '2026-10-22-GLOBAL-ITERATION-PLAN.md'

    # —— 夹具 ——

    def _write_plan(self, heading='需要你现在就做的四件事',
                    decl=None, items=None, angles=10, with_section9=True):
        decl = decl if decl is not None else (
            '> **2026-10-23 刷新**（依据 §0.1 的十个角度底片）。\n'
            '> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14 / #17**）。')
        items = items if items is not None else [
            '1. 甲\n', '2. 乙\n', '3. 丙\n', '4. 丁\n']
        body = ['## 4. 十个角度\n\n']
        for i in range(1, angles + 1):
            body.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n'
                        % (i, i))
        body.append('## 5. 三个波次\n\n### 5.9 历史记录\n\n正文\n\n')
        if with_section9:
            body.append('## 9. %s\n\n%s\n%s\n'
                        % (heading, decl, '\n'.join(items)))
        body.append('## 10. 证据\n\n正文\n\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(body))

    def _write_actions(self, entries):
        """entries: [(编号, 已完成?, 方案产生?)]"""
        lines = ['# 人工输入、运维待办与筹备边界\n\n']
        for num, done, scoped in entries:
            text = '- [%s] **%s. 标题**' % ('x' if done else ' ', num)
            if scoped:
                text += '（详见 `docs/%s` §5.9）' % self.PLAN
            lines.append(text + '\n')
        self.write('tasks/USER-ACTIONS.md', '\n'.join(lines))

    def _base(self, entries=None, **kw):
        """一套**自洽**的仓：AGENTS.md 有登记、§9 覆盖全部方案待办。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self._write_actions(entries or [('14', False, True),
                                        ('17', False, True)])
        self._write_plan(**kw)

    def page(self):
        return self.audit()['action_page']

    # —— ① 漏项 ——

    def test_missing_plan_item_is_reported(self):
        """方案产生且未完成的待办，§9 里到不了 ⇒ 漏项。"""
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14**）。')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['missing'], ['17'])

    def test_all_plan_items_listed_is_consistent(self):
        self._base()
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['missing'], [])
        self.assertEqual(out['ghost'], [])

    def test_legacy_pending_item_is_not_required(self):
        """**不是方案产生的**待办不要求出现在 §9（那是老运维清单）。"""
        self._base(entries=[('14', False, True),
                            ('17', False, True),
                            ('3', False, False),
                            ('10', False, False)])
        out = self.page()
        self.assertEqual(out['missing'], [])
        self.assertEqual(sorted(out['pending_other']), ['10', '3'])

    def test_plan_scoped_criterion_follows_the_document(self):
        """判据是「**正文引用了方案文档**」，**不是写死条目编号**。"""
        self._base(entries=[('77', False, True), ('78', False, True)])
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#77 / #78**）。')
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['missing'], [])

    def test_item_order_does_not_matter(self):
        """⚠ 条目编号在文件里**不保证有序**（实测 #35 排在 #34 前面）
        ⇒ 一律按**集合**比，不按序。"""
        self._base(entries=[('35', False, True), ('34', False, True)])
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#34 / #35**）。')
        self.assertEqual(self.page()['verdict'], 'CONSISTENT')

    # —— ② 幽灵编号 ——

    def test_ghost_id_is_reported(self):
        """§9 引用了 USER-ACTIONS 里**不存在**的编号 ⇒ 幽灵。"""
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17 / #99**）。')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['ghost'], ['99'])

    def test_bare_id_without_hash_is_understood(self):
        """声明行里的**裸编号**（`9b` 没写 `#`）也要认。"""
        self._base(entries=[('14', False, True), ('9b', False, False)])
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / 9b**）。')
        out = self.page()
        self.assertEqual(out['ghost'], [])
        self.assertIn('9b', out['declared_ids'])

    def test_dates_in_the_declaration_line_are_not_ids(self):
        """声明行里的**日期**不能被当成条目编号（`2026-10-23`）。

        ⚠ 日期**必须落在声明行上**才测得到 —— 裸编号只扫
        「提到 `tasks/USER-ACTIONS.md` 的行」（第一版把日期放在别的行，
        ⇒ 变异 A09 逃逸 ⇒ **盲区被照出来**）。
        """
        self._base()
        self._write_plan(decl='> **2026-10-23 刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**2026-10-23 刷新的 #14 / #17**）。')
        out = self.page()
        for bad in ('2026', '10', '23'):
            self.assertNotIn(bad, out['declared_ids'])
        self.assertEqual(out['ghost'], [])

    def test_prose_numbers_are_not_mistaken_for_ids(self):
        """§9 正文里的**散文数字**（「12 张 → 7 件事」「73–75 °C」）不是编号。"""
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17**）。',
                         items=['1. 口径是 12 张 → 7 件事，bot-02/03/04 空载 73–75 °C。\n',
                                '2. 乙\n', '3. 丙\n', '4. 丁\n'])
        out = self.page()
        for bad in ('12', '7', '73', '75'):
            self.assertNotIn(bad, out['declared_ids'])

    # —— ③ 角度个数 ——

    def test_angle_count_mismatch_is_reported(self):
        """§9 声明的「N 角度」必须等于 §4 的实际角度数（**从标题推导**）。"""
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的九个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17**）。')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['angle_count_mismatched']), 1)
        self.assertEqual(out['angle_count_mismatched'][0]['actual'], 10)

    def test_angle_count_uses_the_actual_number_not_a_constant(self):
        """角度数**从 §4 标题推导** —— §4 变几个就得写几个。"""
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的八个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17**）。',
                         angles=8)
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['angle_claims'][0]['actual'], 8)

    def test_angle_claim_missing_is_drift(self):
        """⚠ **声明缺失也判红** —— 删掉一句声明就能让检查空转
        ⇒ 那是**静默的洞**（§5.22 的教训）。"""
        self._base()
        self._write_plan(decl='> **2026-10-23 刷新**。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17**）。')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertTrue(out['angle_claim_missing'])

    def test_prose_outside_the_declaration_block_is_not_scanned(self):
        """⚠ **散文不参与核对** —— 只看刷新说明块（声明处）。"""
        self._base()
        self._write_plan(decl='> **2026-10-23 刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`'
                              '（**#14 / #17**）。',
                         items=['1. 那时候方案里只有九个角度，后来才补上的。\n',
                                '2. 乙\n', '3. 丙\n', '4. 丁\n'])
        out = self.page()
        self.assertEqual(out['angle_count_mismatched'], [])

    # —— ④ 标题条数自洽 ——

    def test_heading_count_mismatch_is_reported(self):
        """§9 标题说「四件事」就必须真的列了四件。"""
        self._base()
        self._write_plan(items=['1. 甲\n', '2. 乙\n', '3. 丙\n'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['heading_count_claimed'], 4)
        self.assertEqual(out['heading_count_actual'], 3)
        self.assertTrue(out['heading_count_mismatched'])

    def test_heading_count_missing_is_drift(self):
        """标题不声明条数 ⇒ 无法核对 ⇒ 判红（不是「无漂移」）。"""
        self._base()
        self._write_plan(heading='需要你现在就做的事')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertTrue(out['heading_count_missing'])

    def test_heading_count_uses_chinese_numeral(self):
        self._base()
        self._write_plan(heading='需要你现在就做的三件事',
                         items=['1. 甲\n', '2. 乙\n', '3. 丙\n'])
        out = self.page()
        self.assertEqual(out['heading_count_claimed'], 3)
        self.assertFalse(out['heading_count_mismatched'])

    # —— 「已完成仍在列」：行动入口过期也判红 ——

    def test_done_item_listed_is_reported_but_not_drift(self):
        """⚠ §9 是行动入口；用户勾掉条目后它继续出现就是入口过期。
        过期读数必须进入判定，不许只留在报告里被忽略。"""
        self._base(entries=[('14', False, True), ('17', True, True)])
        out = self.page()
        self.assertEqual(out['done_listed'], ['17'])
        self.assertEqual(out['verdict'], 'DRIFTED')

    def test_done_item_exit_report_and_gate(self):
        self._base(entries=[('14', False, True), ('17', True, True)])
        rc, out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('已完成仍在行动页 1 条', err)

    def test_clean_action_page_has_no_done_listed(self):
        self._base()
        out = self.page()
        self.assertEqual(out['done_listed'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_history_reference_is_not_an_action_entry(self):
        """刷新历史里说「#41 已关闭」不是把 #41 再放进行动入口。"""
        self._base(entries=[('14', False, True), ('17', True, True)])
        self._write_plan(
            decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                 '> ✅ **#41 已关闭**。\n'
                 '> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14**）。')
        out = self.page()
        self.assertNotIn('41', out['declared_ids'])
        self.assertEqual(out['done_listed'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_done_item_is_not_required_in_the_page(self):
        """已完成的条目**不再要求**出现在 §9（它已经不需要你做了）。"""
        self._base(entries=[('14', False, True), ('17', True, True)])
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14**）。')
        out = self.page()
        self.assertEqual(out['missing'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    # —— 「读不到」≠「没有」 ——

    def test_unreadable_actions_doc_is_unverifiable(self):
        """⚠ 读不到 `tasks/USER-ACTIONS.md` ⇒ **不可判**，
        **不是「没漏项」**（推广规则：读不到 ≠ 0 ≠ 空）。"""
        self._base()
        os.remove(self.repo / 'tasks' / 'USER-ACTIONS.md')
        out = self.page()
        self.assertEqual(out['verdict'], 'UNVERIFIABLE')
        self.assertEqual(out['missing'], [])

    def test_missing_section9_is_reported(self):
        self._base()
        self._write_plan(with_section9=False)
        out = self.page()
        self.assertEqual(out['verdict'], 'NO_ACTION_PAGE')

    # —— 接进门禁 ——

    def test_action_page_drift_makes_the_gate_fail(self):
        self._base()
        self._write_plan(decl='> **刷新**（依据 §0.1 的十个角度底片）。\n'
                              '> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14**）。')
        rc, _o, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('方案漂移', err)

    def test_consistent_action_page_keeps_the_gate_green(self):
        self._base()
        rc, _o, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    def test_json_output_carries_the_action_page(self):
        self._base()
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertIn('action_page', data)
        self.assertEqual(data['action_page']['verdict'], 'CONSISTENT')
        self.assertIn('action_page_verdict', data['summary'])

    def test_render_shows_the_action_page_line(self):
        self._base()
        _rc, out, _e = self.run_cli([])
        self.assertIn('§9 行动页', out)

    def test_counts_are_reported(self):
        """§9 段必须报清「待办总数 / 方案产生数」，否则**漏项**看不出来。"""
        self._base(entries=[('14', False, True), ('17', False, True),
                            ('3', False, False), ('4b', True, False)])
        out = self.page()
        self.assertEqual(out['items_total'], 4)
        self.assertEqual(out['items_pending'], 3)
        self.assertEqual(out['items_done'], 1)
        self.assertEqual(len(out['pending_plan_ids']), 2)


class MetricsAnchorTests(Fixture):
    """**§7 的「重跑锚点」列**（§5.83）。

    ⚠⚠⚥⚠⚥ **为什么要有这一列**（§5.83 的实测）：
      §7 的「现在」列有 **28 个格子** ⇒ ⇒ **其中 24 个说不出测量时刻**
      ⇒ ⇒ ⚠ **这些格子会悄悄腐**（§0.1 纪律：**读数必须带 `measured_from`**）
      ⇒ ⇒ ✅ **「哪个数字能重跑核对」必须被写出来** ——
      **已接**（已接上〔机检〕声明）· **可接**（有探针能读、尚未接线）·
      **不可接**（接不了，**必须写原因**）
      ⇒ ⇒ ⚠ **「不能核对」也要写出来** ⇒ ⇒ **隐形腐格子被点名**。

    ⚠ **表里没有这一列 ⇒ 不逐行判**（缺口不判红）⇒
    ⇒ **「真方案必须有这一列」由真实仓那条测试钉住**（`RealRepoTests`）。
    """

    NEG_BLOCK = ('> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                 '新增的台账数、新增的 bet 数 —— 目标零。\n'
                 '> **v2 追加**：**新增的「治理表格」数**。\n')

    def _base(self, rows, with_anchor_column=True):
        self.make_probe('x_probe')
        self.make_agents('- 条目一：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/DOC-LAYERS.md', '# 分层\n')
        body = ['## 4. 十个角度\n\n']
        for i in range(1, 11):
            body.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n' % (i, i))
        body.append('## 5. 三个波次\n\n### 5.1 甲的读数\n\n正文\n\n')
        body.append('## 7. 度量\n\n')
        if with_anchor_column:
            body.append('| 指标 | 方向 | 现在 | 来源 | 说明 | 重跑锚点 |\n'
                        '|---|---|---|---|---|---|\n')
        else:
            body.append('| 指标 | 方向 | 现在 | 来源 | 说明 |\n'
                        '|---|---|---|---|---|\n')
        body.extend(r + '\n' for r in rows)
        body.append('\n' + self.NEG_BLOCK + '\n')
        body.append('## 8. 不做什么\n\n| 不做 | 理由 |\n|---|---|\n')
        body.append('| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 '
                    '| 蓝图 §10 防复发条款 |\n')
        body.append('| 不新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |\n')
        body.append('\n## 10. 证据\n\n正文\n\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(body))

    def page(self):
        return self.audit()['metrics_page']

    OK_ROW = ('| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
              '可接 · measured_from 2026-01-01 |')

    # —— 基准 ——

    def test_a_valid_anchor_row_is_consistent(self):
        """✅ **每行都写了锚点 ⇒ 不判红**。"""
        self._base([self.OK_ROW])
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['anchor_connected'], 0)
        self.assertEqual(out['anchor_connectable'], 1)
        self.assertEqual(out['anchor_rows'], 1)

    def test_a_connected_row_must_carry_a_declaration(self):
        """⚠⚠⚠ **写「已接」却有机检声明 ⇒ 那就是核不了 ⇒ 判红**。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '已接 · measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_claimed_but_no_decl']), 1)
        self.assertEqual(out['anchor_connected'], 1)

    def test_a_connected_row_with_a_declaration_is_connected(self):
        """✅ **写「已接」且带〔机检〕声明 ⇒ 真的接上了**。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） '
                    '〔机检 `x_probe.n=1` @host〕 | 说明 | '
                    '已接 · measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['anchor_connected'], 1)

    def test_a_row_without_a_timestamp_is_drifted(self):
        """⚠⚠⚠ **说不出「哪天量的」⇒ 这个数会悄悄腐 ⇒ 判红**。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | 可接 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_without_timestamp']), 1)

    def test_a_connected_row_without_a_timestamp_is_drifted(self):
        """⚠⚠⚠⚠⚠ **「已接」却说不出「哪天量的」⇒ 最危险的那一格 ⇒ 判红**。

        ⚠ **为什么单列一条**：§5.83 实测 24/28 个格子说不出测量时刻
        ⇒ ⇒ 而「已接」是**最强的声明**（说自己核得了）
        ⇒ ⇒ **它要是连时刻都不写 ⇒ 那一格已经腐了却没人知道**。

        ⚠⚠⚠ **这条同时钉住「已接分支的时间戳检查没被摘掉」**
        （变异 A04 就是摘它 ⇒ 必须被抓住）。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） '
                    '〔机检 `x_probe.n=1` @host〕 | 说明 | 已接 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_without_timestamp']), 1)
        self.assertEqual(out['anchor_connected'], 1)

    def test_an_unconnectable_row_must_state_why(self):
        """⚠⚠⚠ **「不可接」必须写原因**（没有理由的「不可接」＝ 藏起来）。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 无 · measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_without_reason']), 1)
        self.assertEqual(out['anchor_without_timestamp'], [],
                         '⚠ 这条只该因为「没写原因」而红（规则第二百一十六版）')

    def test_an_unconnectable_row_with_only_a_timestamp_is_drifted(self):
        """⚠⚠⚠⚠⚥⚠⚠ **把时刻抄一遍不算「理由」**（§5.83 补测）。

        ⚠⚠⚠ **这是本波自己造出来的假绿** ——
        ⚠ **「不可接」那一档要求写原因，而要求是按【长度】判的**
        ⇒ ⇒ ⚠ **「measured_from 2026-01-01」有 24 个字符**
        ⇒ ⇒ ⚠ **它把长度检查蒙过去了** ⇒ ⇒ **假绿**
        ⇒ ⇒ ✅ **所以先把时刻从附注里摘掉，再看还剩多少理由**。

        ⚠ **这类假绿最难发现** —— **它不是「没写」，是「写了个不顶用的」**。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_without_reason']), 1)
        self.assertEqual(out['anchor_without_timestamp'], [],
                         '⚠ 时刻是有的 ⇒ 不该落进「缺时刻」那个桶')

    def test_an_unconnectable_row_with_a_reason_is_fine(self):
        """✅ **「不可接 ＋ 写明原因」⇒ 通过**（**不许过度判红**）。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 口径 `NOT_REPRODUCIBLE`（bin 对不上） · '
                    'measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['anchor_unconnectable'], 1)

    # ⚠⚠⚥⚠▣⚠▣ **§5.86：「不可接」的理由不许【只是那一个含糊词】**

    def test_a_vague_reason_is_drifted(self):
        """⚠⚠⚥⚠▣⚠▣ **推广规则第二百四十五版** —— ⚠ **「时变」两个字把四种
        完全不同的缺口混成了一个** ⇒ ⇒ ⚠ **读者无法判断该做什么** ⇒ ⇒
        ⚠ **那行就白写了** ⇒ ⇒ ✅ **判红**。

        ⚠⚠⚥ **实测（§5.86）**：§7「重算成本」那行原先写的是
        「不可接 · 时变（计时 ⇒ 每轮都不同）」⇒ ⇒ ⚠ **它没有说缺的是「聚合角色」**
        ⇒ ⇒ ⚠ **而 §4.9 明令禁造读数总线 ⇒ 那个缺口是【要你点头才能解的】**
        ⇒ ⇒ ⚠ **写成「时变」⇒ 读者以为那只是等一等就会好**。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 时变（计时 ⇒ 每轮都不同） · '
                    'measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_vague_reason']), 1,
                         '⚠ **「不可接 · 时变（…）」没被点出来** ⇒ ⇒ '
                         '**推广规则第二百四十五版没有判据**')
        self.assertEqual(out['anchor_without_reason'], [],
                         '⚠ **它有字 ⇒ 不该落进「没写原因」那个桶**')

    def test_a_reason_that_names_the_gap_is_not_vague(self):
        """⚠⚠⚥⚠▣⚠▣ **不许过度判红** —— ⚠ **判据是【整段等值】，不是包含**。

        ⚠ **「不只因为『时变』—— 是【没有聚合角色】」这种行必须放过**
        ⇒ ⇒ ⚠ **它已经点名了缺的是什么**。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 不只因为「时变」—— 是【没有聚合角色】 · '
                    'measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['anchor_vague_reason'], [],
                         '⚠ **这一行已经点名了缺口 ⇒ 不该被点成含糊**')
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_the_report_names_the_vague_reason(self):
        """⚠⚠⚥⚠⚥ **判红必须看得见【原因】**（推广规则第二百一十四版）。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 时变（计时 ⇒ 每轮都不同） · '
                    'measured_from 2026-01-01 |'])
        _rc, out, _e = self.run_cli([])
        self.assertIn('含糊词', out,
                      '⚠ **报告里没有说「理由只是个含糊词」** ⇒ ⇒ '
                      '**判红看不见原因**（推广规则第二百一十四版）')
        self.assertIn('甲', out,
                      '⚠ **报告没有点名是哪一行** ⇒ ⇒ **读者得自己找**')

    def test_the_real_plan_has_no_vague_reason(self):
        """⚠⚠⚥⚠▣⚠▣ **真实仓：§7 的四行「不可接」必须各自点名它缺的是什么**。"""
        page = PROBE.audit(str(ROOT))['metrics_page']
        self.assertEqual(page.get('anchor_vague_reason'), [],
                         '⚠ **§7 有一行的理由只是个含糊词** ⇒ ⇒ '
                         '**读者没法判断该做什么**（推广规则第二百四十五版）')


    # ── §5.86：真实仓的 §7 那两行「已接」＋四行「不可接」 ────────────────

    def _real_metrics_rows(self):
        """⚠ **真实仓 §7 的表格行** ⇒ ⚠ **用探针自己的切分器**（⚠ **不抄一份**）。"""
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')
        body = PROBE.slice_between(text, r'^##\s+7\.', r'^##\s+8\.')
        self.assertIsNotNone(body, '⚠ **§7 那一节切不出来**')
        rows = []
        for line in body.split('\n'):
            s = line.strip()
            if not s.startswith('|') or set(s) <= set('|-: '):
                continue
            cells = PROBE._split_cells(s)
            if len(cells) >= 6 and cells[0] not in ('指标',):
                rows.append(cells)
        return rows

    def _row_by_name(self, name):
        for cells in self._real_metrics_rows():
            if PROBE._plain(cells[0]) == name:
                return cells
        self.fail('⚠ **§7 里没有「%s」那一行**' % name)

    def test_the_two_new_rows_are_marked_as_connected(self):
        """⚠⚠⚥⚠▣⚠▣ **§5.86：「通道数」与「闲置算力」两行必须真的接上了** ——
        ⚠ **标「已接」却没有〔机检〕声明 ⇒ 那是假绿**（§5.83 的判据，这里再钉一次）。"""
        for name, path in (('通道数', 'channel.statically_dead_entries'),
                           ('闲置算力', 'bot_pool.idle_declared_bots')):
            cells = self._row_by_name(name)
            anchor_cell = PROBE._plain(cells[5])
            self.assertTrue(anchor_cell.startswith('已接'),
                            '⚠ **「%s」那行没标「已接」** ⇒ ⇒ '
                            '**§5.86 定的口径没落到这一行**（实测：%s）'
                            % (name, anchor_cell[:40]))
            # ⚠ **声明写在「来源」列**（⚠ **§7 全表都这么写** ⇒ ⚠ **不是本波的新花样**）
            self.assertIn('〔机检', cells[3],
                          '⚠ **「%s」那行的「来源」列没有〔机检〕声明**' % name)
            self.assertIn(path + '=', cells[3],
                          '⚠ **「%s」那行声明的不是 %s**' % (name, path))

    def test_the_unconnectable_rows_have_no_declaration(self):
        """⚠⚠⚥⚠▣⚠▣ **「不可接」不许有机检声明**（⚠ **那是自相矛盾**）——
        ⚠ **而「不可接」与「有机检声明」同时出现 ⇒ 它其实接上了**。

        ⚠⚠⚥⚠⚥ **这一条不许把「哪些行不可接」写死** —— ⚠ **写死的那一版
        在 §5.87 就立刻过期了**（⚠ **「统一召回入口数」那行从「不可接」变成「已接」**）
        ⇒ ⇒ ✅ **所以：集合从表里【派生】，只钉住【本波的结果】**。
        """
        for cells in self._real_metrics_rows():
            anchor_cell = PROBE._plain(cells[5])
            if not anchor_cell.startswith('不可接'):
                continue
            self.assertNotIn('〔机检', cells[3],
                             '⚠ **「%s」那行写着「不可接」却有机检声明** ⇒ ⇒ '
                             '**自相矛盾**' % PROBE._plain(cells[0]))

    def test_the_rows_that_are_still_unconnectable_are_pinned(self):
        """⚠⚠⚥⚠▣⚠▣ **钉住本波的结果**：⚠ **「统一召回入口数」接上了**（§5.87）
        ⇒ ⇒ ⚠ **剩下三行仍不可接**（⚠ **它们要的是你的拍板，不是口径**）。"""
        still_unconnectable = ('每日闭环红任务数', '重算成本', '决策通道数')
        for name in still_unconnectable:
            cells = self._row_by_name(name)
            anchor_cell = PROBE._plain(cells[5])
            self.assertTrue(anchor_cell.startswith('不可接'),
                            '⚠ **「%s」那行不是「不可接」**（实测：%s）'
                            % (name, anchor_cell[:40]))
        # ⚠ **§5.87 的成果**：这一行现在接上了
        cells = self._row_by_name('统一召回入口数')
        self.assertTrue(PROBE._plain(cells[5]).startswith('已接'),
                        '⚠ **「统一召回入口数」那行又变回「不可接」了** ⇒ ⇒ '
                        '**§5.87 白做了**')
        self.assertIn('〔机检', cells[3],
                      '⚠ **「统一召回入口数」那行没有机检声明** ⇒ ⇒ '
                      '**它是「假接」**')

    def test_the_four_unconnectable_rows_each_name_their_gap(self):
        """⚠⚠⚥⚠▣⚠▣ **四行「不可接」的理由必须【各不相同】** ——
        ⚠ **四行都写同一句 ⇒ 那四行其实缺的是同一样东西** ⇒ ⇒
        ⚠ **而读者会以为是四种不同的缺口**（⇒ ⇒ **不许含糊**）。"""
        reasons = {}
        for name in ('统一召回入口数', '每日闭环红任务数', '重算成本',
                     '决策通道数'):
            cells = self._row_by_name(name)
            reasons[name] = PROBE._plain(cells[5])
        self.assertEqual(len(set(reasons.values())), len(reasons),
                         '⚠ **四行的「不可接」理由有重复** ⇒ ⇒ '
                         '**读者会以为是四种不同的缺口**：%s' % reasons)
    def test_an_unconnectable_row_with_a_declaration_is_drifted(self):
        """⚠⚠⚠⚠⚠ **「不可接」却有机检声明 ⇒ 自相矛盾 ⇒ 判红**。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） '
                    '〔机检 `x_probe.n=1` @host〕 | 说明 | '
                    '不可接 · 口径不可复现（对不上） · measured_from 2026-01-01 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_contradicts_decl']), 1)

    def test_an_unconnectable_row_without_a_timestamp_is_drifted(self):
        """⚠⚠⚠⚠⚥⚠⚠ **「不可接」也必须带 `measured_from`**（§5.83 补测）。

        ⚠⚠⚠ **为什么「不可接」也不例外** ——
        ⚠ **「不可接」说的是「核不了」，不是「哪天量的」**
        ⇒ ⇒ ⚠ **一个没有观测时刻的数字照样会悄悄腐**
        ⇒ ⇒ ✅ **所以三档共用同一个时间戳判据**。

        ⚠ **而这条是本波自己写出来的过度声明** —— 表头写了「每行自带 `measured_from`」
        ⇒ ⇒ ⚠ **但当时只有 22/28 行带** ⇒ ⇒ ⚠ **表头说了假话**
        ⇒ ⇒ ✅ **所以要么把表头改弱，要么把契约收紧** —— **本波选收紧**
        （⇒ ⇒ **表头一旦说了，就必须机检盯着它**）。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 口径不可复现（对不上） |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_without_timestamp']), 1)
        self.assertEqual(out['anchor_without_reason'], [],
                         '⚠ 这条只该因为「没写时刻」而红（规则第二百一十六版）')

    def test_a_row_with_a_broken_label_is_drifted(self):
        """⚠⚠⚠ **标签不是三个之一 ⇒ 判红**（不许有第四种「忘了写」）。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | 接上了 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['anchor_missing']), 1)

    def test_the_coverage_is_reported(self):
        """⚠⚠⚠⚠⚠ **覆盖率必须报出来**（多少格能重跑核对）。"""
        self._base([self.OK_ROW,
                    '| **乙** | ↓ | 2 | `x_probe`（**§5.1**） 〔机检 `x_probe.n=2` @host〕 '
                    '| 说明 | 已接 · measured_from 2026-01-01 |',
                    '| **丙** | ↓ | 3 | `x_probe`（**§5.1**） | 说明 | '
                    '不可接 · 口径不可复现（对不上） · measured_from 2026-01-01 |'])
        s = self.audit()['summary']
        self.assertEqual(s['metrics_anchor_rows'], 3)
        self.assertEqual(s['metrics_anchor_connected'], 1)
        self.assertEqual(s['metrics_anchor_connectable'], 1)
        self.assertEqual(s['metrics_anchor_unconnectable'], 1)

    def test_the_report_shows_the_coverage(self):
        """⚠⚠⚠⚠⚠ **报告里看得见覆盖率**（规则第二百一十四版）。"""
        self._base([self.OK_ROW])
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '重跑锚点覆盖率' in ln]
        self.assertTrue(lines, '报告里没有「重跑锚点覆盖率」这一行')
        self.assertIn('可接 1', lines[0])

    def test_the_cli_exit_code_2_names_the_anchor_coverage(self):
        """⚠⚠⚠⚠⚠ **退出码 2 的那一行摘要里必须看得见锚点覆盖率**（规则第二百一十四版）。

        ⚠ **判红要看得见原因** —— 只写「方案漂移」等于没判。
        """
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 | 可接 |'])
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('重跑锚点', err)

    def test_the_real_plan_declares_the_anchor_column_and_every_row(self):
        """⚠⚠⚥⚠⚥⚠⚥ **真方案的 §7 必须有「重跑锚点」列，且每一行都写了**（§5.83）。

        ⚠⚠⚠ **实测（§5.83）**：§7 的「现在」列有 **28 个格子**
        ⇒ ⇒ **其中 24 个说不出测量时刻** ⇒ ⇒ **它们会悄悄腐**
        ⇒ ⇒ ✅ **所以每一行都要写「能不能重跑核对」**
        ⇒ ⇒ ⚠ **「不能核对」也要写出来（写原因）** ⇒ **隐形腐格子被点名**。

        ⚠⚠⚠ **这条测的是【方案文档自身】** ⇒ ⇒ **不许悄悄把这一列删掉**
        ⇒ ⇒ ⚠ **而通用判据是「表里有这一列才逐行核对」**（缺口不判红）
        ⇒ ⇒ ⇒ **「真方案必须有」这件事由这一条钉住**。
        """
        page = PROBE.audit(str(ROOT))['metrics_page']
        self.assertTrue(page.get('anchor_column_present'),
                        '§7 的表头没有「重跑锚点」列 ⇒ 这一页没声明哪些数字能重跑核对')
        self.assertEqual(page.get('anchor_rows'), page.get('metrics_rows'),
                         '§7 有行没写重跑锚点')
        self.assertEqual(page.get('anchor_missing'), [])
        self.assertEqual(page.get('anchor_without_timestamp'), [])
        self.assertEqual(page.get('anchor_without_reason'), [])
        self.assertEqual(page.get('anchor_claimed_but_no_decl'), [])
        self.assertEqual(page.get('anchor_contradicts_decl'), [])
        self.assertGreater(page.get('anchor_connected') or 0, 0,
                           '§7 一行都没接上〔机检〕声明 ⇒ 「现在」列还是纯手写')

    def test_a_table_without_the_column_is_not_drifted(self):
        """⚠⚠⚠ **表里没有这一列 ⇒ 不判红**（缺口不判红）⇒ 但要说一声。"""
        self._base(['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |'],
                   with_anchor_column=False)
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertFalse(out['anchor_column_present'])


class MetricsPageFixture(Fixture):
    """**§7 / §8 两页的夹具**（不含任何测试）—— §5.35 与 §5.84 共用。

    ⚠⚠⚥ **为什么要有这个基类**（§5.84）——
    ⚠ **§7 ⑪ 那组测试要复用同一套「自洽的 §7/§8 页」**
    ⇒ ⇒ ⚠ **若直接继承 `MetricsPageTests` ⇒ 父类的测试会被【跑两遍】**
    ⇒ ⇒ ⚠ **而那会让「合同测试项数」虚高** ⇒ ⇒ ⚠ **登记数对不上**
    ⇒ ⇒ ✅ **所以夹具与测试分开**：**基类只管造页面**，**测试类各自管自己的断言**。
    """

    NEG_BLOCK = ('> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                 '新增的台账数、新增的 bet 数 —— 目标零。\n'
                 '> **v2 追加**：**新增的「治理表格」数**。\n')

    def _plan(self, metrics=None, prohibitions=None, rowcount=None,
              neg_block=None, with_s7=True, with_s8=True):
        metrics = metrics if metrics is not None else [
            '| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |',
            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |',
        ]
        prohibitions = prohibitions if prohibitions is not None else [
            '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | 蓝图 §10 防复发条款 |',
            '| 不新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |',
        ]
        neg_block = self.NEG_BLOCK if neg_block is None else neg_block
        body = ['## 4. 十个角度\n\n']
        for i in range(1, 11):
            body.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n' % (i, i))
        body.append('## 5. 三个波次\n\n### 5.1 甲的读数\n\n正文\n\n'
                    '### 5.2 乙的读数\n\n正文\n\n')
        if with_s7:
            body.append('## 7. 度量\n\n')
            if rowcount is not None:
                body.append('> 本表 **%d 行**。\n\n' % rowcount)
            body.append('| 指标 | 方向 | 现在 | 来源 | 说明 |\n|---|---|---|---|---|\n')
            body.extend(r + '\n' for r in metrics)
            if neg_block:
                body.append('\n' + neg_block)
            body.append('\n')
        if with_s8:
            body.append('## 8. 不做什么\n\n')
            body.append('| 不做 | 理由 |\n|---|---|\n')
            body.extend(r + '\n' for r in prohibitions)
            body.append('\n')
        body.append('## 10. 证据\n\n正文\n\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(body))

    def page(self):
        return self.audit()['metrics_page']


class MetricsPageTests(MetricsPageFixture):
    """§7 度量表 与 §8 负向清单 的对账（§5.35）。

    ⚠ 这两页是**当前口径区**里最后两块没接机检的 ——
    §0.1（§5.29）· §2/§6（§5.31）· §9（§5.32）都接了。
    实测抓到：§7 有**一行挤了三个指标**（列数 17 ≠ 5）·
    §8 有 **13/17 行追不到出处** · §7 的负向指标有两个词**在 §8 没有对应条款**。

    ⚠ **本段**刻意不查「数字对不对」** —— 那要拿探针实测值来比，
    而 CI runner 上那些读数**必然不同**（路径 / 主机 / 环境都不一样）
    ⇒ 那是**恒红**，不是检查 ⇒ 只查**结构与出处**（推广规则第三十四版）。
    ⚠ **「上轮实测」这类诚实声明只报告不判红**；⚠ **「锚点坏了」≠「没有出处」**（两桶分开）。
    """

    def _base(self, **kw):
        """一套**自洽**的仓：探针都登记、文档锚点都在、§7/§8 结构齐。"""
        self.make_probe('x_probe')
        self.make_probe('y_probe')
        self.make_agents('- 条目一：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '- 条目二：\n  - `python3 scripts/y_probe.py` —— 说明\n')
        self.write('docs/DOC-LAYERS.md', '# 分层\n')
        self._plan(**kw)

    # —— 基准 ——

    def test_consistent_metrics_page_is_consistent(self):
        self._base(rowcount=2)
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['metrics_rows'], 2)
        self.assertEqual(out['prohibitions_rows'], 2)

    def test_counts_are_reported(self):
        """必须报清「行数 / 声明无锚点的行数」，否则看不出哪几格会腐。"""
        self._base(rowcount=2,
                   metrics=['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |',
                            '| **乙** | ↓ | 2 | 上轮实测 | 说明 |'])
        out = self.page()
        self.assertEqual(out['metrics_rows'], 2)
        self.assertEqual(out['declared_only_rows'], ['乙'])
        self.assertEqual(out['rows_without_source'], [])

    # —— ① 结构 ——

    def test_structure_broken_row_is_reported(self):
        """§7 有一行挤了三个指标 ⇒ 列数 ≠ 表头列数。"""
        self._base(metrics=['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |',
                            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） |',
                            '| **丙** | ↑ | 3 | `x_probe`（**§5.1**） | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['structure_broken']), 1)
        self.assertEqual(out['structure_broken'][0]['cols'], 4)

    def test_duplicate_metric_is_reported(self):
        self._base(metrics=['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |',
                            '| **甲** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('甲', out['duplicate_metrics'])

    # —— ③ 方向 ——

    def test_missing_direction_is_reported(self):
        self._base(metrics=['| **甲** |  | 1 | `x_probe`（**§5.1**） | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('甲', out['missing_direction'])

    def test_direction_must_contain_an_arrow(self):
        """方向列写了字但没有箭头 ⇒ 仍然不知道往哪边算变好。"""
        self._base(metrics=['| **甲** | 慢慢来 | 1 | `x_probe`（**§5.1**） | 说明 |'])
        self.assertIn('甲', self.page()['missing_direction'])

    def test_direction_with_a_word_and_an_arrow_is_ok(self):
        self._base(metrics=['| **甲** | 先有基线，后 ↓ | 1 | `x_probe`（**§5.1**） | 说明 |'])
        self.assertEqual(self.page()['missing_direction'], [])

    # —— ④ 出处可达 ——

    def test_missing_probe_source_is_reported(self):
        self._base(metrics=['| **甲** | ↑ | 1 | `gone_probe`（**§5.1**） | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertTrue(out['unreachable_sources'])
        self.assertEqual(out['unreachable_sources'][0]['kind'], 'probe')
        # ⚠ 「锚点坏了」≠「没有出处」—— 两件事必须分开报
        self.assertNotIn('甲', out['rows_without_source'])

    def test_broken_only_anchor_is_not_reported_as_no_source(self):
        """只有「坏锚点」的行：它是**出处不可达**，不是「没有出处」。"""
        self._base(metrics=['| **甲** | ↑ | 1 | `gone_probe` | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['unreachable_sources'][0]['ref'], 'gone_probe')
        self.assertNotIn('甲', out['rows_without_source'])

    def test_missing_section_source_is_reported(self):
        self._base(metrics=['| **甲** | ↑ | 1 | `x_probe`（**§5.99**） | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['unreachable_sources'][0]['kind'], 'section')

    def test_missing_doc_source_is_reported(self):
        self._base(prohibitions=['| 不新建统一记忆网关 | `GONE.md` 已裁 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['prohibitions_unreachable_sources'][0]['kind'], 'doc')
        self.assertEqual(out['prohibitions_without_source'], [])

    def test_row_without_source_is_reported(self):
        self._base(metrics=['| **甲** | ↑ | 1 | 来源不明 | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('甲', out['rows_without_source'])

    def test_declared_only_row_is_reported_but_not_drift(self):
        """「上轮实测」是**诚实的声明**，不是缺口 ⇒ 报告但不判红。"""
        self._base(metrics=['| **甲** | ↑ | 1 | 上轮实测 | 说明 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['declared_only_rows'], ['甲'])
        self.assertEqual(out['rows_without_source'], [])

    def test_anchors_are_read_from_the_source_column_only(self):
        """出处锚定**声明处**（来源列），不是「提到它的地方」（现在列）。"""
        self._base(metrics=['| **甲** | ↑ | 读数来自 `gone_probe` | 来源不明 | 说明 |'])
        out = self.page()
        self.assertEqual(out['unreachable_sources'], [])
        self.assertIn('甲', out['rows_without_source'])

    def test_probe_anchor_requires_the_script_to_exist(self):
        """判据**能取到两个不同的值**：脚本在 ⇒ 绿；脚本没了 ⇒ 红。"""
        self._base()
        self.assertEqual(self.page()['verdict'], 'CONSISTENT')
        os.remove(str(self.repo / 'scripts' / 'x_probe.py'))
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['unreachable_sources'][0]['ref'], 'x_probe')

    def test_section10_anchor_does_not_match_section_10_5(self):
        """`§10` 必须**不**匹配到 `§10.5` —— 那是另一个章节。"""
        self._base(prohibitions=['| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 '
                                 '| 蓝图 §10.5 防复发条款 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['prohibitions_unreachable_sources'][0]['ref'], '§10.5')

    # —— ⑤ 行数对账 ——

    def test_rowcount_mismatch_is_reported(self):
        self._base(rowcount=5)
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertTrue(out['rowcount_mismatched'])
        self.assertEqual(out['rowcount_claimed'], 5)
        self.assertEqual(out['metrics_rows'], 2)

    def test_rowcount_match_is_ok(self):
        self._base(rowcount=2)
        self.assertFalse(self.page()['rowcount_mismatched'])

    def test_rowcount_claim_missing_is_not_drift(self):
        """没声明行数 ⇒ 无从核对 ⇒ **不判红**（不是「声明缺失就红」）。"""
        self._base()
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertIsNone(out['rowcount_claimed'])

    # —— ⑥ 负向指标五词 ——

    def test_negative_metric_block_missing_is_reported(self):
        self._base(neg_block='')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['negative_metrics']['missing_terms']), 5)

    def test_negative_metric_term_missing_is_reported(self):
        self._base(neg_block='> **负向指标**：新写的文档数、新增的 ADR 数。\n')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertIn('台账', out['negative_metrics']['missing_terms'])
        self.assertIn('治理表格', out['negative_metrics']['missing_terms'])

    def test_negative_term_not_covered_in_section8_is_reported(self):
        """§7 说「台账要为零」，§8 却没人禁止新建台账 ⇒ 负向指标是空的。"""
        self._base(prohibitions=[
            '| 不新增决策文档 / ADR / bet（>5） / 治理表格 | 蓝图 §10 防复发条款 |',
            '| 不新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['negative_terms_uncovered'], ['台账'])

    def test_negative_term_in_the_reason_column_also_counts(self):
        self._base(prohibitions=[
            '| 不新增决策文档 / ADR / bet（>5） / 治理表格 | 台账也归零 · 蓝图 §10 |',
            '| 不新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |'])
        out = self.page()
        self.assertEqual(out['negative_terms_uncovered'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    # —— ⑦⑧⑨ §8 ——

    def test_prohibition_without_source_is_reported(self):
        self._base(prohibitions=[
            '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | 蓝图 §10 防复发条款 |',
            '| 不新建统一记忆网关 | 因为所以 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['prohibitions_without_source'], ['不新建统一记忆网关'])

    def test_non_prohibition_is_reported(self):
        """「不做」列写成肯定句 ⇒ 它其实是一条**要做的**事。"""
        self._base(prohibitions=[
            '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | 蓝图 §10 防复发条款 |',
            '| 新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['non_prohibitions'], ['新建统一记忆网关'])

    def test_prohibition_structure_broken_is_reported(self):
        self._base(prohibitions=[
            '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | 蓝图 §10 防复发条款 |',
            '| 不新建统一记忆网关 | `DOC-LAYERS.md` §4.3 已裁 |',
            '| 不重跑 install.sh |'])
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['prohibitions_structure_broken']), 1)

    # —— ⑩ 掉出表格的行 ——

    def test_orphan_row_is_reported(self):
        """行首的 `|` 丢了 ⇒ markdown **在那里把表格截断** ⇒ 表格少了一半。"""
        self._base()
        path = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        text = path.read_text(encoding='utf-8')
        text = text.replace(
            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |',
            '**乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |')
        path.write_text(text, encoding='utf-8')
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['orphan_rows']), 1)
        self.assertEqual(out['orphan_rows'][0]['zone'], '§7')

    def test_indented_table_is_not_an_orphan(self):
        """缩进的嵌套表是**合法 markdown** ⇒ 不该报。"""
        self._base()
        path = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        text = path.read_text(encoding='utf-8')
        text = text.replace(
            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |',
            '  | **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |')
        path.write_text(text, encoding='utf-8')
        out = self.page()
        self.assertEqual(out['orphan_rows'], [])

    def test_pipe_inside_a_path_is_not_an_orphan(self):
        """路径里的 glob（`<a|b|c>`）不是单元格分隔符 ⇒ 不该报。"""
        self._base()
        path = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        text = path.read_text(encoding='utf-8')
        text = text.replace(
            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |',
            '**说明**：目录是 `_knowledge/<50-concepts|30-execution|10-systems>/`。')
        path.write_text(text, encoding='utf-8')
        out = self.page()
        self.assertEqual(out['orphan_rows'], [])

    # —— 缺页 ——

    def test_missing_section7_is_reported(self):
        self._base(with_s7=False)
        out = self.page()
        self.assertEqual(out['verdict'], 'NO_METRICS_PAGE')

    def test_missing_section8_is_reported(self):
        self._base(with_s8=False)
        out = self.page()
        self.assertEqual(out['verdict'], 'NO_PROHIBITIONS_PAGE')

    # —— 门禁 ——

    def test_metrics_drift_makes_the_gate_fail(self):
        self._base(metrics=['| **甲** | ↑ | 1 | `gone_probe`（**§5.1**） | 说明 |'])
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('§7/§8', err)

    def test_consistent_metrics_page_keeps_the_gate_green(self):
        self._base(rowcount=2)
        rc, _out, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    # —— 输出 ——

    def test_json_output_carries_the_metrics_page(self):
        self._base()
        data = self.audit()
        self.assertIn('metrics_page', data)
        self.assertEqual(data['summary']['metrics_page_verdict'], 'CONSISTENT')
        self.assertEqual(data['summary']['metrics_rows'], 2)
        self.assertEqual(data['summary']['prohibitions_rows'], 2)

    def test_render_shows_the_metrics_page_line(self):
        self._base()
        _rc, out, _e = self.run_cli([])
        self.assertIn('§7 度量表 / §8 负向清单', out)

    def test_render_lists_the_broken_row(self):
        self._base(metrics=['| **甲** | ↑ | 1 | `x_probe`（**§5.1**） |',
                            '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |'])
        _rc, out, _e = self.run_cli([])
        self.assertIn('列数', out)


class DeclaredPathClaimTests(MetricsPageFixture):
    """**§7 ⑪ 声明路径的认领关系**（§5.84）。

    ⚠⚠⚥⚠⚥⚠⚥ **为什么这条判据住在这一侧** ——
    ⚠ **每个探针只认领自己那几条路径**（白名单是安全边界，推广规则第二百一十九版）
    ⇒ ⇒ ⚠ **那么「§7 里写了一条谁都不认的路径」⇒ 没有探针会核它**
    ⇒ ⇒ ⚠⚠⚥ **那是一条「永远不会被核对的声明」** —— 正是 §5.83 要治的病
    ⇒ ⇒ ✅ **所以「认领关系」由方案自审这一侧管**
    ⇒ ⇒ ⚠ **而认领表是【自动发现】的**（扫各探针的 `DECLARED_METRICS`）
    ⇒ ⇒ ✅ **零维护 ⇒ 不可能与探针侧分叉**。
    """

    CLAIMED = 'claimed.metric'
    UNCLAIMED = 'nobody.claims'

    def _with_probe(self, claimed, name='decl_probe'):
        """造一个**认领了** `claimed` 这条路径的探针。"""
        self.write('scripts/%s.py' % name,
                   'DECLARED_METRICS = {\n'
                   "    %r: ('sec', 'key'),\n"
                   '}\n' % claimed)

    def _row(self, path):
        return ('| **甲** | ↑ | 1 | `x_probe`（**§5.1**） 〔机检 `%s=7` '
                '@Mac-mini〕 | 说明 |' % path)

    def _base_claimed(self, path):
        self.make_probe('x_probe')
        self.make_probe('y_probe')
        self.make_agents('- 条目一：\n  - `python3 scripts/x_probe.py` —— 说明\n'
                         '- 条目二：\n  - `python3 scripts/y_probe.py` —— 说明\n')
        self.write('docs/DOC-LAYERS.md', '# 分层\n')
        self._with_probe(self.CLAIMED)
        self._plan(rowcount=2, metrics=[self._row(path),
                                         '| **乙** | ↓ | 2 | `y_probe`（**§5.2**） | 说明 |'])

    def test_a_claimed_path_is_consistent(self):
        """✅ **有探针认领 ⇒ 没人会漏核它 ⇒ 通过**。"""
        self._base_claimed(self.CLAIMED)
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['declared_path_unclaimed'], [])
        self.assertEqual(out['declared_paths_claimed'], 1)
        self.assertEqual(out['declared_paths_total'], 1)

    def test_an_unclaimed_path_is_drifted(self):
        """⚠⚠⚥⚠⚥ **没有探针认领的声明路径 ⇒ 判红** ——
        ⚠ **它永远不会被核对**（§5.83 要治的正是这种病）。
        """
        self._base_claimed(self.UNCLAIMED)
        out = self.page()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['declared_path_unclaimed']), 1)
        self.assertEqual(out['declared_path_unclaimed'][0]['path'],
                         self.UNCLAIMED)
        s = self.audit()['summary']
        self.assertEqual(s['metrics_declared_path_unclaimed'], 1,
                         '⚠ **未认领的条数必须进 summary**（否则看不出漏了几条）')

    def test_the_claim_table_is_discovered_automatically(self):
        """⚠⚠⚥ **认领表是【自动发现】的** ⇒ ⇒ **加一个探针就多一批路径**。

        ⚠ **不许在本文件里抄一份路径清单**（那必然与探针侧分叉）。
        """
        self._base_claimed(self.CLAIMED)
        self._with_probe(self.UNCLAIMED, name='decl_probe2')
        out = self.page()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['declared_path_unclaimed'], [])

    def test_the_claim_count_is_reported(self):
        """⚠ **认领数必须报出来**（否则看不出漏了几条）。"""
        self._base_claimed(self.CLAIMED)
        s = self.audit()['summary']
        self.assertEqual(s['metrics_declared_paths_total'], 1)
        self.assertEqual(s['metrics_declared_paths_claimed'], 1)
        self.assertEqual(s['metrics_declared_path_unclaimed'], 0)
        self.assertEqual(s['metrics_declared_claimers'], 1,
                         '⚠ **认领者探针数必须报出来**（它决定这条判据判不判红）')

    def test_the_exit_code_2_names_the_claim_count(self):
        """⚠⚠⚥⚠⚥ **退出码 2 的那一行摘要里必须看得见认领数**（规则第二百一十四版）。

        ⚠ **判红要看得见原因** —— 只写「方案漂移」等于没判。
        """
        self._base_claimed(self.UNCLAIMED)
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('声明路径认领', err)

    def test_the_report_shows_the_claim_count(self):
        """⚠ **报告里看得见认领数**（规则第二百一十四版）。"""
        self._base_claimed(self.CLAIMED)
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '声明路径认领' in ln]
        self.assertTrue(lines, '报告里没有「声明路径认领」这一行')
        self.assertIn('1 / 1', lines[0])


class ActionsFileTests(Fixture):
    """`tasks/USER-ACTIONS.md` **自身**的自检（§5.36）。

    ⚠ §9 段只把这份清单当**被引用方** —— 清单自己的毛病没人管。
    实测抓到：**两个条目被整段复制成重复**（PR #69 追加 §5.34 实测时
    插了完整副本，而不是往已有条目里追加）⇒ 用户勾掉一条、另一条还挂着。
    """

    def _plan(self):
        body = ['## 4. 十个角度\n\n']
        for i in range(1, 11):
            body.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n' % (i, i))
        body.append('## 5. 三个波次\n\n### 5.1 甲的读数\n\n正文\n\n')
        body.append('## 7. 度量\n\n| 指标 | 方向 | 现在 | 来源 | 说明 |\n'
                    '|---|---|---|---|---|\n'
                    '| **甲** | ↑ | 1 | `x_probe`（**§5.1**） | 说明 |\n'
                    '\n> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                    '新增的台账数、新增的 bet 数。\n'
                    '> **v2 追加**：**新增的「治理表格」数**。\n')
        body.append('\n## 8. 不做什么\n\n| 不做 | 理由 |\n|---|---|\n'
                    '| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | §4.1 |\n')
        body.append('\n## 10. 证据\n\n正文\n\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(body))

    def _actions(self, text):
        self.write('tasks/USER-ACTIONS.md', text)

    def _base(self, actions=None):
        self.make_probe('x_probe')
        self.make_agents('- 条目一：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/DOC-LAYERS.md', '# 分层\n')
        self.write('tasks/PROGRESS.md', '# 进度\n')
        self._plan()
        self._actions(actions if actions is not None else (
            '# 人工待办\n\n'
            '- [ ] **14. 标题一**：正文\n'
            '- [ ] **17. 标题二**：见 `tasks/PROGRESS.md`\n'))

    def file(self):
        return self.audit()['actions_file']

    # —— 基准 ——

    def test_consistent_actions_file_is_consistent(self):
        self._base()
        out = self.file()
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['items'], 2)
        self.assertEqual(out['duplicate_ids'], [])

    def test_counts_are_reported(self):
        """必须报清「条目数 / 检查过的本仓路径数」，否则看不出查了什么。"""
        self._base()
        out = self.file()
        self.assertEqual(out['items'], 2)
        self.assertEqual(out['repo_paths_checked'], 1)

    # —— ① 编号唯一 ——

    def test_duplicate_id_is_reported(self):
        """⚠ 同一个编号出现两次 ⇒ 用户勾掉一条、另一条还挂着。"""
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题一**：正文\n'
                          '- [ ] **14. 标题一**：正文\n')
        out = self.file()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['duplicate_ids'], ['14'])

    def test_duplicate_is_invisible_to_the_section9_segment(self):
        """⚠ §9 段用**集合**比编号 ⇒ 重复对它**不可见** ⇒ 必须另有判据。"""
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题一**：正文\n'
                          '- [ ] **14. 标题一**：正文\n')
        page = self.audit()['action_page']
        self.assertEqual(page['verdict'], 'NO_ACTION_PAGE')
        self.assertEqual(self.file()['duplicate_ids'], ['14'])

    # —— ② 条目有内容 ——

    def test_empty_item_is_reported(self):
        self._base(actions='# 人工待办\n\n- [ ] **14.**\n')
        out = self.file()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['empty_items'], ['14'])

    def test_title_with_inner_emphasis_is_not_empty(self):
        """⚠ 标题里本身带 `**…**` ⇒ 边界不可靠 ⇒ 不能拿闭合 `**` 判空。"""
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 机制**早就齐了，只是没人走过**。\n')
        out = self.file()
        self.assertEqual(out['empty_items'], [])

    # —— ③ 交叉引用 ——

    def test_dangling_ref_is_reported(self):
        self._base(actions='# 人工待办\n\n- [ ] **14. 标题**：见 #99\n')
        out = self.file()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['dangling_refs'], [{'item': '14', 'ref': '99'}])

    def test_existing_ref_is_ok(self):
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题一**：见 #17\n'
                          '- [ ] **17. 标题二**：正文\n')
        self.assertEqual(self.file()['dangling_refs'], [])

    def test_self_reference_is_not_dangling(self):
        self._base(actions='# 人工待办\n\n- [ ] **14. 标题**：#14 是我自己\n')
        self.assertEqual(self.file()['dangling_refs'], [])

    # —— ④ 本仓路径 ——

    def test_missing_repo_path_is_reported(self):
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题**：见 `tasks/GONE.md`\n')
        out = self.file()
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['missing_paths'][0]['path'], 'tasks/GONE.md')

    def test_cross_repo_path_is_not_checked(self):
        """⚠ 跨仓引用机器判定不了 ⇒ 不该报错。"""
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题**：见 `projects/omo/src/omo/x.py` '
                          '与 `bin/gac/y.py`\n')
        out = self.file()
        self.assertEqual(out['missing_paths'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_remote_path_is_not_checked(self):
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题**：见 `/opt/lb-worker/app.py`\n')
        self.assertEqual(self.file()['missing_paths'], [])

    # —— 读不到 ——

    def test_unreadable_actions_doc_is_unverifiable(self):
        """读不到 ⇒ **不可判**，不拿空当「没问题」。"""
        self._base()
        os.remove(str(self.repo / 'tasks' / 'USER-ACTIONS.md'))
        out = self.file()
        self.assertEqual(out['verdict'], 'UNVERIFIABLE')

    # —— 门禁 ——

    def test_actions_drift_makes_the_gate_fail(self):
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题一**：正文\n'
                          '- [ ] **14. 标题一**：正文\n')
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('USER-ACTIONS', err)

    def test_consistent_actions_keep_the_gate_green(self):
        self._base()
        rc, _out, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 0)

    # —— 输出 ——

    def test_json_output_carries_the_actions_file(self):
        self._base()
        data = self.audit()
        self.assertEqual(data['summary']['actions_file_verdict'], 'CONSISTENT')
        self.assertEqual(data['summary']['actions_file_duplicate_ids'], 0)

    def test_render_shows_the_actions_file_line(self):
        self._base()
        _rc, out, _e = self.run_cli([])
        self.assertIn('USER-ACTIONS 清单自身', out)

    def test_render_lists_the_duplicate(self):
        self._base(actions='# 人工待办\n\n'
                          '- [ ] **14. 标题一**：正文\n'
                          '- [ ] **14. 标题一**：正文\n')
        _rc, out, _e = self.run_cli([])
        self.assertIn('出现了不止一次', out)


class SectionNumberUniquenessTests(Fixture):
    """§5.x 章节号必须唯一；历史重复只能显式豁免，不许静默放行。"""

    def test_new_duplicate_is_drift(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.make_plan()
        plan = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        plan.write_text(plan.read_text(encoding='utf-8') +
                        '\n### 5.2 新的一波\n\n正文\n\n'
                        '### 5.2 又撞号了\n\n正文\n',
                        encoding='utf-8')
        data = self.audit()
        self.assertEqual(data['section5_duplicates']['duplicates'], ['5.2'])
        self.assertEqual(
            data['section5_duplicates']['unregistered_duplicates'], ['5.2'])
        self.assertEqual(
            data['summary']['unregistered_duplicate_section_numbers'], 1)
        self.assertTrue(data['summary']['drifted'])

    def test_registered_historical_duplicate_is_reported_not_drift(self):
        old_exemptions = PROBE.SECTION5_DUPLICATE_EXEMPTIONS
        PROBE.SECTION5_DUPLICATE_EXEMPTIONS = frozenset({'5.900'})
        self.addCleanup(
            setattr, PROBE, 'SECTION5_DUPLICATE_EXEMPTIONS', old_exemptions)
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.make_plan()
        plan = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        plan.write_text(plan.read_text(encoding='utf-8') +
                        '\n### 5.900 历史第一份\n\n正文\n\n'
                        '### 5.900 历史第二份\n\n正文\n',
                        encoding='utf-8')
        data = self.audit()
        self.assertEqual(data['section5_duplicates']['duplicates'], ['5.900'])
        self.assertEqual(
            data['section5_duplicates']['unregistered_duplicates'], [])
        self.assertEqual(
            data['summary']['duplicate_section_numbers'], 1)
        self.assertFalse(data['summary']['drifted'])
        _rc, out, _e = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(_rc, 0)
        self.assertIn('历史重复 §5.900 已登记豁免', out)

    def test_unique_sections_are_green(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.make_plan()
        data = self.audit()
        self.assertEqual(data['section5_duplicates']['duplicates'], [])
        self.assertEqual(data['summary']['duplicate_section_numbers'], 0)
        self.assertFalse(data['summary']['drifted'])


class ConvergenceTests(Fixture):
    """§0.1 ↔ §9「三件事」收敛数对账（§5.38）。

    ⚠ §0.1（**底片**，给人整页读）与 §9（**行动页**，给人照着做）
    都自称「三件事」，却**从来没有对过账** ⇒ 改了一页，另一页照样
    「看着完整」，而**没有一处会变红**。

    ⚠ 这一组要守的不变量：**每一处声明都要被核对** ——
    §0.1 里有**三处**声明同一件事（散文行 / 收敛标题 / 收敛表标题），
    只查第一处 ⇒ **把声明改掉反而测不出来**（本轮实测踩过）。
    """

    SHEET = (
        '### 0.1 一页底片\n\n'
        '> 这一页给你读：**每个角度各一句读数**，然后**收敛成三件事**。\n\n'
        '#### 十个角度收敛成**三件事**\n\n'
        '正文\n\n'
        '#### 于是：只做这三件（对应 §6 的 bet）\n\n'
        '| # | 动作 | 解开哪些角度 | 对应 bet / 需你点头 |\n'
        '|---|---|---|---|\n'
        '| **①** | **接通一次真实裁决链** | §4.6 §4.7 §4.8 | **B4** ＋ #18 / #19 |\n'
        '| **②** | **给 bot 池接一个派工目标** | §4.5 §4.4 | **B5** ＋ #22 |\n'
        '| **③** | **修读数链与判据** | §4.2 §4.3 | **B1 + B3** ＋ #24 |\n'
        '\n'
        '## 1. 别的章节\n\n正文\n\n'
    )

    ACTION = (
        '## 9. 需要你现在就做的四件事\n\n'
        '> **2026-10-23 刷新**（依据 §0.1 的十个角度底片）。\n\n'
        '1. **点头「只做这三件」**（§0.1）—— 这是最高杠杆的一次点头：\n'
        '   - ✅ **口径已落定**：**「这三件事」就是本轮收敛**。\n'
        '   - **① 接通一次真实裁决链**（回灌卡片 SSOT → 补两侧调度）\n'
        '     → **B4** ＋ **#18 / #19**（✅ **#19 已落定取 B**）。\n'
        '   - **② 给 bot 池接一个派工目标**（先接 1 台）\n'
        '     → **B5** ＋ **#22**。\n'
        '   - **③ 修读数链与判据**（仪表对齐 ＋ 补调度）\n'
        '     → **B1 + B3** ＋ **#24**。\n'
        '   - 另有**两项安全件**可同批点头：**#21**。\n'
        '2. **裁决 W0-7 的真实状态**\n'
        '3. **给 W0-5 一个窗口**\n'
        '4. **明天随身 WiFi 到货后的第一动作**\n'
        '\n'
        '## 10. 证据\n\n正文\n\n'
    )

    def _write(self, sheet=None, action=None):
        text = ((sheet if sheet is not None else self.SHEET)
                + (action if action is not None else self.ACTION))
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', text)
        return text

    def _audit_convergence(self, sheet=None, action=None):
        text = self._write(sheet, action)
        return PROBE.audit_convergence(text)

    # ── 基线 ──

    def test_consistent_when_both_pages_agree(self):
        r = self._audit_convergence()
        self.assertEqual(r['verdict'], 'CONSISTENT')
        self.assertEqual(r['declared'], 3)
        self.assertEqual(r['sheet_rows'], 3)
        self.assertEqual(r['action_items'], 3)
        self.assertEqual(r['sheet_labels'], ['①', '②', '③'])
        self.assertEqual(r['action_labels'], ['①', '②', '③'])

    def test_all_three_declarations_are_checked(self):
        """⚠ §0.1 里有**三处**声明 —— 一处都不能漏。"""
        r = self._audit_convergence()
        self.assertEqual(len(r['claims']), 3)

    # ── 声明漂移（每一处都要被抓）──

    def test_prose_declaration_mismatch_is_drift(self):
        r = self._audit_convergence(
            sheet=self.SHEET.replace('**收敛成三件事**', '**收敛成四件事**'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['count_mismatched'])

    def test_heading_declaration_mismatch_is_drift(self):
        r = self._audit_convergence(
            sheet=self.SHEET.replace('收敛成**三件事**', '收敛成**四件事**'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['count_mismatched'])

    def test_table_heading_declaration_mismatch_is_drift(self):
        r = self._audit_convergence(
            sheet=self.SHEET.replace('于是：只做这三件', '于是：只做这四件'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['count_mismatched'])

    def test_missing_declaration_is_drift(self):
        """⚠ **声明缺失也判红** —— 删掉一句声明不能让检查变空转。"""
        r = self._audit_convergence(
            sheet=self.SHEET.replace('**收敛成三件事**', '**收敛成若干件事**')
                            .replace('收敛成**三件事**', '收敛成**若干件事**')
                            .replace('于是：只做这三件', '于是：只做若干件'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['declared_missing'])

    # ── 两页对不上 ──

    def test_sheet_row_dropped_is_drift(self):
        r = self._audit_convergence(
            sheet=self.SHEET.replace(
                '| **③** | **修读数链与判据** | §4.2 §4.3 | **B1 + B3** ＋ #24 |\n',
                ''))
        self.assertEqual(r['verdict'], 'DRIFTED')

    def test_action_item_dropped_is_drift(self):
        r = self._audit_convergence(
            action=self.ACTION.replace(
                '   - **③ 修读数链与判据**（仪表对齐 ＋ 补调度）\n'
                '     → **B1 + B3** ＋ **#24**。\n', ''))
        self.assertEqual(r['verdict'], 'DRIFTED')

    def test_label_sequence_mismatch_is_drift(self):
        """⚠ 编号必须**一一对应**（①②③），不是「只要有 3 个就行」。"""
        r = self._audit_convergence(
            action=self.ACTION.replace('- **① 接通一次真实裁决链**',
                                       '- **④ 接通一次真实裁决链**'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['label_mismatched'])

    def test_action_page_without_sheet_reference_is_drift(self):
        """⚠ §9 第 1 项必须引用 §0.1 —— 否则两页之间**没有连线**。"""
        r = self._audit_convergence(
            action=self.ACTION.replace('**点头「只做这三件」**（§0.1）',
                                       '**点头「只做这三件」**'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['sheet_ref_missing'])

    def test_sheet_has_convergence_but_action_page_does_not_is_drift(self):
        """⚠ **一页有、一页无** —— §0.1 收敛了，§9 却没这一项 ⇒ 两页各说各话。"""
        action = self.ACTION.replace('点头「只做这三件」', '点头别的事')
        for line in ('   - **① 接通一次真实裁决链**（回灌卡片 SSOT → 补两侧调度）\n'
                     '     → **B4** ＋ **#18 / #19**（✅ **#19 已落定取 B**）。\n',
                     '   - **② 给 bot 池接一个派工目标**（先接 1 台）\n'
                     '     → **B5** ＋ **#22**。\n',
                     '   - **③ 修读数链与判据**（仪表对齐 ＋ 补调度）\n'
                     '     → **B1 + B3** ＋ **#24**。\n'):
            action = action.replace(line, '')
        r = self._audit_convergence(action=action)
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['sheet_side'])
        self.assertFalse(r['action_side'])

    def test_neither_page_claims_convergence_is_not_applicable(self):
        """⚠ 两侧都没声称 ⇒ **不适用**（不是「没问题」，是「这一份方案没这个结构」）。"""
        sheet = ('### 0.1 一页底片\n\n正文\n\n## 1. 别的章节\n\n正文\n\n')
        action = ('## 9. 需要你现在就做的四件事\n\n'
                  '> 依据 §0.1 的底片。\n\n'
                  '1. 甲\n2. 乙\n3. 丙\n4. 丁\n\n'
                  '## 10. 证据\n\n正文\n\n')
        r = self._audit_convergence(sheet=sheet, action=action)
        self.assertEqual(r['verdict'], 'NOT_APPLICABLE')

    # ── bet 对账 ──

    def test_bet_changed_in_action_page_is_drift(self):
        r = self._audit_convergence(
            action=self.ACTION.replace('→ **B1 + B3** ＋ **#24**。',
                                       '→ **B9 + B3** ＋ **#24**。'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['bet_mismatched'])
        self.assertEqual(r['bet_mismatched'][0]['missing'], ['B1'])

    def test_bet_changed_in_sheet_is_drift(self):
        r = self._audit_convergence(
            sheet=self.SHEET.replace('**B1 + B3** ＋ #24', '**B9 + B3** ＋ #24'))
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertTrue(r['bet_mismatched'])

    def test_bet_in_a_later_bullet_does_not_rescue_the_item(self):
        """⚠ 条目的**块**到下一个同级 bullet 为止 ——
        后面那条 bullet 提到 B1，**不能**替 ③ 圆场。"""
        action = self.ACTION.replace('→ **B1 + B3** ＋ **#24**。',
                                     '→ **B3** ＋ **#24**。')
        action = action.replace(
            '   - 另有**两项安全件**可同批点头：**#21**。',
            '   - 另有**两项安全件**可同批点头：**B1**。')
        r = self._audit_convergence(action=action)
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertEqual(r['bet_mismatched'][0]['missing'], ['B1'])

    def test_bullet_block_stops_at_the_next_bullet(self):
        blocks = PROBE._bullet_blocks(
            '   - **③ 甲**\n     → **B1**\n'
            '   - 另有**别的事**：**B1**\n')
        self.assertEqual(len(blocks), 2)
        self.assertNotIn('另有', blocks[0]['text'])

    # ── 接线 ──

    def test_no_sheet_is_not_applicable(self):
        """⚠ 没有 §0.1 底片 ⇒ 两侧都没声称 ⇒ **不适用**（不是「没问题」）。"""
        r = PROBE.audit_convergence('## 1. 别的章节\n\n正文\n')
        self.assertEqual(r['verdict'], 'NOT_APPLICABLE')

    def test_action_page_claims_convergence_without_a_sheet_is_drift(self):
        """⚠ §9 声称「只做这三件事」，但方案里**没有 §0.1 底片** ⇒ 漂移。"""
        r = PROBE.audit_convergence(
            '## 9. 需要你现在就做的四件事\n\n'
            '1. **点头「只做这三件」**（§0.1）\n'
            '   - **① 甲**\n   - **② 乙**\n   - **③ 丙**\n'
            '2. 乙\n3. 丙\n4. 丁\n\n## 10. 证据\n\n正文\n')
        self.assertEqual(r['verdict'], 'DRIFTED')
        self.assertFalse(r['sheet_side'])
        self.assertTrue(r['action_side'])

    def test_summary_flags_convergence_drift(self):
        """⚠ 收敛漂移必须**进得了门禁**（否则这一段只是一句报告）。

        ⇒ 用**真实仓库的副本**做隔离：真实仓库本身是自洽的，
          只破坏收敛这一处 ⇒ 红的**只可能**是收敛段。
        """
        repo = self.base / 'real'
        for rel in ('scripts', 'tests', 'docs', 'tasks', 'config'):
            shutil.copytree(ROOT / rel, repo / rel)
        shutil.copy2(ROOT / 'AGENTS.md', repo / 'AGENTS.md')
        plan = repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'

        # ⚠ 副本里 AGENTS.md 声明的**测试项数**必然与实际对不上
        #   （这一波正在加测试）⇒ 只把声明同步到实际值，
        #   免得无关的漂移污染「收敛漂移能不能进得了门禁」这个断言。
        # ⚠⚠⚠ **§5.52：原来只补 `plan_coverage_probe` 一个块** ⇒
        #   **别的探针一加测试，这条断言就被无关漂移顶掉**
        #   （实测：`model_gateway_probe` 从 207 变 212 ⇒ 这条测试直接红了）
        #   ⇒ ⇒ 改成**通用补法**：**每个登记块都按它自己的测试文件实际计数补**。
        agents = repo / 'AGENTS.md'
        atext = agents.read_text(encoding='utf-8')
        blocks = PROBE.parse_bullet_blocks(atext)
        ranges = PROBE.block_line_numbers(atext)
        module_actuals = {}
        for match in PROBE.MODULE_TEST_REF_RE.finditer(atext):
            module = match.group(1)
            if module not in module_actuals:
                module_actuals[module] = PROBE.count_tests(
                    repo / 'tests' / ('%s.py' % module))
        for blk, (lo, hi) in zip(blocks, ranges):
            probe = PROBE.block_probe(blk)
            module_patch = {}
            for match in PROBE.MODULE_TEST_REF_RE.finditer(blk['text']):
                module = match.group(1)
                actual = module_actuals.get(module)
                if actual is not None and module not in module_patch:
                    module_patch[module] = actual
            patched = blk['text']
            if probe:
                actual = PROBE.count_tests(
                    repo / 'tests' / ('test_%s.py' % probe))
                if actual is not None:
                    patched = re.sub(
                        r'(合同测试\s*\**\s*)(\d+)(\s*\**\s*项)',
                        lambda m: '%s%d%s' % (m.group(1), actual, m.group(3)),
                        patched)
            for module, actual in module_patch.items():
                anchor = re.search(r'\b%s\b' % re.escape(module), patched)
                if anchor:
                    tail = patched[anchor.end():anchor.end() + 160]
                    patched = patched[:anchor.end()] + re.sub(
                        r'当前\s*\**\s*\d+\s*\**\s*项',
                        lambda match: re.sub(
                            r'\d+', str(actual), match.group(0)),
                        tail) + patched[anchor.end() + 160:]
            atext = atext.replace(blk['text'], patched)
        agents.write_text(atext, encoding='utf-8')

        # 基线：真实仓库自洽 ⇒ 门禁绿
        base = PROBE.audit(str(repo))
        self.assertFalse(base['summary']['drifted'],
                         base['current_claim_mismatches'])

        # 只破坏 §0.1 的收敛声明 ⇒ 只有收敛段漂移
        text = plan.read_text(encoding='utf-8')
        plan.write_text(text.replace('十个角度收敛成**三件事**',
                                      '十个角度收敛成**四件事**'),
                        encoding='utf-8')
        data = PROBE.audit(str(repo))
        self.assertEqual(data['summary']['convergence_verdict'], 'DRIFTED')
        self.assertTrue(data['summary']['drifted'])

    def test_render_shows_the_convergence_line(self):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   self.SHEET + self.ACTION)
        _rc, out, _e = self.run_cli([])
        self.assertIn('三件事收敛', out)


class RetractionTests(Fixture):
    """**撤回登记 vs 当前口径区**（§5.80 审计逼出来的一条检查）。

    ⚠⚠⚠ **为什么要有这一条**（实测逼出来的）：
      本波第一版在 §5.80 写下了一个**错的结论**，随后**自己订正**了
      ⇒ ⇒ **但 §9 行动页 ＋ §10 ＋ §11 仍在逐字断言那个错结论**
      ⇒ ⇒ ⚠ **同一份文档内部自相矛盾** ⇒ ⇒ 而**没有任何机器检查发现它**
      ⇒ ⇒ ⚠ **人眼只审一处 ⇒ 另一处照抄 ⇒ 分叉**。

    ⚠ **机制**：§5.x 里用 `<!-- retracted: 关键词 -->` 登记撤回
      ⇒ ⇒ 扫 **§0.1 / §9 / §10 / §11** 是否**还出现那个关键词** ⇒ ⇒ 出现 ⇒ 判红。

    ⚠ **§0.1 是什么时候加进来的**（§5.82）—— 那一节自己带了一组
      「扫得到几个区」的边界测试（`RetractionZoneBoundaryTests`）。
    """

    def _doc(self, body9='', body10='', body11=''):
        return ('## 9. 需要你现在就做的四件事\n\n%s\n'
                '## 10. 证据\n\n%s\n'
                '## 11. 索引\n\n%s\n' % (body9, body10, body11))

    def _plan_with_retraction(self, mark, body9=''):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 5.1 x\n%s\n\n%s' % (mark, self._doc(body9)))

    def test_no_retraction_marker_means_consistent(self):
        """⚠ **没登记过撤回 ⇒ 无话可说**（不是「无漂移」的另一种说法）。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', self._doc())
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'CONSISTENT')
        self.assertEqual(data['retractions']['retracted'], [])

    def test_retracted_claim_removed_from_the_current_zone_passes(self):
        """✅ **撤回之后 §9/§10/§11 都不再断言 ⇒ 通过**。"""
        self._plan_with_retraction('<!-- retracted: 从未生效 -->',
                                   body9='> 这条已经改口径了。\n')
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'CONSISTENT')
        self.assertEqual(data['retractions']['still_present'], [])

    def test_retracted_claim_still_in_the_action_page_is_drifted(self):
        """⚠⚠⚠⚠ **撤回过的断言还在 §9 ⇒ 判红**（这一条是这条检查存在的理由）。"""
        self._plan_with_retraction(
            '<!-- retracted: 从未生效 -->',
            body9='> §5.76 的失败可归因在 MBP 上从未生效。\n')
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'DRIFTED')
        self.assertIn('从未生效', data['retractions']['still_present'])
        self.assertTrue(data['summary']['drifted'])

    def test_retracted_claim_in_section10_is_also_drifted(self):
        """⚠⚠⚠ **§10 也是当前口径区** ⇒ 残留同样判红。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 5.1 x\n<!-- retracted: 从未生效 -->\n\n%s'
                   % self._doc(body10='> 从未生效。\n'))
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'DRIFTED')

    def test_retracted_claim_in_section11_is_also_drifted(self):
        """⚠⚠⚠ **§11 也是当前口径区** ⇒ 残留同样判红。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 5.1 x\n<!-- retracted: 从未生效 -->\n\n%s'
                   % self._doc(body11='> 从未生效。\n'))
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'DRIFTED')

    def test_the_process_record_itself_is_not_scanned(self):
        """⚠⚠⚠⚠⚠ **§5.x 不扫** —— 撤回的那句话**留在过程记录里是对的**
        （那是「当时这么写、后来改了」的历史）⇒ ⇒ 扫它必然误报。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 5.1 x\n<!-- retracted: 从未生效 -->\n\n'
                   '> 第一版写的是「从未生效」。\n\n%s' % self._doc())
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'CONSISTENT')

    def test_render_shows_the_retraction_line(self):
        """⚠ **报告里必须有这一行** —— 否则它判红了也没人看得见。

        ⚠⚠⚠⚠⚠ **本波变异验证两次逼出来的加强** ——
        ⚠ ① 原来只断言「报告里有『撤回登记』这几个字」
        ⇒ ⇒ **把判定换成写死的 `OK` 也照样过** ⇒ ⇒ **假绿**；
        ⚠ ② 改成断言「报告里有 `CONSISTENT`」**还是被旁路** ——
        ⇒ ⇒ **报告里另外 6 个小节也写着 `CONSISTENT`**（§0.1 / §2§6 / §9 / §7 / …）
        ⇒ ⇒ ⇒ **整份输出的包含判断不具区分力** ⇒ ⇒ **必须指到【那一行】上**
        """
        self._plan_with_retraction('<!-- retracted: 从未生效 -->')
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '撤回登记' in ln]
        self.assertTrue(lines, '报告里没有「撤回登记」这一行')
        # ⚠⚠⚠ **只看【那一行】**（不许拿整份输出做包含判断 —— 别的行也有一样的词）
        self.assertIn('CONSISTENT', lines[0])

    def test_the_summary_counts_the_retraction_residue(self):
        """⚠⚠⚠⚠⚠ **汇总里的「残留条数」必须是真的**（本波变异验证逼出来）。

        ⚠ 原来只断言「报告里有『撤回残留』这几个字」
        ⇒ ⇒ **把条数改成 0 也照样过** ⇒ ⇒ **报出来的数字是假的**
        ⇒ ⇒ ⇒ **现在断言条数本身**
        """
        self._plan_with_retraction('<!-- retracted: 从未生效 -->',
                                   body9='> 从未生效。\n')
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['summary']['retractions_still_present'], 1)

    def test_a_plan_without_the_current_zone_is_undecidable(self):
        """⚠⚠⚠⚠⚠ **找不到 §9/§10/§11 ⇒ 不可判**（不许判成「一致」）。

        ⚠⚠⚠ **「没找到」≠「没有残留」** ⇒ ⇒ **判成一致 = 假绿**
        ⇒ ⇒ ⇒ **这一条是「尺子坏了 vs 东西坏了」的同族**（推广规则第二百零八版）
        """
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                   '### 5.1 x\n<!-- retracted: 从未生效 -->\n\n### 5.2 y\n正文\n')
        data = PROBE.audit(str(self.repo))
        self.assertEqual(data['retractions']['verdict'], 'UNDECIDED')
        self.assertNotEqual(data['retractions']['verdict'], 'CONSISTENT')

    def test_the_cli_exit_code_is_2_when_a_retraction_residue_exists(self):
        """⚠⚠⚠ **判红必须真的挡住 CI**（退出码 2）—— 否则只是一段文字。"""
        self._plan_with_retraction(
            '<!-- retracted: 从未生效 -->',
            body9='> 从未生效。\n')
        rc, _out, err = self.run_cli(['--fail-on-plan-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('撤回残留', err)


class RetractionZoneBoundaryTests(Fixture):
    """**撤回检查的「扫到哪几个区」**（§5.82 把它扩到 §0.1 时逼出来的）。

    ⚠⚠⚠⚠⚠ **为什么要有这一类**（**本波自己引入的**假绿）：
      §5.82 把撤回检查从 §9/§10/§11 扩到 **§0.1** ——
      而扩进去的那个写法是 ``re.search(start + '.*?(?=' + end + ')')``
      ⇒ ⇒ ⚠⚠⚠ **终点锚点找不到时整段匹配失败 ⇒ 那一区被【静默跳过】**
      ⇒ ⇒ ⚠ **而 detail 仍然写「当前口径区（§0.1/§9/§10/§11）没有残留」**
      ⇒ ⇒ ⚠⚠⚠ **它没扫过，却说它扫过了** ⇒ ⇒ **假绿**
      ⇒ ⇒ ⇒ **现在分成三种情况，不许混**：
      ① **起点找不到** ⇒ 这一节**不存在** ⇒ **不是矛盾**（不判红）；
      ② **起点找得到、终点找不到** ⇒ 这一节**切不干净** ⇒ ⇒ **不可判**；
      ③ **起终点都找得到** ⇒ 这一节**被完整扫过**。

    ⚠ **「不可判」≠「一致」**（§5.60）—— 这是本类全部断言的共同主题。
    """

    def _doc(self, sheet='', tail=''):
        """一份带 §0.1 底片 ＋ §9/§10/§11 的最小文档。"""
        return ('### 5.1 x\n<!-- retracted: 从未生效 -->\n\n'
                '%s'
                '## 1. 诊断\n正文\n'
                '## 9. 需要你现在就做的四件事\n%s\n'
                '## 10. 证据\n正文\n'
                '## 11. 索引\n%s\n' % (sheet, '正文', tail))

    def _write(self, doc):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', doc)
        return PROBE.audit(str(self.repo))

    def test_a_retracted_claim_left_in_section_0_1_is_drifted(self):
        """⚠⚠⚠⚠⚠ **§0.1 里还有撤回过的断言 ⇒ 判红**（扩到 §0.1 的理由）。"""
        data = self._write(self._doc(sheet='### 0.1 一页底片\n从未生效。\n\n'))
        self.assertEqual(data['retractions']['verdict'], 'DRIFTED')
        self.assertIn('从未生效', data['retractions']['still_present'])
        self.assertTrue(data['summary']['drifted'])

    def test_section_0_1_is_really_scanned_not_just_declared(self):
        """⚠⚠⚠⚠⚠⚠ **「扫过了」必须是真的** —— 断言 zones_scanned 里真有 §0.1。

        ⚠⚠⚠ **这一条挡的是「静默漏扫」** —— 区名写在 detail 里，
        实际却没被扫（**断言一句好听的谎**）⇒ ⇒ **假绿**。
        """
        data = self._write(self._doc(sheet='### 0.1 一页底片\n正文\n\n'))
        self.assertIn('§0.1', data['retractions']['zones_scanned'])
        self.assertEqual(data['retractions']['zones_unbounded'], [])

    def test_a_zone_that_cannot_be_bounded_is_undecidable(self):
        """⚠⚠⚠⚠⚠⚠⚠ **切不干净 ⇒ 不可判**（不许报「没有残留」）。

        ⚠ **构造**：`## 9.` 在、`## 10.` 不在 ⇒ §9 的终点锚点找不到
        ⇒ ⇒ **§9 切不干净**（切出来的是 §9 之后的所有内容，包括 §5.x）
        ⇒ ⇒ ⚠ **报「没有残留」＝宣称扫过一个没扫干净的区**
        """
        doc = ('### 5.1 x\n<!-- retracted: 从未生效 -->\n\n'
               '## 9. 需要你现在就做的四件事\n正文\n'
               '## 11. 索引\n正文\n')
        data = self._write(doc)
        self.assertEqual(data['retractions']['verdict'], 'UNDECIDED')
        self.assertIn('§9', data['retractions']['zones_unbounded'])
        # ⚠⚠⚠ **不可判 ⇒ 不许判红**（缺口不判红），但也**不许报「一致」**
        self.assertNotEqual(data['retractions']['verdict'], 'CONSISTENT')
        self.assertFalse(data['summary']['drifted'])

    def test_an_absent_zone_is_not_a_contradiction(self):
        """⚠⚠⚠ **区不存在 ≠ 读不到 ≠ 矛盾** ⇒ 不判红、也不判不可判。

        ⚠ **这一条挡的是「过度判红」** —— 一份没有 §0.1 的文档
        （本测试的最小文档就是这样）⇒ ⇒ **§0.1 缺席是正常状态**
        ⇒ ⇒ **不许因为「没这一节」就判红或判不可判**。
        """
        data = self._write(self._doc())
        self.assertEqual(data['retractions']['verdict'], 'CONSISTENT')
        self.assertIn('§0.1', data['retractions']['zones_absent'])
        self.assertNotIn('§0.1', data['retractions']['zones_scanned'])

    def test_the_summary_reports_the_zone_coverage(self):
        """⚠⚠⚠⚠⚠ **汇总里必须看得见「扫了几区 / 有几区切不干净」**。

        ⚠ **只报「残留条数」是不够的** —— **残留 0 条**有两种：
        「扫干净了没残留」与「根本没扫成」⇒ ⇒ **必须能分开**。
        """
        doc = ('### 5.1 x\n<!-- retracted: 从未生效 -->\n\n'
               '## 9. 需要你现在就做的四件事\n正文\n'
               '## 11. 索引\n正文\n')
        data = self._write(doc)
        s = data['summary']
        self.assertEqual(s['retractions_zones_unbounded'], 1)
        self.assertEqual(s['retractions_zones_scanned'], 1)
        self.assertEqual(s['retractions_still_present'], 0)

    def test_the_report_shows_which_zones_were_scanned(self):
        """⚠⚠⚠⚠⚠ **报告必须看得见「扫了哪几区」**（规则第二百一十四版）。

        ⚠⚠⚠ **只看【那一行】** —— 报告里「撤回登记」只出现一次，
        但整份输出做包含判断会被别的行旁路。
        """
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', self._doc())
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '撤回登记' in ln]
        self.assertTrue(lines, '报告里没有「撤回登记」这一行')
        self.assertIn('§9', lines[0])

    def test_the_report_shows_that_a_zone_could_not_be_bounded(self):
        """⚠⚠⚠⚠⚠⚠⚠ **「没扫过」必须在报告里看得见**（规则第二百一十四版）。

        ⚠⚠⚠⚠ **本波变异验证的第一轮教训**（§5.82）：
        突变「报告里少写『切不干净』那一行」⇒ ⇒ **判据集合全绿**
        ⇒ ⇒ ⚠ **判「不可判」而不说清「为什么不可判」＝等于没判**
        ⇒ ⇒ ⇒ **可见性也要有测试盯住**（新增的这两条就是这么来的）。

        ⚠⚠⚠⚠⚠ **第二轮又漏了一次（23 → 22/23）—— 因为断言指错了行**：
        ⚠ **`detail` 那一句里也含「切不干净」四个字** ⇒ ⇒
        ⚠ ⇒ ⇒ **按「切不干净」找行，找到的是 detail 行** ⇒ ⇒ **那条专属行没了也照样过**
        ⇒ ⇒ ⇒ **断言必须指到【只有那一条行才有的字】**（推广规则第二百一十一版）
        ⇒ ⇒ ⚠ **本波第二次踩同一族**（上一处是 §5.80 的「报告里有 CONSISTENT」被旁路）。
        """
        doc = ('### 5.1 x\n<!-- retracted: 从未生效 -->\n\n'
               '## 9. 需要你现在就做的四件事\n正文\n'
               '## 11. 索引\n正文\n')
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', doc)
        _rc, out, _e = self.run_cli([])
        # ⚠⚠⚠ **只认「这一区根本没被扫」这一句** —— 它只出现在那条专属行里
        lines = [ln for ln in out.splitlines() if '这一区根本没被扫' in ln]
        self.assertTrue(lines, '报告里没有「这一区根本没被扫」这一行')
        self.assertIn('§9', lines[0])
        self.assertIn('切不干净', lines[0])

    def test_the_report_shows_that_a_zone_is_absent(self):
        """⚠⚠⚠⚠⚠ **「这一节不存在」也必须说**（否则读者以为它扫过了）。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', self._doc())
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '这一节不存在' in ln]
        self.assertTrue(lines, '报告里没有「这一节不存在」这一行')
        self.assertIn('§0.1', lines[0])


class RetractionMarkerSyntaxTests(Fixture):
    """**撤回登记的语法本身**（§5.82 —— 一个假红逼出来的）。

    ⚠⚠⚠⚠⚠ **本波实测的那个假红**：
      登记语法是 `<!-- retracted: 关键词 -->`。
      ⚠ **而方案文档里讲解这个机制时，必然要写出这个语法本身**
      ⇒ ⇒ ⚠⚠⚠ **那一行就成了一条「登记」**
      ⇒ ⇒ ⚠⚠⚠⚠⚠ **而 `<!-- retracted: -->`（空关键词）⇒ 关键词 = 一个空格**
      ⇒ ⇒ ⚠⚠⚠ **一个空格匹配整个文档 ⇒ 「有残留」⇒ 假红**
      ⇒ ⇒ ⇒ **所以：登记必须【独占一行】**（行内的 ⇒ 散文/示例 ⇒ 不算登记）
      ⇒ ⇒ ⚠ **而【独占一行、关键词却是空的】⇒ 写错了 ⇒ 报出来 ⇒ 不可判**
    """

    def _doc(self, marker_line, body9='正文\n'):
        return ('### 5.1 x\n%s\n\n'
                '## 9. 需要你现在就做的四件事\n%s'
                '## 10. 证据\n正文\n'
                '## 11. 索引\n正文\n' % (marker_line, body9))

    def _write(self, doc):
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', doc)
        return PROBE.audit(str(self.repo))

    def test_an_inline_marker_is_not_a_registration(self):
        """⚠⚠⚠⚠⚠ **行内的标记不算登记**（那是散文/示例）。

        ⚠ **本波的真假红**：文档里写一句 `<!-- retracted: 关键词 -->`
        ⇒ ⇒ **它被当成真登记** ⇒ ⇒ **关键词在 §9 里一出现 ⇒ 判红**。
        """
        doc = self._doc('## 9. 需要你现在就做的四件事\n'
                        '> 机制说明：`<!-- retracted: 从未生效 -->`（行内示例）\n'
                        '从未生效。\n')
        data = self._write(doc)
        self.assertEqual(data['retractions']['retracted'], [])
        self.assertEqual(data['retractions']['verdict'], 'CONSISTENT')

    def test_a_standalone_marker_with_an_empty_keyword_is_undecidable(self):
        """⚠⚠⚠⚠⚠⚠ **独占一行但关键词是空的 ⇒ 不可判**（不是「一致」）。

        ⚠ **空关键词 ⇒ 不知道该核什么** ⇒ ⇒ **报出来**（不许静默）。
        """
        doc = self._doc('<!-- retracted: -->')
        data = self._write(doc)
        self.assertEqual(data['retractions']['verdict'], 'UNDECIDED')
        self.assertEqual(len(data['retractions']['invalid_marks']), 1)
        self.assertFalse(data['summary']['drifted'])

    def test_the_summary_counts_the_invalid_registrations(self):
        """⚠⚠⚠⚠⚠ **汇总里必须数得出来**（否则它是静默的）。"""
        doc = self._doc('<!-- retracted: -->')
        data = self._write(doc)
        self.assertEqual(data['summary']['retractions_invalid_marks'], 1)

    def test_the_report_shows_the_invalid_registration(self):
        """⚠⚠⚠⚠⚠⚠ **报告里必须看得见**（规则第二百一十四版）。"""
        doc = self._doc('<!-- retracted: -->')
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', doc)
        _rc, out, _e = self.run_cli([])
        lines = [ln for ln in out.splitlines() if '这条撤回登记是空的' in ln]
        self.assertTrue(lines, '报告里没有「这条撤回登记是空的」这一行')

    def test_a_real_standalone_registration_still_works(self):
        """✅ **独占一行的真登记照旧生效**（别把机制改坏了）。"""
        doc = self._doc('<!-- retracted: 从未生效 -->',
                        body9='> 从未生效。\n')
        data = self._write(doc)
        self.assertEqual(data['retractions']['verdict'], 'DRIFTED')
        self.assertIn('从未生效', data['retractions']['still_present'])


class TestStructureAudit(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.103：编号唯一性** —— ⚠ **重号是并发合入的常态，而它一直是静默的**。

    ⚠⚠⚥⚠ **为什么要有这条** —— ⚠ **实测（§5.103）：同一份方案文档里同时有两个 §5.100
    ＋ 9 组推广规则号重号** ⇒ ⇒ ⚠ **而 `collect_section5_angles()` 是「号 ⇒ 内容」的字典
    ⇒ ⇒ ⚠ **重号必然被静默吞掉** ⇒ ⇒ ⚠ **没有任何一层会报它**。

    ⚠ **判据形状**：⚠ **注入合成文本**（⚠ **不读真文档 ⇒ CI hermetic**）
    ＋ ⚠ **一条真仓断言**（⚠ **那才是 CI 上的真闸**）。
    """

    def _doc(self, sections=('5.1', '5.2')):
        out = []
        for s in sections:
            out.append('### %s 某节标题' % s)
            out.append('')
            out.append('正文。')
            out.append('')
        return '\n'.join(out)

    def test_unique_sections_pass(self):
        report = PROBE.audit_structure(self._doc())
        self.assertTrue(report['readable'])
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_sections'], [])
        self.assertEqual(report['duplicate_rules'], [])

    def test_duplicate_section_is_detected(self):
        report = PROBE.audit_structure(self._doc(('5.1', '5.1')))
        self.assertEqual(report['verdict'], 'DUPLICATE')
        self.assertEqual(len(report['duplicate_sections']), 1)
        self.assertEqual(report['duplicate_sections'][0]['number'], '5.1')
        self.assertEqual(report['duplicate_sections'][0]['count'], 2)

    def test_duplicate_rule_definition_is_detected(self):
        text = ('⇒ **推广规则第二百五十一版**：\n正文甲。\n\n'
                '⇒ **推广规则第二百五十一版**：\n正文乙。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(report['verdict'], 'DUPLICATE')
        self.assertEqual(len(report['duplicate_rules']), 1)
        self.assertEqual(report['duplicate_rules'][0]['number'], '二百五十一')
        self.assertEqual(report['duplicate_rules'][0]['count'], 2)

    def test_registered_historical_rule_definition_is_reported_not_drift(self):
        text = ('⇒ **推广规则第三十一版**：历史第一义。\n\n'
                '⇒ **推广规则第三十一版**：历史第二义。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(len(report['duplicate_rules']), 1)
        self.assertEqual(report['unregistered_duplicate_rules'], [])
        self.assertEqual(report['verdict'], 'UNIQUE')

    def test_unregistered_rule_definition_conflict_is_drift(self):
        text = ('⇒ **推广规则第九百零一版**：第一义。\n\n'
                '⇒ **推广规则第九百零一版**：第二义。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(len(report['duplicate_rules']), 1)
        self.assertEqual(len(report['unregistered_duplicate_rules']), 1)
        self.assertEqual(report['verdict'], 'DUPLICATE')

    def test_inline_reference_is_not_a_definition(self):
        """⚠⚠⚥⚠ **行内引用不算定义** —— ⚠ **§5.101 自己就有一处这种引用**。

        ⚠ **若把它当定义 ⇒ 机检会把自己的引用误判成重号**。
        """
        text = ('⚠⚠⚥ **两个数不一样**（⚠ **推广规则第二百五十二版**：⚠ **两类**）\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(report['rule_definition_count'], 0)
        self.assertEqual(report['verdict'], 'UNIQUE')

    def test_definition_with_trailing_note_is_recognized(self):
        """⚠⚠⚥⚠ **规则号后面允许带一句说明** —— ⚠ **§5.103 改号时留的就是这种痕迹**。"""
        text = ('⇒ **推广规则第二百六十一版**（⚠ **原与第 251 版撞号，此处改号**）：\n正文。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(report['rule_definition_count'], 1)
        self.assertEqual(report['verdict'], 'UNIQUE')

    def test_out_of_order_sections_are_detected(self):
        """⚠⚠⚥⚠ **「唯一」还不够** —— ⚠ **「唯一却乱序」同样让读者找错**。"""
        text = ('### 5.101 靠后那节\n正文。\n\n'
                '### 5.100 靠前那节\n正文。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(report['duplicate_sections'], [])
        self.assertEqual(len(report['out_of_order']), 1)
        self.assertEqual(report['out_of_order'][0]['before'], '5.101')
        self.assertEqual(report['out_of_order'][0]['after'], '5.100')

    def test_numeric_order_not_string_order(self):
        """⚠ **按数值比，不按字符串比** —— ⚠ **'5.9' > '5.100' 字符串上成立、数值上不成立**。"""
        text = ('### 5.9 前\n正文。\n\n'
                '### 5.100 后\n正文。\n')
        report = PROBE.audit_structure(text)
        self.assertEqual(report['out_of_order'], [])

    def test_unreadable_is_not_zero_duplicates(self):
        """⚠ **读不到 ≠ 零重复**（推广规则第二百零八版）。"""
        report = PROBE.audit_structure(None)
        self.assertFalse(report['readable'])
        self.assertEqual(report['verdict'], 'UNREADABLE')
        self.assertEqual(report['duplicate_sections'], [])

    def test_real_plan_document_has_no_duplicate_numbers(self):
        """⚠⚠⚥⚠▣⚠▣ **真仓断言** —— ⚠ **那才是 CI 上的真闸**。

        ⚠⚠⚥ **为什么这条必须存在**：⚠ **实测（§5.103）—— 同一份文档里两个 §5.100
        ＋ 9 组规则号重号，而当时没有任何一层会报** ⇒ ⇒ ⚠ **CI 红了就是有人合进来了一个重号**。
        """
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(root, 'docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md')
        with open(path, 'r', encoding='utf-8') as handle:
            text = handle.read()
        # ⚠⚠⚥⚠ **必须走【生产那一条路】** —— ⚠ **推广规则第二百零九版**：
        # ⚠ **判据要【执行】生产那一份** ⇒ ⇒ ⚠ **若直接调 `audit_structure()`，
        # ⚠ **就测不到「结构体检有没有真的挂进 `audit()`」** ⇒ ⇒ ⚠ **那样这条判据
        # ⚠ **会漏掉一整类回归**（⚠ **体检算了但没接上**）
        report = PROBE.audit(root, 'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md')
        report = report['structure']
        self.assertTrue(report.get('readable'),
                        '⚠⚠⚥ **真仓的结构体检没算出来** ⇒ 编号唯一性无人核')
        self.assertEqual(report['verdict'], 'UNIQUE',
                         '⚠⚠⚥ **真仓的编号体检判定不是 UNIQUE**')
        self.assertEqual(
            report['duplicate_sections'], [],
            '⚠⚠⚥ **方案文档里有重号的章节号** ⇒ 读者按号找节会找错'
            '⇒ ⇒ **发 PR 前必须重查 `origin/main` 的最新章节号**')
        self.assertEqual(
            report['duplicate_rules'], [],
            '⚠⚠⚥ **推广规则号被定义了两次** ⇒ 「第 N 版」指向不明')
        self.assertEqual(
            report['out_of_order'], [],
            '⚠⚠⚥ **相邻章节号倒退了** ⇒ 读者按号找节会找错'
            '⇒ ⇒ **新节必须排在同号段的末尾**')
        self.assertEqual(
            report['duplicate_subsections'], [],
            '⚠⚠⚥ **同一父级下的小节号重复** ⇒ 「详见 ⑤」这类指向会失效')


class TestSubsectionNumberAudit(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.103 跟进：同父级小节号也必须唯一**。

    ⚠ **树形作用域是判据核心** —— ⚠ **§5.62 的 ⑥.1 和 §5.63 的 ⑥.1 不是同一父级**。
    """

    def _report(self, *headings):
        text = ''.join('%s\n正文。\n\n' % heading for heading in headings)
        return PROBE.audit_structure('### 5.1 某节\n' + text)

    def test_nested_numbers_in_different_parents_are_not_duplicates(self):
        report = self._report(
            '#### ⑥ 外层\n正文。\n',
            '##### ⑥.1 甲\n正文。\n',
            '#### ⑦ 外层第二节\n正文。\n',
            '##### ⑥.1 乙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_circular_siblings_are_duplicates(self):
        report = self._report('#### ⑤ 甲\n正文。\n', '#### ⑤ 乙\n正文。\n')
        self.assertEqual(len(report['duplicate_subsections']), 1)
        self.assertEqual(report['duplicate_subsections'][0]['label'], '⑤')
        self.assertEqual(report['duplicate_subsections'][0]['count'], 2)

    def test_duplicate_is_scoped_to_parent(self):
        report = self._report(
            '#### ③ 甲\n正文。\n',
            '#### ④ 换层\n正文。\n',
            '##### ④.1 嵌套甲\n正文。\n',
            '##### ④.1 嵌套乙\n正文。\n')
        self.assertEqual(len(report['duplicate_subsections']), 1)
        self.assertEqual(report['duplicate_subsections'][0]['scope'], '④ 换层')

    def test_explicit_next_ordinal_is_not_a_duplicate(self):
        report = self._report(
            '#### ③ 甲\n正文。\n',
            '#### ③之二 乙\n正文。\n',
            '#### ④ 换层\n正文。\n',
            '##### ③之二 嵌套\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_dot_suffix_is_distinct_kind(self):
        report = self._report('#### ⑥ 甲\n正文。\n', '#### ⑥.1 乙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_dash_suffix_is_distinct_ordinal(self):
        report = self._report('#### ⑤ 甲\n正文。\n', '#### ⑤-2 乙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_prime_suffix_is_distinct_kind(self):
        report = self._report('#### ⑥ 甲\n正文。\n', '#### ⑥′ 乙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_double_circular_nested_labels_are_not_subsection_numbers(self):
        report = self._report(
            '#### ⑦ 外层\n正文。\n',
            '##### ⑦① 甲\n正文。\n',
            '##### ⑦② 乙\n正文。\n',
            '##### ⑦③ 丙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

    def test_word_suffix_is_distinct_ordinal(self):
        report = self._report('#### ③ 甲\n正文。\n', '#### ③之二 乙\n正文。\n')
        self.assertEqual(report['verdict'], 'UNIQUE')
        self.assertEqual(report['duplicate_subsections'], [])

if __name__ == '__main__':
    unittest.main()


class SheetMachineColumnTests(_SheetFixture):
    """⚠⚠⚥⚠▣⚠▣ **§5.88：§0.1「一页底片」的「机检」列** —— 底片的数从此有人核。

    ⚠⚠⚥⚠▣⚠▣ **为什么要有这一列** ——
    ⚠ **实测（§5.88 底片逐行复核）：§0.1 的读数列是【散文】**
    ⇒ ⇒ ⚠ **散文里的数字没有任何判据会核对**
    ⇒ ⇒ ⚠⚠⚥ **实测两处已腐** ——
    ⚠ **§4.4 的「MBP 19 台」**（§5.60 在 10-24 就测出订正、**从没回填**）
    ⚠ **§4.8 的「363 未证 / 7.4%」**（§5.84 在 10-24 就测出订正、**从没回填**）
    ⇒ ⇒ ⚠ **根因不是「忘了改」，是「改了也没人知道要改」**
    ⇒ ⇒ ✅ **所以每个角度行的关键数写成〔机检〕声明**
    ⇒ ⇒ ⚠ **而 §7 早就在用同一种写法** ⇒ ⇒ ✅ **不是新机制，是把 §7 搬到 §0.1**
    """

    # —— 夹具：造一份【带「机检」列】的底片 ——

    def make_sheet4(self, machine_cell=None, reading_overrides=None,
                    continuation=None, angle='4.1'):
        """造一份四列表（角度 | 读数 | 判定 | 机检）的 §0.1。

        ⚠ **机检列是第 4 列** ⇒ ⇒ **判据取的是「角度列之后的第 3 格」**
        （⚠ 与 §7 的惯例一致：声明在自己的列里，不塞进「现在」列）。
        """
        machine_cell = (u'〔机检 `x_probe.count=7` @Mac-mini〕'
                        if machine_cell is None else machine_cell)
        rows = self._sheet_rows(reading_overrides)
        titles = self._sec5_titles()
        out = ['### 0.1 一页底片：九个角度\n\n',
               '> 数字全部来自**1 个只读探针**。\n\n',
               '| 角度 | 读数 | 判定 | 机检 |\n|---|---|---|---|\n']
        for ang in sorted(rows):
            tail = ''
            if continuation is not None and ang == angle:
                tail = '\n' + continuation
            out.append('| **§%s** | %s | 判定 | %s |%s\n'
                       % (ang, rows[ang], machine_cell, tail))
        out.append('\n## 1. 诊断\n\n正文\n\n')
        out.append('## 4. 九个角度\n\n')
        for i in range(1, 10):
            out.append('### 4.%d 角度%d\n- `scripts/x_probe.py`\n\n' % (i, i))
        out.append('## 5. 三个波次\n\n### 5.1 不归属任何角度的读数\n'
                   '这里提过 **10 个探针**，但它是**过程记录**，不该被当成现状核对。\n\n')
        for key in sorted(titles, key=lambda s: float(s.split('.')[1])):
            out.append('### %s %s\n正文\n\n' % (key, titles[key]))
        out.append('## 7. 度量\n\n| 指标 | 现在 |\n|---|---|\n')
        out.append('| 探针数 | 1 个探针 |\n')
        out.append('\n> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
                   '新增的台账数、新增的 bet 数。\n'
                   '> **v2 追加**：**新增的「治理表格」数**。\n')
        out.append('\n## 8. 不做什么\n\n| 不做 | 理由 |\n|---|---|\n')
        out.append('| 不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格 | §4.1 |\n')
        self.write('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', ''.join(out))

    # ── ① 真仓：十行每行都有声明 ──────────────────────────────────────
    def test_the_real_sheet_declares_every_row(self):
        """⚠⚠⚥⚠▣⚠▣ **真方案的每一行都必须有〔机检〕声明**（§5.88）。

        ⚠ **通用判据是「有列才逐行核对」（缺口不判红）**
        ⇒ ⇒ ✅ **「真方案必须有这一列」由这条真实仓测试钉住**
        ⇒ ⇒ 📌 **这正是 §5.83 的同一条纪律**（通用判据 + 真实仓测试）。
        """
        sheet = PROBE.audit(str(ROOT))['sheet']
        self.assertEqual(sheet.get('rows_without_declaration'), [],
                         '⚠ **§0.1 有行没有〔机检〕声明** ⇒ ⇒ '
                         '**那一行的数字没有任何判据会核对**')
        self.assertEqual(sheet.get('machine_column_rows'), 10,
                         '⚠ **§0.1 的十行每行都应当带声明**')

    # ── ② 矛盾判红：声明的值在同行散文中找不到 ────────────────────────
    def test_a_declared_value_absent_from_its_row_is_drifted(self):
        """⚠⚠⚥⚠▣⚠▣ **声明的值必须在同一行的读数列里出现**（§5.88）。

        ⚠ **为什么这条能抓住「散文改了、声明没改」** ——
        ⚠ **人把散文的数改了、忘了改声明 ⇒ 声明的旧值在散文里消失 ⇒ 判红**
        ⇒ ⇒ ⚠ **这是 §0.1 从「散文」变成「可核对」的必要条件**。

        ⚠⚠⚥ **测一条判据，就得让它是【唯一的】判红理由**（推广规则第二百一十六版）
        ⇒ ⇒ **只动声明的值，不动别处**。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'〔机检 `x_probe.count=9` @Mac-mini〕')
        sheet = self.sheet()
        self.assertEqual(sheet.get('verdict'), 'DRIFTED')
        bad = sheet.get('decl_value_not_in_reading') or []
        self.assertTrue(bad, '⚠ **声明值与散文对不上，却没被判红**')
        self.assertEqual(bad[0]['declared'], 9)
        self.assertEqual(bad[0]['path'], 'x_probe.count')
        # ⚠⚠⚥ **判红必须看得见【原因】**（推广规则第二百一十四版）
        self.assertIn('机检声明', sheet.get('detail') or '')

    def test_a_declared_value_present_in_its_row_passes(self):
        """⚠ **声明的值在散文里 ⇒ 不判红**（对照组：不是「有机检就红」）。"""
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'〔机检 `x_probe.count=7` @Mac-mini〕')
        sheet = self.sheet()
        self.assertEqual(sheet.get('decl_value_not_in_reading'), [])
        self.assertEqual(sheet.get('verdict'), 'CONSISTENT')

    # ── ③ 缺口不判红 ────────────────────────────────────────────────
    def test_a_row_without_a_declaration_is_only_reported(self):
        """⚠ **缺口不判红**（推广规则：矛盾判红、缺口不判红）。

        ⚠ **没有「机检」列的那一行** ⇒ ⇒ **不判红**（表里没有这一列 ⇒ 不逐行判）
        ⇒ ⇒ ✅ **但必须被报出来**（「这一行没人核」本身就是读数）。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'')
        sheet = self.sheet()
        self.assertEqual(sheet.get('verdict'), 'CONSISTENT')
        self.assertEqual(len(sheet.get('rows_without_declaration') or []), 10,
                         '⚠ **没有声明的行必须被点名**')

    # ── ③-bis 缺口与矛盾必须【看得见】（§5.83 的同一条纪律）─────────
    def test_the_summary_reports_the_machine_column_coverage(self):
        """⚠⚠⚥⚠▣⚠▣ **§5.88 的三个数必须进 `summary`**（§5.88）。

        ⚠ **「缺口不判红」不等于「缺口不报」** —— ⚠ **§5.83 的同一条纪律**
        （⚠ **实测：§5.83 的 `anchor_claimed_but_no_decl` 就是进 summary 的**）
        ⇒ ⇒ ⚠ **判据不许只活在没人看的那个出口里**（§5.88 的题眼就是这个）。

        ⚠⚠⚥ **测一条判据，就得让它是【唯一的】判红理由**（推广规则第二百一十六版）
        ⇒ ⇒ **只让那一行没有声明，别处不动**。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'')
        _rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        summary = data.get('summary') or {}
        for key in ('sheet_machine_column_rows', 'sheet_rows_without_declaration',
                    'sheet_decl_value_not_in_reading'):
            self.assertIn(key, summary,
                          '⚠ **summary 里没有 `%s`** ⇒ ⇒ **这个数没人看得见**'
                          % key)
        self.assertEqual(summary.get('sheet_rows_without_declaration'), 10,
                         '⚠ **缺口数必须是 10**（⚠ **夹具里十行全没声明**）')
        self.assertEqual(summary.get('sheet_machine_column_rows'), 0)

    def test_the_render_shows_the_rows_without_declaration(self):
        """⚠⚠⚥⚠▣⚠▣ **缺口必须让人在报告里看得见**（§5.88）。

        ⚠ **断言必须指到【只有那一行才有的措辞】**（推广规则第二百四十一版）
        ⇒ ⇒ ⚠ **不许只断言「报告里有机检两个字」**（⚠ **那会被旁路**）。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'')
        _rc, out, _e = self.run_cli([])
        self.assertIn('§0.1 机检列覆盖率', out,
                      '⚠ **报告里看不见「机检」列的覆盖率**')
        self.assertIn('没有〔机检〕声明', out,
                      '⚠ **报告里看不见「哪一行没有声明」**')

    def test_the_render_shows_the_contradicting_declaration(self):
        """⚠⚠⚥⚠▣⚠▣ **矛盾必须让人在报告里看得见**（§5.88）。

        ⚠ **判红必须看得见【原因】**（推广规则第二百一十四版）
        ⇒ ⇒ ⚠ **断言要指到【具体那一条声明】**（⚠ **不许只断言「有 DRIFTED」**）。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'〔机检 `x_probe.count=9` @Mac-mini〕')
        _rc, out, _e = self.run_cli([])
        # ⚠⚠⚥⚠▣⚠▣ **断言必须指到【只有 render 那一行才有的措辞】**
        #   （推广规则第二百四十一版）——
        #   ⚠⚠⚥ **第一版这里断言的是「在同行读数列里找不到」**
        #   ⇒ ⇒ ⚠ **而那句措辞也出现在 `detail` 里** ⇒ ⇒ **detail 一渲染就过**
        #   ⇒ ⇒ ⚠ **被旁路了** ⇒ ⇒ ✅ **改成带反引号的完整声明**
        #   （⚠ **detail 里的那份是 `4.1 x_probe.count=9` —— 没有反引号、没有「声明」前缀**）
        self.assertIn('声明 `x_probe.count=9`', out,
                      '⚠ **报告里看不见是哪一条声明矛盾了**')

    # ── ④ 续行必须算进上限 ──────────────────────────────────────────
    def test_the_reading_cap_counts_the_continuation_lines(self):
        """⚠⚠⚥⚠▣⚠▣ **420 字符的上限必须把【续行】算进去**（§5.88）。

        ⚠⚠⚥ **实测（§5.88）：§4.1 那一行的读数被拆成了两个物理行**
        ⇒ ⇒ ⚠ **第二行不是表格行** ⇒ ⇒ ⚠ **量读数列的判据量不到它**
        ⇒ ⇒ ⚠ **上限被绕过了** ⇒ ⇒ ✅ **所以续行必须收进来**。
        """
        self.make_probe('x_probe')
        self.make_sheet4(continuation='· 逐波订正追加' * 60)
        sheet = self.sheet()
        self.assertEqual(sheet.get('verdict'), 'DRIFTED')
        too_long = sheet.get('rows_too_long') or []
        self.assertTrue(any(r['angle'] == '4.1' for r in too_long),
                        '⚠ **续行没被算进上限**：%r' % too_long)
        self.assertGreater(too_long[0]['chars'], PROBE.SHEET_ROW_MAX_CHARS)

    def test_the_continuation_length_is_reported(self):
        """⚠ **续行有多长必须报出来**（否则「量到了」也看不见）。"""
        self.make_probe('x_probe')
        self.make_sheet4(continuation='· 续行内容')
        sheet = self.sheet()
        row = [r for r in (sheet.get('rows') or []) if r['angle'] == '4.1'][0]
        self.assertGreater(row.get('continuation_chars') or 0, 0,
                           '⚠ **续行长度没有被报出来**')

    # ── ⑤ 报告里看得见 ──────────────────────────────────────────────
    def test_the_report_shows_the_row_declarations(self):
        """⚠ **报告要看得见每一行的声明**（推广规则第二百三十九条的同族：
        ⚠ **「认领关系」要的是【归属图】不是【并集】**）。

        ⚠ **读者要能看见「这一行的数归谁核」** ⇒ ⇒ **必须逐行列出来**。
        """
        self.make_probe('x_probe')
        self.make_sheet4(machine_cell=u'〔机检 `x_probe.count=7` @Mac-mini〕')
        sheet = self.sheet()
        decls = sheet.get('row_declarations') or {}
        self.assertTrue(decls, '⚠ **报告里没有逐行的声明**')
        self.assertIn('4.1', decls)
        self.assertEqual(decls['4.1'][0]['path'], 'x_probe.count')
        self.assertEqual(decls['4.1'][0]['value'], 7)


class TestRuleRegistryAudit(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.112：规则号的两副面孔** —— ⚠ **「按号找节」找不找得到**。

    ⚠⚠⚥ **为什么要有这一层** —— ⚠ **§5.103 的口径是「定义点 = 规则号独占一行」**
    ⇒ ⇒ ⚠ **行内引用不算定义**（⚠ **那条口径本身是对的**）
    ⇒ ⇒ ⚠ **但行内引用里有一类【携带标题】** ⇒ ⇒ ⚠ **那也是「这个号在说话」**
    ⇒ ⇒ ⚠⚠⚥ **同一个号说了两句话 ⇒ 「按号找节」必然找错 ⇒ ⇒ 假绿**
    ⇒ ⇒ ⚠ **而 §5.103 的体检器只数「定义点」⇒ ⇒ 它看不见这一类**

    ⚠⚠⚥⚠ **三个读数**（⚠ **只产读数、不判红** —— 遵守「不再加门禁」）：
      ① `rule_title_conflicts` —— ⚠ **一个号 ⇒ 标题逐字不一致**
      ② `rule_dangling_refs`   —— ⚠ **号被引用 ⇒ 但没有任何带标题的出现**
      ③ `rule_prefix_missing`  —— ⚠ **号被陈述了 ⇒ 却没写「推广规则」前缀**
    """

    def _clean_doc(self):
        return ('⇒ **推广规则第二百八十版**：\n'
                '**标题甲** —— 正文。\n\n'
                '⇒ ⇒ 📌 **推广规则第二百八十版**（⚠ **见上**）。\n')

    # ── ① 干净的文档 ──
    def test_a_registered_document_is_clean(self):
        report = PROBE.audit_rule_registry(self._clean_doc())
        self.assertTrue(report['readable'])
        self.assertEqual(report['verdict'], 'CLEAN')
        self.assertEqual(report['rule_title_conflicts'], [])
        self.assertEqual(report['rule_dangling_refs'], [])
        self.assertEqual(report['rule_prefix_missing'], [])

    # ── ② 同号两说 ──
    def test_same_number_with_two_titles_is_detected(self):
        text = ('⇒ **推广规则第二百八十版**：\n'
                '**标题甲** —— 正文。\n\n'
                '⇒ ⇒ 📌 **推广规则第二百八十版**：**标题乙**\n')
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['verdict'], 'CONFLICT')
        self.assertEqual(len(report['rule_title_conflicts']), 1)
        self.assertEqual(report['rule_title_conflicts'][0]['number'], 280)
        self.assertEqual(len(report['rule_title_conflicts'][0]['titles']), 2)

    # ── ③ 悬挂引用 ──
    def test_a_dangling_reference_is_detected(self):
        text = '⇒ ⇒ ✅ **这就是一个例子**（推广规则第七版）\n'
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['verdict'], 'CONFLICT')
        self.assertEqual(len(report['rule_dangling_refs']), 1)
        self.assertEqual(report['rule_dangling_refs'][0]['number'], 7)

    # ── ④ 缺前缀 ──
    def test_a_rule_statement_without_the_prefix_is_detected(self):
        text = '- ⚠ **第二百七十一版：「一个读数要靠解释才合理」**\n'
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['verdict'], 'CONFLICT')
        self.assertEqual(len(report['rule_prefix_missing']), 1)
        self.assertEqual(report['rule_prefix_missing'][0]['number'], 271)

    # ── ⑤ ⚠ 指针形态不承载标题（⇒ 不算「同号两说」）──
    def test_the_pointer_form_carries_no_title(self):
        text = ('⇒ **推广规则第二百八十版**：\n'
                '**标题甲** —— 正文。\n\n'
                '⇒ ⇒ 📌 **推广规则第二百八十版**（⚠ **见 ④**）。\n'
                '⇒ ⇒ 📌 **推广规则第二百八十版**（⚠ **「拿索引当实物」有第二层**）。\n')
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['rule_title_conflicts'], [])

    # ── ⑥ ⚠⚠⚥ **中文数字换算（「零」只清当前位）** ──
    def test_the_chinese_numerals_are_converted_correctly(self):
        """⚠⚠⚥ **踩过的坑**：⚠ **早期版本把「零」当成「清空整个累加值」**
        ⇒ ⇒ ⚠ **「一百零五」被算成 5** ⇒ ⇒ ⚠ **所有含「零」的规则号全归错了桶**
        ⇒ ⇒ ⚠ **「同号两说」的清单因此是假的**（⇒ ⚠ **一个数都不许算错**）。
        """
        cases = {'一百零五': 105, '二百零五': 205, '一百一十': 110,
                 '二百六十五': 265, '二百七十一': 271, '二百七十五': 275,
                 '九十九': 99, '二百八十': 280}
        for text, expected in cases.items():
            self.assertEqual(PROBE.rule_cn_to_int(text), expected,
                             '⚠ **「%s」换算错了** ⇒ ⇒ **整个登记体检的清单都会错**'
                             % text)

    def test_a_rule_number_containing_zero_is_not_misfiled(self):
        """⚠ **含「零」的号必须归到自己的桶**（⚠ **否则「同号两说」是假的**）。"""
        text = ('⇒ **推广规则第一百零五版**：\n'
                '**标题甲** —— 正文。\n\n'
                '⇒ ⇒ 📌 **推广规则第一百零五版**：**标题乙**\n')
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(len(report['rule_title_conflicts']), 1)
        self.assertEqual(report['rule_title_conflicts'][0]['number'], 105)

    # ── ⑦ ⚠ 读不到 ≠ 干净 ──
    def test_an_unreadable_document_is_not_clean(self):
        report = PROBE.audit_rule_registry('')
        self.assertFalse(report['readable'])
        self.assertEqual(report['verdict'], 'UNREADABLE')
        self.assertIn('不可判', report['detail'])

    # ── ⑧ 规范定义点允许带括号注记（标题在下一行）──
    def test_a_canonical_definition_with_a_note_is_registered(self):
        text = ('⇒ **推广规则第二百五十八版**（⚠ **§5.103：原与第 31 版撞号**）：\n'
                '**标题甲** —— 正文。\n')
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['rule_dangling_refs'], [])
        self.assertEqual(report['titled_numbers'], 1)

    # ── ⑨ 纯文本形态也承载标题 ──
    def test_the_plain_text_form_carries_a_title(self):
        text = '⇒ ⇒ ⚠ **于是唯一的红就是那一条冲突**（推广规则第二百一十六版：测一条判据）\n'
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(report['rule_dangling_refs'], [])
        self.assertEqual(report['titled_numbers'], 1)

    # ── ⑩ ⚠⚠⚥ **真仓断言**（那才是 CI 上的真闸）──
    def test_the_real_plan_document_is_clean(self):
        """⚠ **本仓的方案文档必须零冲突**（⚠ **否则「按号找节」就在骗人**）。"""
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
                ).read_text(encoding='utf-8')
        report = PROBE.audit_rule_registry(text)
        self.assertEqual(
            report['rule_title_conflicts'], [],
            '⚠⚠⚥ **同一个规则号说了不止一句话** ⇒ ⇒ **「按号找节」会找错**')
        self.assertEqual(
            report['rule_dangling_refs'], [],
            '⚠⚠⚥ **有规则号被引用、却没有任何带标题的出现** ⇒ ⇒ **「按号找节」找不到**')
        self.assertEqual(
            report['rule_prefix_missing'], [],
            '⚠⚠⚥ **有规则陈述没写「推广规则」前缀** ⇒ ⇒ **体检器根本看不见它**')

    # ── ⑪ 接进 audit() 与渲染 ──
    def test_the_audit_carries_the_registry_readings(self):
        report = PROBE.audit(str(ROOT),
                             plan_doc=str(ROOT / 'docs'
                                          / '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
                             agents_doc=str(ROOT / 'AGENTS.md'))
        self.assertIn('rule_registry', report)
        self.assertIn('rule_title_conflicts', report['summary'])
        self.assertIn('rule_dangling_refs', report['summary'])
        self.assertIn('rule_prefix_missing', report['summary'])

    def test_the_render_shows_the_registry_verdict(self):
        report = PROBE.audit(str(ROOT),
                             plan_doc=str(ROOT / 'docs'
                                          / '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
                             agents_doc=str(ROOT / 'AGENTS.md'))
        text = PROBE.render(report)
        self.assertIn('规则登记体检', text)
        self.assertIn('§5.112', text)


class ForeignSectionRefTests(Fixture):
    """§5.116：外来章节号必须带来源标注（⚠ 「同名」不等于「同一个东西」）。

    ⚠⚠⚥⚠▣ **要守住的不变量** ——
      ① **本文档自己的号**不用标来源（⚠ 否则是噪声）
      ② **本文档没有的号**必须说清是谁的号（⚠ 否则「按号找节」必然找错）
      ③ **反引号里的 `§N` 是字面量**（⚠ 测试夹具里的假号）⇒ ⇒ 不算引用
      ④ **来源名与号之间不许夹汉字**（⚠ 夹了 ⇒ 那是「另一句话里的另一个号」）
    """

    def _plan_with(self, *lines):
        """⚠ 在合成方案末尾追加若干行（⚠ 夹具自己的 § 号都是本文档的号）。"""
        self.make_probe('x_probe')
        self.make_agents('- 条目：\n  - `python3 scripts/x_probe.py` —— 说明\n')
        self.make_plan()
        plan = self.repo / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        text = plan.read_text(encoding='utf-8')
        plan.write_text(text + '\n' + '\n'.join(lines) + '\n',
                        encoding='utf-8')
        return self.audit()['foreign_section_refs']

    # ── ① 判据本身 ──
    def test_foreign_ref_without_source_is_reported(self):
        rep = self._plan_with('这处引了别的文档的 §9.99 却没有说是谁的。')
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(len(rep['unannotated']), 1)
        self.assertEqual(rep['unannotated'][0]['number'], '9.99')

    def test_own_section_number_is_not_foreign(self):
        """⚠ **本文档自己的号不用标来源**（⚠ §5.1 是夹具自己的节号）。"""
        rep = self._plan_with('这处引的是本文档的 §5.1。')
        self.assertEqual(rep['foreign_refs'], 0)
        self.assertEqual(rep['unannotated'], [])

    def test_annotated_foreign_ref_is_annotated(self):
        rep = self._plan_with('这处引的是 Studio §9.99。')
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(rep['unannotated'], [])
        self.assertEqual(rep['refs'][0]['source'], 'Studio')

    def test_source_name_in_backticks_still_annotates(self):
        """⚠ **来源名可能就在反引号里**（⚠ `DOMAIN-META-MODEL.md` §3.4）。"""
        rep = self._plan_with('这处引的是 `MEMORY-INVENTORY.md` §9.4。')
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(rep['unannotated'], [])
        self.assertEqual(rep['refs'][0]['source'], 'MEMORY-INVENTORY.md')

    def test_backticked_number_is_literal_not_a_ref(self):
        """⚠ **反引号里的 `§N` 是字面量**（⚠ 夹具里的假号）⇒ ⇒ 不算引用。"""
        rep = self._plan_with('这里写了个假号 `§9.98` 用来占位。')
        self.assertEqual(rep['foreign_refs'], 0)
        self.assertEqual(rep['unannotated'], [])

    def test_cjk_between_source_and_number_is_not_adjacent(self):
        """⚠ **中间夹了汉字 ⇒ 那是「另一句话里的另一个号」**（⚠ 不算紧邻）。"""
        rep = self._plan_with('Studio 族的过程节 §9.99 在讲别的事。')
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(len(rep['unannotated']), 1)

    def test_gap_beyond_window_is_not_adjacent(self):
        """⚠ **间隔太长 ⇒ 那个来源名配到的其实是【另一句】的号**。"""
        pad = 'x' * 80
        rep = self._plan_with('Studio %s §9.99' % pad)
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(len(rep['unannotated']), 1)

    def test_unregistered_source_name_does_not_annotate(self):
        """⚠ **来源名必须在登记清单里**（⚠ 随便编一个名字不算）。"""
        rep = self._plan_with('别的源 §9.99 在讲别的事。')
        self.assertEqual(rep['foreign_refs'], 1)
        self.assertEqual(len(rep['unannotated']), 1)

    # ── ② 接进 audit() / summary / 渲染 ──
    def test_the_audit_carries_the_foreign_section_refs(self):
        data = self.audit()
        self.assertIn('foreign_section_refs', data)
        self.assertIn('foreign_section_refs', data['summary'])
        self.assertIn('foreign_section_refs_unannotated', data['summary'])

    def test_the_summary_counts_the_unannotated_ones(self):
        """⚠ **summary 里那两个数必须真的等于 audit 出来的数**（⚠ 否则报告在骗人）。"""
        self._plan_with('这处引了别的文档的 §9.99 却没有说是谁的。')
        data = self.audit()
        self.assertEqual(data['summary']['foreign_section_refs'], 1)
        self.assertEqual(data['summary']['foreign_section_refs_unannotated'], 1)

    def test_the_render_shows_the_unannotated_ones(self):
        """⚠ **判据不许只活在没人看的那个出口里**（⚠ §5.88 的题眼）。"""
        self._plan_with('这处引了别的文档的 §9.99 却没有说是谁的。')
        _rc, out, _e = self.run_cli([])
        self.assertIn('外来章节号', out)
        self.assertIn('没带来源标注', out)
        self.assertIn('§9.99', out,
                      '⚠ **报告没有点名是哪一号** ⇒ ⇒ **读者得自己回去找**')

    # ── ③ ⚠⚠⚥⚠▣ 真仓断言（那才是 CI 上的真闸）──
    def test_the_real_plan_has_no_unannotated_foreign_refs(self):
        """⚠⚠⚥⚠▣ **真仓断言** —— ⚠ **那才是 CI 上的真闸**。

        ⚠ **本方案里的外来号（Studio 族 · 蓝图 · 记忆台账 · 域分层模型）
        每一个都必须说清是谁的号**（⚠ 否则「按号找节」在这里失效）。
        """
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
                ).read_text(encoding='utf-8')
        rep = PROBE.audit_foreign_section_refs(text)
        self.assertEqual(
            rep['unannotated'], [],
            '⚠⚠⚥ **有外来章节号没带来源标注** ⇒ ⇒ '
            '「同名」会被读成「同一个东西」⇒ ⇒ **写成「来源名 §号」**')
        self.assertGreater(
            rep['foreign_refs'], 0,
            '⚠⚠⚥ **判据空转** ⇒ ⇒ **外来号一个都没看见 ⇒ 这条断言等于没写**')

    def test_the_real_plan_registers_every_used_source(self):
        """⚠ **判据自己必须有效** —— ⚠ **每个用到的来源名都要在登记清单里**。"""
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
                ).read_text(encoding='utf-8')
        rep = PROBE.audit_foreign_section_refs(text)
        used = {r['source'] for r in rep['refs'] if r['annotated']}
        self.assertTrue(used, '⚠ **一个外来号都没看见 ⇒ 判据空转**')
        for name in used:
            self.assertIn(name, PROBE.FOREIGN_SECTION_SOURCES)


# §5.118 的夹具（⚠ 放在独立文件里 ⇒ ⇒ 不依赖嵌套引号的转义）
_PROBE_FIXTURE = '"""探针说明。\n\n这里提一句 --fail-on-docstring —— docstring 不是定义点。\n"""\nimport argparse\n\n\ndef main(argv=None):\n    ap = argparse.ArgumentParser()\n    ap.add_argument(\'--fail-on-real\', action=\'store_true\')\n    ap.add_argument(\'--json\', action=\'store_true\')\n    args = ap.parse_args(argv)\n    return 0\n'
_SWEEP_FIXTURE = '"""巡检器。"""\n\n\ndef main(argv=None):\n    argv = list(argv or [])\n    argv.append(\'--fail-on-real\')\n    return 0\n'
_SWEEP_RUN_BOUNDED_FIXTURE = '"""巡检器。"""\n\nimport sys\n\n\ndef run_bounded(argv, timeout=None):\n    return 0\n\n\ndef main(argv=None):\n    run_bounded([sys.executable, \'x_probe.py\', \'--fail-on-real\'])\n    return 0\n'
_PROBE_WITH_DECOY_FIXTURE = "import argparse\n\n\ndef helper(x):\n    return x\n\n\ndef main(argv=None):\n    ap = argparse.ArgumentParser()\n    ap.add_argument('--fail-on-real', action='store_true')\n    helper('--fail-on-decoy')\n    return 0\n"
_SWEEP_DOC_IS_FLAG_FIXTURE = '"--fail-on-docstring"\n\n\ndef main(argv=None):\n    return 0\n'
_SWEEP_DOC_ONLY_FIXTURE = '"""巡检器。\n\n这里提过 --fail-on-docstring —— 但没真传。\n"""\n\n\ndef main(argv=None):\n    return 0\n'


class OptInFacesTests(unittest.TestCase):
    """§5.118：绿灯的边界必须可见 —— 探针的门禁面不许悄悄长出来。

    这一波测的是【探针自己的门禁面】——
      日常巡检跑的是 `[探针, --json]`（没有任何 `--fail-on-*`）
      ⇒ ⇒ 探针自己的门禁面【一个都不被日常巡检调用】
      ⇒ ⇒ 「漂 0」那个绿灯，覆盖的只是【声明 vs 实测】那一层

    要守住的不变量——
      ① 面从源码推导（不许手写一份清单 ⇒ 那份清单会腐）
      ② 「唯一面」与「调用组合」是两个数（`--mode` 变体不是新面）
      ③ 形状判据必须用 AST（docstring 里提一句旗标不算）
      ④ 巡检器真传了哪些旗标 —— 从【调用点】推导（不是从文本扫）
      ⑤ 读不到 ≠ 零个面（不可判不许折成 0）
    """

    @classmethod
    def setUpClass(cls):
        cls._fixtures = os.path.join(tempfile.gettempdir(), 'wa68_fixtures')
        os.makedirs(cls._fixtures, exist_ok=True)

    def _fixture(self, name, text):
        path = os.path.join(self._fixtures, name)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        return path

    def _facet(self):
        """加载 runner 模块（唯一实现 ⇒ 不许复制一份扫源码的逻辑）。"""
        import importlib.util
        path = os.path.join(str(ROOT), 'scripts', 'opt_in_faces.py')
        spec = importlib.util.spec_from_file_location('opt_in_faces', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _temp_repo(self, probe_src=None, sweep_src=None, inventory=None):
        """造一个临时仓 —— 判据必须能被测「新增一个面会怎样」。"""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        scripts = os.path.join(tmp, 'scripts')
        docs = os.path.join(tmp, 'docs')
        os.makedirs(scripts)
        os.makedirs(docs)
        probe_src = _PROBE_FIXTURE if probe_src is None else probe_src
        with io.open(os.path.join(scripts, 'x_probe.py'), 'w',
                     encoding='utf-8') as fh:
            fh.write(probe_src)
        sweep_src = '' if sweep_src is None else sweep_src
        with io.open(os.path.join(scripts, 'declaration_drift_sweep.py'), 'w',
                     encoding='utf-8') as fh:
            fh.write(sweep_src)
        if inventory is not None:
            with io.open(os.path.join(docs, 'OPT-IN-FACES.md'), 'w',
                         encoding='utf-8') as fh:
                fh.write(inventory)
        return tmp

    # ── ① 面从源码推导（AST） ──
    def test_faces_are_derived_from_source_not_hardcoded(self):
        """面必须从源码推出来（手写一份 ⇒ 会腐）。"""
        faces = self._facet()
        tmp = self._temp_repo()
        got = faces.unique_faces(tmp)
        self.assertEqual(got, [('x_probe', '--fail-on-real')])

    def test_docstring_mention_is_not_a_face(self):
        """docstring 里提一句旗标不算面（§5.65 的坑）。

        文本扫会把 `--fail-on-docstring` 算进去
        ⇒ ⇒ 判据自己会变红 ⇒ ⇒ 形状判据必须用 AST 的定义点
        """
        faces = self._facet()
        tmp = self._temp_repo()
        got = faces.faces_of(os.path.join(tmp, 'scripts', 'x_probe.py'))
        self.assertEqual(got, ['--fail-on-real'])
        self.assertNotIn('--fail-on-docstring', got)

    def test_a_flag_outside_a_definition_point_is_not_a_face(self):
        """⚠⚠⚥ **旗标只有【定义点】才算面** —— ⚠ **别处提到不算**。

        ⚠ **「`helper('--fail-on-decoy')` 里的那个字面量不是声明**
        ⇒ ⇒ ⚠ **⇒ 把它算成面 ⇒ ⇒ 清单会多出一张不存在的面**
        ⇒ ⇒ ⚠ **⇒ 而「多算」比「少算」更坏**（⚠ **假红方向**）
        """
        faces = self._facet()
        tmp = self._temp_repo(probe_src=_PROBE_WITH_DECOY_FIXTURE)
        got = faces.faces_of(os.path.join(tmp, 'scripts', 'x_probe.py'))
        self.assertEqual(got, ['--fail-on-real'])
        self.assertNotIn('--fail-on-decoy', got)

    def test_mode_variant_is_not_a_new_face(self):
        """「唯一面」按【探针 × 旗标】唯一化（`--mode` 变体不是新面）。"""
        faces = self._facet()
        tmp = self._temp_repo()
        combos = faces.all_faces(tmp)
        unique = faces.unique_faces(tmp)
        self.assertEqual(len(unique), 1)
        self.assertEqual(len(combos), 1)

    def test_extra_combo_only_counts_when_the_probe_exists(self):
        """mode 组合只在【那个探针真的存在】时才算。

        否则临时仓里会凭空多出几个面 ⇒ ⇒ 测试会被噪声绊倒
        """
        faces = self._facet()
        tmp = self._temp_repo()
        names = [n for n, _ in faces.all_faces(tmp)]
        for probe, _extra in faces.EXTRA_COMBOS:
            self.assertNotIn(probe, names)

    # ── ② 巡检器真传了哪些旗标（调用点） ──
    def test_sweep_called_flags_come_from_call_arguments(self):
        """从【调用点】取（只认传给这些函数的实参里的字符串字面量）。"""
        faces = self._facet()
        tmp = self._temp_repo(sweep_src=_SWEEP_RUN_BOUNDED_FIXTURE)
        got = faces.called_flags(
            os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        self.assertEqual(got, {'--fail-on-real'})

    def test_wide_scan_finds_a_flag_appended_to_argv(self):
        """宽口径要认「先 `argv.append(...)` 再传」的形态。

        紧口径（只认进程启动函数的实参）看不见这种写法
        ⇒ ⇒ 若判据只用紧口径 ⇒ ⇒ 会把「调了」说成「没调」
        ⇒ ⇒ 那是假红方向 ⇒ ⇒ 判「没被调用」必须用宽口径
        """
        faces = self._facet()
        tmp = self._temp_repo(sweep_src=_SWEEP_FIXTURE)
        got = faces.wired_flags(
            os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        self.assertEqual(got, {'--fail-on-real'})

    def test_wide_scan_still_ignores_docstring_mention(self):
        """宽口径也必须排除 docstring（⚠ 否则还是假绿）。"""
        faces = self._facet()
        tmp = self._temp_repo(sweep_src=_SWEEP_DOC_ONLY_FIXTURE)
        got = faces.wired_flags(
            os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        self.assertEqual(got, set())

    def test_wide_scan_ignores_a_docstring_that_is_exactly_a_flag(self):
        """⚠⚠⚥ **docstring【整段】就是那个旗标时，也必须被排除**。

        ⚠ **这一项是【唯一】能区分「排除了 docstring」与「没排除」的形态** ——
        ⚠ **docstring 若是「整段文字 + 中间含旗标」**，
        ⚠ **那它本来就以别的字开头 ⇒ ⇒ `startswith` 已经挡住了**
        ⇒ ⇒ ⚠ **⇒ 那样的夹具【测不出任何东西】**（⚠ 等价变异）
        ⇒ ⇒ ⚠ **⇒ 夹具必须挑【能区分】的那个**
        """
        faces = self._facet()
        tmp = self._temp_repo(sweep_src=_SWEEP_DOC_IS_FLAG_FIXTURE)
        got = faces.wired_flags(
            os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        self.assertEqual(got, set())

    def test_docstring_only_mention_is_not_a_called_flag(self):
        """文本扫会撞上 docstring 里的一句提及 ⇒ ⇒ 那是假绿。

        判据说「巡检器跑了这个面」⇒ 实际没跑 ⇒ ⇒ 这是最坏的一种错
        """
        faces = self._facet()
        tmp = self._temp_repo(sweep_src=_SWEEP_DOC_ONLY_FIXTURE)
        got = faces.called_flags(
            os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        self.assertEqual(got, set())

    def test_real_sweep_calls_no_fail_on_flag_at_all(self):
        """真仓断言 —— 巡检器一个门禁面都不调。

        这就是「绿灯的边界」那个事实本身 ⇒ ⇒ 它必须被钉住
        ⇒ ⇒ 将来有人给巡检器加了 `--fail-on-x` ⇒ ⇒ 这条断言红
        ⇒ ⇒ （而那正是我们要的：那时「漂 0」的含义就变了，必须重写文档）
        """
        faces = self._facet()
        sweep_path = os.path.join(str(ROOT), 'scripts',
                                  'declaration_drift_sweep.py')
        self.assertTrue(os.path.exists(sweep_path))
        self.assertEqual(faces.called_flags(sweep_path), set())

    # ── ③ 判据 audit_opt_in_faces ──
    def _audit(self, root):
        return PROBE.audit_opt_in_faces(root)

    def test_unregistered_face_is_reported(self):
        """源码里有、清单里没有 ⇒ 报出来（面不许悄悄长出来）。"""
        tmp = self._temp_repo(inventory='| 探针 | 面 | mini | MBP | 归类 |\n')
        rep = self._audit(tmp)
        self.assertEqual(len(rep['unregistered_faces']), 1)
        self.assertEqual(rep['unregistered_faces'][0],
                         ['x_probe', '--fail-on-real'])

    def test_registered_face_is_not_reported(self):
        """登记了的就不报（否则清单一改就变红）。"""
        inv = ('| 探针 | 面 | mini | MBP | 归类 |\n'
               '|---|---|---:|---:|---|\n'
               '| `x_probe` | `--fail-on-real` | 0 | 0 | 绿 |\n')
        tmp = self._temp_repo(inventory=inv)
        rep = self._audit(tmp)
        self.assertEqual(rep['unregistered_faces'], [])
        self.assertEqual(rep['registered_count'], 1)
        self.assertEqual(rep['face_count'], 1)

    def test_faces_not_run_by_sweep_are_reported(self):
        """「日常巡检不调用的面」要报出来（那就是绿灯的边界）。"""
        tmp = self._temp_repo(sweep_src='')
        rep = self._audit(tmp)
        self.assertEqual(len(rep['faces_not_run_by_sweep']), 1)
        self.assertEqual(rep['sweep_face_flags'], [])

    def test_face_called_by_sweep_is_not_in_not_run(self):
        """巡检器真传了的那个面 ⇒ 不算「不被调用」。

        ⚠ **这里用的是宽口径**（⚠ `argv.append` 形态紧口径看不见）
        ⇒ ⇒ ⚠ **判据宁可多报「可能被调用」，也不要把「调了」说成「没调」**
        """
        tmp = self._temp_repo(sweep_src=_SWEEP_FIXTURE)
        rep = self._audit(tmp)
        self.assertEqual(rep['faces_not_run_by_sweep'], [])
        self.assertEqual(rep['sweep_face_flags_possible'], ['--fail-on-real'])

    def test_missing_inventory_is_not_treated_as_zero_faces(self):
        """读不到 ≠ 零个面（不可判不许折成 0）。

        清单文档读不到 ⇒ ⇒ `readable=False` ⇒ ⇒ 不判红
        """
        tmp = self._temp_repo()
        rep = self._audit(tmp)
        self.assertFalse(rep['readable'])
        self.assertFalse(rep['inventory_readable'])

    def test_missing_sweep_is_not_treated_as_zero_called_faces(self):
        """巡检器读不到 ⇒ ⇒ 不许说「它一个面都没调」（那也是假绿）。"""
        tmp = self._temp_repo()
        os.remove(os.path.join(tmp, 'scripts', 'declaration_drift_sweep.py'))
        rep = self._audit(tmp)
        self.assertFalse(rep['sweep_readable'])

    # ── ④ 接进 audit() / summary / 渲染 ──
    def test_the_audit_carries_the_readings(self):
        report = PROBE.audit(str(ROOT))
        self.assertIn('opt_in_faces', report)
        self.assertIn('opt_in_face_count', report['summary'])
        self.assertIn('opt_in_faces_unregistered', report['summary'])
        self.assertIn('opt_in_faces_not_run_by_sweep', report['summary'])
        faces = report['opt_in_faces']
        self.assertEqual(report['summary']['opt_in_face_count'],
                         faces['face_count'])
        self.assertEqual(report['summary']['opt_in_faces_unregistered'],
                         len(faces['unregistered_faces']))
        self.assertEqual(report['summary']['opt_in_faces_not_run_by_sweep'],
                         len(faces['faces_not_run_by_sweep']))

    def test_the_render_shows_the_green_light_boundary(self):
        """判据不许只活在没人看的那个出口里（§5.88 的题眼）。"""
        report = PROBE.audit(str(ROOT))
        text = PROBE.render(report)
        self.assertIn('门禁面', text)
        self.assertIn('绿灯边界', text)

    # ── ⑤ 真仓断言（那才是 CI 上的真闸）──
    def test_the_real_repo_has_every_face_registered(self):
        """真仓断言 —— 面不许悄悄长出来。

        源码里的每一个 `--fail-on-*` 都必须在 `docs/OPT-IN-FACES.md` 里登记
        ⇒ ⇒ 新增一个面而忘了登记 ⇒ ⇒ CI 红
        """
        rep = PROBE.audit_opt_in_faces(str(ROOT))
        self.assertTrue(
            rep['readable'],
            '清单或巡检器读不到 ⇒ ⇒ 这条断言等于没写')
        self.assertEqual(
            rep['unregistered_faces'], [],
            '有门禁面没登记 ⇒ ⇒ 「绿灯的边界」在变，而没人知道 '
            '⇒ ⇒ 把它登记进 docs/OPT-IN-FACES.md')
        self.assertGreater(
            rep['face_count'], 0,
            '判据空转 ⇒ ⇒ 一个面都没看见 ⇒ 这条断言等于没写')

    def test_the_real_inventory_row_count_matches_the_face_count(self):
        """清单的行数必须等于源码里的面数（两个数混成一个是 §5.102 的老毛病）。

        「唯一面 41」与「调用组合 49」是两个数 ——
          ⇒ ⇒ 清单按【探针 × 旗标】唯一化 ⇒ ⇒ 行数必须等于【唯一面】
        """
        rep = PROBE.audit_opt_in_faces(str(ROOT))
        self.assertEqual(rep['registered_count'], rep['face_count'])

    def test_the_real_sweep_runs_zero_faces(self):
        """真仓断言 —— 「绿灯的边界」这个事实本身。

        实测：日常巡检一个 `--fail-on-*` 都不传
        ⇒ ⇒ 全部 41 个面在日常巡检里都是静默的
        """
        rep = PROBE.audit_opt_in_faces(str(ROOT))
        self.assertEqual(
            rep['sweep_face_flags'], [],
            '巡检器开始调门禁面了 ⇒ ⇒ 「漂 0」的含义变了 '
            '⇒ ⇒ 必须重写 docs/OPT-IN-FACES.md 的结论段')
        self.assertEqual(
            len(rep['faces_not_run_by_sweep']), rep['face_count'],
            '有面被日常巡检调用了 ⇒ ⇒ 同上 ⇒ 必须重写结论段')


class SubsectionIntegrityTests(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.117：小节号的三个口径 ＋ 指向能不能落地**。

    ⚠⚠⚥⚠▣⚠▣ **三个口径必须分开数**（⚠ **§5.102 就是混成一个数才留下了一笔糊涂债**）——
      ① **真重复**（同作用域里逐字相同的圈号两次）⇒ ⇒ ⚠ **指向歧义**
      ② **槽位复用**（同层同圈号：本体 ＋ 续号）⇒ ⇒ ⚠ **插号痕迹**（⚠ **不是歧义**）
      ③ **指向落空**（「详见 ⑦」而那一节里没有 ⑦）⇒ ⇒ ⚠ **真缺陷**

    ⚠⚠⚥ **⚠ 层级就是判据** —— ⚠ **更深一层是【子项】（合法）**
      ⇒ ⇒ ⚠ **同层才是【续号】（槽位被复用）**
      ⇒ ⇒ ⚠ **⚠ 千万别只看形态**（⚠ `-N` 既可能是子项也可能是续段）
    """

    def _report(self, text):
        return PROBE.audit_subsection_integrity(text)

    # ── ① 槽位复用 ──
    def test_same_level_continuation_reuses_the_slot(self):
        rep = self._report(
            '### 5.1 某节\n\n#### ③ 甲\n正文。\n\n#### ③之二 乙\n正文。\n')
        self.assertEqual(len(rep['reused_markers']), 1)
        self.assertEqual(rep['reused_markers'][0]['label'], '③')
        self.assertEqual(rep['reused_markers'][0]['scope'], '5.1')

    def test_deeper_level_is_a_child_not_a_reuse(self):
        """⚠ **更深一层 ⇒ 那是【子项】** ⇒ ⇒ **合法层级，不是复用**。"""
        rep = self._report(
            '### 5.1 某节\n\n#### ④ 甲\n正文。\n\n'
            '##### ④-1 子项一\n正文。\n\n##### ④-2 子项二\n正文。\n')
        self.assertEqual(rep['reused_markers'], [])

    def test_sibling_sub_items_are_not_a_reuse(self):
        """⚠ **同层的两个子项是【两个不同的槽位】** ⇒ ⇒ **不是复用**。"""
        rep = self._report(
            '### 5.1 某节\n\n#### ④ 甲\n正文。\n\n'
            '##### ④-1 子项一\n正文。\n\n##### ④-2 子项二\n正文。\n')
        self.assertEqual(rep['reused_markers'], [])

    def test_out_of_order_reuse_is_flagged(self):
        """⚠ **插号乱序** ⇒ ⚠ **读者数圈号会数错**。"""
        rep = self._report(
            '### 5.1 某节\n\n#### ⑤ 甲\n正文。\n\n#### ⑥ 乙\n正文。\n\n'
            '#### ⑤-2 甲之二\n正文。\n')
        self.assertEqual(len(rep['reused_markers']), 1)
        self.assertTrue(rep['reused_markers'][0]['out_of_order'])

    def test_in_order_reuse_is_not_flagged_as_out_of_order(self):
        rep = self._report(
            '### 5.1 某节\n\n#### ⑤ 甲\n正文。\n\n#### ⑤-2 甲之二\n正文。\n\n'
            '#### ⑥ 乙\n正文。\n')
        self.assertEqual(len(rep['reused_markers']), 1)
        self.assertFalse(rep['reused_markers'][0]['out_of_order'])

    # ── ② 指向落空 ──
    def test_dangling_local_pointer_is_reported(self):
        rep = self._report(
            '### 5.1 某节\n\n#### ③ 甲\n正文。\n\n这里详见 ⑦ 那一段。\n')
        self.assertEqual(len(rep['dangling_pointers']), 1)
        self.assertEqual(rep['dangling_pointers'][0]['kind'],
                         'local_marker_missing')
        self.assertEqual(rep['dangling_pointers'][0]['marker'], '⑦')

    def test_local_pointer_to_an_existing_marker_is_fine(self):
        rep = self._report(
            '### 5.1 某节\n\n#### ③ 甲\n正文。\n\n这里详见 ③ 那一段。\n')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_cross_section_pointer_is_checked_against_the_target(self):
        """⚠ **跨节指向按【目标节】解析** ⇒ ⇒ **目标节里没有那个号 ⇒ 落空**。"""
        rep = self._report(
            '### 5.1 甲节\n\n#### ③ 甲\n正文。\n\n'
            '### 5.2 乙节\n\n#### ④ 乙\n正文。\n\n这里见 §5.1 ⑤ 那一段。\n')
        self.assertEqual(len(rep['dangling_pointers']), 1)
        self.assertEqual(rep['dangling_pointers'][0]['kind'],
                         'target_marker_missing')
        self.assertEqual(rep['dangling_pointers'][0]['target'], '5.1')

    def test_cross_section_pointer_to_an_existing_target_is_fine(self):
        rep = self._report(
            '### 5.1 甲节\n\n#### ③ 甲\n正文。\n\n'
            '### 5.2 乙节\n\n#### ④ 乙\n正文。\n\n这里见 §5.1 ③ 那一段。\n')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_cross_section_pointer_to_a_missing_section_is_reported(self):
        rep = self._report(
            '### 5.1 甲节\n\n#### ③ 甲\n正文。\n\n这里见 §5.9 ③ 那一段。\n')
        self.assertEqual(len(rep['dangling_pointers']), 1)
        self.assertEqual(rep['dangling_pointers'][0]['kind'],
                         'target_section_missing')

    def test_quoted_example_is_not_a_pointer(self):
        """⚠ **举例不是指向** ⇒ ⇒ **「」里的不算**。"""
        rep = self._report(
            '### 5.1 某节\n\n#### ③ 甲\n正文。\n\n'
            '本波只登记（⚠ 「详见 ⑦」这类指向要逐节核对）。\n')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_backticked_pointer_is_not_a_pointer(self):
        rep = self._report(
            '### 5.1 某节\n\n#### ③ 甲\n正文。\n\n'
            '这里写了个例子 `详见 ⑦` 用来占位。\n')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_pointer_in_a_scope_without_numbered_subsections_is_not_judged(self):
        """⚠ **本节一个带圈号的小节都没有 ⇒ 不可判** ⇒ ⇒ **不报**（⚠ 报了就是假红）。"""
        rep = self._report(
            '### 5.1 某节\n\n正文里有一句详见 ⑦ 那一段。\n')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_ambiguous_pointer_is_reported(self):
        """⚠ **目标节里那个号不止一个 ⇒ 指向有歧义**（⚠ 这才是「详见 ⑤」失效）。"""
        rep = self._report(
            '### 5.1 某节\n\n#### ⑤ 甲\n正文。\n\n#### ⑤ 乙\n正文。\n\n'
            '这里详见 ⑤ 那一段。\n')
        self.assertEqual(len(rep['ambiguous_pointers']), 1)
        self.assertEqual(rep['ambiguous_pointers'][0]['kind'],
                         'local_marker_ambiguous')
        self.assertEqual(rep['dangling_pointers'], [])

    def test_ambiguous_cross_section_pointer_is_reported(self):
        """⚠ **跨节指向也要看目标节里那个号是不是唯一**（⚠ 同一条害，两条路）。"""
        rep = self._report(
            '### 5.1 甲节\n\n#### ⑤ 甲\n正文。\n\n#### ⑤ 乙\n正文。\n\n'
            '### 5.2 乙节\n\n#### ④ 乙\n正文。\n\n这里见 §5.1 ⑤ 那一段。\n')
        self.assertEqual(len(rep['ambiguous_pointers']), 1)
        self.assertEqual(rep['ambiguous_pointers'][0]['kind'],
                         'target_marker_ambiguous')
        self.assertEqual(rep['dangling_pointers'], [])

    # ── ③ 接进 audit() / summary ──
    def test_the_audit_carries_the_readings(self):
        report = PROBE.audit(str(ROOT))
        self.assertIn('subsection_integrity', report)
        self.assertIn('reused_subsection_markers', report['summary'])
        self.assertIn('dangling_section_pointers', report['summary'])
        self.assertIn('ambiguous_section_pointers', report['summary'])
        self.assertIn('section_pointer_count', report['summary'])
        # ⚠⚠⚥ **summary 里的数必须真的等于 audit 出来的数**（⚠ 否则报告在骗人）
        integrity = report['subsection_integrity']
        self.assertEqual(report['summary']['reused_subsection_markers'],
                         len(integrity['reused_markers']))
        self.assertEqual(report['summary']['dangling_section_pointers'],
                         len(integrity['dangling_pointers']))
        self.assertEqual(report['summary']['ambiguous_section_pointers'],
                         len(integrity['ambiguous_pointers']))
        self.assertEqual(report['summary']['section_pointer_count'],
                         integrity['pointer_count'])

    def test_the_render_shows_the_reuse_and_the_pointers(self):
        report = PROBE.audit(str(ROOT))
        text = PROBE.render(report)
        self.assertIn('小节号槽位复用', text)
        self.assertIn('落空', text)

    # ── ④ ⚠⚠⚥⚠▣ 真仓断言（那才是 CI 上的真闸）──
    def test_the_real_plan_has_no_dangling_pointers(self):
        """⚠⚠⚥⚠▣ **真仓断言** —— ⚠ **指向必须能落地**。

        ⚠ **§5.102 留下的债就是这一条**（⚠ 「详见 ⑦」这类指向失效）
        ⇒ ⇒ ⚠ **本波逐节核对过：全部落地** ⇒ ⇒ ⚠ **这条断言把「核对过」变成可复核的**
        """
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
                ).read_text(encoding='utf-8')
        rep = PROBE.audit_subsection_integrity(text)
        self.assertEqual(
            rep['dangling_pointers'], [],
            '⚠⚠⚥ **有指向落空** ⇒ ⇒ **读者按指向找不到东西**')
        self.assertEqual(
            rep['ambiguous_pointers'], [],
            '⚠⚠⚥ **有指向有歧义** ⇒ ⇒ **「详见 ⑤」指不到唯一的东西**')
        self.assertGreater(
            rep['pointer_count'], 0,
            '⚠⚠⚥ **判据空转** ⇒ ⇒ **一个指向都没看见 ⇒ 这条断言等于没写**')

    def test_the_real_plan_reuse_count_is_pinned(self):
        """⚠ **复用形态是【登记】不是【债】** ⇒ ⇒ ⚠ **但它必须被钉住**。

        ⚠ **钉住的含义**：⚠ **将来有人新增一处同层续号 ⇒ ⇒ 合同测试红**
        ⇒ ⇒ ⚠ **逼着那一波把数字写进文档**（⚠ §5.102 的债就是这么烂掉的）
        """
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
                ).read_text(encoding='utf-8')
        rep = PROBE.audit_subsection_integrity(text)
        self.assertEqual(len(rep['reused_markers']), 5)
        self.assertEqual(sorted({r['scope'] for r in rep['reused_markers']}),
                         ['5.43', '5.60', '5.80'])
        self.assertEqual(
            len([r for r in rep['reused_markers'] if r['out_of_order']]), 1,
            '⚠ **插号乱序只有 §5.80 的 ⑤-2 一处** ⇒ ⇒ 数字变了就要改文档')


# ─────────────────────────────────────────── §5.x 小节的住处（§5.145 / USER-ACTIONS #90）

def misplaced_section5(text):
    """⚠ **§5.x 小节住在 §5 区之外的那些**（⚠ 返回 `[(行号, 号)]`）。

    ⚠⚠⚥⚠▣ **为什么这条要存在**（⚠ USER-ACTIONS **#90** · ⚠ §5.145）——
      ⚠ §5.x 小节是**过程记录**（⚠ 当年写「11 个探针」是对的 ⇒ ⇒ **不算漂移**）
      ⇒ ⇒ 但它们被**追加在文档尾部**时 ⇒ ⇒ **物理地落在 §7 的正文范围内**
      ⇒ ⇒ 「当前口径区」的扫描（⚠ §0.1 / §7 / §10）会把【过程记录】当成【现役声明】
      ⇒ ⇒ ⇒ **⇒ 判据的意图写着「§5.x 是过程记录」，⚠ 而结构让它不是**
      ⇒ ⇒ ⇒ **⇒ 所以「§5.x 小节必须住在 §5 区」是一条【结构契约】**
    """
    lines = text.split('\n')
    start = None
    end = None
    for i, line in enumerate(lines):
        if start is None and re.match(r'^##\s+5\.\s', line):
            start = i
            continue
        if start is not None and re.match(r'^##\s+6\.\s', line):
            end = i
            break
    if start is None or end is None:
        return [(-1, '<§5 区缺失>')]
    bad = []
    for i, line in enumerate(lines):
        m = re.match(r'^###\s+(5\.\d+)\s', line)
        if m and not (start < i < end):
            bad.append((i + 1, m.group(1)))
    return bad


class Section5PlacementTests(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.x 小节必须住在 §5 区**（⚠ §5.145 · ⚠ USER-ACTIONS **#90**）。

    ⚠⚠⚥ **⚠ 这不是文风问题，是【机器口径】问题** ——
      ⚠ §7 的正文范围＝「当前口径区」⇒ ⇒ 落在那儿的 §5.x 小节会被
      ⚠ 「探针数声明」的扫描读到 ⇒ ⇒ **过程记录被当成了现役声明**
      ⇒ ⇒ ⇒ **⇒ 真洞已经现场复现过一次**（⚠ §5.144 那节里的表格被读成了度量表的行）
    """

    def _plan_text(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            return fh.read()

    # ── ① hermetic ──
    def test_a_section5_inside_section7_is_misplaced(self):
        """⚠ **hermetic**：⚠ §5.x 落在 §7 的正文范围里 ⇒ ⇒ 报「住错了区」。"""
        text = ('## 5. 三个波次\n\n### 5.1 某节\n\n正文。\n\n'
                '## 6. 只开 5 个 bet\n\n## 7. 度量\n\n'
                '### 5.2 越界的那节\n\n正文。\n\n## 8. 不做什么\n')
        self.assertEqual([n for _line, n in misplaced_section5(text)], ['5.2'])

    def test_a_section5_inside_section5_is_fine(self):
        """⚠ **hermetic**：⚠ 住在 §5 区里 ⇒ ⇒ 不报。"""
        text = ('## 5. 三个波次\n\n### 5.1 某节\n\n正文。\n\n'
                '## 6. 只开 5 个 bet\n\n## 7. 度量\n\n正文。\n\n'
                '## 8. 不做什么\n')
        self.assertEqual(misplaced_section5(text), [])

    def test_a_missing_section5_area_is_reported(self):
        """⚠ **§5 区都读不到 ⇒ ⇒ 报出来**（⚠ 读不到 ≠ 通过）。"""
        self.assertEqual(misplaced_section5('# 0. 一句话\n\n正文。\n'),
                         [(-1, '<§5 区缺失>')])

    # ── ② 真仓断言（⚠ 那才是 CI 上的真闸）──
    def test_the_real_plan_keeps_every_section5_inside_section5(self):
        """⚠⚠⚥ **真仓断言**（⚠ 每一个 §5.x 都必须住在 §5 区）。"""
        bad = misplaced_section5(self._plan_text())
        self.assertEqual(
            bad, [],
            '⚠⚠⚥ **这些 §5.x 小节住在 §5 区之外** ⇒ ⇒ 过程记录会被「当前口径区」'
            '当成现役声明（⚠ USER-ACTIONS #90）：%s' % bad)

    def test_the_real_plan_really_has_section5_sections(self):
        """⚠ **不许空过**（⚠ 一个 §5.x 都没有 ⇒ ⇒ 上面那条断言就是空的）。"""
        count = len(re.findall(r'^###\s+5\.\d+\s', self._plan_text(), re.M))
        self.assertGreater(count, 0,
                           '⚠ 方案里一个 §5.x 小节都没有 ⇒ ⇒ 那条断言是空的')

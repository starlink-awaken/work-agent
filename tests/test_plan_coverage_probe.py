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


if __name__ == '__main__':
    unittest.main()

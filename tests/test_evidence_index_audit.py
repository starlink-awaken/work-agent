"""**「证据索引」体检** 的合同测试（§5.140 · **hermetic**）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假方案文档 ＋ 假仓内文件清单**
⇒ ⇒ ⚠ **不读真仓** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一行索引就红是不许的**。
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'evidence_index_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('evidence_index_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **假索引表** —— ⚠ **每一种指法各来一行**：
#: ⚠ 节号指路 ＋ 仓内路径 · 只指别的仓 · 只指机器上 · 只指一个仓内没有的同名路径 ·
#: ⚠ 一行命令（⚠ 带参数）· 一行纯叙述（⚠ 一个路径形状都没有）
DEFAULT_ROWS = (
    ('**结论一**（§5.41）', '实测：`config/real.json` 里写着 **3** 条'),
    ('**结论二**', '对方仓的：`projects/omo/src/omo/x.py`'),
    ('**结论三**', '机器上：`~/.config/omlxc/config.toml`'),
    ('**结论四**', '看着像本仓的：`config/gone.py`'),
    ('**结论五**', '纯叙述：日志里写着 `no_candidate` × 555'),
    ('**结论六**', '本仓的 `docs/plan.md` 里写着'),
)

#: ⚠ **假仓内文件清单**（⚠ 只列存在的）
FIXTURE_REPO_FILES = ('config/real.json', 'docs/plan.md', 'scripts/x.py')


def build_plan(rows=None, header=True, tail=True):
    """⚠ 假方案文档 —— ⚠ **§11 是一张两列表**（⚠ 结论 | 出处）。"""
    rows = DEFAULT_ROWS if rows is None else rows
    body = '## 5.41 某个小节\n\n正文\n\n## 5.42 另一个小节\n\n正文\n\n'
    body += '## 11. 证据索引\n\n'
    if header:
        body += '| 结论 | 出处 |\n|---|---|\n'
    for concl, src in rows:
        body += '| %s | %s |\n' % (concl, src)
    if tail:
        body += '\n## 12. 下一节\n\n这一节不在索引里\n'
    return body


def fixture_audit(**kwargs):
    """⚠ 跑一次体检 —— ⚠ **全部输入都是夹具**（⚠ 不读真仓）。"""
    kwargs.setdefault('text', build_plan())
    kwargs.setdefault('repo_files', list(FIXTURE_REPO_FILES))
    return AUDIT.audit(**kwargs)


def row_by_index(out, index):
    for row in out['rows']:
        if row['index'] == index:
            return row
    raise AssertionError('找不到第 %d 行' % index)


class EvidenceIndexAuditContract(unittest.TestCase):
    """⚠ 体检本身的合同 —— ⚠ **三种指法 · 四个面 · 三个口径纪律**。"""

    # —— ① 读不到 ——

    def test_unreadable_plan_is_not_a_clean_bill(self):
        """⚠⚠⚥ **方案文档读不到 ⇒ ⇒ 不可判 ≠ 没有索引**。"""
        out = fixture_audit(text='')
        self.assertFalse(out['readable'])
        self.assertEqual(out['verdict'], 'UNREADABLE')
        self.assertIn('不可判', out['detail'])

    def test_missing_index_section_is_not_zero_rows(self):
        """⚠⚠⚥ **§11 读不到 ⇒ ⇒ 不可判 ≠ 零行**。"""
        out = fixture_audit(text='## 5.41 某个小节\n\n正文\n')
        self.assertFalse(out['index']['section_found'])
        self.assertEqual(out['index']['rows_total'], 0)
        self.assertEqual(out['verdict'], 'UNREADABLE')
        self.assertIn('不可判', out['detail'])

    # —— ② 取行 ——

    def test_index_section_found_and_rows_counted(self):
        """⚠ **§11 的表被找到、行被数出来**。"""
        out = fixture_audit()
        self.assertTrue(out['index']['section_found'])
        self.assertEqual(out['index']['rows_total'], 6)

    def test_the_header_row_is_not_counted_as_a_row(self):
        """⚠ **表头那一行不许被当数据行**。"""
        out = fixture_audit()
        concls = [r['conclusion'] for r in out['rows']]
        self.assertNotIn('结论', concls)

    def test_a_table_without_a_header_keeps_its_first_row(self):
        """⚠⚠⚥ **不能无脑切掉第一行** —— ⚠ 万一没有表头，第一行就是真数据。"""
        out = fixture_audit(text=build_plan(header=False))
        self.assertEqual(out['index']['rows_total'], 6)

    def test_the_section_stops_at_the_next_heading(self):
        """⚠⚠⚥ **§11 那一节不许越界吃下一节**。"""
        text = build_plan() + '\n## 12. 下一节\n\n| 假的 | `config/real.json` |\n'
        out = fixture_audit(text=text)
        self.assertEqual(out['index']['rows_total'], 6)

    # —— ③ 三种指法 ——

    def test_a_section_pointer_is_found(self):
        """⚠ **指向方案里的小节 ⇒ ⇒ 算「节号指路」**。"""
        out = fixture_audit()
        row = row_by_index(out, 1)
        self.assertEqual(row['section_pointers'], ['5.41'])

    def test_a_pointer_to_a_missing_section_is_not_counted(self):
        """⚠⚠⚥ **指向一个不存在的节号 ⇒ ⇒ 不算指路**（⚠ 那是落空的指向）。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**（§9.99）', '实测：`config/real.json`'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['section_pointers'], [])

    def test_a_reachable_path_is_found(self):
        """⚠ **仓内存在的路径 ⇒ ⇒ 可达**。"""
        out = fixture_audit()
        row = row_by_index(out, 1)
        self.assertEqual(row['reachable'], ['config/real.json'])

    def test_a_missing_path_with_a_known_top_level_is_unreachable(self):
        """⚠⚠⚥ **首段与本仓顶层同名、⚠ 但本仓没有 ⇒ ⇒ 「按字面打不开」**。"""
        out = fixture_audit()
        row = row_by_index(out, 4)
        self.assertEqual(row['unreachable'], ['config/gone.py'])
        self.assertEqual(row['reachable'], [])

    def test_a_path_outside_the_repo_is_foreign(self):
        """⚠ **首段不是本仓顶层 ⇒ ⇒ 那是别的仓的路径**（⚠ 本仓不可判）。"""
        out = fixture_audit()
        row = row_by_index(out, 2)
        self.assertEqual(row['foreign'], ['projects/omo/src/omo/x.py'])
        self.assertEqual(row['unreachable'], [])

    def test_a_machine_path_is_machine_state(self):
        """⚠ **`~/…` ⇒ ⇒ 机器上的路径**（⚠ 本仓读不到）。"""
        out = fixture_audit()
        row = row_by_index(out, 3)
        self.assertEqual(row['machine'], 1)
        self.assertEqual(row['reachable'], [])

    def test_a_glob_is_not_resolvable(self):
        """⚠⚠⚥ **模式（`tests/unit/x_*`）⇒ ⇒ 没法查存在性 ⇒ ⇒ 不可判**。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '对方仓的：`tests/unit/test_x_*.py`'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['glob'], 1)
        self.assertEqual(row['unreachable'], [])
        self.assertEqual(row['reachable'], [])

    def test_a_command_with_flags_is_not_a_path(self):
        """⚠⚠⚥⚠§ **⚠ 本波自踩**：⚠ **带参数的那一条不是路径** ——
        ⚠ `scripts/x.py --mode liveness` ⇒ ⇒ 照字面当路径 ⇒ ⇒ **会被误报成「落空」**。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '实测：`scripts/x.py --mode liveness`'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['unreachable'], [])
        self.assertEqual(row['reachable'], ['scripts/x.py'])

    def test_a_path_inside_a_command_is_still_found(self):
        """⚠ **命令里那个路径照样要认出来**（⚠ `python3 scripts/x.py --mode offline`）。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '跑 `python3 scripts/x.py --mode offline` 得数'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['reachable'], ['scripts/x.py'])

    def test_a_line_suffix_is_stripped(self):
        """⚠ **`:12` 这种行号后缀不许混进路径**。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '实测：`scripts/x.py:12` 的那行'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['reachable'], ['scripts/x.py'])

    def test_a_line_range_suffix_is_stripped(self):
        """⚠⚠⚥ **`:22-26/79-114` 这种范围后缀也要洗掉**（⚠ 本波自踩）。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '实测：`scripts/x.py:22-26/79-114` 的那几行'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['reachable'], ['scripts/x.py'])

    def test_a_directory_citation_is_reachable(self):
        """⚠⚠⚥ **一条引用可能指向一个目录** —— ⚠ 目录也算打得开。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '实测：`scripts/` 这个目录'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['reachable'], ['scripts'])

    def test_section_pointers_from_both_cells_are_reported(self):
        """⚠⚠⚥ **两格各自引的小节都要被认出来** ——
        ⚠ 结论里引一个、⚠ 出处里引一个 ⇒ ⇒ **两处都算指路**（⚠ 报得出来源）。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**（§5.41）', '另见 §5.42 的 `config/real.json`'),)))
        row = row_by_index(out, 1)
        self.assertEqual(row['section_pointers'], ['5.41', '5.42'])

    def test_a_heading_without_trailing_space_is_found(self):
        """⚠⚠⚥⚠§ **⚠ 本波自踩**：⚠ **标题后面没有空白时也要认出来** ——
        ⚠ 光杆标题 `## 6.` ⇒ ⇒ 漏了它 ⇒ ⇒ 指向它的引用会变成「落空」。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**（§6）', '实测：`scripts/x.py`'),)).replace(
                '## 5.41 某个小节', '## 5.41 某个小节\n\n## 6.'))
        row = row_by_index(out, 1)
        self.assertEqual(row['section_pointers'], ['6'])

    # —— ④ 四个面 ——

    def test_scale_reports_the_faces_separately(self):
        """⚠⚠⚥ **规模面** ＝ 有多少行 · 两种指法各覆盖多少。"""
        out = fixture_audit()
        scale = out['scale']
        self.assertEqual(scale['rows_total'], 6)
        self.assertEqual(scale['rows_with_section_pointer'], 1)
        self.assertEqual(scale['rows_with_path_pointer'], 5)
        self.assertEqual(scale['rows_with_reachable'], 2)
        self.assertEqual(scale['rows_with_both'], 1)
        self.assertEqual(scale['rows_with_neither'], 1)

    def test_harm_counts_the_unreachable_rows(self):
        """⚠⚠⚥ **危害面** ＝ 「按字面在本仓打不开」的行。"""
        out = fixture_audit()
        self.assertEqual(out['harm']['unreachable_rows'], 1)
        self.assertEqual(out['harm']['rows'], [4])

    def test_harm_reports_the_paths(self):
        """⚠ **落空的是哪几条路径 ⇒ ⇒ 必须报出来**（⚠ 不许只报数）。"""
        out = fixture_audit()
        self.assertEqual(out['harm']['paths'], ['config/gone.py'])

    def test_harm_says_the_cause_is_unjudgeable(self):
        """⚠⚠⚥⚠§ **报「落空」时必须同时说【成因不可判】** —— ⚠
        ⚠ 跨仓的裸路径 · 对方仓的引文 · 还是本仓里已经没了 ⇒ ⇒ **本仓分不出来**。"""
        out = fixture_audit()
        self.assertIn('不可判', out['harm']['note'])

    def test_a_partially_reachable_row_is_reported_separately(self):
        """⚠⚠⚥ **行内有一部分打得开 ⇒ ⇒ 那就单列**（⚠ 不许跟「整行打不开」折成一个数）。"""
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**', '本仓的 `config/real.json` · 对方的 `config/gone.py`'),)))
        self.assertEqual(out['harm']['unreachable_rows'], 1)
        self.assertEqual(out['harm']['rows_partially_reachable'], 1)
        self.assertEqual(out['harm']['rows_partially_reachable_index'], [1])

    def test_verdict_reflects_the_harm_face(self):
        """⚠ **结论面要看危害面**（⚠ 有落空 ⇒ ⇒ 不是「全部可追溯」）。"""
        self.assertEqual(fixture_audit()['verdict'], 'UNREACHABLE_FOUND')
        out = fixture_audit(text=build_plan(rows=(
            ('**结论**（§5.41）', '实测：`config/real.json`'),)))
        self.assertEqual(out['verdict'], 'FULLY_TRACEABLE')

    def test_unjudgeable_is_not_reported_as_zero(self):
        """⚠⚠⚥ **不可判 ≠ 零** —— ⚠ 出处在别的仓 / 机器上的那些行必须单列。"""
        out = fixture_audit()
        self.assertEqual(out['unjudgeable']['rows_off_repo'], 2)
        self.assertEqual(out['unjudgeable']['rows_off_repo_index'], [2, 3])

    def test_unjudgeable_separates_off_repo_from_no_locator(self):
        """⚠⚠⚥⚠§ **「在仓外」与「一个路径形状都没有」是两问** ——
        ⚠ 折成一个就是假绿（⚠ 前者【定位得到】，⚠ 后者【机器指不到】）。"""
        out = fixture_audit()
        self.assertEqual(out['unjudgeable']['rows_no_locator'], 1)
        self.assertEqual(out['unjudgeable']['rows_no_locator_index'], [5])

    def test_links_counts_rows_without_a_section_pointer(self):
        """⚠ **连线面** ＝ 「按号找节落空」的行（⚠ 索引的指路功能对它们不成立）。"""
        out = fixture_audit()
        self.assertEqual(out['links']['rows_without_section_pointer'], 5)
        self.assertEqual(out['links']['rows'], [2, 3, 4, 5, 6])

    def test_links_says_it_cannot_judge_the_cause(self):
        """⚠⚠⚥ **本判据判不出那些结论在方案里有没有对应的小节** ⇒ ⇒ **不可判**。"""
        out = fixture_audit()
        self.assertIn('不可判', out['links']['note'])

    def test_the_detail_summary_carries_the_real_numbers(self):
        """⚠⚠⚥⚠§ **⚠ 人读的那一句摘要也得被钉住**（⚠ §5.139 自踩过这个坑）——
        ⚠ **结构化字段对，⚠ 不等于摘要对**。"""
        detail = fixture_audit()['detail']
        self.assertIn('证据索引 6 行', detail)
        self.assertIn('有节号指路 1 行', detail)
        self.assertIn('有路径指路 5 行', detail)
        self.assertIn('**2 行**的出处在本仓打得开', detail)
        self.assertIn('**1 行**的出处【按字面在本仓打不开】', detail)
        self.assertIn('**2 行**的出处只在仓外 / 机器上', detail)
        self.assertIn('**1 行**的出处一个路径形状都没有', detail)

    def test_the_scale_and_harm_faces_are_not_the_same_number(self):
        """⚠⚠⚥ **规模面与危害面不许折成一个数**（⚠ §5.138 那条纪律）。"""
        out = fixture_audit()
        self.assertNotEqual(out['scale']['rows_total'], out['harm']['unreachable_rows'])

    def test_audit_is_deterministic(self):
        """⚠ **同一份输入 ⇒ ⇒ 同一个读数**（⚠ 两台机必须一样）。"""
        a = fixture_audit()
        b = fixture_audit()
        self.assertEqual(json.dumps(a, ensure_ascii=False, sort_keys=True),
                         json.dumps(b, ensure_ascii=False, sort_keys=True))


class ScriptShapeContract(unittest.TestCase):
    """⚠⚠⚥ **脚本本身的形状** —— ⚠ 家规与仓级不变量。"""

    def setUp(self):
        with io.open(SCRIPT, encoding='utf-8') as fh:
            self.source = fh.read()
        self.tree = ast.parse(self.source)

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        bad = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_script_uses_no_subprocess(self):
        """⚠⚠⚥ **§5.115 形状契约** —— ⚠ 不许出现 `subprocess.run` 等。"""
        for name in ('run', 'check_output', 'check_call', 'Popen'):
            self.assertNotIn('subprocess.%s' % name, self.source)

    def test_the_script_declares_no_fail_on_face(self):
        """⚠⚠⚥ **门禁面不许悄悄长出来** ⇒ ⇒ `--fail-on-*` 一个都不许有。"""
        flags = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_is_not_a_probe(self):
        """⚠ **探针数仍是 13** ⇒ ⇒ 文件名不许以 `_probe.py` 结尾。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_reuses_the_shared_implementations(self):
        """⚠⚠⚥⚠§ **唯一实现不许复制** —— ⚠ 那两份必须被【引】。"""
        self.assertIn('import self_limit_audit as _sla', self.source)
        self.assertIn('import plan_coverage_probe as _pcp', self.source)
        for copied in ('def list_repo_files(', 'def read_text(',
                       'def slice_between('):
            self.assertNotIn(copied, self.source)

    def test_the_script_only_reads_inside_the_given_root(self):
        """⚠⚠⚥ **只读** —— ⚠ 脚本不许写文件（⚠ 没有 `open(..., 'w')`）。"""
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == 'open':
                mode = None
                for arg in node.args[1:2]:
                    if isinstance(arg, ast.Constant):
                        mode = arg.value
                for kw in node.keywords:
                    if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
                        mode = kw.value.value
                self.assertNotIn('w', str(mode or ''))
                self.assertNotIn('a', str(mode or ''))
                self.assertNotIn('+', str(mode or ''))


class RealRepoRelationContract(unittest.TestCase):
    """⚠⚠⚥ **真仓只钉关系，⚠ 不钉绝对数** —— ⚠ 每加一行索引就红是不许的。"""

    @classmethod
    def setUpClass(cls):
        import self_limit_audit as sla
        cls.plan = sla.read_text(str(ROOT / 'docs'
                                    / '2026-10-22-GLOBAL-ITERATION-PLAN.md'))
        cls.files = sla.list_repo_files(str(ROOT))
        cls.out = AUDIT.audit(cls.plan, repo_files=cls.files)

    def test_the_real_plan_is_readable(self):
        """⚠ **真方案文档读得到**。"""
        self.assertTrue(self.out['readable'])

    def test_the_real_index_section_is_found(self):
        """⚠ **§11「证据索引」找得到**。"""
        self.assertTrue(self.out['index']['section_found'])

    def test_the_real_row_count_matches_the_own_table(self):
        """⚠⚠⚥ **行数 = 那张表自己的数据行数**（⚠ 不是某个写死的数）。"""
        section = AUDIT.slice_index_section(self.plan)
        self.assertEqual(self.out['index']['rows_total'],
                         len(AUDIT.parse_rows(section)))
        self.assertGreater(self.out['index']['rows_total'], 0)

    def test_every_real_row_is_classified(self):
        """⚠ **每一行都要落在已知的桶里**（⚠ 不许有第四种状态）。"""
        for row in self.out['rows']:
            self.assertIn(row['state'], ('REACHABLE', 'UNREACHABLE',
                                         'OFF_REPO', 'NO_LOCATOR'))
            self.assertTrue(row['conclusion'])

    def test_the_real_row_state_matches_its_citations(self):
        """⚠⚠⚥ **每一行的状态必须与它的引用对得上**（⚠ 状态不许是拍脑袋写死的）。"""
        for row in self.out['rows']:
            if row['reachable']:
                self.assertEqual(row['state'], 'REACHABLE', row['index'])
            elif row['unreachable']:
                self.assertEqual(row['state'], 'UNREACHABLE', row['index'])
            elif row['foreign'] or row['machine'] or row['glob']:
                self.assertEqual(row['state'], 'OFF_REPO', row['index'])
            else:
                self.assertEqual(row['state'], 'NO_LOCATOR', row['index'])

    def test_the_real_reachable_paths_really_exist(self):
        """⚠⚠⚥ **报「可达」的那些路径 ⇒ ⇒ 真的在仓里**（⚠ 关系，不是绝对数）。"""
        exist = set(self.files)
        for row in self.out['rows']:
            for path in row['reachable']:
                self.assertTrue(path in exist or os.path.isdir(
                    os.path.join(str(ROOT), path)), path)

    def test_the_real_unreachable_paths_really_do_not_exist(self):
        """⚠⚠⚥ **报「打不开」的那些路径 ⇒ ⇒ 真的不在仓里**。"""
        for row in self.out['rows']:
            for path in row['unreachable']:
                self.assertFalse(os.path.exists(os.path.join(str(ROOT), path)),
                                 path)

    def test_the_real_readings_carry_provenance(self):
        """⚠⚠⚥ **读数必须带出处** —— ⚠ `measured_from` ＋ `machine_id` ＋ `machine_node`。"""
        plan = str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            AUDIT.main(['--plan', plan, '--now', '2026-01-02T03:04:05Z',
                        '--json'])
        data = json.loads(buf.getvalue())
        self.assertEqual(data['provenance']['measured_from'],
                         '2026-01-02T03:04:05Z')
        self.assertTrue(data['provenance']['machine_id'])
        self.assertTrue(data['provenance']['machine_node'])
        self.assertTrue(data['provenance']['os_system'])

    def test_the_real_readings_are_deterministic(self):
        """⚠ **两台机跑出来的数必须一样**（⚠ 本判据是静态读数）。"""
        again = AUDIT.audit(self.plan, repo_files=self.files)
        self.assertEqual(json.dumps(self.out['scale'], ensure_ascii=False,
                                    sort_keys=True),
                         json.dumps(again['scale'], ensure_ascii=False,
                                    sort_keys=True))
        self.assertEqual(self.out['harm']['rows'], again['harm']['rows'])

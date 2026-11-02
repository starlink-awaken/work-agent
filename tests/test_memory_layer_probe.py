"""记忆层只读探针的合同测试：分级规则、注册表解析、嵌套去重、台账解析、只读性。"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
SCRIPT = ROOT / 'scripts' / 'memory_layer_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('memory_layer_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()


def ledger_rows(text):
    """把 parse_ledger 的返回摊平成 {路径: 行} 便于断言。"""
    rows, _marker = PROBE.parse_ledger(text)
    return {r['path']: r for r in rows}


REGISTRY = """# 注释行，不影响解析
apiVersion: l4/v1
kind: DomainRegistry
manifests:
  - id: shared
    path: ../DOMAIN.yaml
  - id: personal
    path: ../../@个人/DOMAIN.yaml
  - id: family
    path: ../../@家庭生活/DOMAIN.yaml
  - id: work-docs
    path: ../../@工作文档/DOMAIN.yaml
  - id: work-weijian
    path: ../../@工作文档/卫健委/DOMAIN.yaml
  - id: cockpit
    path: ../../@驾驶舱/DOMAIN.yaml
other_section:
  - id: not-a-domain
    path: /nowhere/DOMAIN.yaml
"""


LEDGER = """# 台账

| # | 落点 | 体积 | 活跃度 | 说明 |
|---|---|---|---|---|
| 1 | `~/.funes/memory/chunks.lance` | 8.8 GB | 活 | 检索型 |
| 2 | `~/.zvec-grep/` · `~/.tokensave/` | 8.1 GB · 222 MB | — | 代码检索索引 |
| 3 | `~/.codex/sessions` · `archived_sessions` | 3.4 + 2.9 GB | 活 | 已知 |
| 4 | `~/Documents/@*/_entities/facts/` | — | 活 | 域级 SSOT |

正文里还提到 `~/.local/state`，以及 `bos://memory/mos/*` 这种不是路径的写法。
"""


# ⚠⚠⚠ **§5.54：整个模块隔离 `HOME`** ——
# `memory_layer_probe.main()` 会读 **`~/.claude.json`** 的 MCP 声明
# （`mcpServers.kos.env.KOS_HOME` / `mcpServers.cockpit.env.L4_DOCUMENTS_ROOT`）
# ⇒ **MBP 上那台机器真的有**（kos 索引里 **29682 篇**文档）
# ⇒ ⇒ **每一处 `PROBE.main()` 都在读机器状态** ⇒ 断言会随机器变
# ⇒ ⇒ 而且那个真索引**正被系统写** ⇒ 并发读可能 `database is locked`
# ⇒ ⇒ **一个 error（不是 failure）**，还**偶发** ⇒ 最难查的那一种。
# ⇒ ⇒ **模块级隔离 `HOME`** ⇒ 一处不漏（比逐个用例加 `patch.dict` 更难漏）。
_MODULE_HOME = None
_ORIGINAL_HOME = None


def setUpModule():
    global _MODULE_HOME, _ORIGINAL_HOME
    _ORIGINAL_HOME = os.environ.get('HOME')
    _MODULE_HOME = tempfile.TemporaryDirectory(prefix='memory-home-')
    os.environ['HOME'] = _MODULE_HOME.name


def tearDownModule():
    global _MODULE_HOME, _ORIGINAL_HOME
    if _MODULE_HOME is not None:
        _MODULE_HOME.cleanup()
        _MODULE_HOME = None
    if _ORIGINAL_HOME is None:
        os.environ.pop('HOME', None)
    else:
        os.environ['HOME'] = _ORIGINAL_HOME


class ClassificationContract(unittest.TestCase):
    """域 → data_class 的判据必须显式且可审计。"""

    def test_work_prefix_is_unit_restricted(self):
        self.assertEqual(
            PROBE.classify_domain('work-docs', '../../@工作文档/DOMAIN.yaml'),
            'unit-restricted')
        self.assertEqual(
            PROBE.classify_domain('work-weijian', '../../@工作文档/卫健委/DOMAIN.yaml'),
            'unit-restricted')

    def test_family_is_home_private(self):
        self.assertEqual(
            PROBE.classify_domain('family', '../../@家庭生活/DOMAIN.yaml'),
            'home-private')

    def test_everything_else_is_internal(self):
        self.assertEqual(PROBE.classify_domain('personal', '../../@个人/DOMAIN.yaml'), 'internal')
        self.assertEqual(PROBE.classify_domain('cockpit', '../../@驾驶舱/DOMAIN.yaml'), 'internal')

    def test_result_is_always_one_of_four_levels(self):
        for domain_id in ('shared', 'personal', 'family', 'work-docs', 'vault'):
            self.assertIn(PROBE.classify_domain(domain_id, ''), PROBE.DATA_CLASSES)


class RegistryParsingContract(unittest.TestCase):
    """域注册表用极简行解析器读 —— 不依赖 PyYAML（它只装在 user site-packages）。"""

    def setUp(self):
        self.entries = PROBE.parse_domain_registry(REGISTRY)

    def test_manifests_are_read_in_order(self):
        self.assertEqual([e['id'] for e in self.entries],
                         ['shared', 'personal', 'family', 'work-docs', 'work-weijian', 'cockpit'])

    def test_paths_are_paired_with_ids(self):
        by_id = {e['id']: e['path'] for e in self.entries}
        self.assertEqual(by_id['work-weijian'], '../../@工作文档/卫健委/DOMAIN.yaml')

    def test_section_after_manifests_is_not_parsed(self):
        self.assertNotIn('not-a-domain', [e['id'] for e in self.entries])

    def test_comments_are_ignored(self):
        self.assertNotIn('id', [e['id'] for e in self.entries])


class RegistryPathResolutionContract(unittest.TestCase):
    """⚠⚠⚥ **§5.161：域注册表路径的解析顺序**（⚠ hermetic ⇒ 不读真机）

    ⚠⚠⚥ **本波修的那处假绿**：⚠ 回落少了 `Documents/` ⇒ ⇒ ⚠ **MBP** 上
    （⚠ `~/.claude.json` 里没有 cockpit ⇒ 取不到 MCP 那一条）⇒ ⇒ ⚠ 解析成
    ⚠ `~/@公共/_control/…` ⇒ ⇒ ⚠ **那个文件不存在** ⇒ ⇒ ⚠ 整层变「不可判」
    ⇒ ⇒ ⚠ 而真相是「MBP 上也是 **1 / 1**」⇒ ⇒ ⚠ **「不可判」盖住了真实的破约**
    """

    def test_the_override_beats_the_mcp_entry_and_the_fallback(self):
        got = PROBE.resolve_registry_path(
            '/h', {'cockpit': {'L4_DOMAIN_REGISTRY': '/mcp/reg.yaml'}},
            override='/override/reg.yaml')
        self.assertEqual(got, '/override/reg.yaml')

    def test_the_mcp_entry_beats_the_fallback(self):
        got = PROBE.resolve_registry_path(
            '/h', {'cockpit': {'L4_DOMAIN_REGISTRY': '/mcp/reg.yaml'}},
            exists=lambda p: True)
        self.assertEqual(got, '/mcp/reg.yaml')

    def test_the_fallback_lands_under_the_documents_root(self):
        """⚠ **这处就是那处假绿本身** —— ⚠ 回落必须落在 `~/Documents` 下面。"""
        got = PROBE.resolve_registry_path('/h', {}, exists=lambda p: True)
        self.assertEqual(got, os.path.join('/h', 'Documents', '@公共', '_control',
                                           'L4-DOMAIN-REGISTRY.yaml'))

    def test_the_fallback_never_lands_on_the_bare_home_copy(self):
        """⚠ 旧回落（缺 `Documents/`）不许单独成为答案。"""
        got = PROBE.resolve_registry_path('/h', {}, exists=lambda p: False)
        self.assertNotEqual(got, os.path.join('/h', '@公共', '_control',
                                              'L4-DOMAIN-REGISTRY.yaml'))
        self.assertIn(os.path.join('Documents', '@公共'), got)

    def test_the_legacy_copy_is_only_used_when_the_primary_is_absent(self):
        """⚠ 旧回落只能当**二级**回落 ⇒ ⇒ 主回落存在时它不许被选中。"""
        legacy = os.path.join('/h', '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
        seen = []

        def exists(path):
            seen.append(path)
            return path == legacy

        got = PROBE.resolve_registry_path('/h', {}, exists=exists)
        self.assertEqual(got, legacy)
        self.assertIn(os.path.join('/h', 'Documents', '@公共', '_control',
                                   'L4-DOMAIN-REGISTRY.yaml'), seen)

    def test_the_three_copies_of_the_default_agree(self):
        """⚠ **三份不许漂** —— ⚠ 探针 / 策展 / kems 各存了一份注册表默认路径。

        ⚠ 断言的是**相对形状**（⚠ home 之下那一段）⇒ ⇒ ⚠ 不受模块级 HOME 隔离影响
        （⚠ `setUpModule` 把 `HOME` 换成了临时目录 ⇒ ⇒ ⚠ 绝对路径必然对不上）
        """
        import curation_candidates_probe as ccp
        import kems_pipeline_probe as kp
        want = os.path.join('Documents', '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
        for got in (PROBE.DEFAULT_REGISTRY, ccp.DEFAULT_REGISTRY, kp.DEFAULT_REGISTRY):
            self.assertTrue(got.endswith(want), got)


class NestedDomainContract(unittest.TestCase):
    """父域包含子域时，体量不得重复计数。"""

    def test_children_are_deduped_into_parent(self):
        domains = [
            {'id': 'work-docs', 'dir': '/d/@工作文档', 'files': 10, 'bytes': 1000},
            {'id': 'work-weijian', 'dir': '/d/@工作文档/卫健委', 'files': 5, 'bytes': 500},
            {'id': 'work-contracts', 'dir': '/d/@工作文档/合同法规', 'files': 2, 'bytes': 200},
        ]
        kept, nested = PROBE.dedupe_nested(domains)
        self.assertEqual([d['id'] for d in kept], ['work-docs'])
        self.assertEqual(sorted(d['id'] for d in nested), ['work-contracts', 'work-weijian'])
        self.assertEqual(sum(d['bytes'] for d in kept), 1000)

    def test_siblings_are_not_deduped(self):
        domains = [
            {'id': 'personal', 'dir': '/d/@个人', 'files': 1, 'bytes': 10},
            {'id': 'vault', 'dir': '/d/@学习进化', 'files': 1, 'bytes': 10},
        ]
        kept, nested = PROBE.dedupe_nested(domains)
        self.assertEqual(len(kept), 2)
        self.assertEqual(nested, [])


class CompoundSizeContract(unittest.TestCase):
    """台账里一个单元格可能有多个体量，必须与同格多个路径按顺序一一对应。"""

    def test_single_size(self):
        self.assertEqual(PROBE.parse_compound_sizes('8.8 GB'), [(8.8, 'GB')])

    def test_two_sizes_keep_order(self):
        self.assertEqual(PROBE.parse_compound_sizes('8.1 GB · 222 MB'),
                         [(8.1, 'GB'), (222.0, 'MB')])

    def test_trailing_unit_applies_to_all_numbers(self):
        pairs = PROBE.parse_compound_sizes('3.4 + 2.9 GB')
        self.assertEqual([p[0] for p in pairs], [3.4, 2.9])
        self.assertEqual({p[1] for p in pairs}, {'GB'})

    def test_size_to_bytes(self):
        self.assertEqual(PROBE.sizes_to_bytes(PROBE.parse_compound_sizes('1 GB')), [1024 ** 3])


class LedgerParsingContract(unittest.TestCase):
    """台账路径与声明体量的抽取。"""

    def setUp(self):
        self.rows = ledger_rows(LEDGER)

    def test_multiple_paths_pair_with_multiple_sizes_in_order(self):
        self.assertEqual(self.rows['~/.zvec-grep/']['declared_bytes'], int(8.1 * 1024 ** 3))
        self.assertEqual(self.rows['~/.tokensave/']['declared_bytes'], int(222 * 1024 ** 2))

    def test_relative_fragment_is_attached_to_previous_parent(self):
        self.assertIn('~/.codex/archived_sessions', self.rows)
        self.assertEqual(self.rows['~/.codex/sessions']['declared_bytes'], int(3.4 * 1024 ** 3))
        self.assertEqual(self.rows['~/.codex/archived_sessions']['declared_bytes'],
                         int(2.9 * 1024 ** 3))

    def test_home_relative_shorthand_is_expanded(self):
        """台账里 `.codex/memories/...` 是省略了 `~/` 的家目录写法。"""
        rows = ledger_rows('| `~/.claude/LIFEOS/USER/` · `.trae/memory/user_profile.md` | x |')
        self.assertIn('~/.trae/memory/user_profile.md', rows)
        self.assertNotIn('~/.claude/LIFEOS/USER/.trae/memory/user_profile.md', rows)

    def test_prose_paths_are_captured(self):
        self.assertIn('~/.local/state', self.rows)

    def test_scheme_like_token_is_not_a_path(self):
        self.assertNotIn('bos://memory/mos/*', self.rows)

    def test_single_size_in_a_cell_applies_to_every_path_in_that_cell(self):
        # 台账 §1 #14 就是这个写法：三个偏好副本、一个体量
        rows = ledger_rows(
            '| 14 | `~/.trae/memory` · `~/.workbuddy/memory` · `~/.qwen/*` | 20–28 KB | x |')
        for path in ('~/.trae/memory', '~/.workbuddy/memory', '~/.qwen/*'):
            self.assertEqual(rows[path]['declared_bytes'], 28 * 1024)

    def test_unpairable_counts_are_not_guessed(self):
        # 三个路径但两个体量 → 无法一一对应，判为歧义而不是猜
        rows = ledger_rows('| `~/.a/x` · `~/.a/y` · `~/.a/z` | 5 GB · 6 GB | x |')
        for row in rows.values():
            self.assertIsNone(row['declared_bytes'])


class IgnoreMarkerContract(unittest.TestCase):
    """订正段落自带路径，不能混进「台账声明」——否则形成自指污染。"""

    MARKER = '<!-- memory-layer-probe: ignore-below -->'

    def test_paths_below_the_marker_are_not_collected(self):
        text = ('| 1 | `~/.a/x` | 1 GB | x |\n'
                + self.MARKER + '\n'
                + '正文提到 `~/Documents` 与 `~/Workspace`。\n')
        rows, marker = PROBE.parse_ledger(text)
        self.assertIn('~/.a/x', [r['path'] for r in rows])
        self.assertNotIn('~/Documents', [r['path'] for r in rows])
        self.assertEqual(marker, self.MARKER)

    def test_marker_is_absent_without_it(self):
        rows, marker = PROBE.parse_ledger('| 1 | `~/.a/x` | 1 GB | x |\n')
        self.assertIsNone(marker)
        self.assertEqual(len(rows), 1)


class IngestRootContract(unittest.TestCase):
    """摄入根必须来自真实配置，而不是写死路径。"""

    def test_env_overrides_kos_root(self):
        roots, _homes = PROBE.resolve_ingest_roots({}, {'KOS_L4_ROOT': '/tmp/custom-root'})
        kos = [r for r in roots if r['id'] == 'kos.l4_root'][0]
        self.assertEqual(kos['root'], '/tmp/custom-root')
        self.assertIn('env', kos['source'])

    def test_default_kos_root_is_home_documents(self):
        roots, _homes = PROBE.resolve_ingest_roots({}, {})
        kos = [r for r in roots if r['id'] == 'kos.l4_root'][0]
        self.assertEqual(kos['root'], os.path.join(os.path.expanduser('~'), 'Documents'))

    def test_cockpit_root_comes_from_claude_json(self):
        envs = {'cockpit': {'L4_DOCUMENTS_ROOT': '/tmp/cockpit-root'}}
        roots, _homes = PROBE.resolve_ingest_roots(envs, {})
        ids = [r['id'] for r in roots]
        self.assertIn('cockpit.l4_documents_root', ids)

    def test_index_home_is_listed_separately_from_ingest_roots(self):
        envs = {'kos': {'KOS_HOME': '/tmp/kos-home'}}
        roots, homes = PROBE.resolve_ingest_roots(envs, {})
        self.assertNotIn('kos.home', [r['id'] for r in roots])
        self.assertEqual(homes[0]['id'], 'kos.home')

    def test_claude_json_reader_tolerates_missing_file(self):
        self.assertEqual(PROBE.read_claude_mcp_env('/nonexistent/.claude.json'), {})


class ExposureGateContract(unittest.TestCase):
    """CI 闸：单位域暴露时必须以非零退出码结束。"""

    def _write_registry(self, path, text):
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)

    def test_unit_domain_under_root_is_reported_as_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            self._write_registry(registry, """manifests:
  - id: work-docs
    path: ./work/DOMAIN.yaml
""")
            os.makedirs(os.path.join(tmp, 'work'), exist_ok=True)
            self._write_registry(os.path.join(tmp, 'work', 'DOMAIN.yaml'),
                                'apiVersion: l4/v1\n')
            report = PROBE.build_ingest_report(
                registry, {}, {'KOS_L4_ROOT': tmp}, with_sizes=False)
            self.assertTrue(report['unit_exposed'])
            self.assertEqual(report['exposure']['unit_restricted_domains'], ['work-docs'])

    def test_unit_domain_outside_root_is_not_exposure(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            self._write_registry(registry, """manifests:
  - id: work-docs
    path: ./work/DOMAIN.yaml
""")
            os.makedirs(os.path.join(tmp, 'work'), exist_ok=True)
            self._write_registry(os.path.join(tmp, 'work', 'DOMAIN.yaml'),
                                'apiVersion: l4/v1\n')
            report = PROBE.build_ingest_report(
                registry, {}, {'KOS_L4_ROOT': os.path.join(tmp, 'elsewhere')},
                with_sizes=False)
            self.assertFalse(report['unit_exposed'])
            self.assertEqual(report['exposure']['unit_restricted_domains'], [])

    def test_unreadable_registry_yields_none_not_empty_list(self):
        """⚠⚠⚥ **§5.160：读不到时，域名单必须是 `None`（不是 `[]`）** ——
        ⚠ **§5.113 只把「计数」改成了 `None`** ⇒ ⇒ ⚠ **名单还留在 `[]`**
        ⇒ ⇒ ⚠⚠⚥ **于是「一个域都没被覆盖」被读成了一句【真话】**
        ⇒ ⇒ ⚠ **而真相是「这一层不可判」** ⇒ ⇒ ⚠ **`[]` 与 `None` 不是一回事**
        """
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_ingest_report(
                os.path.join(tmp, 'MISSING.yaml'), {}, {'KOS_L4_ROOT': tmp},
                with_sizes=False)
            self.assertFalse(report['registry_found'])
            exposure = report['exposure']
            self.assertIsNone(exposure['unit_restricted_domains'])
            self.assertIsNone(exposure['unit_restricted_nested_domains'])
            self.assertIsNone(exposure['home_private_domains'])
            self.assertIsNone(exposure['home_private_nested_domains'])
            self.assertIsNone(exposure['unit_restricted_domain_count'])
            self.assertIsNone(exposure['home_private_domain_count'])
            self.assertIsNone(report['unit_exposed'])

    def test_readable_registry_exposes_the_two_domain_counts(self):
        """⚠⚠⚥ **§5.160：清单型判据在探针侧先折成计数**（⚠ 与体量口径同源）"""
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            self._write_registry(registry, """manifests:
  - id: work-docs
    path: ./work/DOMAIN.yaml
""")
            os.makedirs(os.path.join(tmp, 'work'), exist_ok=True)
            self._write_registry(os.path.join(tmp, 'work', 'DOMAIN.yaml'),
                                'apiVersion: l4/v1\n')
            report = PROBE.build_ingest_report(
                registry, {}, {'KOS_L4_ROOT': tmp}, with_sizes=False)
            exposure = report['exposure']
            self.assertEqual(exposure['unit_restricted_domain_count'], 1)
            self.assertEqual(exposure['home_private_domain_count'], 0)

    def test_declared_metrics_expose_the_two_domain_counts(self):
        """⚠⚠⚥ **§5.160：声明面要能核这两个数** ⇒ ⇒ 它们必须在白名单里"""
        self.assertIn('memory.unit_restricted_domain_count', PROBE.DECLARED_METRICS)
        self.assertIn('memory.home_private_domain_count', PROBE.DECLARED_METRICS)
        self.assertEqual(
            PROBE.DECLARED_METRICS['memory.unit_restricted_domain_count'],
            ('ingest', 'exposure', 'unit_restricted_domain_count'))
        self.assertEqual(
            PROBE.DECLARED_METRICS['memory.home_private_domain_count'],
            ('ingest', 'exposure', 'home_private_domain_count'))

    def test_gate_exit_code_is_two_when_exposed(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            self._write_registry(registry, """manifests:
  - id: work-docs
    path: ./work/DOMAIN.yaml
""")
            os.makedirs(os.path.join(tmp, 'work'), exist_ok=True)
            self._write_registry(os.path.join(tmp, 'work', 'DOMAIN.yaml'),
                                'apiVersion: l4/v1\n')
            buffer = io.StringIO()
            with mock.patch.dict(os.environ, {'KOS_L4_ROOT': tmp}):
                with contextlib.redirect_stdout(buffer):
                    code = PROBE.main([
                        '--mode', 'ingest', '--registry', registry,
                        '--no-sizes', '--fail-on-unit-exposure'])
            self.assertEqual(code, 2)
            self.assertIn('单位域', buffer.getvalue())

    def test_no_exit_code_two_without_the_gate_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            self._write_registry(registry, REGISTRY)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = PROBE.main(['--mode', 'ingest', '--registry', registry, '--no-sizes'])
            self.assertEqual(code, 0)


class ReadOnlyContract(unittest.TestCase):
    """探针必须是只读的：不写文件、不改配置、不触碰记忆面。"""

    def test_running_the_probe_creates_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry = os.path.join(tmp, 'REG.yaml')
            ledger = os.path.join(tmp, 'LEDGER.md')
            with open(registry, 'w', encoding='utf-8') as handle:
                handle.write(REGISTRY)
            with open(ledger, 'w', encoding='utf-8') as handle:
                handle.write(LEDGER)
            before = sorted(os.listdir(tmp))
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main([
                    '--mode', 'all', '--registry', registry,
                    '--ledger', ledger, '--no-sizes'])
            after = sorted(os.listdir(tmp))
            self.assertEqual(before, after)

    def test_source_contains_no_write_operations(self):
        source = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ("open(", "shutil.", "os.remove", "os.rename", "os.makedirs"):
            if forbidden == "open(":
                # 只允许读模式
                for line in source.split('\n'):
                    if "open(" in line and "encoding='utf-8'" in line:
                        self.assertIn("'r'", line,
                                      '探针只能以只读模式打开文件：%s' % line.strip())
            else:
                self.assertNotIn(forbidden, source,
                                 '探针不得包含写操作：%s' % forbidden)

    def test_json_output_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = os.path.join(tmp, 'LEDGER.md')
            with open(ledger, 'w', encoding='utf-8') as handle:
                handle.write(LEDGER)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main(['--mode', 'inventory', '--ledger', ledger,
                            '--no-sizes', '--json'])
            payload = json.loads(buffer.getvalue())
            self.assertIn('inventory', payload)
            self.assertIn('summary', payload['inventory'])


class IndexFuelContract(unittest.TestCase):
    """**记忆链的「两端交集」**：摄入根声明可检索的资料 ⇒ 索引里有文档来源的实体吗？

    实测（mini）：`~/.kos/kos-index.sqlite` 里 37 个实体 **100% 是 `bos://` 入口注册**
    （`zone=bos_registry` / `source=omo-bos`），`kos_entity_docs` **0 行**
    ⇒ **有文档来源的实体 = 0** —— 摄入根覆盖的资料，一个都没进索引。

    ⚠ 同时必须分清**有几处索引声明**（KOS MCP / 包默认 / L4 专用）：
    只查第一处会漏掉唯一能用的那一处，也会把「读不到」误报成「没有内容」。
    """

    def make_index(self, path, entities=(), links=(), relations=0,
                   documents=0, with_docs_table=True):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con = sqlite3.connect(path)
        try:
            con.execute('CREATE TABLE kos_entities (entity_id TEXT, '
                        'label TEXT, entity_type TEXT, zone TEXT, source TEXT, '
                        'created_at TEXT)')
            for eid, label in entities:
                con.execute('INSERT INTO kos_entities VALUES (?,?,?,?,?,?)',
                            (eid, label, 'concept', 'bos_registry', 'omo-bos',
                             '2026-08-19T07:17:59.393733'))
            if with_docs_table:
                con.execute('CREATE TABLE kos_entity_docs (entity_id TEXT, '
                            'doc_id TEXT, relevance REAL)')
                for eid, doc_id in links:
                    con.execute('INSERT INTO kos_entity_docs VALUES (?,?,?)',
                                (eid, doc_id, 1.0))
            con.execute('CREATE TABLE documents (doc_id TEXT, path TEXT, '
                        'title TEXT, content TEXT)')
            for i in range(documents):
                con.execute('INSERT INTO documents VALUES (?,?,?,?)',
                            ('d%d' % i, '/x/%d.md' % i, 't%d' % i, 'body'))
            con.execute('CREATE TABLE kos_relations (src TEXT, dst TEXT, '
                        'relation TEXT)')
            for _ in range(relations):
                con.execute("INSERT INTO kos_relations VALUES ('a','b','x')")
            con.commit()
        finally:
            con.close()
        return path

    def test_registry_only_entities_yield_no_indexed_documents(self):
        """索引里全是 `bos://` 入口注册、`documents` 表空 ⇒ **没索引任何文档**。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[
                ('e1', 'bos://memory/kos/search'),
                ('e2', 'bos://governance/omo/audit'),
            ])
            reading = PROBE.read_kos_index(idx)
            self.assertEqual(reading['state'], 'READ')
            self.assertEqual(reading['entities_total'], 2)
            self.assertEqual(reading['entities_registry_labeled'], 2)
            self.assertEqual(reading['entities_non_registry'], 0)
            self.assertEqual(reading['documents'], 0)
            self.assertTrue(reading['documents_table_present'])

    def test_documents_table_is_the_criterion_not_entity_docs(self):
        """⚠ **判据在文档层**：`documents` 表有行 ⇒ 有索引，哪怕
        `kos_entity_docs`（实体↔文档交叉表）是 0 —— 那张表在真机上也是 0。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'kb://记忆/某条事实')],
                            links=[], documents=3)
            reading = PROBE.read_kos_index(idx)
            self.assertEqual(reading['documents'], 3)
            self.assertEqual(reading['entity_doc_links'], 0)
            self.assertEqual(reading['entities_non_registry'], 1)

    def test_missing_documents_table_counts_as_zero_documents(self):
        """连 `documents` 表都没有 ⇒ 索引**从未在这台机器上建过**（不是「0 篇」而已）。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            os.makedirs(os.path.dirname(idx), exist_ok=True)
            con = sqlite3.connect(idx)
            con.execute('CREATE TABLE kos_entities (entity_id TEXT, label TEXT)')
            con.execute("INSERT INTO kos_entities VALUES ('e1','bos://x')")
            con.commit()
            con.close()
            reading = PROBE.read_kos_index(idx)
            self.assertFalse(reading['documents_table_present'])
            self.assertEqual(reading['documents'], 0)

    def test_missing_index_is_unresolvable_not_empty(self):
        """索引不存在 ⇒ **读不到**，不是「没有内容」。"""
        with tempfile.TemporaryDirectory() as tmp:
            reading = PROBE.read_kos_index(os.path.join(tmp, 'nope.sqlite'))
            self.assertEqual(reading['state'], 'ABSENT')
            self.assertFalse(reading['exists'])
            self.assertIsNone(reading['entities_total'])
            self.assertIn('≠', reading['detail'])

    def test_no_readable_index_is_unresolvable(self):
        """一个索引都读不到 ⇒ **不可判**（不能判成「没有内容」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_index_fuel_report(
                mcp_envs={'kos': {'KOS_HOME': os.path.join(tmp, 'kos')}},
                environ={'KOS_HOME': os.path.join(tmp, 'nope')},
                control_path=os.path.join(tmp, 'no-control.yaml'),
                home=tmp)
            self.assertEqual(report['verdict'], PROBE.FUEL_VERDICT_UNRESOLVABLE)
            self.assertNotEqual(report['verdict'], PROBE.FUEL_VERDICT_NONE)
            self.assertIn('不可判', report['detail'])

    def test_readable_index_without_indexed_documents(self):
        """读到了，但 `documents` 0 行 ⇒ 判定 `NO_INDEXED_DOCUMENTS`。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'bos://memory/kos/search')])
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertEqual(report['verdict'], PROBE.FUEL_VERDICT_NONE)
            self.assertEqual(report['documents'], 0)
            self.assertEqual(report['entities_total'], 1)

    def test_readable_index_with_indexed_documents(self):
        """`documents` > 0 ⇒ 判定 `HAS_INDEXED_DOCUMENTS`。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'kb://记忆/某条事实')],
                            documents=7)
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertEqual(report['verdict'], PROBE.FUEL_VERDICT_SOME)
            self.assertEqual(report['documents'], 7)

    def test_all_index_declarations_are_reported(self):
        """**三处声明都要列出来** —— 只查第一处会漏掉唯一能用的那一处。"""
        with tempfile.TemporaryDirectory() as tmp:
            control = os.path.join(tmp, 'kos-index.yaml')
            with open(control, 'w', encoding='utf-8') as handle:
                handle.write('index:\n  db_path: %s\n'
                             % os.path.join(tmp, 'l4', '.kos-index.db'))
            items = PROBE.resolve_kos_indexes(
                mcp_envs={'kos': {'KOS_HOME': os.path.join(tmp, 'kos')}},
                environ={'KOS_HOME': os.path.join(tmp, 'default')},
                control_path=control, home=tmp)
            roles = [i['role'] for i in items]
            self.assertIn('KOS_MCP', roles)
            self.assertIn('KOS_DEFAULT', roles)
            self.assertIn('L4_DECLARED', roles)
            self.assertEqual(len(items), 3)

    def test_mcp_index_path_comes_from_claude_json_env(self):
        """kos MCP 读的那一份路径**必须**来自 `~/.claude.json` 的 `KOS_HOME`。"""
        with tempfile.TemporaryDirectory() as tmp:
            kos_home = os.path.join(tmp, 'mcp-kos')
            items = PROBE.resolve_kos_indexes(
                mcp_envs={'kos': {'KOS_HOME': kos_home}}, environ={},
                control_path=None, home=tmp)
            mcp = [i for i in items if i['role'] == 'KOS_MCP'][0]
            self.assertEqual(mcp['path'],
                             os.path.join(kos_home, PROBE.KOS_INDEX_FILENAME))

    def test_l4_declared_path_comes_from_the_control_file(self):
        """L4 专用索引的路径**从声明文件里读**，不写死。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, 'custom', 'l4-index.db')
            control = os.path.join(tmp, 'kos-index.yaml')
            with open(control, 'w', encoding='utf-8') as handle:
                handle.write('index:\n  db_path: %s\n' % target)
            items = PROBE.resolve_kos_indexes(
                mcp_envs={}, environ={}, control_path=control, home=tmp)
            l4 = [i for i in items if i['role'] == 'L4_DECLARED'][0]
            self.assertEqual(l4['path'], target)

    def test_reading_index_creates_no_wal_or_shm_files(self):
        """只读打开索引**不得**产生 `-wal` / `-shm` 旁文件（WAL 库的老坑）。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'bos://x')])
            before = sorted(os.listdir(os.path.dirname(idx)))
            PROBE.read_kos_index(idx)
            after = sorted(os.listdir(os.path.dirname(idx)))
            self.assertEqual(before, after)

    def test_index_is_opened_read_only_immutable(self):
        """源码里必须用 `mode=ro&immutable=1` —— 只读且不建旁文件。

        ⚠ **只查可执行行**：注释与文档字符串里也会出现这个串，
        拿整份源码做 `assertIn` 会被注释骗过（第一版就是这么漏掉一个变异的）。
        """
        source = SCRIPT.read_text(encoding='utf-8')
        connect_lines = [ln for ln in source.splitlines()
                         if 'sqlite3.connect(' in ln]
        self.assertTrue(connect_lines, '探针里应该有 sqlite3.connect 调用')
        for line in connect_lines:
            self.assertIn('mode=ro&immutable=1', line,
                          '索引必须以只读且 immutable 打开：%s' % line.strip())
            self.assertNotIn('mode=rw', line)

    def test_index_without_entities_table_is_not_counted(self):
        """库里没有 `kos_entities` 表 ⇒ 读不懂，**不能**当成「0 个实体」。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            os.makedirs(os.path.dirname(idx), exist_ok=True)
            con = sqlite3.connect(idx)
            con.execute('CREATE TABLE other (x TEXT)')
            con.commit()
            con.close()
            reading = PROBE.read_kos_index(idx)
            self.assertEqual(reading['state'], 'UNREADABLE')
            self.assertIsNone(reading['entities_total'])

    def test_default_kos_home_is_dot_kos(self):
        """没有 env 时，包默认读 `~/.kos` —— 这条默认值本身就是一处声明。"""
        with tempfile.TemporaryDirectory() as tmp:
            items = PROBE.resolve_kos_indexes(
                mcp_envs={}, environ={}, control_path=None, home=tmp)
            default = [i for i in items if i['role'] == 'KOS_DEFAULT'][0]
            self.assertEqual(default['path'],
                             os.path.join(tmp, '.kos', PROBE.KOS_INDEX_FILENAME))

    def test_fuel_mode_json_carries_the_segment(self):
        """`--mode fuel --json` 要带得出机读段。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'bos://x')])
            buffer = io.StringIO()
            with mock.patch.dict(os.environ,
                                 {'KOS_HOME': os.path.join(tmp, 'kos'),
                                  # ⚠⚠⚠ **§5.52：必须连 `HOME` 一起隔离** ——
                                  # 探针会读 `~/.claude.json` 的 kos 声明
                                  # （MBP 上**那台机器真的有**，索引里有 29682 篇文档
                                  #  ⇒ 判定从「没有已索引文档」翻成「有」⇒ **测的是机器**）
                                  'HOME': tmp},
                                 clear=False):
                with contextlib.redirect_stdout(buffer):
                    PROBE.main(['--mode', 'fuel', '--json'])
            data = json.loads(buffer.getvalue())
            self.assertIn('fuel', data)
            self.assertEqual(data['fuel']['verdict'], PROBE.FUEL_VERDICT_NONE)
            self.assertEqual(data['fuel']['documents'], 0)

    def test_fuel_mode_cli_emits_the_reading(self):
        """`--mode fuel` 要能在人读的输出里把判定喊出来。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            self.make_index(idx, entities=[('e1', 'bos://x')])
            control = os.path.join(tmp, 'kos-index.yaml')
            with open(control, 'w', encoding='utf-8') as handle:
                handle.write('index:\n  db_path: %s\n'
                             % os.path.join(tmp, 'l4.db'))
            buffer = io.StringIO()
            with mock.patch.dict(os.environ,
                                 {'KOS_HOME': os.path.join(tmp, 'kos'),
                                  # ⚠⚠⚠ **§5.52：必须连 `HOME` 一起隔离** ——
                                  # 探针会读 `~/.claude.json` 的 kos 声明
                                  # （MBP 上**那台机器真的有**，索引里有 29682 篇文档
                                  #  ⇒ 判定从「没有已索引文档」翻成「有」⇒ **测的是机器**）
                                  'HOME': tmp},
                                 clear=False):
                with contextlib.redirect_stdout(buffer):
                    rc = PROBE.main(['--mode', 'fuel', '--kos-control', control])
            out = buffer.getvalue()
            self.assertEqual(rc, 0)
            self.assertIn('NO_INDEXED_DOCUMENTS', out)
            self.assertIn('已索引文档', out)
            # ⚠ 这个数必须是**已索引文档数**（0），不是实体总数（1）
            self.assertIn('**已索引文档=0**', out)


class RecallExecutionProofContract(unittest.TestCase):
    """记忆召回「默认可执行性」这一段的合同。

    它要把 §7 里「记忆侧 recall live 仍 `unmeasured`」这句**没有信息量**的话
    变成一个**可判**的读数，而且要守住四个最容易骗自己的地方：

      * **观测文件不存在 ≠ 读不到** —— 这个 seam **只在真实执行时才写**，
        所以「文件不存在」是**实测为 0**，不是「不知道」
      * **omostation 仓不在 ≠ 从没执行过** —— 那是**不可判**
      * **有真实执行 ≠ 默认 env 下有** —— `default_env=false` 的记录不算
      * **过期读数 ≠ 现状** —— 有记录但太旧，只能判「过期」
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / 'omostation'
        (self.root / 'runtime' / 'mos').mkdir(parents=True)
        self.launchd = Path(self._tmp.name) / 'LaunchAgents'
        self.launchd.mkdir(parents=True)

    # ── 工具 ──────────────────────────────────────────────────────
    def write_seam(self, records):
        path = self.root / 'runtime' / 'mos' / 'observations.jsonl'
        with open(path, 'w', encoding='utf-8') as handle:
            for rec in records:
                handle.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return path

    def write_gate(self, text=None):
        gate = self.root / 'bin' / 'gac' / 'check-memory-os-surfaces.py'
        gate.parent.mkdir(parents=True, exist_ok=True)
        with open(gate, 'w', encoding='utf-8') as handle:
            handle.write(text if text is not None else (
                'seam = state_root() / "runtime" / "mos" / "observations.jsonl"\n'
                'if not any(r.get("default_env") is True for r in real):\n'
                '    # ADVISORY — promote to ERROR once a baseline record exists.\n'))
        return gate

    def report(self, **kw):
        kw.setdefault('root', str(self.root))
        kw.setdefault('environ', {})
        kw.setdefault('launchd_dir', str(self.launchd))
        kw.setdefault('crontab_text', '')
        return PROBE.build_recall_report(**kw)

    # ── 观测文件 ──────────────────────────────────────────────────
    def test_absent_seam_file_means_never_executed_not_unreadable(self):
        r = self.report()
        self.assertEqual(r['verdict'], 'NEVER_EXECUTED')
        self.assertEqual(r['observations']['state'], 'ABSENT')
        self.assertEqual(r['observations']['records_default_env'], 0)

    def test_missing_omostation_root_is_undecided_not_never(self):
        r = PROBE.build_recall_report(root='/nonexistent/omostation',
                                       environ={}, launchd_dir=str(self.launchd),
                                       crontab_text='')
        self.assertEqual(r['verdict'], 'UNDECIDED')
        self.assertIn('不可判', r['detail'])

    def test_default_env_record_is_proven_fresh(self):
        self.write_seam([{'kind': 'mos.real_execution',
                          'ts': '2026-10-22T10:00:00Z', 'data_mode': 'live',
                          'live_backends': ['kos'], 'default_env': True,
                          'source': 'recall'}])
        r = self.report(now=PROBE.datetime(2026, 10, 23,
                                            tzinfo=PROBE.timezone.utc))
        self.assertEqual(r['verdict'], 'PROVEN_FRESH')
        self.assertEqual(r['observations']['records_default_env'], 1)
        self.assertIsNotNone(r['age_days'])

    def test_stale_record_is_stale_not_current(self):
        self.write_seam([{'ts': '2026-01-01T00:00:00Z', 'data_mode': 'live',
                          'default_env': True}])
        r = self.report(now=PROBE.datetime(2026, 10, 23,
                                            tzinfo=PROBE.timezone.utc))
        self.assertEqual(r['verdict'], 'PROVEN_STALE')
        self.assertGreater(r['age_days'], r['freshness_days'])

    def test_live_only_under_override_is_not_default_env_proof(self):
        self.write_seam([{'ts': '2026-10-22T10:00:00Z', 'data_mode': 'live',
                          'default_env': False}])
        r = self.report(now=PROBE.datetime(2026, 10, 23,
                                            tzinfo=PROBE.timezone.utc))
        self.assertEqual(r['verdict'], 'LIVE_ONLY_UNDER_OVERRIDE')
        self.assertEqual(r['observations']['records_real'], 1)
        self.assertEqual(r['observations']['records_default_env'], 0)

    def test_file_present_but_no_real_execution(self):
        self.write_seam([{'ts': '2026-10-22T10:00:00Z', 'data_mode': 'fixture'}])
        r = self.report()
        self.assertEqual(r['verdict'], 'NO_REAL_EXECUTION')

    def test_undated_record_is_proven_undated(self):
        self.write_seam([{'data_mode': 'live', 'default_env': True}])
        r = self.report()
        self.assertEqual(r['verdict'], 'PROVEN_UNDATED')
        self.assertIsNone(r['age_days'])

    def test_missing_timestamp_age_is_none_not_zero(self):
        """读不到时间 ⇒ `None`，**不是 0**（0 会被当成「刚刚发生过」）。"""
        self.assertIsNone(PROBE._age_days(None))
        self.assertIsNone(PROBE._age_days('not-a-timestamp'))

    def test_latest_record_is_the_newest_not_the_first(self):
        """「最新一条」必须真的取**最新**，不是第一条。"""
        self.write_seam([
            {'ts': '2026-10-20T10:00:00Z', 'data_mode': 'live',
             'default_env': True},
            {'ts': '2026-10-22T10:00:00Z', 'data_mode': 'live',
             'default_env': True},
            {'ts': '2026-10-21T10:00:00Z', 'data_mode': 'live',
             'default_env': True},
        ])
        r = self.report()
        self.assertEqual(r['observations']['latest_default_env_ts'],
                         '2026-10-22T10:00:00Z')
        self.assertEqual(r['observations']['latest_real_ts'],
                         '2026-10-22T10:00:00Z')

    def test_unreadable_seam_file_is_not_zero_records(self):
        """观测文件里有坏行 ⇒ 不可判，**不是**「0 条记录」。"""
        seam = self.root / 'runtime' / 'mos' / 'observations.jsonl'
        with open(seam, 'w', encoding='utf-8') as handle:
            handle.write('{not json\n')
        r = self.report()
        self.assertEqual(r['observations']['state'], 'UNREADABLE')
        self.assertEqual(r['verdict'], 'UNDECIDED')
        self.assertEqual(r['observations']['records_total'], 0)

    def test_broken_seam_layout_is_not_never_executed(self):
        """路径在、不是普通文件 ⇒ **布局坏了**，**不是**「从未执行过」。"""
        seam = self.root / 'runtime' / 'mos' / 'observations.jsonl'
        seam.mkdir(parents=True, exist_ok=True)
        r = self.report()
        self.assertNotEqual(r['verdict'], 'NEVER_EXECUTED')
        self.assertEqual(r['observations']['records_total'], 0)

    def test_proof_is_not_a_per_call_rate(self):
        """口径：这一段证明的是「有没有被证明过」，**不是** per-call 比例。"""
        self.write_seam([{'ts': '2026-10-22T10:00:00Z', 'data_mode': 'live',
                          'default_env': True}])
        r = self.report(now=PROBE.datetime(2026, 10, 23,
                                            tzinfo=PROBE.timezone.utc))
        self.assertNotIn('live_rate', r)
        self.assertNotIn('per_call_rate', r)

    # ── 判据 ──────────────────────────────────────────────────────
    def test_criterion_is_detected_in_gate_source(self):
        self.write_gate()
        r = self.report()
        self.assertTrue(r['criterion']['reads_seam'])
        self.assertTrue(r['criterion']['distinguishes_default_env'])
        self.assertTrue(r['criterion']['promotion_path_documented'])

    def test_absent_gate_is_undecided_not_absent_criterion(self):
        r = self.report()
        self.assertEqual(r['criterion']['state'], 'ABSENT')
        self.assertFalse(r['criterion']['reads_seam'])

    def test_registered_as_gate_is_detected(self):
        self.write_gate()
        registry = self.root / '.omo' / '_truth' / 'registry' / 'ci-surfaces.yaml'
        registry.parent.mkdir(parents=True, exist_ok=True)
        with open(registry, 'w', encoding='utf-8') as handle:
            handle.write('- id: bin-gac-check-memory-os-surfaces-py\n'
                         '  tool: bin/gac/check-memory-os-surfaces.py\n')
        r = self.report()
        self.assertTrue(r['criterion']['registered_as_gate'])

    # ── 谁负责让它非 0 ────────────────────────────────────────────
    def test_nobody_sets_the_live_flags(self):
        r = self.report()
        self.assertEqual(r['owners']['flag_setter_count'], 0)
        self.assertFalse(r['owners']['default_env_live'])

    def test_launchd_flag_setter_is_found(self):
        plist = self.launchd / 'com.example.gate.plist'
        with open(plist, 'w', encoding='utf-8') as handle:
            handle.write('<dict><key>MOS_LIVE_KOS</key><string>1</string></dict>')
        r = self.report()
        self.assertEqual(r['owners']['flag_setter_count'], 1)
        self.assertIn('MOS_LIVE_KOS', r['owners']['flag_setters'][0]['flags'])

    def test_crontab_flag_setter_is_found(self):
        r = self.report(crontab_text='0 3 * * * cd ~/Workspace && MOS_LIVE_GBRAIN=1 x\n')
        self.assertEqual(r['owners']['flag_setter_count'], 1)

    def test_scheduled_mos_caller_is_found(self):
        r = self.report(crontab_text=(
            '17 4 * * * cd ~/Workspace/projects/kairon && '
            '.venv/bin/python -m minerva.cli memory\n'))
        self.assertEqual(r['owners']['scheduled_mos_caller_count'], 1)

    def test_env_flag_counts_as_live(self):
        r = self.report(environ={'MOS_LIVE_KOS': '1'})
        self.assertTrue(r['owners']['default_env_live'])

    # ── 落点解析 ──────────────────────────────────────────────────
    def test_explicit_path_wins(self):
        path, source = PROBE.resolve_seam_path('/tmp/x.jsonl', environ={})
        self.assertEqual(path, '/tmp/x.jsonl')
        self.assertEqual(source, 'EXPLICIT')

    def test_env_override_beats_marker_walk(self):
        path, source = PROBE.resolve_seam_path(
            None, environ={'MOS_OBSERVATIONS_PATH': '/tmp/y.jsonl'},
            root=str(self.root))
        self.assertEqual(path, '/tmp/y.jsonl')
        self.assertEqual(source, 'OBSERVATIONS_PATH')

    def test_marker_walk_finds_state_root(self):
        marker = self.root / 'docs'
        marker.mkdir(parents=True, exist_ok=True)
        (marker / 'project-registry.yaml').write_text('x: 1\n', encoding='utf-8')
        path, source = PROBE.resolve_seam_path(None, environ={},
                                               root=str(self.root))
        self.assertEqual(source, 'MARKER_WALK')
        self.assertTrue(path.endswith(os.path.join('runtime', 'mos',
                                                   'observations.jsonl')))

    def test_unresolvable_path_is_none_not_a_guess(self):
        path, source = PROBE.resolve_seam_path(None, environ={},
                                               root='/nonexistent/omostation')
        self.assertIsNone(path)
        self.assertEqual(source, 'UNRESOLVED')


class RecallCliContract(unittest.TestCase):
    def test_recall_mode_emits_machine_readable_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main(['--mode', 'recall', '--omostation-dir', tmp,
                            '--json'])
            payload = json.loads(buffer.getvalue())
            self.assertIn('recall', payload)
            self.assertIn('verdict', payload['recall'])
            self.assertIn('observations', payload['recall'])

    def test_recall_section_is_read_only(self):
        """这一段不许写任何文件 —— 尤其不许写观测 seam。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'omostation'
            (root / 'runtime' / 'mos').mkdir(parents=True)
            before = sorted(str(p) for p in root.rglob('*'))
            with mock.patch.object(PROBE, 'read_crontab', return_value=''):
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    PROBE.build_recall_report(root=str(root), environ={},
                                              launchd_dir=str(tmp),
                                              crontab_text='')
            after = sorted(str(p) for p in root.rglob('*'))
            self.assertEqual(before, after)

    def test_source_has_no_write_operations(self):
        source = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ("shutil.", "os.remove", "os.rename", "os.makedirs"):
            self.assertNotIn(forbidden, source,
                             '探针不得包含写操作：%s' % forbidden)


# ── 机器身份必须**跨解释器稳定**（§5.61）────────────────────────────
#
# ⚠⚠⚠ **为什么**（§5.61 实测）：**同一台机器、同一份数据**，
#   不同解释器给出**不同的平台串**：
#     `/usr/bin/python3`（3.9.6）→ `'macOS-27.0-arm64-arm-64bit'`
#     `python3`（3.15）        → `'macOS-27.0-arm64-arm-64bit-Mach-O'`
# ⇒ **那是 CPython 的行为变更，不是机器不同**
# ⇒ 用它当「这是哪台机器」的标识 ⇒ **同一台机器被认成两台**
# ⇒ 而跨机对账（§5.57）要靠**稳定键**配对 ⇒ **配对键会漂**
# ⇒ ⇒ 判据：标识必须由 `uname()` 的三个字段拼成（**跨版本一致**）。

class TestHostIdentityIsInterpreterStable(unittest.TestCase):
    """**这台机器是谁** —— 不许因解释器版本而变。"""

    def _host(self):
        """跑一遍 inventory 的 host 段（不碰真实数据）。"""
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / 'MEMORY-INVENTORY.md'
            ledger.write_text('# 记忆台账\n', encoding='utf-8')
            rep = PROBE.build_inventory_report(str(ledger))
            return rep['host']

    def test_platform_is_built_from_uname_fields(self):
        """⚠ `platform` 必须由 **system-release-machine** 拼成。"""
        h = self._host()
        self.assertEqual(
            h['platform'],
            '%s-%s-%s' % (h['system'], h['release'], h['machine']))

    def test_platform_raw_is_kept_but_separate(self):
        """⚠ 原值**留着可审计**，但**不许**和稳定标识混为一谈。"""
        h = self._host()
        self.assertIn('platform_raw', h)
        self.assertNotEqual(h['platform_raw'], '')   # 非空
        # ⚠ **两个字段必须能区分** —— 否则等于没修
        self.assertNotEqual(h['platform_raw'], h['platform'])

    def test_platform_does_not_contain_the_mach_o_suffix(self):
        """⚠⚠ **`-Mach-O` 后缀是 3.15 才有的** ⇒ 稳定标识里不许出现它。

        ⇒ 这条断言是**跨解释器**的：3.9 与 3.15 上都必须成立。
        """
        h = self._host()
        self.assertNotIn('-Mach-O', h['platform'])

    def test_host_fields_are_stable_across_interpreters(self):
        """⚠⚠⚠ **实测**：用两个解释器各跑一次 ⇒ 标识**必须逐字相同**。

        ⚠ 这是本波的核心断言 —— 它**真的**跨解释器跑（不是模拟）。
        ⚠ **没有第二个解释器 ⇒ 显式 skip 并写明理由**（§5.52 纪律：
        **缺依赖 ⇒ 显式 skip，不是静默 0 条**）。
        """
        import sys
        cands = ['/usr/bin/python3', '/opt/homebrew/bin/python3',
                 '/usr/local/bin/python3']
        others = [p for p in cands
                  if os.path.exists(p) and os.path.realpath(p) !=
                  os.path.realpath(sys.executable)]
        if not others:
            self.skipTest('本机没有第二个解释器 ⇒ 跨解释器一致性本机不可测')
        script = (
            'import importlib.util, json, sys, tempfile\n'
            'from pathlib import Path\n'
            'spec = importlib.util.spec_from_file_location("mlp", %r)\n'
            'm = importlib.util.module_from_spec(spec)\n'
            'spec.loader.exec_module(m)\n'
            'import tempfile as t\n'
            'with t.TemporaryDirectory() as tmp:\n'
            '    p = Path(tmp) / "L.md"\n'
            '    p.write_text("# x\\n", encoding="utf-8")\n'
            '    rep = m.build_inventory_report(str(p))\n'
            'print(json.dumps(rep["host"], ensure_ascii=False, sort_keys=True))\n'
        ) % str(SCRIPT)
        mine = json.dumps(self._host(), ensure_ascii=False, sort_keys=True)
        for interp in others:
            proc = _br.run_compat([interp, '-B', '-c', script],
                                  capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0,
                             '%s 跑不动探针：%s' % (interp, proc.stderr[:200]))
            theirs = json.loads((proc.stdout or '').strip().splitlines()[-1])
            self.assertEqual(
                json.loads(mine)['platform'], theirs['platform'],
                '⚠⚠ 同一台机器在 %s 上被认成了另一个标识 ⇒ '
                '跨机对账的配对键会漂' % interp)

if __name__ == '__main__':
    unittest.main()


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.87：统一召回入口的「有燃料」判据**
# ══════════════════════════════════════════════════════════════════════


class RecallEntryContract(unittest.TestCase):
    """⚠⚠⚥⚠▣⚠▣ **§5.87：四个召回入口用【同一把尺子】量。**

    ⚠⚠⚥ **这一层的来历**：§7「统一召回入口数」那行原先写的是
    ⚠ **四个入口各自的判据**（kos = 文档表行数 · funes = lance 条目 ·
    ⚠ gbrain = PGlite 规模 · cockpit = 卡片数）⇒ ⇒ **四个单位没法加**
    ⇒ ⇒ ⚠⚠⚥ **「统一」不是「同一个单位」，是【同一把尺子】** ——
    ⇒ ⇒ ✅ **尺子 = 这个入口自己的存储里【有没有可召回的内容】**
    ⇒ ⇒ ⚠ **结果只折成「有 / 没有」这一个布尔量再计数**。

    ⚠⚠⚥⚠⚥ **四种状态不许互相顶替**（推广规则第二百零八版）：
    **落点不在 ≠ 空壳 ≠ 不可判 ≠ 0**。
    """

    def make_claude_json(self, path, servers):
        """写一份合成 `~/.claude.json`（⚠ **不许碰真家目录**）。"""
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump({'mcpServers': servers}, handle)
        return path

    def make_db(self, path, tables):
        """造一个 sqlite 库（⚠ `tables` = {表名: 行数}）。"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con = sqlite3.connect(path)
        try:
            for table, rows in tables.items():
                con.execute('CREATE TABLE "%s" (id INTEGER PRIMARY KEY, '
                            'body TEXT)' % table)
                for i in range(rows):
                    con.execute('INSERT INTO "%s" (body) VALUES (?)' % table,
                                ('x%d' % i,))
            con.commit()
        finally:
            con.close()
        return path

    # ── ① 注册：读 `mcpServers` 的键，不是 env 字典 ───────────────────────

    def test_the_registered_count_reads_the_server_names_not_the_env(self):
        """⚠⚠⚥ **注册 = `mcpServers` 里有关键字** —— ⚠ **不是「有没有 env」**。

        ⚠ **gbrain 与 funes 的 MCP 配置里没有 env** ⇒ ⇒ ⚠ **从 env 字典里
        根本看不出它们注册过** ⇒ ⇒ ⚠⚠⚥ **那会把「注册」错报成「没注册」**
        ⇒ ⇒ ⚠ **这是 §5.86 那句「4 个入口全部注册」的机检版本**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self.make_claude_json(os.path.join(tmp, 'claude.json'), {
                'kos': {'command': 'uv', 'env': {'KOS_HOME': '/x'}},
                'gbrain': {'command': 'bun', 'args': ['run', '/x/mcp-entry.ts']},
                'funes': {'command': 'funes', 'args': ['mcp']},
            })
            names = PROBE.read_mcp_server_names(cfg)
            self.assertEqual(names, {'kos', 'gbrain', 'funes'},
                             '⚠ **没 env 的服务器也得算「注册了」**')
            self.assertNotIn('gbrain', PROBE.read_claude_mcp_env(cfg),
                             '⚠ **（对照）env 字典里确实没有 gbrain** ⇒ ⇒ '
                             '**用 env 判注册一定会漏**')

    def test_an_unreadable_config_is_not_registered(self):
        """⚠ **读不到 `~/.claude.json` ⇒ 注册数是 0**（⚠ **不是「不可判」** ——
        ⚠ **这份清单的「注册」是逐项布尔 ⇒ 读不到就是不知道**）。
        ⚠ **不许拿空当「一个都没注册」** ⇒ ⇒ ⚠ **这里明确把两种情况分开**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                PROBE.read_mcp_server_names(os.path.join(tmp, 'nope.json')),
                set(), '⚠ **读不到 ⇒ 空集合**')

    # ── ② 四态：落点不在 ≠ 空壳 ≠ 不可判 ─────────────────────────────────

    def test_a_missing_store_is_no_storage_not_empty(self):
        """⚠⚠⚥⚠⚥ **「落点不在」不是「里面是空的」** —— ⚠ **更不是「没有内容」**。

        ⚠ **§5.86 实测：mini 上 `~/.funes/` 与 `~/.gbrain/` 根本不存在**
        ⇒ ⇒ ⚠⚠⚥ **如果把它报成「0 篇」⇒ 那就是「读不到 ≠ 0」的病复发**
        ⇒ ⇒ ✅ **必须单独一个态 `NO_STORAGE`**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            spec = {'id': 'x', 'label': 'x', 'kind': 'sqlite',
                    'unit': '条', 'paths': ('~/.nowhere/data.db',),
                    'tables': ('research',), 'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'NO_STORAGE',
                             '⚠ **落点不在被报成了「空」** ⇒ ⇒ '
                             '**「读不到 ≠ 0」的病复发**')
            self.assertNotEqual(entry['fuel'], 'NO_FUEL')

    def test_a_readable_but_empty_store_is_no_fuel(self):
        """⚠ **读到了、里面是空的 ⇒ `NO_FUEL`**（⚠ **「空壳」**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            self.make_db(os.path.join(tmp, '.workspace', 'data.db'),
                         {'research': 0})
            spec = {'id': 'cockpit', 'label': 'cockpit', 'kind': 'sqlite',
                    'unit': '条', 'paths': ('~/.workspace/data.db',),
                    'tables': ('research',), 'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'NO_FUEL')
            self.assertEqual(entry['state'], 'READ')
            self.assertEqual(entry['count'], 0)

    def test_a_store_with_content_has_fuel(self):
        """✅ **有内容 ⇒ `HAS_FUEL`**（⚠ **计数也要准**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            self.make_db(os.path.join(tmp, '.workspace', 'data.db'),
                         {'research': 7, 'other': 3})
            spec = {'id': 'cockpit', 'label': 'cockpit', 'kind': 'sqlite',
                    'unit': '条', 'paths': ('~/.workspace/data.db',),
                    'tables': ('research',), 'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'HAS_FUEL')
            self.assertEqual(entry['count'], 7,
                             '⚠ **计数只算【内容表】** ⇒ ⇒ '
                             '**别的表不许混进来**')

    def test_a_store_without_the_content_table_is_unresolvable(self):
        """⚠⚠⚥ **有库、但没有那张内容表 ⇒ 不可判**（⚠ **不是「空」**）。

        ⚠⚠⚥ **这正是 mini 的 kos 索引的形态**（⚠ **73 KB / 3 张表，
        连 `documents` 都没有**）—— ⚠ **若把它报成「0 篇」⇒ 就是在说
        「这个入口没有内容」** ⇒ ⇒ ⚠ **而真相是「我们读不懂它」**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            self.make_db(os.path.join(tmp, 'db.sqlite'), {'other': 5})
            spec = {'id': 'x', 'label': 'x', 'kind': 'sqlite', 'unit': '条',
                    'paths': ('~/db.sqlite',), 'tables': ('research',),
                    'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'UNRESOLVABLE',
                             '⚠ **没有那张表 ⇒ 不可判** ⇒ ⇒ '
                             '**不许报成「空」**')

    def test_a_dataset_directory_with_files_has_fuel(self):
        """✅ **数据集目录有文件 ⇒ 有燃料**（⚠ **单位是「数据文件数」**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, '.funes', 'memory', 'chunks.lance')
            os.makedirs(os.path.join(d, 'data'))
            for i in range(3):
                with open(os.path.join(d, 'data', 'f%d.lance' % i), 'wb') as fh:
                    fh.write(b'x' * 16)
            spec = {'id': 'funes', 'label': 'funes', 'kind': 'dataset',
                    'unit': '个', 'paths': ('~/.funes/memory/chunks.lance',),
                    'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'HAS_FUEL')
            self.assertEqual(entry['count'], 3)

    def test_an_empty_dataset_directory_has_no_fuel(self):
        """⚠ **目录在、但一个文件都没有 ⇒ 空**（⚠ **不是不可判**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, '.funes', 'memory', 'chunks.lance'))
            spec = {'id': 'funes', 'label': 'funes', 'kind': 'dataset',
                    'unit': '个', 'paths': ('~/.funes/memory/chunks.lance',),
                    'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp)
            self.assertEqual(entry['fuel'], 'NO_FUEL')

    # ── ③ kos：一份实现，两个去处 ────────────────────────────────────────

    def test_kos_fuel_comes_from_the_shared_fuel_verdict(self):
        """⚠⚠⚥⚠⚥ **kos 的燃料判定不许重写一遍** —— ⚠ **它必须来自
        【已有的 fuel 段】** ⇒ ⇒ ✅ **一份实现，两个去处**（规则第二百一十版）。

        ⚠⚠⚥ **为什么这条重要**：⚠ **两个数各自算 ⇒ 各自漂** ⇒ ⇒
        ⚠ **而 §5.85 的「口径不自洽」就是这一族**（规则第二百四十三版）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            fuel = {'verdict': PROBE.FUEL_VERDICT_NONE, 'documents': 0,
                    'detail': '空', 'indexes': [
                        {'path': '/x/kos-index.sqlite', 'exists': True,
                         'declared_by': 'test',
                         'reading': {'state': 'READ', 'documents': 0}}]}
            spec = {'id': 'kos', 'label': 'KOS', 'kind': 'kos_index',
                    'unit': '篇', 'paths': (), 'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp,
                                               fuel_report=fuel)
            self.assertEqual(entry['fuel'], 'NO_FUEL')
            self.assertEqual(entry['count'], 0)
            fuel = dict(fuel, verdict=PROBE.FUEL_VERDICT_SOME, documents=42)
            entry = PROBE.measure_recall_entry(spec, home=tmp,
                                               fuel_report=fuel)
            self.assertEqual(entry['fuel'], 'HAS_FUEL')
            self.assertEqual(entry['count'], 42)
            # ⚠⚠⚥⚠⚥ **这一条必须由【这一条断言】抓住** ——
            # ⚠ **共享 verdict 说「不可判」、而 documents 恰好非零** ⇒
            # ⚠ **「自己重算一遍」的写法会判成「有内容」**
            # ⇒ ⇒ ⚠ **那等于在 kos 旁边长出第二套判据** ⇒ ⇒
            # ⚠ **两个数会各自漂**（推广规则第二百一十版）
            # ⇒ ⇒ ✅ **所以：判定必须【逐字来自】共享的 verdict**
            fuel = dict(fuel, verdict=PROBE.FUEL_VERDICT_UNRESOLVABLE,
                        documents=42)
            entry = PROBE.measure_recall_entry(spec, home=tmp,
                                               fuel_report=fuel)
            self.assertNotEqual(
                entry['fuel'], 'HAS_FUEL',
                '⚠ **共享 verdict 说「不可判」，这一条却判成「有内容」** ⇒ ⇒ '
                '**kos 旁边长出了第二套判据** ⇒ ⇒ **两个数会各自漂**')

    def test_kos_with_no_readable_index_is_not_counted_as_empty(self):
        """⚠ **一个索引都读不到 ⇒ 不可判**（⚠ **沿用 fuel 段的判决**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fuel = {'verdict': PROBE.FUEL_VERDICT_UNRESOLVABLE,
                    'documents': None, 'detail': '读不到', 'indexes': [
                        {'path': '/x/kos-index.sqlite', 'exists': False,
                         'declared_by': 'test',
                         'reading': {'state': 'ABSENT', 'documents': None}}]}
            spec = {'id': 'kos', 'label': 'KOS', 'kind': 'kos_index',
                    'unit': '篇', 'paths': (), 'source': 'test'}
            entry = PROBE.measure_recall_entry(spec, home=tmp,
                                               fuel_report=fuel)
            self.assertEqual(entry['fuel'], 'NO_STORAGE',
                             '⚠ **落点全不在 ⇒ 不是「空」，是「连东西都没有」**')

    # ── ④ 汇总与接线 ───────────────────────────────────────────────────

    def test_the_summary_folds_the_entries_into_counts(self):
        """⚠⚠⚥ **清单型判据要先折成计数**（§5.83）⇒ ⇒ **汇总里必须有那几个数**。"""
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_recall_entries_report(
                mcp_servers={'kos', 'cockpit', 'funes', 'gbrain'},
                mcp_envs={}, home=tmp)
            summary = report['summary']
            self.assertEqual(summary['entries_total'], 4)
            self.assertEqual(summary['registered'], 4)
            for key in ('fueled', 'no_fuel', 'no_storage', 'unresolved',
                        'present', 'registered_without_fuel'):
                self.assertIn(key, summary,
                              '⚠ **汇总里没有「%s」** ⇒ ⇒ **没人能引用它**'
                              % key)
            # ⚠⚠⚥ **汇总里的每个数都必须等于【逐项数出来的那个数】** ——
            # ⚠ **否则「折计数」就是自己抄自己** ⇒ ⇒ ⚠ **改了逐项判定而汇总不变
            # ⇒ ⇒ 汇总会一直说旧话**（⚠ **这正是规则第二百四十三版的病**）
            items = report['entries']
            for key, state in (('fueled', 'HAS_FUEL'), ('no_fuel', 'NO_FUEL'),
                               ('no_storage', 'NO_STORAGE'),
                               ('unresolved', 'UNRESOLVABLE')):
                self.assertEqual(
                    summary[key],
                    sum(1 for e in items if e['fuel'] == state),
                    '⚠ **汇总的「%s」与逐项数出来的不一致** ⇒ ⇒ '
                    '**汇总在自说自话**' % key)
            self.assertEqual(
                summary['registered'],
                sum(1 for e in items if e['registered']),
                '⚠ **汇总的「注册数」与逐项数出来的不一致**')

    def test_every_entry_gets_one_of_the_four_states(self):
        """⚠⚠⚥ **同一把尺子** ⇒ ⇒ **每个入口都必须落在四个态之一**。"""
        allowed = {'HAS_FUEL', 'NO_FUEL', 'NO_STORAGE', 'UNRESOLVABLE'}
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_recall_entries_report(
                mcp_servers={'kos', 'cockpit', 'funes', 'gbrain'},
                mcp_envs={}, home=tmp)
            for entry in report['entries']:
                self.assertIn(entry['fuel'], allowed,
                              '⚠ **「%s」的状态是「%s」** ⇒ ⇒ '
                              '**它不在四个态里 ⇒ 这把尺子没统一**'
                              % (entry['id'], entry['fuel']))

    def test_the_probe_exposes_the_entries_section(self):
        """⚠⚠⚥ **接线点**（规则第二百零三版：判据打在「调用方 → 被调方」接线上）。"""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            PROBE.main(['--mode', 'entries', '--json'])
        data = json.loads(buf.getvalue())
        self.assertIn('entries', data,
                      '⚠ **报告里没有 `entries` 段** ⇒ ⇒ '
                      '**§7 那行的声明没人核**')
        self.assertIn('summary', data['entries'])

    def test_the_whitelist_claims_the_two_entry_counts(self):
        """⚠⚠⚥ **白名单是安全边界**（规则第二百一十九版）⇒ ⇒
        ⚠ **新指标必须进白名单**（⚠ **否则声明永远核不到**）。"""
        wm = PROBE.DECLARED_METRICS
        self.assertEqual(wm.get('memory.recall_registered_entries'),
                         ('entries', 'summary', 'registered'))
        self.assertEqual(wm.get('memory.recall_fueled_entries'),
                         ('entries', 'summary', 'fueled'))


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.113：外部读必须有界** —— 「挂住比读不到更糟」
# ══════════════════════════════════════════════════════════════════════
#
# ⚠ **这一段的由来**（2026-10-27 在 MBP 上的实测）：
#   ⚠ **`memory_layer_probe --mode fuel` 在 MBP 上【永不返回】**
#   ⚠ **两个进程 0% CPU 挂了 10+ 分钟** ⇒ ⇒ ⚠ **那一轮读数全丢**
#   ⚠ **定位**：⚠ **`stat()` 秒回（3973 字节）· `open()` 永不返回**
#   ⚠ **⇒ 挂点就在 `open()`**（⚠ `~/Documents/@驾驶舱/_control/kos-index.yaml`）
#   ⚠ **⇒ 而那两个索引库本身读得飞快**（⚠ 29,682 ＋ 13,588 篇）
#   ⚠ **⇒ 挂住的是「声明文件」，不是「索引」**
#
# ⚠⚠⚥ **CI 里怎么复现这个病灶**：⚠ **命名管道（FIFO）**
#   ⚠ **对 FIFO 做 `open(..., 'r')` 会【永远阻塞】**（直到有写端）
#   ⇒ ⇒ **⇒ 这就是 MBP 上那个 `open()` 的等价物** ⇒ ⇒ **⇒ CI 上可复现**
#
# ⚠⚠⚥ **为什么不用信号闹钟**（⚠ **本波最关键的一个判断**）：
#   ⚠ **Python 的信号处理器只在解释器【拿回控制权】时才跑**
#   ⇒ ⇒ ⚠ **卡在 C 调用里就永远跑不到** ⇒ ⇒ ⚠ **那是假的安全感**
#   ⇒ ⇒ ✅ **⇒ 唯一的硬边界是【进程边界】** ⇒ ⇒ **子进程 ＋ 超时 ＋ 杀**


BOUNDED_SCRIPT = ROOT / 'scripts' / '_bounded_read.py'

# ⚠⚠⚥ **一个专门用来「挂住」的模块**（⚠ **它只做一件事：`open()` 一个 FIFO**）
#   ⚠⚠⚥ **⚠ 它写在临时目录里** ⇒ ⇒ **CI hermetic**（⚠ **不碰真机任何路径**）
HANG_MODULE_SOURCE = '''import os


def hang(path):
    fd = os.open(path, os.O_RDONLY)
    os.close(fd)
    return {'never': True}
'''


def load_bounded():
    spec = importlib.util.spec_from_file_location('_bounded_read', BOUNDED_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BOUNDED = load_bounded()

HAS_FIFO = hasattr(os, 'mkfifo')


class BoundedReadContract(unittest.TestCase):
    """**「有界外部读」这份共享实现的合同**（§5.113）。

    ⚠ **它测的是「原语」，不是「某一个探针」** ——
    ⚠ **⇒ 别的探针要接有界读时，这一层已经钉住了**（§5.85 的同一条纪律）。
    """

    def test_the_shared_implementation_exists_and_is_the_only_one(self):
        """⚠⚠⚥ **一份实现，两个去处**（推广规则第二百一十版）——
        ⚠ **有界读不许每个探针各写一份**。"""
        self.assertTrue(BOUNDED_SCRIPT.is_file(),
                        '⚠ **仓里没有 `scripts/_bounded_read.py`** ⇒ ⇒ '
                        '**有界读会被复制到每个探针里** ⇒ ⇒ **它们会各自漂**')
        source = BOUNDED_SCRIPT.read_text(encoding='utf-8')
        self.assertIn('subprocess.Popen', source,
                      '⚠ **有界读必须用【子进程】** —— ⚠ '
                      '**信号闹钟打不断卡在 C 调用里的读**')

    def test_reading_a_normal_file_returns_its_content(self):
        """正常文件 ⇒ 读到内容。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, 'a.txt')
            with open(target, 'w', encoding='utf-8') as handle:
                handle.write('你好，世界')
            status, text = BOUNDED.read_text_bounded(target, timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_OK)
            self.assertEqual(text, '你好，世界')

    def test_reading_a_missing_file_is_missing_not_failed(self):
        """⚠⚠⚥ **「读不到」与「挂住」不许互相顶替**（§5.60）——
        ⚠ **缺文件是 `MISSING`，不许报成 `FAILED`**（⚠ 那会把「没有」
        说成「出了故障」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            status, text = BOUNDED.read_text_bounded(
                os.path.join(tmp, 'nope.txt'), timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_MISSING)
            self.assertIsNone(text)

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_a_hanging_read_is_bounded_and_reported_as_timeout(self):
        """⚠⚠⚥⚠▣⚠▣ **这是本波最核心的一条** ——
        ⚠ **CI 上复现 MBP 的病灶**（⚠ **FIFO 的 `open()` 永不返回**）
        ⇒ ⇒ ⚠ **必须返回 `TIMEOUT`**，⚠ **不许返回 `FAILED`**，⚠ **更不许挂住**。"""
        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, 'hang.fifo')
            os.mkfifo(fifo)
            started = time.time()
            status, text = BOUNDED.read_text_bounded(fifo, timeout=2)
            elapsed = time.time() - started
            self.assertEqual(status, BOUNDED.STATUS_TIMEOUT)
            self.assertIsNone(text)
            self.assertLess(elapsed, 20,
                            '⚠ **有界读超时后不许再等** ⇒ ⇒ '
                            '**父进程必须立刻返回**')

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_a_hanging_call_is_bounded_too(self):
        """⚠⚠⚥ **`call_bounded`（子进程里跑一个函数）也必须有界** ——
        ⚠ **那正是「sqlite / 目录遍历」这类读的入口**。"""
        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, 'hang.fifo')
            os.mkfifo(fifo)
            module_path = os.path.join(tmp, 'hang_module.py')
            with open(module_path, 'w', encoding='utf-8') as handle:
                handle.write(HANG_MODULE_SOURCE)
            started = time.time()
            status, payload = BOUNDED.call_bounded(
                module_path, 'hang', [fifo], timeout=2)
            elapsed = time.time() - started
            self.assertEqual(status, BOUNDED.STATUS_TIMEOUT)
            self.assertIsNone(payload)
            self.assertLess(elapsed, 20)

    def test_path_kind_distinguishes_file_dir_and_missing(self):
        """⚠⚠⚥ **「在」与「不在」要分得清** —— ⚠ **且「读不到」不许折成「不在」**。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, 'a.txt')
            with open(target, 'w', encoding='utf-8') as handle:
                handle.write('x')
            status, kind = BOUNDED.path_kind_bounded(target, timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_OK)
            self.assertEqual(kind, BOUNDED.PATH_FILE)
            status, kind = BOUNDED.path_kind_bounded(tmp, timeout=10)
            self.assertEqual(kind, BOUNDED.PATH_DIR)
            status, kind = BOUNDED.path_kind_bounded(
                os.path.join(tmp, 'nope'), timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_OK)
            self.assertEqual(kind, BOUNDED.PATH_OTHER)

    def test_the_timeout_is_a_parameter_not_a_constant(self):
        """⚠⚠⚥ **超时必须【可注入】** ——
        ⚠ **每台机器的磁盘不一样**（⚠ **MBP 的 `~/Documents` 就是挂的**）
        ⇒ ⇒ ⚠ **一个写死的值对所有机器都不对**。"""
        source = BOUNDED_SCRIPT.read_text(encoding='utf-8')
        self.assertIn('timeout=DEFAULT_TIMEOUT', source)
        self.assertIn('def run_bounded(argv, timeout=DEFAULT_TIMEOUT',
                      source)


class BoundedProbeWiringContract(unittest.TestCase):
    """**探针接上有界读**这一层的合同（§5.113）。

    ⚠ **这里测的是「接线」** ——
    ⚠ **判据打在「调用方 → 被调方」那条接线上**（推广规则第二百零三版）。
    """

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_a_hanging_control_file_does_not_hang_the_probe(self):
        """⚠⚠⚥⚠▣⚠▣ **本波的头号判据** ——
        ⚠ **控制文件挂住 ⇒ 探针必须【返回】，且那一处必须说「不可判」**。"""
        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, 'kos-index.yaml')
            os.mkfifo(fifo)
            started = time.time()
            items = PROBE.resolve_kos_indexes(
                mcp_envs={}, environ={}, control_path=fifo, home=tmp,
                timeout=2)
            elapsed = time.time() - started
            self.assertLess(elapsed, 25,
                            '⚠ **解析索引声明不许挂住** ⇒ ⇒ '
                            '**探针必须能继续往下走**')
            l4 = [i for i in items if i['role'] == 'L4_DECLARED'][0]
            self.assertEqual(l4['source_state'], 'TIMEOUT')
            self.assertIsNone(l4['path'])

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_the_fuel_report_survives_a_hanging_control_file(self):
        """⚠⚠⚥⚠▣ **整份报告必须出得来** ——
        ⚠ **而「不可判」不许被折成「不在」**（⚠ **那是一处假绿**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, 'kos-index.yaml')
            os.mkfifo(fifo)
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            os.makedirs(os.path.dirname(idx), exist_ok=True)
            con = sqlite3.connect(idx)
            con.execute('CREATE TABLE kos_entities (entity_id TEXT, label TEXT)')
            con.execute('CREATE TABLE documents (id TEXT)')
            con.commit()
            con.close()
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=fifo, home=tmp, timeout=2)
            self.assertEqual(report['indexes_declared'], 3)
            self.assertGreaterEqual(report['indexes_unresolved'], 1)
            l4 = [r for r in report['indexes']
                  if r['role'] == 'L4_DECLARED'][0]
            self.assertIsNone(l4['exists'],
                              '⚠⚠⚥ **不可判不许折成「不在」** —— '
                              '**`exists` 必须是 `None`**')
            self.assertEqual(l4['reading']['state'], 'UNRESOLVABLE')
            self.assertIn(report['verdict'],
                          (PROBE.FUEL_VERDICT_NONE, PROBE.FUEL_VERDICT_SOME))
            self.assertIsNotNone(report['documents'])
            # ⚠⚠⚥ **不可判的那一处不许被算进「确实不在」** ——
            #   ⚠ **那是 §5.60 那个坑的最后一层**（⚠ **三态挤成两态**）
            self.assertEqual(report['indexes_absent'], 1,
                             '⚠⚠⚥ **不可判不许折成「不在」** ⇒ ⇒ '
                             '**`indexes_absent` 只能是「确实读到了没有」的那些**')

    def test_the_coverage_of_the_document_count_is_always_stated(self):
        """⚠⚠⚥⚠▣ **「已索引文档 = N 篇」离开【覆盖了几处】就没有意义** ——
        ⚠ **N 只是下限** ⇒ ⇒ ⚠ **那句话必须一直在 detail 里**。"""
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertIn('只覆盖了', report['detail'])
            self.assertIn('下限', report['detail'])

    def test_the_read_text_helper_returns_text_then_status(self):
        """⚠⚠⚥⚠▣ **⚠ 返回顺序必须钉住** ——
        ⚠ **本波第一版把 `(status, text)` 当成 `(text, status)` 用了**
        ⇒ ⇒ ⚠ **结果「控制文件读到了」被当成「读到了 OK 这个词」**
        ⇒ ⇒ ⚠ **L4 的路径永远解析不出来** ⇒ ⇒ ⚠ **测试当场抓住**。"""
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, 'a.yaml')
            with open(target, 'w', encoding='utf-8') as handle:
                handle.write('db_path: /tmp/x.db\n')
            text, status = PROBE._read_text_file(target, timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_OK)
            self.assertIn('db_path', text)
            text, status = PROBE._read_text_file(
                os.path.join(tmp, 'nope.yaml'), timeout=10)
            self.assertEqual(status, BOUNDED.STATUS_MISSING)
            self.assertIsNone(text)

    def test_the_whitelist_claims_the_coverage_counts(self):
        """⚠⚠⚥ **白名单是安全边界**（规则第二百一十九版）⇒ ⇒
        ⚠ **新指标必须进白名单**（⚠ **否则声明永远核不到**）。"""
        wm = PROBE.DECLARED_METRICS
        self.assertEqual(wm.get('memory.indexes_declared'),
                         ('fuel', 'indexes_declared'))
        self.assertEqual(wm.get('memory.indexes_existing'),
                         ('fuel', 'indexes_existing'))
        self.assertEqual(wm.get('memory.indexes_readable'),
                         ('fuel', 'indexes_readable'))
        self.assertEqual(wm.get('memory.indexes_unresolved'),
                         ('fuel', 'indexes_unresolved'))
        self.assertEqual(wm.get('memory.entity_doc_links'),
                         ('fuel', 'entity_doc_links'))

    def test_entity_doc_links_is_none_when_nothing_is_readable(self):
        """⚠⚠⚥ **读不到时它是 `None`（不是 0）** ——
        ⚠ **0 会被读成「一个都没有」**（⚠ §5.60）。"""
        with tempfile.TemporaryDirectory() as tmp:
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'nope')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertIsNone(report['entity_doc_links'])
            self.assertIsNone(report['documents'])

    def test_the_read_timeout_is_exposed_on_the_cli(self):
        """⚠⚠⚥ **超时必须可注入**（⚠ **每台机器的磁盘不一样**）。"""
        buf = io.StringIO()
        with mock.patch.dict(os.environ, {'HOME': tempfile.gettempdir()},
                             clear=False):
            with contextlib.redirect_stdout(buf):
                PROBE.main(['--mode', 'fuel', '--json',
                            '--read-timeout', '7'])
        data = json.loads(buf.getvalue())
        self.assertIn('fuel', data)


class IndexCoverageReadingContract(unittest.TestCase):
    """**索引覆盖率那四个数**的合同（§5.113）。

    ⚠ **实测（mini）**：声明 **3** 处 · 存在 **1** 处 · 读得到 **1** 处
    ⚠ **⇒ 两处索引的「落点」不在，而文档里只写了那 1 处的篇数**
    """

    def make_index(self, path, entities=(), documents=0):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        con = sqlite3.connect(path)
        con.execute('CREATE TABLE kos_entities (entity_id TEXT, label TEXT)')
        con.execute('CREATE TABLE documents (id TEXT)')
        for eid, label in entities:
            con.execute('INSERT INTO kos_entities VALUES (?, ?)', (eid, label))
        for i in range(documents):
            con.execute('INSERT INTO documents VALUES (?)', ('d%d' % i,))
        con.commit()
        con.close()
        return path

    def test_the_four_coverage_numbers_are_independent(self):
        """⚠⚠⚥ **四个数不许互相顶替** ——
        ⚠ **「声明了几处」「几处在」「几处读得到」「几处不可判」是四件事**。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = self.make_index(os.path.join(tmp, 'kos', 'kos-index.sqlite'),
                                  entities=[('e1', 'kb://x')], documents=4)
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertEqual(report['indexes_declared'], 3)
            self.assertEqual(report['indexes_existing'], 1)
            self.assertEqual(report['indexes_readable'], 1)
            self.assertEqual(report['indexes_unresolved'], 0)
            self.assertEqual(report['indexes_absent'], 2)
            self.assertEqual(report['documents'], 4)
            self.assertEqual(report['entity_doc_links'], 0)
            # ⚠⚠⚥ **「这个篇数只覆盖了 N/M 处」那句话必须在** ——
            #   ⚠ **N 离开 M 就没有意义**（⚠ **它是下限**）
            self.assertIn('只覆盖了', report['detail'])
            self.assertIn('下限', report['detail'])

    def test_an_unreadable_index_is_not_counted_as_existing(self):
        """⚠⚠⚥ **「在但读不懂」不许算成「读得到」** ——
        ⚠ **也不许算成「不在」**。"""
        with tempfile.TemporaryDirectory() as tmp:
            idx = os.path.join(tmp, 'kos', 'kos-index.sqlite')
            os.makedirs(os.path.dirname(idx), exist_ok=True)
            con = sqlite3.connect(idx)
            con.execute('CREATE TABLE other (x TEXT)')
            con.commit()
            con.close()
            report = PROBE.build_index_fuel_report(
                mcp_envs={}, environ={'KOS_HOME': os.path.join(tmp, 'kos')},
                control_path=os.path.join(tmp, 'no-control.yaml'), home=tmp)
            self.assertEqual(report['indexes_existing'], 1)
            self.assertEqual(report['indexes_readable'], 0)
            self.assertEqual(report['indexes_present_unreadable'], 1)
            # ⚠ **另外两处（KOS MCP 没声明 · L4 控制文件不存在）确实不在**
            #   ⚠ **⚠ 「没声明」与「声明了但不在」都落在「不在」这一桶**
            self.assertEqual(report['indexes_absent'], 2)

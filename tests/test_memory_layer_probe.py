"""记忆层只读探针的合同测试：分级规则、注册表解析、嵌套去重、台账解析、只读性。"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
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


if __name__ == '__main__':
    unittest.main()

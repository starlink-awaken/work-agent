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


if __name__ == '__main__':
    unittest.main()

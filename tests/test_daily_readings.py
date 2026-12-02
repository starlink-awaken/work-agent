"""**只读体检读数包**的合同测试（§5.164）。

⚠⚠⚥ **主题**（⚠ #80 / #81 / #86 那个洞）——
⚠ 仓里有一大批**只产读数、不判红**的体检 ⇒ ⇒ ⚠ **它们一个都没被日常入口调过**
⇒ ⇒ ⚠ **跑器没人调 ⇒ ⇒ 读数不存在** ⇒ ⇒ ⚠ **「判据写了但从不起作用」**
⇒ ⇒ ⚠ 本测试钉住那个「日常入口」的**形状**

⚠⚠⚥⚠▣ **六条纪律**（⚠ 本测试逐条钉住）——
① ⚠ **五态不许折**（⚠ `READING` / `NONZERO` / `UNJUDGEABLE` / `SKIPPED` / ⚠ **`NO_READING`**（§5.168 新增））
② ⚠ **退出码不承载「红不红」**（⚠ 工具本身跑没跑起来 ＝ 工具的事；⚠ 世界红不红 ＝ 读数的事）
③ ⚠ **不许把「读不到」折成「没坏」**（⚠ 起不来 ⇒ ⇒ `UNJUDGEABLE`）
④ ⚠ **本次没跑的那条必须写清原因**（⚠ 不许折成「没发现问题」）
⑤ ⚠ **清单里不许出现 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）
⑥ ⚠ **清单里不许出现探针**（⚠ 探针归 `declaration_drift_sweep.py` 那一层 ⇒ ⇒ **探针数仍 13**）

⚠⚠⚥⚠▣ **⚠ §5.168 补的一条纪律（本测试一并钉住）**——
⑦ ⚠ **「调到了」≠「读到了」**（⚠ 退出码 0 而**没给出机读读数** ⇒ ⇒ `NO_READING` ⇒ ⇒ 不许折成「有读数」）
⑧ ⚠ **每一条可跑的都必须请求机读输出**（⚠ `--json`）⇒ ⇒ 否则读数落不进包里

⚠ **hermetic**：⚠ 夹具自带假体检 ＋ 假 runner ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'daily_readings.py'


def load_module():
    spec = importlib.util.spec_from_file_location('daily_readings', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


READINGS = load_module()


class FakeCompleted:
    """⚠ **假子进程结果**（⚠ 形状对齐 `subprocess.CompletedProcess`）。"""

    def __init__(self, returncode=0, stdout='', stderr=''):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def fake_runner(stdout='{"ok": true}', returncode=0, stderr=''):
    def runner(argv, timeout=None):
        return FakeCompleted(returncode=returncode, stdout=stdout, stderr=stderr)
    return runner


def boom_runner(argv, timeout=None):
    raise RuntimeError('跑不起来')


class RegistryContract(unittest.TestCase):
    """⚠ **清单本身的形状**（⚠ 不读机器）。"""

    def test_the_registry_is_not_empty(self):
        self.assertGreater(len(READINGS.AUDIT_REGISTRY), 0)

    def test_no_entry_carries_a_fail_on_flag(self):
        """⚠ **清单里不许出现 `--fail-on-*`**（⚠ ⇒ ⇒ 门禁面仍 41）。"""
        offenders = []
        for name, _rel, args, _reason in READINGS.AUDIT_REGISTRY:
            for arg in (args or ()):
                if str(arg).startswith('--fail-on'):
                    offenders.append(name)
        self.assertEqual(offenders, [],
                         '⚠⚠ %s 在读数包里带了判红旗标 ⇒ ⇒ 门禁面会动' % offenders)

    def test_every_runnable_entry_requests_machine_readable_output(self):
        """⚠⚠⚥⚠▣ **§5.168：每一条可跑的都必须带 `--json`** ——
        ⚠ 原来一条都没带 ⇒ ⇒ **包里每一条的 `payload` 都是 `null`**
        ⇒ ⇒ ⚠ ⇒ **「调到了」≠「读到了」** ⇒ ⇒ 「有读数 28」那个数只是「退出码是 0」
        """
        offenders = []
        for name, _rel, args, _reason in READINGS.AUDIT_REGISTRY:
            if args is None:
                continue
            if '--json' not in [str(a) for a in args]:
                offenders.append(name)
        self.assertEqual(offenders, [],
                         '⚠⚠ %s 没请求机读输出 ⇒ ⇒ 调到了却读不到' % offenders)

    def test_runtime_snapshot_audit_disables_ssh_in_daily_bundle(self):
        entry = next(item for item in READINGS.registry_entries()
                     if item['name'] == 'runtime_snapshot_audit')
        self.assertEqual(entry['args'], ['--json', '--no-ssh'])

    def test_every_skipped_entry_carries_a_reason(self):
        """⚠ **登记「跳过」必须写清原因**（⚠ 空原因 ⇒ ⇒ 那不算认领）。"""
        offenders = []
        for name, _rel, args, reason in READINGS.AUDIT_REGISTRY:
            if args is None and not (reason or '').strip():
                offenders.append(name)
        self.assertEqual(offenders, [],
                         '⚠⚠ %s 登记了跳过却没写原因' % offenders)

    def test_no_entry_is_a_probe(self):
        """⚠ **探针不进这个清单**（⚠ 探针归巡检器那一层 ⇒ ⇒ 探针数仍 13）。"""
        offenders = []
        for name, rel, _args, _reason in READINGS.AUDIT_REGISTRY:
            if rel.endswith('_probe.py'):
                offenders.append(name)
        self.assertEqual(offenders, [],
                         '⚠⚠ %s 是探针 ⇒ ⇒ 不该出现在只读体检清单里' % offenders)

    def test_every_entry_names_a_file_that_exists_in_the_repo(self):
        """⚠ **真仓断言**（⚠ 清单不许指向不存在的东西）。"""
        missing = []
        for name, rel, _args, _reason in READINGS.AUDIT_REGISTRY:
            if not (ROOT / rel).is_file():
                missing.append('%s→%s' % (name, rel))
        self.assertEqual(missing, [], '⚠ 清单指向的文件不存在：%s' % missing)

    def test_the_names_are_unique(self):
        names = [row[0] for row in READINGS.AUDIT_REGISTRY]
        self.assertEqual(len(names), len(set(names)), '⚠ 清单里有重名')

    def test_the_default_output_directory_is_outside_the_repo(self):
        """⚠ **读数包落在仓外**（⚠ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）。"""
        default = Path(os.path.expanduser(READINGS.DEFAULT_OUT_DIR))
        try:
            default.relative_to(ROOT)
        except ValueError:
            return
        self.fail('⚠ 读数包默认落在仓内：%s' % default)


class FiveStateContract(unittest.TestCase):
    """⚠ **五态不许折**。"""

    def _entry(self, name='x', args=('--json',), reason=None):
        return {'name': name, 'path': 'scripts/x.py',
                'args': list(args) if args is not None else None,
                'skip_reason': reason}

    def test_a_clean_run_is_reading(self):
        out = READINGS.run_one(self._entry(), runner=fake_runner())
        self.assertEqual(out['state'], READINGS.READING)
        self.assertEqual(out['exit_code'], 0)
        self.assertEqual(out['payload'], {'ok': True})

    def test_a_nonzero_exit_is_its_own_state(self):
        """⚠ **退出码非 0 ⇒ ⇒ 「有话要说」**（⚠ 不许折成「有读数」）。"""
        out = READINGS.run_one(self._entry(),
                               runner=fake_runner(returncode=3, stdout='{}'))
        self.assertEqual(out['state'], READINGS.NONZERO)
        self.assertEqual(out['exit_code'], 3)

    def test_a_runner_that_blows_up_is_unjudgeable(self):
        """⚠ **起不来 ⇒ ⇒ 不可判**（⚠ 不是「没坏」也不是「没跑」）。"""
        out = READINGS.run_one(self._entry(), runner=boom_runner)
        self.assertEqual(out['state'], READINGS.UNJUDGEABLE)
        self.assertIsNone(out['exit_code'])
        self.assertTrue(out['note'])

    def test_an_entry_without_args_is_skipped_with_a_reason(self):
        """⚠ **本次没跑 ⇒ ⇒ 原因必须写出来**（⚠ 不许折成「没发现问题」）。"""
        out = READINGS.run_one(self._entry(args=None, reason='⚠ 没有观测产物'),
                               runner=boom_runner)
        self.assertEqual(out['state'], READINGS.SKIPPED)
        self.assertEqual(out['note'], '⚠ 没有观测产物')
        self.assertIsNone(out['exit_code'])

    def test_a_clean_exit_without_a_reading_is_its_own_state(self):
        """⚠⚠⚥⚠▣ **§5.168：「退出码 0」≠「有读数」** —— ⚠ 这一条自己有自己的位置。

        ⚠ 原来这里直接落回 `READING` ⇒ ⇒ **一个什么都没吐的工具也算「有读数」**
        ⇒ ⇒ 而清单里没带 `--json` ⇒ ⇒ 每一条都会落到这里 ⇒ ⇒ **包里一行读数都没有**
        """
        out = READINGS.run_one(self._entry(),
                               runner=fake_runner(stdout='这不是 JSON'))
        self.assertEqual(out['state'], READINGS.NO_READING)
        self.assertIsNone(out['payload'])
        self.assertTrue(out['note'])

    def test_a_silent_tool_is_not_counted_as_a_reading(self):
        """⚠ **空输出也不许算「有读数」**（⚠ 那是同一个折的另一种写法）。"""
        out = READINGS.run_one(self._entry(), runner=fake_runner(stdout=''))
        self.assertEqual(out['state'], READINGS.NO_READING)

    def test_the_five_states_are_five_different_strings(self):
        states = {READINGS.READING, READINGS.NONZERO,
                  READINGS.UNJUDGEABLE, READINGS.SKIPPED, READINGS.NO_READING}
        self.assertEqual(len(states), 5)


class CountingContract(unittest.TestCase):
    """⚠ **包里的计数**（⚠ 四态各数各的）。"""

    def test_the_counts_add_up_to_the_entries(self):
        entries = [
            {'name': 'a', 'path': 'scripts/a.py', 'args': ['--json'],
             'skip_reason': None},
            {'name': 'b', 'path': 'scripts/b.py', 'args': ['--json'],
             'skip_reason': None},
            {'name': 'c', 'path': 'scripts/c.py', 'args': None,
             'skip_reason': '⚠ 没条件'},
        ]

        def runner(argv, timeout=None):
            if 'a.py' in argv[1]:
                return FakeCompleted(0, '{"a": 1}')
            return FakeCompleted(7, '{}')

        bundle = READINGS.build_bundle(entries, runner=runner)
        self.assertEqual(sum(bundle['counts'].values()), len(bundle['entries']))
        self.assertEqual(bundle['counts'][READINGS.READING], 1)
        self.assertEqual(bundle['counts'][READINGS.NONZERO], 1)
        self.assertEqual(bundle['counts'][READINGS.SKIPPED], 1)

    def test_a_missing_state_is_not_silently_dropped(self):
        """⚠ **计数不许漏**（⚠ 漏一个就少一个面）。"""
        entries = [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
                    'skip_reason': '⚠ 没条件'}]
        bundle = READINGS.build_bundle(entries, runner=boom_runner)
        self.assertEqual(len(bundle['entries']), 1)
        self.assertEqual(bundle['counts'][READINGS.SKIPPED], 1)


class ParseContract(unittest.TestCase):
    """⚠ **输出解不开**（⚠ 不许折成「空」）。"""

    def test_unparseable_output_keeps_the_text(self):
        out = READINGS.run_one(
            {'name': 'x', 'path': 'scripts/x.py', 'args': ['--json'],
             'skip_reason': None},
            runner=fake_runner(stdout='这不是 JSON'))
        self.assertIsNone(out['payload'])
        self.assertIn('这不是 JSON', out['text'])

    def test_empty_output_is_not_a_payload(self):
        self.assertIsNone(READINGS._parse_json(''))
        self.assertIsNone(READINGS._parse_json('   '))
        self.assertIsNone(READINGS._parse_json(None))

    def test_a_json_payload_is_parsed(self):
        self.assertEqual(READINGS._parse_json('{"x": [1, 2]}'), {'x': [1, 2]})


class FilterContract(unittest.TestCase):
    """⚠ **`--only` 过滤**（⚠ 挑一个跑）。"""

    def test_only_keeps_just_the_named_ones(self):
        entries = READINGS.registry_entries(only=['runtime_snapshot_audit'])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]['name'], 'runtime_snapshot_audit')

    def test_an_unknown_name_yields_nothing(self):
        self.assertEqual(READINGS.registry_entries(only=['no-such-audit']), [])

    def test_without_only_everything_is_kept(self):
        self.assertEqual(len(READINGS.registry_entries()),
                         len(READINGS.AUDIT_REGISTRY))


class ExitCodeContract(unittest.TestCase):
    """⚠ **退出码只说「工具本身跑没跑起来」**（⚠ 不承载红不红）。"""

    def test_list_mode_prints_the_names_and_returns_zero(self):
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            # ⚠⚠⚥ **⚠ 显式声明「不许写」**（⚠ §5.170）
            # ⇒ ⇒ ⚠ **不许靠「早退侥幸」**（⚠ 一旦 `--list` 变了 ⇒ ⇒ 就会写真机目录）
            code = READINGS.main(['--list', '--no-write'])
        self.assertEqual(code, 0)
        self.assertIn('runtime_snapshot_audit', buf.getvalue())

    def test_an_unmatched_only_returns_a_usage_code(self):
        import contextlib
        import io
        import tempfile
        buf = io.StringIO()
        # ⚠⚠⚥⚠▣ **⚠ §5.170：这一句曾经是【真包目录被污染】的源头** ——
        # ⚠ **原来它不带 `--no-write`、也不带 `--out`** ⇒ ⇒ 平时靠「早退」侥幸没写
        # ⇒ ⇒ ⚠ **而 `--only` 一旦失效（⚠ 变异跑正是这么干的）⇒ ⇒ 35 条体检全跑**
        # ⇒ ⇒ **整包写进真机的状态目录** ⇒ ⇒ **回执的比较对象被污染**
        # ⇒ ⇒ ⚠ **修法：显式声明「不许写」＋ 把落点指向临时目录**
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stderr(buf):
                code = READINGS.main(['--only', 'no-such-audit',
                                      '--no-write', '--out', tmp])
        self.assertEqual(code, 2)
        self.assertTrue(buf.getvalue())


class BundleShapeContract(unittest.TestCase):
    """⚠ **包的形状**（⚠ 读数必须能被别人读）。"""

    def test_the_bundle_carries_provenance(self):
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        self.assertIn('provenance', bundle)
        self.assertIn('machine_node', bundle['provenance'])
        self.assertIn('counts', bundle)
        self.assertIn('entries', bundle)

    def test_the_bundle_is_json_serialisable(self):
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': ['--json'],
              'skip_reason': None}], runner=fake_runner())
        text = json.dumps(bundle, ensure_ascii=False, sort_keys=True)
        self.assertEqual(json.loads(text)['counts'], bundle['counts'])

    def test_the_render_names_every_state(self):
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        text = READINGS.render(bundle)
        self.assertIn('a', text)
        self.assertIn(READINGS.SKIPPED, text)


class CodeIdentityContract(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.175：读数包要带上【代码身份】** ——

    ⚠⚠⚥ **⚠ 它是【身份面】，不是【出处面】**（⚠ 两面不许折）：
    ⚠ `provenance()` 说的是「哪台机 · 哪个解释器 · 哪个时刻」
    ⇒ ⇒ **从来不说「哪一份代码」**⇒ ⇒ 而 cron 那条读的是【工作树】
    ⇒ ⇒ ⇒ 同一份包对应哪一提交，**包本身判不出来**（⚠ 那就是 `#133` 那个洞）
    """

    def test_the_bundle_carries_code_identity(self):
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        self.assertIn('code_identity', bundle)
        for key in ('git_head', 'git_dirty', 'code_state'):
            self.assertIn(key, bundle['code_identity'])

    def test_the_code_identity_defaults_to_unknown(self):
        """⚠⚠⚥ **⚠ 没带身份 ⇒ ⇒ 是【不可判】，不是「没变」**（⚠ §5.173 的第六态口径）。"""
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        self.assertEqual(bundle['code_identity']['code_state'], 'UNKNOWN')
        self.assertIsNone(bundle['code_identity']['git_head'])

    def test_the_code_identity_is_not_inside_provenance(self):
        """⚠⚠⚥⚠§ **⚠ 它【不许进 `provenance()`】** ——

        ⚠ **理由**：⚠ `provenance()` 的字段会被回执逐条比对（⚠ §5.173）
        ⇒ ⇒ 而 `git_head` / `git_dirty` **既不是「钟走了」、也不是「换解释器了」**
        ⇒ ⇒ ⇒ 放进去会变成**假变化**（⚠ 那正是 §5.173 抓到的那个病）
        ⇒ ⇒ ⇒ **所以它是包顶层的独立一块**（⚠ 与 `tree_root` 同级）
        """
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        for key in ('git_head', 'git_dirty', 'code_state'):
            self.assertNotIn(key, bundle['provenance'],
                             '⚠⚠ `git_head` / `git_dirty` 进了 `provenance()` ⇒ ⇒ '
                             '回执会把它算成【真变化】（⚠ 那是假变化）')

    def test_the_render_names_the_code_state(self):
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        text = READINGS.render(bundle)
        self.assertIn('代码身份', text)
        self.assertIn('UNKNOWN', text)


class RetentionContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **留存策略**（⚠ §5.169）—— ⚠ **每天落一份 ⇒ ⇒ 不封顶 ⇒ ⇒ 包会一天比一天大**。"""

    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _seed(self, count):
        for i in range(count):
            (self.dir / ('readings-2026%02d%02dT010000Z.json'
                         % (i // 28 + 1, i % 28 + 1))).write_text('{}', encoding='utf-8')

    def test_the_keep_count_is_declared(self):
        """⚠ **留存份数必须是声明的**（⚠ 不是一个藏在代码里的数）。"""
        self.assertIsInstance(READINGS.DEFAULT_KEEP_DAYS, int)
        self.assertGreaterEqual(READINGS.DEFAULT_KEEP_DAYS, 2)

    def test_the_oldest_are_pruned(self):
        """⚠ **剪的是最旧的**（⚠ 按文件名排 ⇒ ⇒ 时刻戳是字典序可排的）。"""
        self._seed(20)
        info = READINGS.prune_bundles(str(self.dir), keep=5,
                                       incoming_name='readings-20261231T010000Z.json')
        self.assertEqual(len(info['pruned']), 16)
        remaining = sorted(p.name for p in self.dir.glob('readings-*.json'))
        self.assertEqual(len(remaining), 4)
        # ⚠ 种子是 20260101 … 20260120（⚠ 20 份）⇒ ⇒ 留最新的 4 份 ⇒ ⇒ 最旧那份是 0117
        self.assertEqual(remaining[0], 'readings-20260117T010000Z.json')
        self.assertEqual(remaining[-1], 'readings-20260120T010000Z.json')

    def test_the_total_never_exceeds_the_keep_count(self):
        """⚠⚠⚥ **总数不许超过 `keep`**（⚠ 新来的那份要占一个位置）。"""
        self._seed(20)
        info = READINGS.prune_bundles(str(self.dir), keep=14,
                                       incoming_name='readings-20261231T010000Z.json')
        self.assertEqual(len(info['pruned']), 7)
        self.assertEqual(info['kept'], 14)

    def test_latest_json_is_never_pruned(self):
        """⚠⚠⚥⚠▣ **`latest.json` 绝不许被剪**（⚠ 那是最新的那一份的另一个名字）。"""
        self._seed(20)
        (self.dir / 'latest.json').write_text('{}', encoding='utf-8')
        READINGS.prune_bundles(str(self.dir), keep=5,
                               incoming_name='readings-20261231T010000Z.json')
        self.assertTrue((self.dir / 'latest.json').is_file())

    def test_only_the_readings_pattern_is_touched(self):
        """⚠⚠⚥ **只剪 `readings-*.json`**（⚠ 别的任何东西都不许碰）。"""
        self._seed(20)
        other = self.dir / 'notes.txt'
        other.write_text('x', encoding='utf-8')
        READINGS.prune_bundles(str(self.dir), keep=5,
                               incoming_name='readings-20261231T010000Z.json')
        self.assertTrue(other.is_file())

    def test_a_missing_directory_prunes_nothing_and_creates_nothing(self):
        """⚠ **目录不存在 ⇒ ⇒ 剪 0 个**（⚠ 不许凭空造目录）。"""
        missing = self.dir / 'nope'
        info = READINGS.prune_bundles(str(missing), keep=5)
        self.assertEqual(info['pruned'], [])
        self.assertFalse(missing.exists())

    def test_the_bundle_carries_the_retention_receipt(self):
        """⚠⚠⚥ **剪了什么必须写进包**（⚠ 不许静默删）。"""
        self._seed(20)
        pruned = READINGS.prune_bundles(str(self.dir), keep=14,
                                        incoming_name='readings-20261231T010000Z.json')
        receipt = READINGS.retention_receipt(pruned, 14)
        self.assertEqual(receipt['pruned_count'], 7)
        self.assertEqual(receipt['remaining'], 14)
        self.assertEqual(len(receipt['pruned']), 7)
        bundle = READINGS.build_bundle(
            [{'name': 'a', 'path': 'scripts/a.py', 'args': None,
              'skip_reason': '⚠ x'}], runner=boom_runner)
        bundle['retention'] = receipt
        self.assertIn('留存', READINGS.render(bundle))

    def test_the_retention_receipt_reports_what_was_pruned(self):
        """⚠⚠⚥⚠▣ **剪掉的【文件名】要进回执**（⚠ 只给一个数不够 ⇒ ⇒ 剪错了查不出来）。"""
        self._seed(20)
        pruned = READINGS.prune_bundles(str(self.dir), keep=5,
                                        incoming_name='readings-20261231T010000Z.json')
        receipt = READINGS.retention_receipt(pruned, 5)
        self.assertTrue(receipt['pruned'])
        self.assertTrue(all(name.startswith('readings-') for name in receipt['pruned']))


class ReceiptWiringContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **回执要真的进包**（⚠ §5.169）—— ⇒ ⇒ **「有读数、没回执」那一半**。

    ⚠ **回执是【包级字段】、不是清单里的一条** ⇒ ⇒ **⇒ 「回执不与自己比」**
    """

    def test_the_receipt_is_computed_from_the_two_latest_bundles(self):
        """⚠ **回执读的是那两本包**（⚠ 旧 ＋ 新 ⇒ ⇒ 逐条比）。"""
        import tempfile
        tmp = tempfile.mkdtemp()
        for name, entries in (
                ('readings-20261101T010000Z.json',
                 [{'name': 'a', 'state': 'READING', 'payload': {'v': 1}}]),
                ('readings-20261102T010000Z.json',
                 [{'name': 'a', 'state': 'READING', 'payload': {'v': 2}}])):
            path = Path(tmp) / name
            # ⚠⚠⚥ **⚠ §5.170：包要带身份**（⚠ 不然回执判不了【可比】⇒ ⇒ 报「不可比」）
            path.write_text(json.dumps({
                'generated_at': name,
                'tree_root': '/fake/tree',
                'provenance': {'machine_id': 'Fake-machine'},
                'entries': entries,
            }), encoding='utf-8')
        receipt = READINGS.run_receipt(tmp)
        self.assertIsNotNone(receipt)
        self.assertEqual(receipt['state'], 'COMPARED')
        self.assertEqual(receipt['summary']['payload_changed'], 1)

    def test_the_main_wires_the_receipt_into_the_bundle(self):
        """⚠⚠⚥ **形状判据**（⚠ AST · ⚠ 不写死消息字面量）——
        ⚠ **回执这一步不许被悄悄拆掉** ⇒ ⇒ **⇒ 「有读数、没回执」就回来了**
        """
        import ast
        tree = ast.parse((ROOT / 'scripts' / 'daily_readings.py')
                         .read_text(encoding='utf-8'))
        main_fn = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == 'main':
                main_fn = node
        self.assertIsNotNone(main_fn)
        called = {n.func.id for n in ast.walk(main_fn)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertIn('run_receipt', called)
        assigned = set()
        for node in ast.walk(main_fn):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if (isinstance(target, ast.Subscript)
                            and isinstance(target.value, ast.Name)
                            and target.value.id == 'bundle'):
                        key = target.slice
                        if isinstance(key, ast.Constant):
                            assigned.add(key.value)
        self.assertIn('receipt', assigned)
        self.assertIn('retention', assigned)


if __name__ == '__main__':
    unittest.main()

"""治理层只读探针的合同测试（§4.9 环 II 闭合标志「通道数下降」）。

⚠ **这些测试同时是这一波的判据** —— 每一组都在钉住一个**具体的陷阱**：

  · **口径要能复现**：声明的通道数与实测逐项对
  · **兜底不算失败**：被 `try/except ImportError` 包住的
    `from datetime import UTC` **在 3.9 上是好的**
  · **锚定首格**：方案里**多行**提到「通道数」，
    只按「含通道数」找会抓到**第一处**而不是**声明处**
  · **解释器必须归位判**：`uv run` 自带解释器，不受排程 PATH 影响
  · **无扩展名的脚本**也算脚本（local-ops 的 `bin/todo-sync`）
"""
import contextlib
import io
import json
import os
import stat
import tempfile
import unittest
from unittest import mock

from scripts import channel_probe as PROBE


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       'scripts', 'channel_probe.py')

PLAN = """# 方案

## 5.26 里的验收问题表

| Y1Q4 | 六项冗余清零 + 保护量 | ❌ 没有（通道数 38 launchd + 812 bin） |
| B4 | 第 0 号 agent cell | A3 + S1 |

## 7. 度量

| 指标 | 方向 | 现在 | 来源 | 说明 |
|---|---|---|---|---|
| **通道数** | ↓ | 38 launchd + 812 bin + 9 调度器 + **2 网关** | 上轮实测 | 环 II 的闭合标志 |
| **决策通道数** | ↓ | 38 + 5 + 9 | 上轮实测 | A2 的收敛清单 |
"""

UNGUARDED = '''#!/usr/bin/env python3
from datetime import UTC, datetime
print(datetime.now(UTC))
'''

GUARDED = '''#!/usr/bin/env python3
from datetime import datetime, timezone
try:
    from datetime import UTC
except ImportError:  # cron 下 python3 可能是 3.9
    from datetime import timezone as _timezone
    UTC = _timezone.utc
print(datetime.now(UTC))
'''

PLAIN = '''#!/usr/bin/env python3
print("hello")
'''


def _write(path, content):
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(content)
    return path


def _fake_python(directory, version='Python 3.9.6', compile_rc=0):
    """造一个只回 `-V` 的假解释器 —— 让测试**不依赖本机**。"""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, 'python3')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('#!/bin/sh\n'
                     'if [ "$1" = "-V" ]; then echo "%s"; exit 0; fi\n'
                     'exit %s\n' % (version, compile_rc))
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return path


class TestDeclaredParsing(unittest.TestCase):
    """声明值要从**声明处**读，不是从第一处提到它的地方读。"""

    def test_parses_declared_channels(self):
        parsed = PROBE.parse_declared_channels(PLAN)
        self.assertEqual(parsed['declared'],
                         {'launchd': 38, 'bin': 812, '调度器': 9})

    def test_ignores_rows_that_merely_mention_channel_count(self):
        # 方案里 §5.26 那行也写了「通道数 38 launchd + 812 bin」，
        # 但它**没有**「9 调度器」⇒ 抓到它就会漏掉一个分项。
        parsed = PROBE.parse_declared_channels(PLAN)
        self.assertIn('调度器', parsed['declared'])

    def test_none_when_no_declared_row(self):
        self.assertIsNone(PROBE.parse_declared_channels('# 只有标题\n'))
        self.assertIsNone(PROBE.parse_declared_channels(None))


class TestCountChannels(unittest.TestCase):
    """每个分项按**多种口径**数一遍。"""

    def test_count_launchd_separates_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            one = os.path.join(tmp, 'one')
            two = os.path.join(tmp, 'two')
            os.makedirs(one)
            os.makedirs(two)
            _write(os.path.join(one, 'a.plist'),
                   '<key>StartCalendarInterval</key><dict/>')
            _write(os.path.join(one, 'b.plist'), '<string>x</string>')
            counts = PROBE.count_launchd([one, two, os.path.join(tmp, 'none')])
            self.assertEqual(counts[one]['total'], 2)
            self.assertEqual(counts[one]['scheduled'], 1)
            self.assertEqual(counts[two]['total'], 0)
            self.assertIsNone(counts[os.path.join(tmp, 'none')])

    def test_count_bin_multiple_calibers(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(os.path.join(tmp, 'a.py'), 'x')
            _write(os.path.join(tmp, 'b.sh'), 'x')
            _write(os.path.join(tmp, 'c.txt'), 'x')
            counts = PROBE.count_bin(tmp)
            self.assertEqual(counts['all_files'], 3)
            self.assertEqual(counts['scripts'], 2)
            self.assertEqual(counts['py'], 1)
            self.assertEqual(counts['sh'], 1)

    def test_count_bin_none_when_missing(self):
        counts = PROBE.count_bin('/definitely/not/here')
        self.assertIsNone(counts['all_files'])
        self.assertIsNone(counts['scripts'])

    def test_crontab_entries_parsed(self):
        text = ('# 0 1 * * * cd /x && python3 commented.py\n'
                '*/5 * * * * cd /x && python3 a.py >> /tmp/a.log 2>&1\n'
                '\n'
                '0 3 * * * cd /y && make thing\n')
        entries = PROBE.parse_crontab_entries(text)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]['schedule'], '*/5 * * * *')


class TestInterpreterResolution(unittest.TestCase):
    """排程里的 PATH ≠ 交互 shell 的 PATH。"""

    def test_bare_resolved_by_given_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            _fake_python(tmp)
            self.assertEqual(
                PROBE.resolve_interpreter('python3', tmp),
                os.path.join(tmp, 'python3'))

    def test_absolute_kept(self):
        self.assertEqual(PROBE.resolve_interpreter('/opt/homebrew/bin/python3',
                                                    '/nowhere'),
                         '/opt/homebrew/bin/python3')

    def test_unresolvable_returns_none(self):
        self.assertIsNone(PROBE.resolve_interpreter('python3',
                                                    '/definitely/not/here'))

    def test_python_version_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _fake_python(tmp, version='Python 3.9.6')
            self.assertEqual(PROBE.python_version(path), (3, 9))


class TestUnguardedDetection(unittest.TestCase):
    """⚠ **判据要问「有没有被兜住」**（推广规则第二十三版）。"""

    def test_unguarded_datetime_utc_detected(self):
        hits = PROBE.unguarded_datetime_utc(UNGUARDED)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['requires'], (3, 11))

    def test_guarded_datetime_utc_not_flagged(self):
        # 被 try/except ImportError 包住 ⇒ 在 3.9 上是**好的**
        self.assertEqual(PROBE.unguarded_datetime_utc(GUARDED), [])

    def test_plain_script_no_hits(self):
        self.assertEqual(PROBE.unguarded_datetime_utc(PLAIN), [])

    def test_syntax_error_returns_empty(self):
        self.assertEqual(PROBE.unguarded_datetime_utc('def (:\n'), [])

    def test_none_text_returns_empty(self):
        self.assertEqual(PROBE.unguarded_datetime_utc(None), [])


class TestScriptCandidates(unittest.TestCase):
    """无扩展名的脚本**也算**脚本。"""

    def test_extensionless_script_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = _write(os.path.join(tmp, 'todo-sync'), '#!/bin/sh\n')
            candidates = PROBE.script_candidates(
                '/opt/homebrew/bin/python3 %s >> /tmp/x.log 2>&1' % target, tmp)
            self.assertTrue(any(os.path.exists(item) for item in candidates))

    def test_py_script_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = _write(os.path.join(tmp, 'a.py'), 'x')
            candidates = PROBE.script_candidates('python3 %s' % target, tmp)
            self.assertIn(target, candidates)


class TestHomeExpansion(unittest.TestCase):
    """⚠⚠⚥⚠⚣ **§5.108 的实测：一处【假红】** —— `$HOME` 没被展开。

    ⚠ **实测（mini · 2026-10-26）**：3 条 kems-v3 的 cron 条目写成
    ⚠ **`$HOME/Workspace/.../kems-pipe-accept.py`** ⇒ ⇒ **脚本全都在**
    ⇒ ⇒ ⚠ **但 `os.path.expanduser()` 只认【开头的 `~】】⇒ 探针判「脚本找不到」**
    ⇒ ⇒ ⚠ **⇒ 把 `channel.statically_dead_entries` 从声明的 0 报成实测 3**
    ⇒ ⇒ ⚠⚠⚥ **假红比假绿更危险** —— ⚠ **它会把一条【本来就对】的声明刷成假读数**
    ⇒ ⇒ ⚠ **而「按机器刷声明」是带偏移的写操作** ⇒ ⇒ **刷上去就回不来了**。
    """

    def test_expand_home_expands_dollar_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {'HOME': tmp}):
                self.assertEqual(PROBE.expand_home('$HOME/a/b.py'),
                                 os.path.join(tmp, 'a/b.py'))

    def test_expand_home_expands_braced_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {'HOME': tmp}):
                self.assertEqual(PROBE.expand_home('${HOME}/a.py'),
                                 os.path.join(tmp, 'a.py'))

    def test_expand_home_keeps_plain_absolute_path(self):
        self.assertEqual(PROBE.expand_home('/etc/hosts'), '/etc/hosts')

    def test_dollar_home_script_is_resolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), GUARDED)
            with mock.patch.dict(os.environ, {'HOME': tmp}):
                candidates = PROBE.script_candidates(
                    '/usr/bin/python3 $HOME/a.py >> /tmp/x.log 2>&1', tmp)
            self.assertIn(script, candidates)

    def test_cron_entry_with_dollar_home_is_not_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(os.path.join(tmp, 'a.py'), GUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.15.0')
            with mock.patch.dict(os.environ, {'HOME': tmp}):
                result = PROBE.audit_cron_entry(
                    {'schedule': '0 3 * * *',
                     'command': '/usr/bin/python3 $HOME/a.py'}, tmp,
                    cron_path=bindir)
            self.assertNotEqual(
                result['verdict'], 'SCRIPT_MISSING',
                '⚠⚠⚥ **脚本明明在，却判「找不到」⇒ 假红**')


class TestSelfProvidedInterpreter(unittest.TestCase):
    """`uv run` 自带解释器 ⇒ 不受排程 PATH 影响。"""

    def test_uv_run_detected(self):
        self.assertTrue(PROBE.self_provided_interpreter(
            'cd /x && uv run --directory projects/omo python -m omo.cli signals'))

    def test_normal_command_not_uv(self):
        self.assertFalse(PROBE.self_provided_interpreter(
            'cd /x && python3 bin/a.py'))


class TestAuditCronEntry(unittest.TestCase):
    """一条 cron 条目到底能不能真跑。"""

    def _entry(self, command):
        return {'schedule': '0 3 * * *', 'command': command}

    def test_interpreter_too_old_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.9.6')
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && python3 %s' % (tmp, script)), tmp,
                cron_path=bindir)
            self.assertEqual(result['verdict'], 'INTERPRETER_TOO_OLD')
            self.assertEqual(result['requires']['minor'], 11)
            self.assertIn('3.9', result['reason'])

    def test_guarded_script_is_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), GUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.9.6')
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && python3 %s' % (tmp, script)), tmp,
                cron_path=bindir)
            self.assertEqual(result['verdict'], 'OK')

    def test_new_interpreter_is_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.15.0')
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && python3 %s' % (tmp, script)), tmp,
                cron_path=bindir)
            self.assertEqual(result['verdict'], 'OK')

    def test_uv_run_not_judged_by_system_python(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.9.6')
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && uv run --directory %s python %s'
                            % (tmp, tmp, script)), tmp, cron_path=bindir)
            self.assertEqual(result['verdict'], 'SELF_PROVIDED_INTERPRETER')

    def test_missing_script_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir)
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && python3 %s/nope.py' % (tmp, tmp)), tmp,
                cron_path=bindir)
            self.assertEqual(result['verdict'], 'SCRIPT_MISSING')

    def test_not_a_python_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = PROBE.audit_cron_entry(
                self._entry('cd %s && make hygiene' % tmp), tmp)
            self.assertEqual(result['verdict'], 'NOT_A_PYTHON_JOB')


class TestCompileCheck(unittest.TestCase):
    """「只编译不执行」能抓出**语法版本**不够（datetime.UTC 是运行期错，抓不到）。"""

    def test_syntax_too_old_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            # match 语句是 3.10+ 语法 ⇒ 在 3.9 上**编译都过不了**
            script = _write(os.path.join(tmp, 'a.py'),
                            'def f(x):\n    match x:\n        case 1:\n'
                            '            return True\n    return False\n')
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.9.6', compile_rc=1)
            result = PROBE.audit_cron_entry(
                {'schedule': '0 3 * * *',
                 'command': 'cd %s && python3 %s' % (tmp, script)}, tmp,
                cron_path=bindir)
            self.assertEqual(result['verdict'], 'SYNTAX_TOO_OLD')


class TestReachabilityTotals(unittest.TestCase):
    """「静态不可达」的**计数**必须是真的。"""

    def test_dead_entries_counted(self):
        """⚠⚠⚠ **§5.52：这条断言原来依赖「这台机器的 `/usr/bin/python3` 是什么版本」** ——
        macOS 是 **3.9.6**（⇒ 恰好判「太老」⇒ 绿）· Ubuntu 是 **3.12**（⇒ 不判 ⇒ 红）
        ⇒ ⇒ **它从来没进过 CI，所以没人发现它其实是在测机器**。
        ⇒ ⇒ **显式注入** cron 的搜索路径（指向那个假解释器）⇒ 测的才是行为本身。
        """
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir, version='Python 3.9.6')
            crontab = ('0 3 * * * cd %s && python3 %s\n'
                       '0 4 * * * cd %s && make thing\n' % (tmp, script, tmp))
            launchd_dir = os.path.join(tmp, 'LaunchAgents')
            os.makedirs(launchd_dir, exist_ok=True)
            reach = PROBE.audit_reachability(tmp, crontab, launchd_dir,
                                             cron_path=bindir)
            self.assertEqual(reach['entry_count'], 2)
            self.assertEqual(reach['statically_dead_count'], 1)
            self.assertEqual(reach['alive_by_reachability'], 1)
            self.assertEqual(reach['verdict_counts']['INTERPRETER_TOO_OLD'], 1)
            # ⚠⚠ **这一条才是「注入真的生效了」的判据** ——
            # 只断言计数的话，在 macOS 上**照样绿**（因为 `/usr/bin/python3`
            # 恰好是 3.9.6）⇒ **变异打不中** ⇒ 必须钉住「解析到的是注入的那个」。
            self.assertEqual(reach['entries'][0]['interpreter'],
                             os.path.join(bindir, 'python3'))

    def test_reachability_path_is_injectable(self):
        """⚠⚠ **判据不许依赖本机 `/usr/bin/python3` 的版本** ⇒ 两个路径都能注入。"""
        import inspect
        params = inspect.signature(PROBE.audit_reachability).parameters
        self.assertIn('cron_path', params)
        self.assertIn('launchd_path', params)


class TestAuditLaunchdJob(unittest.TestCase):
    """LaunchAgent 侧：已装的都用绝对路径 ⇒ 应当干净。"""

    def test_absolute_interpreter_is_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            interp = _fake_python(os.path.join(tmp, 'bin'), version='Python 3.15.0')
            job = {'name': 'x.plist', 'args': [interp, script],
                   'has_schedule': True, 'env_path': None}
            result = PROBE.audit_launchd_job(job, tmp)
            self.assertEqual(result['verdict'], 'OK')

    def test_launchd_too_old_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = _write(os.path.join(tmp, 'a.py'), UNGUARDED)
            interp = _fake_python(os.path.join(tmp, 'bin'), version='Python 3.9.6')
            job = {'name': 'x.plist', 'args': [interp, script],
                   'has_schedule': True, 'env_path': None}
            result = PROBE.audit_launchd_job(job, tmp)
            self.assertEqual(result['verdict'], 'INTERPRETER_TOO_OLD')


class TestReconcile(unittest.TestCase):
    """声明 vs 实测 —— 判「这个闭合标志能不能被客观验证」。"""

    def _measured(self, bin_all=2003, cron=35, launchd_scheduled=25):
        return {
            'launchd': {'/u': {'total': 38, 'scheduled': launchd_scheduled}},
            'launchd_user_key': '/u',
            'launchd_user_total': 38,
            'launchd_system_total': 14,
            'bin': {'all_files': bin_all, 'scripts': 924, 'py': 857, 'sh': 67,
                    'executable': 610, 'executable_scripts': 569},
        }

    def _reach(self, cron=35, launchd_scheduled=25):
        return {'cron_entries': cron, 'launchd_scheduled': launchd_scheduled}

    def test_not_reproducible_when_bin_mismatch(self):
        declared = {'declared': {'launchd': 38, 'bin': 812, '调度器': 9},
                    'raw': '38 launchd + 812 bin + 9 调度器'}
        result = PROBE.reconcile_criterion(declared, self._measured(), self._reach())
        self.assertEqual(result['verdict'], 'NOT_REPRODUCIBLE')
        items = {item['item']: item for item in result['items']}
        self.assertTrue(items['launchd']['reproducible'])
        self.assertFalse(items['bin']['reproducible'])
        self.assertFalse(items['调度器']['reproducible'])

    def test_reproducible_when_all_match(self):
        declared = {'declared': {'launchd': 38, 'bin': 812, '调度器': 9},
                    'raw': ''}
        measured = self._measured(bin_all=812)
        reach = self._reach(cron=9, launchd_scheduled=0)
        result = PROBE.reconcile_criterion(declared, measured, reach)
        self.assertEqual(result['verdict'], 'REPRODUCIBLE')

    def test_bin_reproducible_when_matches_another_caliber(self):
        # 声明的 bin = 924（py/sh 口径）⇒ **换个口径就对上了** ⇒ 可复现
        declared = {'declared': {'launchd': 38, 'bin': 924, '调度器': 35},
                    'raw': ''}
        result = PROBE.reconcile_criterion(declared, self._measured(),
                                           self._reach())
        items = {item['item']: item for item in result['items']}
        self.assertTrue(items['bin']['reproducible'])
        self.assertTrue(items['调度器']['reproducible'])
        self.assertEqual(result['verdict'], 'REPRODUCIBLE')

    def test_missing_declared_is_unknown(self):
        result = PROBE.reconcile_criterion(None, self._measured(), self._reach())
        self.assertEqual(result['verdict'], 'UNKNOWN')
        self.assertFalse(result['readable'])


class TestReadOnlyContract(unittest.TestCase):
    """探针必须只读：不写文件、不改配置、不执行被检查的脚本。"""

    def test_running_the_probe_creates_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), PLAN)
            script = _write(os.path.join(tmp, 'a.py'), PLAIN)
            crontab = _write(os.path.join(tmp, 'crontab.txt'),
                             '0 3 * * * cd %s && python3 %s\n' % (tmp, script))
            bindir = os.path.join(tmp, 'bin')
            _fake_python(bindir)
            before = sorted(os.listdir(tmp))
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main([
                    '--mode', 'all', '--workspace', tmp, '--plan', plan,
                    '--bin-root', tmp, '--launchd-dir', tmp,
                    '--crontab-file', crontab])
            after = sorted(os.listdir(tmp))
            self.assertEqual(before, after)

    def test_source_contains_no_write_operations(self):
        with open(SCRIPT, 'r', encoding='utf-8') as handle:
            text = handle.read()
        for forbidden in ('shutil.', 'os.remove', 'os.rename', 'os.makedirs'):
            self.assertNotIn(forbidden, text,
                             '探针不得包含写操作：%s' % forbidden)
        for line in text.split('\n'):
            if 'open(' in line and "encoding='utf-8'" in line:
                self.assertIn("'r'", line,
                              '探针只能以只读模式打开文件：%s' % line.strip())

    def test_json_output_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), PLAN)
            crontab = _write(os.path.join(tmp, 'crontab.txt'), '')
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main([
                    '--mode', 'all', '--workspace', tmp, '--plan', plan,
                    '--bin-root', tmp, '--launchd-dir', tmp,
                    '--crontab-file', crontab, '--json'])
            payload = json.loads(buffer.getvalue())
            self.assertIn('inventory', payload)
            self.assertIn('reachability', payload)
            self.assertIn('criterion', payload)
            self.assertIn('meta', payload)

    def test_render_has_all_sections(self):
        report = PROBE.build_report(
            workspace='/tmp', plan_path=None, launchd_dir=None,
            bin_root=None, crontab_text='')
        text = PROBE.render(report)
        self.assertIn('通道数', text)
        self.assertIn('活通道普查', text)
        self.assertIn('口径对账', text)


if __name__ == '__main__':
    unittest.main()

# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.86：本探针接上第 14 面**（§5.85 的规矩：不新建探针 ⇒ 扩展它）
# ══════════════════════════════════════════════════════════════════════

# ⚠⚠⚥ **合成方案文档** —— ⚠ **声明区必须真的切得出来**：
# ⚠ **§0.1 区要 `### 0.1` 开头、§7 区要 `## 7.` 开头且有 `## 8.` 收尾**
# ⚠ **切不出来的区【不扫】⇒ ⇒ 声明解析不到 ⇒ ⇒ 判定会变成「不可判」而不是「漂移」**。
PLAN_WITH_CLAIM = """# 方案

### 0.1 一页底片

| 角度 | 一句话读数 | 判定 |
|---|---|---|

## 7. 度量

| 指标 | 方向 | 现在 | 来源 | 说明 | 重跑锚点 |
|---|---|---|---|---|---|
| **通道数** | ↓ | 声明 〔机检 `channel.statically_dead_entries=%d` @%s〕 | `channel_probe` | 环 II | 已接 |

## 8. 不做什么
"""


def _plan_with_declared(value):
    """⚠⚠⚥ **声明里的机器身份必须用【本机节点】**（推广规则第二百四十四版）——
    ⚠ **写死 `@Mac-mini` ⇒ mini 绿、CI 红** ⇒ ⇒ **本地全绿对机器相对无效**。"""
    import _declared_vs_measured  # noqa: F401  —— 保证 scripts/ 在 sys.path 上
    from scripts import _provenance
    return PLAN_WITH_CLAIM % (value, _provenance.machine_node())


class TestDeclaredLayer(unittest.TestCase):
    """⚠⚠⚥⚠▣⚠▣ **§5.86：本探针接第 14 面**。

    ⚠⚠⚥ **为什么这一层在「治理层探针」上** —— §7「通道数」那行原先写的是
    **趋势读数**（launchd / bin / 调度器各多少）⇒ ⇒ **那是天变的** ⇒ ⇒ **接不上机检**。
    ⇒ ⇒ ✅ **口径定死成一条【本该恒为 0】的不变量**：
    **排程里不许有静态不可达的条目**（⚠ **一条每 5 分钟崩一次的 cron，
    在「通道数」里算一个，却一次都没成功过**）。
    """

    def test_the_whitelist_claims_exactly_one_contract(self):
        """⚠⚠⚥ **白名单是安全边界**（推广规则第二百一十九版）⇒ ⇒
        ⚠ **它只许有一条**，⚠ **且必须指向真的那个字段**。"""
        wm = getattr(PROBE, 'DECLARED_METRICS', None)
        self.assertIsInstance(wm, dict, '⚠ **本探针没有白名单** ⇒ ⇒ '
                                        '**§7 的声明没人认领**')
        self.assertEqual(list(wm.keys()), ['channel.statically_dead_entries'],
                         '⚠ **白名单里有多余的路径** ⇒ ⇒ '
                         '**文档可以指挥探针去读任意东西**')
        self.assertEqual(wm['channel.statically_dead_entries'],
                         ('reachability', 'statically_dead_count'),
                         '⚠ **白名单指向的键路径不对** ⇒ ⇒ **声明核的是另一格**')

    def test_the_reading_is_taken_from_the_reachability_section(self):
        """⚠⚠⚥ **读数必须真的从【自己那一段】里取**（规则第二百三十四版）。"""
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), _plan_with_declared(0))
            out = PROBE.declared_section(
                {'reachability': {'statically_dead_count': 0}}, plan)
        readings = out.get('readings') or {}
        self.assertEqual(readings.get('channel.statically_dead_entries'), 0,
                         '⚠ **读数段没递下去** ⇒ ⇒ **声明核不到东西**')

    def test_the_probe_calls_the_shared_implementation(self):
        """⚠⚠⚥ **判定必须走【共享实现】**（推广规则第二百一十版）⇒ ⇒
        ⚠ **本探针不许自己留一份**。

        ⚠⚠⚥ **注意模块身份**：探针是 `import _declared_vs_measured as _dvm`
        （顶层名）⇒ ⇒ ⚠ **测试也必须 import 同一个顶层名**，
        ⚠ **否则 monkeypatch 的是另一个模块对象 ⇒ 判据变成假的**。
        """
        import _declared_vs_measured as DVM
        sentinel = {'verdict': 'MUTATED_BY_SHARED_IMPL', 'checks': [],
                    'other_machine': [], 'not_mine': [],
                    'machine_relative': [], 'detail': 'MUTATED', 'state': 'READ'}
        original = DVM.declared_vs_measured
        try:
            DVM.declared_vs_measured = lambda *a, **kw: sentinel
            out = PROBE.declared_section({}, None)
        finally:
            DVM.declared_vs_measured = original
        self.assertIs(out, sentinel,
                      '⚠ **本探针的判定没走共享实现** ⇒ ⇒ **它自己留了一份**')

    def test_the_report_carries_the_declared_section(self):
        """⚠⚠⚥ **接线点**（推广规则第二百零三版：判据打在「调用方 → 被调方」接线上）。"""
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), _plan_with_declared(0))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = PROBE.main(['--mode', 'reachability', '--plan', plan,
                                 '--json'])
            self.assertEqual(rc, 0)
            out = json.loads(buf.getvalue())
        self.assertIn('declared_vs_measured', out,
                      '⚠ **报告里没有第 14 面** ⇒ ⇒ **§7 的声明没人核**')
        self.assertIn('channel.statically_dead_entries',
                      (out.get('declared_vs_measured') or {}).get('readings') or {},
                      '⚠ **第 14 面里没有本探针的读数**')

    def test_the_probe_reuses_the_existing_plan_argument(self):
        """⚠⚠⚥ **不另开 `--plan-doc`** —— ⚠ **两个参数指向两份文档就是一处分叉**。

        ⚠ **本探针本来就在读方案文档**（§4.9 的「声明的通道数」）⇒ ⇒
        ⚠ **复用同一个 `--plan` 才是零新增读取**。
        """
        with open(SCRIPT, encoding='utf-8') as handle:
            source = handle.read()
        self.assertNotIn("add_argument('--plan-doc'", source,
                         '⚠ **本探针另开了一个 `--plan-doc`** ⇒ ⇒ '
                         '**两个参数可以指向两份文档 ⇒ 口径会分叉**')
        self.assertIn("add_argument('--plan'", source,
                      '⚠ **本探针不再读 `--plan`** ⇒ ⇒ **复用没了**')

    def test_the_declared_drift_never_changes_the_exit_code(self):
        """⚠⚠⚥ **声明漂移只进报告层，不进退出码**（§5.85 决定 ③）———
        ⚠ **CI 上的读数必然与本机不同 ⇒ 进退出码就是恒红**。"""
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), _plan_with_declared(4242))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = PROBE.main(['--mode', 'reachability', '--plan', plan,
                                 '--json'])
            out = json.loads(buf.getvalue())
        self.assertEqual(rc, 0, '⚠ **声明漂移改了退出码** ⇒ ⇒ **CI 会恒红**')
        dm = out.get('declared_vs_measured') or {}
        self.assertEqual(dm.get('verdict'), 'DRIFTED',
                         '⚠ **声明漂移连报告层都没说** ⇒ ⇒ **没人知道它腐了**')

    def test_the_report_uses_the_shared_renderer(self):
        """⚠⚠⚥⚠⚥ **「渲染」也必须是一份字节**（推广规则第二百三十八版）⇒ ⇒
        ⚠ **本探针不许自己写一份渲染**。"""
        import _declared_vs_measured as DVM
        with tempfile.TemporaryDirectory() as tmp:
            plan = _write(os.path.join(tmp, 'plan.md'), _plan_with_declared(0))
            data = {'reachability': {'statically_dead_count': 0}}
            report = dict(data)
            report['declared_vs_measured'] = PROBE.declared_section(data, plan)
            text = PROBE.render(report)
        self.assertIn('方案声明 vs 本机读数', text,
                      '⚠ **报告里没有第 14 面的那一段**')
        shared = DVM.render_declared_section(
            report['declared_vs_measured'])
        for line in shared:
            if line.strip():
                self.assertIn(line.strip(), text,
                              '⚠ **共享渲染的那一行不在报告里** ⇒ ⇒ '
                              '**本探针自己写了一份渲染**')

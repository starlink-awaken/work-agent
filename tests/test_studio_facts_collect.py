"""**两台 studio 的只读事实采集器** 的合同测试（hermetic）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假的远端输出 ＋ 假的 runner**
⇒ ⇒ ⚠ **不连任何机器** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥⚠▣ **⚠ 这条测试要钉住的是【四态纪律】与【凭据边界】** ——
⚠ ① ⚠ **不可达 ≠ 不存在**（⚠ 连不上 ⇒ ⇒ **不许折成「它没有这些服务」**）
⚠ ② ⚠ **读不到 ≠ 坏了**（⚠ 输出为空 ⇒ ⇒ **不可判**）
⚠ ③ ⚠ **读到 ≠ 生效**（⚠ 端口在听 ≠ 服务能用）
⚠ ④ ⚠ **凭据只报存在性/权限/大小 ⇒ ⇒ 永不回显任何凭据值**

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条判定就红是不许的**。
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'studio_facts_collect.py'

sys.path.insert(0, str(ROOT / 'scripts'))

spec = importlib.util.spec_from_file_location('studio_facts_collect', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


#: ⚠ **一份【形状真的】远端输出**（⚠ 标签 ＋ 块 ＋ 原始行）
SAMPLE_OUTPUT = '\n'.join([
    '@@HOSTNAME@@studio-01',
    '@@OS@@27.0.1',
    '@@MODEL@@Mac17,14',
    '@@MEM@@68719476736',
    '@@UPTIME@@1794006127',
    '@@IOUUID@@7A3A3F59-17DA-5746-9094-56107F662243',
    '@@TS@@192.168.77.103 100.74.244.58',
    '@@LAUNCHD_COUNT@@527',
    '@@LAUNCHD_THIRD_PARTY@@',
    'com.user.mihomo.plist',
    '@@LISTEN@@',
    '*.8000',
    '127.0.0.1.3437',
    '100.74.244.58.3425',
    '@@PLISTS@@',
    'com.user.mihomo.plist',
    '@@CRON@@',
    '*/5 * * * * /usr/bin/true',
    '@@REPOS@@',
    '@@REPO@@dotfiles|7416b7e2|0',
    '@@REPO@@Project/work-agent|8d3daa12|4',
    '@@REPO@@Project/fleet-ops|ABSENT|0',
    '@@SECRET_FILES@@',
    '@@SECRET@@.omlx/admin_api_key|present|-rw-------|55',
    '@@SECRET@@.config/mihomo/config.yaml|absent|-|-',
    '@@SUPERVISOR@@',
    '@@SUP_BOOT_ISO@@2026-11-06 07:02:11',
    '@@SUP_DAEMON@@running|1|(never exited)|14116',
    '@@SUP_TRACE@@INFO:     Application startup complete.',
    '@@SUP_SENTINEL_TRACE@@[2026-11-08 20:24:01] Starting oMLX on 0.0.0.0:8000...',
    '@@SUP_SENTINEL_LOG@@present|118|2026-11-10 06:31:01] port8000=LISTEN occupant=python3.1 real=omlx-server pid=14116 verdict=OK',
    '@@SUP_AFTER_BOOT@@1',
    '@@DONE@@',
])


def _fake_runner(payload_text=SAMPLE_OUTPUT, status='OK', ran=True):
    """⚠ **假的 SSH 出口**（⚠ 只回放夹具 ⇒ ⇒ 不碰网络）。"""
    def runner(argv, input=None, timeout=None):
        return {'status': status, 'stdout': payload_text, 'stderr': '',
                'returncode': 0 if status == 'OK' else None, 'ran': ran}
    return runner


class ParseShapeContract(unittest.TestCase):
    """⚠ **解析面** —— ⚠ 标签驱动、⚠ 不靠行序。"""

    def test_identity_fields_are_parsed(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        self.assertEqual(facts['identity']['hostname'], 'studio-01')
        self.assertEqual(facts['identity']['io_platform_uuid'],
                         '7A3A3F59-17DA-5746-9094-56107F662243')
        self.assertEqual(facts['identity']['model'], 'Mac17,14')
        self.assertEqual(facts['identity']['boot_time'], '1794006127')

    def test_addresses_are_split(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        self.assertEqual(facts['identity']['addresses'],
                         ['192.168.77.103', '100.74.244.58'])

    def test_listening_ports_are_sorted_and_bound(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        ports = [item['port'] for item in facts['listening']]
        self.assertEqual(ports, [3425, 3437, 8000])
        binds = {item['port']: item['bind'] for item in facts['listening']}
        self.assertEqual(binds[8000], '*')
        self.assertEqual(binds[3437], '127.0.0.1')

    def test_blocks_are_parsed_by_tag_not_by_line_order(self):
        """⚠⚠⚥ **⚠ 块的位置变了也照样解析得对**（⚠ 远端输出顺序不该是契约）。"""
        lines = SAMPLE_OUTPUT.splitlines()
        # ⚠ **把 LISTEN 块整段挪到 PLISTS 块前面**（⚠ 块内仍是「标签在前、行在后」）
        moved = (lines[:lines.index('@@LISTEN@@')] + lines[lines.index('@@PLISTS@@'):]
                 + lines[lines.index('@@LISTEN@@'):lines.index('@@PLISTS@@')])
        a = mod.parse_host_output(SAMPLE_OUTPUT)
        b = mod.parse_host_output('\n'.join(moved))
        self.assertEqual(a['listening'], b['listening'])
        self.assertEqual(a['crontab'], b['crontab'])
        self.assertEqual(a['repos'], b['repos'])
        self.assertEqual(a['credential_files'], b['credential_files'])
        self.assertEqual(a['launchd']['plist_names'], b['launchd']['plist_names'])

    def test_scalar_fields_are_keyed_by_tag_not_by_position(self):
        """⚠⚠⚥ **⚠ 标量字段按标签取**（⚠ 谁在前谁在后都一样）。"""
        lines = SAMPLE_OUTPUT.splitlines()
        scalars = [ln for ln in lines if ln.startswith('@@')
                   and not ln.startswith('@@LISTEN@@')
                   and not ln.startswith('@@PLISTS@@')
                   and not ln.startswith('@@CRON@@')
                   and not ln.startswith('@@LAUNCHD_THIRD_PARTY@@')
                   and not ln.startswith('@@REPOS@@')
                   and not ln.startswith('@@SECRET_FILES@@')]
        reversed_scalars = list(reversed(scalars))
        a = mod.parse_host_output(SAMPLE_OUTPUT)
        b = mod.parse_host_output('\n'.join(reversed_scalars))
        self.assertEqual(a['identity'], b['identity'])
        self.assertEqual(a['launchd']['total'], b['launchd']['total'])

    def test_crontab_and_plists_go_to_their_own_blocks(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        self.assertEqual(facts['crontab'], ['*/5 * * * * /usr/bin/true'])
        self.assertEqual(facts['launchd']['plist_names'], ['com.user.mihomo.plist'])

    def test_repos_are_parsed_with_head_and_dirty(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        self.assertEqual(facts['repos']['dotfiles']['head'], '7416b7e2')
        self.assertEqual(facts['repos']['Project/work-agent']['dirty'], '4')
        self.assertEqual(facts['repos']['Project/fleet-ops']['head'], 'ABSENT')

    def test_credential_files_carry_state_mode_and_size_only(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        entry = facts['credential_files']['.omlx/admin_api_key']
        self.assertEqual(set(entry.keys()), {'state', 'mode', 'size'})
        self.assertEqual(entry['state'], 'present')
        self.assertEqual(entry['mode'], '-rw-------')
        self.assertEqual(entry['size'], '55')


class ListenParsingContract(unittest.TestCase):
    """⚠ **监听地址那一列的切分**（⚠ IPv4 地址里也有点 ⇒ ⇒ 按【最后一个点】切）。"""

    def test_a_wildcard_bind_is_split(self):
        self.assertEqual(mod._parse_listen('*.8000'), ('*', 8000))

    def test_an_ipv4_bind_is_split_at_the_last_dot(self):
        self.assertEqual(mod._parse_listen('127.0.0.1.3437'), ('127.0.0.1', 3437))
        self.assertEqual(mod._parse_listen('100.74.244.58.3425'), ('100.74.244.58', 3425))

    def test_a_garbage_line_yields_none_instead_of_a_guess(self):
        self.assertIsNone(mod._parse_listen('no-port-here'))
        self.assertIsNone(mod._parse_listen(''))
        self.assertIsNone(mod._parse_listen(None))


class SupervisorTraceContract(unittest.TestCase):
    """⚠⚠⚥ **监管面【成功痕迹】**（T-A30）—— ⚠ **读到 ≠ 生效**。

    ⚠ **为什么要有这一面**：⚠ 「端口现在在听」**证明不了**「它是被监管者拉起来的」
    ⇒ ⇒ 判据必须是【监管者的成功痕迹】（daemon 作业状态 ＋ omlx 启动痕迹 ＋ 哨兵痕迹）。
    """

    def test_daemon_fields_are_parsed(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        daemon = facts['supervisor']['daemon']
        self.assertEqual(daemon['state'], 'running')
        self.assertEqual(daemon['runs'], '1')
        self.assertEqual(daemon['pid'], '14116')

    def test_traces_are_parsed(self):
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        self.assertIn('Application startup complete', facts['supervisor']['mlx_trace'])
        self.assertIn('Starting oMLX', facts['supervisor']['sentinel_trace'])
        self.assertEqual(facts['supervisor']['sentinel_log']['state'], 'present')

    def test_after_boot_is_a_tri_state_not_a_boolean(self):
        """⚠⚠⚥ **⚠ 读到 0 / 1 / 读不到 ⇒ 三态**（⚠ 读不到不许折成 False）。"""
        base = SAMPLE_OUTPUT.replace('@@SUP_AFTER_BOOT@@1', '@@SUP_AFTER_BOOT@@0')
        self.assertIs(mod.parse_host_output(base)['supervisor']['mlx_log_written_after_boot'],
                      False)
        unknown = SAMPLE_OUTPUT.replace('@@SUP_AFTER_BOOT@@1', '@@SUP_AFTER_BOOT@@')
        self.assertIsNone(
            mod.parse_host_output(unknown)['supervisor']['mlx_log_written_after_boot'])

    def test_a_missing_supervisor_block_does_not_invent_a_supervisor(self):
        """⚠⚠⚥ **⚠ 端口在听 ≠ 监管者拉起来的** ⇒ ⇒ 没有痕迹就【不许编】。"""
        stripped = '\n'.join(line for line in SAMPLE_OUTPUT.splitlines()
                             if not line.startswith('@@SUP_'))
        facts = mod.parse_host_output(stripped)
        self.assertEqual(facts['supervisor'], {})
        # ⚠ **而端口面照样读得到**（⚠ 两条面不许互相顶替）
        self.assertTrue(facts['listening'])

    def test_an_absent_daemon_is_reported_as_absent_not_as_a_reading(self):
        payload = SAMPLE_OUTPUT.replace('@@SUP_DAEMON@@running|1|(never exited)|14116',
                                        '@@SUP_DAEMON@@ABSENT|-|-|-')
        facts = mod.parse_host_output(payload)
        self.assertEqual(facts['supervisor']['daemon']['state'], 'ABSENT')

    def test_an_absent_sentinel_log_is_absent_not_empty(self):
        payload = SAMPLE_OUTPUT.replace('@@SUP_SENTINEL_LOG@@present|118|2026-11-10 06:31:01] port8000=LISTEN occupant=python3.1 real=omlx-server pid=14116 verdict=OK',
                                        '@@SUP_SENTINEL_LOG@@absent|0|-')
        facts = mod.parse_host_output(payload)
        self.assertEqual(facts['supervisor']['sentinel_log']['state'], 'absent')

    def test_an_unreachable_host_has_no_supervisor_reading(self):
        facts = mod.collect_host('studio-01', runner=_fake_runner(status='TIMEOUT'))
        self.assertEqual(facts['supervisor'], {})

    def test_the_remote_script_only_uses_read_only_facilities(self):
        """⚠⚠⚥ **⚠ 远端脚本不许有任何写动作**（⚠ 采集器改了远端 ⇒ 就不叫「只读采集」了）。

        ⚠ **按行判**（⚠ 不按子串判 —— ⚠ `netstat -an -p tcp` 里就含 `cp `，
        ⚠ `Application` 里就含 `cat` ⇒ ⇒ 子串判法会自己吓自己）。
        """
        import re
        write_pattern = re.compile(
            r'^\s*(rm|mv|cp|tee|kill|install|chmod|chown|defaults|'
            r'launchctl\s+(bootstrap|unload|load|bootout|enable|disable)|'
            r'crontab\s+(?!-l)|ditto|sync)\b')
        for line in mod.REMOTE_SCRIPT.splitlines():
            body = line.split('#', 1)[0] if line.lstrip().startswith('#') else line
            self.assertIsNone(write_pattern.match(body),
                              '远端脚本出现写动作：%s' % line.strip())
            self.assertNotIn('>>', body, '远端脚本出现追加重定向：%s' % line.strip())


class FourStateContract(unittest.TestCase):
    """⚠⚠⚥ **四态纪律** —— ⚠ **不可达 ≠ 不存在** · ⚠ **读不到 ≠ 坏了**。"""

    def test_an_empty_output_is_unreadable_not_read(self):
        facts = mod.parse_host_output('')
        self.assertEqual(facts['state'], 'UNREADABLE')
        self.assertEqual(facts['listening'], [])

    def test_a_truncated_output_says_so(self):
        truncated = '\n'.join(SAMPLE_OUTPUT.splitlines()[:-3])
        facts = mod.parse_host_output(truncated)
        self.assertNotIn('跑完了', facts['detail'])

    def test_an_unreachable_host_reports_unreachable(self):
        facts = mod.collect_host('studio-01', runner=_fake_runner(status='TIMEOUT'))
        self.assertEqual(facts['state'], 'UNREACHABLE')
        self.assertEqual(facts['listening'], [])
        self.assertEqual(facts['identity'], {})

    def test_a_process_that_never_ran_is_not_a_reading(self):
        facts = mod.collect_host('studio-01', runner=_fake_runner(ran=False))
        self.assertEqual(facts['state'], 'UNREACHABLE')

    def test_a_reachable_host_reads(self):
        facts = mod.collect_host('studio-01', runner=_fake_runner())
        self.assertEqual(facts['state'], 'READ')
        self.assertEqual(facts['identity']['hostname'], 'studio-01')

    def test_one_unreachable_host_does_not_erase_the_other(self):
        """⚠⚠⚥ **⚠ 一台机读不到 ⇒ 不许把另一台也折掉**。"""
        calls = {'n': 0}

        def runner(argv, input=None, timeout=None):
            calls['n'] += 1
            if argv[-3] == 'studio-01':
                return {'status': 'TIMEOUT', 'stdout': '', 'stderr': '',
                        'returncode': None, 'ran': False}
            return _fake_runner()(argv, input=input, timeout=timeout)

        payload = mod.collect(hosts=('studio-01', 'unit-studio-01'), runner=runner)
        self.assertEqual(payload['hosts']['studio-01']['state'], 'UNREACHABLE')
        self.assertEqual(payload['hosts']['unit-studio-01']['state'], 'READ')
        self.assertEqual(payload['summary']['reachable'], 1)
        self.assertEqual(payload['summary']['unreachable'], 1)

    def test_an_exception_on_one_host_does_not_kill_the_others(self):
        def runner(argv, input=None, timeout=None):
            if argv[-3] == 'studio-01':
                raise RuntimeError('boom')
            return _fake_runner()(argv, input=input, timeout=timeout)

        payload = mod.collect(hosts=('studio-01', 'unit-studio-01'), runner=runner)
        self.assertEqual(payload['hosts']['studio-01']['state'], 'UNREACHABLE')
        self.assertEqual(payload['hosts']['unit-studio-01']['state'], 'READ')

    def test_an_unreadable_identity_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ SSH 跑通了但没读到身份 ⇒ 不可判**（⚠ 不是「它没有这些服务」）。"""
        facts = mod.collect_host('studio-01', runner=_fake_runner(payload_text='@@DONE@@'))
        self.assertEqual(facts['state'], 'UNREADABLE')


class CredentialBoundaryContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 凭据边界** —— ⚠ **永不回显任何凭据值**。"""

    def test_the_remote_script_never_cats_a_file(self):
        self.assertNotIn('cat ', mod.REMOTE_SCRIPT)
        self.assertNotIn('cat\t', mod.REMOTE_SCRIPT)

    def test_the_remote_script_only_probes_existence_and_permissions(self):
        """⚠⚠⚥ **⚠ 凭据面只许 `ls -ld` ＋ `wc -c`**（⚠ 不许读内容）。"""
        secret_block = mod.REMOTE_SCRIPT.split('@@SECRET_FILES@@')[1]
        self.assertIn('ls -ld', secret_block)
        self.assertIn('wc -c', secret_block)
        self.assertNotIn('cat', secret_block)

    def test_the_payload_carries_a_credential_policy(self):
        payload = mod.collect(hosts=('studio-01',), runner=_fake_runner())
        self.assertIn('存在性', payload['credential_policy'])
        self.assertIn('永不回显', payload['credential_policy'])

    def test_no_credential_value_appears_in_the_parsed_payload(self):
        """⚠⚠⚥ **⚠ 采集结果里不许出现任何凭据内容**（⚠ 只许 state/mode/size）。"""
        facts = mod.parse_host_output(SAMPLE_OUTPUT)
        for entry in facts['credential_files'].values():
            self.assertEqual(set(entry.keys()), {'state', 'mode', 'size'})


class SeamsAndInvariantsContract(unittest.TestCase):
    """⚠ **注入缝与恒定不变量**（⚠ 退出码恒 0 · ⚠ 远端脚本走 stdin）。"""

    def test_the_remote_script_is_fed_through_stdin_not_argv(self):
        """⚠⚠⚥ **⚠ 脚本不许进 argv**（⚠ argv 会在 `ps` 里公开）。"""
        seen = {}

        def runner(argv, input=None, timeout=None):
            seen['argv'] = list(argv)
            seen['input'] = input
            return _fake_runner()(argv, input=input, timeout=timeout)

        mod.collect_host('studio-01', runner=runner)
        self.assertEqual(seen['argv'][-2:], ['sh', '-s'])
        self.assertNotIn(mod.REMOTE_SCRIPT, seen['argv'])
        self.assertEqual(seen['input'], mod.REMOTE_SCRIPT)

    def test_the_exit_code_is_always_zero(self):
        """⚠⚠⚥ **⚠ 判定写在 payload 里**（⚠ 退出码不承载「探到了什么」）。"""
        original = mod.collect
        mod.collect = lambda *a, **k: {'hosts': {'studio-01': {'state': 'UNREACHABLE',
                                                               'detail': 'x'}},
                                       'summary': {'requested': 1, 'reachable': 0,
                                                   'unreachable': 1}}
        try:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = mod.main(['--json'])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(buffer.getvalue())['hosts']['studio-01']['state'],
                             'UNREACHABLE')
        finally:
            mod.collect = original

    def test_the_json_flag_emits_machine_readable_output(self):
        original = mod.collect
        mod.collect = lambda *a, **k: {'hosts': {}, 'summary': {'requested': 0,
                                                                'reachable': 0,
                                                                'unreachable': 0}}
        try:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                mod.main(['--json'])
            self.assertIsInstance(json.loads(buffer.getvalue()), dict)
        finally:
            mod.collect = original

    def test_the_default_hosts_are_the_two_studios(self):
        self.assertEqual(mod.DEFAULT_HOSTS, ('studio-01', 'unit-studio-01'))

    def test_the_script_does_not_touch_the_remote_in_a_writing_way(self):
        """⚠⚠⚥ **⚠ 远端只跑只读命令**（⚠ 不许 install / launchctl load / rm / chmod）。"""
        for forbidden in ('launchctl load', 'launchctl unload', 'launchctl bootstrap',
                          'rm ', 'chmod', 'chown', 'defaults write', 'kill ',
                          'shutdown', 'brew install', 'git push', 'git pull',
                          'git checkout', 'git reset', 'npm install'):
            self.assertNotIn(forbidden, mod.REMOTE_SCRIPT)


class RemoteShellChoiceContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠⚠⚥ 远端解释器必须是 `sh` —— 不许换 bash**（⚠ 2026-11-09 实测的假阴性）——

    ⚠ **实测（mini ＋ 两台 studio 三机全中）**：⚠ **父进程是 bash 时，macOS 的
    `netstat -an -p tcp` 静默返回空的 TCP 表**（⚠ 表头照打 · ⚠ stderr 照空 · ⚠ 退出码 0
    ⇒ ⇒ **零报错**）⇒ ⇒ **端口面被读成「0 个端口在听」**。

    ⚠⇒⇒ **同一台机、同一条命令**：⚠ `sh -s` ⇒ **90+ 行** · ⚠ `zsh -c` ⇒ **90+ 行** ·
    ⚠ `bash -c` ⇒ **0 行** · ⚠ `bash -lc` ⇒ **0 行**。

    ⚠⇒⇒ **这不是「服务没跑」，是【读不出来】**（⚠ 四态：⚠ **读不到 ≠ 没有**）
    ⇒ ⇒ **凡是靠 bash 跑 netstat 的探针都在报假阴性**。

    ⚠ **为什么这条要钉死**：⚠ 仓内这条链路**现在是对的**（⚠ 用 `sh -s`）⇒ ⇒
    **正因为它是对的 ⇒ ⇒ 它【看不出自己差点瞎了】** ⇒ ⇒ **只能靠合同把它钉住**。
    """

    def _captured_argv(self):
        captured = {}

        def runner(argv, input=None, timeout=None):
            captured['argv'] = argv
            return {'status': 'OK', 'stdout': SAMPLE_OUTPUT, 'stderr': '',
                    'returncode': 0, 'ran': True}

        mod.collect_host('studio-01', runner=runner)
        return captured['argv']

    def test_the_remote_interpreter_is_sh(self):
        """⚠⚠⚥ **⚠ 远端解释器必须是 `sh`**（⚠ bash ⇒ netstat 的 TCP 表为空 ⇒ ⇒ 端口面全瞎）。"""
        argv = self._captured_argv()
        self.assertIn('sh', argv)
        self.assertNotIn('bash', argv)

    def test_the_remote_interpreter_is_not_bash_in_any_form(self):
        """⚠⚠⚥ **⚠ 任何形式的 bash 都不许**（⚠ `bash` / `bash -c` / `bash -lc` / `/bin/bash`）。"""
        argv = self._captured_argv()
        for forbidden in ('bash', '/bin/bash', 'zsh', '/bin/zsh'):
            self.assertNotIn(forbidden, argv)

    def test_the_remote_script_really_does_collect_the_listening_face(self):
        """⚠⚠⚥ **⚠ 端口面确实在采**（⚠ 远端脚本里必须有 netstat ⇒ ⇒ 上面的解释器约束才有意义）。"""
        self.assertIn('netstat', mod.REMOTE_SCRIPT)
        self.assertIn('LISTEN', mod.REMOTE_SCRIPT)


if __name__ == '__main__':
    unittest.main()

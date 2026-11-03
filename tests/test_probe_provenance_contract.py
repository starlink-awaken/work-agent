"""**读数的出处合同**：每个探针的读数都必须自证「什么时候、在哪台机器上量的」。

⚠⚠⚠ **§5.62 为什么要有这个文件**（三个**实测**出来的病）：

① **`measured_from` 这个键名被拿来装主机名**（实测 **4 处**）——
   `channel_probe` / `planning_probe` 用 `os.uname().nodename` ·
   `memory_layer_probe` 用 `socket.gethostname()` ·
   `model_gateway_probe` 用 `route_host`
   ⇒ **四个都是主机名，一个都不是测量时刻**
   ⇒ 而 `plan_coverage_probe` 的 `MEASURED_FROM_RE` 把**同一个键名**当**日期**用
   ⇒ ⇒ **同名不同义** ⇒ 谁按「`measured_from` 是时间戳」消费，谁就拿到一个主机名。

② **§5.61 修好的那个「机器身份」不是机器身份** ——
   `system + release + machine` 拼出来的 `Darwin-27.0.0-arm64`
   在 **mini 与 MBP 上逐字相同**（实测）⇒ 跨机配对 ⇒ **两台机器被认成一台**。

③ **13 个探针里有 8 个的 JSON 输出不带任何出处** ⇒
   §7 那张「数字必须标机器」的表，**全靠人记** ⇒ 读数文件自己不知道自己来自哪台机器。

⇒ ⇒ 本文件把三条纪律**钉成机检**：
   - **每个探针**的 JSON 顶层都有 `provenance`；
   - `measured_from` **只许是时间戳**；
   - `machine_id` **必须含机器区分位**（`uname().node`）且**跨解释器逐字一致**。
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
PROBE_DIR = ROOT / 'scripts'
PROVENANCE_MOD = PROBE_DIR / '_provenance.py'

REQUIRED_KEYS = {
    'measured_from',      # 测量时刻（ISO 8601 UTC）
    'machine_id',         # 机器身份（node + OS 三字段）
    'machine_node',       # 机器区分位（hostname）
    'os_system',
    'os_release',
    'os_machine',
    'python_version_raw',  # ⚠ 刻意的 _raw：只许审计，不许当身份
}

TS_FORMAT = '%Y-%m-%dT%H:%M:%SZ'


def _probes():
    return sorted(PROBE_DIR.glob('*_probe.py'))


def _read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _load_provenance_module():
    """把 `_provenance` 当模块加载 —— **不依赖当前工作目录**。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        '_provenance_under_test', str(PROVENANCE_MOD))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EveryProbeReadingMustCarryItsProvenance(unittest.TestCase):
    """**每个探针的 JSON 顶层都必须有 `provenance`**（§5.62 实测：13 个里 8 个没有）。

    ⚠ **为什么判「源码里有 `provenance()` 调用」而不是「跑一遍探针看输出」**：
    跑探针要读机器状态（索引、卡库、launchd…）⇒ **断言会随机器变**
    ⇒ §5.54 的教训：**测试不许读机器状态**。
    ⇒ ⇒ 这里只判**结构**（每个探针都调了、键都齐），**语义**由下面几条判。
    """

    def test_all_thirteen_probes_exist(self):
        """⚠ 探针数是**声明**（方案 §0.1 / §7 / §10 都写着 13）⇒ 变了就要同步改声明。"""
        self.assertEqual(len(_probes()), 13,
                         '⚠⚠ 探针数变了 ⇒ §0.1 / §7 / §10 的「13 个探针」要一起改')

    def test_every_probe_calls_provenance(self):
        missing = []
        for probe in _probes():
            src = _read(probe)
            if 'provenance()' not in src:
                missing.append(probe.name)
        self.assertEqual(missing, [],
                         '⚠⚠ 这些探针的读数**不带出处**（测量时刻 + 机器身份）：%s'
                         % missing)

    def test_every_probe_imports_provenance_at_module_level(self):
        """⚠⚠⚠ **import 必须是真模块级 import** —— 不是字符串里的一句。

        ⚠⚠⚠ **为什么**（§5.62 自己踩到的）：
        批量注入时，正则去匹配「最后一个顶层 `import`」⇒
        **匹配到了内嵌远端采集脚本（三引号字符串）里的那一句**
        ⇒ 注入进了**字符串** ⇒
        ① 本机 `NameError`（探针直接崩）；
        ② 更险的是：那个字符串是**发到远端执行的** ⇒ 远端 `ImportError`。
        ⇒ ⇒ 用 `ast` 判：**只有 `tree.body` 里的 `ImportFrom` 才算数**。
        """
        bad = []
        for probe in _probes():
            tree = ast.parse(_read(probe))
            names = set()
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and node.module == '_provenance':
                    names.update(a.name for a in node.names)
            if 'provenance' not in names:
                bad.append(probe.name)
        self.assertEqual(bad, [],
                         '⚠⚠ 这些探针**没有模块级** import `_provenance`：%s'
                         '（要么没导入，要么被注入了字符串里）' % bad)


class MeasuredFromMustBeATimestamp(unittest.TestCase):
    r"""**`measured_from` 只许是时间戳**（§5.62 实测：4 处装的是主机名）。

    ⚠⚠⚠ **同名不同义是最难查的一种**：
    同一个键名在**文档机检**里是**日期**（`MEASURED_FROM_RE` 要
    `measured_from` 后头跟 `\d{4}-\d{2}-\d{2}`）⇒
    谁按时间戳消费，谁就拿到一个主机名 ⇒ **还不报错**。

    ⚠⚠⚥⚠§ **⚠ 这个 docstring 必须是【raw】的** ——
      ⇒ ⇒ ⚠ **非 raw 的 `\d` 是非法转义**（⚠ 3.9 报 `DeprecationWarning` ·
      ⚠ 3.12+ 报 `SyntaxWarning` ⇒ ⇒ **两台机的告警【不是同一类】**）
      ⇒ ⇒ ⚠ **⇒ 同一份源码在两台机上给出两种告警** ⇒ ⇒ **那是噪音，⚠ 也是信号**
      ⇒ ⇒ ✅ **修法**：⚠ **前面加一个 `r`**（⚠ 与 §5.138 那条同款）
    """

    def setUp(self):
        self.mod = _load_provenance_module()

    def test_measured_from_parses_as_iso_timestamp(self):
        value = self.mod.measured_from()
        try:
            dt.datetime.strptime(value, TS_FORMAT)
        except ValueError:
            self.fail('⚠⚠ `measured_from` 不是 ISO 时间戳：%r' % value)

    def test_measured_from_is_not_a_hostname(self):
        """⚠⚠ **它不许是主机名** —— 那是 §5.62 实测到的那个病。

        ⚠⚠⚠ **判据怎么写才算对**（§5.62 自己踩到）：
        ① **不许**用「值里有没有连字符」来判断 ——
        **时间戳本来就带连字符**（`2026-10-23T20:18:14Z`）⇒ 那条判据**恒红**
        ⇒ 这就是「**判据本身写错了**」的第三类（§5.61 推广规则第一百一十六版）。
        ② 正确的判据是**它不等于本机主机名**，且**能解析成时间戳**。
        """
        value = self.mod.measured_from()
        self.assertNotEqual(value, self.mod.machine_node(),
                            '⚠⚠ `measured_from` 就是主机名 ⇒ 同名不同义')
        self.assertNotIn(self.mod.machine_node(), value,
                         '⚠⚠ `measured_from` 里含着主机名：%r' % value)

    def test_no_probe_assigns_a_hostname_to_measured_from(self):
        """⚠⚠ **静态判据**：探针源码里**不许**把主机名塞进 `measured_from`。"""
        offenders = []
        for probe in _probes():
            src = _read(probe)
            for m in re.finditer(r"'measured_from'\s*:\s*([^,\n]+)", src):
                expr = m.group(1)
                if re.search(r'gethostname|nodename|route_host|hostname', expr):
                    offenders.append('%s :: %s' % (probe.name, expr.strip()))
        self.assertEqual(offenders, [],
                         '⚠⚠ 这些地方把**主机名**塞进了 `measured_from`（同名不同义）：%s'
                         % offenders)


class MachineIdentityMustDistinguishMachines(unittest.TestCase):
    """**机器身份必须含机器区分位**（§5.62 实测：OS 三字段在两机上**逐字相同**）。

    ⚠⚠⚠ **这是 §5.61 修完之后才暴露的第二个洞**：
    §5.61 把「同一台机器在两个解释器上被认成两台」修好了 ⇒
    但它选的键（`system+release+machine`）**两台机器都一样**
    ⇒ 跨机对账按它配对 ⇒ **两台不同的机器被认成一台** ⇒ 造出假差异。
    """

    def setUp(self):
        self.mod = _load_provenance_module()

    def test_machine_id_starts_with_the_machine_node(self):
        node = self.mod.machine_node()
        self.assertTrue(node and node != 'unknown-host',
                        '⚠⚠ 取不到机器区分位（`uname().node`）')
        self.assertTrue(self.mod.machine_id().startswith(node + '-'),
                        '⚠⚠ 机器身份里没有机器区分位：%r（node=%r）'
                        % (self.mod.machine_id(), node))

    def test_machine_id_differs_from_os_identity(self):
        """⚠⚠ **它不许等于 OS 身份** —— 那个在两机上逐字相同。"""
        self.assertNotEqual(self.mod.machine_id(), self.mod.os_identity(),
                            '⚠⚠ 机器身份 == OS 身份 ⇒ 跨机配对会把两台机器认成一台')

    def test_provenance_carries_every_required_key(self):
        prov = self.mod.provenance()
        missing = REQUIRED_KEYS - set(prov)
        self.assertEqual(missing, set(),
                         '⚠⚠ `provenance` 缺键：%s' % sorted(missing))

    def test_provenance_timestamp_is_parseable(self):
        prov = self.mod.provenance()
        try:
            dt.datetime.strptime(prov['measured_from'], TS_FORMAT)
        except ValueError:
            self.fail('⚠⚠ `provenance.measured_from` 不是 ISO 时间戳：%r'
                      % prov['measured_from'])

    def test_provenance_exposes_a_machine_node(self):
        prov = self.mod.provenance()
        self.assertTrue(prov.get('machine_node'),
                        '⚠⚠ `provenance` 没有机器区分位')

    def test_provenance_python_version_is_marked_raw(self):
        """⚠⚠ **解释器版本必须标成 `*_raw`** —— 它必然随解释器变 ⇒ 不许当身份。"""
        prov = self.mod.provenance()
        for key in prov:
            if 'python' in key.lower() or 'version' in key.lower():
                self.assertTrue(key.endswith('_raw'),
                                '⚠⚠ `%s` 装着会随解释器变的值 ⇒ 必须标成 `*_raw`' % key)

    def test_machine_id_is_stable_across_interpreters(self):
        """⚠⚠ **跨解释器逐字一致**（§5.61 的纪律，§5.62 加严到「必须含 node」）。

        ⚠ **缺第二个解释器 ⇒ 显式 skip 并写明理由**（§5.53 的纪律）——
        ⚠ **绝不许**因为「这台机器只有一套解释器」就当它通过。
        """
        candidates = []
        for cand in (sys.executable, '/usr/bin/python3',
                     '/opt/homebrew/bin/python3', '/opt/homebrew/bin/python3.13',
                     '/usr/local/bin/python3'):
            if not cand or cand in candidates:
                continue
            if not os.path.isfile(cand) or not os.access(cand, os.X_OK):
                continue
            candidates.append(cand)
        if len(candidates) < 2:
            self.skipTest('⚠⚠ 本机只有 %d 个可用解释器 ⇒ 无法验「跨解释器一致」'
                          '（不是「通过」）' % len(candidates))
        seen = {}
        for cand in candidates:
            proc = _br.run_compat(
                [cand, '-B', '-c',
                 'import sys;sys.path.insert(0,%r);'
                 'import _provenance as p;print(p.machine_id())'
                 % str(PROBE_DIR)],
                capture_output=True, text=True, timeout=60)
            if proc.returncode != 0:
                continue
            seen[cand] = proc.stdout.strip()
        if len(seen) < 2:
            self.skipTest('⚠⚠ 实际跑起来的解释器不足 2 个 ⇒ 无法验「跨解释器一致」')
        values = set(seen.values())
        self.assertEqual(len(values), 1,
                         '⚠⚠ 机器身份在不同解释器上**不一致**：%s' % seen)


class MemoryLayerHostMustExposeTheRealMachineIdentity(unittest.TestCase):
    """记忆层探针的 `host` 块 —— **§5.61 的那个键不是机器身份**（§5.62 订正）。"""

    MEMORY_PROBE = PROBE_DIR / 'memory_layer_probe.py'

    def test_host_block_exposes_machine_id_and_node(self):
        src = _read(self.MEMORY_PROBE)
        self.assertIn("'machine_id'", src,
                      '⚠⚠ 记忆层探针的 `host` 里没有 `machine_id`')
        self.assertIn("'node'", src,
                      '⚠⚠ 记忆层探针的 `host` 里没有机器区分位')

    def test_host_block_platform_is_documented_as_os_identity_not_machine(self):
        """⚠⚠ **`platform` 这个键必须被标清是 OS 身份，不是机器身份**。

        ⇒ 实测 mini 与 MBP 上它**逐字相同** ⇒ 拿它配对 ⇒ 两机被认成一机。
        """
        src = _read(self.MEMORY_PROBE)
        idx = src.find("'platform':")
        self.assertNotEqual(idx, -1, '⚠ 记忆层探针的 `host` 里没有 `platform`')
        # ⚠ 窗口要**跨过**该字段 —— §5.62 的订正注释写在**字段之后**
        window = src[max(0, idx - 300):idx + 1400]
        self.assertIn('不是机器身份', window,
                      '⚠⚠ `platform` 必须被标清「不是机器身份」—— '
                      '它实测在两机上逐字相同')


if __name__ == '__main__':
    unittest.main()


class MeasuredFromMustAcceptBothShapes(unittest.TestCase):
    """⚠⚠⚥⚠§ **⚠ `--now` 给的是【字符串】，⚠ 而 `provenance(now=…)` 收的是【时刻对象】** ——

    ⚠⚠⚥⚠§ **⚠ §5.140 实测：三份审计脚本的 `--now` 全是坏的** ——
      ⇒ ⇒ ⚠ **CLI 拿到的就是字符串** ⇒ ⇒ **直传 ⇒ ⇒ 崩在 `astimezone`**
      ⇒ ⇒ ⚠ **而那三个 `--now` 从来没被人跑过** ⇒ ⇒ **一个坏掉的接口可以一直躺着**
    ⇒ ⇒ ✅ **修法**：⚠ **解析放在 `_provenance` 这一份真源里**
      （⚠ **「唯一实现不许复制」** ⇒ ⇒ **不许三个脚本各写一份解析**）
    """

    def setUp(self):
        self.mod = _load_provenance_module()

    def test_measured_from_accepts_an_iso_string(self):
        """⚠ **ISO 8601 字符串 ⇒ 照样得出那个时间戳**。"""
        self.assertEqual(self.mod.measured_from('2026-01-02T03:04:05Z'),
                         '2026-01-02T03:04:05Z')

    def test_measured_from_still_accepts_a_datetime(self):
        """⚠⚠⚥ **时刻对象那条路不许被改坏**（⚠ 既有调用方都在用）。"""
        moment = dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)
        self.assertEqual(self.mod.measured_from(moment),
                         '2026-01-02T03:04:05Z')

    def test_measured_from_rejects_an_unparseable_string(self):
        """⚠⚠⚥ **给了一个解析不了的字符串 ⇒ ⇒ 直接报错** ——
        ⚠ **静默改成「现在」比红更危险**（⚠ §5.52：⚠ 静默零比红更危险）。"""
        with self.assertRaises(ValueError):
            self.mod.measured_from('不是时刻')

    def test_the_audit_scripts_accept_a_now_string(self):
        """⚠⚠⚥⚠§ **⚠ 本波自踩**：⚠ **三份审计脚本的 `--now` 全是坏的** ——
        ⚠ **CLI 给的是字符串 ⇒ ⇒ 直传 ⇒ ⇒ 崩在 `astimezone`**。"""
        import contextlib
        import importlib.util
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'scripts').mkdir()
            plan = root / 'plan.md'
            plan.write_text('## 1. x\n', encoding='utf-8')
            for name in ('self_limit_audit', 'pending_item_audit',
                         'evidence_index_audit'):
                spec = importlib.util.spec_from_file_location(
                    name, str(PROBE_DIR / (name + '.py')))
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    module.main(['--root', str(root), '--plan', str(plan),
                                 '--now', '2026-01-02T03:04:05Z', '--json'])
                data = json.loads(buf.getvalue())
                self.assertEqual(data['provenance']['measured_from'],
                                 '2026-01-02T03:04:05Z', name)


class CodeIdentityContract(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.175：代码身份**（⚠ **身份面**，⚠ 与 `provenance()` 同族但**不是**同一面）。

    ⚠⚠⚥⚠§ **为什么要有这一维**（⚠ §5.174 实测出来的洞）：
    ⚠ `provenance()` 只说「哪台机 · 哪个解释器 · 哪个时刻」
    ⇒ ⇒ **从来不说「哪一份代码」**⇒ ⇒ 而 cron 那条读的是【工作树】
    ⇒ ⇒ ⇒ 同一份读数包对应哪一提交，**包本身判不出来**（⚠ `#133` 那个洞）

    ⚠⚠⚥ **⚠ 三态不许折**：`CLEAN`（可判）· `DIRTY`（**不可判**）· `UNKNOWN`（不可判）
    """

    def setUp(self):
        self.mod = _load_provenance_module()

    @staticmethod
    def _reader(head='a' * 40, returncode=0, status='', head_rc=None,
                boom_on=None):
        """⚠ **假 reader**（⚠ 不读机器 ⇒ ⇒ hermetic）。

        ⚠ **⚠ `head_rc` 非 0 时 stdout 仍然给得出 sha** ⇒ ⇒ **⇒ 那样才咬得住
        「退出码非 0 也当有效 HEAD」那条变异**（⚠ 否则尺子量的是空气）
        """
        def reader(argv):
            if boom_on and boom_on in argv:
                raise RuntimeError('boom on %s' % boom_on)
            if 'rev-parse' in argv:
                rc = returncode if head_rc is None else head_rc
                out = head
            else:
                rc = 0
                out = status
            return type('P', (), {'stdout': out, 'stderr': '',
                                  'returncode': rc})()
        return reader

    def test_it_carries_three_keys(self):
        ident = self.mod.code_identity(root='/tmp/whatever', reader=self._reader())
        for key in ('git_head', 'git_dirty', 'code_state'):
            self.assertIn(key, ident)

    def test_a_clean_tree_is_clean(self):
        ident = self.mod.code_identity(root='/tmp/whatever',
                                       reader=self._reader(status=''))
        self.assertEqual(ident['code_state'], self.mod.CODE_STATE_CLEAN)
        self.assertIs(ident['git_dirty'], False)

    def test_a_dirty_tree_is_unjudgeable_not_changed(self):
        """⚠⚠⚥⚠§ **⚠ `DIRTY` 是【不可判】，不是「变了」** ——
        ⚠ 脏树那一份对应的是「HEAD ＋ 未提交的改动」⇒ ⇒ **没有哪个提交号能代表它**。"""
        ident = self.mod.code_identity(
            root='/tmp/whatever', reader=self._reader(status=' M scripts/x.py'))
        self.assertEqual(ident['code_state'], self.mod.CODE_STATE_DIRTY)
        self.assertIs(ident['git_dirty'], True)
        self.assertEqual(ident['git_head'], 'a' * 40)

    def test_an_unreadable_tree_is_unknown(self):
        """⚠⚠⚥ **⚠ 读不到 ⇒ ⇒ `UNKNOWN`**（⚠ 不可判 ≠ 没变）。"""
        ident = self.mod.code_identity(
            root='/tmp/whatever', reader=self._reader(head_rc=128))
        self.assertEqual(ident['code_state'], self.mod.CODE_STATE_UNKNOWN)
        self.assertIsNone(ident['git_head'])

    def test_a_failing_status_is_unknown_not_clean(self):
        """⚠⚠⚥⚠§ **⚠ `status` 读不出来 ⇒ ⇒ 也是【不可判】** —— ⚠ **不许折成 `CLEAN`**。

        ⚠ **为什么**：⚠ 「HEAD 读到了」只说明【提交号】可判；⚠ 而「工作树脏不脏」
        读不出来 ⇒ ⇒ **那份读数对应哪一提交仍然判不出来** ⇒ ⇒ ⇒ **⇒ 不可判**
        """
        ident = self.mod.code_identity(
            root='/tmp/whatever', reader=self._reader(boom_on='status'))
        self.assertEqual(ident['code_state'], self.mod.CODE_STATE_UNKNOWN)
        self.assertIsNone(ident['git_dirty'])

    def test_a_raising_reader_does_not_propagate(self):
        """⚠⚠⚥ **⚠ 读不到不许炸**（⚠ 那是「读数包压根没落盘」的前奏）。"""
        def boom(argv):
            raise RuntimeError('boom')
        ident = self.mod.code_identity(root='/tmp/whatever', reader=boom)
        self.assertEqual(ident['code_state'], self.mod.CODE_STATE_UNKNOWN)

    def test_it_is_not_part_of_provenance(self):
        """⚠⚠⚥⚠§ **⚠ 身份面 ≠ 出处面**（⚠ 两面不许折）。

        ⚠ **为什么**：⚠ `provenance()` 的字段会被回执逐条比对（⚠ §5.173）
        ⇒ ⇒ 而 `git_head` / `git_dirty` **既不是「钟走了」、也不是「换解释器了」**
        ⇒ ⇒ ⇒ 放进去会变成**假变化**（⚠ §5.173 抓到的那个病）
        """
        prov = self.mod.provenance()
        for key in ('git_head', 'git_dirty', 'code_state'):
            self.assertNotIn(key, prov,
                             '⚠⚠ 代码身份进了 `provenance()` ⇒ ⇒ 回执会把它算成【真变化】')

    def test_the_three_states_are_three_different_strings(self):
        """⚠⚠⚥ **⚠ 三态不许折**（⚠ `CLEAN` / `DIRTY` / `UNKNOWN` 三句不同的话）。"""
        states = {self.mod.CODE_STATE_CLEAN, self.mod.CODE_STATE_DIRTY,
                  self.mod.CODE_STATE_UNKNOWN}
        self.assertEqual(len(states), 3)
        self.assertEqual(self.mod.UNKNOWN_CODE_IDENTITY['code_state'],
                         self.mod.CODE_STATE_UNKNOWN)

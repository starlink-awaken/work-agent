"""**可移植性合同**：「同一份提交，在任何机器上都该得到同一个判定」。

⚠⚠⚠ **§5.52 为什么要有这个文件**：

§5.52 实测：**同一次提交（fd77b30）在 mini 上 1414 项全绿、在 MBP 上 25 条红**
—— 不是代码不同，是**机器不同**：

| 病因 | 表现 | 修法 |
|---|---|---|
| MBP 系统 `python3` 是 3.9（无 `tomllib`） | 探针的**路由表整层读不到**且**不红** | 探针本机也选带 `tomllib` 的解释器 |
| MBP **真的在跑 omlxcd** | 「没给对机 ⇒ 不可判」的断言在真机上不成立 | 测试**显式注入** socket 路径 |
| MBP 缺 `PyYAML` | 三个探针的 **YAML 层整层不可用** | 缺依赖 ⇒ **显式 skip 并写明理由** |
| MBP 缺 `pytest` | 场景卡那 17 条断言**在 `unittest discover` 下从来没跑过** | 改成 `unittest.TestCase` |

⇒ ⇒ 这些「机器前提」**必须被机检钉住** ——
不然下一个人写测试时又会顺手写出一个「只在 mini 上成立」的断言。
"""
from __future__ import annotations

from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
GATEWAY_TEST = ROOT / 'tests' / 'test_model_gateway_probe.py'
SCENE_TEST = ROOT / 'tests' / 'test_scene_card_document.py'


def _read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


class OfflineAssertionsMustInjectTheirSocket(unittest.TestCase):
    """「没给对机 ⇒ 不可判」**必须显式注入 socket 路径**。

    ⚠⚠⚠ **不注入会怎样**：这条断言会变成「**这台机器恰好没在跑 omlxcd**」
    ⇒ mini 上绿、**MBP 上红**（MBP 真在跑）⇒ ⇒ **测的是环境，不是行为**。
    """

    def test_model_availability_offline_call_injects_sock_rel(self):
        src = _read(GATEWAY_TEST)
        bare = re.findall(r'PROBE\.read_model_availability\(\s*None\s*\)', src)
        self.assertEqual(bare, [],
                         '⚠⚠ 这条断言依赖「本机没跑 omlxcd」⇒ 必须注入 sock_rel=')

    def test_backend_diagnostics_offline_call_injects_sock_rel(self):
        src = _read(GATEWAY_TEST)
        bare = re.findall(r'PROBE\.read_backend_diagnostics\(\s*None\s*\)', src)
        self.assertEqual(bare, [],
                         '⚠⚠ 这条断言依赖「本机没跑 omlxcd」⇒ 必须注入 sock_rel=')


class MissingDependencyMustSkipNotError(unittest.TestCase):
    """缺依赖 ⇒ **显式 skip 并写明理由**，不是 error、更不是静默 0 条。

    ⚠ 判据在**子进程里屏蔽 `yaml`** ⇒ **不依赖这台机器装没装 PyYAML** ⇒
    **在 mini 上也能验**（否则这条护栏自己就成了「只在有依赖的机器上成立」）。
    """

    BLOCK_YAML = (
        "import sys, importlib.abc, unittest, json\n"
        "class Block(importlib.abc.MetaPathFinder):\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name == 'yaml' or name.startswith('yaml.'):\n"
        "            raise ImportError('blocked for contract test')\n"
        "        return None\n"
        "sys.meta_path.insert(0, Block())\n"
        "suite = unittest.TestLoader().discover('tests', "
        "pattern='test_scene_card_document.py')\n"
        "r = unittest.TextTestRunner(verbosity=0).run(suite)\n"
        "print(json.dumps({'errors': len(r.errors), 'failures': len(r.failures),"
        " 'skipped': len(r.skipped), 'total': r.testsRun}))\n"
    )

    def _run_without_yaml(self):
        proc = _br.run_compat([sys.executable, '-B', '-c', self.BLOCK_YAML],
                              cwd=str(ROOT), capture_output=True, text=True,
                              timeout=300)
        self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_scene_card_skips_instead_of_erroring_without_yaml(self):
        out = self._run_without_yaml()
        self.assertEqual(out['errors'], 0,
                         '⚠⚠ 缺 PyYAML 时场景卡测试变成 error ⇒ '
                         '整个套件在没装依赖的机器上跑不完')
        self.assertEqual(out['failures'], 0)
        self.assertGreater(out['skipped'], 0,
                           '⚠⚠ 缺 PyYAML 时一条都没跳过 ⇒ 说明没写 skip 守卫')

    def test_scene_card_skip_reason_names_the_missing_dependency(self):
        """⚠⚠ **skip 必须写明原因** —— 否则「跳过」和「通过」长得一样。"""
        src = _read(SCENE_TEST)
        self.assertIn('HAVE_YAML', src)
        self.assertRegex(src, r'NO_YAML_REASON\s*=\s*.+PyYAML')

    def test_gateway_probe_never_uses_sys_executable_for_local_scripts(self):
        """⚠⚠ **本机脚本执行不许直接用 `sys.executable`** ——
        那就是「在 3.9 上跑探针 ⇒ 路由表整层静默死掉」那条缝。"""
        src = _read(ROOT / 'scripts' / 'model_gateway_probe.py')
        head, sep, tail = src.partition('def pick_local_python(')
        self.assertTrue(sep)
        self.assertNotIn('sys.executable', head)
        rest = tail.partition('def pick_remote_python(')[2]
        self.assertNotIn('sys.executable', rest)


class MachineStateMustBeIsolated(unittest.TestCase):
    """测试**不许读机器状态** —— 读了就等于断言会随机器变。

    ⚠⚠⚠ **典型**：`memory_layer_probe.main()` 会读 **`~/.claude.json`** 的 MCP 声明
    （`mcpServers.kos.env.KOS_HOME` / `mcpServers.cockpit.env.L4_DOCUMENTS_ROOT`）
    ⇒ **MBP 上那台机器真的有**（kos 索引里 **29682 篇**文档）
    ⇒ ⇒ ① 断言会随机器变 ② 那个真索引**正被系统写**
    ⇒ ⇒ 并发读可能 `database is locked` ⇒ **一个偶发的 error**（不是 failure）
    ⇒ ⇒ **最难查的那一种**。
    """

    MEMORY_TEST = ROOT / 'tests' / 'test_memory_layer_probe.py'

    def test_memory_layer_tests_isolate_home_at_module_level(self):
        """⚠⚠ **模块级隔离**（不是逐个用例）⇒ **一处不漏**。"""
        src = _read(self.MEMORY_TEST)
        self.assertIn('def setUpModule(', src,
                      '⚠⚠ 记忆层测试没有模块级 `setUpModule` ⇒ HOME 没隔离')
        self.assertIn('os.environ[\'HOME\']', src,
                      '⚠⚠ 记忆层测试没有改写 HOME ⇒ 它在读机器状态')
        self.assertIn('def tearDownModule(', src,
                      '⚠⚠ 必须还原 HOME ⇒ 否则污染同进程的后续用例')

    def test_every_probe_main_call_in_memory_tests_lands_in_isolated_home(self):
        """⚠⚠ **每一处 `PROBE.main()` 都在模块级 HOME 隔离之内**。"""
        src = _read(self.MEMORY_TEST)
        self.assertIn('PROBE.main(', src)
        setup_at = src.index('def setUpModule(')
        # ⚠⚠ **只认真正的调用形态**（`PROBE.main([`）——
        # 说明文字里的 `PROBE.main()` 不是调用点。
        calls = [m.start() for m in re.finditer(r'PROBE\.main\(\[', src)]
        self.assertTrue(calls)
        for pos in calls:
            self.assertGreater(pos, setup_at,
                               '⚠⚠ 有一处 `PROBE.main()` 在模块级隔离生效之前')


class ProbeIdentityMustBeInterpreterStable(unittest.TestCase):
    """**这台机器是谁** —— 不许因**解释器版本**而变（§5.61）。

    ⚠⚠⚠ **为什么要有这个**（§5.61 实测）：

    **同一台机器、同一份数据**，不同解释器给出**不同的平台标识**：

    | 解释器 | `platform.platform()` |
    |---|---|
    | `/usr/bin/python3`（3.9.6） | `'macOS-27.0-arm64-arm-64bit'` |
    | `python3`（3.15） | `'macOS-27.0-arm64-arm-64bit-Mach-O'` |

    ⇒ **那是 CPython 的行为变更，不是机器不同**
    ⇒ 而 §5.57 的跨机对账**要靠稳定键配对** ⇒ **配对键会漂**
    ⇒ ⇒ **一条「机器身份」判据必须跨解释器逐字相同**。

    ⚠ **为什么这条要放在「可移植性合同」里**（而不是探针自己的测试里）：
    它**约束的是「探针之间的约定」**（谁能当配对键）⇒
    **跨探针的纪律** ⇒ 归在合同文件里。
    """

    PROBE_DIR = ROOT / 'scripts'

    def _probes(self):
        return sorted(self.PROBE_DIR.glob('*_probe.py'))

    def _code_without_comments(self, src: str) -> str:
        """去掉**行注释** —— 注释里提到某个 API **不算使用**。

        ⚠ **为什么**（§5.61 实测踩到）：
        1. 修好后源码里**必然**会有一段注释写着
           「⚠⚠⚠ **不要用 `platform.platform()`**」
           ⇒ 粗正则会把**那段警告本身**当成违规 ⇒ **假红**。
        2. ⚠ **不能用 tokenize 拼字符串来做**：tokenize 会把
           `platform.platform()` 拆成 `platform` `.` `platform` ⇒
           拼回来变成 `platform . platform` ⇒ **正则匹配不到** ⇒ **判据失效**
           （变异 V95 打不中就是这个问题）。
        ⇒ ⇒ **只按行剔除注释**，其余**原样保留**。
        """
        import io
        import tokenize
        out = []
        keep = []
        try:
            for tok in tokenize.generate_tokens(io.StringIO(src).readline):
                keep.append((tok.start[0], tok.type))
        except (tokenize.TokenError, IndentationError):
            return src
        comment_lines = {ln for ln, typ in keep
                         if typ == tokenize.COMMENT}
        lines = src.split('\n')
        for idx, line in enumerate(lines, start=1):
            if idx in comment_lines:
                # ⚠ **只去掉 `#` 之后那段**，别把整行删掉（会改变行号语义）
                lines[idx - 1] = re.sub(r'#.*$', '', line)
        return '\n'.join(lines)

    def test_no_probe_uses_platform_platform_as_an_identity(self):
        """⚠⚠ **`platform.platform()` 不许当机器身份**。

        ⇒ 它在 3.9 与 3.15 上**逐字不同**（`-Mach-O` 后缀）。
        ⇒ 允许**保留原值**（审计用），但**不许拿它做标识/配对键**。
        """
        offenders = []
        for probe in self._probes():
            src = _read(probe)
            code = self._code_without_comments(src)
            for m in re.finditer(r'platform\.platform\(\)', code):
                window = code[max(0, m.start() - 120):m.end() + 120]
                if 'platform_raw' in window:
                    continue
                offenders.append(probe.name)
        self.assertEqual(offenders, [],
                         '⚠⚠ 这些地方把 `platform.platform()` 当成了身份：%s '
                         '⇒ 同一台机器在两个解释器上会被认成两台'
                         % sorted(set(offenders)))

    def test_memory_probe_identity_is_built_from_uname_fields(self):
        """⚠ 记忆层探针的机器身份必须由 **uname 三字段**拼成。"""
        src = _read(self.PROBE_DIR / 'memory_layer_probe.py')
        self.assertIn("platform.system()", src)
        self.assertIn("platform.release()", src)
        self.assertIn("platform.machine()", src)

    def test_machine_identity_must_contain_a_machine_discriminator(self):
        """⚠⚠⚠ **OS 三字段不够** —— §5.62 实测：mini 与 MBP 上**逐字相同**。

        ⚠⚠⚠ **为什么这条必须存在**（§5.61 留下的洞）：
        §5.61 修的是「同一台机器在两个解释器上被认成两台」⇒
        它选的键（`system` + `release` + `machine`）**跨解释器稳定** ✓
        ⇒ **但它在两台不同机器上也一样** ⇒ 跨机对账按它配对
        ⇒ **两台不同的机器被认成一台** ⇒ 造出假差异。
        ⇒ ⇒ **机器身份必须含一个跨机器唯一的区分位** —— 本仓用 `uname().node`。
        """
        src = _read(self.PROBE_DIR / 'memory_layer_probe.py')
        self.assertIn('machine_id', src,
                      '⚠⚠ 记忆层探针没有机器身份（`machine_id`）')
        self.assertTrue(
            re.search(r'from\s+_provenance\s+import[^\n]*machine_node', src)
            or re.search(r'from\s+_provenance\s+import[^\n]*machine_id', src),
            '⚠⚠ 记忆层探针的机器身份**没有**来自 `_provenance` '
            '⇒ 机器区分位（`uname().node`）缺失')

    def test_no_probe_reads_py_version_as_identity(self):
        """⚠⚠ **`sys.version` 不许当机器身份**。

        ⇒ 它**必然**随解释器版本变 ⇒ 用它做配对键 ⇒ 配对键必漂。
        """
        offenders = []
        for probe in self._probes():
            src = _read(probe)
            code = self._code_without_comments(src)
            for m in re.finditer(r'sys\.version\b', code):
                # ⚠ 只认**明确标成 raw** 的键（`python_version_raw` 这类）
                # ⚠⚠ **键名里带 `version` 不算放行** —— 变异 V96 就是
                # 写进 `'python_version'` 躲过去的 ⇒ 而那**恰恰就是**违规
                window = code[max(0, m.start() - 120):m.end() + 60]
                if re.search(r'\w*_raw\b', window):
                    continue
                offenders.append(probe.name)
        self.assertEqual(offenders, [],
                         '⚠⚠ 这些地方把 `sys.version` 当成了身份：%s'
                         % sorted(set(offenders)))


class TheDeclaredLayerTestsMustBeMachineIndependent(unittest.TestCase):
    """⚠⚠⚥⚠⚥ **「声明 vs 读数」那一层的测试不许机器相对**（§5.85 收尾 · **CI 抓到的**）。

    ⚠ **实测（本波）**：新增的一条测试把合成文档里的声明**写死成 `@Mac-mini`**
    ⇒ ⇒ ⚠ **在 mini 上全绿**（本地基线 1847 项 OK）
    ⇒ ⇒ ⚠ **在 CI 上（机器身份不是 `Mac-mini`）⇒ 那条声明变成「别台的」**
    ⇒ ⇒ ⚠ **⇒ 不可判 ⇒ 报告里没有 `DRIFTED` ⇒ CI 红**
    ⇒ ⇒ ⚠⚠⚥ **而本地【发现不了】** ⇒ ⇒ ⚠ **只能等 CI 撞**
    ⇒ ⇒ ⚠⚠⚥⚠⚥ **这就是本文件存在的理由**（开头那句话：
    「不然下一个人写测试时又会顺手写出一个『只在 mini 上成立』的断言」）
    ⇒ ⇒ ✅ **所以这里把那一层的测试【换一台机器】再跑一遍** ⇒ ⇒ **本地就能抓**。

    ⚠ **换机器的办法**：⚠ **把 `_provenance._uname` 换成一个别的身份**
    ⇒ ⇒ ⚠ **那正是机器区分位的唯一来源**（`uname().node`）
    ⇒ ⇒ ⚠ **凡是走 `machine_node()` 的探针与测试 ⇒ 都会以为自己在 CI 上**
    ⇒ ⇒ ⚠ **而 CI 上跑的正是 `uname().node` = 别的身份** ⇒ ⇒ **等价**。
    """

    BOOTSTRAP = """
import sys, unittest
sys.path.insert(0, %(root)r)
sys.path.insert(0, %(tests)r)
sys.path.append(%(scripts)r)   # ⚠ 放最后 —— 放前面会遮蔽 `scripts` 包
import _provenance
_provenance._uname = lambda: ('Linux', '6.11.0', 'x86_64', 'CI-RUNNER-XYZ')
suite = unittest.TestLoader().loadTestsFromName('tests.test_declared_vs_measured')
res = unittest.TextTestRunner(verbosity=0).run(suite)
sys.exit(0 if res.wasSuccessful() else 1)
"""

    def test_the_declared_layer_tests_also_pass_on_another_machine(self):
        """⚠⚠⚥⚠⚥ **在别的机器身份下，那一层的测试必须照样全绿**。

        ⚠ **为什么这条不能省**：⚠ **本机全绿 ≠ CI 会绿** ——
        ⚠ **机器相对的测试，本机【根本发现不了】**。
        """
        bootstrap = self.BOOTSTRAP % {
            'root': str(ROOT),
            'tests': str(ROOT / 'tests'),
            'scripts': str(ROOT / 'scripts'),
        }
        proc = _br.run_compat(
            [sys.executable, '-B', '-c', bootstrap],
            cwd=str(ROOT), capture_output=True, text=True, timeout=900)
        self.assertEqual(
            proc.returncode, 0,
            '⚠⚠⚥⚠⚥ **「声明 vs 读数」那一层的测试在别的机器身份下红了**\n'
            '⚠ **⇒ 那说明有测试是【机器相对】的** —— ⚠ **本机全绿也发现不了**\n'
            '⚠ **修法：合成文档里的声明要用【本机节点】（`machine_node()`）**\n'
            '%s\n%s' % ((proc.stdout or '')[-2000:], (proc.stderr or '')[-2000:]))

if __name__ == '__main__':
    unittest.main()

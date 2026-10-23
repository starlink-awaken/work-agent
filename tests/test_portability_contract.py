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
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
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
        proc = subprocess.run([sys.executable, '-B', '-c', self.BLOCK_YAML],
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


if __name__ == '__main__':
    unittest.main()

"""有界读的**语义等价**合同 —— ⚠ 「两份实现不许分叉」的**行为面**那一半。

⚠⚠⚥⚠▣⚠▣ **这一层补的是仓里已有那层的另一半**（⚠ 2026-11-08 补）：

  ⚠ **AST 层已经有了**（⚠ `tests/test_bounded_subprocess_contract.py`）——
  ⚠ 它钉的是**形状**：「超时后必须 `kill()`」＋「`wait()` 必须带 `timeout=`」
  ⇒ ⇒ **它抓得住「忘了杀」**（⚠ 那是最贵的那类 bug）
  ⇒ ⇒ **但它抓不住「两份实现的【行为】不一样」**（⚠ ⚠ 形状对了、语义分叉了 ⇒ 它照样绿）

  ⚠⚠⚥ **⚠ 为什么「行为分叉」也是真问题**：
    ⚠ **同一份探针逻辑有两个副本**（⚠ `scripts/_bounded_read.py` 是仓内共享实现；
      ⚠ `ops/studio/health.py` 里那份是**随 release 下发到节点的自包含副本**）
    ⇒ ⇒ **它们必须给出【同一个答案】**（⚠ 不然 ⇒ 「跑得通」在两台机上含义不同）
    ⇒ ⇒ **⇒ 本层把【同一组行为判据】同时压在两份实现上**

⚠⚠⚥ **⚠ 判据按【可观察行为】写，不按【返回类型】写** ——
  ⚠ 两份实现的返回**形状本来就不同**（⚠ 共享实现回 `dict`；⚠ 自包含副本回 `(out, err)` 元组）
  ⇒ ⇒ **不许把「返回类型一样」当判据**（⚠ 那会逼着人改形状 ⇒ ⇒ 而形状不是这次要统一的东西）
  ⇒ ⇒ ✅ **⇒ 只问【同一个场景下，两边的【可观察结论】是否一致】**

⚠ **只用标准库**（⚠ 不引第三方）⇒ ⇒ **CI 上恒定可跑**。
⚠ **不碰任何真机**：⚠ 场景全是本地子进程（⚠ 几秒内跑完）。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / 'ops/studio'
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(OPS))

import _bounded_read as shared  # noqa: E402 —— 仓内共享实现（§5.113 的唯一真源）

_spec = importlib.util.spec_from_file_location(
    'bounded_semantics_health', OPS / 'health.py')
health = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = health
_spec.loader.exec_module(health)

PY = sys.executable or 'python3'


def _text(value):
    """⚠ **把字节与文本归一**（⚠ 两份实现的返回形状本来就不同）。

    ⚠⚠⚥ **⚠ 为什么不统一形状、而是统一【可读内容】**：
      ⚠ 共享实现回 `str`（⚠ 它内部就 `decode` 了）；⚠ 自包含副本回 `bytes`
      （⚠ 它是**复制**来的，⚠ `main()` 里才 `decode`）⇒ ⇒ **形状不同不是缺陷**
      ⇒ ⇒ **判据只问「拿到的内容对不对」**
    """
    if value is None:
        return ''
    if isinstance(value, bytes):
        return value.decode('utf-8', 'replace')
    return str(value)

# ⚠⚠⚥ **⚠ 场景表** —— ⚠ **每一行都是「同一个场景问两边」**
#:
#: ⚠ `argv`      —— 跑什么
#: ⚠ `timeout`   —— 给多少秒
#: ⚠ `judge`     —— ⚠ **对两份实现各判一次**；⚠ 两个结论必须一致
#:
#: ⚠ ⚠ **⚠ `judge` 收到的是【规范化后的结论】**（⚠ 共享实现 → `dict`；
#:   ⚠ 自包含副本 → `(out, err)` 元组）⇒ ⇒ **判据只管结论，不管形状**
SCENARIOS = (
    {
        'name': '成功 ⇒ 输出被拿到',
        'argv': [PY, '-c', "print('hello')"],
        'timeout': 10,
        'judge': lambda shared_result, copy_result: (
            shared_result['ran'] is True
            and 'hello' in _text(shared_result['stdout'])
            and copy_result[0] is not None
            and 'hello' in _text(copy_result[0])),
    },
    {
        'name': '退出码非 0 ⇒ 输出【仍然】被拿到（⚠ 跑过了就是跑过了）',
        'argv': [PY, '-c', "import sys; sys.stdout.write('out'); sys.exit(3)"],
        'timeout': 10,
        'judge': lambda shared_result, copy_result: (
            shared_result['ran'] is True
            and 'out' in _text(shared_result['stdout'])
            and copy_result[0] is not None
            and 'out' in _text(copy_result[0])),
    },
    {
        'name': '超时 ⇒ 立刻返回 ＋ 输出为空（⚠ 不许挂住）',
        'argv': [PY, '-c', 'import time; time.sleep(30)'],
        'timeout': 0.5,
        'judge': lambda shared_result, copy_result: (
            shared_result['status'] == shared.STATUS_TIMEOUT
            and shared_result['ran'] is False
            and not _text(shared_result['stdout'])
            and copy_result == (None, None)),
    },
    {
        'name': '进程压根起不来 ⇒ 判失败（⚠ 不许折成「超时」也不许折成「跑过了」）',
        'argv': [os.path.join(os.sep, 'nonexistent', 'no-such-binary-xyz')],
        'timeout': 5,
        'judge': lambda shared_result, copy_result: (
            shared_result['ran'] is False
            and shared_result['status'] != shared.STATUS_OK
            and copy_result == (None, None)),
    },
)


class BoundedImplementationsAgree(unittest.TestCase):
    """⚠ **同一组场景 ⇒ 两份实现的结论必须一致**。"""

    def _run_shared(self, argv, timeout):
        return shared.run_bounded(argv, timeout=timeout)

    def _run_copy(self, argv, timeout):
        # ⚠ 自包含副本回 `(out, err)`（⚠ 形状不同 ⇒ 判据只看结论）
        return health._run_bounded(argv, timeout)

    def test_the_scenario_list_is_not_empty(self):
        """⚠⚠⚥ **⚠ 判据自己必须有效** —— ⚠ 场景一个都没有 ⇒ 这条断言等于没写。"""
        self.assertGreaterEqual(len(SCENARIOS), 4)

    def test_both_implementations_exist(self):
        """⚠ **判据不许钉住一个不存在的东西**（⚠ 两个副本都得在）。"""
        self.assertTrue(callable(getattr(shared, 'run_bounded', None)))
        self.assertTrue(callable(getattr(health, '_run_bounded', None)))

    def test_both_implementations_agree_on_every_scenario(self):
        """⚠⚠⚥⚠▣ **⚠ 逐场景判两边**（⚠ **结论必须一致** ⇒ 不一致就是分叉）。"""
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario['name']):
                started = time.monotonic()
                shared_result = self._run_shared(scenario['argv'], scenario['timeout'])
                copy_result = self._run_copy(scenario['argv'], scenario['timeout'])
                elapsed = time.monotonic() - started
                self.assertTrue(
                    scenario['judge'](shared_result, copy_result),
                    '⚠⚠⚥⚠▣ **两份有界实现的结论不一致**（⚠ 场景：%s）\n'
                    '  共享实现 ⇒ %r\n  自包含副本 ⇒ %r'
                    % (scenario['name'], shared_result, copy_result))
                # ⚠⚠⚥ **⚠ 超时场景必须【立刻】返回**（⚠ 挂住 = 巡检器挂住 = 假绿来源）
                if scenario['timeout'] < 1:
                    self.assertLess(
                        elapsed, 10,
                        '⚠⚠⚥⚠▣ **超时后没有立刻返回**（⚠ 场景：%s · 用了 %.1fs）'
                        % (scenario['name'], elapsed))

    def test_the_timeout_scenario_actually_times_out(self):
        """⚠⚠⚥ **⚠ 判据自己必须有效** —— ⚠ 「超时」场景得真的超时。

        ⚠ **否则**：⚠ 上面那条可能只是因为「进程秒退」而绿 ⇒ ⇒ **它什么也没钉住**。
        """
        scenario = next(s for s in SCENARIOS if s['timeout'] < 1)
        result = self._run_shared(scenario['argv'], scenario['timeout'])
        self.assertEqual(result['status'], shared.STATUS_TIMEOUT)
        self.assertIs(result['ran'], False)


class NoPosixTrapShapes(unittest.TestCase):
    """⚠⚠⚥ **⚠ 形状层的钉子已经在仓里**（⚠ `test_bounded_subprocess_contract.py`）。

    ⚠ **这里只补一条【边界】**：⚠ 那份合同测试扫的是**仓内代码**，
    ⚠ **而 release 快照里的自包含副本【也在它的射程内】**（⚠ `ops/` 已被登记为带债）
    ⇒ ⇒ **本层只做一件事**：⚠ **确认那份副本【确实还在】**（⚠ 不许悄悄消失）
    """

    def test_the_release_copy_is_still_present_and_bounded(self):
        """⚠ **两份实现必须都还在**（⚠ 判据不许钉住一个不存在的东西）。"""
        source = (OPS / 'health.py').read_text(encoding='utf-8')
        self.assertIn('def _run_bounded(', source)
        self.assertIn('proc.kill()', source)
        self.assertIn('proc.wait(timeout=', source)


if __name__ == '__main__':
    unittest.main()

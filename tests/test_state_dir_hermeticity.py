"""**「合同测试不许写真实状态目录」**的合同测试（§5.170）。

⚠⚠⚥⚠▣ **这一波问的是「合同测试自己有没有在写真机」** ——
⚠ **实测（§5.170 的复盘）**：⚠ 真包目录 `~/.local/state/work-agent/daily-readings/`
里 ⚠ **有 2 份包来自临时树**（⚠ `/private/var/folders/…/T/s51-S5154_06…`）
⇒ ⇒ **⇒ 那是【变异跑】写进去的**
⇒ ⇒ **⇒ 根因**：`tests/test_daily_readings.py` 里那句
`READINGS.main(['--only', 'no-such-audit'])` ⚠ **既没 `--no-write`、也没 `--out`**
⇒ ⇒ **平时靠「早退」侥幸没写** ⇒ ⇒ **而 `--only` 一旦失效（⚠ 变异跑正是这么干的）
⇒ ⇒ 35 条体检全跑 ⇒ ⇒ **整包写进真机目录**
⇒ ⇒ **⇒ 于是【回执的比较对象】被污染** ⇒ ⇒ **⇒ 回执报的「读数变了」混进了根本不是读数变化的差异**

⚠⚠⚥ **⚠ 所以这一条判据钉的是【形状】，不是【行为】** ——
⚠ **hermetic 要靠隔离，不靠行为巧合**（⚠ ⚠ “恰好没写” ≠ “不许写”）
⇒ ⇒ ⚠ **形状判据一律用 AST**（⚠ 按文本判会假红：注释里解释「为什么」就把自己弄红）
⇒ ⇒ ⚠ **同族**：`tests/test_bounded_subprocess_contract.py`（⚠ `subprocess.run(timeout=)` 的形状判据）

⚠ **只读**：⚠ 只读 `tests/` 下的源码 ⇒ ⇒ **不跑任何体检、不写任何东西**
⚠ ⇒ ⇒ CI 上恒绿（⚠ hermetic）
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = ROOT / 'tests'

#: ⚠⚠⚥ **⚠ 会写【仓外状态目录】的脚本**（⚠ 逐条写明理由 ⇒ ⇒ 不是「看起来会写」）
#:
#: ⚠ **为什么要有这张表** —— ⚠ **合同测试一调它们 ⇒ ⇒ 就可能写真机**
#: ⇒ ⇒ ⚠ **⇒ 而真包目录是【回执的输入】** ⇒ ⇒ **⇒ 污染它 ⇒ ⇒ 回执就在比垃圾**
STATE_WRITING_SCRIPTS = {
    'daily_readings': '⚠ 读数包落在 `~/.local/state/work-agent/daily-readings/`（⚠ 仓外）'
                      '⇒ ⇒ **那是回执的输入** ⇒ ⇒ **污染它 ⇒ ⇒ 回执就在比垃圾**',
    'documents_change_audit': '⚠ 基线落在 `~/.local/state/work-agent/baselines/unit-domain/`'
                              '（⚠ 仓外）⇒ ⇒ 同族',
    'opt_in_faces': '⚠ §5.171：观测产物落在 `~/.local/state/work-agent/face-observations/`'
                    '（⚠ 仓外）⇒ ⇒ **那是「基线 vs 今天」的输入**'
                    '⇒ ⇒ **污染它 ⇒ ⇒ 基线对账就在比垃圾**',
    'declaration_drift_sweep': '⚠ §5.172：采集快照落在'
                               '`~/.local/state/work-agent/declaration-faces/`'
                               '（⚠ 仓外）⇒ ⇒ **那是「红的归因」的输入**'
                               '⇒ ⇒ **污染它 ⇒ ⇒ 归因就在比垃圾**',
}

#: ⚠ **显式声明「不许写」的旗标**（⚠ 形状判据认它）
WRITE_GUARD = '--no-write'


def _module_aliases(tree):
    """⚠ **把这个测试文件里的别名映射回模块名**（⚠ `import x as Y` ⇒ ⇒ `Y` → `x`）。"""
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out[alias.asname or alias.name.split('.')[0]] = alias.name.split('.')[-1]
        elif isinstance(node, ast.ImportFrom):
            if not node.module:
                continue
            for alias in node.names:
                out[alias.asname or alias.name] = node.module.split('.')[-1]
    return out


def _string_constants(node):
    """⚠ **这个调用里出现的全部字符串字面量**（⚠ 含关键字参数里的）。"""
    out = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            out.add(child.value)
    return out


class StateDirHermeticityContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **合同测试不许写真实状态目录**（⚠ §5.170）。"""

    def _test_files(self):
        return sorted(TESTS_DIR.glob('test_*.py'))

    def test_the_table_is_not_empty(self):
        """⚠ **那张表不许是空的**（⚠ 空表 ⇒ ⇒ 这条判据什么都不管）。"""
        self.assertGreater(len(STATE_WRITING_SCRIPTS), 0)
        for name, reason in STATE_WRITING_SCRIPTS.items():
            with self.subTest(script=name):
                self.assertTrue(reason.strip(), '⚠ %s 没写理由' % name)

    def test_the_state_writing_scripts_exist(self):
        """⚠ **表里点名的脚本必须真的存在**（⚠ 不许点名一个不存在的东西）。"""
        for name in STATE_WRITING_SCRIPTS:
            with self.subTest(script=name):
                self.assertTrue((ROOT / 'scripts' / ('%s.py' % name)).is_file())

    def test_no_contract_test_calls_a_state_writing_entry_without_saying_no_write(self):
        """⚠⚠⚥⚠▣ **形状判据**：⚠ 凡调【会写文件的脚本】的 `main()` ⇒ ⇒ 必须带 `--no-write`。

        ⚠ **⚠ 为什么只要 `--no-write`、不要「把落点指向夹具」** ——
        ⚠ 「落点指向夹具」要看**值**（⚠ 机器判不了）⇒ ⇒ 「不许写」是**声明式**的
        ⇒ ⇒ ⚠ **⇒ 判据才钉得住** ⇒ ⇒ **⇒ 隔离不许靠人记**
        """
        offenders = []
        for path in self._test_files():
            tree = ast.parse(path.read_text(encoding='utf-8'))
            aliases = _module_aliases(tree)
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == 'main'):
                    continue
                base = node.func.value
                if not isinstance(base, ast.Name):
                    continue
                module = aliases.get(base.id)
                if module not in STATE_WRITING_SCRIPTS:
                    continue
                if WRITE_GUARD not in _string_constants(node):
                    offenders.append('%s:%d · %s.main(...) 没带 %s'
                                     % (path.name, node.lineno, base.id, WRITE_GUARD))
        self.assertEqual(offenders, [],
                         '⚠⚠⚥ **合同测试会写真机状态目录**：\n' + '\n'.join(offenders))

    def test_the_offending_call_was_fixed(self):
        """⚠⚠⚥⚠▣ **⚠ 那个具体的破口不许复活**（⚠ §5.170 的事故现场）。

        ⚠ **原来那句**：`READINGS.main(['--only', 'no-such-audit'])`
        ⚠ **⇒ ⇒ 平时靠早退侥幸没写 · 而 `--only` 一旦失效就写真机**
        """
        path = TESTS_DIR / 'test_daily_readings.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        unguarded = []
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == 'main'):
                continue
            constants = _string_constants(node)
            if '--only' in constants and WRITE_GUARD not in constants:
                unguarded.append(node.lineno)
        self.assertEqual(unguarded, [],
                         '⚠⚠⚥ `--only` 那句又不带 %s 了（行 %s）' % (WRITE_GUARD, unguarded))

    def test_the_default_out_dirs_are_outside_the_repo(self):
        """⚠ **真仓断言**：⚠ 那几个脚本的默认落点不许在仓内（⚠ 不然「污染」会变成「入库」）。"""
        import sys
        sys.path.insert(0, str(ROOT / 'scripts'))
        import daily_readings
        import documents_change_audit
        import opt_in_faces
        import declaration_drift_sweep
        for label, raw in (('daily_readings', daily_readings.DEFAULT_OUT_DIR),
                           ('documents_change_audit',
                            documents_change_audit.DEFAULT_BASELINE_DIR),
                           ('opt_in_faces', opt_in_faces.DEFAULT_OBS_DIR),
                           ('declaration_drift_sweep',
                            declaration_drift_sweep.DEFAULT_COLLECT_DIR)):
            with self.subTest(script=label):
                try:
                    Path(raw).expanduser().relative_to(ROOT)
                except ValueError:
                    continue
                self.fail('⚠ %s 的默认落点在仓内：%s' % (label, raw))


if __name__ == '__main__':
    unittest.main()

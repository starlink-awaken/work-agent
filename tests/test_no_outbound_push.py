"""**「合同测试不许外发（推送）」**的合同测试（§5.176）。

⚠⚠⚥⚠ **这一波问的是「合同测试自己有没有在往外发东西」** ——
⚠ **实测（2026-11-08 体检波）**：我给 `scripts/sched_health_check.py` 的新函数补合同测试时，
⚠ 第一版**直接调 `main()`** ⇒ ⇒ 生产路径命中问题会调 `scripts/push_alert.sh`
⚠ ⇒ ⇒ **真的往手机推了 Bark**（⚠ `.secrets/push-url` 存在时推送会真的发出去）
⚠ ⇒ ⇒ **⇒ 手机可能收到过几条「调度链重复条目告警」**
⚠ ⇒ ⇒ **⇒ 根因不是「测试不 hermetic」这么笼统** —— ⚠⚠⚥
⚠ **仓内已有的是「不许写真实状态目录」那条 hermeticity 约定**
（⚠ `tests/test_state_dir_hermeticity.py`）⇒ ⇒ **它只管【落盘】，不管【外发】**
⚠ ⇒ ⇒ **⇒ 外发这条口径当时只靠人记** ⇒ ⇒ **⇒ 本测试就是把它钉成形状**

⚠ **只读**：⚠ 只读 `tests/` 下的源码 ⇒ ⇒ **不跑任何体检、不写任何东西、不推任何东西**
⚠ ⇒ ⇒ CI 上恒绿（⚠ hermetic）

⚠⚠⚥ **为什么判据一律用 AST**（⚠ 沿用同族的规矩）：
⚠ **按文本判会假红** —— ⚠ 注释里解释「为什么」就把自己弄红 ⇒ ⇒ **只钉形状**。
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = ROOT / 'tests'

#: ⚠⚠⚥ **会【往外发】的脚本名**（⚠ 命中即违规 ⇒ ⇒ 合同测试不许拿它去发东西）
PUSH_SCRIPT_MARKER = 'push_alert'

#: ⚠⚠⚥ **有「推送出口」的守卫模块**（⚠ 调它的 `main()` ⇒ ⇒ 就可能真推 ⇒ ⇒ 必须先封出口）
PUSHABLE_GUARDS = {'sched_health_check'}


def _docstring_nodes(tree: ast.AST) -> set[int]:
    """收集所有 docstring 的节点 id（模块/类/函数的第一个表达式语句）⇒ ⇒ 判据时跳过。"""
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, 'body', None)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                if isinstance(body[0].value.value, str):
                    ids.add(id(body[0].value))
    return ids


def _imported_aliases(tree: ast.AST) -> dict[str, str]:
    """{本地别名: 模块名} —— 只认 `import X as Y` 与 `from M import X as Y`。"""
    out: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out[alias.asname or alias.name.split('.')[0]] = alias.name
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == '*':
                    continue
                out[alias.asname or alias.name] = f"{node.module}.{alias.name}" if node.module else alias.name
    return out


class NoOutboundPushFromTests(unittest.TestCase):
    """合同测试不许把推送出口当真出口用。"""

    def _test_files(self) -> list[Path]:
        return sorted(TESTS_DIR.glob('*.py'))

    def test_no_test_references_the_push_script_by_path(self):
        """⚠ 任何测试都**不许**引用推送脚本路径 ⇒ ⇒ 想测推送分支必须【封出口】而不是真发。

        ⚠ **本文件自身豁免**（⚠ 它必须**写出**自己禁的那个名字 ⇒ ⇒ 否则自己把自己弄红）
        ⇒ ⇒ 豁免只限这一个文件 ⇒ ⇒ **其它任何测试文件出现该名字即违规**。
        """
        offenders: list[str] = []
        for path in self._test_files():
            if path.name == Path(__file__).name:
                continue
            tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
            skip = _docstring_nodes(tree)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if id(node) in skip:
                        continue
                    if PUSH_SCRIPT_MARKER in node.value:
                        offenders.append(f"{path.name}:{node.lineno}")
        self.assertEqual(
            offenders, [],
            '⚠⚠⚥ 合同测试不许引用推送脚本（⚠ 那会真往手机推）⇒ ⇒ 请改成封出口：%s' % offenders,
        )

    def test_tests_calling_pushable_guard_main_must_neutralize_push(self):
        """⚠ 调「有推送出口的守卫」的 `main()` ⇒ ⇒ **必须同时把 PUSH 指向不存在的路径**。"""
        offenders: list[str] = []
        for path in self._test_files():
            source = path.read_text(encoding='utf-8')
            tree = ast.parse(source, filename=str(path))
            aliases = _imported_aliases(tree)
            guarded = {alias for alias, mod in aliases.items()
                       if mod.split('.')[-1] in PUSHABLE_GUARDS}
            if not guarded:
                continue
            calls_main = any(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == 'main'
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in guarded
                for node in ast.walk(tree))
            if not calls_main:
                continue
            neutralized = any(
                isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Attribute) and t.attr == 'PUSH'
                        and isinstance(t.value, ast.Name) and t.value.id in guarded
                        for t in node.targets)
                for node in ast.walk(tree))
            if not neutralized:
                offenders.append(path.name)
        self.assertEqual(
            offenders, [],
            '⚠⚠⚥ 调有推送出口的守卫 main() 却没有封 PUSH ⇒ ⇒ 会真推：%s' % offenders,
        )


if __name__ == '__main__':
    unittest.main()

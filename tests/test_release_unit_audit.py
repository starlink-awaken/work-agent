"""**发布单元 ⇄ 依赖闭包 审计的合同测试**（§5.126）。

⚠⚠⚥⚠▣ **这一波问的是「每份清单，够不够装出【一个能跑的东西】」** ——

⚠ `scripts/release_unit_audit.py` 审的是**按【安装单元】算的依赖闭包**
⚠ **⇒ ⇒ 而 §5.125 证明了「照清单发布出来是坏的」**
⚠ **⇒ ⇒ ⚠ 而这一波补上【另一半】：⚠ 那两份清单【互不知道对方】，⚠ 且【一致地缺同一个依赖】**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的八条纪律** ——

① **两份清单都不许在本仓复制一份**（⚠ 发布器那份 ＋ 安装器那份 ⇒ ⇒ 都得从源码里读）
② **安装器的清单不许复制**（⚠ 它的形态只认三种 ⇒ ⇒ 认不出来 ⇒ **不可判**，⚠ 不是猜）
③ **⚠⚠⚥【差集】抓不到【两边一致地缺】**（⚠ ⚠ **这是本波最核心的一条**）
   ⇒ ⇒ **⇒ 「清单对得上」不等于「清单够」** ⇒ ⇒ **只有闭包那一层抓得住**
④ **按【安装单元】算闭包**（⚠ 不许拿「发布器那份」当所有单元的清单）
⑤ **闭包口径【复用】§5.125 那把尺子**（⚠ 唯一实现不许复制）
⑥ **闭包缺口只许缩不许长**（⚠ 真仓断言：实测 ＝ 已登记）
⑦ **不可判不许折成 0 / False**（⚠ 读不到的安装器、认不出来的形态 ⇒ ⇒ 不可判）
⑧ **只读**（⚠ 不写任何文件、不发布、不改任何清单、不执行任何脚本）

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带安装器 ＋ 夹具仓 ＋ **注入的两份清单** ⇒ ⇒ **不读机器状态**
⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'release_closure_audit.py'
UNIT_SCRIPT = ROOT / 'scripts' / 'release_unit_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module(UNIT_SCRIPT, 'release_unit_audit')
CLOSURE = load_module(SCRIPT, 'release_closure_audit')


# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

#: ⚠ **⚠ 夹具的安装器**（⚠ ⚠ **⚠ 必须与真仓同形**）
#: ⚠ **① `required` 只在【else 分支】里赋值**（⚠ ⚠ **⚠ 那正是真仓的形状**）
#: ⚠ **② 而那个分支嵌在【一个与 `suffix` 无关的 `if`】里面**
#: ⚠ **③ 而 `GATEWAY_RELEASE_FILES` 与【注入的发布器清单】完全一样**
#: ⚠ **　　⇒ ⇒ 差集【为空】，⚠ 而【两份一致地缺】同一个依赖**（⚠ ⭐ 本波最核心的形状）
FIXTURE_INSTALLER = '''"""Fixture installer."""
from __future__ import annotations
from pathlib import Path

GATEWAY_RELEASE_FILES = (
    'pkg/gateway.py',
    'pkg/helper.py',
)

MONITOR_SCRIPTS = {
    'health': 'pkg/health.py',
    'snapshot': 'pkg/snapshot.py',
    'gateway': 'pkg/gateway.py',
}


def plan_agent(suffix, *, home=None):
    """Fixture: required is assigned only inside the else branch."""
    path = Path(home or '/tmp')
    if path.exists() or path.is_symlink():
        return {'mode': 'existing'}
    else:
        if suffix == 'gateway':
            required = list(GATEWAY_RELEASE_FILES)
        else:
            required = [f'pkg/{suffix}.py']
            if suffix == 'health':
                required += ['pkg/helper.py', 'pkg/config.json']
        return {'mode': 'fresh', 'required': required}
'''

#: ⚠ **⚠ 夹具：认不出来的 `required` 表达式**（⚠ ⇒ ⇒ 必须报【不可判】）
FIXTURE_INSTALLER_OPAQUE = '''"""Fixture installer with an opaque required expression."""
from __future__ import annotations

GATEWAY_RELEASE_FILES = ('pkg/gateway.py',)

MONITOR_SCRIPTS = {'gateway': 'pkg/gateway.py'}


def build_required(suffix):
    return ['pkg/' + suffix + '.py']


def plan_agent(suffix, *, home=None):
    required = build_required(suffix)
    return {'required': required}
'''

#: ⚠ **⚠ 夹具：另一种认不出来的 `required` 表达式**（⚠ BinOp ⇒ ⇒ 不可判）
FIXTURE_INSTALLER_BINOP = '"""Fixture installer with a BinOp required expression."""\nfrom __future__ import annotations\n\nGATEWAY_RELEASE_FILES = (\'pkg/gateway.py\',)\n\nMONITOR_SCRIPTS = {\'gateway\': \'pkg/gateway.py\'}\n\n\ndef plan_agent(suffix, *, home=None):\n    required = [\'pkg/\' + suffix + \'.py\']\n    return {\'required\': required}\n'

#: ⚠ **⚠ 夹具：一条已知赋值 ＋ 一条【认不出来】的赋值**（⚠ ⇒ ⇒ 必须整体不可判）
#: ⚠ ⚠ **⚠ 为什么要它**：⚠ 「部分已知」最容易被折成【只报已知的那一半】
#: ⚠ ⇒ ⇒ **而那会让「闭包完整」变成【假绿】**
FIXTURE_INSTALLER_PARTIAL_UNKNOWN = '''"""Fixture installer: one known assignment, then an opaque one."""
from __future__ import annotations
from pathlib import Path

GATEWAY_RELEASE_FILES = ('pkg/gateway.py',)

MONITOR_SCRIPTS = {'health': 'pkg/health.py'}


def build_required(suffix):
    return ['pkg/' + suffix + '.py']


def plan_agent(suffix, *, home=None):
    path = Path(home or '/tmp')
    if path.exists() or path.is_symlink():
        return {'mode': 'existing'}
    else:
        required = [f'pkg/{suffix}.py']
        required = build_required(suffix)
        return {'mode': 'fresh', 'required': required}
'''

#: ⚠ **⚠ 夹具：`required` 的赋值藏在【循环】里**（⚠ ⇒ ⇒ 必须不可判）
FIXTURE_INSTALLER_LOOP = '''"""Fixture installer: a required assignment hidden in a loop."""
from __future__ import annotations
from pathlib import Path

GATEWAY_RELEASE_FILES = ('pkg/gateway.py',)

MONITOR_SCRIPTS = {'health': 'pkg/health.py'}


def plan_agent(suffix, *, home=None):
    path = Path(home or '/tmp')
    if path.exists() or path.is_symlink():
        return {'mode': 'existing'}
    else:
        required = [f'pkg/{suffix}.py']
        for name in ('pkg/helper.py',):
            required = [name]
        return {'mode': 'fresh', 'required': required}
'''

#: ⚠ **⚠ 夹具：同一份清单里【同一个文件出现两次】**（⚠ ⇒ ⇒ 必须去重）
FIXTURE_INSTALLER_DUPLICATE = '''"""Fixture installer: the same file listed twice."""
from __future__ import annotations
from pathlib import Path

GATEWAY_RELEASE_FILES = ('pkg/gateway.py', 'pkg/helper.py', 'pkg/helper.py')

MONITOR_SCRIPTS = {'gateway': 'pkg/gateway.py'}


def plan_agent(suffix, *, home=None):
    path = Path(home or '/tmp')
    if path.exists() or path.is_symlink():
        return {'mode': 'existing'}
    else:
        required = list(GATEWAY_RELEASE_FILES)
        return {'mode': 'fresh', 'required': required}
'''

#: ⚠ **⚠ 夹具：安装器那份清单【比发布器那份多一个文件】**（⚠ ⇒ ⇒ 差集
#: ⚠ **非退化** ⇒ ⇒ **⇒ 差集那半边逻辑才真的被测到**）
#: ⚠ ⚠ **⚠ 为什么要它**：⚠ 原先那个夹具两份清单【完全相同】
#: ⚠ ⇒ ⇒ **差集两个方向都是空** ⇒ ⇒ **⇒ 那段逻辑从没被非退化地走过**
#: ⚠ ⇒ ⇒ **⇒ 变异跑出来「差集只算一个方向 ⇒ 没人抓住」**（⚠ 那不是变异无效，
#: ⚠ **是那段代码没人测**）
FIXTURE_INSTALLER_EXTRA = '''"""Fixture installer: its gateway list has one extra file."""
from __future__ import annotations
from pathlib import Path

GATEWAY_RELEASE_FILES = (
    'pkg/gateway.py',
    'pkg/helper.py',
    'pkg/extra.py',
)

MONITOR_SCRIPTS = {
    'health': 'pkg/health.py',
    'snapshot': 'pkg/snapshot.py',
    'gateway': 'pkg/gateway.py',
}


def plan_agent(suffix, *, home=None):
    path = Path(home or '/tmp')
    if path.exists() or path.is_symlink():
        return {'mode': 'existing'}
    else:
        if suffix == 'gateway':
            required = list(GATEWAY_RELEASE_FILES)
        else:
            required = [f'pkg/{suffix}.py']
        return {'mode': 'fresh', 'required': required}
'''

#: ⚠ **⚠ 夹具的发布器：docstring 里提了一句文件名，⚠ 但代码里【不写】**
#: ⚠ ⚠ **⚠ 这是 §5.65 的坑的【最小复现】** —— ⚠ docstring 在 AST 里
#: ⚠ **也是**一个 `Constant` 节点 ⇒ ⇒ ⇒ **不排除它 ⇒ 「会不会写」就是假阳**
FIXTURE_PUBLISHER_DOCSTRING_ONLY = '''"""Fixture publisher.

This module mentions reviewed-source-manifest.json in its docstring only.
"""
from __future__ import annotations


def publish(root):
    """Write a release."""
    return {'written': []}
'''

#: ⚠ **⚠ 夹具的发布器：【函数 docstring】里提了一句文件名**（⚠ 代码里不写）
#: ⚠ ⚠ **⚠ 为什么要它**：⚠ docstring 的排除若只覆盖【模块级】
#: ⚠ ⇒ ⇒ **函数 / 类的 docstring 就没被排除** ⇒ ⇒ **⇒ 「会写」变假阳**
FIXTURE_PUBLISHER_FUNC_DOCSTRING_ONLY = '''"""Fixture publisher: the filename appears in a function docstring."""
from __future__ import annotations


def publish(root):
    """Write the reviewed-source-manifest.json for this release."""
    return {'written': []}
'''

#: ⚠ **⚠ 夹具的发布器：代码里【真的写】那个文件名**
FIXTURE_PUBLISHER_WRITES = '''"""Fixture publisher."""
from __future__ import annotations

EVIDENCE_NAME = 'reviewed-source-manifest.json'


def publish(root):
    return {'written': [EVIDENCE_NAME]}
'''

#: ⚠ **夹具的仓内文件**（⚠ ⚠ **⚠ `dep_missing` 仓内存在、⚠ 但不在任何一份清单里**）
FIXTURE_FILES = {
    'pkg/gateway.py': 'import helper\nimport dep_missing\n\nVALUE = 1\n',
    'pkg/helper.py': 'VALUE = 2\n',
    'pkg/dep_missing.py': 'VALUE = 3\n',
    'pkg/health.py': 'import helper\n\nVALUE = 4\n',
    'pkg/snapshot.py': 'VALUE = 5\n',
    'pkg/config.json': '{}\n',
}

#: ⚠ **⚠ 注入的【发布器那份】清单**（⚠ ⚠ **⚠ 与 `GATEWAY_RELEASE_FILES` 一模一样**）
FIXTURE_PUBLISHER_MANIFEST = (
    'pkg/gateway.py',
    'pkg/helper.py',
)


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 安装器 ＋ 仓 ＋ 注入的清单）。"""

    def __init__(self, base, installer_source=FIXTURE_INSTALLER):
        self.base = Path(base)
        self.repo = self.base / 'repo'
        (self.repo / 'pkg').mkdir(parents=True)
        for rel, body in FIXTURE_FILES.items():
            (self.repo / rel).write_text(body, encoding='utf-8')
        self.installer = self.base / 'install-monitor.py'
        self.installer.write_text(installer_source, encoding='utf-8')

    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'installer_path': str(self.installer),
                  'manifest': FIXTURE_PUBLISHER_MANIFEST}
        params.update(kwargs)
        return AUDIT.audit(**params)

    def publisher(self, source, name='build-release.py'):
        """⇒ 造一个【发布器】夹具（⚠ 可注入 ⇒ 判据不写死路径）。"""
        path = self.base / name
        path.write_text(source, encoding='utf-8')
        return str(path)

    def unit(self, data, suffix):
        for entry in data['units']:
            if entry['suffix'] == suffix:
                return entry
        return None


def write_installer(base, source, name):
    """⇒ 在 ``base`` 下写一个安装器夹具（⚠ 可注入 ⇒ 判据不写死路径）。"""
    path = Path(base) / name
    path.write_text(source, encoding='utf-8')
    return str(path)


def tree_state(root):
    """⇒ 目录指纹（⚠ 用来证明「只读」）。"""
    out = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            out[path.relative_to(root).as_posix()] = path.stat().st_size
    return out


# ══════════════════════════════════════════════════════════════
#  ① 安装器那份清单（⚠ 读出来，不复制）
# ══════════════════════════════════════════════════════════════

class TestInstallerListIsRead(unittest.TestCase):
    """⚠ **⚠ 安装器的清单必须【读】出来，⚠ 不是【写】出来**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_gateway_list_is_read_from_the_installer(self):
        """⚠⚠⚥ **⚠ `GATEWAY_RELEASE_FILES` 从安装器的源码里读**。"""
        consts = AUDIT.module_constants(str(self.fx.installer))
        self.assertEqual(tuple(consts['GATEWAY_RELEASE_FILES']),
                         ('pkg/gateway.py', 'pkg/helper.py'))

    def test_the_monitor_scripts_are_read_from_the_installer(self):
        consts = AUDIT.module_constants(str(self.fx.installer))
        self.assertEqual(sorted(consts['MONITOR_SCRIPTS']),
                         ['gateway', 'health', 'snapshot'])

    def test_the_required_list_is_derived_per_suffix(self):
        """⚠⚠⚥ **⚠ 每个单元的清单都从它的源码里求出来**。"""
        self.assertEqual(
            AUDIT.required_for_suffix(str(self.fx.installer), 'gateway'),
            ['pkg/gateway.py', 'pkg/helper.py'])
        self.assertEqual(
            AUDIT.required_for_suffix(str(self.fx.installer), 'health'),
            ['pkg/health.py', 'pkg/helper.py', 'pkg/config.json'])
        self.assertEqual(
            AUDIT.required_for_suffix(str(self.fx.installer), 'snapshot'),
            ['pkg/snapshot.py'])

    def test_an_opaque_required_expression_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 认不出来的形态 ⇒ ⇒ 不可判**（⚠ 不是猜，⚠ 不是空）。"""
        installer = self.base_installer(FIXTURE_INSTALLER_OPAQUE)
        self.assertIsNone(AUDIT.required_for_suffix(installer, 'gateway'))

    def test_a_binop_required_expression_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 认不出来的形态 ⇒ ⇒ 不可判**（⚠ 不是猜，⚠ 不是空）。

        ⚠ **⚠ 真仓用的是 f-string（⚠ `JoinedStr`）⇒ ⇒ 换一种写法就报不可判**
        ⚠ **⇒ ⇒ 那正是「形态变了就说出来」的保证**
        """
        installer = self.base_installer(FIXTURE_INSTALLER_BINOP)
        self.assertIsNone(AUDIT.required_for_suffix(installer, 'gateway'))

    def base_installer(self, source):
        path = Path(self.tmp.name) / ('opaque-%d.py' % len(source))
        path.write_text(source, encoding='utf-8')
        return str(path)

    def test_a_partially_unknown_list_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 部分已知 ＋ 部分未知 ⇒ ⇒ 整体不可判**。

        ⚠⚠⚥ **⚠ 为什么不许只报已知的那一半**：⚠ 那会让「闭包完整」变成
        ⚠ **假绿** —— ⚠ ⚠ **「我不知道另一半」≠「另一半没问题」**
        ⇒ ⇒ ⇒ **⇒ 必须整体报不可判**。
        """
        installer = write_installer(self.tmp.name,
                                    FIXTURE_INSTALLER_PARTIAL_UNKNOWN,
                                    'partial.py')
        self.assertIsNone(AUDIT.required_for_suffix(installer, 'health'))

    def test_a_required_assignment_inside_a_loop_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 循环里藏的 `required` 赋值 ⇒ ⇒ 不可判**。

        ⚠ **⚠ 那一支当前【没有任何测试走过】** ⇒ ⇒ **⇒ 改了它没人知道**
        ⇒ ⇒ ⇒ **⇒ 必须钉住**（⚠ §5.114 的老教训：不可判不许折成 0）。
        """
        installer = write_installer(self.tmp.name,
                                    FIXTURE_INSTALLER_LOOP,
                                    'loop.py')
        self.assertIsNone(AUDIT.required_for_suffix(installer, 'health'))

    def test_a_duplicated_file_is_deduplicated(self):
        """⚠⚠⚥⚠▣ **⚠ 清单 ＝ 集合**（⚠ 同一个文件不许出现两次）。

        ⚠ **⚠ 真仓那句 `set(required) - set(reviewed_hashes)` 就是集合口径**
        ⇒ ⇒ **⇒ 判据这边也得是同一口径**。
        """
        installer = write_installer(self.tmp.name,
                                    FIXTURE_INSTALLER_DUPLICATE,
                                    'duplicate.py')
        self.assertEqual(
            AUDIT.required_for_suffix(installer, 'gateway'),
            ['pkg/gateway.py', 'pkg/helper.py'])

    def test_a_missing_installer_is_undetermined(self):
        """⚠⚠⚥ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「零个单元」）。"""
        data = self.fx.audit(installer_path=str(Path(self.tmp.name) / 'nope.py'))
        self.assertEqual(data['summary']['units_read'], 0)
        self.assertEqual(data['summary']['units_total'], 0)
        self.assertEqual(data['summary']['units_undetermined'], 1)
        self.assertIsNone(data['summary']['installer_gateway_total'])


# ══════════════════════════════════════════════════════════════
#  ② 按单元的闭包
# ══════════════════════════════════════════════════════════════

class TestUnitClosure(unittest.TestCase):
    """⚠ **⚠ 每个安装单元的依赖闭包**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_gateway_unit_has_one_gap(self):
        data = self.fx.audit()
        unit = self.fx.unit(data, 'gateway')
        self.assertEqual(unit['state'], 'READ')
        gaps = {(g['importer'], g['module']) for g in unit['gaps']}
        self.assertEqual(gaps, {('pkg/gateway.py', 'dep_missing')})

    def test_the_gap_names_the_repo_path(self):
        data = self.fx.audit()
        unit = self.fx.unit(data, 'gateway')
        gap = unit['gaps'][0]
        self.assertEqual(gap['repo_paths'], ['pkg/dep_missing.py'])
        self.assertIs(gap['in_manifest'], False)

    def test_the_health_unit_is_complete(self):
        """⚠⚠⚥ **⚠ 闭包齐的那一支就不许被误报**（⚠ 假红比不判更坏）。"""
        data = self.fx.audit()
        self.assertEqual(self.fx.unit(data, 'health')['gaps'], [])

    def test_the_snapshot_unit_is_complete(self):
        data = self.fx.audit()
        self.assertEqual(self.fx.unit(data, 'snapshot')['gaps'], [])

    def test_the_summary_names_the_units_with_gaps(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['units_with_gaps'], ['gateway'])
        self.assertEqual(data['summary']['unit_gaps_total'], 1)


# ══════════════════════════════════════════════════════════════
#  ③ ⭐ 「差集」抓不到「两边一致地缺」
# ══════════════════════════════════════════════════════════════

class TestDifferenceIsNotEnough(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本波最核心的一条**：⚠ **清单对得上 ≠ 清单够**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_two_lists_are_identical_yet_the_closure_is_broken(self):
        """⚠⚠⚥ **⚠ 这是本波要治的那个洞**。

        ⚠ **⚠ 两份清单【一模一样】⇒ ⇒ 差集【为空】⇒ ⇒ 「对账」是绿的**
        ⚠ **⚠ 而【两份一致地缺】同一个依赖 ⇒ ⇒ 闭包是红的**
        """
        data = self.fx.audit()
        diff = data['manifest_difference']
        self.assertEqual(diff['in_installer_only'], [])
        self.assertEqual(diff['in_publisher_only'], [])
        # ⚠⚠⚥ **⚠ 而闭包这一层【不绿】**
        self.assertEqual(data['summary']['units_with_gaps'], ['gateway'])
        self.assertEqual(data['summary']['unit_gaps_total'], 1)

    def test_the_render_says_the_difference_is_not_enough(self):
        """⚠⚠⚥ **⚠ 报告必须说清「差集绿」不等于「够」**（⚠ 别让人误读）。"""
        data = self.fx.audit()
        text = AUDIT.render(data)
        self.assertIn('差集干净 ≠ 清单够', text)

    def test_the_difference_names_the_file_only_in_the_installer(self):
        """⚠⚠⚥⚠▣ **⚠ 差集【安装器多出来】的那个方向必须被点名**。

        ⚠⚠⚥ **⚠ 为什么单独钉这一个方向**：⚠ 原先那个夹具两份清单
        ⚠ 【完全相同】⇒ ⇒ **两个方向都是空** ⇒ ⇒ **⇒ 这半边逻辑
        ⚠ 从没被非退化地测过** ⇒ ⇒ **⇒ 变异跑出来「没人抓住」**
        （⚠ **那不是变异无效，⚠ 是那段代码没人测**）。
        """
        installer = write_installer(self.tmp.name,
                                    FIXTURE_INSTALLER_EXTRA,
                                    'extra.py')
        data = self.fx.audit(installer_path=installer)
        diff = data['manifest_difference']
        self.assertEqual(diff['in_installer_only'], ['pkg/extra.py'])
        self.assertEqual(diff['in_publisher_only'], [])

    def test_the_difference_names_the_file_only_in_the_publisher(self):
        """⚠⚠⚥⚠▣ **⚠ 差集【发布器多出来】的那个方向也必须被点名**。

        ⚠ **⚠ 两个方向各钉一次**（⚠ 少一个方向 ⇒ ⇒ 那半边就是没测）
        """
        data = self.fx.audit(manifest=('pkg/gateway.py', 'pkg/helper.py',
                                        'pkg/publisher_only.py'))
        diff = data['manifest_difference']
        self.assertEqual(diff['in_publisher_only'], ['pkg/publisher_only.py'])
        self.assertEqual(diff['in_installer_only'], [])

    def test_an_unreadable_installer_is_counted_as_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到安装器 ⇒ ⇒ 【不可判】要计进 `units_undetermined`**。

        ⚠⚠⚥ **⚠ 为什么不许折成「零个单元」**：⚠ 「读不到」与「没有单元」
        ⚠ **长得一模一样** ⇒ ⇒ **⇒ 而后者是【有结论】的，⚠ 前者没有**
        ⇒ ⇒ ⇒ **⇒ 不可判不许折成 0**（⚠ §5.114 的老教训）。
        """
        data = self.fx.audit(installer_path=str(Path(self.tmp.name) / 'nope.py'))
        self.assertEqual(data['summary']['units_undetermined'], 1)
        self.assertEqual(data['summary']['units_total'], 0)
        self.assertEqual(data['summary']['units_read'], 0)


# ══════════════════════════════════════════════════════════════
#  ④ 纪律
# ══════════════════════════════════════════════════════════════

class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不写任何文件）。"""
        before = tree_state(self.tmp.name)
        self.fx.audit()
        after = tree_state(self.tmp.name)
        self.assertEqual(before, after)

    def test_the_closure_ruler_is_reused_not_copied(self):
        """⚠⚠⚥⚠▣ **⚠ 闭包口径【复用】§5.125 那把尺子**（⚠ 唯一实现不许复制）。"""
        with io.open(UNIT_SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'release_closure_audit':
                imported.update(alias.name for alias in node.names)
        self.assertIn('closure_gaps', imported)
        self.assertIn('module_index', imported)

    def test_the_publisher_manifest_is_read_from_the_publisher(self):
        """⚠⚠⚥ **⚠ 发布器那份清单不复制**（⚠ 从 §5.123 的唯一真源读）。"""
        with io.open(UNIT_SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_release_manifest_files', imported)

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ 门禁面仍是 41）。

        ⚠⚠⚥⚠▣ **⚠ 必须用 AST** —— ⚠ 文本扫会把 docstring 里的提及算进去
        （⚠ §5.65 的坑）。
        """
        with io.open(UNIT_SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        flags.append(arg.value)
        self.assertEqual([f for f in flags if f.startswith('--fail-on')], [])

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥ **⚠ 不起子进程**（⚠ 这一波全是静态分析）。"""
        with io.open(UNIT_SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in (
                    'run', 'check_output', 'check_call'):
                if isinstance(node.value, ast.Name) and node.value.id == 'subprocess':
                    bad.append(node.lineno)
        self.assertEqual(bad, [])

    def test_main_returns_zero(self):
        """⚠⚠⚥ **⚠ 只产读数、不判红 ⇒ ⇒ 永远 exit 0**。"""
        self.assertEqual(AUDIT.main(['--root', str(self.fx.repo),
                                      '--installer', str(self.fx.installer)]),
                         0)

    def test_json_output_is_parseable(self):
        """⚠⚠⚥ **⚠ `--json` 的输出必须能被机器读**（⚠ 不许混进度行）。"""
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            AUDIT.main(['--json', '--root', str(self.fx.repo),
                        '--installer', str(self.fx.installer)])
        finally:
            sys.stdout = old
        data = json.loads(buf.getvalue())
        self.assertEqual(data['audit'], 'release_unit_audit')
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_render_does_not_crash_on_an_unreadable_installer(self):
        """⚠⚠⚥ **⚠ 读不到时也要能渲染**（⚠ 不许抛异常）。"""
        data = self.fx.audit(installer_path=str(Path(self.tmp.name) / 'nope.py'))
        text = AUDIT.render(data)
        self.assertIn('不可判', text)


# ══════════════════════════════════════════════════════════════
#  ⑤ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════

#: ⚠⚠⚥⚠▣ **⚠ 已登记的单元闭包缺口**（⚠ **只许缩不许长** ⇒ 修好之后必须改这里）
#: ⚠ **⚠ 出处：`ops/studio/install-monitor.py` 里那行自认的取舍**
#: ⚠ **（「只守护已观测到的文件，⚠ 而不是所有可能的解释器 / import 依赖」）**
#: ⚠ **⇒ ⇒ 而 §5.125 实测证明那个缺口不是理论上的 —— ⚠ 它真的坏着**
KNOWN_UNIT_CLOSURE_GAPS = {
    'gateway': (),
    'health': (),
    'snapshot': (),
}


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_gateway_unit_has_no_local_import_gap(self):
        units = {unit['suffix']: unit for unit in AUDIT.audit()['units']}
        self.assertEqual(units['gateway']['state'], 'READ')
        self.assertEqual(units['gateway']['gaps'], [])

    def test_the_measured_unit_gaps_equal_the_registered_ones(self):
        """⚠⚠⚥⚠▣ **⚠ 缺口只许缩不许长**（⚠ 照 §5.119 的纪律）。

        ⚠ **⚠ 实测缺口 ＝ 已登记缺口** ⇒ ⇒ **新缺口 ⇒ CI 红 ⇒ 必须先登记**
        ⚠ **⚠ 而缺口被修掉 ⇒ CI 红 ⇒ 必须把登记删掉** ⇒ ⇒ **不许悄悄留着一条过期登记**
        """
        data = AUDIT.audit()
        for unit in data['units']:
            suffix = unit['suffix']
            self.assertIn(suffix, KNOWN_UNIT_CLOSURE_GAPS,
                          '⚠⚠⚥ **新增了一个安装单元 ⇒ 必须先登记它的清单**')
            if unit['state'] != 'READ':
                continue
            gaps = {(g['importer'], g['module']) for g in unit['gaps']}
            self.assertEqual(
                gaps, set(KNOWN_UNIT_CLOSURE_GAPS[suffix]),
                '⚠⚠⚥⚠▣ **%s 单元的闭包缺口对不上已登记的**'
                '（⚠ 新缺口 ⇒ 先登记；⚠ 修掉了 ⇒ 删登记）' % suffix)

    def test_the_installer_declares_three_units(self):
        """⚠⚠⚥ **⚠ 真仓里安装器确实声明了三个单元**（⚠ 判据没偷偷换源）。"""
        data = AUDIT.audit()
        self.assertEqual(sorted(u['suffix'] for u in data['units']),
                         ['gateway', 'health', 'snapshot'])

    def test_all_three_units_are_read(self):
        """⚠⚠⚥⚠▣ **⚠ 三个单元都读到了**（⚠ 不可判不许折成 0）。

        ⚠⚠⚥ **⚠ 为什么单独钉**：⚠ `units_read` 是【摘要里唯一说
        ⚠ 「有多少个单元的清单真的读出来了」的数** ⇒ ⇒ **折成 0 ⇒
        ⚠ 「读到了 0 个」会显得像「没有单元」**
        ⇒ ⇒ ⇒ **⇒ 不可判与零必须分开**。
        """
        data = AUDIT.audit()
        self.assertEqual(data['summary']['units_read'], 3)
        self.assertEqual(data['summary']['units_undetermined'], 0)

    def test_all_units_have_no_local_import_gaps(self):
        """三个安装单元的本地依赖闭包均无已知缺口。"""
        data = AUDIT.audit()
        by_suffix = {u['suffix']: u for u in data['units']}
        self.assertEqual(by_suffix['gateway']['gaps'], [])
        self.assertEqual(by_suffix['health']['gaps'], [])
        self.assertEqual(by_suffix['snapshot']['gaps'], [])

    def test_the_two_lists_are_nested_not_independent(self):
        """⚠⚠⚥⚠▣ **⚠ 两份清单是【包含关系】** ⇒ ⇒ **差集永远抓不到那个洞**。

        ⚠ **⚠ 这条把「为什么差集不够」钉死**：⚠ 安装器那份是发布器那份的【子集】
        ⇒ ⇒ **差集只有一个方向有东西** ⇒ ⇒ **两边一致地缺的那个，差集看不见**
        """
        data = AUDIT.audit()
        diff = data['manifest_difference']
        self.assertEqual(diff['in_installer_only'], [])
        self.assertTrue(diff['in_publisher_only'])

    def test_the_publisher_writes_the_evidence_file(self):
        """⚠⚠⚥ **⚠ 发布器会写出处证明**（⚠ §5.123 记过它写在哪）。

        ⚠ **⚠ 但真机上那个文件【压根不存在】**（⚠ `release-staging/` 都不存在）
        ⇒ ⇒ **⇒ 那套「精确清单 ＋ 逐字节校验」的机制【从没被喂过】**
        """
        data = AUDIT.audit()
        self.assertIs(data['summary']['publisher_writes_evidence'], True)

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(UNIT_SCRIPT.name.endswith('_probe.py'))

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.126', text)
        self.assertIn('release_unit_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.126', etext)
        self.assertIn('tests/test_release_unit_audit.py', atext)
        self.assertIn('tests.test_release_unit_audit', atext)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_a_docstring_mention_is_not_a_write(self):
        """⚠⚠⚥⚠▣ **⚠ docstring 里提一句文件名 ⇒ ⇒ 不等于它会写那个文件**。

        ⚠ **⚠ 这正是 §5.65 的坑** —— ⚠ docstring 在 AST 里【也是】`Constant`
        ⇒ ⇒ ⇒ **不排除它 ⇒ 这一条就是假阳**
        """
        path = self.fx.publisher(FIXTURE_PUBLISHER_DOCSTRING_ONLY)
        self.assertIs(AUDIT.publisher_writes_evidence(path), False)

    def test_a_function_docstring_mention_is_not_a_write(self):
        """⚠⚠⚥⚠▣ **⚠ 函数 docstring 里提一句 ⇒ ⇒ 也不算「会写」**。

        ⚠⚠⚥ **⚠ 为什么单独钉**：⚠ docstring 的排除若只覆盖【模块级】
        ⚠ ⇒ ⇒ **函数 / 类的 docstring 就漏了** ⇒ ⇒ **⇒ 「会写」变假阳**
        ⇒ ⇒ ⇒ **⇒ 排除必须覆盖【所有】能挂 docstring 的地方**。
        """
        path = self.fx.publisher(FIXTURE_PUBLISHER_FUNC_DOCSTRING_ONLY)
        self.assertIs(AUDIT.publisher_writes_evidence(path), False)

    def test_a_code_literal_is_a_write(self):
        """⚠⚠⚥⚠▣ **⚠ 代码里真的有那个文件名 ⇒ ⇒ 判「会写」**（⚠ 反向也要钉）。"""
        path = self.fx.publisher(FIXTURE_PUBLISHER_WRITES)
        self.assertIs(AUDIT.publisher_writes_evidence(path), True)

    def test_an_unreadable_publisher_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「不会写」）。"""
        self.assertIsNone(AUDIT.publisher_writes_evidence(
            str(Path(self.tmp.name) / 'nope.py')))

    def test_the_publisher_path_is_injectable(self):
        """⚠⚠⚥ **⚠ 发布器的路径必须可注入**（⚠ 否则这条判据没法在夹具里测）。"""
        path = self.fx.publisher(FIXTURE_PUBLISHER_WRITES)
        data = self.fx.audit(publisher_path=path)
        self.assertIs(data['summary']['publisher_writes_evidence'], True)

    def test_the_audit_reports_an_unreadable_publisher_as_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 不可判不许折成 False**（⚠ `assertFalse(None)` 也会通过）。"""
        data = self.fx.audit(publisher_path=str(Path(self.tmp.name) / 'nope.py'))
        self.assertIsNone(data['summary']['publisher_writes_evidence'])


if __name__ == '__main__':
    unittest.main()

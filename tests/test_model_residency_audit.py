# -*- coding: utf-8 -*-
"""**「模型常驻」的记账方对账** —— 合同测试（§5.130）

⚠⚠⚥⚠▣ **这一波查的是【模型常驻】这侧的记账方** ——
⚠ §5.127 / §5.128 / §5.129 查的是【备份】那侧 ⇒ ⇒ 那是另一片

⚠⚠⚥ **⚠ 实测答案**：⚠「模型常驻」有【三个记账方】，⚠ 而没有一个在判它
⚠ ① health.py（仓内）—— **清单面** ＋ **退出码只看磁盘**
⚠ ② studio-keepwarm.py（**仓外孤儿**）—— 推理面 ＋ **非零退出码 0 个**
⚠ ③ launchd（900 秒一次）—— 只看退出码 ⇒ ⇒ **上面两条的失败被它一起吃掉**
⚠ ⇒ ⇒ 而**能判常驻的那个面**（`/v1/models/status`）**存在**，⚠ 仓内没人读它

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假仓根 ＋ 假对端 ⇒ ⇒ **不读机器状态**
⇒ ⇒ **两台机跑出来的数必须一样**。

⚠⚠⚥ **⚠ 夹具里的保活脚本源码必须是【字符串常量】** ——
⚠ §5.115 的形状契约扫 `scripts/` ＋ `tests/`（⚠ 用 AST）⇒ ⇒
⚠ **写成真 .py 文件 ⇒ 契约会把它自己判红** ⇒ ⇒ 所以只能是常量。
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'model_residency_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))


def load_module():
    spec = importlib.util.spec_from_file_location('model_residency_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()

# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

#: ⚠⚠⚥ **⚠ 仓内的健康脚本夹具**（⚠ 形状必须【真的像它要抓的那个形状】）
FIXTURE_HEALTH = '''\
#!/usr/bin/env python3
"""Fixture health script."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path


def health_endpoint():
    endpoint = os.environ.get('WORK_AGENT_BACKEND_HEALTH_URL')
    if endpoint is None:
        endpoint = 'http://127.0.0.1:8000' + '/v1/models'
    return endpoint


def main() -> int:
    service = {'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED', 'http_status': 200}
    result = {'service': service, 'node': {'status': 'OK'}}
    print(json.dumps(result))
    return 0 if result['node']['status'] == 'OK' else 1
'''

#: ⚠⚠⚥ **⚠ 变体：退出码【看得见】service 的健康脚本**（⚠ 用来抓「判据看不见那个形状」）
FIXTURE_HEALTH_SEES_SERVICE = '''\
#!/usr/bin/env python3
from __future__ import annotations


def health_endpoint():
    return 'http://127.0.0.1:8000/v1/models'


def main() -> int:
    service = {'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED'}
    return 0 if service['status'] == 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED' else 1
'''

#: ⚠ **发布器夹具**（⚠ 清单只在这里有 ⇒ 判据必须【读】它）
FIXTURE_BUILDER = '''\
#!/usr/bin/env python3
RELEASE_FILES = (
    'ops/studio/health.py',
    'ops/studio/snapshot.py',
    'config/studio.json',
)
GATEWAY_RELEASE_FILES = (
    'scripts/model_gateway_probe.py',
)
'''

#: ⚠ **归档器夹具**（⚠ 白名单只在这里有 ⇒ 判据必须【读】它）
FIXTURE_SNAPSHOT = '''\
#!/usr/bin/env python3
import tarfile
from pathlib import Path


def main() -> None:
    home = Path.home()
    selected = [
        home / '.config/work-agent/env.zsh',
        home / '.config/starship.toml',
        home / 'Project/work-agent/ops/studio',
    ]
    for path in selected:
        if path.exists():
            pass
'''

#: ⚠⚠⚥ **⚠ 别处那个 `home / '…'` 列表**（⚠ 它【不是】备份白名单 ⇒ 用来抓「认错模块」）
FIXTURE_OTHER = '''\
#!/usr/bin/env python3
from pathlib import Path


def main() -> None:
    home = Path.home()
    directories = [
        home / 'Applications',
        home / 'Library',
    ]
    for path in directories:
        if path.exists():
            pass
'''

#: ⚠⚠⚥ **⚠ 对端保活脚本夹具**（⚠ ⚠ **必须是字符串常量** —— ⚠ §5.115 契约扫 `tests/`）
FIXTURE_KEEPER = '''\
#!/usr/bin/env python3
"""studio-keepwarm.py: fixture"""
import json
import os
import subprocess
import sys
import time
import urllib.request

GATEWAY = "http://127.0.0.1:3425/v1/chat/completions"

WARM_MODELS = [
    "omlx/MiniCPM5-1B-MLX",
    "omlx/Qwen3.6-27B-MLX-4bit"
]


def _gateway_key():
    if os.environ.get("MAGPIE_GATEWAY_KEY"):
        return os.environ["MAGPIE_GATEWAY_KEY"]
    r = subprocess.run(["/usr/bin/security", "find-generic-password", "-w"],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def main():
    if not _gateway_key():
        print("skip")
        sys.exit(0)
    for m in WARM_MODELS:
        payload = json.dumps({"model": m, "messages": []}).encode("utf-8")
        try:
            with urllib.request.urlopen(GATEWAY, data=payload, timeout=30) as resp:
                print(resp.status)
        except Exception as exc:
            print(exc)


if __name__ == "__main__":
    main()
'''

#: ⚠ **变体：失败能落到退出码上的保活脚本**（⚠ 用来抓「看不见那个形状」）
FIXTURE_KEEPER_WITH_FAILURE = '''\
#!/usr/bin/env python3
import sys

GATEWAY = "http://127.0.0.1:3425/v1/chat/completions"

WARM_MODELS = [
    "omlx/Qwen3.6-27B-MLX-4bit"
]


def main():
    if not WARM_MODELS:
        sys.exit(0)
    sys.exit(1)
'''

#: ⚠ **变体：退出码由 `main()` 的返回值决定**（⚠ `SystemExit(main())` 那个形状）
FIXTURE_KEEPER_SYSTEM_EXIT_MAIN = '''\
#!/usr/bin/env python3
import sys

GATEWAY = "http://127.0.0.1:3425/v1/chat/completions"


def main():
    if True:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

#: ⚠ **变体：等待有界的保活脚本**（⚠ 用来抓「无界等待那个形状」）
FIXTURE_KEEPER_BOUNDED = '''\
#!/usr/bin/env python3
import subprocess

GATEWAY = "http://127.0.0.1:3425/v1/chat/completions"


def main():
    subprocess.run(["/usr/bin/true"], capture_output=True, text=True, timeout=5)
'''

#: ⚠ **常驻面夹具**（⚠ ⚠ 对照组就在里面：⚠ 一个保活模型 ＋ 一个【不在名单里】的模型）
FIXTURE_STATUS = {
    'model_count': 5,
    'loaded_count': 4,
    'current_model_memory': 21447573558,
    'models': [
        {'id': 'MiniCPM5-1B-MLX', 'loaded': True, 'actual_size': 649544064,
         'last_access': 1793130284.951722,
         'model_path': '/Users/x/.local/share/work-agent/models/MiniCPM5-1B-MLX'},
        {'id': 'Qwen3.6-27B-MLX-4bit', 'loaded': True, 'actual_size': 15991483408,
         'last_access': 1793130286.899858,
         'model_path': '/Users/x/.local/share/work-agent/models/Qwen3.6-27B-MLX-4bit'},
        {'id': 'Jev-Style-Qwen3.5-2B-Decision-MLX-bf16', 'loaded': True,
         'actual_size': 4007217744, 'last_access': 1793091761.202506,
         'model_path': '/Volumes/SHAREDMODEL/lmstudio/Jev-Style-Qwen3.5-2B-Decision-MLX-bf16'},
        {'id': 'DeepSeek-V4-Flash-MTP-MLX', 'loaded': False, 'actual_size': None,
         'last_access': None},
        # ⚠⚠⚥ **⚠ 这个 id 【带命名空间前缀】** ⇒ ⇒ **⇒ basename 归约必须真的
        #   发生** ⇒ ⇒ 不然那条变异就是【等价变异】（⚠ 不算数）
        {'id': 'omlx/Namespaced-MLX', 'loaded': True, 'actual_size': 1024,
         'last_access': 1793130290.0,
         'model_path': '/Users/x/.local/share/work-agent/models/Namespaced-MLX'},
    ],
}


#: ⚠ **清单面夹具**（⚠ ⚠ 故意【比常驻面少一个】⇒ ⇒ 用来抓「两个面不一样」）
FIXTURE_CATALOG = {
    'object': 'list',
    'data': [
        {'id': 'MiniCPM5-1B-MLX', 'object': 'model'},
        {'id': 'Qwen3.6-27B-MLX-4bit', 'object': 'model'},
        {'id': 'Jev-Style-Qwen3.5-2B-Decision-MLX-bf16', 'object': 'model'},
        {'id': 'DeepSeek-V4-Flash-MTP-MLX', 'object': 'model'},
    ],
}


def fixture_bundle(keeper_source=FIXTURE_KEEPER, status=None):
    """⇒ 假对端的一份采集结果（⚠ 形状必须【真的像真跑一样】）"""
    return {
        'keeper_source': keeper_source,
        'keeper_read': keeper_source is not None,
        'keeper_plist': {
            'read': True,
            'label': 'com.local.studio-keepwarm',
            'program_arguments': ['/Users/x/.local/bin/python3',
                                  '/Users/x/.local/bin/studio-keepwarm.py'],
            'start_interval': 900,
            'env': {},
        },
        'health_plist': {
            'read': True,
            'label': 'com.local.work-agent.studio-health',
            'program_arguments': ['/Users/x/.local/share/work-agent/releases/ededb/ops/studio/health.py'],
            'start_interval': 900,
            'env': {'WORK_AGENT_BACKEND_HEALTH_URL': 'http://127.0.0.1:8000/v1/models'},
        },
        'status': {'read': True, 'body': status if status is not None else FIXTURE_STATUS},
        'catalog': {'read': True, 'body': FIXTURE_CATALOG},
    }


#: ⚠ **哨兵**（⚠ `None` ＝ 【对端真的读不到】⇒ ⇒ 那是【不可判】那个形状）
_DEFAULT_BUNDLE = object()


class FixtureRepo(unittest.TestCase):
    """⚠⚠⚥ **⚠ 假仓根**（⚠ hermetic ⇒ 不读真仓）"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / 'repo'
        (self.root / 'ops' / 'studio').mkdir(parents=True)
        (self.root / 'scripts').mkdir(parents=True)
        (self.root / 'ops' / 'studio' / 'health.py').write_text(
            FIXTURE_HEALTH, encoding='utf-8')
        (self.root / 'ops' / 'studio' / 'build-release.py').write_text(
            FIXTURE_BUILDER, encoding='utf-8')
        (self.root / 'ops' / 'studio' / 'snapshot.py').write_text(
            FIXTURE_SNAPSHOT, encoding='utf-8')
        (self.root / 'ops' / 'studio' / 'other.py').write_text(
            FIXTURE_OTHER, encoding='utf-8')
        (self.root / 'scripts' / 'thing.py').write_text('x = 1\n', encoding='utf-8')
        (self.root / 'config').mkdir(parents=True, exist_ok=True)
        (self.root / 'config' / 'studio.json').write_text(
            json.dumps({'schema_version': 'work-agent.node/v1',
                        'backend_bind': '127.0.0.1', 'backend_port': 8000,
                        'model_roots': [{'relative_to_home':
                                        '.local/share/work-agent/models',
                                        'priority': 0,
                                        'role': 'verified internal baseline'}]}),
            encoding='utf-8')

    def tearDown(self):
        self._tmp.cleanup()

    def reader(self, bundle=_DEFAULT_BUNDLE, calls=None):
        def _read(peer, keeper, keeper_plist, health_plist, status_url, catalog_url):
            if calls is not None:
                calls.append((peer, keeper, keeper_plist, health_plist, status_url,
                              catalog_url))
            if bundle is _DEFAULT_BUNDLE:
                return fixture_bundle()
            return bundle
        return _read

    def audit(self, bundle=_DEFAULT_BUNDLE, calls=None, **kwargs):
        return AUDIT.audit(root=self.root, peer='studio',
                           peer_reader=self.reader(bundle, calls), **kwargs)


# ══════════════════════════════════════════════════════════════
#  ① 仓内推导（⚠ 路径与清单【全部推导】出来）
# ══════════════════════════════════════════════════════════════


class TestRepoDerivation(FixtureRepo):

    def test_the_health_script_is_found_by_its_own_function(self):
        """⚠⚠⚥⚠▣ **⚠ 靠【它自己定义了 `health_endpoint`】认出来** ⇒ ⇒ 不靠文件名。"""
        found = AUDIT.find_health_script(self.root)
        self.assertIsNotNone(found)
        self.assertEqual(found.name, 'health.py')

    def test_two_health_scripts_make_it_undetermined(self):
        """⚠⚠⚥ **⚠ 认不出 ⇒ ⇒ 不可判**，⚠ 不是「随便挑一个」。"""
        (self.root / 'ops' / 'studio' / 'health2.py').write_text(
            FIXTURE_HEALTH, encoding='utf-8')
        self.assertIsNone(AUDIT.find_health_script(self.root))

    def test_no_health_script_is_undetermined(self):
        """⚠ **⚠ 仓内没有 ⇒ ⇒ 不可判**（⚠ 不是「没有健康检查」）。"""
        (self.root / 'ops' / 'studio' / 'health.py').unlink()
        self.assertIsNone(AUDIT.find_health_script(self.root))

    def test_the_release_manifest_is_read_from_the_publisher(self):
        """⚠⚠⚥⚠▣ **⚠ 清单的唯一真源 ＝ 发布器里的那个元组**（⚠ 不在本仓复制一份）。"""
        manifest = AUDIT.release_manifest(self.root, 'ops/studio/health.py')
        self.assertIsNotNone(manifest)
        self.assertIn('ops/studio/health.py', manifest)
        self.assertIn('config/studio.json', manifest)
        self.assertNotIn('scripts/model_gateway_probe.py', manifest)

    def test_the_manifest_is_unknown_without_an_anchor(self):
        """⚠ **⚠ 没有锚点 ⇒ ⇒ 不可判**（⚠ 不是「空清单」）。"""
        self.assertIsNone(AUDIT.release_manifest(self.root, None))

    def test_the_backup_whitelist_is_derived_from_the_archiver(self):
        """⚠⚠⚥⚠▣ **⚠ 白名单靠【它引了 `tarfile`】认出来** ⇒ ⇒ 不靠变量名。"""
        wl = AUDIT.backup_whitelist(self.root)
        self.assertIsNotNone(wl)
        self.assertIn('.config/work-agent/env.zsh', wl)
        self.assertIn('Project/work-agent/ops/studio', wl)

    def test_the_other_home_list_is_not_the_whitelist(self):
        """⚠⚠⚥ **⚠ 别处那个 `home / '…'` 列表不算白名单**（⚠ 那是【假读数】）。"""
        wl = AUDIT.backup_whitelist(self.root)
        self.assertNotIn('Applications', wl)
        self.assertNotIn('Library', wl)

    def test_the_whitelist_is_unknown_without_an_archiver(self):
        """⚠ **⚠ 没有归档模块 ⇒ ⇒ 不可判**（⚠ 不是「没白名单」）。"""
        (self.root / 'ops' / 'studio' / 'snapshot.py').unlink()
        self.assertIsNone(AUDIT.backup_whitelist(self.root))

    def test_the_declared_model_roots_are_read_from_the_declaration(self):
        """⚠⚠⚥ **⚠ 模型根要从【声明文件】里读** ⇒ ⇒ 不在本仓写死。"""
        roots = AUDIT.declared_model_roots(self.root)
        self.assertEqual(roots, ['.local/share/work-agent/models'])

    def test_repo_basenames_are_collected(self):
        """⚠ **⚠ 孤儿判定按【basename】比**（⚠ 模块名 ↔ 路径不是一回事）。"""
        names = AUDIT.repo_basenames(self.root)
        self.assertIn('health.py', names)
        self.assertIn('thing.py', names)
        self.assertNotIn('studio-keepwarm.py', names)

    def test_the_audit_source_contains_no_manifest_path_literal(self):
        """⚠⚠⚥⚠▣ **⚠ 本仓不许出现任何清单路径的字面量**（⚠ 那份清单会腐）。

        ⚠⚠⚥ **⚠ 用 AST 扫模块级的元组/列表常量** —— ⚠ docstring 里提一句不算
        （⚠ §5.65 的坑）⇒ ⇒ **⇒ 只扫模块级的字符串常量赋值**。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        literals = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(
                    node.value, (ast.Tuple, ast.List)):
                for value in node.value.elts:
                    if isinstance(value, ast.Constant) and isinstance(value.value, str):
                        literals.append(value.value)
        for literal in literals:
            self.assertFalse(
                literal.startswith(('ops/studio/', 'scripts/', 'config/', 'docs/')),
                '⚠ 清单路径不许硬编码在判据里：%s' % literal)


# ══════════════════════════════════════════════════════════════
#  ② 面的口径（⚠ 清单面 ≠ 常驻面 ≠ 推理面）
# ══════════════════════════════════════════════════════════════


class TestFace(unittest.TestCase):

    def test_a_models_path_is_the_catalog_face(self):
        self.assertEqual(AUDIT.face_of('/v1/models'), 'catalog')

    def test_a_models_status_path_is_the_resident_face(self):
        """⚠⚠⚥⚠▣ **⚠ `/v1/models/status` 必须是【常驻面】** ——
        ⚠ ⚠ **⚠ 口径是【后缀】：⚠ 前缀口径下它会被 `/v1/models` 吃掉**
        ⚠ （⚠ 那是把「常驻面」读成「清单面」的经典错）
        """
        self.assertEqual(AUDIT.face_of('/v1/models/status'), 'resident')

    def test_a_chat_completions_path_is_the_inference_face(self):
        self.assertEqual(AUDIT.face_of('/v1/chat/completions'), 'inference')

    def test_an_unknown_path_is_other(self):
        self.assertEqual(AUDIT.face_of('/v1/embeddings'), 'other')

    def test_an_empty_path_is_unknown(self):
        self.assertEqual(AUDIT.face_of(''), 'unknown')
        self.assertEqual(AUDIT.face_of(None), 'unknown')

    def test_parse_url_extracts_port_and_path(self):
        parsed = AUDIT.parse_url('http://127.0.0.1:3425/v1/chat/completions')
        self.assertEqual(parsed['host'], '127.0.0.1')
        self.assertEqual(parsed['port'], 3425)
        self.assertEqual(parsed['path'], '/v1/chat/completions')
        self.assertEqual(parsed['face'], 'inference')

    def test_parse_url_without_a_port(self):
        parsed = AUDIT.parse_url('http://127.0.0.1/v1/models')
        self.assertIsNone(parsed['port'])
        self.assertEqual(parsed['path'], '/v1/models')

    def test_parse_url_rejects_a_non_url(self):
        self.assertIsNone(AUDIT.parse_url('not a url'))
        self.assertIsNone(AUDIT.parse_url(None))


# ══════════════════════════════════════════════════════════════
#  ③ 仓内的健康脚本（⚠ 口径 ＋ 退出码）
# ══════════════════════════════════════════════════════════════


class TestHealthProfile(FixtureRepo):

    def test_the_health_face_is_the_catalog_face(self):
        profile = AUDIT.health_profile(self.root)
        self.assertEqual(profile['script'], 'ops/studio/health.py')
        self.assertEqual(profile['face'], 'catalog')
        self.assertEqual(profile['declared_paths'], ['/v1/models'])

    def test_the_health_exit_code_does_not_see_the_service(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心之一**：⚠ health 的退出码【只看磁盘】。

        ⚠⚠⚥ **⚠ 这意味着后端彻底挂掉 ⇒ ⇒ 它照样 exit 0**
        """
        profile = AUDIT.health_profile(self.root)
        self.assertIs(profile['exit_sees_service'], False)
        self.assertIn('node', profile['exit_keys'])
        self.assertNotIn('service', profile['exit_keys'])

    def test_a_health_exit_code_that_sees_the_service_is_detected(self):
        """⚠ **⚠ 那个形状必须【看得见】** —— ⚠ 否则判据是坏的。"""
        (self.root / 'ops' / 'studio' / 'health.py').write_text(
            FIXTURE_HEALTH_SEES_SERVICE, encoding='utf-8')
        profile = AUDIT.health_profile(self.root)
        self.assertIs(profile['exit_sees_service'], True)

    def test_the_health_self_declares_unverified(self):
        """⚠⚠⚥ **⚠ 回执自己写着「没验功能」**（⚠ `REACHABLE_NOT_FUNCTIONALLY_VERIFIED`）。"""
        profile = AUDIT.health_profile(self.root)
        self.assertIs(profile['self_declares_unverified'], True)

    def test_a_missing_health_script_is_undetermined(self):
        """⚠ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「没有健康检查」）。"""
        (self.root / 'ops' / 'studio' / 'health.py').unlink()
        profile = AUDIT.health_profile(self.root)
        self.assertIsNone(profile['script'])
        self.assertEqual(profile['face'], 'unknown')
        self.assertIsNone(profile['exit_sees_service'])


# ══════════════════════════════════════════════════════════════
#  ④ 对端的保活脚本（⚠ 口径 ＋ 退出码）
# ══════════════════════════════════════════════════════════════


class TestKeeperProfile(unittest.TestCase):

    def test_the_keeper_face_is_the_inference_face(self):
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER)
        self.assertIs(profile['read'], True)
        self.assertEqual(profile['face'], 'inference')
        self.assertEqual(len(profile['endpoints']), 1)
        self.assertEqual(profile['endpoints'][0]['port'], 3425)

    def test_the_keeper_models_are_extracted(self):
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER)
        self.assertEqual(profile['models'],
                         ['omlx/MiniCPM5-1B-MLX', 'omlx/Qwen3.6-27B-MLX-4bit'])

    def test_the_keeper_has_no_nonzero_exit_code(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心之二**：⚠ 失败【落不到退出码上】。

        ⚠⚠⚥ **⚠ 实测：⚠ 那个仓外保活脚本的退出码只有 0**
        ⇒ ⇒ ⇒ **⇒ launchd 永远看不到它失败**
        """
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER)
        self.assertEqual(profile['exit_codes'], [0])
        self.assertEqual(profile['nonzero_exit_codes'], [])

    def test_a_keeper_with_a_failure_exit_code_is_detected(self):
        """⚠ **⚠ 那个形状必须【看得见】** —— ⚠ 否则判据是坏的。"""
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER_WITH_FAILURE)
        self.assertEqual(profile['nonzero_exit_codes'], [1])

    def test_system_exit_main_is_a_failure_exit(self):
        """⚠⚠⚥⚠▣ **⚠ `SystemExit(main())` 那个形状**：⚠ 退出码来自 main 的返回值。"""
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER_SYSTEM_EXIT_MAIN)
        self.assertEqual(profile['nonzero_exit_codes'], [1])

    def test_the_keeper_has_an_unbounded_subprocess(self):
        """⚠⚠⚥⚠▣ **⚠ 实测：⚠ 那个仓外脚本的 `security` 调用【没有超时】**。

        ⚠ ⇒ ⇒ 钥匙串要授权时它会**一直等** ⇒ ⇒ 那条调度就挂住
        """
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER)
        self.assertIs(profile['unbounded_subprocess'], True)

    def test_a_bounded_keeper_has_no_unbounded_subprocess(self):
        profile = AUDIT.keeper_profile(FIXTURE_KEEPER_BOUNDED)
        self.assertIs(profile['unbounded_subprocess'], False)

    def test_a_keeper_with_a_syntax_error_is_not_judged(self):
        """⚠ **⚠ 语法坏 ⇒ ⇒ 不可判**（⚠ 不是「没有退出码」）。"""
        profile = AUDIT.keeper_profile('def broken(:\n')
        self.assertIs(profile['read'], False)
        self.assertEqual(profile['parse_error'], 'SyntaxError')
        self.assertEqual(profile['nonzero_exit_codes'], [])

    def test_an_unreadable_keeper_source_is_not_judged(self):
        """⚠ **⚠ 读不到源码 ⇒ ⇒ 不可判**（⚠ 不是「那个脚本没有退出码」）。"""
        profile = AUDIT.keeper_profile(None)
        self.assertIs(profile['read'], False)
        self.assertIsNone(profile['unbounded_subprocess'])
        self.assertEqual(profile['face'], 'unknown')


# ══════════════════════════════════════════════════════════════
#  ⑤ 常驻面（⚠ 唯一能回答「谁真的在用」的那份读数）
# ══════════════════════════════════════════════════════════════


class TestResidencyProfile(unittest.TestCase):

    def test_the_residency_face_is_read(self):
        profile = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, [])
        self.assertIs(profile['face_available'], True)
        self.assertEqual(profile['model_count'], 5)
        self.assertEqual(profile['loaded_count'], 4)
        self.assertEqual(len(profile['loaded_ids']), 4)
        self.assertEqual(len(profile['all_ids']), 5)

    def test_the_keeper_models_and_the_others_are_grouped_separately(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心之三**：⚠ 保活模型与非保活模型【必须分开】。

        ⚠⚠⚥ **⚠ 为什么**：⚠ `last_access` 是系统里唯一能回答「谁真的在用」的字段
        ⚠ ⇒ ⇒ 而保活每 15 分钟打一次 ⇒ ⇒ **它会把自己的时间戳写进去**
        ⚠ ⇒ ⇒ ⇒ **⇒ 两类模型的 `last_access` 不可比**
        """
        keeper = ['omlx/MiniCPM5-1B-MLX', 'omlx/Qwen3.6-27B-MLX-4bit',
                  'omlx/Namespaced-MLX']
        profile = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, keeper)
        self.assertEqual(sorted(profile['keeper_last_access']),
                         ['MiniCPM5-1B-MLX', 'Qwen3.6-27B-MLX-4bit',
                          'omlx/Namespaced-MLX'])
        self.assertEqual(list(profile['other_loaded_last_access']),
                         ['Jev-Style-Qwen3.5-2B-Decision-MLX-bf16'])
        self.assertNotIn('Jev-Style-Qwen3.5-2B-Decision-MLX-bf16',
                         profile['keeper_last_access'])

    def test_a_namespaced_model_id_is_matched_by_basename(self):
        """⚠⚠⚥⚠▣ **⚠ 状态面那个 id 【带命名空间前缀】** ⇒ ⇒ **⇒ basename 归约
        必须真的发生** ⇒ ⇒ 不然这条判据是【摆设】。

        ⚠⚠⚥ **⚠ 这条测试是为了让那条【等价变异】不再等价**（⚠ S5130_15）
        """
        keeper = ['omlx/Namespaced-MLX']
        profile = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, keeper)
        self.assertIn('omlx/Namespaced-MLX', profile['keeper_last_access'])
        self.assertNotIn('omlx/Namespaced-MLX',
                         profile['other_loaded_last_access'])

    def test_the_all_ids_are_collected(self):
        """⚠ **⚠ 比两个面的模型集 ⇒ ⇒ 得收【全部】id**，⚠ 不只是常驻的那些。"""
        profile = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, [])
        self.assertIn('DeepSeek-V4-Flash-MTP-MLX', profile['all_ids'])
        self.assertNotIn('DeepSeek-V4-Flash-MTP-MLX', profile['loaded_ids'])

    def test_the_two_faces_can_disagree_on_the_model_set(self):
        """⚠⚠⚥⚠▣ **⚠ 本波最硬的一条**：⚠ 两个面连【模型集】都不一样。

        ⚠⚠⚥ **⚠ 实测（studio · :8000）**：⚠ 清单面 **43** 条 ＋ 常驻面 **44** 个
        ⚠ ⇒ ⇒ 差的那一个住在【仓内声明的基线模型根】下
        ⇒ ⇒ ⇒ **⇒⇒ 仓内声明的模型根里的模型，⚠ 在 health 查的那个面上看不见**
        """
        residency = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, [])
        diff = AUDIT.face_diff({'read': True, 'body': FIXTURE_CATALOG}, residency)
        self.assertIs(diff['catalog_read'], True)
        self.assertEqual(diff['catalog_count'], 4)
        self.assertEqual(diff['resident_count'], 5)
        self.assertEqual(diff['only_in_resident'], ['omlx/Namespaced-MLX'])
        self.assertEqual(diff['only_in_catalog'], [])
        self.assertEqual(diff['resident_only_paths']['omlx/Namespaced-MLX'],
                         '/Users/x/.local/share/work-agent/models/Namespaced-MLX')

    def test_an_unreadable_catalog_is_not_judged(self):
        """⚠ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「两个面一样」）。"""
        diff = AUDIT.face_diff({'read': False, 'error': 'OSError'},
                               {'all_ids': [], 'paths': {}})
        self.assertIs(diff['catalog_read'], False)
        self.assertEqual(diff['error'], 'OSError')
        self.assertIsNone(diff['catalog_count'])

    def test_the_model_ids_are_matched_by_basename(self):
        """⚠⚠⚥ **⚠ 名字空间前缀不算身份**（⚠ `omlx/X` 对上 `X`）⇒ ⇒ 按 basename 比。"""
        keeper = ['omlx/Qwen3.6-27B-MLX-4bit']
        profile = AUDIT.residency_profile({'read': True, 'body': FIXTURE_STATUS}, keeper)
        self.assertIn('Qwen3.6-27B-MLX-4bit', profile['keeper_last_access'])
        self.assertNotIn('Qwen3.6-27B-MLX-4bit',
                         profile['other_loaded_last_access'])

    def test_an_unreadable_status_is_not_judged(self):
        """⚠ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「没有模型常驻」）。"""
        profile = AUDIT.residency_profile({'read': False, 'error': 'OSError'}, [])
        self.assertIs(profile['face_available'], False)
        self.assertIsNone(profile['loaded_count'])
        self.assertEqual(profile['error'], 'OSError')

    def test_a_status_without_models_is_not_judged(self):
        profile = AUDIT.residency_profile({'read': True, 'body': {'model_count': 4}}, [])
        self.assertIs(profile['face_available'], False)
        self.assertEqual(profile['error'], 'NO_MODELS')


# ══════════════════════════════════════════════════════════════
#  ⑥ 接缝 ＋ 孤儿三问 ＋ 集成
# ══════════════════════════════════════════════════════════════


class TestAuditIntegration(FixtureRepo):

    def test_the_two_accounting_parties_are_on_different_services(self):
        """⚠⚠⚥⚠▣ **⚠ 两个记账方连在【不同的服务】上**（⚠ :8000 vs :3425）。"""
        data = self.audit()
        seam = data['seam']
        self.assertIs(seam['same_service'], False)
        self.assertIs(seam['same_face'], False)
        self.assertEqual(seam['health_endpoint']['port'], 8000)
        self.assertEqual(seam['keeper_endpoint']['port'], 3425)

    def test_the_health_endpoint_comes_from_the_schedule_env(self):
        """⚠⚠⚥ **⚠ health 实际查的端点来自【调度的环境变量】**，⚠ 不是仓内默认值。"""
        data = self.audit()
        self.assertEqual(data['seam']['health_endpoint']['url'],
                         'http://127.0.0.1:8000/v1/models')

    def test_the_health_face_is_not_the_resident_face(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心之四**：⚠ health 查的【不是】能判常驻的那个面。

        ⚠⚠⚥ **⚠ 而那个面是存在的**（⚠ `/v1/models/status`）⇒ ⇒
        ⚠ ⇒ ⇒ **⇒ 「模型常驻」不是【不可判】，⚠ 是【没人去判那个面】**
        """
        data = self.audit()
        self.assertEqual(data['seam']['resident_face'], 'resident')
        self.assertIs(data['seam']['health_face_is_resident'], False)
        self.assertIs(data['residency']['face_available'], True)

    def test_the_keeper_is_not_in_the_repo(self):
        """⚠⚠⚥⚠▣ **⚠ 孤儿三问**：⚠ 那个保活脚本【不在仓内】。

        ⚠⚠⚥ **⚠ 读数名【写死口径】**：⚠ 「不在」⇒ ⇒ True ＝ 【确实不在】
        """
        data = self.audit()
        self.assertIs(data['orphan']['not_in_repo'], True)

    def test_the_keeper_is_not_in_the_release_manifest(self):
        data = self.audit()
        self.assertIs(data['orphan']['not_in_release_manifest'], True)

    def test_the_keeper_is_not_in_the_backup_whitelist(self):
        data = self.audit()
        self.assertIs(data['orphan']['not_in_backup_whitelist'], True)

    def test_a_keeper_that_is_in_the_repo_is_reported(self):
        """⚠ **⚠ 反向也要能判**（⚠ 否则判据只会说「是」）。"""
        (self.root / 'scripts' / 'studio-keepwarm.py').write_text(
            'x = 1\n', encoding='utf-8')
        data = self.audit()
        self.assertIs(data['orphan']['not_in_repo'], False)

    def test_a_keeper_that_is_in_the_release_manifest_is_reported(self):
        """⚠⚠⚥ **⚠ 反向也要能判**（⚠ 不然「不在发布清单」那个读数恒为真 ⇒ ⇒ 那是假读数）。"""
        builder = self.root / 'ops' / 'studio' / 'build-release.py'
        builder.write_text(
            FIXTURE_BUILDER.replace("    'config/studio.json',\n",
                                    "    'config/studio.json',\n"
                                    "    'scripts/studio-keepwarm.py',\n"),
            encoding='utf-8')
        data = self.audit()
        self.assertIs(data['orphan']['not_in_release_manifest'], False)

    def test_a_keeper_that_is_in_the_backup_whitelist_is_reported(self):
        """⚠⚠⚥ **⚠ 反向也要能判**（⚠ 不然「不在备份白名单」那个读数恒为真）。"""
        snapshot = self.root / 'ops' / 'studio' / 'snapshot.py'
        snapshot.write_text(
            FIXTURE_SNAPSHOT.replace("        home / 'Project/work-agent/ops/studio',\n",
                                     "        home / 'Project/work-agent/ops/studio',\n"
                                     "        home / '.local/bin/studio-keepwarm.py',\n"),
            encoding='utf-8')
        data = self.audit()
        self.assertIs(data['orphan']['not_in_backup_whitelist'], False)

    def test_the_declared_model_root_is_invisible_to_the_catalog_face(self):
        """⚠⚠⚥⚠▣ **⚠ 仓内声明的【基线模型根】里的模型，⚠ 在 health 查的那个面上
        【看不见】** ⇒ ⇒ ⇒ **⇒⇒ 那条接缝又断了一次**（⚠ §5.123 的同族）。

        ⚠⚠⚥ **⚠ 危害**：⚠ health 绿 ⇒ ⇒ **不等于**【仓内声明的模型在那台机上】
        """
        data = self.audit()
        roots = data['declared_model_roots']
        self.assertEqual(roots, ['.local/share/work-agent/models'])
        diff = data['face_diff']
        self.assertTrue(diff['only_in_resident'])
        for mid in diff['only_in_resident']:
            path = diff['resident_only_paths'].get(mid, '')
            self.assertIn('.local/share/work-agent/models', path)

    def test_the_schedules_are_reported(self):
        data = self.audit()
        self.assertEqual(data['keeper_schedule']['label'], 'com.local.studio-keepwarm')
        self.assertEqual(data['keeper_schedule']['start_interval'], 900)
        self.assertEqual(data['health_schedule']['start_interval'], 900)

    def test_the_peer_is_not_read_when_it_is_not_asked_for(self):
        """⚠ **⚠ 没有对端 ⇒ ⇒ 不可判**（⚠ 不许偷偷去读本机）。"""
        calls = []
        data = AUDIT.audit(root=self.root, peer=None,
                           peer_reader=self.reader(calls=calls))
        self.assertEqual(calls, [])
        self.assertEqual(data['residency']['error'], 'NO_PEER')
        self.assertIsNone(data['seam']['same_service'])

    def test_an_unreadable_peer_is_not_judged(self):
        """⚠ **⚠ 对端读不到 ⇒ ⇒ 不可判**（⚠ 不是「没有保活机制」）。"""
        data = self.audit(bundle=None)
        self.assertEqual(data['residency']['error'], 'PEER_UNREADABLE')
        self.assertIs(data['keeper']['read'], False)

    def test_the_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ §5.122 纪律）—— ⚠ 跑一遍，仓内一个字节都不能变。"""
        before = {}
        for path in sorted(self.root.rglob('*')):
            if path.is_file():
                before[path.relative_to(self.root).as_posix()] = path.stat().st_size
        self.audit()
        after = {}
        for path in sorted(self.root.rglob('*')):
            if path.is_file():
                after[path.relative_to(self.root).as_posix()] = path.stat().st_size
        self.assertEqual(before, after)

    def test_the_render_does_not_crash(self):
        data = self.audit()
        text = AUDIT.render(data)
        self.assertIn('模型常驻', text)
        self.assertIn('孤儿三问', text)

    def test_the_json_form_is_serialisable(self):
        data = self.audit()
        text = json.dumps(data, ensure_ascii=False, sort_keys=True)
        self.assertIn('model-residency-audit', text)


# ══════════════════════════════════════════════════════════════
#  ⑦ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。

    ⚠⚠⚥⚠▣ **⚠ 而且不许依赖【本机产物】** —— ⚠ `reports/*` 被 `.gitignore` 忽略
    ⚠ ⇒ ⇒ **CI runner 上压根没有** ⇒ ⇒ 那种断言必然在 CI 上变红（⚠ §5.130 的教训）
    """

    def test_the_real_health_script_checks_the_catalog_face(self):
        """⚠⚠⚥⚠▣ **⚠ 真仓事实**：⚠ health 查的是【清单面】。"""
        profile = AUDIT.health_profile(ROOT)
        self.assertEqual(profile['script'], 'ops/studio/health.py')
        self.assertEqual(profile['face'], 'catalog')
        self.assertEqual(profile['declared_paths'], ['/v1/models'])

    def test_the_real_health_exit_code_does_not_see_the_service(self):
        """⚠⚠⚥⚠▣ **⚠ 真仓事实**：⚠ health 的退出码【只看磁盘】⇒ ⇒ 后端挂了也 exit 0。"""
        profile = AUDIT.health_profile(ROOT)
        self.assertIs(profile['exit_sees_service'], False)
        self.assertIn('node', profile['exit_keys'])

    def test_the_real_health_self_declares_unverified(self):
        profile = AUDIT.health_profile(ROOT)
        self.assertIs(profile['self_declares_unverified'], True)

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥⚠▣ **⚠ §5.115**：⚠ 不许 `subprocess.run` / `check_output` / `check_call`。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                    and fn.value.id == 'subprocess' \
                    and fn.attr in ('run', 'check_output', 'check_call'):
                bad.append(fn.attr)
        self.assertEqual(bad, [])

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 门禁面不变 41**（⚠ 遵守「不再加门禁」）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。

        ⚠⚠⚥ **⚠ 只钉【被 git 跟踪】的文件**（⚠ 方案文档 ＋ AGENTS.md）
        ⇒ ⇒ **不许钉 `reports/` 下的东西**（⚠ 那是本机产物 ⇒ ⇒ CI 上压根没有）
        """
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.130', text)
        self.assertIn('model_residency_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.130', etext)
        self.assertIn('tests/test_model_residency_audit.py', atext)
        self.assertIn('tests.test_model_residency_audit', atext)

    def test_main_returns_zero(self):
        """⚠⚠⚥ **⚠ 只产读数、不判红 ⇒ ⇒ 退出码恒 0**。"""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = AUDIT.main(['--root', str(ROOT)])
        self.assertEqual(code, 0)


if __name__ == '__main__':
    unittest.main()

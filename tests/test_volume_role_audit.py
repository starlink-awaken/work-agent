"""volume_role_audit.py 的合同测试 —— **卷角色与依赖**体检（⚠ 只读 · hermetic）

⚠⚠⚥⚠▣ **⚠ 为什么这组测试要存在**（⚠ 2026-11-10 实测）——
⚠ **舰队靠卷名互相指认，而名字已经不是身份了**（⚠ mini 的 `/Volumes/Model` 是 1 TB SSD、
⚠ MBP 的同名卷是 2 TB PCIe ⇒ ⚠ 同名不同物**同时存在**）⇒ ⇒ 而 **改卷名 = 改路径 = 断软链**
⇒ ⇒ 所以「角色 ↔ UUID ↔ 挂载点 ↔ 依赖」这一面**必须被机器钉住**，⚠ 而不是只靠人读文档。

⚠ **hermetic**：⚠ 夹具自带**假 runner**（⚠ 假 `diskutil` 输出）⇒ ⇒ **不连任何机器**、
⚠ **不碰任何真实卷** ⇒ ⇒ 在 CI 上也能跑。
"""
from __future__ import annotations

import importlib.util
import json
import plistlib
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'volume_role_audit', ROOT / 'scripts' / 'volume_role_audit.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def _info_plist(uuid: str, mount: str, name: str = 'x') -> bytes:
    return plistlib.dumps({
        'VolumeUUID': uuid,
        'MountPoint': mount,
        'VolumeName': name,
        'TotalSize': 1000,
    })


def _list_plist(disks: list[str]) -> bytes:
    return plistlib.dumps({'AllDisks': disks, 'AllDisksAndPartitions': []})


def _list_plist_with_parts(parts: list[dict]) -> bytes:
    """⚠ 夹具：`AllDisksAndPartitions` 形态（⚠ 真机的 EFI 分区就在这里）。"""
    return plistlib.dumps({
        'AllDisks': ['disk4'],
        'AllDisksAndPartitions': [{
            'DeviceIdentifier': 'disk4',
            'Partitions': parts,
        }],
    })


class FakeRunner:
    """⚠ 假 `diskutil`：⚠ 按 argv 里的挂载点/磁盘号回放夹具。"""

    def __init__(self, infos: dict[str, bytes], disks: list[str] | None = None):
        self.infos = infos
        self.disks = disks or []
        self.calls: list[list[str]] = []
        # ⚠ 夹具：⚠ 可指定 `diskutil list -plist` 的原始输出（⚠ 用来造 EFI 分区那种结构）
        self.list_plist: bytes | None = None

    def __call__(self, argv):
        self.calls.append(list(argv))
        if argv[:2] == ['diskutil', 'info']:
            hit = self.infos.get(argv[-1], b'')
            if hit:
                return hit
            # ⚠ 夹具按【设备号】存，但真机也会用【挂载点】问 ⇒ ⇒ 两种问法都得能答
            for blob in self.infos.values():
                try:
                    info = plistlib.loads(blob)
                except Exception:
                    continue
                if info.get('MountPoint') == argv[-1]:
                    return blob
            return b''
        if argv[:2] == ['diskutil', 'list']:
            if self.list_plist is not None:
                return self.list_plist
            return _list_plist(self.disks)
        return b''


REGISTRY = {
    '_measured_from': '2026-11-10T14:47Z',
    '_machine': 'mini',
    'roles': [
        {'role': 'models', 'uuid': 'UUID-A', 'mount': '/Volumes/Model', 'purpose': '模型主库'},
        {'role': 'weights', 'uuid': 'UUID-B', 'mount': '/Volumes/Data', 'purpose': '权重'},
    ],
    'dependencies': [],
}


class RoleFaceContract(unittest.TestCase):
    """⚠ 角色面：⚠ **UUID 才是身份**（⚠ 卷名不是）。"""

    def test_matching_uuid_and_mount_is_green(self):
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', '/Volumes/Model'),
            'disk5s1': _info_plist('UUID-B', '/Volumes/Data'),
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(REGISTRY, runner=runner)
        self.assertEqual(report['verdict'], 'aligned')
        self.assertTrue(all(r['state'] == mod.GREEN for r in report['roles']))

    def test_a_uuid_mismatch_is_red(self):
        """⚠⚠⚥ **UUID 对不上 ⇒ ⇒ 真漂移**（⚠ 挂错盘或盘被换过）。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-Z', '/Volumes/Model'),
            'disk5s1': _info_plist('UUID-B', '/Volumes/Data'),
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(REGISTRY, runner=runner)
        row = [r for r in report['roles'] if r['role'] == 'models'][0]
        self.assertEqual(row['state'], mod.RED)
        self.assertEqual(report['verdict'], 'drift')

    def test_a_renamed_volume_without_a_updated_declaration_is_red(self):
        """⚠⚠⚥ **UUID 对但挂载点漂了 ⇒ ⇒ 改名没改声明** ⇒ ⇒ 判红（⚠ 这正是 2026-11-10 那类事故）。

        ⚠ 夹具：⚠ 盘确实挂载着（⚠ 枚举里 UUID-B 在 `/Volumes/Data`），
        ⚠ 而【声明】还停在改名前的 `/Volumes/Lex` ⇒ ⇒ 判红。
        """
        registry = json.loads(json.dumps(REGISTRY))
        registry['roles'][1]['mount'] = '/Volumes/Lex'      # ⚠ 声明还停在旧名
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', '/Volumes/Model'),
            'disk5s1': _info_plist('UUID-B', '/Volumes/Data'),
            '/Volumes/Lex': b'',                            # ⚠ 旧路径下没有盘了
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(registry, runner=runner)
        row = [r for r in report['roles'] if r['role'] == 'weights'][0]
        self.assertEqual(row['state'], mod.RED)
        self.assertIn('挂载点漂', row['detail'])

    def test_an_unreadable_volume_is_unjudgeable_not_red(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 坏了** —— ⚠ `diskutil` 读不出 ⇒ ⇒ 【不可判】⇒ ⇒ **不许折成 red**。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', '/Volumes/Model'),
        }, disks=['disk7s1'])
        report = mod.audit(REGISTRY, runner=runner)
        row = [r for r in report['roles'] if r['role'] == 'weights'][0]
        self.assertEqual(row['state'], mod.UNJUDGEABLE)
        self.assertNotEqual(report['verdict'], 'drift')

    def test_an_efi_partition_is_not_counted_as_a_volume(self):
        """⚠⚠⚥ **⚠ EFI 分区也有 UUID** —— ⚠ 它【不是卷】⇒ ⇒ **不许**进「实测有、声明没有」。

        ⚠ 这不是假想：⚠ **2026-11-10 真机首跑**就撞上了（⚠ `0E239BC6…` 被误报成一块盘）。
        """
        runner = FakeRunner({})
        runner.list_plist = _list_plist_with_parts([
            {'DeviceIdentifier': 'disk4s1', 'Content': 'EFI',
             'VolumeName': 'EFI', 'VolumeUUID': '0E239BC6-F960-3107-89CF-1C97F78BB46B',
             'MountPoint': ''},
            {'DeviceIdentifier': 'disk4s2', 'Content': 'Apple_APFS',
             'VolumeName': 'Data', 'VolumeUUID': 'UUID-B',
             'MountPoint': '/Volumes/Data'},
        ])
        report = mod.audit(REGISTRY, runner=runner)
        self.assertEqual(report['undeclared_volumes'], [])
        # ⚠ 而【真卷】要能被认出来
        row = [r for r in report['roles'] if r['role'] == 'weights'][0]
        self.assertEqual(row['state'], mod.GREEN)

    def test_an_undeclared_mount_is_info_not_red(self):
        """⚠⚠⚥ **台账没登记 ≠ 台账腐** —— ⚠ 实测多出来的卷 ⇒ ⇒ **信息**，不判红。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', '/Volumes/Model'),
            'disk5s1': _info_plist('UUID-B', '/Volumes/Data'),
            'disk9s1': _info_plist('UUID-C', '/Volumes/Other'),
        }, disks=['disk7s1', 'disk5s1', 'disk9s1'])
        report = mod.audit(REGISTRY, runner=runner)
        self.assertEqual(len(report['undeclared_volumes']), 1)
        self.assertEqual(report['undeclared_volumes'][0]['uuid'], 'UUID-C')
        self.assertNotEqual(report['verdict'], 'drift')


class DependencyFaceContract(unittest.TestCase):
    """⚠ 依赖面：⚠ **断链是可判定的**（⚠ `exists()` 说了算），⚠ 而【读不到】不可判。"""

    def test_a_dangling_symlink_is_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / 'link'
            link.symlink_to('/Volumes/Nope/never')
            dep = {'kind': 'symlink', 'path': str(link), 'expect_target': '/Volumes/Nope/never'}
            state = mod._dep_state(dep)
            self.assertEqual(state['state'], mod.RED)
            self.assertIn('断链', state['detail'])

    def test_a_symlink_pointing_elsewhere_is_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / 'link'
            link.symlink_to('/Volumes/Other/where')
            dep = {'kind': 'symlink', 'path': str(link), 'expect_target': '/Volumes/Expected/where'}
            state = mod._dep_state(dep)
            self.assertEqual(state['state'], mod.RED)
            self.assertIn('指向与声明不符', state['detail'])

    def test_a_stale_path_in_a_config_is_red(self):
        """⚠⚠⚥ **配置里留着旧卷名 ⇒ ⇒ 判红**（⚠ 那是「改名没改引用」的痕迹）。"""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / 'config.toml'
            cfg.write_text('model_disk = "/Volumes/Lex/omlx-weights"\n')
            dep = {'kind': 'contains', 'path': str(cfg),
                   'expect_contains': '/Volumes/Data/omlx-weights'}
            state = mod._dep_state(dep)
            self.assertEqual(state['state'], mod.RED)
            self.assertIn('旧路径', state['detail'])

    def test_an_unreadable_config_is_unjudgeable(self):
        dep = {'kind': 'contains', 'path': '/definitely/not/here.toml',
               'expect_contains': '/Volumes/Data/omlx-weights'}
        state = mod._dep_state(dep)
        self.assertEqual(state['state'], mod.UNJUDGEABLE)

    def test_a_missing_directory_is_unjudgeable_not_red(self):
        """⚠⚠⚥ **⚠ 目录不在 ≠ 卷坏了** ⇒ ⇒ 不可判（⚠ 常见成因只是「卷没挂」）。"""
        dep = {'kind': 'dir', 'path': '/Volumes/NotMounted/models'}
        state = mod._dep_state(dep)
        self.assertEqual(state['state'], mod.UNJUDGEABLE)
        self.assertIn('不可判', state['detail'])

    def test_an_existing_directory_is_green(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = mod._dep_state({'kind': 'dir', 'path': tmp})
            self.assertEqual(state['state'], mod.GREEN)


class ReadOnlyContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本体检不许写任何东西**（⚠ 写了就该叫「修复」而不是「体检」）。"""

    def test_the_audit_uses_no_write_commands(self):
        import re
        source = (ROOT / 'scripts' / 'volume_role_audit.py').read_text()
        write_pattern = re.compile(
            r'^\s*(rm|mv|cp|tee|kill|install|chmod|chown|defaults|'
            r'diskutil\s+(erase|rename|format|partition)|'
            r'launchctl\s+(bootstrap|unload|load|bootout)|'
            r'crontab|sync)\b')
        for line in source.splitlines():
            body = line.split('#', 1)[0] if line.lstrip().startswith('#') else line
            self.assertIsNone(write_pattern.match(body),
                              '体检脚本出现写动作：%s' % line.strip())

    def test_it_never_uses_a_shell(self):
        """⚠⚠⚥ **⚠ 不许走 shell**（⚠ `shell=True` 会把引号与路径交给 shell 解释 ⇒ ⇒ 风险面）。"""
        source = (ROOT / 'scripts' / 'volume_role_audit.py').read_text()
        self.assertNotIn('shell=True', source)
        self.assertNotIn('os.system(', source)


class RegistryContract(unittest.TestCase):
    """⚠ 声明面：⚠ `config/volumes.json` 是角色表的【唯一真源】。"""

    def test_the_registry_file_exists_and_is_valid(self):
        registry = mod.load_registry()
        self.assertIn('roles', registry)
        self.assertIn('dependencies', registry)
        self.assertTrue(registry['roles'])

    def test_every_role_declares_a_uuid_and_a_mount(self):
        registry = mod.load_registry()
        for role in registry['roles']:
            self.assertTrue(role.get('uuid'), '角色 %s 没有 uuid' % role.get('role'))
            self.assertTrue(role.get('mount'), '角色 %s 没有 mount' % role.get('role'))

    def test_every_dependency_points_at_a_declared_role(self):
        registry = mod.load_registry()
        roles = {r['role'] for r in registry['roles']}
        for dep in registry['dependencies']:
            self.assertIn(dep.get('role'), roles,
                          '依赖 %s 挂在一个没声明的角色上' % dep.get('path'))


if __name__ == '__main__':
    unittest.main()

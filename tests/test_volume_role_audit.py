"""volume_role_audit.py 的合同测试 —— **卷角色与依赖**体检（⚠ 只读 · hermetic）

⚠⚠⚥⚠▣ **⚠ 为什么这组测试要 exist**（⚠ 2026-11-10 实测）——
⚠ **舰队靠卷名互相指认，而名字已经不是身份了**（⚠ mini 的 `/Volumes/Model` 是 1 TB SSD、
⚠ MBP 的同名卷是 2 TB PCIe ⇒ ⚠ 同名不同物**同时存在**）⇒ ⇒ 而 **改卷名 = 改路径 = 断软链**
⇒ ⇒ 所以「角色 ↔ UUID ↔ 挂载点 ↔ 依赖」这一面**必须被机器钉住**，⚠ 而不是只靠人读文档。

⚠⚠⚥⚠▣ **⚠ 2026-11-10 第 1 步收敛后新增的那条契约** ——
⚠ **声明面归 fleet-ops**（⚠ `inventory/hosts.toml` 的 `[[volume]]` 段 ⇒ ⇒ 投影
⚠ `generated/volumes.json`）⇒ ⇒ **本仓不许再存第二份角色表**
⚠ ⇒ ⇒ `config/volumes.json` 已删除 ⇒ ⇒ **那条测试会盯着它别回来**。

⚠ **hermetic**：⚠ 夹具自带**假 runner**（⚠ 假 `diskutil` 输出）＋ **假台账**
⇒ ⇒ **不连任何机器**、**不碰任何真实卷**、**不读真台账** ⇒ ⇒ 在 CI 上也能跑。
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


#: ⚠ **假台账**（⚠ 形状 = fleet-ops `generated/volumes.json` 的投影）
def _ledger_fixture(model_mount: str, data_mount: str, link: str, cfg: str) -> dict:
    """⚠⚠⚥ **⚠ 挂载点与依赖路径全部由调用方给** —— ⚠ **不许写死真机路径**。

    ⚠⚠⚥ **⚠ 为什么**（⚠ 2026-11-12 修）——
    ⚠ 上一版把 `deps` 指向了真机（`~/.local/share/magpie-webdav`、`~/.config/omlxc/config.toml`、
    ⚠ `/Volumes/Model/models`）⇒ ⇒ 测试结果随「本机那两块盘挂没挂」变
    ⚠ （⚠ 2026-11-12 实测：`/Volumes/Data` 没挂 ⇒ ⇒ 一条用例如期变红）
    ⚠ ⇒ ⇒ **hermetic 契约破了**（⚠ 模块头自己写着「不碰任何真实卷、不读真台账」）。
    ⇒ ⇒ **现在整套夹具落在临时目录里**（⚠ 卷、软链、配置文件全是假的）。
    """
    return {
        'generated_from': 'inventory/hosts.toml',
        'volumes': [
            {
                'id': 'control-01-models',
                'host': 'control-01',
                'role': 'models',
                'uuid': 'UUID-A',
                'mount': model_mount,
                'purpose': '模型主库',
                'deps': [
                    {'kind': 'dir', 'rel': 'models', 'why': '模型主库的实体'},
                ],
            },
            {
                'id': 'control-01-weights',
                'host': 'control-01',
                'role': 'weights',
                'uuid': 'UUID-B',
                'mount': data_mount,
                'purpose': '权重',
                'deps': [
                    {'kind': 'symlink', 'path': link,
                     'expect_target': '{mount}/magpie-webdav',
                     'why': 'WebDAV 的数据根'},
                    {'kind': 'contains', 'path': cfg,
                     'expect_contains': '{mount}/omlx-weights',
                     'why': 'omlxc 的权重 placement'},
                ],
            },
            {
                'id': 'infer-01-models',
                'host': 'infer-01',
                'role': 'models',
                'uuid': 'UUID-C',
                'mount': model_mount,
                'purpose': '⚠ MBP 的同名不同物',
                'deps': [],
            },
        ],
    }


class RoleFaceContract(unittest.TestCase):
    """⚠ 角色面：⚠ **UUID 才是身份**（⚠ 卷名不是）。"""

    def setUp(self):
        """⚠⚠⚥ **⚠ 整套夹具落在临时目录里** —— ⚠ 卷、软链、配置文件**全是假的**。

        ⚠⚠⚥ **⚠ 2026-11-12 修**：⚠ 上一版直接引用真机路径（⚠ `~/.local/share/magpie-webdav`、
        ⚠ `/Volumes/Model/models`）⇒ ⇒ 用例结果随「本机盘挂没挂」漂 ⇒ ⇒ **hermetic 契约破了**。
        """
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.model_mount = root / 'Volumes' / 'Model'
        self.data_mount = root / 'Volumes' / 'Data'
        (self.model_mount / 'models').mkdir(parents=True)
        (self.data_mount / 'magpie-webdav').mkdir(parents=True)
        self.link = root / 'webdav-link'
        self.link.symlink_to(str(self.data_mount / 'magpie-webdav'))
        self.cfg = root / 'omlxc.toml'
        self.cfg.write_text(
            'weights = "%s"\n' % (self.data_mount / 'omlx-weights'), encoding='utf-8')

    def tearDown(self):
        self._tmp.cleanup()

    def _ledger(self) -> dict:
        return _ledger_fixture(str(self.model_mount), str(self.data_mount),
                               str(self.link), str(self.cfg))

    def test_matching_uuid_and_mount_is_green(self):
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
            'disk5s1': _info_plist('UUID-B', str(self.data_mount)),
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
        self.assertEqual(report['verdict'], 'aligned')
        self.assertTrue(all(r['state'] == mod.GREEN for r in report['roles']))

    def test_a_uuid_mismatch_is_red(self):
        """⚠⚠⚥ **UUID 对不上 ⇒ ⇒ 真漂移**（⚠ 挂错盘或盘被换过）。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-Z', str(self.model_mount)),
            'disk5s1': _info_plist('UUID-B', str(self.data_mount)),
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
        row = [r for r in report['roles'] if r['role'] == 'models'][0]
        self.assertEqual(row['state'], mod.RED)
        self.assertEqual(report['verdict'], 'drift')

    def test_a_renamed_volume_without_a_updated_declaration_is_red(self):
        """⚠⚠⚥ **UUID 对但挂载点漂了 ⇒ ⇒ 改名没改声明** ⇒ ⇒ 判红（⚠ 这正是 2026-11-10 那类事故）。

        ⚠ 夹具：⚠ 盘确实挂载着（⚠ 枚举里 UUID-B 在【假】`Data` 挂载点），
        ⚠ 而【声明】还停在改名前的【假】`Lex` 挂载点 ⇒ ⇒ 判红。
        """
        ledger = self._ledger()
        ledger['volumes'][1]['mount'] = str(self.data_mount.parent / 'Lex')  # ⚠ 声明还停在旧名
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
            'disk5s1': _info_plist('UUID-B', str(self.data_mount)),
            str(self.data_mount.parent / 'Lex'): b'',       # ⚠ 旧路径下没有盘了
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(ledger, runner=runner, host_id='control-01')
        row = [r for r in report['roles'] if r['role'] == 'weights'][0]
        self.assertEqual(row['state'], mod.RED)
        self.assertIn('挂载点漂', row['detail'])

    def test_an_unreadable_volume_is_unjudgeable_not_red(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 坏了** —— ⚠ `diskutil` 读不出 ⇒ ⇒ 【不可判】⇒ ⇒ **不许折成 red**。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
        }, disks=['disk7s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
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
             'MountPoint': str(self.data_mount)},
        ])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
        self.assertEqual(report['undeclared_volumes'], [])
        # ⚠ 而【真卷】要能被认出来
        row = [r for r in report['roles'] if r['role'] == 'weights'][0]
        self.assertEqual(row['state'], mod.GREEN)

    def test_an_undeclared_mount_is_info_not_red(self):
        """⚠⚠⚥ **台账没登记 ≠ 台账腐** —— ⚠ 实测多出来的卷 ⇒ ⇒ **信息**，不判红。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
            'disk5s1': _info_plist('UUID-B', str(self.data_mount)),
            'disk9s1': _info_plist('UUID-D', str(self.data_mount.parent / 'Other')),
        }, disks=['disk7s1', 'disk5s1', 'disk9s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
        self.assertEqual(len(report['undeclared_volumes']), 1)
        self.assertEqual(report['undeclared_volumes'][0]['uuid'], 'UUID-D')
        self.assertNotEqual(report['verdict'], 'drift')

    def test_only_the_local_machine_is_judged(self):
        """⚠⚠⚥ **⚠ 别的机器的登记不许拿来判本机** —— ⚠ 同名不同物会当场误判成漂移。

        ⚠ 夹具里 `infer-01-models` 也挂在【假】`Model` 挂载点（⚠ 同名不同物）
        ⚠ ⇒ ⇒ 本机（control-01）体检**不许**把它算进来。
        """
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
            'disk5s1': _info_plist('UUID-B', str(self.data_mount)),
        }, disks=['disk7s1', 'disk5s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='control-01')
        self.assertEqual({r['host'] for r in report['roles']}, {'control-01'})
        self.assertEqual(len(report['roles']), 2)

    def test_an_unknown_machine_id_does_not_judge_anything(self):
        """⚠⚠⚥ **⚠ 本机不在册 ⇒ ⇒ 不可判** —— ⚠ 绝不用「同名的另一条」顶上。"""
        runner = FakeRunner({
            'disk7s1': _info_plist('UUID-A', str(self.model_mount)),
        }, disks=['disk7s1'])
        report = mod.audit(self._ledger(), runner=runner, host_id='no-such-box')
        self.assertEqual(report['roles'], [])
        self.assertEqual(report['verdict'], 'aligned')
        self.assertEqual(report['machine'], 'no-such-box')


class DependencyFaceContract(unittest.TestCase):
    """⚠ 依赖面：⚠ **断链是可判定的**（⚠ `exists()` 说了算），⚠ 而【读不到】不可判。"""

    def test_a_dangling_symlink_is_red(self):
        """⚠⚠⚥ **⚠ 卷在挂、而软链断了 ⇒ ⇒ 真漂移**（⚠ 不是「没插盘」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            mount = Path(tmp) / 'vol'
            mount.mkdir()
            link = Path(tmp) / 'link'
            link.symlink_to(str(mount / 'never'))
            dep = {'kind': 'symlink', 'path': str(link),
                   'expect_target': str(mount / 'never')}
            state = mod._dep_state(dep, str(mount))
            self.assertEqual(state['state'], mod.RED)
            self.assertIn('断链', state['detail'])

    def test_a_dangling_symlink_without_mount_context_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 不知道卷挂没挂 ⇒ ⇒ 不可判** —— ⚠ 折成 red 会把「没插盘」报成「坏了」。

        ⚠ 这正是 2026-11-10 那条规矩：**读不到 ≠ 坏了**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / 'link'
            link.symlink_to('/Volumes/Nope/never')
            dep = {'kind': 'symlink', 'path': str(link), 'expect_target': '/Volumes/Nope/never'}
            state = mod._dep_state(dep)
            self.assertEqual(state['state'], mod.UNJUDGEABLE)
            self.assertIn('不可判', state['detail'])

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

    def test_the_mount_placeholder_is_resolved_from_the_ledger(self):
        """⚠⚠⚥ **⚠ 依赖面里不许写死卷名** —— ⇒ ⇒ `{mount}` 换成【台账声明的】挂载点。"""
        self.assertEqual(mod._resolve_expect('{mount}/magpie-webdav', '/Volumes/Data'),
                         '/Volumes/Data/magpie-webdav')

    def test_a_relative_dependency_is_resolved_against_the_volume(self):
        """⚠⚠⚥ `rel` ⇒ 相对本卷挂载点（⚠ ⇒ ⇒ 依赖面里也不许写死绝对路径）。"""
        state = mod._dep_state({'kind': 'dir', 'rel': 'omlx-weights/lmstudio'}, '/Volumes/Data')
        self.assertEqual(state['path'], '/Volumes/Data/omlx-weights/lmstudio')

    def test_a_dangling_dependency_on_an_unmounted_volume_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 卷没挂 ⇒ ⇒ 断链不可判** —— ⚠ 折成 red 会把「没插盘」报成「配置坏了」。"""
        with tempfile.TemporaryDirectory() as tmp:
            link = Path(tmp) / 'link'
            link.symlink_to('/Volumes/Gone/data')
            dep = {'kind': 'symlink', 'path': str(link),
                   'expect_target': '/Volumes/Gone/data'}
            state = mod._dep_state(dep, '/Volumes/Gone')
            self.assertEqual(state['state'], mod.UNJUDGEABLE)
            self.assertIn('不可判', state['detail'])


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


class SingleSourceContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 声明面只有一份** —— ⚠ 真源在 fleet-ops，⚠ 本仓**不许**再存第二份。"""

    def test_the_second_registry_copy_is_gone(self):
        """⚠⚠⚥ **⚠ `config/volumes.json` 已删除** —— ⚠ 那东西是【第二真源】的温床。

        ⚠ 2026-11-10 起声明面 = fleet-ops `inventory/hosts.toml` 的 `[[volume]]` 段
        ⚠ ⇒ ⇒ 投影 `generated/volumes.json` ⇒ ⇒ 本仓只读投影。
        """
        self.assertFalse((ROOT / 'config' / 'volumes.json').exists(),
                         'config/volumes.json 又回来了 ⇒ 第二真源复活')

    def test_the_audit_reads_the_fleet_ops_projection(self):
        source = (ROOT / 'scripts' / 'volume_role_audit.py').read_text()
        self.assertIn('generated', source)
        self.assertIn('volumes.json', source)

    def test_the_audit_holds_no_volume_name_literal(self):
        """⚠⚠⚥ **⚠ 本脚本不许写死卷名** —— ⚠ 卷名会漂（⚠ 2026-11-10 就漂过一次）。"""
        source = (ROOT / 'scripts' / 'volume_role_audit.py').read_text()
        body = '\n'.join(line for line in source.splitlines()
                         if not line.lstrip().startswith('#'))
        for literal in ("'/Volumes/Model'", "'/Volumes/Data'", '"/Volumes/Lex"'):
            self.assertNotIn(literal, body,
                             '体检脚本里写死了卷名 %s' % literal)


class LedgerShapeContract(unittest.TestCase):
    """⚠ 台账投影的形状（⚠ 读不懂 ⇒ ⇒ 体检假绿 ⇒ ⇒ 形状也要钉）。"""

    def test_load_ledger_rejects_a_document_without_volumes(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / 'volumes.json'
            bad.write_text(json.dumps({'generated_from': 'x'}), encoding='utf-8')
            with self.assertRaises(ValueError):
                mod.load_ledger(bad)

    def test_load_ledger_raises_when_the_projection_is_missing(self):
        """⚠⚠⚥ **⚠ 读不到 ⇒ ⇒ 抛** —— ⚠ 不许默默用空表（⚠ 那是假绿）。"""
        with self.assertRaises((OSError, ValueError)):
            mod.load_ledger(Path('/definitely/not/here/volumes.json'))


if __name__ == '__main__':
    unittest.main()

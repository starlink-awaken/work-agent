"""安装向导合同：所有系统文件都位于临时根，命令只走注入runner。"""
import copy
import hashlib
import importlib.util
import json
import marshal
import struct
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

SOURCE = Path(__file__).resolve().parents[1] / 'ops/fleet-setup'
sys.path.insert(0, str(SOURCE))
import fs_ops
import fleet_setup
try:
    import setup_core as core
except ImportError:
    core = None


class FakeCommands:
    def __init__(self):
        self.calls = []
        self.installed = {}
        self.statuses = {}
        self.simulation = ''
        self.fail = None
        self.timeout = None
        self.connected = False
        self.journal = '[Journal]\nSystemMaxUse=512M\nRuntimeMaxUse=64M\nMaxRetentionSec=14day\n'

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        command = ' '.join(argv)
        if self.timeout and self.timeout in command:
            return dict(status='TIMEOUT', ran=True, returncode=None, stdout='', stderr='')
        if self.fail and self.fail in command:
            return dict(status='FAILED', ran=True, returncode=100, stdout='', stderr='')
        output = ''
        rc = 0
        if argv[0] == 'dpkg-query':
            output = '\n'.join('%s\t%s\t%s' % (name, self.statuses.get(name, 'ii '), version) for name, version in self.installed.items())
        elif argv[:2] == ['apt-get', '-s']:
            output = self.simulation
        elif argv[0] == 'apt-get' and 'install' in argv:
            for name in argv[argv.index('install') + 1:]:
                self.installed[name] = '1.0'
        elif argv[:2] == ['apt-config', 'dump']:
            output = 'Unattended-Upgrade::Automatic-Reboot "false";\nUnattended-Upgrade::Automatic-Reboot-WithUsers "false";'
        elif argv[:2] == ['systemd-analyze', 'cat-config']:
            output = self.journal
        elif argv[:2] == ['systemctl', 'is-active']:
            rc = 0 if argv[-1] in ('ssh.socket', 'systemd-journald.service') else 3
            output = 'active' if rc == 0 else 'inactive'
        elif argv[0] == 'curl':
            Path(argv[argv.index('--output') + 1]).write_bytes(b'official-key-fixture')
        elif argv[0] == 'ss':
            output = 'LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=3,fd=4))'
        elif argv[:2] == ['systemctl', 'show']:
            output = '0.0.0.0:22 (Stream)'
        elif argv[:2] == ['timedatectl', 'show']:
            output = 'Asia/Shanghai'
        elif argv[:2] == ['tailscale', 'status']:
            output = json.dumps({'BackendState': 'Running' if self.connected else 'NeedsLogin', 'AuthURL': 'SECRET_AUTH_URL'})
        elif argv[:2] == ['tailscale', 'up']:
            self.connected = True
        return dict(status='OK' if rc == 0 else 'FAILED', ran=True, returncode=rc, stdout=output, stderr='')


class ColdSSHCommands(FakeCommands):
    def __init__(self):
        super().__init__()
        self.ssh_active = False
        self.socket_active = True
        self.linked = True
        self.loaded = True
        self.ssh_error = 'Missing privilege separation directory: /run/sshd'

    def __call__(self, argv, **kw):
        result = super().__call__(argv, **kw)
        if self.fail and self.fail in ' '.join(argv):
            return result
        def response(output='', rc=0):
            return dict(status='OK' if rc == 0 else 'FAILED', ran=True, returncode=rc, stdout=output, stderr='')
        if argv[:2] == ['systemctl', 'show'] and '--property=LoadState' in argv:
            if argv[2] == 'ssh.socket':
                return response('LoadState=loaded\nActiveState=' + ('active' if self.socket_active else 'inactive') + '\nTriggers=' + ('ssh.service' if self.linked else 'other.service'))
            return response('LoadState=' + ('loaded' if self.loaded else 'not-found') + '\nActiveState=' + ('active' if self.ssh_active else 'inactive') + '\nTriggeredBy=' + ('ssh.socket' if self.linked else 'other.socket'))
        if argv == ['sshd', '-t'] and not self.ssh_active:
            result = response('', 255)
            result['stderr'] = self.ssh_error
            return result
        if argv == ['systemctl', 'is-active', 'ssh.service']:
            return response('active' if self.ssh_active else 'inactive', 0 if self.ssh_active else 3)
        if argv == ['systemctl', 'is-active', 'ssh.socket']:
            return response('active' if self.socket_active else 'inactive', 0 if self.socket_active else 3)
        if argv == ['systemctl', 'start', 'ssh.service']:
            self.ssh_active = True
        return result


class WizardContract(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(core, '向导内核尚未实现')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / 'root'
        self.bundle = Path(self.temp.name).resolve() / 'bundle'
        shutil.copytree(SOURCE, self.bundle, ignore=shutil.ignore_patterns('__pycache__'))
        (self.bundle / 'lib').mkdir(exist_ok=True)
        shutil.copyfile(SOURCE.parents[1] / 'scripts/_bounded_read.py', self.bundle / 'lib/_bounded_read.py')
        self.file('/etc/os-release', 'ID=ubuntu\nVERSION_ID="24.04"\nVERSION_CODENAME=noble\n')
        self.file('/etc/hostname', 'new-host\n')
        self.file('/etc/machine-id', 'a' * 32)
        self.file('/proc/sys/net/ipv4/ip_forward', '0\n')
        self.file('/proc/sys/net/ipv6/conf/all/forwarding', '0\n')
        self.file('/etc/apt/apt.conf.d/.fixture', '')
        self.file('/etc/systemd/journald.conf.d/.fixture', '')
        self.cmd = FakeCommands()
        self.engine = core.Engine(self.bundle, rootfs=self.root, runner=self.cmd, arch='x86_64', system='Linux')
        self.manifest()

    def file(self, name, content):
        path = self.root / name.lstrip('/')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def manifest(self):
        paths = sorted(p for p in self.bundle.rglob('*') if p.is_file() and p.name != 'SHA256SUMS' and '__pycache__' not in p.parts)
        (self.bundle / 'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.relative_to(self.bundle).as_posix() + '\n' for p in paths))

    def plan(self, role='235h-A', **kw):
        return self.engine.plan(role, **kw)

    def apply(self, plan=None, **kw):
        return self.engine.apply(plan or self.plan(), confirmed=True, interactive=True, uid=0, report_base=self.root / 'reports', **kw)

    def pve(self):
        self.file('/etc/os-release', 'ID=debian\nVERSION_ID=13\nVERSION_CODENAME=trixie\n')
        self.file('/etc/pve/.fixture', '')
        self.cmd.installed['pve-manager'] = '9.2.1'

    def hv04(self):
        self.pve()
        self.file('/etc/hostname', 'unit-hv-04.unit.internal\n')
        self.file('/sys/devices/virtual/dmi/id/product_uuid', '4B850900-8967-11ED-9AB8-1A537BFE0E00\n')
        self.file('/sys/devices/virtual/dmi/id/product_serial', 'STI9322610290277\n')
        self.file('/sys/devices/pci0000:00/0000:00:01.0/net/nic1/address', 'c8:ff:bf:0d:3a:65\n')
        for name, target in [('/sys/class/dmi/id', '../../devices/virtual/dmi/id'),
                             ('/sys/class/net/nic1', '../../devices/pci0000:00/0000:00:01.0/net/nic1')]:
            link = self.root / name.lstrip('/')
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(target)

    def test_hv04_exact_role_uses_real_plan_apply_and_preserves_old_audit(self):
        self.hv04()
        plan = self.plan('unit-hv-04')
        self.assertEqual(plan['status'], 'READY', plan)
        self.assertEqual(plan['asset_id'], '285h-02')
        self.assertEqual(plan['identity_binding'], 'PHYSICAL_HOST_BOUND_NOT_CANONICAL')
        self.assertIn('lm-sensors', plan['missing_packages'])
        result = self.apply(plan)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['identity_binding'], 'PHYSICAL_HOST_BOUND_NOT_CANONICAL')
        self.assertEqual(self.engine.check('unit-hv-04')['status'], 'PASS')
        self.assertEqual(self.plan('285h-02')['status'], 'AUDIT_ONLY')
        self.assertEqual(self.apply(self.plan('285h-02'))['status'], 'BLOCKED')

    def test_hv04_each_identity_mismatch_or_missing_blocks_before_any_write(self):
        self.hv04()
        cases = [('/etc/hostname', 'unit-hv-03\n'),
                 ('/sys/devices/virtual/dmi/id/product_uuid', 'different\n'),
                 ('/sys/devices/virtual/dmi/id/product_serial', 'wrong-serial\n'),
                 ('/sys/devices/pci0000:00/0000:00:01.0/net/nic1/address', 'c8:ff:bf:0d:3a:db\n')]
        for name, wrong in cases:
            with self.subTest(name=name):
                path = self.root / name.lstrip('/')
                old = path.read_text()
                path.write_text(wrong)
                plan = self.plan('unit-hv-04')
                self.assertEqual(plan['status'], 'BLOCKED', plan)
                self.assertEqual(self.apply(plan)['status'], 'BLOCKED')
                path.write_text(old)
        (self.root / 'sys/devices/virtual/dmi/id/product_serial').unlink()
        self.assertEqual(self.plan('unit-hv-04')['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))
        self.assertFalse((self.root / 'reports').exists())

    def test_hv04_hardware_change_after_preview_blocks_apply(self):
        self.hv04()
        plan = self.plan('unit-hv-04')
        self.assertEqual(plan['status'], 'READY', plan)
        self.file('/sys/devices/virtual/dmi/id/product_serial', 'changed-after-plan\n')
        self.assertEqual(self.apply(plan)['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))
        self.assertFalse((self.root / 'reports').exists())

    def test_hv04_sysfs_link_escape_is_rejected_without_reading_outside(self):
        self.hv04()
        outside = self.root.parent / 'outside/net/nic1'
        outside.mkdir(parents=True)
        (outside / 'address').write_text('c8:ff:bf:0d:3a:65\n')
        link = self.root / 'sys/class/net/nic1'
        link.unlink()
        link.symlink_to(outside)
        self.assertEqual(self.plan('unit-hv-04')['status'], 'BLOCKED')
        self.assertEqual((outside / 'address').read_text(), 'c8:ff:bf:0d:3a:65\n')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_hv04_generated_bundle_contains_guard_and_runs_real_plan(self):
        self.hv04()
        spec = importlib.util.spec_from_file_location('hv04_builder', SOURCE / 'build_bundle.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        legacy = self.root.parent / 'legacy-fixture'
        legacy.mkdir()
        data = b'legacy fixture\n'
        (legacy / 'README.md').write_bytes(data)
        manifest = (hashlib.sha256(data).hexdigest() + '  README.md\n').encode()
        (legacy / 'SHA256SUMS').write_bytes(manifest)
        output = self.root.parent / 'generated-r5-fixture'
        builder.build_bundle(SOURCE.parents[1], legacy, output, hashlib.sha256(manifest).hexdigest())
        spec = importlib.util.spec_from_file_location('hv04_bundled_core', output / 'setup_core.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        engine = module.Engine(output, rootfs=self.root, runner=self.cmd, arch='x86_64', system='Linux')
        plan = engine.plan('unit-hv-04')
        self.assertEqual(plan['status'], 'READY', plan)
        self.assertEqual(plan['integrity']['state'], 'VERIFIED')
        self.file('/etc/hostname', 'unit-hv-03\n')
        self.assertEqual(engine.plan('unit-hv-04')['status'], 'BLOCKED')

    def test_hv04_precheck_identity_block_stops_before_apt(self):
        self.hv04()
        plan = self.plan('unit-hv-04')
        original = self.engine.io.call
        reads = []
        def drift_on_precheck(operation, **parameters):
            if operation == 'hardware_identity':
                reads.append(operation)
                if len(reads) == 2:
                    self.file('/sys/devices/virtual/dmi/id/product_serial', 'changed-at-precheck\n')
            return original(operation, **parameters)
        self.engine.io.call = drift_on_precheck
        result = self.apply(plan)
        self.assertEqual(result['status'], 'PARTIAL', result)
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_hv04_drift_after_apt_update_or_simulation_prevents_install(self):
        self.hv04()
        for marker in ('update', 'simulate'):
            with self.subTest(marker=marker):
                self.file('/sys/devices/virtual/dmi/id/product_serial', 'STI9322610290277\n')
                self.cmd = FakeCommands()
                self.cmd.installed['pve-manager'] = '9.2.1'
                def mutate(argv, **kw):
                    outcome = self.cmd(argv, **kw)
                    if marker == 'update' and argv[:2] == ['apt-get', 'update'] or marker == 'simulate' and argv[:2] == ['apt-get', '-s']:
                        self.file('/sys/devices/virtual/dmi/id/product_serial', 'changed-between-apt-stages\n')
                    return outcome
                self.engine.runner = mutate
                result = self.apply(self.plan('unit-hv-04'))
                self.assertEqual(result['status'], 'PARTIAL', result)
                self.assertFalse(any(a[0] == 'apt-get' and 'install' in a and '-s' not in a for a, _ in self.cmd.calls))

    def test_hv04_drift_after_ts_key_download_prevents_source_write(self):
        self.hv04()
        def mutate(argv, **kw):
            outcome = self.cmd(argv, **kw)
            if argv[0] == 'curl':
                self.file('/sys/devices/virtual/dmi/id/product_serial', 'changed-before-ts-source\n')
            return outcome
        self.engine.runner = mutate
        result = self.apply(self.plan('unit-hv-04', tailscale=True))
        self.assertEqual(result['status'], 'PARTIAL', result)
        self.assertFalse((self.root / 'etc/apt/sources.list.d/work-agent-tailscale.list').exists())
        self.assertFalse((self.root / 'usr/share/keyrings/work-agent-tailscale.gpg').exists())
        self.assertNotIn('tailscale', self.cmd.installed)

    def test_supported_ubuntu_and_attestation(self):
        plan = self.plan()
        self.assertEqual(plan['status'], 'READY')
        self.assertEqual(plan['profile'], 'ubuntu')
        self.assertEqual(plan['identity_binding'], 'OPERATOR_ATTESTED_NOT_CANONICAL')
        self.assertNotIn('a' * 32, json.dumps(plan))

    def test_unsupported_os_blocks(self):
        self.file('/etc/os-release', 'ID=debian\nVERSION_ID=12\n')
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_macos_blocks_without_commands(self):
        self.engine.system = 'Darwin'
        self.assertEqual(self.plan()['status'], 'BLOCKED')
        self.assertEqual(self.cmd.calls, [])

    def test_audit_roles_cannot_apply(self):
        for role in ('285h-02', 'UM870', '235h-B-角色未定'):
            with self.subTest(role=role):
                self.assertEqual(self.plan(role)['status'], 'AUDIT_ONLY')
                self.assertEqual(self.apply(self.plan(role))['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_role_os_mismatch(self):
        self.assertEqual(self.plan('285h-01')['status'], 'BLOCKED')

    def test_forwarding_blocks(self):
        self.file('/proc/sys/net/ipv4/ip_forward', '1')
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_unreadable_forwarding_blocks(self):
        (self.root / 'proc/sys/net/ipv4/ip_forward').unlink()
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_old_guard_blocks_without_deleting(self):
        guard = self.file('/etc/systemd/system/lab-egress-guard.service', '[Service]')
        self.assertEqual(self.plan()['status'], 'BLOCKED')
        self.assertTrue(guard.exists())

    def test_pve_workload_or_cluster_blocks(self):
        self.pve()
        for name in ('/etc/pve/nodes/pve/qemu-server/100.conf', '/etc/pve/nodes/pve/lxc/101.conf', '/etc/pve/corosync.conf', '/etc/corosync/corosync.conf', '/etc/ceph/ceph.conf'):
            path = self.file(name, 'existing')
            with self.subTest(name=name):
                self.assertEqual(self.plan('285h-01')['status'], 'BLOCKED')
            path.unlink()

    def test_pve_separate_packages_and_no_dropins(self):
        self.pve()
        plan = self.plan('285h-03')
        self.assertEqual(plan['status'], 'READY')
        self.assertEqual(set(plan['packages']), {'ca-certificates', 'curl', 'jq', 'tmux', 'smartmontools', 'nvme-cli', 'lm-sensors'})
        self.assertEqual(plan['configs'], [])

    def temperature_package_lifecycle(self, role):
        initial = self.plan(role)
        self.assertEqual(initial['status'], 'READY', initial)
        self.cmd.installed.update({name: '1.0' for name in initial['packages'] if name != 'lm-sensors'})
        self.cmd.installed.pop('lm-sensors', None)
        plan = self.plan(role)
        self.assertEqual(plan['missing_packages'], ['lm-sensors'])
        check = self.engine.check(role)
        self.assertEqual(check['checks']['packages'], {'state': 'PARTIAL', 'missing': ['lm-sensors']})
        self.cmd.simulation = 'Inst lm-sensors (1:3.6.2-2 fixture)\nConf lm-sensors (1:3.6.2-2 fixture)\n'
        result = self.apply(plan)
        self.assertEqual(result['status'], 'PASS', result)
        installs = [argv for argv, _ in self.cmd.calls if argv[0] == 'apt-get' and 'install' in argv and '-s' not in argv]
        self.assertEqual(len(installs), 1)
        self.assertEqual(installs[0][installs[0].index('install') + 1:], ['lm-sensors'])
        for flag in ('--no-remove', '--no-upgrade', '--no-install-recommends'):
            self.assertIn(flag, installs[0])
        self.assertEqual(self.engine.check(role)['checks']['packages'], {'state': 'PASS', 'missing': []})
        before = len(self.cmd.calls)
        self.assertEqual(self.apply(self.plan(role))['status'], 'PASS')
        self.assertFalse(any(argv[0] == 'apt-get' for argv, _ in self.cmd.calls[before:]))
        self.assertFalse(any(argv[0] in ('sensors-detect', 'modprobe', 'pwmconfig', 'fancontrol') for argv, _ in self.cmd.calls))

    def test_pve_temperature_package_is_missing_then_installed(self):
        for role in ('285h-01', '285h-03'):
            with self.subTest(role=role):
                self.cmd.installed = {}
                self.cmd.calls.clear()
                self.pve()
                self.temperature_package_lifecycle(role)

    def test_ubuntu_temperature_package_is_missing_then_installed(self):
        for version, codename, arch in (('24.04', 'noble', 'x86_64'), ('26.04', 'resolute', 'aarch64')):
            with self.subTest(version=version, arch=arch):
                self.file('/etc/os-release', 'ID=ubuntu\nVERSION_ID=%s\nVERSION_CODENAME=%s\n' % (version, codename))
                self.engine.arch = arch
                self.cmd.installed = {}
                self.cmd.calls.clear()
                self.temperature_package_lifecycle('235h-A')

    def test_generated_bundle_plan_requires_temperature_package(self):
        builder_path = SOURCE / 'build_bundle.py'
        builder_spec = importlib.util.spec_from_file_location('temperature_bundle_builder', builder_path)
        builder = importlib.util.module_from_spec(builder_spec)
        builder_spec.loader.exec_module(builder)
        legacy = Path(self.temp.name).resolve() / 'legacy-fixture'
        legacy.mkdir()
        legacy_bytes = b'legacy fixture\n'
        (legacy / 'README.md').write_bytes(legacy_bytes)
        legacy_manifest = (hashlib.sha256(legacy_bytes).hexdigest() + '  README.md\n').encode()
        (legacy / 'SHA256SUMS').write_bytes(legacy_manifest)
        output = Path(self.temp.name).resolve() / 'generated-bundle'
        built = builder.build_bundle(SOURCE.parents[1], legacy, output, hashlib.sha256(legacy_manifest).hexdigest())
        self.assertEqual(built['target_installation'], 'NOT_RUN_BY_BUILD')
        core_spec = importlib.util.spec_from_file_location('temperature_bundled_core', output / 'setup_core.py')
        bundled_core = importlib.util.module_from_spec(core_spec)
        core_spec.loader.exec_module(bundled_core)
        self.pve()
        engine = bundled_core.Engine(output, rootfs=self.root, runner=self.cmd, arch='x86_64', system='Linux')
        plan = engine.plan('285h-03')
        self.assertEqual(plan['status'], 'READY', plan)
        self.assertEqual(plan['integrity']['state'], 'VERIFIED')
        self.assertIn('lm-sensors', plan['missing_packages'])

    def test_noninteractive_and_nonroot_refuse(self):
        for arguments in ({'confirmed': True, 'interactive': False, 'uid': 0}, {'confirmed': True, 'interactive': True, 'uid': 501}, {'confirmed': False, 'interactive': True, 'uid': 0}):
            result = self.engine.apply(self.plan(), report_base=self.root / 'reports', **arguments)
            self.assertEqual(result['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_unpacked_plan_but_no_apply(self):
        (self.bundle / 'SHA256SUMS').unlink()
        self.assertEqual(self.plan()['integrity']['state'], 'UNPACKAGED')
        self.assertEqual(self.apply()['status'], 'BLOCKED')

    def test_tampered_bundle_blocks_before_package_mutation(self):
        (self.bundle / 'resources/packages/ubuntu-ops.txt').write_text('evil\n')
        self.assertEqual(self.apply()['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_identity_drift_blocks(self):
        plan = self.plan()
        self.file('/etc/machine-id', 'b' * 32)
        self.assertEqual(self.apply(plan)['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_dangerous_apt_simulation_blocks(self):
        for output in ('Remv proxmox-ve [9]', 'Inst pve-manager [9.1] (9.2 repo)', 'Inst libc6 [2.39] (2.40 repo)', 'Inst curl [1.0] (2.0 repo)'):
            self.cmd.simulation = output
            result = self.apply()
            self.assertEqual(result['status'], 'PARTIAL')
            self.assertFalse(any(a[0] == 'apt-get' and 'install' in a and '-s' not in a for a, _ in self.cmd.calls))
            self.cmd.calls.clear()

    def test_install_is_missing_only_and_bounded_native_output(self):
        self.cmd.installed['curl'] = '1.2'
        result = self.apply()
        self.assertEqual(result['status'], 'PASS', result)
        installs = [(a, kw) for a, kw in self.cmd.calls if a[0] == 'apt-get' and 'install' in a and '-s' not in a]
        self.assertEqual(len(installs), 1)
        argv, kw = installs[0]
        self.assertNotIn('curl', argv[argv.index('install') + 1:])
        for flag in ('--no-remove', '--no-upgrade', '--no-install-recommends'):
            self.assertIn(flag, argv)
        self.assertFalse(kw['capture'])
        self.assertEqual(kw['env']['NEEDRESTART_SUSPEND'], '1')

    def test_config_backup_metadata_and_idempotence(self):
        path = self.file('/etc/systemd/journald.conf.d/90-work-agent.conf', '[Journal]\nSystemMaxUse=1G\n')
        path.chmod(0o640)
        original_mtime = path.stat().st_mtime_ns
        result = self.apply()
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(path.read_bytes(), (self.bundle / 'resources/configs/journald-work-agent.conf').read_bytes())
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        backups = result['backups']
        self.assertTrue(any(Path(b['backup']).stat().st_mtime_ns == original_mtime for b in backups if b['existed']))
        self.assertTrue(any(Path(b['backup']).read_text().endswith('SystemMaxUse=1G\n') for b in backups if b['existed']))
        self.cmd.calls.clear()
        before = path.stat().st_mtime_ns
        again = self.apply()
        self.assertEqual(again['status'], 'PASS', again)
        self.assertEqual(path.stat().st_mtime_ns, before)
        self.assertFalse(any(a[:2] == ['systemctl', 'restart'] for a, _ in self.cmd.calls))
        report = Path(result['report_path'])
        self.assertEqual(report.stat().st_mode & 0o777, 0o600)
        self.assertEqual(report.parent.stat().st_mode & 0o777, 0o700)

    def test_config_parent_symlink_blocks(self):
        directory = self.root / 'etc/systemd/journald.conf.d'
        shutil.rmtree(directory)
        directory.symlink_to(self.root / 'etc/apt/apt.conf.d')
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_config_drift_between_preview_and_apply_blocks(self):
        plan = self.plan()
        self.file('/etc/systemd/journald.conf.d/90-work-agent.conf', 'someone else')
        self.assertEqual(self.apply(plan)['status'], 'BLOCKED')

    def test_apt_failure_stops_followup_writes(self):
        self.cmd.fail = 'apt-get update'
        result = self.apply()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertIn('401', result['next_steps'][0])
        self.assertFalse((self.root / 'etc/systemd/journald.conf.d/90-work-agent.conf').exists())

    def test_timeout_is_unknown_and_stops(self):
        self.cmd.timeout = 'apt-get'
        result = self.apply()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual(result['steps'][0]['state'], 'UNKNOWN')
        self.assertIn('dpkg --audit', ' '.join(result['next_steps']))

    def test_ssh_socket_activation_is_healthy(self):
        result = self.engine.check('235h-A')
        self.assertEqual(result['checks']['ssh']['state'], 'PASS')

    def test_journald_effective_override_fails(self):
        self.cmd.journal += '\nSystemMaxUse=2G\n'
        self.assertEqual(self.apply()['status'], 'PARTIAL')

    def test_tailscale_default_has_no_mutation(self):
        self.assertEqual(self.apply()['status'], 'PASS')
        self.assertFalse(any(a[0] in ('tailscale', 'curl') for a, _ in self.cmd.calls))

    def test_installed_tailscale_preserved(self):
        self.cmd.installed['tailscale'] = '1.90'
        self.assertEqual(self.apply(self.plan(tailscale=True, login=True))['status'], 'PASS')
        self.assertFalse(any(a[:2] == ['tailscale', 'up'] for a, _ in self.cmd.calls))

    def test_tailscale_login_flags_and_secrets_absent(self):
        result = self.apply(self.plan(tailscale=True, login=True))
        self.assertEqual(result['status'], 'PASS', result)
        up = [(a, kw) for a, kw in self.cmd.calls if a[:2] == ['tailscale', 'up']]
        self.assertEqual(up[0][0], ['tailscale', 'up', '--accept-dns=false', '--accept-routes=false', '--ssh=false'])
        self.assertFalse(up[0][1]['capture'])
        self.assertNotIn('SECRET_AUTH_URL', json.dumps(result))

    def test_timeout_receipt_blocks_automatic_retry(self):
        self.cmd.timeout = 'apt-get'
        first = self.apply()
        self.assertEqual(first['status'], 'PARTIAL')
        self.cmd.timeout = None
        self.cmd.calls.clear()
        again = self.apply()
        self.assertEqual(again['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_literal_machine_identity_cannot_be_forged_into_apply(self):
        plan = self.plan()
        plan['packages'] = ['injected-package']
        self.assertEqual(self.apply(plan)['status'], 'BLOCKED')

    def test_disabled_ssh_with_other_listener_is_not_pass(self):
        original = self.cmd
        def commands(argv, **kw):
            result = original(argv, **kw)
            if argv[0] == 'ss':
                result['stdout'] = 'LISTEN 0 20 127.0.0.1:8080 0.0.0.0:* users:(("python",pid=4,fd=4))'
            return result
        self.engine.runner = commands
        self.assertEqual(self.engine.check('235h-A')['checks']['ssh']['state'], 'PARTIAL')

    def test_test_root_requires_injected_runner(self):
        with self.assertRaises(ValueError):
            core.Engine(self.bundle, rootfs=self.root, system='Linux')

    def test_new_dependencies_are_disclosed_without_upgrades(self):
        self.cmd.simulation = 'Inst python3.12-venv (3.12.3 repo)'
        result = self.apply()
        self.assertEqual(result['status'], 'PASS', result)
        self.assertIn('python3.12-venv', result['apt_new_dependencies'])

    def test_bootstrap_verifies_before_importing_tampered_module(self):
        marker = self.bundle / 'UNTRUSTED_RAN'
        target = self.bundle / 'setup_core.py'
        target.write_text('from pathlib import Path\nPath(' + repr(str(marker)) + ').touch()\n' + target.read_text())
        result = core.run_bounded(['bash', str(self.bundle / 'setup.sh'), '--help'], timeout=20)
        self.assertNotEqual(result['returncode'], 0)
        self.assertFalse(marker.exists())
        self.assertIn('BLOCKED', result['stderr'] or '')

    def test_ubuntu_26_arm64_is_supported(self):
        self.file('/etc/os-release', 'ID=ubuntu\nVERSION_ID=26.04\nVERSION_CODENAME=resolute\n')
        self.engine.arch = 'aarch64'
        self.assertEqual(self.plan()['status'], 'READY')

    def test_pve_apply_never_writes_ubuntu_or_platform_files(self):
        self.pve()
        before = (self.root / 'etc/hostname').read_bytes()
        result = self.apply(self.plan('285h-01'))
        self.assertEqual(result['status'], 'PASS', result)
        self.assertFalse((self.root / 'etc/systemd/journald.conf.d/90-work-agent.conf').exists())
        self.assertFalse((self.root / 'etc/apt/apt.conf.d/99work-agent-no-auto-reboot').exists())
        self.assertEqual((self.root / 'etc/hostname').read_bytes(), before)
        self.assertFalse(any('qemu-guest-agent' in a for a, _ in self.cmd.calls))

    def test_tailscale_auth_timeout_preserves_partial_without_auth_url(self):
        self.cmd.timeout = 'tailscale up'
        result = self.apply(self.plan(tailscale=True, login=True))
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertNotIn('SECRET_AUTH_URL', Path(result['report_path']).read_text())
        self.assertEqual(result['steps'][-1]['state'], 'UNKNOWN')

    def test_standard_os_release_symlink_uses_fixture_usr_lib(self):
        release = self.root / 'etc/os-release'
        content = release.read_text()
        release.unlink()
        self.file('/usr/lib/os-release', content)
        release.symlink_to('../usr/lib/os-release')
        self.assertEqual(self.plan()['status'], 'READY')

    def test_directory_scan_failure_is_not_empty(self):
        with mock.patch.object(fs_ops.os, 'scandir', side_effect=PermissionError('fixture unreadable')):
            with self.assertRaises(PermissionError):
                fs_ops.facts(self.root)

    def test_fake_runner_must_never_use_real_root(self):
        with self.assertRaises(ValueError):
            core.Engine(self.bundle, rootfs='/', runner=self.cmd, system='Linux')

    def test_zero_menu_index_is_rejected_before_plan(self):
        with mock.patch.object(fleet_setup, 'Engine') as engine, mock.patch.object(fleet_setup, 'show'), mock.patch('builtins.input', return_value='0'), mock.patch.object(sys.stdin, 'isatty', return_value=True), mock.patch.object(sys.stdout, 'isatty', return_value=True):
            self.assertEqual(fleet_setup.main(['--plan']), 3)
            engine.return_value.plan.assert_not_called()

    def test_pve_standard_top_level_links_are_not_workloads(self):
        self.pve()
        for kind in ('qemu-server', 'lxc'):
            directory = self.root / ('etc/pve/nodes/new-host/' + kind)
            directory.mkdir(parents=True)
            (self.root / ('etc/pve/' + kind)).symlink_to('nodes/new-host/' + kind)
        self.assertEqual(self.plan('285h-01')['status'], 'READY')

    def test_usrmerge_lib_link_is_read_only_and_supported(self):
        (self.root / 'usr/lib/systemd/system').mkdir(parents=True)
        (self.root / 'lib').symlink_to('usr/lib')
        self.assertEqual(self.plan()['status'], 'READY')

    def test_unknown_lib_link_blocks_without_following(self):
        (self.root / 'lib').symlink_to('/outside-trusted-root')
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_tailscale_source_write_has_unknown_checkpoint(self):
        original = self.engine.io.call
        def operations(name, **kw):
            if name == 'tailscale_source':
                reports = list((self.root / 'reports').glob('run-*/report.json'))
                receipt = json.loads(reports[-1].read_text())
                self.assertEqual(receipt['steps'][-1]['name'], 'tailscale-source')
                self.assertEqual(receipt['steps'][-1]['state'], 'IN_PROGRESS')
                raise core.Blocked('fixture interrupted source write')
            return original(name, **kw)
        self.engine.io.call = operations
        result = self.apply(self.plan(tailscale=True))
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertEqual(result['steps'][-1]['state'], 'IN_PROGRESS')

    def test_unlisted_bytecode_cannot_bypass_verified_source(self):
        target = self.bundle / 'setup_core.py'
        marker = self.bundle / 'UNTRUSTED_BYTECODE_RAN'
        source = 'from pathlib import Path\nPath(' + repr(str(marker)) + ').touch()\n' + target.read_text()
        with mock.patch.object(sys, 'pycache_prefix', None):
            cache = Path(importlib.util.cache_from_source(str(target)))
        cache.parent.mkdir(parents=True)
        cache.write_bytes(importlib.util.MAGIC_NUMBER + struct.pack('<I', 1) + b'00000000' + marshal.dumps(compile(source, str(target), 'exec')))
        result = core.run_bounded(['bash', str(self.bundle / 'setup.sh'), '--help'], timeout=20)
        self.assertNotEqual(result['returncode'], 0)
        self.assertFalse(marker.exists())

    def test_valid_finder_metadata_is_not_execution_input(self):
        (self.bundle / '.DS_Store').write_bytes(b'\x00\x00\x00\x01Bud1')
        header = bytes.fromhex('0005160700020000') + bytes(16) + (1).to_bytes(2, 'big')
        descriptor = (9).to_bytes(4, 'big') + (38).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
        (self.bundle / '._setup_core.py').write_bytes(header + descriptor + b'X')
        plan = self.plan()
        self.assertEqual(plan['status'], 'READY', plan)
        self.assertEqual(plan['integrity']['state'], 'VERIFIED')
        result = core.run_bounded(['bash', str(self.bundle / 'setup.sh'), '--help'], timeout=20)
        self.assertEqual(result['returncode'], 0, result)

    def test_fake_appledouble_is_rejected(self):
        (self.bundle / '._setup_core.py').write_text('unlisted metadata-shaped file')
        self.assertEqual(self.plan()['status'], 'BLOCKED')

    def test_manual_tailscale_state_preserved_without_package(self):
        self.file('/var/lib/tailscale/tailscaled.state', 'NEVER_READ_EXISTING_STATE')
        result = self.apply(self.plan(tailscale=True, login=True))
        self.assertEqual(result['status'], 'PASS', result)
        self.assertFalse(any(a[0] in ('curl', 'tailscale') for a, _ in self.cmd.calls))
        self.assertNotIn('NEVER_READ_EXISTING_STATE', json.dumps(result))

    def test_half_installed_packages_block_before_apt(self):
        for status in ('iU ', 'iF ', 'iiR'):
            self.cmd.installed['proxmox-kernel-6.17'] = '1.0'
            self.cmd.statuses['proxmox-kernel-6.17'] = status
            with self.subTest(status=status):
                self.assertEqual(self.plan()['status'], 'BLOCKED')
        self.assertFalse(any(a[0] == 'apt-get' for a, _ in self.cmd.calls))

    def test_held_installed_package_is_preserved(self):
        self.cmd.installed['curl'] = '1.0'
        self.cmd.statuses['curl'] = 'hi '
        self.assertNotIn('curl', self.plan()['missing_packages'])

    def test_simulation_conf_existing_critical_package_blocks(self):
        self.cmd.simulation = 'Conf proxmox-kernel-6.17 (1.0 repo)'
        result = self.apply()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertFalse(any(a[0] == 'apt-get' and 'install' in a and '-s' not in a for a, _ in self.cmd.calls))

    def cold_ssh(self):
        self.cmd = ColdSSHCommands()
        self.engine.runner = self.cmd

    def test_cold_ssh_first_apply_starts_existing_service_once(self):
        self.cold_ssh()
        plan = self.plan()
        self.assertTrue(plan['ssh_activation']['eligible'])
        self.assertTrue(any('启动既有SSH' in item for item in plan['notices']))
        result = self.apply(plan)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(sum(a == ['systemctl', 'start', 'ssh.service'] for a, _ in self.cmd.calls), 1)
        self.cmd.calls.clear()
        self.assertEqual(self.apply()['status'], 'PASS')
        self.assertFalse(any(a == ['systemctl', 'start', 'ssh.service'] for a, _ in self.cmd.calls))

    def test_cold_ssh_plan_and_check_remain_read_only(self):
        self.cold_ssh()
        self.plan()
        self.assertEqual(self.engine.check('235h-A')['checks']['ssh']['state'], 'PARTIAL')
        self.assertFalse(any(a[:2] == ['systemctl', 'start'] for a, _ in self.cmd.calls))

    def test_cold_ssh_unlinked_or_unloaded_or_inactive_socket_never_starts(self):
        self.cold_ssh()
        for field in ('linked', 'loaded', 'socket_active'):
            setattr(self.cmd, field, False)
            self.assertFalse(self.plan()['ssh_activation']['eligible'])
            setattr(self.cmd, field, True)
        self.cmd.linked = False
        self.assertEqual(self.apply()['status'], 'PARTIAL')
        self.assertFalse(any(a[:2] == ['systemctl', 'start'] for a, _ in self.cmd.calls))

    def test_cold_ssh_other_syntax_error_is_not_repaired(self):
        self.cold_ssh()
        self.cmd.ssh_error = '/etc/ssh/sshd_config line 9: Bad configuration option: Broken'
        self.assertEqual(self.apply()['status'], 'PARTIAL')
        self.assertFalse(any(a[:2] == ['systemctl', 'start'] for a, _ in self.cmd.calls))

    def test_cold_ssh_start_failure_remains_partial(self):
        self.cold_ssh()
        self.cmd.fail = 'systemctl start ssh.service'
        result = self.apply()
        self.assertEqual(result['status'], 'PARTIAL')
        self.assertTrue(any(step['name'] == 'ssh-service-start' and step['state'] == 'FAILED' for step in result['steps']))

    def test_cold_ssh_pve_never_starts_service(self):
        self.cold_ssh()
        self.pve()
        self.assertEqual(self.apply(self.plan('285h-01'))['status'], 'PARTIAL')
        self.assertFalse(any(a[:2] == ['systemctl', 'start'] for a, _ in self.cmd.calls))

    def test_optional_timezone_verified(self):
        self.assertEqual(self.apply(self.plan(timezone=True))['status'], 'PASS')
        self.assertTrue(any(a == ['timedatectl', 'set-timezone', 'Asia/Shanghai'] for a, _ in self.cmd.calls))

    def test_check_does_not_mutate(self):
        self.engine.check('235h-A')
        self.assertFalse(any(a[0] == 'apt-get' or a[:2] == ['systemctl', 'restart'] for a, _ in self.cmd.calls))


if __name__ == '__main__':
    unittest.main()

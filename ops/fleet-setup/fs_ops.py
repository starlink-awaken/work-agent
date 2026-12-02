#!/usr/bin/env python3
"""固定文件操作子进程；调用方必须通过canonical run_bounded执行。"""
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import posixpath
import stat
import sys
import tempfile

LIMIT = 2 * 1024 * 1024
CONFIGS = {
    '/etc/systemd/journald.conf.d/90-work-agent.conf': 'configs/journald-work-agent.conf',
    '/etc/apt/apt.conf.d/99work-agent-no-auto-reboot': 'configs/apt-no-auto-reboot.conf',
}


def safe_path(path):
    path = Path(path).absolute()
    for part in (path,) + tuple(path.parents):
        if part.is_symlink():
            raise ValueError('拒绝软链路径: ' + str(part))
    return path


def read_bytes(path, limit=LIMIT):
    path = safe_path(path)
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError('文件超出读取上限')
    return data


def fingerprint(path):
    path = safe_path(path)
    try:
        info = path.stat()
    except FileNotFoundError:
        return {'exists': False}
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('目标不是普通文件: ' + str(path))
    return dict(exists=True, sha256=hashlib.sha256(read_bytes(path)).hexdigest(),
                mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns)


def atomic_bytes(path, data, metadata=None, preserve_times=False):
    path = safe_path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
    safe_path(path.parent)
    descriptor, tmp = tempfile.mkstemp(prefix='.fleet-setup-', dir=str(path.parent))
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), metadata.get('mode', 0o644) if metadata else 0o644)
            if metadata and os.geteuid() == 0:
                os.fchown(stream.fileno(), metadata['uid'], metadata['gid'])
            os.fsync(stream.fileno())
        if preserve_times and metadata and 'mtime_ns' in metadata:
            os.utime(tmp, ns=(metadata['mtime_ns'], metadata['mtime_ns']))
        os.replace(tmp, path)
        directory = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def facts(root):
    def at(name):
        return root / name.lstrip('/')

    def exists_known(path):
        try:
            os.stat(path)
            return True
        except FileNotFoundError:
            return False

    def children(path):
        relative = path.relative_to(root)
        if relative.parts and relative.parts[0] == 'lib' and (root / 'lib').is_symlink():
            target = os.readlink(root / 'lib')
            logical = posixpath.normpath(target if target.startswith('/') else '/' + target)
            if logical != '/usr/lib':
                raise ValueError('只允许/lib至/usr/lib标准usrmerge只读链')
            path = root / 'usr/lib' / Path(*relative.parts[1:])
        safe_path(path)
        if not exists_known(path):
            return []
        if not stat.S_ISDIR(os.stat(path).st_mode):
            raise ValueError('应为目录，无法判定保护条件: ' + str(path))
        # 不使用Path.glob/exists吞掉PermissionError等读取错误。
        with os.scandir(path) as stream:
            return list(stream)

    release = at('/etc/os-release')
    if release.is_symlink():
        target = os.readlink(release)
        logical = posixpath.normpath(target if target.startswith('/') else '/etc/' + target)
        if logical != '/usr/lib/os-release':
            raise ValueError('os-release只允许发行版标准/usr/lib/os-release只读链')
        safe_path(release.parent)
        release = at('/usr/lib/os-release')
    values = {}
    for line in read_bytes(release).decode().splitlines():
        if '=' in line and not line.startswith('#'):
            key, value = line.split('=', 1)
            values[key] = value.strip('"\'')
    mid = read_bytes(at('/etc/machine-id'), 256).strip()
    if len(mid) != 32 or any(c not in b'0123456789abcdef' for c in mid):
        raise ValueError('machine-id格式不明，不能确认身份')
    guards = []
    for name in ('/etc/systemd/system', '/run/systemd/system', '/usr/lib/systemd/system', '/lib/systemd/system', '/usr/local/sbin', '/usr/local/bin', '/etc'):
        for entry in children(at(name)):
            if 'lab-egress-guard' in entry.name:
                guards.append(str(Path(entry.path).relative_to(root)))
    workload = []
    pve_root = at('/etc/pve')
    pve_present = exists_known(pve_root)
    for entry in children(pve_root):
        if entry.name in ('corosync.conf', 'ceph.conf'):
            workload.append(str(Path(entry.path).relative_to(root)))
    for node in children(pve_root / 'nodes'):
        if node.is_symlink():
            raise ValueError('PVE节点目录软链，无法判定既有工作负载')
        if not node.is_dir(follow_symlinks=False):
            continue
        for kind in ('qemu-server', 'lxc'):
            for entry in children(Path(node.path) / kind):
                if entry.name.endswith('.conf'):
                    workload.append(str(Path(entry.path).relative_to(root)))
    if exists_known(at('/etc/corosync/corosync.conf')):
        workload.append('etc/corosync/corosync.conf')
    for entry in children(at('/etc/ceph')):
        if entry.name.endswith('.conf'):
            workload.append(str(Path(entry.path).relative_to(root)))
    forwarding = {}
    for name in ('/proc/sys/net/ipv4/ip_forward', '/proc/sys/net/ipv6/conf/all/forwarding'):
        try:
            forwarding[name] = read_bytes(at(name), 128).decode().strip()
        except (OSError, ValueError):
            forwarding[name] = 'UNKNOWN'
    tailscale_evidence = []
    for name in ('/usr/bin/tailscale', '/usr/sbin/tailscaled', '/usr/local/bin/tailscale', '/usr/local/bin/tailscaled', '/usr/local/sbin/tailscaled', '/var/lib/tailscale/tailscaled.state', '/etc/systemd/system/tailscaled.service', '/usr/lib/systemd/system/tailscaled.service'):
        try:
            os.lstat(at(name))
            tailscale_evidence.append(name)
        except FileNotFoundError:
            pass
    declared_hostname = read_bytes(at('/etc/hostname'), 1024).decode().strip()
    return dict(os=values, hostname=platform.node() if root == Path('/') else declared_hostname,
                machine_id_sha256=hashlib.sha256(mid).hexdigest(), guard_paths=sorted(set(guards)),
                pve_present=pve_present, pve_workloads=sorted(workload), forwarding=forwarding, tailscale_evidence=tailscale_evidence)


def hardware_identity(root):
    """Only the new hv04 role requests these bounded, read-only sysfs values."""
    def value(name, kind):
        resolved = (root / name).resolve(strict=True)
        if not resolved.is_relative_to(root / 'sys/devices'):
            raise ValueError('硬件身份sysfs链接越出本机devices边界')
        if kind == 'dmi' and resolved.parent != root / 'sys/devices/virtual/dmi/id':
            raise ValueError('DMI身份不是标准内核路径')
        if kind == 'nic' and (resolved.name != 'address' or resolved.parent.name != 'nic1' or resolved.parent.parent.name != 'net'):
            raise ValueError('nic1身份路径不匹配')
        return read_bytes(resolved, 512).decode().strip()
    return dict(product_uuid=value('sys/class/dmi/id/product_uuid', 'dmi').lower(),
                product_serial=value('sys/class/dmi/id/product_serial', 'dmi'),
                nic1_mac=value('sys/class/net/nic1/address', 'nic').lower())


def metadata_sidecar(path):
    if path.name == '.DS_Store':
        if path.stat().st_size > 1048576:
            return False
        data = path.read_bytes()
        return len(data) <= 1048576 and data.startswith(bytes.fromhex('0000000142756431'))
    if not path.name.startswith('._'):
        return False
    buddy = path.with_name(path.name[2:])
    if buddy.is_symlink() or not (buddy.is_file() or buddy.is_dir()) or path.stat().st_size > 65536:
        return False
    data = path.read_bytes()
    if len(data) < 26 or data[:8] != bytes.fromhex('0005160700020000'):
        return False
    count = int.from_bytes(data[24:26], 'big')
    end = 26 + count * 12
    if not count or count > 64 or end > len(data):
        return False
    for index in range(count):
        entry = data[26 + index * 12:38 + index * 12]
        offset = int.from_bytes(entry[4:8], 'big')
        length = int.from_bytes(entry[8:12], 'big')
        if offset < end or offset + length > len(data):
            return False
    return True


def integrity(bundle):
    manifest = safe_path(bundle / 'SHA256SUMS')
    if not manifest.exists():
        return {'state': 'UNPACKAGED', 'reason': '开发树无SHA256SUMS，仅允许预览/检查'}
    raw = read_bytes(manifest)
    entries = {}
    for line in raw.decode('utf-8').splitlines():
        if not line:
            continue
        digest, name = line.split('  ', 1)
        relative = Path(name)
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest) or relative.is_absolute() or '..' in relative.parts or name in entries:
            raise ValueError('SHA256SUMS格式或路径无效')
        if hashlib.sha256(read_bytes(bundle / relative)).hexdigest() != digest:
            raise ValueError('SHA256SUMS不匹配: ' + name)
        entries[name] = digest
    required = {'setup.sh', 'fleet_setup.py', 'setup_core.py', 'fs_ops.py', 'lib/_bounded_read.py'}
    for path in bundle.rglob('*'):
        relative = path.relative_to(bundle).as_posix()
        if path.is_symlink() or '__pycache__' in path.parts or path.suffix in ('.pyc', '.pyo', '.so', '.pyd', '.dylib'):
            raise ValueError('拒绝可加载缓存/扩展或软链: ' + relative)
        if not path.is_file() or relative == 'SHA256SUMS':
            continue
        if metadata_sidecar(path):
            continue
        if path.name.startswith('._'):
            raise ValueError('AppleDouble格式/同名文件校验失败: ' + relative)
        required.add(relative)
    if not required.issubset(entries):
        raise ValueError('清单缺少执行依赖: ' + ','.join(sorted(required - entries.keys())))
    return {'state': 'VERIFIED', 'manifest_sha256': hashlib.sha256(raw).hexdigest()}


def config_plan(root, bundle):
    output = []
    for name, resource in CONFIGS.items():
        data = read_bytes(bundle / 'resources' / resource)
        before = fingerprint(root / name.lstrip('/'))
        digest = hashlib.sha256(data).hexdigest()
        output.append(dict(path=name, resource=resource, before=before, sha256=digest,
                           changed=not before['exists'] or before['sha256'] != digest))
    return output


def apply_config(root, bundle, item, report_dir):
    if item['path'] not in CONFIGS or CONFIGS[item['path']] != item['resource']:
        raise ValueError('配置不在固定白名单')
    path = root / item['path'].lstrip('/')
    before = fingerprint(path)
    if before != item['before']:
        raise ValueError('预览后配置已改变: ' + item['path'])
    data = read_bytes(bundle / 'resources' / item['resource'])
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        raise ValueError('配置资源发生漂移')
    if not item['changed']:
        return {'changed': False}
    backup = safe_path(report_dir / ('backup-' + path.name))
    receipt = dict(path=item['path'], existed=before['exists'], before=before, after_sha256=item['sha256'])
    if before['exists']:
        atomic_bytes(backup, read_bytes(path), before, preserve_times=True)
        receipt['backup'] = str(backup)
        receipt['restore'] = '先核目标当前SHA256仍为after_sha256；再以root用cp --preserve=mode,ownership,timestamps ' + str(backup) + ' ' + item['path']
    else:
        receipt['restore'] = '此文件原不存在；先核目标当前SHA256仍为after_sha256，再手动移除该文件: ' + item['path']
    atomic_bytes(path, data, before if before['exists'] else None)
    if fingerprint(path)['sha256'] != item['sha256']:
        raise ValueError('配置写后读回失败')
    receipt['restore'] += '；journald文件恢复后systemctl restart systemd-journald，再运行本向导--check'
    return {'changed': True, 'backup': receipt}


def dispatch(request):
    root = Path(request.get('rootfs', '/')).absolute()
    bundle = Path(request['bundle']).absolute()
    operation = request['op']
    if operation == 'facts':
        return facts(root)
    if operation == 'hardware_identity':
        return hardware_identity(root)
    if operation == 'integrity':
        return integrity(bundle)
    if operation == 'packages':
        name = request['profile']
        if name not in ('ubuntu', 'pve'):
            raise ValueError('未知包清单')
        return [line.strip() for line in read_bytes(bundle / ('resources/packages/' + name + '-ops.txt')).decode().splitlines() if line.strip() and not line.startswith('#')]
    if operation == 'configs':
        return config_plan(root, bundle)
    if operation == 'apply_config':
        return apply_config(root, bundle, request['item'], Path(request['report_dir']))
    if operation == 'prior_transactions':
        base = safe_path(request['base'])
        if not base.exists():
            return []
        outstanding = []
        for path in sorted(base.glob('run-*/report.json')):
            data = json.loads(read_bytes(path))
            if data.get('status') == 'RUNNING' or any(step.get('state') in ('IN_PROGRESS', 'UNKNOWN') for step in data.get('steps', [])):
                outstanding.append(str(path))
        return outstanding
    if operation == 'report_dir':
        base = safe_path(request['base'])
        base.mkdir(parents=True, mode=0o700, exist_ok=True)
        safe_path(base)
        if base.stat().st_mode & 0o077 or base.stat().st_uid != os.geteuid():
            raise ValueError('报告父目录必须为当前root所有且权限0700')
        return tempfile.mkdtemp(prefix='run-', dir=str(base))
    if operation == 'report':
        target = safe_path(Path(request['report_dir']) / 'report.json')
        atomic_bytes(target, (json.dumps(request['report'], ensure_ascii=False, indent=2) + '\n').encode(), {'mode': 0o600, 'uid': os.geteuid(), 'gid': os.getegid()})
        return str(target)
    if operation == 'tailscale_source':
        # 只写本工具两个独占路径；已有源或key一律交由操作员核对。
        for name in ('/usr/share/keyrings/work-agent-tailscale.gpg', '/etc/apt/sources.list.d/work-agent-tailscale.list'):
            path = safe_path(root / name.lstrip('/'))
            if path.exists():
                raise ValueError('已存在Tailscale独占文件，需人工核对: ' + name)
        key = read_bytes(request['keyfile'], 65536)
        if not key or key.startswith(b'<'):
            raise ValueError('Tailscale公钥响应无效')
        atomic_bytes(root / 'usr/share/keyrings/work-agent-tailscale.gpg', key)
        atomic_bytes(root / 'etc/apt/sources.list.d/work-agent-tailscale.list', request['source'].encode())
        return {'state': 'WRITTEN'}
    raise ValueError('未知文件操作')


if __name__ == '__main__':
    try:
        payload = dispatch(json.load(sys.stdin))
        print(json.dumps({'ok': True, 'payload': payload}, ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'ok': False, 'reason': str(exc)}, ensure_ascii=False))
        sys.exit(1)

#!/usr/bin/env python3
"""Ubuntu 目标端只读采集；须由外层 GNU timeout 包围；不安装、不启动子进程。"""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import stat


def path_type(path):
    try:
        mode = Path(path).lstat().st_mode
        if stat.S_ISLNK(mode):
            return 'symlink'
        if stat.S_ISDIR(mode):
            return 'directory'
        if stat.S_ISCHR(mode):
            return 'character'
        return 'other'
    except FileNotFoundError:
        return 'absent'
    except OSError:
        return 'unknown'


def read_text(path):
    try:
        with Path(path).open('rb') as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                return None
            raw = handle.read(65537)
        if len(raw) > 65536:
            return None
        return raw.decode('utf-8')
    except (OSError, UnicodeError):
        return None


def guest_channel():
    """udev normally exposes this virtio port as a symlink to a character device."""
    try:
        target = Path('/dev/virtio-ports/org.qemu.guest_agent.0').resolve(strict=True)
        if not re.fullmatch(r'/dev/vport[0-9]+p[0-9]+', str(target)):
            return 'unknown'
        name = read_text('/sys/class/virtio-ports/' + target.name + '/name')
        if name is None or name.strip() != 'org.qemu.guest_agent.0':
            return 'unknown'
        return 'character' if stat.S_ISCHR(target.stat().st_mode) else 'other'
    except FileNotFoundError:
        return 'absent'
    except OSError:
        return 'unknown'


def collect(*, reader=read_text, classify=path_type, channel=guest_channel, environ=None, system=None, hostname=None, kernel=None):
    env = os.environ if environ is None else environ
    raw_id = reader('/etc/machine-id')
    valid_id = isinstance(raw_id, str) and bool(raw_id.strip())
    os_raw = reader('/etc/os-release')
    release = {}
    os_ok = isinstance(os_raw, str)
    if os_ok:
        try:
            for line in os_raw.splitlines():
                if not line or line.startswith('#'):
                    continue
                key, value = line.split('=', 1)
                fields = shlex.split(value)
                if key in release or len(fields) != 1:
                    raise ValueError('invalid release')
                release[key] = fields[0]
        except ValueError:
            os_ok = False
    try:
        rc_text = env.get('HOP3_VIRT_RC', '')
        rc = int(rc_text) if rc_text in ('0', '1') else None
    except (TypeError, ValueError):
        rc = None
    srv = classify('/srv')
    return {'schema_version': 1,
        'machine_id_status': 'OK' if valid_id else 'UNKNOWN',
        'machine_id_sha256': hashlib.sha256(raw_id.strip().encode()).hexdigest() if valid_id else None,
        'hostname': platform.node() if hostname is None else hostname,
        'system': platform.system() if system is None else system,
        'kernel_release': platform.release() if kernel is None else kernel,
        'os_status': 'OK' if os_ok and release.get('ID') and release.get('VERSION_ID') else 'UNKNOWN',
        'os_id': release.get('ID') if os_ok else None,
        'os_version': release.get('VERSION_ID') if os_ok else None,
        'pve_etc_type': classify('/etc/pve'), 'pve_binary_type': classify('/usr/bin/pveversion'),
        'virtualization': {'output': env.get('HOP3_VIRT'), 'returncode': rc},
        'srv_type': srv,
        'apps_type': classify('/srv/apps') if srv == 'directory' else ('absent' if srv == 'absent' else 'unknown'),
        'qga_channel_type': channel()}


if __name__ == '__main__':
    print(json.dumps(collect(), sort_keys=True))

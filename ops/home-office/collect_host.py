#!/usr/bin/env python3
"""Linux只读候选盘点；JSON到stdout，不验证身份或授予配置权限。"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402

TIMEOUT = 5
OUTPUT_LIMIT = 36864
BASE_COMMANDS = {
    'lscpu': ['lscpu', '--json'],
    'block_devices': ['lsblk', '--json', '--bytes', '--output', 'NAME,TYPE,SIZE,MODEL,FSTYPE,MOUNTPOINT'],
    'virtualization_context': ['systemd-detect-virt'],
}
NETWORK_COMMANDS = {'network_addresses': ['ip', '-j', 'address', 'show'],
                    'network_routes': ['ip', '-j', 'route', 'show']}
PVE_COMMANDS = {
    'pve_version': ['pveversion', '-v'], 'pve_storage': ['pvesm', 'status'],
    'pve_vms': ['qm', 'list'], 'pve_containers': ['pct', 'list'],
    'lvm_usage': ['lvs', '--reportformat', 'json', '--units', 'b', '--nosuffix', '-o',
                  'vg_name,lv_name,lv_size,data_percent,metadata_percent'],
}


def _which_unsafe(command):
    return shutil.which(command)


def _disk_usage_unsafe():
    total, used, free = shutil.disk_usage('/')
    return {'total_bytes': total, 'used_bytes': used, 'free_bytes': free}


def command_plan(include_network=False, include_pve=False):
    result = dict(BASE_COMMANDS)
    if include_network:
        result.update(NETWORK_COMMANDS)
    if include_pve:
        result.update(PVE_COMMANDS)
    return result


def read_record(path, limit=262144):
    status, value = _br.read_text_bounded(path, timeout=TIMEOUT, limit=limit + 1)
    if status != _br.STATUS_OK:
        return {'status': status, 'text': None, 'truncated': False}
    if not isinstance(value, str):
        return {'status': _br.STATUS_FAILED, 'text': None, 'truncated': False}
    if len(value) > limit:
        return {'status': 'OUTPUT_LIMIT', 'text': None, 'truncated': True}
    return {'status': status, 'text': value, 'truncated': False}


def run_read_command(argv):
    if argv not in list(command_plan(True, True).values()):
        raise ValueError('command is not in the fixed inventory command set')
    lookup_status, executable = _br.call_bounded(__file__, '_which_unsafe', [argv[0]], timeout=TIMEOUT)
    if lookup_status != _br.STATUS_OK:
        return {'status': 'timeout' if lookup_status == _br.STATUS_TIMEOUT else 'error',
                'read_status': lookup_status, 'command': argv, 'output': None}
    if not executable:
        return {'status': 'unavailable', 'read_status': _br.STATUS_MISSING,
                'command': argv, 'output': None}
    env = dict(os.environ, LC_ALL='C')
    result = _br.run_bounded([executable] + argv[1:], timeout=TIMEOUT, env=env,
                             stdin=subprocess.DEVNULL, max_output_bytes=OUTPUT_LIMIT)
    read_status = 'OUTPUT_LIMIT' if result.get('output_limit_exceeded') else result['status']
    # systemd's fixed detector uses rc=1/stdout=none for proven bare metal.
    # This is not a general exception for nonzero commands or incomplete reads.
    bare_metal = (argv == ['systemd-detect-virt'] and result.get('ran') is True
        and result.get('status') == _br.STATUS_FAILED
        and type(result.get('returncode')) is int and result['returncode'] == 1
        and result.get('stdout', '').strip() == 'none' and result.get('stderr') == ''
        and result.get('output_limit_exceeded') is False)
    if bare_metal:
        read_status = _br.STATUS_OK
    complete = result['ran'] and read_status == _br.STATUS_OK
    stdout = result['stdout']
    output = None
    if complete:
        try:
            output = json.loads(stdout)
        except ValueError:
            output = stdout.strip()
    return {'status': 'nonzero' if bare_metal else 'ok' if complete else 'timeout' if read_status == _br.STATUS_TIMEOUT else 'error',
            'read_status': read_status, 'command': argv, 'returncode': result['returncode'],
            'output': output, 'stderr': result['stderr'][:4096],
            'truncated': read_status == 'OUTPUT_LIMIT'}


def parse_os_release(text):
    result = {}
    for line in (text or '').splitlines():
        if '=' not in line or line.startswith('#'):
            continue
        key, value = line.split('=', 1)
        if key not in {'ID', 'ID_LIKE', 'NAME', 'PRETTY_NAME', 'VERSION_ID', 'VERSION_CODENAME'}:
            continue
        try:
            words = shlex.split(value)
            result[key] = words[0] if words else ''
        except ValueError:
            continue
    return result


def parse_cpu(text, architecture, logical_cpus):
    fields = {}
    for line in (text or '').split('\n\n', 1)[0].splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            fields[key.strip()] = value.strip()
    flag_text = fields.get('flags', fields.get('Features'))
    flags = set(flag_text.split()) if flag_text is not None else None
    return {'architecture': architecture, 'model_name': fields.get('model name') or fields.get('Processor'),
            'logical_cpus_visible': logical_cpus,
            'selected_features': {key: key in flags if flags is not None else None
                                  for key in ('vmx', 'svm', 'aes', 'avx', 'avx2', 'sse4_2', 'hypervisor')},
            'note': 'CPU view may be virtualized; not a performance benchmark.'}


def parse_memory(text):
    result = {'channel_configuration_verified': False}
    for line in (text or '').splitlines():
        m = re.fullmatch(r'(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)\s+kB', line)
        if m:
            result[m[1] + '_bytes'] = int(m[2]) * 1024
    return result


def collect(role, *, include_network=False, include_pve=False, reader=read_record,
            command_runner=run_read_command, disk_reader=None):
    records = {key: reader(path) for key, path in (
        ('os_release', '/etc/os-release'), ('cpu', '/proc/cpuinfo'),
        ('memory', '/proc/meminfo'), ('machine_id', '/etc/machine-id'))}
    text = lambda key: records[key]['text'] if records[key]['status'] == _br.STATUS_OK else None
    report = {'schema_version': 1, 'collector_version': 'work-agent-hop3-v1',
              'collected_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'read_only_inventory': True, 'logical_role': role,
              'actual_hostname': platform.node(), 'kernel_release': platform.release(),
              'os_release': parse_os_release(text('os_release')),
              'cpu': parse_cpu(text('cpu'), platform.machine(), os.cpu_count()),
              'memory': parse_memory(text('memory')), 'dmi_product': {}, 'commands': {},
              'read_status': {k: {'status': v['status'], 'truncated': v.get('truncated', False)}
                              for k, v in records.items()},
              'identity_hint': {'status': records['machine_id']['status'], 'machine_id_sha256': None,
                                'identity_verified': False},
              'limitations': ['Logical role is only a label, not identity verification or authorization.',
                              'No hardware health, channel layout, performance or restore validation.',
                              'No credentials, process environments, user files or database contents.',
                              'PVE storage plugins may contact remote storage when --include-pve is selected.',
                              'Read failures are unknown, never an absent device or healthy service.']}
    machine_id = text('machine_id')
    if machine_id and machine_id.strip():
        report['identity_hint']['machine_id_sha256'] = hashlib.sha256(machine_id.strip().encode()).hexdigest()
    for name in ('sys_vendor', 'product_name', 'board_name'):
        rec = reader('/sys/class/dmi/id/' + name, limit=512)
        report['read_status']['dmi_' + name] = {'status': rec['status'], 'truncated': rec.get('truncated', False)}
        if rec['status'] == _br.STATUS_OK and rec['text']:
            report['dmi_product'][name] = rec['text'].strip()
    status, payload = (disk_reader or (lambda: _br.call_bounded(
        __file__, '_disk_usage_unsafe', timeout=TIMEOUT)))()
    report['root_filesystem'] = payload if status == _br.STATUS_OK else None
    report['read_status']['root_filesystem'] = {'status': status}
    for name, argv in command_plan(include_network, include_pve).items():
        report['commands'][name] = command_runner(argv)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--role', default='unassigned')
    parser.add_argument('--include-network', action='store_true', help='Include IP/MAC/routes; sensitive local network data')
    parser.add_argument('--include-pve', action='store_true', help='Opt in to PVE reads; storage plugins may contact remote storage')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', args.role):
        parser.error('--role must contain 1-64 letters, digits, underscores or hyphens')
    if platform.system() != 'Linux':
        parser.error('Run on the authorized target Linux host, not the Mac control terminal')
    print(json.dumps(collect(args.role, include_network=args.include_network,
                             include_pve=args.include_pve), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

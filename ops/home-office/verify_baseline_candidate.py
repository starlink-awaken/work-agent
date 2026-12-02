#!/usr/bin/env python3
"""重新核对原始证据、候选清单及本次运行参数；只读，结果仅发 stdout。"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import select
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_inventory as renderer

require = renderer.require
HOST_KEYS = frozenset(('ansible_host', 'ansible_user', 'ansible_port', 'ansible_connection',
    'ansible_ssh_common_args', 'inventory_actual_hostname', 'node_kind',
    'inventory_machine_id_sha256', 'inventory_audit_sha256',
    'inventory_anchor_source_sha256', 'inventory_known_hosts_sha256'))
CONNECTION_KEYS = ('ansible_connection', 'ansible_host', 'ansible_user', 'ansible_port',
                   'ansible_ssh_common_args')
OVERRIDE_KEYS = ('ansible_ssh_extra_args', 'ansible_ssh_args', 'ansible_scp_extra_args',
    'ansible_sftp_extra_args', 'ansible_ssh_host', 'ansible_ssh_user', 'ansible_ssh_port',
    'ansible_ssh_executable', 'ansible_shell_executable', 'ansible_shell_type', 'ansible_become')


def candidate_hosts(candidate):
    require(set(candidate) == {'all'}, 'unexpected inventory root')
    root = candidate['all']
    require(isinstance(root, dict) and set(root) == {'children'}, 'unexpected inventory root variables')
    children = root['children']
    require(isinstance(children, dict) and set(children) == {'ubuntu_managed'}, 'unexpected inventory groups')
    group = children['ubuntu_managed']
    require(isinstance(group, dict) and set(group) == {'hosts'}, 'unexpected inventory group variables')
    hosts = group['hosts']
    require(isinstance(hosts, dict) and hosts and set(hosts) <= set(renderer.KINDS), 'targets outside fixed plan')
    for host in hosts.values():
        require(isinstance(host, dict) and set(host) == HOST_KEYS, 'unexpected candidate host variables')
    return hosts


def verify_candidate(*, candidate_path, observed_path, evidence_root, anchors_path,
                     known_hosts_path, max_age_seconds, node, now=None):
    candidate = renderer.parse_json(renderer.read_input(candidate_path)[0])
    hosts = candidate_hosts(candidate)
    require(node in hosts, 'selected node absent from candidate')
    observed = renderer.parse_json(renderer.read_input(observed_path)[0])
    regenerated = renderer.build_inventory(observed, list(hosts), evidence_root=evidence_root,
        anchors_path=anchors_path, known_hosts_path=known_hosts_path,
        max_age_seconds=max_age_seconds, now=now)
    # JSON serialization retains bool-versus-int distinction (True must not equal 1).
    require(json.dumps(candidate, sort_keys=True) == json.dumps(regenerated, sort_keys=True),
            'candidate differs from regenerated inventory')
    selected = next(n for n in observed['nodes'] if n['node_id'] == node)
    raw, sha, _ = renderer.read_input(selected['audit_file'], evidence_root)
    require(sha == hosts[node]['inventory_audit_sha256'], 'audit changed during verification')
    audit = renderer.parse_json(raw)
    virt = audit['commands'].get('virtualization_context')
    require(isinstance(virt, dict) and virt.get('read_status') == 'OK'
        and virt.get('truncated') is False and type(virt.get('returncode')) is int,
        'virtualization evidence incomplete')
    if hosts[node]['node_kind'] == 'ubuntu_guest':
        require(virt.get('status') == 'ok' and virt['returncode'] == 0
            and virt.get('output') in ('kvm', 'qemu'), 'guest evidence incomplete')
    else:
        require(virt.get('status') in ('ok', 'nonzero') and virt['returncode'] == 1
            and virt.get('output') == 'none', 'ops requires proven bare-metal virtualization evidence')
    return {'node_id': node, 'hostvars': hosts[node], 'os_id': selected['os_id'],
            'os_version': selected['os_version'],
            'virtualization': {'output': virt['output'], 'returncode': virt['returncode']}}


def validate_runtime(verified, runtime):
    require(isinstance(runtime, dict) and set(runtime) == set(CONNECTION_KEYS) | {'overrides'},
            'runtime connection envelope incomplete')
    require(runtime['overrides'] == {} and type(runtime['overrides']) is dict,
            'connection or escalation overrides rejected')
    for key in CONNECTION_KEYS:
        require(type(runtime[key]) is type(verified['hostvars'][key])
            and runtime[key] == verified['hostvars'][key], 'runtime connection differs from verified candidate')


def validate_live(verified, live):
    require(isinstance(live, dict) and type(live.get('schema_version')) is int
        and live['schema_version'] == 1, 'live evidence schema invalid')
    expected = verified['hostvars']
    require(live.get('machine_id_status') == 'OK' and isinstance(live.get('machine_id_sha256'), str)
        and live['machine_id_sha256'] == expected['inventory_machine_id_sha256'], 'live machine identity mismatch')
    require(renderer.hostname(live.get('hostname')) == expected['inventory_actual_hostname'], 'live hostname mismatch')
    require(live.get('system') == 'Linux' and live.get('os_status') == 'OK'
        and live.get('os_id') == verified['os_id'] == 'ubuntu'
        and live.get('os_version') == verified['os_version'], 'live Ubuntu evidence mismatch')
    kernel = live.get('kernel_release')
    require(isinstance(kernel, str) and bool(re.fullmatch(r'[0-9]+\.[0-9]+[A-Za-z0-9_.+~-]*', kernel))
        and not re.search(r'(?:^|-)pve(?:$|-)', kernel),
            'live PVE kernel or unknown kernel rejected')
    require(live.get('pve_etc_type') == 'absent' and live.get('pve_binary_type') == 'absent', 'PVE/unknown target rejected')
    virt = live.get('virtualization')
    require(isinstance(virt, dict) and type(virt.get('returncode')) is int
        and virt == verified['virtualization'], 'live virtualization mismatch')
    require(live.get('srv_type') in ('directory', 'absent')
        and live.get('apps_type') in ('directory', 'absent'), 'unsafe or unreadable application path')
    if expected['node_kind'] == 'ubuntu_guest':
        require(live.get('qga_channel_type') == 'character', 'guest agent virtio channel not proven')
    return live


def read_stdin():
    """Bound both pipe wait and bytes; runtime values never enter argv or errors."""
    deadline = time.monotonic() + 5
    chunks, size = [], 0
    while True:
        remaining = deadline - time.monotonic()
        require(remaining > 0 and bool(select.select([sys.stdin], [], [], remaining)[0]), 'stdin timeout')
        chunk = os.read(sys.stdin.fileno(), min(65536, renderer.LIMIT + 1 - size))
        if not chunk:
            break
        chunks.append(chunk)
        size += len(chunk)
        require(size <= renderer.LIMIT, 'stdin oversized')
    return renderer.parse_json(b''.join(chunks))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'observed', 'evidence-root', 'anchors', 'known-hosts'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--max-age-seconds', type=float, required=True)
    parser.add_argument('--node', required=True)
    parser.add_argument('--runtime-stdin', action='store_true')
    parser.add_argument('--check-live', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = verify_candidate(candidate_path=args.candidate, observed_path=args.observed,
            evidence_root=args.evidence_root, anchors_path=args.anchors, known_hosts_path=args.known_hosts,
            max_age_seconds=args.max_age_seconds, node=args.node)
        require(not args.check_live or args.runtime_stdin, 'live check requires runtime envelope')
        if args.runtime_stdin:
            envelope = read_stdin()
            require(set(envelope) == ({'runtime', 'live'} if args.check_live else {'runtime'}), 'invalid verification envelope')
            validate_runtime(result, envelope['runtime'])
            if args.check_live:
                validate_live(result, envelope['live'])
        output = json.dumps(result, ensure_ascii=False, sort_keys=True)
    except (renderer.InventoryError, ValueError, TypeError, KeyError, OSError, StopIteration):
        print('Baseline refused: evidence, runtime connection or live target did not pass verification.', file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

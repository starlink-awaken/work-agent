#!/usr/bin/env python3
"""只读本地证据，stdout输出Ansible候选清单；不证明现场身份或部署授权。"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import fnmatch
import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import shlex
import stat
import struct
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402

KINDS = {'prod-core': 'ubuntu_guest', 'prod-services': 'ubuntu_guest',
         'staging-01': 'ubuntu_guest', 'ops-01': 'ops'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
NODE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z')
USER = re.compile(r'[a-z_][a-z0-9_-]{0,31}\$?\Z')
LABEL = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z')
LIMIT = 2 * 1024 * 1024
DOC_NETWORKS = [ipaddress.ip_network(n) for n in
                ('192.0.2.0/24', '198.51.100.0/24', '203.0.113.0/24', '2001:db8::/32', '3fff::/20')]


class InventoryError(ValueError):
    """Local evidence is insufficient or inconsistent; messages contain no input values."""


def require(condition, message):
    if not condition:
        raise InventoryError(message)


def _read_input_unsafe(path, evidence_root=None):
    """Called only through call_bounded; cap binary reads and reject symlink evidence."""
    candidate = Path(path)
    file_descriptor = None
    if evidence_root is not None:
        rel = PurePosixPath(path)
        if rel.is_absolute() or '..' in rel.parts or '\\' in path or ':' in path:
            raise ValueError('invalid evidence path')
        root = Path(evidence_root)
        if root.is_symlink():
            raise ValueError('symlink evidence root')
        root = root.resolve(strict=True)
        candidate = root
        for part in rel.parts:
            candidate = candidate / part
            if candidate.is_symlink():
                raise ValueError('symlink evidence component')
        candidate.resolve(strict=True).relative_to(root)
        # Open relative components through directory descriptors so a symlink
        # swap between inspection and open cannot escape the evidence root.
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if not rel.parts:
                raise ValueError('missing evidence file')
            for part in rel.parts[:-1]:
                next_directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                os.close(directory)
                directory = next_directory
            file_descriptor = os.open(rel.parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
        finally:
            os.close(directory)
    if candidate.is_symlink():
        raise ValueError('symlink input')
    resolved = candidate.resolve(strict=True)
    with (os.fdopen(file_descriptor, 'rb') if file_descriptor is not None else resolved.open('rb')) as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError('input not regular')
        raw = handle.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('input exceeds limit')
    return {'data': base64.b64encode(raw).decode('ascii'), 'sha256': hashlib.sha256(raw).hexdigest(),
            'path': str(resolved)}


def read_input(path, evidence_root=None):
    status, result = _br.call_bounded(__file__, '_read_input_unsafe',
                                      [str(path), str(evidence_root) if evidence_root is not None else None], timeout=5)
    require(status == _br.STATUS_OK and isinstance(result, dict), 'input unreadable, missing, timed out or oversized')
    try:
        raw = base64.b64decode(result['data'], validate=True)
    except (KeyError, TypeError, ValueError):
        raise InventoryError('invalid input envelope') from None
    require(len(raw) <= LIMIT and hashlib.sha256(raw).hexdigest() == result.get('sha256'), 'invalid input envelope')
    return raw, result['sha256'], result['path']


def _unique(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, 'duplicate JSON key')
        out[k] = v
    return out


def parse_json(raw):
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(InventoryError('invalid JSON constant')))
    except (ValueError, UnicodeError):
        raise InventoryError('invalid JSON input') from None
    require(isinstance(value, dict), 'JSON root must be object')
    return value


def digest(value):
    require(isinstance(value, str) and HEX.fullmatch(value), 'invalid SHA256 digest')
    return value


def hostname(value):
    require(isinstance(value, str) and value == value.strip() and 0 < len(value) <= 253, 'invalid hostname')
    name = value.removesuffix('.').lower()
    parts = name.split('.')
    require(all(LABEL.fullmatch(p) for p in parts) and not all(p.isdigit() for p in parts), 'invalid hostname')
    denied = ('localhost', 'localdomain', 'example', 'example.com', 'example.net', 'example.org', 'invalid', 'pending', 'changeme', 'replace-me')
    require(not any(name == d or name.endswith('.' + d) for d in denied), 'placeholder hostname')
    return name


def address(value):
    require(isinstance(value, str) and value == value.strip() and '%' not in value, 'invalid management address')
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        numeric = value.rstrip('.').split('.')
        require(not all(re.fullmatch(r'(?:[0-9]+|0[xX][0-9a-fA-F]+)', x) for x in numeric), 'ambiguous numeric address')
        return hostname(value)
    if getattr(ip, 'ipv4_mapped', None):
        ip = ip.ipv4_mapped
    require(not (ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local or ip.is_reserved), 'disallowed management address')
    require(not any(ip.version == n.version and ip in n for n in DOC_NETWORKS), 'documentation management address')
    return str(ip)


def _decode64(value):
    try:
        return base64.b64decode(value + '=' * (-len(value) % 4), validate=True)
    except (ValueError, TypeError):
        raise InventoryError('invalid SSH key encoding') from None


def fingerprint(value):
    require(isinstance(value, str) and re.fullmatch(r'SHA256:[A-Za-z0-9+/]{43}', value), 'invalid SSH fingerprint')
    require(len(_decode64(value[7:])) == 32, 'invalid SSH fingerprint')
    return value


def _key_fingerprint(kind, encoded):
    raw = _decode64(encoded)
    pos = 0
    def field():
        nonlocal pos
        require(pos + 4 <= len(raw), 'malformed SSH key')
        length = struct.unpack('>I', raw[pos:pos + 4])[0]
        pos += 4
        require(length <= len(raw) - pos, 'malformed SSH key')
        value = raw[pos:pos + length]
        pos += length
        return value
    require(field() == kind.encode('ascii'), 'SSH key type/header mismatch')
    if kind == 'ssh-ed25519':
        require(len(field()) == 32, 'malformed ed25519 key')
    elif kind == 'ssh-rsa':
        require(len(field()) > 0 and len(field()) > 0, 'malformed RSA key')
    elif kind in ('ecdsa-sha2-nistp256', 'ecdsa-sha2-nistp384', 'ecdsa-sha2-nistp521'):
        curve = kind.removeprefix('ecdsa-sha2-')
        require(field() == curve.encode('ascii'), 'ECDSA curve mismatch')
        point = field()
        require(len(point) == {'nistp256': 65, 'nistp384': 97, 'nistp521': 133}[curve] and point[0] == 4, 'malformed ECDSA key')
    else:
        raise InventoryError('unsupported SSH key type')
    require(pos == len(raw), 'trailing SSH key data')
    return 'SHA256:' + base64.b64encode(hashlib.sha256(raw).digest()).decode('ascii').rstrip('=')


def _matches(pattern, token):
    if pattern.startswith('|'):
        pieces = pattern.split('|')
        require(len(pieces) == 4 and pieces[1] == '1', 'unsupported hashed host record')
        salt, hashed = _decode64(pieces[2]), _decode64(pieces[3])
        require(bool(salt) and len(hashed) == 20, 'malformed hashed host record')
        return hmac.compare_digest(hmac.new(salt, token.encode(), hashlib.sha1).digest(), hashed)
    return pattern.lower() == token.lower()


def verify_known_host(raw, token, expected):
    fingerprint(expected)
    try:
        lines = raw.decode('utf-8').splitlines()
    except UnicodeError:
        raise InventoryError('invalid known_hosts text') from None
    matches = []
    for line in lines:
        fields = line.split()
        if not fields or fields[0].startswith('#'):
            continue
        marker = fields.pop(0) if fields[0].startswith('@') else None
        require(len(fields) >= 3, 'malformed known_hosts record')
        patterns, kind, encoded = fields[:3]
        direct = False
        for pattern in patterns.split(','):
            if any(c in pattern for c in '*?!'):
                require(not fnmatch.fnmatchcase(token.lower(), pattern.lstrip('!').lower()), 'wildcard/negative SSH trust unsupported')
            else:
                direct = _matches(pattern, token) or direct
        if not direct:
            continue
        require(marker is None, 'revoked or CA host record not accepted')
        matches.append(_key_fingerprint(kind, encoded))
    require(bool(matches), 'no pinned host key for selected target')
    require(all(hmac.compare_digest(x, expected) for x in matches), 'conflicting host key or fingerprint mismatch')


def age_check(value, now, max_age):
    require(isinstance(value, str), 'missing audit timestamp')
    try:
        timestamp = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise InventoryError('invalid audit timestamp') from None
    require(timestamp.tzinfo is not None and timestamp.utcoffset() is not None, 'audit timestamp requires timezone')
    age = (now - timestamp).total_seconds()
    require(0 <= age <= max_age, 'stale or future audit')


def build_inventory(observed, node_ids, *, evidence_root, anchors_path, known_hosts_path, max_age_seconds, now=None):
    require(type(max_age_seconds) in (int, float) and math.isfinite(max_age_seconds) and max_age_seconds > 0, 'explicit positive evidence age required')
    now = now or dt.datetime.now(dt.timezone.utc)
    require(isinstance(now, dt.datetime) and now.tzinfo is not None and now.utcoffset() is not None, 'invalid validation clock')
    require(isinstance(observed, dict) and type(observed.get('schema_version')) is int and observed['schema_version'] == 2, 'observed schema_version must be 2')
    anchor_raw, anchor_sha, _ = read_input(anchors_path)
    known_raw, known_sha, known_path = read_input(known_hosts_path)
    # This path is also parsed inside OpenSSH's configuration language, after
    # shell tokenization. Refuse expansion/whitespace/quote syntax rather than
    # accidentally turning one pinned file into multiple trust files.
    require(re.fullmatch(r'/[A-Za-z0-9_./-]+', known_path), 'SSH trust path cannot be safely expressed')
    require(digest(observed.get('anchors_sha256')) == anchor_sha, 'anchor source digest mismatch')
    require(digest(observed.get('known_hosts_sha256')) == known_sha, 'SSH trust source digest mismatch')
    anchors = parse_json(anchor_raw)
    require(anchors.get('schema_version') == 'work-agent.machine-anchors/v1', 'unsupported anchor schema')
    indexed_anchors = {}
    require(isinstance(anchors.get('anchors'), list), 'missing anchor entries')
    for a in anchors['anchors']:
        require(isinstance(a, dict) and isinstance(a.get('anchor_id'), str), 'invalid anchor entry')
        require(a['anchor_id'] not in indexed_anchors, 'duplicate anchor ID')
        indexed_anchors[a['anchor_id']] = a
    nodes = observed.get('nodes')
    require(isinstance(nodes, list) and nodes, 'missing observed nodes')
    indexed, addresses = {}, {}
    for n in nodes:
        require(isinstance(n, dict) and isinstance(n.get('node_id'), str) and NODE.fullmatch(n['node_id']), 'invalid node entry')
        require(n['node_id'] not in indexed, 'duplicate node ID')
        require(not any(k.startswith('ansible_') for k in n), 'Ansible variable injection rejected')
        indexed[n['node_id']] = n
        if n.get('management_address') is not None:
            a = address(n['management_address'])
            addresses.setdefault(a, []).append(n['node_id'])
    selected = list(node_ids)
    require(selected and len(selected) == len(set(selected)), 'explicit unique node selection required')
    require(all(n in KINDS and n in indexed for n in selected), 'selected target outside fixed plan')
    hosts = {}
    selected_anchor_ids, selected_machine_ids = set(), set()
    for node_id in selected:
        node = indexed[node_id]
        require(node.get('node_kind') == KINDS[node_id], 'node kind conflicts with fixed role')
        addr = address(node.get('management_address'))
        require(len(addresses[addr]) == 1, 'duplicate management address including unselected node')
        actual = hostname(node.get('actual_hostname'))
        ssh_user = node.get('ssh_user')
        require(isinstance(ssh_user, str) and USER.fullmatch(ssh_user), 'invalid SSH user')
        port = node.get('ssh_port', 22)
        require(type(port) is int and 1 <= port <= 65535, 'invalid SSH port')
        audit_path = node.get('audit_file')
        require(isinstance(audit_path, str) and audit_path, 'missing audit file')
        audit_raw, audit_sha, _ = read_input(audit_path, evidence_root)
        require(digest(node.get('audit_sha256')) == audit_sha, 'audit digest mismatch')
        audit = parse_json(audit_raw)
        require(type(audit.get('schema_version')) is int and audit['schema_version'] == 1 and audit.get('read_only_inventory') is True, 'unsupported audit schema')
        require(audit.get('logical_role') == node_id and hostname(audit.get('actual_hostname')) == actual, 'audit role/hostname mismatch')
        age_check(audit.get('collected_at_utc'), now, max_age_seconds)
        release, states, identity = audit.get('os_release'), audit.get('read_status'), audit.get('identity_hint')
        require(isinstance(states, dict) and all(isinstance(states.get(k), dict) and states[k].get('status') == 'OK' and states[k].get('truncated') is False for k in ('os_release', 'machine_id')), 'audit identity/OS read incomplete')
        require(isinstance(release, dict) and release.get('ID') == node.get('os_id') == 'ubuntu' and release.get('VERSION_ID') == node.get('os_version') and node['os_version'] in ('24.04', '26.04'), 'Ubuntu evidence mismatch or unsupported version')
        anchor_id = node.get('anchor_id')
        require(isinstance(anchor_id, str) and anchor_id in indexed_anchors, 'missing original anchor')
        a = indexed_anchors[anchor_id]
        require(hostname(a.get('hostname')) == actual and isinstance(a.get('identity'), dict) and a['identity'].get('kind') == 'machine_id', 'anchor hostname/type mismatch')
        raw_id = a['identity'].get('value')
        require(isinstance(raw_id, str) and raw_id.strip(), 'anchor identity absent')
        require(isinstance(identity, dict) and identity.get('status') == 'OK', 'machine identity evidence incomplete')
        machine_sha = digest(identity.get('machine_id_sha256'))
        require(hmac.compare_digest(hashlib.sha256(raw_id.strip().encode()).hexdigest(), machine_sha), 'machine identity does not match original anchor')
        require(anchor_id not in selected_anchor_ids, 'selected nodes reuse an anchor')
        require(machine_sha not in selected_machine_ids, 'selected nodes share a machine identity')
        selected_anchor_ids.add(anchor_id)
        selected_machine_ids.add(machine_sha)
        commands = audit.get('commands')
        require(isinstance(commands, dict), 'missing command evidence')
        kernel = audit.get('kernel_release')
        require(isinstance(kernel, str) and kernel, 'missing kernel evidence')
        pve = commands.get('pve_version', {})
        require(not (isinstance(pve, dict) and pve.get('status') == 'ok') and not re.search(r'(?:^|-)pve(?:$|-)', kernel), 'PVE host cannot receive Ubuntu baseline')
        if node['node_kind'] == 'ubuntu_guest':
            virt = commands.get('virtualization_context')
            require(isinstance(virt, dict) and virt.get('status') == 'ok' and virt.get('read_status') == 'OK' and type(virt.get('returncode')) is int and virt['returncode'] == 0 and virt.get('truncated') is False and virt.get('output') in ('kvm', 'qemu'), 'guest virtualization evidence missing or inconsistent')
        token = addr if port == 22 else '[{}]:{}'.format(addr, port)
        verify_known_host(known_raw, token, node.get('ssh_host_key_sha256'))
        args = ['-F', '/dev/null', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no', '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'CanonicalizeHostname=no', '-o', 'UserKnownHostsFile=' + known_path, '-o', 'HostKeyAlias=' + token]
        hosts[node_id] = {'ansible_host': addr, 'ansible_user': ssh_user, 'ansible_port': port,
                          'ansible_connection': 'ssh', 'ansible_ssh_common_args': ' '.join(shlex.quote(x) for x in args),
                          'inventory_actual_hostname': actual, 'node_kind': node['node_kind'],
                          'inventory_machine_id_sha256': machine_sha, 'inventory_audit_sha256': audit_sha,
                          'inventory_anchor_source_sha256': anchor_sha, 'inventory_known_hosts_sha256': known_sha}
    return {'all': {'children': {'ubuntu_managed': {'hosts': hosts}}}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observed', required=True, type=Path)
    parser.add_argument('--node', required=True, action='append')
    parser.add_argument('--evidence-root', required=True, type=Path)
    parser.add_argument('--anchors', type=Path, default=ROOT / 'config/machine-anchors.json')
    parser.add_argument('--known-hosts', required=True, type=Path)
    parser.add_argument('--max-age-seconds', required=True, type=float)
    args = parser.parse_args(argv)
    try:
        observed = parse_json(read_input(args.observed)[0])
        result = build_inventory(observed, args.node, evidence_root=args.evidence_root,
                                 anchors_path=args.anchors, known_hosts_path=args.known_hosts,
                                 max_age_seconds=args.max_age_seconds)
    except (InventoryError, TypeError, ValueError, KeyError):
        print('Inventory refused: local evidence is missing, invalid or inconsistent.', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

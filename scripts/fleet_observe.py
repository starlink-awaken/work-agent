#!/usr/bin/env python3
"""Collect authorized read-only system facts; no invocation means no connections."""
from __future__ import annotations

# ruff: noqa: UP017  # Supported on macOS system Python 3.9.
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import shlex
import socket
import stat
import subprocess
import sys
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'config/assets.json'
# This code ceiling cannot be widened by editing the data registry.
SSH_ALLOWLIST = frozenset({
    'mbp', 'studio', 'tencent-sh', 'tencent-sv', 'gcp', 'aly', 'bj-aly',
    'bd-bj', 'bwg2', 'bwg3', 'hk-vm',
})
ASSET_IDS = frozenset({'mini', 'y7000p', 'embp2014', 'um870', 'nas',
                       'um870-vm101', 'um870-vm102'} | set(SSH_ALLOWLIST) |
                      {f'intel-mini-{i:02d}' for i in range(1, 6)})
# No variable input is interpolated into the remote shell program.
FACT_COMMAND = r'''LC_ALL=C
export LC_ALL
printf 'system='
uname -s
if [ "$(uname -s)" = Darwin ]; then
    printf 'cpu='
    sysctl -n machdep.cpu.brand_string
    printf 'memory_bytes='
    sysctl -n hw.memsize
    printf 'cpu_count='
    sysctl -n hw.logicalcpu
    printf 'os='
    sw_vers -productVersion
else
    awk -F ': *' '/^model name/ {print "cpu=" $2; exit}' /proc/cpuinfo
    awk '/^MemTotal:/ {print "memory_kib=" $2}' /proc/meminfo
    printf 'cpu_count='
    getconf _NPROCESSORS_ONLN
    awk -F= '/^PRETTY_NAME=/ {gsub(/"/, "", $2); print "os=" $2}' /etc/os-release
fi
df -Pk / | awk 'NR==2 {print "root_total_kib=" $2; print "root_available_kib=" $4}'
printf 'uptime='
uptime
'''
NUMERIC_KEYS = {'memory_bytes', 'memory_kib', 'cpu_count',
                'root_total_kib', 'root_available_kib'}
TEXT_KEYS = {'cpu', 'os', 'system', 'uptime'}


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isotime(value: dt.datetime) -> str:
    return value.isoformat().replace('+00:00', 'Z')


def registry_errors(data: Any) -> list[str]:
    """Static checks only: never read ignored evidence or resolve/connect a host."""
    errors = []
    if not isinstance(data, dict) or data.get('schema_version') != 'work-agent.assets/v1':
        return ['invalid registry schema']
    assets = data.get('assets')
    if not isinstance(assets, list) or any(not isinstance(a, dict) for a in assets):
        return ['assets must be a list of objects']
    ids = [a.get('asset_id') for a in assets]
    if any(not isinstance(i, str) for i in ids):
        return ['asset IDs must be strings']
    if len(ids) != len(set(ids)) or set(ids) != ASSET_IDS:
        errors.append('expected exactly the 23 unique registered asset IDs')
    aliases = []
    for a in assets:
        aid = a.get('asset_id', '')
        if a.get('kind') not in {'physical', 'vm', 'cloud'}:
            errors.append(aid + ': invalid kind')
        if a.get('domain') not in {'home', 'cloud', 'work_lab'}:
            errors.append(aid + ': invalid domain')
        if (a.get('kind') == 'cloud') != (a.get('domain') == 'cloud'):
            errors.append(aid + ': cloud kind/domain mismatch')
        for key in ('role', 'authority_path', 'reachability'):
            if not isinstance(a.get(key), str) or not a[key]:
                errors.append(aid + ': missing ' + key)
        if not isinstance(a.get('observed_specs'), dict):
            errors.append(aid + ': invalid observed_specs')
        for key in ('control', 'billing', 'backup'):
            if a.get(key) != 'UNKNOWN':
                errors.append(aid + ': ' + key + ' must stay UNKNOWN until separately verified')
        expected = ['read_system_facts'] if aid in SSH_ALLOWLIST or aid == 'mini' else []
        if a.get('allowed_actions') != expected:
            errors.append(aid + ': allowed_actions exceeds or differs from authorization')
        expected_policy = 'authorized_read_only' if expected else 'skip_pending_authorization'
        if a.get('collection_policy') != expected_policy:
            errors.append(aid + ': invalid collection policy')
        alias = a.get('ssh_alias')
        if alias is not None:
            if not isinstance(alias, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', alias):
                errors.append(aid + ': invalid alias')
            else:
                aliases.append(alias)
        if aid in SSH_ALLOWLIST and alias != aid:
            errors.append(aid + ': authorized alias mismatch')
        if aid == 'mini' and alias is not None:
            errors.append('mini must use guarded local collection')
        if a.get('domain') == 'work_lab' and a.get('allowed_actions'):
            errors.append(aid + ': work_lab is not authorized for collection')
    if len(aliases) != len(set(aliases)):
        errors.append('duplicate SSH alias')
    # Credentials, accounts and endpoint IPs are not public registry fields.
    serialized = json.dumps(data, ensure_ascii=False)
    if re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', serialized):
        errors.append('registry must not contain IPv4 endpoints')
    forbidden = {'hostname', 'host_name', 'username', 'user', 'password', 'token',
                 'secret', 'private_key', 'account', 'ip', 'endpoint'}
    def scan(value: Any) -> bool:
        if isinstance(value, dict):
            return any(str(k).lower() in forbidden or scan(v) for k, v in value.items())
        if isinstance(value, list):
            return any(scan(v) for v in value)
        return False
    if scan(data):
        errors.append('registry contains a forbidden credential/account/endpoint field')
    if data.get('observation_ttl_hours') != 24:
        errors.append('observation TTL must be 24 hours')
    return errors


def ssh_endpoints() -> dict[str, dict[str, Any]]:
    """Read only explicit Host/HostName/User/Port; never execute ssh -G/Match exec.

    Unresolved/Include-only aliases are skipped. Connection identity is private and
    only used for deduplication, never printed or copied to public artifacts.
    """
    config = Path.home() / '.ssh/config'
    records: dict[str, dict[str, Any]] = {}
    hosts: list[str] = []
    try:
        lines = config.read_text().splitlines()
    except OSError:
        return {}
    for line in lines:
        try:
            parts = shlex.split(line, comments=True)
        except ValueError:
            continue
        if not parts:
            continue
        key = parts[0].lower()
        if key == 'host':
            hosts = [h for h in parts[1:] if h in SSH_ALLOWLIST]
        elif key == 'match':
            hosts = []  # Never interpret or execute Match predicates.
        elif key == 'identityfile' and len(parts) == 2:
            for host in hosts:
                records.setdefault(host, {}).setdefault('identityfiles', []).append(parts[1])
        elif key in {'hostname', 'user', 'port', 'identityagent'} and len(parts) == 2:
            for host in hosts:
                records.setdefault(host, {}).setdefault(key, parts[1])
        elif key in {'proxycommand', 'proxyjump'}:
            for host in hosts:
                records.setdefault(host, {})['route_requires_review'] = True
    return {alias: v for alias, v in records.items()
            if re.fullmatch(r'[A-Za-z0-9_.:-]+', v.get('hostname', ''))
            and v.get('port', '22').isdecimal()
            and re.fullmatch(r'[A-Za-z0-9_.@-]+', v.get('user', 'invalid'))}


def classify_error(stderr: str, returncode: int) -> str:
    text = stderr.lower()
    if any(x in text for x in ('host key verification failed', 'remote host identification',
                               'no host key is known', 'offending ')):
        return 'HOSTKEY'
    if any(x in text for x in ('permission denied', 'authentication failed',
                               'too many authentication failures')):
        return 'UNAUTHORIZED'
    if 'timed out' in text or 'timeout' in text:
        return 'TIMEOUT'
    return 'UNKNOWN' if returncode else 'OK'


def parse_facts(output: str) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    for line in output.splitlines():
        key, sep, value = line.partition('=')
        if not sep:
            continue
        if key in NUMERIC_KEYS and value.isdecimal():
            facts[key] = int(value)
        elif key in TEXT_KEYS:
            # Discard control codes and possible endpoint strings, cap value size.
            value = re.sub(r'[^\x20-\x7e]', '', value)[:160]
            value = re.sub(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', '[redacted]', value)
            facts[key] = value.strip()
    return facts


def observe(asset: dict[str, Any], metadata: dict[str, Any], reason: str | None,
            endpoint: dict[str, Any] | None) -> dict[str, Any]:
    observed = utcnow()
    result = dict(metadata, asset_id=asset['asset_id'], host_alias=asset['ssh_alias'],
                  observed_at=isotime(observed), expires_at=isotime(observed + dt.timedelta(hours=24)),
                  scope={'kind': asset['kind'], 'domain': asset['domain'],
                         'action': 'read_system_facts'}, status='SKIPPED', facts={})
    if reason:
        result['reason'] = reason
        return result
    if asset['asset_id'] == 'mini':
        if sys.platform != 'darwin' or socket.gethostname().split('.')[0].lower() != 'mac-mini':
            result['reason'] = 'LOCAL_HOST_IDENTITY_MISMATCH'
            return result
        command = ['/bin/sh', '-c', FACT_COMMAND]
    else:
        alias = asset['ssh_alias']
        if alias not in SSH_ALLOWLIST:
            result['reason'] = 'NOT_AUTHORIZED'
            return result
        if endpoint is None:
            result['reason'] = 'EXPLICIT_SSH_ALIAS_NOT_FOUND'
            return result
        # Ignore all executable SSH configuration. Only reviewed data fields are
        # passed as argv; Match exec, ProxyCommand, LocalCommand cannot run.
        command = ['ssh', '-F', '/dev/null', '-T', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                   '-o', 'ConnectTimeout=6', '-o', 'ConnectionAttempts=1',
                   '-o', 'NumberOfPasswordPrompts=0', '-o', 'PermitLocalCommand=no',
                   '-o', 'ForwardAgent=no', '-o', 'ForwardX11=no',
                   '-o', 'ClearAllForwardings=yes', '-o', 'UpdateHostKeys=no',
                   '-o', 'ControlMaster=no', '-o', 'ControlPath=none',
                   '-o', 'HostName=' + endpoint['hostname'], '-p', endpoint.get('port', '22')]
        if endpoint.get('user'):
            command += ['-l', endpoint['user']]
        if endpoint.get('identityagent'):
            command += ['-o', 'IdentityAgent=' + endpoint['identityagent']]
        for identity in endpoint.get('identityfiles', []):
            command += ['-i', identity]
        command += [alias, FACT_COMMAND]
    try:
        process = subprocess.run(command, capture_output=True, text=True,
                                 timeout=15, check=False, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        result.update(status='TIMEOUT', reason='TOTAL_COMMAND_TIMEOUT', timeout_seconds=15)
        return result
    except OSError:
        result.update(status='UNKNOWN', reason='PROCESS_START_FAILED')
        return result
    result['exit_code'] = process.returncode
    result['status'] = classify_error(process.stderr, process.returncode)
    if result['status'] == 'OK':
        facts = parse_facts(process.stdout)
        required = {'system', 'cpu', 'cpu_count', 'os', 'root_total_kib',
                    'root_available_kib', 'uptime'}
        if not required.issubset(facts) or not ({'memory_bytes', 'memory_kib'} & facts.keys()):
            result.update(status='UNKNOWN', reason='INCOMPLETE_SYSTEM_FACTS')
        result['facts'] = facts
    else:
        result['reason'] = 'SSH_' + result['status']
    # No full stdout, stderr or environment is persisted or printed.
    return result


def source_metadata() -> dict[str, Any]:
    sha = 'UNKNOWN'
    try:
        result = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                capture_output=True, text=True, timeout=3, check=False)
        if result.returncode == 0 and re.fullmatch(r'[0-9a-f]{40,64}', result.stdout.strip()):
            sha = result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {'source_sha': sha,
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'registry_sha256': hashlib.sha256(REGISTRY.read_bytes()).hexdigest()}


def write_private(output_root: Path, payload: dict[str, Any]) -> Path:
    output_root = output_root.expanduser().absolute()
    if output_root.is_symlink():
        raise ValueError('OUTPUT_ROOT_SYMLINK_REFUSED')
    output_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    mode = stat.S_IMODE(output_root.stat().st_mode)
    if mode & 0o077:
        raise ValueError('OUTPUT_ROOT_NOT_PRIVATE')
    filename = utcnow().strftime('%Y%m%dT%H%M%S.%fZ-') + uuid.uuid4().hex + '.json'
    target = output_root / filename
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(str(target), flags, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check-registry', action='store_true', help='静态检查，不联网')
    action.add_argument('--collect', action='store_true', help='显式采集已授权白名单')
    parser.add_argument('--output-root', type=Path, default=ROOT / 'reports/local/fleet')
    args = parser.parse_args()
    try:
        data = json.loads(REGISTRY.read_text())
        errors = registry_errors(data)
    except (OSError, ValueError):
        print('REGISTRY_INVALID: cannot read valid registry', file=sys.stderr)
        return 2
    if errors:
        print('REGISTRY_INVALID: ' + '; '.join(errors), file=sys.stderr)
        return 2
    if not args.collect:
        print('REGISTRY_OK: 23 assets; no connections made')
        return 0
    metadata = source_metadata()
    endpoints = ssh_endpoints()
    seen = set()
    work = []
    for asset in data['assets']:
        aid = asset['asset_id']
        reason = None
        if asset['allowed_actions'] != ['read_system_facts']:
            reason = 'NOT_AUTHORIZED'
        elif aid != 'mini':
            endpoint = endpoints.get(asset['ssh_alias'])
            if endpoint is None:
                reason = 'EXPLICIT_SSH_ALIAS_NOT_FOUND'
            elif endpoint.get('route_requires_review'):
                reason = 'SSH_ROUTE_REQUIRES_REVIEW'
            elif (endpoint['hostname'].lower(), endpoint.get('port', '22')) in seen:
                reason = 'DUPLICATE_ENDPOINT'
            else:
                seen.add((endpoint['hostname'].lower(), endpoint.get('port', '22')))
        work.append((asset, reason, endpoints.get(asset['ssh_alias'])))
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(observe, a, metadata, reason, endpoint) for a, reason, endpoint in work]
        results = [future.result() for future in futures]
    counts = dict(sorted(Counter(r['status'] for r in results).items()))
    payload = {'schema_version': 'work-agent.fleet-observations/v1',
               'generated_at': isotime(utcnow()), **metadata,
               'scope': 'authorized-read-only-system-facts',
               'authority': 'observation-only; not Broker/Writer or billing/backup acceptance',
               'summary': counts, 'observations': results}
    try:
        path = write_private(args.output_root, payload)
    except (OSError, ValueError):
        print('OUTPUT_FAILED: private directory required; history not overwritten', file=sys.stderr)
        return 2
    print('FLEET_OBSERVED: ' + json.dumps(counts, sort_keys=True) + '; receipt=' + str(path))
    # Known skipped assets are expected. Failure remains visible to future schedulers.
    return 1 if any(r['status'] not in {'OK', 'SKIPPED'} for r in results) else 0


if __name__ == '__main__':
    raise SystemExit(main())

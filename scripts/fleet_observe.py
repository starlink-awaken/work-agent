#!/usr/bin/env python3
"""Collect authorized read-only system facts; no invocation means no connections."""
from __future__ import annotations

# ruff: noqa: UP017  # Supported on macOS system Python 3.9.
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import fnmatch
import json
import os
import pwd
import re
import shlex
import socket
import stat
import subprocess
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'config/assets.json'
# This code ceiling cannot be widened by editing the data registry.
# ⚠ 2026-11-06：**'studio' 已移出白名单** —— 它（家庭 Mac Studio）被搬到了**单位实验网**
# ⚠   ⇒ 物理域变成 work_lab ⇒ 注册表契约规定「单位域资产一律 allowed_actions 为空、
# ⚠   collection_policy=skip_pending_authorization」⇒ 本仓**不再采集**它；
# ⚠   它的单位域事实由 `scripts/ops_engine/config/ops_config.json`（单位域台账）承担。
SSH_ALLOWLIST = frozenset({
    'mbp', 'tencent-sh', 'tencent-sv', 'gcp', 'aly', 'bj-aly',
    'bd-bj', 'bwg2', 'bwg3', 'hk-vm',
})
ASSET_IDS = frozenset({'mini', 'y7000p', 'embp2014', 'um870', 'nas',
                       'um870-vm101', 'um870-vm102', 'i9-14900',
                       # ⚠ 2026-11-06：+unit-studio（单位实验网 Mac Studio M5 Max 64G @ 192.168.77.112）——
                       # ⚠ 单位域资产 ⇒ 登记而不观测 · **不进 SSH_ALLOWLIST**
                       'unit-studio',
                       # ⚠ 2026-11-06：+ugnas-unit（单位实验网存储中心，绿联 DH4300PLUS）——
                       # ⚠ 单位域资产 ⇒ 登记而不观测（collection_policy=skip_pending_authorization ·
                       # ⚠ allowed_actions 空 · control/billing/backup 保持 UNKNOWN）· **不进 SSH_ALLOWLIST**
                       'ugnas-unit',
                       # ⚠ 2026-11-06：'studio'（家庭 Mac Studio）搬入单位实验网 ⇒ 物理域变 work_lab
                       # ⚠   ⇒ 已移出 SSH_ALLOWLIST（本仓不采集单位域）⇒ 但它**仍是注册资产**
                       # ⚠   ⇒ 必须显式列在这里，否则注册表与声明集合会差一个。
                       'studio'} | set(SSH_ALLOWLIST) |
                      {f'intel-mini-{i:02d}' for i in range(1, 9)})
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
        errors.append(f'expected exactly the {len(ASSET_IDS)} unique registered asset IDs')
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


def normalize_identity_paths(endpoint: dict[str, Any]) -> dict[str, Any]:
    """Map only ~/ to the current UID home, without opening identity paths."""
    normalized = dict(endpoint)
    home = None

    def normalize(value: Any) -> Any:
        nonlocal home
        if isinstance(value, str) and value.startswith('~/'):
            if home is None:
                try:
                    home = pwd.getpwuid(os.getuid()).pw_dir
                except (KeyError, OSError):
                    home = ''
            # An unavailable/invalid account home must fail literal validation.
            if not isinstance(home, str) or not home.startswith('/'):
                return None
            return home.rstrip('/') + '/' + value[2:]
        return value

    identities = endpoint.get('identityfiles')
    if isinstance(identities, list):
        normalized['identityfiles'] = [normalize(value) for value in identities]
    if 'identityagent' in endpoint:
        normalized['identityagent'] = normalize(endpoint['identityagent'])
    return normalized


def endpoint_valid(endpoint: dict[str, Any]) -> bool:
    """Accept only literal connection data; never expand SSH tokens or paths."""
    def literal_path(value: Any) -> bool:
        return (isinstance(value, str) and value.startswith('/')
                and re.fullmatch(r'/[A-Za-z0-9_./ -]+', value) is not None)

    hostname = endpoint.get('hostname')
    user = endpoint.get('user')
    port = endpoint.get('port', '22')
    identities = endpoint.get('identityfiles', [])
    agent = endpoint.get('identityagent', 'none')
    return (isinstance(hostname, str)
            and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]*', hostname) is not None
            and isinstance(user, str)
            and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*', user) is not None
            and isinstance(port, str) and port.isascii() and port.isdecimal()
            and len(port) <= 5 and 1 <= int(port) <= 65535
            and isinstance(identities, list) and all(literal_path(v) for v in identities)
            and (agent == 'none' or literal_path(agent)))


def ssh_endpoints(config: Path | None = None) -> dict[str, dict[str, Any]]:
    """Evaluate a small data-only subset, failing closed on uncertain semantics."""
    records: dict[str, dict[str, Any]] = {alias: {} for alias in SSH_ALLOWLIST}

    def blocked() -> dict[str, dict[str, Any]]:
        return {alias: {'route_requires_review': True} for alias in SSH_ALLOWLIST}

    config = config if config is not None else Path.home() / '.ssh/config'
    limit = 1024 * 1024
    try:
        before = config.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            return blocked()
        # NONBLOCK avoids a FIFO-open hang if the path changes after lstat.
        flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0)
        fd = os.open(str(config), flags)
        with os.fdopen(fd, 'rb') as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode):
                return blocked()
            raw = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        current = config.lstat()
        def signature(value: Any) -> tuple:
            return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                    value.st_mtime_ns, value.st_ctime_ns)
        if (len(raw) > limit or len(raw) != before.st_size
                or len({signature(v) for v in (before, opened, after, current)}) != 1):
            return blocked()
        lines = raw.decode('utf-8').splitlines()
    except (OSError, UnicodeError, ValueError):
        return blocked()
    # These affect presentation/liveness or are explicitly disabled/overridden
    # by observe's fixed argv. Values remain inert; nothing is evaluated.
    ignored_keys = {
        'loglevel', 'serveraliveinterval', 'serveralivecountmax', 'tcpkeepalive',
        'forwardagent', 'forwardx11', 'forwardx11trusted', 'localcommand',
        'permitlocalcommand', 'clearallforwardings', 'updatehostkeys',
        'controlmaster', 'controlpath', 'controlpersist', 'batchmode',
        'stricthostkeychecking', 'connecttimeout', 'connectionattempts',
        'numberofpasswordprompts', 'requesttty',
    }
    hosts = set(SSH_ALLOWLIST)
    for line in lines:
        # OpenSSH permits optional whitespace around the first equals sign.
        line = re.sub(r'^([ \t]*[A-Za-z]+)[ \t]*=[ \t]*', r'\1 ', line)
        try:
            parts = shlex.split(line, comments=True)
        except ValueError:
            return blocked()
        if not parts:
            continue
        key, values = parts[0].lower(), parts[1:]
        if key == 'host':
            if not values or any(re.fullmatch(r'!?[A-Za-z0-9_*?.-]+', v) is None
                                 for v in values):
                return blocked()
            positive = [v.lower() for v in values if not v.startswith('!')]
            negative = [v[1:].lower() for v in values if v.startswith('!')]
            hosts = {a for a in SSH_ALLOWLIST
                     if any(fnmatch.fnmatchcase(a, v) for v in positive)
                     and not any(fnmatch.fnmatchcase(a, v) for v in negative)}
        elif key in {'proxycommand', 'proxyjump'}:
            if not values:
                return blocked()
            for host in hosts:
                records[host]['route_requires_review'] = True
        elif key in {'hostname', 'user', 'port', 'identityagent', 'identityfile'}:
            if len(values) != 1:
                return blocked()
            for host in hosts:
                if key == 'identityfile':
                    records[host].setdefault('identityfiles', []).append(values[0])
                else:
                    records[host].setdefault(key, values[0])
        elif key in ignored_keys and values:
            continue
        else:
            # Includes Match/Include and unsupported directives. No evaluation.
            return blocked()
    for alias, record in records.items():
        record = normalize_identity_paths(record)
        records[alias] = record
        if not endpoint_valid(record):
            record['route_requires_review'] = True
    return records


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
    if endpoint is not None and endpoint.get('route_requires_review'):
        result.update(reason='SSH_ROUTE_REQUIRES_REVIEW', technical_blocker=True, attempts=0)
        return result
    if reason in {'SSH_ROUTE_REQUIRES_REVIEW', 'EXPLICIT_SSH_ALIAS_NOT_FOUND',
                  'SSH_ENDPOINT_INVALID'}:
        result.update(reason=reason, technical_blocker=True, attempts=0)
        return result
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
            result.update(reason='EXPLICIT_SSH_ALIAS_NOT_FOUND', technical_blocker=True, attempts=0)
            return result
        endpoint = normalize_identity_paths(endpoint)
        if not endpoint_valid(endpoint):
            result.update(reason='SSH_ENDPOINT_INVALID', technical_blocker=True, attempts=0)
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
        process = _br.run_compat(command, capture_output=True, text=True,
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
        result = _br.run_compat(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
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
    parser.add_argument('--ssh-config', type=Path, default=None, help='显式只读连接数据文件')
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
        print(f'REGISTRY_OK: {len(data["assets"])} assets; no connections made')
        return 0
    metadata = source_metadata()
    endpoints = ssh_endpoints(args.ssh_config)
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
            elif not endpoint_valid(endpoint):
                reason = 'SSH_ENDPOINT_INVALID'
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
    return 1 if any(r.get('technical_blocker') or r['status'] not in {'OK', 'SKIPPED'}
                    for r in results) else 0


if __name__ == '__main__':
    raise SystemExit(main())

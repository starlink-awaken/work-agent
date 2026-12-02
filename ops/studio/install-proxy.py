#!/usr/bin/env python3
"""Persist a restricted SSH tunnel to the mini's loopback proxy and configure macOS."""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import re
import stat
import sys
import tempfile
import json
import os
import plistlib
import subprocess
from pathlib import Path



BASE_BYPASS = ('localhost,127.0.0.1,::1,.local,.ts.net,192.168.31.167,192.168.31.237,'
               '192.168.77.103,192.168.77.104,192.168.77.112,192.168.77.109')
TAILNET_V4 = ipaddress.ip_network('100.64.0.0/10')
TAILSCALE_CLI_PATHS = ('/Applications/Tailscale.app/Contents/MacOS/Tailscale',
                       '/opt/homebrew/bin/tailscale')
NO_PROXY_LINE = re.compile(rb'^export NO_PROXY="([0-9A-Za-z.,:_-]*)"\r?$', re.MULTILINE)


def bounded_read_command(argv):
    # Canonical bounded reader; stage its unchanged scripts/ dependency with this file.
    helper_dir = Path(__file__).resolve().parents[2] / 'scripts'
    sys.path.insert(0, str(helper_dir))
    import _bounded_read as br
    result = br.run_bounded(argv, timeout=5)
    if result['status'] != 'OK' or result['returncode'] != 0:
        raise RuntimeError('Read-only prerequisite command failed or timed out')
    return result['stdout']


def own_tailnet_addresses():
    executable = next((path for path in TAILSCALE_CLI_PATHS
                       if os.path.isfile(path) and os.access(path, os.X_OK)), None)
    if executable is None:
        raise RuntimeError('Tailscale executable not found at an approved macOS path')
    data = json.loads(bounded_read_command([executable, 'status', '--json']))
    own = data.get('Self') or {}
    if data.get('BackendState') != 'Running' or own.get('Online') is not True:
        raise RuntimeError('Running online Tailnet Self is required')
    addresses = set()
    for value in own.get('TailscaleIPs', []):
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            continue
        if address.version == 4 and address in TAILNET_V4:
            addresses.add(str(address))
    if not addresses:
        raise RuntimeError('Tailnet Self has no IPv4 address')
    return addresses


def render_proxy_env(port, existing=None):
    extra = []
    matches = list(NO_PROXY_LINE.finditer(existing or b''))
    if len(matches) == 1:
        for token in matches[0][1].decode('ascii').split(','):
            try:
                address = ipaddress.ip_address(token)
            except ValueError:
                continue
            if address.version == 4 and address in TAILNET_V4 and token not in extra:
                extra.append(token)
    if extra and not set(extra).issubset(own_tailnet_addresses()):
        raise RuntimeError('Existing Tailnet bypass is not current Self')
    if len(matches) != 1 and existing and b'100.' in existing:
        raise ValueError('Ambiguous existing Tailnet bypass; refusing replay')
    bypass = BASE_BYPASS + (',' + ','.join(extra) if extra else '')
    return (f'export HTTP_PROXY="http://127.0.0.1:{port}"\n'
            f'export HTTPS_PROXY="http://127.0.0.1:{port}"\n'
            f'export ALL_PROXY="socks5h://127.0.0.1:{port}"\n'
            f'export NO_PROXY="{bypass}"\n'
            'export NODE_USE_ENV_PROXY=1\n'
            'export http_proxy="$HTTP_PROXY" https_proxy="$HTTPS_PROXY"\n'
            'export all_proxy="$ALL_PROXY" no_proxy="$NO_PROXY"\n').encode()


def read_proxy_env(path):
    if path.resolve() != path:
        raise ValueError('Proxy environment symlink refused')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid()
                or stat.S_IMODE(before.st_mode) != 0o600 or before.st_size > 65536):
            raise ValueError('Proxy environment owner/mode/type/size refused')
        raw = os.read(fd, 65537)
        after = os.fstat(fd)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
                              s.st_mode, s.st_uid, s.st_gid)
        if identity(before) != identity(after) or len(raw) != before.st_size:
            raise RuntimeError('Proxy environment changed during read')
        return raw, identity(before), before
    finally:
        os.close(fd)


def update_env_only(home, value, expected_sha):
    try:
        address = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:
        raise ValueError('Only one literal Tailnet IPv4 Self address is allowed')
    if address not in TAILNET_V4 or str(address) != value or value not in own_tailnet_addresses():
        raise ValueError('Requested Tailnet bypass is not current Self')
    path = home / '.config/work-agent/proxy.zsh'
    before, identity, metadata = read_proxy_env(path)
    if not re.fullmatch(r'[0-9a-f]{64}', expected_sha or '') or hashlib.sha256(before).hexdigest() != expected_sha:
        raise RuntimeError('Proxy environment SHA changed')
    matches = list(NO_PROXY_LINE.finditer(before))
    if len(matches) != 1 or b'export all_proxy="$ALL_PROXY" no_proxy="$NO_PROXY"' not in before.splitlines():
        raise ValueError('Expected literal proxy exports required; no shell evaluation')
    match = matches[0]
    if value in match[1].decode('ascii').split(','):
        print('PROXY_ENV_UNCHANGED')
        return
    new_value = match[1] + (b',' if match[1] else b'') + value.encode('ascii')
    after = before[:match.start(1)] + new_value + before[match.end(1):]
    fd, pending_name = tempfile.mkstemp(prefix='.proxy-env-', dir=path.parent)
    pending = Path(pending_name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode))
            os.fchown(stream.fileno(), metadata.st_uid, metadata.st_gid)
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
        bounded_read_command(['/bin/zsh', '-n', str(pending)])
        backup_dir = Path(tempfile.mkdtemp(prefix='proxy-env-before-', dir=path.parent))
        backup = backup_dir / 'proxy.zsh'
        backup_fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(backup_fd, 'wb') as stream:
            stream.write(before)
            stream.flush()
            os.fsync(stream.fileno())
        print(f'PROXY_ENV_BACKUP: {backup}', flush=True)
        actual, current_identity, _ = read_proxy_env(path)
        if current_identity != identity or actual != before:
            raise RuntimeError('Proxy environment changed before replace; backup retained')
        os.replace(pending, path)
        actual, _, current = read_proxy_env(path)
        if (actual != after or current.st_uid != metadata.st_uid
                or current.st_gid != metadata.st_gid or current.st_mode != metadata.st_mode):
            raise RuntimeError('Proxy environment readback differs; inspect retained backup')
        print(f'PROXY_ENV_UPDATED: sha256={hashlib.sha256(actual).hexdigest()}')
    finally:
        if pending.exists():
            pending.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mini-host')
    parser.add_argument('--mini-user')
    parser.add_argument('--local-port', default=7890, type=int)
    parser.add_argument('--env-only', action='store_true', help='Only extend the existing shell proxy bypass; no tunnel/system changes')
    parser.add_argument('--add-self-tailnet-ip')
    parser.add_argument('--expected-env-sha256')
    args = parser.parse_args()
    if not 1024 <= args.local_port <= 65535:
        raise SystemExit('Invalid local port')
    home = Path.home()
    if args.env_only:
        if not args.add_self_tailnet_ip or not args.expected_env_sha256:
            parser.error('--env-only requires --add-self-tailnet-ip and --expected-env-sha256')
        update_env_only(home, args.add_self_tailnet_ip, args.expected_env_sha256)
        return
    if args.add_self_tailnet_ip or args.expected_env_sha256:
        parser.error('Self exception enrollment requires --env-only')
    if not args.mini_host or not args.mini_user:
        parser.error('--mini-host and --mini-user are required for full setup')
    env_file = home / '.config/work-agent/proxy.zsh'
    existing = read_proxy_env(env_file)[0] if env_file.exists() or env_file.is_symlink() else None
    content = render_proxy_env(args.local_port, existing)
    key = home / '.ssh/id_ed25519_mini_proxy'
    if not key.is_file():
        raise SystemExit('Provision the restricted tunnel key first')
    label = 'com.local.work-agent.studio-proxy'
    path = home / 'Library/LaunchAgents' / f'{label}.plist'
    logs = home / 'Library/Logs/WorkAgent'
    logs.mkdir(parents=True, exist_ok=True)
    command = ['/usr/bin/ssh', '-N', '-T', '-o', 'BatchMode=yes',
               '-o', 'IdentitiesOnly=yes', '-o', 'StrictHostKeyChecking=yes',
               '-o', 'ExitOnForwardFailure=yes', '-o', 'ConnectTimeout=10',
               '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=3',
               '-i', str(key), '-L', f'127.0.0.1:{args.local_port}:127.0.0.1:7890',
               f'{args.mini_user}@{args.mini_host}']
    data = {'Label': label, 'ProgramArguments': command, 'RunAtLoad': True,
            'KeepAlive': True, 'ThrottleInterval': 15, 'ProcessType': 'Background',
            'StandardOutPath': str(logs / 'proxy.log'),
            'StandardErrorPath': str(logs / 'proxy.error.log')}
    blob = plistlib.dumps(data)
    if path.exists() and path.read_bytes() != blob:
        raise SystemExit('Existing proxy differs; review before changing it')
    path.write_bytes(blob)
    path.chmod(0o600)
    subprocess.run(['/usr/bin/plutil', '-lint', str(path)], check=True)
    uid = os.getuid()
    present = subprocess.run(['launchctl', 'print', f'gui/{uid}/{label}'], check=False, capture_output=True)
    if present.returncode:
        subprocess.run(['launchctl', 'bootstrap', f'gui/{uid}', str(path)], check=True)
    env_file.write_bytes(content)
    env_file.chmod(0o600)
    shell_env = home / '.config/work-agent/env.zsh'
    source = '[[ -r "$HOME/.config/work-agent/proxy.zsh" ]] && source "$HOME/.config/work-agent/proxy.zsh"'
    if source not in shell_env.read_text():
        with shell_env.open('a') as output:
            output.write('\n' + source + '\n')
    network = '/usr/sbin/networksetup'
    bypass_domains = ['localhost', '127.0.0.1', '*.local', '*.ts.net', '192.168.*', '10.*',
                      '100.64.*', '100.68.*', '169.254.*']
    services = subprocess.check_output([network, '-listallnetworkservices'], text=True).splitlines()[1:]
    before = {}
    for service in ('Ethernet', 'Wi-Fi'):
        if service not in services:
            continue
        before[service] = {mode: subprocess.check_output([network, mode, service], text=True)
                           for mode in ('-getwebproxy', '-getsecurewebproxy', '-getproxybypassdomains')}
        for mode in ('-setwebproxy', '-setsecurewebproxy'):
            subprocess.run([network, mode, service, '127.0.0.1', str(args.local_port)], check=True)
        for mode in ('-setwebproxystate', '-setsecurewebproxystate'):
            subprocess.run([network, mode, service, 'on'], check=True)
        subprocess.run([network, '-setproxybypassdomains', service, *bypass_domains], check=True)
    backup = home / '.config/work-agent/proxy-before.json'
    if not backup.exists():
        backup.write_text(json.dumps(before, indent=2) + '\n')
        backup.chmod(0o600)
    print('PROXY_CONFIGURED: loopback SSH tunnel; HTTP/HTTPS system and terminal proxy')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Persist a restricted SSH tunnel to the mini's loopback proxy and configure macOS."""
from __future__ import annotations

import argparse
import json
import os
import plistlib
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mini-host', required=True)
    parser.add_argument('--mini-user', required=True)
    parser.add_argument('--local-port', default=7890, type=int)
    args = parser.parse_args()
    if not 1024 <= args.local_port <= 65535:
        raise SystemExit('Invalid local port')
    home = Path.home()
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
    env_file = home / '.config/work-agent/proxy.zsh'
    bypass = 'localhost,127.0.0.1,::1,.local,.ts.net,192.168.31.167,192.168.31.237'
    content = (f'export HTTP_PROXY="http://127.0.0.1:{args.local_port}"\n'
               f'export HTTPS_PROXY="http://127.0.0.1:{args.local_port}"\n'
               f'export ALL_PROXY="socks5h://127.0.0.1:{args.local_port}"\n'
               f'export NO_PROXY="{bypass}"\n'
               'export NODE_USE_ENV_PROXY=1\n'
               'export http_proxy="$HTTP_PROXY" https_proxy="$HTTPS_PROXY"\n'
               'export all_proxy="$ALL_PROXY" no_proxy="$NO_PROXY"\n')
    env_file.write_text(content)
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

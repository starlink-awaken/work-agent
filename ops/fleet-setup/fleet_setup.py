#!/usr/bin/env python3
"""中文安装后向导入口，默认只能从本机TTY确认执行。"""
import argparse
import json
import os
from pathlib import Path
import sys

from setup_core import Blocked, Engine, ROLES


def show(value, machine=False):
    if machine:
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return
    print('\n状态：' + value['status'])
    if 'profile' in value:
        print('角色：%s；系统分支：%s' % (value['role'], value['profile']))
        print('包安装：' + ', '.join(value['missing_packages']))
        print('配置变更：' + ', '.join(item['path'] for item in value['configs'] if item['changed']))
        for notice in value['notices']:
            print('说明：' + notice)
        if value.get('identity'):
            print('主机：%s；machine-id SHA256：%s' % (value['identity']['hostname'], value['identity']['machine_id_sha256']))
        print('包完整性：' + value.get('integrity', {}).get('state', 'UNKNOWN'))
    for reason in value.get('reasons', []) + value.get('next_steps', []):
        print('处理：' + reason)
    if value.get('report_path'):
        print('私有报告：' + value['report_path'])
    if value.get('checks'):
        for name, check in value['checks'].items():
            print('验收 %s：%s %s' % (name, check['state'], check.get('guidance', '')))


def main(argv=None):
    parser = argparse.ArgumentParser(description='Fleet安装后初始化：本机选角色→预览→确认→验收；不改系统盘、不重启。')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true', help='只读预览')
    mode.add_argument('--check', action='store_true', help='只读实际检查')
    parser.add_argument('--role', choices=list(ROLES), help='操作者本机确认角色，非权威身份绑定')
    parser.add_argument('--json', action='store_true', help='机读输出，仅plan/check适用')
    parser.add_argument('--timezone', action='store_true', help='明确选择设为Asia/Shanghai')
    parser.add_argument('--tailscale', action='store_true', help='明确选择安装Tailscale（已有安装保留）')
    parser.add_argument('--login', action='store_true', help='另选Tailscale浏览器登录，最长180秒')
    args = parser.parse_args(argv)
    engine = Engine()
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if not args.plan and not args.check and (not interactive or os.geteuid() != 0 or engine.system != 'Linux' or args.json):
        print('BLOCKED：初始化必须在Linux本机root交互终端运行sudo bash setup.sh；可使用--plan/--check。', file=sys.stderr)
        return 3
    role = args.role
    if not role and interactive:
        for number, name in enumerate(ROLES, 1):
            print('%d. %s' % (number, name))
        try:
            choice = int(input('请选择本机角色编号：'))
            if not 1 <= choice <= len(ROLES):
                raise ValueError('角色编号越界')
            role = list(ROLES)[choice - 1]
        except (ValueError, IndexError, EOFError):
            print('BLOCKED：未选择有效角色')
            return 3
    if not role:
        parser.error('非交互plan/check需要--role')
    if args.check:
        result = engine.check(role)
        show(result, args.json)
        return 0 if result['status'] == 'PASS' else 3 if result['status'] == 'BLOCKED' else 2
    timezone, tailscale, login = args.timezone, args.tailscale, args.login
    if not args.plan:
        timezone = timezone or input('设时区为Asia/Shanghai？[y/N] ').strip().lower() == 'y'
        tailscale = tailscale or input('从官方APT安装Tailscale？[y/N] ').strip().lower() == 'y'
        if tailscale:
            login = login or input('新安装后现在浏览器登录？[y/N] ').strip().lower() == 'y'
    plan = engine.plan(role, timezone=timezone, tailscale=tailscale, login=login)
    show(plan, args.json)
    if args.plan:
        return 3 if plan['status'] == 'BLOCKED' else 0
    if plan['status'] != 'READY':
        return 3
    if input('确认以上变更，请输入 APPLY：').strip() != 'APPLY':
        print('已取消，无初始化动作。')
        return 2
    # Linux flock单实例锁，不在任何Mac或非root入口创建锁。
    import fcntl
    descriptor = os.open('/run/work-agent-fleet-setup.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('BLOCKED：已有本向导正在运行')
            return 3
        result = engine.apply(plan, confirmed=True, interactive=interactive)
        show(result)
        return 0 if result['status'] == 'PASS' else 2 if result['status'] == 'PARTIAL' else 3
    finally:
        os.close(descriptor)


if __name__ == '__main__':
    sys.exit(main())

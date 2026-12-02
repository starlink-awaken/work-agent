#!/usr/bin/env python3
"""追加拉取配置包；回执只证明本地文件摘要一致，不证明恢复或物理隔离。"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from _bounded_read import run_bounded

RECEIPT_LIMIT = 65536
ENTRY_LIMIT = 10000
READ_CHUNK = 1024 * 1024
REMOTE_PATH = '.local/share/work-agent/config-snapshots/'
SSH = 'ssh -o StrictHostKeyChecking=yes -o UpdateHostKeys=no -o BatchMode=yes -o ConnectTimeout=12'


class InvalidBackup(ValueError):
    pass


def regular_open(directory, name):
    """以目录 fd 绑定 basename，拒绝链接/FIFO与打开时替换。"""
    before = os.stat(name, dir_fd=directory, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise InvalidBackup('NOT_REGULAR_FILE')
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    after = os.fstat(fd)
    if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino) or not stat.S_ISREG(after.st_mode):
        os.close(fd)
        raise InvalidBackup('FILE_CHANGED')
    return os.fdopen(fd, 'rb')


def fingerprint(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_receipt(directory, name):
    with regular_open(directory, name) as stream:
        before = os.fstat(stream.fileno())
        if before.st_size > RECEIPT_LIMIT:
            raise InvalidBackup('RECEIPT_TOO_LARGE')
        raw = stream.read(RECEIPT_LIMIT + 1)
        if len(raw) > RECEIPT_LIMIT or fingerprint(before) != fingerprint(os.fstat(stream.fileno())):
            raise InvalidBackup('RECEIPT_CHANGED_OR_TOO_LARGE')
    try:
        result = json.loads(raw)
    except (ValueError, UnicodeError):
        raise InvalidBackup('INVALID_RECEIPT')
    if not isinstance(result, dict):
        raise InvalidBackup('INVALID_RECEIPT')
    return result


def entries(directory):
    result = []
    with os.scandir(directory) as scan:
        for entry in scan:
            result.append(entry.name)
            if len(result) > ENTRY_LIMIT:
                raise InvalidBackup('TOO_MANY_ENTRIES')
    return sorted(result)


def validate(directory, allow_empty=False):
    names = entries(directory)
    if 'last-sync.json' in names:
        read_receipt(directory, 'last-sync.json')
    receipts = [name for name in names if name.endswith('.receipt.json')]
    archives = {name for name in names if name.endswith('.tar.gz')}
    if not receipts and not archives and allow_empty:
        return None
    if not receipts or not archives:
        raise InvalidBackup('NO_COMPLETE_CONFIG_SNAPSHOTS')
    verified = set()
    for receipt_name in receipts:
        receipt = read_receipt(directory, receipt_name)
        name, digest = receipt.get('archive'), receipt.get('sha256')
        if (not isinstance(name, str) or len(name) > 255 or '..' in name
                or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*\.tar\.gz', name)):
            raise InvalidBackup('INVALID_ARCHIVE_NAME')
        if receipt_name != name[:-3] + '.receipt.json' or name in verified:
            raise InvalidBackup('RECEIPT_BINDING_CONFLICT')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise InvalidBackup('INVALID_DIGEST')
        calculated = hashlib.sha256()
        with regular_open(directory, name) as stream:
            before = os.fstat(stream.fileno())
            while True:
                chunk = stream.read(READ_CHUNK)
                if not chunk:
                    break
                calculated.update(chunk)
            if fingerprint(before) != fingerprint(os.fstat(stream.fileno())):
                raise InvalidBackup('ARCHIVE_CHANGED')
        if calculated.hexdigest() != digest:
            raise InvalidBackup('BACKUP_DIGEST_MISMATCH')
        verified.add(name)
    if verified != archives or entries(directory) != names:
        raise InvalidBackup('UNPAIRED_OR_CHANGED_ARCHIVES')
    return {'schema': 'work-agent.backup/v1', 'status': 'LOCAL_ARCHIVE_DIGESTS_VERIFIED',
            'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
            'scope': 'local allowlisted archive/receipt consistency only',
            'verified_archive_count': len(verified), 'latest_archive': sorted(verified)[-1],
            'physical_failure_domain': 'UNPROVEN', 'source_identity': 'UNKNOWN',
            'coverage_completeness': 'UNKNOWN', 'restore_validation_performed': False,
            'retention_cleanup': 'DISABLED'}


def atomic_receipt(root, directory, result):
    # 同目录私有临时文件；旧文件只在完整落盘后替换。
    try:
        info = os.stat('last-sync.json', dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        info = None
    if info is not None and not stat.S_ISREG(info.st_mode):
        raise InvalidBackup('INVALID_LAST_SYNC_TARGET')
    temporary = '.last-sync-' + os.urandom(16).hex() + '.tmp'
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as output:
            json.dump(result, output, indent=2)
            output.write('\n')
            output.flush()
            os.fsync(output.fileno())
        current = os.stat(root, follow_symlinks=False)
        opened = os.fstat(directory)
        if (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino):
            raise InvalidBackup('ROOT_CHANGED')
        try:
            current_target = os.stat('last-sync.json', dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            current_target = None
        if (None if info is None else fingerprint(info)) != (None if current_target is None else fingerprint(current_target)):
            raise InvalidBackup('LAST_SYNC_CHANGED')
        os.replace(temporary, 'last-sync.json', src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        try:
            os.unlink(temporary, dir_fd=directory)
        except FileNotFoundError:
            pass


def worker(root, verify_only, target):
    if not verify_only and not re.fullmatch(r'(?:[A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9][A-Za-z0-9_.-]*', target):
        raise InvalidBackup('INVALID_SSH_TARGET')
    if not verify_only:
        # 不 chmod 既有目录；umask 只控制这次创建的目录。
        old_umask = os.umask(0o077)
        try:
            os.makedirs(root, mode=0o700, exist_ok=True)
        finally:
            os.umask(old_umask)
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if verify_only:
            return validate(directory)
        validate(directory, allow_empty=True)
        transferred = run_bounded(['rsync', '-a', '--ignore-existing', '--no-perms',
                                   '--no-owner', '--no-group', '--omit-dir-times',
                                   '--include=/*.tar.gz', '--include=/*.receipt.json', '--exclude=*', '-e', SSH,
                                   target + ':' + REMOTE_PATH, root + '/'],
                                  timeout=300, max_output_bytes=65536)
        if transferred['status'] != 'OK' or transferred['returncode'] != 0:
            raise InvalidBackup('TRANSFER_' + transferred['status'])
        result = validate(directory)
        atomic_receipt(root, directory, result)
        return result
    finally:
        os.close(directory)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--root', default=(os.environ.get('WORK_AGENT_STUDIO_BACKUP_ROOT')
                                          or str(Path.home() / 'Backups/studio-work-agent')))
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if not args.root:
        print(json.dumps({'status': 'FAILED', 'error': 'EMPTY_BACKUP_ROOT'}))
        return 1
    root = os.path.abspath(os.path.expanduser(args.root))
    target = os.environ.get('WORK_AGENT_STUDIO_SSH', 'studio')
    if not args.worker:
        command = [sys.executable, '-B', str(Path(__file__).absolute()), '--worker', '--root', root]
        if args.verify_only:
            command.append('--verify-only')
        # 所有可能阻塞的目录/文件读取都在硬进程边界内；失败无部分成功。
        outcome = run_bounded(command, timeout=30 if args.verify_only else 360, max_output_bytes=65536)
        if outcome['status'] == 'OK' and outcome['returncode'] == 0:
            print(outcome['stdout'].strip())
            return 0
        failure = {'status': 'FAILED', 'error': 'VALIDATION_' + outcome['status']}
        if outcome.get('ran'):
            try:
                report = json.loads(outcome['stdout'])
                if (isinstance(report, dict) and set(report) == {'status', 'error'}
                        and report['status'] == 'FAILED'
                        and re.fullmatch(r'[A-Z_]+', report['error'])):
                    failure = report
            except (ValueError, TypeError):
                pass
        print(json.dumps(failure))
        return 1
    try:
        result = worker(root, args.verify_only, target)
    except (OSError, ValueError) as error:
        result = {'status': 'FAILED', 'error': str(error) if isinstance(error, InvalidBackup) else 'FILESYSTEM_ERROR'}
        print(json.dumps(result))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

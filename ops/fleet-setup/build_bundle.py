#!/usr/bin/env python3
"""Build a new portable packet; never overwrite a previous packet or its input."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys


LEGACY_MANIFEST_SHA = '24b4f50bbaf840436b285c00e19e8f97ff305837c9686e4d28d637afa2fb725e'
MAX_FILE = 2 * 1024 * 1024
MAX_PACKET = 16 * 1024 * 1024


def read_regular(path: Path) -> bytes:
    """Regular, bounded-size input; CLI calls are additionally process-bounded."""
    if path.is_symlink():
        raise ValueError('拒绝软链输入: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE:
            raise ValueError('输入不是允许大小的正规文件: ' + str(path))
        chunks = []
        total = 0
        while True:
            piece = os.read(fd, min(65536, MAX_FILE + 1 - total))
            if not piece:
                break
            chunks.append(piece)
            total += len(piece)
            if total > MAX_FILE:
                raise ValueError('输入读取超限')
        after = os.fstat(fd)
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError('构建期间输入发生变化')
        return b''.join(chunks)
    finally:
        os.close(fd)


def parse_manifest(raw: bytes) -> dict[str, str]:
    entries = {}
    for line in raw.decode('utf-8').splitlines():
        if not line:
            continue
        fields = line.split('  ', 1)
        if len(fields) != 2 or not re.fullmatch('[0-9a-f]{64}', fields[0]):
            raise ValueError('无效SHA256清单')
        sha, name = fields
        rel = PurePosixPath(name)
        if (not name or rel.is_absolute() or '..' in rel.parts or rel.as_posix() != name
                or '\\' in name or '\x00' in name or name in entries):
            raise ValueError('清单路径逃逸或重复')
        entries[name] = sha
    if not entries:
        raise ValueError('空清单不能构建交付包')
    return entries


def checked_child(root: Path, name: str) -> Path:
    path = root / name
    cursor = root
    for part in PurePosixPath(name).parts:
        cursor /= part
        if cursor.is_symlink():
            raise ValueError('拒绝链接路径: ' + name)
    return path


def build_bundle(source_root: Path, legacy_payload: Path, output: Path,
                 expected_legacy_manifest_sha: str) -> dict:
    source_root, legacy_payload, output = map(Path, (source_root, legacy_payload, output))
    if any(p.is_symlink() for p in (source_root, legacy_payload, output)):
        raise ValueError('根目录不能为软链')
    if output.exists():
        raise FileExistsError('交付目录已存在，不能覆盖: ' + str(output))
    if (output.resolve().is_relative_to(source_root.resolve()) or
            output.resolve().is_relative_to(legacy_payload.resolve())):
        raise ValueError('交付目录必须与源码和旧包分离')
    old_manifest = read_regular(legacy_payload / 'SHA256SUMS')
    if hashlib.sha256(old_manifest).hexdigest() != expected_legacy_manifest_sha:
        raise ValueError('旧包清单与已验证版本不同')
    files: dict[str, bytes] = {'legacy-v1/SHA256SUMS': old_manifest}
    for name, sha in parse_manifest(old_manifest).items():
        data = read_regular(checked_child(legacy_payload, name))
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('旧包字节不匹配: ' + name)
        files['legacy-v1/' + name] = data

    runtime = checked_child(source_root, 'ops/fleet-setup')
    required = ('setup.sh', 'fleet_setup.py', 'setup_core.py', 'fs_ops.py', 'README.md')
    for name in required:
        files[name] = read_regular(checked_child(runtime, name))
    for name in ('setup_apt.py', 'setup_tailscale.py', 'setup_checks.py'):
        if (runtime / name).exists() or (runtime / name).is_symlink():
            files[name] = read_regular(checked_child(runtime, name))
    resources = checked_child(runtime, 'resources')
    if resources.is_symlink() or not resources.is_dir():
        raise ValueError('缺少正规resources目录')
    for path in sorted(resources.rglob('*')):
        if path.is_symlink():
            raise ValueError('资源目录中存在软链')
        if path.is_dir():
            continue
        name = path.relative_to(runtime).as_posix()
        if any(p.startswith('.') for p in PurePosixPath(name).parts):
            raise ValueError('资源目录中不允许隐藏文件')
        files[name] = read_regular(checked_child(runtime, name))
    canonical = read_regular(checked_child(source_root, 'scripts/_bounded_read.py'))
    files['lib/_bounded_read.py'] = canonical
    info = {
        'schema': 'fleet-setup-portable-build/v1',
        'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'legacy_manifest_sha256': expected_legacy_manifest_sha,
        'canonical_bounded_read_sha256': hashlib.sha256(canonical).hexdigest(),
        'source_files_sha256': {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())},
        'target_installation': 'NOT_RUN_BY_BUILD',
        'meaning': 'source-byte snapshot; not target deployment acceptance',
    }
    files['BUILD-INFO.json'] = (json.dumps(info, ensure_ascii=False, indent=2) + '\n').encode()
    if sum(map(len, files.values())) > MAX_PACKET:
        raise ValueError('交付包超出允许大小')
    # Inputs are fully validated before creating a fresh destination.
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(mode=0o700)
    for name, data in sorted(files.items()):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700 if name == 'setup.sh' else 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    manifest = ''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n'
                       for name, data in sorted(files.items())).encode()
    with (output / 'SHA256SUMS').open('xb') as stream:
        stream.write(manifest)
        stream.flush()
        os.fsync(stream.fileno())
    for name, sha in parse_manifest(manifest).items():
        if hashlib.sha256(read_regular(output / name)).hexdigest() != sha:
            raise ValueError('交付字节读回失败: ' + name)
    return {'complete': True, 'output': str(output), 'verified_files': len(files),
            'payload_bytes': sum(map(len, files.values())),
            'manifest_sha256': hashlib.sha256(manifest).hexdigest(),
            'legacy_unchanged': True, 'target_installation': 'NOT_RUN_BY_BUILD'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--legacy-payload', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--legacy-manifest-sha', default=LEGACY_MANIFEST_SHA)
    parser.add_argument('--_worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args._worker:
        print(json.dumps(build_bundle(args.source_root, args.legacy_payload, args.output,
                                      args.legacy_manifest_sha), ensure_ascii=False))
        return 0
    canonical = Path(__file__).resolve().parents[2] / 'scripts/_bounded_read.py'
    spec = importlib.util.spec_from_file_location('_fleet_build_bounded', canonical)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    result = mod.run_bounded([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                              '--_worker', '--source-root', str(args.source_root),
                              '--legacy-payload', str(args.legacy_payload), '--output', str(args.output),
                              '--legacy-manifest-sha', args.legacy_manifest_sha], timeout=60)
    if result.get('stdout'):
        print(result['stdout'], end='')
    if result.get('stderr'):
        print(result['stderr'], file=sys.stderr, end='')
    if result.get('status') != 'OK' or result.get('returncode') != 0:
        print('构建失败或超时；不能把部分目录当成已交付包。请检查输出，不自动覆盖重试。', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

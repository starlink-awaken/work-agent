#!/usr/bin/env python3
"""Plan or create a fixed WorkAgent release; deployment stays a separate review."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path


RELEASE_FILES = (
    'ops/studio/health.py',
    'ops/studio/snapshot.py',
    'ops/studio/studio_config.py',
    'ops/studio/install-monitor.py',
    'ops/studio/agent_support.py',
    'config/studio.json',
    'scripts/model_gateway_probe.py',
    'scripts/_bounded_read.py',
    'scripts/_plist_reader.py',
    'scripts/_provenance.py',
    'scripts/_declared_vs_measured.py',
    'config/ports.json',
    'config/machine-anchors.json',
    'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
)

LEGACY_RELEASE_FILES = RELEASE_FILES[:6]

GATEWAY_RELEASE_FILES = (
    'scripts/model_gateway_probe.py',
    'scripts/_bounded_read.py',
    'scripts/_plist_reader.py',
    'scripts/_provenance.py',
    'scripts/_declared_vs_measured.py',
    'config/ports.json',
    'config/machine-anchors.json',
    'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
)

REVIEW_SETS = {
    'health': (
        'ops/studio/health.py',
        'ops/studio/studio_config.py',
        'config/studio.json',
    ),
    'snapshot': (
        'ops/studio/snapshot.py',
    ),
    'gateway': GATEWAY_RELEASE_FILES,
}


def _run_git(source_root: Path, *arguments: str) -> str:
    result = subprocess.run(['git', '-C', str(source_root), *arguments],
                            check=False, capture_output=True, text=True)
    if result.returncode:
        raise ValueError('Source root is not a readable Git worktree')
    return result.stdout.strip()


def source_release_id(source_root: Path) -> str:
    release_id = _run_git(source_root, 'rev-parse', 'HEAD')
    if not re.fullmatch('[0-9a-f]{12,40}', release_id):
        raise ValueError('Git HEAD is not a fixed release identity')
    return release_id


def _read_source(source_root: Path, relative: str) -> bytes:
    path = source_root / relative
    if path.is_symlink() or not path.is_file():
        raise ValueError('Release source must be a regular file: ' + relative)
    data = path.read_bytes()
    if len(data) > 16 * 1024 * 1024:
        raise ValueError('Release source exceeds the 16 MiB file limit: ' + relative)
    return data


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _require_no_symlink_ancestor(path: Path, stop: Path) -> None:
    current = path
    while current != stop:
        if current.is_symlink():
            raise ValueError('Release path must not traverse symlinks: ' + str(path))
        if current.parent == current:
            break
        current = current.parent


def _create_directories(path: Path) -> None:
    missing = []
    current = path
    while not current.exists():
        missing.append(current)
        current = current.parent
    for directory in reversed(missing):
        os.mkdir(directory, 0o700)


def review_manifest(manifest: dict, monitor: str) -> dict:
    if monitor not in REVIEW_SETS:
        raise ValueError('Unknown reviewed manifest monitor: ' + monitor)
    required = REVIEW_SETS[monitor]
    missing = [relative for relative in required if relative not in manifest]
    if missing:
        raise RuntimeError('Release manifest missing reviewed files: ' + ', '.join(missing))
    return {relative: manifest[relative] for relative in required}


def build_release(*, source_root: Path, home: Path, staging_root: Path | None = None,
                  apply: bool = False, monitor: str | None = None) -> dict:
    if monitor is not None and monitor not in REVIEW_SETS:
        raise ValueError('Unknown reviewed manifest monitor: ' + monitor)
    source_root = source_root.resolve(strict=True)
    if not source_root.is_dir() or source_root.is_symlink():
        raise ValueError('Source root must be a real directory')
    releases = (home / '.local/share/work-agent/releases').resolve()
    if source_root == releases or releases in source_root.parents:
        raise ValueError('Source root must be a checkout, not an installed release')
    release_id = source_release_id(source_root)
    target = home / '.local/share/work-agent/releases' / release_id
    staging_root = staging_root or home / '.local/share/work-agent/release-staging'
    if target.is_symlink() or staging_root.is_symlink():
        raise ValueError('Release path must not be a symlink')
    dirty = bool(_run_git(source_root, 'status', '--porcelain'))
    if dirty and apply:
        raise ValueError('Refusing to create a release from a dirty checkout')

    blobs = {}
    manifest = {}
    for relative in RELEASE_FILES:
        data = _read_source(source_root, relative)
        blobs[relative] = data
        manifest[relative] = digest_bytes(data)

    manifest_stem = 'reviewed-source-manifest.json' if monitor is None else f'reviewed-{monitor}-source-manifest.json'
    staged_manifest = staging_root / release_id / manifest_stem
    result = {
        'release_id': release_id,
        'source_root': str(source_root),
        'source_dirty': dirty,
        'manifest': manifest,
        'target_root': str(target),
        'staged_manifest': str(staged_manifest),
        'apply': apply,
    }
    if not apply:
        result['outcome'] = 'PLANNED_NO_WRITE'
        return result

    _require_no_symlink_ancestor(staging_root, home)
    _require_no_symlink_ancestor(target.parent, home)
    target_is_new = not (target.exists() or target.is_symlink())
    if not target_is_new:
        gateway_missing = all(
            not (target / relative).exists() and not (target / relative).is_symlink()
            for relative in GATEWAY_RELEASE_FILES)
        if gateway_missing:
            for relative in LEGACY_RELEASE_FILES:
                path = target / relative
                if path.is_symlink() or not path.is_file():
                    raise ValueError('Existing release is incomplete or invalid')
                if digest_bytes((target / relative).read_bytes()) != manifest[relative]:
                    raise ValueError('Existing release bytes differ from current source')
        else:
            for relative in RELEASE_FILES:
                path = target / relative
                if path.is_symlink() or not path.is_file():
                    raise ValueError('Existing release is incomplete or invalid')
                if digest_bytes(path.read_bytes()) != manifest[relative]:
                    raise ValueError('Existing release bytes differ from current source')
    if staged_manifest.exists() or staged_manifest.is_symlink():
        raise ValueError('Staged manifest already exists; this builder never overwrites')
    reviewed_manifest = manifest if monitor is None else review_manifest(manifest, monitor)

    for relative in RELEASE_FILES:
        if hashlib.sha256(_read_source(source_root, relative)).hexdigest() != manifest[relative]:
            raise RuntimeError('Release source changed during build')

    _create_directories(staged_manifest.parent)
    if target_is_new:
        try:
            manifest_fd = os.open(
                staged_manifest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(manifest_fd, 'w', encoding='utf-8') as stream:
                json.dump(reviewed_manifest, stream, indent=2, sort_keys=True)
                stream.write('\n')
        except BaseException:
            staged_manifest.unlink(missing_ok=True)
            raise
        _create_directories(target)
        try:
            for relative, data in blobs.items():
                destination = target / relative
                _require_no_symlink_ancestor(destination.parent, target.parent)
                if destination.exists() or destination.is_symlink():
                    continue
                _create_directories(destination.parent)
                fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                if digest_bytes(destination.read_bytes()) != manifest[relative]:
                    raise RuntimeError('Release copy verification failed')
        except BaseException:
            if target.exists():
                shutil.rmtree(target)
            raise
    else:
        try:
            manifest_fd = os.open(
                staged_manifest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(manifest_fd, 'w', encoding='utf-8') as stream:
                json.dump(reviewed_manifest, stream, indent=2, sort_keys=True)
                stream.write('\n')
        except BaseException:
            staged_manifest.unlink(missing_ok=True)
            raise
        try:
            for relative in RELEASE_FILES:
                if hashlib.sha256(_read_source(source_root, relative)).hexdigest() != manifest[relative]:
                    raise RuntimeError('Release source changed after exact-release validation')
            if gateway_missing:
                materialized = []
                try:
                    for relative in GATEWAY_RELEASE_FILES:
                        destination = target / relative
                        _require_no_symlink_ancestor(destination.parent, target.parent)
                        _create_directories(destination.parent)
                        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                        with os.fdopen(fd, 'wb') as stream:
                            stream.write(blobs[relative])
                            stream.flush()
                            os.fsync(stream.fileno())
                        materialized.append(destination)
                        if digest_bytes(destination.read_bytes()) != manifest[relative]:
                            raise RuntimeError('Release copy verification failed')
                except BaseException:
                    for destination in reversed(materialized):
                        destination.unlink(missing_ok=True)
                    raise
        except BaseException:
            staged_manifest.unlink(missing_ok=True)
            raise
    result['outcome'] = 'STAGED_FOR_REVIEW'
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--home', type=Path, default=Path.home())
    parser.add_argument('--staging-root', type=Path)
    parser.add_argument('--review-for', choices=sorted(REVIEW_SETS))
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    result = build_release(source_root=args.source_root, home=args.home,
                           staging_root=args.staging_root, apply=args.apply,
                           monitor=args.review_for)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

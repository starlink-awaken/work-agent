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

#: ⚠⚠⚥⚠▣ **release 目录自带的 manifest**（⚠ **让 release 能自己证明自己**）
#:
#: ⚠ **为什么必须有它**（⚠ **2026-11-08 实测**）：
#:   ⚠ **staged manifest 只落在 `release-staging/<id>/`**（⚠ 那在 release **外面**）
#:   ⇒ ⇒ **release 目录本身【没有任何东西能说明它是谁】**
#:   ⇒ ⇒ **实测两台 studio 的 4 个 release 目录【互相拷贝】（路径与 mtime 完全一致）**
#:   ⇒ ⇒ **且 `release-staging/` 根本不存在** ⇒ ⇒ **构建机制在那两台机上被整个绕过**
#:   ⇒ ⇒ **⇒ 「运行态对应哪个 commit」无从证明**（⚠ 那正是 T-A24 / T-A25 要补的洞）
#:
#: ⚠ **它【不是】自证清白**（⚠ **信任链不许因此放松**）：
#:   ⚠ **install 侧依然只认「调用方评审过的 manifest」**（⚠ `install-monitor.py` 的
#:     `--reviewed-source-manifest`）⇒ ⇒ **本文件只解决【事后可核】，不解决【事前把关】**
#:   ⚠ **两者角色不同**：⚠ 评审 manifest 是【装之前的那道关】；本文件是【装完之后的那张收据】
RELEASE_MANIFEST_NAME = 'release-manifest.json'

#: ⚠ **release manifest 的 schema**（⚠ 变了就要升版本）
RELEASE_MANIFEST_SCHEMA = 'work-agent.release-manifest/v1'


def release_manifest_bytes(release_id: str, source_root: str,
                           manifest: dict) -> bytes:
    """⚠ **release 目录内那份 manifest 的字节** ⇒ **必须是确定的**。

    ⚠⚠⚥ **⚠ 为什么【不许】在里面写构建时刻**：
      ⚠ **同一份源码构建两次 ⇒ 字节必须完全相同** ⇒ ⇒ 否则「重跑一次构建」就会
      ⚠ **把一个已部署的 release 判成漂移** ⇒ ⇒ **那不是漂移，那是噪声**
      ⇒ ⇒ ✅ **⇒ 时间戳只进结果 payload，不进文件**
    """
    payload = {
        'schema': RELEASE_MANIFEST_SCHEMA,
        'release_id': release_id,
        'source_root': source_root,
        'files': dict(sorted(manifest.items())),
    }
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
            + '\n').encode('utf-8')


def write_release_manifest(target: Path, payload: bytes, replace: bool = False) -> Path:
    """⚠ **把 manifest 写进 release 目录**。

    ⚠⚠⚥ **⚠ 什么时候允许覆盖**：
      ⚠ **收据必须如实描述 release 的当前内容** ⇒ ⇒ **构建器刚往 release 里写了文件
      （⚠ 例如给老 release 补齐 gateway 文件）⇒ ⇒ 收据必须跟着更新** ⇒ ⇒ **否则那张
      旧收据就在说谎**（⚠ 说「这个 release 只有 6 个文件」而它其实有 12 个）
      ⇒ ⇒ ✅ **⇒ `replace=True` 只给【构建器自己刚改过这个 release】的那一条路用**
    ⚠ **其余情况只许新建**（⚠ 收据被【别人】改过 ⇒ 那是要报出来的漂移，不是该抹平的噪声）
    """
    destination = target / RELEASE_MANIFEST_NAME
    if destination.is_symlink():
        raise ValueError('Release manifest must not be a symlink')
    if destination.exists():
        if not replace:
            raise ValueError('Release manifest already exists; this builder never overwrites')
        temporary = destination.with_name(destination.name + '.tmp')
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        return destination
    _require_no_symlink_ancestor(destination.parent, target.parent)
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    return destination


def verify_release_manifest(target: Path, payload: bytes) -> str:
    """⚠ **只读核对已部署 release 自带的 manifest** ⇒ **VERIFIED / ABSENT**。

    ⚠⚠⚥ **⚠ `ABSENT` 不许折成 `VERIFIED`**（⚠ **「没有」≠「一致」**）
      ⇒ ⇒ **老 release（构建机制被绕过时留下的）就是 `ABSENT`**
      ⇒ ⇒ **本函数只报，不补写**（⚠ **不许改动已部署的 release**）
    """
    destination = target / RELEASE_MANIFEST_NAME
    if destination.is_symlink():
        raise ValueError('Release manifest must not be a symlink')
    if not destination.exists():
        return 'ABSENT'
    if destination.read_bytes() != payload:
        raise ValueError('Deployed release manifest differs from the current source')
    return 'VERIFIED'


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
        # ⚠⚠⚥ **⚠ release 目录自带的那份 manifest 的状态**（⚠ 取值见下）
        #   `PLANNED_NO_WRITE` —— 干跑，没写
        #   `WRITTEN`         —— 新建的 release 刚落了收据
        #   `VERIFIED`        —— 既有 release 的收据与当前源码一致
        #   `ABSENT`          —— 既有 release **没有**收据（⚠ **≠ 一致**）
        'release_manifest': 'PLANNED_NO_WRITE',
        'release_manifest_path': str(target / RELEASE_MANIFEST_NAME),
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
            # ⚠⚠⚥⚠▣ **release 目录自带 manifest**（⚠ 让 release 能自己证明自己）
            #   ⚠ **只在这一支写**（⚠ 新建的 release ⇒ 内容刚刚定下来 ⇒ 收据此刻才成立）
            release_payload = release_manifest_bytes(release_id, str(source_root), manifest)
            write_release_manifest(target, release_payload)
            result['release_manifest'] = 'WRITTEN'
            result['release_manifest_path'] = str(target / RELEASE_MANIFEST_NAME)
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
            # ⚠⚠⚥⚠▣ **既有 release ⇒ 只核对，不改写**
            #   ⚠ **老 release（构建机制被绕过时留下的）没有这份 manifest**
            #   ⇒ ⇒ **只报 `ABSENT`**（⚠ **「没有」≠「一致」** ⇒ ⇒ **不许折成 `VERIFIED`**）
            #   ⇒ ⇒ **也不许补写**（⚠ **不许改动已部署的 release**）
            release_payload = release_manifest_bytes(release_id, str(source_root), manifest)
            if gateway_missing:
                # ⚠⚠⚥ **⚠ 刚刚往这个 release 里补了文件 ⇒ 收据必须跟着更新**
                #   （⚠ **否则那张旧收据就在说谎** —— ⚠ 说只有 6 个文件而它其实有 12 个）
                write_release_manifest(target, release_payload, replace=True)
                result['release_manifest'] = 'REPLACED'
            else:
                result['release_manifest'] = verify_release_manifest(target, release_payload)
            result['release_manifest_path'] = str(target / RELEASE_MANIFEST_NAME)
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

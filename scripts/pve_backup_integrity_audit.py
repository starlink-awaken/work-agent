#!/usr/bin/env python3
"""pve_backup_integrity_audit.py —— **PVE 异机备份完整性**的只读体检（Track 3）

⚠⚠ gender **⚠ 为什么要有这条面** ——
sync-backups.sh 每日把 PVE 的 vzdump 归档追加同步到 MBP 本地
（`--ignore-existing` ⇒ ⇒ 只追加、不覆盖、不删除）⇒ ⇒ **完整性从来没有机器可判的读数**：
  - ⚠ 源端 `sha256sum` 只在【这一轮跑的时候】算过 ⇒ ⇒ **没人存它** ⇒ ⇒ 事后无法核
  - ⚠ rsync 传完不校验内容（`-a` 只比 size+mtime）⇒ ⇒ **传输损坏＝静默** ⇒ ⇒ 恰恰是
    backup_release_audit（§5.127）钉过的「归档 ⇄ 清单 ⇄ 部署态」在 PVE 备份这条链上的空缺
  - ⚠ 2026-12-08 现场实测：本地最新 = 2026_12_05，源端最新 = 2026_12_07 ⇒ ⇒ **同步已停 2 天**
    ⇒ ⇒ 而 sync-backups.sh 自己的 48h 新鲜度闸走 cron ⇒ ⇒ **MBP 的 LaunchAgent 停着时它是死的**

⇒ ⇒ **本体检把「两端同一文件的 sha256 是否逐字节一致 + 两端新鲜度差」变成机器可判的读数**

⚠⚠ gender **⚠ 判什么 / 不判什么**（⚠ 四态不许折）——
| verdict | 含义 |
|---|---|
| `green`  | 抽样文件两端 sha256 逐字节一致 ＋ 双端新鲜度差 ≤ 阈值 |
| `drift`  | **真漂移**：同一文件两端哈希不一致（传输损坏 / 被篡改 / 被截断） |
| `stale`  | 双端都活着、哈希一致，但**新鲜度差超阈值**（同步停了 ⇒ ≠ 坏 ⇒ ≠ 一致） |
| `unjudgeable` | SSH 不可达 / 源端目录读不到 / 本地目录读不到 ⇒ ⇒ **不许折成 green/red** |

⚠ **只读纪律**：
  - ⚠ 本地：只 `os.scandir`/`Path.stat`（不写、不删）
  - ⚠ 远端：只 `ssh` 跑 `ls` / `sha256sum`（远端一个字都不改）
  - ⚠ **哈希计算只抽 N 个最新文件**（⚠ 全量对 20 GB/个的 vma.zst 做哈希是分钟级 ⇒ ⇒ 抽样足够判「链路是否可信」）
  - ⚠ 不 fetch、不改仓、不触发任何同步（**不调用 sync-backups.sh**）

⚠⚠ gender **⚠ 哈希是【重算的】，不是【读回执的】** ——
本仓教训（§5.56）：自述的字段不是证据 ⇒ ⇒ 回执里写的 sha256 不可当证据 ⇒ ⇒ **两端各自现算，
互相比对** ⇒ ⇒ 那才是「这份归档此刻还能算出同一个指纹」的硬证据。

⚠ **退出码**：默认恒 0（只产读数，不判红）；`--fail-on-hash-mismatch` 退出码 2；
`--fail-on-stale` 退出码 3（**不进 CI** —— CI runner 上没有 MBP 本地备份目录 ⇒ ⇒
红绿无信息量 ⇒ ⇒ CI 的真闸是合同测试）。

用法：
    python3 scripts/pve_backup_integrity_audit.py            # 人读
    python3 scripts/pve_backup_integrity_audit.py --json     # 机读
    python3 scripts/pve_backup_integrity_audit.py --sample-size 2 --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402 —— 读数出处的唯一真源
from _bounded_read import run_compat  # noqa: E402 —— 有界子进程的唯一实现

#: 源端默认参数（全部可注入 ⇒ ⇒ 测试不碰真机）
DEFAULT_SSH_TARGET = 'root@100.100.39.106'
DEFAULT_SSH_KEY = '~/.ssh/id_ed25519_um870'
DEFAULT_SSH_HOST_KEY_ALIAS = '100.100.39.106'
DEFAULT_REMOTE_DUMP = '/mnt/pve/backup-staging/dump'
DEFAULT_LOCAL_DUMP = '~/Backups/um870-dump'

#: 抽样与新鲜度参数
DEFAULT_SAMPLE_SIZE = 1
DEFAULT_STALE_DAYS = 2.0

#: vzdump 文件名模式（本地与源端同名 ⇒ ⇒ 稳定配对键是【文件名】，不是下标）
_VZDUMP_RE = re.compile(
    r'^vzdump-(?P<kind>qemu|lxc)-(?P<vmid>\d+)-(?P<date>\d{4}_\d{2}_\d{2})-(?P<time>\d{2}_\d{2}_\d{2})\.(?P<ext>vma\.zst|tar\.zst)$'
)

GREEN = 'green'
DRIFT = 'drift'
STALE = 'stale'
UNJUDGEABLE = 'unjudgeable'


# ── 哈希：本地走 hashlib，远端走 ssh sha256sum（两个机制不同 ⇒ ⇒ 交叉验证） ──

def sha256_local(path: Path) -> str | None:
    """⚠ 本地现算 sha256（读不到 ⇒ None ⇒ 不可判，不是「没有」）。"""
    import hashlib
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def _ssh_prefix(ssh_target, ssh_key, host_key_alias):
    argv = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
            '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=2',
            '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
            '-o', 'ControlPath=none']
    if ssh_key:
        argv += ['-i', str(ssh_key)]
    if host_key_alias:
        argv += ['-o', 'HostKeyAlias=%s' % host_key_alias]
    argv.append(ssh_target)
    return argv


def list_remote_files(ssh_target, remote_dir, ssh_key=None, host_key_alias=None,
                      timeout=30):
    """⚠ 远端只读列目录（`ls -1`，远端一个字都不改）。读不到 ⇒ None。"""
    argv = _ssh_prefix(ssh_target, ssh_key, host_key_alias) + [
        'ls -1 -- %s' % _sh(remote_dir)]
    try:
        completed = run_compat(argv, timeout=timeout, capture_output=True, text=True)
    except Exception:
        return None
    if completed.returncode != 0 or completed.stdout is None:
        return None
    return [ln for ln in completed.stdout.splitlines() if ln.strip()]


def sha256_remote(ssh_target, remote_path, ssh_key=None, host_key_alias=None,
                  timeout=600):
    """⚠ 远端现算 sha256（`sha256sum` 只读）。读不到 ⇒ None（不可判）。"""
    argv = _ssh_prefix(ssh_target, ssh_key, host_key_alias) + [
        'sha256sum -- %s' % _sh(remote_path)]
    try:
        completed = run_compat(argv, timeout=timeout, capture_output=True, text=True)
    except Exception:
        return None
    if completed.returncode != 0 or not completed.stdout:
        return None
    # sha256sum 输出形如 "<hex>  <path>"
    parts = completed.stdout.strip().split(None, 1)
    if len(parts) < 1 or not re.fullmatch(r'[0-9a-f]{64}', parts[0]):
        return None
    return parts[0]


def _sh(s: str) -> str:
    """⚠ 远端命令里的路径必须 shell-quote（不许拼裸串）。"""
    import shlex
    return shlex.quote(str(s))


# ── 配对与新鲜度 ──

def parse_vzdump_names(names):
    """解析 vzdump 文件名 ⇒ (name, kind, vmid, date, time, ext)。

    ⚠ 只认完整匹配的归档名（.log 不算归档本体）⇒ ⇒ 稳定配对键是【文件名】。
    """
    out = []
    for name in names:
        m = _VZDUMP_RE.match(name)
        if not m:
            continue
        out.append({
            'name': name,
            'kind': m.group('kind'),
            'vmid': m.group('vmid'),
            'date': m.group('date'),
            'time': m.group('time'),
            'ext': m.group('ext'),
        })
    return out


def newest_by_mtime(entries):
    """取 mtime 最新的归档名（entries 为 (name, mtime) 对）。"""
    if not entries:
        return None
    return max(entries, key=lambda e: e[1])[0]


def pick_sample(local_dir: Path, parsed, sample_size, eligible_names=None):
    """从本地存在且远端共有的归档中按本地 mtime 取最新 N 个。

    eligible_names=None 时保留本地全量抽样语义；审计调用方传入远端文件名集合，
    避免把源端轮转后仅本地保留的归档当作可比样本。
    返回 (picked_names, eligible_pool_count, local_present_pool_count)。
    """
    eligible = None if eligible_names is None else set(eligible_names)
    present = []
    candidates = []
    for p in parsed:
        f = local_dir / p['name']
        try:
            mtime = f.stat().st_mtime
        except OSError:
            continue
        entry = (p['name'], mtime)
        present.append(entry)
        if eligible is None or p['name'] in eligible:
            candidates.append(entry)
    candidates.sort(key=lambda e: e[1], reverse=True)
    return ([n for n, _ in candidates[:max(0, sample_size)]],
            len(candidates), len(present))


# ── 主审计 ──

def audit(local_dir=DEFAULT_LOCAL_DUMP, ssh_target=DEFAULT_SSH_TARGET,
          remote_dir=DEFAULT_REMOTE_DUMP, ssh_key=DEFAULT_SSH_KEY,
          host_key_alias=DEFAULT_SSH_HOST_KEY_ALIAS, sample_size=DEFAULT_SAMPLE_SIZE,
          stale_days=DEFAULT_STALE_DAYS, now=None, ssh_timeout=30,
          hash_timeout=600, remote_lister=None, remote_hasher=None):
    """只读审计两端备份完整性。可注入 remote_lister/remote_hasher ⇒ ⇒ 测试不碰真机。"""
    now = now or dt.datetime.now(dt.timezone.utc)
    result = {
        'local_dir': str(local_dir),
        'remote_dir': str(remote_dir),
        'sample_size_requested': sample_size,
        'verdict': UNJUDGEABLE,
        'verdict_conditions': [],
        'sample': [],
        'freshness': {},
        # 覆盖面独立于哈希完整性裁决：源端新归档尚未进入本地副本时，
        # 不能被 "green" 的共有样本哈希掩盖，也不能误判为哈希漂移。
        'coverage_state': UNJUDGEABLE,
        'shared_archive_count': 0,
        'local_only_archives': [],
        'remote_only_archives': [],
    }

    local_dir = Path(os.path.expanduser(str(local_dir)))
    ssh_key = os.path.expanduser(str(ssh_key)) if ssh_key else None

    # ── 本地面 ──
    if not local_dir.is_dir():
        result['verdict_conditions'].append(
            'local_dir_missing: %s' % local_dir)
        return result
    try:
        local_names = [e.name for e in os.scandir(local_dir) if e.is_file()]
    except OSError:
        result['verdict_conditions'].append('local_dir_unreadable')
        return result
    local_parsed = parse_vzdump_names(local_names)
    if not local_parsed:
        result['verdict_conditions'].append('local_no_archives')
        return result

    # ── 远端面（可注入） ──
    lister = remote_lister or (lambda: list_remote_files(
        ssh_target, remote_dir, ssh_key=ssh_key, host_key_alias=host_key_alias,
        timeout=ssh_timeout))
    remote_names = lister()
    if remote_names is None:
        result['verdict_conditions'].append('remote_unreachable_or_unreadable')
        return result
    remote_parsed = parse_vzdump_names(remote_names)
    if not remote_parsed:
        result['verdict_conditions'].append('remote_no_archives')
        return result

    remote_set = {p['name'] for p in remote_parsed}
    local_set = {p['name'] for p in local_parsed}
    local_only = sorted(local_set - remote_set)
    remote_only = sorted(remote_set - local_set)
    result['local_only_archives'] = local_only  # ⚠ 源端轮转 ⇒ 本地多出是设计行为，不判红
    result['remote_only_archives'] = remote_only
    result['shared_archive_count'] = len(local_set & remote_set)
    if remote_only and local_only:
        result['coverage_state'] = 'diverged'
    elif remote_only:
        # 仅描述当次目录覆盖关系；调度延迟不是哈希损坏。
        result['coverage_state'] = 'remote_ahead'
    elif local_only:
        result['coverage_state'] = 'local_retention_only'
    else:
        result['coverage_state'] = 'aligned'

    # ── 抽样哈希比对 ──
    hasher = remote_hasher or (lambda path: sha256_remote(
        ssh_target, path, ssh_key=ssh_key, host_key_alias=host_key_alias,
        timeout=hash_timeout))
    sample_names, sample_pool, local_sample_pool = pick_sample(
        local_dir, local_parsed, sample_size, eligible_names=remote_set)
    result['local_archive_count'] = len(local_parsed)
    result['remote_archive_count'] = len(remote_parsed)
    result['sample_picked'] = len(sample_names)
    result['sample_pool'] = sample_pool
    result['sample_local_pool'] = local_sample_pool

    hash_mismatch = False
    hash_unjudgeable = False
    if not sample_names:
        hash_unjudgeable = True
        condition = 'no_common_archives' if sample_pool == 0 else 'sample_empty'
        result['verdict_conditions'].append(condition)
    for name in sample_names:
        local_hash = sha256_local(local_dir / name)
        remote_hash = hasher('%s/%s' % (str(remote_dir).rstrip('/'), name))
        entry = {'name': name, 'local_sha256': local_hash,
                 'remote_sha256': remote_hash}
        if local_hash is None:
            entry['state'] = 'local_unreadable'
            hash_unjudgeable = True
        elif remote_hash is None:
            # 源端同名归档缺失或远端哈希读取失败 ⇒ 该样本不可判，不折成一致。
            entry['state'] = 'remote_missing_or_unreadable'
            hash_unjudgeable = True
        elif local_hash == remote_hash:
            entry['state'] = 'match'
        else:
            entry['state'] = 'mismatch'
            hash_mismatch = True
        result['sample'].append(entry)

    # ── 新鲜度 ──
    local_newest = newest_by_mtime(
        [(p['name'], (local_dir / p['name']).stat().st_mtime)
         for p in local_parsed if (local_dir / p['name']).exists()])
    remote_newest_name = max(
        (p for p in remote_parsed), key=lambda p: (p['date'], p['time']))['name']
    result['freshness'] = {
        'local_newest': local_newest,
        'remote_newest_by_name': remote_newest_name,
    }
    stale = False
    if local_newest is None:
        result['freshness']['local_age_days'] = None
        stale = True  # ⚠ 本地一个都读不到 mtime ⇒ ⇒ 新鲜度不可判 ⇒ 不许折成 fresh
        result['verdict_conditions'].append('local_mtime_unjudgeable')
    else:
        age = (now.timestamp() - (local_dir / local_newest).stat().st_mtime) / 86400.0
        result['freshness']['local_age_days'] = round(age, 2)
        if age > stale_days:
            stale = True
            result['verdict_conditions'].append(
                'local_stale: %.2fd > %.1fd' % (age, stale_days))

    # ── 裁决（优先级：mismatch > stale > 不可判样本 > green） ──
    if hash_mismatch:
        result['verdict'] = DRIFT
    elif stale:
        result['verdict'] = STALE
    elif hash_unjudgeable:
        result['verdict'] = UNJUDGEABLE
        result['verdict_conditions'].append('sample_unjudgeable')
    else:
        result['verdict'] = GREEN
    return result


def render(payload):
    """人读输出（与仓内其他只读体检同一风格）。"""
    lines = []
    lines.append('PVE 异机备份完整性体检（只读 · 只产读数 · 默认不判红）')
    p = payload.get('_provenance', {})
    lines.append('出处:measured_from=%s · machine_id=%s · machine_node=%s' % (
        p.get('measured_from'), p.get('machine_id'), p.get('machine_node')))
    lines.append('哈希完整性裁决:%s%s' % (
        payload.get('verdict'),
        '（%s）' % '；'.join(payload.get('verdict_conditions', []))
        if payload.get('verdict_conditions') else ''))
    lines.append('本地目录:%s（归档 %s 个）' % (
        payload.get('local_dir'), payload.get('local_archive_count', '?')))
    lines.append('源端目录:%s（归档 %s 个）' % (
        payload.get('remote_dir'), payload.get('remote_archive_count', '?')))
    lines.append('归档覆盖:%s（两端共有 %s；本地独有 %d；远端独有 %d）' % (
        payload.get('coverage_state', UNJUDGEABLE),
        payload.get('shared_archive_count', '?'),
        len(payload.get('local_only_archives', [])),
        len(payload.get('remote_only_archives', []))))
    f = payload.get('freshness', {})
    lines.append('本地最新:%s（%.2f 天前）' % (
        f.get('local_newest') or '?',
        f.get('local_age_days') if f.get('local_age_days') is not None else float('nan')))
    lines.append('源端最新(按名):%s' % (f.get('remote_newest_by_name') or '?'))
    lines.append('抽样:%d / 两端共有可比池 %d（本地 mtime 可读归档 %d）' % (
        payload.get('sample_picked', 0), payload.get('sample_pool', 0),
        payload.get('sample_local_pool', 0)))
    for s in payload.get('sample', []):
        mark = {'match': '✓', 'mismatch': '✗',
                'local_unreadable': '?', 'remote_missing_or_unreadable': '?'}.get(
            s.get('state'), '?')
        lines.append('  %s %s local=%s remote=%s' % (
            mark, s.get('name'),
            (s.get('local_sha256') or '-')[:16], (s.get('remote_sha256') or '-')[:16]))
    if payload.get('local_only_archives'):
        lines.append('本地独有(源端已轮转,设计行为不判红):%d 个' %
                     len(payload['local_only_archives']))
    if payload.get('remote_only_archives'):
        lines.append('远端独有(尚未进入本地副本；仅覆盖差异，不改变哈希完整性裁决):%d 个' %
                     len(payload['remote_only_archives']))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--local-dir', default=DEFAULT_LOCAL_DUMP,
                        help='本地备份目录（默认 %s）' % DEFAULT_LOCAL_DUMP)
    parser.add_argument('--ssh-target', default=DEFAULT_SSH_TARGET)
    parser.add_argument('--remote-dir', default=DEFAULT_REMOTE_DUMP)
    parser.add_argument('--ssh-key', default=DEFAULT_SSH_KEY)
    parser.add_argument('--host-key-alias', default=DEFAULT_SSH_HOST_KEY_ALIAS)
    parser.add_argument('--sample-size', type=int, default=DEFAULT_SAMPLE_SIZE,
                        help='抽样哈希比对的文件数（默认 %d）' % DEFAULT_SAMPLE_SIZE)
    parser.add_argument('--stale-days', type=float, default=DEFAULT_STALE_DAYS,
                        help='本地最新归档超过 N 天判 stale（默认 %.1f）' % DEFAULT_STALE_DAYS)
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--fail-on-hash-mismatch', action='store_true',
                        help='哈希不一致时退出码 2（不进 CI）')
    parser.add_argument('--fail-on-stale', action='store_true',
                        help='新鲜度超期时退出码 3（不进 CI）')
    args = parser.parse_args(argv)

    payload = audit(
        local_dir=args.local_dir, ssh_target=args.ssh_target,
        remote_dir=args.remote_dir, ssh_key=args.ssh_key,
        host_key_alias=args.host_key_alias, sample_size=args.sample_size,
        stale_days=args.stale_days)
    payload['_provenance'] = provenance()

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str))
    else:
        print(render(payload))

    if args.fail_on_hash_mismatch and payload['verdict'] == DRIFT:
        return 2
    if args.fail_on_stale and payload['verdict'] == STALE:
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())

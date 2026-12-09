#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""closeout 收尾快照的【超龄】只读审计（非探针定位）。

**为什么立项**（2026-12-09 治理波次实测）：`~/.local/state/work-agent/closeouts/`
无自动清理机制，实测 480 份 / 21G；11 月的 161 份 / ~10G 已人工批准清理。
本审计把「哪些快照超龄」变成**例行读数**，清理动作仍由人批准触发。

| 读数 | 问什么 | 为什么不是「读不到」 |
|---|---|---|
| **超龄清单** | 哪些快照 mtime 超过阈值（默认 30 天）？ | 根目录不存在 ⇒ 不可判（exit 3）；存在 ⇒ 逐目录实测 mtime |
| **体量** | 快照目录多大？ | 默认只扫一层（快）；`--measure-bytes` 递归求和 |
| **出处** | 谁在哪台机什么时候测的？ | `provenance` 块（唯一真源 `scripts/_provenance.py`） |

## 只读红线

* **只 `stat` / 只遍历，不写任何文件、不删除任何目录**——清理必须人工批准；
* 不跟随 symlink（`follow_symlinks=False`）；
* `age_days` 每次跑必变 ⇒ 已登记 `VOLATILE_FIELDS`（唯一真源，不许自己抄一份）。

用法：
    python3 scripts/closeout_retention_audit.py                 # 汇总 + 超龄清单
    python3 scripts/closeout_retention_audit.py --json          # 单行 JSON 读数
    python3 scripts/closeout_retention_audit.py --max-age-days 30
    python3 scripts/closeout_retention_audit.py --measure-bytes # 递归求体量（慢）
    CLOSEOUT_ROOT=/tmp/fake-root python3 scripts/closeout_retention_audit.py

退出码：0 = 无超龄；2 = 有超龄（`overflow_count > 0`，门禁语义对齐
`memory_layer_probe` 的 `--fail-on-*` 家族）；3 = 根目录不存在 ⇒ 不可判。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import code_identity, provenance  # noqa: E402  —— 读数出处唯一真源

SCHEMA = 'closeout-retention-audit/v1'
DEFAULT_MAX_AGE_DAYS = 30
DEFAULT_ROOT = Path.home() / '.local' / 'state' / 'work-agent' / 'closeouts'
SECONDS_PER_DAY = 86400.0


def _dir_bytes(path: Path) -> int:
    """递归求和（不跟随 symlink）—— 只在 --measure-bytes 时调用。"""
    total = 0
    for dirpath, _, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            try:
                total += (Path(dirpath) / name).stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return total


def scan(root: Path, measure_bytes: bool, now: float):
    """只读扫描。返回 (snapshots, root_exists) —— 根不存在 ⇒ ([], False)。"""
    if not root.is_dir():
        return [], False
    snapshots = []
    for entry in sorted(os.scandir(root), key=lambda e: e.name):
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
            st = entry.stat(follow_symlinks=False)
            entry_count = len(os.listdir(entry.path))
        except OSError:
            continue
        item = {
            'name': entry.name,
            'last_modified': _dt.datetime.fromtimestamp(
                st.st_mtime, tz=_dt.timezone.utc).isoformat(),
            'age_days': round((now - st.st_mtime) / SECONDS_PER_DAY, 1),
            'entry_count': entry_count,
        }
        if measure_bytes:
            item['bytes'] = _dir_bytes(Path(entry.path))
        snapshots.append(item)
    return snapshots, True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=(__doc__ or '').splitlines()[0])
    parser.add_argument('--json', action='store_true', help='输出单行 JSON 读数')
    parser.add_argument('--max-age-days', type=float, default=DEFAULT_MAX_AGE_DAYS,
                        help='超龄阈值（天，默认 %s）' % DEFAULT_MAX_AGE_DAYS)
    parser.add_argument('--measure-bytes', action='store_true',
                        help='递归求每快照体量（慢，默认只数直接子条目）')
    args = parser.parse_args(argv)

    root = Path(os.environ.get('CLOSEOUT_ROOT', str(DEFAULT_ROOT)))
    now = time.time()
    snapshots, root_exists = scan(root, args.measure_bytes, now)
    if not root_exists:
        print('CLOSEOUT_ROOT_NOT_FOUND: %s ⇒ 不可判（不是 0 份）' % root,
              file=sys.stderr)
        return 3
    overflow_names = [s['name'] for s in snapshots
                      if s['age_days'] > args.max_age_days]

    reading = {
        'schema': SCHEMA,
        'closeout_root': str(root),
        'max_age_days': args.max_age_days,
        'snapshots_total': len(snapshots),
        'snapshots_bytes_measured': bool(args.measure_bytes),
        'overflow_count': len(overflow_names),
        'overflow_names': overflow_names,
        'snapshots': snapshots,
        'provenance': provenance(),
        'code_identity': code_identity(Path(__file__).resolve().parents[1]),
    }
    if args.json:
        print(json.dumps(reading, ensure_ascii=False, sort_keys=True))
    else:
        print('closeout_retention: %s 份快照 · 超龄(>%s天) %s 份'
              % (len(snapshots), args.max_age_days, len(overflow_names)))
        for name in overflow_names:
            print('  OVERFLOW: %s' % name)
    return 2 if overflow_names else 0


if __name__ == '__main__':
    sys.exit(main())

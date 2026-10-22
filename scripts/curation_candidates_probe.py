#!/usr/bin/env python3
"""知识策展候选集只读探针：把 W1 ①「选取规则」从形容词变成实测数字。

全局方案 v2 的 W1 第 ① 步写的是：

    信号源 = ~/Documents 中本周新增/变更的 N 个文件（**一个明确的选取规则，先窄后宽**）
    ⚠ 必须排除 @工作文档（单位域）
    ⚠ 先从 @学习进化 / @个人 里「本周新增 + 类型受限（docx/pdf/md）」中选，
      绝不全量跑 22 万 docx

「一个明确的选取规则」和「N」当时都**没有数字** —— 这正是本仓反复吃过的亏：
写出来的规则没人能量，所以执行时会退化成「全量跑」。

这个探针把它变成实测：

  * 一次遍历，按 **mtime 窗口**（默认同时量 7 / 14 / 30 天）× **类型限制**
    （默认 docx / pdf / md）算出每个域的候选数；
  * 域与 data_class 的判定**直接复用** `scripts/memory_layer_probe.py` 的解析函数
    —— 域注册表 `L4-DOMAIN-REGISTRY.yaml` 是唯一 SSOT，不在这里重写一遍；
  * 默认纳入集 = `public` + `internal`；`unit-restricted`（单位域）**一律排除**，
    `home-private`（家庭域）单独统计、默认不纳入（家庭资料走独立管道）。

**只读**：不写任何文件、不改任何配置、不移动/读取文件内容（只看路径与 mtime）、
不碰记忆面。

用法：
    python3 scripts/curation_candidates_probe.py
    python3 scripts/curation_candidates_probe.py --json
    python3 scripts/curation_candidates_probe.py --days 7 --types docx,pdf,md
    python3 scripts/curation_candidates_probe.py --fail-on-unit-exposure   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；2 = 仅当 `--fail-on-unit-exposure`
且单位域候选出现在纳入集里。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory_layer_probe as mlp  # noqa: E402  —— 复用域注册表解析，不重写

DEFAULT_ROOT = os.path.expanduser('~/Documents')
DEFAULT_REGISTRY = os.path.join(DEFAULT_ROOT, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
DEFAULT_TYPES = ('docx', 'pdf', 'md')
DEFAULT_WINDOWS = (7, 14, 30)
# 默认纳入的 data_class。单位域永远不在其中；家庭域独立管道，默认不纳入。
DEFAULT_INCLUDE = ('public', 'internal')
# 走查时跳过的隐藏目录（.git / .Trash / …）—— 只为提速，不影响域内文件计数口径
SKIP_DIR_PREFIX = ('.',)


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _matches_type(name, types):
    if not types:
        return True
    lowered = name.lower()
    return any(lowered.endswith('.' + t) for t in types)


def scan_domain(domain_dir, windows, types, now_ts):
    """扫一个域目录，返回 (总文件数, {窗口天数: [(mtime, path, size)]})。

    只 stat，不读内容。类型不匹配的文件**也计数**（total_files），
    但不进任何窗口 —— 这样「类型限制砍掉了多少」看得见。
    """
    total = 0
    matched = {w: [] for w in windows}
    cutoffs = {w: now_ts - w * 86400.0 for w in windows}
    for root, dirs, files in os.walk(domain_dir):
        dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIR_PREFIX)]
        for fn in files:
            total += 1
            if not _matches_type(fn, types):
                continue
            try:
                st = os.stat(os.path.join(root, fn))
            except OSError:
                continue
            for w, cutoff in cutoffs.items():
                if st.st_mtime >= cutoff:
                    matched[w].append((st.st_mtime, os.path.join(root, fn), st.st_size))
    return total, matched


def collect(root, registry, windows, types, include):
    rows = []
    try:
        with open(registry, encoding='utf-8') as fh:
            text = fh.read()
    except OSError as exc:
        raise SystemExit(f"读不到域注册表 {registry}: {exc}")

    now_ts = time.time()
    for entry in mlp.parse_domain_registry(text):
        domain_dir = mlp.resolve_domain_dir(registry, entry.get('path'))
        data_class = mlp.classify_domain(entry.get('id'), entry.get('path'))
        row = {
            'id': entry.get('id'),
            'manifest_path': entry.get('path'),
            'dir': domain_dir,
            'data_class': data_class,
            'included': data_class in include,
            'exists': bool(domain_dir) and os.path.isdir(domain_dir),
            'total_files': 0,
            'window_files': {},
        }
        if row['exists']:
            total, matched = scan_domain(domain_dir, windows, types, now_ts)
            row['total_files'] = total
            row['window_files'] = {str(w): len(v) for w, v in matched.items()}
            row['_matched'] = matched
        rows.append(row)
    return rows


def build_report(root, registry, windows, types, include, max_per_domain):
    rows = collect(root, registry, windows, types, include)
    summary = {
        'windows': list(windows),
        'types': list(types),
        'include_data_class': list(include),
        'by_data_class': {},
        'included_by_window': {},
        'excluded_unit_by_window': {},
        'excluded_home_by_window': {},
        # 下面三个「总量」= **最宽窗口**的数字。跨窗口直接相加会把同一个文件
        # 数多次（它同时落在 7 天和 30 天窗口里），那不是候选数，是重复计数。
        'total_candidates_included': 0,
        'excluded_unit_candidates': 0,
        'excluded_home_candidates': 0,
        'unit_exposure': [],
    }
    for row in rows:
        matched = row.pop('_matched', {})
        counts = row.get('window_files', {})
        cls = row.get('data_class')
        per_class = summary['by_data_class'].setdefault(
            cls, {'domains': 0, 'total_files': 0, 'window_files': {}})
        per_class['domains'] += 1
        per_class['total_files'] += row.get('total_files', 0)
        for w in windows:
            key = str(w)
            per_class['window_files'][key] = \
                per_class['window_files'].get(key, 0) + counts.get(key, 0)
            summary['included_by_window'][key] = summary['included_by_window'].get(key, 0)
            summary['excluded_unit_by_window'][key] = \
                summary['excluded_unit_by_window'].get(key, 0)
            summary['excluded_home_by_window'][key] = \
                summary['excluded_home_by_window'].get(key, 0)
            n = counts.get(key, 0)
            if row['included']:
                summary['included_by_window'][key] += n
            elif cls == 'unit-restricted':
                summary['excluded_unit_by_window'][key] += n
                if n:
                    summary['unit_exposure'].append(
                        {'domain': row.get('id'), 'dir': row.get('dir'), 'window_days': w,
                         'candidates': n})
            elif cls == 'home-private':
                summary['excluded_home_by_window'][key] += n

        # 候选清单：按 mtime 倒序，供人工挑选（这才是「落 inbox」的输入形态）
        if max_per_domain and matched:
            biggest = max(windows)
            items = sorted(matched.get(biggest, []), key=lambda t: t[0], reverse=True)
            row['candidates'] = [
                {'path': p, 'mtime': dt.datetime.fromtimestamp(
                    m, dt.timezone.utc).isoformat(timespec='seconds'), 'size': s}
                for m, p, s in items[:max_per_domain]
            ]

    # 「先窄后宽」的依据：各窗口的候选数，配合人工每周裁决量倒推
    widest = str(max(windows))
    summary['widest_window'] = widest
    summary['total_candidates_included'] = summary['included_by_window'].get(widest, 0)
    summary['excluded_unit_candidates'] = summary['excluded_unit_by_window'].get(widest, 0)
    summary['excluded_home_candidates'] = summary['excluded_home_by_window'].get(widest, 0)

    return {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'registry': registry,
        'data_class_taxonomy': 'docs/TASK-PROTOCOL.md §4',
        'domain_source': 'L4-DOMAIN-REGISTRY.yaml（唯一 SSOT）',
        'counting_convention': (
            '本探针的 total_files **跳过 `.` 前缀的隐藏目录**（策展候选口径 —— 隐藏目录'
            '不是策展对象）。`scripts/memory_layer_probe.py` 的 files **含**隐藏目录'
            '（入库体量口径）。同一域两处读数不同是**口径不同**，不是数据打架。'),
        'domains': rows,
        'summary': summary,
    }


def render(report):
    s = report['summary']
    lines = []
    lines.append('知识策展候选集（只读 · 实测）')
    lines.append(f"  根目录 {report['root']}")
    lines.append(f"  类型限制 {','.join(s['types']) or '(不限)'}   纳入 data_class "
                 f"{','.join(s['include_data_class'])}")
    lines.append('  按 mtime 窗口的候选数（纳入集内，已排除单位域与家庭域）：')
    for w in s['windows']:
        lines.append(f"    近 {w:>3} 天 → {s['included_by_window'][str(w)]:>6} 个候选")
    lines.append('  按域：')
    for d in report['domains']:
        if not d.get('exists'):
            lines.append(f"    · {d['id']:<16} 目录不存在")
            continue
        counts = ' '.join(f"{w}d={d['window_files'].get(str(w), 0)}" for w in s['windows'])
        mark = '纳入' if d['included'] else '排除'
        lines.append(f"    · {d['id']:<16} {d['data_class']:<15} {mark} "
                     f"总 {d['total_files']:>7}  {counts}")
    lines.append(f"  最宽窗口（{s['widest_window']} 天）内被排除: 单位域 "
                 f"{s['excluded_unit_candidates']}   家庭域 {s['excluded_home_candidates']}")
    lines.append('  口径: total_files 跳过 `.` 前缀隐藏目录（策展候选口径）；'
                 'W0-6 探针的 files 含隐藏目录（入库体量口径）—— 两者语义不同，不是打架')
    if s['unit_exposure']:
        lines.append('  ⚠ 单位域出现候选（纳入集不该有）：')
        for u in s['unit_exposure']:
            lines.append(f"    · {u['domain']} {u['window_days']}d {u['candidates']} 个")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='知识策展候选集只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT)
    ap.add_argument('--registry', default=None,
                    help='域注册表路径（默认 <root>/@公共/_control/L4-DOMAIN-REGISTRY.yaml）')
    ap.add_argument('--days', default=','.join(str(w) for w in DEFAULT_WINDOWS),
                    help='mtime 窗口（逗号分隔的天数）')
    ap.add_argument('--types', default=','.join(DEFAULT_TYPES),
                    help='类型限制（逗号分隔的扩展名，留空 = 不限）')
    ap.add_argument('--include-data-class', default=','.join(DEFAULT_INCLUDE))
    ap.add_argument('--max-per-domain', type=int, default=0,
                    help='每个域输出多少条候选清单（0 = 不输出）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-unit-exposure', action='store_true')
    args = ap.parse_args(argv)

    root = os.path.abspath(os.path.expanduser(args.root))
    registry = os.path.abspath(os.path.expanduser(args.registry)) if args.registry else \
        os.path.join(root, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
    if not os.path.isdir(root):
        print(f"根目录不存在: {root}", file=sys.stderr)
        return 1

    try:
        windows = tuple(sorted({int(x) for x in args.days.split(',') if x.strip()}))
    except ValueError:
        print(f"--days 解析失败: {args.days!r}", file=sys.stderr)
        return 1
    if not windows:
        print("--days 不能为空", file=sys.stderr)
        return 1

    types = tuple(t.strip().lstrip('.').lower() for t in args.types.split(',') if t.strip())
    include = tuple(c.strip() for c in args.include_data_class.split(',') if c.strip())

    report = build_report(root, registry, windows, types, include, args.max_per_domain)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))

    if args.fail_on_unit_exposure:
        exposure = report['summary']['unit_exposure']
        if exposure:
            for u in exposure:
                print(f"单位域暴露: {u['domain']} 近 {u['window_days']} 天 {u['candidates']} 个候选",
                      file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""把密钥扫描读数映射到登记表条目，产出**可执行的轮换清单**。

用途：扫描器只给「指纹 + 计数」，看不出该找谁换。本脚本把指纹对回登记表的
`id / provider / rotate_url / exposed / present`，回答三个问题：

  1. 哪些密钥在暴露面里被命中（Tier1 = 已登记密钥的明文副本，Tier2 = 未登记的密钥形态）；
  2. 对应的轮换入口在哪（`rotate_url`）；
  3. 哪些条目已标记 `present: false` 但明文副本仍在磁盘上（该删的不该留）。

**只输出指纹与元数据，绝不输出明文。** 登记表本身不含明文，本脚本也不会去读
keychain 里的值。

用法：
    python3 scripts/secret_rotation_checklist.py --scan /tmp/scan.json
    python3 scripts/memory_secret_scan.py --quick --json | python3 scripts/secret_rotation_checklist.py --scan -
    python3 scripts/secret_rotation_checklist.py --scan /tmp/scan.json --json

退出码：0=已生成清单 / 1=用法或输入错误
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

DEFAULT_REGISTRY = os.path.join(os.path.expanduser('~'), 'local-ops/config/secrets/registry.yaml')


def parse_registry(text):
    """极简解析：只取本脚本需要的标量字段，不引入 PyYAML 依赖。

    （登记表解析不依赖 PyYAML 是本仓既有约定 —— PyYAML 只装在 user site-packages，
    换机器就没了，依赖它的闸门在 CI 上永远不可能阻断。）
    """
    entries = []
    current = None
    in_fingerprints = False
    for raw in text.split('\n'):
        line = raw.rstrip()
        if not line.strip():
            continue
        stripped = line.strip()
        if stripped.startswith('- id:'):
            current = {'id': stripped.split(':', 1)[1].strip(), 'fingerprints': []}
            entries.append(current)
            in_fingerprints = False
            continue
        if current is None:
            continue
        # 指纹是 YAML 列表项（`- xxxx`），不是 key: value
        if in_fingerprints and stripped.startswith('- '):
            current['fingerprints'].append(stripped[2:].strip().strip("'\""))
            continue
        match = re.match(r'^([A-Za-z_]+):\s*(.*)$', stripped)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        in_fingerprints = (key == 'fingerprints')
        if in_fingerprints:
            continue
        current[key] = value.strip("'\"")
    return entries


def scan_hits(payload):
    """从扫描器 JSON 里取 {fingerprint: {'tier': n, 'count': n}}。

    **真源面（source=true，如 magpie 现行配置）单独统计**：那里本来就持有现行密钥，
    命中是设计如此，不是「明文副本」—— 扫描器自己也把它们排除在 tier1_total/tier2_total 之外
    （见 scripts/memory_secret_scan.py 的 `if not is_source:`）。
    混进来会把「现行密钥」误报成「需轮换的暴露副本」。
    """
    hits = {}
    source_hits = {}
    for surface in payload.get('surfaces', []):
        target = source_hits if surface.get('source') else hits
        for tier in ('tier1', 'tier2'):
            for fingerprint, count in (surface.get(tier) or {}).items():
                bucket = target.setdefault(fingerprint, {'tier1': 0, 'tier2': 0})
                bucket[tier] += count
    return hits, source_hits


def build(registry_text, payload):
    entries = parse_registry(registry_text)
    hits, source_hits = scan_hits(payload)
    rows = []
    for entry in entries:
        matched = [(fp, hits[fp]) for fp in entry['fingerprints'] if fp in hits]
        rows.append({
            'id': entry.get('id', ''),
            'provider': entry.get('provider', ''),
            'rotate_url': entry.get('rotate_url', ''),
            'exposed': entry.get('exposed', ''),
            'present': entry.get('present', ''),
            'source': entry.get('source', ''),
            'fingerprints': entry['fingerprints'],
            'tier1_hits': sum(h['tier1'] for _, h in matched),
            'tier2_hits': sum(h['tier2'] for _, h in matched),
            'matched': [fp for fp, _ in matched],
        })
    orphan = {fp: v for fp, v in hits.items()
              if not any(fp in entry['fingerprints'] for entry in entries)}
    return rows, orphan, source_hits


def render_markdown(rows, orphan, source_hits):
    hit_rows = [r for r in rows if r['tier1_hits'] or r['tier2_hits']]
    stale = [r for r in rows if r['present'].lower() == 'false']
    source_t1 = sum(b['tier1'] for b in source_hits.values())
    source_t2 = sum(b['tier2'] for b in source_hits.values())
    lines = ['# 密钥暴露面 · 轮换清单', '']
    lines.append(f'- 登记表条目：**{len(rows)}**')
    lines.append(f'- 扫描命中条目的密钥：**{len(hit_rows)}**')
    lines.append(f'- 其中 Tier1（已登记密钥的明文副本）：**{sum(r["tier1_hits"] for r in rows)}** 处')
    lines.append(f'- 其中 Tier2（未登记的密钥形态）：**{sum(r["tier2_hits"] for r in rows)}** 处')
    lines.append(f'- 已标记 `present: false` 但仍在盘上：**{len(stale)}** 条（该删不该留）')
    lines.append(f'- 扫描命中但**不在登记表**的指纹：**{len(orphan)}** 个（Tier2，按形态报告）')
    lines.append(f'- **真源面命中（单列，不算暴露副本）：Tier1 {source_t1} / Tier2 {source_t2} 处**'
                 ' —— 那是工具本来就持有的现行密钥，轮换由 `secretctl` 负责')
    lines.append('')
    lines.append('## 需要轮换的条目')
    lines.append('')
    lines.append('| provider | 轮换入口 | 首次暴露 | Tier1 | Tier2 | 指纹 |')
    lines.append('|---|---|---|---|---|---|')
    for row in sorted(hit_rows, key=lambda r: (-r['tier1_hits'], -r['tier2_hits'])):
        lines.append('| {provider} | {url} | {exposed} | {t1} | {t2} | {fps} |'.format(
            provider=row['provider'] or row['id'],
            url=row['rotate_url'] or '—（登记表无轮换入口，需人工确认）',
            exposed=row['exposed'] or '—',
            t1=row['tier1_hits'],
            t2=row['tier2_hits'],
            fps=', '.join(f'`{fp}`' for fp in row['matched']) or '—',
        ))
    if not hit_rows:
        lines.append('| — | — | — | 0 | 0 | 本次扫描未命中登记表内的密钥 |')
    if stale:
        lines.append('')
        lines.append('## 已轮换但明文副本仍在盘上（`present: false`）')
        lines.append('')
        lines.append('| provider | 暴露面残留 |')
        lines.append('|---|---|')
        for row in stale:
            lines.append(f'| {row["provider"] or row["id"]} | 指纹 {", ".join(row["fingerprints"]) or "—"} |')
    if orphan:
        lines.append('')
        lines.append('## 扫描命中但不在登记表（按形态报告，不点名）')
        lines.append('')
        lines.append('| 指纹 | Tier1 | Tier2 |')
        lines.append('|---|---|---|')
        for fingerprint, bucket in sorted(orphan.items(), key=lambda kv: -kv[1]['tier1']):
            lines.append(f'| `{fingerprint}` | {bucket["tier1"]} | {bucket["tier2"]} |')
    lines.append('')
    lines.append('> 本清单只给指纹与元数据。**明文副本的删除与密钥的轮换都需单独授权**；')
    lines.append('> 轮换须在各自厂商后台操作（`rotate_url` 列已给出入口）。')
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description='把密钥扫描读数映射成可执行的轮换清单')
    parser.add_argument('--scan', required=True, help='扫描器 JSON 输出路径，- 表示从 stdin 读')
    parser.add_argument('--registry', default=DEFAULT_REGISTRY, help='密钥登记表路径')
    parser.add_argument('--json', action='store_true', help='输出 JSON 而不是 Markdown')
    args = parser.parse_args()

    try:
        if args.scan == '-':
            payload = json.load(sys.stdin)
        else:
            with open(args.scan, encoding='utf-8') as handle:
                payload = json.load(handle)
    except (OSError, ValueError) as error:
        sys.stderr.write(f'读取扫描结果失败: {error}\n')
        return 1

    try:
        with open(args.registry, encoding='utf-8') as handle:
            registry_text = handle.read()
    except OSError as error:
        sys.stderr.write(f'读取登记表失败: {error}\n')
        return 1

    rows, orphan, source_hits = build(registry_text, payload)
    if args.json:
        print(json.dumps({'entries': rows, 'orphan_fingerprints': orphan,
                          'source_surface_hits': source_hits},
                         ensure_ascii=False, indent=2))
    else:
        print(render_markdown(rows, orphan, source_hits))
    return 0


if __name__ == '__main__':
    sys.exit(main())

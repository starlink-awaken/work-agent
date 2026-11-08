#!/usr/bin/env python3
"""studio_ledger_anchor_audit.py —— **「台账锚点 vs 实测」** 的对账体检（只读 · §5.178）

⚠⚠⚥⚠▣ **⚠ 这一条补的是既有链条上【缺的那一环】**（⚠ 2026-11-08 实测）——
⚠ 仓里已经有两条对账链，但**它们都对不到「实物」**：
⇒ ⇒ ⚠ **① `ports_ledger_reconcile_audit`** —— 比的是「本仓语义层 × fleet-ops 台账」
⚠   ⇒ ⇒ **两份都是【声明】** ⇒ ⇒ **实物在哪儿都没进这条链**
⇒ ⇒ ⚠ **② `runtime_snapshot_audit`** —— 比的是「快照册 × 实物」⇒ ⇒ **但快照册是手写的**
⚠ ⇒ ⇒ ⚠ **⇒ 本条是第三条链：fleet-ops/本仓的【台账锚点】 × 机器上的【实测事实】**
⚠ ⇒ ⇒ ⚠ **⇒⇒ 它的判定物是「那台机现在到底在跑什么」**（⚠ 由 `studio_facts_collect.py` 采）

⚠⚠⚥⚠▣ **⚠ 两个面分开报（⚠ 不许折成一个数）** ——
| 面 | 台账侧 | 实测侧 | 问的是 |
|---|---|---|---|
| **① 身份面** | 本仓 `config/machine-anchors.json` 的 `io_platform_uuid` | 远端 `ioreg` | **是不是同一台机器** |
| **② 端点面** | fleet-ops `generated/ports.json` 的 `active` 端点 | 远端 `netstat` 监听面 | **台账说在跑的，是不是真在跑** |

⚠⚠⚥⚠▣ **⚠ 四态纪律（⚠ 贯穿全脚本）**——
⚠  - ⚠ **不可达 ≠ 不存在**（⚠ 连不上 ⇒ ⇒ **那一台的全部项都不可判** ⇒ ⇒ **不许折成「它没有这些服务」**）
⚠  - ⚠ **读不到 ≠ 坏了**（⚠ 锚点读不到 ⇒ ⇒ **不可判** ⇒ ⇒ **不许说「台账指错了机器」**）
⚠  - ⚠ **读到 ≠ 生效**（⚠ **端口在听 ≠ 服务能用**（⚠ 还要鉴权）⇒ ⇒ 本体检只判「在不在听」）
⚠  - ⚠ **台账没登记 ≠ 台账腐**（⚠ 实测多出来的端口 ⇒ **信息** ⇒ ⇒ **不判红**）

⚠⚠⚥⚠▣ **⚠ 判级（四档 · ⚠ 与 `ports_ledger_reconcile_audit` 同族）**——
⚠  - ⚠ **红 `red`** —— ⚠ **台账标 `active` 的端点，实测不在听** ⇒ ⇒ **真漂移**
⚠  - ⚠ **黄 `yellow`** —— ⚠ **需人工裁决**（⚠ 物理身份对不上 / 台账登记的地址实测没有）
⚠  - ⚠ **绿 `green`** —— ⚠ **一致**
⚠  - ⚠ **信息 `info`** —— ⚠ **实测有、台账未登记**（⚠ 台账不必穷举 ⇒ ⇒ **不判红**）

⚠⚠⚥ **⚠ 唯一实现不许复制** ——
⚠  - ⚠ **台账定位与读取** ⇒ ⇒ **引 `ports_ledger_reconcile_audit`**（`find_fleet_ops_dir` / `load_ledger`）
⚠  - ⚠ **实测事实采集** ⇒ ⇒ **引 `studio_facts_collect`**（⚠ 那才是 SSH 的唯一出口）

⚠ **退出码惯例（跟仓内所有体检一致）**：**默认恒返回 0**，判定写在 payload 里
⚠ （`verdict` = `aligned` / `drift` / `unjudgeable`）⇒ ⇒ **日读包把它当一条读数收进去**
⚠ ⇒ ⇒ 需要「红了就退」的场景用 **`--strict`**。

⚠ **用法**：
    python3 scripts/studio_ledger_anchor_audit.py            # 人读
    python3 scripts/studio_ledger_anchor_audit.py --json      # 机器读
    python3 scripts/studio_ledger_anchor_audit.py --facts-file /path/to/facts.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

# ⚠⚠⚥ **审计不许往它正在体检的那棵树里写东西**（⚠ `__pycache__` 也是写）
#   ⇒ ⇒ **加载期间临时关掉字节码落盘**（⚠ 同 `suite_denominator_audit` 的那一条）
sys.dont_write_bytecode = True

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import studio_facts_collect as collector  # noqa: E402  —— 实测事实的唯一采集出口
from ports_ledger_reconcile_audit import find_fleet_ops_dir, load_ledger  # noqa: E402

#: ⚠ **本仓的机器身份锚点表**（⚠ 它只回答「是不是同一台机器」，⚠ 不裁决在线状态）
ANCHORS_REL = 'config/machine-anchors.json'

#: ⚠ **默认要比的两台机**（⚠ 与 `studio_facts_collect.DEFAULT_HOSTS` 同源 ⇒ ⇒ **不许各写一份**）
DEFAULT_HOSTS = collector.DEFAULT_HOSTS

# 判级
RED = 'red'          # 真漂移 —— 台账说在跑，实测不在听
YELLOW = 'yellow'    # 需人工裁决 —— 身份对不上 / 台账登记的地址实测没有
GREEN = 'green'      # 一致
INFO = 'info'        # 实测有、台账未登记 —— 不判红

# ⚠ **判定项的状态词表**（⚠ 六态 · ⚠ 不许折）
MATCH = 'MATCH'
MISMATCH = 'MISMATCH'
MISSING = 'MISSING'          # 台账有、实测没有
UNREGISTERED = 'UNREGISTERED'  # 实测有、台账没有
UNJUDGEABLE = 'UNJUDGEABLE'  # 读不到 / 不可达 —— **不可判 ≠ 没有**


def _load_json(path):
    """读 JSON；**读不到就如实说读不到**（⚠ 不猜、不当成空）。"""
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, '读不到 %s: %s' % (path, exc)


def load_anchors(root=ROOT):
    """读本仓的机器身份锚点表 ⇒ ``{anchor_id: anchor}``。"""
    path = Path(root) / ANCHORS_REL
    doc, err = _load_json(path)
    if doc is None:
        return None, err
    anchors = {}
    for anchor in doc.get('anchors') or []:
        anchor_id = anchor.get('anchor_id')
        if anchor_id:
            anchors[anchor_id] = anchor
    return anchors, None


def _anchor_addresses(anchor):
    """⚠ **锚点表里登记的全部地址**（⚠ 主地址 ＋ others ⇒ others 可能是字符串也可能是对象）。"""
    out = []
    endpoints = anchor.get('endpoints') or {}
    primary = endpoints.get('primary')
    if primary:
        out.append(str(primary))
    for other in endpoints.get('others') or []:
        if isinstance(other, dict):
            value = other.get('endpoint')
        else:
            value = other
        if value:
            out.append(str(value))
    return out


def _finding(face, host, key, state, level, detail, **extra):
    """⚠ **一条判定的统一形状**（⚠ 分面报 ⇒ ⇒ 每条都带面 ＋ 键 ＋ 态 ＋ 级别 ＋ 说明）。"""
    row = {'face': face, 'host': host, 'key': key, 'state': state,
           'level': level, 'detail': detail}
    row.update(extra)
    return row


def compare_host(host, anchor, endpoints, facts):
    """⚠ **一台机 × 五个面 ⇒ 判定列表**（⚠ **纯函数** ⇒ ⇒ **不碰网络 ⇒ 好测**）。

    ⚠⚠⚥ **⚠ 不可达 ⇒ 那台机的项一律 `UNJUDGEABLE`** ——
    ⚠   ⇒ ⇒ **不许折成「它没有这些服务」**（⚠ 这是本仓的头号病）
    """
    rows = []
    state = facts.get('state')
    if state != 'READ':
        rows.append(_finding(
            'host', host, 'reachable', UNJUDGEABLE, INFO,
            '⚠ 实测读不到这台机（%s：%s）⇒ ⇒ 它的身份面与端点面**全部不可判**'
            '（⚠ 不可达 ≠ 不存在）' % (state, facts.get('detail') or '无说明'),
            measured_state=state))
        return rows

    identity = facts.get('identity') or {}

    # ── 面 ①：物理身份（IOPlatformUUID）────────────────────────────────
    anchor_uuid = str(((anchor or {}).get('identity') or {}).get('value') or '')
    measured_uuid = str(identity.get('io_platform_uuid') or '')
    if anchor_uuid and measured_uuid:
        if anchor_uuid == measured_uuid:
            rows.append(_finding(
                'identity', host, 'io_platform_uuid', MATCH, GREEN,
                '⚠ 物理身份一致（IOPlatformUUID 相同）⇒ ⇒ 是同一台机器',
                anchor=anchor_uuid, measured=measured_uuid))
        else:
            rows.append(_finding(
                'identity', host, 'io_platform_uuid', MISMATCH, YELLOW,
                '⚠ 物理身份**对不上**（台账登记的 IOPlatformUUID 与实测不同）'
                '⇒ ⇒ 需人工裁决：⚠ 是台账指错了机器，⚠ 还是机器被换了',
                anchor=anchor_uuid, measured=measured_uuid))
    else:
        rows.append(_finding(
            'identity', host, 'io_platform_uuid', UNJUDGEABLE, INFO,
            '⚠ 物理身份读不到（台账侧 %s / 实测侧 %s）⇒ ⇒ **不可判 ≠ 不同**'
            % ('有' if anchor_uuid else '无', '有' if measured_uuid else '无'),
            anchor=anchor_uuid or None, measured=measured_uuid or None))

    # ── 面 ②：名字（hostname）—— ⚠ 单独一个面，⚠ 不与身份面折 ────────
    anchor_hostname = str((anchor or {}).get('hostname') or '')
    measured_hostname = str(identity.get('hostname') or '')
    if anchor_hostname and measured_hostname:
        if anchor_hostname == measured_hostname:
            rows.append(_finding(
                'hostname', host, 'hostname', MATCH, GREEN,
                '⚠ 名字一致（%s）' % measured_hostname,
                anchor=anchor_hostname, measured=measured_hostname))
        else:
            rows.append(_finding(
                'hostname', host, 'hostname', MISMATCH, INFO,
                '⚠ 名字不同（台账 %r vs 实测 %r）⇒ ⇒ **名字可改** ⇒ ⇒ 只作信息；'
                '⚠ 是不是同一台机由【物理身份面】说了算'
                % (anchor_hostname, measured_hostname),
                anchor=anchor_hostname, measured=measured_hostname))
    else:
        rows.append(_finding(
            'hostname', host, 'hostname', UNJUDGEABLE, INFO,
            '⚠ 名字读不到 ⇒ ⇒ 不可判'))

    # ── 面 ③：地址（台账登记的地址 vs 实测地址集）─────────────────────
    measured_addresses = [str(a) for a in (identity.get('addresses') or [])]
    for address in _anchor_addresses(anchor or {}):
        if address in measured_addresses:
            rows.append(_finding(
                'address', host, address, MATCH, GREEN,
                '⚠ 台账登记的地址实测在（%s）' % address,
                address=address))
        else:
            rows.append(_finding(
                'address', host, address, MISSING, YELLOW,
                '⚠ 台账登记的地址实测**没有**（%s）⇒ ⇒ 陈旧登记 ⇒ ⇒ 需人工裁决'
                '（⚠ 不等于「不是同一台机」——⚠ 那由物理身份面判）' % address,
                address=address))
    for address in measured_addresses:
        if address not in _anchor_addresses(anchor or {}):
            rows.append(_finding(
                'address', host, address, UNREGISTERED, INFO,
                '⚠ 实测有这个地址、台账锚点表没登记（%s）⇒ ⇒ 信息 ⇒ 不判红' % address,
                address=address))

    # ── 面 ④：端点（台账说 active 的，实测在不在听）────────────────────
    measured_ports = set()
    for item in facts.get('listening') or []:
        try:
            measured_ports.add(int(item.get('port')))
        except (TypeError, ValueError):
            continue
    ledger_ports = set()
    for endpoint in endpoints or []:
        try:
            port = int(endpoint.get('port'))
        except (TypeError, ValueError):
            continue
        ledger_ports.add(port)
        if str(endpoint.get('status') or '') != 'active':
            rows.append(_finding(
                'endpoint', host, str(port), MATCH, INFO,
                '⚠ 台账把它标成 %r ⇒ ⇒ 此刻不在听**不构成漂移**'
                % endpoint.get('status'), port=port,
                service=endpoint.get('service'), ledger_status=endpoint.get('status')))
            continue
        if port in measured_ports:
            rows.append(_finding(
                'endpoint', host, str(port), MATCH, GREEN,
                '⚠ 台账标 active 的 %s:%s 实测在听（服务 %s）'
                % (host, port, endpoint.get('service') or '?'),
                port=port, service=endpoint.get('service'),
                ledger_status=endpoint.get('status'), ledger_bind=endpoint.get('bind')))
        else:
            rows.append(_finding(
                'endpoint', host, str(port), MISSING, RED,
                '⚠ 台账标 active 的 %s:%s（服务 %s）实测**不在听** ⇒ ⇒ 真漂移'
                '（⚠ 注意：**进程活着 ≠ 端口在**，⚠ 这条只说「端口不在听」）'
                % (host, port, endpoint.get('service') or '?'),
                port=port, service=endpoint.get('service'),
                ledger_status=endpoint.get('status'), ledger_bind=endpoint.get('bind')))

    # ── 面 ⑤：实测有、台账未登记的端口（⚠ 信息 ⇒ 不判红）──────────────
    #   ⚠ **逐台聚成一条**（⚠ 逐端口列会刷屏 ⇒ ⇒ 一台机几十个端口时读不动）
    unregistered = sorted(measured_ports - ledger_ports)
    if unregistered:
        rows.append(_finding(
            'unregistered_port', host, 'ports', UNREGISTERED, INFO,
            '⚠ 实测在听、台账**未登记**的端口（%d 个）：%s ⇒ ⇒ 台账不必穷举 ⇒ ⇒ 不判红'
            % (len(unregistered), ' · '.join(str(p) for p in unregistered)),
            ports=unregistered))
    return rows


def compare(anchors, ledger, facts_payload):
    """⚠ **多台机 × 五个面 ⇒ 全部判定**（⚠ 纯函数）。"""
    rows = []
    hosts = facts_payload.get('hosts') or {}
    endpoints_by_host = {}
    for endpoint in (ledger or {}).get('endpoints') or []:
        endpoints_by_host.setdefault(endpoint.get('host'), []).append(endpoint)
    for host, host_facts in hosts.items():
        anchor = (anchors or {}).get(host)
        rows.extend(compare_host(host, anchor,
                                 endpoints_by_host.get(host) or [],
                                 host_facts or {}))
    return rows


def summarize(rows):
    """⚠ **分面计数**（⚠ 级别 ＋ 状态各一份 ⇒ ⇒ 不许折成一个数）。"""
    levels = {}
    states = {}
    for row in rows:
        levels[row['level']] = levels.get(row['level'], 0) + 1
        states[row['state']] = states.get(row['state'], 0) + 1
    return levels, states


def decide(rows):
    """⚠ **裁决**（⚠ 三态 · ⚠ **红 > 不可判 > 一致** —— ⚠ 不可判不许折成「一致」）。"""
    levels, states = summarize(rows)
    red = levels.get(RED, 0)
    unjudgeable = states.get(UNJUDGEABLE, 0)
    if red:
        return 'drift'
    if unjudgeable:
        return 'unjudgeable'
    return 'aligned'


def main(argv=None):
    parser = argparse.ArgumentParser(description='台账锚点 vs 实测 的对账体检（只读）')
    parser.add_argument('--repo-root', default=str(ROOT))
    parser.add_argument('--fleet-ops-dir', default=None)
    parser.add_argument('--facts-file', default=None,
                        help='⚠ 读一份已采好的实测事实 JSON（⚠ 不给就现场采）')
    parser.add_argument('--host', action='append', dest='hosts', default=None)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--strict', action='store_true',
                        help='⚠ 有红 ⇒ 退出码 1（默认恒返回 0，判定在 payload 里）')
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root)
    anchors, anchor_err = load_anchors(repo_root)
    if anchors is None:
        payload = {'tool': 'studio_ledger_anchor_audit', 'verdict': 'unjudgeable',
                   'error': anchor_err, 'provenance': provenance()}
        print(json.dumps(payload, ensure_ascii=False, indent=2)
              if args.json else '⚠ %s ⇒ 【不可判】' % anchor_err)
        return 1 if args.strict else 0

    fleet_dir = find_fleet_ops_dir(args.fleet_ops_dir)
    if fleet_dir is None:
        payload = {'tool': 'studio_ledger_anchor_audit', 'verdict': 'unjudgeable',
                   'error': '找不到 fleet-ops 台账', 'provenance': provenance()}
        print(json.dumps(payload, ensure_ascii=False, indent=2)
              if args.json else '⚠ 找不到 fleet-ops 台账 ⇒ 【不可判】')
        return 1 if args.strict else 0
    ledger, ledger_err = load_ledger(fleet_dir)
    if ledger is None:
        payload = {'tool': 'studio_ledger_anchor_audit', 'verdict': 'unjudgeable',
                   'error': ledger_err, 'provenance': provenance()}
        print(json.dumps(payload, ensure_ascii=False, indent=2)
              if args.json else '⚠ %s ⇒ 【不可判】' % ledger_err)
        return 1 if args.strict else 0

    # ⚠ **实测事实**：⚠ 给了文件就读文件，⚠ 没给就现场采（⚠ 只读 SSH）
    if args.facts_file:
        facts, facts_err = _load_json(Path(args.facts_file))
        if facts is None:
            payload = {'tool': 'studio_ledger_anchor_audit', 'verdict': 'unjudgeable',
                       'error': facts_err, 'provenance': provenance()}
            print(json.dumps(payload, ensure_ascii=False, indent=2)
                  if args.json else '⚠ %s ⇒ 【不可判】' % facts_err)
            return 1 if args.strict else 0
        facts_source = str(args.facts_file)
    else:
        hosts = tuple(args.hosts) if args.hosts else DEFAULT_HOSTS
        facts = collector.collect(hosts)
        facts_source = 'live'

    rows = compare(anchors, ledger, facts)
    levels, states = summarize(rows)
    verdict = decide(rows)
    payload = {
        'tool': 'studio_ledger_anchor_audit',
        'verdict': verdict,
        'provenance': provenance(),
        'sources': {
            'anchors': str(Path(repo_root) / ANCHORS_REL),
            'ledger_dir': str(fleet_dir),
            'ledger_endpoints': len(ledger.get('endpoints') or []),
            'facts': facts_source,
        },
        'measured': {
            'hosts': sorted((facts.get('hosts') or {}).keys()),
            'states': {h: (v or {}).get('state')
                       for h, v in (facts.get('hosts') or {}).items()},
        },
        'counts': {'levels': levels, 'states': states, 'total': len(rows)},
        'findings': rows,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if (args.strict and levels.get(RED, 0)) else 0

    print('⚙ 台账锚点 vs 实测（只读 · §5.178）')
    print('  锚点表：%s' % payload['sources']['anchors'])
    print('  台账：%s（%d 条端点）' % (fleet_dir, payload['sources']['ledger_endpoints']))
    print('  实测来源：%s' % facts_source)
    for level in (RED, YELLOW, GREEN, INFO):
        rows_here = [r for r in rows if r['level'] == level]
        if not rows_here:
            continue
        icon = {RED: '❌', YELLOW: '⚠', GREEN: '✅', INFO: '·'}[level]
        print('\n[%s] %s（%d）' % (icon, level, len(rows_here)))
        for row in rows_here:
            print('  %-16s %-12s %-18s %s' % (row['host'], row['face'],
                                               row['key'], row['detail']))
    print('\n判定：%s（红 %d / 黄 %d / 绿 %d / 信息 %d · 不可判 %d）'
          % (verdict, levels.get(RED, 0), levels.get(YELLOW, 0), levels.get(GREEN, 0),
             levels.get(INFO, 0), states.get(UNJUDGEABLE, 0)))
    return 1 if (args.strict and levels.get(RED, 0)) else 0


if __name__ == '__main__':
    sys.exit(main())

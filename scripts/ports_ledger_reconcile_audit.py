#!/usr/bin/env python3
"""ports_ledger_reconcile_audit.py —— **端口语义索引 × 端点台账** 的对账体检

⚠⚠⚥ **为什么要它**（2026-11-08 实测出来的病）：
   端口此前散在 5 处（fleet-ops `hosts.toml` / 本仓 `config/ports.json` /
   omlxc `config.toml` 的 `[[backends]]` / `omlx-smart-gateway.py` 的 endpoint pool /
   Clash `fleet.yaml`）⇒ 每次改端口必有一处漏 ⇒ 现场吃到两次：
   ① omlxc 三条后端全指向当时没在跑的智能网关 ⇒ 每分钟刷错误日志；
   ② 本仓 `ports.json` 里 mini:8000 / mini:9222 / mini:18080 / nas:5000 四条
      仍标 `active`，而 2026-11-08 实测【本机无监听】。

⇒ 治理定案：**端点/端口的唯一真源 = fleet-ops `inventory/hosts.toml`**
   （投影 `generated/ports.json`）⇒ 本仓 `config/ports.json` 退成**语义层**
   （域 / 转发 / 同名异服消歧 / 外部注册关系）＋ **指针**。
   ⇒ 漂移**由机器判**：本脚本逐条比对，判红就退。

⚠ **四态纪律**（贯穿全脚本）：
   - 不可达 ≠ 不存在　　- 读不到 ≠ 坏了
   - 读到 ≠ 生效　　　　- 脚本在位 ≠ 起得来
   ⇒ 所以「台账里没有」**不等于**「本表写错了」：
     只有**本表声称 `active` 而台账查无此端点**才判红（真漂移）；
     本表已自标 `inactive` / `unreachable` 的 ⇒ 判绿（已知的历史登记）。

⚠ **本表不必穷举台账**：台账是事实全集，本表是语义子集
   ⇒ 「台账有、本表无」判**信息**（不红），否则每加一个端点都要动本表。

## 用法
    python3 scripts/ports_ledger_reconcile_audit.py              # 人读
    python3 scripts/ports_ledger_reconcile_audit.py --json       # 机器读
    python3 scripts/ports_ledger_reconcile_audit.py --strict     # 有红 ⇒ 退出码 1（给 CI/巡检用）
    python3 scripts/ports_ledger_reconcile_audit.py --fleet-ops-dir /path/to/fleet-ops

⚠⚠⚥ **退出码惯例（跟仓内所有体检一致）**：**默认恒返回 0**，判定写在 payload 里
   （`verdict` = `aligned` / `drift` / `unjudgeable`）⇒ ⇒ **日读包把它当一条读数收进去**，
   **不因为「判红」就变成「跑不起来」**（§5.168 那条：「退出码 0」≠「有读数」，反过来也一样：
   「有话要说」也不该靠退出码说）。
   ⇒ ⇒ 需要「红了就退」的场景（CI / 巡检钩子）用 **`--strict`**。

⚠⚠⚥ **解释器下限 3.9**（MBP 系统 python3 = 3.9）⇒ 只用标准库、**不碰 tomllib**：
   台账事实从 fleet-ops 的 **JSON 投影**（`generated/ports.json` / `generated/nodes.json`）读，
   不直接解析 `hosts.toml` ⇒ 跨仓耦合只落在「JSON 文件」这一层。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

try:
    from _provenance import provenance  # noqa: E402
except Exception:  # pragma: no cover —— 出处面缺失不该让对账器整个死掉
    def provenance(now=None):  # type: ignore
        return {'provenance': 'unavailable'}

PORTS_REL = 'config/ports.json'

#: ⚠ 本表的状态词表（本仓自定义；台账那边是 active/planned/retired，两边**刻意不合并**）
STATUS_ACTIVE = 'active'
STATUS_INACTIVE = 'inactive'
STATUS_UNREACHABLE = 'unreachable'

#: 判定级别
RED = 'red'       # 真漂移 / 真冲突 —— 必须改
YELLOW = 'yellow' # 需人工裁决
GREEN = 'green'   # 一致 / 已知历史
INFO = 'info'     # 台账更全（本表是语义子集）


def _load_json(path):
    """读 JSON；读不到就**如实说读不到**（不猜、不当成空）。"""
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        return {'__error__': '读不到 %s: %s' % (path, exc)}


def find_fleet_ops_dir(explicit=None):
    """找 fleet-ops 仓：显式参数 → 环境变量 → 兄弟目录 → 约定路径。"""
    cands = []
    if explicit:
        cands.append(Path(explicit))
    if os.environ.get('FLEET_OPS_DIR'):
        cands.append(Path(os.environ['FLEET_OPS_DIR']))
    cands.append(ROOT.parent / 'fleet-ops')
    cands.append(Path.home() / 'Project' / 'fleet-ops')
    for c in cands:
        if (c / 'generated' / 'ports.json').is_file():
            return c
    return None


def load_ledger(fleet_dir):
    """读台账的两份 JSON 投影 ⇒ {'endpoints': [...], 'hosts': {id: {...}}}。"""
    ports_doc = _load_json(Path(fleet_dir) / 'generated' / 'ports.json')
    if '__error__' in ports_doc:
        return None, ports_doc['__error__']
    nodes_doc = _load_json(Path(fleet_dir) / 'generated' / 'nodes.json')
    hosts = {}
    if '__error__' not in nodes_doc:
        for node in nodes_doc.get('nodes') or []:
            if isinstance(node, dict) and node.get('id'):
                hosts[node['id']] = node
    else:
        hosts = {}
    return {'endpoints': ports_doc.get('endpoints') or [], 'hosts': hosts}, None


def build_alias_map(hosts):
    """别名 → 机器 id。别名来自**台账自己的机器记录**（不另抄一份）。

    ⚠ 台账的 `generated/nodes.json` 现在带 `aliases`；万一某天没带，
      退回 `ssh_alias` 前缀匹配（mini-ts → mini）⇒ 宁可粗一点，也不另造映射表。
    """
    amap = {}
    for hid, node in hosts.items():
        amap[hid] = hid
        for alias in node.get('aliases') or []:
            amap[str(alias)] = hid
        ssh_alias = node.get('ssh_alias')
        if ssh_alias:
            amap.setdefault(str(ssh_alias), hid)
            head = str(ssh_alias).split('-')[0]
            amap.setdefault(head, hid)
    return amap


def reconcile(ports_doc, ledger, alias_map):
    """逐条比对 ⇒ findings。每条 finding 形状：
    {'level', 'code', 'asset_id', 'host', 'port', 'service', 'detail'}
    """
    findings = []
    entries = ports_doc.get('ports') or []
    endpoints = ledger.get('endpoints') or []

    by_host_port = {}
    for ep in endpoints:
        key = (ep.get('host'), ep.get('port'))
        by_host_port.setdefault(key, []).append(ep)

    covered = set()
    for entry in entries:
        asset = str(entry.get('asset_id') or '')
        port = entry.get('port')
        service = str(entry.get('service') or '')
        status = str(entry.get('status') or '')
        host = alias_map.get(asset)
        base = {'asset_id': asset, 'port': port, 'service': service,
                'status': status, 'workagent_bind': entry.get('bind')}
        if host is None:
            findings.append(dict(base, level=RED, code='host_not_in_ledger',
                                 detail='本表机器 %r 在台账里查不到（台账无此别名）⇒ '
                                        '要么机器没登记，要么本表用了台账不认的名字' % asset))
            continue
        base['host'] = host
        matched = by_host_port.get((host, port)) or []
        if not matched:
            if status == STATUS_ACTIVE:
                findings.append(dict(base, level=RED, code='not_in_ledger',
                                     detail='本表标 active，但台账里 %s 没有 %s 端口的登记 ⇒ 真漂移' % (host, port)))
            else:
                findings.append(dict(base, level=GREEN, code='known_gap',
                                     detail='本表已自标 %s，台账亦无此端点 ⇒ 已知的历史登记（非漂移）' % status))
            continue
        if len(matched) > 1:
            findings.append(dict(base, level=YELLOW, code='ledger_duplicate',
                                 detail='台账里 %s:%s 有 %d 条登记 ⇒ 台账自身需去重' % (
                                     host, port, len(matched))))
        ep = matched[0]
        covered.add((host, port))
        ep_service = str(ep.get('service') or '')
        if ep_service and service and ep_service.lower() != service.lower():
            findings.append(dict(base, level=RED, code='service_conflict',
                                 host=host, detail='同机同端口两处服务名不同：本表 %r vs 台账 %r ⇒ 必须人工裁决'
                                 % (service, ep_service),
                                 ledger_service=ep_service, ledger_bind=ep.get('bind'),
                                 ledger_status=ep.get('status')))
        else:
            findings.append(dict(base, level=GREEN, code='matched',
                                 host=host, detail='台账 %s:%s 服务名一致' % (host, port),
                                 ledger_service=ep_service, ledger_bind=ep.get('bind'),
                                 ledger_status=ep.get('status')))
            wa_bind = str(entry.get('bind') or '')
            lb_bind = str(ep.get('bind') or '')
            if lb_bind and lb_bind not in wa_bind:
                findings.append(dict(base, level=INFO, code='bind_expression_diff',
                                     host=host, detail='bind 表达不同：本表 %r vs 台账 %r（同一端点的不同入口，非冲突）'
                                     % (wa_bind, lb_bind)))

    for ep in endpoints:
        key = (ep.get('host'), ep.get('port'))
        if key in covered:
            continue
        findings.append({'level': INFO, 'code': 'ledger_only', 'host': ep.get('host'),
                         'port': ep.get('port'), 'service': ep.get('service'),
                         'detail': '台账有、本表无 ⇒ 台账是事实全集、本表是语义子集 ⇒ 不判红'})
    return findings


def summarize(findings):
    counts = {}
    for f in findings:
        counts[f['level']] = counts.get(f['level'], 0) + 1
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description='端口语义索引 × fleet-ops 端点台账 对账')
    ap.add_argument('--fleet-ops-dir', default=None, help='fleet-ops 仓根目录')
    ap.add_argument('--repo-root', default=str(ROOT), help='本仓根目录')
    ap.add_argument('--json', action='store_true', help='输出机器可读 JSON')
    ap.add_argument('--quiet', action='store_true', help='只输出退出码')
    ap.add_argument('--strict', action='store_true',
                    help='⚠ 有红 ⇒ 退出码 1 / 不可判 ⇒ 2（默认恒返回 0，判定在 payload 里）')
    args = ap.parse_args(argv)
    strict = bool(args.strict)

    repo_root = Path(args.repo_root)
    ports_doc = _load_json(repo_root / PORTS_REL)
    if '__error__' in ports_doc:
        msg = ports_doc['__error__']
        if args.json:
            print(json.dumps({'verdict': 'unjudgeable', 'error': msg,
                              'provenance': provenance()}, ensure_ascii=False, indent=2))
        else:
            print('❌ %s' % msg)
        return 2 if strict else 0

    fleet_dir = find_fleet_ops_dir(args.fleet_ops_dir)
    if fleet_dir is None:
        msg = ('找不到 fleet-ops 台账（试过 --fleet-ops-dir / $FLEET_OPS_DIR / %s / ~/Project/fleet-ops）'
               % (ROOT.parent / 'fleet-ops'))
        if args.json:
            print(json.dumps({'verdict': 'unjudgeable', 'error': msg,
                              'provenance': provenance()}, ensure_ascii=False, indent=2))
        else:
            print('⚠ %s ⇒ 【不可判】(读不到 ≠ 没漂移)' % msg)
        return 2 if strict else 0

    ledger, err = load_ledger(fleet_dir)
    if ledger is None:
        if args.json:
            print(json.dumps({'verdict': 'unjudgeable', 'error': err,
                              'provenance': provenance()}, ensure_ascii=False, indent=2))
        else:
            print('⚠ %s ⇒ 【不可判】(读不到 ≠ 没漂移)' % err)
        return 2 if strict else 0

    alias_map = build_alias_map(ledger.get('hosts') or {})
    findings = reconcile(ports_doc, ledger, alias_map)
    counts = summarize(findings)
    red = counts.get(RED, 0)

    if args.json:
        out = {
            'verdict': 'drift' if red else 'aligned',
            'counts': counts,
            'ledger': {'dir': str(fleet_dir),
                       'endpoints': len(ledger.get('endpoints') or []),
                       'hosts': len(ledger.get('hosts') or {})},
            'workagent': {'ports': len(ports_doc.get('ports') or []),
                          'pointer': (ports_doc.get('endpoint_ledger') or {}).get('source_of_truth')},
            'findings': findings,
            'provenance': provenance(),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1 if (strict and red) else 0

    if args.quiet:
        return 1 if (strict and red) else 0

    print('⚙ 端口对账：work-agent 语义层 %d 条 × fleet-ops 台账 %d 条'
          % (len(ports_doc.get('ports') or []), len(ledger.get('endpoints') or [])))
    print('  台账：%s' % fleet_dir)
    order = [RED, YELLOW, GREEN, INFO]
    icon = {RED: '❌', YELLOW: '⚠', GREEN: '✅', INFO: '·'}
    for level in order:
        rows = [f for f in findings if f['level'] == level]
        if not rows:
            continue
        print('\n[%s] %s（%d）' % (icon[level], level, len(rows)))
        for f in rows:
            print('  %s:%s %s — %s' % (f.get('host') or f.get('asset_id'), f.get('port'),
                                       f.get('service') or '', f.get('detail')))
    print('\n判定：%s（红 %d / 黄 %d / 绿 %d / 信息 %d）'
          % ('有漂移' if red else '无漂移', counts.get(RED, 0), counts.get(YELLOW, 0),
             counts.get(GREEN, 0), counts.get(INFO, 0)))
    return 1 if (strict and red) else 0


if __name__ == '__main__':
    sys.exit(main())

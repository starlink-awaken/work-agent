#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""决策同步对账审计（非探针定位 · 2026-12-09 体系优化方案 P0/W-S1）。

**为什么立项**（当日实测）：registry/decisions.md 已登记 DEC-20261209-09（16:05 CST），
看板 16:11 刷新后 pending_decisions 仍挂、decision_history 零记录 ⇒ J05 授权悬置 5h+。
本审计把「决策登记 ↔ 看板消解」的漂移变成**例行只读读数**——看板同步合同
（DEC-20261209-12 候选）的双向对账腿，实施不依赖 Genesis 侧改造先行。

| 读数 | 问什么 | 为什么不是「读不到」 |
|---|---|---|
| SYNCED | decisions 已批 + 看板 pending 已消解（history 落档与否单独报） | 三态判定，每 DEC 一行 |
| DRIFTED_PENDING | decisions 已批 + 看板仍挂 pending | 漂移本体 |
| DRIFTED_HISTORY | 看板 history 有 + decisions 无登记 | 反向漂移 |

只读红线：不写任何文件、不 fetch、不联系看板进程、不修改任一侧。
GENESIS_ROOT 可注入（CI 可 hermetic）。退出码：0=全 SYNCED；2=有漂移；
3=GENESIS_ROOT 不可判（不许折成「无漂移」）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import code_identity, provenance  # noqa: E402  —— 读数出处唯一真源

SCHEMA = 'decision-sync-audit/v1'
DEFAULT_GENESIS_ROOT = Path.home() / 'Documents' / '@WorldGenesis' / 'world-genesis-v1.0'
DECISIONS_REL = 'registry/decisions.md'
BOARD_REL = 'genesis-collaboration/status/global-command-board.json'

#: 工程指针行的 ID 模式：| DEC-YYYYMMDD-NN | …（表格式登记）
DEC_ROW_RE = re.compile(r'^\|\s*(DEC-\d{8}-\d+)\s*\|', re.M)


def parse_decisions(text: str):
    """decisions.md 工程指针表 → {DEC ID: (状态列, 事项摘要首 40 字)}。

    行形如 `| DEC-… | 日期 | 状态 | 事项 |`——split 后 cells[0] 是行首
    `|` 前的空串，故 日期=cells[2] 状态=cells[3] 事项=cells[4]。
    """
    out = {}
    for line in text.splitlines():
        m = DEC_ROW_RE.match(line)
        if not m:
            continue
        cells = line.split('|')
        status = cells[3].strip() if len(cells) > 3 else ''
        note = cells[4].strip()[:40] if len(cells) > 4 else ''
        out[m.group(1)] = (status, note)
    return out


def parse_board(board: dict):
    """看板 JSON → (pending_ids, history_ids)。读不到的字段按空集处理（不崩）。"""
    pending = set()
    for p in board.get('pending_decisions') or []:
        pid = p.get('decision_id') or p.get('id')
        if pid:
            pending.add(pid)
    history = set()
    for h in board.get('decision_history') or []:
        hid = h.get('decision_id') or h.get('id')
        if hid:
            history.add(hid)
    return pending, history


def reconcile(decisions: dict, pending: set, history: set):
    """三态判定。返回 (rows, drift_count)。

    判据（与 DEC-20261209-12 候选 §1.2 同步语义）：
    · decisions 已批 + pending 已消解（无论 history 落档）→ SYNCED
    · decisions 已批 + pending 仍挂 → DRIFTED_PENDING
    · history 有 + decisions 无登记 → DRIFTED_HISTORY
    """
    rows, drift = [], 0
    for dec_id, (status, note) in sorted(decisions.items()):
        if dec_id in pending:
            state, drift = 'DRIFTED_PENDING', drift + 1
        else:
            state = 'SYNCED'
        rows.append({
            'dec_id': dec_id, 'decision_status': status[:60],
            'board_pending': dec_id in pending,
            'board_history': dec_id in history,
            'state': state, 'note': note,
        })
    for hid in sorted(history - set(decisions)):
        rows.append({
            'dec_id': hid, 'decision_status': '(看板独有)',
            'board_pending': hid in pending, 'board_history': True,
            'state': 'DRIFTED_HISTORY', 'note': '',
        })
        drift += 1
    return rows, drift


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=(__doc__ or '').splitlines()[0])
    parser.add_argument('--json', action='store_true', help='输出单行 JSON 读数')
    args = parser.parse_args(argv)

    root = Path(os.environ.get('GENESIS_ROOT', str(DEFAULT_GENESIS_ROOT)))
    decisions_path = root / DECISIONS_REL
    board_path = root / BOARD_REL
    if not decisions_path.is_file() or not board_path.is_file():
        print('GENESIS_ROOT_UNDECIDABLE: %s 缺 decisions.md 或看板 JSON ⇒ 不可判'
              % root, file=sys.stderr)
        return 3

    decisions = parse_decisions(
        decisions_path.read_text(encoding='utf-8'))
    board = json.loads(board_path.read_text(encoding='utf-8'))
    pending, history = parse_board(board)
    rows, drift = reconcile(decisions, pending, history)

    reading = {
        'schema': SCHEMA,
        'genesis_root': str(root),
        'board_updated_at_utc': board.get('updated_at_utc'),
        'decisions_total': len(decisions),
        'drift_count': drift,
        'rows': rows,
        'provenance': provenance(),
        'code_identity': code_identity(Path(__file__).resolve().parents[1]),
    }
    if args.json:
        print(json.dumps(reading, ensure_ascii=False, sort_keys=True))
    else:
        print('decision_sync: %s 条 DEC · 漂移 %s 条（看板 %s）'
              % (len(decisions), drift, board.get('updated_at_utc')))
        for r in rows:
            if r['state'] != 'SYNCED':
                print('  DRIFT: %s %s' % (r['dec_id'], r['state']))
    return 2 if drift else 0


if __name__ == '__main__':
    sys.exit(main())

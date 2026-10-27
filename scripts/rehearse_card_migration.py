#!/usr/bin/env python3
"""回灌**预演**（沙箱 · 零副作用）：在 SSOT **副本**上真跑一遍 `cmd_migrate`。

⚠ **这不是探针**：探针只读、不执行被检查的脚本；而本脚本**会执行**回灌器。
   ⇒ 它只在**临时沙箱的副本**上执行，**绝不碰生产 `cards.db`**，
     **不接 CI**（CI 上没有 omostation 源码，也没有那份卡片库）。

## 为什么需要它
§5.34 从**源码**推出「点头之后会发生什么」：导入 392 张 · 不覆盖既有回执 ·
`card_history` 变成 392 行假回执 · `updated_at` 全写成导入时刻（假新鲜）·
6 个 frontmatter 字段没落库。⚠ 那是**推导**，不是**实测**。
本脚本把同样的问题在**副本**上**真跑一遍** ⇒ 你的点头单子从此是**实测过的**。

## 两道守卫（缺一不可）
① **目标守卫** —— 回灌器算出的 `DB_PATH` 必须就是副本路径（**实测，不假设**）。
   ⚠ `DB_PATH = Path(__file__).resolve().parents[4] / "data/cards/cards.db"`
   —— 父目录层级数错一位就会写到别处去（本次开发就踩过一次）。
② **生产守卫** —— 跑完复查生产库：行数 / `card_history` 行数 / `-wal` 字节数必须不变。

## ⚠ 读生产库必须 WAL 感知（本次开发实测踩到）
生产 `cards.db` 是 **WAL 模式**（`PRAGMA journal_mode` = wal）。
`immutable=1` **看不见 `-wal` 里尚未 checkpoint 的行** ⇒
  * 拿它**拷贝**副本 ⇒ 副本会**少行**（拷出来的是撕裂/过期镜像）；
  * 拿它**做守卫②的复查** ⇒ 生产库刚被写、还没 checkpoint 时**守卫会瞎**
    （报「没被动过」）。
⇒ 副本与守卫都走 `mode=ro`（WAL 感知）；只有 `-wal` 确实为空时才退回 `immutable`
  （此时两者等价，且退回可避免生成 `-shm`）。

## 三条口径（写错就会量出假读数）
* **覆盖** = **新导入的行** ∩ 既有行（**不是** `after ∩ before` —— 那恒等于既有行数）
* **假新鲜** = **每张新卡的 `updated_at` 都晚于它自己的 `created_at`**（⇒ `updated_at` 被写成了导入时刻）
  ⚠ **不是「`updated_at` 的不同取值只有 1 个」**（**§5.106 订正**：真实迁移器**逐行**打戳
  ⇒ 392 张必然跨秒 ⇒ **多个取值是常态** ⇒ 旧口径在真实系统上**永远测不出来**）
  ⚠ **也不是** `updated_at == created_at`（`created_at` 取卡自己的 frontmatter，两者本来就多半不同）
* **丢字段** = 那些列**根本不在表里**（**不是**「写了但清空」）

用法：
    python3 scripts/rehearse_card_migration.py
    python3 scripts/rehearse_card_migration.py --json
    python3 scripts/rehearse_card_migration.py --keep-sandbox

退出码：0 = 预演完成；2 = **守卫拦下**（目标不是副本 / 生产库被动过）；1 = 用法或输入错误。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源

DEFAULT_OMO_SRC = Path('~/Workspace/projects/omo/src/omo')
DEFAULT_SSOT_DB = Path('~/Workspace/data/cards/cards.db')
DEFAULT_CARDS_DIR = Path('~/Documents/@驾驶舱/CARDS')

# 环境里这些会让路径跑到别处 ⇒ 预演时**必须清掉**
PROFILE_ENVS = ('OMOSTATION_STATE_ROOT', 'OMOSTATION_ROOT', 'WORKSPACE_ROOT',
                'OMO_EVENT_LEDGER_DB')

# 判定「这些 frontmatter 字段没有落库」时用的列名
FRONTMATTER_FIELDS = ('description', 'author', 'author_alias', 'author_id',
                      'last_reviewed', 'owner')


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def _clean_env():
    env = dict(os.environ)
    for k in PROFILE_ENVS:
        env.pop(k, None)
    return env


def open_ro(db, immutable=False):
    """只读打开。

    ⚠ **`immutable=1` 只能用于「不会被写」的库** —— 对刚被 WAL 写过的库，
    它会读到**旧镜像**（本次开发就踩过两次：明明导入 392 张，读数却显示还是 2 行；
    以及拷贝生产库时**漏掉 `-wal` 里的行**）。
    ⇒ 取「回灌之后」的读数、以及取生产库的读数，**必须**用 `mode=ro`（WAL 感知）。
    ⚠ 只有当 `-wal` 为空/不存在时，`immutable` 才与 WAL 感知等价。
    """
    q = 'file:%s?mode=ro%s' % (db, '&immutable=1' if immutable else '')
    conn = sqlite3.connect(q, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def wal_path(db):
    return Path(str(db) + '-wal')


def source_connect(db):
    """**WAL 感知**的只读连接（能看见 `-wal` 里尚未 checkpoint 的行）。

    ⚠ `mode=ro` 打不开时（目录只读、无法建 `-shm`）才退回 `immutable` ——
      但**只在 `-wal` 确实为空时**才允许退回，否则那是在**读一个过期镜像**
      （宁可报错，也不要给出假读数）。
    """
    conn = open_ro(db)
    try:
        conn.execute('SELECT 1').fetchone()
    except sqlite3.Error:
        conn.close()
        wal = wal_path(db)
        if wal.exists() and wal.stat().st_size:
            raise
        return open_ro(db, immutable=True)
    return conn


def snapshot(db, immutable=False):
    """库状态快照（只读）。"""
    conn = open_ro(db, immutable)
    out = {'cards_rows': 0, 'history_rows': 0, 'ids': [], 'history_notes': [],
           'cards_columns': [], 'rows': []}
    try:
        out['cards_rows'] = conn.execute(
            'SELECT COUNT(*) FROM cards').fetchone()[0]
        out['history_rows'] = conn.execute(
            'SELECT COUNT(*) FROM card_history').fetchone()[0]
        out['ids'] = [r[0] for r in conn.execute('SELECT id FROM cards')]
        out['history_notes'] = [r[0] for r in conn.execute(
            'SELECT note FROM card_history ORDER BY rowid')]
        out['cards_columns'] = [r[1] for r in
                                conn.execute('PRAGMA table_info(cards)')]
        want = [c for c in ('id', 'domain', 'status', 'type', 'created_at',
                            'updated_at', 'summary') if c in out['cards_columns']]
        if want:
            out['rows'] = [dict(r) for r in conn.execute(
                'SELECT %s FROM cards' % ','.join(want))]
    except sqlite3.Error as exc:
        out['error'] = str(exc)
    conn.close()
    return out


def build_sandbox(omo_src, ssot_db):
    """搭沙箱：复刻真实层级 + 复制源码树 + **backup API** 取 DB 副本。

    ⚠ **层级必须复刻**：真实是 `<Workspace>/projects/omo/src/omo/omo_cards.py`
    ⇒ `parents[4]` ＝ `<Workspace>` ⇒ 副本要放在 `<sandbox>/Workspace/data/cards/`。
    ⚠ **取副本必须 WAL 感知** —— 生产库在 WAL 模式，`immutable=1` 会**漏行**。
    """
    root = Path(tempfile.mkdtemp(prefix='mig-rehearsal-'))
    ws = root / 'Workspace'
    pkg = ws / 'projects' / 'omo' / 'src' / 'omo'
    pkg.parent.mkdir(parents=True)
    shutil.copytree(omo_src, pkg)
    db = ws / 'data' / 'cards' / 'cards.db'
    db.parent.mkdir(parents=True)
    # ⚠ 用 backup API 取**一致**的副本（直接 cp 可能拷到撕裂状态，也会漏 -wal 的行）
    src = source_connect(ssot_db)
    dst = sqlite3.connect(str(db))
    src.backup(dst)
    src.close()
    dst.close()
    return root, db, ws


def production_untouched(before, after, wal_bytes):
    """生产库是否**逐项没变**（行数 / `card_history` 行数 / `-wal` 字节数）。

    ⚠ 这是一个**纯函数** ⇒ 能被**单元测试**直接钉住
      （否则「守卫恒为真」「少查一项」这两类变异会逃逸）。
    """
    return (before['cards_rows'] == after['cards_rows']
            and before['history_rows'] == after['history_rows']
            and wal_bytes == 0)


def measure_target_db_path(ws, python):
    """**实测**回灌器算出来的 DB_PATH（不假设、不推导）。"""
    probe = _br.run_compat(
        [python, '-c',
         'import sys;sys.path.insert(0,%r);'
         'from omo.omo_cards import DB_PATH;print(DB_PATH)'
         % str(ws / 'projects' / 'omo' / 'src')],
        capture_output=True, text=True, timeout=120, env=_clean_env())
    out = (probe.stdout or '').strip().split('\n')
    return out[-1].strip() if out and out[-1].strip() else ''


def run_migration(ws, cards_dir, python, timeout):
    """在沙箱里驱动 `cmd_migrate`（与 CLI 走同一条函数）。"""
    driver = ws.parent / 'run.py'
    driver.write_text(
        'import sys\n'
        'sys.path.insert(0, %r)\n'
        'from omo.omo_cards_migrate import cmd_migrate\n'
        'class A:\n'
        '    source = %r\n'
        'sys.exit(cmd_migrate(A()))\n'
        % (str(ws / 'projects' / 'omo' / 'src'), str(cards_dir)),
        encoding='utf-8')
    proc = _br.run_compat([python, str(driver)], env=_clean_env(),
                          capture_output=True, text=True, timeout=timeout)
    return proc


def analyse(before, after):
    """把 before/after 变成**可对账的读数**（三条口径都在注释里写死）。"""
    before_ids = set(before['ids'])
    new_rows = [r for r in after['rows'] if r['id'] not in before_ids]
    overlap = {r['id'] for r in new_rows} & before_ids

    notes = {}
    for n in after['history_notes']:
        notes[n] = notes.get(n, 0) + 1

    ups = sorted({r.get('updated_at') for r in new_rows if r.get('updated_at')})
    cps = sorted({r.get('created_at') for r in new_rows if r.get('created_at')})
    # ⚠⚠⚥ **§5.106（2026-10-26）：stamp 必须取【最大值】，不能取「唯一值」。**
    #   ⚠ **真实迁移器 `omo_cards_migrate.py` 是【逐行】打戳**（`now = _now()` 在循环体内，
    #   ⚠ `_now()` 截断到秒）⇒ ⇒ **导入 392 张必然跨秒 ⇒ `updated_at` 必然有多个取值**。
    #   ⚠ **旧写法 `ups[0] if len(ups) == 1 else None`** ⇒ 一旦跨秒 ⇒ `stamp = None`
    #   ⇒ ⇒ **`older` 恒为 0** ⇒ ⇒ ⚠⚥ **工具把「假新鲜的证据」报成 0**
    #   ⇒ ⇒ ⚠ **那不是「没有假新鲜」，是【没量到】**（读不到 ≠ 0）。
    #   ⇒ ⇒ ✅ **取 max ⇒ 跨秒也能量出「创建时间早于导入时刻」的张数**。
    stamp = ups[-1] if ups else None
    older = sum(1 for r in new_rows
                if stamp and (r.get('created_at') or '') < stamp)

    dom, stat, typ = {}, {}, {}
    for r in new_rows:
        dom[r.get('domain')] = dom.get(r.get('domain'), 0) + 1
        stat[r.get('status')] = stat.get(r.get('status'), 0) + 1
        typ[r.get('type')] = typ.get(r.get('type'), 0) + 1

    absent_cols = [c for c in FRONTMATTER_FIELDS
                   if c not in after['cards_columns']]
    empty_summary = sum(1 for r in new_rows
                        if not (r.get('summary') or '').strip())

    return {
        'imported': after['cards_rows'] - before['cards_rows'],
        'overlap_ids': sorted(overlap),
        'history_added': after['history_rows'] - before['history_rows'],
        'history_notes': notes,
        'updated_at_distinct': len(ups),
        'updated_at_value': stamp,
        'created_at_distinct': len(cps),
        'created_before_import_stamp': older,
        'absent_columns': absent_cols,
        'empty_summary': empty_summary,
        'domains': dict(sorted(dom.items(), key=lambda kv: -kv[1])),
        'statuses': dict(sorted(stat.items(), key=lambda kv: -kv[1])),
        'types': dict(sorted(typ.items(), key=lambda kv: -kv[1])),
    }


def rehearse(omo_src, ssot_db, cards_dir, python=sys.executable,
             timeout=600, keep_sandbox=False):
    """跑一次预演，返回**机读结果**。"""
    out = {'generated_at': _now(), 'verdict': 'UNKNOWN', 'detail': '',
           'omo_src': str(omo_src), 'ssot_db': str(ssot_db),
           'cards_dir': str(cards_dir)}
    root = db = None
    try:
        root, db, ws = build_sandbox(omo_src, ssot_db)
        out['sandbox'] = str(root)
        out['copy_db'] = str(db)

        # ── 守卫①：目标必须是副本 ──
        got = measure_target_db_path(ws, python)
        out['measured_db_path'] = got
        if os.path.realpath(got) != os.path.realpath(str(db)):
            out['verdict'] = 'GUARD_BLOCKED'
            out['detail'] = ('迁移器的 DB_PATH（%s）**不是副本路径**（%s）'
                             '⇒ 拒绝执行' % (got, db))
            return out

        before = snapshot(db)
        prod_before = snapshot(ssot_db)
        out['before'] = {'cards_rows': before['cards_rows'],
                         'history_rows': before['history_rows']}

        proc = run_migration(ws, cards_dir, python, timeout)
        out['returncode'] = proc.returncode
        out['tail'] = (proc.stdout or '').strip().split('\n')[-4:]
        if proc.returncode != 0:
            out['stderr_tail'] = (proc.stderr or '')[-800:]

        after = snapshot(db)
        out['after'] = {'cards_rows': after['cards_rows'],
                        'history_rows': after['history_rows']}
        out['analysis'] = analyse(before, after)

        # ── 守卫②：生产库没被动过（WAL 感知：看得见 -wal 里的行）──
        prod_after = snapshot(ssot_db)
        wal = wal_path(ssot_db)
        wal_bytes = wal.stat().st_size if wal.exists() else 0
        shm = Path(str(ssot_db) + '-shm')
        out['production'] = {
            'cards_rows': [prod_before['cards_rows'], prod_after['cards_rows']],
            'history_rows': [prod_before['history_rows'],
                             prod_after['history_rows']],
            'wal_bytes': wal_bytes,
            'shm_bytes': shm.stat().st_size if shm.exists() else 0,
            'untouched': production_untouched(prod_before, prod_after, wal_bytes),
        }
        if not out['production']['untouched']:
            out['verdict'] = 'GUARD_BLOCKED'
            out['detail'] = '**生产库被动过** ⇒ 预演失败'
            return out

        out['verdict'] = 'REHEARSED'
        a = out['analysis']
        out['detail'] = ('导入 %d 张 · 覆盖既有 %d 张 · card_history +%d 行'
                         '（note：%s）· updated_at 只有 %d 个不同取值'
                         '（%d 张卡的创建时间早于它）'
                         % (a['imported'], len(a['overlap_ids']),
                            a['history_added'],
                            '、'.join('%s×%d' % (k, v)
                                      for k, v in a['history_notes'].items()),
                            a['updated_at_distinct'],
                            a['created_before_import_stamp']))
        return out
    finally:
        if root and not keep_sandbox:
            shutil.rmtree(root, ignore_errors=True)
        elif root:
            out['sandbox'] = str(root)


def render(data):
    s = []
    s.append('回灌预演（沙箱副本 · 未碰生产库）')
    s.append('  判定: **%s** —— %s' % (data['verdict'], data.get('detail', '')))
    if data.get('measured_db_path'):
        s.append('  守卫① 迁移器实测 DB_PATH: %s'
                 % data['measured_db_path'])
    a = data.get('analysis')
    if a:
        s.append('  导入: **%d** 张 · 覆盖既有: **%d** 张'
                 % (a['imported'], len(a['overlap_ids'])))
        s.append('  card_history: +**%d** 行 · note 分布: %s'
                 % (a['history_added'],
                    '、'.join('%s×%d' % (k, v)
                              for k, v in a['history_notes'].items())))
        s.append('  updated_at 不同取值: **%d** 个（%s）· 其中创建时间早于它的卡: **%d** 张'
                 % (a['updated_at_distinct'], a['updated_at_value'],
                    a['created_before_import_stamp']))
        s.append('  没落库的字段（表里没有这些列）: %s'
                 % ('、'.join(a['absent_columns']) or '（无）'))
        s.append('  summary 全空: %d 张 · 域分布: %s'
                 % (a['empty_summary'],
                    '、'.join('%s×%d' % (k, v)
                              for k, v in a['domains'].items())))
        s.append('  status 分布: %s'
                 % '、'.join('%s×%d' % (k, v)
                             for k, v in a['statuses'].items()))
    p = data.get('production')
    if p:
        s.append('  守卫② 生产库 cards %s · card_history %s · -wal %d 字节'
                 % (p['cards_rows'], p['history_rows'], p['wal_bytes']))
    return '\n'.join(s)


def main(argv=None):
    ap = argparse.ArgumentParser(description='回灌预演（沙箱副本，零副作用）')
    ap.add_argument('--omo-src', default=str(DEFAULT_OMO_SRC.expanduser()),
                    help='omostation 的 src/omo 目录（会被复制进沙箱）')
    ap.add_argument('--ssot-db', default=str(DEFAULT_SSOT_DB.expanduser()),
                    help='生产 cards.db（**只读**，脚本只在副本上写）')
    ap.add_argument('--cards-dir', default=str(DEFAULT_CARDS_DIR.expanduser()),
                    help='v1 卡片目录')
    ap.add_argument('--python', default=sys.executable)
    ap.add_argument('--timeout', type=int, default=600)
    ap.add_argument('--keep-sandbox', action='store_true')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)

    omo_src = Path(args.omo_src).expanduser()
    ssot_db = Path(args.ssot_db).expanduser()
    cards_dir = Path(args.cards_dir).expanduser()
    for p, what in ((omo_src, '--omo-src'), (ssot_db, '--ssot-db'),
                    (cards_dir, '--cards-dir')):
        if not p.exists():
            print('!! %s 不存在: %s' % (what, p), file=sys.stderr)
            return 1

    data = rehearse(omo_src, ssot_db, cards_dir, python=args.python,
                    timeout=args.timeout, keep_sandbox=args.keep_sandbox)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    if data['verdict'] == 'GUARD_BLOCKED':
        print('预演被守卫拦下：%s' % data.get('detail', ''), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

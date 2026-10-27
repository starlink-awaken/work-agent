"""卡片记录只读探针的合同测试。

A3 主环已拍板为「以卡片记录为主环（周回顾）」。这个探针回答的是
**主环的燃料到底存不存在**：

  * 可见记录（md）**在不在**、**新不新**
  * 可见记录与 **SSOT 库**是不是**同一批**（分叉 = 孤儿记录）
  * 「读不到」与「真的是 0」必须分开
  * 只读：不写任何文件、不跑 `cards migrate`、**不读卡片正文**（只读 frontmatter）
"""
from __future__ import annotations

import builtins
import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'card_records_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('card_records_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

# ⚠⚠ **这是「外部事实」的字面量，不是探针自己的常量** ——
#   来源：回灌器 `omo_cards_migrate.py:96` 写死的
#   `_record_history(conn, card_id, None, fm.get("status","planned"), "imported from v1")`。
#   ⇒ 夹具**必须钉这个字面量**，不能钉 `PROBE.IMPORT_NOTE`
#   ⇒ 否则探针的常量一改，夹具跟着改，测试仍全绿 ⇒ **等价变异**
#   ⇒ **打不中** ⇒ 推广规则第七十一版：「先分清是变异无效，还是那段代码没人测」。
IMPORT_NOTE_LITERAL = 'imported from v1'

CARD = """---
id: {cid}
type: {ctype}
status: {status}
title: 示例卡片
domain: {domain}
priority: P2
created: 2026-06-05
owner: xiamingxing
---

# 示例卡片

这是**正文**，探针不应该读到它。
"""


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.cards = self.base / 'CARDS'
        self.db = self.base / 'cards.db'
        # 空的调度表 —— 合同测试不许依赖本机真实 crontab
        self.crontab = self.base / 'crontab.txt'
        self.crontab.write_text('# 空表\n', encoding='utf-8')

    def make_card(self, type_dir, cid='X-1', status='identified', domain='meta',
                  body_marker='正文标记', title='示例卡片', fm_type=None):
        """造一张卡片 md。

        `fm_type=None` → 按目录推导（tasks→task）；`fm_type=''` → **不写** type 字段。
        `type_dir='_manual'` 可以造出「目录与 frontmatter type 不一致」的卡。
        """
        if fm_type is None:
            fm_type = type_dir.rstrip('s')
        lines = [f'id: {cid}']
        if fm_type != '':
            lines.append(f'type: {fm_type}')
        lines += [f'status: {status}', f'title: {title}', f'domain: {domain}',
                  'priority: P2', 'created: 2026-06-05', 'owner: xiamingxing']
        text = ('---\n' + '\n'.join(lines) + '\n---\n\n# 示例卡片\n\n'
                '这是**正文**，探针不应该读到它。\n')
        p = self.cards / type_dir / f'{cid}.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def make_db(self, rows=(), history=0):
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            con.execute('CREATE TABLE card_history (id INTEGER PRIMARY KEY, '
                        'card_id TEXT, old_status TEXT, new_status TEXT, '
                        'changed_at TEXT, changed_by TEXT DEFAULT \'cli\', '
                        'note TEXT DEFAULT \'\')')
            for r in rows:
                con.execute('INSERT INTO cards (id, type, status, title, domain, '
                            'priority, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)',
                            r)
            for _ in range(history):
                con.execute('INSERT INTO card_history (card_id) VALUES (?)', ('x',))
            con.commit()
        finally:
            con.close()

    def collect(self, stale_days=30, **kw):
        """跑一次 collect（**不依赖本机真实调度表 / 工作区**）。"""
        kw.setdefault('workspace', str(self.base / 'none'))
        kw.setdefault('crontab_output', '')
        kw.setdefault('agents_dir', str(self.base / 'none'))
        return PROBE.collect(str(self.cards), str(self.db), stale_days, **kw)

    def run_cli(self, extra=(), workspace=None):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--cards-dir', str(self.cards), '--ssot-db', str(self.db),
                '--crontab-file', str(self.crontab),
                '--agents-dir', str(self.base / 'none'),
                # **默认工作区也隔离** —— 合同测试不许读本机真实 `~/Workspace`
                '--workspace', str(workspace if workspace else self.base / 'none')]
        argv += list(extra)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def tree(self):
        out = {}
        for p in sorted(self.base.rglob('*')):
            if p.is_file():
                st = p.stat()
                out[str(p.relative_to(self.base))] = (st.st_size, st.st_mtime_ns)
        return out


class ReceiptChainTests(Fixture):
    """回执链：写 / 存 / 读 / 辨 —— 四处都要通。

    W1 验收线要「一条可机读回执」，载体是 SSOT 的 `card_history` 表。
    **只查「表里 0 行」是不够的** —— 表本来就是 0 行，因为写方绕过了它。
    """

    def make_ws(self, files):
        ws = self.base / 'ws'
        for rel, text in files.items():
            p = ws / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')
        return ws

    def test_writer_that_bypasses_receipt_is_detected(self):
        ws = self.make_ws({'projects/eco/tool.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(len(r['writers']), 1)
        self.assertEqual(r['writers_without_receipt'], 1)
        self.assertFalse(r['writers'][0]['records_receipt'])

    def test_writer_using_record_history_is_not_flagged(self):
        ws = self.make_ws({'projects/omo/c.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))\n'
                           '_record_history(conn, cid, None, "active", "created")\n'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(r['writers_without_receipt'], 0)
        self.assertTrue(r['writers'][0]['records_receipt'])

    def test_writer_inserting_history_directly_is_not_flagged(self):
        ws = self.make_ws({'projects/omo/c.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))\n'
                           'conn.execute("INSERT INTO card_history (card_id) VALUES (?)", (y,))\n'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(r['writers_without_receipt'], 0)

    def test_import_is_not_treated_as_a_call(self):
        """`from x import _record_history` 是导入，不是调用 —— 不能因此认为它记了回执。"""
        ws = self.make_ws({'projects/omo/c.py':
                           'from .omo_cards import _record_history\n'
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))\n'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(r['writers_without_receipt'], 1)

    def test_commented_out_call_is_not_a_call(self):
        """注释掉的 `_record_history(` 不是调用 —— 注释代码不能算「记了回执」。"""
        ws = self.make_ws({'projects/omo/c.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))\n'
                           '# _record_history(conn, cid, None, "active", "created")\n'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(r['writers_without_receipt'], 1)

    def test_test_files_are_not_writers(self):
        """测试里的 INSERT 不算生产写方。"""
        ws = self.make_ws({'projects/omo/tests/test_x.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))',
                           'projects/omo/src/omo/test_thing.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(len(r['writers']), 0)
        self.assertEqual(r['writers_without_receipt'], 0)

    def test_reader_is_found(self):
        ws = self.make_ws({'projects/omo/src/omo/omo_cards.py':
                           'cur.execute("SELECT * FROM card_history WHERE card_id = ?")'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertEqual(len(r['receipt_read_sites']), 1)
        self.assertTrue(r['receipt_read_sites'][0]['effective'])

    def test_audit_reader_is_dead_when_it_cannot_find_the_db(self):
        """审计工具找不到库时，它的回执读数**恒为「读不到」** → 死读方。"""
        ws = self.make_ws({'projects/omo/src/omo/omo_audit_cards.py':
                           'cur.execute("SELECT COUNT(*) FROM card_history")'})
        dead = PROBE.scan_receipt_chain(str(ws), audit_can_find_ssot=False)
        self.assertEqual(dead['dead_readers'], 1)
        alive = PROBE.scan_receipt_chain(str(ws), audit_can_find_ssot=True)
        self.assertEqual(alive['dead_readers'], 0)
        self.assertEqual(len(alive['receipt_read_sites']), 1)

    def test_changed_by_is_detected_when_written(self):
        ws = self.make_ws({'projects/omo/src/omo/omo_cards.py':
                           'conn.execute("INSERT INTO card_history '
                           '(card_id, changed_by) VALUES (?, ?)", (a, b))'})
        r = PROBE.scan_receipt_chain(str(ws))
        self.assertTrue(r['changed_by_written'])

    def test_changed_by_absent_when_not_written(self):
        ws = self.make_ws({'projects/omo/src/omo/omo_cards.py':
                           'conn.execute("INSERT INTO card_history '
                           '(card_id, note) VALUES (?, ?)", (a, b))'})
        r = PROBE.scan_receipt_chain(str(ws))
        # **必须断言是 False 而不是「假值」** —— assertFalse(None) 也会通过，
        # 那样「没扫到」与「确实没写」就分不开了
        self.assertIs(r['changed_by_written'], False)

    def test_unscanned_is_not_a_claim(self):
        """**「读不到」不等于「真的没有」** —— 扫不到源码时不得说「changed_by 没写」。"""
        r = PROBE.scan_receipt_chain(str(self.base / 'nope'))
        self.assertEqual(r['error'], '找不到源码根目录')
        self.assertIsNone(r['changed_by_written'])

    def test_history_columns_come_from_the_ssot(self):
        self.make_db(rows=[('D1', 'debt', 'active', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')], history=1)
        ssot = PROBE.read_ssot(str(self.db))
        self.assertIn('changed_by', ssot['history_columns'])
        self.assertEqual(ssot['history_rows'], 1)

    def test_collect_surfaces_the_receipt_numbers(self):
        ws = self.make_ws({'projects/eco/tool.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))'})
        r = PROBE.collect(str(self.cards), str(self.db), 30, workspace=str(ws))
        self.assertEqual(r['summary']['receipt_writers'], 1)
        self.assertEqual(r['summary']['receipt_writers_without_receipt'], 1)
        self.assertTrue(r['summary']['receipt_chain_broken'])


class ReceiptSplitTests(Fixture):
    """**「回执」不是一个数，是三个**（§5.46）。

    ⚠⚠ **为什么必须拆**：回灌器（`omo_cards_migrate.py:96`）写的是
      **note = `'imported from v1'`** 的**导入行** —— 那是**一次性的迁移痕迹**，
      **不是「一次裁决产生了一条回执」**。
      ⇒ 回灌 392 张卡之后，`card_history` 有 392 行；
        若探针只报「行数 = 392」⇒ 读起来像「**有 392 次裁决回执**」
        ⇒ 而实际是**一次都没有** ⇒ **假绿**。

    ⇒ 这里拆成三个数：**总行数 / 导入行 / 真正的裁决回执**，
      并另给**署了名的**（`changed_by` 非空）——
      **没有署名的回执，证明不了是人裁决的**。

    ⚠⚠⚠ **夹具一律用 `IMPORT_NOTE_LITERAL`（字面量），不许用 `PROBE.IMPORT_NOTE`** ——
      ⚠ **变异 V27 首轮打不中就是这个**：探针的常量一改，**夹具跟着改**
      ⇒ 测试仍全绿 ⇒ **等价变异**（推广规则第七十一版：
      「打不中」有两种含义，**必须先分清是「变异无效」还是「那段代码没人测」**）。
      ⇒ 探针里的常量**编码的是一个外部事实**（回灌器写死的那个字面量）
      ⇒ 夹具必须钉**那个事实**，不是钉探针自己的常量。
    """

    def test_probe_constant_matches_the_external_literal(self):
        """⚠⚠ **探针的常量必须等于回灌器写死的那个字面量** ——
        它编码的是**外部事实**，改了它探针就认不出导入行了 ⇒ **假绿回来**。"""
        self.assertEqual(PROBE.IMPORT_NOTE, IMPORT_NOTE_LITERAL)

    def make_db_with_history(self, history_rows):
        """造一个带 `card_history` 的库（`history_rows` = (note, changed_by) 列表）。"""
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            con.execute('CREATE TABLE card_history (id INTEGER PRIMARY KEY, '
                        'card_id TEXT, old_status TEXT, new_status TEXT, '
                        'changed_at TEXT, changed_by TEXT, note TEXT)')
            for note, changed_by in history_rows:
                con.execute('INSERT INTO card_history '
                            '(card_id, changed_at, changed_by, note) '
                            'VALUES (?,?,?,?)',
                            ('C1', '2026-10-23T00:00:00+00:00', changed_by, note))
            con.commit()
        finally:
            con.close()

    def test_imported_rows_are_not_adjudication_receipts(self):
        """⚠⚠ **导入行不许冒充裁决回执** —— 这是本波修的那条假绿。"""
        self.make_db_with_history([
            (IMPORT_NOTE_LITERAL, 'cli'),
            (IMPORT_NOTE_LITERAL, 'cli'),
            (IMPORT_NOTE_LITERAL, 'cli'),
            ('周回顾裁决', 'xiamingxing'),
            ('周回顾裁决', 'xiamingxing'),
        ])
        ssot = PROBE.read_ssot(str(self.db))
        self.assertEqual(ssot['history_rows'], 5)
        self.assertEqual(ssot['history_rows_imported'], 3)
        self.assertEqual(ssot['history_rows_adjudication'], 2)

    def test_signed_rows_are_counted_separately(self):
        """⚠ **没有署名的回执证明不了是人裁决的** ⇒ 必须单独报。"""
        self.make_db_with_history([
            (IMPORT_NOTE_LITERAL, 'cli'),
            ('裁决', ''),          # 有回执，没署名
            ('裁决', 'xiamingxing'),  # 有回执，有署名
        ])
        ssot = PROBE.read_ssot(str(self.db))
        self.assertEqual(ssot['history_rows_adjudication'], 2)
        self.assertEqual(ssot['history_rows_signed'], 2)  # 导入行也算署了名（cli）
        self.assertEqual(ssot['history_notes'].get('裁决'), 2)

    def test_note_distribution_is_reported(self):
        """⚠ **note 分布要一并报出来** —— 迁移器改了这个常量时，读数会突变。"""
        self.make_db_with_history([
            (IMPORT_NOTE_LITERAL, 'cli'),
            ('别的标记', 'cli'),
            ('别的标记', 'cli'),
        ])
        ssot = PROBE.read_ssot(str(self.db))
        self.assertEqual(ssot['history_notes'].get(IMPORT_NOTE_LITERAL), 1)
        self.assertEqual(ssot['history_notes'].get('别的标记'), 2)

    def test_empty_history_is_zero_not_missing(self):
        """⚠ **表在但 0 行 ⇒ 就是 0**（真读数），与「读不到」区分开。"""
        self.make_db_with_history([])
        ssot = PROBE.read_ssot(str(self.db))
        self.assertEqual(ssot['history_rows'], 0)
        self.assertEqual(ssot['history_rows_imported'], 0)
        self.assertEqual(ssot['history_rows_adjudication'], 0)
        self.assertEqual(ssot['history_rows_signed'], 0)

    def test_missing_table_is_not_zero(self):
        """⚠⚠ **表都没有 ⇒ 不可判**，不是「0 条回执」。

        「读不到 ≠ 0 ≠ 空」—— 少了这一条，
        就会把「表还没建」读成「一次裁决都没有」⇒ **假绿**。
        """
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY)')
            con.commit()
        finally:
            con.close()
        ssot = PROBE.read_ssot(str(self.db))
        self.assertIsNone(ssot['history_rows'])
        self.assertIsNone(ssot['history_rows_imported'])
        self.assertIsNone(ssot['history_rows_adjudication'])
        self.assertIsNone(ssot['history_rows_signed'])

    def test_missing_db_is_not_zero(self):
        ssot = PROBE.read_ssot(str(self.base / 'nope.db'))
        self.assertIsNone(ssot['history_rows_imported'])
        self.assertIsNone(ssot['history_rows_adjudication'])

    def test_collect_surfaces_the_split(self):
        """⚠ **汇总层也要带上这三个数** —— 否则读数到不了人眼前。"""
        self.make_db_with_history([(IMPORT_NOTE_LITERAL, 'cli')])
        r = PROBE.collect(str(self.cards), str(self.db), 30,
                          workspace=str(self.base / 'none'))
        self.assertEqual(r['summary']['receipt_rows'], 1)
        self.assertEqual(r['summary']['receipt_rows_imported'], 1)
        self.assertEqual(r['summary']['receipt_rows_adjudication'], 0)
        self.assertEqual(r['summary']['receipt_rows_signed'], 1)

    def test_render_shows_the_split(self):
        """⚠⚠ **渲染必须把「导入行」和「裁决回执」分开写** ——
        只写「总行数 = 392」⇒ 读者必然理解成「392 次裁决」。"""
        self.make_db_with_history([(IMPORT_NOTE_LITERAL, 'cli'),
                                   ('裁决', 'xiamingxing')])
        r = PROBE.collect(str(self.cards), str(self.db), 30,
                          workspace=str(self.base / 'none'))
        text = PROBE.render(r)
        self.assertIn('导入行', text)
        self.assertIn('裁决回执', text)
        self.assertIn('署了名的', text)

    def test_source_not_found_does_not_lose_the_db_numbers(self):
        """⚠⚠ **源码找不到 ≠ 库读不到** —— 早退不许把库侧读数一起丢掉。

        ⚠ 丢掉就是**假阴性**：明明读到了 1 行，却报「不可判」
        ⇒ 读数比事实更保守 ⇒ **会淹没真问题**（第七十五版）。
        """
        self.make_db_with_history([(IMPORT_NOTE_LITERAL, 'cli')])
        # workspace 指向一个**没有 projects/** 的目录 ⇒ 源码扫描找不到根
        r = PROBE.scan_receipt_chain(str(self.base / 'none'),
                                     PROBE.read_ssot(str(self.db)))
        self.assertEqual(r['error'], '找不到源码根目录')
        self.assertEqual(r['history_rows'], 1)
        self.assertEqual(r['history_rows_imported'], 1)
        self.assertEqual(r['history_rows_adjudication'], 0)


class WalAwarenessTests(Fixture):
    """**只读连接必须 WAL 感知**（§5.46）。

    ⚠⚠ `immutable=1` **看不见 `-wal` 里尚未 checkpoint 的行** ⇒ 读的是**过期镜像**
      ⇒ **假读数**。预演脚本 `scripts/rehearse_card_migration.py` 早就踩过这个坑
      并把规则写进了代码注释 ⇒ **同一个坑在探针里又埋了一次**。
    """

    def test_rows_in_a_non_empty_wal_are_visible(self):
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('PRAGMA journal_mode=WAL')
            con.execute('PRAGMA wal_autocheckpoint=0')
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            con.execute('INSERT INTO cards (id) VALUES (?)', ('W1',))
            con.commit()
            wal = Path(str(self.db) + '-wal')
            self.assertTrue(wal.exists() and wal.stat().st_size,
                            '这个用例需要非空 -wal 才算数')
            ssot = PROBE.read_ssot(str(self.db))
        finally:
            con.close()
        self.assertEqual(ssot['rows'], 1)

    def test_probe_does_not_create_sidecar_files(self):
        """⚠ **只读 ⇒ 不许在库里留下 `-wal`/`-shm`**（探针不许写）。"""
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY)')
            con.commit()
        finally:
            con.close()
        before = sorted(p.name for p in self.base.iterdir())
        PROBE.read_ssot(str(self.db))
        after = sorted(p.name for p in self.base.iterdir())
        self.assertEqual(before, after)


class AdjudicationFuelTests(Fixture):
    """**裁决链的燃料对账** —— 周回顾选的卡，裁决写方看得见几张？

    这是主环最关键的一次对账，因为**两边读的不是同一份卡**：

      · 周回顾批次从 **md 视图**（`CARDS/`）算；
      · 唯一能改卡片状态的入口 `omo_cards update` 读 **SQLite SSOT**；
      · 而 `cmd_update` 查不到 id 就 `Card not found` ⇒ 返回 1。

    ⇒ 两份卡表没有交集时，**裁决这一步现在必然失败** ——
    哪怕裁决链本身、裁决人、回执机制全都齐了。

    四态必须严格分开：**不可判 / 无燃料 / 不可达 / 可达**。
    """

    WRITE_SRC_REL = 'projects/omo/src/omo/omo_cards.py'

    def make_ws(self, parents_n=4, db_parts=('data', 'cards', 'cards.db'),
                reject_unknown=True, rows=(), name='ws'):
        """造一个工作区：写方源码（`DB_PATH` 由 `parents[N]` 推导）＋ SSOT 库。"""
        ws = self.base / name
        src = ws / self.WRITE_SRC_REL
        src.parent.mkdir(parents=True, exist_ok=True)
        parts = ' / '.join('"%s"' % p for p in db_parts)
        body = [
            'from pathlib import Path',
            'DB_PATH = Path(__file__).resolve().parents[%d] / %s' % (parents_n, parts),
            '',
            'def cmd_update(args):',
            '    row = None',
            '    if not row:',
        ]
        if reject_unknown:
            body += ['        print("Card not found: %s" % args.id)', '        return 1']
        body += ['    return 0', '']
        src.write_text('\n'.join(body), encoding='utf-8')

        db_path = src.parent
        for _ in range(parents_n):      # `Path(file).parents[n]` = 文件目录往上 n 级
            db_path = db_path.parent
        db_path = db_path.joinpath(*db_parts)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(db_path))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            for r in rows:
                con.execute('INSERT INTO cards (id, type, status, title, domain, '
                            'priority, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)',
                            r)
            con.commit()
        finally:
            con.close()
        return ws, db_path

    def make_batch(self, ids):
        """造一个周回顾批次（items 里带卡 id）。"""
        return {
            'items': [{'key': cid, 'title': cid, 'status': 'active',
                       'domain': 'meta', 'priority': 'P2',
                       'cards': [{'id': cid, 'path': '/x/%s.md' % cid}]}
                      for cid in ids],
            'work_items': len(ids),
        }

    def test_review_cards_absent_from_ssot_is_unreachable(self):
        """周回顾选的卡不在写方库里 ⇒ **不可达**（裁决必然失败）。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), ssot, self.make_batch(['X-1', 'X-2']))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_UNREACHABLE)
        self.assertEqual(fuel['review_cards'], 2)
        self.assertEqual(fuel['reachable_count'], 0)
        self.assertEqual(fuel['unreachable_count'], 2)
        self.assertEqual(fuel['coverage'], 0.0)
        self.assertIn('一张也看不到', fuel['detail'])
        self.assertIn('REJECT_UNKNOWN', fuel['detail'])

    def test_reachable_cards_are_counted(self):
        """卡在写方库里 ⇒ 可达，覆盖率 1.0。"""
        ws, db_path = self.make_ws(rows=[('X-1', 'task', 'active', 't', 'meta',
                                          'P2', 't', 't')])
        ssot = PROBE.read_ssot(str(db_path))
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), ssot, self.make_batch(['X-1']))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_REACHABLE)
        self.assertEqual(fuel['reachable_count'], 1)
        self.assertEqual(fuel['reachable_ids'], ['X-1'])
        self.assertEqual(fuel['coverage'], 1.0)

    def test_partial_coverage_is_reported(self):
        """部分可达也要报出来 —— 只报「可达/不可达」会丢掉覆盖率。"""
        ws, db_path = self.make_ws(rows=[('X-1', 'task', 'active', 't', 'meta',
                                          'P2', 't', 't')])
        ssot = PROBE.read_ssot(str(db_path))
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), ssot, self.make_batch(['X-1', 'X-2']))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_REACHABLE)
        self.assertEqual(fuel['reachable_count'], 1)
        self.assertEqual(fuel['unreachable_count'], 1)
        self.assertEqual(fuel['coverage'], 0.5)

    def test_missing_write_side_source_is_unresolvable_not_unreachable(self):
        """**写方源码读不到 ⇒ 不可判**，绝不能判成「不可达」（读不到 ≠ 0）。"""
        ws = self.base / 'empty-ws'
        ws.mkdir(parents=True, exist_ok=True)
        ssot = PROBE.read_ssot(str(self.base / 'nope.db'))
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), ssot, self.make_batch(['X-1']))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_UNRESOLVABLE)
        self.assertNotEqual(fuel['verdict'], PROBE.VERDICT_UNREACHABLE)
        self.assertIn('不可判', fuel['detail'])

    def test_unreadable_ssot_is_unresolvable(self):
        """SSOT 读不到 ⇒ **不可判**，不是「写方库里 0 张」。"""
        ws, _db = self.make_ws()
        ssot = PROBE.read_ssot(str(self.base / 'nope.db'))
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), ssot, self.make_batch(['X-1']))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_UNRESOLVABLE)
        self.assertIn('不可判', fuel['detail'])

    def test_empty_review_batch_is_no_fuel_not_unreachable(self):
        """周回顾批次 0 张卡 ⇒ **无燃料**（已知的 0），不是「不可达」。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        fuel = PROBE.collect_adjudication_fuel(str(ws), ssot, self.make_batch([]))
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_NO_FUEL)
        self.assertNotEqual(fuel['verdict'], PROBE.VERDICT_UNREACHABLE)
        self.assertEqual(fuel['review_cards'], 0)

    def test_write_side_db_path_is_derived_from_source(self):
        """写方库路径必须**从源码推导** —— 差一级就全错。"""
        ws, db_path = self.make_ws(parents_n=4)
        w = PROBE.derive_write_side(str(ws))
        self.assertTrue(w['source_present'])
        self.assertEqual(w['root_parents_n'], 4)
        # 运行时用 `Path(__file__).resolve()` —— **解析符号链接**
        # （macOS 上 /var → /private/var），所以两边都要 realpath 才可比。
        self.assertEqual(w['derived_db_path'], os.path.realpath(str(db_path)))
        self.assertTrue(os.path.isabs(w['derived_db_path']))

    def test_parents_n_changes_the_derived_path(self):
        """`ROOT` 的 parents 下标变了，推导结果必须跟着变。"""
        ws4, _db4 = self.make_ws(parents_n=4, name='ws4')
        ws5, _db5 = self.make_ws(parents_n=5, name='ws5')
        self.assertNotEqual(PROBE.derive_write_side(str(ws4))['derived_db_path'],
                            PROBE.derive_write_side(str(ws5))['derived_db_path'])

    def test_write_side_path_follows_the_source_not_a_hardcoded_one(self):
        """**行为验证，不是文本 grep**：把上游源码的库路径改掉，
        探针必须跟着走 —— 写死路径就是「声明与执行脱节」的成因。"""
        ws, db_path = self.make_ws(
            parents_n=3, db_parts=('custom', 'place', 'cards.sqlite3'), name='ws-alt')
        w = PROBE.derive_write_side(str(ws))
        self.assertEqual(w['derived_db_path'], os.path.realpath(str(db_path)))
        self.assertNotIn('cards.db', w['derived_db_path'])

    def test_missing_card_behavior_is_detected_from_source(self):
        """写方对「不在库里的卡」是 REJECT_UNKNOWN —— 判据写在源码里，不执行它。"""
        ws, _db = self.make_ws(reject_unknown=True)
        w = PROBE.derive_write_side(str(ws))
        self.assertEqual(w['missing_card_behavior'], 'REJECT_UNKNOWN')

    def test_missing_card_behavior_absent_when_source_does_not_say_so(self):
        """源码没写那个行为 ⇒ **不知道**，不能默认当成「会拒绝」。"""
        ws, _db = self.make_ws(reject_unknown=False)
        w = PROBE.derive_write_side(str(ws))
        self.assertIsNone(w['missing_card_behavior'])

    def test_write_side_path_is_not_hardcoded_in_the_probe(self):
        """探针里不能**写死**写方库路径。

        判据是**行为**（见 `test_write_side_path_follows_the_source_not_a_hardcoded_one`），
        这里只补一条：探针源码里不得出现「写死成可执行路径」的写法。
        """
        with open(PROBE.__file__, encoding='utf-8') as fh:
            code = fh.read()
        # 只看**可执行行**（去掉注释与文档字符串里的示例）
        code_lines = [ln for ln in code.splitlines()
                      if not ln.strip().startswith('#')]
        joined = '\n'.join(code_lines)
        self.assertNotIn('DEFAULT_WRITE_SIDE_DB', joined)

    def test_review_card_ids_come_from_the_batch_items(self):
        """批次里的卡 id 要**逐张**取出来（一个工作项可能有多张卡）。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        batch = {'items': [{'key': 'k', 'title': 't', 'status': 'active',
                            'domain': 'm', 'priority': 'P2',
                            'cards': [{'id': 'X-1', 'path': '/a'},
                                      {'id': 'X-2', 'path': '/b'}]}]}
        fuel = PROBE.collect_adjudication_fuel(str(ws), ssot, batch)
        self.assertEqual(fuel['review_cards'], 2)
        self.assertEqual(fuel['review_card_ids'], ['X-1', 'X-2'])

    def test_duplicate_card_ids_are_counted_once(self):
        """同一张卡在批次里出现两次只能算一张。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        batch = {'items': [
            {'key': 'a', 'title': 't', 'status': 'active', 'domain': 'm',
             'priority': 'P2', 'cards': [{'id': 'X-1', 'path': '/a'}]},
            {'key': 'b', 'title': 't2', 'status': 'active', 'domain': 'm',
             'priority': 'P2', 'cards': [{'id': 'X-1', 'path': '/a2'}]},
        ]}
        fuel = PROBE.collect_adjudication_fuel(str(ws), ssot, batch)
        self.assertEqual(fuel['review_cards'], 1)

    def test_render_calls_out_the_unreachable_verdict(self):
        """不可达必须在人读的输出里喊出来 —— JSON 里的一个字段没人会看。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        batch = self.make_batch(['X-1'])
        self.make_card('tasks', cid='X-1', status='active')
        data = PROBE.collect(str(self.cards), str(db_path), 30,
                              workspace=str(ws), crontab_output='',
                              agents_dir=str(self.base / 'none'))
        out = PROBE.render(data)
        self.assertIn('UNREACHABLE', out)
        self.assertIn('裁决链燃料对账', out)
        self.assertIn('写方库里 0 张', out)

    def test_json_carries_the_segment(self):
        ws, db_path = self.make_ws(rows=())
        self.make_card('tasks', cid='X-1', status='active')
        data = PROBE.collect(str(self.cards), str(db_path), 30,
                              workspace=str(ws), crontab_output='',
                              agents_dir=str(self.base / 'none'))
        self.assertIn('adjudication_fuel', data)
        self.assertIn('adjudication_verdict', data['summary'])
        self.assertIn(data['summary']['adjudication_verdict'],
                      (PROBE.VERDICT_REACHABLE, PROBE.VERDICT_UNREACHABLE,
                       PROBE.VERDICT_NO_FUEL, PROBE.VERDICT_UNRESOLVABLE))

    def test_segment_leaves_no_write_side_effects(self):
        """只读：这一段不能落任何文件（守不变量 ③）。"""
        ws, db_path = self.make_ws(rows=())
        ssot = PROBE.read_ssot(str(db_path))
        before = self.tree()
        PROBE.collect_adjudication_fuel(str(ws), ssot, self.make_batch(['X-1']))
        self.assertEqual(self.tree(), before, "裁决链燃料对账留下了写副作用")


class BrokenReceiptGateTests(Fixture):
    """回执链断必须能被判红。"""

    def make_ws(self, files):
        ws = self.base / 'ws'
        for rel, text in files.items():
            p = ws / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')
        return ws

    def test_gate_returns_6_when_a_writer_bypasses(self):
        ws = self.make_ws({'projects/eco/tool.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))'})
        rc, _o, err = self.run_cli(['--fail-on-broken-receipt'], workspace=ws)
        self.assertEqual(rc, 6)
        self.assertIn('绕过回执', err)

    def test_gate_returns_0_when_every_writer_records(self):
        ws = self.make_ws({'projects/omo/c.py':
                           'conn.execute("INSERT INTO cards (id) VALUES (?)", (x,))\n'
                           '_record_history(conn, cid, None, "active", "created")\n'})
        rc, _o, _e = self.run_cli(['--fail-on-broken-receipt'], workspace=ws)
        self.assertEqual(rc, 0)

    def test_gate_does_not_fire_when_there_is_no_source_to_scan(self):
        """扫不到源码 = 读不到链 —— **不能**据此说「链断了」。"""
        ws = self.base / 'empty'
        ws.mkdir()
        rc, _o, _e = self.run_cli(['--fail-on-broken-receipt'], workspace=ws)
        self.assertEqual(rc, 0)

    def test_unscanned_chain_is_not_a_claim(self):
        """`collect(workspace=None)` → 没扫 → 不是「链断」。"""
        r = PROBE.collect(str(self.cards), str(self.db), 30, workspace=None)
        self.assertIsNone(r['receipt_chain'])
        self.assertFalse(r['summary']['receipt_chain_broken'])


def _rec(cid, title, status='active', type_dir='tasks', fm_type='task'):
    """一条卡片记录（探针内部结构）。"""
    return {'id': cid, 'title': title, 'status': status, 'dir': type_dir,
            'type': fm_type, 'type_dir': type_dir}


class FrontmatterTests(unittest.TestCase):
    def test_frontmatter_is_parsed(self):
        fm = PROBE.parse_frontmatter(CARD.format(cid='A', ctype='debt',
                                                  status='active', domain='work'))
        self.assertEqual(fm['id'], 'A')
        self.assertEqual(fm['type'], 'debt')
        self.assertEqual(fm['status'], 'active')
        self.assertEqual(fm['domain'], 'work')

    def test_body_is_not_parsed(self):
        fm = PROBE.parse_frontmatter(CARD.format(cid='A', ctype='debt',
                                                  status='active', domain='meta'))
        self.assertNotIn('正文标记', json.dumps(fm, ensure_ascii=False))

    def test_no_frontmatter_returns_empty(self):
        self.assertEqual(PROBE.parse_frontmatter('# 只有正文\n'), {})


class VisibleCardsTests(Fixture):
    def test_cards_are_counted_by_type(self):
        self.make_card('debts', 'D1')
        self.make_card('debts', 'D2')
        self.make_card('tasks', 'T1')
        r = self.collect()
        self.assertEqual(r['summary']['visible_cards'], 3)
        self.assertEqual(r['cards']['by_type']['debts'], 2)
        self.assertEqual(r['cards']['by_type']['tasks'], 1)

    def test_readme_is_not_a_card(self):
        (self.cards / 'debts').mkdir(parents=True)
        (self.cards / 'debts' / 'README.md').write_text('# 说明', encoding='utf-8')
        self.make_card('debts', 'D1')
        r = self.collect()
        self.assertEqual(r['summary']['visible_cards'], 1)

    def test_status_counts_are_reported(self):
        self.make_card('debts', 'D1', status='identified')
        self.make_card('debts', 'D2', status='closed')
        self.make_card('tasks', 'T1', status='in_progress')
        r = self.collect()
        self.assertEqual(r['cards']['status_counts']['identified'], 1)
        self.assertEqual(r['cards']['status_counts']['closed'], 1)
        self.assertEqual(r['cards']['status_counts']['in_progress'], 1)

    def test_missing_cards_dir_is_not_zero_cards(self):
        """目录不存在 ≠「一张卡都没有」。"""
        r = self.collect()
        self.assertFalse(r['cards']['exists'])
        self.assertIsNone(r['summary']['ssot_cards'])

    def test_frontmatter_leak_is_not_a_status(self):
        """frontmatter 残缺（有开头无结尾）时不得从正文里「解析」出 status。"""
        p = self.cards / 'debts' / 'X.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\nid: X\nstatus: leaked\n正文段落\n', encoding='utf-8')
        r = self.collect()
        self.assertEqual(r['cards']['status_counts'].get('leaked'), None)
        self.assertEqual(r['cards']['status_counts'].get('(无 status)'), 1)
        self.assertEqual(r['cards']['ids_missing_frontmatter'], 1)

    def test_duplicate_ids_are_reported(self):
        """卡片 id 不唯一 = 身份不唯一 —— 必须报出来，否则张数会骗人。"""
        self.make_card('debts', 'D1')
        self.make_card('tasks', 'D1')   # 同 id，不同目录
        r = self.collect()
        self.assertEqual(r['summary']['visible_cards'], 2)
        self.assertEqual(r['summary']['unique_ids'], 1)
        self.assertEqual(r['summary']['duplicate_ids'], 1)

    def test_age_is_computed(self):
        p = self.make_card('debts', 'D1')
        ts = time.time() - 40 * 86400
        os.utime(p, (ts, ts))
        r = self.collect(stale_days=30)
        self.assertGreater(r['summary']['cards_age_days'], 39)
        self.assertTrue(r['summary']['cards_stale'])


class ReviewTypeTests(Fixture):
    def test_review_types_are_the_three_card_kinds(self):
        # 口径 B（§5.33 拍板 2026-10-23；落地 2026-10-27）：habits 纳入（周仪式该被检视）
        self.assertEqual(PROBE.REVIEW_TYPES, ('debts', 'tasks', 'deliverys', 'habits'))

    def test_review_total_counts_only_review_types(self):
        self.make_card('debts', 'D1')
        self.make_card('tasks', 'T1')
        self.make_card('deliverys', 'X1')
        self.make_card('ideas', 'I1')
        r = self.collect()
        self.assertEqual(r['summary']['review_cards_total'], 3)


class SsotDivergenceTests(Fixture):
    def test_matching_counts_are_not_divergent(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('D1', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        r = self.collect()
        self.assertFalse(r['summary']['ssot_divergent'])
        self.assertEqual(r['summary']['orphans'], 0)

    def test_orphan_records_are_counted(self):
        """可见 408 张、SSOT 2 行 → 406 张孤儿。"""
        for i in range(3):
            self.make_card('debts', f'D{i}')
        self.make_db(rows=[('D0', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        r = self.collect()
        self.assertTrue(r['summary']['ssot_divergent'])
        self.assertEqual(r['summary']['orphans'], 2)

    def test_missing_db_is_not_a_zero_row_count(self):
        """SSOT 库不存在 ≠「库里 0 行」—— 前者是读不到，后者是真的空。"""
        self.make_card('debts', 'D1')
        r = self.collect()
        self.assertIsNone(r['summary']['ssot_cards'])
        self.assertIsNone(r['summary']['ssot_divergent'])

    def test_empty_db_is_zero_rows(self):
        """库存在但没有行 = 真的是 0（不是读不到）→ 与可见卡不一致 = 分叉。"""
        self.make_card('debts', 'D1')
        self.make_db()
        r = self.collect()
        self.assertEqual(r['summary']['ssot_cards'], 0)
        self.assertTrue(r['summary']['ssot_divergent'])


class SchedulerDetectionTests(Fixture):
    """产出链两侧有没有被调度 —— 只读 crontab/launchd 的文本。"""

    def test_publish_side_is_detected(self):
        s = PROBE.read_schedulers(
            crontab_output='0 4 * * * cd ~/Workspace && python3 bin/cards generate\n',
            agents_dir=str(self.base / 'none'))
        self.assertTrue(s['publish_side'])
        self.assertFalse(s['create_side'])
        self.assertTrue(s['has_scheduler'])

    def test_create_side_is_detected(self):
        s = PROBE.read_schedulers(
            crontab_output='0 4 * * * python3 bin/mof-enforce.py\n',
            agents_dir=str(self.base / 'none'))
        self.assertTrue(s['create_side'])
        self.assertFalse(s['publish_side'])
        self.assertTrue(s['has_scheduler'])

    def test_no_scheduler_is_detected(self):
        s = PROBE.read_schedulers(crontab_output='',
                                  agents_dir=str(self.base / 'none'))
        self.assertFalse(s['has_scheduler'])

    def test_launchd_plist_is_scanned(self):
        agents = self.base / 'agents'
        agents.mkdir(parents=True)
        (agents / 'com.test.cards.plist').write_text(
            '<plist><dict><key>ProgramArguments</key><array>'
            '<string>/usr/bin/python3</string>'
            '<string>/x/bin/cards</string><string>daemon</string>'
            '</array></dict></plist>', encoding='utf-8')
        s = PROBE.read_schedulers(crontab_output='', agents_dir=str(agents))
        self.assertTrue(s['publish_side'])

    def test_probe_never_executes_scheduler_entries(self):
        """`cards generate` 会写 md、`cards migrate` 会写 SSOT —— 探针只能读，不能跑。"""
        src = SCRIPT.read_text(encoding='utf-8')
        # 探针只能读调度表，不能执行任何卡片写操作
        self.assertNotIn('shell=True', src)
        self.assertNotIn('os.system', src)
        self.assertNotIn('os.popen', src)
        # 唯一的外部命令调用必须是只读的 `crontab -l`
        # ⚠⚠⚥ §5.115：⚠ `subprocess.run(timeout=)` 是【POSIX 陷阱形状】⇒ 不许再出现
        self.assertNotIn('subprocess.run', src)
        self.assertEqual(src.count('_br.run_compat'), 1)
        self.assertIn("['crontab', '-l']", src)
        self.assertNotIn("_br.run_compat(['cards'", src)
        self.assertNotIn("_br.run_compat(['python'", src)


class SsotPathConsistencyTests(Fixture):
    """代码声明的 SSOT 路径，与审计工具找的路径，是不是同一个。"""

    def _make_workspace(self, parents_n=4, audit_paths=()):
        ws = self.base / 'ws'
        src = ws / 'projects' / 'omo' / 'src' / 'omo' / 'omo_cards.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            'from pathlib import Path\n'
            f'DB_PATH = Path(__file__).resolve().parents[{parents_n}] / '
            '"data" / "cards" / "cards.db"\n', encoding='utf-8')
        audit = ws / 'projects' / 'omo' / 'src' / 'omo' / 'omo_audit_cards.py'
        audit.write_text('from pathlib import Path\nDEFAULT_DB_PATHS = [\n'
                         + ''.join(f'    Path.home() / {p!r},\n' for p in audit_paths)
                         + ']\n', encoding='utf-8')
        return ws

    def test_declared_ssot_matches_python_parents_semantics(self):
        ws = self._make_workspace(parents_n=4)
        d = PROBE.check_ssot_path_consistency(str(ws))
        expected = str((ws / 'projects' / 'omo' / 'src' / 'omo' / 'omo_cards.py'
                        ).resolve().parents[4] / 'data' / 'cards' / 'cards.db')
        self.assertEqual(d['declared_ssot'], expected)

    def test_audit_cannot_find_ssot_when_paths_differ(self):
        """审计候选路径不含真 SSOT → 审计永远「找不到库」。"""
        ws = self._make_workspace(
            parents_n=4,
            audit_paths=(os.path.join('Documents', '@驾驶舱', 'data', 'cards',
                                      'cards.db'),))
        d = PROBE.check_ssot_path_consistency(str(ws))
        self.assertFalse(d['audit_can_find_ssot'])

    def test_audit_can_find_ssot_when_path_present(self):
        """候选路径里**有**真 SSOT 时，审计可达性必须为真 —— 否则这条检查是恒假的。"""
        home = self.base / 'home'
        src = home / 'projects' / 'omo' / 'src' / 'omo' / 'omo_cards.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        # parents[4] == home  →  DB_PATH = <home>/data/cards/cards.db
        src.write_text('from pathlib import Path\n'
                       'DB_PATH = Path(__file__).resolve().parents[4] / '
                       '"data" / "cards" / "cards.db"\n', encoding='utf-8')
        audit = home / 'projects' / 'omo' / 'src' / 'omo' / 'omo_audit_cards.py'
        audit.write_text('from pathlib import Path\nDEFAULT_DB_PATHS = [\n'
                         '    Path.home() / "data" / "cards" / "cards.db",\n]\n',
                         encoding='utf-8')
        with mock.patch.dict(os.environ, {'HOME': str(home)}):
            d = PROBE.check_ssot_path_consistency(str(home))
        self.assertIsNotNone(d['declared_ssot'])
        self.assertTrue(d['audit_can_find_ssot'])

    def test_missing_source_is_not_a_claim(self):
        d = PROBE.check_ssot_path_consistency(str(self.base / 'nope'))
        self.assertIsNone(d['declared_ssot'])
        self.assertIsNone(d['audit_can_find_ssot'])


class NoSchedulerGateTests(Fixture):
    """产出链无调度必须能被判红（用注入的 crontab 文件，不依赖本机真实调度表）。"""

    def _run(self, extra):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--cards-dir', str(self.cards), '--ssot-db', str(self.db),
                '--agents-dir', str(self.base / 'none')] + list(extra)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_no_scheduler_returns_4(self):
        cf = self.base / 'crontab.txt'
        cf.write_text('# 空表\n', encoding='utf-8')
        rc, _o, err = self._run(['--crontab-file', str(cf), '--fail-on-no-scheduler'])
        self.assertEqual(rc, 4)
        self.assertIn('无调度', err)

    def test_with_scheduler_returns_0(self):
        cf = self.base / 'crontab.txt'
        cf.write_text('0 4 * * * python3 bin/cards daemon\n', encoding='utf-8')
        rc, _o, _e = self._run(['--crontab-file', str(cf), '--fail-on-no-scheduler'])
        self.assertEqual(rc, 0)


class ExitCodeTests(Fixture):
    def test_divergence_returns_2(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('OTHER', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        rc, _o, err = self.run_cli(['--fail-on-ssot-divergence'])
        self.assertEqual(rc, 2)
        self.assertIn('孤儿', err)

    def test_matching_returns_0(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('D1', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        rc, _o, _e = self.run_cli(['--fail-on-ssot-divergence'])
        self.assertEqual(rc, 0)

    def test_stale_returns_3(self):
        p = self.make_card('debts', 'D1')
        ts = time.time() - 60 * 86400
        os.utime(p, (ts, ts))
        rc, _o, err = self.run_cli(['--fail-on-stale'])
        self.assertEqual(rc, 3)

    def test_json_output_is_machine_readable(self):
        self.make_card('debts', 'D1')
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('ssot', data)



# 回灌器源码的**结构替身**（与 `projects/omo/src/omo/omo_cards_migrate.py` 同形）。
# ⚠ 合同测试必须 **hermetic** —— 不能读本机 `~/Workspace`。
#   真实源码的形状由探针在真机上跑的那次实测兜底（§5.34）。
MIGRATE_SRC = '''#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from .omo_cards import _get_db, _now, _record_history


def cmd_migrate(args):
    """Import v1 CARDS/*.md files into SQLite."""
    cards_dir = Path(args.source)
    if not cards_dir.exists():
        print("Source directory not found")
        return 1

    conn = _get_db()
    imported = 0
    skipped = 0

    for md_file in sorted(cards_dir.rglob("*.md")):
        if md_file.name == "README.md":
            continue

        text = md_file.read_text(encoding="utf-8")

        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                frontmatter_text = parts[1]
                body = parts[2].strip()
            else:
                print("malformed frontmatter")
                skipped += 1
                continue
        else:
            print("no frontmatter")
            skipped += 1
            continue

        fm = {}
        for line in frontmatter_text.strip().split("\\n"):
            line = line.strip()
            if ":" in line:
                key, _, val = line.partition(":")
                fm[key.strip()] = val.strip()

        card_id = fm.get("id", "")
        if not card_id:
            print("no id")
            skipped += 1
            continue

        existing = conn.execute("SELECT id FROM cards WHERE id = ?", (card_id,)).fetchone()
        if existing:
            print("already exists")
            skipped += 1
            continue

        now = _now()
        tags = json.dumps([t.strip() for t in fm.get("tags", "").strip("[]").split(",") if t.strip()])
        extra = json.dumps(
            {
                "severity": fm.get("severity", ""),
                "task_type": fm.get("task_type", ""),
            }
            if fm.get("severity") or fm.get("task_type")
            else {}
        )

        conn.execute(
            """INSERT INTO cards (id, type, status, title, domain, priority, summary, content, parent_id, created_at, updated_at, deadline, review_due, tags, extra)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                card_id,
                fm.get("type", "task"),
                fm.get("status", "planned"),
                fm.get("title", md_file.stem),
                fm.get("domain", "meta"),
                fm.get("priority", "P2"),
                fm.get("summary", ""),
                body,
                fm.get("parent") or None,
                fm.get("created", now),
                now,
                fm.get("deadline") or None,
                fm.get("review_due") or None,
                tags,
                extra,
            ),
        )
        _record_history(conn, card_id, None, fm.get("status", "planned"), "imported from v1")
        imported += 1

    conn.commit()
    conn.close()
    print("Imported cards")
    return 0
'''


class MigrationImpactTests(Fixture):
    """§5.34 回灌影响面 —— **点头之前**先把「点头之后会发生什么」算清。

    ⚠ 这一段只回答「回灌会做什么」，**不执行回灌**（写 SSOT 要用户点头）。
    判据全部从**回灌器自己的源码**推导 —— 不写死、不执行。
    """

    def make_ws(self, src=None):
        ws = self.base / 'ws'
        p = ws / 'projects' / 'omo' / 'src' / 'omo' / 'omo_cards_migrate.py'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(MIGRATE_SRC if src is None else src, encoding='utf-8')
        return ws

    def impact(self, ws=None, **kw):
        ws = ws if ws is not None else self.make_ws()
        r = PROBE.collect(str(self.cards), str(self.db), 30, workspace=str(ws),
                          crontab_output='', agents_dir=str(self.base / 'none'),
                          **kw)
        return r['migration_impact']

    # —— ① 会导入几张 ——

    def test_would_import_counts_unique_ids(self):
        self.make_card('debts', 'D1')
        self.make_card('tasks', 'T1')
        out = self.impact()
        self.assertEqual(out['verdict'], 'IMPACT')
        self.assertEqual(out['would_import'], 2)
        self.assertEqual(out['skipped_already_in_ssot'], 0)

    def test_duplicate_id_rows_are_skipped(self):
        """同一 id 的第二张会被 `already exists` 跳过（同一连接里能看见未提交的 INSERT）。"""
        self.make_card('debts', 'D1')
        self.make_card('tasks', 'D1')
        out = self.impact()
        self.assertEqual(out['would_import'], 1)
        self.assertEqual(out['skipped_duplicate_rows'], 1)

    def test_card_without_id_is_skipped(self):
        p = self.cards / 'debts' / 'NOID.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\ntitle: 无 id\n---\n\n正文\n', encoding='utf-8')
        out = self.impact()
        self.assertEqual(out['scan']['no_id'], 1)
        self.assertEqual(out['would_import'], 0)

    def test_readme_is_skipped(self):
        p = self.cards / 'README.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('# 说明\n', encoding='utf-8')
        out = self.impact()
        self.assertEqual(out['scan']['skipped_readme'], 1)
        self.assertEqual(out['would_import'], 0)

    def test_traversal_follows_the_migrator_not_the_type_dirs(self):
        """⚠ **口径必须跟着被检查的代码走** —— 回灌器走 `rglob`，
        而探针自己的 `scan_cards` 走**类型目录** ⇒ 根目录下的 md 只被回灌器看见。"""
        p = self.cards / 'ROOT.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\nid: R1\ntype: task\nstatus: identified\n---\n\n正文\n',
                     encoding='utf-8')
        out = self.impact()
        self.assertEqual(out['scan']['with_id'], 1)
        self.assertEqual(out['would_import'], 1)

    # —— ② 会不会覆盖现有行 ——

    def test_no_overwrite_when_ids_differ(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('DEBT-ENFORCE-X', 'debt', 'identified', 't', 'meta',
                            'P2', '2026-06-05', '2026-06-05')])
        out = self.impact()
        self.assertFalse(out['overwrites_existing'])
        self.assertEqual(out['id_intersection'], [])

    def test_overwrite_is_detected_when_id_matches(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('D1', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        out = self.impact()
        self.assertTrue(out['overwrites_existing'])
        self.assertEqual(out['id_intersection'], ['D1'])
        self.assertEqual(out['skipped_already_in_ssot'], 1)
        self.assertEqual(out['would_import'], 0)
        self.assertIn('WOULD_OVERWRITE', out['flags'])

    def test_conflict_key_is_derived_from_source(self):
        """冲突键从源码的 `SELECT <key> FROM cards WHERE <key> = ?` 推导 —— 不写死。"""
        out = self.impact()
        self.assertEqual(out['behavior']['conflict_key'], 'id')

    # —— ③ 时间戳：假新鲜 ——

    def test_updated_at_is_import_time(self):
        """⚠ **`updated_at` 写成导入时刻** ⇒ 回灌后所有卡看起来都是新的。"""
        out = self.impact()
        self.assertTrue(out['updated_at_all_import_time'])
        self.assertIn('updated_at', out['behavior']['import_time_columns'])
        self.assertIn('STALENESS_MASKED', out['flags'])

    def test_created_at_comes_from_frontmatter(self):
        out = self.impact()
        self.assertIn('created_at', out['behavior']['frontmatter_time_columns'])

    def test_columns_and_values_are_aligned(self):
        out = self.impact()
        self.assertTrue(out['behavior']['columns_values_aligned'])

    # —— ④ 回执：假绿 ——

    def test_history_note_is_derived_and_rows_counted(self):
        out = self.impact()
        self.make_card('debts', 'D1')
        out = self.impact()
        self.assertEqual(out['behavior']['history_note'], 'imported from v1')
        self.assertEqual(out['history_rows_added'], out['would_import'])
        self.assertIn('HISTORY_INUNDATED', out['flags'])

    # —— ⑤ 字段：哪些会丢 ——

    def test_fields_dropped_excludes_keys_the_migrator_reads(self):
        """⚠ 「被丢弃」＝ **回灌器压根没读**这个字段。
        `title` / `tags` 都被读了（默认值不是字符串字面量、或在值元组之外读）
        ⇒ **不能**把它们报成丢弃（第一版就是这么错的）。"""
        self.make_card('debts', 'D1')
        out = self.impact()
        self.assertNotIn('title', out['fields_dropped'])
        self.assertNotIn('tags', out['fields_dropped'])
        self.assertNotIn('status', out['fields_dropped'])
        self.assertIn('owner', out['fields_dropped'])

    def test_fields_read_outside_the_values_tuple_are_not_dropped(self):
        """⚠ `tags` / `severity` / `task_type` 是**在值元组之外**读的
        （`tags` 变量、`extra` 字典）⇒ 只扫元组会把它们误报成丢弃。"""
        p = self.cards / 'debts' / 'TAGGED.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\nid: TG1\ntype: debt\nstatus: identified\n'
                     'tags: [a, b]\nseverity: high\ntask_type: fix\n'
                     '---\n\n正文\n', encoding='utf-8')
        out = self.impact()
        self.assertNotIn('tags', out['fields_dropped'])
        self.assertNotIn('severity', out['fields_dropped'])
        self.assertNotIn('task_type', out['fields_dropped'])

    def test_defaults_come_from_source(self):
        """默认值从源码推导 —— 没有 status 的卡会被写成源码里的默认值。"""
        p = self.cards / 'debts' / 'NOSTATUS.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\nid: NS1\ntype: debt\n---\n\n正文\n', encoding='utf-8')
        out = self.impact()
        self.assertEqual(out['behavior']['defaults'].get('status'), 'planned')
        self.assertEqual(out['post_status_counts'].get('planned'), 1)

    # —— ⑥ 读不到 ≠ 没有 ——

    def test_missing_source_is_unresolvable(self):
        ws = self.base / 'empty-ws'
        ws.mkdir()
        out = self.impact(ws=ws)
        self.assertEqual(out['verdict'], 'UNRESOLVABLE')
        self.assertEqual(out['would_import'], None)

    def test_missing_cards_dir_is_unresolvable(self):
        ws = self.make_ws()
        r = PROBE.collect(str(self.base / 'no-cards'), str(self.db), 30,
                          workspace=str(ws), crontab_output='',
                          agents_dir=str(self.base / 'none'))
        self.assertEqual(r['migration_impact']['verdict'], 'UNRESOLVABLE')

    # —— ⑦ 回灌后裁决可达 ——

    def test_review_batch_reachable_after_migration(self):
        """回灌后，周回顾批次里的卡裁决写方**看得见**了（今天交集是 0）。

        ⚠ **before / after 必须成对** —— 单报「after = 100%」是**恒真**的
        （批次里的卡全是 md 里的卡，md 里的卡全会被导入）⇒ 有信息量的是**对比**。
        """
        self.make_card('tasks', 'T1', status='active')
        out = self.impact()
        self.assertIsNotNone(out['review_batch_reachable_after'])
        self.assertTrue(out['review_batch_reachable_after'])
        self.assertEqual(out['review_batch_visible_before'], 0)
        self.assertEqual(out['review_batch_visible_after'], 1)

    # —— ⑧ 只读 ——

    def test_probe_never_executes_the_migrator(self):
        src = SCRIPT.read_text(encoding='utf-8')
        # ⚠ `subprocess` 不在黑名单里 —— 探针里那**唯一**的外部命令调用是
        #   只读的 `crontab -l`（既有的 ReadOnlyTests 已单独断言它是哪一个）。
        for forbidden in ('os.system', 'os.popen', 'runpy',
                          'import omo_cards_migrate'):
            self.assertNotIn(forbidden, src,
                             f'探针出现了执行回灌的手段: {forbidden}')

    def test_json_carries_the_migration_impact(self):
        self.make_card('debts', 'D1')
        ws = self.make_ws()
        _rc, out, _e = self.run_cli(['--json', '--workspace', str(ws)])
        data = json.loads(out)
        self.assertIn('migration_impact', data)
        self.assertEqual(data['migration_impact']['verdict'], 'IMPACT')
        self.assertIn('migration_would_import', data['summary'])


class ReadOnlyTests(Fixture):
    def test_probe_writes_nothing(self):
        self.make_card('debts', 'D1')
        self.make_db(rows=[('D1', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        before = self.tree()
        self.run_cli(['--json'])
        self.assertEqual(self.tree(), before, '探针留下了写副作用')

    def test_probe_does_not_create_wal_side_files(self):
        """用 immutable=1 只读打开 SQLite —— 不得生成 -wal/-shm 旁文件。"""
        self.make_db(rows=[('D1', 'debt', 'identified', 't', 'meta', 'P2',
                            '2026-06-05', '2026-06-05')])
        self.run_cli(['--json'])
        self.assertFalse((self.base / 'cards.db-wal').exists())
        self.assertFalse((self.base / 'cards.db-shm').exists())

    def test_probe_reads_only_frontmatter_not_body(self):
        """探针只读文件开头 —— 卡片正文（人写内容）不该被整篇读进内存。"""
        big = self.cards / 'debts' / 'D1.md'
        big.parent.mkdir(parents=True, exist_ok=True)
        big.write_text(
            '---\nid: D1\ntype: debt\nstatus: active\n---\n\n' + ('正文' * 200000),
            encoding='utf-8')
        read_bytes = {'n': 0}
        real_open = builtins.open

        class CountingFile:
            def __init__(self, fh):
                self._fh = fh

            def read(self, *a, **kw):
                data = self._fh.read(*a, **kw)
                read_bytes['n'] += len(data)
                return data

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return self._fh.__exit__(*a)

            def __getattr__(self, name):
                return getattr(self._fh, name)

        # ⚠⚠⚥⚠⚥ **§5.85：统计范围必须限定到【卡片目录】** ——
        #   ⚠ **本判据要守的是「不许把卡片正文整篇读进来」**
        #   ⚠ ⇒ ⇒ **它只该数卡片** ⇒ ⇒ ⚠ **不数方案文档**
        #   （⚠ **方案文档是第 14 面的唯一输入** —— §5.85 起每个探针都读它；
        #   ⚠⚠⚥ **而它是本仓自己的文档，不是「卡片正文」** ⇒ ⇒ **不是这条判据的对象**）
        cards_root = str(self.cards)

        def tracking_open(file, *a, **kw):
            fh = real_open(file, *a, **kw)
            if str(file).endswith('.md') and str(file).startswith(cards_root):
                return CountingFile(fh)
            return fh

        builtins.open = tracking_open
        try:
            # ⚠⚠⚥⚠▣ **§5.114：扫卡现在跑在【子进程】里** ⇒ ⇒
            #   ⚠ **父进程的 `open` 补丁看不见它的读** ⇒ ⇒
            #   ⚠ **⇒ 这条判据必须直接打【实现函数】**（⚠ **读行为就在那儿**）
            #   ⚠ **⇒ CLI 那条路另有判据钉住**（见下面那条「必须走有界包装」）
            PROBE.scan_cards_unsafe(str(self.cards))
        finally:
            builtins.open = real_open
        self.assertGreater(read_bytes['n'], 0)
        # 只该读到 frontmatter 那一段（上限 4096），不该把 40 万字正文读进来
        self.assertLess(read_bytes['n'], 8192,
                        f'读入了 {read_bytes["n"]} 字节 —— 正文被整篇读进来了')

    def test_card_scan_goes_through_the_bounded_wrapper(self):
        """⚠⚠⚥⚠▣ **§5.114：扫卡必须走有界包装** ⇒ ⇒
        ⚠ **挂住 ⇒ 报「不可判」，不是崩掉**。

        ⚠ **实测（2026-10-27 · MBP）**：`os.listdir('~/Documents/@驾驶舱/CARDS')`
        ⇒ **抛 `InterruptedError [Errno 4]`** ⇒ ⇒ **探针带 traceback 死掉**。
        """
        import ast
        source = SCRIPT.read_text(encoding='utf-8')
        funcs = {n.name: n for n in ast.walk(ast.parse(source))
                 if isinstance(n, ast.FunctionDef)}
        self.assertIn('scan_cards_unsafe', funcs,
                      '⚠⚠⚥ **实现与包装必须分成两个函数**（⚠ 跑在子进程里的那个）')
        calls = [n for n in ast.walk(funcs['scan_cards'])
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)
                 and n.func.attr == 'call_bounded']
        self.assertEqual(len(calls), 1,
                         '⚠⚠⚥⚠▣ **扫卡必须走 `_br.call_bounded`** —— ⚠ '
                         '**外部读没有边界 ⇒ 探针挂住 ⇒ 那一轮读数全丢**')

    def test_probe_does_not_run_migrate(self):
        """探针绝不能执行 `cards migrate` —— 那会写 SSOT。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('os.system', 'os.popen', 'runpy',
                          'import omo_cards', 'from omo_cards'):
            self.assertNotIn(forbidden, src,
                             f'探针出现了写 SSOT 的手段: {forbidden}')
        # 唯一的外部命令调用必须是只读的 `crontab -l`
        # ⚠⚠⚥ §5.115：⚠ `subprocess.run(timeout=)` 是【POSIX 陷阱形状】⇒ 不许再出现
        self.assertNotIn('subprocess.run', src)
        self.assertEqual(src.count('_br.run_compat'), 1)
        self.assertIn("['crontab', '-l']", src)

    def test_sqlite_is_opened_immutably(self):
        """SQLite 必须以 immutable 只读方式打开 —— 不得生成 -wal/-shm、不得写。

        ⚠⚠⚥ **§5.120：实现搬到了共享模块**（`scripts/_ro_sqlite.py`）
        ⇒ ⇒ **断言必须跟着实现走**（⚠ 判据扫的树必须包含实现所在的那棵树）
        ⇒ ⇒ ⚠ **但「探针确实用的是那份实现」也必须钉住**
        （⚠ 否则探针可以偷偷换回 `mode=ro` 而没人发现）
        """
        shared = (ROOT / 'scripts' / '_ro_sqlite.py').read_text(encoding='utf-8')
        self.assertIn('mode=ro&immutable=1', shared,
                      '⚠ 共享实现里必须有 immutable 只读那一档')
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertIn('import _ro_sqlite', src,
                      '⚠ 探针必须引共享实现（不许自己再写一份）')
        self.assertIn('_ro_sqlite.open_ro_wal_aware', src,
                      '⚠ 探针必须调共享实现')


class NormalizeTitleTests(unittest.TestCase):
    """标题归一化 —— 去编号前缀、去括号补充、去版本号、去标点。"""

    def test_card_prefix_is_stripped(self):
        self.assertEqual(
            PROBE.normalize_title('TASK-2026-07-21-001 家庭紧急联系人协议'),
            '家庭紧急联系人协议')

    def test_debt_reference_prefix_is_stripped(self):
        self.assertEqual(
            PROBE.normalize_title('DEBT-004 家庭紧急联系人协议'),
            '家庭紧急联系人协议')

    def test_parenthetical_is_removed(self):
        self.assertEqual(
            PROBE.normalize_title('家庭紧急联系人协议 v2.0 收口（填电话号码·家庭会议）'),
            '家庭紧急联系人协议收口')

    def test_version_is_removed(self):
        self.assertEqual(PROBE.normalize_title('双架构路线 v3 收口'), '双架构路线收口')

    def test_punctuation_is_removed_but_words_are_kept(self):
        self.assertEqual(
            PROBE.normalize_title('双架构统一并入 Workspace P53 收敛'),
            '双架构统一并入WorkspaceP53收敛')

    def test_empty_title_is_empty(self):
        self.assertEqual(PROBE.normalize_title(''), '')
        self.assertEqual(PROBE.normalize_title(None), '')

    def test_punctuation_only_title_is_empty(self):
        """归一化后为空的标题必须能被识别 —— 否则那张卡会**静默消失**。"""
        self.assertEqual(PROBE.normalize_title('（无）'), '')


class ResolveTypeTests(unittest.TestCase):
    """卡片类型的判定：目录优先，`_manual` 按 frontmatter 回落。"""

    def test_directory_wins_over_frontmatter(self):
        self.assertEqual(PROBE.resolve_type('tasks', 'debt'), 'tasks')

    def test_manual_falls_back_to_frontmatter(self):
        self.assertEqual(PROBE.resolve_type('_manual', 'task'), 'tasks')

    def test_manual_without_frontmatter_type_is_unknown(self):
        self.assertIsNone(PROBE.resolve_type('_manual', ''))

    def test_singular_frontmatter_becomes_directory_name(self):
        self.assertEqual(PROBE.resolve_type('_manual', 'debt'), 'debts')
        self.assertEqual(PROBE.resolve_type('_manual', 'research'), 'researchs')


class LongestCommonSubstringTests(unittest.TestCase):
    def test_identical_strings(self):
        self.assertEqual(PROBE.longest_common_substring('abc', 'abc'), 'abc')

    def test_substring(self):
        self.assertEqual(PROBE.longest_common_substring('xxabcxx', 'abc'), 'abc')

    def test_no_common_substring(self):
        self.assertEqual(PROBE.longest_common_substring('abc', 'xyz'), '')

    def test_empty_input(self):
        self.assertEqual(PROBE.longest_common_substring('', 'abc'), '')
        self.assertEqual(PROBE.longest_common_substring('abc', ''), '')


class GroupWorkItemsTests(unittest.TestCase):
    """两级去重：确定同项（标题全同）＋ 疑似同项（公共子串）。"""

    def test_identical_titles_merge_into_one_item(self):
        cards = [_rec('A', '同一件事'), _rec('B', '同一件事')]
        items, suspected, groups = PROBE.group_work_items(cards)
        self.assertEqual(len(items), 1)
        self.assertEqual(len(items[0]['cards']), 2)
        self.assertEqual(suspected, [])
        self.assertEqual(groups, [])

    def test_suspected_pair_is_reported_not_merged(self):
        cards = [_rec('A', '家庭紧急联系人协议草案重写'),
                 _rec('B', '家庭紧急联系人协议收口')]
        items, suspected, groups = PROBE.group_work_items(cards)
        self.assertEqual(len(items), 2, '疑似同项**不得**自动合并')
        self.assertEqual(len(suspected), 1)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]['members']), 2)

    def test_numeric_common_substring_is_not_a_duplicate(self):
        """公共子串是纯数字 → 多半是日期，不是「同一件事」的证据。"""
        cards = [_rec('A', '20260605 复盘'), _rec('B', '20260606 复盘')]
        items, suspected, groups = PROBE.group_work_items(cards)
        self.assertEqual(len(suspected), 0)
        self.assertEqual(groups, [])

    def test_min_chars_threshold_is_respected(self):
        cards = [_rec('A', '家庭紧急联系人协议收口'), _rec('B', '紧急联系人协议草案重写')]
        _, loose, _ = PROBE.group_work_items(cards, min_chars=6)
        _, tight, _ = PROBE.group_work_items(cards, min_chars=20)
        self.assertEqual(len(loose), 1)
        self.assertEqual(len(tight), 0)

    def test_min_coverage_threshold_is_respected(self):
        cards = [_rec('A', '家庭紧急联系人协议收口'), _rec('B', '紧急联系人协议草案重写')]
        _, loose, _ = PROBE.group_work_items(cards, min_coverage=0.5)
        _, tight, _ = PROBE.group_work_items(cards, min_coverage=0.99)
        self.assertEqual(len(loose), 1)
        self.assertEqual(len(tight), 0)

    def test_coverage_boundary_is_inclusive(self):
        """覆盖率**恰好等于**阈值时必须算命中。

        公共子串 6 字、较短标题 12 字 ⇒ 覆盖率恰好 0.5。
        边界写成严格大于 = 整整一批卡在门槛外被判成两件事。
        """
        cards = [_rec('A', 'xxxxxx' + 'yyyyyy'), _rec('B', 'xxxxxx' + 'zzzzzzzzzz')]
        _, suspected, _ = PROBE.group_work_items(
            cards, min_chars=6, min_coverage=0.5)
        self.assertEqual(len(suspected), 1, '覆盖率边界必须是闭区间')

    def test_min_chars_boundary_is_inclusive(self):
        """公共子串长度**恰好等于**阈值时必须算命中（同上，闭区间）。"""
        cards = [_rec('A', 'xxxxxx' + 'yyyyyy'), _rec('B', 'xxxxxx' + 'zzzzzzzzzz')]
        _, suspected, _ = PROBE.group_work_items(
            cards, min_chars=6, min_coverage=0.5)
        self.assertEqual(len(suspected), 1, '公共子串长度边界必须是闭区间')

    def test_groups_are_transitive(self):
        """a~b、b~c ⇒ 三个标题属同一组。"""
        cards = [_rec('A', '家庭紧急联系人协议草案重写'),
                 _rec('B', '家庭紧急联系人协议收口'),
                 _rec('C', '紧急联系人协议收尾')]
        items, suspected, groups = PROBE.group_work_items(cards)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]['members']), 3)
        self.assertEqual(len(suspected), 3)

    def test_titleless_cards_are_dropped_from_items(self):
        cards = [_rec('A', ''), _rec('B', '有标题')]
        items, _suspected, _groups = PROBE.group_work_items(cards)
        self.assertEqual(len(items), 1)


class ReviewBatchTests(unittest.TestCase):
    """周回顾批次：三道滤网 + 两级去重，每道剔除量都要看得见。"""

    def test_status_filter_selects_the_batch(self):
        recs = [_rec('A', '甲事'), _rec('B', '乙事', status='closed')]
        b = PROBE.build_review_batch(recs, review_statuses=('active',))
        self.assertEqual(b['cards_in_status'], 1)
        self.assertEqual(b['work_items'], 1)

    def test_auto_enforcement_cards_are_filtered(self):
        recs = [_rec('DEBT-ENFORCE-2026-08-22-Idea', '违规债'), _rec('T1', '真事')]
        b = PROBE.build_review_batch(recs)
        self.assertEqual(b['auto_enforcement_cards'], 1)
        self.assertEqual(b['cards_after_enforcement_filter'], 1)
        self.assertEqual(b['work_items'], 1)

    def test_type_scope_uses_resolved_type(self):
        """`_manual` 的手工卡按 frontmatter 回落 —— 只按目录过滤会丢它。"""
        recs = [{'id': 'CARD-1', 'title': '手工留档的事', 'status': 'active',
                 'dir': '_manual', 'type': 'task', 'type_dir': 'tasks'}]
        b = PROBE.build_review_batch(recs, review_types=('debts', 'tasks', 'deliverys'))
        self.assertEqual(b['cards_in_scope'], 1)
        self.assertEqual(b['excluded_by_type'], {})

    def test_type_scope_excludes_other_types(self):
        recs = [_rec('I1', '一个念头', type_dir='ideas', fm_type='idea')]
        b = PROBE.build_review_batch(recs)
        self.assertEqual(b['cards_in_scope'], 0)
        self.assertEqual(b['excluded_by_type'], {'ideas': 1})
        self.assertEqual(b['work_items'], 0)

    def test_cards_in_status_is_counted_before_the_type_scope(self):
        """「状态集合内」是**类型滤网之前**的数 —— 拿滤网后的数冒充就是少报。"""
        recs = [_rec('T1', '一件真事'),
                _rec('I1', '一个念头', type_dir='ideas', fm_type='idea')]
        b = PROBE.build_review_batch(recs)
        self.assertEqual(b['cards_in_status'], 2)
        self.assertEqual(b['cards_in_scope'], 1)

    def test_unscoped_batch_keeps_every_type(self):
        recs = [_rec('I1', '一个念头', type_dir='ideas', fm_type='idea'),
                _rec('T1', '一件真事')]
        b = PROBE.build_review_batch(recs, review_types=None)
        self.assertEqual(b['cards_in_scope'], 2)
        self.assertEqual(b['excluded_by_type'], {})

    def test_work_items_if_merged_counts_titles_not_cards(self):
        """一个工作项本来就可能有多张卡 —— 合并计数必须按**标题条目**减。"""
        recs = [_rec('A1', '家庭紧急联系人协议草案重写'),
                _rec('A2', '家庭紧急联系人协议草案重写'),
                _rec('B1', '家庭紧急联系人协议收口')]
        b = PROBE.build_review_batch(recs)
        self.assertEqual(b['work_items'], 2)
        self.assertEqual(len(b['suspected_groups']), 1)
        self.assertEqual(b['work_items_if_merged'], 1)

    def test_titleless_cards_are_counted_not_silently_dropped(self):
        recs = [_rec('A', ''), _rec('B', '有标题')]
        b = PROBE.build_review_batch(recs)
        self.assertEqual(b['cards_without_title'], 1)
        self.assertEqual(b['work_items'], 1)


class TypeResolutionTests(Fixture):
    """类型判定在真实文件上的表现。"""

    def test_manual_card_is_counted_in_its_frontmatter_type(self):
        self.make_card('_manual', 'CARD-001', status='active',
                       title='手工留档的事', fm_type='task')
        r = self.collect()
        self.assertEqual(r['summary']['review_cards_in_scope'], 1)
        self.assertEqual(r['cards']['type_conflicts'], 1)
        self.assertEqual(r['cards']['by_type_resolved']['tasks'], 1)

    def test_card_without_type_field_is_reported(self):
        self.make_card('debts', 'D1', status='active', title='没写类型的卡',
                       fm_type='')
        r = self.collect()
        self.assertEqual(r['cards']['records_missing_type'], 1)
        self.assertEqual(r['summary']['review_cards_in_scope'], 1)


class DedupPassthroughTests(Fixture):
    """阈值必须**真的**传到底层 —— 否则 CLI 上的旋钮是假的。"""

    def _two_cards(self):
        self.make_card('tasks', 'T1', status='active', title='家庭紧急联系人协议收口')
        self.make_card('tasks', 'T2', status='active', title='紧急联系人协议草案重写')

    def test_collect_honours_dedup_min_coverage(self):
        self._two_cards()
        loose = self.collect(dedup_min_coverage=0.5)
        tight = self.collect(dedup_min_coverage=0.99)
        self.assertEqual(loose['summary']['review_suspected_pairs'], 1)
        self.assertEqual(tight['summary']['review_suspected_pairs'], 0)

    def test_collect_honours_dedup_min_chars(self):
        self._two_cards()
        loose = self.collect(dedup_min_chars=6)
        tight = self.collect(dedup_min_chars=20)
        self.assertEqual(loose['summary']['review_suspected_pairs'], 1)
        self.assertEqual(tight['summary']['review_suspected_pairs'], 0)

    def test_collect_honours_review_statuses(self):
        self.make_card('tasks', 'T1', status='active', title='在动的事')
        self.make_card('tasks', 'T2', status='closed', title='已完的事')
        r = self.collect(review_statuses=('active',))
        self.assertEqual(r['summary']['review_cards_in_status'], 1)
        r = self.collect(review_statuses=('active', 'closed'))
        self.assertEqual(r['summary']['review_cards_in_status'], 2)

    def test_collect_reports_both_type_scopes(self):
        self.make_card('tasks', 'T1', status='active', title='一件真事')
        self.make_card('ideas', 'I1', status='active', title='一个念头')
        r = self.collect()
        self.assertEqual(r['summary']['review_cards_in_scope'], 1)
        self.assertEqual(r['summary']['review_work_items_all_types'], 2)
        self.assertEqual(r['summary']['review_excluded_by_type'], {'ideas': 1})


class ReviewCliTests(Fixture):
    def test_review_statuses_flag_changes_the_batch(self):
        self.make_card('tasks', 'T1', status='active', title='甲事')
        self.make_card('tasks', 'T2', status='closed', title='乙事')
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)['summary']['review_cards_in_status'], 1)
        rc, out, _e = self.run_cli(['--json', '--review-statuses', 'active,closed'])
        self.assertEqual(json.loads(out)['summary']['review_cards_in_status'], 2)

    def test_review_types_all_disables_type_scope(self):
        self.make_card('ideas', 'I1', status='active', title='一个念头')
        rc, out, _e = self.run_cli(['--json', '--review-types', 'all'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data['summary']['review_cards_in_scope'], 1)
        self.assertEqual(data['summary']['review_excluded_by_type'], {})

    def test_review_types_flag_selects_scope(self):
        self.make_card('ideas', 'I1', status='active', title='一个念头')
        rc, out, _e = self.run_cli(['--json', '--review-types', 'ideas'])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)['summary']['review_cards_in_scope'], 1)

    def test_empty_review_statuses_is_a_usage_error(self):
        rc, _o, err = self.run_cli(['--review-statuses', ' , '])
        self.assertEqual(rc, 1)
        self.assertIn('review-statuses', err)

    def test_empty_review_types_is_a_usage_error(self):
        rc, _o, err = self.run_cli(['--review-types', ' , '])
        self.assertEqual(rc, 1)
        self.assertIn('review-types', err)

    def test_dedup_min_coverage_flag_reaches_the_logic(self):
        self.make_card('tasks', 'T1', status='active', title='家庭紧急联系人协议收口')
        self.make_card('tasks', 'T2', status='active', title='紧急联系人协议草案重写')
        rc, out, _e = self.run_cli(['--json', '--dedup-min-coverage', '0.5'])
        self.assertEqual(json.loads(out)['summary']['review_suspected_pairs'], 1)
        rc, out, _e = self.run_cli(['--json', '--dedup-min-coverage', '0.99'])
        self.assertEqual(json.loads(out)['summary']['review_suspected_pairs'], 0)


class EmptyReviewGateTests(Fixture):
    """周回顾首批「读不到」与「真的是 0」必须分开，也都必须判红。"""

    def test_missing_cards_dir_is_unreadable_not_zero(self):
        rc, _o, err = self.run_cli(['--fail-on-empty-review'])
        self.assertEqual(rc, 5)
        self.assertIn('读不到', err)

    def test_zero_items_is_a_real_zero(self):
        self.make_card('tasks', 'T1', status='closed', title='已完成的事')
        rc, _o, err = self.run_cli(['--fail-on-empty-review'])
        self.assertEqual(rc, 5)
        self.assertIn('0 件事', err)

    def test_non_empty_batch_returns_0(self):
        self.make_card('tasks', 'T1', status='active', title='在动的事')
        rc, _o, _e = self.run_cli(['--fail-on-empty-review'])
        self.assertEqual(rc, 0)

    def test_type_scope_can_empty_an_existing_batch(self):
        """目录存在但类型范围外 → 也是 0 件事 —— 不能因为「读得到」就放行。"""
        self.make_card('ideas', 'I1', status='active', title='一个念头')
        rc, _o, err = self.run_cli(['--fail-on-empty-review'])
        self.assertEqual(rc, 5)
        self.assertIn('0 件事', err)


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.114：卡片层不可判** —— 本波最要紧的一组合同
# ══════════════════════════════════════════════════════════════════════
#
# ⚠ **实测（2026-10-27 · MBP）**：
# `os.listdir('/Users/xiamingxing/Documents/@驾驶舱/CARDS')`
# ⇒ **抛 `InterruptedError [Errno 4]`** ⇒ ⇒ **探针带 traceback 死掉**
# ⇒ ⇒ ⚠ **巡检器只看到「这个探针没跑起来」** ⇒ ⇒ 为什么坏的、坏在哪，全丢了
# ⇒ ⇒ ⚠ **「崩掉」比「读不到」还糟**（§5.113）
#
# ⚠ **CI 上怎么复现「挂住」**：⚠ **失效的外置卷在 CI 上造不出来**
# ⇒ ⇒ ⚠ **但 FIFO 的 `open()` 会真的永不返回** ⇒ ⇒ **挂点在 CI 上可复现**
#
# ⚠⚠⚥⚠▣ **本组最要紧的一条**：卡片层不可判 ⇒ 裁决燃料不可判
# ⇒ ⇒ ⚠ **`reachable_count` 是【声明面里的指标】** ⇒ ⇒ ⚠ **折成 0 ⇒ 假红**

HAS_FIFO = hasattr(os, 'mkfifo')


class UndecidableCardLayerTests(Fixture):
    """⚠⚠⚥⚠▣ **§5.114：卡片层挂住 ⇒ 报「不可判」，不是崩掉**。"""

    def _hang_card(self):
        """⚠ **一张永远读不完的卡**（⚠ FIFO 的 `open()` 永不返回）。"""
        d = self.cards / 'tasks'
        d.mkdir(parents=True, exist_ok=True)
        fifo = d / 'hang.md'
        os.mkfifo(str(fifo))
        self.addCleanup(lambda: os.path.exists(str(fifo)) and os.unlink(str(fifo)))
        return fifo

    def _ws_with_write_side(self):
        """造一个「裁决写方源码可读」的工作区。

        ⚠ **为什么需要它**：⚠ 燃料对账有**四个**不可判来源（源码 / SSOT / 批次）
        ⇒ ⇒ ⚠ **只把「批次」这一条打开，才能单独测「批次不可判」那一条**
        ⇒ ⇒ **否则测到的是另一个不可判**（⚠ 那就白测了）。
        """
        ws = self.base / 'ws'
        src = ws / 'projects' / 'omo' / 'src' / 'omo' / 'omo_cards.py'
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            'from pathlib import Path\n'
            'DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"\n'
            '\n'
            'def cmd_update(args):\n'
            '    return 0\n', encoding='utf-8')
        db_path = ws / 'data' / 'cards' / 'cards.db'
        db_path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(db_path))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            con.commit()
        finally:
            con.close()
        return ws

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_hanging_card_dir_is_undecidable_not_a_crash(self):
        """⚠⚠⚥⚠▣ **挂住 ⇒ 必须【有界地回来】并说清楚「不可判」**。"""
        self.make_card('tasks', cid='X-1')
        self._hang_card()
        started = time.time()
        data = self.collect(timeout=2)
        elapsed = time.time() - started
        self.assertLess(elapsed, 30, '⚠⚠⚥ **探针不许被一个挂住的读拖死**')
        self.assertEqual(data['cards_layer_state'], 'UNRESOLVABLE')
        self.assertIsNone(data['cards']['total'],
                          '⚠⚠⚥ **不可判不许折成 0**（⚠ 0 = 「这个仓一张卡都没有」）')
        self.assertIsNone(data['cards']['exists'],
                          '⚠⚠⚥ **「读不到」不许被说成「不在」**（⚠ §5.60）')
        self.assertIsNone(data['summary']['visible_cards'])
        self.assertIsNone(data['summary']['review_cards_total'])

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_probe_still_produces_a_report_when_the_card_layer_hangs(self):
        """⚠⚠⚥ **「崩掉」比「读不到」还糟** ⇒ ⇒ **必须照常产出一份报告**。

        ⚠ **崩掉 ⇒ 巡检器只看到「这个探针没跑起来」** ⇒ ⇒ 为什么坏的、坏在哪，全丢了。
        """
        self.make_card('tasks', cid='X-1')
        self._hang_card()
        rc, out, err = self.run_cli(['--read-timeout', '2', '--json'])
        self.assertEqual(rc, 0,
                         '⚠⚠⚥ **默认不该退非零**（⚠ 报告照样产出，数字是 `None`）')
        data = json.loads(out)
        self.assertEqual(data['cards_layer_state'], 'UNRESOLVABLE')
        self.assertIn('不可判', err)

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_empty_review_gate_does_not_fire_on_undecidable_cards(self):
        """⚠⚠⚥⚠▣ **⚠ 这里原本会判红** ⇒ ⇒ **读不到被当成了「0 件事」**。

        ⚠ **不可判 ≠ 0**（§5.60）⇒ ⇒ **不许判红**。
        """
        self.make_card('tasks', cid='X-1')
        self._hang_card()
        rc, _o, err = self.run_cli(['--read-timeout', '2', '--fail-on-empty-review'])
        self.assertNotEqual(rc, 5, '⚠⚠⚥⚠▣ **不可判 ≠ 0 件事** ⇒ 不许判红')
        self.assertIn('不可判', err)

    @unittest.skipUnless(HAS_FIFO, '⚠ 没有 FIFO ⇒ 造不出「会挂住的读」')
    def test_fail_on_undecidable_returns_8(self):
        """⚠⚠⚥⚠▣ **「不可判」也可以被要求判红** ⇒ ⇒ **opt-in 闸（退出码 8）**。"""
        self.make_card('tasks', cid='X-1')
        self._hang_card()
        rc, _o, err = self.run_cli(['--read-timeout', '2', '--fail-on-undecidable'])
        self.assertEqual(rc, 8)
        self.assertIn('不可判', err)

    def test_undecidable_card_layer_makes_the_reachability_count_unknown(self):
        """⚠⚠⚥⚠▣ **本波最要紧的一处** —— 卡片层不可判 ⇒ 裁决燃料不可判。

        ⚠ **为什么**：`reachable_count` 是**声明面里的一个指标**
        ⇒ ⇒ ⚠ **折成 0 ⇒ 会被拿去跟文档声明比 ⇒ MISMATCH ⇒ 假红**
        ⇒ ⇒ ✅ **⇒ 必须是 `None`**（⚠ `None` 不会被 `collect_readings` 收走
        ⇒ ⇒ 判 UNREADABLE ⇒ ⇒ 不判红）。
        """
        fuel = PROBE.collect_adjudication_fuel(
            str(self.base / 'ws'), {'rows': 1, 'ids': ['X-1']},
            {'items': [], 'work_items': 0}, batch_unresolved=True)
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_UNRESOLVABLE)
        self.assertIsNone(fuel['reachable_count'],
                          '⚠⚠⚥ **不可判不许折成 0**（⚠ 那是一个声明面指标）')
        self.assertIsNone(fuel['review_cards'])
        self.assertIn('不可判', fuel['detail'])

    def test_known_empty_batch_is_still_no_fuel_not_undecidable(self):
        """⚠⚠⚥ **「已知的 0」与「未知」必须分开** ——
        ⚠ **批次读得到、真的 0 张卡 ⇒ 那是 `NO_FUEL`，不是不可判**。
        """
        ws = self._ws_with_write_side()
        fuel = PROBE.collect_adjudication_fuel(
            str(ws), {'rows': 0, 'ids': []}, {'items': [], 'work_items': 0})
        self.assertEqual(fuel['verdict'], PROBE.VERDICT_NO_FUEL)
        self.assertEqual(fuel['reachable_count'], 0,
                         '⚠ **已知的 0 就是 0**（⚠ 不许也置空 ⇒ 那会把「无燃料」藏起来）')

    def test_card_scan_reads_are_bounded_by_a_timeout(self):
        """⚠⚠⚥ **超时可注入** ⇒ ⇒ **每台机器可以各自调**（⚠ MBP 比 mini 严重）。"""
        self.assertEqual(PROBE.DEFAULT_READ_TIMEOUT, 15)
        started = time.time()
        data = self.collect(timeout=2)
        self.assertLess(time.time() - started, 30)
        self.assertEqual(data['cards_layer_state'], 'READ')


if __name__ == '__main__':
    unittest.main()

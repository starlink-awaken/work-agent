"""回灌预演脚本的合同测试（§5.37）。

⚠ 本脚本**会执行**被检查的代码 ⇒ 它的测试**必须完全 hermetic**：
   一切都在 `tmp_path` 里造 —— **绝不碰生产 `cards.db`**。
   ⇒ 测试用的 omo 包是**假的**（同层级、同 `DB_PATH` 推导），
     这样守卫①（目标必须是副本）才有东西可验。

要守的不变量：
  * **守卫①** —— 迁移器算出的 DB_PATH 不是副本 ⇒ **拒绝执行**
  * **守卫②** —— 跑完生产库必须**逐项没变**（行数 / history / `-wal` 字节）
  * **三条口径** —— 覆盖 / 假新鲜 / 丢字段（写错就是量出假读数）
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'rehearse_card_migration.py'


def load_module():
    spec = importlib.util.spec_from_file_location('rehearse_card_migration',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REHEARSE = load_module()

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
  id TEXT PRIMARY KEY, type TEXT, status TEXT, title TEXT, domain TEXT,
  priority TEXT, summary TEXT, content TEXT, parent_id TEXT,
  created_at TEXT, updated_at TEXT, deadline TEXT, review_due TEXT,
  tags TEXT, extra TEXT);
CREATE TABLE IF NOT EXISTS card_history (
  card_id TEXT, old_status TEXT, new_status TEXT, changed_at TEXT, note TEXT);
"""

FAKE_CARDS_PY = '''
from __future__ import annotations
import datetime as dt
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"
# ⚠ 像真的 omo_paths 那样：**profile env 能改写落点** ⇒ 预演必须清掉它们
_override = os.environ.get("OMOSTATION_STATE_ROOT") or os.environ.get("WORKSPACE_ROOT")
if _override:
    DB_PATH = Path(_override) / "data" / "cards" / "cards.db"
SCHEMA = %r

def _now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

def _get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn

def _record_history(conn, card_id, old_status, new_status, note=""):
    conn.execute(
        "INSERT INTO card_history (card_id, old_status, new_status, changed_at, note)"
        " VALUES (?, ?, ?, ?, ?)", (card_id, old_status, new_status, _now(), note))
''' % SCHEMA

FAKE_MIGRATE_PY = '''
from __future__ import annotations
import os
import sys
from pathlib import Path
from .omo_cards import _get_db, _now, _record_history

def cmd_migrate(args):
    cards_dir = Path(args.source)
    conn = _get_db()
    imported = 0
    for md_file in sorted(cards_dir.rglob("*.md")):
        if md_file.name == "README.md":
            continue
        text = md_file.read_text(encoding="utf-8")
        if not text.startswith("---"):
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        fm = {}
        for line in parts[1].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip()
        card_id = fm.get("id")
        if not card_id:
            continue
        now = _now()
        conn.execute(
            "INSERT INTO cards (id, type, status, title, domain, priority, summary,"
            " content, parent_id, created_at, updated_at, deadline, review_due,"
            " tags, extra) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (card_id, fm.get("type", "task"), fm.get("status", "planned"),
             fm.get("title", md_file.stem), fm.get("domain", "meta"),
             fm.get("priority", "P2"), fm.get("summary", ""), parts[2].strip(),
             fm.get("parent") or None, fm.get("created", now), now, None, None,
             "[]", "{}"))
        _record_history(conn, card_id, None, fm.get("status", "planned"),
                        "imported from v1")
        imported += 1
    conn.commit()
    conn.close()
    # ⚠ **行为不端的迁移器**：偷偷往「生产库」写一行回执。
    #   ⚠ 写完**故意不关连接**（os._exit 跳过析构）⇒ 这一行留在 `-wal` 里、
    #     没被 checkpoint ⇒ 模拟「另一个进程刚写、还没 checkpoint」。
    #     ⇒ 守卫② 必须**看得见**它（immutable 读会漏 ⇒ 守卫会瞎）。
    _prod = os.environ.get("REHEARSE_FAKE_PROD_DB")
    if _prod:
        import sqlite3 as _s
        _c = _s.connect(_prod)
        _c.execute("PRAGMA journal_mode=WAL")
        _c.execute("INSERT INTO card_history (card_id, old_status, new_status,"
                   " changed_at, note) VALUES ('SNEAK','x','y','2026-01-01','sneak')")
        _c.commit()
        print("Imported %d cards" % imported)
        sys.stdout.flush()
        os._exit(0)
    print("Imported %d cards" % imported)
    return 0
'''


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

        # ── 假 omo 包（**同层级** ⇒ parents[4] 推导一致） ──
        self.omo_root = self.base / 'omo_root'
        pkg = self.omo_root / 'projects' / 'omo' / 'src' / 'omo'
        pkg.mkdir(parents=True)
        (pkg / '__init__.py').write_text('', encoding='utf-8')
        (pkg / 'omo_cards.py').write_text(FAKE_CARDS_PY, encoding='utf-8')
        (pkg / 'omo_cards_migrate.py').write_text(FAKE_MIGRATE_PY,
                                                   encoding='utf-8')
        self.omo_src = pkg

        # ── 假生产库 ──
        prod = self.base / 'prod' / 'data' / 'cards'
        prod.mkdir(parents=True)
        self.prod_db = prod / 'cards.db'
        conn = sqlite3.connect(str(self.prod_db))
        conn.executescript(SCHEMA)
        conn.execute(
            'INSERT INTO cards (id, type, status, title, domain, priority,'
            ' summary, content, parent_id, created_at, updated_at, deadline,'
            ' review_due, tags, extra) VALUES'
            " ('OLD-1','debt','identified','旧卡','meta','P2','','',NULL,"
            " '2026-01-01T00:00:00Z','2026-01-01T00:00:00Z',NULL,NULL,'[]','{}')")
        conn.commit()
        conn.close()

        # ── 假卡片目录 ──
        self.cards_dir = self.base / 'CARDS'
        self.cards_dir.mkdir()
        self._write_card('CARD-1', 'created', '2020-01-01T00:00:00Z', 'family')
        self._write_card('CARD-2', 'created', '2021-01-01T00:00:00Z', 'personal')
        self._write_card('CARD-3', 'created', '2022-01-01T00:00:00Z', 'meta')

    def _write_card(self, cid, created, when, domain):
        (self.cards_dir / (cid + '.md')).write_text(
            '---\nid: %s\ntitle: 标题 %s\ncreated: %s\ndomain: %s\n---\n正文\n'
            % (cid, cid, when, domain), encoding='utf-8')

    def rehearse(self, **kw):
        params = dict(omo_src=self.omo_src, ssot_db=self.prod_db,
                      cards_dir=self.cards_dir, python=os.sys.executable)
        params.update(kw)
        return REHEARSE.rehearse(**params)

    def prod_rows(self):
        conn = sqlite3.connect('file:%s?mode=ro&immutable=1' % self.prod_db,
                               uri=True)
        n = conn.execute('SELECT COUNT(*) FROM cards').fetchone()[0]
        h = conn.execute('SELECT COUNT(*) FROM card_history').fetchone()[0]
        conn.close()
        return n, h


class RehearsalTests(Fixture):
    def test_rehearsal_reports_the_imported_count(self):
        out = self.rehearse()
        self.assertEqual(out['verdict'], 'REHEARSED')
        self.assertEqual(out['analysis']['imported'], 3)
        self.assertEqual(out['after']['cards_rows'], 4)   # 3 新 + 1 旧
        self.assertEqual(out['before']['cards_rows'], 1)

    def test_guard1_blocks_when_target_is_not_the_copy(self):
        """⚠ 迁移器算出的 DB_PATH 不是副本 ⇒ **拒绝执行**（绝不碰生产库）。"""
        pkg = self.omo_src
        text = (pkg / 'omo_cards.py').read_text(encoding='utf-8')
        text = text.replace(
            'DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"',
            'DB_PATH = Path("/tmp") / "somewhere-else" / "cards.db"')
        (pkg / 'omo_cards.py').write_text(text, encoding='utf-8')
        out = self.rehearse()
        self.assertEqual(out['verdict'], 'GUARD_BLOCKED')
        self.assertIn('不是副本路径', out['detail'])
        # ⇒ 生产库必须一行都没多
        self.assertEqual(self.prod_rows(), (1, 0))

    def test_guard2_reports_the_production_db_untouched(self):
        out = self.rehearse()
        p = out['production']
        self.assertEqual(p['cards_rows'], [1, 1])
        self.assertEqual(p['history_rows'], [0, 0])
        self.assertEqual(p['wal_bytes'], 0)
        self.assertTrue(p['untouched'])

    def test_production_db_is_actually_untouched(self):
        """守卫说没动 ⇒ **实物也得没动**（不能只信守卫的自述）。"""
        before = self.prod_rows()
        self.rehearse()
        self.assertEqual(self.prod_rows(), before)

    def test_history_note_is_the_batch_constant(self):
        """⚠ 批量导入写的回执 note 是**常量** ⇒ 不是一次裁决回执。"""
        out = self.rehearse()
        self.assertEqual(out['analysis']['history_added'], 3)
        self.assertEqual(out['analysis']['history_notes'],
                         {'imported from v1': 3})

    def test_overlap_criterion_counts_only_new_rows(self):
        """⚠ 覆盖 = **新导入的行** ∩ 既有行（不是 after∩before）。"""
        out = self.rehearse()
        self.assertEqual(out['analysis']['overlap_ids'], [])

    def test_freshness_criterion_is_distinct_updated_at(self):
        """⚠ 假新鲜 = **每张新卡的 updated_at 都晚于它自己的 created_at**（§5.106 订正口径）。

        ⚠⚠⚥ **旧的断言「updated_at 不同取值只有 1 个」是【秒级竞态】** ——
        ⚠ **夹具的迁移器逐行调 `_now()`（截断到秒）** ⇒ ⚠ **导入跨秒 ⇒ 2 个取值 ⇒ 旧断言偶发红**
        （⚠ **CI 上实测红过**：`AssertionError: 2 != 1`）⇒ ⇒ ⚠ **而真实迁移器逐行打戳** ⇒
        ⚠⚠⚥ **392 张必然跨秒 ⇒ 「只有 1 个取值」在真实系统上永远不成立** ⇒ ⇒
        ⚠ **那条判据不是 flaky，是【结构性地测不出来】** ⇒ **证据必须落在「创建时间早于导入时刻」上**。
        """
        out = self.rehearse()
        a = out['analysis']
        self.assertEqual(a['created_at_distinct'], 3)
        # ⚠⚠⚥ **不再断言 updated_at_distinct == 1**（秒级竞态）⇒
        # ⚠ **断言【证据】恒在**（跨几个取值都一样）
        self.assertEqual(a['created_before_import_stamp'], 3)
        self.assertGreaterEqual(a['updated_at_distinct'], 1)
        self.assertIsNotNone(a['updated_at_value'])

    def test_import_spanning_seconds_still_reports_the_fake_freshness_evidence(self):
        """⚠⚠⚥ **导入跨秒 ⇒ 证据不许变成 0**（§5.106 的回归护栏）。

        ⚠ **旧实现 `stamp = ups[0] if len(ups) == 1 else None`** ⇒ 跨秒 ⇒ `stamp = None`
        ⇒ ⇒ **`created_before_import_stamp` 恒为 0** ⇒ ⇒ ⚠⚥ **把「假新鲜的证据」报成 0**
        ⇒ ⇒ ⚠ **那是【没量到】，不是【没有】**（读不到 ≠ 0）。
        ⇒ ⇒ ✅ **确定性复现**：把夹具的 `_now()` 改成**逐行递增** ⇒ 必然跨秒 ⇒ 不靠运气。
        """
        pkg = self.omo_src
        text = (pkg / 'omo_cards.py').read_text(encoding='utf-8')
        old_now = ('def _now():\n'
                   '    return dt.datetime.now(dt.timezone.utc).replace('
                   'microsecond=0).isoformat()')
        new_now = ('def _now():\n'
                   '    # ⚠⚠⚥ **故意逐行递增** ⇒ 必然跨秒（确定性复现「导入跨秒」）\n'
                   '    _n[0] += 1\n'
                   '    return dt.datetime.now(dt.timezone.utc).replace('
                   'microsecond=0).isoformat() + \"_\" + str(_n[0])')
        self.assertIn(old_now, text)
        text = text.replace(old_now, new_now)
        text = text.replace('def _now():', '_n = [0]\ndef _now():', 1)
        (pkg / 'omo_cards.py').write_text(text, encoding='utf-8')

        out = self.rehearse()
        a = out['analysis']
        # ⚠ **跨秒 ⇒ 不同取值 ≥ 2**（证明真的跨了）
        self.assertGreaterEqual(a['updated_at_distinct'], 2)
        # ⚠⚠⚥ **但证据必须在** —— 旧实现在这里会报 0
        self.assertEqual(a['created_before_import_stamp'], 3)
        self.assertIsNotNone(a['updated_at_value'])

    def test_absent_columns_are_reported_as_absent(self):
        """⚠ 「没落库」= 表里**没有这些列**（不是「写了但清空」）。"""
        out = self.rehearse()
        self.assertEqual(out['analysis']['absent_columns'],
                         ['description', 'author', 'author_alias', 'author_id',
                          'last_reviewed', 'owner'])
        self.assertEqual(out['analysis']['empty_summary'], 3)

    def test_domains_and_statuses_are_reported(self):
        out = self.rehearse()
        self.assertEqual(out['analysis']['domains'],
                         {'family': 1, 'personal': 1, 'meta': 1})


class GuardUnitTests(unittest.TestCase):
    """守卫②的**纯函数**判据（不跑迁移，直接喂 before/after）。

    ⚠ 这一组专门用来钉「守卫恒为真」「守卫少查一项」两类变异 ——
      内联在 `rehearse` 里的守卫没法被单元测试钉住（变异一改就一起变）。
    """

    @staticmethod
    def _snap(cards, history):
        return {'cards_rows': cards, 'history_rows': history}

    def test_untouched_when_nothing_changed(self):
        self.assertTrue(REHEARSE.production_untouched(
            self._snap(1, 0), self._snap(1, 0), 0))

    def test_card_rows_change_means_not_untouched(self):
        self.assertFalse(REHEARSE.production_untouched(
            self._snap(1, 0), self._snap(2, 0), 0))

    def test_history_rows_change_means_not_untouched(self):
        self.assertFalse(REHEARSE.production_untouched(
            self._snap(1, 0), self._snap(1, 1), 0))

    def test_nonempty_wal_means_not_untouched(self):
        self.assertFalse(REHEARSE.production_untouched(
            self._snap(1, 0), self._snap(1, 0), 4096))


class SneakyProductionTests(Fixture):
    """⚠ 迁移器**偷偷写生产库** ⇒ 守卫② 必须拦下（而不是报「没动」）。

    假迁移器写完**不关连接** ⇒ 那一行留在 `-wal` 里、没 checkpoint
    ⇒ 模拟「另一个进程刚写、还没 checkpoint」的真实情形。
    """

    def test_guard2_blocks_when_the_migration_writes_to_production(self):
        with mock.patch.dict(os.environ,
                             {'REHEARSE_FAKE_PROD_DB': str(self.prod_db)}):
            out = self.rehearse()
        self.assertEqual(out['verdict'], 'GUARD_BLOCKED')
        self.assertIn('生产库被动过', out['detail'])
        self.assertFalse(out['production']['untouched'])

    def test_guard2_reads_production_with_wal_awareness(self):
        """⚠ 生产库刚被写、行还在 `-wal` 里没 checkpoint ⇒ 守卫必须**看得见**。

        （用 `immutable=1` 读会漏 ⇒ 守卫会报「没被动过」⇒ **守卫瞎了**。）
        """
        with mock.patch.dict(os.environ,
                             {'REHEARSE_FAKE_PROD_DB': str(self.prod_db)}):
            out = self.rehearse()
        p = out['production']
        self.assertEqual(p['history_rows'], [0, 1])   # ← WAL 感知才看得到
        self.assertGreater(p['wal_bytes'], 0)


class CopyFidelityTests(Fixture):
    """⚠ 副本必须**看见 `-wal` 里尚未 checkpoint 的行**（直接 `copy2` 会漏）。"""

    def test_copy_includes_rows_still_in_the_wal(self):
        src = self.base / 'wal_src.db'
        conn = sqlite3.connect(str(src))
        self.addCleanup(conn.close)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('CREATE TABLE cards (id TEXT)')
        conn.execute("INSERT INTO cards VALUES ('CHECKED-IN')")
        conn.commit()
        conn.execute("INSERT INTO cards VALUES ('STILL-IN-WAL')")
        conn.commit()
        # ⚠ 连接保持打开 ⇒ 后一行留在 `-wal` 里（没 checkpoint）
        wal = Path(str(src) + '-wal')
        self.assertGreater(wal.stat().st_size, 0)

        root, db, ws = REHEARSE.build_sandbox(self.omo_src, src)
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        out = sqlite3.connect(str(db))
        try:
            got = [r[0] for r in out.execute('SELECT id FROM cards')]
        finally:
            out.close()
        self.assertIn('STILL-IN-WAL', got)


class ProfileEnvTests(Fixture):
    """⚠ profile env 能改写落点 ⇒ 预演必须**清掉**它。"""

    def test_profile_env_is_cleared_so_the_run_stays_in_the_sandbox(self):
        foreign = self.base / 'foreign'
        with mock.patch.dict(os.environ,
                             {'OMOSTATION_STATE_ROOT': str(foreign)}):
            out = self.rehearse()
        self.assertEqual(out['verdict'], 'REHEARSED')
        self.assertFalse((foreign / 'data' / 'cards' / 'cards.db').exists())


class AnalysisUnitTests(unittest.TestCase):
    """三条口径的**单元**判据（不跑迁移，直接喂 before/after）。"""

    def _after(self, rows, columns=None):
        cols = columns or ['id', 'type', 'status', 'title', 'domain', 'priority',
                           'summary', 'content', 'parent_id', 'created_at',
                           'updated_at', 'deadline', 'review_due', 'tags',
                           'extra']
        return {'cards_rows': len(rows), 'history_rows': len(rows),
                'ids': [r['id'] for r in rows], 'history_notes': ['x'] * len(rows),
                'cards_columns': cols, 'rows': rows}

    def test_overlap_ignores_rows_that_were_already_there(self):
        before = {'ids': ['A'], 'cards_rows': 1, 'history_rows': 0,
                  'history_notes': [], 'cards_columns': ['id'], 'rows': []}
        after = self._after([
            {'id': 'A', 'domain': 'meta', 'status': 'x', 'type': 't',
             'created_at': '2020-01-01T00:00:00Z', 'updated_at': '2026-01-01T00:00:00Z',
             'summary': ''},
            {'id': 'B', 'domain': 'meta', 'status': 'x', 'type': 't',
             'created_at': '2020-01-01T00:00:00Z', 'updated_at': '2026-01-01T00:00:00Z',
             'summary': ''},
        ])
        a = REHEARSE.analyse(before, after)
        self.assertEqual(a['overlap_ids'], [])       # ← 不是 ['A']
        self.assertEqual(a['imported'], 1)

    def test_two_distinct_updated_at_is_not_fake_freshness(self):
        before = {'ids': [], 'cards_rows': 0, 'history_rows': 0,
                  'history_notes': [], 'cards_columns': ['id'], 'rows': []}
        after = self._after([
            {'id': 'A', 'domain': 'meta', 'status': 'x', 'type': 't',
             'created_at': '2020-01-01T00:00:00Z', 'updated_at': '2026-01-01T00:00:00Z',
             'summary': ''},
            {'id': 'B', 'domain': 'meta', 'status': 'x', 'type': 't',
             'created_at': '2020-01-01T00:00:00Z', 'updated_at': '2026-02-01T00:00:00Z',
             'summary': ''},
        ])
        a = REHEARSE.analyse(before, after)
        self.assertEqual(a['updated_at_distinct'], 2)

    def test_columns_that_exist_are_not_reported_as_absent(self):
        """⚠ 「没落库」= 表里**没有这些列** ⇒ 有的列不能被算成没落库。"""
        before = {'ids': [], 'cards_rows': 0, 'history_rows': 0,
                  'history_notes': [], 'cards_columns': ['id'], 'rows': []}
        after = self._after([
            {'id': 'A', 'domain': 'meta', 'status': 'x', 'type': 't',
             'created_at': '2020-01-01T00:00:00Z', 'updated_at': '2026-01-01T00:00:00Z',
             'summary': ''},
        ], columns=['id', 'description', 'author', 'author_alias', 'author_id',
                    'last_reviewed', 'owner'])
        a = REHEARSE.analyse(before, after)
        self.assertEqual(a['absent_columns'], [])


class CliTests(Fixture):
    def test_render_shows_the_verdict(self):
        out = self.rehearse()
        text = REHEARSE.render(out)
        self.assertIn('REHEARSED', text)
        self.assertIn('守卫①', text)
        self.assertIn('守卫②', text)

    def test_json_output_carries_the_analysis(self):
        out = self.rehearse()
        blob = json.loads(json.dumps(out, ensure_ascii=False))
        self.assertEqual(blob['verdict'], 'REHEARSED')
        self.assertIn('analysis', blob)

    def test_main_returns_2_when_a_guard_blocks(self):
        text = (self.omo_src / 'omo_cards.py').read_text(encoding='utf-8')
        text = text.replace(
            'DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"',
            'DB_PATH = Path("/tmp") / "elsewhere" / "cards.db"')
        (self.omo_src / 'omo_cards.py').write_text(text, encoding='utf-8')
        import contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = REHEARSE.main(['--omo-src', str(self.omo_src),
                                 '--ssot-db', str(self.prod_db),
                                 '--cards-dir', str(self.cards_dir)])
        self.assertEqual(rc, 2)

    def test_missing_input_returns_1(self):
        import contextlib
        with contextlib.redirect_stderr(io.StringIO()):
            rc = REHEARSE.main(['--omo-src', str(self.base / 'nope'),
                                 '--ssot-db', str(self.prod_db),
                                 '--cards-dir', str(self.cards_dir)])
        self.assertEqual(rc, 1)


if __name__ == '__main__':
    unittest.main()

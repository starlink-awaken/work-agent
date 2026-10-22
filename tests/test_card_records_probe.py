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

    def make_card(self, type_dir, cid='X-1', status='identified', domain='meta',
                  body_marker='正文标记'):
        p = self.cards / type_dir / f'{cid}.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(CARD.format(cid=cid, ctype=type_dir.rstrip('s'),
                                 status=status, domain=domain), encoding='utf-8')
        return p

    def make_db(self, rows=(), history=0):
        con = sqlite3.connect(str(self.db))
        try:
            con.execute('CREATE TABLE cards (id TEXT PRIMARY KEY, type TEXT, '
                        'status TEXT, title TEXT, domain TEXT, priority TEXT, '
                        'created_at TEXT, updated_at TEXT)')
            con.execute('CREATE TABLE card_history (id INTEGER PRIMARY KEY, '
                        'card_id TEXT)')
            for r in rows:
                con.execute('INSERT INTO cards (id, type, status, title, domain, '
                            'priority, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)',
                            r)
            for _ in range(history):
                con.execute('INSERT INTO card_history (card_id) VALUES (?)', ('x',))
            con.commit()
        finally:
            con.close()

    def collect(self, stale_days=30):
        return PROBE.collect(str(self.cards), str(self.db), stale_days)

    def run_cli(self, extra=(), workspace=None):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--cards-dir', str(self.cards), '--ssot-db', str(self.db)]
        argv += ['--workspace', str(workspace)] if workspace else []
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
        self.assertEqual(PROBE.REVIEW_TYPES, ('debts', 'tasks', 'deliverys'))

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
        self.assertEqual(src.count('subprocess.run'), 1)
        self.assertIn("['crontab', '-l']", src)
        self.assertNotIn("subprocess.run(['cards'", src)
        self.assertNotIn("subprocess.run(['python'", src)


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

        def tracking_open(file, *a, **kw):
            fh = real_open(file, *a, **kw)
            if str(file).endswith('.md'):
                return CountingFile(fh)
            return fh

        builtins.open = tracking_open
        try:
            self.run_cli(['--json'])
        finally:
            builtins.open = real_open
        self.assertGreater(read_bytes['n'], 0)
        # 只该读到 frontmatter 那一段（上限 4096），不该把 40 万字正文读进来
        self.assertLess(read_bytes['n'], 8192,
                        f'读入了 {read_bytes["n"]} 字节 —— 正文被整篇读进来了')

    def test_probe_does_not_run_migrate(self):
        """探针绝不能执行 `cards migrate` —— 那会写 SSOT。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('os.system', 'os.popen', 'runpy',
                          'import omo_cards', 'from omo_cards'):
            self.assertNotIn(forbidden, src,
                             f'探针出现了写 SSOT 的手段: {forbidden}')
        # 唯一的外部命令调用必须是只读的 `crontab -l`
        self.assertEqual(src.count('subprocess.run'), 1)
        self.assertIn("['crontab', '-l']", src)

    def test_sqlite_is_opened_immutably(self):
        """SQLite 必须以 immutable 只读方式打开 —— 不得生成 -wal/-shm、不得写。"""
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertIn('mode=ro&immutable=1', src)


if __name__ == '__main__':
    unittest.main()

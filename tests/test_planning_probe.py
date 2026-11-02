"""规划层只读探针的合同测试（§4.7「一套日历 + 三个读数 + 一个入口」）。

⚠ **这些测试同时是这一波的判据** —— 每一组都在钉住一个**具体的陷阱**：

  · 台账 yaml 的最小解析（无 PyYAML 依赖）
  · 机读出口**从数据预测**（不是观察崩溃）
  · 日历表**先定位表头再读行**（不扫全文）
  · 「读不到」与「空」严格分开
  · cron 解释器：裸 `python3` 按 **cron 的 PATH** 解析
  · 调度链：相对路径按 `cd` 基准目录解；**实际写出的产物取第一跳**
  · ⚠ **日志 mtime 不作为「cron 死没死」的判据**（这一波踩过的坑）
"""
import ast
import contextlib
import io
import json
import os
import plistlib
import stat
import tempfile
import unittest
from datetime import datetime, timezone

from scripts import planning_probe as PROBE
from scripts import _plist_reader as READER  # noqa: E402  —— §5.150 plist 读法唯一真源


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       'scripts', 'planning_probe.py')


BLUEPRINT = """---
title: 蓝图
---

## 2.2 时间作弊

| 战略时间 | `DESYNCED`。Ledger Y1Q3=done，Plan Y1Q1 窗口是 2026-08→10 |

### Plan §7 的 Y1 日历：

| Plan 季度 | 日历 | 唯一验收问题 | Ledger 在 2026-08 的状态 |
|---|---|---|---|
| Y1Q1 | **2026-08→10** | 过去一周真实工作信号 > 0 | 标 done |
| Y1Q2 | 2026-11→2027-01 | 这个月接受了几条建议、改了什么 | 标 done |
| Y1Q3 | **2027-02→04** | 知识层归并；MOS 唯一读写 | 目录归并已做，标 done |
| Y1Q4 | 2027-05→07 | 六项冗余清零 + 保护量 | 标 done |
| Y2 | 2027 全年 | 心智全量、第二场景、修订率下降 | 技术 bet 大量标 done |
| 愿景证伪 | **2027-12-31** | 连续 12 周每周 ≥ 3 条采纳 | 周计数尚未开始 |

### 另一张无关的表

| 域 | 角色 | 现状 | 完成度 |
|---|---|---|---|
| 别的域 | x | y | **90%** |
"""

LEDGER_YAML = """bets:
- appetite: 1 week
  done_at: 2026-08-18
  id: BET-Y1Q1-T7-01
  status: done
  window: Y1Q1
- appetite: 1 week
  done_at: '2026-08-19'
  id: BET-Y1Q1-T7-02
  status: done
  window: Y1Q1
- id: BET-Y1Q2-T7-03
  status: pending
  window: Y1Q2
- id: BET-Y1Q2-T7-04
  status: in_progress
  window: Y1Q2
campaigns:
- id: BET-Y1Q2-T7-04
meta:
  note: 不是 bet
"""

TOOL_SOURCE = '''#!/usr/bin/env python3
"""三年规划执行台账"""
from pathlib import Path
WS = Path(__file__).resolve().parents[2]
LEDGER_RELATIVE_PATH = "docs/plans/3y-bet-ledger.yaml"
LEDGER = WS / LEDGER_RELATIVE_PATH


def cmd_list(data, args):
    rows = data["bets"]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0
'''

TOOL_SOURCE_WITH_DEFAULT = TOOL_SOURCE.replace(
    'json.dumps(rows, ensure_ascii=False, indent=2)',
    'json.dumps(rows, ensure_ascii=False, indent=2, default=str)')

PRODUCER_SOURCE = '''#!/usr/bin/env python3
from datetime import UTC, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "runtime" / "dashboard"
AGENT_BRIEF_JSON = OUT_DIR / "agent-brief.json"
'''

ROADMAP = """# 愿景路线图

**更新：** 2026-10-20

## 七大域完成度

| 域 | 愿景角色 | 现状 | 完成度 | 下一milestone |
|---|---|---|---|---|
| **单位实验网** | 重型隔离执行 | PVE | **80%** | vmbr1 |
| **家庭调度** | 主控制面 | mini | **70%** | 告警出口 |
| **推理面** | 主模型服务 | studio | ~70% | 路由打通 |
| **Bot 池** | 轻量执行 | 5 台 | **85%** | 角色分配 |
| **IoT/HA** | 白名单自动化 | 已停机 | 10% | 确认复启 |
| **存储** | 原件/归档 | NAS 在线 | 25% | 第三副本 |
| **云端** | 公网入口 | 9+ 台 | 40% | 逐台登记 |
"""

AGENT_BRIEF = {
    'generated_at': '2026-09-21T12:26:20.666736+00:00',
    'work_state': {'bets': {'total': 441, 'counts': {'done': 438}}},
    'objective_coverage': {
        'schema': 'panorama-objective-coverage/v1',
        'source': 'repo://docs/plans/3y-bet-ledger.yaml + panorama gates',
        'items': [{'id': 'A1'}],
        'delivery_complete': False,
        'activation_status': 'AWAITING_AUTHORIZATION',
        'value_proof': 'NOT_PROVEN',
    },
}


def _write(path, content):
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(content)
    return path


def _fake_python(directory, version='Python 3.9.6'):
    """造一个只回 `-V` 的假解释器 —— 让测试**不依赖本机**。"""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, 'python3')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('#!/bin/sh\necho "%s"\n' % version)
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return path


class TestLedgerYamlParsing(unittest.TestCase):
    """台账 yaml 的最小解析（无 PyYAML）。"""

    def test_parses_id_status_window(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        self.assertEqual(len(bets), 4)
        self.assertEqual(bets[0]['id'], 'BET-Y1Q1-T7-01')
        self.assertEqual(bets[0]['status'], 'done')
        self.assertEqual(bets[0]['window'], 'Y1Q1')
        self.assertEqual(bets[2]['status'], 'pending')

    def test_inline_first_field_is_parsed(self):
        # 第一条以 `- appetite: 1 week` 开头 ⇒ 第一个键在 `- ` 后面
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        self.assertEqual(bets[0]['appetite'], '1 week')

    def test_unquoted_date_is_date_object(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        self.assertEqual(PROBE._yaml_scalar_type(bets[0]['done_at']), 'date')

    def test_quoted_date_is_string(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        self.assertEqual(PROBE._yaml_scalar_type(bets[1]['done_at']), 'str')

    def test_missing_text_is_none_not_empty(self):
        # 「读不到」必须与「读到但没有」严格分开
        self.assertIsNone(PROBE.parse_ledger_bets(None))
        self.assertIsNone(PROBE.parse_ledger_bets(''))

    def test_text_without_bets_section_is_empty_list(self):
        self.assertEqual(PROBE.parse_ledger_bets('meta:\n  note: x\n'), [])

    def test_stops_at_next_top_level_section(self):
        # campaigns 段里的 id 不是 bet
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        self.assertNotIn('BET-Y1Q2-T7-04', [b['id'] for b in bets
                                             if b.get('id') == 'BET-Y1Q2-T7-04'
                                             and 'campaigns' in str(bets)])

    def test_window_stats_counts_done(self):
        stats = PROBE.ledger_window_stats(PROBE.parse_ledger_bets(LEDGER_YAML))
        self.assertEqual(stats['Y1Q1']['total'], 2)
        self.assertEqual(stats['Y1Q1']['done'], 2)
        self.assertEqual(stats['Y1Q2']['total'], 2)
        self.assertEqual(stats['Y1Q2']['done'], 0)

    def test_ledger_rel_path_derived_from_source(self):
        self.assertEqual(PROBE.derive_ledger_rel_path(TOOL_SOURCE),
                         'docs/plans/3y-bet-ledger.yaml')

    def test_ledger_rel_path_none_when_source_missing(self):
        self.assertIsNone(PROBE.derive_ledger_rel_path(None))


class TestJsonExportPrediction(unittest.TestCase):
    """机读出口**从源码 + 数据**两处推出来，而不是观察崩溃。"""

    def test_broken_when_date_and_no_default(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        report = PROBE.predict_json_export(bets, TOOL_SOURCE)
        self.assertEqual(report['verdict'], 'BROKEN')
        self.assertEqual(report['unserializable_count'], 1)
        self.assertFalse(report['dumps_has_default'])

    def test_ok_when_default_present(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        report = PROBE.predict_json_export(bets, TOOL_SOURCE_WITH_DEFAULT)
        self.assertEqual(report['verdict'], 'OK')
        self.assertTrue(report['dumps_has_default'])

    def test_ok_when_no_unserializable_dates(self):
        report = PROBE.predict_json_export([{'done_at': None}], TOOL_SOURCE)
        self.assertEqual(report['verdict'], 'OK')
        self.assertEqual(report['unserializable_count'], 0)

    def test_unknown_when_tool_source_missing(self):
        report = PROBE.predict_json_export([{'done_at': None}], None)
        self.assertEqual(report['verdict'], 'UNKNOWN')
        self.assertIsNone(report['dumps_has_default'])

    def test_all_dates_counted(self):
        report = PROBE.predict_json_export(
            [{'done_at': '2026-01-01'}, {'done_at': '2026-01-02T00:00:00'},
             {'done_at': "'2026-01-03'"}, {}], TOOL_SOURCE)
        self.assertEqual(report['unserializable_count'], 2)
        self.assertEqual(report['done_at_types'].get('date'), 1)
        self.assertEqual(report['done_at_types'].get('datetime'), 1)
        self.assertEqual(report['done_at_types'].get('str'), 1)


class TestCalendarTable(unittest.TestCase):
    """「Plan 日历」是一张 markdown 表 —— **先定位表头再读行**。"""

    def test_parses_calendar_rows(self):
        rows = PROBE.parse_calendar_table(BLUEPRINT)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]['quarter'], 'Y1Q1')
        self.assertEqual(rows[0]['calendar_range'], '2026-08→10')
        self.assertEqual(rows[0]['acceptance_question'],
                         '过去一周真实工作信号 > 0')

    def test_ignores_unrelated_table(self):
        # 蓝图里还有另一张表（第一列是「别的域」）⇒ 不得混进日历
        rows = PROBE.parse_calendar_table(BLUEPRINT)
        self.assertNotIn('别的域', [r['quarter'] for r in rows])

    def test_no_table_is_not_empty_list(self):
        self.assertEqual(PROBE.parse_calendar_table(None), [])
        self.assertEqual(PROBE.parse_calendar_table('# 只有一个标题\n'), [])

    def test_range_full_format(self):
        self.assertEqual(PROBE.parse_calendar_range('2026-11→2027-01'),
                         ((2026, 11), (2027, 1)))

    def test_range_short_format(self):
        self.assertEqual(PROBE.parse_calendar_range('**2026-08→10**'),
                         ((2026, 8), (2026, 10)))

    def test_range_year_only(self):
        self.assertEqual(PROBE.parse_calendar_range('2027 全年'),
                         ((2027, 1), (2027, 12)))

    def test_range_none_for_single_date(self):
        self.assertIsNone(PROBE.parse_calendar_range('2027-12-31'))

    def test_today_window_from_calendar(self):
        from datetime import datetime
        now = datetime(2026, 10, 23)
        stats = {'Y1Q1': {'total': 23, 'done': 23},
                 'Y1Q2': {'total': 38, 'done': 38}}
        report = PROBE.audit_calendar(BLUEPRINT, stats, now)
        self.assertEqual(report['today_quarter'], 'Y1Q1')
        self.assertEqual(report['strategic_time_state'], 'DESYNCED')
        self.assertEqual(report['calendar_kind'], 'MARKDOWN_TABLE_IN_BLUEPRINT')

    def test_premature_done_quarters_detected(self):
        from datetime import datetime
        now = datetime(2026, 10, 23)
        stats = {'Y1Q1': {'total': 23, 'done': 23},
                 'Y1Q2': {'total': 38, 'done': 38},
                 'Y1Q3': {'total': 170, 'done': 170}}
        report = PROBE.audit_calendar(BLUEPRINT, stats, now)
        self.assertIn('Y1Q2', report['premature_done_quarters'])
        self.assertIn('Y1Q3', report['premature_done_quarters'])
        self.assertNotIn('Y1Q1', report['premature_done_quarters'])
        self.assertEqual(report['premature_done_bet_count'], 208)

    def test_resync_verdict_not_resynced(self):
        from datetime import datetime
        now = datetime(2026, 10, 23)
        stats = {'Y1Q1': {'total': 23, 'done': 23},
                 'Y1Q2': {'total': 38, 'done': 38}}
        report = PROBE.audit_calendar(BLUEPRINT, stats, now)
        self.assertEqual(report['resync_verdict'], 'NOT_RESYNCED')

    def test_resync_verdict_resynced_when_nothing_premature(self):
        from datetime import datetime
        now = datetime(2026, 10, 23)
        stats = {'Y1Q1': {'total': 23, 'done': 5}}
        report = PROBE.audit_calendar(BLUEPRINT, stats, now)
        self.assertEqual(report['resync_verdict'], 'RESYNCED')
        self.assertEqual(report['premature_done_quarters'], [])

    def test_ledger_windows_without_calendar(self):
        from datetime import datetime
        now = datetime(2026, 10, 23)
        stats = {'Y1Q1': {'total': 23, 'done': 23},
                 'Y3H1': {'total': 11, 'done': 11}}
        report = PROBE.audit_calendar(BLUEPRINT, stats, now)
        self.assertIn('Y3H1', report['ledger_windows_without_calendar'])

    def test_acceptance_questions_extracted(self):
        from datetime import datetime
        report = PROBE.audit_calendar(BLUEPRINT, {}, datetime(2026, 10, 23))
        questions = {q['quarter']: q['question']
                     for q in report['acceptance_questions']}
        self.assertEqual(questions['Y1Q1'], '过去一周真实工作信号 > 0')
        self.assertEqual(len(questions), 6)

    def test_missing_blueprint_is_unreadable_not_empty(self):
        from datetime import datetime
        report = PROBE.audit_calendar(None, {}, datetime(2026, 10, 23))
        self.assertFalse(report['readable'])
        self.assertEqual(report['resync_verdict'], 'UNKNOWN')


class TestReadings(unittest.TestCase):
    """三个读数：**成色不一样**，别把快照和手写混进「活读数」。"""

    def _readings(self, brief=AGENT_BRIEF, roadmap=ROADMAP):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        stats = PROBE.ledger_window_stats(bets)
        return PROBE.audit_readings(bets, stats, brief, roadmap,
                                    'docs/plans/3y-bet-ledger.yaml',
                                    '/tmp/agent-brief.json', None)

    def test_three_readings_with_kinds(self):
        report = self._readings()
        kinds = {r['key']: r['source_kind'] for r in report['readings']}
        self.assertEqual(kinds['ledger'], 'LIVE_YAML')
        self.assertEqual(kinds['objective_coverage'], 'SNAPSHOT_JSON')
        self.assertEqual(kinds['seven_domains'], 'HANDWRITTEN_MARKDOWN')

    def test_verdict_one_live_two_static(self):
        report = self._readings()
        self.assertEqual(report['verdict'], 'ONE_LIVE_TWO_STATIC')
        self.assertEqual(report['live_reading_count'], 1)
        self.assertEqual(report['static_reading_count'], 2)

    def test_snapshot_same_source_flagged(self):
        report = self._readings()
        coverage = [r for r in report['readings']
                    if r['key'] == 'objective_coverage'][0]
        self.assertTrue(coverage['same_source_as_ledger'])
        kinds = {c['kind'] for c in report['contradictions']}
        self.assertIn('READING_IS_SNAPSHOT_OF_OTHER_READING', kinds)

    def test_contradiction_stale_vs_live(self):
        report = self._readings()
        conflicts = {c['kind'] for c in report['contradictions']}
        self.assertIn('STALE_SNAPSHOT_VS_LIVE', conflicts)

    def test_no_contradiction_when_snapshot_matches(self):
        fresh = dict(AGENT_BRIEF)
        fresh['work_state'] = {'bets': {'total': 4, 'counts': {'done': 2}}}
        report = self._readings(brief=fresh)
        conflicts = {c['kind'] for c in report['contradictions']}
        self.assertNotIn('STALE_SNAPSHOT_VS_LIVE', conflicts)

    def test_seven_domains_parsed(self):
        domains = PROBE.parse_seven_domains(ROADMAP)
        self.assertEqual(len(domains), 7)
        self.assertEqual(domains[0]['domain'], '单位实验网')
        self.assertEqual(domains[0]['pct'], 80)

    def test_seven_domains_none_when_missing(self):
        self.assertEqual(PROBE.parse_seven_domains(None), [])

    def test_reading_count_is_three(self):
        self.assertEqual(len(self._readings()['readings']), 3)


class TestCronInterpreter(unittest.TestCase):
    """cron 的 PATH ≠ 交互 shell 的 PATH。"""

    def test_bare_python3_resolved_via_cron_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            _fake_python(tmp)
            result = PROBE.resolve_cron_interpreter(
                'cd /x && python3 script.py', cron_path=tmp)
            self.assertEqual(result['token'], 'python3')
            self.assertFalse(result['absolute'])
            self.assertEqual(result['resolved'], os.path.join(tmp, 'python3'))

    def test_absolute_path_kept(self):
        result = PROBE.resolve_cron_interpreter(
            '/opt/homebrew/bin/python3 script.py', cron_path='/nowhere')
        self.assertTrue(result['absolute'])
        self.assertEqual(result['resolved'], '/opt/homebrew/bin/python3')

    def test_no_python_returns_none(self):
        self.assertIsNone(PROBE.resolve_cron_interpreter('cd /x && ls -la'))

    def test_unresolvable_bare_python(self):
        result = PROBE.resolve_cron_interpreter(
            'python3 x.py', cron_path='/definitely/not/here')
        self.assertFalse(result['absolute'])
        self.assertIsNone(result['resolved'])

    def test_detect_min_python_utc(self):
        self.assertEqual(PROBE.detect_min_python(PRODUCER_SOURCE)[0:2], (3, 11))

    def test_detect_min_python_match(self):
        self.assertEqual(
            PROBE.detect_min_python('def f(x):\n    match x:\n        case 1:\n'
                                     '            pass\n')[0:2], (3, 10))

    def test_detect_min_python_none(self):
        self.assertIsNone(PROBE.detect_min_python('print("hi")\n'))


class TestProducerChain(unittest.TestCase):
    """调度链：相对路径按 `cd` 基准目录解；实际写出的产物取**第一跳**。"""

    def _workspace(self, tmp):
        wrapper_dir = os.path.join(tmp, 'dash')
        os.makedirs(wrapper_dir, exist_ok=True)
        wrapper = _write(os.path.join(wrapper_dir, 'panorama_cache.py'),
                         'OUT = Path("%s")\n'
                         'spec_from_file_location("pc", "%s")\n'
                         % (os.path.join(wrapper_dir, 'panorama_cache.json'),
                            os.path.join(tmp, 'bin', 'panorama',
                                         'panorama-collect.py')))
        producer_dir = os.path.join(tmp, 'bin', 'panorama')
        os.makedirs(producer_dir, exist_ok=True)
        producer = _write(os.path.join(producer_dir, 'panorama-collect.py'),
                          'OUT_DIR = ROOT / "runtime" / "dashboard"\n'
                          'AGENT_BRIEF_JSON = OUT_DIR / "agent-brief.json"\n'
                          'from datetime import UTC\n')
        return wrapper, producer

    def test_cd_base_dir_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            wrapper, producer = self._workspace(tmp)
            chain = PROBE.resolve_producer_chain(
                'cd %s && python3 panorama_cache.py' % os.path.dirname(wrapper),
                'panorama-collect')
            self.assertEqual(chain[0]['path'], wrapper)
            self.assertTrue(chain[0]['references_producer'])
            self.assertEqual(chain[1]['path'], producer)

    def test_first_hop_writes_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            wrapper, producer = self._workspace(tmp)
            chain = PROBE.resolve_producer_chain(
                'cd %s && python3 panorama_cache.py' % os.path.dirname(wrapper),
                'panorama-collect')
            self.assertEqual(chain[0]['writes'], ['panorama_cache.json'])
            self.assertIn('agent-brief.json', chain[1]['writes'])

    def test_quotes_are_stripped_from_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            wrapper, producer = self._workspace(tmp)
            chain = PROBE.resolve_producer_chain(
                'cd %s && python3 panorama_cache.py' % os.path.dirname(wrapper),
                'panorama-collect')
            for item in chain:
                self.assertNotIn('"', item['path'])


class TestEntryAudit(unittest.TestCase):
    """入口层：目标产物到底有没有被调度产出。"""

    def _fixture(self, tmp, crontab_body):
        wrapper_dir = os.path.join(tmp, 'dash')
        os.makedirs(wrapper_dir, exist_ok=True)
        wrapper = _write(os.path.join(wrapper_dir, 'panorama_cache.py'),
                         'OUT = Path("%s")\n'
                         'spec_from_file_location("pc", "%s")\n'
                         % (os.path.join(wrapper_dir, 'panorama_cache.json'),
                            os.path.join(tmp, 'bin', 'panorama',
                                         'panorama-collect.py')))
        producer_dir = os.path.join(tmp, 'bin', 'panorama')
        os.makedirs(producer_dir, exist_ok=True)
        producer = _write(os.path.join(producer_dir, 'panorama-collect.py'),
                          'OUT_DIR = ROOT / "runtime" / "dashboard"\n'
                          'AGENT_BRIEF_JSON = OUT_DIR / "agent-brief.json"\n'
                          'from datetime import UTC\n')
        _fake_python(os.path.join(tmp, 'fakebin'))
        return {
            'producer': producer,
            'cron_path': os.path.join(tmp, 'fakebin'),
            'crontab': crontab_body.replace('WRAPPER', wrapper),
        }

    def test_no_scheduler(self):
        report = PROBE.audit_entry(None, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                                   '/x/panorama-collect.py', '', None,
                                   '/usr/bin:/bin', None)
        self.assertEqual(report['scheduler_verdict'], 'NO_SCHEDULER')
        self.assertEqual(report['verdict'], 'NO_SCHEDULER')

    def test_wrong_artifact_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            fix = self._fixture(tmp,
                                '*/5 * * * * cd /dash && python3 WRAPPER '
                                '>> /tmp/plan.log 2>&1\n')
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                fix['producer'], fix['crontab'], None, fix['cron_path'], None)
            self.assertEqual(report['scheduler_verdict'],
                             'SCHEDULED_BUT_WRONG_ARTIFACT')
            self.assertEqual(report['artifacts_written'], ['panorama_cache.json'])
            self.assertFalse(report['writes_target_artifact'])
            self.assertTrue(report['producer_reached'])

    def test_interpreter_too_old(self):
        with tempfile.TemporaryDirectory() as tmp:
            fix = self._fixture(tmp,
                                '*/5 * * * * cd /dash && python3 WRAPPER\n')
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                fix['producer'], fix['crontab'], None, fix['cron_path'], None)
            self.assertEqual(report['interpreter_verdict'], 'TOO_OLD')
            self.assertEqual(report['required_python']['minor'], 11)

    def test_log_mtime_is_not_the_criterion(self):
        """⚠ **这一波踩过的坑**：脚本静默成功且无输出时，`>>` 重定向**不更新
        mtime**；`&&` 链尾重定向时前面失败**根本不会创建文件**。
        ⇒ 「日志不存在 / 很旧」**不等于** cron 没跑。

        判据必须是「有没有调度在产出目标产物」＋「解释器版本够不够」，
        **不能是日志 mtime**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            fix = self._fixture(tmp,
                                '*/5 * * * * cd /dash && python3 WRAPPER '
                                '>> /tmp/definitely-not-created.log 2>&1\n')
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                fix['producer'], fix['crontab'], None, fix['cron_path'], None)
            # 日志不存在 ⇒ 没有日志旁证，但**判定不能因此变成「没调度」**
            self.assertIsNone(report['log_error_evidence'])
            self.assertEqual(report['scheduler_verdict'],
                             'SCHEDULED_BUT_WRONG_ARTIFACT')
            self.assertEqual(len(report['scheduled_entries']), 1)

    def test_launchd_hit_is_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            plist_dir = os.path.join(tmp, 'LaunchAgents')
            os.makedirs(plist_dir, exist_ok=True)
            _write(os.path.join(plist_dir, 'com.x.plist'),
                   '<string>/x/bin/panorama/panorama-collect.py</string>\n')
            report = PROBE.audit_entry(
                None, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                '/x/bin/panorama/panorama-collect.py', '', plist_dir,
                '/usr/bin:/bin', None)
            self.assertEqual(len(report['scheduled_entries']), 1)
            self.assertEqual(report['scheduled_entries'][0]['source'], 'launchd')

    def test_unrelated_script_is_not_a_scheduler(self):
        """⚠ 链里**没有** producer ⇒ 这条 cron 与目标产物无关，**不算调度**。

        （否则每一条跑 python 的 cron 都会被算成「有调度」。）
        """
        with tempfile.TemporaryDirectory() as tmp:
            other_dir = os.path.join(tmp, 'other')
            os.makedirs(other_dir, exist_ok=True)
            other = _write(os.path.join(other_dir, 'other_job.py'),
                           'print("hello")\n')
            _fake_python(os.path.join(tmp, 'fakebin'))
            crontab = '*/5 * * * * cd %s && python3 other_job.py\n' % other_dir
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                os.path.join(tmp, 'bin', 'panorama', 'panorama-collect.py'),
                crontab, None, os.path.join(tmp, 'fakebin'), None)
            self.assertEqual(report['scheduled_entries'], [])
            self.assertEqual(report['scheduler_verdict'], 'NO_SCHEDULER')


class TestReadOnlyContract(unittest.TestCase):
    """探针必须只读：不写文件、不改配置。"""

    def test_running_the_probe_creates_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            blueprint = _write(os.path.join(tmp, 'blueprint.md'), BLUEPRINT)
            ledger = _write(os.path.join(tmp, 'ledger.yaml'), LEDGER_YAML)
            tool = _write(os.path.join(tmp, 'bet-ledger.py'), TOOL_SOURCE)
            producer = _write(os.path.join(tmp, 'panorama-collect.py'),
                              PRODUCER_SOURCE)
            roadmap = _write(os.path.join(tmp, 'ROADMAP.md'), ROADMAP)
            crontab = _write(os.path.join(tmp, 'crontab.txt'), '')
            before = sorted(os.listdir(tmp))
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main([
                    '--mode', 'all', '--workspace', tmp,
                    '--blueprint', blueprint, '--roadmap', roadmap,
                    '--tool', tool, '--producer', producer,
                    '--crontab-file', crontab, '--launchd-dir', tmp])
            after = sorted(os.listdir(tmp))
            self.assertEqual(before, after)

    def test_source_contains_no_write_operations(self):
        source = SCRIPT if os.path.exists(SCRIPT) else PROBE.__file__
        with open(source, 'r', encoding='utf-8') as handle:
            text = handle.read()
        for forbidden in ('shutil.', 'os.remove', 'os.rename', 'os.makedirs'):
            self.assertNotIn(forbidden, text,
                             '探针不得包含写操作：%s' % forbidden)
        for line in text.split('\n'):
            if 'open(' in line and "encoding='utf-8'" in line:
                self.assertIn("'r'", line,
                              '探针只能以只读模式打开文件：%s' % line.strip())

    def test_json_output_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            blueprint = _write(os.path.join(tmp, 'blueprint.md'), BLUEPRINT)
            ledger = _write(os.path.join(tmp, 'ledger.yaml'), LEDGER_YAML)
            tool = _write(os.path.join(tmp, 'bet-ledger.py'), TOOL_SOURCE)
            producer = _write(os.path.join(tmp, 'panorama-collect.py'),
                              PRODUCER_SOURCE)
            roadmap = _write(os.path.join(tmp, 'ROADMAP.md'), ROADMAP)
            crontab = _write(os.path.join(tmp, 'crontab.txt'), '')
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                PROBE.main([
                    '--mode', 'all', '--workspace', tmp,
                    '--blueprint', blueprint, '--roadmap', roadmap,
                    '--tool', tool, '--producer', producer,
                    '--crontab-file', crontab, '--launchd-dir', tmp, '--json'])
            payload = json.loads(buffer.getvalue())
            self.assertIn('calendar', payload)
            self.assertIn('readings', payload)
            self.assertIn('entry', payload)
            self.assertIn('meta', payload)

    def test_render_has_all_three_sections(self):
        from datetime import datetime
        report = {
            'calendar': PROBE.audit_calendar(BLUEPRINT, {}, datetime(2026, 10, 23)),
            'readings': PROBE.audit_readings(
                PROBE.parse_ledger_bets(LEDGER_YAML),
                PROBE.ledger_window_stats(PROBE.parse_ledger_bets(LEDGER_YAML)),
                AGENT_BRIEF, ROADMAP, 'docs/plans/3y-bet-ledger.yaml',
                '/tmp/agent-brief.json', None),
            'entry': PROBE.audit_entry(AGENT_BRIEF, '/tmp/agent-brief.json',
                                       PRODUCER_SOURCE,
                                       '/x/panorama-collect.py', '', None,
                                       '/usr/bin:/bin', None),
        }
        text = PROBE.render(report)
        self.assertIn('日历层', text)
        self.assertIn('读数层', text)
        self.assertIn('入口层', text)


class TestReadingComparison(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.101：三读数【并列】** —— ⚠ **每个数必须带成色，且两两可比性机检**。

    ⚠ **B1 的题眼（§5.26 实测）**：⚠ **§4.7 把三个读数并列写 ⇒ 读者只看到三个数**，
    ⚠ **看不出【哪一个是活的、哪个是快照、哪个是手写】**
    ⇒ ⇒ ⚠ **「不同义、不混用」是对的，但「都是读数」是错的**
    ⇒ ⇒ ✅ **并列必须把【成色 / 出处 / 截至时刻 / 可比性】一起列出来**
    ⇒ ⇒ ✅ **并且【两两之间能不能比】必须机检**（⚠ **同源 ⇒ 不是两个读数**；
    ⚠ **不同义 ⇒ 不许互相校验**）。

    ⚠ **判据形状**：⚠ **注入读数**（⚠ **不读本机真实台账 ⇒ CI hermetic**）
    ⇒ ⇒ ✅ **不抄生产代码**（推广规则第二百零二版）
    ⇒ ⇒ ✅ **口径字典可注入**（⚠ **否则「同义 ⇒ 可比」那条分支永远走不到 ⇒ 测不了**）。
    """

    def _readings(self):
        """⚠ **注入三个读数** —— ⚠ **形状照 §5.101 实测到的那个**（活 1 / 静态 2）。"""
        return [
            {'key': 'ledger', 'label': '台账 = 工程产出量',
             'source_kind': 'LIVE_YAML', 'live': True,
             'source_path': 'docs/plans/3y-bet-ledger.yaml',
             'generated_at': '2026-10-25T00:00:00+00:00', 'age_days': 0.0,
             'done': 554, 'total': 563},
            {'key': 'objective_coverage', 'label': '目标覆盖 = 能力达成度',
             'source_kind': 'SNAPSHOT_JSON', 'live': False,
             'source_path': '/x/agent-brief.json',
             'generated_at': '2026-09-21T12:26:20+00:00', 'age_days': 33.9,
             'stale_counts': {'done': 438, 'total': 441},
             'same_source_as_ledger': True},
            {'key': 'seven_domains', 'label': '七域完成度 = 基建成熟度',
             'source_kind': 'HANDWRITTEN_MARKDOWN', 'live': False,
             'source_path': 'docs/ROADMAP.md',
             'generated_at': None, 'age_days': None, 'domain_count': 7},
        ]

    def _comparison(self, readings=None, meanings=None):
        return PROBE.build_reading_comparison(
            readings if readings is not None else self._readings(),
            meanings=meanings)

    def _pair(self, cmp_, a, b):
        found = [p for p in cmp_['pairs'] if {p['a'], p['b']} == {a, b}]
        self.assertEqual(len(found), 1,
                         '⚠ **这一对读数的判定必须恰好一条**（⚠ **漏了 ⇒ 判据失效**）')
        return found[0]

    # ── ① 三条判据 ────────────────────────────────────────────────

    def test_same_source_pair_is_not_comparable(self):
        """⚠ **同源 ⇒ 不是两个独立读数**（⚠ **一个是另一个的另一时刻**）。"""
        pair = self._pair(self._comparison(), 'ledger', 'objective_coverage')
        self.assertEqual(pair['verdict'], 'NOT_COMPARABLE')
        self.assertEqual(pair['reason'], 'SAME_SOURCE_SNAPSHOT')

    def test_different_meaning_pair_is_orthogonal(self):
        """⚠ **不同义 ⇒ 不许互相校验、不许相减**。"""
        pair = self._pair(self._comparison(), 'ledger', 'seven_domains')
        self.assertEqual(pair['verdict'], 'ORTHOGONAL')
        self.assertEqual(pair['reason'], 'DIFFERENT_MEANING')

    def test_independent_same_meaning_pair_is_comparable(self):
        """⚠ **同义且独立 ⇒ 可比**（⚠ **这条分支必须可达，否则探针只会说「不许比」**）。"""
        readings = self._readings()
        for r in readings:
            r.pop('same_source_as_ledger', None)
        cmp_ = self._comparison(readings, meanings={
            'ledger': '能力达成度', 'objective_coverage': '能力达成度',
            'seven_domains': '基建成熟度'})
        pair = self._pair(cmp_, 'ledger', 'objective_coverage')
        self.assertEqual(pair['verdict'], 'COMPARABLE')
        self.assertEqual(pair['reason'], 'INDEPENDENT_SAME_MEANING')
        # ⚠⚠⚥ **计数必须跟着变** —— ⚠ **写死 0 ⇒ 这条判据在【真形状】下是等价变异**
        #   （⚠ **真形状恰好也是 0 ⇒ 测不出来**）⇒ ⇒ ⚠ **必须在【注入形状】下断言 1**
        self.assertEqual(cmp_['comparable_pair_count'], 1)

    def test_same_reading_listed_twice_is_not_comparable(self):
        """⚠ **同一个读数被列两次 ⇒ 不算一对**（⚠ **否则「可比的对」会凭空 +1**）。"""
        readings = self._readings()
        readings.append(dict(readings[0]))
        cmp_ = self._comparison(readings)
        same = [p for p in cmp_['pairs'] if p['a'] == p['b']]
        self.assertEqual(len(same), 1)
        self.assertEqual(same[0]['verdict'], 'NOT_COMPARABLE')
        self.assertEqual(same[0]['reason'], 'SAME_READING')

    # ── ② 计数 ────────────────────────────────────────────────────

    def test_comparable_pair_count_is_zero_for_the_real_shape(self):
        """⚠ **实测形状：三个读数之间【可比的读数对 = 0】**。"""
        self.assertEqual(self._comparison()['comparable_pair_count'], 0)

    def test_comparable_pair_count_is_derived_not_hardcoded(self):
        """⚠ **计数必须【算出来】** —— ⚠ **写死 0 ⇒ 将来真有可比的对也会报 0**。"""
        cmp_ = self._comparison()
        self.assertEqual(
            cmp_['comparable_pair_count'],
            sum(1 for p in cmp_['pairs'] if p['verdict'] == 'COMPARABLE'))

    def test_live_and_static_counts(self):
        cmp_ = self._comparison()
        self.assertEqual(cmp_['live_count'], 1)
        self.assertEqual(cmp_['static_count'], 2)
        self.assertEqual(cmp_['verdict'], 'ONE_LIVE_TWO_STATIC')

    def test_empty_readings_is_not_readable(self):
        """⚠ **读不到 ≠ 0** —— ⚠ **空 ⇒ 「不可读」，不是「零个读数」**。"""
        cmp_ = self._comparison([])
        self.assertFalse(cmp_['readable'])
        self.assertEqual(cmp_['rows'], [])
        self.assertEqual(cmp_['comparable_pair_count'], 0)
        self.assertEqual(cmp_['brief_block'], [])

    # ── ③ 每行必须带成色 ──────────────────────────────────────────

    def test_rows_carry_kind_source_and_age(self):
        """⚠ **每个数必须带【成色 / 出处 / 年龄】** —— ⚠ **否则读者只看到三个数**。"""
        rows = {r['key']: r for r in self._comparison()['rows']}
        self.assertEqual(rows['ledger']['kind'], 'LIVE_YAML')
        self.assertEqual(rows['ledger']['source'],
                         'docs/plans/3y-bet-ledger.yaml')
        self.assertEqual(rows['objective_coverage']['kind'], 'SNAPSHOT_JSON')
        self.assertEqual(rows['objective_coverage']['age_days'], 33.9)
        self.assertEqual(rows['seven_domains']['kind'],
                         'HANDWRITTEN_MARKDOWN')

    def test_row_records_its_meaning(self):
        """⚠ **每个读数必须说清【量的到底是什么】**。"""
        meanings = {r['key']: r['meaning'] for r in self._comparison()['rows']}
        self.assertEqual(meanings['ledger'], '工程产出量')
        self.assertEqual(meanings['objective_coverage'], '能力达成度')
        self.assertEqual(meanings['seven_domains'], '基建成熟度')

    def test_row_shows_numerator_over_denominator(self):
        """⚠ **一个数离开分母就没有意义**（推广规则第一百零八版）。"""
        rows = {r['key']: r for r in self._comparison()['rows']}
        self.assertEqual(rows['ledger']['numerator'], 554)
        self.assertEqual(rows['ledger']['denominator'], 563)
        self.assertEqual(rows['objective_coverage']['numerator'], 438)
        self.assertEqual(rows['objective_coverage']['denominator'], 441)
        self.assertIn('554 / 563', rows['ledger']['value_text'])
        self.assertIn('438 / 441', rows['objective_coverage']['value_text'])

    def test_only_live_readings_are_usable_as_of_now(self):
        """⚠ **快照不许被当成「现在还能用的数」**。"""
        rows = {r['key']: r for r in self._comparison()['rows']}
        self.assertTrue(rows['ledger']['usable_as_of_now'])
        self.assertFalse(rows['objective_coverage']['usable_as_of_now'])
        self.assertFalse(rows['seven_domains']['usable_as_of_now'])

    def test_every_row_carries_pair_notes(self):
        """⚠ **不标可比性 ⇒ 读者就会拿去相减**（⚠ **每一行都要说清与谁不能比**）。"""
        cmp_ = self._comparison()
        for row in cmp_['rows']:
            self.assertTrue(row['pair_notes'],
                            '⚠ **「%s」这一行没有可比性标注' % row['key'])

    # ── ④ 可直抄块（给 brief 的生产者） ────────────────────────────

    def test_brief_block_has_one_line_per_reading(self):
        cmp_ = self._comparison()
        lines = [l for l in cmp_['brief_block'] if l.startswith('【')]
        self.assertEqual(len(lines), 3, '⚠ **并列块必须每个读数一行**')

    def test_brief_block_line_carries_meaning_and_provenance(self):
        line = [l for l in self._comparison()['brief_block']
                if l.startswith('【工程产出量】')][0]
        self.assertIn('docs/plans/3y-bet-ledger.yaml', line)
        self.assertIn('LIVE_YAML', line)
        self.assertIn('554 / 563', line)

    def test_brief_block_marks_static_readings_as_stale(self):
        line = [l for l in self._comparison()['brief_block']
                if l.startswith('【能力达成度】')][0]
        self.assertIn('停更', line)
        self.assertIn('33.9', line)

    def test_brief_block_does_not_repeat_the_meaning_in_the_label(self):
        """⚠ **同一句话里出现两次同一个词 ⇒ 读者要自己消歧**（⚠ **标签已含口径名**）。"""
        line = [l for l in self._comparison()['brief_block']
                if l.startswith('【工程产出量】')][0]
        self.assertNotIn('台账 = 工程产出量', line)
        self.assertIn('台账:', line)

    def test_brief_block_warns_when_no_comparable_pair(self):
        warn = [l for l in self._comparison()['brief_block']
                if '可比的读数对 = 0' in l]
        self.assertEqual(len(warn), 1,
                         '⚠ **可比的读数对 = 0 ⇒ 必须明写「不许相减」**')

    def test_brief_block_has_no_warning_when_a_comparable_pair_exists(self):
        readings = self._readings()
        for r in readings:
            r.pop('same_source_as_ledger', None)
        cmp_ = self._comparison(readings, meanings={
            'ledger': '能力达成度', 'objective_coverage': '能力达成度',
            'seven_domains': '基建成熟度'})
        warn = [l for l in cmp_['brief_block'] if '可比的读数对 = 0' in l]
        self.assertEqual(warn, [],
                         '⚠ **真有可比的对 ⇒ 不许再喊「一律不许相减」**')

    # ── ⑤ 接线：探针真的把它挂上、真的渲染出来 ────────────────────

    def _report(self):
        bets = PROBE.parse_ledger_bets(LEDGER_YAML)
        stats = PROBE.ledger_window_stats(bets)
        return {
            'calendar': PROBE.audit_calendar(BLUEPRINT, {}, datetime(2026, 10, 25)),
            'readings': PROBE.audit_readings(
                bets, stats, AGENT_BRIEF, ROADMAP,
                'docs/plans/3y-bet-ledger.yaml', '/tmp/agent-brief.json', None),
            'entry': PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                '/x/panorama-collect.py', '', None, '/usr/bin:/bin', None),
        }

    def test_comparison_is_attached_to_audit_readings(self):
        report = self._report()
        self.assertIn('comparison', report['readings'])
        cmp_ = report['readings']['comparison']
        self.assertTrue(cmp_['readable'])
        self.assertEqual(cmp_['comparable_pair_count'], 0)

    def test_render_shows_the_parallel_block(self):
        text = PROBE.render(self._report())
        self.assertIn('▦ **并列**', text)
        self.assertIn('可比的读数对 = 0', text)
        self.assertIn('不可比', text)



PLIST_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>%(label)s</string>
    <key>ProgramArguments</key>
    <array>
        <string>%(python)s</string>
        <string>%(script)s</string>
    </array>
    <key>StartInterval</key>
    <integer>1800</integer>
</dict>
</plist>
"""


class TestLaunchdVerdict(unittest.TestCase):
    """launchd 分支的判定 —— 2026-10-26 修。

    ⚠ **修之前**：`scan_launchd_plists()` 只做文本匹配，不解析 `ProgramArguments`
    ⇒ 调用方拿不到 command ⇒ chain 恒空 ⇒ `writes_target` 恒 False
    （→ `SCHEDULED_BUT_WRONG_ARTIFACT`）、解释器恒 UNKNOWN
    （→ `SCHEDULED_BUT_INTERPRETER_UNKNOWN`）⇒ **任何 launchd 方案都读不出绿**。
    本组测试全部**注入式**：临时目录 + 假解释器 + 现造的 plist，不依赖本机 launchd。
    """

    LABEL = 'com.x.agent-brief-materialize'

    def _fixture(self, tmp, *, python_version='Python 3.13.0', script_source=None):
        fakebin = os.path.join(tmp, 'fakebin')
        python = _fake_python(fakebin, version=python_version)
        producer_dir = os.path.join(tmp, 'bin', 'panorama')
        os.makedirs(producer_dir, exist_ok=True)
        producer = _write(os.path.join(producer_dir, 'panorama-collect.py'),
                          script_source or PRODUCER_SOURCE)
        plist_dir = os.path.join(tmp, 'LaunchAgents')
        os.makedirs(plist_dir, exist_ok=True)
        _write(os.path.join(plist_dir, self.LABEL + '.plist'),
               PLIST_TEMPLATE % {'label': self.LABEL, 'python': python,
                                 'script': producer})
        return python, producer, plist_dir

    def test_launchd_program_arguments_are_parsed(self):
        """plist 的 Label 与 ProgramArguments 必须被解析出来。"""
        with tempfile.TemporaryDirectory() as tmp:
            _python, producer, plist_dir = self._fixture(tmp)
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                producer, '', plist_dir, os.path.join(tmp, 'fakebin'), None)
            entry = report['scheduled_entries'][0]
            self.assertEqual(entry['source'], 'launchd')
            self.assertEqual(entry['schedule'], self.LABEL)
            self.assertIsNotNone(entry['command'])
            self.assertIn('panorama-collect.py', entry['command'])
            self.assertTrue(entry['chain'], 'launchd 条目必须能追出脚本链')

    def test_launchd_entry_reaches_scheduled_ok(self):
        """链路完整时 launchd 条目必须能读出绿（修之前永远读不出）。"""
        with tempfile.TemporaryDirectory() as tmp:
            _python, producer, plist_dir = self._fixture(tmp)
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                producer, '', plist_dir, os.path.join(tmp, 'fakebin'), None)
            self.assertEqual(report['scheduler_verdict'], 'SCHEDULED')
            self.assertEqual(report['interpreter_verdict'], 'OK')
            self.assertEqual(report['verdict'], 'SCHEDULED_OK')
            self.assertTrue(report['writes_target_artifact'])
            self.assertEqual(report['required_python']['minor'], 11)

    def test_broken_plist_is_recorded_but_never_green(self):
        """plist 坏掉 ⇒ 条目仍被记录（证据不丢），但**判不可判**，不冒充绿。"""
        with tempfile.TemporaryDirectory() as tmp:
            plist_dir = os.path.join(tmp, 'LaunchAgents')
            os.makedirs(plist_dir, exist_ok=True)
            _write(os.path.join(plist_dir, 'com.x.plist'),
                   '<string>/x/bin/panorama/panorama-collect.py</string>\n')
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                '/x/bin/panorama/panorama-collect.py', '', plist_dir,
                '/usr/bin:/bin', None)
            self.assertEqual(len(report['scheduled_entries']), 1)
            self.assertNotEqual(report['verdict'], 'SCHEDULED_OK')

    def test_best_entry_wins_over_a_shadowed_bad_crontab(self):
        """⚠ **顺序即真相**的老毛病：一条坏 crontab 能遮住一条好 launchd。

        修之前只看 `scheduled[0]`（crontab 先入列）⇒ 好条目永远轮不到。
        """
        with tempfile.TemporaryDirectory() as tmp:
            _python, producer, plist_dir = self._fixture(tmp)
            other_dir = os.path.join(tmp, 'other')
            os.makedirs(other_dir, exist_ok=True)
            other = _write(os.path.join(other_dir, 'other_job.py'),
                           '# 提到 panorama-collect，但写的是别的文件\n'
                           'OUT = Path("other.json")\n')
            crontab = '*/5 * * * * cd %s && python3 other_job.py\n' % other_dir
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                producer, crontab, plist_dir, os.path.join(tmp, 'fakebin'), None)
            self.assertEqual(len(report['scheduled_entries']), 2)
            self.assertEqual(report['verdict'], 'SCHEDULED_OK')
            self.assertEqual(len(report['entry_verdicts']), 2)

    def test_launchd_entry_with_old_interpreter_is_too_old(self):
        """解释器太老必须判 TOO_OLD —— 不能因为「有调度」就放行。"""
        with tempfile.TemporaryDirectory() as tmp:
            _python, producer, plist_dir = self._fixture(
                tmp, python_version='Python 3.9.6')
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                producer, '', plist_dir, os.path.join(tmp, 'fakebin'), None)
            self.assertEqual(report['interpreter_verdict'], 'TOO_OLD')
            self.assertEqual(report['verdict'],
                             'SCHEDULED_BUT_INTERPRETER_TOO_OLD')

    def test_required_python_comes_from_the_script_that_writes_the_artifact(self):
        """版本要求取自「真正写这个产物的那一跳」，而不是只认文件名匹配。"""
        with tempfile.TemporaryDirectory() as tmp:
            fakebin = os.path.join(tmp, 'fakebin')
            python = _fake_python(fakebin, version='Python 3.13.0')
            runner_dir = os.path.join(tmp, 'runner')
            os.makedirs(runner_dir, exist_ok=True)
            runner = _write(os.path.join(runner_dir, 'agent-brief-materialize.py'),
                            'from datetime import UTC\n'
                            'OUT_DIR = Path("/x")\n'
                            'AGENT_BRIEF_JSON = OUT_DIR / "agent-brief.json"\n')
            plist_dir = os.path.join(tmp, 'LaunchAgents')
            os.makedirs(plist_dir, exist_ok=True)
            _write(os.path.join(plist_dir, self.LABEL + '.plist'),
                   PLIST_TEMPLATE % {'label': self.LABEL, 'python': python,
                                     'script': runner})
            report = PROBE.audit_entry(
                AGENT_BRIEF, '/tmp/agent-brief.json', PRODUCER_SOURCE,
                '/x/bin/panorama/panorama-collect.py', '', plist_dir,
                os.path.join(tmp, 'fakebin'), None)
            self.assertEqual(report['required_python']['minor'], 11)
            self.assertEqual(report['required_python']['because'],
                             'from datetime import UTC')
            self.assertEqual(report['verdict'], 'SCHEDULED_OK')



class TestProducerJudgment(unittest.TestCase):
    """⚠⚠⚥⚠⚣ **§5.110：生产侧判据** —— 「产它的那一环还活着吗」。

    ⚠⚠⚥ **为什么必须有这一组**：⚠ **那 2.8 天里 `entry.verdict` 一直是 `SCHEDULED_OK`**
    ⇒ ⇒ ⚠ **「有调度」与「生产方活着」是两件事**
    ⇒ ⇒ ⚠ **搬运侧（republisher）一直是绿的，却搬着一份冻住的数据**
    ⇒ ⇒ ⚠⚠⚥ **⇒ 假绿** ⇒ ⇒ **⇒ 这一组就是把它变成机器判据**。
    """

    NOW = datetime(2026, 10, 26, 19, 0, 0, tzinfo=timezone.utc)

    def _revision(self, root, rev_id, data_time, minutes_ago=10):
        d = os.path.join(root, rev_id)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'agent-brief.json'), 'w') as fh:
            json.dump({'generated_at': data_time,
                       'provenance': {'data_generated_at': data_time}}, fh)
        stamp = (self.NOW.timestamp() - minutes_ago * 60)
        os.utime(d, (stamp, stamp))
        return d

    def _brief(self, revisions_dir):
        return {'provenance': {'source_path': os.path.join(
            revisions_dir, 'rev1', 'agent-brief.json')}}

    # ── ① 冻结：revision 在走、内容没走 ──
    def test_frozen_when_every_revision_carries_the_same_data_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(6):
                self._revision(root, 'rev%d' % i, '2026-10-23T22:44:45Z',
                               minutes_ago=5 * i)
            out = PROBE.audit_producer(self._brief(root), now=self.NOW)
            self.assertEqual(out['verdict'], 'PRODUCER_FROZEN')
            self.assertEqual(out['frozen'], 1)
            self.assertEqual(out['distinct_data_times'], 1)
            self.assertEqual(out['revisions_in_window'], 6)

    # ── ② 活着：数据时间在前进 ──
    def test_alive_when_the_data_time_advances(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(6):
                self._revision(root, 'rev%d' % i,
                               '2026-10-26T18:%02d:00Z' % (10 + i * 5),
                               minutes_ago=5 * i)
            out = PROBE.audit_producer(self._brief(root), now=self.NOW)
            self.assertEqual(out['verdict'], 'PRODUCER_ALIVE')
            self.assertEqual(out['frozen'], 0)
            self.assertGreaterEqual(out['distinct_data_times'], 2)

    # ── ③ ⚠⚠⚥ **不许拿「续期时刻」当判据** ──
    def test_the_carrier_mtime_must_not_be_used_as_the_criterion(self):
        """⚠⚠⚥ **搬运侧每 5 分钟重新包一层 ⇒ 目录 mtime 一直在走**。

        ⇒ ⇒ ⚠ **若拿 mtime 当「数据在前进」的证据 ⇒ 「数据冻结」会被看成「一切正常」**
        ⇒ ⇒ ⚠ **这正是那 2.8 天的假绿形状** ⇒ ⇒ ⚠ **判据必须是【内容里的数据时间】**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(8):
                self._revision(root, 'rev%d' % i, '2026-10-23T22:44:45Z',
                               minutes_ago=5 * i)
            out = PROBE.audit_producer(self._brief(root), now=self.NOW)
            self.assertEqual(out['verdict'], 'PRODUCER_FROZEN')
            self.assertEqual(out['frozen'], 1)
            # ⇒ ⇒ ⚠ **目录 mtime 明明是新的（8 个都在窗口里）⇒ 仍判冻结**
            self.assertEqual(out['revisions_in_window'], 8)

    # ── ④ 整条链在窗口内一声不吭 ──
    def test_stalled_when_no_revision_was_published_in_the_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(3):
                self._revision(root, 'rev%d' % i, '2026-10-26T10:00:00Z',
                               minutes_ago=600 + i)
            out = PROBE.audit_producer(self._brief(root), now=self.NOW)
            self.assertEqual(out['verdict'], 'PRODUCER_STALLED')
            self.assertEqual(out['frozen'], 1)
            self.assertEqual(out['revisions_in_window'], 0)

    # ── ⑤ 没有 provenance ⇒ 不可判（不是「活着」，也不是「冻结」）──
    def test_unknown_when_the_brief_carries_no_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = PROBE.audit_producer({'generated_at': '2026-10-26T18:00:00Z'},
                                       now=self.NOW)
            self.assertEqual(out['verdict'], 'UNKNOWN')
            self.assertIsNone(out['frozen'])
            self.assertIn('不可判', out['reason'])

    # ── ⑥ revision 目录从产物自己定位（不写死路径）──
    def test_revisions_dir_is_located_from_the_brief_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(4):
                self._revision(root, 'rev%d' % i,
                               '2026-10-26T18:%02d:00Z' % (10 + i * 5),
                               minutes_ago=5 * i)
            out = PROBE.audit_producer(self._brief(root), now=self.NOW)
            self.assertEqual(out['revisions_dir'], root)
            self.assertEqual(out['verdict'], 'PRODUCER_ALIVE')

    # ── ⑦ 接线层：即使一条调度都没有，生产侧判据也必须在 ──
    def test_entry_keeps_the_producer_judgment_without_any_scheduler(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, 'revisions')
            os.makedirs(root)
            for i in range(4):
                self._revision(root, 'rev%d' % i, '2026-10-23T22:44:45Z',
                               minutes_ago=5 * i)
            plist_dir = os.path.join(tmp, 'LaunchAgents')
            os.makedirs(plist_dir, exist_ok=True)
            report = PROBE.audit_entry(
                self._brief(root), '/tmp/agent-brief.json', None,
                '/x/bin/panorama/panorama-collect.py', '', plist_dir,
                os.path.join(tmp, 'fakebin'), self.NOW, revisions_dir=root)
            self.assertEqual(report['verdict'], 'NO_SCHEDULER')
            # ⚠⚠⚥ **早退路径不许把生产侧的洞吞掉**
            self.assertEqual(report['producer']['verdict'], 'PRODUCER_FROZEN')
            self.assertEqual(report['producer_frozen'], 1)

    # ── ⑧ 白名单与声明面 ──
    def test_the_metric_is_declared_on_the_whitelist(self):
        self.assertIn('planning.producer_frozen', PROBE.DECLARED_METRICS)
        self.assertEqual(PROBE.DECLARED_METRICS['planning.producer_frozen'],
                         ('entry', 'producer_frozen'))

    # ⚠⚠⚥⚠§ **§5.111：机器身份【必须注入】** ——
    #   ⇒ ⇒ ⚠ **不注入 ⇒ 声明面只认「机器名 == 本机 hostname」的那几行**
    #   ⇒ ⇒ ⚠⚠⚥ **CI runner 的 hostname 不是 `Mac-mini` ⇒ 声明被过滤掉
    #   ⇒ ⇒ ⚠ 声明面变空 ⇒ 断言「取不到这条指标」⇒ **本地绿、CI 红**
    #   ⇒ ⇒ ⚠ **本地绿只是因为本机刚好叫 `Mac-mini`** ⇒ ⇒ ⚠ **假绿**
    #   ⇒ ⇒ ✅ **⇒ 用一个跟宿主无关的哨兵名**（⚠ **一注入就证明它不依赖宿主**）
    TEST_NODE = 'TEST-NODE'

    def test_declared_section_reads_the_metric(self):
        """⚠ **声明面能取到它**（⚠ **不然这条判据就接不进「方案声明 vs 本机读数」**）。"""
        with tempfile.TemporaryDirectory() as tmp:
            plan = os.path.join(tmp, 'plan.md')
            with open(plan, 'w') as fh:
                # ⚠ **§0.1 是三级标题**（`### 0.1`）⇒ 合成文档必须照抄这个层级
                fh.write('# 方案\n\n### 0.1 底片\n\n'
                         '| 角度 | 读数 | 声明 |\n|---|---|---|\n'
                         '| **§4.7** | 入口层 | 〔机检 `planning.producer_frozen=0` '
                         '@%s〕 |\n\n## 结束\n' % self.TEST_NODE)
            report = {'entry': {'producer_frozen': 0},
                      'calendar': {}, 'readings': {}}
            out = PROBE.declared_section(report, plan, node=self.TEST_NODE)
            checks = {c['path']: c for c in out['checks']}
            self.assertIn('planning.producer_frozen', checks)
            self.assertEqual(checks['planning.producer_frozen']['state'], 'MATCH')

    def test_declared_section_ignores_a_declaration_of_another_machine(self):
        """⚠ **注入的机器身份必须真的起作用** —— ⚠ **别台的声明不许被算成本机的**。

        ⚠ **否则「注入」只是装饰**：⚠ **注入什么都能过** ⇒ ⇒ ⚠ **这条断言就没有牙**
        ⇒ ⇒ ⚠ **所以要有一条【负对照】**：⚠ **换个机器名 ⇒ 那条声明就不算数**
        """
        with tempfile.TemporaryDirectory() as tmp:
            plan = os.path.join(tmp, 'plan.md')
            with open(plan, 'w') as fh:
                fh.write('# 方案\n\n### 0.1 底片\n\n'
                         '| 角度 | 读数 | 声明 |\n|---|---|---|\n'
                         '| **§4.7** | 入口层 | 〔机检 `planning.producer_frozen=0` '
                         '@%s〕 |\n\n## 结束\n' % self.TEST_NODE)
            report = {'entry': {'producer_frozen': 0},
                      'calendar': {}, 'readings': {}}
            out = PROBE.declared_section(report, plan, node='别的机器')
            checks = {c['path']: c for c in out['checks']}
            self.assertNotIn('planning.producer_frozen', checks)



# ⚠⚠⚥⚠▣ **§5.150：Apple 宽松 / expat 严格 —— 那一个 plist 的形状**

def apple_lenient_plist_bytes(payload):
    """⚠ **一个【Apple 宽松】的 plist**（⚠ 声明 · DOCTYPE · `<plist>` 属性三处都不带引号）。

    ⚠⚠⚥ **⚠ 这就是真机上那一个的形状**（⚠ `com.local.studio-bridge.plist`）
    ⇒ ⇒ **Apple 的解析器接受它**（⚠ `plutil -lint` = OK · ⚠ launchd 正在跑它）
    ⇒ ⇒ **Python 的 expat 不接受**
    ⇒ ⇒ ⇒ **⇒ 所以夹具必须真的长这样**（⚠ §5.115：夹具必须像它要抓的那个形状）
    """
    canonical = plistlib.dumps(payload, fmt=plistlib.FMT_XML).decode('utf-8')
    canonical = canonical.replace(
        '<?xml version="1.0" encoding="UTF-8"?>', '<?xml version=1.0 encoding=UTF-8?>')
    canonical = canonical.replace(
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">',
        '<!DOCTYPE plist PUBLIC -//Apple//DTD PLIST 1.0//EN '
        'http://www.apple.com/DTDs/PropertyList-1.0.dtd>')
    canonical = canonical.replace('<plist version="1.0">', '<plist version=1.0>')
    return canonical.encode('utf-8')


class TestAppleLenientPlist(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.150：读法必须【像 launchd 一样宽松】**（⚠ 而且**不许崩**）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa100-plist-')
        self.addCleanup(__import__('shutil').rmtree, self.tmp, True)

    def _write(self, name, blob):
        path = os.path.join(self.tmp, name)
        with io.open(path, 'wb') as fh:
            fh.write(blob)
        return path

    def test_the_apple_lenient_plist_is_read(self):
        """⚠⚠⚥ **那三处不带引号的写法 ⇒ ⇒ 读得动**（⚠ 读出来的值必须逐字对）。"""
        payload = {'Label': 'com.local.studio-bridge',
                   'ProgramArguments': ['/usr/bin/python3', '/tmp/tcp-bridge.py']}
        path = self._write('lenient.plist', apple_lenient_plist_bytes(payload))
        read = READER.read_plist(path)
        self.assertEqual(read['state'], 'OK')
        self.assertGreater(read['repaired'], 0, '⚠ 这一件没有被补过 ⇒ ⇒ 形状没对上')
        self.assertEqual(read['data']['Label'], payload['Label'])
        self.assertEqual(READER.program_arguments(read['data']), payload['ProgramArguments'])

    def test_a_binary_plist_is_never_touched(self):
        """⚠ **二进制 plist 一个字节都不许碰**（⚠ `repaired` 必须是 0）。"""
        payload = {'Label': 'com.local.binary', 'ProgramArguments': ['/bin/true']}
        path = self._write('binary.plist', plistlib.dumps(payload, fmt=plistlib.FMT_BINARY))
        read = READER.read_plist(path)
        self.assertEqual(read['state'], 'OK')
        self.assertEqual(read['repaired'], 0)
        self.assertEqual(read['data']['Label'], payload['Label'])

    def test_a_missing_plist_is_missing_not_unreadable(self):
        """⚠⚠⚥ **三态不许折**（⚠ 读不到 ≠ 坏掉 ⇒ ⇒ 调用方要能分开）。"""
        read = READER.read_plist(os.path.join(self.tmp, 'nope.plist'))
        self.assertEqual(read['state'], 'MISSING')

    def test_a_genuinely_broken_plist_is_unreadable_and_does_not_raise(self):
        """⚠⚠⚥⚠▣ **读不动 ⇒ ⇒ 报【不可判】，不许抛**（⚠ 抛出去 ⇒ ⇒ 整条读数链崩掉）。"""
        path = self._write('broken.plist', b'<?xml version="1.0"?><plist><dict>')
        read = READER.read_plist(path)
        self.assertEqual(read['state'], 'UNREADABLE')
        self.assertTrue(read.get('error'))

    def test_the_probe_scans_a_launchd_dir_containing_a_lenient_plist(self):
        """⚠⚠⚥⚠▣ **⚠ 真机上崩的就是这一条**（⚠ 一个 plist 把整条规划链的读数带崩）。

        ⚠ **旧读法会在这里抛 `ExpatError`** ⇒ ⇒ ⇒ **这一条就是那个崩溃的钉子**
        """
        payload = {'Label': 'com.local.studio-bridge',
                   'ProgramArguments': ['/usr/bin/python3', '/tmp/tcp-bridge.py']}
        self._write('com.local.studio-bridge.plist', apple_lenient_plist_bytes(payload))
        hits = PROBE.scan_launchd_plists(self.tmp, ['tcp-bridge.py'])
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['label'], payload['Label'])
        self.assertIn('tcp-bridge.py', hits[0]['command'])

    def test_the_probe_survives_a_launchd_dir_with_a_broken_plist(self):
        """⚠⚠⚥ **坏件不许让扫描崩掉**（⚠ 那一件判不可判，其余照常扫）。"""
        payload = {'Label': 'com.local.ok', 'ProgramArguments': ['/bin/true']}
        self._write('com.local.ok.plist', plistlib.dumps(payload, fmt=plistlib.FMT_XML))
        self._write('com.local.broken.plist', b'<?xml version="1.0"?><plist><dict>')
        hits = PROBE.scan_launchd_plists(self.tmp, ['ok'])
        self.assertTrue(any(h['label'] == 'com.local.ok' for h in hits))


class TestPlistReaderIsTheOnlyImplementation(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.150：「唯一实现不许复制」**（⚠ 读 plist 的地方只许走共享那份）。"""

    def _callers(self):
        """⚠ **仓内 `scripts/` 下所有调用 `plistlib.load` / `loads` 的地方**（⚠ AST 扫 ⇒ ⇒ 不靠文本）。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        scripts_dir = os.path.join(root, 'scripts')
        shared = os.path.join(scripts_dir, '_plist_reader.py')
        found = []
        for dirpath, dirnames, filenames in os.walk(scripts_dir):
            dirnames[:] = [d for d in dirnames if d != '__pycache__']
            for fn in sorted(filenames):
                if not fn.endswith('.py'):
                    continue
                path = os.path.join(dirpath, fn)
                if os.path.abspath(path) == os.path.abspath(shared):
                    continue
                with io.open(path, encoding='utf-8') as fh:
                    tree = ast.parse(fh.read(), filename=path)
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    func = node.func
                    if not isinstance(func, ast.Attribute):
                        continue
                    if func.attr not in ('load', 'loads'):
                        continue
                    if not isinstance(func.value, ast.Name) or func.value.id != 'plistlib':
                        continue
                    found.append(os.path.relpath(path, root))
        return found

    def test_no_other_script_reads_a_plist_on_its_own(self):
        """⚠⚠⚥⚠▣ **仓内不许有第二份 plist 读法**（⚠ 否则那三处偏离会各修各的）。"""
        self.assertEqual(self._callers(), [],
                         '⚠ 这些地方还在自己读 plist ⇒ ⇒ 应改走 scripts/_plist_reader.py')

    def test_the_shared_reader_is_registered_in_the_contract_table(self):
        """⚠ **共享实现必须在契约表里登记**（⚠ 路径型 token 都得登记 ⇒ ⇒ 它也不例外）。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with io.open(os.path.join(root, 'AGENTS.md'), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/_plist_reader.py', text)

    def test_the_shared_reader_never_writes_to_the_plist(self):
        """⚠⚠⚥ **⚠ 归一化只在内存里做**（⚠ **不许写盘** ⇒ ⇒ 盘上那一件一个字都不动）。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with io.open(os.path.join(root, 'scripts', '_plist_reader.py'), encoding='utf-8') as fh:
            source = fh.read()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                name = getattr(func, 'attr', getattr(func, 'id', ''))
                if name in ('write', 'writelines', 'dump', 'dumps'):
                    self.fail('⚠ 共享读取器不许写文件 ⇒ ⇒ 发现 %s' % name)

    def test_the_plist_reader_mutation_layer_is_registered(self):
        """⚠⚠⚥ **层不许被悄悄摘掉**（⚠ 照 §5.146 那层的惯例 ⇒ ⇒ 摘掉要看得见）。"""
        harness = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'scripts', 'mutation_harness.py')
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5146_MUTS', text)
        self.assertIn("'s5146'", text)



class TestProgramArgumentsNoneVsEmpty(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.150：「读不到」不许折成「空的」**（⚠ 那两个数在判据里不是一回事）。"""

    def test_a_missing_program_arguments_is_none_not_an_empty_list(self):
        """⚠⚠⚥ **没有 `ProgramArguments` ⇒ ⇒ `None`**（⚠ 不许折成 `[]` ⇒ ⇒ 调用方要能分开）。"""
        self.assertIsNone(READER.program_arguments({'Label': 'com.local.x'}))

    def test_an_empty_program_arguments_is_none_too(self):
        """⚠ **空的 `ProgramArguments` ⇒ ⇒ 也是 `None`**（⚠ 那一条 launchd 压根没写命令）。"""
        self.assertIsNone(READER.program_arguments({'Label': 'com.local.x',
                                                    'ProgramArguments': []}))

    def test_a_non_dict_is_none(self):
        """⚠ **读到的东西不是 dict ⇒ ⇒ `None`**（⚠ 那不是一份 plist）。"""
        self.assertIsNone(READER.program_arguments(['not', 'a', 'dict']))


if __name__ == '__main__':
    unittest.main()

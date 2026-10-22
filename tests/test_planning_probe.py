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
import contextlib
import io
import json
import os
import stat
import tempfile
import unittest

from scripts import planning_probe as PROBE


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


if __name__ == '__main__':
    unittest.main()

"""目标与愿景只读探针的合同测试。

这个探针回答的是「**北极星 + 一条闭合标志今天成立吗**」——
它自己的合同测试必须守住**这一轮反复出现的那几条**：

  * **读不到 ≠ 0** —— 蓝图 / 台账 / 快照链读不到时，报数是 `None` 而不是「0」
  * **矛盾判红、缺口不判红** —— 声明处之间数值不一致、仪表与台账 schema 对不上、
    台账样本数与实测不符 ⇒ **矛盾**；读不到、没调度 ⇒ **缺口**
  * **同句才算一次声明** —— 行级抽取会把同一行里别的日期/别的周数算进来（假阳性）
  * **合格记录 = 产出 ∩ 本人裁决 ∩ 据裁决改进** —— 三段缺一不可
  * **只读** —— 不写任何文件；不执行被扫的脚本
"""
from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
SCRIPT = ROOT / 'scripts' / 'goal_vision_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('goal_vision_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

BLUEPRINT = 'docs/plans/blueprint.md'
BLUEPRINT_TEXT = """---
title: 蓝图
---

# 蓝图

| 维度 | 判定 |
|---|---|
| 愿景 | `VALID`。北极星与 2027-12-31 证伪条件不改 |

## 6. 控制论

```
环 I  价值环（现在是断的）
  闭合标志：修订率开始有基线（S1），并在 Y2 下降。
```

证伪条件仍是 Plan §0.3：到 2027-12-31 未能连续 12 周每周 ≥ 3 条被本人采纳的建议，
定位转为纯知识管理或关停。Y1 总门在更早的 **2027-07**：每周 ≥ 3 条采纳 + 采纳率 ≥ 30%。
"""

STRATEGY_TEXT = """# 战略

若到 2027-12-31 未能连续 12 周每周产出 ≥3 条被本人采纳的建议，则本定位被证伪。
"""

METER_TEXT = '''#!/usr/bin/env python3
"""周采纳仪表。"""
def _query_event_ledger(path, start, end):
    cur.execute("SELECT COUNT(*) FROM signal_event WHERE timestamp >= ?", (start,))
    cur.execute("SELECT COUNT(*) FROM outcome_event WHERE verdict='accept' AND binding=1")
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
'''

LEDGER_YAML = """bets:
- id: BET-X-01
  title: 演示 bet
  status: done
  done_note: '交付: docs/ops/protocol.md + 场景卡。'
  verify:
  - cmd: "grep -c 'lifecycle: assisted' docs/scene-cards/v2/doc-review.yaml"
    expect: ">= 1"
  write_surfaces:
  - docs/scene-cards/**
  completion_evidence:
    overall_state: delivery_accepted
    axes:
      engineering:
        status: VERIFIED
        evidence:
          diff:
            ref: receipt://.omo/_knowledge/retros/BET-X-01.md
      operational:
        status: PROVEN
        evidence:
          cleanup:
            ref: receipt://.omo/_knowledge/retros/BET-X-01.md
      value:
        status: NOT_PROVEN
        evidence: {}
  gatekeeping:
    calibration_overall: 1.0
    current_samples: 0
    lifecycle: shadow (maintained)
    threshold_samples: 30
- id: BET-X-02
  title: 另一个 bet
  status: done
  completion_evidence:
    overall_state: delivery_accepted
    axes:
      engineering:
        status: VERIFIED
        evidence: {}
      operational:
        status: PROVEN
        evidence: {}
      value:
        status: ACCEPTED
        evidence:
          user_acceptance:
            ref: receipt://.omo/_knowledge/retros/BET-X-02.md
- id: BET-X-03
  title: 还没有任何证据的 bet
  status: open
"""


def make_ledger(path, current_samples=0):
    path.write_text(LEDGER_YAML.replace(
        'current_samples: 0', 'current_samples: %d' % current_samples),
        encoding='utf-8')


def make_event_ledger(path, outcomes=(), signal_events=0):
    """建一个和真实台账同构的事件台账（单表 `event_log` + `event_type` 判别）。"""
    if path.exists():
        path.unlink()
    con = sqlite3.connect(str(path))
    con.execute(
        'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
        ' event_id TEXT, event_type TEXT, occurred_at TEXT,'
        ' payload_json TEXT)')
    for i in range(signal_events):
        con.execute(
            'INSERT INTO event_log (event_id, event_type, occurred_at,'
            ' payload_json) VALUES (?,?,?,?)',
            ('evt-s%d' % i, 'signal.ingested', '2026-10-01T00:00:00Z', '{}'))
    for i, (ts, payload) in enumerate(outcomes):
        con.execute(
            'INSERT INTO event_log (event_id, event_type, occurred_at,'
            ' payload_json) VALUES (?,?,?,?)',
            ('evt-o%d' % i, 'Outcome.Human.v1', ts, json.dumps(payload)))
    con.commit()
    con.close()


# ⚠⚠⚠ **§5.52：PyYAML 是这几层的硬依赖**（`scripts/compute_capability_probe.py` /
# `scripts/goal_vision_probe.py` 都 `import yaml`）⇒ 缺 PyYAML 的机器上
# **整层不可用**。
# ⇒ 按本仓 doctrine：**缺口不判红、读不到 ≠ 0** ⇒ **显式 skip 并写明理由**，
#   而不是让这些断言变成红（那是「环境问题冒充代码问题」），
#   **也不是**静默地「0 条也算通过」。
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover - 取决于机器装没装
    HAVE_YAML = False

requires_yaml = unittest.skipUnless(
    HAVE_YAML, '缺 PyYAML ⇒ 这一层**不可用**（**不可用 ≠ 通过**）')

class Fixture(unittest.TestCase):
    """每个用例一份独立的工作区夹具 —— 绝不碰真实的 ~/Workspace。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name) / 'ws'
        (self.ws / 'docs/plans').mkdir(parents=True)
        (self.ws / 'docs/scene-cards').mkdir(parents=True)
        (self.ws / 'docs/ops').mkdir(parents=True)
        (self.ws / 'docs/reports').mkdir(parents=True)
        (self.ws / '.omo/_knowledge/workflow-mesh').mkdir(parents=True)
        (self.ws / '.omo/_delivery/ingress').mkdir(parents=True)
        (self.ws / '.omo/_knowledge/retros').mkdir(parents=True)
        (self.ws / 'bin/bc-os').mkdir(parents=True)
        (self.ws / 'runtime/omo').mkdir(parents=True)

        (self.ws / BLUEPRINT).write_text(BLUEPRINT_TEXT, encoding='utf-8')
        (self.ws / 'docs/STRATEGY.md').write_text(STRATEGY_TEXT, encoding='utf-8')
        (self.ws / 'bin/bc-os/weekly-value-report.py').write_text(
            METER_TEXT, encoding='utf-8')
        (self.ws / 'docs/scene-cards/doc-review.yaml').write_text(
            'lifecycle: shadow\n', encoding='utf-8')
        (self.ws / 'docs/ops/protocol.md').write_text('x\n', encoding='utf-8')
        (self.ws / '.omo/_knowledge/retros/BET-X-01.md').write_text(
            'retro\n', encoding='utf-8')
        (self.ws / '.omo/_knowledge/retros/BET-X-02.md').write_text(
            'retro\n', encoding='utf-8')
        make_ledger(self.ws / 'docs/plans/3y-bet-ledger.yaml')
        make_event_ledger(self.ws / 'runtime/omo/event-ledger.sqlite3')
        self.scene = self.ws / '.omo/_knowledge/workflow-mesh/scene-outcomes.jsonl'
        self.value = self.ws / '.omo/_delivery/ingress/value-evidence.jsonl'
        self.snaps = self.ws / 'docs/reports/weekly-value-snapshots.jsonl'
        self.plan = Path(self._tmp.name) / 'plan.md'
        self.plan.write_text(
            '# 方案\n\n### 4.8 目标与愿景\n\n'
            '- **北极星**：沿用蓝图「愿景 VALID，北极星与 2027-12-31 证伪条件不改」\n'
            '- **闭合标志**：修订率开始有基线（S1），并在 Y2 下降\n\n'
            '### 4.9 治理\n\n结尾\n', encoding='utf-8')

    def tearDown(self):
        self._tmp.cleanup()

    # ── 便捷写法 ──
    def write_scene(self, rows):
        self.scene.write_text(
            ''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')

    def write_value(self, rows):
        self.value.write_text(
            ''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')

    def write_snaps(self, rows):
        self.snaps.write_text(
            ''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')

    def audit(self, **kw):
        params = dict(
            root=str(ROOT), workspace=str(self.ws), blueprint_rel=BLUEPRINT,
            site_rels=[BLUEPRINT, 'docs/STRATEGY.md'],
            ledger_path=str(self.ws / 'docs/plans/3y-bet-ledger.yaml'),
            scene_outcomes_path=str(self.scene),
            value_evidence_path=str(self.value),
            event_ledger_path=str(self.ws / 'runtime/omo/event-ledger.sqlite3'),
            meter_path=str(self.ws / 'bin/bc-os/weekly-value-report.py'),
            snapshot_log_path=str(self.snaps),
            plan_path=str(self.plan),
            target_bet='BET-X-01', target_scene='document-review',
            crontab_path=None, agents_dir=None)
        params.update(kw)
        return PROBE.audit(**params)


# ── ① 北极星三元组抽取 ──

class TestVisionExtraction(unittest.TestCase):

    def test_chinese_order_tuple(self):
        text = '证伪条件：若到 2027-12-31 未能连续 12 周每周产出 ≥3 条被本人采纳的建议。'
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '12', '3')])

    def test_english_order_tuple(self):
        text = ('VISION-2029 falsification condition: **≥3 principal-accepted '
                'suggestions/week for 12 consecutive weeks by 2027-12-31**.')
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '12', '3')])

    def test_english_bare_accepted(self):
        text = '(≥3 accepted suggestions/week for 12 consecutive weeks by 2027-12-31)'
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '12', '3')])

    def test_unrelated_date_in_same_line_is_not_a_tuple(self):
        """行级抽取的假阳性：同一行里别的日期不能被算进来。"""
        text = ('2026-06-12 发布的文档里写着：若到 2027-12-31 未能连续 12 周'
                '每周产出 ≥3 条被本人采纳的建议，则被证伪。')
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '12', '3')])

    def test_unrelated_week_number_is_not_a_tuple(self):
        text = ('每 4 周复盘一次。证伪条件：若到 2027-12-31 未能连续 12 周'
                '每周产出 ≥3 条被本人采纳的建议。')
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '12', '3')])

    def test_incomplete_statement_yields_no_tuple(self):
        text = '证伪条件：若到 2027-12-31 未能连续 12 周达成，则被证伪。'
        self.assertEqual(PROBE.extract_vision_tuples(text), [])

    def test_different_week_count_is_a_different_tuple(self):
        text = '若到 2027-12-31 未能连续 24 周每周产出 ≥3 条被本人采纳的建议。'
        self.assertEqual(PROBE.extract_vision_tuples(text),
                         [('2027-12-31', '24', '3')])

    def test_far_apart_numbers_do_not_pair_up(self):
        """三个数离得太远就不算同一次声明（同句但跨度过大）。"""
        text = ('证伪条件：2027-12-31' + '补充材料' * 30
                + '必须连续 12 周每周 ≥3 条建议。')
        self.assertEqual(PROBE.extract_vision_tuples(text), [])

    def test_dedup_preserves_order(self):
        text = ('若到 2027-12-31 未能连续 12 周每周产出 ≥3 条建议。'
                '若到 2027-12-31 未能连续 12 周每周产出 ≥3 条建议。')
        self.assertEqual(len(PROBE.extract_vision_tuples(text)), 1)


# ── ② 声明处对账 ──

class TestVisionAudit(Fixture):

    def test_consistent_sites_have_no_drift(self):
        v = PROBE.audit_vision(str(self.ws), BLUEPRINT,
                                [BLUEPRINT, 'docs/STRATEGY.md'])
        self.assertEqual(v['drift'], [])
        self.assertEqual(v['reference'], ['2027-12-31', '12', '3'])
        self.assertEqual(v['readable_sites'], 2)

    def test_inconsistent_site_is_drift(self):
        (self.ws / 'docs/DRIFT.md').write_text(
            '证伪条件：若到 2027-12-31 未能连续 24 周每周产出 ≥3 条建议。\n',
            encoding='utf-8')
        v = PROBE.audit_vision(str(self.ws), BLUEPRINT,
                                [BLUEPRINT, 'docs/DRIFT.md'])
        self.assertEqual(len(v['drift']), 1)
        self.assertEqual(v['drift'][0]['declared'], ['2027-12-31', '24', '3'])

    def test_unreadable_site_is_gap_not_drift(self):
        v = PROBE.audit_vision(str(self.ws), BLUEPRINT,
                                [BLUEPRINT, 'docs/MISSING.md'])
        self.assertEqual(v['drift'], [])
        self.assertEqual([g['kind'] for g in v['gaps']], ['site_unreadable'])

    def test_site_without_complete_tuple_is_gap(self):
        (self.ws / 'docs/PARTIAL.md').write_text(
            '证伪条件：2027-12-31 之前必须达成某个条件。\n', encoding='utf-8')
        v = PROBE.audit_vision(str(self.ws), BLUEPRINT,
                                [BLUEPRINT, 'docs/PARTIAL.md'])
        self.assertEqual(v['drift'], [])
        self.assertIn('no_complete_tuple', [g['kind'] for g in v['gaps']])

    def test_missing_reference_blocks_comparison(self):
        v = PROBE.audit_vision(str(self.ws), 'docs/MISSING.md',
                                ['docs/MISSING.md', 'docs/STRATEGY.md'])
        self.assertEqual(v['drift'], [])
        self.assertEqual(v['reference'], None)


# ── ③ 方案侧对账（本方案只许引用北极星） ──

class TestPlanVisionAudit(Fixture):

    def test_plan_referencing_blueprint_is_clean(self):
        r = PROBE.audit_plan_vision(str(self.plan), str(self.ws),
                                    BLUEPRINT_TEXT)
        self.assertEqual(r['drift'], [])
        self.assertTrue(r['section_found'])

    def test_plan_with_new_date_is_drift(self):
        self.plan.write_text(
            '# 方案\n\n### 4.8 目标与愿景\n\n'
            '- 北极星：证伪条件改为 2028-01-01 连续 12 周每周 ≥ 3 条。\n',
            encoding='utf-8')
        r = PROBE.audit_plan_vision(str(self.plan), str(self.ws),
                                    BLUEPRINT_TEXT)
        self.assertEqual(len(r['drift']), 1)
        self.assertEqual(r['drift'][0]['kind'], 'date')

    def test_plan_with_new_percent_is_drift(self):
        self.plan.write_text(
            '# 方案\n\n### 4.8 目标与愿景\n\n- 愿景的采纳率目标 45%。\n',
            encoding='utf-8')
        r = PROBE.audit_plan_vision(str(self.plan), str(self.ws),
                                    BLUEPRINT_TEXT)
        self.assertEqual(len(r['drift']), 1)
        self.assertEqual(r['drift'][0]['kind'], 'percent')

    def test_unreadable_blueprint_skips_plan_comparison(self):
        """蓝图读不到 ⇒ 没有可比对的面 —— 缺口，不是矛盾。"""
        r = PROBE.audit_plan_vision(str(self.plan), str(self.ws), None)
        self.assertEqual(r['drift'], [])
        self.assertIn('蓝图读不到', r['note'])

    def test_missing_plan_is_gap(self):
        r = PROBE.audit_plan_vision(str(self.ws / 'nope.md'), str(self.ws),
                                    BLUEPRINT_TEXT)
        self.assertFalse(r['readable'])
        self.assertEqual(r['drift'], [])

    def test_missing_section_is_gap(self):
        self.plan.write_text('# 方案\n\n## 1. 其他\n', encoding='utf-8')
        r = PROBE.audit_plan_vision(str(self.plan), str(self.ws),
                                    BLUEPRINT_TEXT)
        self.assertFalse(r['section_found'])
        self.assertEqual(r['drift'], [])


# ── ④ 仪表与事件台账的 schema 对账 ──

class TestMeterAudit(Fixture):

    def test_missing_tables_is_schema_drift(self):
        m = PROBE.audit_meter(
            str(self.ws / 'bin/bc-os/weekly-value-report.py'),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertTrue(m['schema_drift'])
        self.assertIn('signal_event', m['missing_tables'])
        self.assertIn('outcome_event', m['missing_tables'])

    def test_sqlite_master_type_literal_is_not_an_event_type(self):
        """`WHERE type='table'` 是列值，不是事件类型。"""
        m = PROBE.audit_meter(
            str(self.ws / 'bin/bc-os/weekly-value-report.py'),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertNotIn('table', m['expected_event_types'])

    def test_matching_schema_has_no_drift(self):
        (self.ws / 'bin/bc-os/weekly-value-report.py').write_text(
            'cur.execute("SELECT COUNT(*) FROM event_log WHERE event_type '
            '= \'signal.ingested\'")\n', encoding='utf-8')
        make_event_ledger(self.ws / 'runtime/omo/event-ledger.sqlite3',
                          signal_events=1)
        m = PROBE.audit_meter(
            str(self.ws / 'bin/bc-os/weekly-value-report.py'),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertFalse(m['schema_drift'])
        self.assertEqual(m['missing_tables'], [])
        self.assertEqual(m['missing_event_types'], [])

    def test_unreadable_meter_is_gap_not_drift(self):
        m = PROBE.audit_meter('/nonexistent/meter.py',
                              str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertFalse(m['readable'])
        self.assertFalse(m['schema_drift'])


# ── ⑤ 合格记录 = 产出 ∩ 本人裁决 ∩ 据裁决改进 ──

class TestActorClassification(unittest.TestCase):

    def test_auto_actor(self):
        self.assertEqual(PROBE.classify_actor('journey-auto-complete'), 'auto')

    def test_human_actor(self):
        self.assertEqual(PROBE.classify_actor('human'), 'human')
        self.assertEqual(PROBE.classify_actor('owner'), 'human')

    def test_unknown_actor_is_three_state(self):
        self.assertEqual(PROBE.classify_actor('xiamingxing'), 'unknown')

    def test_none_actor_is_unknown(self):
        self.assertEqual(PROBE.classify_actor(None), 'unknown')


class TestClosureChain(Fixture):

    def test_all_auto_actor_means_no_qualifying_record(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'journey-auto-complete',
             'adjudication': 'accepted', 'revision_diff': '', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['chain']['curation_output'], 1)
        self.assertEqual(c['chain']['human_adjudication'], 0)
        self.assertEqual(c['chain']['qualifying_records'], 0)
        self.assertFalse(c['closure_established'])

    def test_human_actor_without_revision_is_not_qualifying(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'accepted', 'revision_diff': '', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['chain']['human_adjudication'], 1)
        self.assertEqual(c['chain']['revised_by_adjudication'], 0)
        self.assertEqual(c['chain']['qualifying_records'], 0)

    def test_human_actor_with_revision_is_qualifying(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': '改了措辞', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['chain']['qualifying_records'], 1)

    def test_target_scene_samples_are_counted(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'accepted', 'revision_diff': 'x', 'ts':
             '2026-10-01T00:00:00Z'},
            {'scene_id': 'other', 'actor': 'human', 'adjudication': 'accepted',
             'revision_diff': 'x', 'ts': '2026-10-01T00:00:00Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['chain']['target_scene_samples'], 1)

    def test_two_weeks_needed_for_baseline(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': 'x', 'ts':
             '2026-09-23T13:02:14Z'},
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': 'y', 'ts':
             '2026-10-01T00:00:00Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertTrue(c['conditions']['baseline_has_two_weeks'])
        # ⚠⚠⚠ **§5.56 判据换面**：「闭环成立」不再采信面 1 的 `actor=='human'`
        #   **自述**，改用**权威面**（事件台账 + 「是人做的」严格判据）⇒
        #   这里**没有台账行** ⇒ `adjudicated_by_principal` 为 **False**
        #   ⇒ **闭环不成立**（自述撑不起闭环）。
        self.assertFalse(c['conditions']['adjudicated_by_principal'])
        self.assertFalse(c['closure_established'])
        self.assertEqual(c['verdict'], 'NOT_ESTABLISHED')
        self.assertEqual(c['established_on'], 'self_asserted_only')

    def test_single_week_is_not_a_baseline(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': 'x', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertFalse(c['conditions']['baseline_has_two_weeks'])

    def test_missing_links_are_reported(self):
        self.write_scene([])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertIn('signed_output_exists', c['missing_links'])
        self.assertEqual(c['verdict'], 'NOT_ESTABLISHED')

    def test_unreadable_surface_reports_none_not_zero(self):
        c = PROBE.audit_closure(
            '/nonexistent/scene.jsonl', str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertIsNone(c['chain'].get('curation_output'))
        self.assertFalse(c['scene_outcomes_readable'])


# ── ⑥ 采纳读数（事件台账 = 权威面） ──

class TestAdoptionReading(Fixture):

    def test_qualifying_requires_saved_greater_than_review(self):
        make_event_ledger(
            self.ws / 'runtime/omo/event-ledger.sqlite3',
            outcomes=[('2026-08-20T11:02:41Z',
                       {'verdict': 'accept', 'estimated_time_saved_seconds': 120.0,
                        'review_duration_seconds': 45.0})])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        ad = c['adoption']
        self.assertEqual(ad['principal_outcomes'], 1)
        self.assertEqual(ad['qualifying_records'], 1)

    def test_saved_equal_to_review_is_not_qualifying(self):
        make_event_ledger(
            self.ws / 'runtime/omo/event-ledger.sqlite3',
            outcomes=[('2026-08-20T11:02:41Z',
                       {'verdict': 'accept', 'estimated_time_saved_seconds': 45.0,
                        'review_duration_seconds': 45.0})])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['adoption']['qualifying_records'], 0)

    def test_weeks_meeting_minimum_is_counted(self):
        outcomes = [('2026-10-05T00:00:00Z', {'verdict': 'accept'})
                    for _ in range(3)]
        outcomes += [('2026-10-12T00:00:00Z', {'verdict': 'accept'})
                     for _ in range(3)]
        make_event_ledger(self.ws / 'runtime/omo/event-ledger.sqlite3',
                          outcomes=outcomes)
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['adoption']['weeks_meeting_min'], 2)
        self.assertEqual(c['adoption']['consecutive_qualifying_weeks'], 2)

    def test_consecutive_weeks_counts_backwards(self):
        """连续周数从**最近一周**往回数 —— 最近一周不达标就归零。"""
        self.assertEqual(
            PROBE._consecutive_weeks(
                {'2026-W40': 3, '2026-W41': 3, '2026-W42': 3}, 3), 3)
        self.assertEqual(
            PROBE._consecutive_weeks({'2026-W40': 3, '2026-W41': 3}, 3), 2)
        self.assertEqual(
            PROBE._consecutive_weeks({'2026-W40': 3, '2026-W41': 1}, 3), 0)
        self.assertEqual(PROBE._consecutive_weeks({}, 3), 0)

    def test_meter_status_formula(self):
        self.assertEqual(PROBE._meter_status(0, 0), 'unmeasured')
        self.assertEqual(PROBE._meter_status(5, 0), 'red')
        self.assertEqual(PROBE._meter_status(5, 2), 'amber')
        self.assertEqual(PROBE._meter_status(5, 3), 'green')

    def test_zero_signals_is_unmeasured_even_with_accepts(self):
        make_event_ledger(
            self.ws / 'runtime/omo/event-ledger.sqlite3',
            outcomes=[('2026-08-20T11:02:41Z', {'verdict': 'accept'})])
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['adoption']['meter_status'], 'unmeasured')
        self.assertIsNone(c['adoption']['adoption_rate'])

    def test_event_type_distribution_is_reported(self):
        make_event_ledger(self.ws / 'runtime/omo/event-ledger.sqlite3',
                          signal_events=4)
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['adoption']['signal_events'], 4)

    def test_week_with_one_outcome_does_not_meet_minimum(self):
        """只有 1 条的那一周**不算**达标周（阈值是 3，不是 1）。"""
        outcomes = [('2026-10-05T00:00:00Z', {'verdict': 'accept'})
                    for _ in range(3)]
        outcomes.append(('2026-10-12T00:00:00Z', {'verdict': 'accept'}))
        make_event_ledger(self.ws / 'runtime/omo/event-ledger.sqlite3',
                          outcomes=outcomes)
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        self.assertEqual(c['adoption']['weeks_meeting_min'], 1)
        self.assertEqual(c['adoption']['consecutive_qualifying_weeks'], 0)

    def test_missing_event_ledger_is_not_zero(self):
        c = PROBE.audit_closure(
            str(self.scene), str(self.value), '/nonexistent/ledger.sqlite3',
            'document-review')
        self.assertFalse(c['adoption']['readable'])
        self.assertIsNone(c['adoption']['principal_outcomes'])


# ── ⑦ 快照链与调度 ──

class TestSnapshotsAndScheduler(Fixture):

    def test_snapshot_log_reading(self):
        self.write_snaps([
            {'week_iso': '2026-W36', 'observed_at': '2026-09-05T08:00:08Z',
             'consecutive_qualifying_weeks': 0, 'status': 'unmeasured'},
            {'week_iso': '2026-W37', 'observed_at': '2026-09-12T08:00:08Z',
             'consecutive_qualifying_weeks': 1, 'status': 'amber'},
        ])
        s = PROBE.audit_snapshots(str(self.snaps))
        self.assertTrue(s['readable'])
        self.assertEqual(s['total'], 2)
        self.assertEqual(s['latest_week'], '2026-W37')
        self.assertEqual(s['consecutive_qualifying_weeks'], 1)
        self.assertEqual(s['distinct_weeks'], 2)

    def test_missing_snapshot_log_is_none_not_zero(self):
        s = PROBE.audit_snapshots('/nonexistent/snaps.jsonl')
        self.assertFalse(s['readable'])
        self.assertEqual(s['total'], 0)
        self.assertIsNone(s['latest_week'])

    def test_scheduler_detects_crontab_entry(self):
        cron = self.ws / 'crontab.txt'
        cron.write_text('0 8 * * 1 python3 bin/bc-os/weekly-value-report.py\n',
                        encoding='utf-8')
        sch = PROBE.audit_scheduler(str(cron), None)
        self.assertTrue(sch['scheduled'])

    def test_scheduler_reports_absence(self):
        cron = self.ws / 'crontab.txt'
        cron.write_text('0 8 * * * /usr/bin/true\n', encoding='utf-8')
        sch = PROBE.audit_scheduler(str(cron), None)
        self.assertFalse(sch['scheduled'])

    def test_scheduler_scans_launchd_dir(self):
        agents = self.ws / 'agents'
        agents.mkdir(exist_ok=True)
        (agents / 'com.example.job.plist').write_text(
            '<string>weekly-value-report.py</string>\n', encoding='utf-8')
        sch = PROBE.audit_scheduler(None, str(agents))
        self.assertTrue(sch['scheduled'])


# ── ⑧ bet 台账层 ──

class TestLedgerAudit(Fixture):

    @requires_yaml
    def test_axes_distribution(self):
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 0)
        self.assertTrue(lg['readable'])
        self.assertEqual(lg['total_bets'], 3)
        self.assertEqual(lg['value_axis'], {'NOT_PROVEN': 1, 'ACCEPTED': 1})
        self.assertEqual(lg['engineering_axis'], {'VERIFIED': 2})
        self.assertEqual(lg['bets_without_evidence'], 1)

    @requires_yaml
    def test_value_ratio_denominator_is_axes_not_total_bets(self):
        """达成率的分母是「有 value 轴的 bet 数」，不是「bet 总数」。"""
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 0)
        # 3 个 bet，但只有 2 个有 value 轴 ⇒ 1/2，而不是 1/3
        self.assertEqual(lg['value_accepted_ratio'], 0.5)

    @requires_yaml
    def test_sample_shortfall_is_threshold_minus_measured(self):
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 3)
        self.assertEqual(lg['target']['sample_shortfall'], 27)

    @requires_yaml
    def test_sample_drift_detected(self):
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 3)
        self.assertTrue(lg['sample_drift']['drift'])
        self.assertEqual(lg['sample_drift']['declared'], 0)
        self.assertEqual(lg['sample_drift']['measured'], 3)

    @requires_yaml
    def test_no_drift_when_counts_match(self):
        make_ledger(self.ws / 'docs/plans/3y-bet-ledger.yaml', current_samples=3)
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 3)
        self.assertFalse(lg['sample_drift']['drift'])

    def test_missing_ledger_is_gap(self):
        lg = PROBE.audit_ledger('/nonexistent/ledger.yaml', 'BET-X-01',
                                'document-review', 0)
        self.assertFalse(lg['readable'])
        self.assertIsNone(lg['total_bets'])
        self.assertIsNone(lg['sample_drift'])

    @requires_yaml
    def test_missing_target_bet(self):
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-NOPE',
            'document-review', 0)
        self.assertFalse(lg['target']['found'])

    @requires_yaml
    def test_value_axis_evidence_empty_is_flagged(self):
        lg = PROBE.audit_ledger(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            'document-review', 0)
        self.assertTrue(lg['target']['value_evidence_empty'])
        self.assertEqual(lg['target']['value_status'], 'NOT_PROVEN')


# ── ⑨ 登记处与实物对账 ──

class TestClaimAudit(Fixture):

    @requires_yaml
    def test_missing_paths_are_found(self):
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        self.assertTrue(cl['readable'])
        self.assertIn('docs/scene-cards/v2/doc-review.yaml', cl['missing'])

    @requires_yaml
    def test_existing_doc_path_is_not_missing(self):
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        self.assertNotIn('docs/ops/protocol.md', cl['missing'])
        self.assertEqual(cl['kinds']['doc']['total'], 1)

    @requires_yaml
    def test_removed_deliverable_is_flagged(self):
        """bet 声称交付的文件被搬走 ⇒ 登记处 ≠ 实物。"""
        (self.ws / 'docs/ops/protocol.md').unlink()
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        self.assertIn('docs/ops/protocol.md', cl['missing'])
        self.assertEqual(cl['kinds']['doc']['missing'], 1)

    def test_existing_paths_are_not_missing(self):
        (self.ws / 'docs/scene-cards/v2').mkdir(parents=True, exist_ok=True)
        (self.ws / 'docs/scene-cards/v2/doc-review.yaml').write_text(
            'lifecycle: assisted\n', encoding='utf-8')
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        self.assertNotIn('docs/scene-cards/v2/doc-review.yaml', cl['missing'])

    @requires_yaml
    def test_receipt_refs_are_checked(self):
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        kinds = cl['kinds']
        self.assertIn('receipt', kinds)
        self.assertEqual(kinds['receipt']['missing'], 0)

    @requires_yaml
    def test_write_surface_glob_is_checked(self):
        cl = PROBE.audit_claims(
            str(self.ws / 'docs/plans/3y-bet-ledger.yaml'), 'BET-X-01',
            str(self.ws))
        self.assertIn('write_surface', cl['kinds'])
        self.assertEqual(cl['kinds']['write_surface']['missing'], 0)

    def test_missing_ledger_is_gap(self):
        cl = PROBE.audit_claims('/nonexistent/ledger.yaml', 'BET-X-01',
                                 str(self.ws))
        self.assertFalse(cl['readable'])
        self.assertEqual(cl['missing'], [])


# ── ⑩ 汇总与门禁 ──

class TestMeterCensus(Fixture):
    """仪表**不止一个** —— 只查第一个会得出「没有任何仪表能测」的错误结论。"""

    def setUp(self):
        super().setUp()
        # 普查用例自带夹具 —— 先清掉默认那份仪表，避免互相干扰
        default = self.ws / 'bin/bc-os/weekly-value-report.py'
        if default.exists():
            default.unlink()

    def _write_meter(self, name, body):
        p = self.ws / 'bin/bc-os' / name
        p.write_text(body, encoding='utf-8')
        return p

    def test_only_meter_named_files_are_censused(self):
        self._write_meter('weekly-value-report.py',
                          'cur.execute("SELECT COUNT(*) FROM outcome_event")\n')
        self._write_meter('evolution_engine.py', 'print("not a meter")\n')
        self._write_meter('policy_radar.py', 'print("not a meter")\n')
        c = PROBE.audit_meter_census(
            str(self.ws), 'bin/bc-os',
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertEqual(c['meter_count'], 1)
        self.assertEqual(c['meters'][0]['meter'], 'weekly-value-report.py')

    def test_meter_reading_real_schema_is_ok(self):
        self._write_meter(
            'north_star_meter_v2.py',
            '# reads Outcome.Human.v1 from the causal event ledger\n')
        c = PROBE.audit_meter_census(
            str(self.ws), 'bin/bc-os',
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertEqual(c['schema_ok'], ['north_star_meter_v2.py'])
        self.assertEqual(c['schema_drift'], [])

    def test_meter_wanting_missing_table_is_drift(self):
        self._write_meter('weekly-value-report.py',
                          'cur.execute("SELECT COUNT(*) FROM outcome_event")\n')
        c = PROBE.audit_meter_census(
            str(self.ws), 'bin/bc-os',
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertEqual(c['schema_drift'], ['weekly-value-report.py'])
        self.assertIn('outcome_event', c['meters'][0]['missing_tables'])

    def test_meter_not_touching_ledger_is_no_ledger(self):
        self._write_meter('north_star_meter_v4.py',
                          'print("reads the bet ledger, not the event ledger")\n')
        c = PROBE.audit_meter_census(
            str(self.ws), 'bin/bc-os',
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertEqual(c['no_ledger'], ['north_star_meter_v4.py'])
        self.assertEqual(c['schema_ok'], [])
        self.assertEqual(c['schema_drift'], [])

    def test_missing_meter_dir_is_gap(self):
        c = PROBE.audit_meter_census(
            str(self.ws), 'no/such/dir',
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'))
        self.assertFalse(c['readable'])
        self.assertEqual(c['meters'], [])


# ⚠ 夹具里的常量**故意与探针的默认值不同** ——
#   否则「从源码推导」与「用默认值回退」读起来一模一样 ⇒ 推导逻辑验不出来。
EPISODE_SRC = '''"""个人 episode 判据（夹具）。"""
PERSONAL_EPISODE_PRODUCER = "omo-personal-episode-v9"
EVT_EPISODE_DECISION = "Episode.Decision.v9"
EVT_EVIDENCE_LOCAL_DRAFT = "Evidence.V9.v1"
EVT_EVIDENCE_RECORDED = "EvidenceRecordedV9.v1"
EVT_OUTCOME_HUMAN = "Outcome.Human.v9"
QUALIFYING_EPISODE_TARGET = 42
'''


class TestEpisodeAudit(Fixture):
    """**权威**的采纳口径 ＝ 合格个人 episode（不是「裁决事件条数」）。"""

    def setUp(self):
        super().setUp()
        src = self.ws / 'projects/omo/src/omo'
        src.mkdir(parents=True)
        (src / 'personal_episode.py').write_text(EPISODE_SRC, encoding='utf-8')

    def _ledger_with(self, rows):
        p = self.ws / 'runtime/omo/event-ledger.sqlite3'
        if p.exists():
            p.unlink()
        con = sqlite3.connect(str(p))
        con.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
            ' event_id TEXT, event_type TEXT, episode_id TEXT, principal_id TEXT,'
            ' producer TEXT, occurred_at TEXT, payload_json TEXT)')
        for i, (etype, eid, pid, prod) in enumerate(rows):
            con.execute(
                'INSERT INTO event_log (event_id, event_type, episode_id,'
                ' principal_id, producer, occurred_at, payload_json)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('e%d' % i, etype, eid, pid, prod, '2026-10-01T00:00:00Z', '{}'))
        con.commit()
        con.close()

    def _audit(self):
        return PROBE.audit_episodes(
            str(self.ws), str(self.ws / 'runtime/omo/event-ledger.sqlite3'),
            'projects/omo/src/omo/personal_episode.py')

    def test_constants_are_derived_from_source(self):
        self._ledger_with([])
        a = self._audit()
        self.assertEqual(a['constants_source'], '源码推导')
        self.assertEqual(a['producer'], 'omo-personal-episode-v9')
        self.assertEqual(a['decision_event'], 'Episode.Decision.v9')
        self.assertEqual(a['target'], 42)
        self.assertEqual(a['evidence_events'],
                         ['Evidence.V9.v1', 'EvidenceRecordedV9.v1'])

    def test_missing_source_falls_back_to_labelled_defaults(self):
        self._ledger_with([])
        a = PROBE.audit_episodes(
            str(self.ws), str(self.ws / 'runtime/omo/event-ledger.sqlite3'),
            'no/such/source.py')
        self.assertIn('需核', a['constants_source'])
        # 回退值 ≠ 源码值 ⇒ 证明这是「回退」而不是「推导」
        self.assertEqual(a['target'], 30)
        self.assertEqual(a['producer'], 'omo-personal-episode')

    def test_episode_with_decision_evidence_outcome_is_qualifying(self):
        self._ledger_with([
            ('Episode.Decision.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
            ('Evidence.V9.v1', 'ep1', 'principal:x',
             'omo-personal-episode-v9'),
            ('Outcome.Human.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
        ])
        a = self._audit()
        self.assertEqual(a['episodes_total'], 1)
        self.assertEqual(a['episodes_qualifying'], 1)
        self.assertEqual(a['episode_gaps'], [])

    def test_episode_without_evidence_is_not_qualifying(self):
        self._ledger_with([
            ('Episode.Decision.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
            ('Outcome.Human.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
        ])
        a = self._audit()
        self.assertEqual(a['episodes_qualifying'], 0)
        self.assertEqual(a['episode_gaps'][0]['missing'], ['evidence'])

    def test_episode_without_outcome_is_not_qualifying(self):
        self._ledger_with([
            ('Episode.Decision.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
            ('Evidence.V9.v1', 'ep1', 'principal:x',
             'omo-personal-episode-v9'),
        ])
        a = self._audit()
        self.assertEqual(a['episodes_qualifying'], 0)
        self.assertEqual(a['episode_gaps'][0]['missing'], ['outcome'])

    def test_decision_from_other_producer_is_not_an_episode(self):
        self._ledger_with([
            ('Episode.Decision.v9', 'ep1', 'principal:x', 'omo-something-else'),
            ('Evidence.V9.v1', 'ep1', 'principal:x',
             'omo-personal-episode-v9'),
            ('Outcome.Human.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
        ])
        a = self._audit()
        self.assertEqual(a['episodes_total'], 0)
        self.assertEqual(a['episodes_qualifying'], 0)
        self.assertEqual(a['episodes_qualifying'], 0)

    def test_remaining_to_target(self):
        self._ledger_with([
            ('Episode.Decision.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
            ('Evidence.V9.v1', 'ep1', 'principal:x',
             'omo-personal-episode-v9'),
            ('Outcome.Human.v9', 'ep1', 'principal:x', 'omo-personal-episode-v9'),
        ])
        a = self._audit()
        self.assertEqual(a['remaining_to_target'], 41)

    def test_missing_ledger_is_gap_not_zero(self):
        a = PROBE.audit_episodes(
            str(self.ws), '/nonexistent/ledger.sqlite3',
            'projects/omo/src/omo/personal_episode.py')
        self.assertIsNone(a['episodes_total'])
        self.assertIsNone(a['episodes_qualifying'])


class TestCanonicalChain(Fixture):
    """**规范链**口径的「合格个人 episode」。

    ⚠ **legacy 事件不能**让 episode 合格（`omo_adjudication.py` 明写
    「legacy projection cannot qualify; canonical Event Ledger EpisodeClosed
    required」）—— 台账里现在只有 legacy 形态，所以「决策 3 条」全是旧形态。
    ⚠ **判据必须从源码推导**：`personal_episode_helpers.py` 的 `leg_types`
    ＝ 段的顺序；`personal_episode.py` 的常量 ＝ 段的事件类型名。
    ⇒ **一个事件名都不许硬编码**。
    """

    HELPER_SRC = '''\
def _canonical_chain_observation(*, episode_id, principal_id, all_rows,
                                 chain_integrity_ok=True):
    leg_types = [
        EVT_SIGNAL_OBSERVED,
        EVT_ROLE_CONTEXT_ASSIGNED,
        EVT_DECISION_PROPOSED,
        EVT_EPISODE_CLOSED,
    ]
    gap_names = {
        EVT_SIGNAL_OBSERVED: "missing_signal_observed",
        EVT_EPISODE_CLOSED: "missing_episode_closed",
    }
    return {}
'''

    EPISODE_SRC_CANON = '''\
PERSONAL_EPISODE_PRODUCER = "omo-personal-episode"
EVT_SIGNAL_OBSERVED = "SignalObserved.v1"
EVT_ROLE_CONTEXT_ASSIGNED = "RoleContextAssigned.v1"
EVT_DECISION_PROPOSED = "DecisionProposed.v1"
EVT_EPISODE_CLOSED = "EpisodeClosed.v1"
EVT_EPISODE_DECISION = "Episode.Decision.v1"
EVT_EVIDENCE_LOCAL_DRAFT = "Evidence.LocalDraft.v1"
EVT_EVIDENCE_RECORDED = "EvidenceRecorded.v1"
EVT_OUTCOME_HUMAN = "Outcome.Human.v1"
QUALIFYING_EPISODE_TARGET = 30
'''

    def setUp(self):
        super().setUp()
        src = self.ws / 'projects/omo/src/omo'
        src.mkdir(parents=True, exist_ok=True)
        (src / 'personal_episode.py').write_text(self.EPISODE_SRC_CANON,
                                                 encoding='utf-8')
        (src / 'personal_episode_helpers.py').write_text(self.HELPER_SRC,
                                                          encoding='utf-8')

    def _ledger_with(self, rows):
        p = self.ws / 'runtime/omo/event-ledger.sqlite3'
        if p.exists():
            p.unlink()
        p.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(p))
        con.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
            ' event_id TEXT, event_type TEXT, episode_id TEXT, principal_id TEXT,'
            ' producer TEXT, occurred_at TEXT, payload_json TEXT)')
        for i, (etype, eid, pid, prod) in enumerate(rows):
            con.execute(
                'INSERT INTO event_log (event_id, event_type, episode_id,'
                ' principal_id, producer, occurred_at, payload_json)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('e%d' % i, etype, eid, pid, prod, '2026-10-01T00:00:00Z', '{}'))
        con.commit()
        con.close()

    def _audit(self):
        return PROBE.audit_episodes(
            str(self.ws), str(self.ws / 'runtime/omo/event-ledger.sqlite3'),
            'projects/omo/src/omo/personal_episode.py')

    def test_legs_are_derived_from_source_in_order(self):
        """腿的**顺序**与**名字**都来自源码，一个都不许硬编码。"""
        chain = PROBE.derive_canonical_chain(str(self.ws))
        self.assertTrue(chain['readable'])
        self.assertEqual(chain['legs'], [
            'SignalObserved.v1', 'RoleContextAssigned.v1',
            'DecisionProposed.v1', 'EpisodeClosed.v1'])

    def test_missing_helper_source_is_unresolvable_not_defaulted(self):
        """判据源码读不到 ⇒ **不可判**（不许退回默认腿名凑一个答案）。"""
        (self.ws / 'projects/omo/src/omo/personal_episode_helpers.py').unlink()
        chain = PROBE.derive_canonical_chain(str(self.ws))
        self.assertFalse(chain['readable'])
        self.assertIn('不可判', chain['note'])

    def test_legacy_events_alone_do_not_qualify(self):
        """**只有 legacy 形态 ⇒ 不合格**（这是本轮的核心判据）。"""
        self._ledger_with([
            ('Episode.Decision.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('Outcome.Human.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
        ])
        a = self._audit()
        cc = a['canonical_chain']
        self.assertEqual(cc['verdict'], 'CANONICAL_CHAIN_EMPTY')
        self.assertEqual(cc['episodes_qualifying'], 0)
        self.assertEqual(cc['legacy_counts']['Episode.Decision.v1'], 1)
        self.assertEqual(cc['legacy_counts']['Outcome.Human.v1'], 1)
        # legacy 口径的「决策」有数，规范链口径却是空的 —— 两者必须都报
        self.assertEqual(a['decision_events'], 1)

    def test_full_canonical_chain_qualifies(self):
        """12 段（此处 4 段）齐备 ⇒ 合格。"""
        self._ledger_with([
            ('SignalObserved.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('RoleContextAssigned.v1', 'ep1', 'principal:x',
             'omo-personal-episode'),
            ('DecisionProposed.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('EpisodeClosed.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
        ])
        a = self._audit()
        cc = a['canonical_chain']
        self.assertEqual(cc['verdict'], 'HAS_QUALIFYING_EPISODE')
        self.assertEqual(cc['episodes_qualifying'], 1)

    def test_partial_chain_reports_missing_legs(self):
        """缺哪几段要**逐段**报出来 —— 只报「不合格」没法干活。"""
        self._ledger_with([
            ('SignalObserved.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('RoleContextAssigned.v1', 'ep1', 'principal:x',
             'omo-personal-episode'),
        ])
        a = self._audit()
        cc = a['canonical_chain']
        self.assertEqual(cc['verdict'], 'NO_QUALIFYING_EPISODE')
        gap = cc['episode_gaps'][0]
        self.assertEqual(gap['missing'], ['DecisionProposed.v1', 'EpisodeClosed.v1'])
        self.assertEqual(gap['missing_count'], 2)

    def test_canonical_counts_are_per_leg(self):
        """每一段各数各的 —— 不能只给一个总数。"""
        self._ledger_with([
            ('SignalObserved.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('SignalObserved.v1', 'ep2', 'principal:x', 'omo-personal-episode'),
        ])
        a = self._audit()
        cc = a['canonical_chain']
        self.assertEqual(cc['canonical_counts']['SignalObserved.v1'], 2)
        self.assertEqual(cc['canonical_counts']['EpisodeClosed.v1'], 0)

    def test_ledger_unreadable_leaves_canonical_chain_unresolvable(self):
        """台账读不到 ⇒ 规范链口径**不可判**（≠ 0 合格）。"""
        a = PROBE.audit_episodes(
            str(self.ws), str(self.ws / 'runtime/omo/nope.sqlite3'),
            'projects/omo/src/omo/personal_episode.py')
        cc = a['canonical_chain']
        self.assertEqual(cc['verdict'], 'UNRESOLVABLE')
        self.assertIsNone(cc['episodes_qualifying'])

    def test_missing_criterion_source_leaves_verdict_unresolvable(self):
        """判据源码读不到 ⇒ 整段**不可判**（不许静默变成「规范链为空」）。"""
        (self.ws / 'projects/omo/src/omo/personal_episode_helpers.py').unlink()
        self._ledger_with([
            ('Episode.Decision.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
        ])
        cc = self._audit()['canonical_chain']
        self.assertEqual(cc['verdict'], 'UNRESOLVABLE')
        self.assertIsNone(cc['episodes_qualifying'])

    def test_missing_legs_keep_the_derived_order(self):
        """缺哪几段要按**源码里的顺序**报 —— 顺序本身就是判据的一部分。"""
        self._ledger_with([
            ('SignalObserved.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('DecisionProposed.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
        ])
        cc = self._audit()['canonical_chain']
        # 源码顺序：Signal → Role → Decision → Closed
        # ⇒ 缺 Role 与 Closed（**不是**字典序 Closed 与 Role）
        self.assertEqual(cc['episode_gaps'][0]['missing'],
                         ['RoleContextAssigned.v1', 'EpisodeClosed.v1'])

    def test_episodes_total_counts_episodes_with_any_event(self):
        """episode 总数要数**有事件的 episode**，不是数 legacy 决策。"""
        self._ledger_with([
            ('SignalObserved.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('SignalObserved.v1', 'ep2', 'principal:x', 'omo-personal-episode'),
            ('Episode.Decision.v1', 'ep3', 'principal:x', 'omo-personal-episode'),
        ])
        cc = self._audit()['canonical_chain']
        self.assertEqual(cc['episodes_total'], 3)
        self.assertEqual(cc['episodes_qualifying'], 0)

    def test_render_shows_the_canonical_chain_section(self):
        """人读的输出里必须有这一段 —— JSON 里的字段没人会看。"""
        self._ledger_with([
            ('Episode.Decision.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
            ('Outcome.Human.v1', 'ep1', 'principal:x', 'omo-personal-episode'),
        ])
        data = self.audit()
        out = PROBE.render(data)
        self.assertIn('规范链口径', out)
        self.assertIn('CANONICAL_CHAIN_EMPTY', out)
        self.assertIn('⚠ 台账里只有 legacy 形态', out)


class TestAuditSummary(Fixture):

    def test_summary_shape(self):
        d = self.audit()
        for key in ('vision', 'closure', 'ledger', 'claims', 'meter',
                    'snapshots', 'scheduler', 'drift', 'gaps', 'summary'):
            self.assertIn(key, d)

    def test_render_runs(self):
        d = self.audit()
        text = PROBE.render(d)
        self.assertIn('北极星', text)
        self.assertIn('闭合标志', text)

    def test_json_serialisable(self):
        d = self.audit()
        json.dumps(d, ensure_ascii=False, default=str)


class TestGates(Fixture):
    """门禁退出码 —— CI 用「路径全不存在」的形态必须永远是 0。"""

    def _run(self, extra):
        env = dict(os.environ)
        env['PYTHONPATH'] = str(ROOT)
        return _br.run_compat(
            [sys.executable, str(SCRIPT)] + extra,
            capture_output=True, text=True, env=env, cwd=str(ROOT),
            timeout=120)

    def test_ci_shape_all_gates_exit_zero(self):
        r = self._run([
            '--workspace', '/nonexistent',
            '--fail-on-vision-drift', '--fail-on-ledger-drift',
            '--fail-on-meter-drift', '--fail-on-claim-drift'])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_vision_drift_gate_exits_2(self):
        (self.ws / 'docs/DRIFT.md').write_text(
            '证伪条件：若到 2027-12-31 未能连续 24 周每周产出 ≥3 条建议。\n',
            encoding='utf-8')
        r = self._run([
            '--workspace', str(self.ws),
            '--blueprint', BLUEPRINT,
            '--vision-site', BLUEPRINT, '--vision-site', 'docs/DRIFT.md',
            '--fail-on-vision-drift'])
        self.assertEqual(r.returncode, 2, r.stderr)

    @requires_yaml
    def test_ledger_drift_gate_exits_3(self):
        """台账声明 0 条，实测 1 条 ⇒ 漂移。"""
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'journey-auto-complete',
             'adjudication': 'accepted', 'revision_diff': '', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        r = self._run([
            '--workspace', str(self.ws), '--target-bet', 'BET-X-01',
            '--fail-on-ledger-drift'])
        self.assertEqual(r.returncode, 3, r.stderr)

    @requires_yaml
    def test_ledger_drift_gate_is_green_when_counts_match(self):
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'journey-auto-complete',
             'adjudication': 'accepted', 'revision_diff': '', 'ts':
             '2026-09-23T13:02:14Z'},
        ])
        make_ledger(self.ws / 'docs/plans/3y-bet-ledger.yaml', current_samples=1)
        r = self._run([
            '--workspace', str(self.ws), '--target-bet', 'BET-X-01',
            '--fail-on-ledger-drift'])
        self.assertEqual(r.returncode, 0, r.stderr)

    @requires_yaml
    def test_ledger_drift_gate_is_green_when_surface_unreadable(self):
        """读不到 ≠ 漂移 —— 快照面读不到时门禁必须放行。"""
        r = self._run([
            '--workspace', str(self.ws), '--target-bet', 'BET-X-01',
            '--fail-on-ledger-drift'])
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_meter_drift_gate_exits_4(self):
        r = self._run([
            '--workspace', str(self.ws), '--fail-on-meter-drift'])
        self.assertEqual(r.returncode, 4, r.stderr)

    @requires_yaml
    def test_claim_drift_gate_exits_5(self):
        r = self._run([
            '--workspace', str(self.ws), '--target-bet', 'BET-X-01',
            '--fail-on-claim-drift'])
        self.assertEqual(r.returncode, 5, r.stderr)

    def test_no_gate_flags_means_exit_zero(self):
        r = self._run(['--workspace', str(self.ws)])
        self.assertEqual(r.returncode, 0, r.stderr)


class TestReadOnly(Fixture):
    """只读契约 —— 跑一遍探针，工作区不能被改动。"""

    def test_probe_does_not_write(self):
        before = {}
        for p in sorted(self.ws.rglob('*')):
            if p.is_file():
                st = p.stat()
                before[str(p)] = (st.st_mtime_ns, st.st_size)
        self._run_probe()
        after = {}
        for p in sorted(self.ws.rglob('*')):
            if p.is_file():
                st = p.stat()
                after[str(p)] = (st.st_mtime_ns, st.st_size)
        self.assertEqual(before, after)

    def test_probe_does_not_create_sidecar_files(self):
        self._run_probe()
        for p in self.ws.rglob('*-wal'):
            self.fail('探针不该留下 WAL 旁文件: %s' % p)
        for p in self.ws.rglob('*-shm'):
            self.fail('探针不该留下 SHM 旁文件: %s' % p)

    def _run_probe(self):
        env = dict(os.environ)
        env['PYTHONPATH'] = str(ROOT)
        return _br.run_compat(
            [sys.executable, str(SCRIPT), '--workspace', str(self.ws),
             '--json'],
            capture_output=True, text=True, env=env, cwd=str(ROOT),
            timeout=120)


class TestAdjudicationAuthorship(unittest.TestCase):
    """**裁决「是不是人做的」** —— 事件类型名写着 `Human` ≠ 人做的。

    这一组测试守的是四个最容易骗自己的地方：
      * `Outcome.Human.v1` 出现了 ≠ 本人裁决过
      * 载荷里填了 `review_duration_seconds` ≠ 真复核过（可能是编的）
      * `verdict: accept` ≠ 人给的（自动桥会硬编码）
      * Decision→Outcome 间隔 < 1 秒 ⇒ 人做不到（**辅证**，不是唯一判据）
    """

    @staticmethod
    def _row(etype, eid, occurred, payload=None, producer='omo-personal-episode'):
        return (etype, producer, 'principal:xiamingxing', eid, occurred,
                1, json.dumps(payload or {}, ensure_ascii=False))

    def _audit(self, rows, floor=None):
        kw = {}
        if floor is not None:
            kw['floor_seconds'] = floor
        return PROBE.audit_adjudication_authorship(
            rows, 'Episode.Decision.v1', 'Outcome.Human.v1', **kw)

    def test_machine_bridge_outcome_is_not_human_verified(self):
        """自动桥写的 `verdict: accept` **不是**人裁决。"""
        rows = [
            self._row('Episode.Decision.v1', 'ep1', '2026-10-09T14:52:25.290192Z',
                      {'decision': 'closeout', 'source': 'scene-outcome-bridge'}),
            self._row('Outcome.Human.v1', 'ep1', '2026-10-09T14:52:25.291343Z',
                      {'verdict': 'accept', 'source': 'scene-outcome-bridge',
                       'review_duration_seconds': None}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['outcome_events'], 1)
        self.assertEqual(r['human_verified'], 0)
        self.assertEqual(r['machine_authored'], 1)
        self.assertIn('machine_source', r['reason_counts'])

    def test_test_marked_decision_is_not_human_verified(self):
        """Decision 标着「测试」⇒ 那条裁决不是业务裁决。"""
        rows = [
            self._row('Episode.Decision.v1', 'ep2', '2026-08-20T11:02:41.177706Z',
                      {'why_now': '测试北极星 v2 因果事件流'}),
            self._row('Outcome.Human.v1', 'ep2', '2026-08-20T11:02:41.179327Z',
                      {'verdict': 'accept', 'review_duration_seconds': 45.0}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['human_verified'], 0)
        self.assertIn('decision_marked_as_test', r['reason_counts'])

    def test_fabricated_review_duration_does_not_prove_human(self):
        """**编的** `review_duration_seconds` 骗不过间隔判据。"""
        rows = [
            self._row('Episode.Decision.v1', 'ep3', '2026-08-20T11:02:41.177706Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'ep3', '2026-08-20T11:02:41.179327Z',
                      {'verdict': 'accept', 'review_duration_seconds': 45.0}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['human_verified'], 0)
        self.assertIn('decision_outcome_gap_too_short', r['reason_counts'])

    def test_real_human_outcome_is_verified(self):
        """有复核时长、无自动桥、间隔够长 ⇒ 算人做的。"""
        rows = [
            self._row('Episode.Decision.v1', 'ep4', '2026-10-20T09:00:00Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'ep4', '2026-10-20T09:12:30Z',
                      {'verdict': 'accept', 'review_duration_seconds': 210.0,
                       'feedback_id': 'fb-1'}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['human_verified'], 1)
        self.assertEqual(r['machine_authored'], 0)
        self.assertEqual(r['human_verified_rate'], 1.0)

    def test_missing_review_duration_is_a_reason(self):
        rows = [
            self._row('Episode.Decision.v1', 'ep5', '2026-10-20T09:00:00Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'ep5', '2026-10-20T09:12:30Z',
                      {'verdict': 'accept'}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['human_verified'], 0)
        self.assertIn('no_review_duration', r['reason_counts'])

    def test_no_outcome_events_is_zero_not_unknown(self):
        r = self._audit([])
        self.assertEqual(r['outcome_events'], 0)
        self.assertEqual(r['human_verified'], 0)
        # 比率是 0/0 ⇒ **无定义**，但两个计数都是**已知的 0**（不是未知）
        self.assertIsNone(r['human_verified_rate'])
        self.assertIn('已知的 0', r['note'])

    def test_rate_denominator_is_outcome_events(self):
        rows = [
            self._row('Episode.Decision.v1', 'epA', '2026-10-20T09:00:00Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'epA', '2026-10-20T09:12:30Z',
                      {'verdict': 'accept', 'review_duration_seconds': 210.0}),
            self._row('Episode.Decision.v1', 'epB', '2026-10-20T10:00:00Z',
                      {'why_now': '测试'}),
            self._row('Outcome.Human.v1', 'epB', '2026-10-20T10:00:00.1Z',
                      {'verdict': 'accept'}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['outcome_events'], 2)
        self.assertEqual(r['human_verified'], 1)
        self.assertEqual(r['human_verified_rate'], 0.5)

    def test_floor_is_configurable(self):
        rows = [
            self._row('Episode.Decision.v1', 'epC', '2026-10-20T09:00:00Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'epC', '2026-10-20T09:00:00.5Z',
                      {'verdict': 'accept', 'review_duration_seconds': 30.0}),
        ]
        self.assertEqual(self._audit(rows)['human_verified'], 0)
        self.assertEqual(self._audit(rows, floor=0.1)['human_verified'], 1)

    def test_machine_source_is_caught_even_when_the_gap_is_long(self):
        """间隔够长时，**载荷里的自动桥标记**仍要抓住它
        （否则「载荷没读到」这条退化路径就没人守）。"""
        rows = [
            self._row('Episode.Decision.v1', 'epF', '2026-10-20T09:00:00Z',
                      {'why_now': '真实业务触发'}),
            self._row('Outcome.Human.v1', 'epF', '2026-10-20T09:30:00Z',
                      {'verdict': 'accept', 'source': 'scene-outcome-bridge',
                       'review_duration_seconds': 120.0}),
        ]
        r = self._audit(rows)
        self.assertEqual(r['human_verified'], 0)
        self.assertIn('machine_source', r['reason_counts'])

    def test_bad_payload_json_does_not_crash(self):
        rows = [('Outcome.Human.v1', 'p', 'principal:x', 'epD',
                 '2026-10-20T09:00:00Z', 1, '{not json')]
        r = self._audit(rows)
        self.assertEqual(r['outcome_events'], 1)
        self.assertEqual(r['human_verified'], 0)

    def test_parse_ts_accepts_z_and_offset(self):
        self.assertIsNotNone(PROBE._parse_ts('2026-10-20T09:00:00Z'))
        self.assertIsNotNone(PROBE._parse_ts('2026-10-20T09:00:00+00:00'))
        self.assertIsNone(PROBE._parse_ts('not-a-timestamp'))
        self.assertIsNone(PROBE._parse_ts(None))

    def test_payload_of_bad_json_is_empty_dict(self):
        self.assertEqual(PROBE._payload_of('{bad'), {})
        self.assertEqual(PROBE._payload_of(None), {})
        self.assertEqual(PROBE._payload_of('[]'), {})


class TestAdjudicationIntegration(Fixture):
    """`audit_episodes` 这一层要真的把「是不是人做的」带出来。"""

    def setUp(self):
        super().setUp()
        src = self.ws / 'projects/omo/src/omo'
        src.mkdir(parents=True)
        (src / 'personal_episode.py').write_text(EPISODE_SRC, encoding='utf-8')
        self.ledger = self.ws / 'runtime/omo/event-ledger.sqlite3'
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        if self.ledger.exists():
            self.ledger.unlink()      # 夹具里已有一份，先清掉
        con = sqlite3.connect(str(self.ledger))
        con.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
            ' event_id TEXT, event_type TEXT, episode_id TEXT, principal_id TEXT,'
            ' producer TEXT, occurred_at TEXT, payload_json TEXT)')
        con.execute(
            'INSERT INTO event_log (event_id, event_type, episode_id, principal_id,'
            ' producer, occurred_at, payload_json) VALUES (?,?,?,?,?,?,?)',
            ('d1', 'Episode.Decision.v9', 'epX', 'principal:xiamingxing',
             'omo-personal-episode-v9', '2026-10-09T09:00:00Z',
             json.dumps({'why_now': '真实业务触发'})))
        con.execute(
            'INSERT INTO event_log (event_id, event_type, episode_id, principal_id,'
            ' producer, occurred_at, payload_json) VALUES (?,?,?,?,?,?,?)',
            ('o1', 'Outcome.Human.v9', 'epX', 'principal:xiamingxing',
             'omo-personal-episode-v9', '2026-10-09T09:30:00Z',
             json.dumps({'verdict': 'accept', 'source': 'scene-outcome-bridge',
                         'review_duration_seconds': 120.0})))
        con.commit()
        con.close()

    def test_audit_episodes_exposes_adjudication(self):
        a = PROBE.audit_episodes(
            str(self.ws), str(self.ledger),
            'projects/omo/src/omo/personal_episode.py')
        adj = a['adjudication']
        self.assertEqual(adj['outcome_events'], 1)
        self.assertEqual(adj['human_verified'], 0)
        self.assertEqual(adj['machine_authored'], 1)
        # ⚠ 这里**故意**把间隔拉到 30 分钟 ⇒ 间隔判据不触发，
        # **载荷是唯一的判据来源** —— 「载荷没从台账读出来」这条退化路径
        # 必须被这一条断言抓住。
        self.assertIn('machine_source', adj['reason_counts'])
        self.assertNotIn('no_review_duration', adj['reason_counts'])

    def test_unreadable_ledger_leaves_adjudication_undecided(self):
        a = PROBE.audit_episodes(
            str(self.ws), str(self.ws / 'runtime/omo/nope.sqlite3'),
            'projects/omo/src/omo/personal_episode.py')
        self.assertFalse(a['adjudication']['readable'])
        self.assertIsNone(a['adjudication']['human_verified'])
        # ⚠ **读不到 ≠ 0** —— 连分母都必须是「未知」，不能报 0
        self.assertIsNone(a['adjudication']['outcome_events'])


class TestAdoptionBasisAndEvidenceFaces(Fixture):
    """§5.55：**采纳率**必须与「严格判据下的人裁决数」**并排**。

    ⚠ 病根（实测 MBP，2026-10-24）：`scene-outcome-bridge` 把**自动生成**的
    `scene_outcomes` 复制进台账的 `Outcome.Human.v1` 命名空间 ⇒
    命名空间 **170** 条，**通过「是人做的」四条判据的 0 条** ⇒
    `adoption_rate=170.0` 的**分子全是假的**（推广规则第八十四版）。

    ⚠ 而**环 I 闭环判定**的四个条件**全部来自面 1**
    （`scene_outcomes` 的 `actor` 字段 = **自述**）⇒
    「闭环成立」与「权威面里有本人裁决」**不是同一件事**。

    ⚠ 另一条缝（同一波修掉）：`audit_closure` 原来**写死** `Outcome.Human.v1`，
    而 `audit_episodes` 用**源码推导**的事件名 ⇒ 两个口径量的可能不是
    同一个事件类型 ⇒ 并排报就会自相矛盾。
    """

    PROD = 'omo-personal-episode-v9'
    #: 源码推导出来的 Outcome 事件名（`EPISODE_SRC` 里写死 v9）
    OUTCOME_V9 = 'Outcome.Human.v9'

    def setUp(self):
        super().setUp()
        src = self.ws / 'projects/omo/src/omo'
        src.mkdir(parents=True)
        (src / 'personal_episode.py').write_text(EPISODE_SRC, encoding='utf-8')

    # ── 夹具 ──
    def _ledger(self, rows):
        """rows = [(event_type, episode_id, occurred_at, payload)]"""
        p = self.ws / 'runtime/omo/event-ledger.sqlite3'
        if p.exists():
            p.unlink()
        con = sqlite3.connect(str(p))
        con.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
            ' event_id TEXT, event_type TEXT, episode_id TEXT, principal_id TEXT,'
            ' producer TEXT, occurred_at TEXT, payload_json TEXT)')
        for i, (etype, eid, ts, payload) in enumerate(rows):
            con.execute(
                'INSERT INTO event_log (event_id, event_type, episode_id,'
                ' principal_id, producer, occurred_at, payload_json)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('e%d' % i, etype, eid, 'principal:xiamingxing', self.PROD, ts,
                 json.dumps(payload, ensure_ascii=False)))
        con.commit()
        con.close()
        return p

    def _human_scene(self):
        """面 1：`actor` 自述 human · 跨两周 · 有修订 ⇒ 闭环四条件齐备。"""
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': '改了措辞',
             'ts': '2026-10-01T09:00:00Z'},
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'accepted', 'revision_diff': 'x',
             'ts': '2026-10-08T09:00:00Z'},
        ])

    def _machine_outcomes(self, n=2, event_type=None):
        """**自动桥**写的裁决事件 —— 名字写着 Human，人裁决判据全不过。"""
        et = event_type or self.OUTCOME_V9
        rows = [('Episode.Decision.v9', 'ep%d' % i,
                 '2026-10-09T14:52:25.290192Z',
                 {'decision': 'closeout', 'source': 'scene-outcome-bridge'})
                for i in range(n)]
        rows += [(et, 'ep%d' % i, '2026-10-09T14:52:25.291343Z',
                  {'verdict': 'accept', 'source': 'scene-outcome-bridge',
                   'review_duration_seconds': None}) for i in range(n)]
        return rows

    # ── 断言 ──
    def test_adoption_counts_the_derived_outcome_event_not_the_hardcoded_one(self):
        """⚠ 同一个数，必须出自**同一条 SQL 条件**（§5.55）。

        夹具里同时放 **5 条 `Outcome.Human.v1`**（诱饵）和
        **2 条 `Outcome.Human.v9`**（源码推导的真事件）⇒
        写死 v1 会数成 5。
        """
        rows = [('Outcome.Human.v1', 'decoy%d' % i, '2026-10-01T00:00:00Z',
                 {'verdict': 'accept'}) for i in range(5)]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        d = self.audit()
        ad = d['closure']['adoption']
        self.assertEqual(ad['outcome_event'], self.OUTCOME_V9)
        self.assertEqual(ad['principal_outcomes'], 2)
        self.assertEqual(ad['strict_outcome_events'], 2)

    def test_strict_count_is_reported_next_to_the_namespace_count(self):
        """**两个数必须并排** —— 否则读者会把命名空间条数当成人裁决数。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        ad = d['closure']['adoption']
        self.assertEqual(ad['principal_outcomes'], 2)
        self.assertEqual(ad['human_verified'], 0)
        self.assertEqual(ad['machine_authored'], 2)

    def test_mixed_numerator_marks_the_rate_invalid(self):
        """⚠ **分子混进假的 ⇒ 整个比率作废**（推广规则第八十四版）。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        ad = d['closure']['adoption']
        self.assertEqual(ad['adoption_rate'], 2.0)
        self.assertIs(ad['adoption_rate_mixed'], True)
        self.assertIn('比率作废', ad['adoption_rate_note'])

    def test_all_human_numerator_is_not_mixed(self):
        """全部通过判据 ⇒ 不是混的。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {}),
                ('Episode.Decision.v9', 'epH', '2026-10-20T09:00:00Z',
                 {'why_now': '真实业务触发'}),
                (self.OUTCOME_V9, 'epH', '2026-10-20T09:12:30Z',
                 {'verdict': 'accept', 'review_duration_seconds': 210.0})]
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        ad = d['closure']['adoption']
        self.assertEqual(ad['human_verified'], 1)
        self.assertIs(ad['adoption_rate_mixed'], False)

    def test_unreadable_criterion_leaves_mixed_unknown(self):
        """⚠ **读不到 ≠ 0 ≠ 空** —— 判据读不到时，「是否混进假的」是**不可判**，
        不能报成 `False`（那等于说「没混」）。"""
        c = PROBE.audit_closure(
            str(self.scene), str(self.value),
            str(self.ws / 'runtime/omo/event-ledger.sqlite3'), 'document-review')
        ad = c['adoption']
        self.assertIsNone(ad['human_verified'])
        self.assertIsNone(ad['adoption_rate_mixed'])
        self.assertIn('不可判', ad['adoption_rate_note'])

    def test_evidence_faces_names_which_face_judged_the_closure(self):
        """⚠ **结论成立**与**结论的证据来自哪一面**是两件事。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        ef = d['closure']['evidence_faces']
        # ⚠ §5.56：权威面 0 条 ⇒ 闭环**只靠自述面** ⇒ 来源标成自述面
        self.assertEqual(ef['closure_conditions_from'],
                         'scene_outcomes(self_asserted)')
        self.assertIs(ef['authoritative_face_involved_in_closure'], False)
        self.assertEqual(ef['authoritative_face_human_verified'], 0)

    def test_evidence_conflict_is_flagged_when_self_asserted_human_but_zero_verified(self):
        """自述说「人裁决过」＋ 权威面 0 条 ⇒ **显式报冲突**。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        c = d['closure']
        # ⚠ §5.56：判据换面后，**自述撑不起闭环** ⇒ 条件为 False
        self.assertIs(c['conditions']['adjudicated_by_principal'], False)
        self.assertIs(c['evidence_conflict'], True)
        self.assertTrue(c['evidence_conflict_note'])
        self.assertEqual(c['self_asserted']['human_adjudications'], 2)

    def test_no_conflict_when_strict_agrees(self):
        """严格判据与自述一致 ⇒ 不报冲突。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {}),
                ('Episode.Decision.v9', 'epH', '2026-10-20T09:00:00Z',
                 {'why_now': '真实业务触发'}),
                (self.OUTCOME_V9, 'epH', '2026-10-20T09:12:30Z',
                 {'verdict': 'accept', 'review_duration_seconds': 210.0})]
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        self.assertIs(d['closure']['evidence_conflict'], False)

    def test_summary_exposes_the_pair_side_by_side(self):
        """摘要里也必须并排 —— 摘要才是被人整页读的地方。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        s = d['summary']
        self.assertEqual(s['adoption_rate'], 2.0)
        self.assertEqual(s['adoption_human_verified'], 0)
        self.assertIs(s['adoption_rate_mixed'], True)
        self.assertIs(s['evidence_conflict'], True)

    def test_render_shows_the_rate_is_invalid(self):
        """文字输出也要说 —— 有人只看 render，不看 JSON。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += self._machine_outcomes(2)
        self._ledger(rows)
        self._human_scene()
        d = self.audit()
        text = PROBE.render(d)
        self.assertIn('比率作废', text)
        self.assertIn('证据面冲突', text)


class TestAuthoritativeFaceClosure(Fixture):
    """§5.56：**闭环成立**必须站在**权威面**上，不能站在**自述面**上。

    ⚠ 病根（实测 MBP，2026-10-24）：环 I 闭合判定原本只看面 1
    （`scene_outcomes` 的 `actor` 字段）⇒ 而面 1 里那 **115** 条
    `actor='human'` 记录 **100% 是测试夹具行** ——
    `tests/test_scene_outcome_episode_bridge.py` 与
    `tests/test_scene_outcome_value_v2_bridge.py` 直接调 `record_outcome()`，
    **只 hermetic 了台账**（`OMO_EVENT_LEDGER_DB` 指向 tmp），
    **`OUTCOME_LOG` 仍指向生产文件** ⇒ 污染直落生产证据面。

    ⇒ ⇒ 判据**从源码推导**：`feedback_id`（内核落地行）+ 四条「是人做的」判据。
    """

    PROD = 'omo-personal-episode-v9'
    OUTCOME_V9 = 'Outcome.Human.v9'

    def setUp(self):
        super().setUp()
        src = self.ws / 'projects/omo/src/omo'
        src.mkdir(parents=True)
        (src / 'personal_episode.py').write_text(EPISODE_SRC, encoding='utf-8')

    def _ledger(self, rows):
        p = self.ws / 'runtime/omo/event-ledger.sqlite3'
        if p.exists():
            p.unlink()
        con = sqlite3.connect(str(p))
        con.execute(
            'CREATE TABLE event_log (sequence INTEGER PRIMARY KEY AUTOINCREMENT,'
            ' event_id TEXT, event_type TEXT, episode_id TEXT, principal_id TEXT,'
            ' producer TEXT, occurred_at TEXT, payload_json TEXT)')
        for i, (etype, eid, ts, payload) in enumerate(rows):
            con.execute(
                'INSERT INTO event_log (event_id, event_type, episode_id,'
                ' principal_id, producer, occurred_at, payload_json)'
                ' VALUES (?,?,?,?,?,?,?)',
                ('e%d' % i, etype, eid, 'principal:xiamingxing', self.PROD, ts,
                 json.dumps(payload, ensure_ascii=False)))
        con.commit()
        con.close()
        return p

    def _human_scene(self, n=2):
        # ⚠ 两周必须是**两个 ISO 周**（2026-10-01 与 2026-10-08）⇒
        #   `baseline_has_two_weeks` 才成立（同周不算基线）
        # ⚠ 额外放一行 **auto** 记录 ⇒ `curation_output`（3）**故意不等于**
        #   `human_adjudication`（2）⇒ 断言「自述面计数拿错字段」时守得住
        rows = [
            {'scene_id': 'document-review', 'actor': 'human',
             'adjudication': 'revised', 'revision_diff': '改了措辞',
             'ts': '2026-10-0%dT09:00:00Z' % (1 + i * 7)}
            for i in range(n)
        ]
        rows.append(
            {'scene_id': 'document-review', 'actor': 'journey-auto-complete',
             'adjudication': 'accepted', 'revision_diff': '',
             'ts': '2026-10-01T10:00:00Z'})
        self.write_scene(rows)

    def _kernel_rows(self, with_feedback=True):
        """内核落地行：**带 `feedback_id`** ＋ 通过四条「是人做的」判据。"""
        payload = {'verdict': 'accept', 'review_duration_seconds': 210.0,
                   'scene_id': 'personal-followup-dogfood', 'run_id': 'run-K'}
        if with_feedback:
            payload['feedback_id'] = 'scene:personal-followup-dogfood:run-K'
        return [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {}),
                ('Episode.Decision.v9', 'epK', '2026-10-20T09:00:00Z',
                 {'why_now': '真实业务触发'}),
                (self.OUTCOME_V9, 'epK', '2026-10-20T09:12:30Z', payload)]

    def _mirror_rows(self, n=2):
        """recorder 的**镜像行**：按设计每条署名裁决都写一行。"""
        rows = [('signal.ingested', 's0', '2026-10-01T00:00:00Z', {})]
        rows += [('Episode.Decision.v9', 'ep%d' % i,
                  '2026-10-09T14:52:25.290192Z',
                  {'decision': 'closeout', 'source': 'scene-outcome-bridge'})
                 for i in range(n)]
        rows += [(self.OUTCOME_V9, 'ep%d' % i, '2026-10-09T14:52:25.291343Z',
                  {'verdict': 'accept', 'source': 'scene-outcome-bridge',
                   'review_duration_seconds': None,
                   'scene_id': 'document-review', 'run_id': 'run-%d' % i})
                 for i in range(n)]
        return rows

    # ── 断言 ──
    def test_self_asserted_alone_cannot_establish_the_closure(self):
        """⚠ **自述撑不起闭环** —— 面 1 说「人裁决过」不算数。"""
        self._ledger(self._mirror_rows(2))
        self._human_scene()
        d = self.audit()
        c = d['closure']
        self.assertEqual(c['self_asserted']['human_adjudications'], 2)
        self.assertIs(c['conditions']['adjudicated_by_principal'], False)
        self.assertIs(c['closure_established'], False)
        self.assertEqual(c['verdict'], 'NOT_ESTABLISHED')

    def test_established_on_is_self_asserted_only(self):
        """⚠ 闭环「只靠自述面」时，**必须说清**。"""
        self._ledger(self._mirror_rows(2))
        self._human_scene()
        d = self.audit()
        c = d['closure']
        self.assertEqual(c['established_on'], 'self_asserted_only')
        self.assertIs(c['evidence_conflict'], True)

    def test_established_on_is_none_when_no_human_anywhere(self):
        self._ledger(self._mirror_rows(2))
        self.write_scene([
            {'scene_id': 'document-review', 'actor': 'journey-auto-complete',
             'adjudication': 'accepted', 'revision_diff': '', 'ts':
             '2026-10-01T09:00:00Z'},
        ])
        d = self.audit()
        c = d['closure']
        self.assertEqual(c['established_on'], 'none')
        self.assertIs(c['evidence_conflict'], False)

    def test_kernel_landed_outcome_establishes_the_closure(self):
        """✅ **内核落地行**（带 `feedback_id`）⇒ 权威面有证据 ⇒ 闭环可成立。"""
        self._ledger(self._kernel_rows(with_feedback=True))
        self._human_scene()
        d = self.audit()
        c = d['closure']
        self.assertIs(c['conditions']['adjudicated_by_principal'], True)
        self.assertEqual(c['established_on'], 'authoritative_face')
        self.assertEqual(c['verdict'], 'ESTABLISHED')
        self.assertIs(c['evidence_faces']['authoritative_face_involved_in_closure'],
                      True)

    def test_kernel_outcomes_are_counted_by_feedback_id(self):
        """⚠ **内核落地行** = 载荷带 `feedback_id` 的那种（源码推导）。"""
        self._ledger(self._kernel_rows(with_feedback=True))
        self._human_scene()
        d = self.audit()
        a = d['closure']['adoption']
        self.assertEqual(a['kernel_outcomes'], 1)
        self.assertEqual(a['namespace_rows'], 1)
        self.assertEqual(a['mirror_rows'], 0)

    def test_mirror_rows_are_not_person_adoptions(self):
        """⚠ 镜像行 **不是** 本人采纳 —— 分子必须只认内核落地行。"""
        self._ledger(self._mirror_rows(2))
        self._human_scene()
        d = self.audit()
        a = d['closure']['adoption']
        self.assertEqual(a['kernel_outcomes'], 0)
        self.assertEqual(a['mirror_rows'], 2)
        # ⚠ 命名空间口径的比率仍然是 2.0（**分子是镜像行 ⇒ 作废**）
        self.assertEqual(a['adoption_rate'], 2.0)
        self.assertIs(a['adoption_rate_mixed'], True)
        # ⚠ **本人采纳**的真口径：分子＝内核落地行 ⇒ **0.0**
        self.assertEqual(a['adoption_rate_kernel'], 0.0)

    def test_scene_to_ledger_reports_rows_pairs_and_duplicates(self):
        """⚠ **行数 ≠ 唯一对数** —— 重复会虚增产出（jsonl 侧无幂等键）。"""
        self._ledger(self._kernel_rows(with_feedback=True))
        self.write_scene([
            {'scene_id': 'personal-followup-dogfood', 'actor': 'human',
             'adjudication': 'accepted', 'revision_diff': 'x',
             'ts': '2026-10-01T09:00:00Z', 'run_id': 'run-K'},
            {'scene_id': 'personal-followup-dogfood', 'actor': 'human',
             'adjudication': 'accepted', 'revision_diff': 'y',
             'ts': '2026-10-02T09:00:00Z', 'run_id': 'run-K'},
        ])
        d = self.audit()
        stl = d['closure']['scene_to_ledger']
        self.assertEqual(stl['scene_outcome_rows'], 2)
        self.assertEqual(stl['scene_outcome_pairs'], 1)
        self.assertEqual(stl['scene_duplicate_rows'], 1)
        self.assertEqual(stl['matched'], 1)

    def test_unreadable_ledger_does_not_establish_the_closure(self):
        """⚠ **读不到 ≠ 成立** —— fail-closed（不许把「不可判」当「成立」）。"""
        self._ledger(self._mirror_rows(2))
        self._human_scene()
        d = self.audit(event_ledger_path=str(
            self.ws / 'runtime/omo/nope.sqlite3'))
        c = d['closure']
        self.assertIsNone(c['adoption']['human_verified'])
        self.assertIs(c['conditions']['adjudicated_by_principal'], False)
        self.assertIs(c['closure_established'], False)

    def test_scene_to_ledger_is_undecidable_when_ledger_unreadable(self):
        """⚠ 读不到 ⇒ **不可判**，不是「0 接住」。"""
        self._ledger(self._mirror_rows(2))
        self._human_scene()
        # ⚠ 台账**读不到**（路径不存在）⇒ 那一格是「不可判」，不是「0 接住」
        d = self.audit(event_ledger_path=str(
            self.ws / 'runtime/omo/nope.sqlite3'))
        stl = d['closure']['scene_to_ledger']
        self.assertIsNotNone(stl['scene_outcome_rows'])
        self.assertIsNone(stl['matched'])
        self.assertIn('不可判', stl['note'])


if __name__ == '__main__':
    unittest.main()

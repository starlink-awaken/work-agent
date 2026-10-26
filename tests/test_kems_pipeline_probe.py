"""kems 蒸馏链只读探针的合同测试。

W1 第 ② 步要「把蒸馏跑通」。这个探针把蒸馏链的现状变成实测，所以它的合同就是：

  * **verdict 必须归一化** —— 上游把 stdout 原样存进 JSON
    （`"verdict": "PASS",`），不归一化就 `== 'ALERT'` 恒不成立，
    门禁告警会被**静默吞成空列表**（本仓反复要治的「静默零」）
  * **条目属性不得被当成类别** —— 条目里的 `date:` 缩进更深，
    误判成类别会让每类只数中第一条（实测让总数从 133 塌成 16）
  * 「读不到」与「真的是 0」必须分开（instances.yaml 不存在 ≠ 0 条）
  * 「停更」≠「从来没有」：实例数 / 管道快照年龄 / 控制面年龄三者分开报
  * 蒸馏输入必须可见（输入是控制面 → ① 与 ② 之间缺「人工整理」这一步）
  * 只读：不写任何文件、不读域内原始资料内容
"""
from __future__ import annotations

import builtins
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'kems_pipeline_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('kems_pipeline_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

REGISTRY = """manifests:
  - id: personal
    path: ../@个人/DOMAIN.yaml
  - id: work-docs
    path: ../@工作文档/DOMAIN.yaml
  - id: family
    path: ../@家庭生活/DOMAIN.yaml
"""

INSTANCES = """schema: kems-pilot.instances.v1
domain: {domain}
_domain_meta:
  id: {domain}
  default_sensitivity: internal
instances:
  Milestone:
  - id: {domain}-MS-001
    date: 09-30
    title: 里程碑一
    severity: 🟡 即将
    owner: someone
    source: _control/TIMELINE.md
  - id: {domain}-MS-002
    date: 09-17
    title: 里程碑二
    severity: ⚠️
    owner: ''
    source: _control/TIMELINE.md
  - id: {domain}-MS-003
    date: 08-11
    title: 里程碑三
    severity: ⚠️
    owner: ''
    source: _control/key-milestones.yaml
  ProjectPilot: []
  Caliber: []
"""


class Fixture(unittest.TestCase):
    """假 kems 根 + 假 Documents 树。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.kems = self.base / 'kems'
        self.root = self.base / 'docs'
        (self.kems / 'domains').mkdir(parents=True)
        (self.kems / 'evidence').mkdir(parents=True)
        (self.root / '_control').mkdir(parents=True)
        self.registry = self.root / '_control' / 'registry.yaml'
        self.registry.write_text(REGISTRY, encoding='utf-8')
        self.status_path = self.kems / 'domains' / 'domains-pipeline-status.json'

    # -- 造数据 ---------------------------------------------------------
    def make_domain(self, domain_id, folder, instances=True, control=True,
                    control_age_days=0):
        d = self.root / folder
        d.mkdir(parents=True, exist_ok=True)
        if instances:
            p = self.kems / 'domains' / domain_id
            p.mkdir(parents=True, exist_ok=True)
            (p / 'instances.yaml').write_text(
                INSTANCES.format(domain=domain_id), encoding='utf-8')
        if control:
            ctl = d / '_control'
            ctl.mkdir(parents=True, exist_ok=True)
            f = ctl / 'TIMELINE.md'
            f.write_text('timeline', encoding='utf-8')
            ts = time.time() - control_age_days * 86400
            os.utime(f, (ts, ts))
        return d

    def write_status(self, asof=None, domains=None):
        # ⚠⚠ **asof 必须相对今天算**（§5.51）——
        #   原来这里写死 '2026-10-09'，而 `DEFAULT_STALE_DAYS = 14`
        #   ⇒ **日历一走到第 14 天，这个测试就自己翻红**（实测 2026-10-23 起）
        #   ⇒ 那是**定时炸弹**，与被测代码无关 ⇒ **今天起 main 的 CI 都会红**。
        # ⇒ 改成「昨天」⇒ 恒为新鲜 ⇒ 测的仍是它本来要测的那件事。
        if asof is None:
            asof = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        payload = {
            'schema': 'kems-pilot.status.v1',
            'asof': asof,
            'domains': domains if domains is not None else [],
        }
        self.status_path.write_text(json.dumps(payload, ensure_ascii=False),
                                    encoding='utf-8')

    def raw_verdict(self, word):
        """上游把 stdout 行原样存进 JSON —— 就是真实数据的样子。"""
        return json.dumps({'verdict': word}, ensure_ascii=False)[len('{'):-1].rstrip(': ').strip()

    def pipeline_entry(self, domain, intake='PASS', fusion='PASS',
                       artifact='OK', gate='ALERT'):
        """构造一个上游风格的 status 条目（verdict 是带引号的原始串）。"""
        def v(word):
            return {'verdict': json.dumps({'verdict': word}, ensure_ascii=False)
                    .split('"verdict": ')[1].rstrip('}').strip('"'),
                    'exit': 0}
        return {'domain': domain, 'intake': v(intake), 'fusion': v(fusion),
                'artifact': v(artifact), 'gate': v(gate)}

    def make_evidence(self, count=3, age_days=0):
        for i in range(count):
            p = self.kems / 'evidence' / f'e{i}.json'
            p.write_text('{}', encoding='utf-8')
            ts = time.time() - age_days * 86400
            os.utime(p, (ts, ts))

    # -- 运行 ------------------------------------------------------------
    def collect(self, stale_days=14):
        return PROBE.collect(str(self.kems), str(self.registry), stale_days)

    def run_cli(self, extra=()):
        out, err = io.StringIO(), io.StringIO()
        argv = ['--kems-root', str(self.kems), '--root', str(self.root),
                '--registry', str(self.registry)] + list(extra)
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


class VerdictNormalizationTests(unittest.TestCase):
    """verdict 归一化 —— 门禁告警不能被静默吞掉。"""

    def test_plain_word_passes_through(self):
        self.assertEqual(PROBE.normalize_verdict('PASS'), 'PASS')

    def test_raw_stdout_style_is_normalized(self):
        self.assertEqual(PROBE.normalize_verdict('"verdict": "ALERT",'), 'ALERT')
        self.assertEqual(PROBE.normalize_verdict('"verdict": "PASS"'), 'PASS')

    def test_dict_is_unwrapped(self):
        self.assertEqual(PROBE.normalize_verdict({'verdict': 'OK'}), 'OK')

    def test_none_and_garbage_do_not_crash(self):
        self.assertIsNone(PROBE.normalize_verdict(None))
        self.assertIsNone(PROBE.normalize_verdict(123))

    def test_alert_is_not_silently_dropped(self):
        """上游把 stdout 原样存 JSON —— 这是真实数据形状。"""
        raw = json.dumps({'verdict': 'ALERT'}, ensure_ascii=False)
        raw = raw[len('{'):].rstrip('}').rstrip(':').strip()
        self.assertEqual(PROBE.normalize_verdict(raw), 'ALERT')


class InstanceParsingTests(unittest.TestCase):
    """instances.yaml 的极简行解析。"""

    def test_items_are_counted_per_category(self):
        counts, _ = PROBE.parse_instances(INSTANCES.format(domain='personal'))
        self.assertEqual(counts.get('Milestone'), 3)
        self.assertEqual(counts.get('ProjectPilot'), 0)
        self.assertEqual(sum(counts.values()), 3)

    def test_item_attributes_are_not_categories(self):
        """条目里的 date/title/source 缩进更深 —— 误判成类别会只数中第一条。"""
        text = INSTANCES.format(domain='x')
        counts, _ = PROBE.parse_instances(text)
        for attr in ('date', 'title', 'severity', 'owner', 'source'):
            self.assertNotIn(attr, counts,
                             f"条目属性 {attr} 被误当成类别")

    def test_sources_are_collected(self):
        _counts, sources = PROBE.parse_instances(INSTANCES.format(domain='x'))
        self.assertIn('_control/TIMELINE.md', sources)
        self.assertIn('_control/key-milestones.yaml', sources)

    def test_empty_instances_block(self):
        counts, sources = PROBE.parse_instances(
            'schema: kems-pilot.instances.v1\ninstances:\n')
        self.assertEqual(sum(counts.values()), 0)
        self.assertEqual(sources, [])

    def test_no_instances_key(self):
        counts, _ = PROBE.parse_instances('schema: x\ndomain: y\n')
        self.assertEqual(sum(counts.values()), 0)

    def test_indented_item_list_still_counted(self):
        """条目缩进若与类别键不同层，也要能数出来。"""
        text = ('instances:\n'
                '  Milestone:\n'
                '    - id: a\n'
                '      date: 09-30\n'
                '    - id: b\n'
                '      date: 09-17\n')
        counts, _ = PROBE.parse_instances(text)
        self.assertEqual(sum(counts.values()), 2)

    def test_nested_list_inside_item_is_not_counted_as_item(self):
        """条目内部的嵌套列表（如 tags: 下的 - name: x）不是实例 —— 否则条数会虚高。"""
        text = ('instances:\n'
                '  Milestone:\n'
                '  - id: a\n'
                '    title: 里程碑一\n'
                '    tags:\n'
                '    - name: tag1\n'
                '    - name: tag2\n'
                '  - id: b\n'
                '    title: 里程碑二\n')
        counts, _ = PROBE.parse_instances(text)
        self.assertEqual(sum(counts.values()), 2, '嵌套列表被误当成实例')


class StatusTests(Fixture):
    def test_asof_and_age_are_reported(self):
        asof = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        self.write_status(asof=asof)
        d = self.collect()
        self.assertEqual(d['pipeline_asof'], asof)
        self.assertIsNotNone(d['pipeline_status_age_days'])
        self.assertFalse(d['pipeline_status_stale'])

    def test_stale_flag_when_beyond_threshold(self):
        self.write_status(asof='2000-01-01')
        d = self.collect(stale_days=14)
        self.assertTrue(d['pipeline_status_stale'])

    def test_missing_status_is_not_zero(self):
        """快照文件不存在 ≠ 「一切正常」。"""
        d = self.collect()
        self.assertFalse(d['pipeline_status_present'])
        self.assertIsNone(d['pipeline_asof'])
        self.assertFalse(d['pipeline_status_stale'])


class GateAlertTests(Fixture):
    """回归：verdict 未归一化时，gate 告警会被静默吞成空列表。"""

    def test_alert_domain_is_detected_from_raw_verdict(self):
        self.make_domain('personal', '@个人')
        self.write_status(domains=[self.pipeline_entry('personal', gate='ALERT')])
        d = self.collect()
        self.assertIn('personal', d['summary']['gate_alert_domains'])

    def test_ok_domain_is_not_listed(self):
        self.make_domain('work-docs', '@工作文档')
        self.write_status(domains=[self.pipeline_entry('work-docs', gate='OK')])
        d = self.collect()
        self.assertNotIn('work-docs', d['summary']['gate_alert_domains'])
        self.assertEqual(d['summary']['gate_alert_domains'], [])

    def test_pipeline_verdicts_are_normalized_in_output(self):
        self.make_domain('personal', '@个人')
        self.write_status(domains=[self.pipeline_entry('personal')])
        d = self.collect()
        row = next(x for x in d['domains'] if x['id'] == 'personal')
        self.assertEqual(row['pipeline']['intake'], 'PASS')
        self.assertEqual(row['pipeline']['gate'], 'ALERT')


class ControlFreshnessTests(Fixture):
    def test_control_age_is_computed(self):
        self.make_domain('personal', '@个人', control_age_days=5)
        d = self.collect()
        row = next(x for x in d['domains'] if x['id'] == 'personal')
        self.assertTrue(row['control']['exists'])
        self.assertIsNotNone(row['control']['age_days'])

    def test_missing_control_is_not_zero_age(self):
        self.make_domain('personal', '@个人', control=False)
        d = self.collect()
        row = next(x for x in d['domains'] if x['id'] == 'personal')
        self.assertFalse(row['control']['exists'])
        self.assertIsNone(row['control']['age_days'])

    def test_stale_control_domains_listed(self):
        self.make_domain('personal', '@个人', control_age_days=30)
        self.write_status(domains=[])
        d = self.collect(stale_days=14)
        self.assertIn('personal', d['summary']['stale_control_domains'])


class InstancesVsUnreadableTests(Fixture):
    """「读不到」与「真的是 0」必须分开。"""

    def test_missing_instances_yaml_is_not_zero_instances(self):
        self.make_domain('personal', '@个人', instances=False)
        d = self.collect()
        row = next(x for x in d['domains'] if x['id'] == 'personal')
        self.assertFalse(row['instances_present'])
        self.assertEqual(row['instances_total'], 0)

    def test_present_but_empty_is_zero(self):
        p = self.kems / 'domains' / 'personal'
        p.mkdir(parents=True, exist_ok=True)
        (p / 'instances.yaml').write_text('schema: x\ninstances:\n', encoding='utf-8')
        self.make_domain('personal', '@个人', instances=False)
        d = self.collect()
        row = next(x for x in d['domains'] if x['id'] == 'personal')
        self.assertTrue(row['instances_present'])
        self.assertEqual(row['instances_total'], 0)

    def test_domains_with_instances_counted(self):
        self.make_domain('personal', '@个人')
        self.make_domain('work-docs', '@工作文档', instances=False)
        self.make_domain('family', '@家庭生活')
        d = self.collect()
        self.assertEqual(d['summary']['domains_with_instances'], 2)


class DataClassTests(Fixture):
    def test_instances_are_split_by_data_class(self):
        self.make_domain('personal', '@个人')
        self.make_domain('work-docs', '@工作文档')
        self.make_domain('family', '@家庭生活')
        d = self.collect()
        by_class = d['summary']['instances_by_data_class']
        self.assertEqual(by_class.get('internal'), 3)
        self.assertEqual(by_class.get('unit-restricted'), 3)
        self.assertEqual(by_class.get('home-private'), 3)

    def test_include_set_excludes_unit_and_home(self):
        self.make_domain('personal', '@个人')
        self.make_domain('work-docs', '@工作文档')
        self.make_domain('family', '@家庭生活')
        d = self.collect()
        self.assertEqual(d['summary']['instances_in_include_set'], 3)


class DistillInputTests(Fixture):
    """蒸馏输入必须可见 —— 它揭示 ① 与 ② 之间缺「人工整理」这一步。"""

    def test_control_plane_sources_are_surfaced(self):
        self.make_domain('personal', '@个人')
        d = self.collect()
        self.assertIn('_control/TIMELINE.md', d['distill_inputs'])

    def test_source_counts_are_aggregated(self):
        self.make_domain('personal', '@个人')
        self.make_domain('work-docs', '@工作文档')
        d = self.collect()
        self.assertEqual(d['distill_inputs'].get('_control/TIMELINE.md'), 2)


class EvidenceTests(Fixture):
    def test_evidence_files_counted(self):
        self.make_evidence(3)
        d = self.collect()
        self.assertEqual(d['evidence']['count'], 3)

    def test_evidence_subdir_not_counted_as_file(self):
        self.make_evidence(2)
        (self.kems / 'evidence' / 'sub').mkdir()
        d = self.collect()
        self.assertEqual(d['evidence']['count'], 2)

    # ⚠⚠⚥ **§5.108 的实测：一处【假红】** ——
    #   ⚠ **实测（mini · 2026-10-26）**：`~/.kems-pilot/evidence/` 里躺着
    #   ⚠ **一个 `kems-s8-coldstart.py`**（⚠ **它是「冷启动验收协议样例」脚本，
    #   ⚠ **不是 evidence 产物**）⇒ ⇒ **探针把它算进去 ⇒ 读数 89、实际 88**
    #   ⇒ ⇒ **差 1 ⇒ 假红** ⇒ ⇒ **差点把一条对的声明刷成假读数**
    #   ⇒ ⇒ ✅ **口径是探针自己写下的**（docstring：真实产物是 `evidence/*.json`）
    #   ⇒ ⇒ ✅ **所以修实现，不是改口径**
    def test_non_evidence_file_is_not_counted(self):
        self.make_evidence(3)
        (self.kems / 'evidence' / 'kems-s8-coldstart.py').write_text(
            '#!/usr/bin/env python3\n', encoding='utf-8')
        d = self.collect()
        self.assertEqual(d['evidence']['count'], 3,
                         '⚠⚠⚥ **脚本不算 evidence 产物**（⚠ **算进去就差 1 ⇒ 假红**）')

    def test_non_evidence_file_is_still_reported(self):
        """⚠⚠⚥ **不许被悄悄吞掉** —— 它必须被看见（否则就没人会去清理它）。"""
        self.make_evidence(1)
        (self.kems / 'evidence' / 'kems-s8-coldstart.py').write_text(
            'x = 1\n', encoding='utf-8')
        d = self.collect()
        self.assertEqual(d['evidence']['non_artifacts'], ['kems-s8-coldstart.py'])


class ExitCodeTests(Fixture):
    def test_missing_kems_root_returns_1(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = PROBE.main(['--kems-root', str(self.base / 'nope')])
        self.assertEqual(rc, 1)

    def test_clean_run_returns_0(self):
        self.make_domain('personal', '@个人')
        self.write_status(asof='2026-10-09')
        rc, _o, _e = self.run_cli()
        self.assertEqual(rc, 0)

    def test_fail_on_stale_returns_2(self):
        self.write_status(asof='2000-01-01')
        rc, _o, err = self.run_cli(['--fail-on-stale'])
        self.assertEqual(rc, 2)
        self.assertIn('过期', err)

    def test_fail_on_gate_alert_returns_3(self):
        self.make_domain('personal', '@个人')
        self.write_status(domains=[self.pipeline_entry('personal', gate='ALERT')])
        rc, _o, err = self.run_cli(['--fail-on-gate-alert'])
        self.assertEqual(rc, 3)
        self.assertIn('personal', err)

    def test_fail_on_stale_control_returns_4(self):
        self.make_domain('personal', '@个人', control_age_days=30)
        rc, _o, err = self.run_cli(['--fail-on-stale-control'])
        self.assertEqual(rc, 4)

    def test_json_output_is_machine_readable(self):
        self.make_domain('personal', '@个人')
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('domains', data)
        self.assertIn('summary', data)
        self.assertIn('generated_at', data)

    def test_render_mentions_the_manual_step_gap(self):
        """输出必须点明「① 与 ② 之间缺人工整理这一步」，否则缺口会被漏读。"""
        self.make_domain('personal', '@个人')
        rc, out, _e = self.run_cli()
        self.assertEqual(rc, 0)
        self.assertIn('人工整理', out)


class ReadOnlyTests(Fixture):
    def test_probe_writes_nothing(self):
        self.make_domain('personal', '@个人')
        self.make_evidence(2)
        self.write_status(domains=[self.pipeline_entry('personal')])
        before = self.tree()
        self.run_cli(['--json'])
        self.assertEqual(self.tree(), before, '探针留下了写副作用')

    def test_probe_does_not_read_domain_content(self):
        """探针只读 instances.yaml 与状态 JSON —— 不碰域里的控制面与原始资料内容。"""
        d = self.make_domain('personal', '@个人')
        (d / '_control' / 'SENTINEL.md').write_text('SENSITIVE', encoding='utf-8')
        kd = d / '_knowledge'
        kd.mkdir(exist_ok=True)
        (kd / 'SENTINEL.docx').write_text('SENSITIVE', encoding='utf-8')
        self.write_status(domains=[self.pipeline_entry('personal')])

        opened = []
        real_open = builtins.open

        def tracking_open(file, *a, **kw):
            opened.append(str(file))
            return real_open(file, *a, **kw)

        builtins.open = tracking_open
        try:
            self.run_cli(['--json'])
        finally:
            builtins.open = real_open

        registry = str(self.registry)
        for p in opened:
            self.assertNotIn('SENTINEL', p)
            self.assertNotIn('_knowledge', p)
            # 只允许读：注册表 / 管道状态 JSON / 各域 instances.yaml
            # ⚠⚠⚥⚠⚥ **§5.85：加一条【本仓的方案文档】** ——
            #   ⚠ **它是「第 14 面（方案声明 vs 本机读数）」的唯一输入**
            #   ⇒ ⇒ **每个探针都读它**（⚠ **只读**）
            #   ⚠⚠⚥⚠⚥ **而这条契约真正守的边界一个字都没动** ——
            #   ⚠ **它守的是「不许碰域里的控制面与原始资料内容」**
            #   ⇒ ⇒ **上面那两条断言（`SENTINEL` / `_knowledge`）才是真契约**
            #   ⇒ ⇒ ⚠ **方案文档不是「域内容」** ⇒ ⇒ **不在本契约的管辖范围内**
            #   ⚠⚠⚥ **⇒ ⇒ 「新能力撞既有边界」⇒ 【显式放宽并写明理由】**
            #   ⇒ ⇒ **而不是默默放松**（推广规则第二百三十七版）
            self.assertTrue(p.endswith(('registry.yaml',
                                       'domains-pipeline-status.json',
                                       'instances.yaml',
                                       '2026-10-22-GLOBAL-ITERATION-PLAN.md')),
                            f'探针打开了不该打开的文件: {p}')

    def test_probe_does_not_run_kems_scripts(self):
        """探针绝不能执行 kems 脚本 —— 它们会写 ~/.kems-pilot/。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('subprocess', 'os.system', 'os.popen', 'runpy',
                          'import kems', 'from kems'):
            self.assertNotIn(forbidden, src,
                             f'探针出现了执行外部脚本的手段: {forbidden}')


class ReadingVerdictTests(Fixture):
    """**读数必须自带判定**（§5.63）—— 此前这个探针的 JSON **只有数、没有判定**。

    ⚠⚠⚠ **为什么这是真缺口**：§5.63 的盲区普查量到
    `kems_pipeline_probe` 与 `curation_candidates_probe` 两个探针
    **一个判定点都没有** ⇒ 读的人拿到 JSON **看不出「这轮过没过」**
    ⇒ 而它们的退出码条件（管道停更 / gate 告警 / 控制面停更）**只在退出码里**。
    ⇒ ⇒ **判定必须长在读数里**（只报不改判 ⇒ 退出码仍由 `--fail-on-*` 决定）。
    """

    VERDICTS = ('OK', 'STALE_PIPELINE', 'GATE_ALERT', 'STALE_CONTROL',
                'NO_STATUS')

    def test_collect_always_carries_a_verdict(self):
        d = self.collect()
        self.assertIn('verdict', d, '⚠⚠ 读数里没有判定')
        self.assertIn(d['verdict'], self.VERDICTS,
                      '⚠⚠ 判定值不在词表内：%r' % d['verdict'])
        self.assertIsInstance(d['verdict_conditions'], list)
        self.assertIsInstance(d['verdict_detail'], str)

    def test_fresh_everything_is_ok(self):
        self.make_domain('personal', '@个人')
        self.write_status(domains=[self.pipeline_entry('personal', gate='OK')])
        d = self.collect()
        self.assertEqual(d['verdict'], 'OK')
        self.assertEqual(d['verdict_conditions'], [])

    def test_stale_pipeline_status_is_reported(self):
        """⚠⚠ 管道状态快照过期 ⇒ `STALE_PIPELINE`（与退出码 2 同源）。"""
        self.make_domain('personal', '@个人')
        old = (dt.date.today() - dt.timedelta(days=90)).isoformat()
        self.write_status(asof=old, domains=[self.pipeline_entry('personal')])
        d = self.collect()
        self.assertTrue(d['pipeline_status_stale'])
        self.assertEqual(d['verdict'], 'STALE_PIPELINE')
        self.assertIn('STALE_PIPELINE', d['verdict_conditions'])

    def test_gate_alert_is_reported(self):
        """⚠⚠ gate 告警 ⇒ `GATE_ALERT`（与退出码 3 同源）。"""
        self.make_domain('personal', '@个人')
        self.write_status(domains=[self.pipeline_entry('personal', gate='ALERT')])
        d = self.collect()
        self.assertEqual(d['verdict'], 'GATE_ALERT')
        self.assertIn('GATE_ALERT', d['verdict_conditions'])

    def test_stale_control_is_reported(self):
        """⚠⚠ 控制面停更 ⇒ `STALE_CONTROL`（与退出码 4 同源）。"""
        self.make_domain('personal', '@个人', control_age_days=90)
        self.write_status(domains=[self.pipeline_entry('personal', gate='OK')])
        d = self.collect()
        self.assertEqual(d['verdict'], 'STALE_CONTROL')
        self.assertIn('STALE_CONTROL', d['verdict_conditions'])

    def test_missing_status_snapshot_is_not_ok(self):
        """⚠⚠⚠ **「读不到」不许被当成「没异常」**（§5.6：「停更」≠「从来没有」）。

        ⚠ 源码依据：管道状态快照**不存在** ⇒ `pipeline_status_age_days` 是 `None`
        ⇒ `pipeline_status_stale` 本来就是 `False`
        ⇒ **光看 stale 会把它当成「没问题」** ⇒ 必须显式报 `NO_STATUS`。
        """
        self.make_domain('personal', '@个人')
        d = self.collect()
        self.assertFalse(d['pipeline_status_present'])
        self.assertFalse(d['pipeline_status_stale'],
                         '⚠⚠ 快照缺失时 stale 本来就该是 False（读不到 ≠ 过期）')
        self.assertEqual(d['verdict'], 'NO_STATUS')
        self.assertIn('NO_STATUS', d['verdict_conditions'])

    def test_verdict_does_not_change_exit_codes(self):
        """⚠⚠⚠ **只报不改判** —— 加了判定之后，退出码行为必须**一字不变**。"""
        self.make_domain('personal', '@个人')
        old = (dt.date.today() - dt.timedelta(days=90)).isoformat()
        self.write_status(asof=old, domains=[self.pipeline_entry('personal')])
        rc, out, _err = self.run_cli(['--json'])
        self.assertEqual(rc, 0, '⚠⚠ 默认（不带 --fail-on-*）应当 exit 0')
        payload = json.loads(out)
        self.assertEqual(payload['verdict'], 'STALE_PIPELINE')
        rc, _out, _err = self.run_cli(['--json', '--fail-on-stale'])
        self.assertEqual(rc, 2, '⚠⚠ `--fail-on-stale` 的退出码必须是 2（不能被改动）')


if __name__ == '__main__':
    unittest.main()

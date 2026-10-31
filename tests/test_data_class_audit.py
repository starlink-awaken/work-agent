#!/usr/bin/env python3
"""**「知识摄入与索引必须带 `data_class`」体检的合同测试**（§5.142 · hermetic）

⚠⚠⚥ **hermetic**（⚠ 夹具自带假协议契约 ＋ 假方案文档 ＋ 假仓根 ＋ 假机器态）
  ⇒ ⇒ ⚠ **不读真仓、不读真机器** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条检查就红是不许的**

⚠⚠⚥ **夹具的各个面数值必须【互不相同】** —— ⚠ **两个面数值相同 ⇒ ⇒ 换位变异是
  等价变异 ⇒ ⇒ 必被报 MISSED**

⚠⚠⚥ **本波自踩的坑都有钉子** ——
  ① **协议那节的结束锚匹配到起点** ⇒ ⇒ 切出空段 ⇒ ⇒ 词表读成「没有」
  ② **域注册表回落路径少了 `Documents`** ⇒ ⇒ 机器面恒不可判
  ③ **括号前有 `**` 加粗标记** ⇒ ⇒ 跨仓那半点不出来
  ④ **词表空 ⇒ 交集为空 ⇒ 假绿**
  ⑤ **执行面登记的是【部署路径】** ⇒ ⇒ 仓里目录名可能不同 ⇒ ⇒ 末两级找不到
  ⑥ **静态值与动态值是两件事** ⇒ ⇒ 动态那一份是载体，不是承诺
  ⑦ **机器级读数混进仓内确定性读数** ⇒ ⇒ 两机对账造出假差异
"""
from __future__ import annotations

import ast
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'data_class_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))
import data_class_audit as AUDIT        # noqa: E402
import invariant_audit as IA            # noqa: E402
import plan_coverage_probe as PCP       # noqa: E402


# ────────────────────────────────────────────── 夹具：假协议契约

PROTOCOL = '\n'.join([
    '# 假协议',
    '',
    '## 1. 别的',
    '',
    '## 2. 任务信封（POST /jobs）',
    '',
    '```json',
    '{',
    '  "cmd": "python3",                      // 必填，必须在 worker 白名单内',
    '  "args": ["-c", "print(1)"],            // 可选；≤16 个',
    '  "timeout": 30,                          // 可选，秒，≤120',
    '  "data_class": "public",                // 必填: public | internal ；其他值拒收（400）',
    '  "idempotency_key": "my-task-20261019"  // 可选；同 key 重复提交返回原结果',
    '}',
    '```',
    '',
    '## 3. 别的',
    '',
    '## 4. 数据分级守卫（红线落地）',
    '',
    '| data_class | 含义 | worker 策略 |',
    '|---|---|---|',
    '| `public` | 公开网页/公开数据 | 放行 |',
    '| `internal` | 个人/家庭内部数据 | 放行（仅限可信调用方） |',
    '| `unit-restricted` | 单位业务数据 | **协议层拒收**——worker 拒绝执行 |',
    '| `home-private` | 家庭隐私数据 | v0 同上拒收 |',
    '',
    '## 5. 别的',
    '',
    '## 6. 别的',
    '',
    '## 7. 实现登记',
    '',
    '- v0.1 参考实现：`vm-code-01:/opt/worker/app.py`（systemd `worker.service`）',
    '',
])

#: ⚠ **协议里没有分级表的那一份**（⚠ 用来看「词表读不到」时的行为）
PROTOCOL_NO_TAXONOMY = '\n'.join([
    '# 假协议',
    '',
    '## 4. 别的',
    '',
    '| data_class | 含义 | worker 策略 |',
    '|---|---|---|',
    '| `public` | 公开网页/公开数据 | 放行 |',
    '',
])

PLAN = '\n'.join([
    '# 假方案',
    '',
    '### 3.1 不变量（两条）',
    '',
    '1. **登记 ≠ 采集授权** —— 别的。',
    '',
    '2. **知识摄入与索引必须带 `data_class`；单位域资料默认不进个人检索层与个人记忆体。**'
    ' —— ⚠ **本仓那半**；⚠ **仓外那半**（`omostation:memory-rbac.yaml` · '
    '`local-ops:bin/funes-push.sh`）⇒ ⇒ **本仓判不了**。',
    '',
    '### 3.2 别的',
    '',
])

#: ⚠ **方案里没点名仓外那半的那一份**（⚠ 加粗标记在括号前面）
PLAN_NO_CROSS = '\n'.join([
    '# 假方案',
    '',
    '### 3.1 不变量（两条）',
    '',
    '1. **登记 ≠ 采集授权** —— 别的。',
    '',
    '2. **知识摄入与索引必须带 `data_class`；单位域资料默认不进个人检索层与个人记忆体。**'
    ' —— ⚠ **本仓那半**；⚠ **仓外那半**还没点名。',
    '',
    '### 3.2 别的',
    '',
])


# ────────────────────────────────────────────── 夹具：假仓根 ＋ 假机器态

DELIVER_SH = '\n'.join([
    '#!/bin/bash',
    '# 任务注册：scripts/tasks/*.py（公开数据源，data_class=public）',
    'payload=$(python3 - << \'PY\'',
    'import json',
    'print(json.dumps({"cmd": "python3", "args": ["-c", "x"], "timeout": 30,',
    '                  "data_class": "public"}))',
    'PY',
    ')',
    '',
])

WORKER_PY = '\n'.join([
    'ALLOWED_DATA_CLASSES = {"public", "internal"}',
    'FORBIDDEN_DATA_CLASSES = {"unit-restricted", "home-private"}',
    '',
    'SUMMARY = {"cmd": "ps"}',
    '',
    '',
    'def handle(data):',
    '    data_class = data.get("data_class")',
    '    if data_class in FORBIDDEN_DATA_CLASSES:',
    '        return {"error": "data_class not allowed"}',
    '    if data_class not in ALLOWED_DATA_CLASSES:',
    '        return {"error": "unrecognized data_class"}',
    '    return {"cmd": data.get("cmd"), "args": data.get("args"),',
    '            "timeout": data.get("timeout"), "data_class": data_class,',
    '            "idempotency_key": data.get("idempotency_key")}',
    '',
])

FIXTURE_PY = '\n'.join([
    'ALLOWED = {"cmd": "python3", "args": ["-c", "x"], "data_class": "public"}',
    'DENIED = {"cmd": "python3", "args": ["-c", "y"], "data_class": "unit-restricted"}',
    'OTHER = {"cmd": "node", "args": ["-e", "z"], "timeout": 30,',
    '         "data_class": "internal"}',
    '',
])

REGISTRY = '\n'.join([
    'manifests:',
    '  - id: work-docs',
    '    path: @工作文档',
    '  - id: personal',
    '    path: @个人',
    '',
])


def build_repo(base):
    """⚠ **假仓根**（⚠ 投递面 · 执行面 · 夹具各一份）。"""
    root = Path(base) / 'repo'
    (root / 'scripts').mkdir(parents=True)
    (root / 'services' / 'lb-worker').mkdir(parents=True)
    (root / 'tests' / 'compliance').mkdir(parents=True)
    (root / 'scripts' / 'deliver.sh').write_text(DELIVER_SH, encoding='utf-8')
    (root / 'services' / 'lb-worker' / 'app.py').write_text(WORKER_PY,
                                                             encoding='utf-8')
    (root / 'tests' / 'compliance' / 'test_guard.py').write_text(FIXTURE_PY,
                                                                  encoding='utf-8')
    return root


def build_docs(base):
    """⚠ **假知识根**（⚠ 域注册表 ＋ 一个单位域 ＋ 一个个人域）。"""
    docs = Path(base) / 'docs'
    ctrl = docs / '@公共' / '_control'
    ctrl.mkdir(parents=True)
    (docs / '@工作文档').mkdir(parents=True)
    (docs / '@个人').mkdir(parents=True)
    (ctrl / 'L4-DOMAIN-REGISTRY.yaml').write_text(REGISTRY, encoding='utf-8')
    return docs


def write_claude_json(base):
    """⚠ **假 MCP 配置**（⚠ 空 ⇒ ⇒ 没有 cockpit 摄入根）。"""
    p = Path(base) / 'claude.json'
    p.write_text(json.dumps({'mcpServers': {}}), encoding='utf-8')
    return p


class FixtureCase(unittest.TestCase):
    """⚠ **夹具**（⚠ 假协议 ＋ 假方案 ＋ 假仓 ＋ 假机器态 ⇒ ⇒ 不读真仓真机器）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.repo = build_repo(self.base)
        self.docs = build_docs(self.base)
        self.claude = write_claude_json(self.base)
        self.out = self.run_audit()

    def tearDown(self):
        self._tmp.cleanup()

    def run_audit(self, **kw):
        params = dict(
            root=self.repo, plan_text=PLAN, protocol_text=PROTOCOL,
            registry=str(self.docs / '@公共' / '_control' /
                         'L4-DOMAIN-REGISTRY.yaml'),
            claude_json=str(self.claude),
            environ={'KOS_L4_ROOT': str(self.docs)},
            timeout=10, now='2026-10-29T00:00:00Z')
        params.update(kw)
        return AUDIT.audit(**params)

    def row(self, cid):
        for r in self.out['verdicts']['rows']:
            if r['id'] == cid:
                return r
        self.fail('没有这条检查：%s' % cid)


class DeclarationSurfaceTests(FixtureCase):
    """⚠ **声明面** —— ⚠ 词表 · 信封键 · 锚点 · 站点 · 声明。"""

    def rewrite(self, rel, text):
        (self.repo / rel).write_text(text, encoding='utf-8')
        self.out = self.run_audit()

    def test_taxonomy_has_four_classes(self):
        self.assertEqual(len(self.out['declaration']['taxonomy']), 4)

    def test_allowed_and_forbidden_come_from_the_strategy_column(self):
        d = self.out['declaration']
        self.assertEqual(d['allowed'], ['public', 'internal'])
        self.assertEqual(d['forbidden'], ['unit-restricted', 'home-private'])

    def test_envelope_required_keys_are_cmd_and_data_class(self):
        self.assertEqual(self.out['declaration']['envelope_required'],
                         ['cmd', 'data_class'])

    def test_envelope_anchor_is_not_the_audited_key(self):
        """⚠⚠⚥ **锚点不许是被审的那个键** ⇒ ⇒ **判据不许自证**。"""
        self.assertEqual(self.out['declaration']['envelope_anchor'], 'cmd')
        self.assertNotEqual(self.out['declaration']['envelope_anchor'],
                            AUDIT.CLASS_KEY)

    def test_the_protocol_section_is_not_empty(self):
        """⚠⚠⚥ **⚠ 切片器的结束锚若匹配到起点 ⇒ ⇒ 切出空段 ⇒ ⇒ 词表读成「没有」**。"""
        self.assertEqual(self.row('taxonomy')['state'], AUDIT.INTACT)
        self.assertEqual(len(self.out['declaration']['taxonomy']), 4)

    def test_missing_protocol_is_unjudgeable_not_empty(self):
        self.out = self.run_audit(protocol_text='')
        self.assertEqual(self.row('taxonomy')['state'], AUDIT.UNJUDGEABLE)
        self.assertEqual(self.out['declaration']['taxonomy'], {})

    def test_sites_are_split_by_role(self):
        d = self.out['declaration']
        self.assertEqual(d['envelope_sites_total'], 5)
        self.assertEqual(d['envelope_sites_production'], 2)
        self.assertEqual(d['envelope_sites_fixture'], 3)

    def test_declared_class_is_read_from_the_comment_only(self):
        """⚠⚠⚥ **代码里的赋值不是声明** ⇒ ⇒ 声明面不许被实测污染。"""
        self.assertEqual(self.out['declaration']['declared_classes'],
                         {'scripts/deliver.sh': 'public'})
        self.assertNotIn('services/lb-worker/app.py',
                         self.out['declaration']['declared_classes'])

    def test_a_code_assignment_is_not_a_declaration(self):
        self.assertIsNone(AUDIT.declared_class(
            'x = 1\ndata_class = data.get("data_class")\n'))
        self.assertEqual(
            AUDIT.declared_class('# data_class=public\n'), 'public')


class DeliveryTests(FixtureCase):
    """⚠ **投递面** —— ⚠ 每个信封面站点都得带那一列。"""

    def rewrite(self, rel, text):
        (self.repo / rel).write_text(text, encoding='utf-8')
        self.out = self.run_audit()

    def test_every_site_carries_the_class(self):
        self.assertEqual(self.row('envelope_sites')['state'], AUDIT.INTACT)

    def test_a_site_without_the_class_is_violated(self):
        self.rewrite('scripts/deliver.sh', '\n'.join([
            '#!/bin/bash',
            'payload=$(python3 - << \'PY\'',
            'import json',
            'print(json.dumps({"cmd": "python3", "args": ["-c", "x"]}))',
            'PY',
            ')',
            '',
        ]))
        self.assertEqual(self.row('envelope_sites')['state'], AUDIT.VIOLATED)

    def test_a_value_outside_the_taxonomy_is_violated(self):
        self.rewrite('tests/compliance/test_guard.py', '\n'.join([
            'ALLOWED = {"cmd": "python3", "args": ["-c", "x"],',
            '          "data_class": "bogus"}',
            '',
        ]))
        self.assertEqual(self.row('envelope_values')['state'], AUDIT.VIOLATED)

    def test_production_may_not_send_a_forbidden_class(self):
        self.rewrite('scripts/deliver.sh', '\n'.join([
            '#!/bin/bash',
            '# 任务注册（公开数据源，data_class=public）',
            'payload=$(python3 - << \'PY\'',
            'import json',
            'print(json.dumps({"cmd": "python3", "args": ["-c", "x"],',
            '                  "data_class": "unit-restricted"}))',
            'PY',
            ')',
            '',
        ]))
        self.assertEqual(self.row('production_class')['state'], AUDIT.VIOLATED)

    def test_a_fixture_may_send_a_forbidden_class(self):
        """⚠ **夹具故意送拒收类去验拒收逻辑** ⇒ ⇒ 那不是投递面的违规。"""
        self.assertEqual(self.row('production_class')['state'], AUDIT.INTACT)

    def test_declaration_must_match_the_actual_value(self):
        self.rewrite('scripts/deliver.sh', '\n'.join([
            '#!/bin/bash',
            '# 任务注册（公开数据源，data_class=public）',
            'payload=$(python3 - << \'PY\'',
            'import json',
            'print(json.dumps({"cmd": "python3", "args": ["-c", "x"],',
            '                  "data_class": "internal"}))',
            'PY',
            ')',
            '',
        ]))
        self.assertEqual(self.row('declared_vs_actual')['state'], AUDIT.VIOLATED)

    def test_static_values_are_inside_the_taxonomy(self):
        self.assertEqual(self.row('envelope_values')['state'], AUDIT.INTACT)

    def test_the_declaration_and_the_actual_value_agree(self):
        self.assertEqual(self.row('declared_vs_actual')['state'], AUDIT.INTACT)

    def test_a_dynamic_value_is_a_carrier_not_a_producer(self):
        """⚠⚠⚥ **静态＝这一列是这一处选定的**；⚠ **动态＝这一列只是载体**。"""
        kinds = [s['kind'] for s in self.out['declaration']['envelope_sites']]
        self.assertEqual(kinds.count('producer'), 4)
        self.assertEqual(kinds.count('carrier'), 1)

    def test_a_dynamic_site_without_a_guard_is_unjudgeable(self):
        self.rewrite('services/lb-worker/app.py', '\n'.join([
            'ALLOWED_DATA_CLASSES = {"public", "internal"}',
            'FORBIDDEN_DATA_CLASSES = {"unit-restricted", "home-private"}',
            '',
            '',
            'def handle(data):',
            '    data_class = data.get("data_class")',
            '    return {"cmd": data.get("cmd"), "data_class": data_class}',
            '',
        ]))
        self.assertEqual(self.row('envelope_values')['state'], AUDIT.UNJUDGEABLE)


class EnforcementTests(FixtureCase):
    """⚠ **执行面** —— ⚠ 拒收 · 分级集合 · 缺失怎么办。"""

    def rewrite(self, rel, text):
        (self.repo / rel).write_text(text, encoding='utf-8')
        self.out = self.run_audit()

    def test_worker_is_found_by_the_protocol_registration(self):
        """⚠⚠⚥ **执行面在哪儿由协议说了算** ⇒ ⇒ 登记的是【部署路径】。"""
        self.assertEqual(self.out['declaration']['impl_registration'],
                         'worker/app.py')
        self.assertEqual(self.row('worker_forbid')['state'], AUDIT.INTACT)

    def test_forbidden_set_must_cover_the_taxonomy(self):
        self.rewrite('services/lb-worker/app.py', '\n'.join([
            'ALLOWED_DATA_CLASSES = {"public", "internal"}',
            'FORBIDDEN_DATA_CLASSES = {"home-private"}',
            '',
            '',
            'def handle(data):',
            '    data_class = data.get("data_class")',
            '    if data_class in FORBIDDEN_DATA_CLASSES:',
            '        return {"error": "no"}',
            '    if data_class not in ALLOWED_DATA_CLASSES:',
            '        return {"error": "no"}',
            '    return {"cmd": data.get("cmd"), "data_class": data_class}',
            '',
        ]))
        self.assertEqual(self.row('worker_forbid')['state'], AUDIT.VIOLATED)

    def test_class_partition_must_match_the_taxonomy(self):
        self.rewrite('services/lb-worker/app.py', '\n'.join([
            'ALLOWED_DATA_CLASSES = {"public", "internal", "extra"}',
            'FORBIDDEN_DATA_CLASSES = {"unit-restricted", "home-private"}',
            '',
            '',
            'def handle(data):',
            '    data_class = data.get("data_class")',
            '    if data_class in FORBIDDEN_DATA_CLASSES:',
            '        return {"error": "no"}',
            '    if data_class not in ALLOWED_DATA_CLASSES:',
            '        return {"error": "no"}',
            '    return {"cmd": data.get("cmd"), "data_class": data_class}',
            '',
        ]))
        self.assertEqual(self.row('worker_partition')['state'], AUDIT.VIOLATED)

    def test_the_class_partition_matches_the_taxonomy(self):
        self.assertEqual(self.row('worker_partition')['state'], AUDIT.INTACT)

    def test_missing_class_is_rejected_via_get(self):
        self.assertEqual(self.row('worker_missing')['state'], AUDIT.INTACT)

    def test_subscript_access_is_not_a_rejection(self):
        """⚠⚠⚥ **`.get()` ⇒ 缺失即拒收；⚠ 下标 ⇒ 缺失即 500 ⇒ ⇒ 那不是拒收**。"""
        src = '\n'.join([
            'ALLOWED_DATA_CLASSES = {"public"}',
            '',
            '',
            'def handle(data):',
            '    data_class = data["data_class"]',
            '    if data_class not in ALLOWED_DATA_CLASSES:',
            '        return {"error": "no"}',
            '    return data_class',
            '',
        ])
        p = self.base / 'subscript.py'
        p.write_text(src, encoding='utf-8')
        guard = AUDIT.class_membership_guard(p)
        self.assertIsNotNone(guard)
        self.assertTrue(guard['guarded'])
        self.assertEqual([g for g in guard['guarded'] if g['from_get']], [])

    def test_missing_worker_is_unjudgeable(self):
        (self.repo / 'services' / 'lb-worker' / 'app.py').unlink()
        self.out = self.run_audit()
        self.assertEqual(self.row('worker_forbid')['state'], AUDIT.UNJUDGEABLE)
        self.assertEqual(self.row('worker_partition')['state'],
                         AUDIT.UNJUDGEABLE)


class IndexTests(FixtureCase):
    """⚠ **索引面** —— ⚠ 每一行都得带分级；⚠ 默认纳入不许含拒收类。"""

    def test_index_outputs_stay_inside_the_taxonomy(self):
        self.assertEqual(self.row('index_taxonomy')['state'], AUDIT.INTACT)

    def test_curation_default_excludes_forbidden_classes(self):
        self.assertEqual(self.row('curation_default')['state'], AUDIT.INTACT)

    def test_curation_rows_carry_the_class(self):
        self.assertEqual(self.row('curation_rows')['state'], AUDIT.INTACT)

    def test_an_empty_taxonomy_must_not_make_the_curation_check_green(self):
        """⚠⚠⚥ **词表读不出拒收类 ⇒ ⇒ 空集交出来 ≠ 「没破」**。"""
        self.out = self.run_audit(protocol_text=PROTOCOL_NO_TAXONOMY)
        self.assertEqual(self.row('curation_default')['state'],
                         AUDIT.UNJUDGEABLE)


class RetrievalTests(FixtureCase):
    """⚠ **检索层**（⚠ 机器级）—— ⚠ 单位域有没有落在个人检索层覆盖里。"""

    def test_a_covered_unit_domain_is_violated(self):
        self.assertEqual(self.row('unit_exposure')['state'], AUDIT.VIOLATED)
        self.assertIs(self.out['machine']['unit_exposed'], True)

    def test_an_uncovered_unit_domain_is_intact(self):
        other = self.base / 'elsewhere'
        other.mkdir()
        self.out = self.run_audit(environ={'KOS_L4_ROOT': str(other)})
        self.assertEqual(self.row('unit_exposure')['state'], AUDIT.INTACT)
        self.assertIs(self.out['machine']['unit_exposed'], False)

    def test_an_unreadable_registry_is_unjudgeable_not_false(self):
        """⚠⚠⚥ **「不知道有没有暴露」≠「没有暴露」**。"""
        self.out = self.run_audit(registry=str(self.base / 'missing.yaml'))
        self.assertEqual(self.row('unit_exposure')['state'], AUDIT.UNJUDGEABLE)
        self.assertIsNone(self.out['machine']['unit_exposed'])


class CrossRepoTests(FixtureCase):
    """⚠ **跨仓面** —— ⚠ 仓外那半逐条点名 ⇒ ⇒ **不许折成「没破」**。"""

    def test_cross_repo_surfaces_are_named_from_the_declaration(self):
        """⚠⚠⚥ **清单不许手写** ⇒ ⇒ **判据跟着声明长**。"""
        self.assertEqual([c['surface'] for c in self.out['cross_repo']['rows']],
                         ['omostation:memory-rbac.yaml',
                          'local-ops:bin/funes-push.sh'])

    def test_cross_repo_is_unjudgeable_not_intact(self):
        for row in self.out['cross_repo']['rows']:
            self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)

    def test_a_missing_cross_repo_declaration_is_reported(self):
        """⚠⚠⚥ **声明里没点名 ⇒ ⇒ 不许报「0 条 ⇒ ⇒ 没问题」**。"""
        self.out = self.run_audit(plan_text=PLAN_NO_CROSS)
        self.assertEqual(len(self.out['cross_repo']['rows']), 1)
        self.assertEqual(self.out['cross_repo']['rows'][0]['state'],
                         AUDIT.UNJUDGEABLE)

    def test_bold_markers_before_the_parenthesis_are_tolerated(self):
        """⚠⚠⚥ **括号前有 `**` 加粗标记** ⇒ ⇒ 认不出就变成「0 条」**。"""
        body = '⚠ **仓外那半**（`a:b` · `c:d`）⇒ ⇒ 本仓判不了。'
        self.assertEqual(AUDIT.parse_cross_repo_surfaces(body),
                         [('a', 'b'), ('c', 'd')])

    def test_a_surface_that_is_actually_here_is_flagged(self):
        """⚠⚠⚥ **声明说它在别的仓 ⇒ ⇒ 但本仓有 ⇒ ⇒ 判据失配**。"""
        (self.repo / 'memory-rbac.yaml').write_text('x: 1\n', encoding='utf-8')
        self.out = self.run_audit()
        row = [c for c in self.out['cross_repo']['rows']
               if c['path'] == 'memory-rbac.yaml'][0]
        self.assertTrue(row['in_this_repo'])
        self.assertIn('判据失配', row['reason'])


class AggregateTests(FixtureCase):
    """⚠ **四个面** —— ⚠ 声明 / 可判 / 判定 / 跨仓。"""

    def test_four_faces_are_present(self):
        for key in ('declaration', 'judgable', 'verdicts', 'cross_repo'):
            self.assertIn(key, self.out)
        self.assertIn('machine', self.out)

    def test_broken_dominates_unjudgeable(self):
        """⚠⚠⚥ **聚合不许盖住更坏的那一条**。"""
        self.assertEqual(self.out['verdicts']['state'], AUDIT.VIOLATED)

    def test_the_machine_row_is_marked_machine_dependent(self):
        self.assertTrue(self.row('unit_exposure')['machine_dependent'])
        self.assertFalse(self.row('taxonomy')['machine_dependent'])

    def test_repo_only_excludes_the_machine_row(self):
        """⚠⚠⚥ **机器级读数不许混进仓内确定性读数** ⇒ ⇒ 否则两机对账造假差异。"""
        v = self.out['verdicts']
        self.assertEqual(v['violated'], 1)
        self.assertEqual(v['repo_only']['violated'], 0)
        self.assertEqual(v['repo_only']['intact'], 12)
        self.assertEqual(v['repo_only']['unjudgeable'], 2)

    def test_the_machine_reading_is_reported_separately(self):
        self.assertIs(self.out['machine']['unit_exposed'], True)
        self.assertIn('work-docs', self.out['machine']['unit_restricted_domains'])

    def test_buckets_split_by_who_can_judge(self):
        buckets = self.out['judgable']['buckets']
        # ⚠⚠⚥ **§5.160：机器级判据从 1 条变 2 条** ——
        #   ⚠ **家庭域那一条是本波新加的**（⚠ 之前只有单位域被守 ⇒ 家庭域静默破约）
        self.assertEqual(buckets['MACHINE'], 2)
        self.assertEqual(buckets['CROSS_REPO'], 2)
        self.assertEqual(buckets['REPO'], 12)


class ScriptShapeContract(unittest.TestCase):
    """⚠⚠⚥ **脚本本身的形状** —— ⚠ 家规与仓级不变量。"""

    def setUp(self):
        with io.open(SCRIPT, encoding='utf-8') as fh:
            self.source = fh.read()
        self.tree = ast.parse(self.source)

    def test_the_script_has_no_python_source_path_literal(self):
        bad = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_script_uses_no_subprocess(self):
        for name in ('run', 'check_output', 'check_call', 'Popen'):
            self.assertNotIn('subprocess.%s' % name, self.source)

    def test_the_script_declares_no_fail_on_face(self):
        flags = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_is_not_a_probe(self):
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_copy_the_guard_implementation(self):
        for body in ('[ xX]', r'[\w/#.-]', r'(?<![\w/#.-])'):
            self.assertNotIn(body, self.source)

    def test_the_script_writes_nothing(self):
        """⚠⚠⚥ **只读** ⇒ ⇒ 不许有写调用。"""
        banned = ('write_text', 'write_bytes', 'writelines', 'unlink',
                  'rmtree', 'mkdir', 'makedirs', 'copy2', 'copyfile',
                  'copytree', 'move', 'rename')
        used = {n.func.attr for n in ast.walk(self.tree)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertEqual(sorted(used & set(banned)), [])


class RealRepoContract(unittest.TestCase):
    """⚠ **真仓断言** —— ⚠ 那才是 CI 上的真闸（⚠ 只钉关系，⚠ 不钉绝对数）。"""

    def setUp(self):
        with io.open(ROOT / PCP.PLAN_DOC, encoding='utf-8') as fh:
            self.plan = fh.read()
        pointer = AUDIT.taxonomy_pointer() or ''
        m = re.match(r'^\s*(\S+)\s*§\s*([0-9.]+)', pointer)
        self.protocol_rel = m.group(1) if m else AUDIT.PROTOCOL_REL
        with io.open(ROOT / self.protocol_rel, encoding='utf-8') as fh:
            self.protocol = fh.read()

    def data_class_invariant(self):
        hits = [i for i in IA.parse_invariants(self.plan)
                if AUDIT.CLASS_KEY in ((i['title'] or '') + '\n'
                                       + (i['body'] or ''))]
        self.assertEqual(len(hits), 1,
                         '§3.1 里提到 data_class 的不变量必须恰好一条')
        return hits[0]

    def test_the_real_plan_has_a_data_class_invariant(self):
        self.assertIn(AUDIT.CLASS_KEY, self.data_class_invariant()['title'])

    def test_the_real_data_class_invariant_is_no_longer_pending(self):
        """⚠⚠⚥ **点头之后它不再是「建议新增」** ⇒ ⇒ 也不许再等点头。"""
        self.assertFalse(self.data_class_invariant()['pending'])

    def test_the_real_plan_names_the_cross_repo_surfaces(self):
        surfaces = AUDIT.parse_cross_repo_surfaces(
            self.data_class_invariant()['body'])
        self.assertTrue(surfaces, '§3.1 那条必须点名仓外那半')
        for repo, path in surfaces:
            self.assertTrue(repo)
            self.assertTrue(path)

    def test_the_real_protocol_declares_the_key_as_required(self):
        env = AUDIT.parse_envelope_keys(self.protocol)
        self.assertIn(AUDIT.CLASS_KEY, env['required'])

    def test_the_real_protocol_declares_both_strategies(self):
        tax = AUDIT.parse_taxonomy(self.protocol)
        self.assertTrue(tax['allowed'], '协议的分级表里必须有放行类')
        self.assertTrue(tax['forbidden'], '协议的分级表里必须有拒收类')

    def test_the_real_taxonomy_pointer_points_at_the_protocol(self):
        self.assertIn('TASK-PROTOCOL', AUDIT.taxonomy_pointer() or '')


class HomePrivateExposureContract(unittest.TestCase):
    """⚠⚠⚥ **§5.160：家庭域暴露判据** —— ⚠ **之前机器上只有单位域那一条**。

    ⚠ **破约的那一半是【静默】的**：⚠ 方案承诺「单位域/家庭域不进个人检索层」
    ⚠ ⇒ ⇒ ⚠ 而 `family` 在 mini 上就落在覆盖里（⚠ §5.160 实测）
    ⚠ ⇒ ⇒ ⚠ **没有人守它** ⇒ ⇒ ⚠ **机器每天看不出自己破了约**
    """

    def _run(self, registry_text=None, registry_path=None):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        repo = build_repo(base)
        docs = Path(base) / 'docs'
        ctrl = docs / '@公共' / '_control'
        ctrl.mkdir(parents=True)
        (docs / '@工作文档').mkdir(parents=True)
        (docs / '@家庭生活').mkdir(parents=True)
        reg = ctrl / 'L4-DOMAIN-REGISTRY.yaml'
        if registry_text is not None:
            reg.write_text(registry_text, encoding='utf-8')
        claude = write_claude_json(base)
        out = AUDIT.audit(
            root=repo, plan_text=PLAN, protocol_text=PROTOCOL,
            registry=registry_path or str(reg),
            claude_json=str(claude),
            environ={'KOS_L4_ROOT': str(docs)},
            timeout=10, now='2026-10-29T00:00:00Z')
        rows = {r['id']: r for r in out['verdicts']['rows']}
        return out, rows

    def tearDown(self):
        if hasattr(self, '_tmp'):
            self._tmp.cleanup()

    def test_family_domain_under_root_is_reported_as_violation(self):
        out, rows = self._run(
            'manifests:\n  - id: family\n    path: @家庭生活\n')
        # ⚠⚠⚥ **先断言「这条判据在」** ⇒ ⇒ 判据被摘掉时报的是【断言失败】
        #   ⚠ 而不是 KeyError ⇒ ⇒ **崩溃型不算抓住**（⚠ §5.115 的纪律）
        self.assertIn('home_private_exposure', rows,
                      '⚠ 家庭域那一条判据不见了')
        self.assertEqual(rows['home_private_exposure']['state'], 'VIOLATED')
        self.assertTrue(rows['home_private_exposure']['machine_dependent'])
        self.assertEqual(out['machine']['home_private_domain_count'], 1)

    def test_unreadable_registry_is_unjudgeable_not_intact(self):
        """⚠⚠⚥ **读不到 ⇒ 不可判**（⚠ **不许报「没有家庭域被覆盖」**）"""
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, 'MISSING.yaml')
            out, rows = self._run(registry_path=missing)
        self.assertIn('home_private_exposure', rows,
                      '⚠ 家庭域那一条判据不见了')
        self.assertIn('unit_exposure', rows)
        self.assertEqual(rows['home_private_exposure']['state'], 'UNJUDGEABLE')
        self.assertEqual(rows['unit_exposure']['state'], 'UNJUDGEABLE')

    def test_unreadable_registry_is_not_folded_into_empty_list(self):
        """⚠⚠⚥ **§5.160：审计层不许把 `None` 折回 `[]`** ——
        ⚠ **`[]` 会被读成「一个域都没被覆盖」** ⇒ ⇒ ⚠ **那是假话**
        """
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, 'MISSING.yaml')
            out, _rows = self._run(registry_path=missing)
        self.assertIsNone(out['machine']['unit_restricted_domains'])
        self.assertIsNone(out['machine']['home_private_domains'])
        self.assertIsNone(out['machine']['unit_restricted_domain_count'])
        self.assertIsNone(out['machine']['home_private_domain_count'])

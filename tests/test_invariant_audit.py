"""**「方案不变量」体检** 的合同测试（§5.141 · **hermetic**）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假方案文档 ＋ 假台账 ＋ 假仓根**
⇒ ⇒ ⚠ **不读真仓** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条不变量就红是不许的**。

⚠⚠⚥⚠§ **⚠ 夹具的数必须【互不相同】** ——
  ⇒ ⇒ ⚠ **两个面的数值相同 ⇒ ⇒ 换位变异是【等价变异】⇒ ⇒ 必被报 MISSED**
  ⇒ ⇒ ⚠ **而等价变异不算**（⚠ 推广规则第三百二十版）⇒ ⇒ **夹具这里必须错开**
  ⇒ ⇒ ⚠ 本夹具：桶 **5 / 2 / 1** · 判定 **3 / 1 / 4** · 写能力 **5 / 3 / 1 / 4 / 2**
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'invariant_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('invariant_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠ **假方案文档的 §3.1** —— ⚠ 形状必须【真的像】那一节
#: ⚠ **八条**：⚠ ①②③④⑤ 既有 · ⑥ 待点头 · ⑦ 另一条跨仓 · ⑧ **锚点落空**
FIXTURE_SECTION_31 = (
    '### 3.1 不变量（既有五条不破坏 + 一条待你点头）\n\n'
    '1. **登记 ≠ 采集授权** —— `config/assets.json`（home+cloud）与 '
    '`scripts/ops_engine/config/ops_config.json`（work_lab）**不合并**。\n'
    '2. **单位域事实不自动进家庭域管道** —— 两域裁决路径各归各的 L1 台账，不做自动同步。\n'
    '3. **只读报告器不获得写能力** —— 密钥扫描/清单类工具保持只读；'
    '`secretctl`/Keychain 写路径与它分开。\n'
    '4. **家庭域授权独立于单位实验网** —— `home-agent` 不并入 work-agent/local-ops。\n'
    '5. **`config/ports.json` 不并入 omostation `port-registry.yaml`** —— 该裁决已做出。\n\n'
    '> **建议新增第 6 条（需你点头才生效）**：\n'
    '> **「知识摄入与索引必须带 data_class；单位域资料默认不进个人检索层。」**\n'
    '> 说明：这**不是推翻**第 ② 条。\n\n'
    '7. **另一条跨仓的** —— 跨仓那件事不做自动同步。\n'
    '8. **锚点落空的那条** —— 这一条正文里没有任何判据锚点。\n\n'
    '### 3.2 六个 SSOT 收口\n\n'
    '| 事实 | 现状 | 收口后 | 动作 |\n|---|---|---|---|\n'
    '| 资产 | 23 条 | 声明态 | 补观测值 |\n\n'
)

#: ⚠ **假 AGENTS.md 台账** —— ⚠ 每一行都是【声明面】
FIXTURE_AGENTS = (
    '# 运行契约登记表\n\n'
    '| 工具 | 适用 | 只读？ | 说明 |\n'
    '|---|---|---|---|\n'
    '| `scripts/fake_ro.py` | 双机 | 是 | **只读**：什么都不写 |\n'
    '| `scripts/fake_helper.py` | 双机 | 是 | **只读**：纯函数 |\n'
    '| `scripts/fake_writer.py` | 双机 | 是 | **只读**：⚠ 声称只读 |\n'
    '| `scripts/fake_copier.py` | 双机 | 是 | **只读**：写临时副本 |\n'
    '| `scripts/fake_copier2.py` | 双机 | 是 | **只读**：也写临时副本 |\n'
    '| `scripts/fake_free.py` | 双机 | 否 | **不只读**：随便写 |\n'
)

#: ⚠ **假只读工具**（⚠ 形状必须【真的像】它要抓的那个形状）
FIXTURE_SCRIPTS = {
    'scripts/fake_ro.py': 'def read(path):\n    return path\n',
    'scripts/fake_helper.py': 'def helper(a, b):\n    return a + b\n',
    # ⚠⚠⚥ **这个必须【真的能写业务状态】** —— ⚠ 四处写形状
    'scripts/fake_writer.py': (
        'import os\n'
        'import shutil\n\n\n'
        'def write_it(path, data):\n'
        '    with open(path, "w") as fh:\n'
        '        fh.write(data)\n'
        '    os.remove(path)\n'
        '    shutil.rmtree(path)\n'
    ),
    # ⚠ **写临时副本** —— ⚠ 目标落在 tempfile 造出来的目录里
    'scripts/fake_copier.py': (
        'import tempfile\n'
        'from pathlib import Path\n\n\n'
        'def copy_it(source):\n'
        '    tmp = tempfile.mkdtemp(prefix="fixture-")\n'
        '    dst = Path(tmp) / "copy.py"\n'
        '    dst.write_bytes(source)\n'
        '    return dst\n'
    ),
    'scripts/fake_copier2.py': (
        'import tempfile\n'
        'from pathlib import Path\n\n\n'
        'def copy_it2(source):\n'
        '    tmp = tempfile.mkdtemp(prefix="fixture2-")\n'
        '    dst = Path(tmp) / "copy2.py"\n'
        '    dst.write_bytes(source)\n'
        '    return dst\n'
    ),
    'scripts/fake_free.py': 'def free(path):\n    open(path, "w").close()\n',
}

#: ⚠ **假资产台账** —— ⚠ 形状必须【真的像】`config/assets.json`
FIXTURE_ASSETS = {
    'schema_version': 'fixture.assets/v1',
    'purpose': '资产事实与只读观测注册',
    'authority_roots': {'work-agent': 'repository root'},
    'coverage': {
        'in_scope_domains': ['home', 'cloud'],
        'out_of_scope_domains': ['work_lab'],
        'out_of_scope_note': '单位实验网不纳入本注册表的观测与采集范围',
        'reconciliation': '两域物理隔离，不做自动同步',
    },
    'assets': [
        {'asset_id': 'h1', 'domain': 'home', 'ssh_alias': 'h1',
         'authority_path': 'local-ops/h1', 'collection_policy': 'authorized_read'},
        {'asset_id': 'w1', 'domain': 'work_lab', 'ssh_alias': 'w1',
         'collection_policy': 'skip_pending'},
    ],
}

#: ⚠ **假采集台账**
FIXTURE_OPS = {
    'engine': 'fixture',
    'nodes': [{'id': 'w1'}],
    'bots_fleet': [],
}

#: ⚠ **假端口索引**
FIXTURE_PORTS = {
    'schema_version': 'fixture.ports/v1',
    'scope_note': '本表不覆盖、不复制、不替代 omostation 的端口声明。',
    'external_registries': [
        {'name': 'omostation', 'path': '~/elsewhere/port-registry.yaml',
         'scope': '别人的端口声明', 'relationship': 'reference-only'},
    ],
    'ports': [],
}


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


class FixtureCase(unittest.TestCase):
    """⚠ **夹具基类** —— ⚠ 每次都在临时目录里造一个假仓。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='wa91-fixture-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def build(self, agents=None, assets=None, ops=None, ports=None,
              scripts=None, plan=None, extra_files=None, **kwargs):
        """⚠ 造一个假仓并跑一次体检（⚠ **全部输入都是夹具**）。"""
        write(self.root, 'AGENTS.md',
              FIXTURE_AGENTS if agents is None else agents)
        write(self.root, AUDIT.ASSETS_REL,
              json.dumps(FIXTURE_ASSETS if assets is None else assets,
                         ensure_ascii=False))
        write(self.root, AUDIT.OPS_CONFIG_REL,
              json.dumps(FIXTURE_OPS if ops is None else ops, ensure_ascii=False))
        write(self.root, AUDIT.PORTS_REL,
              json.dumps(FIXTURE_PORTS if ports is None else ports,
                         ensure_ascii=False))
        for rel, body in (FIXTURE_SCRIPTS if scripts is None else scripts).items():
            write(self.root, rel, body)
        for rel, body in (extra_files or {}).items():
            write(self.root, rel, body)
        text = FIXTURE_SECTION_31 if plan is None else plan
        return AUDIT.audit(text, self.root, **kwargs)

    # ── 便利取数

    def row(self, out, number):
        for r in out['invariants']:
            if r['number'] == number:
                return r
        self.fail('⚠ 找不到第 %d 条不变量' % number)


class ParsingTests(FixtureCase):
    """⚠ **声明面** —— §3.1 的抽取。"""

    def test_section_31_is_found(self):
        out = self.build()
        self.assertEqual(out['scale']['invariants_total'], 8)

    def test_numbered_items_are_extracted(self):
        out = self.build()
        self.assertEqual(self.row(out, 1)['title'], '登记 ≠ 采集授权')
        self.assertEqual(self.row(out, 5)['title'],
                         '`config/ports.json` 不并入 omostation `port-registry.yaml`')

    def test_pending_item_is_marked(self):
        out = self.build()
        row = self.row(out, 6)
        self.assertTrue(row['pending'])
        self.assertIn('data_class', row['title'])

    def test_pending_is_not_counted_as_existing(self):
        out = self.build()
        self.assertEqual(out['scale']['pending_declared'], 1)

    def test_missing_section_31_is_unreadable_not_empty(self):
        out = self.build(plan='## 1. 别的\n\n没有 §3.1。\n')
        self.assertFalse(out['readable'])
        self.assertEqual(out['verdict'], 'UNREADABLE')

    def test_empty_plan_is_unreadable(self):
        out = self.build(plan='')
        self.assertFalse(out['readable'])
        self.assertEqual(out['verdict'], 'UNREADABLE')

    def test_section_31_stops_at_the_next_heading(self):
        body = AUDIT.section_31(FIXTURE_SECTION_31 + '\n## 4. 十个角度\n\n1. **别的** —— x\n')
        self.assertNotIn('别的', body)

    def test_titles_are_kept_with_backticks(self):
        out = self.build()
        self.assertIn('port-registry.yaml', self.row(out, 5)['title'])


class AnchorTests(FixtureCase):
    """⚠ **锚点** —— 判据不许静默跳过。"""

    def test_each_invariant_matches_exactly_one_anchor(self):
        out = self.build()
        for row in out['invariants']:
            self.assertLessEqual(len(row['anchors']), 1, row)

    def test_anchor_may_live_in_the_title(self):
        out = self.build()
        self.assertEqual(self.row(out, 5)['anchors'], ['port_registry'])

    def test_anchor_miss_is_unjudgeable_not_skipped(self):
        out = self.build()
        row = self.row(out, 8)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('判据失配', row['reason'])

    def test_multiple_anchors_are_unjudgeable(self):
        plan = FIXTURE_SECTION_31.replace(
            '8. **锚点落空的那条** —— 这一条正文里没有任何判据锚点。',
            '8. **两条都中** —— `secretctl` 与 自动同步 同时出现。')
        out = self.build(plan=plan)
        row = self.row(out, 8)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('锚点多重', row['reason'])


class InvariantOneTests(FixtureCase):
    """⚠ **不变量 ①「登记 ≠ 采集授权」**。"""

    def test_all_good_is_intact(self):
        out = self.build()
        self.assertEqual(self.row(out, 1)['state'], AUDIT.INTACT)

    def test_missing_authorization_field_is_unjudgeable(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        del assets['assets'][1]['collection_policy']
        out = self.build(assets=assets)
        row = self.row(out, 1)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('两个字段', row['reason'])

    def test_missing_registration_field_is_unjudgeable(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        del assets['assets'][0]['domain']
        out = self.build(assets=assets)
        self.assertEqual(self.row(out, 1)['state'], AUDIT.UNJUDGEABLE)

    def test_out_of_scope_with_authorization_is_violated(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        assets['assets'][1]['collection_policy'] = 'authorized_read'
        out = self.build(assets=assets)
        row = self.row(out, 1)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('越域', row['reason'])

    def test_out_of_scope_domains_are_read_from_the_file(self):
        # ⚠ **口径必须从文件里读** —— ⚠ 若判据把 work_lab 写死，
        # ⚠ 这一条就【判不出来】⇒ ⇒ **等价变异抓不到** ⇒ ⇒ 所以这里要【决定性】
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        assets['coverage']['out_of_scope_domains'] = ['home']
        out = self.build(assets=assets)
        # ⚠ home 那条是 authorized_read ⇒ ⇒ 越域且有授权 ⇒ ⇒ **破了**
        self.assertEqual(self.row(out, 1)['state'], AUDIT.VIOLATED)

    def test_out_of_scope_domains_hardcoded_would_be_caught(self):
        # ⚠ **对照**：⚠ 若域名单被写死成 work_lab，⚠ 上面那条就变成 INTACT
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        assets['coverage']['out_of_scope_domains'] = ['home']
        out = self.build(assets=assets)
        self.assertNotEqual(self.row(out, 1)['state'], AUDIT.INTACT)

    def test_merged_ledgers_are_violated(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        assets['authority_roots'] = {'ops': 'scripts/ops_engine/config/ops_config.json'}
        out = self.build(assets=assets)
        row = self.row(out, 1)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('合成一份', row['reason'])

    def test_missing_ledger_is_unjudgeable(self):
        out = self.build(ops={'engine': 'x'})
        self.assertEqual(self.row(out, 1)['state'], AUDIT.INTACT)
        out2 = self.build()
        (self.root / AUDIT.ASSETS_REL).unlink()
        out3 = AUDIT.audit(FIXTURE_SECTION_31, self.root)
        self.assertEqual(self.row(out3, 1)['state'], AUDIT.UNJUDGEABLE)


class InvariantTwoTests(FixtureCase):
    """⚠ **不变量 ②「不自动进家庭域管道」** —— ⚠ 跨仓 ⇒ 本仓判不了。"""

    def test_it_is_cross_repo(self):
        out = self.build()
        self.assertEqual(self.row(out, 2)['bucket'], AUDIT.BUCKET_CROSS)

    def test_it_is_unjudgeable_not_intact(self):
        out = self.build()
        row = self.row(out, 2)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertNotEqual(row['state'], AUDIT.INTACT)

    def test_declaration_presence_is_reported(self):
        out = self.build()
        self.assertIn('声明在不在：在', self.row(out, 2)['reason'])

    def test_missing_declaration_is_still_unjudgeable(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        assets['coverage']['reconciliation'] = '随便写点什么'
        out = self.build(assets=assets)
        row = self.row(out, 2)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('声明在不在：不在', row['reason'])


class WriteShapeTests(unittest.TestCase):
    """⚠ **写形状** —— ⚠ 判据的引擎（⚠ 按【调用签名】判，⚠ 不靠类型猜）。"""

    def shapes(self, src):
        return AUDIT.scan_write_shapes(src, 'fixture')

    def test_open_write_mode_is_a_write(self):
        hits = self.shapes('def f(p):\n    open(p, "w")\n')
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['target_kind'], 'BUSINESS')

    def test_open_append_mode_is_a_write(self):
        self.assertEqual(len(self.shapes('def f(p):\n    open(p, "a")\n')), 1)

    def test_open_read_mode_is_not_a_write(self):
        self.assertEqual(len(self.shapes('def f(p):\n    open(p, "r")\n')), 0)

    def test_open_keyword_mode_is_seen(self):
        self.assertEqual(len(self.shapes('def f(p):\n    open(p, mode="w")\n')), 1)

    def test_str_replace_with_two_args_is_not_a_write(self):
        self.assertEqual(len(self.shapes('def f(s):\n    return s.replace("a", "b")\n')), 0)

    def test_str_replace_with_three_args_is_not_a_write(self):
        self.assertEqual(len(self.shapes('def f(s):\n    return s.replace("a", "b", 1)\n')), 0)

    def test_path_replace_with_one_arg_is_a_write(self):
        hits = self.shapes('def f(p, q):\n    return p.replace(q)\n')
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['shape'], '.replace(Path)')

    def test_datetime_replace_with_keywords_is_not_a_write(self):
        src = ('def f(d):\n'
               '    return d.replace(tzinfo=None)\n')
        self.assertEqual(len(self.shapes(src)), 0)

    def test_os_remove_is_a_write(self):
        hits = self.shapes('import os\ndef f(p):\n    os.remove(p)\n')
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['shape'], 'os.remove')

    def test_shutil_rmtree_is_a_write(self):
        hits = self.shapes('import shutil\ndef f(p):\n    shutil.rmtree(p)\n')
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['shape'], 'shutil.rmtree')

    def test_write_text_is_a_write(self):
        hits = self.shapes('def f(p, s):\n    p.write_text(s)\n')
        self.assertEqual(len(hits), 1)

    def test_file_write_is_a_write(self):
        hits = self.shapes('def f(p, s):\n    with open(p, "w") as fh:\n        fh.write(s)\n')
        self.assertEqual(len(hits), 2)

    def test_temp_propagation_is_transitive(self):
        src = ('import tempfile\n'
               'from pathlib import Path\n\n\n'
               'def f(source):\n'
               '    tmp = tempfile.mkdtemp(prefix="x-")\n'
               '    dst = Path(tmp) / "c.py"\n'
               '    dst.write_bytes(source)\n'
               '    return dst\n')
        hits = self.shapes(src)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['target_kind'], 'TEMPORARY')

    def test_copy_writes_to_the_destination(self):
        src = ('import shutil\n'
               'import tempfile\n'
               'from pathlib import Path\n\n\n'
               'def f(src):\n'
               '    tmp = tempfile.mkdtemp(prefix="x-")\n'
               '    dst = Path(tmp) / "c.py"\n'
               '    shutil.copy2(str(src), str(dst))\n'
               '    return dst\n')
        hits = self.shapes(src)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['target_kind'], 'TEMPORARY')

    def test_unparsable_source_returns_none(self):
        self.assertIsNone(AUDIT.scan_write_shapes('def f(:\n', 'fixture'))

    def test_read_only_source_has_no_shapes(self):
        self.assertEqual(self.shapes('def f(p):\n    return p\n'), [])


class InvariantThreeTests(FixtureCase):
    """⚠ **不变量 ③「只读报告器不获得写能力」**。"""

    def test_declared_set_is_read_from_the_ledger(self):
        out = self.build()
        self.assertEqual(out['write_capability']['declared'], 5)

    def test_not_readonly_rows_are_excluded(self):
        out = self.build()
        names = [r['script'] for r in out['write_capability']['rows']]
        self.assertNotIn('scripts/fake_free.py', names)

    def test_self_is_excluded(self):
        out = self.build()
        names = [r['script'] for r in out['write_capability']['rows']]
        self.assertNotIn('scripts/%s' % AUDIT.SELF_BASENAME, names)

    def test_self_is_excluded_even_when_the_ledger_lists_it(self):
        # ⚠⚠⚥ **自指剔除必须真的生效** —— ⚠ 台账里列出本判据时，⚠ 它不许进那个集合
        #   ⇒ ⇒ ⚠ 否则「登记本判据进 AGENTS.md」这件事本身会改变读数
        agents = FIXTURE_AGENTS.replace(
            '| `scripts/fake_free.py` | 双机 | 否 | **不只读**：随便写 |',
            '| `scripts/fake_free.py` | 双机 | 否 | **不只读**：随便写 |\n'
            '| `scripts/%s` | 双机 | 是 | **只读**：本判据自己 |' % AUDIT.SELF_BASENAME)
        out = self.build(agents=agents)
        names = [r['script'] for r in out['write_capability']['rows']]
        self.assertNotIn('scripts/%s' % AUDIT.SELF_BASENAME, names)
        self.assertEqual(len(names), 5)

    def test_business_write_is_violated(self):
        out = self.build()
        row = self.row(out, 3)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('写能力', row['reason'])

    def test_business_write_sites_are_counted(self):
        out = self.build()
        self.assertEqual(out['write_capability']['business_write_sites'], 4)

    def test_temporary_write_sites_are_counted_separately(self):
        out = self.build()
        self.assertEqual(out['write_capability']['temporary_write_sites'], 2)

    def test_scale_and_harm_are_two_numbers(self):
        out = self.build()
        wc = out['write_capability']
        self.assertEqual(wc['scripts_with_write'], 3)
        self.assertEqual(wc['scripts_with_business_write'], 1)
        self.assertNotEqual(wc['business_write_sites'], wc['temporary_write_sites'])

    def test_unparsable_script_makes_it_unjudgeable(self):
        scripts = dict(FIXTURE_SCRIPTS)
        scripts['scripts/fake_ro.py'] = 'def f(:\n'
        out = self.build(scripts=scripts)
        row = self.row(out, 3)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('不可判 ≠ 没破', row['reason'])

    def test_missing_script_makes_it_unjudgeable(self):
        scripts = dict(FIXTURE_SCRIPTS)
        del scripts['scripts/fake_ro.py']
        out = self.build(scripts=scripts)
        self.assertEqual(self.row(out, 3)['state'], AUDIT.UNJUDGEABLE)

    def test_empty_declaration_is_unjudgeable(self):
        out = self.build(agents='# 台账\n\n没有表格。\n')
        row = self.row(out, 3)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('读不到 ≠ 没有', row['reason'])

    def test_only_temp_writes_is_intact(self):
        scripts = dict(FIXTURE_SCRIPTS)
        scripts['scripts/fake_writer.py'] = FIXTURE_SCRIPTS['scripts/fake_copier.py']
        out = self.build(scripts=scripts)
        row = self.row(out, 3)
        self.assertEqual(row['state'], AUDIT.INTACT)
        self.assertIn('不算破', row['reason'])


class InvariantFourTests(FixtureCase):
    """⚠ **不变量 ④「家庭域授权独立于单位实验网」**。"""

    def test_no_vendored_copy_is_intact(self):
        out = self.build()
        self.assertEqual(self.row(out, 4)['state'], AUDIT.INTACT)

    def test_vendored_copy_is_violated(self):
        out = self.build(extra_files={'home-agent/plan/x.md': 'x\n'})
        row = self.row(out, 4)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('并成一份', row['reason'])

    def test_home_records_without_anchor_are_unjudgeable(self):
        assets = json.loads(json.dumps(FIXTURE_ASSETS))
        del assets['assets'][0]['ssh_alias']
        del assets['assets'][0]['authority_path']
        out = self.build(assets=assets)
        row = self.row(out, 4)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('寻址锚点', row['reason'])


class InvariantFiveTests(FixtureCase):
    """⚠ **不变量 ⑤「ports.json 不并入 port-registry.yaml」**。"""

    def test_reference_only_is_intact(self):
        out = self.build()
        self.assertEqual(self.row(out, 5)['state'], AUDIT.INTACT)

    def test_relationship_change_is_violated(self):
        ports = json.loads(json.dumps(FIXTURE_PORTS))
        ports['external_registries'][0]['relationship'] = 'merged'
        out = self.build(ports=ports)
        row = self.row(out, 5)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('并入了', row['reason'])

    def test_embedded_copy_is_violated(self):
        ports = json.loads(json.dumps(FIXTURE_PORTS))
        ports['external_registries'][0]['ports'] = [{'port': 1}, {'port': 2}]
        out = self.build(ports=ports)
        self.assertEqual(self.row(out, 5)['state'], AUDIT.VIOLATED)

    def test_missing_scope_note_is_unjudgeable(self):
        ports = json.loads(json.dumps(FIXTURE_PORTS))
        ports['scope_note'] = '随便写点什么'
        out = self.build(ports=ports)
        row = self.row(out, 5)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('声明面没了', row['reason'])

    def test_a_writer_of_port_registry_is_violated(self):
        out = self.build(extra_files={
            'scripts/fake_port_writer.py': (
                'def f():\n'
                '    open("~/elsewhere/port-registry.yaml", "w").close()\n'
            ),
        })
        row = self.row(out, 5)
        self.assertEqual(row['state'], AUDIT.VIOLATED)
        self.assertIn('port-registry', ' '.join(row['evidence']))

    def test_a_reader_of_port_registry_is_not_a_violation(self):
        out = self.build(extra_files={
            'scripts/fake_port_reader.py': (
                'def f(p):\n'
                '    return open("~/elsewhere/port-registry.yaml", "r").read()\n'
            ),
        })
        self.assertEqual(self.row(out, 5)['state'], AUDIT.INTACT)


class InvariantSixTests(FixtureCase):
    """⚠ **不变量 ⑥「知识摄入必须带 data_class」** —— ⚠ 待点头。"""

    def test_it_is_pending(self):
        out = self.build()
        self.assertEqual(self.row(out, 6)['bucket'], AUDIT.BUCKET_PENDING)

    def test_it_is_unjudgeable_not_intact(self):
        out = self.build()
        row = self.row(out, 6)
        self.assertEqual(row['state'], AUDIT.UNJUDGEABLE)
        self.assertIn('不可判 ≠ 没破', row['reason'])

    def test_an_effective_one_goes_to_the_new_criterion(self):
        """⚠⚠⚥ **点头之后 ⇒ ⇒ 那一条不再走「待点头」那条路** ⇒ ⇒ 交给 §5.142 那份判据。"""
        pending_block = (
            '> **建议新增第 6 条（需你点头才生效）**：\n'
            '> **「知识摄入与索引必须带 data_class；单位域资料默认不进个人检索层。」**\n'
            '> 说明：这**不是推翻**第 ② 条。\n\n'
        )
        self.assertIn(pending_block, FIXTURE_SECTION_31)
        plan = FIXTURE_SECTION_31.replace(
            pending_block,
            '6. **知识摄入与索引必须带 data_class；单位域资料默认不进个人检索层。**'
            ' —— 别的。\n\n')
        out = self.build(plan=plan)
        row = self.row(out, 6)
        self.assertNotEqual(row['bucket'], AUDIT.BUCKET_PENDING)
        self.assertIsNotNone(row['parts'])
        self.assertIn('cross_repo', row['parts'])
        self.assertIn('machine', row['parts'])


class FaceTests(FixtureCase):
    """⚠ **四个面** —— ⚠ 不许折成一个数。"""

    def test_buckets_are_counted_separately(self):
        out = self.build()
        sc = out['scale']
        self.assertEqual(sc['bucket_REPO'], 5)
        self.assertEqual(sc['bucket_CROSS_REPO'], 2)
        self.assertEqual(sc['bucket_PENDING'], 1)

    def test_verdicts_are_counted_separately(self):
        out = self.build()
        vd = out['verdicts']
        self.assertEqual(vd['intact'], 3)
        self.assertEqual(vd['violated'], 1)
        self.assertEqual(vd['unjudgeable'], 4)

    def test_bucket_and_verdict_numbers_differ(self):
        out = self.build()
        sc = out['scale']
        vd = out['verdicts']
        self.assertNotEqual(sc['bucket_REPO'], sc['bucket_CROSS_REPO'])
        self.assertNotEqual(sc['bucket_CROSS_REPO'], sc['bucket_PENDING'])
        self.assertNotEqual(vd['intact'], vd['violated'])
        self.assertNotEqual(vd['violated'], vd['unjudgeable'])
        self.assertNotEqual(vd['intact'], vd['unjudgeable'])

    def test_rows_are_listed_by_number(self):
        out = self.build()
        self.assertEqual(out['verdicts']['violated_rows'], [3])
        self.assertEqual(out['verdicts']['intact_rows'], [1, 4, 5])

    def test_verdict_reflects_the_harm_face(self):
        out = self.build()
        self.assertEqual(out['verdict'], 'VIOLATED')

    def test_verdict_is_partly_judgeable_when_nothing_broken(self):
        scripts = dict(FIXTURE_SCRIPTS)
        scripts['scripts/fake_writer.py'] = FIXTURE_SCRIPTS['scripts/fake_copier.py']
        out = self.build(scripts=scripts)
        self.assertEqual(out['verdict'], 'PARTLY_JUDGEABLE')

    def test_detail_carries_the_same_numbers_as_the_fields(self):
        out = self.build()
        sc, vd, wc = out['scale'], out['verdicts'], out['write_capability']
        self.assertIn(str(sc['invariants_total']), out['detail'])
        self.assertIn(str(vd['violated']), out['detail'])
        self.assertIn(str(vd['unjudgeable']), out['detail'])
        self.assertIn(str(wc['business_write_sites']), out['detail'])
        self.assertIn(str(wc['temporary_write_sites']), out['detail'])

    def test_summary_numbers_are_not_swapped(self):
        out = self.build()
        wc = out['write_capability']
        self.assertNotEqual(wc['business_write_sites'], wc['temporary_write_sites'])
        self.assertIn('写业务状态 %d 处' % wc['business_write_sites'], out['detail'])
        self.assertIn('写临时副本 %d 处' % wc['temporary_write_sites'], out['detail'])

    def test_every_row_carries_a_reason(self):
        out = self.build()
        for row in out['invariants']:
            self.assertTrue(row['reason'], row)

    def test_every_row_carries_a_bucket_and_a_state(self):
        out = self.build()
        for row in out['invariants']:
            self.assertIn(row['state'], (AUDIT.INTACT, AUDIT.VIOLATED, AUDIT.UNJUDGEABLE))
            self.assertIn(row['bucket'], (AUDIT.BUCKET_REPO, AUDIT.BUCKET_CROSS,
                                          AUDIT.BUCKET_PENDING))

    def test_scale_face_has_a_note(self):
        self.assertIn('规模', self.build()['scale']['note'])


class ProvenanceTests(FixtureCase):
    """⚠ **读数的出处**。"""

    def test_provenance_is_reported(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            AUDIT.main(['--root', str(self.root), '--now', '2026-01-02T03:04:05Z', '--json'])
        data = json.loads(buf.getvalue())
        prov = data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)
        self.assertIn('machine_node', prov)

    def test_now_is_injectable(self):
        out = self.build()
        prov = provenance(now='2026-01-02T03:04:05Z')
        self.assertEqual(prov['measured_from'], '2026-01-02T03:04:05Z')

    def test_json_mode_prints_json(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            AUDIT.main(['--root', str(self.root), '--now', '2026-01-02T03:04:05Z', '--json'])
        data = json.loads(buf.getvalue())
        self.assertIn('verdict', data)
        self.assertEqual(data['provenance']['measured_from'], '2026-01-02T03:04:05Z')

    def test_text_mode_prints_a_summary(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            AUDIT.main(['--root', str(self.root), '--now', '2026-01-02T03:04:05Z'])
        self.assertIn('方案不变量体检', buf.getvalue())


class RealRepoTests(unittest.TestCase):
    """⚠ **真仓断言** —— ⚠ 那才是 CI 上的真闸（⚠ 只钉关系，⚠ 不钉绝对数）。"""

    def setUp(self):
        self.text = AUDIT._sla.read_text(str(ROOT / AUDIT._pcp.PLAN_DOC))
        self.assertIsNotNone(self.text)

    def test_the_plan_really_has_invariants(self):
        invs = AUDIT.parse_invariants(self.text)
        self.assertGreaterEqual(len(invs), 5)
        # ⚠⚠⚥ **带 `data_class` 的那条不许再是「待点头」** ⇒ ⇒ **点头之后它就是既有不变量**
        #   ⇒ ⇒ ⚠ 钉【关系】不钉【绝对数】⇒ ⇒ ⚠ 以后再加待点头的不变量不许红
        for inv in invs:
            if 'data_class' in ((inv.get('title') or '') + (inv.get('body') or '')):
                self.assertFalse(inv['pending'])

    def test_every_real_invariant_matches_exactly_one_anchor(self):
        for inv in AUDIT.parse_invariants(self.text):
            hay = inv['title'] + '\n' + inv['body']
            hits = [name for name, rx in AUDIT.ANCHORS if rx.search(hay)]
            self.assertEqual(len(hits), 1, inv['title'])

    def test_the_criterion_itself_is_read_only(self):
        src = (ROOT / 'scripts' / AUDIT.SELF_BASENAME).read_text(encoding='utf-8')
        hits = AUDIT.scan_write_shapes(src, AUDIT.SELF_BASENAME)
        self.assertIsNotNone(hits)
        biz = [h for h in hits if h['target_kind'] == 'BUSINESS']
        self.assertEqual(biz, [], '⚠ 本判据自己不许写业务状态')

    def test_the_criterion_has_no_posix_trap(self):
        src = (ROOT / 'scripts' / AUDIT.SELF_BASENAME).read_text(encoding='utf-8')
        for bad in ('subprocess.run', 'check_output', 'check_call'):
            self.assertNotIn(bad, src)


class DeclarationSurfaceTests(FixtureCase):
    """⚠ **声明面的两个口径** —— ⚠ 严格 / 宽松 / 否定面。"""

    def test_strict_and_loose_are_two_numbers(self):
        out = self.build()
        wc = out['write_capability']
        self.assertEqual(wc['declared_strict'], 5)
        self.assertEqual(wc['declared_loose'], 5)
        self.assertEqual(wc['declared'], 5)

    def test_a_compound_word_readonly_lands_in_loose_only(self):
        agents = FIXTURE_AGENTS.replace(
            '| `scripts/fake_ro.py` | 双机 | 是 | **只读**：什么都不写 |',
            '| `scripts/fake_ro.py` | 双机 | 是 | **WAL 感知只读连接的唯一真源** |')
        out = self.build(agents=agents)
        wc = out['write_capability']
        self.assertEqual(wc['declared_strict'], 4)
        self.assertEqual(wc['declared_loose'], 5)
        self.assertEqual(wc['declared'], 5)
        self.assertEqual(wc['only_loose'], ['scripts/fake_ro.py'])

    def test_the_union_is_scanned_not_just_the_strict_set(self):
        agents = FIXTURE_AGENTS.replace(
            '| `scripts/fake_ro.py` | 双机 | 是 | **只读**：什么都不写 |',
            '| `scripts/fake_ro.py` | 双机 | 是 | **WAL 感知只读连接的唯一真源** |')
        out = self.build(agents=agents)
        names = [r['script'] for r in out['write_capability']['rows']]
        self.assertIn('scripts/fake_ro.py', names)

    def test_negated_readonly_is_not_declared(self):
        out = self.build()
        names = [r['script'] for r in out['write_capability']['rows']]
        self.assertNotIn('scripts/fake_free.py', names)

    def test_the_negation_face_exists(self):
        self.assertTrue(AUDIT.NEGATION_RE.search('这一条**不只读**：随便写'))
        self.assertIsNone(AUDIT.NEGATION_RE.search('这一条**只读**：什么都不写'))

    def test_strict_marker_needs_a_token_boundary(self):
        self.assertIsNotNone(AUDIT.READONLY_MARK_RE.search('**只读**：x'))
        self.assertIsNone(AUDIT.READONLY_MARK_RE.search('感知只读连接'))
        self.assertIsNone(AUDIT.READONLY_MARK_RE.search('不只读'))

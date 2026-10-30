# -*- coding: utf-8 -*-
"""**「两域边界对账」体检** —— 合同测试（§5.144）

⚠⚠⚥⚠▣ **这一波问的是「家庭域与单位域真的分开了吗」** ——
⚠ §3.1 第 ② 条：「单位域事实不自动进家庭域管道 —— 两域裁决路径各归各的 L1 台账，不做自动同步」
⚠ ⚠ 而这件事此前**只有一句声明** ⇒ ⇒ **声明 ≠ 执行** ⇒ ⇒ **「不可判」不许折成「没破」**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假注册表 ＋ 假台账 ＋ 假外仓
  ⇒ ⇒ **不读真仓、不读机器状态、不读真仓外的东西** ⇒ ⇒ **两台机跑出来的数必须一样**
  ⇒ ⇒ ⚠ **唯一的例外**是「尺子」那份**既有实现**（⚠ `fleet_observe`）—— ⚠ 那是**引它**，不是读机器

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **越域资产带了采集授权**（⚠ 尺子对它否决 ⇒ ⇒ 面 ① 破）
  ② **尺子够不着**（⚠ 注册表形状坏 ⇒ ⇒ 尺子早退 ⇒ ⇒ 面 ①【不可判】，⚠ 不许折成「没破」）
  ③ **越域集合为空**（⚠ ⇒ ⇒ 面 ①【不可判】：⚠ 「没有越域资产」不是「越域没破」）
  ④ **回执缺一半**（⚠ 缺 `observed_at` ／ 缺 `authority_path`）
  ⑤ **两域共用一份台账**（⚠ 指针相等 ⇒ ⇒ 「各归各的」破了）
  ⑥ **台账点名到的是别名**（⚠ `macmini` ≠ `mini` ⇒ ⇒ 漂，⚠ 漂 ≠ 破）
  ⑦ **台账落在仓外**（⚠ 本机读不到 ⇒ ⇒ 【不可判】＋ 逐条点名 ⇒ ⇒ **CI 拿不到不是缺陷，是设计**）
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'domain_boundary_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('domain_boundary_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DBA = load_module()


# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠ **注册表 schema 版本**（⚠ 尺子认它 ⇒ ⇒ 夹具必须写对，⚠ 否则尺子早退）
FIXTURE_SCHEMA = 'work-agent.assets/v1'


def asset(aid, domain, authority, observed='2026-10-28', kind=None, **extra):
    """⚠ **一条资产**（⚠ 形状照抄真注册表的那几个被尺子看的键）。"""
    if kind is None:
        kind = 'cloud' if domain == 'cloud' else 'physical'
    base = {
        'asset_id': aid,
        'domain': domain,
        'kind': kind,
        'role': 'role-' + aid,
        'authority_path': authority,
        'reachability': 'local',
        'observed_at': observed,
        'observed_specs': {},
        'control': 'UNKNOWN',
        'billing': 'UNKNOWN',
        'backup': 'UNKNOWN',
        'allowed_actions': [],
        'collection_policy': 'skip_pending_authorization',
    }
    base.update(extra)
    return base


def registry(assets, in_scope=None, out_scope=None, out_registry='unit-ledger.md',
             roots=None, schema=FIXTURE_SCHEMA):
    """⚠ **一份注册表**（⚠ `coverage` 段照抄真注册表的键名）。"""
    return {
        'schema_version': schema,
        'updated_at': '2026-10-28',
        'observation_ttl_hours': 24,
        'coverage': {
            'in_scope_domains': list(in_scope) if in_scope is not None else ['home'],
            'out_of_scope_domains': list(out_scope) if out_scope is not None else ['work_lab'],
            'out_of_scope_registry': out_registry,
            'out_of_scope_note': '单位域不纳入本注册表的观测与采集范围',
            'reconciliation': '两域物理隔离，不做自动同步',
        },
        'authority_roots': dict(roots) if roots is not None else {},
        'assets': list(assets),
    }


def build_repo(base, assets, ledgers=None, other_ledgers=None, **registry_kw):
    """⚠ **搭一个假的仓**（⚠ 台账文件真的写出来 ⇒ ⇒ 「读得到/读不到」都是真的）。

    ⚠ **返回 `(仓根, 外仓根)`** —— ⚠ 外仓根用来测「跨仓【可判】」那一路。
    """
    repo = os.path.join(base, 'repo')
    other = os.path.join(base, 'other-repo')
    os.makedirs(os.path.join(repo, 'config'))
    os.makedirs(other)
    for rel, text in (ledgers or {}).items():
        path = os.path.join(repo, rel)
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
    for rel, text in (other_ledgers or {}).items():
        path = os.path.join(other, rel)
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
    data = registry(assets, **registry_kw)
    with io.open(os.path.join(repo, 'config', 'assets.json'), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(data, ensure_ascii=False, indent=2))
    return repo, other


#: ⚠ **健康夹具**（⚠ 台账里逐条点名自己的资产 ⇒ ⇒ 四个面都该是 INTACT）
HEALTHY_LEDGERS = {
    'unit-ledger.md': '# 单位域台账\n\nunit-a\nunit-b\n',
    'home-ledger.md': '# 家庭域台账\n\nalpha-host\nbeta-host\n',
}


def healthy_assets(unit_ledger='unit-ledger.md', home_ledger='home-ledger.md'):
    """⚠ **健康夹具的资产**（⚠ 在域两条 · 越域两条）。"""
    return [
        asset('alpha-host', 'home', home_ledger),
        asset('beta-host', 'home', home_ledger),
        asset('unit-a', 'work_lab', unit_ledger),
        asset('unit-b', 'work_lab', unit_ledger),
    ]


def face_of(result, name):
    """⚠ 取某一个面。"""
    for face in result.get('faces') or []:
        if face['face'] == name:
            return face
    return None


def cond_of(face, name):
    """⚠ 取某一个面里的某一条判定。"""
    for cond in (face or {}).get('conditions') or []:
        if cond['name'] == name:
            return cond
    return None


class DomainBoundaryFixture(unittest.TestCase):
    """⚠ **夹具基类**（⚠ 每个用例一个临时仓 ⇒ ⇒ 用例之间互不污染）。"""

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix='wa94-')
        self.addCleanup(shutil.rmtree, self.base, True)

    def run_audit(self, assets=None, ledgers=None, other_ledgers=None,
                  repo_roots=None, **registry_kw):
        """⚠ **搭仓 ＋ 跑判据** ⇒ ⇒ 返回完整读数。

        ⚠ **注入表的路径写成 `@other`** ⇒ ⇒ 指那个**假外仓**（⚠ 真机跑那条路的夹具版）。
        """
        repo, other = build_repo(self.base,
                                 assets if assets is not None else healthy_assets(),
                                 ledgers if ledgers is not None else HEALTHY_LEDGERS,
                                 other_ledgers, **registry_kw)
        self.repo = repo
        self.other = other
        roots = dict(repo_roots or {})
        for name, path in list(roots.items()):
            if path == '@other':
                roots[name] = other
        return DBA.audit(repo, roots)


class TestRegistryLoading(DomainBoundaryFixture):
    """⚠ **面 ① 的前置：读不到注册表 ⇒ ⇒ 什么都判不了**（⚠ 读不到 ≠ 空 ≠ 没破）。"""

    def test_missing_registry_is_unjudgeable(self):
        """⚠ **注册表不在 ⇒ ⇒ 整体【不可判】**（⚠ 不许折成「没有越域资产 ⇒ 没破」）。"""
        result = DBA.audit(os.path.join(self.base, 'nothing-here'))
        self.assertEqual(result['verdict'], DBA.STATE_UNJUDGEABLE)
        self.assertEqual(result['registry']['state'], 'REGISTRY_MISSING')
        self.assertEqual(result['faces'], [])

    def test_unparsable_registry_is_unjudgeable(self):
        """⚠ **注册表解析不了 ⇒ ⇒ 不可判**。"""
        repo = os.path.join(self.base, 'repo')
        os.makedirs(os.path.join(repo, 'config'))
        with io.open(os.path.join(repo, 'config', 'assets.json'), 'w', encoding='utf-8') as fh:
            fh.write('{ 这不是 JSON')
        result = DBA.audit(repo)
        self.assertEqual(result['registry']['state'], 'REGISTRY_UNPARSABLE')
        self.assertEqual(result['verdict'], DBA.STATE_UNJUDGEABLE)

    def test_registry_not_an_object_is_unjudgeable(self):
        """⚠ **注册表不是对象 ⇒ ⇒ 不可判**。"""
        repo = os.path.join(self.base, 'repo')
        os.makedirs(os.path.join(repo, 'config'))
        with io.open(os.path.join(repo, 'config', 'assets.json'), 'w', encoding='utf-8') as fh:
            fh.write('[]')
        result = DBA.audit(repo)
        self.assertEqual(result['registry']['state'], 'REGISTRY_NOT_OBJECT')

    def test_a_malformed_registry_does_not_crash_the_criterion(self):
        """⚠⚠⚥ **畸形注册表不许让判据崩**（⚠ 判据崩了 ⇒ ⇒ 就什么也报不出来了）。

        ⚠ 夹具故意给一条**没有 `asset_id`** 的资产 ＋ 一条**域不是字符串**的资产
        ⇒ ⇒ 这两种形状都真实出现过（⚠ 拼名字时会炸）。
        """
        assets = healthy_assets()
        del assets[0]['asset_id']
        assets[1]['domain'] = 7
        result = self.run_audit(assets=assets)
        self.assertIn(result['verdict'],
                      (DBA.STATE_INTACT, DBA.STATE_BROKEN,
                       DBA.STATE_UNJUDGEABLE, DBA.STATE_DRIFT))
        self.assertEqual(len(result['faces']), 4)

    def test_unreadable_registry_is_unjudgeable(self):
        """⚠ **注册表读不到（⚠ 这里是目录）⇒ ⇒ 不可判**。"""
        repo = os.path.join(self.base, 'repo')
        os.makedirs(os.path.join(repo, 'config', 'assets.json'))
        result = DBA.audit(repo)
        self.assertEqual(result['registry']['state'], 'REGISTRY_UNREADABLE')
        self.assertEqual(result['verdict'], DBA.STATE_UNJUDGEABLE)


class TestAuthorizationFace(DomainBoundaryFixture):
    """⚠ **面 ①：越域资产不得带采集授权**（⚠ 引尺子，不复制尺子的判据）。"""

    def test_healthy_registry_is_intact(self):
        """⚠ **健康夹具 ⇒ 面 ① INTACT**。"""
        result = self.run_audit()
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)
        self.assertEqual(face['bucket'], DBA.BUCKET_REPO)

    def test_bare_ruler_errors_do_not_break_this_face(self):
        """⚠⚠⚥ **尺子的【全局】否决不算越域破了**（⚠ 那些不是以资产 id 开头的）。

        ⚠ 夹具的资产 id 故意不等于尺子认的那一套 ⇒ ⇒ 尺子必报一条全局否决
        ⇒ ⇒ **面 ① 仍须是 INTACT** ⇒ ⇒ 不许把全局问题算到越域头上。
        """
        result = self.run_audit()
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)

    def test_out_of_scope_asset_with_collection_authorization_is_broken(self):
        """⚠ **越域资产带了采集授权 ⇒ ⇒ 面 ① 破**（⚠ 且要点名是哪一条）。"""
        assets = healthy_assets()
        assets[2]['allowed_actions'] = ['read_system_facts']
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        cond = cond_of(face, 'AUTHORIZATION_OUT_OF_SCOPE_CLEAN')
        self.assertEqual(cond['assets'], ['unit-a'])
        self.assertTrue(cond_of(face, 'AUTHORIZATION_VERDICTS')['errors'])

    def test_out_of_scope_asset_with_wrong_policy_is_broken(self):
        """⚠ **越域资产的采集策略被改成「已授权」⇒ ⇒ 破**（⚠ 授权态与登记态是两个字段）。"""
        assets = healthy_assets()
        assets[3]['collection_policy'] = 'authorized_read_only'
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'AUTHORIZATION_OUT_OF_SCOPE_CLEAN')['assets'], ['unit-b'])

    def test_in_scope_asset_violation_does_not_break_this_face(self):
        """⚠ **在域资产的越权【不算】越域破了**（⚠ 本面只读越域资产的裁决）。"""
        assets = healthy_assets()
        assets[0]['allowed_actions'] = ['read_system_facts']
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)

    def test_ruler_cannot_reach_is_unjudgeable_not_intact(self):
        """⚠⚠⚥⚠▣ **尺子够不着 ⇒ ⇒ 【不可判】，不许折成「没破」**（⚠ 这是本波最要紧的一格）。"""
        assets = healthy_assets()
        result = self.run_audit(assets=assets, schema='work-agent.assets/v0')
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        cond = cond_of(face, 'AUTHORIZATION_RULER_UNREACHABLE')
        self.assertIsNotNone(cond)
        self.assertEqual(result['verdict'], DBA.STATE_UNJUDGEABLE)

    def test_empty_out_of_scope_set_is_unjudgeable(self):
        """⚠⚠⚥ **越域集合为空 ⇒ ⇒ 本面【不可判】**（⚠ 「没有越域资产」不是「越域没破」）。"""
        assets = healthy_assets()
        result = self.run_audit(assets=assets, out_scope=[])
        face = face_of(result, DBA.FACE_AUTHORIZATION)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertIsNotNone(cond_of(face, 'AUTHORIZATION_NO_OUT_OF_SCOPE_ASSET'))

    def test_this_face_reuses_the_existing_ruler(self):
        """⚠⚠⚥ **本面【引】尺子，不复制尺子的判据**（⚠ 复制 ⇒ 两份会漂）。"""
        with io.open(str(SCRIPT), encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn('registry_errors', source)
        self.assertNotIn('not authorized for collection', source)

    def test_ruler_reach_probe_is_behavioural(self):
        """⚠ **尺子够不够得着 ⇒ ⇒ 是【行为探针】**（⚠ 不靠尺子的消息字面量）。"""
        good = registry(healthy_assets())
        bad = registry(healthy_assets(), schema='work-agent.assets/v0')
        self.assertTrue(DBA.ruler_reaches_assets(good))
        self.assertFalse(DBA.ruler_reaches_assets(bad))


class TestScopeFace(DomainBoundaryFixture):
    """⚠ **面 ②：`coverage` 段自洽**（⚠ 两域集合不交 · 域在集合里 · 越域台账已声明且 ≠ 注册表自己）。"""

    def test_healthy_scope_is_intact(self):
        """⚠ **健康夹具 ⇒ 面 ② INTACT**。"""
        result = self.run_audit()
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_INTACT)
        self.assertEqual(face['bucket'], DBA.BUCKET_REPO)

    def test_overlapping_domain_sets_are_broken(self):
        """⚠ **两域集合相交 ⇒ ⇒ 破**（⚠ 边界声明自相矛盾）。"""
        result = self.run_audit(in_scope=['home', 'work_lab'])
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_DOMAIN_SETS_DISJOINT')['state'],
                         DBA.STATE_BROKEN)

    def test_empty_out_of_scope_domains_is_broken(self):
        """⚠ **越域域集合为空 ⇒ ⇒ 破**（⚠ 两域边界根本没被声明）。"""
        result = self.run_audit(out_scope=[])
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_DOMAIN_DECLARED')['state'],
                         DBA.STATE_BROKEN)

    def test_asset_domain_outside_declared_sets_is_broken(self):
        """⚠ **有资产的域不在两域集合里 ⇒ ⇒ 破**（⚠ 哪一域都说不清它）。"""
        assets = healthy_assets()
        assets[0]['domain'] = 'cloud'
        assets[0]['kind'] = 'cloud'
        result = self.run_audit(assets=assets, in_scope=['home'])
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_ASSET_DOMAIN_DECLARED')['assets'],
                         ['alpha-host'])

    def test_a_non_string_domain_name_is_not_a_domain(self):
        """⚠⚠⚥ **域名不是字符串 ⇒ ⇒ 不算已声明的域**（⚠ 「写了个值」≠「声明了一个域」）。"""
        result = self.run_audit(out_scope=[7])
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_DOMAIN_DECLARED')['state'],
                         DBA.STATE_BROKEN)

    def test_missing_out_of_scope_registry_declaration_is_broken(self):
        """⚠ **越域台账没声明 ⇒ ⇒ 破**（⚠ 各归各的就无从对账）。"""
        result = self.run_audit(out_registry='')
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertIsNotNone(cond_of(face, 'SCOPE_OUT_OF_SCOPE_REGISTRY_DECLARED'))

    def test_out_of_scope_registry_pointing_to_itself_is_broken(self):
        """⚠ **越域台账指向注册表自己 ⇒ ⇒ 破**（⚠ 两域共用一份台账 ⇒ 各归各的没了）。"""
        result = self.run_audit(out_registry='config/assets.json')
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_REGISTRY_NOT_SELF')['state'],
                         DBA.STATE_BROKEN)

    def test_out_of_scope_registry_file_missing_is_broken(self):
        """⚠ **越域台账声明了却不在 ⇒ ⇒ 破**（⚠ 声明 ≠ 实物）。"""
        result = self.run_audit(out_registry='no-such-ledger.md')
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES')['state'],
                         DBA.STATE_BROKEN)

    def test_out_of_scope_registry_in_another_repo_is_unjudgeable(self):
        """⚠⚠⚥ **越域台账落在仓外 ⇒ ⇒ 【不可判】**（⚠ 读不到 ≠ 没破）。"""
        absent = os.path.join(self.base, 'absent-repo')
        result = self.run_audit(out_registry='ops/unit-ledger.md',
                                roots={'ops': absent})
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertEqual(face['bucket'], DBA.BUCKET_CROSS_REPO)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES')['state'],
                         DBA.STATE_UNJUDGEABLE)

    def test_out_of_scope_registry_pointing_to_addressing_entry_is_unjudgeable(self):
        """⚠ **越域台账指向寻址条目 ⇒ ⇒ 不可判**（⚠ 那不是台账）。"""
        result = self.run_audit(out_registry='local:ssh-alias/host',
                                roots={'local:ssh-alias': '本机寻址条目'})
        face = face_of(result, DBA.FACE_SCOPE)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertEqual(cond_of(face, 'SCOPE_OUT_OF_SCOPE_REGISTRY_RESOLVES')['state'],
                         DBA.STATE_UNJUDGEABLE)


class TestReceiptFace(DomainBoundaryFixture):
    """⚠ **面 ③：每条越域资产都带回执**（⚠ 观测时刻 ＋ 权威出处）。"""

    def test_healthy_receipt_is_intact(self):
        """⚠ **健康夹具 ⇒ 面 ③ INTACT**。"""
        result = self.run_audit()
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_INTACT)

    def test_missing_observed_at_is_broken(self):
        """⚠ **越域资产没有观测时刻 ⇒ ⇒ 破**（⚠ 没有回执的传闻）。"""
        assets = healthy_assets()
        del assets[2]['observed_at']
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_OBSERVED_AT_PRESENT')['assets'],
                         ['unit-a'])

    def test_unparsable_observed_at_is_broken(self):
        """⚠ **观测时刻解析不了 ⇒ ⇒ 破**（⚠ 坏时刻不许被静默接受）。"""
        assets = healthy_assets()
        assets[3]['observed_at'] = '昨天'
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_OBSERVED_AT_PARSEABLE')['assets'],
                         ['unit-b'])

    def test_zulu_suffixed_observed_at_is_accepted(self):
        """⚠ **带 `Z` 的时刻也认**（⚠ 真仓的写法就是这种）。"""
        assets = healthy_assets()
        assets[2]['observed_at'] = '2026-10-28T22:50:04Z'
        result = self.run_audit(assets=assets)
        self.assertEqual(face_of(result, DBA.FACE_RECEIPT)['state'], DBA.STATE_INTACT)

    def test_empty_out_of_scope_set_is_unjudgeable(self):
        """⚠⚠⚥ **越域集合为空 ⇒ ⇒ 本面【不可判】**（⚠ 没有越域 ≠ 越域没破）。"""
        result = self.run_audit(out_scope=[])
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertIsNotNone(cond_of(face, 'RECEIPT_NO_OUT_OF_SCOPE_ASSET'))

    def test_missing_authority_path_is_broken(self):
        """⚠ **越域资产没有权威出处 ⇒ ⇒ 破**。"""
        assets = healthy_assets()
        del assets[2]['authority_path']
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_AUTHORITY_PRESENT')['assets'],
                         ['unit-a'])

    def test_empty_authority_path_is_broken(self):
        """⚠⚠⚥ **权威出处是空串 ⇒ ⇒ 也是缺**（⚠ 空 ≠ 有）。"""
        assets = healthy_assets()
        assets[2]['authority_path'] = ''
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_AUTHORITY_PRESENT')['assets'],
                         ['unit-a'])

    def test_authority_pointing_to_the_registry_itself_is_broken(self):
        """⚠ **越域资产把注册表自己当权威 ⇒ ⇒ 破**（⚠ 没有自己的台账）。"""
        assets = healthy_assets()
        assets[2]['authority_path'] = 'config/assets.json'
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_AUTHORITY_NOT_SELF')['assets'],
                         ['unit-a'])

    def test_authority_file_missing_is_broken(self):
        """⚠ **权威文件声明了却不在 ⇒ ⇒ 破**。"""
        assets = healthy_assets()
        assets[3]['authority_path'] = 'no-such-file.md'
        result = self.run_audit(assets=assets)
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'RECEIPT_AUTHORITY_RESOLVES')['assets'],
                         ['unit-b'])

    def test_authority_in_another_repo_is_unjudgeable(self):
        """⚠⚠⚥ **权威落在仓外 ⇒ ⇒ 【不可判】**（⚠ 跨仓读数）。"""
        absent = os.path.join(self.base, 'absent-repo')
        assets = healthy_assets()
        assets[2]['authority_path'] = 'ops/unit-ledger.md'
        result = self.run_audit(assets=assets, roots={'ops': absent})
        face = face_of(result, DBA.FACE_RECEIPT)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertEqual(face['bucket'], DBA.BUCKET_CROSS_REPO)
        self.assertEqual(cond_of(face, 'RECEIPT_AUTHORITY_RESOLVES')['assets'],
                         ['unit-a'])


class TestArbitrationFace(DomainBoundaryFixture):
    """⚠ **面 ④：各归各的 L1 台账**（⚠ 跨仓那一半）。"""

    def test_healthy_arbitration_is_intact(self):
        """⚠ **健康夹具 ⇒ 面 ④ INTACT**。"""
        result = self.run_audit()
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)
        self.assertEqual(face['bucket'], DBA.BUCKET_REPO)

    def test_two_domains_sharing_one_ledger_is_broken(self):
        """⚠ **两域共用同一份权威台账 ⇒ ⇒ 破**（⚠ 各归各的没了）。"""
        assets = healthy_assets()
        for item in assets:
            item['authority_path'] = 'shared-ledger.md'
        ledgers = dict(HEALTHY_LEDGERS)
        ledgers['shared-ledger.md'] = ('# 共用台账\n\nalpha-host\nbeta-host\n'
                                        'unit-a\nunit-b\n')
        result = self.run_audit(assets=assets, ledgers=ledgers)
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'ARBITRATION_DOMAIN_SEPARATION')['state'],
                         DBA.STATE_BROKEN)

    def test_ledger_not_naming_the_asset_is_drift_not_broken(self):
        """⚠⚠⚥ **台账点不到它 ⇒ ⇒ 漂**（⚠ 漂 ≠ 破）。"""
        ledgers = dict(HEALTHY_LEDGERS)
        ledgers['unit-ledger.md'] = '# 单位域台账\n\nunit-a\n'
        result = self.run_audit(ledgers=ledgers)
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_DRIFT)
        self.assertEqual(cond_of(face, 'ARBITRATION_LEDGER_NAMES_ASSET')['assets'],
                         ['unit-b'])
        cov = cond_of(face, 'ARBITRATION_UNIT_LEDGER_COVERAGE')
        self.assertEqual(cov['state'], DBA.STATE_DRIFT)
        self.assertEqual(cov['assets'], ['unit-b'])

    def test_ledger_file_missing_is_broken(self):
        """⚠ **台账声明了却不在 ⇒ ⇒ 破**（⚠ 读不到 ≠ 漂）。"""
        ledgers = dict(HEALTHY_LEDGERS)
        del ledgers['unit-ledger.md']
        result = self.run_audit(ledgers=ledgers)
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_BROKEN)
        self.assertEqual(cond_of(face, 'ARBITRATION_LEDGER_READABLE')['state'],
                         DBA.STATE_BROKEN)

    def test_cross_repo_ledger_is_unjudgeable_until_injected(self):
        """⚠⚠⚥ **跨仓台账读不到 ⇒ ⇒ 不可判**（⚠ CI 拿不到不是缺陷，是设计）。"""
        absent = os.path.join(self.base, 'absent-repo')
        assets = healthy_assets()
        assets[0]['authority_path'] = 'ops/home-ledger.md'
        assets[1]['authority_path'] = 'ops/home-ledger.md'
        assets[2]['authority_path'] = 'ops/unit-ledger.md'
        assets[3]['authority_path'] = 'ops/unit-ledger.md'
        result = self.run_audit(assets=assets, ledgers={}, roots={'ops': absent})
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_UNJUDGEABLE)
        self.assertEqual(face['bucket'], DBA.BUCKET_CROSS_REPO)
        self.assertEqual(result['repo_roots_needed'], ['ops'])

    def test_injected_repo_root_makes_the_cross_repo_face_judgeable(self):
        """⚠ **注入仓根 ⇒ ⇒ 跨仓那一半就可判了**（⚠ 真机跑那条路）。"""
        absent = os.path.join(self.base, 'absent-repo')
        assets = healthy_assets()
        assets[0]['authority_path'] = 'ops/home-ledger.md'
        assets[1]['authority_path'] = 'ops/home-ledger.md'
        assets[2]['authority_path'] = 'ops/unit-ledger.md'
        assets[3]['authority_path'] = 'ops/unit-ledger.md'
        other_ledgers = {
            'home-ledger.md': '# 家庭域台账\n\nalpha-host\nbeta-host\n',
            'unit-ledger.md': '# 单位域台账\n\nunit-a\nunit-b\n',
        }
        result = self.run_audit(assets=assets, ledgers={},
                                other_ledgers=other_ledgers,
                                out_registry='ops/unit-ledger.md',
                                roots={'ops': absent},
                                repo_roots={'ops': '@other'})
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)
        self.assertEqual(face['bucket'], DBA.BUCKET_CROSS_REPO)
        self.assertEqual(result['repo_roots_needed'], [])
        self.assertEqual(result['repo_roots_injected'], ['ops'])

    def test_addressing_pointer_is_not_judged(self):
        """⚠ **寻址型指针不参与台账对账**（⚠ 归不变量 ④ 管 ⇒ 不许在这里重复判）。"""
        assets = healthy_assets()
        assets[0]['authority_path'] = 'local:ssh-alias/alpha'
        assets[1]['authority_path'] = 'local:ssh-alias/beta'
        result = self.run_audit(assets=assets,
                                roots={'local:ssh-alias': '本机寻址条目'})
        face = face_of(result, DBA.FACE_ARBITRATION)
        self.assertEqual(face['state'], DBA.STATE_INTACT)


class TestTokenBoundary(unittest.TestCase):
    """⚠ **token 匹配的口径**（⚠ 邻着字母/数字/下划线/连字符的**不算**命中）。"""

    def test_a_prefix_neighbour_is_not_a_match(self):
        """⚠ **`macmini` ≠ `mini`**（⚠ 别名漂要判出来）。"""
        self.assertFalse(DBA.token_present('# 台账\n\nmacmini\n', 'mini'))
        self.assertTrue(DBA.token_present('# 台账\n\nmini\n', 'mini'))

    def test_a_suffix_neighbour_is_not_a_match(self):
        """⚠ **`bj-aly` ≠ `aly`**。"""
        self.assertFalse(DBA.token_present('# 台账\n\nbj-aly\n', 'aly'))
        self.assertTrue(DBA.token_present('# 台账\n\naly\n', 'aly'))

    def test_an_underscore_neighbour_is_not_a_match(self):
        """⚠ **`id_ed25519_um870` ≠ `um870`**（⚠ 密钥文件名不许冒充资产）。"""
        self.assertFalse(DBA.token_present('# 台账\n\nid_ed25519_um870\n', 'um870'))
        self.assertTrue(DBA.token_present('# 台账\n\num870\n', 'um870'))

    def test_the_match_is_case_insensitive(self):
        """⚠ **大小写不敏感**（⚠ 台账写 `NAS` 而注册表写 `nas` ⇒ 不许判成漂）。"""
        self.assertTrue(DBA.token_present('# 台账\n\nNAS\n', 'nas'))

    def test_an_empty_ledger_is_not_a_match(self):
        """⚠ **空台账不算命中**（⚠ 读到了 ≠ 点名了）。"""
        self.assertFalse(DBA.token_present('', 'nas'))
        self.assertFalse(DBA.token_present('', ''))

    def test_the_token_pattern_is_not_a_plain_substring(self):
        """⚠ **口径是【token 边界】不是【子串】**（⚠ 换位变异会露出来）。"""
        self.assertFalse(DBA.token_present('xmini y', 'mini'))
        self.assertTrue(DBA.token_present('(mini)', 'mini'))
        self.assertTrue(DBA.token_present('x mini y', 'mini'))


class TestRepoRootInjection(DomainBoundaryFixture):
    """⚠ **真机跑那条路**（⚠ `--repo-root 名字=路径`）。"""

    def test_a_missing_repo_root_is_listed_as_needed(self):
        """⚠ **读不到的仓根要逐条点名**（⚠ 不许静默）。"""
        absent = os.path.join(self.base, 'absent-repo')
        assets = healthy_assets()
        assets[0]['authority_path'] = 'ops/home-ledger.md'
        result = self.run_audit(assets=assets, ledgers={}, roots={'ops': absent})
        self.assertEqual(result['repo_roots_needed'], ['ops'])

    def test_the_injected_repo_root_is_reported(self):
        """⚠ **注入了什么要写进读数**（⚠ 读者才知道这数是谁给的）。"""
        result = self.run_audit(repo_roots={'ops': '@other'})
        self.assertEqual(result['repo_roots_injected'], ['ops'])

    def test_a_bad_repo_root_shape_is_rejected(self):
        """⚠ **形状不对 ⇒ ⇒ 报错**（⚠ 不许静默忽略）。"""
        with self.assertRaises(ValueError):
            DBA.parse_repo_roots(['ops'])
        with self.assertRaises(ValueError):
            DBA.parse_repo_roots(['ops='])

    def test_main_returns_two_on_a_bad_repo_root_shape(self):
        """⚠ **参数形状不对 ⇒ ⇒ 退出码 2**（⚠ 不是读数、不是红）。"""
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = DBA.main(['--repo-root', 'ops'])
        self.assertEqual(code, 2)


class TestAggregation(DomainBoundaryFixture):
    """⚠ **聚合口径**（⚠ 四态不许折成一个数 ⇒ ⇒ 面级优先序写死）。"""

    def test_a_healthy_repo_is_intact_overall(self):
        """⚠ **健康夹具 ⇒ 四个面都 INTACT ⇒ 裁决 INTACT**。"""
        result = self.run_audit()
        self.assertEqual(result['verdict'], DBA.STATE_INTACT)
        self.assertEqual([f['face'] for f in result['faces']],
                         [DBA.FACE_AUTHORIZATION, DBA.FACE_SCOPE,
                          DBA.FACE_RECEIPT, DBA.FACE_ARBITRATION])
        self.assertEqual(result['summary']['states'][DBA.STATE_INTACT], 4)

    def test_a_broken_face_beats_an_unjudgeable_one(self):
        """⚠ **破 > 不可判**（⚠ 面级优先序）。"""
        assets = healthy_assets()
        assets[2]['allowed_actions'] = ['read_system_facts']
        result = self.run_audit(assets=assets,
                                out_registry='local:ssh-alias/host',
                                roots={'local:ssh-alias': '本机寻址条目'})
        self.assertEqual(face_of(result, DBA.FACE_AUTHORIZATION)['state'],
                         DBA.STATE_BROKEN)
        self.assertEqual(face_of(result, DBA.FACE_SCOPE)['state'],
                         DBA.STATE_UNJUDGEABLE)
        self.assertEqual(result['verdict'], DBA.STATE_BROKEN)

    def test_an_unjudgeable_face_beats_a_drift_one(self):
        """⚠ **不可判 > 漂**（⚠ 漂 ≠ 破、但漂也不许盖住不可判）。"""
        ledgers = dict(HEALTHY_LEDGERS)
        ledgers['unit-ledger.md'] = '# 单位域台账\n\nunit-a\n'
        result = self.run_audit(ledgers=ledgers, schema='work-agent.assets/v0')
        self.assertEqual(face_of(result, DBA.FACE_AUTHORIZATION)['state'],
                         DBA.STATE_UNJUDGEABLE)
        self.assertEqual(face_of(result, DBA.FACE_ARBITRATION)['state'],
                         DBA.STATE_DRIFT)
        self.assertEqual(result['verdict'], DBA.STATE_UNJUDGEABLE)

    def test_the_face_priority_order_is_fixed(self):
        """⚠⚠⚥ **优先序写死**（⚠ 破了 > 不可判 > 漂 > 守住）。"""
        self.assertEqual(DBA.STATE_PRIORITY,
                         (DBA.STATE_BROKEN, DBA.STATE_UNJUDGEABLE,
                          DBA.STATE_DRIFT, DBA.STATE_INTACT))
        self.assertEqual(DBA.worst_state([DBA.STATE_INTACT, DBA.STATE_DRIFT]),
                         DBA.STATE_DRIFT)
        self.assertEqual(DBA.worst_state([DBA.STATE_DRIFT, DBA.STATE_UNJUDGEABLE]),
                         DBA.STATE_UNJUDGEABLE)
        self.assertEqual(DBA.worst_state([DBA.STATE_UNJUDGEABLE, DBA.STATE_BROKEN]),
                         DBA.STATE_BROKEN)

    def test_the_reading_carries_its_provenance(self):
        """⚠ **读数必须带出处**（⚠ 谁在什么时刻读的）。"""
        result = self.run_audit()
        prov = result.get('provenance') or {}
        self.assertTrue(prov.get('measured_from'))
        self.assertTrue(prov.get('machine_id'))
        self.assertTrue(prov.get('machine_node'))

    def test_main_prints_the_reading_and_exits_zero(self):
        """⚠ **只产读数、不判红 ⇒ ⇒ 退出码恒 0**（⚠ 参数形状不对才是 2）。"""
        repo, _other = build_repo(self.base, healthy_assets(), HEALTHY_LEDGERS)
        original = DBA.ROOT
        DBA.ROOT = repo
        self.addCleanup(setattr, DBA, 'ROOT', original)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = DBA.main(['--json'])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload['verdict'], DBA.STATE_INTACT)


class RealRepoTest(unittest.TestCase):
    """⚠⚠⚥ **⚠ 真仓断言** —— ⚠ 只钉【与机器无关】的那部分（⚠ 第四面读仓外）。"""

    def _reading(self):
        return DBA.audit(str(ROOT))

    def test_the_real_registry_loads(self):
        reading = self._reading()
        self.assertEqual(reading['registry']['state'], 'OK')

    def test_all_four_faces_are_present(self):
        reading = self._reading()
        self.assertEqual([f['face'] for f in reading['faces']],
                         [DBA.FACE_AUTHORIZATION, DBA.FACE_SCOPE,
                          DBA.FACE_RECEIPT, DBA.FACE_ARBITRATION])

    def test_the_repo_faces_are_intact(self):
        """⚠⚠⚥ **只断言那三面**（⚠ 第四面读仓外 ⇒ 机器相关 ⇒ CI 与真机必然不同）。"""
        reading = self._reading()
        for name in (DBA.FACE_AUTHORIZATION, DBA.FACE_SCOPE, DBA.FACE_RECEIPT):
            self.assertEqual(face_of(reading, name)['state'], DBA.STATE_INTACT,
                             '⚠ 面 %s 在真仓上不是 INTACT' % name)

    def test_the_two_domains_never_share_one_ledger(self):
        """⚠ **两域不共用一份台账**（⚠ 这一条由注册表自身决定 ⇒ 与机器无关）。"""
        reading = self._reading()
        cond = cond_of(face_of(reading, DBA.FACE_ARBITRATION),
                       'ARBITRATION_DOMAIN_SEPARATION')
        self.assertEqual(cond['state'], DBA.STATE_INTACT)

    def test_the_verdict_follows_the_worst_face(self):
        reading = self._reading()
        self.assertEqual(reading['verdict'],
                         DBA.worst_state([f['state'] for f in reading['faces']]))


class TestHouseRules(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本仓的规矩** —— ⚠ 判据本身也得合规。"""

    def _source(self):
        with io.open(str(SCRIPT), encoding='utf-8') as fh:
            return fh.read()

    def _tree(self):
        return ast.parse(self._source())

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥⚠▣ **⚠ §5.115**：⚠ 不许用那三个形状（⚠ 连夹具里也不许）。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call', 'Popen'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 门禁面不变 41**（⚠ 遵守「不再加门禁」）。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            if getattr(node.func, 'attr', None) != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on')):
                    bad.append(arg.value)
        self.assertEqual(bad, [])

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        bad = []
        for node in ast.walk(self._tree()):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value.endswith('.py') and '/' in node.value:
                    bad.append(node.value)
        self.assertEqual(bad, [])

    def test_the_script_is_read_only(self):
        """⚠⚠⚥ **⚠ 只读** —— ⚠ 不许有写模式、不许删文件、不许建目录。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('remove', 'unlink', 'rmtree', 'makedirs', 'mkdir'):
                bad.append(name)
            if getattr(node.func, 'id', None) == 'open':
                mode = None
                if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                    mode = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
                        mode = kw.value.value
                if isinstance(mode, str) and any(c in mode for c in 'wxa+'):
                    bad.append('open(%s)' % mode)
        self.assertEqual(bad, [])

    def test_the_script_runs_on_python39(self):
        """⚠⚠⚥ **⚠ MBP 的 `python3` 是 3.9**（⚠ 仓内代码必须兼容）。"""
        ast.parse(self._source(), feature_version=(3, 9))

    def test_the_script_reuses_the_shared_implementations(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** —— ⚠ 尺子与出处都引上游。"""
        source = self._source()
        self.assertIn('import fleet_observe', source)
        self.assertIn('from _provenance import', source)

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.144', text)
        self.assertIn('domain_boundary_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        """⚠ **三条推广规则**（⚠ 号不许撞车 ⇒ ⇒ 374 / 375 / 376）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百七十四', '第三百七十五', '第三百七十六'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(str(agents), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/domain_boundary_audit.py', text)
        self.assertIn('tests/test_domain_boundary_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(str(actions), encoding='utf-8') as fh:
            text = fh.read()
        for number in ('91', '92'):
            self.assertRegex(text, r'(?m)^- \[.\] \*\*%s\. ' % number)

    def test_the_action_page_is_consistent(self):
        """⚠⚠⚥ **§9 声明行**：⚠ 漏项 0 · ⚠ 幽灵 0 · ⚠ 已完成的不许还挂在页上。

        ⚠ **引探针那份实现**（⚠ 不复制声明行的取法 ⇒ ⇒ 只有一个真相）。
        """
        import plan_coverage_probe
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            plan_text = fh.read()
        with io.open(str(actions), encoding='utf-8') as fh:
            ua_text = fh.read()
        page = plan_coverage_probe.audit_action_page(
            plan_text, ua_text, plan.name, 10)
        self.assertEqual(page['missing'], [], '⚠ §9 漏了待办条目')
        self.assertEqual(page['ghost'], [], '⚠ §9 引用了不存在的条目')
        self.assertEqual(page['done_listed'], [], '⚠ §9 还挂着已完成的条目')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(str(workflow), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_domain_boundary_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(str(harness), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5144_MUTS', text)
        self.assertIn("'s5144'", text)


if __name__ == '__main__':
    unittest.main()

"""密钥轮换清单生成器的合同测试：解析、聚合与孤儿指纹识别。"""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'secret_rotation_checklist.py'


def load_module():
    spec = importlib.util.spec_from_file_location('secret_rotation_checklist', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REGISTRY = """secrets:
- id: provider-a
  source: keychain
  provider: 示例 A
  rotate_url: https://example.invalid/a
  exposed: '2026-10-05'
  present: true
  consumers:
  - 某个脚本
  fingerprints:
  - aaaabbbbccc
  - ddddeeeefff
- id: provider-b
  source: keychain
  provider: 示例 B
  exposed: '2026-10-01'
  present: false
  fingerprints:
  - 11112222333
- id: provider-c
  source: file
  provider: 示例 C
  present: true
  fingerprints:
"""


class RegistryParsingContract(unittest.TestCase):
    """登记表解析不能依赖 PyYAML —— 它只装在 user site-packages，换机器就没了。"""

    def setUp(self):
        self.mod = load_module()

    def test_entries_and_fingerprints_are_read(self):
        entries = self.mod.parse_registry(REGISTRY)
        self.assertEqual([e['id'] for e in entries], ['provider-a', 'provider-b', 'provider-c'])
        self.assertEqual(entries[0]['fingerprints'], ['aaaabbbbccc', 'ddddeeeefff'])
        self.assertEqual(entries[1]['fingerprints'], ['11112222333'])
        self.assertEqual(entries[2]['fingerprints'], [])

    def test_scalar_fields_are_read(self):
        entries = self.mod.parse_registry(REGISTRY)
        self.assertEqual(entries[0]['provider'], '示例 A')
        self.assertEqual(entries[0]['rotate_url'], 'https://example.invalid/a')
        self.assertEqual(entries[0]['exposed'], '2026-10-05')
        self.assertEqual(entries[1]['present'], 'false')

    def test_nested_lists_do_not_leak_into_other_fields(self):
        entries = self.mod.parse_registry(REGISTRY)
        self.assertNotIn('某个脚本', entries[0].get('fingerprints', []))


class HitAggregationContract(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_tiers_are_summed_across_surfaces(self):
        payload = {'surfaces': [
            {'tier1': {'aaaabbbbccc': 3}, 'tier2': {'99998888777': 1}},
            {'tier1': {'aaaabbbbccc': 2}, 'tier2': {}},
        ]}
        hits, source_hits = self.mod.scan_hits(payload)
        self.assertEqual(hits['aaaabbbbccc'], {'tier1': 5, 'tier2': 0})
        self.assertEqual(hits['99998888777'], {'tier1': 0, 'tier2': 1})

    def test_registry_hits_map_to_provider_and_rotate_url(self):
        payload = {'surfaces': [{'tier1': {'aaaabbbbccc': 61}, 'tier2': {}}]}
        rows, orphan, source_hits = self.mod.build(REGISTRY, payload)
        hit = next(r for r in rows if r['id'] == 'provider-a')
        self.assertEqual(hit['tier1_hits'], 61)
        self.assertEqual(hit['provider'], '示例 A')
        self.assertEqual(hit['rotate_url'], 'https://example.invalid/a')
        self.assertEqual(orphan, {})

    def test_unregistered_fingerprint_is_reported_as_orphan(self):
        payload = {'surfaces': [{'tier1': {}, 'tier2': {'99998888777': 28}}]}
        rows, orphan, source_hits = self.mod.build(REGISTRY, payload)
        self.assertIn('99998888777', orphan)
        self.assertEqual(orphan['99998888777']['tier2'], 28)

    def test_retired_entry_is_flagged_for_deletion(self):
        payload = {'surfaces': [{'tier1': {'11112222333': 4}, 'tier2': {}}]}
        rows, _, _ = self.mod.build(REGISTRY, payload)
        retired = next(r for r in rows if r['id'] == 'provider-b')
        self.assertEqual(retired['present'], 'false')
        self.assertEqual(retired['tier1_hits'], 4)
        markdown = self.mod.render_markdown(rows, {}, {})
        self.assertIn('present: false', markdown)
        self.assertIn('示例 B', markdown)

    def test_markdown_never_contains_plaintext_values(self):
        """清单只能出指纹与元数据 —— 明文进报告等于再泄漏一次。"""
        payload = {'surfaces': [{'tier1': {'aaaabbbbccc': 1}, 'tier2': {}}]}
        rows, orphan, source_hits = self.mod.build(REGISTRY, payload)
        markdown = self.mod.render_markdown(rows, orphan, {})
        self.assertNotIn('sk-', markdown)
        self.assertIn('`aaaabbbbccc`', markdown)
        json.dumps(rows, ensure_ascii=False)  # 必须可序列化


if __name__ == '__main__':
    unittest.main()


class SourceSurfaceContract(unittest.TestCase):
    """真源面（source=true）持有的是现行密钥本身，不是明文副本。

    扫描器自己把它们排除在 tier1_total/tier2_total 之外
    （scripts/memory_secret_scan.py 的 `if not is_source:`）；
    轮换清单若把它们算成「需轮换的暴露副本」，就是把现行密钥误报成泄漏。
    """

    def setUp(self):
        self.mod = load_module()

    def test_source_surface_hits_are_separated_from_exposure(self):
        payload = {'surfaces': [
            {'name': 'agent-configs', 'source': False,
             'tier1': {'aaaabbbbccc': 5}, 'tier2': {}},
            {'name': 'magpie-config', 'source': True,
             'tier1': {'aaaabbbbccc': 128}, 'tier2': {}},
        ]}
        hits, source_hits = self.mod.scan_hits(payload)
        self.assertEqual(hits['aaaabbbbccc']['tier1'], 5)
        self.assertEqual(source_hits['aaaabbbbccc']['tier1'], 128)

    def test_source_hits_do_not_enter_the_rotation_rows(self):
        payload = {'surfaces': [
            {'name': 'magpie-config', 'source': True,
             'tier1': {'aaaabbbbccc': 128}, 'tier2': {}},
        ]}
        rows, orphan, source_hits = self.mod.build(REGISTRY, payload)
        provider_a = next(r for r in rows if r['id'] == 'provider-a')
        self.assertEqual(provider_a['tier1_hits'], 0)
        self.assertEqual(sum(source_hits[f]['tier1'] for f in source_hits), 128)
        markdown = self.mod.render_markdown(rows, orphan, source_hits)
        self.assertIn('真源面命中', markdown)

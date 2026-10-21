"""reports 来源登记合同：被追踪的报告必须在 REVIEWED 摘要表里按 SHA 登记。

只读本地文件与脚本常量，不读取任何原件内容、不联网。

存在理由：2026-10-21 实际踩到过一次 —— 核验报告的正文在登记 REVIEWED SHA 之后
又被订正，导致「仓内已提交版」与「已登记 SHA」不是同一份字节。
在有原件的主机 refresh 索引时，会按仓内字节取摘要，对不上就落回 UNREVIEWED，
已声明的审阅范围就此丢失，而仓库检查不会报。
"""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'reports'

# 脚本自己生成、不需要 REVIEWED 登记的产物
GENERATED = {'README.md', 'CATALOG.md', 'source-catalog.json'}


def load_catalog_module():
    spec = importlib.util.spec_from_file_location(
        'reports_catalog_mod', ROOT / 'scripts' / 'reports_catalog.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TrackedReportRegistration(unittest.TestCase):

    def setUp(self):
        self.catalog = load_catalog_module()

    def test_tracked_reports_have_reviewed_entry(self):
        """被追踪的 reports/ 文档必须按其实际字节的 SHA 登记为已审阅。"""
        unreviewed = []
        for path in sorted(REPORTS.glob('*.md')):
            if path.name in GENERATED:
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest not in self.catalog.REVIEWED:
                unreviewed.append(path.name)
        self.assertFalse(
            unreviewed,
            '以下被追踪报告的字节摘要未登记为 REVIEWED（改动正文后需重新登记 SHA）: '
            + ', '.join(unreviewed))

    def test_reviewed_entries_are_valid_digests(self):
        for digest in self.catalog.REVIEWED:
            self.assertRegex(digest, r'^[a-f0-9]{64}$')

    def test_reviewed_scope_is_not_empty(self):
        """登记了审阅范围才有意义；空范围等于没登记。"""
        for digest, scope in self.catalog.REVIEWED.items():
            self.assertTrue(scope.strip(), f'{digest} 的审阅范围为空')

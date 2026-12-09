# -*- coding: utf-8 -*-
"""计划文档生命周期合同（2026-12-09 治理波次立项 · B2）。

盯三件事：
① 已 SUPERSEDED 的计划文档声明**持续存在**——防回退、防静默复活；
② 登记清单（KNOWN_PLANS）内每份文档的实际状态与登记一致——改状态必须同步登记；
③ 活跃（ACTIVE/PROPOSED）计划入口 ≤ 1 份——防多入口漂移（2026-12-09 治理波次的
   根因登记：三份 10 月计划假活两周，活跃执行实际已转移至 J 轨道）。

⚠ hermetic：只读本仓文件（夹具自带假目录树验证解析逻辑），不读机器状态。
⚠ 零 skip：本文件不写任何 skipUnless 面（KNOWN_SKIP_SURFACE 按模块登记面数）。
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: 登记清单：路径 → 预期状态。新增计划文档时在此登记并选择状态。
#: 状态语义：ACTIVE=活跃执行入口 · SUPERSEDED=历史保留（声明块必须存在）·
#: PROPOSED=立项待批（头部状态行必须存在）。
KNOWN_PLANS = {
    '.omo/plans/2026-10-19-landing-plan.md': 'SUPERSEDED',
    'docs/ITERATION_PLAN.md': 'SUPERSEDED',
    'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md': 'SUPERSEDED',
    '.omo/plans/2026-12-09-agents-anchor-decoupling-plan.md': 'PROPOSED',
}

SUPERSEDED_MARKER = 'SUPERSEDED 状态声明'
STATUS_LINE_RE = re.compile(r'状态[:：]\s*\*{0,2}(ACTIVE|PROPOSED|SUPERSEDED)')


def read_head(path: Path, chars: int = 4000) -> str:
    return path.read_text(encoding='utf-8')[:chars]


class RegistrationContract(unittest.TestCase):
    """登记清单与文件实况的一致性。"""

    def test_every_registered_plan_exists(self):
        missing = [p for p in KNOWN_PLANS if not (ROOT / p).is_file()]
        self.assertEqual(missing, [], '登记清单里有不存在的计划文档: %s' % missing)

    def test_superseded_plans_keep_their_marker(self):
        for path, status in KNOWN_PLANS.items():
            if status != 'SUPERSEDED':
                continue
            head = read_head(ROOT / path)
            self.assertIn(
                SUPERSEDED_MARKER, head,
                '%s 应保留 SUPERSEDED 声明块（防静默复活）' % path)

    def test_proposed_and_active_plans_declare_status_line(self):
        for path, status in KNOWN_PLANS.items():
            if status not in ('ACTIVE', 'PROPOSED'):
                continue
            head = read_head(ROOT / path)
            self.assertRegex(
                head, STATUS_LINE_RE,
                '%s 头部应有「状态：ACTIVE/PROPOSED/SUPERSEDED」行' % path)

    def test_declared_status_matches_registration(self):
        drift = []
        for path, declared in KNOWN_PLANS.items():
            head = read_head(ROOT / path)
            m = STATUS_LINE_RE.search(head)
            actual = m.group(1) if m else None
            if actual and actual != declared:
                drift.append('%s：登记 %s · 文件头部声明 %s' % (path, declared, actual))
        self.assertEqual(drift, [], '计划状态声明与登记清单漂移: %s' % drift)

    def test_at_most_one_active_entry(self):
        active = [p for p, s in KNOWN_PLANS.items() if s == 'ACTIVE']
        self.assertLessEqual(
            len(active), 1,
            '活跃计划入口最多 1 份（多入口=第二事实源）：%s' % active)

    def test_active_entry_points_to_the_live_hub(self):
        """活跃执行入口的兜底声明：START_HERE.md 头部时间戳条目（J 轨道体系）。"""
        hub = ROOT / 'docs' / 'START_HERE.md'
        self.assertTrue(hub.is_file(), 'docs/START_HERE.md 不存在')
        head = read_head(hub, 6000)
        self.assertRegex(
            head, r'\*\*20\d{2}-\d{2}-\d{2}[ T]\d{2}:\d{2}',
            'START_HERE.md 头部应带时间戳状态条目（活跃入口形态）')


class ParserContract(unittest.TestCase):
    """状态行解析逻辑（hermetic 夹具）。"""

    def test_status_line_regex_covers_all_states(self):
        for state in ('ACTIVE', 'PROPOSED', 'SUPERSEDED'):
            m = STATUS_LINE_RE.search('状态：**%s**' % state)
            self.assertIsNotNone(m, state)
            self.assertEqual(m.group(1), state)
        m = STATUS_LINE_RE.search('状态: PROPOSED')
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), 'PROPOSED')

    def test_status_line_ignores_prose_mentions(self):
        head = '某计划曾被标记为 SUPERSEDED 但仅是行文提及，非头部状态行'
        m = STATUS_LINE_RE.search(head)
        self.assertIsNone(m)


if __name__ == '__main__':
    unittest.main()

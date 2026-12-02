"""AGENTS.md 运行契约的合同测试：登记完整性与本机存在性。

背景：AGENTS.md 曾把 MBP 原址的运行契约写成「本机事实」——`com.localbrain.*` LaunchAgent、
`um870` SSH 别名、`~/.localbrain-*` 标记、`~/Results/localbrain/`、`/tmp/localbrain-*.log`
在 mini 上**一个都不存在**，照着做必然失败。本测试把「路径 → 主机归属」的登记变成强制契约：

  规则 1（到处都生效）：正文里出现的每个路径型 token 都必须在契约表内登记。
  规则 2（mini 上生效）：标「mini 上存在＝是」的行，本机必须真的存在。
  规则 3（mini 上生效）：标「mini 上存在＝否」的行，本机必须真的**不**存在。
                        —— 装了就必须改表，否则文档当场说谎。
  规则 4（到处都生效）：主机归属为 MBP 的行，不得声称 mini 上存在。
  规则 5（到处都生效）：契约表不得有重复路径。
"""
from __future__ import annotations

import glob
import os
import re
import socket
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / 'AGENTS.md'

TABLE_START = '<!-- contract-table:start -->'
TABLE_END = '<!-- contract-table:end -->'

# 明确的 HTTP 端点路径：不是文件系统路径，不进契约表。
# 每条都要写明理由 —— 这是显式豁免，不是漏登记。
HTTP_ENDPOINT_TOKENS = {
    '/api2/json': 'PVE API 路径，与 Web UI 同句出现',
    '/health': 'worker 健康检查端点（HTTP 路径）',
    '/v1/models': '推理端点的 OpenAI 兼容「已加载模型」清单（HTTP 路径）',
    '/api/v1/models': 'LM Studio 的「已下载模型」库存清单 ＋ omlxcd 的「可路由模型」清单（HTTP 路径）',
    '/api/status': 'oMLX App 的状态端点（HTTP 路径，§5.44 读**应用版本**用它）',
    '/api/v1/nodes': 'omlxcd 的节点清单端点（HTTP 路径，§5.45 读**后端诊断**用它）',
    '/v1/models/status': 'oMLX App 的「每个模型 loaded 标记」端点（HTTP 路径）—— '
                         '§5.47 用它对照**健康的 `omlx_app` 适配器**：它读**库存** ＋ 这个 loaded 标记，'
                         '而**出问题的 `lmstudio` 适配器只读「已加载」**',
    '/api/v1/nodes/{id}/diagnostics': 'omlxcd 的节点诊断端点（HTTP 路径，§5.45 读**判死码**用它）',
    '/models/{id}/load': 'omlxcd 的「加载模型」端点（HTTP 路径）—— **明确不调用**：'
                         '探针只用 `GET`，调它会触发按需加载（§5.43）',
    '/api/tags': 'ollama 的「已下载模型」清单端点（HTTP 路径，§5.73 读**原生上下文上限**用它：'
                 '⚠ **`context_length` 放在 `details.context_length`**，顶层没有）',
    '/api/ps': 'ollama 的「运行中模型」端点（HTTP 路径，§5.73 读**实到窗口**用它：'
               '⚠ **只列已加载的** ⇒ 未加载时实到取**服务端日志里的 `default_num_ctx`**，'
               '⚠ **那个默认值由「那台机器有多少 VRAM」决定**）',
}

# 契约表的列
COL_PATH = 0
COL_HOST = 1
COL_MINI = 2


def read_agents():
    return AGENTS.read_text(encoding='utf-8')


def split_sections(text):
    """返回 (契约表文本, 正文文本)。用同长空格替换表格段，保持行内代码配对不被破坏。"""
    start = text.find(TABLE_START)
    end = text.find(TABLE_END)
    if start < 0 or end < 0:
        raise AssertionError('AGENTS.md 缺少契约表标记')
    table = text[start:end]
    body = text[:start] + (' ' * len(table)) + text[end:]
    return table, body


def inline_spans(text):
    """逐行取行内代码片段 —— markdown 行内代码不跨行，逐行配对才不会串。"""
    spans = []
    for line in text.split('\n'):
        spans.extend(re.findall(r'`([^`]+)`', line))
    return spans


def parse_table(table_text):
    """解析契约表：返回 [{'path','host','mini','note'}]。"""
    rows = []
    for line in table_text.split('\n'):
        stripped = line.strip()
        if not stripped.startswith('|') or stripped.startswith('|---'):
            continue
        cells = [c.strip() for c in stripped.strip('|').split('|')]
        if len(cells) < 4:
            continue
        if cells[COL_PATH] == '路径':      # 表头
            continue
        path = cells[COL_PATH].strip('`')
        rows.append({
            'path': path,
            'host': cells[COL_HOST],
            'mini': cells[COL_MINI],
            'note': cells[3],
        })
    return rows


def is_path_token(token):
    """是否是需要登记的文件系统路径型 token。"""
    if token in HTTP_ENDPOINT_TOKENS:
        return False
    if token.startswith(('~/', '$HOME/')):
        return True
    if token.startswith('/'):
        # 绝对路径：至少两段，或末段带扩展名
        if token.count('/') >= 2:
            return True
        return '.' in token.rsplit('/', 1)[-1]
    return False


def normalise(path):
    """`$HOME/x` 与 `~/x` 是同一个路径，统一成 `~/` 形式再比较。"""
    if path.startswith('$HOME/'):
        return '~/' + path[len('$HOME/'):]
    return path


def expand(pattern):
    """展开成**实际存在**的绝对路径列表（支持 glob）。"""
    expanded = os.path.expanduser(normalise(pattern))
    if '*' in expanded:
        return sorted(p for p in glob.glob(expanded))
    return [expanded] if os.path.exists(expanded) else []


def on_mini():
    return socket.gethostname() == 'Mac-mini'


class ContractTableStructureContract(unittest.TestCase):
    """契约表本身必须存在且可解析。"""

    def setUp(self):
        self.text = read_agents()

    def test_markers_exist(self):
        self.assertIn(TABLE_START, self.text)
        self.assertIn(TABLE_END, self.text)

    def test_table_parses_to_rows(self):
        table, _body = split_sections(self.text)
        rows = parse_table(table)
        self.assertGreaterEqual(len(rows), 10, '契约表条目过少，说明登记表没维护')

    def test_no_duplicate_paths(self):
        table, _body = split_sections(self.text)
        paths = [r['path'] for r in parse_table(table)]
        dupes = {p for p in paths if paths.count(p) > 1}
        self.assertEqual(dupes, set(), '契约表有重复路径')

    def test_host_scope_is_declared(self):
        """AGENTS.md 必须明确说清「本文描述的是哪台机器」。"""
        self.assertIn('本文描述的是哪台机器', self.text)
        self.assertIn('mini', self.text)
        self.assertIn('MBP', self.text)


class RegistrationCompletenessContract(unittest.TestCase):
    """规则 1：正文里的每个路径型 token 都必须在契约表内登记。"""

    def setUp(self):
        self.text = read_agents()
        self.table, self.body = split_sections(self.text)
        self.rows = parse_table(self.table)
        self.registered = {normalise(r['path']) for r in self.rows}

    def test_every_path_token_is_registered(self):
        tokens = {t for t in inline_spans(self.body) if is_path_token(t)}
        unregistered = []
        for token in sorted(tokens):
            norm = normalise(token)
            if norm in self.registered:
                continue
            # 允许被已登记项覆盖（前缀或 glob 母体）
            covered = any(
                norm.startswith(r.rstrip('*')) or r.startswith(norm)
                for r in self.registered
            )
            if not covered:
                unregistered.append(token)
        self.assertEqual(
            unregistered, [],
            'AGENTS.md 里有未登记的路径契约：%s（新增路径必须先进契约表）' % unregistered)

    def test_http_endpoint_exemptions_are_documented(self):
        """豁免项必须真的出现在正文里 —— 否则豁免表自己在漂。"""
        body_spans = set(inline_spans(self.body))
        for token, reason in HTTP_ENDPOINT_TOKENS.items():
            self.assertIn(token, body_spans,
                          'HTTP 豁免项 %s 已不在正文里，应从豁免表移除' % token)
            self.assertTrue(reason.strip(), 'HTTP 豁免项 %s 必须写明理由' % token)


class MiniPresenceContract(unittest.TestCase):
    """规则 2/3/4：在 mini 上，声明的「存在/不存在」必须与实物一致。"""

    def setUp(self):
        self.text = read_agents()
        self.table, _body = split_sections(self.text)
        self.rows = parse_table(self.table)

    def test_mbp_only_assets_are_not_claimed_present(self):
        """规则 4：主机归属 MBP 的行，不得声称 mini 上存在。"""
        for row in self.rows:
            if 'MBP' in row['host'] and row['mini'] == '是':
                self.fail('契约表把 %s 标成 mini 上存在，但它的主机归属是 %s'
                          % (row['path'], row['host']))

    @unittest.skipUnless(on_mini(), '存在性核对只在 Mac mini 上有意义（契约表以 mini 为基准）')
    def test_declared_presence_matches_reality(self):
        """规则 2/3：声明为存在的必须存在，声明为不存在的必须不存在。"""
        mismatches = []
        for row in self.rows:
            matches = expand(row['path'])
            if row['mini'] == '是':
                if not matches:
                    mismatches.append('%s 声明 mini 上存在，实际不存在' % row['path'])
            elif row['mini'] == '否':
                if matches:
                    mismatches.append('%s 声明 mini 上不存在，实际存在：%s'
                                      % (row['path'], matches))
            else:
                mismatches.append('%s 的「mini 上存在」列取值非法：%s'
                                  % (row['path'], row['mini']))
        self.assertEqual(mismatches, [], '契约表与实物不符：\n  ' + '\n  '.join(mismatches))


class GhostContractRegressionContract(unittest.TestCase):
    """回归：这批幽灵契约必须**仍然**被标为「mini 上不存在」。

    哪天有人把它们装到了 mini 上，这测试会失败并要求更新 AGENTS.md 与契约表 ——
    这正是「文档不许说谎」想要的报警。
    """

    GHOSTS = (
        '~/.ssh/id_ed25519_um870',
        '~/.localbrain-bot-expected-offline',
        '~/.localbrain-last-restore',
        '~/Results/localbrain/',
    )

    def setUp(self):
        self.text = read_agents()
        self.table, _body = split_sections(self.text)
        self.rows = {r['path']: r for r in parse_table(self.table)}

    def test_ghosts_are_registered_as_absent_on_mini(self):
        for ghost in self.GHOSTS:
            self.assertIn(ghost, self.rows, '幽灵契约 %s 未登记' % ghost)
            self.assertEqual(self.rows[ghost]['mini'], '否',
                             '幽灵契约 %s 应标为 mini 上不存在' % ghost)

    def test_mbp_scoped_contract_is_labelled(self):
        """MBP 原址的那一段必须自我标注，不能让读者以为在 mini 上。"""
        self.assertIn('MBP 原址', self.text)
        self.assertIn('本机（Mac mini）实际状态', self.text)



# ── 规则 6（§5.53）：每个探针都必须登记**变异验证** ──────────────────────

TOP_BULLET_RE = re.compile(r'^- \S')
PROBE_PATH_RE = re.compile(r'scripts/([a-z][a-z0-9_]*_probe)\.py')
MUTATION_RE = re.compile(r'变异\s*\**\s*([0-9]+)\s*/\s*([0-9]+)')


def parse_bullet_blocks(text):
    """顶层 bullet → 块（块 = 一条顶层 `- ` ＋ 它的缩进子行）。

    与 `scripts/plan_coverage_probe.py` 的同名函数**同义** ——
    AGENTS.md 里每个探针一个条目，声明都在自己那条目里。
    """
    blocks = []
    cur = None
    for line in text.splitlines():
        if TOP_BULLET_RE.match(line):
            if cur:
                blocks.append(cur)
            cur = [line]
        elif cur is not None:
            if line.startswith('  ') or not line.strip():
                cur.append(line)
            else:
                blocks.append(cur)
                cur = None
    if cur:
        blocks.append(cur)
    return ['\n'.join(b) for b in blocks]


class MutationVerificationContract(unittest.TestCase):
    """规则 6：**每个探针都必须有变异验证的登记**（§5.53）。

    ⚠⚠⚠ **为什么要有这条**：§5.53 实测 —— 仓内约定写的是
    「**每个探针配合同测试 ＋ 变异验证 ＋ 接 CI**」，
    实测**有 4 个探针（`kems_pipeline` / `home_domain` / `bot_dispatch` /
    `compute_capability`）有合同测试、有接 CI，却从来没有任何变异验证**
    ⇒ **合计 266 条断言可以被悄悄废掉而没人发现**。

    ⇒ ⇒ 把「必须声明变异验证」变成**机检**：少一个探针没声明 ⇒ CI 当场红。
    """

    def setUp(self):
        self.text = read_agents()
        self.blocks = parse_bullet_blocks(self.text)

    def test_every_probe_block_declares_mutation_verification(self):
        missing = []
        for block in self.blocks:
            m = PROBE_PATH_RE.search(block)
            if not m:
                continue
            # ⚠ **归属取「块内第一个」探针路径** —— 与
            # `scripts/plan_coverage_probe.py` 的 `block_probe` 同义：
            # 策展条目里**复用了** `scripts/memory_layer_probe.py`，
            # 若按「块内出现的所有探针」归属 ⇒ 策展的退出码会记到记忆层头上。
            probe = m.group(1)
            # 该块自己的登记行（`- **登记**…`）才算数；正文里别处提到不算
            reg = [ln for ln in block.splitlines() if '**登记**' in ln]
            if not any(MUTATION_RE.search(ln) for ln in reg):
                missing.append(probe)
        self.assertEqual(
            missing, [],
            '⚠⚠ 这些探针**没有登记变异验证** ⇒ 它们的断言可以被悄悄废掉：%s'
            % missing)

    def test_declared_mutation_counts_are_not_zero(self):
        """⚠ **不许登记「0/0」** —— 那是「没做」伪装成「做了」。"""
        for block in self.blocks:
            m = PROBE_PATH_RE.search(block)
            if not m:
                continue
            for ln in block.splitlines():
                if '**登记**' not in ln:
                    continue
                m = MUTATION_RE.search(ln)
                if not m:
                    continue
                caught, total = int(m.group(1)), int(m.group(2))
                self.assertGreater(caught, 0,
                                   '⚠⚠ 变异登记写了 %d/%d ⇒ 实际是「没做」' % (caught, total))
                self.assertEqual(caught, total,
                                 '⚠⚠ 变异登记是 %d/%d ⇒ **有变异打不中**（推广规则：'
                                 '变异必须全被抓住才算数）' % (caught, total))

if __name__ == '__main__':
    unittest.main()


class DeclaredTestCountsMustMatchTheStaticCount(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.175：契约表里声明的【项数】不许漂** ——

    ⚠⚠⚥ **⚠ 这条是【当场抓到真腐】才立的**（⚠ 实测 · 2026-11-03 · mini）：
    ⚠ 契约表 **46 行**里有 **2 处**声明与实物对不上，⚠ 而**没有人报过**：
      ⇒ ⇒ `tests/test_readings_receipt_audit.py` 声明 **47** · 静态口径 **48**
      ⇒ ⇒ `tests/test_skip_surface_audit.py` 声明 **20** · 静态口径 **26**
    ⇒ ⇒ ⇒ **⇒ 漏网口就在这儿**（⚠ 方案自审只扫**方案文档**、⚠ **不扫这张表**）
    ⇒ ⇒ ⇒ **⇒ §4.9 不许加门禁 ⇒ ⇒ 用合同测试堵**

    ⚠⚠⚥ **⚠ 口径**：⚠ 契约表自己写明的那句「**守卫口径＝静态 `def test_` 计数**」
    ⇒ ⇒ ⇒ 那就是这台尺子 ⇒ ⇒ ⇒ 声明的数必须等于它数出来的数
    ⚠ **而没有项数声明的行不在本条口径内**（⚠ 显式豁免 · ⚠ 不是漏登记）
    """

    @staticmethod
    def _test_rows():
        table, _body = split_sections(read_agents())
        return [row for row in parse_table(table)
                if row['path'].startswith('tests/')]

    def test_every_declared_test_count_matches_the_static_count(self):
        drift = []
        for row in self._test_rows():
            path = row['path']
            declared = re.search(r'\*\*(\d+) 项\*\*', row['note'])
            if not declared:
                continue
            target = ROOT / path
            if not target.exists():
                drift.append('%s：契约表有这一行 · ⚠ 仓里没有这个文件' % path)
                continue
            static = len(re.findall(r'^\s*def test_',
                                     target.read_text(encoding='utf-8'), re.M))
            if static != int(declared.group(1)):
                drift.append('%s：声明 %s 项 · 静态口径 %s 项'
                             % (path, declared.group(1), static))
        self.assertEqual(drift, [],
                         '⚠⚠ 契约表里的项数声明漂了（⚠ 声明腐）：\n%s' % '\n'.join(drift))

    def test_the_check_actually_looked_at_the_rows(self):
        """⚠⚠⚥ **⚠ 尺子不许对着空气量**（⚠ 那是「恒绿」的经典形状）。"""
        checked = sum(1 for row in self._test_rows()
                      if re.search(r'\*\*(\d+) 项\*\*', row['note']))
        self.assertGreaterEqual(checked, 40,
                                '⚠⚠ 契约表里带项数声明的测试行只剩 %s 条 ⇒ ⇒ '
                                '这条尺子可能在量空气' % checked)


class SizeBudgetContract(unittest.TestCase):
    """规则 7：**本文有尺寸预算**（2026-11-07 治理立）。

    ⚠⚠⚠ **为什么要有这条**：2026-11-07 实测 —— 每轮治理波次往条目内联
    「⚠ §5.NNN 新增 …」增量注释层，682 个 §5.x 引用把本文撑到 342KB，
    消费方（Hermes / agent 会话）只能截断注入 ⇒ 契约表尾部与 Testing 段
    静默丢失。演变史的权威存档是 git log 与 .omo/plans/，不是本文。
    超预算 ⇒ CI 当场红 ⇒ 追加方必须先剥等量旧层。
    """

    LIMIT = 112_000

    def test_agents_md_within_size_budget(self):
        size = len(read_agents())
        self.assertLessEqual(
            size, self.LIMIT,
            '⚠⚠ AGENTS.md 已 %s 字符（预算 %s）⇒ ⇒ 先剥旧增量层再追加；'
            '（⚠ §5.NNN …）括号块是历史层标志，演变史进 git 与 .omo/plans'
            % (size, self.LIMIT))

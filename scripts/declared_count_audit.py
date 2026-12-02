#!/usr/bin/env python3
"""**散文的条数声明** —— 体检（只读 · 非探针）

⚠⚠⚥⚠▣ **这一波问的是「文档里那些『N 项 / N 条』的声明，还算数吗」** ——
⚠ USER-ACTIONS **#92**：⚠ `docs/DOC-LAYERS.md` 的「登记 **23** 项资产」腐了很久
⇒ ⇒ 而**没有任何判据盯着它** ⇒ ⇒ **散文里的条数声明没有机器校核**

⚠⚠⚥⚠▣ **纪律** ——
  ⚠ **只读**：⚠ 不写任何文件 · ⚠ 不改任何判据 · ⚠ 不改 CI 的任何一步
  ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）⇒ ⇒ **不声明任何 `--fail-on-*`**
  ⇒ ⇒ **门禁面仍 41 · 探针数仍 13**
  ⚠ **四态不许折**：`INTACT` / `DRIFT` / `UNJUDGEABLE` / `BROKEN`
  ⇒ ⇒ **不可判 ≠ 没坏 ≠ 守住 · 漂（声明腐了）≠ 破**
  ⚠ **唯一实现不许复制**：⚠ 中文数字 → int **引 `plan_coverage_probe.cn_to_int`**
  ⚠ **不许写死任何仓名/数字**：⚠ 声明值从**文档**抽 · 实物值从**文件**抽

⚠ **四个面（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）** ——
  ① **`anchored`**：⚠ **认领了的声明**逐条对账（⚠ 声明数 vs 实物数）
  ② **`unanchored`**：⚠ **像条数声明却没人认领**（⚠ 报原文 ⇒ ⇒ **新形状暴露出来**）
  ③ **`historical`**：⚠ **历史叙述**（⚠ 带「曾 / 原先 / 改前…」标记 ⇒ ⇒ 不参与对账）
  ④ **`process_record`**：⚠ **过程记录区**（⚠ `### 5.N` 小节 ⇒ ⇒ 记的是【当时】的数
     ⇒ ⇒ **不参与对账** ⇒ ⇒ 但要报数 ⇒ ⇒ **理由与「历史叙述」分开**）

用法：
    python3 scripts/declared_count_audit.py
    python3 scripts/declared_count_audit.py --json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源
import plan_coverage_probe as _pcp  # noqa: E402  —— 中文数字 → int（引它，不复制）


#: ⚠ **四态**
STATE_INTACT = 'INTACT'
STATE_BROKEN = 'BROKEN'
STATE_DRIFT = 'DRIFT'
STATE_UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **面级优先序**（⚠ 破了 > 不可判 > 漂 > 守住 ⇒ ⇒ **不许折成一个数**）
STATE_PRIORITY = (STATE_BROKEN, STATE_UNJUDGEABLE, STATE_DRIFT, STATE_INTACT)

#: ⚠ **被认领的量**（⚠ 每条 = 键 · 实物取法 · 正则 · 说明）
#: ⚠ **⚠ 正则只认【声明的形状】· 实物从【文件】推** ⇒ ⇒ **任何数字都不许写死**
ANCHORS = (
    {'key': 'asset_total', 'kind': 'assets_len',
     'pattern': r'(?:登记|是)?\s*\**(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*项资产',
     # ⚠⚠⚥⚠▣ **⚠ §5.149：这一条必须自带【主语】** —— ⚠ 「N 项资产」这个形状太泛：
     #   ⚠ 实测：「**23 项资产静态检查**」说的是【检查项数】、
     #        「**未访问未授权的 11 项资产**」说的是【work_lab 那一族】
     #   ⇒ ⇒ 若不要求主语 ⇒ ⇒ 它会认领【根本不是资产条数的数】
     #   ⇒ ⇒ 拿错实物去对账 ⇒ ⇒ **假红 / 假破**（⚠ §5.147「锚点必须自带主语」的漏网一条）
     'context': ('资产注册表', 'assets.json'),
     'desc': '资产注册表登记的总条数'},
    {'key': 'work_lab_total', 'kind': 'work_lab_count',
     'pattern': (r'(?:单位实验网[）)]?的?|单位域|其中\s*`work_lab`|`work_lab`)'
                 r'\s*\**(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*项'),
     'desc': '单位域登记而不观测的条数'},
    {'key': 'group_count', 'kind': 'group_count',
     'pattern': r'`(?P<group>[a-z0-9][a-z0-9-]*)`\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*项',
     'desc': '某一族的资产条数（⚠ 族名由声明自己给出）'},
    {'key': 'anchor_total', 'kind': 'anchors_len',
     'pattern': r'(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条锚点',
     'desc': '机器锚点表的条数'},
    {'key': 'port_total', 'kind': 'ports_len',
     'pattern': r'\**\s*\d+\s*\**\s*→\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条',
     # ⚠⚠⚥ **这一条必须自带【主语】** —— ⚠ `N → M 条` 这个形状太泛：
     #   ⚠ 方案文档里的「测试用例 12 → 16 条」「白名单 3 → 9 条」都长这样
     #   ⇒ ⇒ 若不要求主语 ⇒ ⇒ 它会认领【不是端口的数】⇒ ⇒ 拿错实物去对账 ⇒ ⇒ **假红**
     'context': ('端口', 'ports.json'),
     'desc': '跨线端口索引的条数'},
    {'key': 'ops_node_total', 'kind': 'ops_nodes',
     'pattern': r'（\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*项\**\s*：',
     'desc': 'Ops Engine 节点清单的条数'},
)

#: ⚠⚠⚥⚠▣ **【实物主语】锚点族**（⚠ §5.148）
#:
#: ⚠ **为什么单独成一张表** ——
#:   ⚠ §5.147 的教训：**锚点失配会让声明【静默消失】**
#:   ⚠ ⇒ ⇒ 而这一族的形状在**在册文档**（`docs/DOC-LAYERS.md`）上**一处都没有**
#:     ⇒ ⇒ 若并进 `ANCHORS` ⇒ ⇒ 那条真仓断言（每个锚点键都还认领得到）会当场变红
#:   ⚠ ⇒ ⇒ **所以两张表分开**（⚠ 在册文档那张 ⇒ 认领得到；⚠ 这一张 ⇒ 认领在【方案文档】上）
#:
#: ⚠⚠⚥ **这一族的共同性质**：⚠ **主语就是【那件实物自己】**
#:   （⚠ 文件路径 / 字段名）⇒ ⇒ **形状太泛 ⇒ ⇒ 越权认领**这件事在这族上**不成立**
SOURCE_ANCHORS = (
    {'key': 'assets_file_paren', 'kind': 'assets_len',
     'pattern': r'`(?:config/)?assets\.json`\s*（\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条',
     'desc': '资产注册表的条数（⚠ 以【文件名】为主语的括注形状）'},
    {'key': 'assets_file_inline', 'kind': 'assets_len',
     'pattern': r'`(?:config/)?assets\.json`\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条',
     'desc': '资产注册表的条数（⚠ 以【文件名】为主语的行文形状）'},
    {'key': 'ports_file_paren', 'kind': 'ports_len',
     'pattern': r'`(?:config/)?ports\.json`\s*（\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*[条项]?',
     'desc': '跨线端口索引的条数（⚠ 以【文件名】为主语）'},
    {'key': 'assets_specs_empty', 'kind': 'assets_specs_empty',
     'pattern': r'(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条\s*\**\s*`observed_specs`\**\s*(?:为\s*)?空',
     'desc': '资产注册表里规格字段为空的条数'},
    {'key': 'assets_observed_null', 'kind': 'assets_observed_null',
     'pattern': r'(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*条\s*\**\s*`observed_at`\**\s*为\s*\**\s*null',
     'desc': '资产注册表里没有观测时间的条数'},
    {'key': 'bots_fleet_len', 'kind': 'bots_fleet_len',
     'pattern': r'(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*台\s*bot\s*已登记在\s*`ops_config\.json`',
     'desc': 'Ops Engine 的 bot 池登记条数'},
    # ⚠⚠⚥⚠▣ **§5.149：这个是【字段名】主语**（⚠ 主语自带 ⇒ ⇒ 零越权认领）
    #   ⚠ 实测：`AGENTS.md` 的运维清单那一行写着「`nodes` **4** 项 ＋ `bots_fleet` **4** 项」
    #   ⇒ ⇒ 而 bot 池实物是 **7** ⇒ ⇒ **那是一处真腐**（⚠ 判据当时够不着 ⇒ ⇒ 只报不判）
    #   ⚠⚠⚥ **⚠ 而 bot 池那个量【不许再开第二个锚点】** —— ⚠ 它与 `bots_fleet_len`
    #     是**同一个量** ⇒ ⇒ 两个锚点＝两份实现 ⇒ ⇒ 违反「唯一实现不许复制」
    #     ⇒ ⇒ **⇒ 改文档去说那个认得的形状**（⚠ 形状是实现细节 · 量不许分叉）
    {'key': 'nodes_inline', 'kind': 'nodes_len',
     'pattern': r'`nodes`\s*\**\s*(?P<num>\d+|[一二三四五六七八九十]+)\s*\**\s*项',
     'context': ('ops_config.json', 'ops_config'),
     'desc': 'Ops Engine 节点清单里的节点条数（⚠ 以【字段名】为主语）'},
)

#: ⚠ **全部锚点**（⚠ 既有那张 ＋ 新增这一张）
ALL_ANCHORS = ANCHORS + SOURCE_ANCHORS

#: ⚠ **实物来源**（⚠ 路径分段 ⇒ ⇒ **不是 Python 源文件路径字面量**）
SOURCE_FILES = {
    'assets_len': ('config', 'assets.json'),
    'work_lab_count': ('config', 'assets.json'),
    'group_count': ('config', 'assets.json'),
    'anchors_len': ('config', 'machine-anchors.json'),
    'ports_len': ('config', 'ports.json'),
    'ops_nodes': ('scripts', 'ops_engine', 'config', 'ops_config.json'),
    'assets_specs_empty': ('config', 'assets.json'),
    'assets_observed_null': ('config', 'assets.json'),
    'bots_fleet_len': ('scripts', 'ops_engine', 'config', 'ops_config.json'),
    'nodes_len': ('scripts', 'ops_engine', 'config', 'ops_config.json'),
}

#: ⚠ **默认文档**（⚠ 相对路径分段）
DEFAULT_DOC_REL = ('docs', 'DOC-LAYERS.md')

#: ⚠⚠⚥⚠▣ **在册声明面**（⚠ §5.149：判据的【射程】必须显式登记）
#:
#: ⚠ **为什么要有这一张表** ——
#:   ⚠ §5.147/§5.148 的判据**只有一册默认文档 ＋ 手工 `--doc` 任意指定**
#:   ⇒ ⇒ **「射程」是隐式的** ⇒ ⇒ 手工指错一册 ⇒ ⇒ 判据**不会说「我不判这一册」**
#:   ⇒ ⇒ 它会拿【别的实物】去对账 ⇒ ⇒ **假红 / 假破**
#:   ⇒ ⇒ 实测：`.omo/STATE.md` 上的两句根本不是资产条数 ⇒ ⇒ 直接判成【自相矛盾】
#:   ⇒ ⇒ ⇒ **所以「哪些册在射程内」必须是一册【在册清单】**
#:
#: ⚠ **每一项＝（相对路径分段 · 它是哪一面声明面）**
DECLARED_SURFACES = (
    (('docs', 'DOC-LAYERS.md'),
     '在册文档（资产 / 端口 / 锚点的现况）'),
    (('docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
     '方案文档（「现状」列 ＋ §5.x 过程记录区）'),
    (('docs', '2026-11-08-STUDIO-FLEET-GOVERNANCE-PLAN.md'),
     # ⚠⚠⚥ **2026-11-09 加进来的**（⚠ 批次 1 让它第一次有了【可认领的条数声明】⇒
     #   ⇒ 按 §5.149「**有认领的册必须被登记**」⇒ ⇒ 漏登记 ⇒ ⇒ 那一册的声明没人对账）
     #   ⇒ ⇒ ⚠ 但它的 **§11.x 实施账记的是【各批次当时】的数**
     #   ⇒ ⇒ ⇒ 那些格子**必须带「曾 / 原先」类的历史标记**（⚠ 否则将来实物一涨就假红）
     '治理方案文档（「现状」表 ＋ §11.x 实施账 ⚠ 后者须带历史标记）'),
    (('AGENTS.md',),
     '运行契约登记（路径归属 ＋ 登记条数）'),
)

#: ⚠⚠⚥ **在册的【射程外】文档**（⚠ §5.149：逐册写明理由 ⇒ ⇒ 「为什么不在射程内」不许是隐式的）
#:
#: ⚠⚠⚥ **⚠ 登记在案 ≠ 判它腐** —— ⚠ 这些册里的数**当时确实是真的**
#:   ⇒ ⇒ 拿今天的实物去比 ⇒ ⇒ **假红**（⚠ 假红比不判更坏）
NON_SURFACES = (
    (('docs', 'superpowers', 'plans', '2026-11-24-fleet-naming-and-access-plan.md'),
     '命名方案的过程快照（⚠ 记的是【当时】的读数：34 host/150 项检查等 ⇒ ⇒ 不参与对账）'),
    (('tasks', 'PROGRESS.md'),
     '过程日志（⚠ 记的是【当时】的数 ⇒ ⇒ 不参与对账）'),
    (('tasks', 'USER-ACTIONS.md'),
     '行动台账（⚠ 含完成记录 ⇒ ⇒ 会引用旧值 ⇒ ⇒ 不参与对账）'),
    (('.omo', 'STATE.md'),
     '另一会话的运行时状态（⚠ 本仓不维护 ⇒ ⇒ 它的数是【当时的】）'),
)


def rel_str(rel):
    """⚠ **相对路径分段 ⇒ 人读的一段**（⚠ 相对路径分段 ⇒ ⇒ **不是 Python 源文件路径字面量**）。"""
    return '/'.join(rel)


def scope_of(rel):
    """⚠ **这一册在射程内吗**（⚠ §5.149）。

    ⚠ **三态，不许折成两态** ——
      ⚠ `('IN', 说明)`：⚠ **在射程内** ⇒ ⇒ 它的声明**参与对账**
      ⚠ `('OUT', 理由)`：⚠ **在册的射程外** ⇒ ⇒ 它的数**当时是真的** ⇒ ⇒ 不参与对账
      ⚠ `('UNKNOWN', 说明)`：⚠ **压根没登记** ⇒ ⇒ ⇒ **不可判**（⚠ 不是「没坏」）
    """
    rel = tuple(rel)
    for known, why in DECLARED_SURFACES:
        if tuple(known) == rel:
            return ('IN', why)
    for known, why in NON_SURFACES:
        if tuple(known) == rel:
            return ('OUT', why)
    return ('UNKNOWN', '这一册没有登记在任何一张清单里 ⇒ ⇒ 不可判（⚠ 未登记 ≠ 没坏）')

#: ⚠ **历史叙述的标记**（⚠ 命中 ⇒ ⇒ 那一段是【过去的事】⇒ ⇒ 不参与对账）
#: ⚠ **⚠ 刻意收窄**（⚠ 「旧」「前」两个字太宽 ⇒ ⇒ 会把现役声明也吃掉）
HISTORICAL_MARKERS = ('曾', '原先', '改前', '旧版', '前的', '前连续')

#: ⚠ **「像条数声明」的形状**（⚠ 数字 · 中文数字 · ＋ 项/条）
#: ⚠⚠⚥ **⚠ 必须容忍加粗**（⚠ `「**9** 项」」的加粗会把数字与「项」隔开
#: ⚠⚠⚥ ⚠ → ⚠ → ⚠ 只要加粗就变成了「不像条数声明」⚠ ⚠ ⚠ ⚠ ⚠ ⚠ ⚥⚥⚥ ⚠ ⚠ 面② 就会漏网
COUNT_TOKEN_RE = re.compile(
    r'\**\s*\d+\s*\**\s*[项条]|\**\s*[一二三四五六七八九十]+\s*\**\s*[项条]')

#: ⚠ **【仓内相对路径】的形状**（⚠ 反引号包着 · ⚠ 含 `/` · ⚠ **不是** `/` 或 `~/` 开头）
#: ⚠ **⚠ 为什么要它** —— ⚠ 「一条结论」「三条线」也是条数形状，
#: ⚠ **但它们不是【某个仓库资产的条数】** ⇒ ⇒ ⇒ **⇒ 只在【谈某个仓内实物】的句子里找声明**
REPO_PATH_RE = re.compile(r'`[^`\s]*/[^`\s]*`')


#: ⚠ **实物缓存**（⚠ 同一份文件只读一次）
_CACHE = {}


def _read_json(root, rel):
    """⚠ **读一份 JSON**（⚠ 读不到 ⇒ ⇒ `None` ⇒ ⚠ **读不到 ≠ 0 ≠ 空**）。"""
    path = os.path.join(str(root), *rel)
    if path in _CACHE:
        return _CACHE[path]
    try:
        with io.open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = None
    _CACHE[path] = data
    return data


def physical_count(kind, root, group=None):
    """⚠ **实物条数**（⚠ 从【文件】推 ⇒ ⇒ **任何数字都不许写死**）。"""
    rel = SOURCE_FILES.get(kind)
    if rel is None:
        return None
    data = _read_json(root, rel)
    if not isinstance(data, dict):
        return None
    if kind == 'assets_len':
        assets = data.get('assets')
        return len(assets) if isinstance(assets, list) else None
    if kind == 'work_lab_count':
        assets = data.get('assets')
        cov = data.get('coverage')
        out = cov.get('out_of_scope_domains') if isinstance(cov, dict) else None
        if not isinstance(assets, list) or not isinstance(out, list):
            return None
        out_set = set(d for d in out if isinstance(d, str))
        return sum(1 for a in assets
                   if isinstance(a, dict) and a.get('domain') in out_set)
    if kind == 'group_count':
        assets = data.get('assets')
        if not isinstance(assets, list) or not group:
            return None
        return sum(1 for a in assets
                   if isinstance(a, dict) and isinstance(a.get('asset_id'), str)
                   and a['asset_id'].startswith(group))
    if kind == 'anchors_len':
        anchors = data.get('anchors')
        return len(anchors) if isinstance(anchors, list) else None
    if kind == 'ports_len':
        ports = data.get('ports')
        return len(ports) if isinstance(ports, list) else None
    if kind == 'assets_specs_empty':
        assets = data.get('assets')
        if not isinstance(assets, list):
            return None
        return sum(1 for a in assets
                   if isinstance(a, dict) and not a.get('observed_specs'))
    if kind == 'assets_observed_null':
        assets = data.get('assets')
        if not isinstance(assets, list):
            return None
        return sum(1 for a in assets
                   if isinstance(a, dict) and a.get('observed_at') is None)
    if kind == 'bots_fleet_len':
        fleet = data.get('bots_fleet')
        return len(fleet) if isinstance(fleet, list) else None
    if kind == 'ops_nodes':
        nodes = data.get('nodes')
        fleet = data.get('bots_fleet')
        if not isinstance(nodes, list) or not isinstance(fleet, list):
            return None
        return len(nodes) + len(fleet)
    if kind == 'nodes_len':
        nodes = data.get('nodes')
        return len(nodes) if isinstance(nodes, list) else None
    return None


def units_of(text):
    """⚠ **把文档切成【判定单位】**（⚠ 表格按单元格 · 散文按句）。

    ⚠⚠⚥ **为什么粒度要到【单元格】与【句】** ——
      ⚠ 同一行里既有现役声明又有历史叙述时（⚠ 表格的「当前状态」列常见）
      ⇒ ⇒ **按整行切** ⇒ ⇒ 历史标记会把同单元里的现役声明一起吃掉
      ⇒ ⇒ ⇒ **⇒ 而那正是假红的来源**
    """
    out = []
    for lineno, line in enumerate(text.split('\n'), 1):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith('|') and stripped.endswith('|'):
            for idx, cell in enumerate(stripped.strip('|').split('|')):
                cell = cell.strip()
                if cell:
                    out.append({'line': lineno, 'cell': idx, 'text': cell,
                               'line_text': line})
            continue
        for sentence in re.split(r'[。；;]', stripped):
            sentence = sentence.strip()
            if sentence:
                out.append({'line': lineno, 'cell': None, 'text': sentence,
                           'line_text': line})
    return out


def group_registered(group, root):
    """⚠ **这个族在注册表里吗**（⚠ 三态：⚠ `True` 在 · ⚠ `False` 不在 · ⚠ `None` 读不到）。

    ⚠⚠⚥ **为什么必须三态** ——
      ⚠ **读不到** ⇒ ⇒ 那条声明**不可判**（⚠ 不能说它错）
      ⚠ **不在** ⇒ ⇒ 那条声明**根本不是这个量的声明**（⚠ 它在说别的东西）
      ⚠ **⚠ 两者混同 ⇒ ⇒ 就会把「实物 0」当成读数**
        （⚠ 违反家规「读不到 ≠ 0 ≠ 空 ≠ **不在**」）
    """
    if not group:
        return None
    data = _read_json(root, SOURCE_FILES['group_count'])
    if not isinstance(data, dict):
        return None
    assets = data.get('assets')
    if not isinstance(assets, list):
        return None
    return any(isinstance(a, dict) and isinstance(a.get('asset_id'), str)
               and a['asset_id'].startswith(group) for a in assets)


def claims_in(unit, root=None):
    """⚠ **一个单位里的声明**（⚠ 逐条锚点匹配 ⇒ ⇒ **认不出来的就没被认领**）。

    ⚠⚠⚥ **两道【认领前的闸】** ——
      ① **锚点必须自带【主语】**（⚠ `context`）：⚠ 形状太泛的锚点（⚠ `N → M 条`）
         会认领【别的量的数】⇒ ⇒ 拿错实物去对账 ⇒ ⇒ **假红**
      ② **族名必须在注册表里**（⚠ 只对 `group_count`）：⚠ 族名是**声明自己给的**
         ⇒ ⇒ 注册表里没有这个族 ⇒ ⇒ 那不是「某一族的资产条数」的声明
         ⇒ ⇒ **不许拿「实物 0」去对账**（⚠ 读不到 ≠ 0 ≠ 空 ≠ **不在**）
    """
    found = []
    line_text = unit.get('line_text') or unit['text']
    for anchor in ALL_ANCHORS:
        context = anchor.get('context')
        if context and not any(word in line_text for word in context):
            continue
        for m in re.finditer(anchor['pattern'], unit['text']):
            num = _pcp.cn_to_int(m.group('num'))
            if num is None:
                continue
            groups = m.groupdict()
            group = groups.get('group')
            if anchor['key'] == 'group_count' and root is not None:
                if group_registered(group, root) is False:
                    continue
            found.append({'key': anchor['key'], 'kind': anchor['kind'],
                          'desc': anchor['desc'], 'claimed': num,
                          'group': group,
                          'line': unit['line'], 'cell': unit['cell'],
                          'text': unit['text']})
    return found


def process_record_lines(text):
    """⚠ **哪些行落在【过程记录区】**（⚠ `### 5.N` 小节 ⇒ ⇒ 记的是【当时】的数）。

    ⚠⚠⚥ **引上游，不复制口径** —— ⚠ 「§5.x 小节」的唯一实现是
    `plan_coverage_probe.SECTION5_RE`（⚠ §5.145 那条结构契约用的就是它）
    ⇒ ⇒ 这里只借它的**识别**；**区域怎么算**是本判据自己的。

    ⚠ **区域边界 ＝ 下一个【同级或更高级】的标题**（⚠ `####` 是 §5.x 小节的子标题
    ⇒ ⇒ **留在里面**；⚠ 下一个 `###` / `##` 才是它的结束）
    """
    lines = text.split('\n')
    out = set()
    for idx, line in enumerate(lines):
        if not _pcp.SECTION5_RE.match(line):
            continue
        end = len(lines)
        for jdx in range(idx + 1, len(lines)):
            if re.match(r'^#{1,3}\s', lines[jdx]):
                end = jdx
                break
        for jdx in range(idx, end):
            out.add(jdx + 1)
    return out


def is_historical(text):
    """⚠ **这一段是不是【历史叙述】**（⚠ 命中标记 ⇒ ⇒ **不参与对账**）。

    ⚠⚠⚥ **⚠ 标记刻意收窄**（⚠ 「旧」「前」两个字太宽 ⇒ ⇒ 会把现役声明也吃掉）
    ⚠ **⚠ 也没有把日期当标记**（⚠ 「2026-10-23，11 条锚点」里的日期是**测量日**⇒ ⇒ 那是现役声明）
    """
    return any(marker in text for marker in HISTORICAL_MARKERS)


def worst_state(states):
    """⚠ **取最坏的一个**（⚠ 顺序写死在 `STATE_PRIORITY` ⇒ ⇒ 不是「随便挑一个」）。"""
    for state in STATE_PRIORITY:
        if state in states:
            return state
    return STATE_INTACT


def face_anchored(claims, root):
    """⚠ **面 ①：认领了的声明逐条对账**（⚠ 声明数 vs 实物数）。"""
    rows = []
    grouped = {}
    for claim in claims:
        grouped.setdefault((claim['key'], claim['group'] or ''), []).append(claim)
    for key, group in sorted(grouped):
        items = grouped[(key, group)]
        declared = sorted({i['claimed'] for i in items})
        physical = physical_count(items[0]['kind'], root, items[0]['group'])
        if physical is None:
            state = STATE_UNJUDGEABLE
            detail = '实物读不到 ⇒ ⇒ 本条不可判（⚠ 读不到 ≠ 0 ≠ 没漂）'
        elif len(declared) > 1:
            state = STATE_BROKEN
            detail = '同一份文档里同一个量被说了 %d 个数：%s ⇒ ⇒ 自相矛盾' % (
                len(declared), '、'.join(str(d) for d in declared))
        elif declared[0] != physical:
            state = STATE_DRIFT
            detail = '声明 %s · 实物 %s ⇒ ⇒ 声明腐了（⚠ 漂 ≠ 破）' % (
                declared[0], physical)
        else:
            state = STATE_INTACT
            detail = '声明 %s ＝ 实物 %s' % (declared[0], physical)
        rows.append({'key': key, 'group': items[0]['group'], 'desc': items[0]['desc'],
                     'declared': declared, 'physical': physical, 'state': state,
                     'detail': detail, 'lines': sorted({i['line'] for i in items})})
    return {'face': 'anchored', 'state': worst_state([r['state'] for r in rows]),
            'rows': rows}


def _mentions_repo_path(text):
    """⚠ **这一段有没有提到【仓内相对路径】**（⚠ ⇒ ⇒ 那才可能是【某个资产的条数】）。

    ⚠⚠⚥ **⚠ 为什么要这一层** ——
      ⚠ 「读到一条结论时，问三句」也是条数形状，⚠ 「三条线**不合并代码**」也是
      ⇒ ⇒ **但它们不是在说【仓库里某个东西有几条】** ⇒ ⇒ **⇒ 不该进对账面**
      ⇒ ⇒ ⇒ **⇒ 只在【谈某个仓内实物】的句子里找声明**
    """
    for token in REPO_PATH_RE.findall(text):
        inner = token.strip('`')
        if inner.startswith('/') or inner.startswith('~/'):
            continue
        return True
    return False


def _looks_like_family_claim(text):
    """⚠ **这一段长得像【族声明】吗**（⚠ 族名由声明自己给出 ⇒ ⇒ 形状就是〔`名字` N 项〕）。

    ⚠⚠⚥ **为什么要有它** —— ⚠ 族名**不在注册表里**时（⚠ 可能是拼错）
    ⇒ ⇒ 那个声明**不会被认领** ⇒ ⇒ 若还不报 ⇒ ⇒ **它就静默消失了**
    ⇒ ⇒ ⇒ **⇒ 所以「没人认领」的族声明必须【被看见】**
    """
    for anchor in ALL_ANCHORS:
        if anchor['key'] == 'group_count' and re.search(anchor['pattern'], text):
            return True
    return False


def face_unanchored(units, claimed_ids, proc_lines=None):
    """⚠ **面 ②：像条数声明却没人认领**（⚠ **报原文** ⇒ ⇒ 新形状暴露出来）。

    ⚠⚠⚥ **⚠ 这一面【不许折成「没问题」】** ——
      ⚠ 「我没认领它」⇒ ⇒ **不是「它是对的」**⇒ ⇒ **不可判 ≠ 没坏**
    """
    rows = []
    for unit in units:
        if id(unit) in claimed_ids:
            continue
        if not COUNT_TOKEN_RE.search(unit['text']):
            continue
        if is_historical(unit['text']):
            continue
        # ⚠⚠⚥ **过程记录区的单位也不进这一面**（⚠ 理由分开：⚠ 这里是「没人认领」）
        if proc_lines and unit['line'] in proc_lines:
            continue
        # ⚠⚠⚥ **收录两种**：⚠ ① 谈到【仓内相对路径】的 · ⚠ ② 长得像【族声明】的
        #   ⚠ ② 的理由：⚠ 族名不在注册表里 ⇒ ⇒ 它【不会被认领】⇒ ⇒ 不报就静默消失了
        if not (_mentions_repo_path(unit['text'])
                or _looks_like_family_claim(unit['text'])):
            continue
        rows.append({'line': unit['line'], 'cell': unit['cell'], 'text': unit['text']})
    state = STATE_INTACT if not rows else STATE_UNJUDGEABLE
    detail = ('全部「像条数声明」的地方都已被锚点认领' if not rows
              else '这些地方的条数声明没人认领 ⇒ ⇒ 不可判（⚠ 原文在 rows 里）')
    return {'face': 'unanchored', 'state': state, 'detail': detail, 'rows': rows}


def face_historical(units):
    """⚠ **面 ③：历史叙述**（⚠ 不参与对账 ⇒ ⇒ **但要报数**）。"""
    rows = []
    for unit in units:
        if not COUNT_TOKEN_RE.search(unit['text']):
            continue
        if not is_historical(unit['text']):
            continue
        rows.append({'line': unit['line'], 'cell': unit['cell'], 'text': unit['text']})
    return {'face': 'historical', 'state': STATE_INTACT,
            'detail': '历史叙述 %d 处（⚠ 带「曾 / 原先 / 改前…」标记 ⇒ ⇒ 不参与对账）' % len(rows),
            'rows': rows}


def face_process_record(units, proc_lines):
    """⚠ **面 ④：过程记录区**（⚠ `### 5.N` 小节 ⇒ ⇒ **不参与对账** ⇒ ⇒ 但要报数）。

    ⚠⚠⚥ **为什么要有这一面** ——
      ⚠ §5.x 小节是**过程记录**（⚠ §5.145 那条结构契约把它钉在 §5 区）
      ⇒ ⇒ 里面的「11 条锚点」**当时确实是真的**
      ⇒ ⇒ 现在拿实物去比 ⇒ ⇒ **假红**（⚠ 假红比不判更坏）
      ⇒ ⇒ ⇒ **所以【过程记录】必须是一面，而不是被悄悄丢掉**
    """
    rows = []
    for unit in units:
        if unit['line'] not in proc_lines:
            continue
        if not COUNT_TOKEN_RE.search(unit['text']):
            continue
        rows.append({'line': unit['line'], 'cell': unit['cell'], 'text': unit['text']})
    return {'face': 'process_record', 'state': STATE_INTACT,
            'detail': '过程记录区 %d 处（⚠ `### 5.N` 小节 ⇒ ⇒ 记的是【当时】的数 ⇒ ⇒ 不参与对账）'
                      % len(rows),
            'rows': rows}


def _collect_claims(root, text):
    """⚠ **把一份文档里的声明收集起来**（⚠ §5.149）。

    ⚠ **历史叙述 ＋ 过程记录区不参与对账**（⚠ 两个理由分开：⚠ 一个是【文字说的】· 一个是【位置说的】）。

    ⚠⚠⚥ **⚠ `audit()` 与 `survey()` 共用这一份** ⇒ ⇒ **不许复制口径**
      （⚠ 「唯一实现不许复制」）⇒ ⇒ 改这里 ⇒ ⇒ 两处一起变。
    """
    units = units_of(text)
    proc_lines = process_record_lines(text)
    claims = []
    claimed_ids = set()
    for unit in units:
        # ⚠⚠⚥ **历史叙述不参与对账**（⚠ 即使它长着【现役声明的形状】）
        # ⚠ **⚠ 不许先收声明再判历史** ⇒ ⇒ 那会让历史叙述污染实物对账
        if is_historical(unit['text']):
            continue
        # ⚠⚠⚥ **过程记录区也不参与对账**（⚠ §5.x 小节记的是【当时】的数）
        if unit['line'] in proc_lines:
            continue
        found = claims_in(unit, root)
        if found:
            claimed_ids.add(id(unit))
        claims.extend(found)
    return units, proc_lines, claims, claimed_ids


def audit(root, doc_rel=None):
    """⚠ **一次对账** ⇒ ⇒ 返回完整读数（⚠ 带出处 ⇒ ⇒ 谁在什么时刻读的）。"""
    root = str(root)
    rel = tuple(doc_rel or DEFAULT_DOC_REL)
    base = {'schema': 'work-agent.declared-count/v1', 'provenance': provenance()}
    # ⚠⚠⚥⚠▣ **⚠ §5.149：射程闸在【读之前】** —— ⚠ 不在射程内的一册
    #   ⇒ ⇒ **不许拿实物去对账** ⇒ ⇒ 【拒判】
    #   ⇒ ⇒ ⚠ **拒判 ≠ 没坏**（⚠ 「不在射程内」与「没腐」是两件事）
    scope, scope_why = scope_of(rel)
    if scope != 'IN':
        base['verdict'] = STATE_UNJUDGEABLE
        base['doc'] = {'path': rel_str(rel), 'state': 'OUT_OF_SCOPE',
                       'scope': scope, 'scope_why': scope_why,
                       'units': 0, 'claims': 0}
        base['faces'] = []
        base['summary'] = {'claims': 0, 'anchored_rows': 0, 'drift': 0, 'broken': 0,
                           'unjudgeable': 0, 'unanchored': 0, 'historical': 0,
                           'process_record': 0}
        return base
    path = os.path.join(root, *rel)
    try:
        with io.open(path, encoding='utf-8') as fh:
            text = fh.read()
    except FileNotFoundError:
        state = 'DOC_MISSING'
    except (OSError, UnicodeDecodeError):
        state = 'DOC_UNREADABLE'
    else:
        state = None
    if state is not None:
        base['verdict'] = STATE_UNJUDGEABLE
        base['doc'] = {'path': rel_str(rel), 'state': state,
                       'scope': scope, 'scope_why': scope_why}
        base['faces'] = []
        base['summary'] = {'claims': 0, 'anchored_rows': 0, 'drift': 0, 'broken': 0,
                           'unjudgeable': 0, 'unanchored': 0, 'historical': 0,
                           'process_record': 0}
        return base
    units, proc_lines, claims, claimed_ids = _collect_claims(root, text)
    faces = [face_anchored(claims, root),
              face_unanchored(units, claimed_ids, proc_lines),
              face_historical(units),
              face_process_record(units, proc_lines)]
    base['verdict'] = worst_state([f['state'] for f in faces])
    base['doc'] = {'path': rel_str(rel), 'state': 'OK', 'scope': scope,
                   'scope_why': scope_why, 'units': len(units),
                   'claims': len(claims)}
    base['faces'] = faces
    anchored = faces[0]['rows']
    base['summary'] = {
        'claims': len(claims),
        'anchored_rows': len(anchored),
        'drift': len([r for r in anchored if r['state'] == STATE_DRIFT]),
        'broken': len([r for r in anchored if r['state'] == STATE_BROKEN]),
        'unjudgeable': len([r for r in anchored if r['state'] == STATE_UNJUDGEABLE]),
        'unanchored': len(faces[1]['rows']),
        'historical': len(faces[2]['rows']),
        'process_record': len(faces[3]['rows']),
    }
    return base


def survey(root):
    """⚠ **射程体检**：只读扫全仓的 Markdown ⇒ ⇒ 报【每一册的认领数 ＋ 在不在射程内】。

    ⚠⚠⚥ **只报不判**（⚠ 不出退出码 · ⚠ 不判红）⇒ ⇒ 与本判据的口径一致。
    ⚠ **它回答的是**：「哪些册里长着【锚点认领得到的条数声明】」＋「它们在不在射程内」
    ⇒ ⇒ ⇒ **漏登记的一册 ⇒ ⇒ 看得见**（⚠ 「声明面清单会不会不全」的自检）

    ⚠⚠⚥ **⚠ 射程外的册【不许报判定】** —— ⚠ 那些册里的数**当时确实是真的**
      ⇒ ⇒ 报出「漂 / 破」⇒ ⇒ 那就是在造假红 ⇒ ⇒ ⇒ **只报【有几处认领】＋【在不在射程内】**
    """
    root = str(root)
    skip = ('.git', 'node_modules', '__pycache__', '.venv')
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        for fn in sorted(filenames):
            if not fn.endswith('.md'):
                continue
            path = os.path.join(dirpath, fn)
            rel = tuple(os.path.relpath(path, root).split(os.sep))
            try:
                with io.open(path, encoding='utf-8') as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            _units, _proc, claims, _ids = _collect_claims(root, text)
            if not claims:
                continue
            scope, why = scope_of(rel)
            item = {'doc': rel_str(rel), 'claims': len(claims),
                    'scope': scope, 'why': why, 'rows': None, 'states': None}
            if scope == 'IN':
                rows = face_anchored(claims, root)['rows']
                item['rows'] = len(rows)
                item['states'] = sorted(set(r['state'] for r in rows))
            out.append(item)
    return out


def text_report(result):
    """⚠ 人读的摘要（⚠ 只报读数 ⇒ ⇒ **不判红**）。"""
    prov = result.get('provenance') or {}
    lines = ['散文的条数声明体检（只读 · 只产读数 · 不判红）']
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('裁决：%s（⚠ 不可判 ≠ 没坏 · 漂 ≠ 破）' % result.get('verdict'))
    doc = result.get('doc') or {}
    lines.append('文档：%s（%s · %s 个判定单位）'
                 % (doc.get('path'), doc.get('state'), doc.get('units')))
    if doc.get('scope'):
        why = doc.get('scope_why')
        if doc.get('scope') == 'IN':
            lines.append('射程：IN —— %s' % why)
        else:
            lines.append('射程：%s —— %s（⚠ 不在射程内 ⇒ ⇒ 拒判 · ⚠ 拒判 ≠ 没坏）'
                         % (doc.get('scope'), why))
    for face in result.get('faces') or []:
        lines.append('面 %s：%s — %s'
                     % (face['face'], face['state'], face.get('detail', '')))
        for row in face.get('rows') or []:
            if face['face'] == 'anchored':
                lines.append('   · %s ⇒ %s（行 %s）'
                             % (row['desc'], row['detail'], row['lines']))
            else:
                lines.append('   · 第 %s 行：%s' % (row['line'], row['text'][:100]))
    return '\n'.join(lines)


def survey_report(rows):
    """⚠ 人读的射程体检摘要（⚠ 只报读数 ⇒ ⇒ **不判红**）。"""
    lines = ['声明面射程体检（只读 · 只产读数 · 不判红）']
    for item in rows:
        lines.append('· %s —— 认领 %s 处 · 射程 %s —— %s'
                     % (item['doc'], item['claims'], item['scope'], item['why']))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='散文的条数声明体检（只读 · 不判红）')
    parser.add_argument('--root', default=str(ROOT), help='仓根')
    parser.add_argument('--doc', default='/'.join(DEFAULT_DOC_REL), help='文档（相对仓根）')
    parser.add_argument('--survey', action='store_true',
                        help='扫全仓：报每一册的认领数与射程（只报不判）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args(argv)
    if args.survey:
        rows = survey(args.root)
        if args.json:
            print(json.dumps({'schema': 'work-agent.declared-count-survey/v1',
                              'provenance': provenance(), 'docs': rows},
                             ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print(survey_report(rows))
        return 0
    doc_rel = tuple(p for p in args.doc.split('/') if p) if args.doc else None
    result = audit(args.root, doc_rel)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(text_report(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

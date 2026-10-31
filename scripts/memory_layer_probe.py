#!/usr/bin/env python3
"""记忆层只读探针：知识摄入边界 ＋ 记忆台账跨机对照 ＋ 召回可执行性。

三个模式（对应全局方案 v2 的 W0-6 ＋ v2.4 的 §5.20）：

  --mode ingest     知识摄入边界：哪些组件在读 `~/Documents`、覆盖了哪些 `@域`、
                    其中哪些属于单位域（`unit-restricted`）与家庭域（`home-private`）。
  --mode inventory  台账跨机对照：`docs/MEMORY-INVENTORY.md` 声明的每条路径，
                    在**本机**是否存在、实测体量多少。
  --mode recall     召回可执行性：默认 env 下有没有**被证明**的真实（非 fixture）
                    召回执行 —— 读 omostation 自己写的只追加观测文件
                    `<state-root>/runtime/mos/observations.jsonl`；
                    外加**判据存不存在**与**谁负责让它非 0**。
  --mode fuel       记忆链「两端交集」对账：摄入根声明可检索的资料 ⇒
                    索引里**已索引了多少文档**。
                    ⚠ **判据在文档层，不在实体层** —— 文档被索引进去没有，
                    看的是 **`documents` 表**（还有它的 FTS 影子表）；
                    `kos_entity_docs`（实体↔文档交叉表）**在 mini 与 MBP 上
                    都是 0 行**，是个**没用上的**表，拿它当判据会把
                    「文档被索引了」误报成「没有」。
                    ⚠ **索引里有实体 ≠ 那些实体是知识** —— mini 上那 37 个实体
                    **100% 是 `bos://` 入口注册**；且 mini 的索引**连 `documents`
                    表都没有**（73 KB / 3 张表），而 MBP 的**有**
                    （223 MB，含 `documents` + `documents_fts`）——
                    **读数必须带 `measured_from`**。
                    ⚠ 同时分清**有几处索引声明**（KOS MCP / 包默认 / L4 专用）——
                    只查第一处会漏掉唯一能用的那一处，也会把「读不到」
                    误报成「没有内容」。
  --mode all        四个都跑（默认）。

**只读**：本脚本不写任何文件、不改任何配置、不触碰记忆面、不调用任何索引或服务。
**无 PyYAML 依赖**：域注册表用极简行解析器读 —— PyYAML 只装在 user site-packages，
换机器就没了，依赖它的闸门在 CI 上永远不可能阻断（本仓既有教训，见
`docs/MEMORY-INVENTORY.md` §8「静默零 ④」）。

用法：
    python3 scripts/memory_layer_probe.py --mode ingest
    python3 scripts/memory_layer_probe.py --mode inventory
    python3 scripts/memory_layer_probe.py --mode recall
    python3 scripts/memory_layer_probe.py --mode all --json
    python3 scripts/memory_layer_probe.py --mode ingest --fail-on-unit-exposure   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；2 = 仅当 `--fail-on-unit-exposure`
且检出单位域资料落在个人检索层覆盖范围内。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import socket
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ✅ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ **不可能再分叉**
#   ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
#   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.85 的唯一真源

# ⚠⚠⚥⚠▣⚠▣ **§5.113：有界外部读** ——
#   ⚠ **外部路径可能【永久挂住】**（⚠ **2026-10-27 在 MBP 实测**：
#   ⚠ **`stat()` 秒回、`open()` 永不返回** ⇒ ⇒ ⚠ **挂住比「读不到」更糟**）
#   ⇒ ⇒ ✅ **⇒ 所有可能挂住的读都关进子进程 ＋ 超时**
#   ⚠⚠⚥ **为什么不能靠信号闹钟**：⚠ **Python 的信号处理器只在解释器
#   拿回控制权时才跑** ⇒ ⇒ ⚠ **卡在 C 调用里就永远跑不到** ⇒ ⇒ ⚠ **那是假安全感**
#   ⇒ ⇒ ✅ **⇒ 唯一的硬边界是【进程边界】**（实现见 `scripts/_bounded_read.py`）
import _bounded_read as _br  # noqa: E402  —— §5.113 的唯一真源

# ⚠ **本探针自己的路径**（⚠ **§5.113 的子进程要按路径加载它**）
#   ⚠⚠⚥ **⚠ 这里不许出现任何【写死的源码路径字面量】** ⇒ ⇒ ✅ **从 `__file__` 推**
_SELF_MODULE_PATH = os.path.abspath(__file__)

# ⚠ **本探针读外部路径时的默认超时（秒）**（⚠ **可注入** ⇒ ⇒ **每台机器可各自调**）
DEFAULT_READ_TIMEOUT = 15

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「记忆链两端交集」那行** ——
    #   ⚠ **「已索引文档数」是那行的核心**（⚠ **机器相对**：mini 0 / MBP 43,270）
    'memory.fuel_documents': ('fuel', 'documents'),
    # ⚠⚠⚥ **§7「单位域条目进个人索引数」那行** ——
    #   ⚠ **键可以有多级** ⇒ ⇒ ✅ **清单型判据在探针侧先折成计数**
    'memory.unit_restricted_files': (
        'ingest', 'exposure', 'unit_restricted_files'),
    # ⚠⚠⚥⚠▣ **§5.160：暴露了几个域（清单型判据在探针侧先折成计数）** ——
    #   ⚠ **口径**：落在个人检索根覆盖下的**单位域个数**
    #   ⚠ **（嵌套子域随其父域计一次 ⇒ 取【最小覆盖集】· 与体量口径同源）**
    #   ⚠ **读不到时是 `None`（不是 0）** ⇒ ⇒ **不许折成「没有域被覆盖」**
    'memory.unit_restricted_domain_count': (
        'ingest', 'exposure', 'unit_restricted_domain_count'),
    # ⚠⚠⚥ **家庭域那一侧的同一个口径**（⚠ **§5.160 之前它只进了审计、没进声明面**）
    'memory.home_private_domain_count': (
        'ingest', 'exposure', 'home_private_domain_count'),
    # ⚠⚠⚥ **摄入根「本机存在」条数**（台账 70 条里本机存在几条）
    'memory.inventory_paths_present': ('inventory', 'summary', 'present'),
    # ⚠⚠⚥⚠▣⚠▣ **§5.87：统一召回入口的两个数** ——
    #   ⚠ **「注册数」是机器无关的**（⚠ **四个入口本来就该都注册**）
    'memory.recall_registered_entries': ('entries', 'summary', 'registered'),
    #   ⚠ **「有燃料的入口数」是机器相对的**（⚠ **mini 1 / MBP 4**）
    #   ⚠ ⇒ ⇒ **声明必须带机器身份**（推广规则第二百零七版）
    'memory.recall_fueled_entries': ('entries', 'summary', 'fueled'),
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：记忆链的【索引覆盖率】** ——
    #   ⚠ **「声明了几处索引」·「其中几处真的在」·「其中几处读得到」**
    #   ⇒ ⇒ ⚠ **这三个数之前【算了但没人核】** ⇒ ⇒ ⚠ **一处索引悄悄不在了，文档不会知道**
    #   ⇒ ⇒ ⚠ **而「已索引文档数」只反映【读得到的那一处】** ⇒ ⇒ ⚠ **它盖不住这两处缺口**
    'memory.indexes_declared': ('fuel', 'indexes_declared'),
    'memory.indexes_existing': ('fuel', 'indexes_existing'),
    'memory.indexes_readable': ('fuel', 'indexes_readable'),
    # ⚠⚠⚥⚠▣ **「不可判」的处数【必须自己声明】** ——
    #   ⚠ **否则「不可判」会被折成「不在」**（⚠ **本波第一版就折错了**）
    #   ⚠ **⇒ 它进声明层 ⇒ 「哪天那台机修好了」⇒ 自动判红 ⇒ 有人回来刷文档**
    #   ⚠ **⚠ 它与「不在」不是一回事**：⚠ **不可判 ⇒ 连「在不在」都不知道**
    'memory.indexes_unresolved': ('fuel', 'indexes_unresolved'),
    # ⚠⚠⚥ **实体↔文档交叉表的行数** ——
    #   ⚠ **实测恒为 0**（⚠ **`kos_entity_docs` 是个没用上的交叉表**）
    #   ⇒ ⇒ ⚠ **把它声明出来 ⇒ 「哪天它开始有行数」就自动过期 ⇒ 有人回来刷文档**
    #   ⚠ **⚠ 读不到时它是 None（不是 0）** ⇒ ⇒ **⇒ 那边只能声明「不可判」**
    'memory.entity_doc_links': ('fuel', 'entity_doc_links'),
}


def declared_section(payload, plan_path=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠⚥⚠⚥ **§5.85：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥⚠⚥⚠⚥ **为什么单独抽成一个函数** —— ⚠ **判据要打在
    「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
    ⇒ ⇒ ✅ **这样合同测试能直接调用它**（⚠ **不许只测文本**）。
    """
    return _dvm.declared_vs_measured(
        {'fuel': payload.get('fuel') or {},
         'ingest': payload.get('ingest') or {},
         'inventory': payload.get('inventory') or {},
         'entries': payload.get('entries') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)

from _provenance import machine_id, machine_node  # noqa: E402  —— §5.62 机器身份
from _provenance import measured_from  # noqa: E402  —— §5.62：键名只许是时间戳

# 四级分级取自本仓 docs/TASK-PROTOCOL.md §4（协议层对 unit-restricted / home-private 拒收）。
DATA_CLASSES = ('public', 'internal', 'unit-restricted', 'home-private')

# ⚠⚠⚥⚠▣⚠▣ **§5.161：域注册表路径的【唯一权威默认】** ——
#   ⚠ **域注册表在 `~/Documents/@公共/_control/` 下**（⚠ `~/Documents` 是知识库根）
#   ⚠⚠⚥ **原回落漏了 `Documents/` 这一段**（⚠ 它是 `os.path.join(home, '@公共', …)`）
#   ⚠ ⇒ ⇒ ⚠ **MBP 上（⚠ `~/.claude.json` 里【没有 cockpit】⇒ ⇒ 取不到 MCP 那一条）
#   ⚠ ⇒ ⇒ ⚠ 掉进回落 ⇒ ⇒ ⚠ 解析成 `~/@公共/_control/…` ⇒ ⇒ ⚠ **那个文件根本不存在**
#   ⚠ ⇒ ⇒ ⚠ ⇒ ⇒ `registry_found=False` ⇒ ⇒ ⚠ 域名单是 `None`（⚠ §5.160 之后）
#   ⚠ ⇒ ⇒ ⚠ ⇒ ⇒ **于是「不可判」其实是个【路径错】**（⚠ 而文件就在
#   ⚠ ⇒ ⇒ ⚠ ⇒ ⇒ `~/Documents/@公共/_control/` ⇒ ⇒ **读得到**（⚠ 实测 2041 字节 · 0.0 秒）
#   ⚠⚠⚥ **⇒ ⇒ 回落必须指向真实位置**（⚠ §5.161）
DOCUMENTS_ROOT_RELPATH = 'Documents'
DEFAULT_REGISTRY_RELPATH = os.path.join('@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
# ⚠ **权威注册表路径**（⚠ 与 `curation_candidates_probe` / `kems_pipeline_probe` 那两份
#   ⚠ **逐字相同** ⇒ ⇒ ⚠ 由合同测试钉住（⚠ 三份不许漂））
DEFAULT_ROOT = os.path.expanduser(os.path.join('~', DOCUMENTS_ROOT_RELPATH))
DEFAULT_REGISTRY = os.path.join(DEFAULT_ROOT, DEFAULT_REGISTRY_RELPATH)
# ⚠ **§5.161 之前用的那条旧回落**（⚠ **少了 `Documents/`** ⇒ ⇒ ⚠ 一般不存在
#   ⚠ ⇒ ⇒ ⚠ 留着只为【不删历史行为】⇒ ⇒ ⚠ 只能当二级回落用）
LEGACY_DEFAULT_REGISTRY = os.path.join(os.path.expanduser('~'), DEFAULT_REGISTRY_RELPATH)


def resolve_registry_path(home, mcp_envs, override=None, exists=None):
    """⚠⚠⚥⚠▣ **§5.161：域注册表路径的解析顺序**（⚠ **按优先级**）

    ⚠ ① `override`（⚠ 命令行 `--registry` ⇒ ⇒ CI hermetic）
    ⚠ ② MCP 配置 `cockpit.env.L4_DOMAIN_REGISTRY`（⚠ mini 上有 ⇒ 走这条）
    ⚠ ③ **权威回落**（⚠ `~/Documents/@公共/_control/L4-DOMAIN-REGISTRY.yaml`）
    ⚠ ④ **旧回落**（⚠ `~/@公共/_control/…` ⇒ ⇒ ⚠ §5.161 之前那条 ⇒ ⇒ ⚠ **它缺 `Documents/`**
       ⇒ ⇒ ⚠ 一般不存在 ⇒ ⇒ ⚠ 留着只为【不删历史行为】）

    ⚠⚠⚥ **为什么必须有 ③**：⚠ ② 在**没有 cockpit 登记**的机器上（⚠ **MBP**）取不到
    ⇒ ⇒ ⚠ 掉进回落 ⇒ ⇒ ⚠ **回落必须指向真实位置** ⇒ ⇒ ⚠ 否则整层变「不可判」
    ⇒ ⇒ ⚠ 而「不可判」会**盖住真实的破约**（⚠ §5.161 实测：MBP 上其实也是 **1 / 1**）

    ⚠ `exists` 可注入 ⇒ ⇒ ⚠ **hermetic**：⚠ 合同测试不用碰真机
    """
    exists = exists or os.path.exists
    if override:
        return override
    mcp = (mcp_envs or {}).get('cockpit') or {}
    if mcp.get('L4_DOMAIN_REGISTRY'):
        return mcp['L4_DOMAIN_REGISTRY']
    primary = os.path.join(home, DOCUMENTS_ROOT_RELPATH, DEFAULT_REGISTRY_RELPATH)
    if exists(primary):
        return primary
    legacy = os.path.join(home, DEFAULT_REGISTRY_RELPATH)
    if exists(legacy):
        return legacy
    return primary

# 路径反引号（台账里路径一律用反引号包裹）
BACKTICK_PATH_RE = re.compile(r'`(~[^`]+)`')
# 任意反引号片段（用于把「相对片段」接回上一个绝对路径）
BACKTICK_ANY_RE = re.compile(r'`([^`]+)`')
# 台账里的「订正/对照」段落自带路径（如整树根 ~/Documents），会把对照结果混进「台账声明」，
# 形成自指污染。台账在该段落前放一行标记，探针读到即停止收集。
PROBE_IGNORE_MARKER = 'memory-layer-probe: ignore-below'
# 体量字面量
SIZE_RE = re.compile(r'(\d[\d.,]*)\s*(B|KB|MB|GB|TB|KiB|MiB|GiB|TiB)\b')
# 单元格里的数字与单位（用于复合体量）
NUMBER_RE = re.compile(r'\d[\d.,]*')
UNIT_RE = re.compile(r'\b([KMGT]i?B|B)\b')
# 域注册表行
MANIFEST_ID_RE = re.compile(r'^-\s+id:\s*(\S+)\s*$')
MANIFEST_PATH_RE = re.compile(r'^path:\s*(\S+)\s*$')

SIZE_UNITS = {
    'B': 1, 'KB': 1024, 'MB': 1024 ** 2, 'GB': 1024 ** 3, 'TB': 1024 ** 4,
    'KiB': 1024, 'MiB': 1024 ** 2, 'GiB': 1024 ** 3, 'TiB': 1024 ** 4,
}


# --------------------------------------------------------------------------
# 域 → data_class
# --------------------------------------------------------------------------
def classify_domain(domain_id, manifest_path):
    """域 → data_class。规则显式、可审计、随输出打印。

    域清单（各域 `DOMAIN.yaml`）只有域级统一的 `default_sensitivity`，**区分不出**
    单位域与家庭域；因此判据取自域注册表的 id 前缀与路径：

      · id 以 ``work-`` 开头 或 path 含 ``@工作文档`` → ``unit-restricted``
      · id 为 ``family``      或 path 含 ``@家庭生活`` → ``home-private``
      · 其余                                             → ``internal``

    这是本脚本内的**探针规则**，不是新裁决；真正的裁决仍在上层方案
    （`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §3.1 第 6 条，待用户点头）。
    """
    path = manifest_path or ''
    if (domain_id or '').startswith('work-') or '@工作文档' in path:
        return 'unit-restricted'
    if (domain_id or '') == 'family' or '@家庭生活' in path:
        return 'home-private'
    return 'internal'


CLASSIFY_RULE_TEXT = (
    'id 以 "work-" 开头或 path 含 "@工作文档" → unit-restricted；'
    'id 为 "family" 或 path 含 "@家庭生活" → home-private；其余 → internal'
)


# --------------------------------------------------------------------------
# 体量测量（只读）
# --------------------------------------------------------------------------
def measure_path(path):
    """返回 (存在?, 文件数, 字节数)。只读；符号链接不跟随，避免重复计数。

    ⚠⚠⚥ **§5.113：⚠ 这一层【必须跑在子进程里】** ——
    ⚠ **`os.walk` 会 `readdir`** ⇒ ⇒ ⚠ **目录一挂，整轮读数全丢**
    ⇒ ⇒ ⚠ **⇒ 调用方不许直接调它**，⚠ **⇒ 要走 `measure_paths_bounded`**
    """
    if not os.path.exists(path):
        return False, 0, 0
    if os.path.isfile(path):
        try:
            return True, 1, os.path.getsize(path)
        except OSError:
            return True, 1, 0
    files = 0
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            files += 1
            try:
                total += os.lstat(os.path.join(dirpath, name)).st_size
            except OSError:
                continue
    return True, files, total


def _probe_paths_unsafe(paths):
    """**实现在这里**（⚠ **跑在子进程里**）——
    ⚠ **廉价的存在性探测**：⚠ **只 `scandir` 顶层，不递归**。

    ⚠⚠⚥⚠▣⚠▣ **⚠ 为什么要有这一步** ——
      ⚠ **体量测量是【重活】**（⚠ **mini 上 12 个域要 walk 10 秒**）
      ⇒ ⇒ ⚠ **而「目录能不能读」是【廉价】的**（⚠ **一次 `scandir` 就够**）
      ⇒ ⇒ ✅ **⇒ 先廉价探测，把「连第一层都读不到」的路径筛掉**
      ⇒ ⇒ ⚠ **筛掉了就不用做重活**（⚠ **MBP 上那一层直接 15 秒就出局**）
    """
    out = []
    for path in paths:
        try:
            if os.path.isdir(path):
                with os.scandir(path) as entries:
                    next(entries, None)      # ⚠ **只取第一项**（⚠ **够挂就行**）
                out.append(True)
            else:
                out.append(bool(os.path.exists(path)))
        except OSError:
            out.append(None)
    return out


def _measure_paths_unsafe(paths):
    """**实现在这里**（⚠ **跑在子进程里**）——
    ⚠ **逐个量** ⇒ ⇒ **返回 `[[存在?, 是目录?, 文件数, 字节数], …]`**。

    ⚠⚠⚥ **⚠ 顺序必须与调用方一致** ⇒ ⇒ **⇒ 靠下标对齐**。
    """
    out = []
    for path in paths:
        try:
            exists, files, total = measure_path(path)
            out.append([bool(exists), bool(os.path.isdir(path)),
                        files, total])
        except OSError:
            out.append([None, None, None, None])
    return out


def measure_paths_bounded(paths, timeout=None, size_timeout=None,
                          with_sizes=True):
    """**整批**体量测量关进一个子进程 ⇒ **(status, rows)**。

    ⚠⚠⚥⚠▣⚠▣ **⚠ 为什么是「整批」而不是「逐条」** ——
    ⚠ **逐条关进去 ⇒ N 条路径 × 每次超时 = N 倍等待**
    ⚠ **（实测：台账 70 条 ⇒ 70 × 15 s ≈ 17 分钟）** ⇒ ⇒ ⚠ **那比挂住还糟**
    ⇒ ⇒ ✅ **⇒ 一次超时 ⇒ 整批标「不可判」**
    ⚠ **（⚠ 而这与现状一致**：⚠ **MBP 那一层本来就是「整层不可判」**）

    ⚠⚠⚥⚠▣ **⚠ 两段式**（⚠ **这是本波最实用的一处工程**）——
      ① **廉价探测**（⚠ `scandir` 顶层）⇒ **挂住的路径在这里就出局**
      ② **只对探得通的那些做体量测量**（⚠ **重活** ⇒ ⚠ **给它更长的预算**）
    ⇒ ⇒ ⚠ **MBP：① 15 秒出局 ⇒ ② 根本不跑**
    ⇒ ⇒ ⚠ **mini：① 0.1 秒 ⇒ ② 10 秒**（⚠ **比一个 15 秒的闸安全**）

    ⚠⚠⚥⚠▣ **⚠ `with_sizes=False` ⇒ 【不许走第②段】** ——
      ⚠ **那是 `--no-sizes` 这个开关的全部意义**（⚠ **跳过重活**）
      ⇒ ⇒ ⚠ **⚠ 本波第一版把这个开关弄丢了**（⚠ **「无脑全测」**）
      ⇒ ⇒ ⚠ **⇒ 探针在 `--no-sizes` 下慢了 10 秒** ⇒ ⇒ ⚠ **合同测试当场抓住**

    ⚠ **返回的每一行是 `[存在?, 是目录?, 文件数, 字节数]`**
    ⚠ **⚠ 超时 ⇒ 返回 `None`（不是空列表）** ⇒ ⇒ ⚠ **调用方不许折成「0」**
    """
    paths = list(paths)
    # ⚠ **① 廉价探测**（⚠ **它挂 ⇒ 整批出局**）
    status_p, probed = _br.call_bounded(
        _SELF_MODULE_PATH, '_probe_paths_unsafe', [paths],
        timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status_p != _br.STATUS_OK or not isinstance(probed, list):
        return status_p, None
    rows = {}
    if not with_sizes:
        # ⚠⚠⚥ **⚠ 存在性已经够了**（⚠ **体量是重活** ⇒ ⇒ **不许做**）
        out = []
        for ok in probed:
            if ok is True:
                out.append([True, True, None, None])
            elif ok is False:
                out.append([False, False, None, None])
            else:
                # ⚠⚠⚥ **⚠ 探不出来 ⇒ 「不可判」，不许说成「不在」**（⚠ §5.60）
                out.append([None, None, None, None])
        return _br.STATUS_OK, out
    # ⚠ **② 只量探得通的那些**（⚠ **探不出来的 ⇒ 记「不可判」，不是「不在」**）
    readable = [p for p, ok in zip(paths, probed) if ok is True]
    status_m, measured = _br.call_bounded(
        _SELF_MODULE_PATH, '_measure_paths_unsafe', [readable],
        timeout=size_timeout or max(DEFAULT_READ_TIMEOUT,
                                    (timeout or DEFAULT_READ_TIMEOUT) * 3))
    rows = {}
    if status_m == _br.STATUS_OK and isinstance(measured, list):
        for path, item in zip(readable, measured):
            rows[path] = item
    out = []
    for path, ok in zip(paths, probed):
        if ok is True:
            item = rows.get(path)
            out.append(item if item else [None, None, None, None])
        elif ok is False:
            out.append([False, False, 0, 0])
        else:
            # ⚠⚠⚥ **⚠ 探不出来 ⇒ 「不可判」，不许说成「不在」**（⚠ §5.60）
            out.append([None, None, None, None])
    return _br.STATUS_OK, out


def human_bytes(num):
    if num is None:
        return '—'
    step = float(num)
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB'):
        if step < 1024 or unit == 'TiB':
            if unit == 'B':
                return '%d B' % int(step)
            return '%.1f %s' % (step, unit)
        step /= 1024
    return '%d B' % num


def parse_size_literal(text):
    """'8.8 GB' → 字节数；'—' / 解析不出 → None。"""
    if not text:
        return None
    m = SIZE_RE.search(text)
    if not m:
        return None
    try:
        value = float(m.group(1).replace(',', ''))
    except ValueError:
        return None
    unit = m.group(2)
    return int(value * SIZE_UNITS.get(unit, 1))


# --------------------------------------------------------------------------
# 域注册表（极简行解析，不依赖 PyYAML）
# --------------------------------------------------------------------------
def parse_domain_registry(text):
    """从 L4-DOMAIN-REGISTRY.yaml 抽出 manifests 的 (id, path) 对。

    只读 `manifests:` 块内的 `- id:` / `path:` 两类行；其余内容（含注释）忽略。
    故意**不**做通用 YAML 解析：解析器差异会让「静默零」变成「静默错」。
    """
    entries = []
    in_manifests = False
    current = None
    for raw in text.split('\n'):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        if not in_manifests:
            if raw.rstrip() == 'manifests:':
                in_manifests = True
            continue
        # manifests 块结束：出现无缩进的非列表行
        if raw[:1] not in (' ', '\t') and not raw.lstrip().startswith('-'):
            break
        stripped = raw.strip()
        m = MANIFEST_ID_RE.match(stripped)
        if m:
            current = {'id': m.group(1), 'path': None}
            entries.append(current)
            continue
        m = MANIFEST_PATH_RE.match(stripped)
        if m and current is not None:
            current['path'] = m.group(1)
    return entries


def resolve_domain_dir(registry_path, manifest_path):
    """manifest 的 path 相对**注册表文件所在目录**解析；去掉末级 DOMAIN.yaml。"""
    if not manifest_path:
        return None
    base = os.path.dirname(os.path.abspath(registry_path))
    resolved = os.path.normpath(os.path.join(base, manifest_path))
    if os.path.basename(resolved) == 'DOMAIN.yaml':
        resolved = os.path.dirname(resolved)
    return resolved


# --------------------------------------------------------------------------
# 摄入根解析
# --------------------------------------------------------------------------
def read_claude_mcp_env(claude_json_path, timeout=None):
    """读 ~/.claude.json 的 mcpServers.<name>.env。读不到就返回 {}（不报错）。

    ⚠⚠⚥ **§5.113：这一读也是有界的** —— ⚠ **`~/.claude.json` 也可能挂住**
    ⇒ ⇒ **挂住 ⇒ 当作「读不到」**（⚠ **不许让它挂掉整个探针**）。
    """
    if not claude_json_path:
        return {}
    status, text = _br.read_text_bounded(
        claude_json_path, timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status != _br.STATUS_OK or text is None:
        return {}
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    servers = data.get('mcpServers') or {}
    envs = {}
    for name, spec in servers.items():
        if isinstance(spec, dict) and isinstance(spec.get('env'), dict):
            envs[name] = dict(spec['env'])
    return envs


def resolve_ingest_roots(mcp_envs, environ):
    """解析「谁在读 ~/Documents」。每个根都带来源说明，便于审计。

    `KOS_HOME` 是**索引 home**（不是摄入根），单列，避免与摄入根混为一谈。
    """
    roots = []

    kos_l4 = environ.get('KOS_L4_ROOT')
    if kos_l4:
        kos_source = 'env:KOS_L4_ROOT'
    else:
        kos_l4 = os.path.join(os.path.expanduser('~'), 'Documents')
        kos_source = 'KOS 包默认值 Path.home()/"Documents"（未设 KOS_L4_ROOT）'
    roots.append({
        'id': 'kos.l4_root',
        'consumer': 'KOS 索引',
        'root': os.path.abspath(os.path.expanduser(kos_l4)),
        'source': kos_source,
    })

    cockpit_env = mcp_envs.get('cockpit') or {}
    cockpit_root = cockpit_env.get('L4_DOCUMENTS_ROOT')
    if cockpit_root:
        roots.append({
            'id': 'cockpit.l4_documents_root',
            'consumer': 'cockpit MCP',
            'root': os.path.abspath(os.path.expanduser(cockpit_root)),
            'source': '~/.claude.json → mcpServers.cockpit.env.L4_DOCUMENTS_ROOT',
        })

    kos_home = (mcp_envs.get('kos') or {}).get('KOS_HOME')
    index_homes = []
    if kos_home:
        index_homes.append({
            'id': 'kos.home',
            'consumer': 'KOS MCP',
            'path': os.path.abspath(os.path.expanduser(kos_home)),
            'source': '~/.claude.json → mcpServers.kos.env.KOS_HOME',
        })
    return roots, index_homes


def is_under(root, path):
    """path 是否位于 root 之下（按路径分量比较，不做字符串前缀的误判）。"""
    if not root or not path:
        return False
    try:
        root_abs = os.path.abspath(root)
        path_abs = os.path.abspath(path)
        return os.path.commonpath([root_abs, path_abs]) == root_abs
    except ValueError:
        return False


def dedupe_nested(domains):
    """把被父域包含的子域剔出来，避免体量重复计数。

    域注册表里 `work-docs`（`@工作文档`）**包含** `work-weijian` / `work-guozhuan` /
    `work-liyongke` / `work-contracts` 四个子域。直接相加会把单位域暴露体量算大一倍
    （19 GiB 的父域 + 19 GiB 的子域 = 38 GiB），这是**聚合口径错误**，不是事实。

    返回 (计入总量的域, 被判定为嵌套的域)。按路径长度升序处理，父域必然先于子域。
    """
    kept = []
    nested = []
    for domain in sorted(domains, key=lambda d: (len(d.get('dir') or ''), d.get('id') or '')):
        parent_kept = False
        for candidate in kept:
            if candidate.get('dir') and domain.get('dir') \
                    and is_under(candidate['dir'], domain['dir']):
                parent_kept = True
                break
        if parent_kept:
            nested.append(domain)
        else:
            kept.append(domain)
    return kept, nested


# --------------------------------------------------------------------------
# ingest 模式
# --------------------------------------------------------------------------
def build_ingest_report(registry_path, mcp_envs, environ, with_sizes=True,
                         timeout=None):
    """产出摄入边界报告。"""
    report = {
        'registry': registry_path,
        'registry_found': False,
        'roots': [],
        'index_homes': [],
        'domains': [],
        'classification_rule': CLASSIFY_RULE_TEXT,
        'data_class_taxonomy': 'docs/TASK-PROTOCOL.md §4（public/internal/unit-restricted/home-private）',
    }

    roots, index_homes = resolve_ingest_roots(mcp_envs, environ)
    report['roots'] = roots
    report['index_homes'] = index_homes

    domains = []
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：注册表与体量【都是有界的读】** ——
    #   ⚠ **注册表在 `~/Documents/@公共/_control/` 下** ⇒ ⇒ ⚠ **MBP 上它会挂**
    #   ⇒ ⇒ ⚠ **⇒ 读它必须有界**（⚠ 否则 `--mode all` 整轮都出不来）
    text, status = ('', _br.STATUS_MISSING)
    if registry_path:
        text, status = _read_text_file(registry_path, timeout=timeout)
    report['registry_found'] = (status == _br.STATUS_OK)
    if report['registry_found']:
        entries = parse_domain_registry(text or '')
        rows = []
        for entry in entries:
            domain_dir = resolve_domain_dir(registry_path, entry['path'])
            data_class = classify_domain(entry['id'], entry['path'])
            row = {
                'id': entry['id'],
                'manifest_path': entry['path'],
                'dir': domain_dir,
                'data_class': data_class,
                'exists': None,
                'covered_by': [],
                'files': None,
                'bytes': None,
            }
            for root in roots:
                if domain_dir and is_under(root['root'], domain_dir):
                    row['covered_by'].append(root['id'])
            rows.append(row)
        # ⚠⚠⚥ **⚠ 存在性与体量【整批】测**（⚠ 逐条测 ⇒ 9 个域 × 超时 = 9 倍等待）
        status_m, measured = measure_paths_bounded(
            [r['dir'] for r in rows], timeout=timeout, with_sizes=with_sizes)
        if status_m == _br.STATUS_OK and measured:
            for row, item in zip(rows, measured):
                row['exists'] = bool(item[1]) if len(item) > 1 else None
                if with_sizes and len(item) > 3:
                    row['files'] = item[2]
                    row['bytes'] = item[3]
        domains = rows
    report['domains'] = domains

    unit_rows = [d for d in domains if d['data_class'] == 'unit-restricted' and d['covered_by']]
    home_rows = [d for d in domains if d['data_class'] == 'home-private' and d['covered_by']]
    unit_kept, unit_nested = dedupe_nested(unit_rows)
    home_kept, home_nested = dedupe_nested(home_rows)
    for domain in unit_nested + home_nested:
        domain['nested_in'] = True
    for domain in unit_kept + home_kept:
        domain.setdefault('nested_in', False)
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：⚠⚠⚥ 读不到时，计数必须是 `None`，不许是 0** ——
    #   ⚠ **注册表读不到 ⇒ 一个域都没列出来** ⇒ ⇒ ⚠ **朴素的算法会算出 0**
    #   ⇒ ⇒ ⚠⚠⚥ **「0 个单位域文件进了个人索引」是一句【假话】**
    #   ⇒ ⇒ ⚠ **真相是「这一层不可判」** ⇒ ⇒ ⚠ **0 会被读成「一个都没有」**
    #   ⇒ ⇒ ✅ **⇒ 读不到 ⇒ `None`**（⚠ **§5.60**）
    readable = report['registry_found']
    # ⚠⚠⚥⚠▣⚠▣ **§5.160：读不到时，【域列表】也不许是 `[]`** ——
    #   ⚠ **§5.113 只把「计数」改成了 `None`** ⇒ ⇒ ⚠ **列表还留在 `[]`**
    #   ⇒ ⇒ ⚠⚠⚥ **于是「一个域都没被覆盖」被读成了一句【真话】**
    #   ⇒ ⇒ ⚠ **而真相是「这一层不可判」** ⇒ ⇒ ⚠ **`[]` 与 `None` 不是一回事**
    #   ⇒ ⇒ ✅ **⇒ 读不到 ⇒ 列表也是 `None`**
    unit_ids = [d['id'] for d in unit_kept] if readable else None
    unit_nested_ids = [d['id'] for d in unit_nested] if readable else None
    home_ids = [d['id'] for d in home_kept] if readable else None
    home_nested_ids = [d['id'] for d in home_nested] if readable else None
    report['exposure'] = {
        'unit_restricted_domains': unit_ids,
        'unit_restricted_nested_domains': unit_nested_ids,
        # ⚠⚠⚥ **暴露了几个域（§5.160 声明面用这个数）** ——
        #   ⚠ **口径**：落在个人检索根覆盖下的**单位域个数**
        #   ⚠ **（嵌套子域随其父域计一次 ⇒ 取【最小覆盖集】· 与体量口径同源）**
        #   ⚠ **读不到时是 `None`（不是 0）** ⇒ ⇒ **不许折成「没有域被覆盖」**
        'unit_restricted_domain_count': (len(unit_kept) if readable else None),
        'unit_restricted_files': (sum(d['files'] or 0 for d in unit_kept)
                                  if readable else None),
        'unit_restricted_bytes': (sum(d['bytes'] or 0 for d in unit_kept)
                                  if readable else None),
        'home_private_domains': home_ids,
        'home_private_nested_domains': home_nested_ids,
        # ⚠⚠⚥ **家庭域那一侧的同一个口径**（⚠ **§5.160 之前它只有计数、没有名单口径**）
        'home_private_domain_count': (len(home_kept) if readable else None),
        'home_private_files': (sum(d['files'] or 0 for d in home_kept)
                               if readable else None),
        'home_private_bytes': (sum(d['bytes'] or 0 for d in home_kept)
                               if readable else None),
        # ⚠ **层状态**（⚠ **「不可判」不许被折成「0」**）
        'layer_state': 'READ' if readable else 'UNREADABLE',
    }
    # ⚠⚠⚥ **⚠ 暴露判定也不许在读不到时给「否」** ——
    #   ⚠ **「没有暴露」与「不知道有没有暴露」是两句话**
    report['unit_exposed'] = (bool(unit_kept) if readable else None)
    return report


# --------------------------------------------------------------------------
# inventory 模式：台账跨机对照
# --------------------------------------------------------------------------
RANGE_SIZE_RE = re.compile(
    r'(\d[\d.,]*)\s*[–—~-]\s*(\d[\d.,]*)\s*([KMGT]i?B|B)\b')


def parse_compound_sizes(text):
    """从体量单元格里取出**有序**的 (值, 单位) 列表。

    支持四种真实写法：
      '8.8 GB'             → [(8.8, 'GB')]
      '8.1 GB · 222 MB'    → [(8.1, 'GB'), (222, 'MB')]
      '1.9 + 1.1 + 0.2 GB' → [(1.9,'GB'), (1.1,'GB'), (0.2,'GB')]  （末尾单位适用于全部）
      '20–28 KB'           → [(28,'KB')]                            （区间取上界，更保守）
    """
    if not text:
        return []
    pairs = []
    # 先摘掉区间写法（'20–28 KB' 是一个测量值，不是两个值）
    residual = []
    cursor = 0
    for match in RANGE_SIZE_RE.finditer(text):
        residual.append(text[cursor:match.start()])
        try:
            low = float(match.group(1).replace(',', ''))
            high = float(match.group(2).replace(',', ''))
        except ValueError:
            low = high = 0.0
        pairs.append((max(low, high), match.group(3)))
        cursor = match.end()
    residual.append(text[cursor:])
    rest = ''.join(residual)

    numbers = []
    for m in NUMBER_RE.finditer(rest):
        try:
            numbers.append((float(m.group(0).replace(',', '')), m.start()))
        except ValueError:
            continue
    if not numbers:
        return pairs
    units = [(m.group(1), m.start()) for m in UNIT_RE.finditer(rest)]
    if len(units) == len(numbers):
        parsed = [(numbers[i][0], units[i][0]) for i in range(len(numbers))]
    elif len(units) == 1:
        parsed = [(value, units[0][0]) for value, _pos in numbers]
    elif units:
        parsed = []
        for value, pos in numbers:
            unit = None
            for uname, upos in units:
                if upos >= pos:
                    unit = uname
                    break
            if unit is None:
                unit = units[-1][0]
            parsed.append((value, unit))
    else:
        parsed = [(value, None) for value, _pos in numbers]
    return pairs + parsed


def sizes_to_bytes(sizes):
    """有序 (值, 单位) → 字节列表；单位缺失时跳过。"""
    out = []
    for value, unit in sizes or []:
        factor = SIZE_UNITS.get(unit)
        if factor is None:
            continue
        out.append(int(value * factor))
    return out


def _cell_path_tokens(cell):
    """从单元格取出路径 token（出现顺序）。

    台账里的路径写法有三种前缀，分别处理：

    · ``~/...``        —— 绝对家目录路径，直接收
    · ``.codex/...``  —— **省略了 ``~/`` 的家目录简写**（台账里成片出现，
      §5 还专门订正过同一处混淆），展开成 ``~/.codex/...``
    · ``archived_sessions`` / ``vectors/entities.lance`` —— 相对片段，
      按「上一个 token 的**父目录**」补全（台账里成对出现的写法）

    含 `://` 的（如 `bos://memory/mos/*`）不是文件路径，跳过。
    """
    tokens = []
    for fragment in re.split(r'[·+]', cell):
        for token in BACKTICK_ANY_RE.findall(fragment):
            if '://' in token:
                continue
            if token.startswith('~'):
                tokens.append(token)
            elif token.startswith('.'):
                # 省略 ~/ 的家目录简写：`.codex/...` → `~/.codex/...`
                suffix = token[2:] if token.startswith('./') else token
                tokens.append('~/' + suffix)
            elif tokens and tokens[-1].startswith('~'):
                # 相对片段：接在上一个路径的父目录下
                parent = os.path.dirname(tokens[-1])
                tokens.append(os.path.join(parent, token))
    return tokens


def parse_ledger(ledger_text):
    """从台账 markdown 里抽出 (路径, 声明体量) 对。

    台账的体量写在表格单元格里，形状随章节不同（§1 是第 3 列、§2 是第 2 列），
    因此统一用「路径单元之后的**第一个**含体量的单元」作为声明值；
    该单元里若有多个体量（`8.1 GB · 222 MB`），按**出现顺序**与同格的多个路径一一对应，
    对应不上时判为「歧义」而不是猜。
    """
    rows = []
    seen = set()
    stopped_at_marker = None
    for line in ledger_text.split('\n'):
        if PROBE_IGNORE_MARKER in line:
            stopped_at_marker = line.strip()
            break
        is_row = line.lstrip().startswith('|')
        if is_row:
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
        else:
            cells = [line]

        for index, cell in enumerate(cells):
            tokens = _cell_path_tokens(cell)
            if not tokens:
                continue
            declared = None
            if is_row:
                for follower in cells[index + 1:]:
                    sizes = sizes_to_bytes(parse_compound_sizes(follower))
                    if sizes:
                        declared = sizes
                        break
                    if follower in ('—', '-', ''):
                        declared = []
                        break
            if declared is None:
                per_path = [None] * len(tokens)
            elif len(declared) == len(tokens):
                per_path = list(declared)
            elif len(declared) == 1:
                per_path = [declared[0]] * len(tokens)
            else:
                per_path = [None] * len(tokens)

            for token, value in zip(tokens, per_path):
                if token in seen:
                    continue
                seen.add(token)
                rows.append({'path': token, 'declared_bytes': value})
    return rows, stopped_at_marker


def normalise_ledger_path(path):
    """归一化台账路径，返回可解析的绝对路径列表（0 / 1 / 多个）。

    · 含 `…` / `<` / `>` 的是占位写法，无法解析 → []
    · 含 `*` 的按 glob 展开 → 可能 0 条或多条
    """
    if any(token in path for token in ('…', '<', '>')):
        return []
    cleaned = path.rstrip('/')
    if not cleaned.startswith('~'):
        return []
    if '*' in cleaned:
        pattern = os.path.expanduser(cleaned)
        return sorted(os.path.abspath(p) for p in glob.glob(pattern))
    return [os.path.abspath(os.path.expanduser(cleaned))]


def build_inventory_report(ledger_path, with_sizes=True, timeout=None):
    """产出台账跨机对照报告。

    统计口径：**按台账声明的路径**（组）算，而不是按 glob 展开后的条目算 ——
    否则 `~/.qwen/*` 命中 20 个条目会把「命中率」算虚高，掩盖「台账描述的不是本机」这个事实。
    """
    report = {
        'ledger': ledger_path,
        # ⚠⚠⚥ **§5.113：这一读也是有界的**（⚠ **`stat()` 也会挂**）
        'ledger_found': bool(ledger_path
                             and _bounded_exists(ledger_path, 'file',
                                                 timeout=timeout) is True),
        'groups': [],
        'host': {
            'hostname': socket.gethostname(),
            # ⚠⚠⚠ **不要用 `platform.platform()`**（§5.61 实测）——
            #   **同一台机器、同一份数据**，不同解释器给出**不同字符串**：
            #     `/usr/bin/python3`（3.9.6）→ `'macOS-27.0-arm64-arm-64bit'`
            #     `python3`（3.15）        → `'macOS-27.0-arm64-arm-64bit-Mach-O'`
            #   ⇒ **它是 CPython 的行为变更，不是机器不同**
            #   ⇒ 用它当「这是哪台机器」的标识 ⇒ **同一台机器被认成两台**
            #   ⇒ 而跨机对账（§5.57）要靠**稳定键**配对 ⇒ **配对键会漂**
            #   ⇒ ⇒ **改用跨解释器稳定的字段组合**：
            #     `system`（Darwin）+ `release`（内核版本）+ `machine`（arm64）
            #     —— 三个都来自 `uname()`，**3.9 与 3.15 完全一致**。
            'platform': '%s-%s-%s' % (platform.system(), platform.release(),
                                      platform.machine()),
            # ⚠⚠⚠ **§5.62 订正：`platform` 不是机器身份** ——
            #   实测 mini 与 MBP 上它**逐字相同**（两边都是 `Darwin-27.0.0-arm64`）
            #   ⇒ 拿它跨机配对 ⇒ **两台不同的机器被认成一台** ⇒ 造出假差异。
            #   ⇒ ⇒ **机器身份必须含机器区分位**（`uname().node` = hostname：
            #      实测 mini=`Mac-mini` / MBP=`mbp`，**跨解释器逐字稳定**）。
            'machine_id': machine_id(),
            'node': machine_node(),
            'machine': platform.machine(),
            'system': platform.system(),
            'release': platform.release(),
            # ⚠ **原值也留着**（可审计）—— 但**不许拿它做配对键**
            'platform_raw': platform.platform(),
        },
    }
    if not report['ledger_found']:
        # ⚠⚠⚥⚠▣ **§5.113：台账读不到 ⇒ 计数不许变成 0**（⚠ 那是假绿）
        report['summary'] = {
            'paths_total': 0, 'resolvable': 0, 'present': None, 'partial': 0,
            'missing': 0, 'unresolvable': 0, 'present_ratio': None,
            'layer_state': 'UNREADABLE',
        }
        return report

    # ⚠⚠⚥⚠▣⚠▣ **§5.113：台账本身也是有界的读**（⚠ **它在仓里，风险低，但不许有例外**）
    text, status = _read_text_file(ledger_path, timeout=timeout)
    if status != _br.STATUS_OK:
        report['ledger_found'] = False
        report['summary'] = {
            'paths_total': 0, 'resolvable': 0, 'present': None, 'partial': 0,
            'missing': 0, 'unresolvable': 0, 'present_ratio': None,
            'layer_state': 'UNREADABLE',
        }
        return report
    report['ledger_found'] = True

    groups = []
    parsed_rows, stopped_at_marker = parse_ledger(text)
    report['stopped_at_marker'] = stopped_at_marker
    seen_resolved = {}
    for entry in parsed_rows:
        path = entry['path']
        resolved_list = normalise_ledger_path(path)
        # 同一实体可能被台账用不同写法重复声明（`~/.claude-mem` 与 `~/.claude-mem/`），
        # 按解析后的绝对路径去重，否则体量会被重复计入。
        key = tuple(resolved_list) if resolved_list else ('\x00unresolvable:%s' % path,)
        if key in seen_resolved:
            continue
        seen_resolved[key] = True
        group = {
            'path': path,
            'declared_bytes': entry['declared_bytes'],
            'resolved': resolved_list,
            'present_count': 0,
            'missing_count': 0,
            'files': None,
            'bytes': None,
            'status': 'unresolvable',
        }
        groups.append(group)

    # ⚠⚠⚥⚠▣⚠▣ **§5.113：存在性与体量【整批】测** ——
    #   ⚠ **`~/Documents` 下的路径一挂，`os.walk` 就永不返回**
    #   ⇒ ⇒ ⚠ **⚠ 逐条测 ⇒ 70 条 × 每次超时 = 17 分钟** ⇒ ⇒ ⚠ **那比挂住还糟**
    #   ⇒ ⇒ ✅ **⇒ 一次超时 ⇒ 整层标「不可判」**（⚠ **与现状一致**：MBP 本就不可判）
    all_resolved = []
    for group in groups:
        for resolved in group['resolved']:
            all_resolved.append(resolved)
    status_m, measured = measure_paths_bounded(all_resolved, timeout=timeout,
                                               with_sizes=with_sizes)
    measured_by_path = {}
    if status_m == _br.STATUS_OK and measured:
        for path, item in zip(all_resolved, measured):
            measured_by_path[path] = item

    for group in groups:
        resolved_list = group['resolved']
        if resolved_list:
            total_files = 0
            total_bytes = 0
            unreadable = 0
            for resolved in resolved_list:
                item = measured_by_path.get(resolved)
                if item is None or not item or item[0] is None:
                    # ⚠⚠⚥ **⚠ 读不到 ⇒ 不许算成「不在」**（⚠ §5.60）
                    unreadable += 1
                    continue
                if item[0]:
                    group['present_count'] += 1
                    if with_sizes:
                        total_files += item[2] or 0
                        total_bytes += item[3] or 0
                else:
                    group['missing_count'] += 1
            group['files'] = total_files if with_sizes else None
            group['bytes'] = total_bytes if with_sizes else None
            if group['present_count'] == 0 and group['missing_count'] == 0:
                # ⚠⚠⚥ **整组读不到 ⇒ 状态不许说成「missing」**（⚠ §5.60）
                group['status'] = 'unreadable'
            elif unreadable:
                # ⚠⚠⚥ **有一部分读不到 ⇒ 它既不是「全在」也不是「缺」**
                group['status'] = 'partial'
                group['unreadable_count'] = unreadable
            elif group['present_count'] == 0:
                group['status'] = 'missing'
            elif group['missing_count'] == 0:
                group['status'] = 'present'
            else:
                group['status'] = 'partial'
    report['groups'] = groups

    # ⚠⚠⚥⚠▣⚠▣ **§5.113：整层读不到 ⇒ 计数不许变成 0** ——
    #   ⚠ **`present = 0` 会被读成「一条路径都不在」**（⚠ §5.60）
    #   ⇒ ⇒ **⚠ 那是假绿** ⇒ ⇒ ✅ **⇒ 读不到就是 `None`**
    unreadable_groups = [g for g in groups if g['status'] == 'unreadable']
    resolvable = [g for g in groups
                  if g['status'] not in ('unresolvable', 'unreadable')]
    present = [g for g in resolvable if g['status'] == 'present']
    partial = [g for g in resolvable if g['status'] == 'partial']
    missing = [g for g in resolvable if g['status'] == 'missing']
    declared_total = sum(g['declared_bytes'] or 0 for g in resolvable)
    measured_total = sum(g['bytes'] or 0 for g in present + partial)
    layer_unreadable = bool(unreadable_groups) and not resolvable
    report['summary'] = {
        'paths_total': len(groups),
        'resolvable': len(resolvable),
        'present': None if layer_unreadable else len(present),
        'partial': len(partial),
        'missing': len(missing),
        'unresolvable': len(groups) - len(resolvable),
        'unreadable': len(unreadable_groups),
        'present_ratio': (None if layer_unreadable
                          else ((len(present) / len(resolvable))
                                if resolvable else None)),
        'declared_bytes_total': declared_total,
        'measured_bytes_total': measured_total,
        'volume_ratio': (measured_total / declared_total) if declared_total else None,
        'declared_paths_with_volume': sum(1 for g in resolvable if g['declared_bytes']),
        'sizes_computed': bool(with_sizes),
        # ⚠ **层状态**（⚠ **「读不到」不许被折成「0 条」**）
        'layer_state': 'UNREADABLE' if layer_unreadable else 'READ',
    }
    report['groups'] = sorted(groups, key=lambda g: (
        g['status'] not in ('missing',), g['status'] == 'partial', g['path']))
    return report


# --------------------------------------------------------------------------
# 输出
# --------------------------------------------------------------------------
def print_ingest(report):
    print('=' * 78)
    print('知识摄入边界（只读探针）')
    print('=' * 78)
    print('规则：%s' % report['classification_rule'])
    print('分级来源：%s' % report['data_class_taxonomy'])
    print()
    print('— 摄入根（谁在读 ~/Documents）—')
    for root in report['roots']:
        exists = os.path.isdir(root['root'])
        print('  [%s] %-28s %s' % ('有' if exists else '无', root['id'], root['root']))
        print('        消费者=%s ｜ 来源=%s' % (root['consumer'], root['source']))
    if report['index_homes']:
        print('— 索引 home（不是摄入根，单列避免混淆）—')
        for home in report['index_homes']:
            exists = os.path.isdir(home['path'])
            print('  [%s] %-28s %s' % ('有' if exists else '无', home['id'], home['path']))
    print()
    if not report['registry_found']:
        print('! 未找到域注册表：%s' % report['registry'])
        return
    print('— 域覆盖情况 —')
    print('  %-18s %-16s %-8s %-12s %-6s %s' % (
        '域 id', 'data_class', '存在', '体量', '嵌套', '被哪些根覆盖'))
    for row in report['domains']:
        size = human_bytes(row['bytes']) if row['bytes'] is not None else '—'
        covered = ','.join(row['covered_by']) if row['covered_by'] else '—'
        # ⚠⚠⚥ **§5.113：「读不到」不许打印成「否」** ——
        #   ⚠ **`exists=None` 是【不可判】**，⚠ **不是「不在」**（⚠ §5.60）
        exists_text = ('不可判' if row.get('exists') is None
                       else ('是' if row['exists'] else '否'))
        print('  %-18s %-16s %-8s %-12s %-6s %s' % (
            row['id'], row['data_class'],
            exists_text, size,
            '是' if row.get('nested_in') else '否', covered))
    print()
    exposure = report['exposure']
    print('— 暴露汇总（嵌套子域已去重，避免重复计数）—')
    if exposure.get('layer_state') != 'READ':
        # ⚠⚠⚥⚠▣ **这一层读不到 ⇒ 不许报「0 个域」** ——
        #   ⚠ **「一个域都没落进来」与「不知道有没有落进来」是两句话**（⚠ §5.60）
        print('  ⚠⚠ **本层不可判**（⚠ 注册表读不到 ⇒ 域一个都没列出来）'
              ' ⇒ ⇒ **「0 个域」是假的** ⇒ ⇒ **单位域暴露与否【不可判】**')
        return
    print('  单位域（unit-restricted）落在覆盖范围内：%d 个域 ｜ %s ｜ %s 文件' % (
        len(exposure['unit_restricted_domains']),
        human_bytes(exposure['unit_restricted_bytes']),
        exposure['unit_restricted_files']))
    print('    计入：%s' % (', '.join(exposure['unit_restricted_domains']) or '—'))
    if exposure['unit_restricted_nested_domains']:
        print('    嵌套在父域内（已计入父域，不重复计）：%s' % (
            ', '.join(exposure['unit_restricted_nested_domains'])))
    print('  家庭域（home-private）落在覆盖范围内：%d 个域 ｜ %s ｜ %s 文件' % (
        len(exposure['home_private_domains']),
        human_bytes(exposure['home_private_bytes']),
        exposure['home_private_files']))
    print('    计入：%s' % (', '.join(exposure['home_private_domains']) or '—'))


def print_inventory(report):
    print('=' * 78)
    print('记忆台账跨机对照（只读探针）')
    print('=' * 78)
    host = report['host']
    print('本机：%s ｜ %s ｜ %s' % (host['hostname'], host['machine'], host['platform']))
    print('台账：%s' % report['ledger'])
    if report.get('stopped_at_marker'):
        print('已按标记停止收集：%s（该标记之后的内容不计入「台账声明」）' % (
            report['stopped_at_marker'],))
    print()
    if not report['ledger_found']:
        print('! 未找到台账文件')
        return
    print('  %-56s %-12s %-12s %s' % ('台账路径', '声明体量', '本机实测', '状态'))
    for group in report['groups']:
        declared = human_bytes(group['declared_bytes']) if group['declared_bytes'] is not None else '—'
        if group['status'] == 'present':
            measured = human_bytes(group['bytes'])
        elif group['status'] == 'unresolvable':
            measured = '（含占位符）'
        else:
            measured = '不存在'
        status = group['status']
        if group['status'] == 'partial':
            status = 'partial %d/%d' % (group['present_count'],
                                         group['present_count'] + group['missing_count'])
        print('  %-56s %-12s %-12s %s' % (
            group['path'][:56], declared, measured, status))
    summary = report['summary']
    print()
    print('— 汇总（按台账声明的路径计，非 glob 展开条目）—')
    print('  台账路径 %d 条 ｜ 可解析 %d 条 ｜ 本机存在 %d 条 ｜ 部分存在 %d 条 ｜ 本机缺失 %d 条 ｜ 无法解析 %d 条' % (
        summary['paths_total'], summary['resolvable'], summary['present'],
        summary['partial'], summary['missing'], summary['unresolvable']))
    if summary['resolvable'] and summary['present_ratio'] is not None:
        print('  本机完整命中率：%.0f%%' % (summary['present_ratio'] * 100))
    if summary['declared_bytes_total'] and summary.get('sizes_computed'):
        print('  声明体量合计：%s ｜ 本机实测合计：%s ｜ 体积比：%.1f%%（声明侧有体量的路径 %d 条）' % (
            human_bytes(summary['declared_bytes_total']),
            human_bytes(summary['measured_bytes_total']),
            summary['volume_ratio'] * 100,
            summary['declared_paths_with_volume']))
        print('  注：声明侧**只统计有可解析声明体量的路径**，实测侧是全量 —— '
              '故本比值在「实测远小于声明」时是**差距的上界**，在「实测大于声明」时不可直接解读。')
        if summary['volume_ratio'] is not None and summary['volume_ratio'] < 0.5:
            print('  ⇒ 判定：**本台账描述的不是本机**。按条数命中率可能过半，'
                  '但按体量算实测远小于声明 ——')
            print('     台账未标注采样主机，直接当「本机现状」读会得出错误结论。')
    elif summary['declared_bytes_total']:
        print('  声明体量合计：%s ｜ 本机实测合计：（--no-sizes 未统计）' % (
            human_bytes(summary['declared_bytes_total']),))
    if summary['present_ratio'] is not None and summary['present_ratio'] < 0.5:
        print('  ⇒ 判定：**本台账描述的不是本机**（按条数命中率过半以下）。')


# --------------------------------------------------------------------------
# 记忆召回「默认可执行性」：默认 env 下有没有**被证明**的真实执行
# --------------------------------------------------------------------------
#
# 判据（**量的口径与数的来源写在同一句话里**）：
# **分子**＝观测文件里 `data_mode ∈ {live, mixed}` 且 `default_env is True`
# 的记录条数 —— 也就是「**默认 env 下被证明跑过真实（非 fixture）召回**」的次数；
# **分母**＝观测文件的记录总条数。
#
# 数据来源是 omostation 自己写的**只追加观测文件**
# `<state-root>/runtime/mos/observations.jsonl`
# （`mos.observations.record_real_execution` —— **只在真实执行被证明时才写**，
#  `data_mode == "fixture"` 一条都不写）。
# ⇒ **文件不存在 = 一次都没发生过**（**不是**「读不到」—— 这是本段的关键分辨）。
#
# ⚠ **它证明的是「有没有发生过」，不是「每次调用都是 live」的比例** ——
# 观测文件按 `MOS_SEAM_MIN_INTERVAL`（默认 300 秒）限流，
# **per-call 比例它给不出来**。§7 的「默认 recall 返回 live 的比例」
# 仍然需要一个它之外的计数器（**当前没有**）。

DEFAULT_SEAM_RELPATH = os.path.join('runtime', 'mos', 'observations.jsonl')
DEFAULT_FRESHNESS_DAYS = 7
LIVE_FLAGS = ('MOS_LIVE_KOS', 'MOS_LIVE_GBRAIN', 'MOS_LIVE_GBRAIN_WRITE')
LIVE_DATA_MODES = ('live', 'mixed')
#: 排程里可能拉起 MOS 的**写法** —— 调用方**不一定叫 mos**。
MOS_CALLER_MARKERS = ('kairon/.venv', 'minerva', 'memory-os', 'memory_os',
                      'mos.service', 'packages/mos', 'mos recall',
                      'observations.jsonl')


def resolve_omostation_root(explicit=None, environ=None):
    """omostation 仓根 —— 门禁源码、venv、观测文件都在它下面。"""
    environ = os.environ if environ is None else environ
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    for var in ('OMOSTATION_STATE_ROOT', 'ECOS_WORKSPACE', 'WORKSPACE_ROOT'):
        val = environ.get(var)
        if val:
            return os.path.abspath(os.path.expanduser(val))
    return os.path.abspath(os.path.expanduser(os.path.join('~', 'Workspace')))


def _marker_walk(start):
    """从 `start` 向上找 `docs/project-registry.yaml` —— omostation 的 state root 标记。

    （与 omostation `bin/lib/repo_root.py` / `observations.py` 同一套标记。）
    """
    current = os.path.abspath(os.path.expanduser(start))
    while True:
        if os.path.isfile(os.path.join(current, 'docs', 'project-registry.yaml')):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent


def resolve_seam_path(explicit=None, environ=None, root=None):
    """观测文件落点 —— 与 omostation `observations.py:observation_path()` **同一套优先级**。

      1. `MOS_OBSERVATIONS_PATH`（显式覆盖）
      2. `OMOSTATION_STATE_ROOT` → `<root>/runtime/mos/observations.jsonl`
      3. `ECOS_WORKSPACE` / `WORKSPACE_ROOT` → 同上
      4. 从 omostation 根**向上走 marker**（`docs/project-registry.yaml`）
      5. 兜底：omostation 根 + 相对路径（**标记没找到**，来源标注为 `FALLBACK_ROOT`）

    返回 `(路径, 来源标记)` —— 来源必须能被读数看见，
    否则「这个数字是从哪来的」又变成一个说不清的东西。
    """
    environ = os.environ if environ is None else environ
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit)), 'EXPLICIT'
    override = environ.get('MOS_OBSERVATIONS_PATH')
    if override:
        return os.path.abspath(os.path.expanduser(override)), 'OBSERVATIONS_PATH'
    for var in ('OMOSTATION_STATE_ROOT', 'ECOS_WORKSPACE', 'WORKSPACE_ROOT'):
        val = environ.get(var)
        if val:
            base = os.path.abspath(os.path.expanduser(val))
            return os.path.join(base, DEFAULT_SEAM_RELPATH), 'ENV:%s' % var
    base = root or resolve_omostation_root(None, environ)
    found = _marker_walk(base) if base else None
    if found:
        return os.path.join(found, DEFAULT_SEAM_RELPATH), 'MARKER_WALK'
    if base and os.path.isdir(base):
        return os.path.join(base, DEFAULT_SEAM_RELPATH), 'FALLBACK_ROOT'
    return None, 'UNRESOLVED'


def _latest_ts(records):
    """最新一条的 `ts`（ISO-8601 UTC，**字典序即时间序**）。"""
    stamps = [str(r.get('ts')) for r in records
              if isinstance(r, dict) and r.get('ts')]
    return max(stamps) if stamps else None


def _age_days(ts, now=None):
    """距今多少天 —— 读不到 ⇒ `None`（**不是 0**，0 会被当成「刚刚发生过」）。"""
    if not ts:
        return None
    try:
        stamp = datetime.strptime(str(ts), '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None
    stamp = stamp.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return round((now - stamp).total_seconds() / 86400.0, 2)


def read_observations(seam_path):
    """读观测文件 ⇒ 「被证明的真实执行」有几条。"""
    out = {'state': 'UNRESOLVABLE', 'path': seam_path, 'records_total': 0,
           'records_real': 0, 'records_default_env': 0,
           'latest_real_ts': None, 'latest_default_env_ts': None,
           'detail': ''}
    if not seam_path:
        out['detail'] = '解析不出观测文件落点 ⇒ **不可判**'
        return out
    if not os.path.exists(seam_path):
        out['state'] = 'ABSENT'
        out['detail'] = ('观测文件**不存在** ⇒ **一次真实执行都没被证明过**'
                         '（不是「读不到」—— 这个 seam 只在真实执行时才写）')
        return out
    if not os.path.isfile(seam_path):
        # 路径在、但不是普通文件（目录 / 设备 / 符号链接指错）⇒ **布局坏了**，
        # **不是**「从未执行过」—— 两者混在一起会把故障读成 0。
        out['state'] = 'BROKEN'
        out['detail'] = '观测路径存在但不是普通文件 ⇒ **布局坏了**，不可判'
        return out
    try:
        with open(seam_path, 'r', encoding='utf-8') as handle:
            lines = [ln for ln in handle.read().splitlines() if ln.strip()]
        records = [json.loads(ln) for ln in lines]
    except (OSError, ValueError) as exc:
        out['state'] = 'UNREADABLE'
        out['detail'] = '观测文件读不了：%s' % type(exc).__name__
        return out
    real = [r for r in records if isinstance(r, dict)
            and r.get('data_mode') in LIVE_DATA_MODES]
    default_env = [r for r in real if r.get('default_env') is True]
    out['state'] = 'READ'
    out['records_total'] = len(records)
    out['records_real'] = len(real)
    out['records_default_env'] = len(default_env)
    out['latest_real_ts'] = _latest_ts(real)
    out['latest_default_env_ts'] = _latest_ts(default_env)
    out['detail'] = ('%d 条记录 · 真实执行 %d · **默认 env 下 %d**'
                     % (out['records_total'], out['records_real'],
                        out['records_default_env']))
    return out


def find_criterion(root):
    """**判据存在吗？判据有门禁登记吗？** —— 「有指标、无判据」是本仓的老毛病。

    三级台阶：**有指标** → **有判据**（门禁源码里真的在读 seam 并区分 `default_env`）
    → **有门禁登记**（进了 CI surfaces 注册表）→ **有排程**（真的有人在跑）。
    """
    gate = os.path.join(root, 'bin', 'gac', 'check-memory-os-surfaces.py')
    registry = os.path.join(root, '.omo', '_truth', 'registry', 'ci-surfaces.yaml')
    out = {'gate_path': gate, 'state': 'ABSENT', 'reads_seam': False,
           'distinguishes_default_env': False,
           'promotion_path_documented': False,
           'registered_as_gate': False, 'detail': ''}
    if not os.path.isfile(gate):
        out['detail'] = '找不到门禁源码 ⇒ 判据是否存在**不可判**'
        return out
    try:
        with open(gate, 'r', encoding='utf-8') as handle:
            text = handle.read()
    except OSError as exc:
        out['state'] = 'UNREADABLE'
        out['detail'] = '门禁源码读不了：%s' % type(exc).__name__
        return out
    out['state'] = 'READ'
    out['reads_seam'] = 'observations.jsonl' in text
    out['distinguishes_default_env'] = 'default_env' in text
    out['promotion_path_documented'] = 'promote to ERROR' in text
    if os.path.isfile(registry):
        try:
            with open(registry, 'r', encoding='utf-8') as handle:
                out['registered_as_gate'] = 'check-memory-os-surfaces' in handle.read()
        except OSError:
            pass
    out['detail'] = ('门禁源码在 · 读 seam %s · 区分 default_env %s · '
                      '升级路径写在注释里 %s · 进了 CI surfaces 注册表 %s'
                      % (out['reads_seam'], out['distinguishes_default_env'],
                         out['promotion_path_documented'],
                         out['registered_as_gate']))
    return out


def read_crontab():
    """读本机 crontab —— **只读**，没有 crontab 时返回空串而不是报错。"""
    try:
        proc = _br.run_compat(['crontab', '-l'], capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ''
    return proc.stdout or ''


def find_live_flag_owners(environ=None, launchd_dir=None, crontab_text=None):
    """**谁负责让它非 0**（推广规则第九版：查「计数为 0」之前先查「谁负责让它非 0」）。

    三问：
      ① 谁设了 `MOS_LIVE_*`（launchd plist / crontab / 当前 env）
      ② 谁在排程里真的跑 MOS
      ③ 默认 env 下这些开关是不是开着
    """
    environ = os.environ if environ is None else environ
    launchd_dir = launchd_dir or os.path.expanduser(
        os.path.join('~', 'Library', 'LaunchAgents'))
    crontab_text = read_crontab() if crontab_text is None else crontab_text

    flag_setters = []
    for name in sorted(os.listdir(launchd_dir)) if os.path.isdir(launchd_dir) else []:
        if not name.endswith('.plist'):
            continue
        path = os.path.join(launchd_dir, name)
        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as handle:
                text = handle.read()
        except OSError:
            continue
        if 'MOS_LIVE_' in text:
            flag_setters.append({'where': 'launchd:%s' % name,
                                  'flags': sorted(set(re.findall(r'MOS_LIVE_\w+', text)))})
    for idx, line in enumerate(crontab_text.splitlines(), 1):
        if 'MOS_LIVE_' in line:
            flag_setters.append({'where': 'crontab:%d' % idx,
                                  'flags': sorted(set(re.findall(r'MOS_LIVE_\w+', line)))})

    scheduled = []
    for idx, line in enumerate(crontab_text.splitlines(), 1):
        low = line.lower()
        # ⚠ **不能只找字面量 "mos"** —— 调用方常常**不叫 mos**
        # （`minerva` / `memory-os` / `kairon/.venv` 都可能拉起它）。
        if not any(marker in low for marker in MOS_CALLER_MARKERS) \
                and not re.search(r'\bmos\b', low):
            continue
        scheduled.append({'where': 'crontab:%d' % idx, 'line': line.strip()[:160]})

    default_env = {name: bool((environ.get(name) or '').strip()
                               and (environ.get(name) or '').strip().lower()
                               not in ('0', 'false', 'off', 'no'))
                   for name in LIVE_FLAGS}
    return {
        'flag_setters': flag_setters,
        'flag_setter_count': len(flag_setters),
        'scheduled_mos_callers': scheduled,
        'scheduled_mos_caller_count': len(scheduled),
        'default_env_flags': default_env,
        'default_env_live': any(default_env.values()),
        'detail': ('谁设 `MOS_LIVE_*`：%d 处 · 谁在排程里跑 MOS：%d 处 · '
                   '当前 env 里开关开着：%s'
                   % (len(flag_setters), len(scheduled),
                      '是' if any(default_env.values()) else '否')),
    }


# ── 记忆链的「两端交集」对账 ─────────────────────────────────
#
# 召回链有两端：
#   · **输入端** = 摄入根（`~/Documents`）—— 声明「可检索」的那些资料；
#   · **输出端** = 索引里**有文档来源**的实体。
#
# ⚠ **索引里有实体 ≠ 那些实体是知识**：
#   实测 `~/.kos/kos-index.sqlite` 的 37 个实体 **100% 是 `bos://` 入口注册**
#   （`zone=bos_registry` / `source=omo-bos`），
#   而 `kos_entity_docs`（实体↔文档绑定表）**0 行**
#   ⇒ **有文档来源的实体 = 0**。
#
# ⚠ **还要分清「有几处声明索引」**（第十二版的加强）：
#   `kos-index.yaml` 声明的 **L4 专用索引** 与 kos MCP 的 `KOS_HOME` 指向的索引
#   **可能都不是同一个**，也可能**都不存在** —— 只查第一处会漏掉唯一能用的那一处，
#   也会把「读不到」误报成「没有内容」。

DEFAULT_L4_CONTROL_RELPATH = os.path.join('Documents', '@驾驶舱', '_control',
                                          'kos-index.yaml')
KOS_INDEX_FILENAME = 'kos-index.sqlite'
L4_INDEX_FILENAME = '.kos-index.db'
# `bos://` 开头的 label 是**入口注册**（`bos_registry` 区），不是知识实体
REGISTRY_LABEL_PREFIX = 'bos:'

FUEL_VERDICT_NONE = 'NO_INDEXED_DOCUMENTS'
FUEL_VERDICT_SOME = 'HAS_INDEXED_DOCUMENTS'
FUEL_VERDICT_UNRESOLVABLE = 'UNRESOLVABLE'


def _read_text_file(path, limit=None, timeout=None):
    """有界地只读一个文本文件 ⇒ **(text, status)**。

    ⚠⚠⚥ **§5.113：这一读【必须有界】** ——
    ⚠ **实测（2026-10-27 · MBP）**：`~/Documents/@驾驶舱/_control/kos-index.yaml`
    ⚠ **`stat()` 秒回（3973 字节）· `open()` 永不返回** ⇒ ⇒ ⚠ **挂点就在 `open()`**
    ⇒ ⇒ ⚠⚠⚥ **「挂住」比「读不到」更糟** ⇒ ⇒ ✅ **⇒ 超时 ⇒ 报「不可判」，不挂**
    ⚠ **（⚠ 读不到与挂住【不许互相顶替】⇒ ⇒ **status 必须带出来**）**
    """
    if not path:
        return None, _br.STATUS_MISSING
    status, text = _br.read_text_bounded(
        path, timeout=timeout or DEFAULT_READ_TIMEOUT, limit=limit)
    # ⚠⚠⚥ **⚠ 顺序不许搞反**（⚠ **本文件第一版就搞反过** ⇒ ⚠ **测试当场抓住**）：
    #   ⚠ **`read_text_bounded` 给的是 `(status, text)`**
    #   ⇒ ⇒ **本函数对外承诺 `(text, status)`** ⇒ ⇒ ✅ **这里换过来**
    return text, status


def resolve_kos_indexes(mcp_envs=None, environ=None, control_path=None,
                        home=None, timeout=None):
    """**记忆链上有几个索引，各自指哪** —— 声明与实物要对账。

    三处：
      ① `KOS_MCP`     —— kos MCP 的 `KOS_HOME`（`~/.claude.json`）
      ② `KOS_DEFAULT` —— `$KOS_HOME` 或 `~/.kos`（包默认）
      ③ `L4_DECLARED` —— `kos-index.yaml` 的 `index.db_path`（L4 专用索引）

    ⚠⚠⚥ **§5.113：这里【不再 stat】** ——
      ⚠ **`stat()` 在真机上也可能挂**（⚠ **失效的外置卷**）
      ⇒ ⇒ ⚠ **存在性改由【有界的那一次读】去测**（`read_kos_index`）
      ⇒ ⇒ ⚠ **⇒ 这一层只负责「解析出路径」，不负责「它在不在」**
    ⚠ **每个条目带 `source_state`**（⚠ **「路径解析不出来」与「读超时」不是一回事**）：
      · `RESOLVED`      —— 路径解析出来了
      · `NO_DECLARATION` —— **压根没有声明**（⚠ **不是「读不到」**）
      · `MISSING` / `TIMEOUT` / `FAILED` —— ⚠ **控制文件那一层的问题**
    """
    environ = os.environ if environ is None else environ
    home = os.path.expanduser('~') if home is None else home
    mcp_envs = mcp_envs or {}
    out = []

    kos_home = (mcp_envs.get('kos') or {}).get('KOS_HOME')
    if kos_home:
        path = os.path.join(os.path.abspath(os.path.expanduser(kos_home)),
                             KOS_INDEX_FILENAME)
        out.append({'role': 'KOS_MCP', 'path': path, 'source_state': 'RESOLVED',
                    'declared_by': '~/.claude.json → mcpServers.kos.env.KOS_HOME'})
    else:
        out.append({'role': 'KOS_MCP', 'path': None,
                    'source_state': 'NO_DECLARATION',
                    'declared_by': '~/.claude.json 没有 kos MCP 的 KOS_HOME'})

    env_home = environ.get('KOS_HOME')
    default_home = (os.path.abspath(os.path.expanduser(env_home))
                    if env_home else os.path.join(home, '.kos'))
    path = os.path.join(default_home, KOS_INDEX_FILENAME)
    out.append({'role': 'KOS_DEFAULT', 'path': path, 'source_state': 'RESOLVED',
                'declared_by': ('env:KOS_HOME' if env_home
                                else '包默认值 Path.home()/".kos"')})

    l4_path = None
    l4_state = 'NO_DECLARATION'
    if control_path:
        text, status = _read_text_file(control_path, timeout=timeout)
        if status == _br.STATUS_TIMEOUT:
            l4_state = 'TIMEOUT'
        elif status == _br.STATUS_MISSING:
            l4_state = 'MISSING'
        elif status == _br.STATUS_FAILED:
            l4_state = 'FAILED'
        elif text:
            l4_state = 'RESOLVED'
            m = re.search(r'^\s*db_path:\s*(\S+)', text, re.M)
            if m:
                l4_path = os.path.abspath(os.path.expanduser(m.group(1)))
    out.append({'role': 'L4_DECLARED', 'path': l4_path,
                'source_state': l4_state,
                'declared_by': control_path or DEFAULT_L4_CONTROL_RELPATH})
    return out


def _physical_key(path, role=None):
    """⚠ **一个物理库的唯一键**（⚠ `realpath` ⇒ 软链也算同一个库）。

    ⚠⚠⚥⚠⚣ **§5.157**：⚠ **两个角色指向同一个物理库时必须去重** ⇒ ⇒
    ⚠ **「一个库有几篇文档」只有一个答案** ⇒ ⇒ **不许有两个**。
    ⚠ **路径读不出来 ⇒ ⇒ 退回按角色分**（⚠ **读不到 ≠ 同一个** ⇒ ⇒ 不许合并）。
    """
    if not path:
        return '\x00role:' + str(role)
    try:
        return os.path.realpath(path)
    except OSError:
        return os.path.abspath(path)


def _empty_kos_reading(path):
    """KOS 索引读数的**空壳**（⚠ **所有读不到的情形共用它** ⇒ ⇒ **不许各写各的**）。"""
    return {
        'path': path, 'exists': False, 'state': 'ABSENT',
        'entities_total': None, 'entities_with_doc_link': None,
        'entities_registry_labeled': None, 'entities_non_registry': None,
        'entity_doc_links': None, 'relations': None,
        'documents': None, 'documents_table_present': False,
        'documents_fts_present': False, 'detail': '',
    }


def read_kos_index(path, timeout=None):
    """**有界地**读 KOS 索引 ⇒ 读数（⚠ **挂住 ⇒ 不可判**，不是永不返回）。

    ⚠⚠⚥ **§5.113：这一读【必须有界】** ——
      ⚠ **实测（2026-10-27 · MBP）**：⚠ **两个索引库本身都读得飞快**
      （⚠ **29,682 ＋ 13,588 篇**）⇒ ⇒ ⚠ **但控制文件那一次 `open()` 永不返回**
      ⇒ ⇒ ⚠ **⇒ 挂住的是「声明文件」，不是「索引」**
      ⇒ ⇒ ⚠ **⇒ 这也说明【必须有界的是每一次外部读】，不是「最大的那一次」**
    ⚠ **实现跑在子进程里**（⚠ `mode=ro&immutable=1` ⇒ **绝不写库，也不建 -wal/-shm**）。
    """
    out = _empty_kos_reading(path)
    if not path:
        out['detail'] = '索引文件不存在 ⇒ 读不到（≠ 没有内容）'
        return out
    status, payload = _br.call_bounded(
        _SELF_MODULE_PATH, '_read_kos_index_unsafe', [path],
        timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_TIMEOUT:
        out['state'] = 'TIMEOUT'
        out['detail'] = ('⚠ **外部读超时** ⇒ **不可判**'
                         '（⚠ 不是「没有内容」，⚠ 也不是「索引不存在」）')
        return out
    if status != _br.STATUS_OK or not isinstance(payload, dict):
        out['state'] = 'UNREADABLE'
        out['detail'] = '索引读不了（⚠ 子进程失败：%s）' % status
        return out
    out.update(payload)
    return out


def _read_kos_index_unsafe(path):
    """**实现在这里**（⚠ **跑在子进程里** ⇒ ⇒ **不许再回头调有界包装**）。

    ⚠ **只读地读 KOS 索引**（`mode=ro&immutable=1`：绝不写库，也不建 -wal/-shm）。

    ⚠⚠⚥ **判据写在哪一层，要先问清楚**（2026-10-23 跨机核对改过一次）：
    **文档被索引进去没有，看的是 `documents` 表**（还有它的 FTS 影子表），
    **不是** `kos_entity_docs` —— 那张「实体↔文档」交叉表
    **在 mini 与 MBP 上都是 0 行**，是个**没用上的**表，拿它当判据会把
    「文档被索引了」误报成「没有」。
    实测：**MBP 的索引有 `documents` + `documents_fts`（223 MB，文档确实索引了），
    而 mini 的索引连 `documents` 表都没有**（73 KB，只有 3 张表）。

    实体层另算：`kos_entities` 里**不是** `bos://` 入口注册的实体数。
    """
    out = _empty_kos_reading(path)
    if not path or not os.path.isfile(path):
        out['detail'] = '索引文件不存在 ⇒ 读不到（≠ 没有内容）'
        return out
    out['exists'] = True
    try:
        con = sqlite3.connect(f'file:{path}?mode=ro&immutable=1', uri=True)
        try:
            cur = con.cursor()
            tables = {r[0] for r in cur.execute(
                "select name from sqlite_master where type='table'")}
            if 'kos_entities' not in tables:
                out['state'] = 'UNREADABLE'
                out['detail'] = '库里没有 kos_entities 表 ⇒ 读不懂'
                return out
            out['state'] = 'READ'
            out['entities_total'] = cur.execute(
                'select count(*) from kos_entities').fetchone()[0]
            registry = 0
            linked = set()
            for eid, label in cur.execute('select entity_id, label from kos_entities'):
                if label and str(label).lower().startswith(REGISTRY_LABEL_PREFIX):
                    registry += 1
            out['entities_registry_labeled'] = registry
            out['entities_non_registry'] = out['entities_total'] - registry
            if 'kos_entity_docs' in tables:
                out['entity_doc_links'] = cur.execute(
                    'select count(*) from kos_entity_docs').fetchone()[0]
                linked = {r[0] for r in cur.execute(
                    'select distinct entity_id from kos_entity_docs')}
            else:
                out['entity_doc_links'] = 0
            out['entities_with_doc_link'] = len(linked)
            if 'kos_relations' in tables:
                out['relations'] = cur.execute(
                    'select count(*) from kos_relations').fetchone()[0]
            # ⚠ **文档层**：`documents` 表才是「文档被索引进去没有」的判据
            out['documents_table_present'] = 'documents' in tables
            out['documents_fts_present'] = 'documents_fts' in tables
            if 'documents' in tables:
                out['documents'] = cur.execute(
                    'select count(*) from documents').fetchone()[0]
            else:
                out['documents'] = 0
        finally:
            con.close()
    except sqlite3.Error as exc:
        out['state'] = 'UNREADABLE'
        out['detail'] = '索引读不了：%s' % type(exc).__name__
    return out


def build_index_fuel_report(mcp_envs=None, environ=None, control_path=None,
                            home=None, timeout=None):
    """**记忆链两端交集对账**：摄入根声明可检索的资料 ⇒ 索引里**有多少文档**？

    三态，**每一种都不能互相顶替**：
      · `UNRESOLVABLE`          —— 一个索引都读不到 ⇒ **不可判**（≠ 没有内容）
      · `NO_INDEXED_DOCUMENTS`  —— 读到了，但 `documents` **0 行**（或连表都没有）
      · `HAS_INDEXED_DOCUMENTS` —— `documents` > 0

    ⚠ **判据在文档层，不是实体层**：`kos_entity_docs` 在 mini 与 MBP 上**都是 0 行**
    （是个没用上的交叉表），拿它当判据会把「文档被索引了」误报成「没有」。

    ⚠⚠⚥⚠▣⚠▣ **§5.113：这里同时报出【索引覆盖率】** ——
      ⚠ **`indexes_declared` / `indexes_existing` / `indexes_readable`** ——
      ⚠ **「声明了几处 · 其中几处真的在 · 其中几处读得到」**
      ⇒ ⇒ ⚠⚠⚥ **这三个数之前【算了但没人核】**
      ⇒ ⇒ ⚠ **而「已索引文档数」只反映【读得到的那几处】** ⇒ ⇒ ⚠ **它盖不住缺口**
      ⇒ ⇒ ⚠ **实测（mini）**：声明 **3** 处 · 存在 **1** 处 · 读得到 **1** 处
      ⇒ ⇒ ⚠ **⇒ 两处索引的「落点」不在，而文档里只写了那 1 处的篇数**
    ⚠⚠⚥ **「读超时」也单列一桶**（⚠ **它不是「读不到」，也不是「不存在」**）。
    """
    environ = os.environ if environ is None else environ
    home = os.path.expanduser('~') if home is None else home
    indexes = resolve_kos_indexes(mcp_envs, environ, control_path, home,
                                  timeout=timeout)
    readings = []
    for item in indexes:
        r = read_kos_index(item['path'], timeout=timeout)
        # ⚠⚠⚥ **存在性由【有界的那一次读】给出**（⚠ **`resolve_kos_indexes`
        #   不再 stat** ⇒ ⇒ ⚠ **主进程里一个 `stat()` 都没有** ⇒ ⇒
        #   ⚠ **主进程不会再被一个失效的外置卷挂住**）
        # ⚠⚠⚥⚠▣⚠▣ **§5.113：「不可判」不许折成「不在」** ——
        #   ⚠ **⚠ 本文件第一版就是在这儿折错的** ⇒ ⇒ ⚠ **L4 那一处读超时
        #   ⇒ 「不可判」被写成了 `exists=False` ⇒ ⇒ ⚠ **报告看起来「3 声明 2 在 1 不在」**
        #   ⇒ ⇒ ⚠ **⚠ 而真相是「3 声明 2 在 1 不可判」** ⇒ ⇒ ⚠ **那是一处假绿**
        #   ⇒ ⇒ ✅ **⇒ 解析不出来的那些处，`exists` 是 `None`**
        unresolved_source = item.get('source_state') in ('TIMEOUT', 'FAILED')
        exists = None if unresolved_source else bool(r.get('exists'))
        if unresolved_source:
            # ⚠⚠⚥⚠▣⚠▣ **⚠ 状态不许停在 `ABSENT`** ——
            #   ⚠ **路径都没解析出来 ⇒ 谈「文件不存在」是没有意义的**
            #   ⚠ **⇒ 它必须说「不可判」**（⚠ 否则报告里那行 `✗ ABSENT`
            #   ⚠ **看起来像「已确认不存在」** ⇒ ⇒ ⚠ **那是一处假绿**）
            r = dict(r)
            r['state'] = 'UNRESOLVABLE'
            r['detail'] = ('⚠ **路径解析不出来**（⚠ %s）⇒ **不可判**'
                           '（⚠ 不是「文件不存在」）' % item.get('source_state'))
        readings.append(dict(item, exists=exists, reading=r,
                             unresolved=bool(unresolved_source
                                             or r.get('state') == 'TIMEOUT')))

    readable = [r for r in readings if r['reading'].get('state') == 'READ']
    # ⚠⚠⚥⚠⚣ **§5.157：同一物理库只数一次**（⚠ 口径修正 · `#114`）——
    #   ⚠ **两个角色（`KOS_MCP` / `KOS_DEFAULT`）可以指向【同一个物理库】**
    #   ⚠ ⇒ ⇒ **逐角色累加 ⇒ 同一个库被数了两遍** ⇒ ⇒ **那个数没有意义**
    #   ⚠ ⇒ ⇒ ✅ **按物理路径去重**（⚠ `realpath` ⇒ 软链也算同一个库）
    #   ⚠ ⚠⚥ **「一个物理库有几篇文档」只有一个答案** ⇒ ⇒ **不许有两个**
    deduped = []
    by_physical = {}
    for r in readable:
        key = _physical_key(r.get('path'), r.get('role'))
        if key in by_physical:
            by_physical[key].append(r.get('role'))
            continue
        by_physical[key] = [r.get('role')]
        deduped.append(r)
    documents = 0
    for r in deduped:
        documents += (r['reading'].get('documents') or 0)
    # ⚠⚠⚥ **「不可判」单列**（⚠ **它与「读不到」「不存在」都不许互相顶替**，§5.60）
    unresolved = [r for r in readings if r.get('unresolved')]
    timed_out = [r for r in readings if r['reading'].get('state') == 'TIMEOUT']

    out = {
        # ⚠ **读数必须带 `measured_from`**（推广规则第十一版）：
        # 台账跨机失真是已知的病，**索引也一样** ——
        # 实测 mini 的 `~/.kos` 73 KB / 0 篇文档，MBP 的同一个路径 213 MB / 13,588 篇
        # ⇒ **同一个路径在两台机器上读出的是两个世界**。
        # ⚠⚠⚠ **§5.62 订正：这个键名此前装的是 `socket.gethostname()`** ——
        #   而 `measured_from` 在**文档机检**里是**日期**（`MEASURED_FROM_RE` 要
        #   `measured_from` 后头跟 `\d{4}-\d{2}-\d{2}`）⇒ **同名不同义**
        #   ⇒ 谁按时间戳消费，谁就拿到一个主机名。
        #   ⇒ ⇒ **这里改回本义**（测量时刻）；**「哪台机器」归 `machine_id`**。
        'measured_from': measured_from(),
        'machine_id': machine_id(),
        'indexes': readings,
        'indexes_declared': len(indexes),
        # ⚠⚠⚥ **⚠ 这三个数的关系必须写清楚** ——
        #   ⚠ **`existing` 是【下限】**：⚠ **不可判的那些处不计入**（⚠ 它们不在，也不在外）
        #   ⚠ **`unresolved` 是不计入 `existing` 的那些处**
        #   ⚠ ⇒ ⇒ **「已索引文档数」只覆盖了 `readable` 那几处** ⇒ ⇒
        #   ⚠ **它是【下限】，不是全量**（⚠ **别把它当「全部已索引文档」**）
        'indexes_existing': sum(1 for r in readings if r.get('exists') is True),
        'indexes_readable': len(readable),
        'indexes_unresolved': len(unresolved),
        # ⚠⚠⚥ **三个残桶分开数**（⚠ **「不在」·「在但读不懂」·「不可判」不是一回事**）
        'indexes_absent': sum(1 for r in readings if r.get('exists') is False),
        'indexes_present_unreadable': sum(
            1 for r in readings
            if r.get('exists') is True and r['reading'].get('state') != 'READ'),
        'indexes_timed_out': len(timed_out),
        'timed_out_roles': [r.get('role') for r in timed_out],
        'unresolved_roles': [r.get('role') for r in unresolved],
        'entities_total': (sum(r['reading'].get('entities_total') or 0
                                for r in deduped) if deduped else None),
        'entities_registry_labeled': (
            sum(r['reading'].get('entities_registry_labeled') or 0
                for r in deduped) if deduped else None),
        'entities_non_registry': (
            sum(r['reading'].get('entities_non_registry') or 0
                for r in deduped) if deduped else None),
        'entities_with_doc_link': (sum(r['reading'].get('entities_with_doc_link') or 0
                                        for r in deduped) if deduped else None),
        'entity_doc_links': (sum(r['reading'].get('entity_doc_links') or 0
                                 for r in deduped) if deduped else None),
        'documents': documents if deduped else None,
        # ⚠⚠⚥⚠⚣ **§5.157：口径的旁证**（⚠ 去重掉了几个库 ＋ 哪几个角色撞了）
        'documents_physical_libraries': len(by_physical),
        'documents_duplicate_roles': [
            {'physical_path': k, 'roles': v}
            for k, v in sorted(by_physical.items()) if len(v) > 1],
        'documents_table_present': (any(r['reading'].get('documents_table_present')
                                         for r in readable) if readable else None),
        'verdict': FUEL_VERDICT_UNRESOLVABLE,
        'detail': '',
    }
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：这句话不许省** ——
    #   ⚠ **「已索引文档 = N 篇」离开【覆盖了几处】就没有意义**
    #   ⚠ **N 只是【可读的那几处】的下限** ⇒ ⇒ ⚠ **别把它当「全部已索引文档」**
    #   ⚠⚠⚥ **⚠ 它必须在【早退之前】写好**（⚠ **「一个索引都读不到」那条路径
    #   ⚠ **也该说清楚「0/N 处」** ⇒ ⇒ ⚠ **否则那句话会随分支丢失**）
    coverage = ('⚠ **这个篇数只覆盖了 %d/%d 处声明**'
                '（⚠ %d 处确实不在、%d 处在但读不懂、%d 处不可判'
                ' ⇒ ⇒ **它是下限，不是全量**）'
                % (out['indexes_readable'], out['indexes_declared'],
                   out['indexes_absent'], out['indexes_present_unreadable'],
                   out['indexes_unresolved']))
    if not readable:
        out['detail'] = ('一个索引都读不到 ⇒ **不可判**'
                         '（读不到 ≠ 没有内容）；' + coverage)
        return out
    if documents:
        out['verdict'] = FUEL_VERDICT_SOME
        out['detail'] = ('可读的索引里，**已索引文档 = %d 篇**'
                         '（实体 %d 个，其中非 `bos://` 的 %d 个）'
                         % (documents, out['entities_total'] or 0,
                            out['entities_non_registry'] or 0))
    else:
        out['verdict'] = FUEL_VERDICT_NONE
        out['detail'] = ('可读的索引里，**已索引文档 = 0 篇**'
                         '（`documents` 表%s；实体 %d 个，其中 %d 个是 `bos://` 入口注册）'
                         % ('存在但为空' if out['documents_table_present'] else '不存在',
                            out['entities_total'] or 0,
                            out['entities_registry_labeled'] or 0))
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：这句话不许省** ——
    #   ⚠ **「已索引文档 = N 篇」离开【覆盖了几处】就没有意义**
    #   ⚠ **N 只是【可读的那几处】的下限** ⇒ ⇒ ⚠ **别把它当「全部」**
    out['detail'] += '；' + coverage
    # ⚠⚠⚥ **§5.113：读超时的那几处【单列】** ——
    #   ⚠ **「读超时」既不是「没有内容」，也不是「索引不存在」**
    #   ⇒ ⇒ **它必须出现在结论里**，⚠ **不许被平均掉**
    if timed_out:
        out['detail'] += ('；⚠ **%d 处索引读超时** ⇒ 那一部分**不可判**'
                          '（⚠ 角色：%s）'
                          % (len(timed_out), '、'.join(
                              str(r.get('role')) for r in timed_out)))
    return out


def print_fuel(report):
    """打印记忆链两端交集读数。"""
    print('记忆链「两端交集」对账（摄入根声明可检索 ⇒ 索引里已索引了多少文档）')
    print('  ⚠ 读数来源机器: %s（**同一路径在另一台机器上可能是另一个世界**）'
          % report.get('machine_id'))
    print('  ⚠ 测量时刻: %s' % report.get('measured_from'))
    print('  索引声明处（读的不是同一处就等于没读）:')
    for item in report.get('indexes') or []:
        r = item.get('reading') or {}
        # ⚠⚠⚥ **三态的标记不许混**（⚠ **`✗` 会被读成「已确认不行」**）
        if r.get('state') == 'READ':
            mark = '✓'
        elif item.get('unresolved'):
            mark = '?'
        else:
            mark = '✗'
        print(f"    {mark} [{item.get('role')}] {item.get('path')}")
        print(f"        存在={item.get('exists')}  状态={r.get('state')}  "
              f"声明处={item.get('declared_by')}")
    print(f"  声明 {report.get('indexes_declared')} 处 · "
          f"存在 {report.get('indexes_existing')} 处 · "
          f"读得到 {report.get('indexes_readable')} 处 · "
          f"⚠ 不可判 {report.get('indexes_unresolved')} 处")
    # ⚠⚠⚥ **§5.113：读超时 / 不可判的那几处【必须看得见】**（⚠ **不许被平均掉**）
    if report.get('indexes_unresolved'):
        print(f"  ⚠⚠ **{report.get('indexes_unresolved')} 处不可判**"
              f"（{', '.join(report.get('unresolved_roles') or [])}）"
              f" ⇒ 那一部分**不可判**（⚠ 不是「没有内容」）"
              f" ⇒ ⇒ **已索引文档数只是【下限】**")
    print(f"  **已索引文档={report.get('documents')}**  "
          f"`documents` 表存在={report.get('documents_table_present')}")
    print(f"  实体总数={report.get('entities_total')}  "
          f"其中 `bos://` 入口注册={report.get('entities_registry_labeled')}  "
          f"非入口注册={report.get('entities_non_registry')}  "
          f"实体↔文档交叉表={report.get('entity_doc_links')}")
    print(f"  ⇒ 判定 {report.get('verdict')} —— {report.get('detail')}")
    if report.get('verdict') == FUEL_VERDICT_NONE:
        print('    ⚠ **摄入根覆盖的资料，一个都没进索引** —— '
              '召回链的「输出端」是空的')
    if report.get('verdict') == FUEL_VERDICT_SOME:
        print('    ⚠ 注意：文档索引在**别的机器**上也可能存在 —— '
              '**读数必须带 `measured_from`**（台账跨机失真，同一个病）')


def build_recall_report(root=None, seam_path=None, environ=None,
                         launchd_dir=None, crontab_text=None,
                         freshness_days=DEFAULT_FRESHNESS_DAYS, now=None):
    """记忆召回的「默认可执行性」读数。"""
    environ = os.environ if environ is None else environ
    root = root or resolve_omostation_root(None, environ)
    seam, seam_source = resolve_seam_path(seam_path, environ, root)

    out = {
        'root': root, 'seam_path': seam, 'seam_source': seam_source,
        'freshness_days': freshness_days,
        'observations': {}, 'criterion': {}, 'owners': {},
        'proof_state': 'UNDECIDED', 'verdict': 'UNDECIDED',
        'age_days': None, 'detail': '',
    }
    if not os.path.isdir(root):
        out['detail'] = ('找不到 omostation 仓（%s）⇒ **不可判**'
                         '（不是「没有真实执行」）' % root)
        out['observations'] = read_observations(None)
        out['criterion'] = find_criterion(root)
        out['owners'] = {'flag_setters': [], 'flag_setter_count': 0,
                         'scheduled_mos_callers': [],
                         'scheduled_mos_caller_count': 0,
                         'default_env_flags': {}, 'default_env_live': False,
                         'detail': 'omostation 仓不在 ⇒ 不扫'}
        return out

    obs = read_observations(seam)
    crit = find_criterion(root)
    owners = find_live_flag_owners(environ, launchd_dir, crontab_text)
    out['observations'] = obs
    out['criterion'] = crit
    out['owners'] = owners

    age = _age_days(obs.get('latest_default_env_ts'), now)
    out['age_days'] = age
    if obs['state'] == 'ABSENT':
        out['proof_state'] = 'NEVER_EXECUTED'
        out['verdict'] = 'NEVER_EXECUTED'
        out['detail'] = ('**默认 env 下从未有过被证明的真实召回执行**'
                         '（观测文件不存在 —— 这不是「读不到」）')
    elif obs['state'] in ('BROKEN', 'UNRESOLVABLE'):
        out['proof_state'] = 'UNDECIDED'
        out['verdict'] = 'UNDECIDED'
        out['detail'] = obs.get('detail') or '观测读不到 ⇒ 不可判'
    elif obs['state'] != 'READ':
        out['proof_state'] = 'UNDECIDED'
        out['verdict'] = 'UNDECIDED'
        out['detail'] = obs.get('detail') or '观测读不到 ⇒ 不可判'
    elif obs['records_default_env'] == 0 and obs['records_real'] > 0:
        out['proof_state'] = 'LIVE_ONLY_UNDER_OVERRIDE'
        out['verdict'] = 'LIVE_ONLY_UNDER_OVERRIDE'
        out['detail'] = ('有 %d 次真实执行，但**全部是显式开开关后**的'
                         '（default_env=false）⇒ 默认 env 仍未被证明'
                         % obs['records_real'])
    elif obs['records_default_env'] == 0:
        out['proof_state'] = 'NO_REAL_EXECUTION'
        out['verdict'] = 'NO_REAL_EXECUTION'
        out['detail'] = '观测文件在，但没有一次真实（非 fixture）执行'
    elif age is None:
        out['proof_state'] = 'PROVEN_UNDATED'
        out['verdict'] = 'PROVEN_UNDATED'
        out['detail'] = '有默认 env 下的真实执行记录，但**读不出时间戳** ⇒ 新鲜度不可判'
    elif age > freshness_days:
        out['proof_state'] = 'PROVEN_STALE'
        out['verdict'] = 'PROVEN_STALE'
        out['detail'] = ('默认 env 下的真实执行存在，但最新一条已经 %.1f 天前'
                         '（新鲜度窗口 %d 天）⇒ **过期读数不算现状**'
                         % (age, freshness_days))
    else:
        out['proof_state'] = 'PROVEN_FRESH'
        out['verdict'] = 'PROVEN_FRESH'
        out['detail'] = ('默认 env 下有 %d 次被证明的真实召回执行，'
                         '最新一条 %.1f 天前' % (obs['records_default_env'], age))
    return out


def print_recall(report):
    """打印召回可执行性读数。"""
    print('记忆召回「默认可执行性」（默认 env 下有没有被证明的真实执行）')
    obs = report.get('observations') or {}
    crit = report.get('criterion') or {}
    owners = report.get('owners') or {}
    print('  判定: **%s** —— %s' % (report.get('verdict'), report.get('detail')))
    print('  观测文件: %s（状态 %s，来源 %s）'
          % (report.get('seam_path') or '**解析不出**', obs.get('state'),
             report.get('seam_source')))
    print('    记录 %s · 真实执行 %s · **默认 env 下 %s**'
          % (obs.get('records_total'), obs.get('records_real'),
             obs.get('records_default_env')))
    if report.get('age_days') is not None:
        print('    最新一条默认 env 记录距今 **%.1f 天**（新鲜度窗口 %d 天）'
              % (report['age_days'], report.get('freshness_days', 0)))
    print('  判据: %s' % crit.get('detail', '—'))
    print('  谁负责让它非 0: %s' % owners.get('detail', '—'))
    if owners.get('flag_setter_count'):
        for f in owners['flag_setters'][:6]:
            print('    · %s → %s' % (f.get('where'), ','.join(f.get('flags') or [])))
    else:
        print('    · **没有任何人设 `MOS_LIVE_*`**（launchd / crontab / 当前 env 都没有）')
    if owners.get('scheduled_mos_caller_count'):
        for s in owners['scheduled_mos_callers'][:4]:
            print('    · 排程里在跑 MOS：%s' % s.get('line'))
    else:
        print('    · **没有任何排程在跑 MOS**')
    print('  ⚠ 本段证明的是「**有没有被证明过**」，**不是**「每次调用都是 live」的比例'
          ' —— 观测文件按 %s 限流，per-call 比例它给不出来。' % 'MOS_SEAM_MIN_INTERVAL')


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.87：统一召回入口的「有燃料」判据**
# ══════════════════════════════════════════════════════════════════════
#
# ⚠⚠⚥ **这一段的来历**：§7「统一召回入口数」那行原先写的是
# ⚠ **四个入口各自的判据**（kos = 文档表行数 · funes = lance 条目 ·
# ⚠ gbrain = PGlite 规模 · cockpit = 卡片数）⇒ ⇒ **四个单位没法加**
# ⇒ ⇒ ⚠⚠⚥ **「统一」不是「同一个单位」，是【同一把尺子】** ——
# ⇒ ⇒ ✅ **尺子 = 这个入口自己的存储里【有没有可召回的内容】**
# ⇒ ⇒ ⚠ **结果只折成「有 / 没有」这一个布尔量再计数**
#   （§5.83：清单型判据要先折成计数）
#
# ⚠ **落点的权威来源**：`docs/MEMORY-INVENTORY.md` §1 / §9.4
# （⚠ **台账已经逐条声明了每个系统的落点与两机实测**）
# ⇒ ⇒ ⚠ **所以本段不是「我猜的路径」，是「台账写明的路径」**
#
# ⚠⚠⚥ **四种状态，不许互相顶替**（推广规则第二百零八版）：
#   `HAS_FUEL`     —— 存储可读 **且** 里面**有内容**
#   `NO_FUEL`      —— 存储可读 **但** 里面**没有内容**（⚠ **空壳**）
#   `NO_STORAGE`   —— **落点根本不在**（⚠ **不是「没内容」**）
#   `UNRESOLVABLE` —— 落点在 **但读不懂**（⚠ **不可判 ≠ 0**）

RECALL_ENTRY_SPECS = (
    {'id': 'kos', 'label': 'KOS 知识索引', 'kind': 'kos_index',
     'unit': '篇（已索引文档）',
     'paths': ('~/.kos/kos-index.sqlite',),
     'source': 'MEMORY-INVENTORY §1/§9.4 ＋ `resolve_kos_indexes`（3 处候选）'},
    {'id': 'cockpit', 'label': 'cockpit 研究库', 'kind': 'sqlite',
     'unit': '条（研究条目）',
     'paths': ('~/.workspace/data.db',),
     'tables': ('research',),
     'source': 'cockpit MCP 的默认 home（`~/.workspace/`）'},
    {'id': 'funes', 'label': 'funes 记忆分块', 'kind': 'dataset',
     'unit': '个（数据分片文件）',
     'paths': ('~/.funes/memory/chunks.lance',),
     'source': 'MEMORY-INVENTORY §1/§9.4（台账记 8.8 GB / 350 万 chunk）'},
    {'id': 'gbrain', 'label': 'gbrain 海马体', 'kind': 'dataset',
     'unit': '个（数据文件）',
     'paths': ('~/.gbrain/brain.pglite',),
     'source': 'MEMORY-INVENTORY §1/§9.4（台账记 58 MB）'},
)


def _expand_under_home(raw, home):
    """把 `~/x` 展开到【给定的 home】下（⚠ 不用真家目录）。

    ⚠⚠⚥ **为什么不能直接 `os.path.expanduser`** —— ⚠ **那会永远展开到真家目录**
    ⇒ ⇒ ⚠ **合同测试就没法用合成夹具了**（⚠ **测试不许碰真家目录**）
    ⇒ ⇒ ✅ **所以 home 必须是参数**。
    """
    if raw.startswith('~/'):
        return os.path.abspath(os.path.join(home, raw[2:]))
    return os.path.abspath(os.path.expanduser(raw))


def read_mcp_server_names(claude_json_path, timeout=None):
    """**已注册的 MCP 服务名单**（⚠ 只要名字）。

    ⚠⚠⚥ **为什么必须单独一个**：⚠ `read_claude_mcp_env` 只给**带 env 的**那些，
    ⚠ **而 gbrain 与 funes 的 MCP 配置里没有 env** ⇒ ⇒ ⚠ **从 env 字典里
    根本看不出它们注册过** ⇒ ⇒ ⚠⚠⚥ **那会把「注册」错报成「没注册」**
    ⇒ ⇒ ✅ **所以这里直接读 `mcpServers` 的键**。

    ⚠⚠⚥ **§5.113：这一读也是有界的**（⚠ **挂住 ⇒ 读不到**）。
    """
    if not claude_json_path:
        return set()
    status, text = _br.read_text_bounded(
        claude_json_path, timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status != _br.STATUS_OK or text is None:
        return set()
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return set()
    if not isinstance(data, dict):
        return set()
    servers = data.get('mcpServers') or {}
    return {name for name, spec in servers.items() if isinstance(spec, dict)}


def _sqlite_content_count(path, tables, timeout=None):
    """有界地数一张 sqlite 库里**指定内容表**的行数（⚠ 读不到 ⇒ None）。

    ⚠⚠⚥ **§5.113：这一读【必须有界】**（⚠ **`os.walk` / `sqlite3_step` 都会挂**）。
    ⚠ **只读**：`mode=ro&immutable=1` ⇒ ⇒ **连 `-wal`/`-shm` 都不许建**
    （⚠ **「打开」本身就是一种写**）。
    """
    status, payload = _br.call_bounded(
        _SELF_MODULE_PATH, '_sqlite_content_count_unsafe',
        [path, list(tables or ())], timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_TIMEOUT:
        return {'state': 'TIMEOUT', 'count': None, 'tables': {},
                'detail': '⚠ **外部读超时** ⇒ **不可判**（≠ 没有内容）'}
    if status != _br.STATUS_OK or not isinstance(payload, dict):
        return {'state': 'UNREADABLE', 'count': None, 'tables': {},
                'detail': '读不了（⚠ 子进程失败：%s）' % status}
    return payload


def _sqlite_content_count_unsafe(path, tables):
    """**实现在这里**（⚠ **跑在子进程里** ⇒ ⇒ **不许再回头调有界包装**）。"""
    out = {'state': 'ABSENT', 'count': None, 'tables': {}, 'detail': ''}
    if not path or not os.path.isfile(path):
        out['detail'] = '文件不存在 ⇒ 读不到（≠ 没有内容）'
        return out
    try:
        con = sqlite3.connect(f'file:{path}?mode=ro&immutable=1', uri=True)
    except sqlite3.Error as exc:
        out['state'] = 'UNREADABLE'
        out['detail'] = '打不开：%s' % exc
        return out
    try:
        cur = con.cursor()
        present = {r[0] for r in cur.execute(
            "select name from sqlite_master where type='table'")}
        total = 0
        hit = False
        for table in tables:
            if table not in present:
                out['tables'][table] = None
                continue
            hit = True
            n = cur.execute('select count(*) from "%s"' % table).fetchone()[0]
            out['tables'][table] = n
            total += n
        if not hit:
            out['detail'] = ('库里没有 %s 表 ⇒ 读不懂'
                             % ' / '.join(tables))
            return out
        out['state'] = 'READ'
        out['count'] = total
        out['detail'] = '已读：%s' % '、'.join(
            '%s %s 行' % (t, out['tables'][t])
            for t in tables if out['tables'][t] is not None)
    except sqlite3.Error as exc:
        out['detail'] = '查询失败：%s' % exc
    finally:
        con.close()
    return out


def _dataset_content_count(path, timeout=None):
    """有界地数一个**数据集目录**里有多少数据文件、多少字节（⚠ 只读，不读内容）。

    ⚠⚠⚥ **§5.113：这一读【必须有界】** ——
    ⚠ **`os.walk` 会 `readdir`** ⇒ ⇒ ⚠ **目录一挂，整轮读数全丢**
    ⇒ ⇒ ⚠ **而 MBP 的 `~/Documents` readdir 正是挂的**（USER-ACTIONS `#57`）
    ⇒ ⇒ ⚠⚠⚥ **⇒ 这正是「挂住比读不到更糟」的另一个面**

    ⚠⚠⚥ **为什么用「文件数 + 字节」而不是「条目数」** ——
    ⚠ **lance / PGlite 要精确条目数就得装对应库** ⇒ ⇒ ⚠ **那样这个判据
    在没装库的机器上会变成「不可判」** ⇒ ⇒ ✅ **用零依赖的量**，
    ⚠ **并把单位写清楚**（⚠ **「数据分片文件数」≠「chunk 数」**）。
    """
    status, payload = _br.call_bounded(
        _SELF_MODULE_PATH, '_dataset_content_count_unsafe', [path],
        timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_TIMEOUT:
        return {'state': 'TIMEOUT', 'count': None, 'bytes': None,
                'detail': '⚠ **目录遍历超时** ⇒ **不可判**（≠ 没有内容）'}
    if status != _br.STATUS_OK or not isinstance(payload, dict):
        return {'state': 'UNREADABLE', 'count': None, 'bytes': None,
                'detail': '读不了（⚠ 子进程失败：%s）' % status}
    return payload


def _dataset_content_count_unsafe(path):
    """**实现在这里**（⚠ **跑在子进程里** ⇒ ⇒ **不许再回头调有界包装**）。"""
    out = {'state': 'ABSENT', 'count': None, 'bytes': None, 'detail': ''}
    if not path or not os.path.isdir(path):
        out['detail'] = '目录不存在 ⇒ 读不到（≠ 没有内容）'
        return out
    files = 0
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path):
        for name in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
                files += 1
            except OSError:
                continue
    out['state'] = 'READ'
    out['count'] = files
    out['bytes'] = total
    out['detail'] = ('目录可读：%d 个数据文件 / %s'
                     % (files, human_bytes(total)))
    return out


def _bounded_exists(path, kind, timeout=None):
    """有界地判「这个落点在不在」⇒ **exists**（⚠ **不可判时是 `None`**）。

    ⚠⚠⚥ **§5.113：三态不许混** ——
      · `True`  —— **在**
      · `False` —— **不在**（⚠ **确实读到了，只是没有**）
      · `None`  —— **不可判**（⚠ **读超时 ⇒ `stat()` 没回来**）
    ⇒ ⇒ ⚠⚠⚥ **「不可判」绝不许折成 `False`** ——
      ⚠ **折成 `False` 就是把「这台机读不到」说成「这东西没有」**
      ⚠ **而那正是 §5.60 反复吃过亏的那个坑**
    """
    status, got = _br.path_kind_bounded(
        path, timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status != _br.STATUS_OK or got is None:
        return None
    if kind == 'dataset':
        return got == _br.PATH_DIR
    return got == _br.PATH_FILE


def measure_recall_entry(spec, mcp_envs=None, environ=None, home=None,
                         control_path=None, fuel_report=None, timeout=None):
    """**一个召回入口的「有燃料」判定** —— **同一把尺子**（§5.87）。

    ⚠⚠⚥ **kos 走的是【已有的 fuel 判定】** ⇒ ⇒ ✅ **一份实现，两个去处**
    （推广规则第二百一十版）—— ⚠ **不重写一遍 KOS 的读法**，
    ⚠ **否则两个数会各自漂**。
    """
    home = os.path.expanduser('~') if home is None else home
    mcp_envs = mcp_envs or {}
    entry = {'id': spec['id'], 'label': spec['label'], 'kind': spec['kind'],
             'unit': spec['unit'], 'source': spec['source'],
             'state': 'NO_STORAGE', 'fuel': 'NO_STORAGE',
             'count': None, 'bytes': None, 'paths': [], 'detail': ''}

    candidates = []
    kinds = {}
    if spec['kind'] == 'kos_index':
        # ⚠ **kos 的落点有 3 处**（MCP 声明 / 包默认 / L4 专用）⇒ ⇒
        # ⚠ **必须全部看过**（⚠ **只查第一处会漏掉唯一能用的那一处**）
        for item in resolve_kos_indexes(mcp_envs, environ, control_path, home,
                                        timeout=timeout):
            if item.get('path'):
                candidates.append((item['path'],
                                   item.get('declared_by') or item.get('role')))
        # ⚠⚠⚥ **§5.113：kos 的存在性【不在这里测】** ——
        #   ⚠ **它由【fuel 报告】给出**（⚠ **那已经是【有界读】的结果**）
        #   ⇒ ⇒ **这里不再重复 stat**（⚠ **省三次子进程**）
        entry['paths'] = []
    else:
        for raw in spec['paths']:
            candidates.append((_expand_under_home(raw, home),
                               '台账声明的落点'))
        # ⚠⚠⚥ **§5.113：落点在不在【必须有界】** ——
        #   ⚠ **`stat()` 也会挂**（⚠ **失效的外置卷**）
        #   ⇒ ⇒ ⚠ **「读超时」不许折成 `False`**（⚠ **那会把「读不到」说成「不在」**）
        #   ⇒ ⇒ ⚠ **⇒ 超时 ⇒ `exists` 是 `None`（不可判）**
        kinds = {}
        for p, _d in candidates:
            kinds[p] = _bounded_exists(p, spec['kind'], timeout=timeout)
        entry['paths'] = [{'path': p, 'declared_by': d,
                           'exists': kinds.get(p)}
                          for p, d in candidates]
    if spec['kind'] == 'kos_index':
        # ⚠⚠⚥ **kos 的燃料 = 已有 fuel 报告的判定**（不重写）
        verdict = (fuel_report or {}).get('verdict') or FUEL_VERDICT_UNRESOLVABLE
        entry['count'] = (fuel_report or {}).get('documents')
        entry['paths'] = [{'path': it.get('path'),
                           'declared_by': it.get('declared_by') or it.get('role'),
                           'exists': bool(it.get('exists')),
                           'state': (it.get('reading') or {}).get('state')}
                          for it in (fuel_report or {}).get('indexes') or []]
        if verdict == FUEL_VERDICT_SOME:
            entry['state'] = 'READ'
            entry['fuel'] = 'HAS_FUEL'
        elif verdict == FUEL_VERDICT_NONE:
            entry['state'] = 'READ'
            entry['fuel'] = 'NO_FUEL'
        elif any(p.get('exists') for p in entry['paths']):
            entry['state'] = 'UNREADABLE'
            entry['fuel'] = 'UNRESOLVABLE'
        else:
            entry['state'] = 'ABSENT'
            entry['fuel'] = 'NO_STORAGE'
        entry['detail'] = (fuel_report or {}).get('detail') or ''
        return entry

    existing = [(p, d) for p, d in candidates if kinds.get(p) is True]
    if not existing:
        # ⚠⚠⚥ **§5.113：「读不到」与「不在」不是一回事** ⇒ ⇒ **分开说**
        if any(item.get('exists') is None for item in entry['paths']):
            entry['state'] = 'UNREADABLE'
            entry['fuel'] = 'UNRESOLVABLE'
            entry['detail'] = ('落点【读不到】（⚠ 超时 ⇒ 不可判）'
                               '—— ⚠ **不是「连东西都没有」**')
            return entry
        entry['detail'] = '落点都不在（⚠ **不是「没内容」，是「连东西都没有」**）'
        return entry

    total = 0
    found_any = False
    details = []
    for path, declared_by in existing:
        if spec['kind'] == 'sqlite':
            reading = _sqlite_content_count(path, spec.get('tables') or (),
                                            timeout=timeout)
        else:
            reading = _dataset_content_count(path, timeout=timeout)
        details.append('%s → %s / %s'
                       % (path, reading['state'], reading['detail']))
        if reading['state'] == 'READ':
            found_any = True
            total += reading['count'] or 0
            if reading.get('bytes') is not None:
                entry['bytes'] = (entry['bytes'] or 0) + reading['bytes']
    entry['count'] = total
    entry['detail'] = '；'.join(details)
    if not found_any:
        entry['state'] = 'UNREADABLE'
        entry['fuel'] = 'UNRESOLVABLE'
        entry['detail'] += ' ⇒ **不可判**（≠ 没有内容）'
    elif total > 0:
        entry['state'] = 'READ'
        entry['fuel'] = 'HAS_FUEL'
    else:
        entry['state'] = 'READ'
        entry['fuel'] = 'NO_FUEL'
        entry['detail'] += ' ⇒ **读到了，但是空的**'
    return entry


def build_recall_entries_report(mcp_servers=None, mcp_envs=None, environ=None,
                                home=None, control_path=None, fuel_report=None,
                                timeout=None):
    """**统一召回入口对账**（§5.87）—— **同一把尺子**量四个入口。"""
    home = os.path.expanduser('~') if home is None else home
    environ = os.environ if environ is None else environ
    mcp_servers = set(mcp_servers or ())
    entries = []
    for spec in RECALL_ENTRY_SPECS:
        entry = measure_recall_entry(spec, mcp_envs=mcp_envs, environ=environ,
                                     home=home, control_path=control_path,
                                     fuel_report=fuel_report, timeout=timeout)
        entry['registered'] = spec['id'] in mcp_servers
        entries.append(entry)

    registered = [e for e in entries if e['registered']]
    summary = {
        'entries_total': len(entries),
        'registered': len(registered),
        'present': sum(1 for e in entries
                       if e['state'] in ('READ', 'UNREADABLE')),
        'fueled': sum(1 for e in entries if e['fuel'] == 'HAS_FUEL'),
        'no_fuel': sum(1 for e in entries if e['fuel'] == 'NO_FUEL'),
        'no_storage': sum(1 for e in entries if e['fuel'] == 'NO_STORAGE'),
        'unresolved': sum(1 for e in entries if e['fuel'] == 'UNRESOLVABLE'),
        'registered_without_fuel': sum(
            1 for e in registered if e['fuel'] != 'HAS_FUEL'),
    }
    if summary['unresolved']:
        verdict = 'PARTIAL'
    elif summary['fueled'] == len(registered) and registered:
        verdict = 'ALL_FUELLED'
    elif summary['fueled']:
        verdict = 'PARTIAL'
    else:
        verdict = 'NONE_FUELLED'
    out = {
        'measured_from': measured_from(),
        'machine_id': machine_id(),
        'entries': entries,
        'summary': summary,
        'verdict': verdict,
        'detail': ('注册 %d / %d 个入口；**有燃料 %d 个**（空壳 %d · 落点不在 %d · 不可判 %d）'
                   % (summary['registered'], summary['entries_total'],
                      summary['fueled'], summary['no_fuel'],
                      summary['no_storage'], summary['unresolved'])),
    }
    return out


def print_entries(report):
    """**统一召回入口**（§5.87）—— 人读的段落。"""
    print('统一召回入口（§5.87 · 同一把尺子：有没有可召回的内容）')
    summary = report.get('summary') or {}
    print('  注册 %s / %s 个 · 有燃料 %s · 空壳 %s · 落点不在 %s · 不可判 %s'
          % (summary.get('registered'), summary.get('entries_total'),
             summary.get('fueled'), summary.get('no_fuel'),
             summary.get('no_storage'), summary.get('unresolved')))
    for entry in report.get('entries') or []:
        print('  · %-8s %-12s 注册=%-5s %-14s 数量=%s %s'
              % (entry.get('id'), entry.get('fuel'),
                 '是' if entry.get('registered') else '否',
                 entry.get('state'), entry.get('count'),
                 ('（%s）' % entry.get('unit')) if entry.get('count') is not None
                 else ''))
        if entry.get('detail'):
            print('      %s' % entry.get('detail'))


# --------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(
        description='记忆层只读探针：知识摄入边界 + 台账跨机对照 + 召回可执行性')
    parser.add_argument('--mode',
                        choices=('ingest', 'inventory', 'recall', 'fuel',
                                 'entries', 'all'),
                        default='all',
                        help='探针模式（默认 all）')
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--no-sizes', dest='sizes', action='store_false',
                        help='跳过体量统计（更快，但拿不到暴露体量）')
    parser.add_argument('--registry', default=None,
                        help='域注册表路径（默认从 MCP 配置解析，回落 @公共/_control）')
    parser.add_argument('--ledger', default=None,
                        help='记忆台账路径（默认 docs/MEMORY-INVENTORY.md）')
    parser.add_argument('--kos-control', default=None,
                        help='KOS 索引声明文件（默认 @驾驶舱/_control/kos-index.yaml）')
    parser.add_argument('--omostation-dir', default=None,
                        help='omostation 仓根（默认从环境变量解析，回落 ~/Workspace）')
    parser.add_argument('--seam', default=None,
                        help='执行观测文件路径（默认 <state-root>/runtime/mos/observations.jsonl）')
    parser.add_argument('--freshness-days', type=int, default=DEFAULT_FRESHNESS_DAYS,
                        help='新鲜度窗口（天）—— 超过就判「过期读数不算现状」')
    # ⚠⚠⚥⚠▣⚠▣ **§5.113：外部读的超时【可注入】** ——
    #   ⚠ **每台机器的磁盘不一样**（⚠ **MBP 的 `~/Documents` 就是挂的**）
    #   ⇒ ⇒ ⚠ **一个写死的超时值对所有机器都不对**
    #   ⇒ ⇒ ✅ **⇒ 做成参数**（⚠ **默认 15 秒**）
    parser.add_argument('--read-timeout', type=int, default=DEFAULT_READ_TIMEOUT,
                        help='每次外部读的超时秒数（默认 %d）—— 超时报「不可判」'
                             % DEFAULT_READ_TIMEOUT)
    parser.add_argument('--fail-on-unit-exposure', action='store_true',
                        help='检出单位域暴露时以退出码 2 结束（CI 用）')
    parser.add_argument('--fail-on-declaration-drift', action='store_true',
                        help='本机专属声明漂移时退出码 3')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    parser.add_argument('--plan-doc', default=None,
                        help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = parser.parse_args(argv)

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    home = os.path.expanduser('~')
    claude_json = os.path.join(home, '.claude.json')
    mcp_envs = read_claude_mcp_env(claude_json, timeout=args.read_timeout)

    registry = resolve_registry_path(home, mcp_envs, override=args.registry)
    registry = os.path.abspath(os.path.expanduser(registry))

    ledger = args.ledger or os.path.join(repo_root, 'docs', 'MEMORY-INVENTORY.md')
    ledger = os.path.abspath(os.path.expanduser(ledger))

    payload = {'mode': args.mode, 'generated_by': 'scripts/memory_layer_probe.py'}

    if args.mode in ('ingest', 'all'):
        payload['ingest'] = build_ingest_report(registry, mcp_envs, os.environ,
                                                args.sizes,
                                                timeout=args.read_timeout)
    if args.mode in ('inventory', 'all'):
        payload['inventory'] = build_inventory_report(ledger, args.sizes,
                                                      timeout=args.read_timeout)
    if args.mode in ('recall', 'all'):
        payload['recall'] = build_recall_report(
            root=args.omostation_dir, seam_path=args.seam,
            environ=os.environ, freshness_days=args.freshness_days)
    # ⚠⚠⚥⚠▣⚠▣ **§5.87：kos 的燃料判定来自【已有的 fuel 段】**
    #   ⇒ ⇒ **一份实现，两个去处**（推广规则第二百一十版）
    #   ⇒ ⇒ ⚠ **所以 fuel 必须先算**，entries 才能引用它
    if args.mode in ('fuel', 'entries', 'all'):
        control = args.kos_control or os.path.join(home, DEFAULT_L4_CONTROL_RELPATH)
        payload['fuel'] = build_index_fuel_report(
            mcp_envs=mcp_envs, environ=os.environ,
            control_path=os.path.abspath(os.path.expanduser(control)), home=home,
            timeout=args.read_timeout)
    if args.mode in ('entries', 'all'):
        payload['entries'] = build_recall_entries_report(
            mcp_servers=read_mcp_server_names(claude_json),
            mcp_envs=mcp_envs, environ=os.environ, home=home,
            control_path=os.path.abspath(os.path.expanduser(
                args.kos_control or os.path.join(home,
                                                 DEFAULT_L4_CONTROL_RELPATH))),
            fuel_report=payload.get('fuel'), timeout=args.read_timeout)

    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    payload['provenance'] = provenance()
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠⚥ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    payload['declared_vs_measured'] = declared_section(payload, plan_doc)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        if 'ingest' in payload:
            print_ingest(payload['ingest'])
            print()
        if 'inventory' in payload:
            print_inventory(payload['inventory'])
            print()
        if 'recall' in payload:
            print_recall(payload['recall'])
            print()
        if 'fuel' in payload:
            print_fuel(payload['fuel'])
            print()
        if 'entries' in payload:
            print_entries(payload['entries'])
        # ⚠⚠⚥⚠▣⚠▣ **§5.85：第 14 面进报告层**（规则第二百一十四版：判红要看得见原因）
        #   ⚠ **本探针没有 render()**（它是一组 print_*）⇒ ⇒ **这里单独打一段**
        for _line in _dvm.render_declared_section(
                payload.get('declared_vs_measured'),
                '方案声明 vs 本机读数（§5.85）'):
            print(_line)

    if args.fail_on_unit_exposure and payload.get('ingest', {}).get('unit_exposed'):
        print('\n! 检出单位域资料落在个人检索层覆盖范围内（退出码 2）')
        return 2
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            payload.get('declared_vs_measured')):
        print('本机声明漂移: %s' %
              payload['declared_vs_measured'].get('detail'), file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""方案自审探针：给**方案文档自己**做「声明 vs 执行」对账。

这一轮反复出现的病是「**声明与执行之间的缝隙从未被当作验收对象**」。
到目前为止，这个规律都用在**别的系统**上：卡片、kems、策展、agent cell、
记忆层。本探针把它用在**方案自身** —— 因为方案里写满了会腐的数字：

  * 「合同测试 36 → **84 项**」—— 数字会变，写进文档就开始腐
  * 「退出码 4 / 5 / 6」—— 探针源码改了，文档还写着旧码
  * 「`scripts/xxx.py`」—— 引用的文件可能根本不存在
  * §4 的九个角度 —— **正文里一个探针都没引用**，读数全在后面的订正小节里

本探针做八件事：

  ① **引用存在性** —— `AGENTS.md`（本仓运行契约登记表）里提到的每个本仓
     `scripts/*.py` / `tests/*.py`，实际存在吗？
  ② **登记完整性** —— 本仓每个 `scripts/*_probe.py`，在 `AGENTS.md` 里
     **有没有登记**？没登记 = 存在但没人知道怎么用的**幽灵能力**。
  ③ **数字对账** —— 方案声明的「N 项合同测试」与测试文件里的实际项数一致吗？
     特别盯**说多了**的（`overstated`）：那说明有人删了测试或探针退化了。
  ④ **退出码对账** —— 声明的「退出码 N」在探针源码里真的存在吗？
  ⑤ **角度覆盖度** —— §4 的十个角度，各自有没有配只读探针？
     **没有的列出来** —— 那是「只有文字声明、没有机器可判读数」的缺口。
  ⑥ **§0.1 一页底片一致性** —— 那是**唯一会被人整页读**的一页（§5.29）。
  ⑦ **§2 假设层 / §6 bet 层** —— 当前口径区不止一个（§5.31）。
  ⑧ **§9 行动页一致性** —— 那是**用户唯一会照着做的入口**（§5.32）。

**归属规则**：声明散落在散文里，靠行内提及不可靠。本探针用
**「同小节内最近一次提到的探针」**来归属（行内有提及就用行内的），
并给每条声明标注**置信度**，方便人复核。

**只读**：只读文档与源码文本，**不执行任何被检查的脚本、不跑测试、不写任何文件**。
测试项数用**静态计数**（数 `def test_`）—— 继承来的 test 方法数不出来，
所以报的是**静态下界**，如实标注。

用法：
    python3 scripts/plan_coverage_probe.py
    python3 scripts/plan_coverage_probe.py --json
    python3 scripts/plan_coverage_probe.py --fail-on-plan-drift   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-plan-drift` 且方案/契约与实物有漂移。
3 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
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

# ⚠⚠⚥⚠▣⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
#   ⚠⚠⚥⚠▣⚠▣ **而本探针是【方案自审】那一侧** ⇒ ⇒ ⚠ **它核的是「总览页与明细的同步度」**
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「总览页与明细的同步度」那行** ——
    #   ⚠ **「每行追得到自己的 §5.x」** ⇒ ⇒ **行数是清单型 ⇒ 折成计数**（§5.83）
    'sheet.rows_without_trace': ('summary', 'sheet_rows_without_trace'),
    'sheet.missing_angles': ('summary', 'sheet_missing_angles'),
    'sheet.probe_count_mismatched': ('summary', 'sheet_probe_count_mismatched'),
}


def declared_section(data, plan_path=None):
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
        {'summary': data.get('summary') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)

# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：声明的解析走【共享实现】** ——
#   ⚠ **不许在这里再写一份正则** —— 那就是 §5.78 那个病（两份实现必然分叉）
#   ⇒ ⇒ ✅ **与探针侧用的是同一份字节**（推广规则第二百一十版）
from _declared_vs_measured import (  # noqa: E402  —— §5.84 的唯一真源
    parse_declared_claims, plan_declaration_zone, declared_metric_paths,
    # ⚠⚠⚥⚠⚣ **§5.109：「不可判」这个声明取值（⚠ **一份真源，不许别处再写字面量**）**
    UNDECIDABLE_VALUE,
    # ⚠⚠⚥ **§5.85：声明去重**（同一份声明只算一次 ⇒ 计数口径自洽）
    dedupe_declarations,
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：认领归属图**（路径 → 认领它的探针）——
    #   ⚠ **§5.84 的「认领关系」只算了并集** ⇒ ⇒ ⚠ **两个探针认领同一个路径名查不出来**
    #   ⇒ ⇒ ⚠⚠⚥ **而那会造成「静默的错配」** ⇒ ⇒ ✅ **所以要一张归属图**（§7 ⑫）
    declared_metric_claim_map,
)

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN_DOC = 'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'
AGENTS_DOC = 'AGENTS.md'

# ── 文档里各种「声明」的抽取 ──────────────────────────────────
# 本仓平铺路径（**不含子目录**）—— 跨仓引用（如 omostation 的
# `projects/runtime/scripts/...`）不能机器判定，故不纳入核对范围
SCRIPT_REF_RE = re.compile(r'(?<![\w/])scripts/[A-Za-z0-9_.-]+\.py')
TEST_REF_RE = re.compile(r'(?<![\w/])tests/[A-Za-z0-9_.-]+\.py')
PROBE_NAME_RE = re.compile(r'(?<![\w])(?!test_)([a-z][a-z0-9_]*_probe)\b')
HEADING_RE = re.compile(r'^(#{2,4})\s+(.+?)\s*$', re.M)
TOP_BULLET_RE = re.compile(r'^-\s')
ANGLE_HEADING_RE = re.compile(r'^###\s+(4\.\d+)\s+(.+?)\s*$', re.M)
# 「N 项合同测试」类声明 —— 只认明确挂在「测试」上的数字；
# 「全量 456 项全绿」这种**总体计数**不算某个探针的声明
CLAIM_PATTERNS = (
    re.compile(r'(\d+)\s*项合同测试'),
    re.compile(r'合同测试\s*(\d+)\s*→\s*\**(\d+)\s*项'),
    re.compile(r'(\d+)\s*→\s*\**(\d+)\s*项'),
    re.compile(r'合同测试\s*\**\s*(\d+)\s*\**\s*项'),
    re.compile(r'测试\s*(\d+)\s*→\s*\**(\d+)\s*项'),
)
MODULE_TEST_REF_RE = re.compile(
    r'(?<![\w.])tests\.([A-Za-z_][A-Za-z0-9_]*)\b')
MODULE_CURRENT_COUNT_RE = re.compile(
    r'当前\s*\**\s*(\d+)\s*\**\s*项')
MODULE_COUNT_RE = re.compile(r'(?:当前\s*)?\**\s*(\d+)\s*\**\s*项')
MODULE_SUBSET_COUNT_RE = re.compile(
    r'(?:其中|包括|包含)\s+(?:`?)([A-Za-z_][A-Za-z0-9_]*)(?:`?)\s+合同\s*\**\s*'
    r'(\d+)\s*\**\s*项')
EXIT_CODE_RE = re.compile(r'退出码\s*\**\s*(\d+(?:\s*/\s*\d+)*)')
EVIDENCE_TAGS = ('[已验证]', '[设计]', '[待核]', '[用户陈述]')

# ── §0.1「一页底片」一致性 ─────────────────────────────────────
# §0.1 是**唯一会被人整页读**的方案内容 —— 它落后了没人会发现：
# §5.1–§5.28 有逐项留痕，§0.1 却可能停在三波之前（本轮实测：就是）。
SHEET_HEADING_RE = re.compile(r'^###\s+0\.1\b', re.M)
SECTION5_RE = re.compile(r'^###\s+(5\.\d+)\s+(.+?)\s*$', re.M)
SUBSECTION_RE = re.compile(
    r'^(#{4,5})\s+([①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮])'
    r'(?:[.](\d+)|-(\d+)|′|之二)?[^\n]*', re.M)
NESTED_LABEL_RE = re.compile(
    r'^#{4,5}\s+[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮][①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮]\s')
STRUCTURE_HEADING_RE = re.compile(r'^(#{3,5})\s+(.+?)\s*$', re.M)
# ⚠⚠⚥⚠▣ **§5.103：历史豁免清零** —— ⚠ **上游 PR #169 的决定**：
# ⚠ **「章节号唯一性」不再留后门** ⇒ ⇒ ⚠ **真实历史重号已在本波复位**
# ⚠ ⇒ ⇒ ✅ **表还在（兼容上游 API ＋ 允许测试注入）· 但默认是空的**。
SECTION5_DUPLICATE_EXEMPTIONS = frozenset()
# §0.1 的角度行：`| **§4.5 集群 bot** | 一句话读数 | 判定 |`
SHEET_ROW_RE = re.compile(r'^\|\s*\*\*§\s*4\.(\d+)[^|]*\*\*\s*\|(.*)$', re.M)
# ⚠⚠⚠⚠⚠⚠ **§0.1「一页底片」的体量上限**（§5.81 新增）
#
#   ⚠ **为什么要有这个**：§0.1 是**给「还没完全想清楚」的读者准备的那一页**
#   ⇒ ⇒ **它一旦长到几千字，这一页就没有读者了**
#   ⇒ ⇒ ⚠ **而它是被「就地追加」长大的** —— 每来一波，就把那一波的**订正史**
#   ⇒ ⇒ **全塞进同一个表格单元** ⇒ ⇒ **线性增长** ⇒ ⇒ **它自己成了那个「会腐的东西」**
#   ⇒ ⇒ ⚠⚠⚠ **实测（§5.81）**：**模型那一行的「一句话读数」是 5460 字符 / 19 个分句**
#   ⇒ ⇒ **整页读数列合计 11066 字符** ⇒ ⇒ **「一页」已经名不副实**
#   ⇒ ⇒ ✅ **所以「一页」从此有可机检的含义**：**每行的读数列不得超过这个上限**
#   ⇒ ⇒ ⇒ **细节回 §5.x（那里本来就有）⇒ 压缩是去重，不是丢信息**
#
#   ⚠ **为什么只量「读数列」而不是整行**：判定列是**结论**，本来就该短；
#   **角度名列**是导航。**只有「读数列」会变成过程记录的堆放处** ⇒ ⇒ 只量它。
SHEET_ROW_MAX_CHARS = 420

# ⚠⚠⚥⚠▣⚠▣ **§5.88：§0.1 的「机检」列** ——
#   ⚠ **为什么要有这一列**：§0.1 是**唯一会被人整页读**的一页
#   ⇒ ⇒ ⚠ **而它的读数列是【散文】** ⇒ ⇒ ⚠ **散文里的数字没有任何判据会核对**
#   ⇒ ⇒ ⚠⚠⚥ **实测（§5.88 底片逐行复核）：两处已腐** ——
#   ⚠ **§4.4 的「MBP 19 台」**（§5.60 在 10-24 就测出订正、**从没回填**）
#   ⚠ **§4.8 的「363 未证 / 7.4%」**（§5.84 在 10-24 就测出订正、**从没回填**）
#   ⇒ ⇒ ⚠ **根因不是「人忘了改」，是「改了也没人知道要改」**
#   ⇒ ⇒ ✅ **所以这一列把每个角度的关键数写成【可核对的声明】**
#   ⇒ ⇒ 📌 **与 §7 的写法一致**（§7 的〔机检〕也在自己的列里，不塞进「现在」列）
#   ⇒ ⇒ ⚠ **声明只认整数**（§5.84）⇒ ⇒ **百分比与分数留在散文里**
SHEET_MACHINE_HEADER = '机检'

# ⚠⚠⚥⚠▣⚠▣ **§5.116：外来章节号必须带来源标注** ——
#   ⚠ **推广规则第二十三版：「同名」不等于「同一个东西」**
#   ⚠ **实测（§5.102 ② 登记的那一笔）：§5.94 的 ③ 表把【Studio 族】的节号引进来了**
#   ⇒ ⇒ ⚠ **读者在本文档里找 §5.88 ⇒ 找到的是完全另一件事**
#   ⇒ ⇒ ✅ **⇒ 外来号一律写成「来源名 §号」**（⚠ 下面这份清单就是「哪一族」的登记）
FOREIGN_SECTION_SOURCES = {
    'Studio': 'Studio 族的过程节编号（release builder · fresh manifest · '
              '`--review-for` · symlink 检查 …）',
    '蓝图': '蓝图文档 = `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md`',
    '2026-08-25-y1-value-loop-phase.md': '蓝图文档（⚠ 写全名时用这个）',
    'MEMORY-INVENTORY.md': '记忆台账文档（`docs/MEMORY-INVENTORY.md`）',
    'DOMAIN-META-MODEL.md': '域权威分层模型（`~/Documents/@公共/_control/`）',
}
FOREIGN_SECTION_REF_RE = re.compile(r'§\s?(\d+(?:\.\d+)*)')
CJK_IDEOGRAPH_RE = re.compile(r'[\u4e00-\u9fff]')
# ⚠⚠⚥⚠▣ **「紧邻」的第二个条件：间隔不许太长** ——
#   ⚠ **只查「夹汉字」是不够的** ⇒ ⇒ ⚠ **一整段纯拉丁文本夹在中间时，
#   那个来源名配到的号其实是【另一句】的号** ⇒ ⇒ **⇒ 必须有间隔上限**
#   ⇒ ⇒ ⚠ **实测最长合法间隔 = 10 字符**
#     （⚠ `DOMAIN-META-MODEL.md` §3.4 / ⚠ `蓝图（…）§2.2`）
#   ⇒ ⇒ ✅ **上限取 30（3 倍余量）**
#     ⇒ ⇒ ⚠ **窗口宁紧勿松**（⚠ **假绿比假红更贵** —— ⚠ 「假绿优先堵」）
#     ⇒ ⇒ ⚠ **实测反例：间隔 40 时 ⇒ 来源名配到了【上一句】的号**
FOREIGN_SOURCE_MAX_GAP = 30
ANGLE_REF_RE = re.compile(r'§\s*4\.(\d+)')
SECTION5_REF_RE = re.compile(r'§\s*(5\.\d+)')
# 「N 个探针」「N 个只读探针」—— 数字可以是阿拉伯或中文
# ⚠⚠⚠ **序数不是计数**（§5.60 实测踩到）：
#   「**第二**个探针上复发」里的「二个探针」是**序数**（指第 2 个），
#   **不是**「声明有 2 个探针」⇒ 原正则把它当计数 ⇒ **假红**。
#   ⇒ 前面带「第」的**排除掉**。
# ⚠ **反向检查**：「第 13 个探针」也**不是**计数声明（它指某一个）⇒ 同样排除。
PROBE_COUNT_RE = re.compile(
    r'(?<!第)([0-9]+|[一二三四五六七八九十]+)\s*个\s*(?:只读)?探针')
CN_DIGITS = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
             '六': 6, '七': 7, '八': 8, '九': 9}
SHEET_ANGLES = ('4.1', '4.2', '4.3', '4.4', '4.5',
                 '4.6', '4.7', '4.8', '4.9', '4.10')
# ⚠⚠⚠ **测量时刻戳**（§5.58）—— §0.1 的每个角度行都必须带一个。
# ⚠ **必须带日期** —— 只写「measured_from」三个字而没有日期，等于没写。
MEASURED_FROM_RE = re.compile(r'measured_from[`\s]*(\d{4}-\d{2}-\d{2})')
# ⚠⚠⚠ ⑤ **窗口词必须带窗口定义**（§5.59）——
#   §5.42 已经立了「**两层端到端成功率必须分开报**」（日历窗 vs 真滚动窗），
#   并点名「**老标签「近 24h」指的其实是日历窗**」——
#   ⇒ 可 §0.1 那一页一直还在写「**近 24h 端到端成功率 98/653 = 15.0%**」
#   ⇒ 读者拿它跟 §7 的「真滚动 24h = 14/815 = 1.7%」比 ⇒ **看着矛盾，其实口径不同**。
#   ⇒ ⇒ **「近 24h」这种不带窗口定义的写法，在 §0.1 上判红**。
UNDEFINED_WINDOW_RE = re.compile(r'近\s*24\s*[hH]')
WINDOW_DEFINED_RE = re.compile(
    r'(日历窗|真滚动|滚动窗|rolling_24h|calendar_from|窗口起点|窗口定义)')
# ⚠⚠⚠ ⑥ **「不可判」必须分清两种原因**（§5.60）——
#   §5.60 实测：同一台机器、同一个文件，
#   用系统 `python3`（3.9，无 tomllib）⇒ **`NO_TOMLLIB`**（**尺子问题**），
#   用 `python3.13` ⇒ **`READ` / 6 条**（**数据问题**：文件真在）。
#   ⇒ 两者混为一谈 ⇒ **静默降级** ⇒ 一份「看着完整、其实缺了一整层」的读数，
#     而**没有任何一个退出码会告诉你**。
#   ⇒ ⇒ **§0.1 上写「不可判」必须写清是哪一种**：
#     **尺子问题**（工具不行：解释器/依赖/权限）vs **数据问题**（东西不在）。
UNDECIDABLE_RE = re.compile(r'不可判')
# ⚠ 判据词表必须**宽到能覆盖真实的写法**、**窄到不能糊弄**：
#   「尺子」侧：工具/解释器/依赖/版本/权限/读不到这一层本身
#   「数据」侧：文件不存在/目录不存在/该台机器上没这个/缺这条声明
UNDECIDABLE_CAUSE_RE = re.compile(
    r'(尺子|工具|解释器|tomllib|NO_TOMLLIB|依赖|版本|权限'
    r'|文件不存在|目录不存在|不存在|没这个|缺这条|缺这个'
    r'|UNDECIDED|UNREADABLE|MISSING|NO_SOURCE|NO_TOMLLIB'
    r'|不可读|未锚定|读不到这一层)')

# ── §2 拍板层 / §6 bet 层 ────────────────────────────────────────
# §0.1 之外，方案里还有两层「当前口径区」：
# **§2 的四项拍板**（工作假设）与 **§6 的五个 bet**（验收判据）。
# ⚠ 它们同样会腐 —— §5.27/§5.28 已经推翻了其中几条（见 §5.31）。
ASSUMPTION_ROW_RE = re.compile(r'^\|\s*\*\*(A\d+)\*\*\s*\|(.*)$', re.M)
BET_ROW_RE = re.compile(r'^\|\s*\*\*(B\d+)\*\*\s*\|(.*)$', re.M)
ANGLE_COUNT_RE = re.compile(
    r'([0-9]+|[一二三四五六七八九十]+)\s*(?:个)?\s*角度')
CURRENT_ZONES = (
    ('§0.1', r'^###\s+0\.1\b', r'^##\s'),
    ('§2', r'^##\s+2\.', r'^##\s+3\.'),
    ('§6', r'^##\s+6\.', r'^##\s+7\.'),
    ('§7', r'^##\s+7\.', r'^##\s+8\.'),
    ('§10', r'^##\s+10\.', r'^##\s+11\.'),
)

# ⚠⚠⚠⚠⚠⚠ **登记必须【独占一行】**（§5.82）
#
# ⚠⚠⚠⚠⚠ **为什么加这条约束**（§5.82 的实测 —— 一个假红）：
#   登记语法是 `<!-- retracted: 关键词 -->`。
#   ⚠ **而方案文档里讲解这个机制时，必然要写出这个语法本身**
#   ⇒ ⇒ ⚠⚠⚠ **那一行就成了一条「登记」** ⇒ ⇒ ⚠⚠⚠ **关键词被当成了「文档里的一句散文」**
#   ⇒ ⇒ ⚠⚠⚠ **本波实测**：§5.81 表格里那句示例 ⇒ 关键词 = `关键词`
#   ⇒ ⇒ **同理，行内写 `<!-- retracted: -->`（空关键词）⇒ 关键词 = 一个空格**
#   ⇒ ⇒ ⚠⚠⚠ **而一个空格匹配整个文档 ⇒ 「有残留」⇒ 假红**
#   ⇒ ⇒ ⇒ **所以：登记必须是【独占一行的注释】**（行内出现的一律是散文/示例，不算登记）
#
# ⚠⚠⚠ **而【独占一行、关键词却是空的】⇒ 那是写错了** ⇒ ⇒ **报出来**
#   ⇒ ⇒ **不知道该核什么 ⇒ 不可判**（不是「一致」—— 规则第二百零八版同族）
RETRACTION_MARK_LINE_RE = re.compile(
    r'^[ \t]*<!--[ \t]*retracted:[ \t]*(?P<kw>.+?)[ \t]*-->[ \t]*$', re.M)

# ⚠⚠⚠ **撤回检查扫哪几个区**（§5.82：把 §0.1 也纳入）
#
# ⚠⚠⚠⚠⚠ **为什么每条都要写「起点正则 + 终点正则」** ——
#   这是本波**自己引入的**一个假绿缺口（§5.82 审计时当场发现）：
#   ⚠ **原来用 `re.search(start + '.*?(?=' + end + ')')`** ——
#   ⚠ **终点锚点找不到时，整段匹配失败 ⇒ 那一区被【静默跳过】**
#   ⚠ ⇒ ⇒ 而 detail 仍然写「当前口径区（§0.1/§9/§10/§11）没有残留」
#   ⚠ ⇒ ⇒ **它没扫过，却说它扫过了** ⇒ ⇒ **假绿**（规则第二百零七版同族）
#   ⚠ ⇒ ⇒ ✅ **现在分成三种情况，不许混**：
#   ① **起点找不到** ⇒ **这一节不存在**（文档里压根没这一节）
#      ⇒ ⇒ **不是矛盾**（没什么可矛盾的）⇒ ⇒ **不判红**；
#   ② **起点找得到、终点找不到** ⇒ **这一节【切不干净】**
#      ⇒ ⇒ **切出来的是别的内容**（可能把 §5.x 过程记录也扫进去 ⇒ 假红）
#      ⇒ ⇒ **不可判**（§5.60：读不到 ≠ 一致）；
#   ③ **起终点都找得到** ⇒ **这一节被完整扫过**。
#
# ⚠ **§11 的终点允许到文件末尾**（`eof_ok`）—— 它是最后一节。
#   ⚠ 但终点用「下一个 `## ` 标题」而不是写死 §12 ⇒ **多一节也不会被扫进来**。
RETRACTION_ZONES = (
    ('§0.1', r'^###\s+0\.1\b', r'^##\s', False),
    ('§9', r'^##\s+9\.', r'^##\s+10\.', False),
    ('§10', r'^##\s+10\.', r'^##\s+11\.', False),
    ('§11', r'^##\s+11\.', r'^##\s', True),
)

# ⚠⚠⚠⚠⚠ **§7「重跑锚点」列**（§5.83）——
#   ⚠ **每个「现在」格子的数字，都要能回答「它能不能重跑核对」** ⇒ ⇒
#   ⚠ **三个标签**：已接（已接上〔机检〕声明）· 可接（有探针能读、尚未接线）· 不可接（接不了）
#   ⚠⚠⚠ **「不可接」必须写原因** ⇒ ⇒ **隐形腐格子被点名**（而不是默默腐着）
#   ⚠ **标签后面的附注随标签而变**：已接/可接 ⇒ 必须带 `measured_from YYYY-MM-DD`
#   （⚠ **这个数是哪天量的**）；不可接 ⇒ 写原因（⚠ **不许空着**）
ANCHOR_LABEL_RE = re.compile(r'^(?P<label>已接|可接|不可接)(?:\s*·\s*(?P<note>.*))?$')
# ⚠⚠⚥⚠▣⚠▣ **§5.86：「不可接」的理由不许【只是那一个含糊词】** ——
#   ⚠ **推广规则第二百四十五版**：「时变」两个字把四种完全不同的缺口混成了一个
#   ⚠ ⇒ ⇒ **读者无法判断该做什么** ⇒ ⇒ ⚠ **那行就白写了**
#   ⚠⚠⚥ **判据是【整段等值】，不是包含** ⇒ ⇒
#   ⚠ **「不只因为『时变』—— 是【没有聚合角色】」这种行必须放过**
#   ⚠ **括注可以跟着含糊词一起出现**（「时变（计时 ⇒ 每轮都不同）」一样不合格）
VAGUE_ONLY_REASON_RE = re.compile(
    r'^(?:时变|未测|未知|暂无|待定|不可测|每天变|会变|不固定)'
    r'(?:\s*[（(][^）)]*[）)])?$')
ANCHOR_DECL_RE = re.compile(r'〔机检\s')
ANCHOR_TS_RE = re.compile(r'measured_from\s+\d{4}-\d{2}-\d{2}')

# ── §9「行动页」一致性 ───────────────────────────────────────────
# §9 是**用户唯一会照着做的入口**：它把「现在要点哪些头」指向
# `tasks/USER-ACTIONS.md` 里的条目编号。**它自己也会腐** ——
# 本轮实测：它停在 #31（§5.28–§5.31 又产生了 5 条），
# 抬头还写着「九角度」（§4.10 家庭域加进来之后）。
ACTIONS_DOC = 'tasks/USER-ACTIONS.md'
# USER-ACTIONS 的条目行：`- [ ] **14. 标题**`（勾选态 ＋ 编号）
ACTION_ITEM_RE = re.compile(r'^- \[([ xX])\] \*\*([0-9]+[a-z]?)\.', re.M)
# §9 正文里引用条目编号：`#14`。
# ⚠ **边界必须严** —— 全文扫裸数字会误抓「12 张 → 7 件事」「73–75 °C」
# 「§5.19」「W0-5」这类东西（推广规则第二十四版的同族问题）。
# ⚠ 位数上限 **3**（条目编号真实上限远小于此）—— 再宽就会把
# 「2026-10-23」这种日期切出来当编号（`\d{1,4}` 切不出 4 位纯数字，
# 切 3 位时下一位是数字 ⇒ `\b` 不成立 ⇒ 安全）。
ACTION_REF_RE = re.compile(r'(?<![\w/#.-])#(\d{1,3}[a-z]?)(?![\w.-])')
# 声明行里的**裸编号**（`9b` 没写 `#`）—— 只在 USER-ACTIONS 声明行里取
ACTION_BARE_REF_RE = re.compile(r'(?<![\w/#.-])(\d{1,3}[a-z]?)(?![\w.-])')
UA_DECL_RE = re.compile(r'tasks/USER-ACTIONS\.md')
# §9 标题里的「N 件事」
ACTION_COUNT_RE = re.compile(r'([一二三四五六七八九十]+)\s*件')
# §9 的顶层编号条目（`1. …`；缩进的子项不算）
TOP_NUMBERED_RE = re.compile(r'^(\d+)\.\s', re.M)
# §9 的刷新说明块 ＝ 标题后**第一个 blockquote 块**（声明处，不是散文）
SECTION9_RE = re.compile(r'^##\s+9\..*?(?=^##\s+10\.)', re.M | re.S)

# ── §7 度量表 / §8 负向清单 ───────────────────────────────────────
# §7 是**度量的当前口径区**，§8 是**负向清单** —— 两者此前**都没有机检**：
# §0.1 / §2 / §6 / §9 都接上了，唯独这两页还是纯手写（§5.35 实测）。
#
# ⚠ **本段刻意不查「数字对不对」** —— 那得拿探针实测值来比，而 CI runner 上
#   那些读数**必然不同**（路径 / 主机 / 环境都不一样）⇒ 那是恒红，
#   不是检查（推广规则第三十四版：恒真的判据不是检查，是安慰）。
#   ⇒ 只查**结构与出处**：这一行能不能追到一个**真实存在的**权威。
# §7 的行数声明：「本表 **22 行**」
METRICS_ROWCOUNT_RE = re.compile(r'本表[^。\n]{0,24}?(\d+)\s*\**\s*行')
# §7 负向指标的五个词 —— 每个都必须能在 §8 找到对应的**禁止条款**
#   （否则负向指标就是**空的**：没人约束 ⇒ 它连「零」都算不上）
NEGATIVE_METRIC_TERMS = ('文档', 'ADR', '台账', 'bet', '治理表格')
# 「不做」列必须是否定句 —— 写反了就成了一条**要做的**事
NEGATION_RE = re.compile(r'^\s*\**\s*(不|勿|别|禁|拒绝)')
# 仓库里的文档锚点（`DOC-LAYERS.md` / `AGENTS.md`）
DOC_ANCHOR_RE = re.compile(r'(?<![\w-])([A-Za-z0-9_\-]+\.md)\b')
# 方案章节锚点：`§4.4` / `§10` / `§5.27`
PLAN_SECTION_REF_RE = re.compile(r'§\s*(\d+(?:\.\d+)*)')

# ── §0.1 ↔ §9「三件事」收敛对账（§5.38）──────────────────────────────
# §0.1 说「十个角度收敛成三件事」，并给出「于是：只做这三件」的表；
# §9 第 1 项说「点头只做这三件」，并列出 ①②③。
# ⚠ 这两处**从来没有对过账** —— §5.32 的 §9 段只查「§9 引用了哪些编号」，
#   不查「§0.1 的收敛数与 §9 列出的条数是不是同一批」。
# ⇒ 改了 §0.1 的表却忘了改 §9（或者反过来）＝ **两页各说各话，而两页都「看着完整」**。
# §0.1 的收敛声明：`十个角度收敛成**三件事**`
CONVERGE_DECL_RE = re.compile(r'收敛成\**\s*([一二三四五六七八九十0-9]+)\s*\**\s*件事')
# §0.1 的收敛表标题：`#### 于是：只做这三件（…）`
CONVERGE_TABLE_HEAD_RE = re.compile(
    r'^####\s+于是：只做这([一二三四五六七八九十0-9]+)件', re.M)
# §0.1 收敛表的数据行：`| **①** | 动作 | 角度 | 对应 bet / 需你点头 |`
CONVERGE_ROW_RE = re.compile(
    r'^\|\s*\*\*(①|②|③|④|⑤|⑥|⑦|⑧|⑨|⑩)\*\*\s*\|(.*)$', re.M)
# §9 第 1 项里的嵌套条目：`- **① 标题**`
CONVERGE_ITEM_RE = re.compile(
    r'^(\s+)-\s+\*\*(①|②|③|④|⑤|⑥|⑦|⑧|⑨|⑩)\s')
# 任意 bullet 行（用来给一个条目划定它的**块**边界）
BULLET_LINE_RE = re.compile(r'^(\s*)- ', re.M)
# bet 名（B1–B9）—— 只认**独立**的字母数字串，避免 `B4` 嵌在别的词里
BET_NAME_RE = re.compile(r'(?<![A-Za-z0-9])(B[1-9])(?![0-9])')
# §9 第 1 项的**收敛声称**：标题行里说「只做这三件」之类
CONVERGE_ACTION_CLAIM_RE = re.compile(
    r'(只做这?[一二三四五六七八九十0-9]+件|收敛成[一二三四五六七八九十0-9]+件)')
# 圈号 → 序号
CIRCLED_ORDER = ('①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩')

# ── `tasks/USER-ACTIONS.md` 自身 ──────────────────────────────────
# ⚠ **只查本仓自有前缀** —— `tasks/` `scripts/` `config/` `tests/`。
#   `projects/` `bin/` `docs/` 是**跨仓**（omostation / local-ops 也有），
#   `/opt/…` `/etc/…` 是**远端** ⇒ 机器判定不了，不纳入核对范围
#   （与 `AGENTS.md` 契约表同一条规则：跨仓引用不查）。
REPO_PATH_RE = re.compile(
    r'`((?:tasks|scripts|config|tests)/[A-Za-z0-9_./-]+'
    r'\.(?:md|sh|py|yaml|yml|json|txt|plist|fw))`')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def parse_bullet_blocks(text):
    """顶层 bullet → 块。块 = 一条顶层 `- ` ＋ 它的缩进子行。

    这是**唯一可靠的归属单位**：AGENTS.md 里每个探针一个条目，
    声明（项数 / 退出码）都在自己那条目里。
    """
    blocks = []
    cur = None
    for line in text.splitlines():
        if TOP_BULLET_RE.match(line):
            if cur:
                blocks.append(cur)
            cur = {'title': line[2:].strip(), 'lines': [line]}
        elif cur is not None:
            if line.startswith('  ') or not line.strip():
                cur['lines'].append(line)
            else:
                blocks.append(cur)
                cur = None
    if cur:
        blocks.append(cur)
    for b in blocks:
        b['text'] = '\n'.join(b['lines'])
    return blocks


def block_probe(block):
    """块归属的探针 = **块内第一个** `scripts/X_probe.py`。

    为什么取「第一个」而不是「全部」：策展探针的条目里**复用了**
    `scripts/memory_layer_probe.py`（域与 data_class 判定复用它）——
    若按「块内出现的所有探针」归属，策展的退出码会记到记忆层头上。
    """
    m = re.search(r'scripts/([a-z][a-z0-9_]*_probe)\.py', block['text'])
    return m.group(1) if m else None


def extract_module_claims(line):
    """抽 `tests.<module>` 后同一行挂着的静态计数声明。

    第一个通常是模块当前总数；后续「其中 … 项」是同模块的子集。
    非探针测试模块不必伪装成探针，也能进声明与实物对账。
    """
    out = []
    for m in MODULE_TEST_REF_RE.finditer(line):
        module = m.group(1)
        tail = line[m.end():m.end() + 160]
        current = MODULE_CURRENT_COUNT_RE.search(tail)
        if current:
            out.append({
                'module': module,
                'value': int(current.group(1)),
                'scope': 'module',
            })
        for count in MODULE_SUBSET_COUNT_RE.finditer(tail):
            out.append({
                'module': module,
                'scope': count.group(1),
                'value': int(count.group(2)),
            })
        if not current and not MODULE_SUBSET_COUNT_RE.search(tail):
            count = MODULE_COUNT_RE.search(tail)
            if count:
                out.append({
                    'module': module,
                    'value': int(count.group(1)),
                    'scope': 'module',
                })
    return out


def extract_claims(text):
    """抽 (声明值, 行号)。"""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        out.extend(dict(claim, line=lineno)
                   for claim in extract_module_claims(line))
        for pat in CLAIM_PATTERNS:
            m = pat.search(line)
            if not m:
                continue
            groups = [g for g in m.groups() if g is not None]
            try:
                value = int(groups[-1])
            except (TypeError, ValueError):
                continue
            out.append({'value': value, 'line': lineno})
            break
    return out


def extract_exit_codes(text):
    """抽 (退出码, 行号) —— 「退出码 2 / 3 / 5」这种**列表**要全抽出。"""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in EXIT_CODE_RE.finditer(line):
            for code_str in re.findall(r'\d+', m.group(1)):
                try:
                    code = int(code_str)
                except ValueError:
                    continue
                out.append({'code': code, 'line': lineno})
    return out


def block_line_numbers(text):
    """每个顶层 bullet 块 → 它占据的行号集合。"""
    out = []
    start = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if TOP_BULLET_RE.match(line):
            if start is not None:
                out.append((start, lineno - 1))
            start = lineno
        elif start is not None and not (line.startswith('  ') or not line.strip()):
            out.append((start, lineno - 1))
            start = None
    if start is not None:
        out.append((start, len(text.splitlines())))
    return out


def count_tests(test_path):
    """静态计数 `def test_` —— **静态下界**（继承来的方法数不出来）。"""
    text = _read(test_path)
    if text is None:
        return None
    return len(re.findall(r'^\s*def test_', text, re.M))


def count_scope_tests(test_path, scope):
    """静态计数某测试文件中 `class <scope>` 里的 `def test_`。"""
    text = _read(test_path)
    if text is None:
        return None
    match = re.search(r'^class\s+%s\b' % re.escape(scope), text, re.M)
    if not match:
        return None
    class_match = re.search(r'^(?=class\s)', text[match.start() + 1:], re.M)
    body_end = (match.start() + 1 + class_match.start()
                if class_match else len(text))
    return len(re.findall(r'^\s*def test_', text[match.start():body_end], re.M))


def source_has_exit_code(script_path, code):
    text = _read(script_path)
    if text is None:
        return None
    return re.search(r'return\s+%d\b' % code, text) is not None


def collect_angles(text):
    """§4 的九个角度 → 每节提到的探针 + 证据标注计数。

    ⚠ 小节边界必须取**下一个任意标题**（不限 `4.x`）——
    否则最后一个角度（§4.9）会把 §5 之后的全部内容都算进来。
    """
    all_heads = list(HEADING_RE.finditer(text))
    out = []
    for i, m in enumerate(ANGLE_HEADING_RE.finditer(text)):
        number, name = m.group(1), m.group(2)
        start = m.end()
        end = len(text)
        for h in all_heads:
            if h.start() > m.start():
                end = h.start()
                break
        body = text[start:end]
        probes = sorted(set(PROBE_NAME_RE.findall(body)))
        out.append({
            'angle': number,
            'name': name,
            'probes': probes,
            'has_probe': bool(probes),
            'evidence_tags': {t: body.count(t) for t in EVIDENCE_TAGS},
        })
    return out


# ── §0.1「一页底片」一致性 ─────────────────────────────────────

def cn_to_int(text):
    """中文数字 → int（支持 一…十、十一…十九、二十…二十九）。

    ⚠ 「十二」是 **12** 不是 22 —— 十位为 1 时不写「一」。
    """
    if not text:
        return None
    if text.isdigit():
        return int(text)
    if '十' in text:
        head, _, tail = text.partition('十')
        tens = CN_DIGITS.get(head, 1) if head else 1
        ones = CN_DIGITS.get(tail, 0) if tail else 0
        return tens * 10 + ones
    if len(text) == 1:
        return CN_DIGITS.get(text)
    return None


def slice_between(text, start_pat, end_pat):
    """取两个标题之间的正文（找不到起点 ⇒ None）。"""
    m = re.search(start_pat, text, re.M)
    if not m:
        return None
    start = m.start()
    m2 = re.search(end_pat, text[start:], re.M)
    end = start + (m2.start() if m2 else len(text) - start)
    return text[start:end]


def collect_section5_angles(text):
    """§5.x 小节 → 它服务的 §4.y 角度（**标题里写明的**）。

    ⚠ 判据必须锚定**标题**（声明处），不是正文里的提及 ——
    推广规则第二十四版：「第一处匹配」在多份文档里永远是最危险的锚点。
    §5.1–§5.13 的标题里没有 §4.y ⇒ 归属为 `None`（它们不属于任何单一角度）。
    """
    out = {}
    for m in SECTION5_RE.finditer(text):
        number, title = m.group(1), m.group(2)
        refs = ANGLE_REF_RE.findall(title)
        out[number] = ('4.' + refs[0]) if refs else None
    return out


def audit_section5_duplicates(text):
    """⚠⚠▣⚠▣ **兼容出口（§5.103）** —— ⚠ **一份实现、两个去处**（推广规则第二百一十版）。

    ⚠⚠⚥⚠ **唯一的实现是 `audit_structure()`** —— ⚠ **上游 PR #167 也写了一套
    「章节号重号」检查（⚠ **与本波撞题**）⇒ ⇒ ⚠ **两套并存 ⇒ 判定口径必然分叉**
    ⇒ ⇒ ✅ **这里只做「委托 + 换名」**，⚠ **一条判据都不重复实现**。

    ⚠ **返回结构保持上游 API 不变**（`duplicates` / `unregistered_duplicates`）
    ⇒ ⇒ ✅ **上游那三条合同测试不必改**。

    ⚠ **豁免语义保持不变**：⚠ **豁免号只报数、不判漂移**；⚠ **未豁免的重号 ⇒ 判漂移**
    （⚠ **`drifted` 含 `unregistered_duplicates`** ⇒ 退出码 2）。
    """
    st = audit_structure(text)
    if not st.get('readable'):
        return {'readable': False, 'duplicates': [],
                'unregistered_duplicates': []}
    duplicates = sorted(
        str(item.get('number')) for item in (st.get('duplicate_sections') or []))
    unregistered = sorted(
        number for number in duplicates
        if number not in SECTION5_DUPLICATE_EXEMPTIONS)
    return {
        'readable': True,
        'duplicates': duplicates,
        'unregistered_duplicates': unregistered,
    }


def _mask_backtick_section_refs(line):
    """⚠ **把反引号里的 `§N` 抹成等长空格**（⚠ **别的字样留着**）。

    ⚠⚠⚥ **⚠ 为什么不能把整段反引号抹掉** ——
      ⚠ **来源名可能就在反引号里**（⚠ 典型：`DOMAIN-META-MODEL.md` §3.4）
      ⇒ ⇒ ⚠ **抹掉整段 ⇒ 判据找不到来源 ⇒ 假红**
    ⇒ ⇒ ✅ **⇒ 只抹【号本身】，且抹成等长（⚠ 位置自洽 ⇒ 报出来的行号不会错）**
    """
    out = []
    i = 0
    for m in re.finditer(r'`[^`]*`', line):
        out.append(line[i:m.start()])
        out.append(re.sub(r'§\s?\d+(?:\.\d+)*',
                          lambda mm: ' ' * len(mm.group(0)), m.group(0)))
        i = m.end()
    out.append(line[i:])
    return ''.join(out)


# ⚠⚠⚥⚠▣⚠▣ **§5.116：外来章节号必须带来源标注**
def audit_foreign_section_refs(text):
    """⚠⚠⚥⚠▣ **外来章节号（本文档没有的号）必须带来源标注**。

    ⚠⚠⚥⚠▣ **只产读数、不判红**（⚠ **遵守「不再加门禁」**）⇒ ⇒ ⚠ **由合同测试钉住当前值**
    （⚠ **那才是 CI 上的真闸** —— ⚠ 同 §5.103 的编号唯一性体检）。

    ⚠ **判据三条** ——
      ① **号必须是【本文档没有的】**（⚠ 否则它本来就属于本文档 ⇒ 不用标来源）
      ② **它前面必须【紧邻】一个登记过的来源名**（⚠ **中间不许夹汉字**
        ⇒ ⚠ **夹了 ⇒ 那是「另一句话里的另一个号」⇒ 不算紧邻**）
      ③ **来源名与号之间的间隔不许超过 `FOREIGN_SOURCE_MAX_GAP`**
        （⚠ 否则那个来源名配到的其实是【另一句】的号）

    ⚠⚠⚥ **⚠ 反引号里的 `§N` 是【字面量】**（⚠ 例如测试夹具里的假号 `§5.900`）
    ⇒ ⇒ **⚠ 那不是引用 ⇒ 不算**
    """
    if not text:
        return {'readable': False, 'foreign_refs': 0, 'unannotated': [],
                'refs': []}
    lines = text.split('\n')
    own = set()
    for ln in lines:
        m = re.match(r'^#{2,4}\s+§?\s?(\d+(?:\.\d+)*)\.?\s+\S', ln)
        if m:
            own.add(m.group(1))
    own_top = {n for n in own if '.' not in n}
    unannotated = []
    refs = []
    total = 0
    for lineno, ln in enumerate(lines, 1):
        # ⚠⚠⚥ **反引号内 ⇒ 字面量 ⇒ 只抹【号本身】**
        #   ⚠ **⚠ 千万别把整段反引号抹掉** —— ⚠ **来源名可能就在反引号里**
        #   ⚠ **（⚠ `DOMAIN-META-MODEL.md` §3.4 ⇒ ⚠ 抹掉整段就找不到来源名了）**
        stripped = _mask_backtick_section_refs(ln)
        for m in FOREIGN_SECTION_REF_RE.finditer(stripped):
            num = m.group(1)
            if num in own or ('.' not in num and num in own_top):
                continue
            total += 1
            before = stripped[:m.start()]
            best = None
            for name in FOREIGN_SECTION_SOURCES:
                idx = before.rfind(name)
                if idx < 0:
                    continue
                gap = before[idx + len(name):]
                if CJK_IDEOGRAPH_RE.search(gap):
                    continue
                if len(gap) > FOREIGN_SOURCE_MAX_GAP:
                    continue
                if best is None or idx > best[0]:
                    best = (idx, name)
            if best is None:
                unannotated.append({
                    'line': lineno,
                    'number': num,
                    'text': ln.strip()[:160],
                })
            refs.append({
                'line': lineno,
                'number': num,
                'source': best[1] if best else None,
                'annotated': best is not None,
            })
    return {'readable': True, 'foreign_refs': total, 'unannotated': unannotated,
            'refs': refs}


def _numbers_in(text):
    """一段文字里的**整数 token**（逗号当分隔符）⇒ **集合**。

    ⚠⚠⚥ **为什么要按 token 而不是按子串**：⚠ 「1」是「16」的子串
    ⇒ ⇒ **子串匹配会把「16」当成「1」也出现过** ⇒ ⇒ ⚠ **那是假绿**
    ⇒ ⇒ ✅ **按数字边界切**（`\\d[\\d,]*`）⇒ ⇒ **「43,270」切成一个 token 43270**
    ⇒ ⇒ ⚠ **「1/6」切成两个 token**（⚠ **比例不是整数** ⇒ **声明比不了 ⇒ 不声明**）
    """
    out = set()
    for m in re.finditer(r'\d[\d,]*', text or ''):
        raw = m.group(0).replace(',', '')
        try:
            out.add(int(raw))
        except ValueError:
            continue
    return out


def _sheet_rows_with_continuations(sheet):
    """§0.1 的角度行 ⇒ **把续行也算进去**（§5.88）。

    ⚠⚠⚥⚠▣⚠▣ **实测（§5.88）：420 字符的上限有个洞** ——
    ⚠ **§4.1 那一行的「读数」被拆成了【两个物理行】**，
    ⚠ **第二行不是表格行**（不以 `|` 开头 ⇒ markdown 把它算进【最后一格】）
    ⇒ ⇒ ⚠ **而量读数列的判据只认表格行** ⇒ ⇒ ⚠ **那 700 多字符量不到**
    ⇒ ⇒ ⚠ **上限被绕过了 ⇒ §5.81 立的规矩在这一行上没成立**
    ⇒ ⇒ ✅ **所以这里把续行收进来**（⚠ **收进读数列** ⇒ **更保守** ⇒ **上限真的成立**）

    :returns: ``[{'angle', 'rest', 'continuations'}, ...]``
    """
    out = []
    cur = None
    for raw in (sheet or '').split('\n'):
        s = raw.rstrip()
        m = SHEET_ROW_RE.match(s)
        if m:
            cur = {'angle': '4.' + m.group(1), 'rest': m.group(2),
                   'continuations': []}
            out.append(cur)
            continue
        if cur is None:
            continue
        st = s.strip()
        if not st or st.startswith('|') or st.startswith('#') \
                or st.startswith('>'):
            cur = None          # ⚠ 表格行/标题/引用 ⇒ 这一行不属于任何角度
            continue
        cur['continuations'].append(s)
    return out


def _sheet_continuations_of(sheet, angle):
    """某个角度行的【续行】文本（§5.88）。"""
    for raw_row in _sheet_rows_with_continuations(sheet):
        if raw_row['angle'] == angle:
            return list(raw_row['continuations'])
    return []


def audit_sheet(text, probe_count):
    """§0.1「一页底片」的三项对账。

    ① **探针数声明** == 仓里实物探针数
       （只扫「当前口径区」＝ §0.1 / §7 / §10 ——
       **§5.x 是过程记录**，当年写「10 个探针」是对的，不算漂移）
    ② **九个角度都在**（底片少了角度 = 有人没读那一页就下了结论）
    ③ **每个角度行都能追到属于它的 §5.x 小节**
       （**角度串味**检查：§4.5 的行不能引用 §5.27 —— 那是 §4.9 的读数）
    """
    out = {'probe_count_claims': [], 'rows': [], 'missing_angles': [],
           'trace_mismatches': [], 'rows_without_trace': [],
           'rows_without_measured_from': [], 'rows_with_undefined_window': [],
           'rows_with_unclassified_undecidable': [],
           'sections_scanned': [], 'verdict': 'UNKNOWN', 'detail': ''}
    sheet = slice_between(text, SHEET_HEADING_RE.pattern, r'^##\s')
    if sheet is None:
        out['verdict'] = 'NO_SHEET'
        out['detail'] = '方案里**没有 §0.1 一页底片**'
        return out

    current = [('§0.1', sheet)]
    for label, s, e in (('§7', r'^##\s+7\.', r'^##\s+8\.'),
                        ('§10', r'^##\s+10\.', r'^##\s+11\.')):
        body = slice_between(text, s, e)
        if body:
            current.append((label, body))
    for label, body in current:
        out['sections_scanned'].append(label)
        for m in PROBE_COUNT_RE.finditer(body):
            claimed = cn_to_int(m.group(1))
            if claimed is None:
                continue
            out['probe_count_claims'].append({
                'section': label, 'claimed': claimed, 'actual': probe_count,
                'matches': claimed == probe_count, 'text': m.group(0)})

    sec5 = collect_section5_angles(text)
    rows = []
    for raw_row in _sheet_rows_with_continuations(sheet):
        angle = raw_row['angle']
        line = raw_row['rest']
        cont = '\n'.join(raw_row['continuations'])
        # ⚠⚠⚠ **「读数列」单独量**（不是整行）——
        #   ⚠ 整行还含判定列（结论，本就该短）与角度名（导航）
        #   ⇒ ⇒ **只有读数列会变成过程记录的堆放处** ⇒ ⇒ **只量它**
        reading = line.split('|')[0]
        # ⚠⚠⚥⚠▣⚠▣ **§5.88：【续行必须算进读数列长度】** ——
        #   ⚠ **实测：§4.1 的读数被拆成了两个物理行**
        #   ⇒ ⇒ ⚠ **第二行量不到 ⇒ 420 字符的上限被绕过** ⇒ ⇒ ✅ **收进来**
        reading_chars = len(reading) + len(cont)
        refs = sorted(set(SECTION5_REF_RE.findall(line)))
        traced, mismatched = [], []
        for ref in refs:
            owner = sec5.get(ref)
            if owner is None:
                continue          # §5.x 不归属任何角度 ⇒ 不参与串味判定
            traced.append(ref)
            if owner != angle:
                mismatched.append({'ref': ref, 'owner': owner})
        rows.append({'angle': angle, 'refs': refs, 'traced': traced,
                     'mismatched': mismatched, 'line': line,
                     'reading_chars': reading_chars,
                     'continuation_chars': len(cont)})
    out['rows'] = rows

    # ── §0.1「机检」列的对账（§5.88）────────────────────────────────
    #   ⚠⚠⚥⚠▣⚠▣ **为什么这一段存在** ——
    #   ⚠ **实测（§5.88 底片逐行复核）：§0.1 有两处数字已腐** ——
    #   ⚠ **§4.4 的「MBP 19 台」**（§5.60 在 10-24 测出订正、**从没回填**）
    #   ⚠ **§4.8 的「363 未证 / 7.4%」**（§5.84 在 10-24 测出订正、**从没回填**）
    #   ⇒ ⇒ ⚠ **根因不是「忘了改」，是「改了也没人知道要改」** ——
    #   ⚠ **§0.1 的读数列是【散文】⇒ 没有任何判据会核对它**
    #   ⇒ ⇒ ✅ **所以每个角度行的关键数写成〔机检〕声明**（与 §7 同一种写法）
    #   ⇒ ⇒ ✅ **而这里判两件事**：
    #   ① **声明的值必须能在同一行的读数列里找到** ⇒ ⇒ **矛盾判红**
    #   ⚠ **为什么这条能抓住「散文与声明各写各的」** ——
    #   ⚠ **人改了散文却忘了改声明 ⇒ 声明的旧值在散文里消失了 ⇒ 判红**
    #   ② **每一行至少一条声明** ⇒ ⇒ ⚠ **缺口不判红**（§5.83 的同一条纪律）
    #   ⇒ ⇒ ⚠ **「真方案十行每行都有」由那条真实仓测试钉住**
    out['machine_column_rows'] = 0
    out['rows_without_declaration'] = []
    out['decl_value_not_in_reading'] = []
    out['row_declarations'] = {}
    for r in rows:
        parts = r['line'].split('|')
        # ⚠ **第 3 格是「机检」列**（角度列已被 SHEET_ROW_RE 吃掉 ⇒ 余下 0=读数 1=判定 2=机检）
        machine_cell = parts[2] if len(parts) > 2 else ''
        decls = parse_declared_claims(machine_cell)
        r['declarations'] = decls
        if not decls:
            out['rows_without_declaration'].append(r['angle'])
            continue
        out['machine_column_rows'] += 1
        out['row_declarations'][r['angle']] = [
            {'path': d['path'], 'value': d['value'], 'machine': d['machine']}
            for d in decls]
        reading_text = (r['line'].split('|')[0]
                        + '\n' + '\n'.join(
                            _sheet_continuations_of(sheet, r['angle'])))
        nums = _numbers_in(reading_text)
        for d in decls:
            # ⚠⚠⚥⚠⚣ **§5.109：「不可判」是一个合法的声明值** ⇒ ⇒
            #   ⚠ **它不许用「数字在不在读数列里」那把尺子量**
            #   ⇒ ⇒ ⚠ **它必须以【字面】出现在读数列里**（⚠ **不然文档就在骗人**）
            if d['value'] == UNDECIDABLE_VALUE:
                if UNDECIDABLE_VALUE not in reading_text:
                    out['decl_value_not_in_reading'].append(
                        {'angle': r['angle'], 'path': d['path'],
                         'declared': d['value'], 'machine': d['machine']})
                continue
            if d['value'] not in nums:
                out['decl_value_not_in_reading'].append(
                    {'angle': r['angle'], 'path': d['path'],
                     'declared': d['value'], 'machine': d['machine']})
    sheet_angles = {r['angle'] for r in rows}
    out['missing_angles'] = [a for a in SHEET_ANGLES if a not in sheet_angles]
    out['trace_mismatches'] = [
        dict({'angle': r['angle']}, **mm) for r in rows for mm in r['mismatched']]
    out['rows_without_trace'] = [r['angle'] for r in rows if not r['traced']]
    # ⚠⚠⚠ ④ **每个角度行都必须带 `measured_from`**（§5.58）——
    #   §0.1 是**唯一会被人整页读**的一页，而「这个数是什么时候、在哪台机器上
    #   测的」恰恰是它**最容易漏写、又最要命**的东西：
    #   实测（§5.55–§5.57）—— 同一行「入口层停更 31 天」在 mini 上成立、
    #   在 MBP 上**是活的**；「产出 8」是 mini 的、MBP 是 **391**；
    #   「默认可执行率」量的是 **MBP 的路由表**。
    #   ⇒ **不带测量时刻的读数 = 无法判断它是不是已经腐了** ⇒ 判红。
    out['rows_without_measured_from'] = [
        r['angle'] for r in rows if not MEASURED_FROM_RE.search(r['line'])]
    # ⚠⚠⚠ ⑤ **窗口词必须带窗口定义**（§5.59）——
    #   「近 24h」是 §5.42 点名的**老标签**，指的是**日历窗**；
    #   §0.1 上写它而不写清是哪个窗 ⇒ 读者会跟 §7 的「真滚动窗」对不上
    #   ⇒ **看着矛盾，其实口径不同** ⇒ 判红（§5.42 的口径必须落到文字上）。
    out['rows_with_undefined_window'] = [
        r['angle'] for r in rows
        if UNDEFINED_WINDOW_RE.search(r['line'])
        and not WINDOW_DEFINED_RE.search(r['line'])]
    # ⚠⚠⚠ ⑥ **「不可判」必须分清尺子问题与数据问题**（§5.60）——
    #   「不可判」本身**不是错**（读不到就是读不到），
    #   **错的是不写清是哪一种** ⇒ 读者不知道该信几分
    #   ⇒ 而 §5.60 实测：这两种在**同一台机器、同一个文件**上都能出现
    #   ⇒ ⇒ **只写「不可判」＝ 把两种不同的读数混成一个**
    out['rows_with_unclassified_undecidable'] = [
        r['angle'] for r in rows
        if UNDECIDABLE_RE.search(r['line'])
        and not UNDECIDABLE_CAUSE_RE.search(r['line'])]
    # ⚠⚠⚠⚠⚠⚠ ⑦ **「一页底片」不许无限长**（§5.81）——
    #   ⚠ **每一波的订正史都被就地追加进表格单元** ⇒ ⇒ **线性增长**
    #   ⇒ ⇒ **这一页自己成了那个「会腐的东西」** ⇒ ⇒ **必须给它上限**
    out['rows_too_long'] = [
        {'angle': r['angle'], 'chars': r['reading_chars']}
        for r in rows if r['reading_chars'] > SHEET_ROW_MAX_CHARS]
    out['reading_chars_total'] = sum(r['reading_chars'] for r in rows)

    bad_counts = [c for c in out['probe_count_claims'] if not c['matches']]
    if bad_counts or out['missing_angles'] or out['trace_mismatches'] \
            or out['rows_without_trace'] \
            or out['rows_without_measured_from'] \
            or out['rows_with_undefined_window'] \
            or out['rows_with_unclassified_undecidable'] \
            or out['rows_too_long'] \
            or out['decl_value_not_in_reading']:
        out['verdict'] = 'DRIFTED'
        parts = []
        if bad_counts:
            parts.append('%d 处探针数声明对不上' % len(bad_counts))
        if out['missing_angles']:
            parts.append('缺 %s' % '、'.join(out['missing_angles']))
        if out['trace_mismatches']:
            parts.append('%d 处角度串味' % len(out['trace_mismatches']))
        if out['rows_without_trace']:
            parts.append('%d 行追不到出处' % len(out['rows_without_trace']))
        if out['rows_without_measured_from']:
            parts.append('%d 行没写测量时刻（measured_from）'
                         % len(out['rows_without_measured_from']))
        if out['rows_with_undefined_window']:
            parts.append('%d 行用了没定义窗口的「近 24h」'
                         % len(out['rows_with_undefined_window']))
        if out['rows_with_unclassified_undecidable']:
            parts.append('%d 行只写「不可判」却没分清尺子/数据问题'
                         % len(out['rows_with_unclassified_undecidable']))
        if out['rows_too_long']:
            parts.append('%d 行太长（读数列 > %d 字符 ⇒ 「一页」名不副实）'
                         % (len(out['rows_too_long']), SHEET_ROW_MAX_CHARS))
        if out['decl_value_not_in_reading']:
            parts.append(
                '%d 处「机检声明的值在同行读数列里找不到」'
                '（⚠ **散文改了、声明没改** ⇒ ⇒ %s）'
                % (len(out['decl_value_not_in_reading']),
                   '、'.join('%s %s=%s'
                             % (d['angle'], d['path'], d['declared'])
                             for d in out['decl_value_not_in_reading'][:3])))
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('%d 个角度齐备 · 每行都追得到自己的 §5.x · '
                         '每行都写了测量时刻 · 每行都写清了窗口口径 · '
                         '「不可判」都分清了尺子/数据问题 · '
                         '探针数 %d 对得上 · 读数列合计 %d 字符（每行 ≤ %d）'
                         % (len(SHEET_ANGLES), probe_count,
                            out['reading_chars_total'], SHEET_ROW_MAX_CHARS))
    return out


def structured_lines(body):
    """只取**结构化行**（标题行 与 表格行）—— 散文不参与核对。

    ⚠ 理由：散文里的数字常常是**历史叙述**（「当时有九个角度」），
    拿它当现状核对会报出**假警报**（推广规则第二十四版的同族问题）。
    ⇒ 现状声明只认**标题与表格** —— 那里放的是**当前口径**，不是回忆。
    """
    out = []
    for line in (body or '').split('\n'):
        s = line.strip()
        if s.startswith('#') or s.startswith('|'):
            out.append(s)
    return out


def slice_zone(text, start_pat, end_pat, eof_ok=False):
    """切出「当前口径区」的正文 ⇒ **(body, status)**（§5.82）。

    :param status:
      · ``'ok'``        ⇒ **切干净了**（body 就是这一节的正文）
      · ``'absent'``    ⇒ **这一节不存在**（连起点都找不到）
      · ``'unbounded'`` ⇒ **这一节切不干净**（起点在、终点不在 ⇒ 切出来的是别的内容）

    ⚠⚠⚠ **终点必须在【起点之后】找** —— 不许拿起点那一行自己当终点
    ⇒ ⇒ 否则 `§11` 的终点 `^##\\s` 会匹配到它自己的标题行 ⇒ ⇒ **切出空串**
    ⇒ ⇒ 而「切出空串」看起来跟「这一节不存在」一模一样 ⇒ ⇒ **静默漏扫**。
    """
    m = re.search(start_pat, text, re.M)
    if not m:
        return None, 'absent'
    head_end = m.end()
    m2 = re.search(end_pat, text[head_end:], re.M)
    if not m2:
        if eof_ok:
            return text[m.start():], 'ok'
        return None, 'unbounded'
    return text[m.start():head_end + m2.start()], 'ok'


def audit_retractions(text):
    """**撤回登记 vs 当前口径区** —— §5.80 审计逼出来的一条检查。

    ⚠⚠⚠⚠⚠ **为什么需要这一条**（§5.80 ② 的实测）：
      本波第一版在 §5.80 写下了一个**错的结论**，随后**自己订正**了
      ⇒ ⇒ **但 §9 行动页 ＋ §10 ＋ §11 仍在逐字断言那个错结论**
      ⇒ ⇒ ⚠ **同一份文档内部自相矛盾** ⇒ ⇒ 而**没有任何机器检查发现它**
      ⇒ ⇒ ⚠ **人眼只审一处 ⇒ 另一处照抄 ⇒ 分叉**。

    ⚠ **机制（刻意做成「显式登记」，不靠启发式）**：
      在 §5.x 里用 HTML 注释登记一条撤回：
      ``<!-- retracted: <关键词> -->``
      ⇒ ⇒ 本函数扫 **§0.1 / §9 / §10 / §11**（**当前口径区**）里
      **是否还出现那个关键词**
      ⇒ ⇒ 出现 ⇒ **判红**（那条撤回在过程记录里改了，行动页没跟着改）。

    ⚠⚠⚠⚠⚠⚠ **§5.82：§0.1 也纳入** ——
      **§0.1 是最该被盯住的一页**（给「还没完全想清楚」的读者整页读的那一页）
      ⇒ ⇒ **撤回过的断言若还留在 §0.1 ⇒ 一样是「文档内部自相矛盾」**
      ⇒ ⇒ ⚠ **而它恰恰是最容易被照抄的地方**（§9/§10/§11 抄它的）。

    ⚠⚠⚠⚠⚠ **只扫「当前口径区」，不扫 §5.x** ——
      §5.x 是**过程记录**（§0.1 纪律）⇒ ⇒ **撤回的那句话留在 §5.x 里是对的**
      （那是「当时这么写、后来改了」的历史）⇒ ⇒ 扫它必然误报。
    """
    out = {'retracted': [], 'still_present': [], 'verdict': 'CONSISTENT',
           'detail': '没有登记过撤回',
           'invalid_marks': [],
           'zones_scanned': [], 'zones_absent': [], 'zones_unbounded': []}
    # ⚠⚠⚠ **登记必须【独占一行】**（§5.82）—— 行内的那一律是散文/示例，不算登记
    marks = []
    for m in RETRACTION_MARK_LINE_RE.finditer(text):
        kw = m.group('kw').strip()
        if kw:
            marks.append(kw)
        else:
            out['invalid_marks'].append(m.group(0).strip())
    if not marks:
        if out['invalid_marks']:
            out['verdict'] = 'UNDECIDED'
            out['detail'] = ('有 %d 条撤回登记是空的（关键词没写）⇒ ⇒ 不知道该核什么'
                             '⇒ ⇒ 撤回检查不可判' % len(out['invalid_marks']))
        else:
            out['detail'] = '没有登记过撤回'
        return out
    # ⚠ **当前口径区**：§0.1（底片）＋ §9 / §10 / §11（标题行锚点）
    current = []
    for label, sp, ep, eof_ok in RETRACTION_ZONES:
        body, status = slice_zone(text, sp, ep, eof_ok)
        if status == 'absent':
            out['zones_absent'].append(label)
        elif status == 'unbounded':
            out['zones_unbounded'].append(label)
        else:
            current.append(body)
            out['zones_scanned'].append(label)
    scanned = '、'.join(out['zones_scanned'])
    if not current:
        out['verdict'] = 'UNDECIDED'
        out['detail'] = ('找不到「当前口径区」（§0.1/§9/§10/§11）'
                         '⇒ 撤回检查不可判')
        return out
    blob = '\n'.join(current)
    out['retracted'] = sorted(set(marks))
    hits = []
    for kw in out['retracted']:
        if kw and kw in blob:
            hits.append(kw)
    if hits:
        out['still_present'] = hits
        out['verdict'] = 'DRIFTED'
        out['detail'] = ('%d 条撤回过的断言**仍出现在 %s**'
                         '（过程记录改了，当前口径没跟着改 ⇒ 文档内部自相矛盾）'
                         % (len(hits), scanned))
    elif out['zones_unbounded']:
        # ⚠⚠⚠⚠⚠ **切不干净 ⇒ 不可判**（不是「一致」）
        #   ⚠ **切出来的是别的内容**（可能把 §5.x 过程记录也扫进去 ⇒ 假红）
        #   ⇒ ⇒ **不许报「没有残留」** —— 那等于宣称扫过了一个没切干净的区
        out['verdict'] = 'UNDECIDED'
        out['detail'] = ('⚠ **%s 切不干净**（起点在、终点不在 ⇒ 切出来的是别的内容）'
                         '⇒ ⇒ 撤回检查不可判'
                         '（已扫的区：%s）'
                         % ('、'.join(out['zones_unbounded']), scanned))
    else:
        out['detail'] = ('%d 条撤回登记，已扫当前口径区（%s）**没有残留**'
                         % (len(out['retracted']), scanned))
        if out['invalid_marks']:
            out['detail'] += ('；⚠ **另有 %d 条登记是空的（关键词没写）** ⇒ 不知道该核什么'
                              % len(out['invalid_marks']))
        if out['zones_absent']:
            out['detail'] += ('；⚠ 文档里没有 %s 这一节'
                              '（**不存在 ≠ 读不到** ⇒ 不算矛盾）'
                              % '、'.join(out['zones_absent']))
    return out


def audit_layers(text, angle_count):
    """§2 拍板层 与 §6 bet 层的两项对账。

    ① **每个条目都要能追到出处** —— §2 的四项是「工作假设」，
       §6 的五个是「验收判据」；两者都**必须**指向验证或推翻它的那一波（§5.x）。
       ⚠ 没有出处的条目 = 一句没人能核的话。
    ② **「角度个数」的声明必须一致** —— §0.1 / §2 / §6 / §7 / §10 里
       写着几个角度，**必须等于** §4 里实际的几个（**从标题推导，不写死**）。
       ⚠ 这是 §5.29 的同族问题：加了一个角度，那几处数字就少了。
    """
    out = {'assumptions': [], 'bets': [], 'rows_without_source': [],
           'angle_count_claims': [], 'angle_count_mismatched': [],
           'verdict': 'UNKNOWN', 'detail': ''}

    body2 = slice_between(text, r'^##\s+2\.', r'^##\s+3\.')
    for m in ASSUMPTION_ROW_RE.finditer(body2 or ''):
        refs = sorted(set(SECTION5_REF_RE.findall(m.group(2))))
        out['assumptions'].append({'id': m.group(1), 'refs': refs})
    body6 = slice_between(text, r'^##\s+6\.', r'^##\s+7\.')
    for m in BET_ROW_RE.finditer(body6 or ''):
        refs = sorted(set(SECTION5_REF_RE.findall(m.group(2))))
        out['bets'].append({'id': m.group(1), 'refs': refs})

    for item in out['assumptions'] + out['bets']:
        if not item['refs']:
            out['rows_without_source'].append(item['id'])

    for label, s, e in CURRENT_ZONES:
        body = slice_between(text, s, e)
        for line in structured_lines(body):
            for m in ANGLE_COUNT_RE.finditer(line):
                claimed = cn_to_int(m.group(1))
                if claimed is None:
                    continue
                out['angle_count_claims'].append({
                    'zone': label, 'claimed': claimed,
                    'actual': angle_count, 'matches': claimed == angle_count,
                    'text': m.group(0).strip()})
    out['angle_count_mismatched'] = [
        c for c in out['angle_count_claims'] if not c['matches']]

    bad = bool(out['rows_without_source'] or out['angle_count_mismatched'])
    if bad:
        out['verdict'] = 'DRIFTED'
        parts = []
        if out['rows_without_source']:
            parts.append('%d 条追不到出处' % len(out['rows_without_source']))
        if out['angle_count_mismatched']:
            parts.append('%d 处角度个数声明对不上'
                         % len(out['angle_count_mismatched']))
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('%d 项拍板 ＋ %d 个 bet 都追得到出处 · 角度个数 %d 一致'
                         % (len(out['assumptions']), len(out['bets']),
                            angle_count))
    return out


def _id_sort(text):
    """条目编号排序键：`9b` → (9, 'b')，`34` → (34, '')。"""
    m = re.match(r'^(\d+)([a-z]?)$', text)
    if not m:
        return (9999, text)
    return (int(m.group(1)), m.group(2))


def parse_action_items(text, plan_basename):
    """`tasks/USER-ACTIONS.md` → 条目清单。

    返回 `{'ids', 'pending', 'done', 'plan_scoped', 'plan_pending'}`：
      ids          —— 全部条目编号（⚠ **不保证有序**：实测 #35 排在 #34 前面
                      ⇒ 一律按**集合**比，不按序）
      pending      —— 未完成（`- [ ]`）
      done         —— 已完成（`- [x]`）
      plan_scoped  —— 「方案产生」的条目（正文引用了本方案文档）
      plan_pending —— 「方案产生」**且未完成**的条目

    ⚠ 「方案产生」的判据 = **条目正文引用了本方案文档的文件名**
       —— 从文档推导，**不写死条目编号**（改一条编号就漏判，比漏判更糟）。
    ⚠ 条目正文 = 从该条目行到**下一个条目行**（含它自己的缩进子行）。
    """
    out = {'ids': [], 'pending': [], 'done': [],
           'plan_scoped': [], 'plan_pending': []}
    if not text:
        return out
    matches = list(ACTION_ITEM_RE.finditer(text))
    for i, m in enumerate(matches):
        num = m.group(2)
        done = m.group(1).lower() == 'x'
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.start():end]
        out['ids'].append(num)
        (out['done'] if done else out['pending']).append(num)
        if plan_basename and plan_basename in body:
            out['plan_scoped'].append(num)
            if not done:
                out['plan_pending'].append(num)
    return out


def first_blockquote_block(body):
    """§9 标题之后的**第一个 blockquote 块** ＝ 它的「刷新说明块」。

    ⚠ **不扫全文** —— `§5.23 再订正` 这类散文里也有数字，
    拿散文当声明处会报假警报（推广规则第二十四版的同族问题）。
    """
    out, started = [], False
    for line in (body or '').split('\n'):
        s = line.strip()
        if s.startswith('>'):
            started = True
            out.append(s)
            continue
        if not s:
            if started:
                break
            continue
        break
    return '\n'.join(out)


def audit_action_page(text, ua_text, plan_basename, angle_count):
    """§9「行动页」的四项对账（§5.32）。

    §9 是**用户唯一会照着做的入口**：它把「现在要点哪些头」指向
    `tasks/USER-ACTIONS.md` 里的条目编号。**它自己也会腐** ——
    本轮实测它停在 #31（§5.28–§5.31 又产生了 5 条），
    抬头还写着「九角度」（§4.10 家庭域加进来之后）。

    四条判据：
      ① **漏项** —— 「方案产生且未完成」的待办，必须能从 §9 到达
      ② **幽灵** —— §9 引用的编号，USER-ACTIONS 里必须真实存在
      ③ **角度个数** —— §9 刷新说明块里声明的「N 角度」必须等于 §4 的实际角度数
      ④ **条数自洽** —— §9 标题声明的「N 件事」必须等于 §9 里实际列出的条数

    ⚠ **声明缺失也判红** —— 删掉一句声明就能让检查变空转，
    那是**静默的洞**（§5.22 的教训：没有守着的判据等于没有判据）。
    ⚠ 「已完成仍在列」也判红 —— §9 是行动入口；条目完成后仍留在入口里
    就是过期读数。完成清单时同步收敛 §9，不能让守卫把过期只当噪声。
    """
    out = {'declared_ids': [], 'pending_plan_ids': [], 'missing': [],
           'ghost': [], 'done_listed': [], 'pending_other': [],
           'angle_claims': [], 'angle_count_mismatched': [],
           'angle_claim_missing': True,
           'heading_count_claimed': None, 'heading_count_actual': 0,
           'heading_count_mismatched': False,
           'heading_count_missing': True,
           'items_total': 0, 'items_pending': 0, 'items_done': 0,
           'verdict': 'UNKNOWN', 'detail': ''}

    m = SECTION9_RE.search(text or '')
    if m is None:
        out['verdict'] = 'NO_ACTION_PAGE'
        out['detail'] = '方案里**没有 §9 行动页**'
        return out
    lines = m.group(0).split('\n')
    heading, body = lines[0], '\n'.join(lines[1:])

    # ── ④ 标题声明的条数 ──
    claims = ACTION_COUNT_RE.findall(heading)
    if claims:
        out['heading_count_claimed'] = cn_to_int(claims[0])
        out['heading_count_missing'] = False
    out['heading_count_actual'] = len(TOP_NUMBERED_RE.findall(body))
    if out['heading_count_claimed'] is not None:
        out['heading_count_mismatched'] = (
            out['heading_count_claimed'] != out['heading_count_actual'])

    # ── ③ 刷新说明块里的角度个数 ──
    decl_block = first_blockquote_block(body)
    for mm in ANGLE_COUNT_RE.finditer(decl_block):
        claimed = cn_to_int(mm.group(1))
        if claimed is None:
            continue
        out['angle_claims'].append({
            'claimed': claimed, 'actual': angle_count,
            'matches': claimed == angle_count, 'text': mm.group(0)})
    out['angle_claim_missing'] = not out['angle_claims']
    out['angle_count_mismatched'] = [
        c for c in out['angle_claims'] if not c['matches']]

    # ── ① ② §9 声明行引用的条目编号 ──
    declared = set()
    for line in body.split('\n'):
        if UA_DECL_RE.search(line):
            declared |= set(ACTION_REF_RE.findall(line))
            declared |= set(ACTION_BARE_REF_RE.findall(line))
    out['declared_ids'] = sorted(declared, key=_id_sort)

    if not (ua_text or '').strip():
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = ('读不到 `%s` ⇒ **不可判**'
                         '（读不到 ≠ 0 ≠ 空；不拿空当「没漏项」）'
                         % ACTIONS_DOC)
        return out

    items = parse_action_items(ua_text, plan_basename)
    out['items_total'] = len(items['ids'])
    out['items_pending'] = len(items['pending'])
    out['items_done'] = len(items['done'])
    all_ids = set(items['ids'])
    pending_plan = set(items['plan_pending'])
    out['pending_plan_ids'] = sorted(pending_plan, key=_id_sort)
    out['missing'] = sorted(pending_plan - declared, key=_id_sort)
    out['ghost'] = sorted(declared - all_ids, key=_id_sort)
    out['done_listed'] = sorted(declared & set(items['done']), key=_id_sort)
    out['pending_other'] = sorted(set(items['pending']) - pending_plan,
                                  key=_id_sort)

    bad = bool(out['missing'] or out['ghost'] or out['done_listed']
               or out['angle_count_mismatched'] or out['angle_claim_missing']
               or out['heading_count_mismatched'] or out['heading_count_missing'])
    if bad:
        out['verdict'] = 'DRIFTED'
        parts = []
        if out['missing']:
            parts.append('漏 %d 条待办（%s）' % (
                len(out['missing']), '、'.join('#' + i for i in out['missing'])))
        if out['ghost']:
            parts.append('幽灵编号 %d 个（%s）' % (
                len(out['ghost']), '、'.join('#' + i for i in out['ghost'])))
        if out['done_listed']:
            parts.append('已完成仍在行动页 %d 条（%s）' % (
                len(out['done_listed']),
                '、'.join('#' + i for i in out['done_listed'])))
        if out['angle_claim_missing']:
            parts.append('没声明依据哪个底片')
        if out['angle_count_mismatched']:
            parts.append('%d 处角度个数声明对不上' % len(out['angle_count_mismatched']))
        if out['heading_count_missing']:
            parts.append('标题没声明条数')
        if out['heading_count_mismatched']:
            parts.append('标题说 %s 件事、实际列了 %d 件' % (
                out['heading_count_claimed'], out['heading_count_actual']))
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('%d 条方案待办全部可达 · 引用 %d 个编号全是未完成真条目 · '
                         '角度 %d 一致 · 标题说 %s 件、实际 %d 件'
                         % (len(pending_plan), len(declared), angle_count,
                            out['heading_count_claimed'],
                            out['heading_count_actual']))
    return out


def _bullet_blocks(text):
    """按 bullet 切块：每个 bullet ＋ 它下面**更深缩进**的行。

    ⚠ 边界取「下一个**同级或更浅**的 bullet」⇒ 一个条目的正文不会
      混进下一个条目（§9 的 ①②③ 之间夹着别的 bullet 时尤其重要）。
    """
    bullets = [(m.start(), len(m.group(1)))
               for m in BULLET_LINE_RE.finditer(text or '')]
    blocks = []
    for i, (start, indent) in enumerate(bullets):
        stop = len(text or '')
        for s2, ind2 in bullets[i + 1:]:
            if ind2 <= indent:
                stop = s2
                break
        blocks.append({'start': start, 'indent': indent,
                       'text': (text or '')[start:stop]})
    return blocks


def audit_convergence(text):
    """§0.1 与 §9 的「三件事」收敛数对账（§5.38）。

    §0.1 是**给人整页读的底片**，§9 是**给人照着做的入口** ——
    两页都自称「三件事」，却**从来没有对过账** ⇒ 改了其中一页，
    另一页照样「看着完整」，而**没有一处会变红**。

    五条判据：
      ① **声明在** —— §0.1 必须声明收敛成几件事（**声明缺失也判红**）
      ② **§0.1 收敛表的行数 == 声明的件数**
      ③ **§9 第 1 项的嵌套条目数 == 声明的件数**
      ④ **两边的编号序列一致**（①②③ 一一对应、顺序相同）
      ⑤ **bet 对账** —— §0.1 每一行承诺的 bet，§9 对应的条目里必须都提到

    ⚠ **只查结构与出处，不查数字对不对** —— 与 §5.35 同一条边界。
    ⚠ **散文不参与核对**：§0.1 侧只看**表行**，§9 侧只看**结构化 bullet**。
    ⚠ §9 的第 1 项**必须引用 §0.1** —— 否则两页之间没有连线，
      「收敛」就只是两个各自完整的页面。
    """
    out = {'declared': None, 'declared_missing': True, 'claims': [],
           'sheet_rows': 0, 'sheet_labels': [],
           'action_items': 0, 'action_labels': [],
           'sheet_side': False, 'action_side': False,
           'count_mismatched': [], 'label_mismatched': False,
           'bet_mismatched': [], 'sheet_ref_missing': False,
           'verdict': 'UNKNOWN', 'detail': ''}

    sheet = slice_between(text, SHEET_HEADING_RE.pattern, r'^##\s')
    sheet_text = sheet or ''

    # ── ① 收敛声明（**全部**声明处都要对得上，不只看第一处）──
    # ⚠ §0.1 里有**三处**声明同一件事：散文行「收敛成三件事」＋
    #   收敛标题「收敛成**三件事**」＋ 收敛表标题「于是：只做这三件」。
    #   ⚠ 只取第一处 ⇒ **把声明改掉反而测不出来**（本轮实测踩过）。
    for m in CONVERGE_DECL_RE.finditer(sheet_text):
        out['claims'].append({'where': '§0.1 收敛声明',
                              'claimed': cn_to_int(m.group(1)),
                              'text': m.group(0)})
    hm = CONVERGE_TABLE_HEAD_RE.search(sheet_text)
    if hm:
        out['claims'].append({'where': '§0.1 收敛表标题',
                              'claimed': cn_to_int(hm.group(1)),
                              'text': hm.group(0)})
    out['declared_missing'] = (not out['claims']
                                or any(c['claimed'] is None for c in out['claims']))

    # ── ② §0.1 收敛表的数据行（**实物**＝ ground truth）──
    rows = []
    if hm:
        for line in sheet_text[hm.end():].split('\n'):
            stripped = line.lstrip()
            if not stripped.startswith('|'):
                if rows:
                    break
                continue
            rm = CONVERGE_ROW_RE.match(stripped)
            if rm:
                rows.append({'label': rm.group(1),
                             'cells': _split_cells(rm.group(2))})
    out['sheet_rows'] = len(rows)
    out['sheet_labels'] = [r['label'] for r in rows]
    out['declared'] = out['sheet_rows']

    # ── ③④ §9 第 1 项的嵌套条目 ──
    labels, blocks = [], []
    action_claim = False
    m9 = SECTION9_RE.search(text or '')
    if m9:
        body9 = '\n'.join(m9.group(0).split('\n')[1:])
        m1 = re.search(r'^1\.\s.*?(?=^\d+\.\s)', body9, re.M | re.S)
        if m1:
            item1 = m1.group(0)
            out['sheet_ref_missing'] = '§0.1' not in item1
            action_claim = bool(CONVERGE_ACTION_CLAIM_RE.search(
                item1.split('\n')[0]))
            for blk in _bullet_blocks(item1):
                im = CONVERGE_ITEM_RE.match(blk['text'])
                if not im:
                    continue
                labels.append(im.group(2))
                blocks.append(blk['text'])
    out['action_items'] = len(labels)
    out['action_labels'] = labels

    # ── 两侧**是否都声称了收敛** ──
    # ⚠ 判据由「**谁声称了收敛**」驱动，而不是「必须都有」——
    #   否则一份**根本不用收敛结构**的方案文档会被判红（假警报）。
    sheet_side = bool(out['claims']) or out['sheet_rows'] > 0
    action_side = out['action_items'] > 0 or action_claim
    out['sheet_side'] = sheet_side
    out['action_side'] = action_side
    if not sheet_side and not action_side:
        out['verdict'] = 'NOT_APPLICABLE'
        out['detail'] = ('两侧都**没有声称**「收敛成几件事」这个结构 ⇒ '
                         '**不适用**（读不到 ≠ 有问题）')
        return out
    # ⚠ **「一页有、一页无」不再单独判红** —— 它已被「编号序列对不上」覆盖
    #   （§0.1 有 3 行、§9 有 0 条 ⇒ 序列必然对不上）⇒
    #   单开一条判据就是**冗余条件**（等价变异＝无效变异）⇒ 只在报告里说清。

    declared = out['declared']
    for c in out['claims']:
        if c['claimed'] is not None and c['claimed'] != declared:
            out['count_mismatched'].append(
                {'where': c['where'], 'claimed': c['claimed'],
                 'actual': declared, 'text': c['text']})
    if out['sheet_labels'] != out['action_labels']:
        out['label_mismatched'] = True

    # ── ⑤ bet 对账 ──
    for i, row in enumerate(rows):
        if i >= len(blocks):
            break
        cell = row['cells'][-1] if row['cells'] else ''
        sheet_bets = set(BET_NAME_RE.findall(cell))
        action_bets = set(BET_NAME_RE.findall(blocks[i]))
        missing = sorted(sheet_bets - action_bets)
        if missing:
            out['bet_mismatched'].append({
                'label': row['label'], 'missing': missing,
                'sheet_bets': sorted(sheet_bets),
                'action_bets': sorted(action_bets)})

    bad = bool(out['declared_missing'] or out['count_mismatched']
               or out['label_mismatched'] or out['bet_mismatched']
               or out['sheet_ref_missing'])
    if bad:
        out['verdict'] = 'DRIFTED'
        parts = []
        if out['declared_missing']:
            parts.append('§0.1 没声明收敛成几件事')
        for c in out['count_mismatched']:
            parts.append('%s 说 %d 件、实际 %d 件'
                         % (c['where'], c['claimed'], c['actual']))
        if out['label_mismatched']:
            parts.append('两边的编号序列对不上（§0.1 %s / §9 %s）'
                         % ('、'.join(out['sheet_labels']),
                            '、'.join(out['action_labels'])))
            if out['sheet_side'] != out['action_side']:
                parts.append('**一页声称收敛、另一页没有**（§0.1 %s / §9 %s）'
                             % ('有' if out['sheet_side'] else '没有',
                                '有' if out['action_side'] else '没有'))
        for b in out['bet_mismatched']:
            parts.append('%s 承诺的 %s 在 §9 里没提到'
                         % (b['label'], '、'.join(b['missing'])))
        if out['sheet_ref_missing']:
            parts.append('§9 第 1 项没有引用 §0.1（两页之间没有连线）')
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('收敛成 %d 件 · %d 处声明全对得上 · §0.1 表 %d 行 · '
                         '§9 第 1 项 %d 条 · 编号序列一致 · bet 逐行对得上'
                         % (declared or 0, len(out['claims']),
                            out['sheet_rows'], out['action_items']))
    return out


def _table_rows(body):
    """表格的**数据行**（去掉表头与分隔行）。"""
    rows = []
    for line in (body or '').split('\n'):
        s = line.strip()
        if not s.startswith('|'):
            continue
        if re.match(r'^\|[\s\-|:]+\|$', s):   # 分隔行 `|---|---|`
            continue
        rows.append(s)
    return rows


def _split_cells(row):
    """一行 markdown 表格 → 单元格列表（去掉首尾两个空壳）。"""
    parts = row.split('|')
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [p.strip() for p in parts]


def _plain(text):
    """去掉 markdown 强调与反引号 —— 只留**字面名**（用于比较与报告）。"""
    return re.sub(r'[`*]', '', text or '').strip()


def _section_exists(text, num):
    """方案文档里有没有这个章节。

    ⚠ `10` 必须**不**匹配到 `10.5` —— 那是另一个章节。
    """
    pat = re.compile(r'^#{2,4}\s*' + re.escape(num)
                     + r'(?!\d)(?=\s|\.(?=\s)|、|$)', re.M)
    return pat.search(text or '') is not None


def _doc_exists(root, name):
    """仓库里有没有这个文档（根目录 / docs/ 下都算）。"""
    for rel in (name, os.path.join('docs', name)):
        if os.path.exists(os.path.join(root, rel)):
            return True
    return False


def _blockquote_blocks(body):
    """正文里连续的 `>` 块（每个块是一段**声明**）。"""
    blocks, cur = [], []
    for line in (body or '').split('\n'):
        s = line.strip()
        if s.startswith('>'):
            cur.append(s)
            continue
        if cur:
            blocks.append('\n'.join(cur))
            cur = []
    if cur:
        blocks.append('\n'.join(cur))
    return blocks


def _resolve_anchors(src, text, root):
    """一段文字里的锚点 → (**解析成功**的锚点数, 不可达列表）。

    三类锚点：
      * **探针** —— `channel_probe` ⇒ `scripts/<name>.py` 必须存在
      * **章节** —— `§5.27` ⇒ 方案文档里必须有这个章节
      * **文档** —— `DOC-LAYERS.md` ⇒ 仓库里必须有这个文件

    ⚠ 返回的是**解析成功**的个数，不是**提到**的个数 ——
    「提到一个不存在的锚点」必须**进不可达列表**，
    否则它会被算成「有出处」⇒ **假绿**（推广规则第三十三版的同族问题）。
    """
    missing = []
    resolved = 0
    probes = set(PROBE_NAME_RE.findall(src or ''))
    sections = set(PLAN_SECTION_REF_RE.findall(src or ''))
    docs = set(DOC_ANCHOR_RE.findall(src or ''))
    for p in sorted(probes):
        if os.path.exists(os.path.join(root, 'scripts', p + '.py')):
            resolved += 1
        else:
            missing.append({'kind': 'probe', 'ref': p})
    for s in sorted(sections):
        if _section_exists(text, s):
            resolved += 1
        else:
            missing.append({'kind': 'section', 'ref': '§' + s})
    for d in sorted(docs):
        if _doc_exists(root, d):
            resolved += 1
        else:
            missing.append({'kind': 'doc', 'ref': d})
    return resolved, missing


def _sep_pipes(line):
    """**单元格分隔符**管道的个数（两侧带空格，或行尾带空格）。

    ⚠ 不能只数 `|` —— 路径里的 glob（`<a|b|c>`）不是分隔符。
    """
    return len(re.findall(r'(?:\s\|\s|\s\|$)', line))


def _orphan_rows(body):
    """**掉出表格**的行：像表格行，却没以 `|` 开头。

    ⚠ 一旦有一行掉出表格，markdown 会**在那里把表格截断** ——
       后面的行全部渲染成正文 ⇒ **表格看起来是对的，实际少了一半**。
    ⚠ **缩进行不算**（列表里的嵌套表是合法 markdown）；
       代码块里的行也不算。
    """
    out = []
    in_fence = False
    for i, line in enumerate((body or '').split('\n')):
        s = line.rstrip()
        if s.lstrip().startswith('```'):
            in_fence = not in_fence
            continue
        if in_fence or not s.strip() or s.startswith('|'):
            continue
        if s.startswith('>'):
            continue          # blockquote 是散文
        if s[:1].isspace():
            continue
        if _sep_pipes(s) >= 2:
            out.append({'line': i + 1, 'text': s[:80]})
    return out


def audit_actions_file(ua_text, root):
    """`tasks/USER-ACTIONS.md` **自身**的自检（§5.36）。

    §9 段只把 USER-ACTIONS 当**被引用方**（§9 引的编号得在那儿存在）。
    这一段反过来：**清单自己的毛病**也得有人管 ——
    实测抓到**两个条目被整段复制成重复**（PR #69 追加 §5.34 实测时
    插了完整副本，而不是往已有条目里追加）⇒
    用户点完头勾掉一条、**另一条还挂着** ⇒ 那件事永远清不掉。

    四条判据：
      ① **编号唯一** —— 同一件事只有一个编号
      ② **条目有内容** —— 编号之后不能是空的
      ③ **`#N` 交叉引用存在** —— 正文里提到的另一个条目必须真实存在
      ④ **本仓路径存在** —— 只查**本仓自有前缀**；⚠ 跨仓 / 远端路径
         机器判定不了 ⇒ 不纳入核对范围
    """
    out = {'items': 0, 'duplicate_ids': [], 'empty_items': [],
           'dangling_refs': [], 'missing_paths': [],
           'repo_paths_checked': 0,
           'verdict': 'UNKNOWN', 'detail': ''}
    if not (ua_text or '').strip():
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = '读不到 `%s` ⇒ **不可判**（读不到 ≠ 0 ≠ 空）' % ACTIONS_DOC
        return out

    matches = list(ACTION_ITEM_RE.finditer(ua_text))
    out['items'] = len(matches)
    ids = [m.group(2) for m in matches]
    known = set(ids)
    for num in sorted(set(ids)):
        if ids.count(num) > 1:
            out['duplicate_ids'].append(num)

    for i, m in enumerate(matches):
        num = m.group(2)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(ua_text)
        body = ua_text[m.start():end]
        # ② 编号之后必须有内容（⚠ **不能用闭合的 `**` 判边界** ——
        #    标题里本身可能带 `**…**`，边界不可靠）
        head = body.split('\n', 1)[0]
        parts = head.split('**', 2)
        rest = parts[2] if len(parts) > 2 else ''
        if not rest.strip('：: 。.，,（(「“"'):
            out['empty_items'].append(num)
        # ③ `#N` 交叉引用必须存在
        # ⚠ 「引用自己」不必特判 —— 它**本来就在 `known` 里**
        for ref in sorted(set(ACTION_REF_RE.findall(body))):
            if ref not in known:
                out['dangling_refs'].append({'item': num, 'ref': ref})
        # ④ 本仓路径必须存在（**只查本仓自有前缀**）
        for path in sorted(set(REPO_PATH_RE.findall(body))):
            out['repo_paths_checked'] += 1
            if not os.path.exists(os.path.join(root, path)):
                out['missing_paths'].append({'item': num, 'path': path})

    bad = bool(out['duplicate_ids'] or out['empty_items']
               or out['dangling_refs'] or out['missing_paths'])
    if bad:
        out['verdict'] = 'DRIFTED'
        parts = []
        if out['duplicate_ids']:
            parts.append('%d 个编号重复（%s）'
                         % (len(out['duplicate_ids']),
                            '、'.join('#' + i for i in out['duplicate_ids'])))
        if out['empty_items']:
            parts.append('%d 个条目没内容' % len(out['empty_items']))
        if out['dangling_refs']:
            parts.append('%d 个交叉引用悬空' % len(out['dangling_refs']))
        if out['missing_paths']:
            parts.append('%d 个本仓路径不存在' % len(out['missing_paths']))
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('%d 个条目编号唯一 · 每条都有内容 · 交叉引用全存在 · '
                         '%d 处本仓路径全在'
                         % (out['items'], out['repo_paths_checked']))
    return out


def audit_metrics_page(text, root):
    """§7 度量表 与 §8 负向清单 的对账（§5.35）。

    这两页是**当前口径区**里最后两块没接机检的：
    §0.1 底片（§5.29）· §2/§6 假设层（§5.31）· §9 行动页（§5.32）都接了，
    **§7 与 §8 仍是纯手写** —— 实测 §7 有一行**两个指标挤在一起**（列数 17 ≠ 5），
    §8 的 **17 行里有 14 行没有出处**（凭空的负向约束 = 没人能核的话）。

    判据（全部只查**结构与出处**，不查数字 —— 见常量处的理由）：
      §7 ① **表格结构** —— 每行列数必须等于表头列数
      §7 ② **指标名唯一** —— 否则「22 行」里有两个同一件事，度量会被重复计
      §7 ③ **方向非空** —— 没有方向的指标 ⇒ 无法判断有没有变好
      §7 ④ **出处可达** —— 来源列的探针 / 章节 / 文档必须真实存在
      §7 ⑤ **行数对账** —— §7 自己声明的行数必须等于实际行数
      §7 ⑥ **负向指标五词齐备** —— 且每个词都要在 §8 有对应禁止条款
      §8 ⑦ **每行有出处** —— 负向约束必须能追到权威（AGENTS.md / 边界文档 / 章节）
      §8 ⑧ **是否定句** —— 「不做」列写成肯定句 = 一条要做的事
      §8 ⑨ **表格结构** —— 同 §7 ①
    """
    out = {
        'metrics_rows': 0, 'metrics_cols': 0,
        'structure_broken': [], 'duplicate_metrics': [],
        'missing_direction': [], 'unreachable_sources': [],
        'rows_without_source': [], 'declared_only_rows': [],
        'rowcount_claimed': None, 'rowcount_mismatched': False,
        'negative_metrics': {}, 'negative_terms_uncovered': [],
        'prohibitions_rows': 0,
        'prohibitions_structure_broken': [],
        'prohibitions_without_source': [], 'non_prohibitions': [],
        'prohibitions_unreachable_sources': [],
        'orphan_rows': [],
        # ⚠⚠⚠⚠⚠ **§7 ⑩ 重跑锚点**（§5.83）
        'anchor_column_present': False,
        'anchor_rows': 0, 'anchor_connected': 0, 'anchor_connectable': 0,
        'anchor_unconnectable': 0,
        'anchor_missing': [], 'anchor_claimed_but_no_decl': [],
        'anchor_without_timestamp': [], 'anchor_without_reason': [],
        'anchor_contradicts_decl': [],
        # ⚠⚠⚥⚠▣⚠▣ **§5.86：「不可接」的理由不许【只是那一个含糊词】**
        #   （推广规则第二百四十五版；⚠ **规则第二百四十二版：每条规则都得被工具盯住**）
        'anchor_vague_reason': [],
        # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑪ 声明路径的认领关系**（§5.84）
        'declared_paths_total': 0, 'declared_paths_claimed': 0,
        'declared_path_unclaimed': [], 'declared_probe_errors': [],
        'declared_claimers': 0,
        # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑫ 同一路径不许被两个探针认领**（§5.85）
        'declared_path_conflicts': [],
        # ⚠⚠⚥⚠⚥ **§5.85：声明计数口径 + §7 ⑬ 同一路径不许写两个值**
        'declared_claim_instances': 0, 'declared_claim_duplicates': 0,
        'declared_claim_conflicts': [],
        'verdict': 'UNKNOWN', 'detail': '',
    }

    body7 = slice_between(text, r'^##\s+7\.', r'^##\s+8\.')
    body8 = slice_between(text, r'^##\s+8\.', r'^##\s+9\.')
    if not body7 or not body7.strip():
        out['verdict'] = 'NO_METRICS_PAGE'
        out['detail'] = '方案里**没有 §7 度量表**'
        return out
    if not body8 or not body8.strip():
        out['verdict'] = 'NO_PROHIBITIONS_PAGE'
        out['detail'] = '方案里**没有 §8 负向清单**'
        return out

    # ── 掉出表格的行（两页都要查） ──
    for label, body in (('§7', body7), ('§8', body8)):
        for o in _orphan_rows(body):
            o['zone'] = label
            out['orphan_rows'].append(o)

    # ── §7 ──
    rows7 = _table_rows(body7)
    data7 = rows7[1:] if rows7 else []
    out['metrics_rows'] = len(data7)
    header_cells = _split_cells(rows7[0]) if rows7 else []
    out['metrics_cols'] = len(header_cells)
    ncols = len(header_cells)

    names = []
    for idx, row in enumerate(data7):
        cells = _split_cells(row)
        name = _plain(cells[0]) if cells else ''
        names.append(name)
        if ncols and len(cells) != ncols:
            out['structure_broken'].append({
                'row': idx + 1, 'cols': len(cells), 'expected': ncols,
                'name': name})
    seen = set()
    for name in names:
        if name and name in seen:
            out['duplicate_metrics'].append(name)
        seen.add(name)

    # ── §7 ⑩ **重跑锚点**（§5.83）──────────────────────────────
    #   ⚠ **每一行都要说清「这个数字能不能重跑核对」** ⇒ ⇒
    #   ⚠ **「不能」也要说出来（写原因）** ⇒ ⇒ **隐形腐格子被点名**
    #   ⚠ **判据全部打在【那一列】上**（不许拿整行做包含判断 —— 会被旁路）
    anchor_idx = None
    for i, h in enumerate(header_cells):
        if _plain(h) == '重跑锚点':
            anchor_idx = i
            break
    #   ⚠⚠⚠ **表里没有这一列 ⇒ 不逐行判**（**缺口不判红**）⇒
    #   ⇒ **报告里说一声**（「这一页没声明要核」本身就是读数）
    #   ⇒ ⇒ **而「真方案必须有这一列」由那条真实仓测试钉住**
    out['anchor_column_present'] = anchor_idx is not None
    for idx, row in enumerate(data7):
        cells = _split_cells(row)
        if not cells:
            continue
        name = _plain(cells[0])
        if anchor_idx is None:
            continue
        if len(cells) <= anchor_idx:
            out['anchor_missing'].append({'row': idx + 1, 'name': name,
                                          'why': '这一行的列数不够（没有「重跑锚点」格）'})
            continue
        out['anchor_rows'] += 1
        cell = _plain(cells[anchor_idx])
        m = ANCHOR_LABEL_RE.match(cell)
        if not m:
            out['anchor_missing'].append({'row': idx + 1, 'name': name,
                                          'why': '标签不是「已接 / 可接 / 不可接」'})
            continue
        label = m.group('label')
        note = m.group('note') or ''
        row_has_decl = bool(ANCHOR_DECL_RE.search(row))
        # ⚠⚠⚠⚠⚥⚠⚠ **§5.83 补测：`measured_from` 是【读数】的属性，不是【锚点】的属性**
        #   ⇒ ⇒ **三档标签都要带** —— ⚠ **「不可接」只说「核不了」，
        #   不说「哪天量的」** ⇒ ⇒ **一个没有观测时刻的数字照样会悄悄腐**
        #   ⇒ ⇒ ⚠ **所以三档共用同一个时间戳判据**（一个桶，不分档）
        if not ANCHOR_TS_RE.search(cell):
            out['anchor_without_timestamp'].append(
                {'row': idx + 1, 'name': name})
        if label == '已接':
            out['anchor_connected'] += 1
            if not row_has_decl:
                out['anchor_claimed_but_no_decl'].append(
                    {'row': idx + 1, 'name': name})
        elif label == '可接':
            out['anchor_connectable'] += 1
        else:
            out['anchor_unconnectable'] += 1
            # ⚠⚠⚠⚠⚥⚠⚠ **§5.83 补测：理由必须【除了时刻之外】还有内容** ——
            #   ⚠ **「不可接 · measured_from 2026-01-01」不是理由** ——
            #   ⚠ **它只是把时刻抄了一遍** ⇒ ⇒ ⚠ **长度检查会被它蒙过去**（假绿）
            #   ⇒ ⇒ ✅ **先把时刻从附注里摘掉，再看还剩多少理由**
            note_wo_ts = ANCHOR_TS_RE.sub('', note).strip(' ··')
            if len(note_wo_ts) < 6:
                out['anchor_without_reason'].append(
                    {'row': idx + 1, 'name': name})
            # ⚠⚠⚥⚠▣⚠▣ **§5.86：理由不许【只是那一个含糊词】** ——
            #   ⚠ **推广规则第二百四十五版**：「时变」两个字把四种完全不同的缺口
            #   ⚠ **混成了一个**（口径未统一 / 依赖未恢复外网 / 没有聚合角色 / 散文加总）
            #   ⚠ ⇒ ⇒ **读者无法判断该做什么** ⇒ ⇒ ⚠ **那行就白写了**
            #   ⚠⚠⚥ **判据是【整段等值】，不是包含** ⇒ ⇒
            #   ⚠ **「不只因为『时变』—— 是【没有聚合角色】」这种行必须放过**
            if VAGUE_ONLY_REASON_RE.match(note_wo_ts):
                out['anchor_vague_reason'].append(
                    {'row': idx + 1, 'name': name, 'reason': note_wo_ts})
            if row_has_decl:
                out['anchor_contradicts_decl'].append(
                    {'row': idx + 1, 'name': name})

    for idx, row in enumerate(data7):
        cells = _split_cells(row)
        if len(cells) < 4:
            continue
        name = _plain(cells[0])
        direction = _plain(cells[1])
        source = cells[3]
        if not direction or not any(ch in direction for ch in '↑↓—'):
            out['missing_direction'].append(name)
        reachable, missing = _resolve_anchors(source, text, root)
        for m in missing:
            m['metric'] = name
            out['unreachable_sources'].append(m)
        if not missing and reachable == 0:
            # 「上轮实测」/「本轮计时」＝ **诚实的声明**，不是缺口
            if re.search(r'上轮实测|本轮计时|未复测', source):
                out['declared_only_rows'].append(name)
            else:
                out['rows_without_source'].append(name)

    m = METRICS_ROWCOUNT_RE.search(body7)
    if m:
        out['rowcount_claimed'] = int(m.group(1))
        out['rowcount_mismatched'] = out['rowcount_claimed'] != out['metrics_rows']

    # ── §7 ⑪ **声明路径必须被某个探针认领**（§5.84）────────────────────
    # ⚠⚠⚥⚠⚥⚠⚥ **为什么这条判据住在「方案自审」这一侧，而不是探针侧** ——
    #   ⚠ **每个探针只认领自己那几条路径**（白名单是安全边界，规则 219）
    #   ⇒ ⇒ ⚠ **那么「§7 里写了一条谁都不认的路径」⇒ 没有探针会核它**
    #   ⇒ ⇒ ⚠ **那就是一条【永远不会被核对的声明】** —— 正是 §5.83 要治的病
    #   ⇒ ⇒ ✅ **所以「认领关系」由本探针管**（它管的是「方案自身」）
    #   ⚠⚠⚥ **而认领表是【自动发现】的**（扫各探针的 `DECLARED_METRICS`）
    #   ⇒ ⇒ **零维护 ⇒ 不可能与探针侧分叉**
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：用【归属图】而不是【并集】** ——
    #   ⚠ **并集看不出「谁认领的」** ⇒ ⇒ ⚠ **同一路径被两个探针认领时，
    #   ⚠   「24/24 被认领」照样通过，而两个探针读的是【不同的东西】**
    #   ⇒ ⇒ ✅ **所以这里取归属图** ⇒ ⇒ **重复认领要判红**（§7 ⑫）
    claim_map, probe_errors, claimers = declared_metric_claim_map(root)
    claimed = set(claim_map)
    out['declared_probe_errors'] = probe_errors
    out['declared_claimers'] = claimers
    # ⚠ **重复认领 = 同一个声明路径，两个探针各接各的读数** ⇒ ⇒ **静默错配**
    for _p, _v in sorted(claim_map.items()):
        if len(_v) > 1:
            out['declared_path_conflicts'].append(
                {'path': _p, 'claimers': sorted(_v)})
    zone_text, _zones = plan_declaration_zone(text)
    decls = parse_declared_claims(zone_text)
    # ⚠⚠⚥⚠⚥ **§5.85：实例数 vs 去重路径数** ⇒ **口径必须显式，不许只报一个数**
    #   ⚠ **§7 的表格里，一个指标可以出现在不止一行**（实测：「修订率」那行
    #   ⚠ **要引用「署名产出数」那行的分母**）⇒ ⇒ ⚠ **同一个指标被声明了两遍**
    #   ⇒ ⇒ ⚠ **重复不是缺陷**（不判红）⇒ ⇒ ⚠ **但「路径数」必须按去重算**
    _uniq, _dups, _conflicts = dedupe_declarations(decls)
    out['declared_claim_instances'] = len(decls)
    out['declared_claim_duplicates'] = len(_dups)
    out['declared_claim_conflicts'] = _conflicts
    seen_paths = set()
    for d in decls:
        p = d.get('path')
        if p in seen_paths:
            continue
        seen_paths.add(p)
        out['declared_paths_total'] += 1
        if p in claimed:
            out['declared_paths_claimed'] += 1
        elif claimed:
            # ⚠⚠⚥⚠⚥⚠⚥ **只有【有探针在认领】时才判红** ——
            #   ⚠ **否则「一个探针都没有」会变成「每条声明都无人认领」的假红**
            #   ⇒ ⇒ ⚠ **而那些声明本来就没人核**（没有探针会去看它们）
            #   ⇒ ⇒ ⚠ **所以：一个探针都没有 ⇒ 不可判（不判红），但要报出来**
            out['declared_path_unclaimed'].append({'path': p})

    # §7 末尾的负向指标段
    neg_block = ''
    for blk in _blockquote_blocks(body7):
        if '负向指标' in blk:
            neg_block = blk
            break
    missing_terms = [t for t in NEGATIVE_METRIC_TERMS if t not in neg_block]
    out['negative_metrics'] = {
        'block_found': bool(neg_block),
        'terms': list(NEGATIVE_METRIC_TERMS),
        'missing_terms': missing_terms,
    }

    # ── §8 ──
    rows8 = _table_rows(body8)
    data8 = rows8[1:] if rows8 else []
    out['prohibitions_rows'] = len(data8)
    header8 = _split_cells(rows8[0]) if rows8 else []
    ncols8 = len(header8)
    covered = set()
    for idx, row in enumerate(data8):
        cells = _split_cells(row)
        if ncols8 and len(cells) != ncols8:
            out['prohibitions_structure_broken'].append({
                'row': idx + 1, 'cols': len(cells), 'expected': ncols8,
                'name': _plain(cells[0]) if cells else ''})
            continue
        if not cells:
            continue
        name = _plain(cells[0])
        reason = cells[-1]
        if not NEGATION_RE.match(cells[0]):
            out['non_prohibitions'].append(name)
        reachable, missing = _resolve_anchors(reason, text, root)
        for m in missing:
            m['prohibition'] = name
            out['prohibitions_unreachable_sources'].append(m)
        if not missing and reachable == 0:
            out['prohibitions_without_source'].append(name)
        for t in NEGATIVE_METRIC_TERMS:
            if t in cells[0] or t in reason:
                covered.add(t)
    out['negative_terms_uncovered'] = sorted(
        t for t in NEGATIVE_METRIC_TERMS if t not in covered)

    bad = bool(out['structure_broken'] or out['duplicate_metrics']
               or out['missing_direction'] or out['unreachable_sources']
               or out['rows_without_source'] or out['rowcount_mismatched']
               or out['negative_metrics'].get('missing_terms')
               or out['prohibitions_structure_broken']
               or out['prohibitions_without_source'] or out['non_prohibitions']
               or out['prohibitions_unreachable_sources']
               or out['orphan_rows']
               or out['negative_terms_uncovered']
               # ⚠⚠⚠⚠⚠ **§7 ⑩ 重跑锚点**（§5.83）：契约不合约 ⇒ 判红
               or out['anchor_missing'] or out['anchor_claimed_but_no_decl']
               or out['anchor_without_timestamp']
               or out['anchor_without_reason']
               or out['anchor_contradicts_decl']
               # ⚠⚠⚥⚠▣⚠▣ **§5.86：「不可接」的理由不许只是含糊词**
               or out['anchor_vague_reason']
               # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑪ 声明路径的认领关系**（§5.84）
               or out['declared_path_unclaimed']
               # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑫ 同一路径不许被两个探针认领**（§5.85）
               or out['declared_path_conflicts']
               # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑬ 同一条声明不许写两个不同的值**（§5.85）
               #   ⚠ **文档自相矛盾 ⇒ 机器无关 ⇒ 可以判红**
               or out['declared_claim_conflicts'])
    if bad:
        out['verdict'] = 'DRIFTED'
        parts = []
        if out['structure_broken']:
            parts.append('§7 %d 行列数不对' % len(out['structure_broken']))
        if out['duplicate_metrics']:
            parts.append('§7 %d 个指标重名' % len(out['duplicate_metrics']))
        if out['missing_direction']:
            parts.append('§7 %d 行没方向' % len(out['missing_direction']))
        if out['unreachable_sources']:
            parts.append('§7 %d 个出处不可达' % len(out['unreachable_sources']))
        if out['rows_without_source']:
            parts.append('§7 %d 行追不到出处' % len(out['rows_without_source']))
        if out['rowcount_mismatched']:
            parts.append('§7 声明 %s 行、实际 %d 行'
                         % (out['rowcount_claimed'], out['metrics_rows']))
        if out['negative_metrics'].get('missing_terms'):
            parts.append('负向指标缺 %s'
                         % '、'.join(out['negative_metrics']['missing_terms']))
        if out['prohibitions_structure_broken']:
            parts.append('§8 %d 行列数不对'
                         % len(out['prohibitions_structure_broken']))
        if out['prohibitions_without_source']:
            parts.append('§8 %d 行追不到出处'
                         % len(out['prohibitions_without_source']))
        if out['prohibitions_unreachable_sources']:
            parts.append('§8 %d 个出处不可达'
                         % len(out['prohibitions_unreachable_sources']))
        if out['non_prohibitions']:
            parts.append('§8 %d 行不是否定句' % len(out['non_prohibitions']))
        if out['negative_terms_uncovered']:
            parts.append('负向指标 %s 在 §8 没有对应禁止条款'
                         % '、'.join(out['negative_terms_uncovered']))
        if out['orphan_rows']:
            parts.append('%d 行掉出表格' % len(out['orphan_rows']))
        if out['anchor_missing']:
            parts.append('§7 %d 行没写重跑锚点' % len(out['anchor_missing']))
        if out['anchor_claimed_but_no_decl']:
            parts.append('§7 %d 行写「已接」却没有机检声明'
                         % len(out['anchor_claimed_but_no_decl']))
        if out['anchor_without_timestamp']:
            parts.append('§7 %d 行没有 measured_from'
                         % len(out['anchor_without_timestamp']))
        if out['anchor_without_reason']:
            parts.append('§7 %d 行「不可接」却没写原因'
                         % len(out['anchor_without_reason']))
        if out['anchor_vague_reason']:
            parts.append('§7 %d 行「不可接」的理由只是个含糊词'
                         % len(out['anchor_vague_reason']))
        if out['anchor_contradicts_decl']:
            parts.append('§7 %d 行写「不可接」却有机检声明'
                         % len(out['anchor_contradicts_decl']))
        if out['declared_path_unclaimed']:
            parts.append('§7 %d 条声明路径没有探针认领'
                         % len(out['declared_path_unclaimed']))
        if out['declared_path_conflicts']:
            parts.append('§7 %d 条声明路径被多个探针认领'
                         % len(out['declared_path_conflicts']))
        if out['declared_claim_conflicts']:
            # ⚠⚠⚥⚠⚥ **§7 ⑬ 同一条声明不许写两个不同的值**（§5.85）
            #   ⚠ **这是【文档自相矛盾】** ⇒ ⇒ **机器无关** ⇒ ⇒ **可以判红**
            #   ⚠ **而「同一个指标在两行里各写一遍（值相同）」不是矛盾** ⇒ 不判红
            parts.append('§7 %d 处同一条声明写了两个不同的值'
                         % len(out['declared_claim_conflicts']))
        out['detail'] = '；'.join(parts)
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('§7 %d 行结构齐 · 出处全可达 · %d 行声明无即时锚点 · '
                         '⚠ **重跑锚点：已接 %d / 可接 %d / 不可接 %d** · '
                         '· 声明路径 %d/%d 被认领 · '
                         '§8 %d 行都有出处 · 负向指标五词都有对应禁止条款'
                         % (out['metrics_rows'], len(out['declared_only_rows']),
                            out['anchor_connected'], out['anchor_connectable'],
                            out['anchor_unconnectable'],
                            out['declared_paths_claimed'],
                            out['declared_paths_total'],
                            out['prohibitions_rows']))
    return out


def audit(root, plan_doc=PLAN_DOC, agents_doc=AGENTS_DOC,
          actions_doc=ACTIONS_DOC):
    out = {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'documents': [],
        'references': [],
        'missing_references': [],
        'unregistered_probes': [],
        'test_count_claims': [],
        'exit_code_claims': [],
        'angles': [],
        'probe_inventory': [],
        'summary': {},
    }

    # ── 本仓探针清单（权威来自实物，不是文档） ──
    scripts_dir = os.path.join(root, 'scripts')
    probes = []
    if os.path.isdir(scripts_dir):
        for fn in sorted(os.listdir(scripts_dir)):
            if fn.endswith('_probe.py'):
                probes.append(fn[:-3])
    out['probe_inventory'] = [{
        'probe': p,
        'script_exists': os.path.exists(os.path.join(scripts_dir, p + '.py')),
        'test_exists': os.path.exists(
            os.path.join(root, 'tests', 'test_%s.py' % p)),
    } for p in probes]

    # ── ① 引用存在性（只查 AGENTS.md：本仓运行契约登记表） ──
    agents_text = _read(os.path.join(root, agents_doc))
    plan_text = _read(os.path.join(root, plan_doc))
    section5_duplicates = audit_section5_duplicates(plan_text or '')
    out['section5_duplicates'] = section5_duplicates
    # ⚠⚠⚥⚠▣ **§5.116：外来章节号必须带来源标注**（⚠ 只读数、不判红）
    out['foreign_section_refs'] = audit_foreign_section_refs(plan_text or '')
    # ⚠⚠⚥⚠▣ **§5.117：小节号复用与指向落空**（⚠ 只读数、不判红）
    out['subsection_integrity'] = audit_subsection_integrity(plan_text or '')
    # ⚠⚠⚥⚠▣ **§5.118：门禁面全景**（⚠ 只读数、不判红）
    out['opt_in_faces'] = audit_opt_in_faces(root)
    out['documents'] = [
        {'path': plan_doc, 'exists': plan_text is not None},
        {'path': agents_doc, 'exists': agents_text is not None},
    ]
    # ⚠⚠⚥⚠▣ **§5.103：结构体检** —— ⚠ **章节号 / 推广规则号唯一性**
    out['structure'] = audit_structure(plan_text)
    # ⚠⚠⚥⚠§ **§5.112：规则号的两副面孔** —— ⚠ **同号两说 / 悬挂引用 / 缺前缀**
    #   ⚠ **只产读数、不判红**（⚠ **遵守「不再加门禁」**）⇒ ⇒ ⚠ **由合同测试钉住当前值**
    out['rule_registry'] = audit_rule_registry(plan_text)
    _rr = out['rule_registry'] or {}
    # ⚠⚠⚥⚠ **读不到 ≠ 崩** —— ⚠ **用 `.get()` 而不是 `[]`**：
    # ⚠ **否则「体检那一段被换掉」会让整个 audit() 抛 KeyError**
    # ⚠ ⇒ ⇒ ⚠ **判据变成【崩溃】而不是【断言失败】⇒ ⇒ ⚠ **那是「假抓住」**
    # ⚠ （推广规则第二百五十四版：语法坏了不算「判据在盯」；⚠ **崩了也一样不算**）
    _st = out['structure'] or {}
    out['summary']['structure_verdict'] = _st.get('verdict')
    out['summary']['duplicate_sections'] = len(_st.get('duplicate_sections') or [])
    out['summary']['duplicate_rules'] = len(_st.get('duplicate_rules') or [])
    out['summary']['sections_out_of_order'] = len(_st.get('out_of_order') or [])
    out['summary']['duplicate_subsections'] = len(
        _st.get('duplicate_subsections') or [])
    out['summary']['unregistered_duplicate_rules'] = len(
        _st.get('unregistered_duplicate_rules') or [])
    # ⚠⚠⚥⚠§ **§5.112 的三个读数**（⚠ **只报数**）
    #   ⚠⚠⚥ **⚠ 下面那几行会被【后面整个重建 summary】覆盖掉** ⇒ ⇒ ⚠ **白写**
    #   ⇒ ⇒ ✅ **真正的落点在那个 dict 里**（⚠ **见下**）
    out['summary']['rule_title_conflicts'] = len(
        _rr.get('rule_title_conflicts') or [])
    out['summary']['rule_dangling_refs'] = len(
        _rr.get('rule_dangling_refs') or [])
    out['summary']['rule_prefix_missing'] = len(
        _rr.get('rule_prefix_missing') or [])

    if agents_text is not None:
        refs = set(SCRIPT_REF_RE.findall(agents_text)) | \
            set(TEST_REF_RE.findall(agents_text))
        for ref in sorted(refs):
            exists = os.path.exists(os.path.join(root, ref))
            out['references'].append(
                {'doc': agents_doc, 'path': ref, 'exists': exists})
            if not exists:
                out['missing_references'].append(
                    {'doc': agents_doc, 'path': ref})

        # ── ② 登记完整性：每个探针在 AGENTS.md 里有没有被登记 ──
        blocks = parse_bullet_blocks(agents_text)
        ranges = block_line_numbers(agents_text)
        registered = {}
        for blk, (lo, hi) in zip(blocks, ranges):
            probe = block_probe(blk)
            if not probe:
                continue
            registered.setdefault(probe, []).append((blk, lo, hi))
        out['probe_inventory'] = [{
            'probe': p,
            'script_exists': os.path.exists(
                os.path.join(scripts_dir, p + '.py')),
            'test_exists': os.path.exists(
                os.path.join(root, 'tests', 'test_%s.py' % p)),
            'registered': p in registered,
            'declared_tests': None,
            'actual_tests': None,
        } for p in probes]
        for p in probes:
            out['unregistered_probes'].append(
                {'probe': p, 'registered': p in registered})
        out['unregistered_probes'] = [
            u for u in out['unregistered_probes'] if not u['registered']]

        # ── ③ 数字对账（AGENTS.md 的登记条目内 —— 归属可靠） ──
        #   `tests.<module>` 是独立通道：非探针套件不必借用探针身份，
        #   但必须同样接受声明与静态实物对账，失败不能静默。
        module_claims = []
        for blk, (lo, hi) in zip(blocks, ranges):
            for claim in extract_claims(blk['text']):
                if claim.get('module'):
                    module_claims.append((claim, lo))
        for claim, lo in module_claims:
            target = os.path.join(root, 'tests', '%s.py' % claim['module'])
            scope = claim.get('scope', 'module')
            if scope != 'module':
                target_actual = count_scope_tests(target, claim['scope'])
                subject = 'tests.%s.%s' % (claim['module'], scope)
            else:
                subject = 'tests.%s' % claim['module']
                target_actual = count_tests(target)
            out['test_count_claims'].append({
                'doc': agents_doc, 'probe': None, 'module': claim['module'],
                'subject': subject,
                'kind': 'module',
                'claimed': claim['value'], 'actual': target_actual,
                'line': lo + claim['line'] - 1,
                'matches': claim['value'] == target_actual,
                'overstated': target_actual is not None and
                              claim['value'] > target_actual,
            })
        for probe, entries in sorted(registered.items()):
            actual = count_tests(
                os.path.join(root, 'tests', 'test_%s.py' % probe))
            if actual is None:
                continue
            for blk, lo, hi in entries:
                for claim in extract_claims(blk['text']):
                    if claim.get('module'):
                        continue
                    target_actual = actual
                    subject = probe
                    out['test_count_claims'].append({
                        'doc': agents_doc, 'probe': probe,
                        'module': None, 'subject': subject,
                        'kind': 'probe',
                        'claimed': claim['value'], 'actual': target_actual,
                        'line': lo + claim['line'] - 1,
                        'matches': claim['value'] == target_actual,
                        'overstated': claim['value'] > target_actual,
                    })
            for item in out['probe_inventory']:
                if item['probe'] == probe:
                    item['actual_tests'] = actual
                    item['declared_tests'] = max(
                        [c['claimed'] for c in out['test_count_claims']
                         if c['probe'] == probe] or [None])

        # ── ④ 退出码对账（AGENTS.md 的登记条目内） ──
        for probe, entries in sorted(registered.items()):
            for blk, lo, hi in entries:
                for ec in extract_exit_codes(blk['text']):
                    present = source_has_exit_code(
                        os.path.join(root, 'scripts', '%s.py' % probe),
                        ec['code'])
                    if present is None:
                        continue
                    out['exit_code_claims'].append({
                        'doc': agents_doc, 'probe': probe, 'code': ec['code'],
                        'line': lo + ec['line'] - 1, 'in_source': present,
                    })

    # ── ⑤ 角度覆盖度 + 方案里的探针是否都已登记 ──
    if plan_text is not None:
        out['angles'] = collect_angles(plan_text)
        plan_probes = sorted(set(PROBE_NAME_RE.findall(plan_text)))
        registered_names = {u['probe'] for u in out['unregistered_probes']}
        out['plan_probes_not_registered'] = [
            p for p in plan_probes if p in registered_names]

    # ── ⑥ §0.1「一页底片」一致性（这一页是人唯一会整页读的） ──
    if plan_text is not None:
        out['sheet'] = audit_sheet(plan_text, len(probes))

    # ── ⑦ §2 拍板层 / §6 bet 层：出处 + 角度个数一致性 ──
    if plan_text is not None:
        out['layers'] = audit_layers(plan_text, len(out['angles']))

    # ── ⑧ §9「行动页」：用户唯一会照着做的入口（§5.32） ──
    ua_text = _read(os.path.join(root, actions_doc))
    out['documents'].append(
        {'path': actions_doc, 'exists': ua_text is not None})
    if plan_text is not None:
        out['action_page'] = audit_action_page(
            plan_text, ua_text, os.path.basename(plan_doc), len(out['angles']))

    # ── ⑨ §7 度量表 / §8 负向清单：当前口径区最后两块（§5.35） ──
    if plan_text is not None:
        out['metrics_page'] = audit_metrics_page(plan_text, root)

    # ── ⑩ USER-ACTIONS 清单自身（§5.36） ──
    out['actions_file'] = audit_actions_file(ua_text, root)

    # ── ⑪ §0.1 ↔ §9「三件事」收敛对账（§5.38） ──
    if plan_text is not None:
        out['convergence'] = audit_convergence(plan_text)

    # ── ⑫ 撤回登记 vs 当前口径区（§5.80 审计逼出来的） ──
    #   ⚠ 同一份文档内部自相矛盾（§5.x 改了、§9/§10/§11 没跟着改）⇒ **人眼查不出来**
    if plan_text is not None:
        out['retractions'] = audit_retractions(plan_text)

    # ── 汇总 ──
    # 「当前口径」= 该探针在登记处声明的**最大**项数
    # （历史小节可能声明过更小的值 —— 那是过程记录，不是当前基线）
    current = {}
    for c in out['test_count_claims']:
        key = (c['doc'], c['subject'], c['claimed'])
        prev = current.get(key)
        if prev is None or c['claimed'] > prev['claimed']:
            current[key] = c
    out['current_claims'] = [
        {'doc': k[0], 'probe': v['probe'], 'subject': k[1],
         'claimed': v['claimed'], 'actual': v['actual'],
         'matches': v['matches']}
        for k, v in sorted(current.items())]
    # ⚠ 漂移判定**必须**由 `matches` 驱动 —— 让它成为唯一真值来源，
    # 否则「对不对得上」这个字段就只是个摆设。
    out['current_claim_mismatches'] = [
        c for c in out['current_claims'] if not c['matches']]
    overstated = [c for c in out['test_count_claims'] if c['overstated']]
    exit_mismatch = [c for c in out['exit_code_claims'] if not c['in_source']]
    angles_without = [a['angle'] for a in out['angles'] if not a['has_probe']]
    # 每个探针都必须自带合同测试 —— 少了测试的探针是**静默的洞**：
    # 它照样能跑、照样能出读数，但**没人守着它的行为**
    probes_without_test = [p['probe'] for p in out['probe_inventory']
                           if not p.get('test_exists')]
    out['probes_without_test'] = probes_without_test
    sheet = out.get('sheet') or {}
    sheet_bad = bool(sheet.get('verdict') == 'DRIFTED')
    layers = out.get('layers') or {}
    layers_bad = bool(layers.get('verdict') == 'DRIFTED')
    action = out.get('action_page') or {}
    action_bad = bool(action.get('verdict') == 'DRIFTED')
    metrics = out.get('metrics_page') or {}
    metrics_bad = bool(metrics.get('verdict') == 'DRIFTED')
    actions_file = out.get('actions_file') or {}
    actions_bad = bool(actions_file.get('verdict') == 'DRIFTED')
    conv = out.get('convergence') or {}
    conv_bad = bool(conv.get('verdict') == 'DRIFTED')
    retr = out.get('retractions') or {}
    retr_bad = bool(retr.get('verdict') == 'DRIFTED')
    out['summary'] = {
        'probes_in_repo': len(out['probe_inventory']),
        'references_checked': len(out['references']),
        'missing_references': len(out['missing_references']),
        'unregistered_probes': len(out['unregistered_probes']),
        'probes_without_test': len(probes_without_test),
        'count_claims_checked': len(out['test_count_claims']),
        'count_claims_overstated': len(overstated),
        'current_claims_mismatched': len(out['current_claim_mismatches']),
        'exit_code_claims_checked': len(out['exit_code_claims']),
        'exit_code_claims_mismatched': len(exit_mismatch),
        'angles_total': len(out['angles']),
        'angles_without_probe': angles_without,
        'sheet_verdict': sheet.get('verdict'),
        'sheet_probe_count_mismatched': len(
            [c for c in sheet.get('probe_count_claims', [])
             if not c['matches']]),
        'sheet_missing_angles': len(sheet.get('missing_angles', [])),
        'sheet_trace_mismatched': len(sheet.get('trace_mismatches', [])),
        'sheet_rows_without_trace': len(sheet.get('rows_without_trace', [])),
        'sheet_rows_without_measured_from': len(
            sheet.get('rows_without_measured_from', [])),
        'sheet_rows_with_undefined_window': len(
            sheet.get('rows_with_undefined_window', [])),
        'sheet_rows_with_unclassified_undecidable': len(
            sheet.get('rows_with_unclassified_undecidable', [])),
        'sheet_rows_too_long': len(sheet.get('rows_too_long', [])),
        # ⚠⚠⚥⚠▣⚠▣ **§5.88：§0.1「机检」列的三个数也要进 summary** ——
        #   ⚠ **「缺口不判红」不等于「缺口不报」**（§5.83 的同一条纪律）
        #   ⇒ ⇒ **缺口 / 矛盾 都必须有人看得见**
        'sheet_machine_column_rows': sheet.get('machine_column_rows', 0),
        'sheet_rows_without_declaration': len(
            sheet.get('rows_without_declaration', [])),
        'sheet_decl_value_not_in_reading': len(
            sheet.get('decl_value_not_in_reading', [])),
        'layers_verdict': layers.get('verdict'),
        'layers_rows_without_source': len(layers.get('rows_without_source', [])),
        'layers_angle_count_mismatched': len(
            layers.get('angle_count_mismatched', [])),
        'action_page_verdict': action.get('verdict'),
        'action_page_missing': len(action.get('missing', [])),
        'action_page_ghost': len(action.get('ghost', [])),
        'action_page_done_listed': len(action.get('done_listed', [])),
        'action_page_angle_count_mismatched': len(
            action.get('angle_count_mismatched', [])),
        'action_page_heading_count_mismatched': bool(
            action.get('heading_count_mismatched')),
        'metrics_page_verdict': metrics.get('verdict'),
        'metrics_rows': metrics.get('metrics_rows'),
        'metrics_structure_broken': len(metrics.get('structure_broken', [])),
        # ⚠⚠⚠⚠⚠ **§7 重跑锚点覆盖率**（§5.83）
        'metrics_anchor_rows': metrics.get('anchor_rows'),
        'metrics_anchor_connected': metrics.get('anchor_connected'),
        'metrics_anchor_connectable': metrics.get('anchor_connectable'),
        'metrics_anchor_unconnectable': metrics.get('anchor_unconnectable'),
        'metrics_anchor_missing': len(metrics.get('anchor_missing', [])),
        'metrics_anchor_claimed_but_no_decl': len(
            metrics.get('anchor_claimed_but_no_decl', [])),
        'metrics_anchor_without_timestamp': len(
            metrics.get('anchor_without_timestamp', [])),
        'metrics_anchor_without_reason': len(
            metrics.get('anchor_without_reason', [])),
        'metrics_anchor_vague_reason': len(
            metrics.get('anchor_vague_reason', [])),
        'metrics_anchor_contradicts_decl': len(
            metrics.get('anchor_contradicts_decl', [])),
        # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑪ 声明路径的认领关系**（§5.84）
        'metrics_declared_paths_total': metrics.get('declared_paths_total'),
        'metrics_declared_paths_claimed': metrics.get('declared_paths_claimed'),
        'metrics_declared_path_unclaimed': len(
            metrics.get('declared_path_unclaimed', [])),
        # ⚠⚠⚥⚠⚥⚠⚥ **§7 ⑫ 同一路径不许被两个探针认领**（§5.85）
        'metrics_declared_path_conflicts': len(
            metrics.get('declared_path_conflicts', [])),
        # ⚠⚠⚥⚠⚥ **§5.85：声明计数口径**（实例 vs 去重路径）
        'metrics_declared_claim_instances': metrics.get('declared_claim_instances'),
        'metrics_declared_claim_duplicates': metrics.get('declared_claim_duplicates'),
        'metrics_declared_claim_conflicts': len(
            metrics.get('declared_claim_conflicts', [])),
        'metrics_declared_claimers': metrics.get('declared_claimers'),
        'metrics_rows_without_source': len(
            metrics.get('rows_without_source', [])),
        'metrics_unreachable_sources': len(
            metrics.get('unreachable_sources', [])),
        'metrics_declared_only_rows': len(
            metrics.get('declared_only_rows', [])),
        'prohibitions_rows': metrics.get('prohibitions_rows'),
        'prohibitions_without_source': len(
            metrics.get('prohibitions_without_source', [])),
        'prohibitions_unreachable_sources': len(
            metrics.get('prohibitions_unreachable_sources', [])),
        'negative_terms_uncovered': len(
            metrics.get('negative_terms_uncovered', [])),
        'orphan_rows': len(metrics.get('orphan_rows', [])),
        'actions_file_verdict': actions_file.get('verdict'),
        'actions_file_duplicate_ids': len(
            actions_file.get('duplicate_ids', [])),
        'actions_file_dangling_refs': len(
            actions_file.get('dangling_refs', [])),
        'actions_file_missing_paths': len(
            actions_file.get('missing_paths', [])),
        'convergence_verdict': conv.get('verdict'),
        'convergence_declared': conv.get('declared'),
        'convergence_count_mismatched': len(conv.get('count_mismatched', [])),
        'convergence_label_mismatched': bool(conv.get('label_mismatched')),
        'convergence_bet_mismatched': len(conv.get('bet_mismatched', [])),
        'convergence_sheet_ref_missing': bool(conv.get('sheet_ref_missing')),
        # ⚠⚠⚠⚠⚠ **撤回残留**（§5.80 审计）：§5.x 里改掉的断言，
        #   **若 §0.1/§9/§10/§11 还在逐字断言 ⇒ 文档内部自相矛盾** ⇒ **判红**
        'retractions_verdict': retr.get('verdict'),
        'retractions_registered': len(retr.get('retracted', [])),
        'retractions_still_present': len(retr.get('still_present', [])),
        # ⚠⚠⚠⚠⚠⚠ **§5.82：扫了几区 / 有几区切不干净** ——
        #   ⚠ **「切不干净」= 那一区根本没被扫**（起点在、终点不在）
        #   ⇒ ⇒ **不许报「没有残留」** ⇒ ⇒ 判**不可判**（不是「一致」）
        'retractions_zones_scanned': len(retr.get('zones_scanned', [])),
        'retractions_zones_absent': len(retr.get('zones_absent', [])),
        'retractions_zones_unbounded': len(retr.get('zones_unbounded', [])),
        # ⚠⚠⚠⚠⚠⚠ **空关键词的登记**（§5.82）：写错了 ⇒ 静默的 ⇒ 必须报出来
        'retractions_invalid_marks': len(retr.get('invalid_marks', [])),
        'duplicate_section_numbers': len(
            section5_duplicates.get('duplicates', [])),
        'unregistered_duplicate_section_numbers': len(
            section5_duplicates.get('unregistered_duplicates', [])),
        # ⚠⚠⚥⚠▣ **§5.116：外来章节号**（⚠ 「同名」不等于「同一个东西」）
        'foreign_section_refs': (
            (out.get('foreign_section_refs') or {}).get('foreign_refs')),
        'foreign_section_refs_unannotated': len(
            (out.get('foreign_section_refs') or {}).get('unannotated') or []),
        # ⚠⚠⚥⚠▣ **§5.117：小节号三个口径分开数**（⚠ 「同名」不等于「同一个东西」）
        'reused_subsection_markers': len(
            (out.get('subsection_integrity') or {}).get('reused_markers') or []),
        'dangling_section_pointers': len(
            (out.get('subsection_integrity') or {}).get('dangling_pointers') or []),
        'ambiguous_section_pointers': len(
            (out.get('subsection_integrity') or {}).get('ambiguous_pointers') or []),
        'section_pointer_count': (
            (out.get('subsection_integrity') or {}).get('pointer_count')),
        # ⚠⚠⚥⚠▣ **§5.118：门禁面**（⚠ 「绿灯的边界」就写在这三个数里）
        'opt_in_face_count': (
            (out.get('opt_in_faces') or {}).get('face_count')),
        'opt_in_faces_unregistered': len(
            (out.get('opt_in_faces') or {}).get('unregistered_faces') or []),
        'opt_in_faces_not_run_by_sweep': len(
            (out.get('opt_in_faces') or {}).get('faces_not_run_by_sweep') or []),
        # ⚠⚠⚥⚠§ **§5.112 的三个读数**（⚠ **只报数、不判红** —— 遵守「不再加门禁」）
        #   ⚠⚠⚥ **⚠ 必须放在【这个 dict】里** ⇒ ⇒ ⚠ **上面 `out['summary'][...]`
        #   的那几行会被【这里整个重建 summary】覆盖掉** ⇒ ⇒ ⚠ **白写**
        'rule_title_conflicts': len(
            (_rr or {}).get('rule_title_conflicts') or []),
        'rule_dangling_refs': len(
            (_rr or {}).get('rule_dangling_refs') or []),
        'rule_prefix_missing': len(
            (_rr or {}).get('rule_prefix_missing') or []),
        'drifted': bool(out['missing_references'] or out['unregistered_probes']
                        or overstated or exit_mismatch
                        or out['current_claim_mismatches']
                        or probes_without_test or sheet_bad or layers_bad
                        or action_bad or metrics_bad or actions_bad
                        or conv_bad or retr_bad
                        or bool(section5_duplicates.get(
                            'unregistered_duplicates'))
                        or bool(_st.get('unregistered_duplicate_rules'))),
    }
    return out


# ⚠⚠⚥⚠▣⚠▣ **§5.103：编号唯一性体检** —— ⚠ **重号是并发合入的常态，而它一直是静默的**
#
# ⚠⚠⚥⚠▣ **为什么它一直静默** —— ⚠ **`collect_section5_angles()` 是「号 ⇒ 内容」的字典**
#   ⇒ ⇒ ⚠ **重号必然被后者静默覆盖** ⇒ ⇒ ⚠ **没有任何一层会报它**
#   ⇒ ⇒ ⚠ **这就是「静默零比红更危险」的又一个实例**（推广规则第七版）
#
# ⚠⚠⚥⚠▣ **两条判据的口径（都是本波踩出来的）** ——
#   ① **章节号**：`### 5.x` 标题的编号不得重复 ⇒ ⇒ ⚠ **重复时逐个点名**
#   ② **推广规则号**：⚠ **「定义点」= 规则号独占一行** ——
#      ⚠ **行内引用不算定义**（⚠ **§5.101 自己就有一处行内引用** ⇒ ⚠ **按「出现过」算会把
#      自己的引用误判成重号**）⇒ ⇒ ✅ **判据要求规则号是【该行的开头】**
#      ⚠⚠⚥⚠ **规则号后面允许带一句说明**（⚠ **§5.103 改号时留的痕迹就是这种形状**：
#      `**推广规则第 261 版**（⚠ **原与第 251 版撞号**）：`）
RULE_DEF_RE = re.compile(
    r'^\s*(?:>\s*)?(?:[⇒⚠\s]*)?\*\*推广规则第([一二三四五六七八九十百零〇]{1,8})版\*\*'
    r'(?:（[^）]*）)?\s*[：:]')
STRUCTURE_NUMBER_EXEMPTIONS = frozenset({
    '三十一',
})


def _sec_num(number):
    """⚠ **'5.101' → (5, 101)** —— ⚠ **按数值比，不按字符串比**（⚠ **'5.9' > '5.100' 字符串上成立、数值上不成立**）。"""
    try:
        parts = number.split('.')
        return tuple(int(p) for p in parts)
    except (ValueError, AttributeError):
        return None


# ⚠⚠⚥⚠▣ **§5.117：小节号与指向的第二副面孔** ——
#   ⚠⚠⚥⚠▣⚠▣ **三个口径必须分开数，否则就会像 §5.102 那样混成一个数** ——
#   ① **真重复**（同一作用域里逐字相同的圈号出现两次）⇒ ⇒ ⚠ **那才是「指向歧义」**
#      （⚠ 已在 `duplicate_subsections` 里 ⇒ ⚠ **§5.117 不重造**）
#   ② **续号形态**（同一圈号既以本体出现、又以「③之二 / ③-2 / ⑦′」出现）
#      ⇒ ⇒ ⚠ **那不是歧义**（⚠ 续号读作「③ 的第二部分」⇒ 指向不歧义）
#      ⇒ ⇒ ⚠ **那是「插号痕迹」**（⚠ 上游 #172 的约定：续号要占自己的槽位）
#   ③ **指向落空**（⚠ 「详见 ⑦」但那一节里没有 ⑦ / 有两个 ⑦）
#      ⇒ ⇒ ⚠ **那才是真缺陷**（⚠ 读者按指向找不到东西）
#
# ⚠⚠⚥ **⚠ 举例不是指向** ⇒ ⇒ ⚠ **反引号 / 「」 / 『』 / “” 里的内容要抹掉**
#   ⇒ ⇒ ⚠ **抹掉之后扫到的才是真指向**
#
# ⚠⚠⚥ **⚠ 裸号按【本节】解析** ⇒ ⇒ ⚠ **所以约定：跨节的小节指向必须写出节号**
#   （⚠ 「§5.43 ③」⇒ ⚠ 目标节与号都可核；⚠ 「详见 ③」⇒ ⚠ 只能是本节）
POINTER_EXAMPLE_RES = (
    re.compile(r'`[^`]*`'),
    re.compile(r'「[^」]*」'),
    re.compile(r'『[^』]*』'),
    re.compile(r'“[^”]*”'),
)
# ⚠ **局部指向的动词表** ⇒ ⚠ **只收明确的指向词**（⚠ 收「其中 / 按」会假红）
LOCAL_POINTER_RE = re.compile(
    r'(?:详见|参见|见|落在|落到|指向)\s*\**([①-⑮])(?![①-⑮])')
# ⚠ **跨节指向** ⇒ ⚠ **目标节号 + 圈号**（⚠ 「§5.43 的 ③」也算）
CROSS_POINTER_RE = re.compile(
    r'§\s*(\d+\.\d+)\s*(?:的\s*)?\**([①-⑮])(?![①-⑮])')


def _mask_pointer_examples(line):
    """⚠ **把「举例」抹成等长空格** —— ⚠ **只抹内容，保留列位置**。

    ⚠ **⚠ 千万别把整行抹掉** —— ⚠ **同行的真指向会一起消失 ⇒ 假绿**。
    """
    out = line
    for rx in POINTER_EXAMPLE_RES:
        out = rx.sub(lambda mm: ' ' * len(mm.group(0)), out)
    return out


def _subsection_suffix_kind(m):
    """⚠ **小节号的后缀形态** —— ⚠ **与 `audit_structure` 同一套口径**。

    ⇒ ⇒ **返回** `(kind, ordinal)`：
      - ⚠ `('circle', 1)` ⇒ **本体**（⚠ 独占一个槽位）
      - ⚠ `('dot', n)` ⇒ **子项**（⚠ 「⑤.1」是 ⑤ 的子项 ⇒ **不是重复**）
      - ⚠ `('hyphen' / 'prime' / 'word', n)` ⇒ **续号**（⚠ 复用同一个槽位）
    """
    prefix_len = len(m.group(1)) + 1 + len(m.group(2))
    suffix = m.group(0)[prefix_len:]
    if m.group(3):
        return 'dot', int(m.group(3))
    if m.group(4):
        return 'hyphen', int(m.group(4))
    if suffix.startswith('′'):
        return 'prime', 1
    if suffix.startswith('之二'):
        return 'word', 1
    if len(suffix) >= 2 and suffix[1] in '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮':
        return 'nested', '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮'.index(suffix[1]) + 1
    return 'circle', 1


# ⚠⚠⚥⚠▣ **§5.118：门禁面不许悄悄长出来** ——
#   ⚠ **面清单从【探针源码】推导**（⚠ **不许手写一份 ⇒ 那会腐**）
#   ⚠ **「唯一实现」在 `scripts/opt_in_faces.py`**（⚠ 与 runner 共用一份）
#   ⚠ **登记清单在 `docs/OPT-IN-FACES.md`**（⚠ 人读的表 ＋ 机器读的来源）
INVENTORY_ROW_RE = re.compile(
    r'^\|\s*`([a-z_]+_probe)`\s*\|\s*`(--fail-on-[a-z-]+)`\s*\|')


def audit_opt_in_faces(root, inventory_rel='docs/OPT-IN-FACES.md'):
    """⚠⚠⚥⚠▣ **§5.118：探针的「门禁面」全景** —— ⚠ **只产读数、不判红**。

    ⚠⚠⚥⚠▣⚠▣ **这一面回答的是「绿灯的边界」** ——
      ⚠ **日常巡检跑的是 `[探针, --json]`**（⚠ **没有任何 `--fail-on-*`**）
      ⇒ ⇒ ⚠ **⇒ 探针自己的门禁面【一个都不被日常巡检调用】**
      ⇒ ⇒ ⚠⚠⚥ **⇒ 它们红了也没人看见**（⚠ 实测 2026-10-27：⚠ **15 个面两机都红**）

    ⚠ **两条读数** ——
      ① **未登记的面**（⚠ 源码里有、清单里没有）⇒ ⇒ **面不许悄悄长出来**
      ② **日常巡检不调用的面**（⚠ ⇒ **绿灯的边界**）

    ⚠ **⚠ 读不到 ≠ 零个面** —— ⚠ **源码读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    empty = {'readable': False, 'face_count': 0, 'registered_count': 0,
             'unregistered_faces': [], 'faces_not_run_by_sweep': [],
             'sweep_face_flags': [], 'sweep_face_flags_possible': []}
    try:
        import opt_in_faces as _faces  # ⚠ 唯一实现（§5.118）
        faces = _faces.unique_faces(root)
    except Exception as exc:  # ⚠⚠⚥ **不许把异常吞成「零个面」**
        out = dict(empty)
        out['error'] = 'faces_source_unreadable:%s' % exc
        return out
    # ⚠ **巡检器实际传的旗标** ⇒ ⇒ **它调了哪些面**
    #   ⚠⚠⚥⚠▣ **⚠ 必须从【调用点】推导**（⚠ AST）——
    #   ⚠ **按文本扫会撞上 docstring 里的一句提及**
    #   ⇒ ⇒ ⚠ **⇒ 那是假绿**（⚠ 判据说「巡检器跑了这个面」⇒ ⚠ 实际没跑）
    sweep_flags = set()
    sweep_path = os.path.join(root, 'scripts', 'declaration_drift_sweep.py')
    sweep_readable = os.path.exists(sweep_path)
    # ⚠⚠⚥⚠▣ **⚠ 两个口径必须分开**（⚠ §5.117 的老规矩：一个数有好几个口径 ⇒ 它不是数）
    #   ⚠ **紧口径**：⚠ 只认「进程启动函数的实参」⇒ ⇒ **确证被调用**
    #   ⚠ **宽口径**：⚠ 源码里任何一个非 docstring 的旗标字面量⇒ ⇒ **可能被调用**
    #   ⚠⚠⚥ **⇒ 判「没被调用」必须用【宽口径】**（⚠ 宁可多报「可能被调用」）
    #   ⇒ ⇒ ⚠ **也不要把「调了」说成「没调」**（⚠ **假绿优先堵**）
    sweep_possible = set()
    if sweep_readable:
        sweep_flags = _faces.called_flags(sweep_path)
        sweep_possible = _faces.wired_flags(sweep_path)
    # ⚠ **已登记的**（人读的清单文档）
    registered = set()
    inv_path = os.path.join(root, inventory_rel)
    inv_readable = os.path.exists(inv_path)
    if inv_readable:
        try:
            with open(inv_path, encoding='utf-8') as fh:
                for line in fh:
                    m = INVENTORY_ROW_RE.match(line)
                    if m:
                        registered.add((m.group(1), m.group(2)))
        except OSError:
            inv_readable = False
    unregistered = [list(f) for f in faces if f not in registered]
    not_run = [list(f) for f in faces if f[1] not in sweep_possible]
    return {
        'readable': bool(sweep_readable and inv_readable),
        'face_count': len(faces),
        'registered_count': len(registered),
        'unregistered_faces': unregistered,
        'faces_not_run_by_sweep': not_run,
        'sweep_face_flags': sorted(sweep_flags),
        'sweep_face_flags_possible': sorted(sweep_possible),
        'inventory_readable': inv_readable,
        'sweep_readable': sweep_readable,
    }


def audit_subsection_integrity(text):
    """⚠⚠⚥⚠▣ **§5.117：小节号的复用与指向的落空** —— ⚠ **只产读数、不判红**。

    ⚠⚠⚥⚠▣⚠▣ **这一面补的是 §5.102 留下的债** ——
      ⚠ **那一波把两个口径混成了一个数**（⚠ 「5 节残留」＝ 1 节真重复 ＋ 4 节续号形态）
      ⇒ ⇒ ⚠ **⇒ 本面把三个口径分开数**（⚠ **「同名」不等于「同一个东西」** —— ⚠ 同 #66）
      ⇒ ⇒ ⚠ **且本面只认【指向能不能落地】**（⚠ 那才是读者会撞上的东西）

    ⚠ **⚠ 读不到 ≠ 零缺陷** —— ⚠ **文本读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    if not text:
        return {'readable': False, 'reused_markers': [], 'dangling_pointers': [],
                'pointer_count': 0, 'ambiguous_pointers': []}
    lines = text.split('\n')
    # ── ① 走标题：收集每个作用域的圈号 ──
    scopes = []
    by_number = {}
    cur = None
    for lineno, ln in enumerate(lines, 1):
        h = re.match(r'^(#{2,3})\s+(\d+(?:\.\d+)*)', ln)
        if h:
            cur = {'number': h.group(2), 'title': ln.strip()[:70],
                   'plain': {}, 'all_marks': set(), 'items': [], 'line': lineno}
            scopes.append(cur)
            by_number.setdefault(cur['number'], cur)
            continue
        if cur is None:
            continue
        m = SUBSECTION_RE.match(ln)
        if not m or NESTED_LABEL_RE.match(ln):
            continue
        kind, ordinal = _subsection_suffix_kind(m)
        label = m.group(2)
        cur['all_marks'].add(label)
        cur['items'].append({'line': lineno, 'label': label, 'kind': kind,
                              'ordinal': ordinal, 'level': len(m.group(1)),
                              'title': ln.strip()[:80]})
        if kind == 'circle':
            cur['plain'].setdefault(label, []).append(lineno)
    # ── ② 续号形态：同一圈号既有本体又有续号 ⇒ 槽位被复用 ──
    reused = []
    for scope in scopes:
        by_label = {}
        for item in scope['items']:
            by_label.setdefault(item['label'], []).append(item)
        for label, items in sorted(by_label.items()):
            # ⚠⚠⚥ **⚠ 层级就是判据** ——
            #   ⚠ **同层 + 同圈号 + 一边本体一边续号 ⇒ 槽位被复用**
            #   ⚠ **更深一层 ⇒ 那是【子项】**（⚠ 「④-1 / ④-2」是 ④ 的子项 ⇒ 合法层级）
            #   ⚠ **⚠ 千万别只看形态**（⚠ `-N` 既可能是子项也可能是续段 ⇒ ⚠ 形态判不了）
            by_level = {}
            for item in items:
                by_level.setdefault(item['level'], []).append(item)
            for level, group in sorted(by_level.items()):
                bases = [i for i in group if i['kind'] == 'circle']
                conts = [i for i in group
                         if i['kind'] in ('hyphen', 'prime', 'word')]
                if not bases or not conts:
                    continue
                # ⚠⚠⚥ **插号乱序** ⇒ ⚠ **续号出现在更大的圈号之后**
                #   ⇒ ⇒ ⚠ **读者数圈号会数错**（⚠ §5.80 的 ⑤-2 排在 ⑥ 之后）
                order_index = []
                for item in scope['items']:
                    if item['kind'] != 'circle':
                        continue
                    order_index.append((item['line'],
                                        '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮'.index(
                                            item['label']) + 1))
                out_of_order = False
                for cont in conts:
                    for line, ordinal in order_index:
                        if line < cont['line'] and ordinal > (
                                '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮'.index(label) + 1):
                            out_of_order = True
                reused.append({
                    'scope': scope['number'],
                    'scope_title': scope['title'],
                    'label': label,
                    'level': level,
                    'base_lines': [i['line'] for i in bases],
                    'continuation_lines': [i['line'] for i in conts],
                    'continuation_forms': sorted({i['kind'] for i in conts}),
                    'out_of_order': out_of_order,
                })
    # ── ③ 指向：局部（按本节解析）＋ 跨节（按目标节解析）──
    dangling = []
    ambiguous = []
    pointer_count = 0
    cur = None
    for lineno, ln in enumerate(lines, 1):
        h = re.match(r'^(#{2,3})\s+(\d+(?:\.\d+)*)', ln)
        if h:
            cur = by_number.get(h.group(2))
            continue
        if cur is None:
            continue
        if SUBSECTION_RE.match(ln) and not NESTED_LABEL_RE.match(ln):
            continue  # ⚠ 标题行本身不是指向
        s = _mask_pointer_examples(ln)
        cross = list(CROSS_POINTER_RE.finditer(s))
        for mm in cross:
            target_no, marker = mm.group(1), mm.group(2)
            pointer_count += 1
            target = by_number.get(target_no)
            if target is None:
                dangling.append({'kind': 'target_section_missing',
                                 'scope': cur['number'], 'line': lineno,
                                 'target': target_no, 'marker': marker,
                                 'text': ln.strip()[:140]})
            elif marker not in target['all_marks']:
                dangling.append({'kind': 'target_marker_missing',
                                 'scope': cur['number'], 'line': lineno,
                                 'target': target_no, 'marker': marker,
                                 'text': ln.strip()[:140]})
            elif len(target['plain'].get(marker) or []) > 1:
                ambiguous.append({'kind': 'target_marker_ambiguous',
                                  'scope': cur['number'], 'line': lineno,
                                  'target': target_no, 'marker': marker,
                                  'text': ln.strip()[:140]})
        s2 = s
        for mm in reversed(cross):
            s2 = s2[:mm.start()] + ' ' * len(mm.group(0)) + s2[mm.end():]
        for mm in LOCAL_POINTER_RE.finditer(s2):
            marker = mm.group(1)
            pointer_count += 1
            # ⚠⚠⚥ **本节一个带圈号的小节都没有 ⇒ 不可判** ⇒ ⇒ **不报**
            #   （⚠ 那种裸号多半是指别处 ⇒ 报了就是假红）
            if not cur['plain']:
                continue
            if marker not in cur['all_marks']:
                dangling.append({'kind': 'local_marker_missing',
                                 'scope': cur['number'], 'line': lineno,
                                 'target': None, 'marker': marker,
                                 'text': ln.strip()[:140]})
            elif len(cur['plain'].get(marker) or []) > 1:
                ambiguous.append({'kind': 'local_marker_ambiguous',
                                  'scope': cur['number'], 'line': lineno,
                                  'target': None, 'marker': marker,
                                  'text': ln.strip()[:140]})
    return {'readable': True, 'reused_markers': reused,
            'dangling_pointers': dangling, 'ambiguous_pointers': ambiguous,
            'pointer_count': pointer_count}


def audit_structure(text):
    """⚠⚠⚥⚠▣ **§5.103：章节号与推广规则号必须唯一** —— ⚠ **否则「按号找节」必然找错**。

    ⚠⚠⚥⚠▣ **只产读数、不判红**（⚠ **遵守「不再加门禁」）** ⇒ ⇒ ✅ **「零重复」由合同测试钉住**
    （⚠ **那才是 CI 上的真闸** —— ⚠ **CI 红了就是有人合进来了一个重号**）。

    ⚠ **⚠ 读不到 ≠ 零重复** —— ⚠ **文本读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    if not text:
        return {
            'readable': False,
            'section_count': 0,
            'unique_section_count': 0,
            'duplicate_sections': [],
            'rule_definition_count': 0,
            'unique_rule_count': 0,
            'duplicate_rules': [],
            'verdict': 'UNREADABLE',
            'detail': '⚠ **方案文档读不到** ⇒ **不可判 ≠ 没有重复**',
        }
    sections = []
    for m in SECTION5_RE.finditer(text):
        sections.append({'number': m.group(1), 'title': m.group(2)})
    sec_buckets = {}
    for item in sections:
        sec_buckets.setdefault(item['number'], []).append(item)
    dup_sections = []
    _ignored_sections = []
    for number, items in sorted(sec_buckets.items()):
        if len(items) > 1:
            dup_sections.append({
                'number': number,
                'count': len(items),
                'titles': [i['title'] for i in items],
            })
    rule_buckets = {}
    for lineno, line in enumerate(text.split('\n'), 1):
        m = RULE_DEF_RE.match(line)
        if m:
            rule_buckets.setdefault(m.group(1), []).append(lineno)
    dup_rules = []
    _ignored_rules = []
    for number, lines in sorted(rule_buckets.items()):
        if len(lines) > 1:
            dup_rules.append({
                'number': number,
                'count': len(lines),
                'lines': lines,
            })
    unregistered_rules = [
        item for item in dup_rules
        if item['number'] not in STRUCTURE_NUMBER_EXEMPTIONS]
    # ⚠⚠⚥⚠▣ **§5.103：相邻节号不许倒退** —— ⚠ **「唯一」还不够：「唯一却乱序」同样让读者找错**
    order_pairs = []
    for i in range(len(sections) - 1):
        a = _sec_num(sections[i]['number'])
        b = _sec_num(sections[i + 1]['number'])
        if a is not None and b is not None and a > b:
            order_pairs.append({
                'before': sections[i]['number'],
                'after': sections[i + 1]['number'],
                'titles': [sections[i]['title'][:60], sections[i + 1]['title'][:60]],
            })
    subsections = []
    heading_scopes = []
    for heading in STRUCTURE_HEADING_RE.finditer(text):
        level = len(heading.group(1))
        title = heading.group(2).strip()
        while heading_scopes and heading_scopes[-1]['level'] >= level:
            heading_scopes.pop()
        section_match = SECTION5_RE.match(heading.group(0))
        subsection_match = SUBSECTION_RE.match(heading.group(0))
        scope_title = ('§' + section_match.group(1) + ' ' + section_match.group(2)
                       if section_match else title)
        heading_scopes.append({'level': level, 'title': scope_title})
        if not subsection_match or NESTED_LABEL_RE.match(heading.group(0)):
            continue
        m = subsection_match
        prefix_len = len(m.group(1)) + 1 + len(m.group(2))
        suffix = m.group(0)[prefix_len:]
        if m.group(3):
            kind, ordinal = 'dot', int(m.group(3))
        elif m.group(4):
            kind, ordinal = 'hyphen', int(m.group(4))
        elif suffix.startswith('′'):
            kind, ordinal = 'prime', 1
        elif suffix.startswith('之二'):
            kind, ordinal = 'word', 1
        elif len(suffix) >= 2 and suffix[1] in '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮':
            kind = 'nested'
            ordinal = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮'.index(suffix[1]) + 1
        else:
            kind, ordinal = 'circle', 1
        subsections.append({
            'label': m.group(2),
            'kind': kind,
            'ordinal': ordinal,
            'heading_level': level,
            'title': m.group(0).strip(),
            'scope': heading_scopes[-2]['title'] if len(heading_scopes) >= 2 else None,
        })
    subsection_buckets = {}
    for item in subsections:
        key = (item['scope'], item['label'], item['kind'], item['ordinal'])
        subsection_buckets.setdefault(key, []).append(item)
    duplicate_subsections = []
    for (parent, label, kind, ordinal), items in subsection_buckets.items():
        if len(items) <= 1:
            continue
        duplicate_subsections.append({
            'label': label,
            'ordinal': ordinal,
            'scope': parent,
            'count': len(items),
            'titles': [item['title'] for item in items],
        })
    duplicate_subsections.sort(
        key=lambda item: (item['scope'] or '', item['label'], item['ordinal']))
    verdict = ('UNIQUE' if not dup_sections and not unregistered_rules
               and not duplicate_subsections
               else 'DUPLICATE')
    return {
        'readable': True,
        'section_count': len(sections),
        'unique_section_count': len(sec_buckets),
        'duplicate_sections': dup_sections,
        'rule_definition_count': sum(len(v) for v in rule_buckets.values()),
        'unique_rule_count': len(rule_buckets),
        'duplicate_rules': dup_rules,
        'unregistered_duplicate_rules': unregistered_rules,
        'out_of_order': order_pairs,
        'duplicate_subsections': duplicate_subsections,
        'verdict': verdict,
        'detail': ('⚠ **§5.x 章节号 %s 个（唯一 %s）· 推广规则定义点 %s 个（唯一 %s）**'
                   % (len(sections), len(sec_buckets),
                      sum(len(v) for v in rule_buckets.values()),
                      len(rule_buckets))),
    }


# ⚠⚠⚥⚠§ **§5.112：规则号的两副面孔** ——
#
# ⚠⚠⚥⚠▣ **为什么要有这一层** —— ⚠ **§5.103 的口径是「定义点 = 规则号独占一行」**
#   ⇒ ⇒ ⚠ **行内引用不算定义**（⚠ **那条口径本身是对的**）
#   ⇒ ⇒ ⚠ **但行内引用里有一类【携带标题】** ⇒ ⇒ ⚠ **那也是「这个号在说话」**
#   ⇒ ⇒ ⚠⚠⚥ **同一个号说了两句话 ⇒ 「按号找节」必然找错 ⇒ ⇒ 假绿**
#   ⇒ ⇒ ⚠ **而 §5.103 的体检器只数「定义点」⇒ ⇒ 它看不见这一类**
#
# ⚠ **三个新读数**（⚠ **只产读数、不判红** —— 遵守「不再加门禁」）：
#   ① `rule_title_conflicts` —— ⚠ **一个号 ⇒ 标题逐字不一致**（⚠ **零误报口径**）
#   ② `rule_dangling_refs`   —— ⚠ **号被引用 ⇒ 但没有任何带标题的出现 ⇒ 「按号找节」找不到**
#   ③ `rule_prefix_missing`  —— ⚠ **号被陈述了 ⇒ 却没写「推广规则」前缀 ⇒ 体检器看不见**
RULE_REF_RE = re.compile(r'推广规则第([一二三四五六七八九十百零〇\d]{1,8})版')
RULE_BARE_RE = re.compile(r'(?<!推广规则)第([一二三四五六七八九十百零〇\d]{1,8})版')
RULE_CN_DIGITS = {'零': 0, '〇': 0, '一': 1, '二': 2, '三': 3, '四': 4,
                  '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
# ⚠⚠⚥⚠§ **指针形态**（§5.112）：⚠ **括号注释** 或 **「见 X」**
#   ⇒ ⇒ ⚠ **两者都不是「这个号在说话」** ⇒ ⇒ ⚠ **它们不承载标题**
RULE_POINTER_RE = re.compile(r'^\s*(?:[（(]|(?:⚠\s*)?(?:\*\*)?见)')
RULE_PUNCT_END_RE = re.compile(r'^\s*[。；;，,、）)]')


def rule_cn_to_int(text):
    """⚠ **中文数字 ⇒ 整数** —— ⚠ **「零」只清当前位，不清已累加的高位**。

    ⚠⚠⚥⚠▣ **踩过的坑（§5.112 的实测）**：⚠ **早期版本把「零」当成「清空整个累加值」**
      ⇒ ⇒ ⚠ **「一百零五」被算成 5** ⇒ ⇒ ⚠ **所有含「零」的规则号全归错了桶**
      ⇒ ⇒ ⚠ **「同号两说」的清单因此是假的**（⇒ ⚠ **一个数都不许算错**）。
    """
    if text.isdigit():
        return int(text)
    total = 0
    cur = 0
    for ch in text:
        if ch in RULE_CN_DIGITS:
            v = RULE_CN_DIGITS[ch]
            cur = 0 if v == 0 else (v if cur == 0 else cur * 10 + v)
        elif ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        elif ch == '千':
            total += (cur or 1) * 1000
            cur = 0
    return total + cur


def _rule_bold_spans(line):
    """⚠ **成对的粗体区间** —— ⚠ **end 是【收尾 `**` 的起点】**。"""
    marks = [m.start() for m in re.finditer(r'\*\*', line)]
    return [(marks[i], marks[i + 1]) for i in range(0, len(marks) - 1, 2)]


def _rule_extract_title(line, match, next_line):
    """⚠ **一次规则号出现 ⇒ (kind, title)**。

    ⚠ **kind**：`canon`（规范定义点）· `inline`（行内带标题）· `plain`（纯文本带标题）
              · `pointer`（指针）· `ref`（纯引用）
    """
    start = match.start()
    for span_start, span_end in _rule_bold_spans(line):
        if not (span_start <= start < span_end):
            continue
        base = span_start + 2
        inner = line[base:span_end]
        tail = inner[match.end() - base:]
        if '：' in tail:
            return 'inline', tail.split('：', 1)[1].strip().strip('「」').strip()
        if not inner.endswith('版'):
            return 'ref', ''
        rest = line[span_end + 2:]
        # ⚠⚠⚥⚠§ **规范定义点**（§5.112）：⚠ **允许带一段括号注记**
        #   ⇒ ⇒ ⚠ **形如 `**推广规则第X版**（⚠ **§5.103：原与第 31 版撞号**）：`**
        #   ⇒ ⇒ ⚠ **那仍是【规范定义点】** ⇒ ⇒ ⚠ **标题在下一行**
        if re.match(r'^\s*(?:[（(][^）]*）\s*)?[：:]\s*$', rest):
            # ⚠ **下一行可能带引用标记 `>`**（⚠ **§5.103 的「教训」块就是这么写的**）
            mm = re.match(r'^\s*(?:>\s*)?\*\*(.+?)\*\*', next_line or '')
            return 'canon', (mm.group(1).strip() if mm else '')
        mm = re.match(r'^\s*[：:]\s*\*\*(.+?)\*\*', rest)
        if mm:
            return 'inline', mm.group(1).strip()
        if (RULE_POINTER_RE.match(rest) or RULE_PUNCT_END_RE.match(rest)
                or not rest.strip()):
            return 'pointer', ''
        return 'inline', (rest.split('——')[0].split('，')[0]
                          .strip().strip('「」').strip())
    # ⚠⚠⚥ **纯文本形态**：`推广规则第X版：标题`（⚠ **没加粗，但确实在说话**）
    #   ⇒ ⇒ ⚠ **不许因为「没加粗」就当它没说话** ⇒ ⇒ ⚠ **否则「悬挂」的清单是假的**
    mm = re.match(r'\s*[：:]\s*([^：:。；;，,、）)]{4,})', line[match.end():])
    if mm:
        return 'plain', mm.group(1).strip().strip('「」').strip()
    return 'ref', ''


def _rule_normalize_title(title):
    """⚠ **归一化**：去掉粗体/书名号/空格 ⇒ 让「同一个标题的两种排版」能对上。"""
    return re.sub(r'[*「」【】\s]', '', title or '')


def audit_rule_registry(text):
    """⚠⚠⚥⚠§ **§5.112：规则号 ⇒ 标题 的登记体检** —— ⚠ **只读**。

    ⚠⚠⚥⚠ **读不到 ≠ 干净** —— ⚠ **文本读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    out = {
        'readable': bool(text),
        'referenced_numbers': 0,
        'titled_numbers': 0,
        'titled_occurrences': 0,
        'rule_title_conflicts': [],
        'rule_dangling_refs': [],
        'rule_prefix_missing': [],
        'verdict': 'UNREADABLE',
        'detail': '',
    }
    if not text:
        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有冲突**'
        return out
    lines = text.split('\n')
    titled = {}
    referenced = {}
    for idx, line in enumerate(lines, 1):
        nxt = lines[idx] if idx < len(lines) else ''
        for m in RULE_REF_RE.finditer(line):
            num = rule_cn_to_int(m.group(1))
            referenced.setdefault(num, []).append(idx)
            kind, title = _rule_extract_title(line, m, nxt)
            if kind in ('canon', 'inline', 'plain') and title:
                titled.setdefault(num, []).append(
                    {'kind': kind, 'line': idx, 'title': title})
    out['referenced_numbers'] = len(referenced)
    out['titled_numbers'] = len(titled)
    out['titled_occurrences'] = sum(len(v) for v in titled.values())
    for num in sorted(titled):
        titles = []
        for item in titled[num]:
            norm = _rule_normalize_title(item['title'])
            if norm not in titles:
                titles.append(norm)
        if len(titles) > 1:
            out['rule_title_conflicts'].append({
                'number': num,
                'titles': titles,
                'lines': [i['line'] for i in titled[num]],
            })
    for num in sorted(referenced):
        if num not in titled:
            out['rule_dangling_refs'].append({
                'number': num, 'lines': referenced[num]})
    known = set(referenced)
    for idx, line in enumerate(lines, 1):
        for m in RULE_BARE_RE.finditer(line):
            num = rule_cn_to_int(m.group(1))
            if not re.match(r'^\s*[：:]', line[m.end():]):
                continue
            # ⚠ **两类都算「缺前缀」** ——
            #   ① **这个号已经被登记过** ⇒ ⇒ **引用却不写前缀 ⇒ 体检器看不见**
            #   ② **`第X版：标题` 整体在粗体里** ⇒ ⇒ **这是一条【规则陈述】**
            in_bold = any(st <= m.start() < en
                          for st, en in _rule_bold_spans(line))
            if num not in known and not in_bold:
                continue
            out['rule_prefix_missing'].append({
                'number': num, 'line': idx,
                'text': line[max(0, m.start() - 16):m.end() + 48].strip(),
            })
    n_conf = len(out['rule_title_conflicts'])
    n_dang = len(out['rule_dangling_refs'])
    n_pref = len(out['rule_prefix_missing'])
    out['verdict'] = 'CLEAN' if not (n_conf or n_dang or n_pref) else 'CONFLICT'
    out['detail'] = ('⚠ **同号两说 %d 个 · 悬挂引用 %d 个 · 缺前缀 %d 处**'
                     % (n_conf, n_dang, n_pref))
    return out


def render(data):
    s = data['summary']
    lines = []
    st = data.get('structure') or {}
    if st.get('readable'):
        lines.append('  结构体检（§5.103）: 判定 **%s**' % st.get('verdict'))
        lines.append('    · §5.x 章节号 **%s** 个（唯一 **%s**）· 推广规则定义点 **%s** 个（唯一 **%s**）'
                     % (st.get('section_count'), st.get('unique_section_count'),
                        st.get('rule_definition_count'), st.get('unique_rule_count')))
    duplicate_subsections = st.get('duplicate_subsections') or []
    if duplicate_subsections:
        lines.append('    ⚠ **同一父级小节号重复 %s 组** ⇒ %s'
                     % (len(duplicate_subsections),
                        ' · '.join(
                            '§%s %s×%s' % (item['scope'] or '?',
                                           item['label'], item['count'])
                            for item in duplicate_subsections)))
        for d in st.get('duplicate_sections') or []:
            lines.append('    ⚠ **章节号 §%s 重复 %s 次** ⇒ %s'
                         % (d['number'], d['count'],
                            ' · '.join(t[:60] for t in d['titles'])))
        for d in st.get('duplicate_rules') or []:
            marker = '✗' if d in (st.get(
                'unregistered_duplicate_rules') or []) else '⚠'
            lines.append('    %s **推广规则第 %s 版被定义 %s 次** ⇒ 行 %s'
                         % (marker, d['number'], d['count'], d['lines']))
    unregistered_rules = st.get('unregistered_duplicate_rules') or []
    if unregistered_rules:
        lines.append('  方案漂移: 结构体检发现 %d 组未登记推广规则重定义'
                     % len(unregistered_rules))
    # ⚠⚠⚥⚠§ **§5.112：规则号登记体检** —— ⚠ **「按号找节」找不找得到**
    rr = data.get('rule_registry') or {}
    if rr.get('readable'):
        lines.append('  规则登记体检（§5.112）: 判定 **%s** · %s'
                     % (rr.get('verdict'), rr.get('detail') or ''))
        for c in rr.get('rule_title_conflicts') or []:
            lines.append('    ⚠⚠⚥ **推广规则第 %s 版说了 %s 句话** ⇒ 行 %s'
                         % (c['number'], len(c['titles']), c['lines']))
        for d in rr.get('rule_dangling_refs') or []:
            lines.append('    ⚠ **推广规则第 %s 版被引用、却【没有登记】** ⇒ 行 %s'
                         % (d['number'], d['lines']))
        for d in rr.get('rule_prefix_missing') or []:
            lines.append('    ⚠ **第 %s 版没写「推广规则」前缀 ⇒ 体检器看不见它** ⇒ 行 %s'
                         % (d['number'], d['line']))
        for d in st.get('out_of_order') or []:
            lines.append('    ⚠ **相邻章节号倒退**：§%s 在 §%s 前面 ⇒ **读者按号找节会找错**'
                         % (d['before'], d['after']))
    lines.append('方案自审（只读 · 实测）—— 方案文档自己有没有说谎')
    lines.append(f"  文档: {', '.join(d['path'] for d in data['documents'])}")
    lines.append(f"  本仓探针: {s['probes_in_repo']} 个")
    lines.append(f"  引用核对（AGENTS.md）: {s['references_checked']} 处 → "
                 f"**{s['missing_references']} 处指向不存在的文件**")
    for m in data['missing_references']:
        lines.append(f"    ✗ `{m['path']}`")
    lines.append(f"  登记完整性: **{s['unregistered_probes']} 个探针没在 AGENTS.md 登记**"
                 f"（存在但没人知道怎么用 = 幽灵能力）")
    for u in data['unregistered_probes']:
        lines.append(f"    ✗ scripts/{u['probe']}.py")
    lines.append(f"  探针自带合同测试: **{s['probes_without_test']} 个探针没有测试**"
                 f"（没有测试的探针是**静默的洞**）")
    for u in data.get('probes_without_test') or []:
        lines.append(f"    ✗ tests/test_{u}.py 不存在")
    lines.append(f"  测试项数声明: {s['count_claims_checked']} 条 → "
                 f"当前口径对不上 {s['current_claims_mismatched']} 条"
                 f"（其中**说多了** {s['count_claims_overstated']} 条）")
    for c in data.get('current_claim_mismatches') or []:
        lines.append(f"    ✗ {c['probe']}: 声明 {c['claimed']} 项 / "
                     f"实际 {c['actual']} 项")
    lines.append(f"  退出码声明: {s['exit_code_claims_checked']} 条 → "
                 f"**{s['exit_code_claims_mismatched']} 条在源码里找不到**")
    for c in data['exit_code_claims']:
        if not c['in_source']:
            lines.append(f"    ✗ {c['probe']}: 退出码 {c['code']}"
                         f"（源码里没有 `return {c['code']}`）")
    lines.append(f"  §4 角度覆盖: {s['angles_total']} 个角度 → "
                 f"**{len(s['angles_without_probe'])} 个角度本节没有引用任何探针**")
    for a in data['angles']:
        flag = '✓' if a['has_probe'] else '✗'
        tags = '  '.join(f'{k}×{v}' for k, v in a['evidence_tags'].items() if v)
        lines.append(f"    {flag} §{a['angle']} {a['name'][:24]}"
                     f"  探针={a['probes'] or '（无）'}  {tags}")
    sheet = data.get('sheet') or {}
    lines.append(f"  §0.1 一页底片: **{sheet.get('verdict')}** —— "
                 f"{sheet.get('detail')}")
    # ⚠⚠⚥⚠▣⚠▣ **§5.88：§0.1「机检」列也要看得见** ——
    #   ⚠ **§5.83 的「缺口不判红但要报出来」是进 summary + render 的**
    #   ⇒ ⇒ ⚠ **判据不许只活在没人看的那个出口里**（§5.88 的题眼就是这个）
    lines.append(f"    · §0.1 机检列覆盖率: **{sheet.get('machine_column_rows')} / "
                 f"{len(sheet.get('rows') or [])}** 行挂了〔机检〕声明"
                 f"（⚠ **缺口不判红** —— 没有声明的行，它的数就没人核）")
    for a in sheet.get('rows_without_declaration') or []:
        lines.append(f"    ⚠ §{a} 这一行**没有〔机检〕声明**"
                     f"⇒ ⇒ **这一行的数没人核**（⚠ 缺口不判红）")
    for d in sheet.get('decl_value_not_in_reading') or []:
        lines.append(f"    ✗ §{d['angle']} 声明 `{d['path']}={d['declared']}`"
                     f"（@{d['machine']}）**在同行读数列里找不到**"
                     f"⇒ ⇒ **散文改了、声明没改**")
    lines.append(f"    探针数声明: {len(sheet.get('probe_count_claims') or [])} 条"
                 f"（扫 {'、'.join(sheet.get('sections_scanned') or [])}）"
                 f" → 对不上 {s['sheet_probe_count_mismatched']} 条")
    for c in sheet.get('probe_count_claims') or []:
        if not c['matches']:
            lines.append(f"    ✗ {c['section']}: 声明 {c['claimed']} 个探针"
                         f" / 实际 {c['actual']} 个（{c['text']}）")
    for a in sheet.get('missing_angles') or []:
        lines.append(f"    ✗ §{a} 在底片里**没有这一行**")
    for r in sheet.get('rows_too_long') or []:
        lines.append(f"    ✗ §{r['angle']} 的读数列 {r['chars']} 字符"
                     f"（上限 {SHEET_ROW_MAX_CHARS}）⇒ **「一页底片」名不副实**"
                     f" ⇒ 细节回 §5.x")
    for m in sheet.get('trace_mismatches') or []:
        lines.append(f"    ✗ §{m['angle']} 的行引用了 §{m['ref']}"
                     f"（那是 §{m['owner']} 的读数）—— **角度串味**")
    for a in sheet.get('rows_without_trace') or []:
        lines.append(f"    ✗ §{a} 的行**追不到属于自己的 §5.x 出处**")
    for a in sheet.get('rows_with_unclassified_undecidable') or []:
        lines.append(f"    ✗ §{a} 的行只写「不可判」却**没分清是尺子问题还是数据问题**"
                     f"（§5.60：同一台机器上这两种都会出现 ⇒ 混着写＝静默降级）")
    layers = data.get('layers') or {}
    lines.append(f"  §2/§6 假设层与 bet 层: **{layers.get('verdict')}** —— "
                 f"{layers.get('detail')}")
    for rid in layers.get('rows_without_source') or []:
        lines.append(f"    ✗ **{rid}** 这一条**追不到出处**（§5.x）")
    for c in layers.get('angle_count_mismatched') or []:
        lines.append(f"    ✗ {c['zone']}: 声明 **{c['claimed']}** 个角度"
                     f" / 实际 **{c['actual']}** 个（{c['text']}）")
    action = data.get('action_page') or {}
    lines.append(f"  §9 行动页: **{action.get('verdict')}** —— "
                 f"{action.get('detail')}")
    for mid in action.get('missing') or []:
        lines.append(f"    ✗ **#{mid}** 是方案产生且未完成的待办，"
                     f"**§9 里到不了**（§9 是用户唯一会照着做的入口）")
    for gid in action.get('ghost') or []:
        lines.append(f"    ✗ **#{gid}** 在 `tasks/USER-ACTIONS.md` 里**不存在**")
    for c in action.get('angle_count_mismatched') or []:
        lines.append(f"    ✗ §9 声明 **{c['claimed']}** 个角度"
                     f" / 实际 **{c['actual']}** 个（{c['text']}）")
    if action.get('angle_claim_missing'):
        lines.append("    ✗ §9 的刷新说明块**没有声明它依据哪个底片**"
                     "（声明缺失 ＝ 真空，不是无漂移）")
    if action.get('heading_count_missing'):
        lines.append("    ✗ §9 的标题**没有声明条数**（无法核对）")
    elif action.get('heading_count_mismatched'):
        lines.append(f"    ✗ §9 标题说 **{action.get('heading_count_claimed')}** 件事"
                     f" / 实际列了 **{action.get('heading_count_actual')}** 件")
    if action.get('done_listed'):
        lines.append(f"    ✗ §9 仍列着已完成条目 "
                     f"{'、'.join('#' + i for i in action.get('done_listed'))}"
                     f" —— 行动入口已过期（完成清单时同步收敛 §9）")
    metrics = data.get('metrics_page') or {}
    lines.append(f"  §7 度量表 / §8 负向清单: **{metrics.get('verdict')}** —— "
                 f"{metrics.get('detail')}")
    for b in metrics.get('structure_broken') or []:
        lines.append(f"    ✗ §7 第 {b['row']} 行有 **{b['cols']} 列**"
                     f"（表头 {b['expected']} 列）—— {b['name']}")
    for m in metrics.get('unreachable_sources') or []:
        lines.append(f"    ✗ §7 的 **{m.get('metric')}** 的出处"
                     f"「{m['ref']}」({m['kind']})**追不到**")
    for name in metrics.get('rows_without_source') or []:
        lines.append(f"    ✗ §7 的 **{name}** 这一行**追不到出处**")
    for name in metrics.get('missing_direction') or []:
        lines.append(f"    ✗ §7 的 **{name}** 没有方向（不知道变好还是变坏）")
    for name in metrics.get('duplicate_metrics') or []:
        lines.append(f"    ✗ §7 的 **{name}** 出现了不止一次（会被重复计）")
    if metrics.get('rowcount_mismatched'):
        lines.append(f"    ✗ §7 声明 **{metrics.get('rowcount_claimed')}** 行"
                     f" / 实际 **{metrics.get('metrics_rows')}** 行")
    for t in metrics.get('negative_terms_uncovered') or []:
        lines.append(f"    ✗ 负向指标「**{t}**」在 §8 **没有对应的禁止条款**"
                     f"（负向指标是空的）")
    for name in metrics.get('prohibitions_without_source') or []:
        lines.append(f"    ✗ §8 的 **{name}** 追不到出处（凭空的负向约束）")
    for m in metrics.get('prohibitions_unreachable_sources') or []:
        lines.append(f"    ✗ §8 的 **{m.get('prohibition')}** 的出处"
                     f"「{m['ref']}」({m['kind']})**追不到**")
    for name in metrics.get('non_prohibitions') or []:
        lines.append(f"    ✗ §8 的 **{name}** 不是否定句（它其实是一条要做的事）")
    for o in metrics.get('orphan_rows') or []:
        lines.append(f"    ✗ {o['zone']} 第 {o['line']} 行**掉出表格**"
                     f"（markdown 会在那里截断表格）—— {o['text']}")
    for b in metrics.get('prohibitions_structure_broken') or []:
        lines.append(f"    ✗ §8 第 {b['row']} 行有 **{b['cols']} 列**"
                     f"（表头 {b['expected']} 列）")
    # ⚠⚠⚠⚠⚠ **§7 重跑锚点**（§5.83）—— 覆盖率 + 违规点名
    if metrics.get('anchor_column_present'):
        lines.append(f"    · §7 重跑锚点覆盖率: **已接 {metrics.get('anchor_connected')}**"
                     f" / 可接 {metrics.get('anchor_connectable')}"
                     f" / 不可接 {metrics.get('anchor_unconnectable')}"
                     f"（共 {metrics.get('anchor_rows')} 行）")
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.84：声明路径的认领关系也要看得见**（规则第二百一十四版）
    #   ⚠⚠⚥ **这一段【不依赖「有没有锚点列」】** ——
    #   ⚠ **它管的是【声明】⇒ ⇒ **§7 里有没有锚点列，与它无关**
    lines.append(f"    · §7 声明路径认领: **{metrics.get('declared_paths_claimed')} / "
                 f"{metrics.get('declared_paths_total')}** 被某个探针认领"
                 f"（认领者探针 {metrics.get('declared_claimers')} 个）")
    # ⚠⚠⚥⚠⚥ **§5.85：口径必须显式** —— 「实例」与「去重路径」不是一回事
    lines.append(f"    · §7 声明计数口径: **实例 {metrics.get('declared_claim_instances')}**"
                 f" / **去重路径 {metrics.get('declared_paths_total')}**"
                 f"（同一个指标在表格里被写了两遍的：**"
                 f"{metrics.get('declared_claim_duplicates')}** 条 ⇒ "
                 f"**同一份声明只算一次**；⚠ **重复不是缺陷**）")
    if metrics.get('declared_claim_conflicts'):
        lines.append("    · ⚠⚠⚠⚠⚥ **同一条声明写了两个不同的值**（§7 ⑬）: "
                     + ', '.join(
                         '%s@%s=%s' % (c.get('path'), c.get('machine'),
                                       '/'.join(str(v) for v in c.get('values') or []))
                         for c in metrics['declared_claim_conflicts']))
    if metrics.get('declared_path_conflicts'):
        lines.append("    · ⚠⚠ **被多个探针认领的路径**（§7 ⑫）: "
                     + ', '.join(
                         '%s ← %s' % (c.get('path'),
                                      ', '.join(c.get('claimers') or []))
                         for c in metrics['declared_path_conflicts']))
    if metrics.get('declared_path_unclaimed'):
        lines.append("      ⚠ **没有探针认领的路径**: "
                     + ', '.join(sorted(
                         u.get('path') or ''
                         for u in metrics['declared_path_unclaimed'])))
    else:
        lines.append("    · §7 **没有「重跑锚点」列** ⇒ ⇒ **这一页没声明哪些数字"
                     "能重跑核对** ⇒ **覆盖率不可判**（不判红）")
    for a in metrics.get('anchor_missing') or []:
        lines.append(f"    ✗ §7 第 {a['row']} 行**没有重跑锚点**"
                     f"（{a['why']}）—— {a['name']}")
    for a in metrics.get('anchor_claimed_but_no_decl') or []:
        lines.append(f"    ✗ §7 第 {a['row']} 行写「**已接**」却**没有机检声明**"
                     f"（接上了却核不了）—— {a['name']}")
    for a in metrics.get('anchor_without_timestamp') or []:
        lines.append(f"    ✗ §7 第 {a['row']} 行**没有 `measured_from`**"
                     f"（这个数是哪天量的？）—— {a['name']}")
    for a in metrics.get('anchor_vague_reason') or []:
        lines.append(f"    ✗ §7 的 **{a.get('name')}** 写「不可接」，"
                     f"但理由只是「{a.get('reason')}」"
                     f" ⇒ ⇒ **它没说是哪一种缺口** ⇒ ⇒ "
                     f"**读者没法判断该做什么**（推广规则第二百四十五版）")
    for a in metrics.get('anchor_without_reason') or []:
        lines.append(f"    ✗ §7 第 {a['row']} 行写「**不可接**」却**没写原因**"
                     f"（没有理由的「不可接」＝ 藏起来）—— {a['name']}")
    for a in metrics.get('anchor_contradicts_decl') or []:
        lines.append(f"    ✗ §7 第 {a['row']} 行写「**不可接**」却**有机检声明**"
                     f"（自相矛盾）—— {a['name']}")
    af = data.get('actions_file') or {}
    lines.append(f"  USER-ACTIONS 清单自身: **{af.get('verdict')}** —— "
                 f"{af.get('detail')}")
    for num in af.get('duplicate_ids') or []:
        lines.append(f"    ✗ **#{num}** 这个编号**出现了不止一次**"
                     f"（用户勾掉一条、另一条还挂着 ⇒ 那件事清不掉）")
    for d in af.get('dangling_refs') or []:
        lines.append(f"    ✗ **#{d['item']}** 里引用的 **#{d['ref']}** "
                     f"在清单里**不存在**")
    for p in af.get('missing_paths') or []:
        lines.append(f"    ✗ **#{p['item']}** 引用的 `{p['path']}` "
                     f"**不存在**（本仓路径）")
    for num in af.get('empty_items') or []:
        lines.append(f"    ✗ **#{num}** 编号之后**没有内容**")
    conv = data.get('convergence') or {}
    lines.append(f"  §0.1 ↔ §9 三件事收敛: **{conv.get('verdict')}** —— "
                 f"{conv.get('detail')}")
    if conv.get('declared_missing'):
        lines.append("    ✗ §0.1 **没有声明**收敛成几件事（无法核对）")
    for c in conv.get('count_mismatched') or []:
        lines.append(f"    ✗ {c['where']} 说 **{c['claimed']}** 件事"
                     f" / 实际 **{c['actual']}** 件")
    if conv.get('label_mismatched'):
        lines.append(f"    ✗ 两边的编号序列对不上（§0.1 "
                     f"{'、'.join(conv.get('sheet_labels') or [])} / §9 "
                     f"{'、'.join(conv.get('action_labels') or [])}）")
    for b in conv.get('bet_mismatched') or []:
        lines.append(f"    ✗ §0.1 的 **{b['label']}** 承诺的 bet "
                     f"**{'、'.join(b['missing'])}** 在 §9 对应条目里**没提到**")
    if conv.get('sheet_ref_missing'):
        lines.append("    ✗ §9 第 1 项**没有引用 §0.1**（两页之间没有连线）")
    if metrics.get('declared_only_rows'):
        lines.append(f"    · 报告（**不判红**）：§7 有 "
                     f"{len(metrics.get('declared_only_rows'))} 行声明无即时锚点"
                     f"（{'、'.join(metrics.get('declared_only_rows'))}）"
                     f"—— 这些格子的数字**会腐**")
    retr = data.get('retractions') or {}
    lines.append(f"  撤回登记 vs 当前口径区: **{retr.get('verdict')}** —— "
                 f"{retr.get('detail')}")
    for kw in retr.get('still_present') or []:
        lines.append(f"    ✗ **「{kw}」** 已登记为撤回，"
                     f"**却仍出现在 §0.1/§9/§10/§11**（过程记录改了、当前口径没跟着改 "
                     f"⇒ **文档内部自相矛盾**）")
    # ⚠⚠⚠⚠⚠⚠ **§5.82：区切不干净 ⇒ 「没扫过」必须看得见**（规则第二百一十四版）
    for label in retr.get('zones_unbounded') or []:
        lines.append(f"    ⚠ **{label} 切不干净**（起点在、终点不在 ⇒ 切出来的是别的内容）"
                     f"⇒ ⇒ **这一区根本没被扫** ⇒ ⇒ **撤回检查不可判**"
                     f"（⚠ 不许读成「没有残留」）")
    for label in retr.get('zones_absent') or []:
        lines.append(f"    · **{label} 这一节不存在**（文档里没有 ⇒ 没什么可矛盾的）")
    # ⚠⚠⚠⚠⚠⚠ **空关键词的登记 ⇒ 写错了 ⇒ 必须看得见**（否则它是静默的）
    for raw in retr.get('invalid_marks') or []:
        lines.append(f"    ⚠ **这条撤回登记是空的**（`{raw}`）⇒ ⇒ 关键词没写 "
                     f"⇒ ⇒ **不知道该核什么** ⇒ ⇒ **撤回检查不可判**")
    section5 = data.get('section5_duplicates') or {}
    for number in section5.get('unregistered_duplicates') or []:
        lines.append(f"    ✗ **§{number} 出现了不止一次** ⇒ 章节号不再唯一，"
                     f"引用会指错段落")
    exempted = sorted(set(section5.get('duplicates') or []) -
                      set(section5.get('unregistered_duplicates') or []))
    if exempted:
        lines.append(f"    · 历史重复 §{'、§'.join(exempted)} 已登记豁免"
                     f"（只报数，不判红）")
    # ⚠⚠⚥⚠▣ **§5.116：外来章节号必须带来源标注**（⚠ 只报数、不判红）
    foreign = data.get('foreign_section_refs') or {}
    if foreign.get('readable'):
        lines.append(f"    · 外来章节号: **{foreign.get('foreign_refs')}** 处"
                     f"（⚠ 本文档自己没有的号）⇒ 其中 **没带来源标注** "
                     f"**{len(foreign.get('unannotated') or [])}** 处"
                     f"（⚠ 只报数、不判红 ⇒ 归合同测试钉住）")
        for u in foreign.get('unannotated') or []:
            lines.append(f"    ✗ 第 {u['line']} 行的 §{u['number']} **没带来源标注**"
                         f" ⇒ ⇒ **「同名」会被读成「同一个东西」**")
    # ⚠⚠⚥⚠▣ **§5.118：门禁面全景**（⚠ 只报数、不判红）
    faces = data.get('opt_in_faces') or {}
    if faces.get('readable'):
        lines.append(f"    · 门禁面: **{faces.get('face_count')}** 个"
                     f"（⚠ 从探针源码推导）⇒ 未登记 **{len(faces.get('unregistered_faces') or []) }**"
                     f" ⇒ ⚠ **日常巡检调用的 {len(faces.get('sweep_face_flags') or [])}**"
                     f" ⇒ ⇒ ⚠ **绿灯边界: {len(faces.get('faces_not_run_by_sweep') or [])} 个面没人跑**")
        for u in faces.get('unregistered_faces') or []:
            lines.append(f"    ✗ `{u[0]}` 的 `{u[1]}` **没登记**"
                         f" ⇒ ⇒ **面不许悄悄长出来**")
    # ⚠⚠⚥⚠▣ **§5.117：小节号复用与指向落空**（⚠ 只报数、不判红）
    integrity = data.get('subsection_integrity') or {}
    if integrity.get('readable'):
        reused = integrity.get('reused_markers') or []
        dangling = integrity.get('dangling_pointers') or []
        ambiguous = integrity.get('ambiguous_pointers') or []
        lines.append(f"    · 小节号槽位复用: **{len(reused)}** 处"
                     f"（⚠ 同层同圈号 ⇒ ⚠ **续号占了一个已占过的槽位**）"
                     f"· 指向 **{integrity.get('pointer_count')}** 条"
                     f" ⇒ **落空 {len(dangling)}** · **歧义 {len(ambiguous)}**"
                     f"（⚠ 只报数、不判红 ⇒ 归合同测试钉住）")
        for r in reused:
            lines.append(f"      · §{r['scope']} 的 {r['label']}"
                         f"（层 {r['level']}）：本体在第 {r['base_lines']} 行"
                         f" · 续号在第 {r['continuation_lines']} 行"
                         f"（{'/'.join(r['continuation_forms'])}）"
                         f"{'  ⚠ **插号乱序**' if r.get('out_of_order') else ''}")
        for d in dangling:
            lines.append(f"    ✗ 第 {d['line']} 行指向 §{d['target'] or ''}"
                         f"{d['marker']} **落空** ⇒ ⇒ **读者按指向找不到东西**")
        for a in ambiguous:
            lines.append(f"    ✗ 第 {a['line']} 行指向 §{a['target'] or ''}"
                         f"{a['marker']} **有歧义** ⇒ ⇒ **目标节里那个号不止一个**")
    lines.append(f"  判定: {'**有漂移**' if s['drifted'] else '✓ 无漂移'}")
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='方案自审只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--plan', default=PLAN_DOC)
    ap.add_argument('--agents', default=AGENTS_DOC)
    ap.add_argument('--actions', default=ACTIONS_DOC,
                    help='人工待办清单（§9 行动页的对账对象）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-plan-drift', action='store_true',
                    help='方案/契约与实物有漂移时退出码 2')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 3')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)
    data = audit(args.root, args.plan, args.agents, args.actions)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    # ⚠⚠⚥⚠▣⚠▣ **「§7 ⑪ 的扫区」与「第 14 面读的文档」必须是【同一份】** ——
    #   ⚠ **本探针本来就有 `--plan`**（§5.84 之前就有的）⇒ ⇒ ⚠ **不许两个默认值**
    #   ⇒ ⇒ ✅ **`--plan-doc` 只是覆盖项，缺省回落 `--plan`**
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or args.plan))
    data['provenance'] = provenance()
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠▣⚠▣ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    data['declared_vs_measured'] = declared_section(data, plan_doc)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    if args.fail_on_plan_drift and data['summary']['drifted']:
        s = data['summary']
        print(f"方案漂移: 缺引用 {s['missing_references']} 处 / "
              f"未登记探针 {s['unregistered_probes']} 个 / "
              f"探针无合同测试 {s['probes_without_test']} 个 / "
              f"当前口径对不上 {s['current_claims_mismatched']} 条 / "
              f"退出码对不上 {s['exit_code_claims_mismatched']} 条 / "
              f"说多了 {s['count_claims_overstated']} 条 / "
              f"行动页漏 {s['action_page_missing']} 条 · "
              f"幽灵编号 {s['action_page_ghost']} 个 · "
              f"已完成仍在行动页 {s['action_page_done_listed']} 条 · "
              f"§7/§8 结构或出处 {s['metrics_page_verdict']}"
              f"（重跑锚点 已接 {s.get('metrics_anchor_connected')} / "
              f"不可接 {s.get('metrics_anchor_unconnectable')}）· "
              f"§7 声明路径认领 {s.get('metrics_declared_paths_claimed')}/"
              f"{s.get('metrics_declared_paths_total')}"
              f"（未认领 {s.get('metrics_declared_path_unclaimed')}）· "
              f"§0.1 底片 {s['sheet_verdict']}"
              f"（太长 {s.get('sheet_rows_too_long', 0)} 行）· "
              f"USER-ACTIONS 清单自身 {s['actions_file_verdict']} · "
              f"撤回残留 {s.get('retractions_still_present', 0)} 条 —— "
              f"文档与实物已经对不上了", file=sys.stderr)
        return 2
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())

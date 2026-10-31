"""「**方案声明 vs 本机读数**」的**唯一实现**（§5.84）。

⚠⚠⚠⚠⚠ **§5.84 为什么要有这个文件**（一个**架构问题**，不是一个实现问题）：

⚠ **§5.82 把这套机制做在 `model_gateway_probe.py` 里** —— 也就是**只认模型那一个探针的读数**。
⇒ ⇒ ⚠ **而 §7 的 28 行里有 7 行是 `goal_vision_probe` 的** ⇒ ⇒ **它们核不了**
⇒ ⇒ ⚠ **要去核它们，就得让第二个探针也能用这套机制**
⇒ ⇒ ⚠⚠⚠ **而「复制一份到第二个探针」是本仓反复吃过亏的路**：

| 病 | 出处 | 后果 |
|---|---|---|
| **测的是测试自己那份** | §5.78 | 变异把**生产那份**改坏 ⇒ 整套测试照样全绿 |
| **一份事实分成两路** | §5.79 | 汇总层互相兜底 ⇒ 判据打不中 |
| **判据只打在被调方，漏了调用方** | §5.79 | 变异「宿主那层把参数丢掉」打不中（规则 203） |

⇒ ⇒ ✅ **所以按推广规则第二百一十版（「一份实现，两个去处」）：
把这套比较逻辑抽成**一份字节** ——**
**既被各探针调用、又被合同测试直接执行** ⇒ ⇒ ⇒ **不可能再分叉**。

⚠⚠⚠ **「谁来读别的探针的输出」—— 本波给出的答案**：
**谁都不读**。⇒ ⇒ **每个探针只读【自己】的读数**，
**声明的解析与比较**由这个共享模块做（**纯函数**）
⇒ ⇒ ⚠ **于是没有「读数总线」、没有生产任务库、没有 dispatcher**（§4.9 的禁令全部守住）
⇒ ⇒ ✅ **跨探针的接线变成了「同一个探针多接几个段」** —— **各探针各自调用，各持各的白名单**。

⚠ **白名单为什么必须由各探针自持**（推广规则第二百一十九版）：
**不许让文档指定任意 JSON 路径**（那等于让文档指挥探针去读任意东西）
⇒ ⇒ **每个探针只认自己那几条路径** ⇒ ⇒ **声明能指的只有那个探针真会去读的东西**。

⚠⚠⚠ **三态，不许混**（§5.60）：

* ``MISMATCH`` ⇒ **本机上声明与实测不一致** ⇒ ⇒ **判红**（这一条真的会被抓住）
* ``MATCH``    ⇒ **本机上对上了**
* ``UNVERIFIABLE`` ⇒ **不可判**（声明在别的机器上 / 本机读不到 / 指标不认识）

⚠⚠⚠ **别台的声明不许在这里判红** —— 那正是 §5.80 ③-2 那个结论的形状：
**同一份配置在两台机上「谁是自己」相反** ⇒ ⇒ **别的机器的声明对本机不可判**。
"""
from __future__ import annotations

import glob
import importlib.util
import os
import re

__all__ = [
    'DECLARED_CLAIM_RE', 'DECLARED_ITEM_RE', 'DECLARATION_ZONES',
    'PLAN_DOC_REL', 'plan_declaration_zone', 'parse_declared_claims',
    'collect_readings', 'summarize_declared_vs_measured',
    'declared_vs_measured', 'declared_metric_paths',
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85**：认领归属图 + 统一渲染（一份字节）+ 声明去重
    'declared_metric_claim_map', 'render_declared_section',
    'default_plan_path', 'dedupe_declarations',
    # ⚠⚠⚥⚠⚣ **§5.109：「不可判」这个声明取值**
    'UNDECIDABLE_VALUE',
    # ⚠⚠⚥⚠⚣ **§5.157：下限声明（⚠ `≥ N`）**
    'FLOOR_PREFIX', 'EQUAL_KIND', 'FLOOR_KIND', 'REGRESSED_STATE',
]

# ⚠ **声明的写法**：〔机检 `route_table.models=28` `route_table.placements=33` @Mac-mini〕
#   ⇒ ⇒ **一个标签 = 一台机的一组声明**（`@` 后面是机器区分位 = hostname）
DECLARED_CLAIM_RE = re.compile(
    r'〔机检\s+(?P<body>[^〕]+?)\s+@\s*(?P<machine>[A-Za-z0-9_.\-]+)\s*〕')
# ⚠⚠⚥⚠⚣ **§5.109：声明的值可以是「不可判」** —— ⚠ **那是【一个合法的声明态】**，不是「没写」
#   ⚠ **为什么**（§5.109 的实测）：⚠ **MBP 的 `~/Documents` 与 `/Volumes/Model`
#   两棵树的 readdir 都挂住** ⇒ ⇒ ⚠ **10 + 6 条声明此刻核不了**
#   ⇒ ⇒ ⚠ **而声明是【逐路径、逐机器】的 ⇒ ⇒ 只有它能机器精确地表达「这台机读不到」**
#   ⇒ ⇒ ✅ **所以「不可判」进声明层** ⇒ ⇒ ⚠ **它会【自动过期】**：
#   ⚠ **机器修好 ⇒ 实测读到数 ⇒ 与「不可判」不符 ⇒ ⇒ 自动判红 ⇒ ⇒ 有人去刷回真值**
#   ⇒ ⇒ ⚠⚥ **这是散文承诺给不了的东西**（散文里的「不可判」不会自己过期）
# ⚠⚠⚥⚠⚣ **§5.157：下限声明的写法是 `路径>=N`**（⚠ `>` 落在路径与 `=` 之间）
#   ⚠ **所以 `op` 单独一组**（⚠ `>` ⇒ 下限 · 空 ⇒ 等值）
DECLARED_ITEM_RE = re.compile(
    r'`(?P<path>[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*)(?P<op>>?)=(?P<value>\d+|不可判)`')

# ⚠⚠⚥ **「不可判」这个取值的常量**（⚠ **不许在别处再写一遍字面量**）
UNDECIDABLE_VALUE = '不可判'
# ⚠⚠⚥⚠⚣ **§5.157：「下限声明」的前缀**（⚠ `≥ N` ＝ **实测只许 ≥ N**）
#   ⚠ **为什么要有它**（⚠ §5.156 实测）——
#   ⚠ **「会自己长」的量写成等值声明 ⇒ ⇒ 每写一次就腐一次** ⇒ ⇒ **反复腐 ⇒ 没人信它**
#   ⚠ ⇒ ⇒ **而「缩水」（实测 < 下限）是真的事故** ⇒ ⇒ **所以它不许被一起丢掉**
#   ⚠ ⇒ ⇒ ✅ **所以它有自己的声明形态**（⚠ **下限**）⇒ ⇒ **只增时不红 · 缩水才红**
FLOOR_PREFIX = '>'
# ⚠ **两种声明形态**（⚠ **等值 / 下限** —— ⚠ 不许折成一个数）
EQUAL_KIND = 'equal'
FLOOR_KIND = 'floor'
# ⚠⚠⚥⚠⚣ **「缩水了」那个状态名**（⚠ 实测 < 下限 ⇒ ⇒ 判红）
REGRESSED_STATE = 'REGRESSED'

# ⚠⚠⚠⚠⚥⚠⚠ **声明只从「当前口径区」里读**（§5.82）
#
# ⚠⚠⚠⚠⚥⚠⚠ **为什么**（§5.82 的实测 —— 一个自造的假红）：
#   声明的写法是 〔机检 `路径=值` @机器〕。
#   ⚠ **而方案文档里讲解这个机制时，必然要写出这个写法本身**
#   ⇒ ⇒ ⚠⚠⚠ **§5.x（过程记录）里那一句示例，被自己当成了一条真声明**
#   ⇒ ⇒ ⚠⚠⚠⚠⚠ **更要命的是**：若示例里写的是【过期数字】⇒ ⇒ **直接假红**
#   ⇒ ⇒ ⇒ **所以：§5.x 不参与核对**（§0.1 纪律）⇒ ⇒ **只扫 §0.1 / §7**
#
# ⚠ **推广规则第二百二十二版的同族**：**机制不能把自己讲解自己时写的例子当输入**。
DECLARATION_ZONES = (
    ('§0.1', r'^###\s+0\.1\b', r'^##\s'),
    ('§7', r'^##\s+7\.', r'^##\s+8\.'),
)

# ⚠ **方案文档在仓里的位置**（相对仓根）—— ⚠ **只读**
PLAN_DOC_REL = os.path.join('docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md')


def default_plan_path():
    """本仓方案文档的默认路径 ⇒ **一份字节**（§5.85）。

    ⚠⚠⚥ **为什么要有它**：§5.85 要给 **8 个探针**都接上第 14 面
    ⇒ ⇒ ⚠ **每个探针各写一遍「仓根 + 相对路径」⇒ ⇒ 8 份必然有一份写错**
    ⇒ ⇒ ✅ **路径只有这一份**（⚠ **而且它随本文件移动**）。
    """
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(repo_root, PLAN_DOC_REL)


def plan_declaration_zone(text):
    """从方案文档里切出「当前口径区」⇒ **(text, zones_found)**（§5.82）。

    ⚠⚠⚠ **切不干净的一区不扫** —— 切出来的是别的内容
    ⇒ ⇒ **会把 §5.x 也扫进去 ⇒ 假红**（与撤回检查同族，规则 208）。
    """
    out = []
    found = []
    for label, start_pat, end_pat in DECLARATION_ZONES:
        m = re.search(start_pat, text, re.M)
        if not m:
            continue
        head_end = m.end()
        m2 = re.search(end_pat, text[head_end:], re.M)
        if not m2:
            continue
        out.append(text[m.start():head_end + m2.start()])
        found.append(label)
    return '\n'.join(out), found


def parse_declared_claims(text):
    """从方案文档里解析「机检声明」⇒ **纯函数**（§5.82）。

    :param text: 方案文档全文
    :returns: ``[{'path', 'value', 'machine'}, ...]``（**按出现顺序**）
    """
    out = []
    for m in DECLARED_CLAIM_RE.finditer(text or ''):
        machine = m.group('machine')
        for it in DECLARED_ITEM_RE.finditer(m.group('body')):
            raw = it.group('value')
            # ⚠⚠⚥ **「不可判」保持字符串**（⚠ **它不是 0，也不是 None**）
            # ⚠⚠⚥⚠⚣ **§5.157：下限声明**（⚠ `≥ N` ＝ 实测只许 ≥ N）
            if it.group('op') == FLOOR_PREFIX:
                kind = FLOOR_KIND
            else:
                kind = EQUAL_KIND
            if raw == UNDECIDABLE_VALUE:
                value = UNDECIDABLE_VALUE
            else:
                value = int(raw)
            out.append({'path': it.group('path'),
                        'value': value,
                        'machine': machine,
                        'kind': kind})
    return out


def dedupe_declarations(decls):
    """把「**同一份声明**」折叠成一条 ⇒ **(unique, duplicates, conflicts)**（§5.85）。

    ⚠⚠⚥⚠⚥ **为什么必须去重**（§5.85 的实测 —— 一条自造的「计数不自洽」）：

    ⚠ **§7 那张表里，一个指标可以出现在【不止一行】** ——
    ⚠ **实测那一例**：⚠ **「修订率」那行要引用「署名产出数」那行的分母**
    ⇒ ⇒ ⚠ **于是同一个指标被声明了两遍**（两台机各一遍 ⇒ 2 条重复）
    ⇒ ⇒ ⚠⚠⚥ **实测后果**：⚠ **十个探针 own 计数之和 = 50**，
    ⚠ **而归属图的路径总数 = 49** ⇒ ⇒ ⚠⚠⚥⚠⚥ **两个数对不上，
    而【没有任何判据会发现】** —— 因为那 1 条重复**两遍都是 MATCH**
    ⇒ ⇒ ⚠ **既不是假绿也不是假红，是「口径不自洽」**。

    ⚠⚠⚥ **折叠的键是 `(path, machine, value)`** ——
    ⚠ **同一路径写了两个【不同的值】不许折叠**
    ⇒ ⇒ ⚠ **那是【方案自相矛盾】** ⇒ ⇒ ✅ **两条都留着**
    ⇒ ⇒ ✅ **判定层会自己判红**（一条 MATCH 一条 MISMATCH）
    ⇒ ⇒ ✅ **而这里额外把它们单列一个桶**（规则 214：判红必须看得见**原因**）。

    ⚠ **重复本身不是缺陷** ⇒ ⇒ **不许因为「写了两遍」就判红**
    ⇒ ⇒ 📌 **同一个指标在表格里出现两行，是这张表的正常写法**。

    :param decls: ``parse_declared_claims()`` 的结果
    :returns: ``(unique, duplicates, conflicts)``
      · ``unique`` ⇒ **每份声明只出现一次**（保持首次出现的顺序）
      · ``duplicates`` ⇒ **同一份声明被写了几遍**（``count > 1`` 的那些）
      · ``conflicts`` ⇒ **同一 (path, machine) 声明了不同的值**
    """
    seen = {}
    order = []
    counts = {}
    for d in decls or []:
        # ⚠⚠⚥⚠⚣ **§5.157：折叠的键带上【形态】**（⚠ 等值与下限是两条不同的声明）
        key = (d.get('path'), d.get('machine'), d.get('value'),
               d.get('kind') or EQUAL_KIND)
        if key in seen:
            counts[key] = counts.get(key, 1) + 1
            continue
        seen[key] = d
        order.append(key)
        counts.setdefault(key, 1)
    unique = [seen[k] for k in order]
    duplicates = [{'path': k[0], 'machine': k[1], 'value': k[2], 'kind': k[3],
                   'count': counts[k]} for k in order if counts[k] > 1]
    by_pm = {}
    for k in order:
        by_pm.setdefault((k[0], k[1]), set()).add((k[2], k[3]))
    # ⚠⚠⚥⚠⚣ **同一 (路径, 机器) 上【形态不同】也是自相矛盾**
    #   ⚠ **「就是 400」与「至少 400」是两条声明** ⇒ ⇒ **不许同时写**
    conflicts = [{'path': pm[0], 'machine': pm[1],
                  'values': sorted((v[0] for v in vals),
                                   key=lambda x: (0, x) if isinstance(x, int)
                                   else (1, str(x))),
                  'kinds': sorted(v[1] for v in vals)}
                 for pm, vals in sorted(by_pm.items()) if len(vals) > 1]
    return unique, duplicates, conflicts


def collect_readings(sources, whitelist):
    """从探针的各段读数里取「可被声明核对」的那些 ⇒ **纯函数**。

    ⚠⚠⚠ **白名单是唯一的入口**（推广规则第二百一十九版）——
    ⚠ **不许让文档指定任意 JSON 路径**（那等于让文档指挥探针去读任意东西）。

    :param sources: ``{段名: 段数据}``（段数据是 dict）
    :param whitelist: ``{声明里的路径: (段名, 键, …)}`` ——
                      ⚠ **键可以有多级**（``('episodes', 'canonical_chain',
                      'episodes_qualifying')`` ⇒ 逐级往下走）
    :returns: ``{声明里的路径: 实测值}`` ——
              ⚠ **只收整数**（⚠ **声明比的是【数】** ⇒ ⇒ **清单型判据必须先折成计数**）
              ⚠ **读不到就不给**（⚠ **不许用 0 顶替** —— 0 会被读成「一个都没有」）
    """
    out = {}
    if not isinstance(sources, dict) or not isinstance(whitelist, dict):
        return out
    for path, keypath in whitelist.items():
        if not isinstance(keypath, (tuple, list)) or not keypath:
            continue
        cur = sources.get(keypath[0])
        for key in keypath[1:]:
            if not isinstance(cur, dict):
                cur = None
                break
            cur = cur.get(key)
        if isinstance(cur, bool):
            # ⚠⚠⚠ **bool 是 int 的子类** ⇒ 不加这句，`True` 会被读成 1
            continue
        if isinstance(cur, int):
            out[path] = cur
    return out


def summarize_declared_vs_measured(decls, readings, node, whitelist):
    """**本机读数 vs 方案声明** ⇒ 判定（§5.82 第 14 面，**纯函数**）。

    ⚠⚠⚠ **三态，不许混**（§5.60）：
      · ``MISMATCH``  ⇒ **本机上声明与实测不一致** ⇒ ⇒ **判红**（这一条真的会被抓住）
      · ``MATCH``     ⇒ **本机上对上了**
      · ``UNVERIFIABLE`` ⇒ **不可判**（声明在别的机器上 / 本机读不到 / 指标不认识）

    ⚠⚠⚠ **别台的声明不许在这里判红** —— 那正是 §5.80 ③-2 那个结论的形状：
    **同一份配置在两台机上「谁是自己」相反** ⇒ ⇒ **别的机器的声明对本机不可判**。

    :param decls: ``parse_declared_claims()`` 的结果
    :param readings: 本机实测值（``{'route_table.models': 28, ...}``）
    :param node: 本机机器区分位（hostname，§5.62 的 `machine_node`）
    :param whitelist: **该探针自己的**白名单（``{路径: (段名, 键…)}``）
    """
    out = {'verdict': 'UNVERIFIABLE', 'checks': [], 'other_machine': [],
           'machine_relative': [], 'not_mine': [], 'detail': '',
           'duplicate_declarations': [], 'self_conflict': [],
           'self_conflict_not_mine': []}
    if not decls:
        out['detail'] = ('方案里没有【机检】声明 ⇒ 本机读数**不可判**'
                         '（不是「一致」—— 读不到 ≠ 一致，§5.60）')
        return out
    known = whitelist if isinstance(whitelist, dict) else {}
    # ⚠⚠⚥⚠⚥ **§5.85：同一份声明只算一次**（`dedupe_declarations`）——
    #   ⚠ **§7 的表格里，一个指标可以出现在不止一行**（实测：「修订率」那行
    #   ⚠ **要引用「署名产出数」那行的分母**）⇒ ⇒ ⚠ **同一个指标被声明了两遍**
    #   ⇒ ⇒ ⚠ **不去重 ⇒ 计数与归属图对不上**（实测：50 vs 49）
    #   ⇒ ⇒ ⚠ **而两边都是 MATCH ⇒ 假绿也假红都不是 ⇒ 只是一处「口径不自洽」**
    decls, duplicates, conflicts = dedupe_declarations(decls)
    # ⚠ **只报本探针认领的那部分**（规则 232：一个探针不许拖垮另一个的判定）
    out['duplicate_declarations'] = [d for d in duplicates if d['path'] in known]
    out['self_conflict'] = [c for c in conflicts if c['path'] in known]
    out['self_conflict_not_mine'] = [c for c in conflicts if c['path'] not in known]
    for d in decls:
        path = d.get('path')
        if d.get('machine') != node:
            # ⚠⚠⚠ **别的机器的声明 ⇒ 本机不可判**（不许判红）
            out['other_machine'].append(
                {'path': path, 'machine': d.get('machine'),
                 'value': d.get('value')})
            continue
        if path not in known:
            # ⚠⚠⚥⚠⚥ **§5.84：这条路径【不是本探针的】** ——
            #   ⚠ **§7 里同时有别的探针的声明** ⇒ ⇒ **本探针不认它**
            #   ⇒ ⇒ ⚠ **它不许进本探针的判定**（否则一个探针的声明会拖垮另一个的判定）
            #   ⇒ ⇒ ⚠ **但它必须被看见** ⇒ ⇒ **单列一个桶**（报告层会点名）
            #   ⇒ ⇒ ⚠⚠⚠ **「§7 里有谁都不认的路径」由 `plan_coverage_probe` 判红**
            #   （⇒ ⇒ **认领关系是全局的**：各探针的白名单是并集，不认领 ⇒ 拼错了）
            out['checks'].append({'path': path, 'state': 'UNKNOWN_METRIC',
                                  'declared': d.get('value'), 'measured': None})
            out['not_mine'].append({'path': path, 'declared': d.get('value')})
            continue
        measured = readings.get(path)
        declared = d.get('value')
        if measured is None:
            # ⚠⚠⚥⚠⚣ **读不到 ⇒ UNREADABLE**（⚠ **即使声明写着「不可判」也一样**）
            #   ⚠ **为什么不让它变 MATCH**：⚠ **MATCH 会让探针报 CONSISTENT**
            #   ⇒ ⇒ ⚠ **而「一个数都读不出来」的探针不许说「一致」**（§5.60：读不到 ≠ 一致）
            #   ⇒ ⇒ ⚠ **所以它继续把探针挡在 UNVERIFIABLE 之外** ⇒ ⇒ **洞始终可见**
            out['checks'].append({'path': path, 'state': 'UNREADABLE',
                                  'declared': declared, 'measured': None})
            continue
        # ⚠⚠⚥⚠⚣ **「不可判」过期了 ⇒ 自动判红** —— ⚠ **本机读到了数，而文档说「读不到」**
        #   ⇒ ⇒ ⚠ **它会自己逼人刷回真值** ⇒ ⇒ **这就是它进声明层的全部意义**
        #   ⇒ ⇒ ✅ **不需要专门分支** ⇒ ⇒ **回落比较就给出 MISMATCH**
        #   （⚠ **实测：显式分支是【等价变异】—— ⚠ 删掉它，行为一模一样**
        #   ⇒ ⇒ ⚠ **所以这里只留一句说明，不留死代码** ⇒ ⇒ ⚠ **判据永远只有一份**）
        # ⚠⚠⚥⚠⚣ **§5.157：下限声明的比较口径** ——
        #   ⚠ **等值**：实测 == 声明 ⇒ 对上；不等 ⇒ 声明腐（§5.155）
        #   ⚠ **下限**：实测 >= 下限 ⇒ 对上（⚠ **只增不减 ⇒ 不会因增长而红**）
        #                实测 <  下限 ⇒ ⇒ **实物缩水了**（⚠ **不是声明腐 ⇒ 是真出事**）
        kind = d.get('kind') or EQUAL_KIND
        if kind == FLOOR_KIND:
            state = 'MATCH' if measured >= declared else REGRESSED_STATE
        else:
            state = 'MATCH' if measured == declared else 'MISMATCH'
        out['checks'].append({
            'path': path,
            'state': state,
            'kind': kind,
            'declared': declared, 'measured': measured})
    # ⚠⚠ **跨机冲突：同一个指标、不同机器声明了不同的值**
    #   ⇒ ⇒ **那说明「配置是机器相对的」** ⇒ ⇒ **这是读数，不是判红**
    #   ⇒ ⇒ （§5.80 ③-2：同一份 config.toml 在两台机上「谁是自己」相反）
    by_path = {}
    for d in decls:
        by_path.setdefault(d.get('path'), {})[d.get('machine')] = d.get('value')
    for path, vals in sorted(by_path.items()):
        # ⚠⚠⚥⚠⚣ **「不可判」不算「机器相对」**（§5.109）
        #   ⚠ **一台机读不到、另一台有值 ⇒ ⇒ 那是【一边的洞】，不是「配置是机器相对的」**
        #   ⇒ ⇒ ⚠ **把它算进 machine_relative ⇒ ⇒ 会凭空多出一批「配置是机器相对的」**
        numeric = {m: v for m, v in vals.items() if v != UNDECIDABLE_VALUE}
        if len(set(numeric.values())) > 1:
            out['machine_relative'].append({'path': path, 'by_machine': vals})
    mine = [c for c in out['checks'] if c['state'] != 'UNKNOWN_METRIC']
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.84：判定只看【本探针认领的声明】** ——
    #   ⚠ **别的探针的声明（UNKNOWN_METRIC）不许拖垮本探针的判定**
    #   ⇒ ⇒ ⚠ **但「认领路径但本机读不到」（UNREADABLE）仍然拦住 CONSISTENT**
    #   ⇒ ⇒ ⚠⚠⚠ **「谁都不认的路径」不靠探针抓** ⇒ ⇒ **由 `plan_coverage_probe` 判红**
    if out['self_conflict']:
        # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案自相矛盾 ⇒ 判红，且必须【点名】**
        #   ⚠ **同一路径同一台机写了两个不同的值** ⇒ ⇒ ⚠ **不可能两个都对**
        #   ⇒ ⇒ ⚠ **那不是「读数腐了」，是「方案里两处写法打架」** ⇒ ⇒ **原因要单独说**
        out['verdict'] = 'DRIFTED'
        out['detail'] = ('⚠ **方案里同一条声明写了两个不同的值** ⇒ ⇒ '
                         '**方案自相矛盾**（%d 处：%s）⇒ ⇒ '
                         '**本机判不出哪一条才是真的**'
                         % (len(out['self_conflict']),
                            '、'.join(
                                '`%s`=%s' % (c.get('path'),
                                             '/'.join(str(v) for v in c.get('values') or []))
                                for c in out['self_conflict'][:3])))
    elif (any(c['state'] == 'MISMATCH' for c in mine)
          or any(c['state'] == REGRESSED_STATE for c in mine)):
        out['verdict'] = 'DRIFTED'
        parts = []
        n_mis = len([c for c in mine if c['state'] == 'MISMATCH'])
        n_reg = len([c for c in mine if c['state'] == REGRESSED_STATE])
        if n_mis:
            parts.append('⚠ **本机上 %d 条声明与实测不一致** ⇒ ⇒ **方案里的「现在」'
                         '已经腐了**（要么改方案，要么改实物）' % n_mis)
        if n_reg:
            parts.append('⚠ **本机上 %d 条【下限声明】被跌破** ⇒ ⇒ **实物缩水了**'
                         '（⚠ **这不是声明腐 ⇒ ⇒ 是真的出事**）' % n_reg)
        out['detail'] = '；'.join(parts)
    elif mine and all(c['state'] == 'MATCH' for c in mine):
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('✅ **本机上 %d 条声明与实测一致**' % len(mine))
        n_floor = len([c for c in mine if c.get('kind') == FLOOR_KIND])
        if n_floor:
            out['detail'] += ('；⚠ **其中 %d 条是【下限声明】**'
                              '（⚠ 只增不减 ⇒ ⇒ 不会因增长而变红 ⇒ ⇒ '
                              '**但缩水会红**）' % n_floor)
        if out['other_machine']:
            out['detail'] += ('；⚠ **另有 %d 条别的机器的声明 ⇒ 本机不可判**'
                              % len(out['other_machine']))
        if out['machine_relative']:
            out['detail'] += ('；⚠ **同指标在两台机上声明不同 ⇒ 配置是机器相对的**')
        if out['duplicate_declarations']:
            out['detail'] += ('；⚠ **有 %d 条声明在表格里被写了两遍'
                              '⇒ 已按「同一份声明只算一次」折叠**（⚠ 重复不是缺陷）'
                              % len(out['duplicate_declarations']))
    else:
        out['verdict'] = 'UNVERIFIABLE'
        # ⚠⚠⚥⚠⚣ **措辞不许说假话（§5.108 的实测）** ——
        #   ⚠ **原措辞**：⚠「**本机没有可比对的声明**（读不到 / 指标不认识）」
        #   ⚠ **但走到这一支时，`mine` 未必是空的** ——
        #   ⚠ **实测（mini · 2026-10-26）**：`bot_dispatch_probe` 有 **4 条 MATCH ＋ 1 条 UNREADABLE**
        #   ⚠ ⇒ ⇒ **它明明有 4 条可比对的声明**，措辞却说「没有」⇒ ⇒ **报告层说假话**
        #   ⚠ ⇒ ⇒ ⚠ **判定（UNVERIFIABLE）是对的，措辞是错的** ⇒ ⇒ ✅ **只改文字，不改判定**
        #   ⚠ ⇒ ⇒ ⚠⚠ **为什么必须改**：⚠ **「按措辞判」的读法会得出「这条声明没人核」**
        #   ⚠ ⇒ ⇒ **⇒ 而实际上它被核了、且【读不到】** ⇒ ⇒ **两件事的处置完全不同**
        if mine:
            unreadable = [c for c in mine if c['state'] == 'UNREADABLE']
            out['detail'] = (
                '⚠ **本机有 %d 条可比对的声明，其中 %d 条【读不到】**'
                '（⚠ **读不到 ≠ 0 ≠ 不在**）⇒ ⇒ **不可判**（不是「一致」）'
                % (len(mine), len(unreadable)))
        else:
            out['detail'] = ('⚠ **本机没有可比对的声明**（读不到 / 指标不认识）'
                             '⇒ ⇒ **不可判**（不是「一致」）')
    return out


def has_local_declaration_drift(dm):
    """Return whether a report marks local machine-relative drift."""
    if not isinstance(dm, dict) or dm.get('verdict') != 'DRIFTED':
        return False
    return bool(dm.get('self_conflict')) or any(
        check.get('state') in ('MISMATCH', REGRESSED_STATE)
        for check in dm.get('checks') or [])


def declared_vs_measured(sources, plan_path=None, node=None, whitelist=None,
                         not_local_reason=None):
    """第 14 面的**现场装配**（§5.82 ＋ §5.84）—— **只读**。

    ⚠⚠⚠ **两个前提，少一个都判不了**：
      ① **读数必须是【本机】读的** —— ⚠ **对机读的读数该在对机上核**
         ⇒ ⇒ **本机拿对机的读数去比本机的声明 = 比错了对象**；
      ② **方案文档要读得到** —— ⚠ **读不到 ⇒ 不可判**（不是「一致」，§5.60）。

    :param sources: ``{段名: 段数据}``
    :param plan_path: 方案文档路径（**只读**）
    :param node: 本机机器区分位（hostname，§5.62 的 `machine_node`）——
                 ⚠ **不传就从 `_provenance` 取**（§5.62 的唯一真源）
    :param whitelist: **该探针自己的**白名单
    :param not_local_reason: ⚠ **不是本机读数时的理由**
                              （给了 ⇒ 直接判「不可判」，不读文档）
    """
    out = {'verdict': 'UNVERIFIABLE', 'checks': [], 'other_machine': [],
           'machine_relative': [], 'detail': '', 'state': 'UNDECIDED'}
    if not_local_reason:
        out['detail'] = not_local_reason
        out['state'] = 'UNVERIFIABLE'
        return out
    readings = collect_readings(sources, whitelist or {})
    text = ''
    try:
        with open(plan_path, 'r', encoding='utf-8') as fh:
            text = fh.read()
    except Exception as exc:
        out['detail'] = ('⚠ **读不到方案文档**（%s）⇒ ⇒ **不可判**'
                         '（读不到 ≠ 一致，§5.60）' % type(exc).__name__)
        out['state'] = 'UNREADABLE'
        return out
    if node is None:
        from _provenance import machine_node      # §5.62 的机器区分位
        node = machine_node()
    # ⚠⚠⚠⚠⚥⚠⚠ **只从「当前口径区」读声明**（§5.82）——
    #   ⚠ **§5.x 是过程记录** ⇒ ⇒ **§5.x 里讲解声明语法的示例不算声明**
    zone_text, zones = plan_declaration_zone(text)
    if not zones:
        out['detail'] = ('⚠ **找不到「当前口径区」（§0.1 / §7）** ⇒ ⇒ 声明读不到'
                         '⇒ ⇒ **不可判**（读不到 ≠ 一致，§5.60）')
        out['state'] = 'UNDECIDED'
        return out
    decls = parse_declared_claims(zone_text)
    res = summarize_declared_vs_measured(decls, readings, node, whitelist or {})
    res['state'] = 'READ'
    res['machine_node'] = node
    res['readings'] = readings
    res['declaration_zones'] = zones
    return res


# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：声明路径的「认领关系」是【全局】的** ——
#   ⚠ **每个探针只认领自己那几条**（推广规则第二百一十九版：白名单是安全边界）
#   ⇒ ⇒ ⚠ **那么「§7 里写了一条谁都不认的路径」怎么办？**
#   ⇒ ⇒ ✅ **必须有人管** ⇒ ⇒ 📌 **归「方案自审」那一侧**（`plan_coverage_probe`）
#   ⚠⚠⚥⚠⚥ **而这个并集是【自动发现】的** ——
#   ⚠ **不许在任何地方抄一份路径清单**（那必然与探针侧分叉）
#   ⇒ ⇒ ✅ **扫 `scripts/*.py` 里定义了 `DECLARED_METRICS` 的模块**
#   ⇒ ⇒ ⚠ **零维护 ⇒ 不可能分叉**
_DECLARED_METRICS_MARK = 'DECLARED_METRICS'
# ⚠ **静态兜底**：模块 import 失败时，从源码文本里抓路径键
#   ⇒ ⇒ **「谁都不认」不能因为「某个探针 import 失败」而误报**
_DECLARED_PATH_KEY_RE = re.compile(
    r"^\s*'([a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*)'\s*:", re.M)


def declared_metric_paths(root):
    """**全仓声明路径白名单**（各探针自持的白名单之并集）⇒ **(paths, errors, claimers)**。

    ⚠⚠⚥⚠⚥⚠⚥ **§5.84：这是「谁认领了哪个声明路径」的唯一真源** ——
    ⚠ **自动发现**（扫 `scripts/*.py` 里定义了 `DECLARED_METRICS` 的模块）
    ⇒ ⇒ ✅ **零维护 ⇒ 不可能与探针侧分叉**

    ⚠⚠⚥ **模块 import 失败 ⇒ 用静态解析兜底** ——
    ⚠ **否则「某个探针 import 失败」会让它认领的路径变成「谁都不认」⇒ 假红**
    ⇒ ⇒ ⚠ **错误照样报出来**（不许静默）

    ⚠⚠⚥⚠⚥ **为什么 import 在函数里做** ——
    ⚠ **本模块被探针 import** ⇒ ⇒ **在模块层 import 探针 ⇒ 循环 import**
    ⇒ ⇒ ✅ **函数内 import ⇒ 运行时才发生 ⇒ 没有环**

    :returns: ``(路径集合, import 错误列表, 认领者探针数)`` ——
              ⚠ **认领者探针数 = 0 ⇒ 没人参与声明核对 ⇒ 不可判（不判红）**
    """
    paths = set()
    errors = []
    claimers = 0
    scripts_dir = os.path.join(root, 'scripts')
    for path in sorted(glob.glob(os.path.join(scripts_dir, '*.py'))):
        try:
            with open(path, encoding='utf-8') as fh:
                text = fh.read()
        except Exception:
            continue
        if _DECLARED_METRICS_MARK not in text:
            continue
        mod = None
        try:
            name = '_dvm_probe_' + os.path.basename(path)[:-3]
            spec = importlib.util.spec_from_file_location(name, path)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
        except Exception as exc:
            errors.append({'probe': os.path.basename(path),
                           'error': type(exc).__name__})
        wm = getattr(mod, 'DECLARED_METRICS', None) if mod else None
        if isinstance(wm, dict) and wm:
            paths.update(k for k in wm if isinstance(k, str))
            claimers += 1
            continue
        # ⚠ **静态兜底**（import 失败或没有白名单）
        static = set(_DECLARED_PATH_KEY_RE.findall(text))
        if static:
            paths.update(static)
            claimers += 1
    return paths, errors, claimers


# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：认领归属图（路径 → 认领它的探针）** ——
#   ⚠ **「路径集合」看不出「谁认领的」** ⇒ ⇒ ⚠ **同一路径被两个探针认领时，
#   ⚠   「24/24 被认领」会照样通过，而两个探针读的是【不同的东西】**
#   ⇒ ⇒ ✅ **所以这里返回「归属图」** ⇒ ⇒ **重复认领要判红**
def declared_metric_claim_map(root):
    """**声明路径 → 认领它的探针** ⇒ **{路径: [探针名, …]}**（§5.85）。

    ⚠⚠⚥⚠⚥ **为什么要它** ——
    ⚠ **§5.84 的「认领关系」只算了并集** ⇒ ⇒ ⚠ **两个探针认领同一个路径名**
    ⚠ **是查不出来的**（并集里就一个）⇒ ⇒ ⚠⚠⚥ **而那会造成「静默的错配」**：
    ⚠ **探针 A 把 `foo.bar` 接到自己的 `x` 段，探针 B 把 `foo.bar` 接到自己的 `y` 段**
    ⇒ ⇒ ⚠ **同一行 §7 声明，在两台机上会被两个探针用【不同的读数】去核**
    ⇒ ⇒ ⚠⚠⚥ **而「认领率 24/24」看上去是好的** ⇒ ⇒ ⚠ **必须有一层把这件事点出来**。

    :returns: ``(归属图, import 错误列表, 认领者探针数)``
    """
    claim_map = {}
    errors = []
    claimers = 0
    scripts_dir = os.path.join(root, 'scripts')
    for path in sorted(glob.glob(os.path.join(scripts_dir, '*.py'))):
        try:
            with open(path, encoding='utf-8') as fh:
                text = fh.read()
        except Exception:
            continue
        if _DECLARED_METRICS_MARK not in text:
            continue
        probe = os.path.basename(path)
        mod = None
        try:
            name = '_dvm_probe_' + probe[:-3]
            spec = importlib.util.spec_from_file_location(name, path)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
        except Exception as exc:
            errors.append({'probe': probe, 'error': type(exc).__name__})
        wm = getattr(mod, 'DECLARED_METRICS', None) if mod else None
        mine = set()
        if isinstance(wm, dict) and wm:
            mine = {k for k in wm if isinstance(k, str)}
        else:
            # ⚠ **静态兜底**（import 失败或没有白名单）
            mine = set(_DECLARED_PATH_KEY_RE.findall(text))
        if not mine:
            continue
        claimers += 1
        for k in mine:
            claim_map.setdefault(k, []).append(probe)
    return claim_map, errors, claimers


# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：渲染也必须是【一份字节】** ——
#   ⚠⚠⚥ **§5.84 把【比较逻辑】抽成了一份** ⇒ ⇒ ✅ **但【渲染】还是各探针各写一份**
#   ⚠ ⇒ ⇒ ⚠⚠⚥ **而实测：model 侧只显示 MISMATCH，goal 侧显示全部** ⇒ ⇒ **已经分叉了**
#   ⇒ ⇒ ✅ **所以连渲染也抽成一份**（推广规则第二百一十版的同族）
def render_declared_section(dm, label='方案声明 vs 本机读数'):
    """把第 14 面的判定渲染成报告行 ⇒ **一份字节**（§5.85）。

    ⚠⚠⚥ **判红必须看得见【原因】**（推广规则第二百一十四版）
    ⇒ ⇒ ⚠ **不一致的逐条点名**；⚠ **一致的只报条数**（⚠ **刷屏没人看**）
    ⇒ ⇒ ⚠ **但「不是本探针认领的」也要报**（⚠ **否则 §7 里少了一条声明没人知道**）
    """
    lines = []
    if not dm:
        return lines
    verdict = dm.get('verdict') or 'UNKNOWN'
    lines.append('  %s: 判定 **%s**' % (label, verdict))
    if dm.get('detail'):
        lines.append('    %s' % dm['detail'])
    checks = dm.get('checks') or []
    matched = 0
    for c in checks:
        state = c.get('state')
        if state == 'MATCH':
            matched += 1
            continue
        if state == 'MISMATCH':
            lines.append(
                '    ✗ **`%s`** 声明 **%s** / 实测 **%s** ⇒ ⇒ '
                '**方案里的「现在」已经腐了**（要么改方案，要么改实物）'
                % (c.get('path'), c.get('declared'), c.get('measured')))
        elif state == REGRESSED_STATE:
            lines.append(
                '    ✗ **`%s`** 声明 **≥ %s** / 实测 **%s** ⇒ ⇒ '
                '**实物缩水了**（⚠ **这不是声明腐 ⇒ ⇒ 是真的出事**）'
                % (c.get('path'), c.get('declared'), c.get('measured')))
        elif state == 'UNREADABLE':
            lines.append(
                '    ⚠ **`%s`** 声明 **%s** / 实测 **读不到** ⇒ ⇒ **不可判**'
                '（⚠ **读不到 ≠ 0 ≠ 不在**）' % (c.get('path'), c.get('declared')))
        else:
            lines.append(
                '    · `%s`: **%s**（声明 %s）⇒ ⇒ **不是本探针认领的**'
                % (c.get('path'), state, c.get('declared')))
    if matched:
        lines.append('    ✅ 本机核到的 **%d** 条声明与实测一致' % matched)
    if dm.get('other_machine'):
        lines.append('    ⚠ 别台的声明 **%d** 条 ⇒ 本机不可判（不判红）'
                     % len(dm['other_machine']))
    if dm.get('not_mine'):
        lines.append('    ⚠ **不是本探针的**声明 **%d** 条 ⇒ 归别的探针核'
                     '（⚠ **「谁都不认」由 `plan_coverage_probe` 判红**）'
                     % len(dm['not_mine']))
    for c in dm.get('machine_relative') or []:
        lines.append('    ⚠ **`%s`** 在两台机上声明不同 ⇒ ⇒ **两台机的配置不同**'
                     '（⚠ **不是「同一份配置指向不同机器」** —— §5.82 实测'
                     '**两份配置本来就不一样**）⇒ ⇒ **配置是机器相对的**'
                     '（⚠ **只报，不判红**）' % c.get('path'))
    # ⚠⚠⚥⚠⚥ **§5.85：自相矛盾必须点名**（规则 214：判红必须看得见【原因】）
    for c in dm.get('self_conflict') or []:
        lines.append('    ⚠ **`%s`** 在 @%s 上声明了**两个不同的值**（**%s**）'
                     '⇒ ⇒ **方案自相矛盾**（⚠ **不是「读数腐了」，'
                     '是「方案里两处写法打架」**）'
                     % (c.get('path'), c.get('machine'),
                        ' / '.join(str(v) for v in c.get('values') or [])))
    # ⚠⚠⚥ **重复声明是【正常表格写法】不是缺陷**（§7 的两行会引用同一个指标）
    #   ⇒ ⇒ **只报口径，不判红**
    dups = dm.get('duplicate_declarations') or []
    if dups:
        lines.append('    · ⚠ **同一个指标在表格里被写了两遍**（**%d** 条）'
                     '⇒ ⇒ **已按「同一份声明只算一次」折叠**（⚠ **重复不是缺陷**）'
                     % len(dups))
    return lines

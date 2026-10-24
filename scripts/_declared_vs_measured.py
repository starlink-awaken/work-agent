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
]

# ⚠ **声明的写法**：〔机检 `route_table.models=28` `route_table.placements=33` @Mac-mini〕
#   ⇒ ⇒ **一个标签 = 一台机的一组声明**（`@` 后面是机器区分位 = hostname）
DECLARED_CLAIM_RE = re.compile(
    r'〔机检\s+(?P<body>[^〕]+?)\s+@\s*(?P<machine>[A-Za-z0-9_.\-]+)\s*〕')
DECLARED_ITEM_RE = re.compile(
    r'`(?P<path>[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*)=(?P<value>\d+)`')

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
            out.append({'path': it.group('path'),
                        'value': int(it.group('value')),
                        'machine': machine})
    return out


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
           'machine_relative': [], 'not_mine': [], 'detail': ''}
    if not decls:
        out['detail'] = ('方案里没有【机检】声明 ⇒ 本机读数**不可判**'
                         '（不是「一致」—— 读不到 ≠ 一致，§5.60）')
        return out
    known = whitelist if isinstance(whitelist, dict) else {}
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
        if measured is None:
            out['checks'].append({'path': path, 'state': 'UNREADABLE',
                                  'declared': d.get('value'), 'measured': None})
            continue
        out['checks'].append({
            'path': path,
            'state': 'MATCH' if measured == d.get('value') else 'MISMATCH',
            'declared': d.get('value'), 'measured': measured})
    # ⚠⚠ **跨机冲突：同一个指标、不同机器声明了不同的值**
    #   ⇒ ⇒ **那说明「配置是机器相对的」** ⇒ ⇒ **这是读数，不是判红**
    #   ⇒ ⇒ （§5.80 ③-2：同一份 config.toml 在两台机上「谁是自己」相反）
    by_path = {}
    for d in decls:
        by_path.setdefault(d.get('path'), {})[d.get('machine')] = d.get('value')
    for path, vals in sorted(by_path.items()):
        if len(set(vals.values())) > 1:
            out['machine_relative'].append({'path': path, 'by_machine': vals})
    mine = [c for c in out['checks'] if c['state'] != 'UNKNOWN_METRIC']
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.84：判定只看【本探针认领的声明】** ——
    #   ⚠ **别的探针的声明（UNKNOWN_METRIC）不许拖垮本探针的判定**
    #   ⇒ ⇒ ⚠ **但「认领路径但本机读不到」（UNREADABLE）仍然拦住 CONSISTENT**
    #   ⇒ ⇒ ⚠⚠⚠ **「谁都不认的路径」不靠探针抓** ⇒ ⇒ **由 `plan_coverage_probe` 判红**
    if any(c['state'] == 'MISMATCH' for c in mine):
        out['verdict'] = 'DRIFTED'
        out['detail'] = ('⚠ **本机上 %d 条声明与实测不一致** ⇒ ⇒ **方案里的「现在」'
                         '已经腐了**（要么改方案，要么改实物）'
                         % len([c for c in mine if c['state'] == 'MISMATCH']))
    elif mine and all(c['state'] == 'MATCH' for c in mine):
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('✅ **本机上 %d 条声明与实测一致**' % len(mine))
        if out['other_machine']:
            out['detail'] += ('；⚠ **另有 %d 条别的机器的声明 ⇒ 本机不可判**'
                              % len(out['other_machine']))
        if out['machine_relative']:
            out['detail'] += ('；⚠ **同指标在两台机上声明不同 ⇒ 配置是机器相对的**')
    else:
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = ('⚠ **本机没有可比对的声明**（读不到 / 指标不认识）'
                         '⇒ ⇒ **不可判**（不是「一致」）')
    return out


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

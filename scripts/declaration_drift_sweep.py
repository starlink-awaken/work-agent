#!/usr/bin/env python3
"""本机声明巡检 —— 「声明腐了」这件事**必须有人定期去摸**（§5.108）。

⚠⚠⚥⚠⚣⚠▣ **为什么要有这个文件（§5.108 的实测）**：

① **§5.107 那波实测到 9 条声明腐了** —— ⚠ **卡片层 4 条 · 记忆层 2 条 · 台账 3 条**
   ⇒ ⇒ ⚠⚠ **而这 9 条腐了多久？没人知道** ⇒ ⇒ ⚠⚠⚥ **真相是：「声明 vs 实测」那张网是好的**
   （⚠ **实测：58 条声明路径全部被某个探针的白名单覆盖、全部在本机量得出**），
   ⇒ ⇒ ⚠⚠⚥ **但【没人天天去摸它】** ⇒ ⇒ ⚠ **探针各自跑各自的那一面 ⇒ 不跑就不报 ⇒ 声明就悄悄腐**
   ⇒ ⇒ ⚠⚠⚥ **⇒ 所以要补的不是「网」，是【摸网的人】**。

② ⚠⚠⚥ **各探针的声明面是分散的**：每个探针各自算自己的 `declared_vs_measured`
   ⇒ ⇒ ⚠ **谁都不看全局** ⇒ ⇒ ⚖⚖ **本文件把各探针的声明面【跑一遍、摊到路径粒度、汇总成一张表】**
   ⇒ ⇒ ⚠ **这是「元巡检」，不是「读数总线」**（§4.9 守住：探针不读别的探针的输出）
   ⇒ ⇒ ⚠ **本文件只做一件事：把各探针【自己算出来的】结论收上来、按路径点名**。

③ ⚠⚠⚥⚠⚣ **§5.107 那句话本波被实测推翻了** —— 原文说「没人核对这些声明」，
   ⇒ ⚠ **实测：58/58 条路径都被某个探针认领、且在本机量得出**
   ⇒ ⇒ ⚠⚠ **真洞是两个**：
   ⚠⚠⚥ **① 没人定期去摸**（本文件要补的）
   ⚠⚠⚥ **② 有些路径「认领了，但本机读不到」**（⇒ **必须按路径点名**，不能只报一个总数）

⚠⚠⚥⚠⚣⚠▣ **退出码的形状（§5.84 的纪律：判定只进报告层）**：

* ⚠ **本机声明漂了（MISMATCH / 方案自相矛盾）⇒ 退出码 3** —— ⚠ **这是唯一默认判红的情形**。
* ⚠ **有「洞」（读不到 / 没人认领 / 探针没跑起来）⇒ 默认退出码 0，但必须被点名**
  ⇒ ⇒ ⚠⚠⚥ **「读不到」不是「没有腐」**（§5.60）⇒ ⇒ ⚠ **要判红得显式加 `--fail-on-hole`**（⇒ 退出码 4）。
* ⚠⚠ **CI 上跑它 ⇒ 本机没有声明 ⇒ 全部「别的机器」⇒ 不可判 ⇒ 退出码 0**
  ⇒ ⇒ ⚠⚠ **⇒ 它的价值在【真机】上，不在 CI 上** ⇒ ⇒ ⚖ **⇒ 机器级调度需要用户点头**
  ⇒ ⇒ ⚠ **⇒ 本文件在 CI 上的价值是「合同测试跑得通」**（见 `tests/test_declaration_drift_sweep.py`）。

⚠⚠⚥⚠⚣ **探针清单的来源是【实物】不是文档**：`scripts/*_probe.py` ⇒ ⇒ **不可能腐**
⇒ ⚖⚥ **⇒ 而且 `rehearse_card_migration.py` 不叫 `_probe.py` ⇒ 自动被排除**
⇒ ⇒ ⚖⚥ **⇒ 它「会执行被检查的代码」⇒ 绝不进本清单**（§5.37 的纪律）。

⚠⚠⚥⚠⚣ **本文件【不重新判定】** —— ⚠ **判定逻辑只有一份**（共享实现那份），
本文件只做两件**不涉及判定**的事：
  ① **归属**：这条声明路径归哪个探针认领（认领归属图 —— 共享实现里那张**自动发现**的表）
  ② **点名**：把各探针**自己算出来的**状态按路径摊开
⇒ ⇒ ⚠ **不许在这里写第二套 MATCH/MISMATCH 判据**（§5.79「一份事实分成两路」的病）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _provenance import machine_node, provenance  # noqa: E402
# ⚠⚠⚥⚠▣⚠▣ **§5.113：跑探针这一层也必须有界** ——
#   ⚠ **实测（2026-10-27 · MBP）**：`subprocess.run(timeout=)` 在 POSIX 上
#   ⚠ **超时后调 `process.wait()`（无限等）** ⇒ ⇒ ⚠ **探针卡在不可中断 I/O 里时，
#   ⚠ **巡检器自己跟着挂死**（⚠ **实测挂了 17 分钟**）⇒ ⇒ ✅ **⇒ 改用共享实现**
import _bounded_read as _br  # noqa: E402  —— §5.113 的唯一真源
# ⚠⚠⚥⚠▣ **§5.172：留存策略的唯一真源**（⚠ 不许在这里另写一份剪枝逻辑）
import _retention  # noqa: E402
from _declared_vs_measured import (  # noqa: E402  —— §5.84 的唯一真源
    dedupe_declarations,
    declared_metric_claim_map,
    default_plan_path,
    has_local_declaration_drift,
    parse_declared_claims,
    plan_declaration_zone,
    # ⚠⚠⚥⚠⚣ **§5.109：「不可判」这个声明取值**（⚠ **一份真源**）
    UNDECIDABLE_VALUE,
)

__all__ = ['probe_names', 'run_probe', 'sweep', 'declared_universe',
           'classify_paths', 'summarise', 'render', 'main',
           'write_collect', 'collect_snapshot_name', 'DEFAULT_COLLECT_DIR']

DEFAULT_TIMEOUT = 300
DEFAULT_DEADLINE = 1200

#: ⚠⚠⚥⚠▣⚠▣ **§5.172：采集产物的落点**（⚠ **仓外** ⇒ ⇒ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
#: ⚠ **为什么与观测产物分开放**（⚠ 两者都是读数、都是仓外、都是一族）——
#:   ⚠ **观测产物那一族**（⚠ `face-observations/`）＝ **每个【面】跑一遍**（⚠ 49 次调用）
#:   ⚠ **采集产物这一族**（⚠ `declaration-faces/`）＝ **每个【探针】跑一遍**（⚠ 13 次调用）
#:   ⚠ ⇒ ⇒ **两者的粒度不同 ⇒ ⇒ 混在一个目录里就分不清「哪一份是声明面」**
DEFAULT_COLLECT_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                                   'work-agent', 'declaration-faces')

#: ⚠ **留存份数**（⚠ 与读数包 / 观测产物同族 ⇒ ⇒ 14 份 ⇒ ⇒ 两周）
DEFAULT_KEEP = 14

# ⚠⚠⚥ **退出码**：0 = 本机无漂移 / 3 = 本机声明漂了 / 4 = 有洞（要 `--fail-on-hole`）/ 1 = 用法错
EXIT_OK = 0
EXIT_USAGE = 1
EXIT_LOCAL_DRIFT = 3
EXIT_HOLE = 4

# ⚠⚠⚥⚠⚣ **路径级状态** —— ⚠ **六个，不许合并**（§5.60：三态不许混，这里是六态）
#   ⚠ **MATCH / MISMATCH** —— 探针**自己算出来**的（⚠ **本文件不重算**）
#   ⚠ **UNREADABLE** —— ⚠⚠⚥ **认领了，但本机读不到**（⇒ **这才是 §5.107 说的真洞**）
#   ⚠ **UNCLAIMED** —— ⚠⚠⚥ **声明了，但没有任何探针认领**（⇒ 拼错了）
#   ⚠ **PROBE_UNRUN / NOT_REPORTED** —— ⚠ **认领它的探针没给出这一条的判定**
#   ⚠ **CONFLICT** —— ⚠⚠⚥ **方案里同一条声明写了两个不同的值**（自相矛盾）
ST_MATCH = 'MATCH'
ST_MISMATCH = 'MISMATCH'
ST_UNREADABLE = 'UNREADABLE'
ST_UNCLAIMED = 'UNCLAIMED'
ST_PROBE_UNRUN = 'PROBE_UNRUN'
ST_NOT_REPORTED = 'NOT_REPORTED'
ST_CLAIM_MISMATCH = 'CLAIM_MISMATCH'
ST_CONFLICT = 'CONFLICT'

# ⚠⚠⚥ **「最坏优先」的次序** —— ⚠ **红在前，洞在中，绿在后**
#   ⚠ **MISMATCH 必须压过一切**（它是「方案里的现在已经不是现在了」）
#   ⚠ **洞（UNREADABLE 等）压过 MATCH**（⚠ **读不到 ≠ 一致** —— §5.60）
_STATE_RANK = {
    ST_MISMATCH: 0,
    ST_CONFLICT: 1,
    ST_UNREADABLE: 2,
    ST_CLAIM_MISMATCH: 3,
    ST_UNCLAIMED: 4,
    ST_PROBE_UNRUN: 5,
    ST_NOT_REPORTED: 6,
    ST_MATCH: 9,
}
# ⚠⚠⚥ **算「洞」的状态**（⚠ **CONFLICT 不算洞 —— 它是漂移，不是洞**）
HOLE_STATES = (ST_UNREADABLE, ST_UNCLAIMED, ST_PROBE_UNRUN,
               ST_NOT_REPORTED, ST_CLAIM_MISMATCH)
# ⚠⚠⚥ **算「漂移」的状态**（⚠ **与退出码 3 一一对应**）
DRIFT_STATES = (ST_MISMATCH, ST_CONFLICT)


def probe_names(scripts_dir):
    """**本仓的只读探针清单** —— 从**实物**推导（`scripts/*_probe.py`）。

    ⚠⚠⚥ **为什么不用文档里的清单**（§5.108）：
    文档登记会腐 ⇒ ⇒ **实物不会** ⇒ ⇒ **⇒ 清单恒等于「仓里真实存在的探针」**。
    ⚠⚠ **而 `*_probe.py` 这个后缀本身就是一道闸** ——
    ⚠ **「会执行被检查的代码」的 `rehearse_card_migration.py` 不叫 `_probe.py` ⇒ 自动排除**。
    """
    out = []
    if not os.path.isdir(scripts_dir):
        return out
    for fn in sorted(os.listdir(scripts_dir)):
        if fn.endswith('_probe.py'):
            # ⚠⚠⚥ **探针名 = 文件名去掉 `.py`**（⇒ `agent_cell_probe`）
            #   ⚠ **它必须与「认领归属图」里的键同名**（那也是文件名）
            #   ⚠ **而且拼回路径时不用再补后缀** —— ⚠ **补两次就拼出
            #   `agent_cell.py` 这种不存在的文件 ⇒ 13 个探针全「没跑起来」**
            out.append(fn[:-len('.py')])
    return out


def run_probe(name, scripts_dir, timeout=DEFAULT_TIMEOUT, python=None,
              keep_payload=False):
    """跑一个探针的 `--json`，取它**自己算出来的**声明面。

    ⚠⚠⚥ **只取它自己的结论，不自己重算**（§4.9：没有读数总线）
    ⇒ ⇒ **判定逻辑仍然只有一份**（共享实现那份）。

    ⚠⚠⚥⚠▣⚠▣ **§5.113：这一层也必须有界** ——
    ⚠ **实测（2026-10-27 · MBP）**：⚠ `curation_candidates_probe` 卡在
    ⚠ `~/Documents` 的 readdir 上 ⇒ ⇒ ⚠ **`subprocess.run(timeout=)` 杀不掉它**
    ⇒ ⇒ ⚠ **POSIX 上 `subprocess.run` 超时后调 `process.wait()`（无限等）**
    ⇒ ⇒ ⚠⚠⚥ **⇒ 巡检器自己跟着挂死**（⚠ **实测挂了 17 分钟没返回**）
    ⇒ ⇒ ✅ **⇒ 改用共享实现 `scripts/_bounded_read.py`**（⚠ **杀完就走，放弃回收**）
    ⇒ ⇒ ⚠ **⇒ 「探针有界」还不够，**「读探针的那一层」也得有界**

    ⚠⚠⚥⚠▣⚠▣ **§5.115：探针跑过了 ⇒ 它的报告就是真相** ——
      ⚠ **探针是【先打印报告、再按门禁退出】的**
      ⇒ ⇒ ⚠ **退出码非 0 ≠ 「它没跑起来」**
      ⇒ ⇒ ✅ **⇒ 报告解析得出来 ⇒ 报告算数；退出码只当【门禁标志】记下来**

    :returns: ``{'probe', 'status', 'verdict', 'drift', 'detail', 'error',
      'checks', 'other_machine', 'not_mine', 'exit_code', 'undecidable'}``
      ⚠ `status` ∈ ``ok`` / ``undecidable``（**探针跑不起来 = 不可判，不是「没事」**）
      ⚠ `undecidable` —— ⚠ **它跑了，但退出码说「这一层不可判」**
      ⚠⚠⚥ **⚠ 这两个不许混**：⚠ **「没跑起来」是【探针的错】**
      ⚠ **「跑了但说不可判」是【机器的错】** ⇒ ⇒ **责任方不一样**（§5.109）
    """
    script = os.path.join(scripts_dir, name + '.py')
    res = {'probe': name, 'status': 'undecidable', 'verdict': None,
           'drift': False, 'detail': '', 'error': '', 'checks': [],
           'other_machine': [], 'not_mine': [], 'exit_code': None,
           'undecidable': False}
    if not os.path.exists(script):
        res['error'] = 'script_missing'
        return res
    exe = python or sys.executable
    run = _br.run_bounded([exe, script, '--json'], timeout=timeout)
    if run['status'] == _br.STATUS_TIMEOUT:
        # ⚠⚠⚥ **探针卡死了 ⇒ 报「不可判」，不许把整轮拖死**
        #   ⚠ **⚠ 这里不许 `wait()` 那个子进程**（⚠ **它可能收不回来**）
        res['error'] = 'timeout'
        return res
    # ⚠⚠⚥⚠▣⚠▣ **⚠ 判「它跑过了吗」看 `ran`，不看 `status`**（§5.115）——
    #   ⚠ **`status = FAILED` 有两种**：⚠ **「压根没起来」** 与 ⚠ **「跑完了、退出码非 0」**
    #   ⇒ ⇒ ⚠ **旧代码把两种混为一谈 ⇒ ⇒ 报告从来没被看到**
    if not run.get('ran'):
        res['error'] = 'oserror:%s' % (run.get('stderr') or run['status'])
        return res
    proc_stdout = run['stdout']
    proc_code = run['returncode']
    # ⚠⚠⚥⚠▣⚠▣ **§5.115：先解析报告** ——
    #   ⚠ **旧行为：`proc_code != 0` ⇒ ⇒ 整份报告被丢掉**
    #   ⇒ ⇒ ⚠ **那些它【明明读到了】的声明也跟着变成「洞」**
    #   ⇒ ⇒ ⚠ **⇒ 而这恰好发生在【挂载又挂了】的时候**
    try:
        data = json.loads(proc_stdout)
    except (ValueError, TypeError):
        # ⚠ **真的没有报告** ⇒ ⇒ 那是「没跑起来」（⚠ 崩了 / 挂了）
        res['error'] = ('exit_%s_not_json' % proc_code) if proc_code else 'not_json'
        return res
    res['exit_code'] = proc_code
    res['status'] = 'ok'
    # ⚠⚠⚥ **「它说它不可判」要单独记**（⚠ **不许混进「跑起来了」**）
    #   ⚠ **退出码非 0** ⇒ ⇒ **它触发了某个门禁 / 报了自己的不可判**
    #   ⇒ ⇒ ⚠ **但它的报告仍然算数** ⇒ ⇒ ⚠ **读得到的那几条照常核**
    if proc_code != 0:
        res['undecidable'] = True
        res['error'] = 'exit_%s' % proc_code
    dm = data.get('declared_vs_measured') or {}
    res['verdict'] = dm.get('verdict')
    res['detail'] = dm.get('detail') or ''
    res['checks'] = dm.get('checks') or []
    res['other_machine'] = dm.get('other_machine') or []
    res['not_mine'] = dm.get('not_mine') or []
    # ⚠⚠⚥ **「本机漂了吗」用共享实现那份判据**（§5.84：判定只有一份）
    res['drift'] = has_local_declaration_drift(dm)
    # ⚠⚠⚥⚠▣⚠▣ **§5.172：把【原始载荷】留下来** ⇒ ⇒ **它就是那份采集产物**
    #   ⚠ **为什么要留**：⚠ 上面那些字段是【重塑过的结论】⇒ ⇒ **而「声明面」本身
    #     （⚠ `declared_vs_measured.checks` 的原文）被丢掉了** ⇒ ⇒ **⇒ 于是那份采集
    #     产物没法造** ⇒ ⇒ **⇒ 于是 §5.154 那条「红的归因」永远采不到声明面**
    #   ⚠ **⚠ 只在要落盘时才留**（⚠ 默认不留 ⇒ ⇒ **报告还是那份【结论报告】**）
    if keep_payload:
        res['payload'] = data
        # ⚠⚠⚥ **⚠ 把【真的那条 argv】记下来**（⚠ 不许事后重拼）
        #   ⇒ ⇒ **⇒ 采集产物里那份 `argv` 就是它【真的】被调用成什么样**
        res['argv'] = [exe, script, '--json']
    return res


def sweep(scripts_dir=None, names=None, timeout=DEFAULT_TIMEOUT, runner=None,
          deadline=None, keep_payload=False):
    """跑一遍探针的声明面 ⇒ **收上来**。

    ⚠⚖⚥ **runner 可注入** ⇒ ⇒ **合同测试不必真跑探针**（hermetic）。
    ⚠⚖⚥ **deadline 是总预算**（秒）⇒ ⇒ **探针一个挂住不许把整轮拖死**
    ⇒ ⇒ ⚠ **超预算的探针不跑 ⇒ 它们的路径算「洞」**（PROBE_UNRUN）⇒ **必须被点名**。
    """
    if scripts_dir is None:
        scripts_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts')
    if names is None:
        names = probe_names(scripts_dir)
    run = runner or (lambda n: run_probe(n, scripts_dir, timeout=timeout,
                                          keep_payload=keep_payload))
    started = time.monotonic()
    results = []
    for n in names:
        if deadline is not None and (time.monotonic() - started) > deadline:
            results.append({'probe': n, 'status': 'undecidable',
                            'verdict': None, 'drift': False, 'detail': '',
                            'error': 'deadline_exceeded', 'checks': [],
                            'other_machine': [], 'not_mine': []})
            continue
        try:
            results.append(run(n))
        except Exception as exc:  # ⚠ 探针自己崩了 ⇒ 不可判，不是「没事」
            results.append({'probe': n, 'status': 'undecidable',
                            'verdict': None, 'drift': False, 'detail': '',
                            'error': 'exception:%s' % type(exc).__name__,
                            'checks': [], 'other_machine': [], 'not_mine': []})
    return results


def collect_snapshot_name(stamp=None):
    """⚠⚠⚥⚠▣ **§5.172：采集快照那个目录的名字**（⚠ `faces-<stamp>`）。

    ⚠ **与观测产物同族口径**（⚠ `opt_in_faces.observation_stamp`）⇒ ⇒ **时刻戳字典序可排**
      ⇒ ⇒ **⇒ 「最新那一份」可以靠名字排出来**
    """
    if not stamp:
        prov = provenance() or {}
        stamp = str(prov.get('measured_from') or 'unknown')
    return 'faces-%s' % str(stamp).replace(':', '').replace('-', '')


def write_collect(results, out_dir=DEFAULT_COLLECT_DIR, keep=DEFAULT_KEEP,
                  stamp=None):
    """⚠⚠⚥⚠▣⚠▣ **§5.172：把这一轮探针的【声明面】落成一份采集产物**。

    ⚠⚠⚥⚠▣ **⚠ 形状必须与【消费者】对齐 —— 这一条是本波的关键** ——
      ⚠ **文件名**：`<探针名>.py.json`（⚠ 消费者按 `探针名 + '.py'` 找）
      ⚠ **内容**：`{'argv': [...], 'returncode': N, 'payload': <探针自己的 JSON>}`
      ⚠ **payload 里必须有** `declared_vs_measured.checks`（⚠ 那是归因的唯一依据）
    ⇒ ⇒ **⇒ 这正是 `red_attribution_audit._collect_payloads` 期待的那份东西**
    ⇒ ⇒ **⇒ 于是 §5.154 那条合同测试的夹具【第一次真的像生产里的东西】**
    ⇒ ⇒ **⇒ 而在此之前 ⇒ ⇒ 它验的是一个【谁都不产出】的形状（⚠ 假绿）**

    ⚠⚠⚥⚠▣ **⚠ 按次分目录**（⚠ `faces-<stamp>/`）——
      ⚠ **为什么不能平铺**：⚠ 「今天没采到某个探针」⇒ ⇒ **必须是【今天那份里就没有它】**
      ⇒ ⇒ **⇒ 若平铺 ⇒ ⇒ 昨天那个文件还在那儿 ⇒ ⇒ 归因会拿它当今天的** ⇒ ⇒ **假绿**
    ⇒ ⇒ **⇒ 「每次一份、各自一份目录」不是洁癖 ⇒ ⇒ 是防【陈旧文件冒充今天】**

    ⚠ **留存**引 `_retention` 那份唯一真源（⚠ 剪的是【目录】那一族）
    ⚠ **落点在仓外**（⚠ 那是一份读数、不是声明 ⇒ ⇒ 声明才进仓）

    ⚠ 返回 `{'path', 'name', 'probes', 'written', 'skipped', 'retention', 'reason'}`；
      ⚠ **写不了 ⇒ ⇒ 返回原因、不许假装写了**
    """
    if _retention is None:
        return {'path': None, 'name': None, 'probes': [], 'written': [],
                'skipped': [], 'retention': None, 'reason': 'NO_SHARED_IMPL'}
    base = os.path.expanduser(out_dir)
    try:
        os.makedirs(base, exist_ok=True)
    except OSError as exc:
        return {'path': None, 'name': None, 'probes': [], 'written': [],
                'skipped': [], 'retention': None,
                'reason': 'OUT_DIR_UNWRITABLE: %s' % exc}
    name = collect_snapshot_name(stamp)
    target = os.path.join(base, name)
    try:
        os.makedirs(target, exist_ok=True)
    except OSError as exc:
        return {'path': None, 'name': name, 'probes': [], 'written': [],
                'skipped': [], 'retention': None,
                'reason': 'SNAPSHOT_DIR_UNWRITABLE: %s' % exc}
    written = []
    skipped = []
    probes = []
    for res in results or []:
        probe = str(res.get('probe') or '')
        payload = res.get('payload')
        if not probe or not isinstance(payload, dict):
            skipped.append({'probe': probe,
                            'reason': res.get('error') or 'no_payload'})
            continue
        probes.append(probe)
        filename = '%s.py.json' % probe
        body = {'argv': list(res.get('argv') or []),
                'returncode': res.get('exit_code'),
                'payload': payload}
        try:
            with open(os.path.join(target, filename), 'w', encoding='utf-8') as fh:
                json.dump(body, fh, ensure_ascii=False)
            written.append(filename)
        except OSError as exc:
            skipped.append({'probe': probe, 'reason': 'WRITE_FAILED: %s' % exc})
    pruned = _retention.prune_family_dirs(base, 'faces-*', keep, incoming_name=name)
    return {'path': target, 'name': name, 'probes': sorted(probes),
            'written': sorted(written), 'skipped': skipped,
            'retention': _retention.retention_receipt(pruned, keep),
            'reason': 'OK'}


def declared_universe(plan_path, node):
    """读方案文档的「当前口径区」⇒ **本机声明 / 别台声明 / 冲突**（§5.82 的唯一解析源）。

    ⚠⚠⚥ **解析走共享实现**（§5.84）⇒ ⇒ **不许在这里再写一份正则**
    ⇒ ⇒ **也不可能与探针侧分叉**。

    :returns: ``{'mine': {路径: [值, …]}, 'other': {路径: {机器: 值}},
      'duplicates': [...], 'conflicts': [...], 'zones': [...], 'error': ''}``
    """
    out = {'mine': {}, 'other': {}, 'duplicates': [], 'conflicts': [],
           'zones': [], 'error': ''}
    try:
        with open(plan_path, 'r', encoding='utf-8') as fh:
            text = fh.read()
    except Exception as exc:
        out['error'] = type(exc).__name__
        return out
    zone_text, zones = plan_declaration_zone(text)
    out['zones'] = zones
    if not zones:
        out['error'] = 'no_declaration_zone'
        return out
    decls = parse_declared_claims(zone_text)
    unique, duplicates, conflicts = dedupe_declarations(decls)
    out['duplicates'] = duplicates
    out['conflicts'] = conflicts
    for d in unique:
        if d.get('machine') == node:
            out['mine'].setdefault(d['path'], []).append(d.get('value'))
        else:
            out['other'].setdefault(d['path'], {})[d.get('machine')] = d.get('value')
    return out


def _worst(candidates):
    """从若干条「同路径的判定」里取**最坏的一条**（⚠ **次序由 `_STATE_RANK` 定**）。

    ⚠⚠⚥ **「取最好的一条」是 launchd 那波的老规矩**（§5.104：逐条取最好）
    ⇒ ⇒ **这里反过来取最坏** —— ⚠ **因为巡检是【找洞】的，不是【找绿灯】的**
    ⇒ ⇒ ⚠ **一条路径上只要有一个人说「读不到」，它就不许被报成「对上了」**。
    """
    if not candidates:
        return (None, None, None, '')
    return min(candidates, key=lambda c: _STATE_RANK.get(c[0], 99))


def classify_paths(universe, results, claim_map, node):
    """把各探针的结论**摊到路径粒度** ⇒ **一行一个声明路径**（§5.108 的核心）。

    ⚠⚠⚥ **它不做判定** —— ⚠ **MATCH/MISMATCH 是探针自己算的**
    ⇒ ⇒ **本函数只做「归属 ＋ 点名」两件事**。

    :param universe: `declared_universe()` 的结果
    :param results: `sweep()` 的结果（每个探针自己算出来的 `checks`）
    :param claim_map: **认领归属图**（路径 → 认领它的探针；共享实现里那张**自动发现**的表）
    :param node: 本机机器区分位
    :returns: ``[{'path', 'state', 'declared', 'measured', 'probe', 'owners',
      'reason', 'machine'}, …]``
    """
    by_probe = {}
    for r in results or []:
        by_probe[r.get('probe')] = r
    conflict_paths = set()
    for c in (universe or {}).get('conflicts') or []:
        if c.get('machine') == node:
            conflict_paths.add(c.get('path'))
    rows = []
    mine = ((universe or {}).get('mine') or {})
    for path in sorted(mine):
        values = mine[path]
        owners = []
        for o in (claim_map or {}).get(path) or []:
            owners.append(o[:-3] if o.endswith('.py') else o)
        row = {'path': path, 'state': None, 'declared': values[0],
               'declared_values': list(values), 'measured': None,
               'probe': None, 'owners': owners, 'machine': node, 'reason': ''}
        if path in conflict_paths:
            row['state'] = ST_CONFLICT
            row['reason'] = '⚠ **方案里同一条声明写了两个不同的值** ⇒ ⇒ **自相矛盾**'
            rows.append(row)
            continue
        if not owners:
            row['state'] = ST_UNCLAIMED
            row['reason'] = ('⚠ **没有任何探针认领这条声明** ⇒ ⇒ **没人会去核它**'
                             '（⚠ **「谁都不认」由方案自审那一侧判红**）')
            rows.append(row)
            continue
        candidates = []
        for owner in owners:
            res = by_probe.get(owner)
            if not res or res.get('status') != 'ok':
                candidates.append((ST_PROBE_UNRUN, owner, None,
                                   '⚠ **认领它的探针没跑起来** ⇒ ⇒ **这一条不可判**'
                                   '（不是「一致」）'))
                continue
            found = None
            for c in (res.get('checks') or []):
                if c.get('path') == path:
                    found = c
                    break
            if found is None:
                candidates.append((ST_NOT_REPORTED, owner, None,
                                   '⚠ **认领它的探针没给出这一条的判定** ⇒ ⇒ **不可判**'))
            elif found.get('state') == 'UNKNOWN_METRIC':
                candidates.append((ST_CLAIM_MISMATCH, owner, None,
                                   '⚠ **认领归属图说它认领，探针自己说不认** ⇒ ⇒ **口径分叉**'))
            else:
                candidates.append((found.get('state'), owner,
                                   found.get('measured'), ''))
        state, owner, measured, reason = _worst(candidates)
        row['state'] = state
        row['probe'] = owner
        row['measured'] = measured
        row['reason'] = reason
        rows.append(row)
    return rows


def undecidable_verdicts(rows, universe=None):
    """**本机此刻不可核的路径 ⇒ 它的声明必须写「不可判」**（§5.109）。

    ⚠⚠⚥⚠⚣ **这是本文件承载的那条【跨探针判据】** ——
    ⚠ **「本机此刻核不了哪些声明」这件事【只有跨探针才看得出来】**
    ⇒ ⇒ ⚠ **一个探针只知道自己那几条** ⇒ ⇒ ⚠ **没有聚合角色 ⇒ 这条判据没人能承载**
    ⇒ ⇒ ⚠⚥ **而它把「文档的错」与「机器的错」分开了**：

    ==========================  ======================  =====================
    声明写的      实物读得到吗    判定                   该谁负责
    ==========================  ======================  =====================
    一个数        读不到         ⚠ **文档没承认这个洞**    **文档**（⇒ 判红 ⇒ exit 3）
    「不可判」     读不到         ✅ **文档承认了**         **机器**（⇒ 洞 ⇒ exit 4）
    「不可判」     读到了         ⚠ **「不可判」过期了**     **文档**（⇒ 判红 ⇒ exit 3）
    ==========================  ======================  =====================

    ⇒ ⇒ ⚠⚥ **「不可判」会【自动过期】** —— ⚠ **机器修好 ⇒ 判红 ⇒ 有人去刷回真值**
    ⇒ ⇒ ✅ **这是散文里的「不可判」给不了的东西**（⚠ **散文不会自己过期**）

    ⚠⚠ **为什么这条判据【必须】住在一个跨探针的角色里**（§4.9 的边界）：
    ⚠ **它要说「本机此刻核不了」⇒ ⇒ 那要看完【所有】探针的读数**
    ⇒ ⇒ ⚠ **而 §4.9 明令「谁都不读别的探针的输出」**
    ⇒ ⇒ ⚠⚥ **⇒ 这不是「造一个读数总线」** —— ⚠ **它是【在下游】把结论收上来**
    ⇒ ⇒ ⚠ **探针之间仍然零依赖**（⚠ **每个探针仍在独立子进程里各自出数**）
    ⇒ ⇒ ⚠ **而它的输出【不回喂任何探针】** ⇒ ⇒ ✅ **不是总线**

    :returns: ``{'unacknowledged', 'acknowledged', 'count_unacknowledged'}``
    """
    rows = rows or []
    declared_values = {}
    for path, vals in (((universe or {}).get('mine') or {})).items():
        declared_values[path] = vals[0] if vals else None
    unacknowledged = []
    acknowledged = []
    for r in rows:
        if r.get('state') not in HOLE_STATES:
            continue
        value = declared_values.get(r.get('path'))
        if value == UNDECIDABLE_VALUE:
            acknowledged.append({'path': r.get('path'), 'state': r.get('state'),
                                 'probe': r.get('probe')})
        else:
            unacknowledged.append({'path': r.get('path'), 'state': r.get('state'),
                                    'declared': value, 'probe': r.get('probe')})
    return {'unacknowledged': unacknowledged, 'acknowledged': acknowledged,
            'count_unacknowledged': len(unacknowledged),
            'count_acknowledged': len(acknowledged)}


def summarise(rows, universe=None, results=None, node=None):
    """把路径级结论收成一张表的**计数**。

    ⚠⚠⚥ **「漂移」与「洞」必须分开报**（§5.60）：
      * ``drift_count`` —— ⚠ **本机声明腐了** ⇒ ⇒ **判红**（退出码 3）
      * ``hole_count`` —— ⚠ **量不出 / 没人认领** ⇒ ⚠⚠⚥ **不是「一致」** ⇒ ⇒ **必须被点名**
      * ``match_count`` —— ✅ **真的对上了**
    """
    node = node or machine_node()
    counts = {}
    for r in rows or []:
        st = r.get('state')
        counts[st] = counts.get(st, 0) + 1
    drift = sum(counts.get(s, 0) for s in DRIFT_STATES)
    holes = sum(counts.get(s, 0) for s in HOLE_STATES)
    match = counts.get(ST_MATCH, 0)
    results = results or []
    other = ((universe or {}).get('other') or {})
    undec = undecidable_verdicts(rows, universe)
    return {
        'machine_node': node,
        # ⚠⚠⚥⚠⚣ **§5.109：文档有没有承认本机这些洞**
        'unacknowledged_count': undec['count_unacknowledged'],
        'acknowledged_count': undec['count_acknowledged'],
        'unacknowledged': undec['unacknowledged'],
        'acknowledged': undec['acknowledged'],
        'paths_total': len(rows or []),
        'drift_count': drift,
        'hole_count': holes,
        'match_count': match,
        'counts': counts,
        'other_machine_paths': len(other),
        'other_machine_declarations': sum(len(v) for v in other.values()),
        'probes_total': len(results),
        'probes_ran': sum(1 for r in results if r.get('status') == 'ok'),
        'probes_failed': sum(1 for r in results if r.get('status') != 'ok'),
        # ⚠⚠⚥⚠▣ **§5.115：单独数「跑了但说不可判」** ——
        #   ⚠ **它不是「没跑起来」**（⚠ 那是探针的错）
        #   ⚠ **它是【机器的错】**（⚠ 那一层读不到）⇒ ⇒ **责任方不一样**（§5.109）
        'probes_undecidable': sum(1 for r in results
                                   if r.get('status') == 'ok'
                                   and r.get('undecidable')),
        # ⚠⚠⚥⚠▣ **§5.115：点名用**（⚠ **哪几个探针说自己不可判**）
        'undecidable_probes': [
            {'probe': r.get('probe'), 'exit_code': r.get('exit_code')}
            for r in results if r.get('status') == 'ok' and r.get('undecidable')],
        'duplicate_declarations': len((universe or {}).get('duplicates') or []),
        'self_conflicts': len((universe or {}).get('conflicts') or []),
        'declaration_zones': (universe or {}).get('zones') or [],
        'declaration_error': (universe or {}).get('error') or '',
    }


def render(summary, rows=None):
    """人读摘要 —— ⚠ **不可判必须被点名**（不许藏在角落）。"""
    lines = ['=' * 78, '本机声明巡检（§5.108）', '=' * 78,
             '本机：%s' % summary.get('machine_node'),
             '探针：跑起来 %d / %d' % (summary.get('probes_ran', 0),
                                     summary.get('probes_total', 0)),
             '声明路径（本机）：%d 条 · 一致 %d · **漂了 %d** · **洞 %d**'
             % (summary.get('paths_total', 0), summary.get('match_count', 0),
                summary.get('drift_count', 0), summary.get('hole_count', 0)),
             '别台声明：%d 条路径（本机不可判 —— ⚠ **不是缺陷**）'
             % summary.get('other_machine_paths', 0)]
    if summary.get('declaration_error'):
        lines.append('⚠⚠⚥ **方案文档读不到 / 没有「当前口径区」** ⇒ ⇒ **不可判**'
                     '（%s）' % summary.get('declaration_error'))
    for r in rows or []:
        if r.get('state') in DRIFT_STATES:
            lines.append('--- ⚠⚠⚥ 本机声明漂了 ---')
            break
    for r in rows or []:
        if r.get('state') in DRIFT_STATES:
            lines.append('  ⚠ %s：声明 %s ⇒ 实测 %s%s'
                         % (r.get('path'), r.get('declared'), r.get('measured'),
                            ('（%s）' % r['reason']) if r.get('reason') else ''))
    # ⚠⚠⚥⚠⚣ **§5.109：洞只有【这一段】点名**（⚠ **不许另起一段点名**）
    #   ⚠⚠⚥ **为什么**（⚠ **#59 波当场实测踩到**）：
    #   ⚠ **两处点名 ⇒ ⇒ 尺子只钉住其中一处 ⇒ ⇒ 杀了一处还有一处 ⇒ ⇒ 漏网**
    #   ⇒ ⇒ ⚠ **实测：`S5108_11`（render 藏起洞）从 16/16 掉到 15/16**
    #   ⇒ ⇒ ✅ **⇒ 路径 ＋ 原因 ＋ 认领 ＋ 责任方，全部在这一段里**
    #   ⇒ ⇒ 📌 **推广规则第二百七十版：一条判据不许散成两处**
    holes = [r for r in (rows or []) if r.get('state') in HOLE_STATES]
    if holes:
        lines.append('--- ⚠ 洞（**不是「没事」**）---')
        # ⚠⚠⚥⚠⚣ **§5.109：责任方（文档的错 / 机器的错）逐路径标注**
        unack_paths = set(u.get('path') for u in (summary.get('unacknowledged') or []))
        ack_paths = set(u.get('path') for u in (summary.get('acknowledged') or []))
        for r in holes:
            path = r.get('path')
            if path in unack_paths:
                duty = '⚠⚠⚥ **文档没承认这个洞** ⇒ ⇒ **文档在断言一个核不了的数**'
            elif path in ack_paths:
                duty = '✅ **文档已承认（声明写着「不可判」）** ⇒ ⇒ **该修的是机器**'
            else:
                duty = '⚠ **责任方未分类**（⚠ **不该发生**）'
            lines.append('  ⚠ %s：%s%s ⇒ %s'
                         % (path,
                            r.get('reason') or '读不到',
                            ('（认领：%s）' % '、'.join(r.get('owners') or []))
                            if r.get('owners') else '',
                            duty))
        lines.append('  ⚠⚠⚥ **责任方分列（§5.109）**：'
                     '文档没承认 **%d** 条（⇒ **文档的错**）· '
                     '文档已承认 **%d** 条（⇒ **机器的错**）'
                     % (len(summary.get('unacknowledged') or []),
                        len(summary.get('acknowledged') or [])))
    # ⚠⚠⚥⚠▣⚠▣ **§5.115：「跑了但说不可判」必须被单独点名** ——
    #   ⚠ **混进「探针没跑起来」⇒ ⇒ 责任方就错了**
    #   ⚠ **读者会以为「探针坏了」⇒ ⇒ 于是去查探针（⇒ 而真因是机器）**
    for p in summary.get('undecidable_probes') or []:
        lines.append('  ⚠ **%s：探针跑起来了，但退出码 %s ⇒ 它说「这一层不可判」**'
                     '（⚠ **不是「探针坏了」** ⇒ ⇒ **责任方是机器**）'
                     % (p.get('probe'), p.get('exit_code')))
    if summary.get('probes_failed'):
        lines.append('--- ⚠ 探针没跑起来 %d 个 ---'
                     % summary.get('probes_failed', 0))
    if not summary.get('drift_count') and not summary.get('hole_count'):
        lines.append('✅ 本机声明与读数逐条对得上。')
    return '\n'.join(lines)


def main(argv=None, runner=None, plan_path=None, claim_map=None, node=None):
    ap = argparse.ArgumentParser(description='本机声明巡检（只读）')
    ap.add_argument('--json', action='store_true', help='机读输出')
    ap.add_argument('--probe', action='append', dest='probes',
                    help='只巡检指定的探针（可重复）')
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT,
                    help='每个探针的超时秒数（默认 %d）' % DEFAULT_TIMEOUT)
    ap.add_argument('--deadline', type=int, default=DEFAULT_DEADLINE,
                    help='整轮的总预算秒数（默认 %d）' % DEFAULT_DEADLINE)
    ap.add_argument('--fail-on-hole', action='store_true',
                    help='有「洞」（读不到/没人认领/探针没跑起来）时退出码 4')
    ap.add_argument('--list', action='store_true', help='只列出会跑哪些探针')
    # ⚠⚠⚥⚠▣⚠▣ **§5.172：把这一轮的【声明面】落成一份采集产物**
    ap.add_argument('--collect-dir', default=None,
                    help='⚠ §5.172：采集产物的落盘目录（⚠ 仓外）'
                         '（⚠ 不给 ⇒ ⇒ 不落盘 ⇒ ⇒ 「声明面」这个输入就不存在）')
    ap.add_argument('--keep', type=int, default=DEFAULT_KEEP,
                    help='⚠ 采集产物留存份数（⚠ 默认 %d）' % DEFAULT_KEEP)
    ap.add_argument('--no-write', action='store_true',
                    help='⚠ 显式不许落盘（⚠ 形状判据认它 ⇒ ⇒ 合同测试不许写真机）')
    args = ap.parse_args(argv)

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    scripts_dir = os.path.join(root, 'scripts')
    names = args.probes or probe_names(scripts_dir)
    if args.list:
        print('\n'.join(names))
        return EXIT_OK

    node = node or machine_node()
    if claim_map is None:
        claim_map, claim_errors, claimers = declared_metric_claim_map(root)
    else:
        claim_errors, claimers = [], 0
    if plan_path is None:
        plan_path = default_plan_path()
    universe = declared_universe(plan_path, node)

    want_collect = bool(args.collect_dir) and not args.no_write
    results = sweep(scripts_dir=scripts_dir, names=names, timeout=args.timeout,
                    runner=runner, deadline=args.deadline,
                    keep_payload=want_collect)
    rows = classify_paths(universe, results, claim_map, node)
    summary = summarise(rows, universe=universe, results=results, node=node)
    summary['provenance'] = provenance()
    summary['claim_errors'] = claim_errors
    summary['claimers'] = claimers
    # ⚠⚠⚥⚠▣⚠▣ **§5.172：落采集产物**（⚠ 落不了 ⇒ ⇒ **把原因写出来** ⇒ ⇒ 不许假装写了）
    written = None
    if args.no_write:
        written = {'path': None, 'name': None, 'probes': [], 'written': [],
                   'skipped': [], 'retention': None,
                   'reason': '⚠ 显式不许写（`--no-write`）'}
    elif args.collect_dir:
        written = write_collect(results, args.collect_dir, args.keep)
        summary['collect_artifact'] = written
    if written is not None:
        # ⚠⚠⚥⚠▣ **⚠ 这一行走 stderr**（⚠ 不许混进 stdout ⇒ ⇒ `--json` 那份必须是纯 JSON）
        print('⚠ 采集产物：%s（%s）'
              % (written.get('name') or '（没写）', written.get('reason')),
              file=sys.stderr)
    if args.json:
        # ⚠⚠⚥⚠▣⚠▣ **§5.172：报告里不塞【原始载荷】** ——
        #   ⚠ **为什么**：⚠ 载荷是【证据】、结论才是【报告】⇒ ⇒ **两者不是一件事**
        #   ⇒ ⇒ **⇒ 载荷落在采集产物里**（⚠ 路径写在这份报告的 `collect_artifact` 里）
        #   ⇒ ⇒ **⇒ 而这份报告是【给人看的】⇒ ⇒ 几百 KB 的载荷会把它淹掉**
        printable = []
        for row in results:
            item = dict((k, v) for k, v in row.items() if k != 'payload')
            if 'payload' in row:
                item['payload_note'] = '⚠ 原始载荷没进这份报告（⚠ 它在采集产物里）'
            printable.append(item)
        print(json.dumps({'summary': summary, 'paths': rows, 'results': printable},
                         ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(summary, rows))
    if summary['drift_count'] or summary.get('unacknowledged_count'):
        parts = []
        if summary['drift_count']:
            parts.append('%d 处漂了（声明与实测不一致）' % summary['drift_count'])
        if summary.get('unacknowledged_count'):
            # ⚠⚠⚥ **判红必须看得见【是哪些路径】**（推广规则第二百一十四版）
            parts.append('%d 处文档没承认这个洞（声明在断言一个本机此刻核不了的数）：%s'
                         % (summary['unacknowledged_count'],
                            '、'.join(u.get('path') or ''
                                     for u in (summary.get('unacknowledged') or [])[:5])))
        print('本机声明有问题 —— %s' % '；'.join(parts), file=sys.stderr)
        return EXIT_LOCAL_DRIFT
    if args.fail_on_hole and summary['hole_count']:
        print('本机声明有 %d 处「洞」（读不到 / 没人认领 / 探针没跑起来）'
              % summary['hole_count'], file=sys.stderr)
        return EXIT_HOLE
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())

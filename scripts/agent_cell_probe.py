#!/usr/bin/env python3
"""Agent Cell / W1 验收线只读探针：把「读数是 0」拆成「真的是 0」与「读不到」。

对应全局方案 v2 的 W1 前置（W0-5 的一半：只读复核，不刷产物）。

W1 的验收线写着 `persistent_roles.total ≥ 1`、`agent_cells.active ≥ 1`，
但方案记录的「现在」值是 0。2026-10-22 实测发现这个 0 **不是「系统里没有」**，
而是三件事叠在一起：

  1. **读数产物停更** —— `runtime/dashboard/agent-brief.json` 的 `generated_at`
     是 2026-09-21，已经一个月。方案 v2 写「现在 = 0」时读的就是这份旧产物。
  2. **采集器 fail-closed 拒绝刷新** —— `panorama-collect.py` 要求
     `HEAD == refs/remotes/origin/main` 且工作区干净，否则抛
     `projection_code_root_not_current_main`。当前 `~/Workspace` 两者都不满足，
     所以它**故意不产出无法归因的数据**（这是对的，不是 bug）。
  3. **verifier 从未在真实状态目录跑过** —— 采集器的读数源就是 verifier 的产物
     （`~/Workspace/.omo/state/agent-cell/cell_states.json` 与
     `.../semantic/roles.jsonl`），而两个 verifier 的**默认输出路径与采集器的读取
     路径完全一致**。路径没问题，问题是从来没人跑过它们，产物因此不存在。

而机制本身是好的：两个 verifier（`bin/ssot/agent-cell-*.py`）都存在，
在临时目录里能跑通完整生命周期并产出 `roles.jsonl` / receipt / cell state。

**这个探针只回答三个问题**：
  ① W1 验收线要用的那几条读数，现在是「真的 0」还是「读不到」，读数本身新鲜不新鲜；
  ② verifier 的产物有没有真的落盘（落了多少 cell / role / receipt）——
     这一条**不必等采集器刷新**就能给出真值；
  ③ **「真在跑的 agent cell」到底是几个** —— 这一条**不能**看采集器读数：
     采集器读的是**另一个目录**（状态目录分叉），而且**冒烟脚本把产物直接写进
     那个目录** ⇒ 读数里那个 cell 是**冒烟测试**产的。
     权威口径 = **写方**（由源码推导）的 `cell_states.json` ＋ **剔掉冒烟**。

**只读**：不调用任何 verifier（它们会写状态）、不跑采集器（它会写产物）、
不写任何文件、不改任何配置。

用法：
    python3 scripts/agent_cell_probe.py --mode all
    python3 scripts/agent_cell_probe.py --mode readings --json
    python3 scripts/agent_cell_probe.py --mode liveness        # 「真在跑的 cell」
    python3 scripts/agent_cell_probe.py --fail-on-unreadable   # CI 用
    python3 scripts/agent_cell_probe.py --fail-on-stale        # CI 用

退出码：0 = 正常；1 = 用法或输入错误；2 = `--fail-on-stale` 且读数过期；
3 = `--fail-on-unreadable` 且存在「被当成 0 的读不到」；
5 = `--fail-on-path-divergence` 且运行时写方目录 ≠ 采集器读方目录。
6 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ✅ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ **不可能再分叉**
#   ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
#   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.85 的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
#   ⚠ **键可以有多级** ⇒ ⇒ ✅ **清单型判据在探针侧先折成计数**（§5.83）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「真在跑的 agent cell」那行** ——
    #   ⚠ **权威口径＝写方 `cell_states.json` 剔掉冒烟**（不是「采集器读到的数」）
    'agent_cell.non_smoke_cells': ('liveness', 'runtime_cells_non_smoke'),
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
        {'liveness': data.get('liveness') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


# 读数产物（panorama 的输出，gitignored）
BRIEF_RELPATH = os.path.join("runtime", "dashboard", "agent-brief.json")
# 采集器声明的读方路径
READER_RELPATH = os.path.join(".omo", "state", "agent-cell")
# 写方路径（omo.resident.cell_state 的 STATE_DIR）
WRITER_RELPATH = os.path.join("projects", "omo", ".omo", "state", "agent-cell")
# 采集器查找 verifier 的候选位置
VERIFIER_RELPATHS = (
    os.path.join("bin", "ssot", "agent-cell-semantic-smoke.py"),
    os.path.join("bin", "ssot", "agent-cell-pool-live-smoke.py"),
)
# 采集器实际查找的相对位置（bin/panorama/ 下同名）
VERIFIER_FALLBACK_RELPATHS = (
    os.path.join("bin", "panorama", "agent-cell-semantic-smoke.py"),
    os.path.join("bin", "panorama", "agent-cell-pool-live-smoke.py"),
)

# 读数状态
STATE_ZERO = "ZERO"          # 采集器读到了，且确实是 0
STATE_PRESENT = "PRESENT"    # 采集器读到了，且有值
STATE_UNREADABLE = "UNREADABLE"  # 采集器没读到（available=false / verdict=UNAVAILABLE）
STATE_ABSENT = "ABSENT"      # 产物文件本身不存在


def _now():
    return dt.datetime.now(dt.timezone.utc)


# ⚠⚠⚠ **让 ISO 时间解析与解释器版本无关**（§5.52）——
# Python 3.11 之前 `datetime.fromisoformat` **只认 3 位或 6 位的小数秒**
# ⇒ `'...T09:00:00.5Z'` 在 **3.9** 上**直接 ValueError**
# ⇒ **同一个探针在两台机器上给出不同的判定**（MBP 的系统 `python3` 正是 3.9）。
# ⇒ ⇒ **小数秒统一补到 6 位** ⇒ 3.9 与 3.11+ 行为一致。
_RE_FRAC = re.compile(r'\.(\d+)')


def _normalize_iso(text):
    """ISO-8601 文本 ⇒ **跨解释器版本一致**的形态（小数秒补到 6 位）。"""
    m = _RE_FRAC.search(text)
    if not m:
        return text
    return text[:m.start()] + '.' + (m.group(1) + '000000')[:6] + text[m.end():]


def _parse_ts(value):
    if not value or not isinstance(value, str):
        return None
    try:
        return dt.datetime.fromisoformat(
            _normalize_iso(value.replace("Z", "+00:00")))
    except ValueError:
        return None


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _read_text(path, limit=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read() if limit is None else fh.read(limit)
    except OSError:
        return None


def _count_lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return sum(1 for line in fh if line.strip())
    except OSError:
        return None


def _count_cells(path):
    """cell_states.json 里有多少个 cell。结构是 {cell_id: {cell_id, state, ...}}。"""
    data = _read_json(path)
    if not isinstance(data, dict):
        return None
    total = 0
    for value in data.values():
        if isinstance(value, dict) and ("cell_id" in value or "state" in value):
            total += 1
    return total


def _git(workspace, *args):
    """只读 git 查询。返回 stdout 或 None。"""
    try:
        r = _br.run_compat(["git", "-C", workspace, *args], capture_output=True,
                           text=True, timeout=20, check=False)
        if r.returncode != 0:
            return None
        return r.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None


def collect_readings(workspace):
    """W1 验收线要用的读数 + 每条读数到底是「真 0」还是「读不到」。"""
    brief_path = os.path.join(workspace, BRIEF_RELPATH)
    brief = _read_json(brief_path)
    out = {
        "brief_path": brief_path,
        "brief_present": brief is not None,
        "generated_at": None,
        "age_hours": None,
        "stale": None,
        "readings": {},
    }
    if brief is None:
        for name in ("agent_cells", "persistent_roles", "semantic_lifecycle"):
            out["readings"][name] = {"state": STATE_ABSENT, "total": None,
                                     "available": None, "verdict": None}
        return out

    out["generated_at"] = brief.get("generated_at")
    gen = _parse_ts(out["generated_at"])
    if gen is not None:
        age = (_now() - gen).total_seconds() / 3600.0
        out["age_hours"] = round(age, 2)
        out["stale"] = age > 24.0

    health = brief.get("health") if isinstance(brief.get("health"), dict) else {}
    for name in ("agent_cells", "persistent_roles", "semantic_lifecycle"):
        raw = health.get(name) if isinstance(health.get(name), dict) else {}
        available = raw.get("available")
        verdict = raw.get("verdict")
        total = raw.get("total")
        if available is False or verdict == "UNAVAILABLE":
            # 采集器自己说「我读不到」—— 这不是 0。
            state = STATE_UNREADABLE
        elif verdict == "EMPTY" or total == 0:
            state = STATE_ZERO
        else:
            state = STATE_PRESENT
        out["readings"][name] = {
            "state": state,
            "total": total,
            "active": raw.get("active"),
            "latest_run_id": raw.get("latest_run_id"),
            "available": available,
            "verdict": verdict,
        }
    return out


def derive_runtime_state_dir(workspace):
    """**从源码推导** omo 运行时真正写哪个目录，而不是假设。

    `projects/omo/src/omo/resident/cell_state.py` 里 `ROOT = Path(__file__).resolve().parents[N]`
    —— N 决定了状态目录落在 `projects/omo/` 还是 workspace 根。
    写方与读方**必须**落在同一个目录，采集器才读得到运行时的真实 cell；
    写死在探针里的路径常量不能代替这个推导（那正是「声明与执行脱节」的成因）。
    """
    src = os.path.join(workspace, "projects", "omo", "src", "omo", "resident", "cell_state.py")
    out = {"source": src, "source_present": os.path.isfile(src),
           "root_expr": None, "root_parents_n": None,
           "runtime_root": None, "runtime_state_dir": None}
    if not out["source_present"]:
        return out
    text = _read_text(src) or ""
    m = re.search(
        r"^(?:ROOT\s*=\s*Path\(__file__\)\.resolve\(\)\.parents\[(\d+)\]|"
        r"STATE_DIR_RELPATH\s*=\s*Path\(\"\.omo\"\)\s*/\s*\"state\"\s*/\s*\"agent-cell\")",
        text, re.M)
    if not m:
        return out
    if m.group(1):
        n = int(m.group(1))
        out["root_expr"] = f"Path(__file__).resolve().parents[{n}]"
        out["root_parents_n"] = n
        # 运行时用的是 `Path(__file__).resolve()` —— **解析符号链接**，不是 abspath。
        # macOS 上 /var → /private/var，用 abspath 会与真实路径差一段。
        real = os.path.realpath(src)
        # `Path(file).parents[n]` = 从**文件路径**上跳 n+1 级（parents[0] 是文件所在目录）
        root = os.path.realpath(os.path.join(real, *([os.pardir] * (n + 1))))
    else:
        out["root_expr"] = "omo.omo_paths.state_root() / STATE_DIR_RELPATH"
        out["root_parents_n"] = None
        root = os.path.realpath(
            os.path.join(os.path.dirname(src), os.pardir, os.pardir, os.pardir, os.pardir, os.pardir))
        if os.environ.get("OMOSTATION_STATE_ROOT"):
            root = os.path.realpath(os.environ["OMOSTATION_STATE_ROOT"])
    out["runtime_root"] = root
    out["runtime_state_dir"] = os.path.join(root, ".omo", "state", "agent-cell")
    return out


def collect_wiring(workspace):
    """写方 / 读方 / verifier 三处路径的接线状态。"""
    reader = os.path.join(workspace, READER_RELPATH)
    writer = os.path.join(workspace, WRITER_RELPATH)

    roles_path = os.path.join(reader, "semantic", "roles.jsonl")
    cell_states = os.path.join(writer, "cell_states.json")
    published = os.path.join(writer, "memory-network", "published.jsonl")
    subs = os.path.join(writer, "memory-network", "subscriptions.json")
    audit = os.path.join(writer, "governance-audit.jsonl")

    # 采集器读数源 = verifier 的产物。verifier 的默认输出路径与采集器的读取路径一致，
    # 所以「跑一次 verifier」就会把产物落在采集器读的位置。
    reader_cell_states = os.path.join(reader, "cell_states.json")

    cell_ids = []
    raw_published = _read_text(published)
    if raw_published:
        for line in raw_published.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            cid = rec.get("cell_id")
            if cid and cid not in cell_ids:
                cell_ids.append(cid)

    subs_keys = []
    raw_subs = _read_json(subs)
    if isinstance(raw_subs, dict):
        subs_keys = sorted(raw_subs.keys())

    state_raw = _read_text(cell_states)
    cell_states_empty = None
    if state_raw is not None:
        try:
            parsed = json.loads(state_raw)
            cell_states_empty = isinstance(parsed, dict) and not parsed
        except ValueError:
            cell_states_empty = False

    verifiers = {}
    for rel in VERIFIER_RELPATHS:
        path = os.path.join(workspace, rel)
        verifiers[rel] = os.path.isfile(path)
    fallbacks = {}
    for rel in VERIFIER_FALLBACK_RELPATHS:
        path = os.path.join(workspace, rel)
        fallbacks[rel] = os.path.isfile(path)

    head = _git(workspace, "rev-parse", "HEAD")
    origin_main = _git(workspace, "rev-parse", "refs/remotes/origin/main")
    status_out = _git(workspace, "status", "--porcelain=v1", "--untracked-files=all",
                      "--ignore-submodules=all")
    dirty = None
    if status_out is not None:
        dirty = bool(status_out.strip())

    # 运行时真正写哪儿（从源码推导）vs 采集器读哪儿
    runtime = derive_runtime_state_dir(workspace)
    runtime_dir = runtime.get("runtime_state_dir")
    state_dir_divergent = None
    if runtime_dir:
        # 两边都要 realpath —— 写方是 resolve() 出来的，读方是拼出来的；
        # macOS 上 /var → /private/var，比法不一致就会把同一个目录判成分叉
        state_dir_divergent = os.path.realpath(runtime_dir) != os.path.realpath(reader)
    # 运行时的 cell_states 是不是也空 —— 运行时侧即使有 published 记录，
    # 采集器读的 cell_states.json 也不会因此被填上
    runtime_cell_states = os.path.join(runtime_dir, "cell_states.json") if runtime_dir else None
    runtime_states_raw = _read_text(runtime_cell_states) if runtime_cell_states else None
    runtime_states_empty = None
    if runtime_states_raw is not None:
        try:
            parsed = json.loads(runtime_states_raw)
            runtime_states_empty = isinstance(parsed, dict) and not parsed
        except ValueError:
            runtime_states_empty = False

    return {
        "reader_dir": reader,
        "reader_dir_exists": os.path.isdir(reader),
        "reader_roles_jsonl": roles_path,
        "reader_roles_jsonl_exists": os.path.isfile(roles_path),
        "reader_roles_jsonl_lines": _count_lines(roles_path),
        "reader_cell_states_json": reader_cell_states,
        "reader_cell_states_exists": os.path.isfile(reader_cell_states),
        "reader_cell_count": _count_cells(reader_cell_states),
        "reader_receipts": os.path.join(reader, "semantic", "semantic-smoke-receipts.jsonl"),
        "reader_receipt_lines": _count_lines(
            os.path.join(reader, "semantic", "semantic-smoke-receipts.jsonl")),
        "writer_dir": writer,
        "writer_dir_exists": os.path.isdir(writer),
        "writer_cell_states_json": cell_states,
        "writer_cell_states_present": state_raw is not None,
        "writer_cell_states_empty": cell_states_empty,
        "writer_published_lines": _count_lines(published),
        "writer_published_cell_ids": cell_ids,
        "writer_subscription_keys": subs_keys,
        "writer_audit_lines": _count_lines(audit),
        "runtime_state_derivation": runtime,
        "state_dir_divergent": state_dir_divergent,
        "runtime_cell_states_json": runtime_cell_states,
        "runtime_cell_states_empty": runtime_states_empty,
        "verifiers": verifiers,
        "verifier_fallbacks_in_panorama_dir": fallbacks,
        "collector_gate": {
            "head": head,
            "origin_main": origin_main,
            "head_is_origin_main": bool(head) and head == origin_main,
            "worktree_dirty": dirty,
            "collector_would_run": bool(head) and head == origin_main and dirty is False,
        },
    }


# ── 「真在跑的 agent cell」的权威口径 ─────────────────────────────
#
# ⚠ **不能拿采集器读数当这个答案**：
#   · 采集器 fail-closed（工作区脏 / 落后 origin/main）⇒ 读数停更；
#   · 采集器读的是**另一个目录**（状态目录分叉），
#     而**冒烟脚本把产物直接写进那个目录**
#     （`bin/ssot/agent-cell-pool-live-smoke.py` 的 `DEFAULT_STATE_FILE`）
#     ⇒ 读数里那个 cell 是**冒烟测试**产的，**不是运行时产的**。
#
# 判据：**写方**（运行时真正写的那个目录，由源码推导）的 `cell_states.json`，
# 并把**冒烟 cell**剔掉。
#   · 写方文件**不存在**   ⇒ **不可判**（读不到 ≠ 0）
#   · 写方文件**解析不了** ⇒ **不可判**
#   · 写方文件**存在且是空对象** ⇒ **真 0**（运行时确实没写过任何 cell）
#   · 写方有 N 个、剔掉冒烟后剩 M 个 ⇒ **真 M**
#
# ⚠ 「空对象」与「文件不存在」必须分开 —— 这是本轮唯一的新增判据。
#   2026-10-22 实测：写方文件 2 字节 `{}`（存在）⇒ **真 0**；
#   读方文件 2535 字节、1 个 cell，但 schema 全带 `agent-cell-smoke-*`
#   ⇒ 那个 1 是**冒烟产的**，读数看上去有东西，**实际是 0**。

SMOKE_MARKER = "smoke"
# 冒烟脚本 `bin/ssot/agent-cell-semantic-smoke.py` 硬编码了两个角色名
# （PLANNER / EXECUTOR 常量）—— 读方 roles.jsonl 里命中它们的行是冒烟产的。
# ⚠ 这是**命名启发式**，不是铁证：因此角色列表也原样输出，让人能自己判。
SMOKE_ROLE_MARKERS = ("smoke", "agent-cell-semantic")

VERDICT_ACTIVE = "RUNTIME_ACTIVE"      # 写方有非冒烟 cell
VERDICT_ZERO = "RUNTIME_ZERO"          # 写方存在且为空对象 ⇒ 真 0
VERDICT_UNRESOLVABLE = "UNRESOLVABLE"  # 读不到 ⇒ 不可判（≠ 0）


def _cell_self_signals(cell):
    """cell **自证**是不是冒烟 —— 写在 cell 体内的 schema 名最可靠。

    实测：`context.intent.schema = "agent-cell-smoke-intent/v1"`。
    """
    signals = []
    if not isinstance(cell, dict):
        return signals
    ctx = cell.get("context")
    ctx = ctx if isinstance(ctx, dict) else {}
    for section in ("intent", "plan", "result"):
        part = ctx.get(section)
        part = part if isinstance(part, dict) else {}
        schema = part.get("schema")
        if schema:
            signals.append(str(schema))
    for key in ("cell_id", "episode_id"):
        if cell.get(key):
            signals.append(str(cell[key]))
    return signals


def _is_smoke_cell(cell):
    """这个 cell 是不是**冒烟测试**产的。"""
    return any(SMOKE_MARKER in s.lower() for s in _cell_self_signals(cell))


def _is_smoke_role(role):
    """这个 persistent role 是不是冒烟脚本造的（**命名启发式**）。"""
    if not isinstance(role, dict):
        return False
    rid = str(role.get("role_id") or "")
    return any(m in rid.lower() for m in SMOKE_ROLE_MARKERS)


def _load_cells(path):
    """读 `cell_states.json` ⇒ `(状态, cell 列表, 非 cell 项数)`。

    状态：`ABSENT`（文件不存在）／`UNREADABLE`（有文件但不是合法 cell_states）／`READ`。
    ⚠ **文件不存在与空对象是两件事**：前者「读不到」，后者「真 0」。
    """
    if not path or not os.path.isfile(path):
        return "ABSENT", [], 0
    raw = _read_text(path)
    if raw is None:
        return "UNREADABLE", [], 0
    try:
        parsed = json.loads(raw)
    except ValueError:
        return "UNREADABLE", [], 0
    if not isinstance(parsed, dict):
        # 不是 `{cell_id: {...}}` 结构 ⇒ 读不懂，不能当 0
        return "UNREADABLE", [], 0
    cells = []
    others = 0
    for key, value in parsed.items():
        if isinstance(value, dict) and ("cell_id" in value or "state" in value):
            cell = dict(value)
            if not cell.get("cell_id"):
                cell["cell_id"] = key
            cells.append(cell)
        else:
            others += 1
    return "READ", cells, others


def _load_roles(path):
    """读 `semantic/roles.jsonl` ⇒ `(状态, 角色列表, 坏行数)`。"""
    if not path or not os.path.isfile(path):
        return "ABSENT", [], 0
    raw = _read_text(path)
    if raw is None:
        return "UNREADABLE", [], 0
    roles = []
    malformed = 0
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            malformed += 1
            continue
        if isinstance(rec, dict):
            roles.append(rec)
        else:
            malformed += 1
    return "READ", roles, malformed


def _published_cell_ids(published_path):
    """写方 `memory-network/published.jsonl` 里提到的 cell_id。"""
    ids = []
    raw = _read_text(published_path)
    if not raw:
        return ids
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        cid = rec.get("cell_id") if isinstance(rec, dict) else None
        if cid and cid not in ids:
            ids.append(str(cid))
    return ids


def collect_liveness(workspace, runtime_state_dir=None):
    """**真在跑的 agent cell**（权威口径：写方 ＋ 剔掉冒烟）。

    ⚠ 判据只看**写方**（运行时真正写的目录，由源码推导）。
    读方（采集器读的目录）只作对照 —— 它的内容**可能全是冒烟产物**。
    """
    reader = os.path.join(workspace, READER_RELPATH)
    source = "CALLER"
    if runtime_state_dir is None:
        source = "DERIVED"
        runtime_state_dir = derive_runtime_state_dir(workspace).get(
            "runtime_state_dir")

    out = {
        "runtime_state_dir": runtime_state_dir,
        "runtime_state_dir_source": source,
        "runtime_states_path": (os.path.join(runtime_state_dir, "cell_states.json")
                                if runtime_state_dir else None),
        "runtime_state": None,
        "runtime_cells_total": None,
        "runtime_cells_non_smoke": None,
        "runtime_smoke_cells": None,
        "runtime_non_cell_entries": None,
        "active_cell_ids": [],
        "reader_states_path": os.path.join(reader, "cell_states.json"),
        "reader_state": None,
        "reader_cells_total": None,
        "reader_cells_non_smoke": None,
        "reader_smoke_cells": None,
        "smoke_cell_ids": [],
        "reader_roles_path": os.path.join(reader, "semantic", "roles.jsonl"),
        "reader_roles_state": None,
        "reader_roles_total": None,
        "reader_smoke_roles": None,
        "reader_role_ids": [],
        "reader_roles_malformed": None,
        "published_cell_ids": [],
        "published_cells_not_in_states": [],
        "verdict": VERDICT_UNRESOLVABLE,
        "detail": "",
    }

    if not runtime_state_dir:
        out["detail"] = ("推导不出运行时写方目录（源码缺失）⇒ **不可判**"
                         "（不能拿读方的数字当运行时的事实）")
        return out

    r_state, r_cells, r_others = _load_cells(out["runtime_states_path"])
    d_state, d_cells, _d_others = _load_cells(out["reader_states_path"])
    ro_state, ro_roles, ro_bad = _load_roles(out["reader_roles_path"])
    out["runtime_state"] = r_state
    out["reader_state"] = d_state
    out["reader_roles_state"] = ro_state

    if r_state == "READ":
        r_smoke = [c for c in r_cells if _is_smoke_cell(c)]
        r_live = [c for c in r_cells if not _is_smoke_cell(c)]
        out["runtime_cells_total"] = len(r_cells)
        out["runtime_cells_non_smoke"] = len(r_live)
        out["runtime_smoke_cells"] = len(r_smoke)
        out["runtime_non_cell_entries"] = r_others
        out["active_cell_ids"] = sorted(str(c.get("cell_id")) for c in r_live)
    if d_state == "READ":
        d_smoke = [c for c in d_cells if _is_smoke_cell(c)]
        d_live = [c for c in d_cells if not _is_smoke_cell(c)]
        out["reader_cells_total"] = len(d_cells)
        out["reader_cells_non_smoke"] = len(d_live)
        out["reader_smoke_cells"] = len(d_smoke)
        out["smoke_cell_ids"] = sorted(str(c.get("cell_id")) for c in d_smoke)
    if ro_state == "READ":
        out["reader_roles_total"] = len(ro_roles)
        out["reader_smoke_roles"] = sum(1 for r in ro_roles if _is_smoke_role(r))
        out["reader_role_ids"] = sorted(
            str(r.get("role_id")) for r in ro_roles if r.get("role_id"))
        out["reader_roles_malformed"] = ro_bad

    published = _published_cell_ids(
        os.path.join(runtime_state_dir, "memory-network", "published.jsonl"))
    out["published_cell_ids"] = published
    known = set(out["active_cell_ids"])
    out["published_cells_not_in_states"] = sorted(
        cid for cid in published if cid not in known)

    if r_state == "ABSENT":
        out["verdict"] = VERDICT_UNRESOLVABLE
        out["detail"] = ("写方 `cell_states.json` 不存在 ⇒ **不可判**"
                         "（读不到 ≠ 0）")
    elif r_state == "UNREADABLE":
        out["verdict"] = VERDICT_UNRESOLVABLE
        out["detail"] = "写方 `cell_states.json` 解析不了 ⇒ **不可判**"
    else:
        out["verdict"] = (VERDICT_ACTIVE if out["runtime_cells_non_smoke"]
                          else VERDICT_ZERO)
        out["detail"] = ("运行时写方 %d 个 cell，剔掉冒烟后 **%d 个**"
                         % (out["runtime_cells_total"],
                            out["runtime_cells_non_smoke"]))
        if out["reader_cells_total"] and not out["reader_cells_non_smoke"]:
            out["detail"] += ("；⚠ 采集器读的目录里有 %d 个 cell，**但全是冒烟**"
                              " ⇒ 读数看上去有东西，**实际是 0**"
                              % out["reader_cells_total"])
        if out["reader_roles_total"] and out["reader_smoke_roles"] == out["reader_roles_total"]:
            out["detail"] += ("；⚠ 读方 %d 条 persistent role **全是冒烟角色**"
                              " ⇒ `persistent_roles.total ≥ 1` 也**不成立**"
                              % out["reader_roles_total"])
        if out["published_cells_not_in_states"]:
            out["detail"] += ("；⚠ 写方旁证提到 cell %s，**主账里一个都没有**"
                              " ⇒ 旁证与实物对不上"
                              % ", ".join(out["published_cells_not_in_states"]))
    return out


def render(data):
    lines = []
    lines.append("Agent Cell / W1 验收线读数（只读）")
    if "readings" in data:
        gen = data.get("generated_at")
        age = data.get("age_hours")
        if gen:
            stale = "  ⚠ 过期" if data.get("stale") else "  新鲜"
            lines.append(f"  读数产物 generated_at = {gen}（{age} 小时前{stale}）")
        else:
            lines.append("  读数产物：缺失")
        for name, v in data["readings"].items():
            total = v.get("total")
            lines.append(
                f"  · {name}: state={v.get('state')} total={total} "
                f"active={v.get('active')} verdict={v.get('verdict')}"
            )
            if v.get("state") == STATE_UNREADABLE:
                lines.append("      ↳ 这是「读不到」，不是「真的是 0」"
                             "—— 不能拿它当验收基线")
    w = data.get("wiring")
    if w:
        c = w.get("collector_gate", {})
        lines.append("  采集器 fail-closed 守卫：")
        lines.append(
            f"    HEAD == origin/main ? {c.get('head_is_origin_main')}   工作区干净 ? "
            f"{'是' if c.get('worktree_dirty') is False else ('否' if c.get('worktree_dirty') else '未知')}"
        )
        lines.append(
            f"    → 采集器现在会{'跑' if c.get('collector_would_run') else '拒绝刷新读数'}"
        )
        lines.append("  写方 / 读方路径：")
        lines.append(f"    写方 {w.get('writer_dir')} 存在={w.get('writer_dir_exists')}"
                     f"  cell_states 空={w.get('writer_cell_states_empty')}")
        lines.append(f"    读方 {w.get('reader_dir')} 存在={w.get('reader_dir_exists')}"
                     f"  roles.jsonl 存在={w.get('reader_roles_jsonl_exists')}")
        lines.append(f"    读方产物（采集器的读数源）: cell 数={w.get('reader_cell_count')}"
                     f"  roles 行数={w.get('reader_roles_jsonl_lines')}"
                     f"  receipt 行数={w.get('reader_receipt_lines')}")
        lines.append(f"    写方侧已见 cell_id: {w.get('writer_published_cell_ids')}")
        d = w.get("runtime_state_derivation", {})
        lines.append(f"    运行时 ROOT 推导: {d.get('root_expr')} → {d.get('runtime_root')}")
        lines.append(f"    运行时状态目录: {d.get('runtime_state_dir')}"
                     f"  cell_states 空={w.get('runtime_cell_states_empty')}")
        if w.get("state_dir_divergent"):
            lines.append(f"    ⚠ **状态目录分叉**：运行时写 {d.get('runtime_state_dir')}，"
                         f"采集器读 {w.get('reader_dir')}")
            lines.append("      → 运行时的真实 cell 永远到不了读数；"
                         "读方里的 cell 只可能来自 verifier（smoke）")
        else:
            lines.append("    ✓ 写方与读方同一目录")

    lv = data.get("liveness")
    if lv:
        lines.append("  「真在跑的 agent cell」（权威口径 = 写方 ＋ 剔掉冒烟）：")
        lines.append(f"    写方 cell_states: {lv.get('runtime_states_path')}")
        lines.append(f"      状态={lv.get('runtime_state')}  "
                     f"共 {lv.get('runtime_cells_total')} 个 → "
                     f"剔冒烟后 **{lv.get('runtime_cells_non_smoke')} 个**"
                     f"（冒烟 {lv.get('runtime_smoke_cells')} 个）")
        lines.append(f"    读方 cell_states: {lv.get('reader_states_path')}")
        lines.append(f"      状态={lv.get('reader_state')}  "
                     f"共 {lv.get('reader_cells_total')} 个 → "
                     f"剔冒烟后 {lv.get('reader_cells_non_smoke')} 个"
                     f"（冒烟 {lv.get('reader_smoke_cells')} 个）")
        if lv.get("reader_smoke_cell_ids"):
            lines.append(f"      冒烟 cell: {lv.get('smoke_cell_ids')}")
        lines.append(f"    读方 persistent roles: 共 {lv.get('reader_roles_total')} 条"
                     f"（冒烟角色 {lv.get('reader_smoke_roles')} 条）"
                     f"  {lv.get('reader_role_ids')}")
        if lv.get("published_cell_ids"):
            lines.append(f"    写方旁证 cell_id: {lv.get('published_cell_ids')}")
        if lv.get("published_cells_not_in_states"):
            lines.append(f"      ⚠ 这些 cell **主账里没有** → "
                         f"{lv.get('published_cells_not_in_states')}")
        verdict = lv.get("verdict")
        mark = {"RUNTIME_ACTIVE": "**有活的**", "RUNTIME_ZERO": "**真 0**",
                "UNRESOLVABLE": "**不可判**"}.get(verdict, verdict)
        lines.append(f"    ⇒ 判定 {verdict}（{mark}）")
        lines.append(f"      {lv.get('detail')}")
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Agent Cell / W1 验收线只读探针")
    ap.add_argument("--mode", choices=("readings", "wiring", "liveness", "all"),
                    default="all")
    ap.add_argument("--workspace-root", default=os.path.expanduser("~/Workspace"))
    ap.add_argument("--json", action="store_true", help="只输出 JSON")
    ap.add_argument("--fail-on-stale", action="store_true",
                    help="读数产物过期时退出码 2")
    ap.add_argument("--fail-on-unreadable", action="store_true",
                    help="存在「被当成 0 的读不到」时退出码 3")
    ap.add_argument("--fail-on-path-divergence", action="store_true",
                    help="运行时写方目录 ≠ 采集器读方目录时退出码 5")
    ap.add_argument("--fail-on-declaration-drift", action="store_true",
                    help="本机专属声明漂移时退出码 6")
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)

    workspace = os.path.abspath(os.path.expanduser(args.workspace_root))
    if not os.path.isdir(workspace):
        print(f"工作区不存在: {workspace}", file=sys.stderr)
        return 1

    data = {}
    if args.mode in ("readings", "all"):
        data.update(collect_readings(workspace))
    if args.mode in ("wiring", "liveness", "all"):
        data["wiring"] = collect_wiring(workspace)
        # 运行时写方目录**由源码推导**（`collect_liveness` 内部自己推导）——
        # 写死路径就是「声明与执行脱节」的成因。
        data["liveness"] = collect_liveness(workspace)

    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    data['provenance'] = provenance()
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠⚥ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    data['declared_vs_measured'] = declared_section(data, plan_doc)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    if args.fail_on_unreadable:
        unreadable = [n for n, v in data.get("readings", {}).items()
                      if v.get("state") in (STATE_UNREADABLE, STATE_ABSENT)]
        if unreadable:
            print(f"读不到（被当成 0）的读数: {', '.join(sorted(unreadable))}", file=sys.stderr)
            return 3
    if args.fail_on_stale:
        if data.get("stale"):
            print(f"读数产物已过期: generated_at={data.get('generated_at')} "
                  f"({data.get('age_hours')} 小时前)", file=sys.stderr)
            return 2
    if args.fail_on_path_divergence:
        w = data.get("wiring", {})
        if w.get("state_dir_divergent"):
            d = w.get("runtime_state_derivation", {})
            print(f"状态目录分叉: 运行时写 {d.get('runtime_state_dir')}，"
                  f"采集器读 {w.get('reader_dir')} —— 运行时的 cell 永远到不了读数",
                  file=sys.stderr)
            return 5
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 6
    return 0


if __name__ == "__main__":
    sys.exit(main())

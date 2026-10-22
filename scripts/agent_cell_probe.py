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

**这个探针只回答两个问题**：
  ① W1 验收线要用的那几条读数，现在是「真的 0」还是「读不到」，读数本身新鲜不新鲜；
  ② verifier 的产物有没有真的落盘（落了多少 cell / role / receipt）——
     这一条**不必等采集器刷新**就能给出真值。

**只读**：不调用任何 verifier（它们会写状态）、不跑采集器（它会写产物）、
不写任何文件、不改任何配置。

用法：
    python3 scripts/agent_cell_probe.py --mode all
    python3 scripts/agent_cell_probe.py --mode readings --json
    python3 scripts/agent_cell_probe.py --fail-on-unreadable   # CI 用
    python3 scripts/agent_cell_probe.py --fail-on-stale        # CI 用

退出码：0 = 正常；1 = 用法或输入错误；2 = `--fail-on-stale` 且读数过期；
3 = `--fail-on-unreadable` 且存在「被当成 0 的读不到」。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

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


def _parse_ts(value):
    if not value or not isinstance(value, str):
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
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
        r = subprocess.run(["git", "-C", workspace, *args], capture_output=True,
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
    m = re.search(r"^ROOT\s*=\s*Path\(__file__\)\.resolve\(\)\.parents\[(\d+)\]",
                  text, re.M)
    if not m:
        return out
    n = int(m.group(1))
    out["root_expr"] = f"Path(__file__).resolve().parents[{n}]"
    out["root_parents_n"] = n
    # 运行时用的是 `Path(__file__).resolve()` —— **解析符号链接**，不是 abspath。
    # macOS 上 /var → /private/var，用 abspath 会与真实路径差一段。
    real = os.path.realpath(src)
    # `Path(file).parents[n]` = 从**文件路径**上跳 n+1 级（parents[0] 是文件所在目录）
    root = os.path.realpath(os.path.join(real, *([os.pardir] * (n + 1))))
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


def render(data):
    lines = []
    r = data.get("readings", {})
    w = data.get("wiring", {})
    lines.append("Agent Cell / W1 验收线读数（只读）")
    gen = data.get("generated_at")
    age = data.get("age_hours")
    if gen:
        stale = "  ⚠ 过期" if data.get("stale") else "  新鲜"
        lines.append(f"  读数产物 generated_at = {gen}（{age} 小时前{stale}）")
    else:
        lines.append("  读数产物：缺失")
    for name, v in r.items():
        total = v.get("total")
        lines.append(
            f"  · {name}: state={v.get('state')} total={total} "
            f"active={v.get('active')} verdict={v.get('verdict')}"
        )
        if v.get("state") == STATE_UNREADABLE:
            lines.append("      ↳ 这是「读不到」，不是「真的是 0」—— 不能拿它当验收基线")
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
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Agent Cell / W1 验收线只读探针")
    ap.add_argument("--mode", choices=("readings", "wiring", "all"), default="all")
    ap.add_argument("--workspace-root", default=os.path.expanduser("~/Workspace"))
    ap.add_argument("--json", action="store_true", help="只输出 JSON")
    ap.add_argument("--fail-on-stale", action="store_true",
                    help="读数产物过期时退出码 2")
    ap.add_argument("--fail-on-unreadable", action="store_true",
                    help="存在「被当成 0 的读不到」时退出码 3")
    ap.add_argument("--fail-on-path-divergence", action="store_true",
                    help="运行时写方目录 ≠ 采集器读方目录时退出码 5")
    args = ap.parse_args(argv)

    workspace = os.path.abspath(os.path.expanduser(args.workspace_root))
    if not os.path.isdir(workspace):
        print(f"工作区不存在: {workspace}", file=sys.stderr)
        return 1

    data = {}
    if args.mode in ("readings", "all"):
        data.update(collect_readings(workspace))
    if args.mode in ("wiring", "all"):
        data["wiring"] = collect_wiring(workspace)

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
    return 0


if __name__ == "__main__":
    sys.exit(main())

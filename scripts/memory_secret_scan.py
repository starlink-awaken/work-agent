#!/usr/bin/env python3
"""memory_secret_scan — 记忆体系的密钥暴露面扫描器（两档闸）。

背景（2026-10-21 实测）
----------------------
一次 funes 密钥排查挖出四层暴露面，任意一层单独都能漏：

  ① 源头 transcript —— Claude / Codex 的会话文件里存着明文密钥
  ② 缓存层        —— magpie 恢复演练的解密产物（1.6GB 明文，15 把密钥副本）
  ③ 索引层        —— funes 的 LanceDB 索引。funes 自带的 redaction ruleset 覆盖
                      不到 secret-scan 的全部检测形态（zhipu / firecrawl 形态漏网），
                      而 `funes scrub` 用的是同一套 ruleset —— 再 scrub 也清不掉
  ④ 远端层        —— HF 私有 dataset 的历史快照里带着未登记的密钥
  ⑤ 副本层        —— 2026-10-22 实测：把活体面清零之后，「脱敏前的备份 + 隔离区」
                      反而成了最大的一层 —— ~/.local/state 下 9.64GB 里 Tier1 873 处。
                      原文副本比活体更难察觉：活体有闸门在扫，副本没有；而且副本
                      的唯一用途是回滚，回滚恰好就是把明文带回来的动作。

而且 funes 自带的 push 闸「只认密钥登记表里的指纹」：未登记的密钥形态一律静默
放行。登记表覆盖不到，就等于没设防 —— 所以本扫描器分两档：

  Tier 1（阻断）：命中密钥登记表里的指纹 → 退出码 1
  Tier 2（报告）：命中任何密钥形态但不在登记表里 → 报告；--strict 时也阻断

这个工具自己踩过四个「静默零」（都表现为「报告干净、实际没扫」或「闸门没在判定」）：

  ① 文本模式扫二进制 → .lance / .sqlite 假阴性
  ② 面路径指向单个文件 → os.walk 对文件产出为空 → files=0 / 零命中
  ③ 面路径是逗号聚合 → os.path.exists(整串) 恒 False → 整个面被跳过
     （agent-sessions / agent-configs 两个面因此一次都没真正跑过）
  ④ 登记表解析依赖 PyYAML → 解析失败静默返回空 dict → 全部降级 Tier2
     → Tier1 闸门结构上永远不可能阻断

现在这四条都有对应回归测试。判据用 local-ops/bin/secret-scan 的检测器集，不调用
funes 自己的判定 —— 判据不得与被验对象共享失效模式（~/Workspace/AGENTS.md §7）。

只输出指纹与计数，绝不输出明文。

用法
----
  python3 scripts/memory_secret_scan.py                 # 默认面，Tier 1 阻断
  python3 scripts/memory_secret_scan.py --strict        # Tier 2 也阻断
  python3 scripts/memory_secret_scan.py --quick         # 只扫快面（CI 用）
  python3 scripts/memory_secret_scan.py --surface NAME  # 只扫某一个面
  python3 scripts/memory_secret_scan.py --list          # 列出所有面
  python3 scripts/memory_secret_scan.py --json          # 机器可读输出

退出码：0=通过 / 1=Tier 1（或 --strict 下的 Tier 2）命中 / 2=环境错误
只读，不改任何文件。

耗时：快面约 1 分钟；全量面（含 funes-index 8.8GB + local-state 9.6GB +
agent-sessions）在本机需 20 分钟以上，建议用 --surface 逐面跑，或直接看面清单
（--list）挑可疑的面。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.machinery
import importlib.util
import json
import mmap
import os
import re
import sys
import time

HOME = os.path.expanduser("~")
SCAN = os.path.join(HOME, "local-ops/bin/secret-scan")
REG = os.path.join(HOME, "local-ops/config/secrets/registry.yaml")

# 环境覆盖（给测试用；生产走默认值）
#   MEMORY_SCAN_DETECTORS  检测器脚本路径
#   MEMORY_SCAN_REG        密钥登记表路径
#   MEMORY_SCAN_SURFACES   面清单文件，每行 name|path|fast|source
SCAN = os.environ.get("MEMORY_SCAN_DETECTORS", SCAN)
REG = os.environ.get("MEMORY_SCAN_REG", REG)
SURFACES_FILE = os.environ.get("MEMORY_SCAN_SURFACES", "")

# 面清单：name, path(逗号分隔可多个), 是否快面, 是否为「密钥真源」
# 真源（magpie 现行配置）本来就存着现行密钥，对它报警是噪声 —— 它由 secretctl
# 负责轮换，本扫描器只报计数，不计入 Tier 1/2。
#
# agent-sessions 是一个聚合面：所有把 agent 会话落盘的目录。任何新增的 agent
# 都应该被并进来 —— 「会话落在哪」才是暴露面本身，而不是某一个工具的名字。
AGENT_SESSION_ROOTS = [
    os.path.join(HOME, ".claude/projects"),
    os.path.join(HOME, ".codex"),
    os.path.join(HOME, ".kiro/sessions"),
    os.path.join(HOME, ".grok/sessions"),
    os.path.join(HOME, ".kimi-code/sessions"),
    os.path.join(HOME, ".kimi/sessions"),
    os.path.join(HOME, ".factory/sessions"),
    os.path.join(HOME, ".reasonix/sessions"),
    os.path.join(HOME, ".hermes/sessions"),
    os.path.join(HOME, ".gemini"),
    os.path.join(HOME, ".zcode"),
    os.path.join(HOME, ".pi"),
    os.path.join(HOME, ".codebuddy"),
    os.path.join(HOME, ".cline"),
    os.path.join(HOME, ".openclaw"),
    os.path.join(HOME, ".prime"),
    os.path.join(HOME, ".qoder"),
    os.path.join(HOME, ".antigravity"),
    os.path.join(HOME, ".copilot/session-state"),
]

SURFACES = [
    ("funes-index", os.path.join(HOME, ".funes/memory/chunks.lance/data"), False, False),
    ("funes-spool", os.path.join(HOME, ".funes/spool"), True, False),
    ("funes-pushed", os.path.join(HOME, ".funes/pushed"), True, False),
    ("hf-mirror", os.path.join(HOME, ".cache/huggingface/hub/datasets--xiamingxing--funes-memory"), False, False),
    ("orca-vault", os.path.join(HOME, "Library/Application Support/orca"), False, False),
    ("gbrain", os.path.join(HOME, ".gbrain"), True, False),
    ("agent-sessions", ",".join(AGENT_SESSION_ROOTS), False, False),
    ("agent-configs", ",".join([
        os.path.join(HOME, ".reasonix"),
        os.path.join(HOME, ".copilot"),
        os.path.join(HOME, ".factory"),
        os.path.join(HOME, ".codex"),
    ]), True, False),
    ("mavis-sessions", os.path.join(HOME, ".minimax/v2/sessions"), True, False),
    # mavis 运行态数据库。2026-10-21 实测：127 处已登记密钥明文曾存在于此
    # （local_runtime_message_rows.data_json / local_runtime_background_tasks.record_json），
    # 当初不在面清单里，所以闸门看不见它。161MB / 5.8s，可进快面。
    ("mavis-runtime-db", os.path.join(HOME, ".minimax/v2/sqlite"), True, False),
    # 状态根：脱敏前的备份与隔离区都落在这里。2026-10-22 实测 9.64GB / 23,766 文件
    # 里有 Tier1 873 处 —— 活体面已清零，是这些「原文副本」把风险拉了回来。
    # 非快面：体量大，全量扫一遍约十余分钟。
    ("local-state", os.path.join(HOME, ".local/state"), False, False),
    ("magpie-recovery", os.path.join(HOME, ".local/share/local-ops/magpie/recovery"), False, False),
    ("magpie-config", os.path.join(HOME, ".config/magpie"), True, True),
]


def load_surfaces():
    """读面清单；环境覆盖优先（测试用）。"""
    if not SURFACES_FILE:
        return list(SURFACES)
    out = []
    with open(SURFACES_FILE) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("|")
            if len(parts) < 2:
                continue
            name, path = parts[0], parts[1]
            fast = len(parts) > 2 and parts[2] == "1"
            source = len(parts) > 3 and parts[3] == "source"
            out.append((name, path, fast, source))
    return out


def load_detectors(path: str):
    loader = importlib.machinery.SourceFileLoader("secret_scan", path)
    spec = importlib.util.spec_from_loader("secret_scan", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return re.compile("|".join("(?:%s)" % r for k, r in mod.DETECTORS if k != "private-key").encode())


def _parse_registry_minimal(text: str) -> dict:
    """最小 YAML 子集解析：只要 secrets[].id / fingerprints / retired_fingerprints。

    注册表里指纹是固定 10 位十六进制、条目结构固定（`- id:` 起头 + 缩进列表项），
    所以不需要完整 YAML 引擎 —— 也正因如此不该依赖 PyYAML（见 load_known）。
    """
    known = {}
    cur_id = None
    mode = None
    for raw in text.splitlines():
        if raw.lstrip().startswith('#'):
            continue
        line = raw.rstrip()
        if not line.strip():
            continue
        stripped = line.strip()
        if stripped.startswith('- id:'):
            cur_id = stripped[len('- id:'):].strip().strip('"\'')
            mode = None
            continue
        if cur_id is None:
            continue
        if stripped in ('fingerprints:', 'retired_fingerprints:'):
            mode = 'retired' if stripped.startswith('retired') else 'live'
            continue
        if stripped.startswith('- '):
            if mode:
                fp = stripped[2:].strip().strip('"\'')
                if fp:
                    known[fp] = cur_id + ('(retired)' if mode == 'retired' else '')
            continue
        # 其它字段（含其它列表头）结束当前指纹列表
        mode = None
    return known


def load_known(path: str) -> dict:
    """读密钥登记表 → {指纹: id}。

    不能依赖 PyYAML —— 2026-10-22 实测的第四个静默零：PyYAML 只装在 user
    site-packages，换台机器（CI、/usr/bin/python3、别人的账号）import yaml 就失败，
    而原来的 `except Exception: return known` 静默返回空 dict →
    所有命中降级成 Tier2 → **Tier1 闸门结构上永远不可能阻断**，
    工具还会打印「✅ Tier1 零命中」。

    现在：能用 PyYAML 就用；没有就退回内置最小解析器；
    两条路都读不出内容时抛错，由 main() 转成退出码 2（环境错误）——
    绝不带着空登记表继续跑。
    """
    with open(path, encoding='utf-8') as fh:
        text = fh.read()
    reg = None
    try:
        import yaml
        reg = yaml.safe_load(text)
    except Exception:
        reg = None
    if isinstance(reg, dict):
        known = {}
        for s in reg.get('secrets', []) or []:
            sid = s.get('id', '?')
            for f in s.get('fingerprints') or []:
                known[f] = sid
            for f in s.get('retired_fingerprints') or []:
                known[f] = sid + '(retired)'
        if known:
            return known
    known = _parse_registry_minimal(text)
    if not known:
        raise ValueError(f"密钥登记表解析不出任何指纹: {path}")
    return known


def scan_surface(rx, path: str, known: dict) -> dict:
    """扫一个面（path 可为逗号分隔的多个根），统计 Tier1（已登记指纹）与
    Tier2（未登记形态）。

    二进制文件必须按字节扫 —— .lance / .sqlite 是二进制，用文本模式扫会漏。
    """
    res = {
        "files": 0, "bytes": 0, "tier1": {}, "tier2": {}, "tier1_files": {},
        "tier2_files": {}, "secs": 0.0,
    }
    t0 = time.time()
    for base in path.split(","):
        base = base.strip()
        if not base or not os.path.exists(base):
            continue
        if os.path.isfile(base):
            # 面路径指向单个文件时必须直接扫 —— os.walk 对文件产出为空，
            # 会静默得到「零命中」的假阴性（2026-10-22 实测 ~/.minimax/sqlite.db 就这么漏过）。
            candidates = [base]
        else:
            candidates = []
            for root, _, fs in os.walk(base):
                for f in fs:
                    candidates.append(os.path.join(root, f))
        for p in candidates:
            try:
                st = os.stat(p)
                if st.st_size == 0:
                    continue
                res["files"] += 1
                res["bytes"] += st.st_size
                with open(p, "rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as m:
                    seen1, seen2 = set(), set()
                    for mt in rx.finditer(m):
                        h = hashlib.sha256(mt.group(0)).hexdigest()[:10]
                        if h in known:
                            res["tier1"][h] = res["tier1"].get(h, 0) + 1
                            seen1.add(h)
                        else:
                            res["tier2"][h] = res["tier2"].get(h, 0) + 1
                            seen2.add(h)
                    for h in seen1:
                        res["tier1_files"][h] = res["tier1_files"].get(h, 0) + 1
                    for h in seen2:
                        res["tier2_files"][h] = res["tier2_files"].get(h, 0) + 1
            except (OSError, ValueError):
                continue
    res["secs"] = round(time.time() - t0, 1)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--strict", action="store_true", help="Tier 2 也阻断")
    ap.add_argument("--quick", action="store_true", help="只扫快面")
    ap.add_argument("--surface", default="", help="只扫某一个面")
    ap.add_argument("--list", action="store_true", help="列出所有面")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args()

    surfaces = load_surfaces()

    if args.list:
        print(f"{'NAME':<22} {'FAST':<6} PATH")
        for name, path, fast, _ in surfaces:
            print(f"{name:<22} {'quick' if fast else 'full':<6} {path}")
        return 0

    if not os.path.exists(SCAN):
        print(f"缺少检测器: {SCAN}", file=sys.stderr)
        return 2
    if not os.path.exists(REG):
        print(f"缺少密钥登记表: {REG}", file=sys.stderr)
        return 2

    rx = load_detectors(SCAN)
    try:
        known = load_known(REG)
    except (OSError, ValueError) as exc:
        # 登记表读不出来 = 闸门无法判定。带空登记表继续跑等于永远放行，
        # 所以这里必须当环境错误退出（码 2），不是「零命中」。
        print(f"密钥登记表不可用: {exc}", file=sys.stderr)
        return 2
    if not known:
        print(f"密钥登记表为空: {REG} —— 无法判定，继续跑等于永远放行", file=sys.stderr)
        return 2

    report = []
    total1 = total2 = 0
    for name, path, fast, is_source in surfaces:
        if args.quick and not fast:
            continue
        if args.surface and args.surface != name:
            continue
        # 面路径可能是逗号聚合（多个根）—— 存在性必须逐根判断。
        # 2026-10-22 实测的第三个静默零：对整串 exists=False 会把这个面整个跳过，
        # 结果是「零命中」—— 看起来干净，实际一次都没扫。agent-sessions 聚合面
        # （.claude/projects / .codex / .kiro/sessions / .copilot/session-state …）
        # 此前就是这样被跳过的。
        if not any(os.path.exists(b.strip()) for b in path.split(",") if b.strip()):
            continue
        res = scan_surface(rx, path, known)
        res["name"] = name
        res["source"] = is_source
        report.append(res)
        if not is_source:
            total1 += sum(res["tier1"].values())
            total2 += sum(res["tier2"].values())

    if args.json:
        print(json.dumps({"surfaces": report, "tier1_total": total1, "tier2_total": total2},
                         ensure_ascii=False, indent=2))
    else:
        print(f"=== memory-secret-scan  {time.strftime('%F %T')}  "
              f"(strict={int(args.strict)} quick={int(args.quick)}) ===")
        for res in report:
            print(f"[{res['name']}] {res['files']} 文件 / {res['bytes']/1e6:.1f} MB / {res['secs']}s")
            if res["source"]:
                print("  (密钥真源，允许含明文 —— 不计入 Tier1/2)")
                for h, n in sorted(res["tier1"].items(), key=lambda kv: -kv[1]):
                    print(f"    · {known[h]:<24} {n:>5} 次")
            else:
                for h, n in sorted(res["tier1"].items(), key=lambda kv: -kv[1]):
                    print(f"  ✘ Tier1 {known[h]:<24} {n:>5} 次 · {res['tier1_files'][h]} 个文件")
                for h, n in sorted(res["tier2"].items(), key=lambda kv: -kv[1])[:8]:
                    print(f"  ⚠ Tier2 未登记形态 {h} {n:>5} 次 · {res['tier2_files'][h]} 个文件")
        print(f"=== 汇总: Tier1 命中 {total1} 处 / Tier2 命中 {total2} 处 ===")
        if total1:
            print("❌ Tier1 命中已登记密钥 —— 必须处理（脱敏源文件 / 轮换密钥 / 清索引）")
        else:
            print("✅ Tier1 零命中：已登记密钥未出现在记忆体系任一面")
        if args.strict and total2:
            print("❌ strict 模式：Tier2 命中未登记形态 —— 需人工分诊或补登记")

    if total1:
        return 1
    if args.strict and total2:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""**部署副本漂移只读体检** —— 非探针（2026-12-06 · 2026-12-07 扩面）。

⚠⚠⚥ **背景**：restore 事故抹掉 ingest 旗标潜伏 9 小时才被发现 ——
部署仓与上游（canonical）的漂移**此前没有任何机检查面**。本工具补那一面。

每仓问四个面（裁决优先级 dirty > pointer > content > supermodule_pin）：
  - `dirty`             部署工作树有未提交变更（`git status --porcelain` 非空）
  - `pointer_drift`     部署 HEAD ≠ canonical 仓的 origin/main tip
  - `content_drift`     `--check-file` 列出的哨兵文件字节与 canonical main 不等
  - `supermodule_pin_drift` 部署 superroot HEAD 树里的 gitlink pin ≠
                         canonical superroot origin/main 的 pin（⚠ 抓
                         「submodule update 会把仓打回旧版」陷阱）
  - 皆无 → `in_sync`；仓/引用/文件缺失 → `undecidable`
    （⚠ 不可判 ≠ 没漂 —— 读不到的那一格不许折成「一致」）

⚠⚠⚥ **默认仓集不是手写清单**（2026-12-07）：手写清单与实物对不上是本仓
犯过的病（§5.168）。默认改为**自动发现**：扫部署根下两层内含 `.git`
的目录 ⇒ 16 个部署仓全部进面（旧手写清单只盖 3 个 ⇒ omo/omlxc 的真实
指针漂移从没被报过）。

⚠⚠ **不是 git 仓根的路径不许上溯归因**（2026-12-07）：部署根里 superroot
的普通 tree 目录（如 `domain-cartridges`）借 `git -C` 会把 superroot 的
状态归因到该路径 ⇒ 显式 `--repo` 传它 ⇒ `undecidable`（修上溯误判）。

⚠ **superroot 面**（2026-12-07）：`--superroot-face` 附 `superroot` 块：
部署 superroot HEAD vs canonical superroot origin/main（pointer / dirty /
behind 数）＋ 逐 gitlink pin 对比。只读引用，**不 fetch**。

**只读**：只跑 `git status` / `git rev-parse` / `git show` / `git log` /
`git ls-tree` / `git rev-list --count` 读命令 ＋ 读部署工作树文件字节。
不 fetch、不 pull、不改任何仓、不执行被检代码。

**非探针**：命名刻意避开 `*_probe.py` ⇒ 不触发探针登记级联
（探针数仍 13、门禁面仍 41）。只产读数、不判红 —— 退出码恒 0，
判红消费方是 cron / 人。

用法：
    python3 scripts/deploy_drift_audit.py --json
    python3 scripts/deploy_drift_audit.py --json --superroot-face
    python3 scripts/deploy_drift_audit.py --deployed-root ~/.local/opt/omostation/projects \\
        --canonical-root ~/Workspace/projects --repo agora --check-file etc/bos-services.yaml
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bounded_read as _br  # noqa: E402  (唯一合法子进程通道)
from _provenance import provenance  # noqa: E402  (读数出处)

DEFAULT_DEPLOYED_ROOT = "~/.local/opt/omostation/projects"
DEFAULT_CANONICAL_ROOT = "~/Workspace/projects"
DEFAULT_DEPLOYED_SUPERROOT = "~/.local/opt/omostation"
DEFAULT_CANONICAL_SUPERROOT = "~/Workspace"
_DISCOVERY_PATTERNS = ("*/.git", "*/*/.git")  # deployed/<name> 与 <group>/<name>
# 哨兵文件默认映射：每仓盯最常被 restore/手改咬坏的关键文件。
DEFAULT_CHECK_FILES = {
    "agora": ("etc/bos-services.yaml",),
    "cockpit": ("src/cockpit/web/knowledge_indexer.py",),
    "knowledge/kairon": (
        "packages/kos/src/kos/cli/__main__.py",
        "packages/kos/src/kos/web/app.py",
    ),
}


def _git(repo: Path, *args: str) -> _br.CompletedProcess:
    return _br.run_compat(
        ["git", "-C", str(repo), *args], timeout=15, text=True
    )


def _discover_repos(deployed_root: Path) -> list[str]:
    """部署根下两层内含 `.git` 的目录 ⇒ 相对路径排序。

    ⚠ 部署根自身不算（它是 superroot，另走 superroot 面）。
    ⚠ `.git` 是文件还是目录都认——只判存在。
    """
    found: list[str] = []
    for pattern in _DISCOVERY_PATTERNS:
        for gitdir in deployed_root.glob(pattern):
            found.append(gitdir.parent.relative_to(deployed_root).as_posix())
    return sorted(set(found))


def _is_repo_root(path: Path) -> bool:
    """path 是不是**它自己**的 git 仓根（防上溯误归因）。"""
    if not (path / ".git").exists():
        return False
    res = _git(path, "rev-parse", "--show-toplevel")
    if res.returncode != 0:
        return False
    top = (res.stdout or "").strip()
    if not top:
        return False
    try:
        return Path(top).resolve() == path.resolve()
    except OSError:
        return False


def _gitlink_pin(repo: Path, ref: str, rel: str) -> str | None:
    """gitlink pin sha；None=引用/路径读不到；''=该路径非 gitlink。"""
    res = _git(repo, "ls-tree", ref, "--", rel)
    if res.returncode != 0:
        return None
    parts = (res.stdout or "").strip().split()
    if len(parts) >= 3 and parts[0] == "160000":
        return parts[2]
    return ""


def _maybe_supermodule_pin_drift(
    name: str, deployed_superroot: Path, canonical_superroot: Path
) -> str | None:
    """仓粒度 supermodule pin 面；读不到/非 gitlink ⇒ 不判（≠ 没漂）。"""
    rel = f"projects/{name}"
    deployed_pin = _gitlink_pin(deployed_superroot, "HEAD", rel)
    canonical_pin = _gitlink_pin(canonical_superroot, "origin/main", rel)
    if not deployed_pin or not canonical_pin:
        return None  # None(读不到) 或 ''(非 gitlink) 都不判
    if deployed_pin != canonical_pin:
        return "pin_drift"
    return None


def _audit_repo(
    name: str,
    deployed_root: Path,
    canonical_root: Path,
    check_files: list[str],
    deployed_superroot: Path | None = None,
    canonical_superroot: Path | None = None,
) -> dict:
    deployed = deployed_root / name
    canonical = canonical_root / name
    out: dict = {
        "verdict": "undecidable",
        "head_sha": None,
        "upstream_tip": None,
        "dirty_files": None,
        "content_drift_files": None,
        "supermodule_pin": None,
        "log_recent": None,
        "error": None,
    }
    if not deployed.is_dir():
        out["error"] = f"deployed repo missing: {deployed}"
        return out
    if not _is_repo_root(deployed):
        # ⚠ 不是自己的 git 仓根（superroot 里的普通 tree）⇒ 不可判，
        # 不许借 superroot 的 git 命令把状态归因到本路径。
        out["error"] = f"not a git repo root: {deployed}"
        return out
    if not canonical.is_dir():
        out["error"] = f"canonical repo missing: {canonical}"
        return out

    # ── dirty 面 ──
    status = _git(deployed, "status", "--porcelain")
    if status.returncode != 0:
        out["error"] = f"git status failed: {status.stderr}"
        return out
    dirty = [ln.strip() for ln in (status.stdout or "").splitlines() if ln.strip()]
    out["dirty_files"] = dirty

    # ── pointer 面 ──
    head = _git(deployed, "rev-parse", "HEAD")
    tip = _git(canonical, "rev-parse", "refs/remotes/origin/main")
    if head.returncode != 0 or tip.returncode != 0:
        out["error"] = (
            f"rev-parse failed: deployed rc={head.returncode} canonical rc={tip.returncode}"
        )
        return out
    head_sha = (head.stdout or "").strip()
    tip_sha = (tip.stdout or "").strip()
    out["head_sha"] = head_sha
    out["upstream_tip"] = tip_sha
    if head_sha != tip_sha:
        log = _git(deployed, "log", "--oneline", "-5")
        out["log_recent"] = (log.stdout or "").strip().splitlines()

    # ── content 面（哨兵文件字节对比 canonical main）──
    drifted = []
    for rel in check_files:
        blob = _git(canonical, "show", f"refs/remotes/origin/main:{rel}")
        work = deployed / rel
        if blob.returncode != 0:
            drifted.append({"file": rel, "reason": "canonical_main_missing"})
            continue
        if not work.is_file():
            drifted.append({"file": rel, "reason": "deployed_file_missing"})
            continue
        try:
            work_bytes = work.read_bytes()
        except OSError as e:
            drifted.append({"file": rel, "reason": f"deployed_unreadable:{e}"})
            continue
        if work_bytes != (blob.stdout or "").encode("utf-8", "surrogateescape"):
            drifted.append({"file": rel, "reason": "content_differs"})
    out["content_drift_files"] = drifted

    # ── supermodule pin 面（注入了 superroot 才判）──
    pin_drift = None
    if deployed_superroot is not None and canonical_superroot is not None:
        pin_drift = _maybe_supermodule_pin_drift(
            name, deployed_superroot, canonical_superroot
        )
    out["supermodule_pin"] = pin_drift

    # ── verdict（裁决优先级：dirty > pointer > content > supermodule_pin）──
    if dirty:
        out["verdict"] = "dirty"
    elif head_sha != tip_sha:
        out["verdict"] = "pointer_drift"
    elif drifted:
        out["verdict"] = "content_drift"
    elif pin_drift == "pin_drift":
        out["verdict"] = "supermodule_pin_drift"
    else:
        out["verdict"] = "in_sync"
    return out


def _audit_superroot(deployed_superroot: Path, canonical_superroot: Path) -> dict:
    """superroot 面：HEAD vs origin/main ＋ 逐 gitlink pin 对比。只读不 fetch。"""
    out: dict = {
        "verdict": "undecidable",
        "head_sha": None,
        "upstream_tip": None,
        "behind_count": None,
        "dirty_files": None,
        "gitlink_pins": None,
        "error": None,
    }
    if not deployed_superroot.is_dir():
        out["error"] = f"deployed superroot missing: {deployed_superroot}"
        return out
    if not canonical_superroot.is_dir():
        out["error"] = f"canonical superroot missing: {canonical_superroot}"
        return out

    status = _git(deployed_superroot, "status", "--porcelain")
    if status.returncode != 0:
        out["error"] = f"git status failed: {status.stderr}"
        return out
    dirty = [ln.strip() for ln in (status.stdout or "").splitlines() if ln.strip()]
    out["dirty_files"] = dirty

    head = _git(deployed_superroot, "rev-parse", "HEAD")
    tip = _git(canonical_superroot, "rev-parse", "refs/remotes/origin/main")
    if head.returncode != 0 or tip.returncode != 0:
        out["error"] = (
            f"rev-parse failed: deployed rc={head.returncode} canonical rc={tip.returncode}"
        )
        return out
    head_sha = (head.stdout or "").strip()
    tip_sha = (tip.stdout or "").strip()
    out["head_sha"] = head_sha
    out["upstream_tip"] = tip_sha

    behind = _git(deployed_superroot, "rev-list", "--count", f"{head_sha}..{tip_sha}")
    if behind.returncode == 0:
        try:
            out["behind_count"] = int((behind.stdout or "0").strip() or "0")
        except ValueError:
            out["behind_count"] = None

    # ── 逐 gitlink pin 对比（canonical origin/main 的 gitlink 为比对基准）──
    # ⚠ 派生 pin 命中面由 canonical 侧定义；canonical 侧没有的 gitlink
    # 不进比对（读不到 ≠ 漂）。deployed 侧非 gitlink ⇒ 该条 undecidable。
    canonical_tree = _git(canonical_superroot, "ls-tree", "origin/main", "--", "projects/")
    if canonical_tree.returncode != 0:
        out["gitlink_pins"] = None
    else:
        pins = []
        for line in (canonical_tree.stdout or "").splitlines():
            parts = line.split()
            if len(parts) < 4 or parts[0] != "160000":
                continue
            rel = parts[3]  # e.g. projects/agora
            canonical_pin = parts[2]
            deployed_pin = _gitlink_pin(deployed_superroot, "HEAD", rel)
            entry = {
                "path": rel,
                "canonical_pin": canonical_pin,
                "deployed_pin": deployed_pin,
            }
            if deployed_pin is None:
                entry["verdict"] = "undecidable"
            elif deployed_pin == "":
                entry["verdict"] = "undecidable"
                entry["reason"] = "path_is_not_a_gitlink"
            elif deployed_pin != canonical_pin:
                entry["verdict"] = "pin_drift"
            else:
                entry["verdict"] = "in_sync"
            pins.append(entry)
        # 嵌套一层: projects/knowledge/* 也是 gitlink（canonical origin/main 树里）
        nested_tree = _git(
            canonical_superroot, "ls-tree", "origin/main", "--", "projects/knowledge/"
        )
        if nested_tree.returncode == 0:
            for line in (nested_tree.stdout or "").splitlines():
                parts = line.split()
                if len(parts) < 4 or parts[0] != "160000":
                    continue
                rel = parts[3]
                canonical_pin = parts[2]
                deployed_pin = _gitlink_pin(deployed_superroot, "HEAD", rel)
                entry = {
                    "path": rel,
                    "canonical_pin": canonical_pin,
                    "deployed_pin": deployed_pin,
                }
                if deployed_pin is None:
                    entry["verdict"] = "undecidable"
                elif deployed_pin == "":
                    entry["verdict"] = "undecidable"
                    entry["reason"] = "path_is_not_a_gitlink"
                elif deployed_pin != canonical_pin:
                    entry["verdict"] = "pin_drift"
                else:
                    entry["verdict"] = "in_sync"
                pins.append(entry)
        out["gitlink_pins"] = pins

    pin_drifts = [
        e for e in (out["gitlink_pins"] or []) if e.get("verdict") == "pin_drift"
    ]
    if dirty:
        out["verdict"] = "dirty"
    elif head_sha != tip_sha:
        out["verdict"] = "pointer_drift"
    elif pin_drifts:
        out["verdict"] = "supermodule_pin_drift"
    else:
        out["verdict"] = "in_sync"
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="部署副本漂移只读体检 (非探针)")
    parser.add_argument("--deployed-root", default=DEFAULT_DEPLOYED_ROOT)
    parser.add_argument("--canonical-root", default=DEFAULT_CANONICAL_ROOT)
    parser.add_argument("--repo", action="append", dest="repos",
                        help="仓相对路径 (默认: 自动发现部署根下两层内的 git 仓)")
    parser.add_argument("--check-file", action="append", dest="check_files", default=[],
                        help="哨兵文件相对路径 (默认按仓映射)")
    parser.add_argument("--superroot-face", action="store_true",
                        help="附 superroot 面 (superroot HEAD 与 gitlink pin 对比)")
    parser.add_argument("--deployed-superroot", default=DEFAULT_DEPLOYED_SUPERROOT)
    parser.add_argument("--canonical-superroot", default=DEFAULT_CANONICAL_SUPERROOT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    deployed_root = Path(args.deployed_root).expanduser()
    canonical_root = Path(args.canonical_root).expanduser()
    deployed_superroot = Path(args.deployed_superroot).expanduser()
    canonical_superroot = Path(args.canonical_superroot).expanduser()

    if args.repos:
        repos = args.repos
        discovery_used = False
    else:
        repos = _discover_repos(deployed_root)
        discovery_used = True
        if not repos and deployed_root.is_dir():
            print(f"warning: no repos discovered under {deployed_root}", file=sys.stderr)

    results = {}
    for name in repos:
        # CLI --check-file 只对单仓调用有意义；多仓时用默认映射。
        files = list(args.check_files) if (args.check_files and len(repos) == 1) \
            else list(DEFAULT_CHECK_FILES.get(name, ()))
        results[name] = _audit_repo(
            name, deployed_root, canonical_root, files,
            deployed_superroot, canonical_superroot,
        )

    counts: dict[str, int] = {}
    for r in results.values():
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    report = {
        "generated_at": __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds"),
        "discovery_used": discovery_used,
        "repos": results,
        "summary": {"total": len(results), "counts": counts},
        "provenance": provenance(),
    }
    if args.superroot_face:
        report["superroot"] = _audit_superroot(deployed_superroot, canonical_superroot)

    print(json.dumps(report, ensure_ascii=False, indent=2 if not args.json else None))
    # 非探针: 只产读数, 退出码恒 0 (判红消费方是 cron/人)。
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

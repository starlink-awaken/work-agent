#!/usr/bin/env python3
"""**部署副本漂移只读体检** —— 非探针（2026-12-06）。

⚠⚠⚥ **背景**：restore 事故抹掉 ingest 旗标潜伏 9 小时才被发现 ——
三部署仓（agora / cockpit / knowledge-kairon）与上游（canonical）的漂移
**此前没有任何机检查面**。本工具补那一面。

问的是三件事（每仓一个 verdict）：
  - `dirty`          部署工作树有未提交变更（`git status --porcelain` 非空）
  - `pointer_drift`  部署 HEAD ≠ canonical 仓的 origin/main tip
  - `content_drift`  `--check-file` 列出的哨兵文件字节与 canonical main 不等
  - 三者皆无 → `in_sync`；仓/引用/文件缺失 → `undecidable`
    （⚠ 不可判 ≠ 没漂 —— 读不到的那一格不许折成「一致」）

**只读**：只跑 `git status` / `git rev-parse` / `git show` / `git log` 读命令
＋ 读部署工作树文件字节。不 fetch、不 pull、不改任何仓、不执行被检代码。

**非探针**：命名刻意避开 `*_probe.py` ⇒ 不触发探针登记级联
（探针数仍 13、门禁面仍 41）。只产读数、不判红 —— 退出码恒 0，
判红消费方是 cron / 人。

用法：
    python3 scripts/deploy_drift_audit.py
    python3 scripts/deploy_drift_audit.py --json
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
DEFAULT_REPOS = ("agora", "cockpit", "knowledge/kairon")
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


def _audit_repo(name: str, deployed_root: Path, canonical_root: Path,
                check_files: list[str]) -> dict:
    deployed = deployed_root / name
    canonical = canonical_root / name
    out: dict = {
        "verdict": "undecidable",
        "head_sha": None,
        "upstream_tip": None,
        "dirty_files": None,
        "content_drift_files": None,
        "log_recent": None,
        "error": None,
    }
    if not deployed.is_dir():
        out["error"] = f"deployed repo missing: {deployed}"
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

    # ── verdict（裁决优先级：dirty > pointer > content > in_sync）──
    if dirty:
        out["verdict"] = "dirty"
    elif head_sha != tip_sha:
        out["verdict"] = "pointer_drift"
    elif drifted:
        out["verdict"] = "content_drift"
    else:
        out["verdict"] = "in_sync"
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="部署副本漂移只读体检 (非探针)")
    parser.add_argument("--deployed-root", default=DEFAULT_DEPLOYED_ROOT)
    parser.add_argument("--canonical-root", default=DEFAULT_CANONICAL_ROOT)
    parser.add_argument("--repo", action="append", dest="repos",
                        help="仓相对路径 (默认 agora,cockpit,knowledge/kairon)")
    parser.add_argument("--check-file", action="append", dest="check_files", default=[],
                        help="哨兵文件相对路径 (默认按仓映射)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    deployed_root = Path(args.deployed_root).expanduser()
    canonical_root = Path(args.canonical_root).expanduser()
    repos = args.repos or list(DEFAULT_REPOS)

    results = {}
    for name in repos:
        # CLI --check-file 只对单仓调用有意义；多仓时用默认映射。
        files = list(args.check_files) if (args.check_files and len(repos) == 1) \
            else list(DEFAULT_CHECK_FILES.get(name, ()))
        results[name] = _audit_repo(name, deployed_root, canonical_root, files)

    counts: dict[str, int] = {}
    for r in results.values():
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    report = {
        "generated_at": __import__("datetime").datetime.now().astimezone().isoformat(timespec="seconds"),
        "repos": results,
        "summary": {"total": len(results), "counts": counts},
        "provenance": provenance(),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2 if not args.json else None))
    # 非探针: 只产读数, 退出码恒 0 (判红消费方是 cron/人)。
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

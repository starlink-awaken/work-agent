#!/usr/bin/env python3
"""只读扫描资料；仅显式 refresh 时写索引，不运行或解包任何材料。"""

# ruff: noqa: UP017  # This entry point also runs with macOS system Python 3.9.
import argparse
import hashlib
import json
import os
import stat
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

GENERATED = {"README.md", "CATALOG.md", "source-catalog.json"}
REVIEWED = {
    '13fd3c66e0edc8386f76c66621f32ddf191299b1ad4f8af6aacbac3ec8d3ea31': 'BET-Y2Q4-T10-279 compute-i9-01 Phase 0 只读发现（2026-10-29，owner 授权落地 · 本会话产出）',
    'f8269b6362d65f58aad54df04d4b076607dcfbbd4616b50c6f95ff8e2219faf8': 'BET-Y2Q4-T10-279 compute-i9-01 Phase 0/1 提案与阻断登记（2026-10-29，HOLD 状态 · 本会话产出）',
    'a42ae80fbfeb726c76e5fb8f9a12398fd839ab2de0c011b4ff5251207128e49c': '2026-10-25 CST全舰队只读深度检查快照（仓库/本机/探针/对机）；仅只读取证，未授予任何变更',
    'da07238defec15081c764129dce19e1461afd8530b6b0e5c4ae9851dda9cc736': '2026-10-24 CST只读证据：mini omlxc config.toml 三处死引用与 MBP state.db 请求账失血点（1090 次 no_candidate）；仅离线探针与 SSH 只读取数，未动任何配置，当前生产状态UNKNOWN',
    '9b36f5a4abb66497d99ddce44939e4dacfeacb47571fa7b881ac7df7c500673a': '2026-10-20 21:20 CST家庭侧点时盘点；仅审阅历史文档来源和范围，当前在线/隔离/业务状态UNKNOWN，未重新连接现场',
    '80a27d182885d099b7fdaf474939c3a0faf869ed66ebcbd666683d37770076f7': '2026-10-20 19:21 CST仓库点时审计及19:56处置补记；仅历史缺陷与整改来源，当前运行状态UNKNOWN，不授予历史改写或现场操作权限',
    "2c4c801808dcd0571f91e020c69563f0169d333ddfd1842787972198c1db91e5": "织星v3.2.1候选设计包；内容审议非生产验收",
    "b848e0c70e34abb915ab240db0852fc2aaba1320b125afac7f4c07711c672836": "织星v3.3候选设计和参考实现；未授执行权威",
    "bccd113ddb8a0c635d675b09a44af4916b220b7b9720497d5812a79c19f51812": "人本专册正文审议；未逐页版式验收",
    "eaf83033463ce9b27b79d7967773717a03a363c2d2d5badb6517fa4b14cceaa7": "人本PDF沿既有文本副本语义审议；未逐页视觉验收",
    "20b7529398a47500ca6875537d953cb00abc0f4b5567547072d40c04753739a7": "全量PDF沿既有文本副本语义审议；未逐页视觉验收",
    "cd95d84c65e3cee24488da76cd0ee29a3cb7d728b43d91cbef52eb992ffd0844": "家庭节点v3规划包索引与摘要审议；不是部署授权",
    "18c6e3b6de8e903d2324c393e3a6475b284302d125d821c05ffba74393491d26": "UM870历史盘点报告；当前设备状态未重新现场验证",
    '5475ff562c9f5217829675612ff5432962431a7673ab1460a20df6e44bdfda34': '2026-10-21 16:20 CST项目现状核验、Ops Engine v0.2修复验收与2026-10-22第二层出网阻断发现；仅覆盖仓库离线检查、单位实验网只读探活与引擎运行态读数，当前业务与生产状态UNKNOWN，未授予现场变更或生产验收权限',

    '1b288949eebf768f7728dd6c32d3d4fa0432bf1fac0b1a5c861549e95df9d450': 'REP-20261105 异构算力架构总览报告（2026-11-05，七节点探活与架构设计；内容审议非部署授权）',
    'f4e73a4e46b3a028afade16831effce24ad94cde452907c3115c7530e26b57f6': 'REP-20261106 全节点端到端验证测试记分卡（2026-11-06，实机探针与推理验证；测试回执非运行授权）',

    '4b46be0de0240b1ce8f089b88f9a02c36acb5d3872c4b295dc2748aa3b204db5': 'REP-20261106 全节点端到端验证测试记分卡（实测回执；测试结论非运行授权）',
    '2b168c7170f624d103bf108d3df894030bebfe59963eec1a7ae0c645c5429ee2': 'REP-20261107 双 Studio 集群优化报告；审阅文档主张，所列性能/部署状态未逐项复测，不作为现场验收或运行授权',
}


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def category(path):
    return {
        ".zip": "archive", ".pdf": "reading_pdf", ".docx": "reading_docx",
        ".md": "document", ".json": "structured_evidence", ".log": "runtime_log",
        ".txt": "text_evidence",
    }.get(path.suffix.lower(), "unknown")


def credential_candidate(relative_path):
    """只用路径名识别保守排除项，不读取内容来判断是否含秘密。"""
    for part in relative_path.parts:
        name = part.lower()
        if name in {".ssh", ".secrets", "secrets", "credentials", ".aws", ".gnupg"}:
            return True
        if name.startswith(".env") or name.endswith(".env"):
            return True
        if name.startswith("id_") or name.endswith((".key", ".pem", ".p12", ".pfx", ".keystore")):
            return True
        if name in {"credentials.json", "credentials.yaml", "credentials.yml", "secrets.yaml", "secrets.json", "token", ".netrc", ".npmrc", ".pypirc"}:
            return True
    return False


def digest(path):
    result = hashlib.sha256()
    fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("仅对普通来源文件计算摘要")
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def scan(root, materials):
    sources, private = [], []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if rel.parts[0] == "local" and path.name.startswith("catalog-"):
            continue  # 自身运行manifest不属于原始证据，避免递归计数。
        if rel.as_posix() in GENERATED or path.name == ".DS_Store":
            continue
        if path.is_dir() and not path.is_symlink():
            continue
        before = path.lstat()
        kind = "symlink_unread" if path.is_symlink() else category(path)
        if not stat.S_ISREG(before.st_mode) and not path.is_symlink():
            kind = "special_unread"
        is_credential_candidate = credential_candidate(rel)
        if is_credential_candidate:
            kind = "credential_candidate_unread"
        if rel.parts[0] == "local" or is_credential_candidate:
            private.append({
                "relative_path": rel.as_posix(), "bytes": before.st_size,
                "modified_at": datetime.fromtimestamp(before.st_mtime, timezone.utc).isoformat(),
                "classification": kind,
            })
            continue
        sha = digest(path) if stat.S_ISREG(before.st_mode) else None
        after = path.lstat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("来源扫描期间发生变更，请重试")
        matched = [
            {"filename": item["filename"], "sha256": item["sha256"]}
            for item in materials.get("sources", []) if sha and item.get("sha256") == sha
        ]
        sources.append({
            "relative_path": rel.as_posix(), "classification": kind,
            "bytes": before.st_size, "sha256": sha,
            "materials_matches": matched,
            "review_status": "REVIEWED" if sha in REVIEWED else "UNREVIEWED",
            "scope": REVIEWED.get(sha, "未知新增来源，仅建立索引；未审阅、未授权、未证明可信"),
        })
    return sources, private


def render(catalog):
    rows = [
        "# reports 资料导航", "",
        "本页由 `scripts/reports_catalog.py --refresh` 生成。原件仅本地保存，索引不授予执行权限。", "",
        "## 设计、阅读材料与历史盘点", "",
        "| 文件 | 类型 | 审阅状态 | 适用范围 |", "|---|---|---|---|",
    ]
    for source in catalog["sources"]:
        name = source["relative_path"].replace("|", "&#124;").replace("\n", " ")
        rows.append("| `{}` | {} | {} | {} |".format(
            name, source["classification"], source["review_status"], source["scope"]))
    summary = catalog["local_evidence_summary"]
    rows.extend([
        "", "## 本地运行证据", "",
        "快照时间：`{}`；原始证据 **{}** 份。".format(summary["observed_at"], summary["count"]),
        "数量属于此快照；后续新增证据不会自动继承已审阅或通过状态。文件级私有清单位于 ignored 的 `reports/local/catalog-*.json`。",
        "此页不披露原始证据名称、内容或主机配置。当前验收范围为配置/功能，生产准入和业务采纳须独立证据。",
        "", "## 审议与维护", "",
        "- 入口与字段合同见 [README.md](README.md)。",
        "- 版本冲突与原件权威见 [materials/README.md](../materials/README.md)。",
        "- 本轮审计见 [REPORTS_AUDIT_REVIEW.md](../docs/REPORTS_AUDIT_REVIEW.md)。",
        "- `REVIEWED` 只绑定已审阅的SHA与scope；新增/改写内容必须为 `UNREVIEWED`。",
        "- `final`、`pass`、`verify` 文件名不能证明当前事实；未提供时间、版本、范围或oracle时保留未知。",
        "",
    ])
    return "\n".join(rows)


def main():
    repo = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-root", type=Path, default=repo / "reports")
    parser.add_argument("--materials-manifest", type=Path, default=repo / "materials/source-manifest.json")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    root = args.reports_root.resolve()
    if not root.is_dir():
        parser.error("reports-root不是现有目录")
    materials = json.loads(args.materials_manifest.read_text(encoding="utf-8"))
    sources, private = scan(root, materials)
    output = repo / "reports"
    catalog_path = output / "source-catalog.json"
    if args.refresh and catalog_path.exists():
        previous = json.loads(catalog_path.read_text(encoding="utf-8"))
        known = {item["relative_path"] for item in previous.get("sources", [])}
        available = {item["relative_path"] for item in sources}
        if known - available:
            raise ValueError("已有来源缺失；不能在无原件副本上缩减权威索引")
    if args.check:
        if not catalog_path.exists():
            print("FAIL: 尚无source-catalog，请显式--refresh")
            return 1
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        if catalog.get("schema") != "reports-source-catalog/v1" or catalog.get("sources") != sources:
            print("FAIL: 公开来源发生变更或未收录；请审议后--refresh")
            return 1
        if (output / "CATALOG.md").read_text(encoding="utf-8") != render(catalog):
            print("FAIL: CATALOG与catalog不一致")
            return 1
        print(f"PASS: 公开来源与导航一致；当前local数量{len(private)}（动态增量不改变检查结论）")
        return 0
    observed = timestamp()
    catalog = {
        "schema": "reports-source-catalog/v1", "observed_at": observed,
        "scope": "材料审议与配置/功能证据索引；非生产验收",
        "sources": sources,
        "local_evidence_summary": {
            "observed_at": observed, "count": len(private),
            "classifications": dict(sorted(Counter(x["classification"] for x in private).items())),
            "excludes": "catalog-*.json generated private manifests",
        },
    }
    if output.is_symlink():
        raise ValueError("输出目录不能为符号链接")
    output.mkdir(parents=True, exist_ok=True)
    local = output / "local"
    if local.is_symlink():
        raise ValueError("私有输出目录不能为符号链接")
    local.mkdir(mode=0o700, exist_ok=True)
    local.chmod(0o700)
    manifest_path = local / ("catalog-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    # exclusive create；raw内容不读、不哈希、不输出。
    manifest_fd = os.open(str(manifest_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(manifest_fd, "w", encoding="utf-8") as stream:
        json.dump({"schema": "reports-private-metadata/v1", "observed_at": observed,
                   "records": private}, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "CATALOG.md").write_text(render(catalog), encoding="utf-8")
    print("REFRESH: 公开来源{}份；local快照{}份；未知来源{}份".format(
        len(sources), len(private), sum(x["review_status"] == "UNREVIEWED" for x in sources)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError):
        print("FAIL: 来源缺失/变动或索引格式无效；未输出原始内容", file=sys.stderr)
        sys.exit(1)

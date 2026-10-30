#!/usr/bin/env python3
# kems reflux 共享层：域遍历 + 条目展平 + 已裁决名单（candidates/accept 共用，单一实现）。
# ⚠ id 兜底用 md5 摘要而非 hash()——后者每进程随机化，同一条目两次运行会生成不同 id，
#   导致 accept 匹配失败与名单去重失效（2026-10-30 simplify 时修）。
import hashlib
import pathlib

import yaml

KEMS = pathlib.Path.home() / ".kems-pilot"
REFLUX = KEMS / "reflux"
ADJUDICATED = REFLUX / "_adjudicated.txt"  # 已裁决 id 名单（append-only，行格式：id\tdate\tverdict）
SENSITIVE_DOMAIN_PREFIXES = ("work-",)  # unit-restricted 域不进周审（回流从 internal 域起步）


def iter_entries() -> "iter[dict]":
    """展平所有（默认非敏感）域的 instances 条目，附 _domain/_kind。"""
    for dom_dir in sorted((KEMS / "domains").iterdir()):
        if dom_dir.name.startswith(SENSITIVE_DOMAIN_PREFIXES):
            continue  # unit-restricted 域不进清单
        yield from _iter_domain_entries(dom_dir)


def _iter_domain_entries(dom_dir: pathlib.Path):
    inst_file = dom_dir / "instances.yaml"
    if not inst_file.is_file():
        return
    data = yaml.safe_load(inst_file.read_text(encoding="utf-8")) or {}
    domain = data.get("_domain_meta", {}).get("id", dom_dir.name)
    for kind, items in (data.get("instances") or {}).items():
        for it in items or []:
            if not isinstance(it, dict):
                continue
            entry = dict(it)
            entry["_domain"] = domain
            entry["_kind"] = kind
            entry.setdefault(
                "id",
                f"{domain}-{kind}-"
                + hashlib.md5(str(it.get("title") or "").encode()).hexdigest()[:8],
            )
            yield entry


def adjudicated_ids() -> set[str]:
    if not ADJUDICATED.exists():
        return set()
    return {l.split("\t")[0]
            for l in ADJUDICATED.read_text(encoding="utf-8").splitlines() if l.strip()}

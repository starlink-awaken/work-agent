#!/usr/bin/env python3
# kems 周审 accept 写方（干跑脚手架，2026-10-30）：
#   --accept <id> [<id>...] 把候选写进「预览目录」reflux/preview/<域>/...
#   并把 id 追加进 _adjudicated.txt（append-only）。
#   ⚠ 预览目录不是 _knowledge/：正式落知识层要等人审预览产物（首周审后按实际形态接线）。
# 安全边界：绝不写 ~/Documents；只写 ~/.kems-pilot/reflux/。
import argparse
import datetime as dt
import pathlib
import sys

import yaml

KEMS = pathlib.Path.home() / ".kems-pilot"
REFLUX = KEMS / "reflux"
ADJUDICATED = REFLUX / "_adjudicated.txt"


def find_instance(id_: str) -> dict | None:
    for dom_dir in sorted((KEMS / "domains").iterdir()):
        f = dom_dir / "instances.yaml"
        if not f.is_file():
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        domain = data.get("_domain_meta", {}).get("id", dom_dir.name)
        for kind, items in (data.get("instances") or {}).items():
            for it in items or []:
                if isinstance(it, dict) and it.get("id") == id_:
                    it.setdefault("_domain", domain)
                    it.setdefault("_kind", kind)
                    return it
    return None


def render_md(it: dict) -> str:
    return f"""---
id: {it.get('id')}
kind: {it.get('_kind')}
domain: {it.get('_domain')}
date: {it.get('date', '')}
source: {it.get('source', '')}
reflux: kems-weekly-adjudication
reflux_at: {dt.date.today().isoformat()}
---

# {it.get('title', '')}

{it.get('note', '')}
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--accept", nargs="+", required=True, help="候选 id（来自周审清单）")
    args = ap.parse_args()

    preview = REFLUX / "preview"
    preview.mkdir(parents=True, exist_ok=True)
    ok, miss = [], []
    for id_ in args.accept:
        it = find_instance(id_)
        if not it:
            miss.append(id_)
            continue
        dom_dir = preview / it["_domain"]
        dom_dir.mkdir(parents=True, exist_ok=True)
        out = dom_dir / f"{id_}.md"
        out.write_text(render_md(it), encoding="utf-8")
        with ADJUDICATED.open("a", encoding="utf-8") as fh:
            fh.write(f"{id_}\t{dt.date.today().isoformat()}\taccept\n")
        ok.append(str(out.relative_to(REFLUX)))
    for p in ok:
        print(f"ACCEPTED → reflux/{p}")
    for m in miss:
        print(f"MISSING  → {m}", file=sys.stderr)
    print(f"（预览目录，非 _knowledge/ —— 正式落知识层待首周审后接线）")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())

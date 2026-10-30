#!/usr/bin/env python3
# 生成 kems 周审回灌候选清单（方案 B，2026-10-30 拍板）：
#   扫 ~/.kems-pilot/domains/*/instances.yaml，筛「有实体值」的条目（标题非占位），
#   与已裁决名单（_adjudicated.txt）差集 → 周审清单 md（人逐条裁决的唯一入口）。
#   裁决动作：人把清单里的 id 行标记 ✅（或用 --accept），accept 的 id 由
#   kems_reflux_write.py 落 _knowledge/（下一步实现；本脚本只出清单，零写入）。
# 安全边界：只读 instances + 写一份清单到 ~/.kems-pilot/reflux/；绝不碰 ~/Documents。
import argparse
import datetime as dt
import pathlib
import sys

import yaml  # PyYAML（调度环境已验证可用）

KEMS = pathlib.Path.home() / ".kems-pilot"
REFLUX = KEMS / "reflux"
ADJUDICATED = REFLUX / "_adjudicated.txt"  # 已裁决 id 名单（append-only）


SENSITIVE_DOMAIN_PREFIXES = ("work-",)  # unit-restricted 域不进周审清单（回流从 internal 域起步）

def collect_candidates() -> list[dict]:
    out = []
    for dom_dir in sorted((KEMS / "domains").iterdir()):
        if dom_dir.name.startswith(SENSITIVE_DOMAIN_PREFIXES):
            continue  # unit-restricted 域不进清单
        inst_file = dom_dir / "instances.yaml"
        if not inst_file.is_file():
            continue
        data = yaml.safe_load(inst_file.read_text(encoding="utf-8")) or {}
        domain = data.get("_domain_meta", {}).get("id", dom_dir.name)
        for kind, items in (data.get("instances") or {}).items():
            for it in items or []:
                if not isinstance(it, dict):
                    continue
                title = str(it.get("title") or "").strip()
                if not title or title.startswith(("TODO", "PLACEHOLDER", "占位")):
                    continue
                out.append({
                    "id": it.get("id") or f"{domain}-{kind}-{abs(hash(title)) % 9999}",
                    "domain": domain, "kind": kind, "title": title[:60],
                    "source": it.get("source") or "", "date": it.get("date") or "",
                })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--max", type=int, default=30, help="清单上限（默认 30，周审量控）")
    args = ap.parse_args()

    done = set()
    if ADJUDICATED.exists():
        done = {l.split("\t")[0] for l in ADJUDICATED.read_text().splitlines() if l.strip()}

    cands = [c for c in collect_candidates() if c["id"] not in done]
    REFLUX.mkdir(parents=True, exist_ok=True)
    week = dt.date.today().strftime("%G-W%V")
    out_path = REFLUX / f"weekly-{week}.md"

    lines = [f"# kems 周审回灌候选（{week}）", "",
             f"> 待裁决 {len(cands)} 条（已裁决 {len(done)} 条在 _adjudicated.txt）。",
             "> 裁决方式：审阅后在 `--accept <id>` 里逐条放行；accept 的才落 `_knowledge/`。",
             "> ⚠ 敏感域（unit-restricted）条目默认**不进**本清单——回流以 internal 域为起点。", ""]
    for c in cands[: args.max]:
        lines.append(f"- [ ] `{c['id']}` · {c['domain']}/{c['kind']} · {c['title']} · src={c['source']}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"候选 {len(cands)} 条 → {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

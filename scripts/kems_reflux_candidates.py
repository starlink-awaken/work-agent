#!/usr/bin/env python3
# 生成 kems 周审回灌候选清单（方案 B，2026-10-30 拍板）：
#   与已裁决名单差集 → 周审清单 md（人逐条裁决的唯一入口）。
#   accept 动作见 kems_reflux_accept.py。
# 安全边界：只写 ~/.kems-pilot/reflux/；绝不碰 ~/Documents。
# 遍历/展平/名单读共享 kems_reflux_common（单一实现）。
import argparse
import datetime as dt
import sys

import kems_reflux_common as C


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--max", type=int, default=30, help="清单上限（默认 30，周审量控）")
    args = ap.parse_args()

    done = C.adjudicated_ids()
    cands = [
        {"id": it["id"], "domain": it["_domain"], "kind": it["_kind"],
         "title": str(it.get("title") or "").strip()[:60],
         "source": it.get("source") or ""}
        for it in C.iter_entries()
        if str(it.get("title") or "").strip()
        and not str(it.get("title") or "").startswith(("TODO", "PLACEHOLDER", "占位"))
        and it["id"] not in done
    ]

    C.REFLUX.mkdir(parents=True, exist_ok=True)
    week = dt.date.today().strftime("%G-W%V")
    out_path = C.REFLUX / f"weekly-{week}.md"
    lines = [
        f"# kems 周审回灌候选（{week}）", "",
        f"> 待裁决 {len(cands)} 条（已裁决 {len(done)} 条在 _adjudicated.txt）。",
        "> 裁决方式：审阅后用 `kems_reflux_accept.py --accept <id>` 逐条放行。",
        "> ⚠ 敏感域（unit-restricted）条目默认不进本清单——回流以 internal 域为起点。", "",
    ]
    lines += [f"- [ ] `{c['id']}` · {c['domain']}/{c['kind']} · {c['title']} · src={c['source']}"
              for c in cands[: args.max]]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"候选 {len(cands)} 条 → {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

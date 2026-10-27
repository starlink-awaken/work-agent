#!/usr/bin/env python3
# 清理 CARDS md 视图的孤儿：带 cards generate 生成标记、但 SSOT 已无对应行的 md 文件。
# 安全边界：只删「带生成标记」的（手写卡/README 永不删）；干跑默认，--apply 才真删；删除前留名册。
import argparse
import pathlib
import sqlite3
import sys

MARK = "此文件由 `cards generate`"
DB = pathlib.Path.home() / "Workspace/data/cards/cards.db"
VIEW = pathlib.Path.home() / "Documents/@驾驶舱/CARDS"
LOG = VIEW / "_pruned-orphans.txt"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="真删（默认只列出）")
    ap.add_argument("--view", type=pathlib.Path, default=VIEW)
    ap.add_argument("--db", type=pathlib.Path, default=DB)
    args = ap.parse_args()

    conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    live = {r[0] for r in conn.execute("SELECT id FROM cards")}
    conn.close()

    orphans = []
    for md in sorted(args.view.rglob("*.md")):
        if md.name == "README.md" or md.name.startswith("_"):
            continue
        try:
            head = md.read_text(encoding="utf-8", errors="replace")[:2000]
        except OSError:
            continue
        if MARK not in head:
            continue  # 手写卡不碰
        if md.stem not in live:
            orphans.append(md)

    if not orphans:
        print("孤儿 0 个；视图与 SSOT 一致")
        return 0
    for md in orphans:
        print(("DELETED " if args.apply else "WOULD-DELETE ") + str(md.relative_to(args.view)))
    if args.apply:
        with LOG.open("a", encoding="utf-8") as fh:
            for md in orphans:
                fh.write(f"{md.stem}\t{md}\n")
        for md in orphans:
            md.unlink()
        print(f"已删 {len(orphans)} 个（名册追加至 {LOG.name}）")
    else:
        print(f"共 {len(orphans)} 个孤儿（干跑；--apply 真删）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# 调度链健康守卫：cards/kems 两条每日 cron 的产物新鲜度机检 + crontab 完全重复条目机检。
# 判据一：kems-daily.log 与 cards-daily.log 的 mtime 距今 ≤ 30h（每日任务 + 6h 宽限）；
# 超期即 Bark 推送 + 非零退出（「守卫不跑没人看见」是 §5.77 的教训——本守卫自己也挂 cron）。
# 判据二：`crontab -l` 里【完全相同】的条目行（忽略空行与注释行）每条只报一次并给出现次数；
# 有重复即 Bark 推送 + 退出码 2；无重复通过。
# ⚠ 四态不许折：crontab【读不到】⇒ 只报「不可判」（WARN）并继续 ——
#   ⚠ 不许折成「无重复」（那是假的通过），也不许折成「坏了」（那会误报停跑）。
import pathlib
import subprocess
import sys

import _bounded_read as _br
import time

LOGS = {
    "kems-daily.log": pathlib.Path.home() / ".local/log/kems-daily.log",
    "cards-daily.log": pathlib.Path.home() / ".local/log/cards-daily.log",
}
STALE_HOURS = 30
PUSH = pathlib.Path.home() / "Project/work-agent/scripts/push_alert.sh"
CRONTAB_TIMEOUT = 15


def cron_duplicate_lines(text: str):
    """（纯函数 ⇒ 好测）返回 [(行, 次数)]：完全相同且出现 >1 次的有效 cron 条目。

    ⚠ 空行与注释行（`#` 开头）不计入 —— 它们重复没有意义。
    ⚠ 比较前先 strip ⇒ 行首尾空白不同仍算【同一条目】的重复。
    ⚠ 只报【完全相同】的行 ⇒ 不同计划但同命令不算重复（那是两件事，不是重复条目）。
    """
    counts: dict[str, int] = {}
    order: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line not in counts:
            counts[line] = 0
            order.append(line)
        counts[line] += 1
    return [(line, counts[line]) for line in order if counts[line] > 1]


def read_crontab():
    """有界地读 `crontab -l` ⇒ **(status, text)**。

    status ∈ `OK`（读到） / `EMPTY`（该用户没有 crontab） / `TIMEOUT` / `FAILED`。
    ⚠ 读不到 ≠ 坏了 ⇒ 调用方不许把 `TIMEOUT`/`FAILED` 折成「无重复」。
    """
    try:
        proc = _br.run_compat(["crontab", "-l"], timeout=CRONTAB_TIMEOUT, text=True)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "crontab -l 超时（%ss）" % CRONTAB_TIMEOUT
    except OSError as exc:
        return "FAILED", "crontab -l 起不来：%s" % (exc,)
    if proc.returncode != 0:
        err = (proc.stderr or "").strip()
        if "no crontab" in err.lower():
            return "EMPTY", ""
        return "FAILED", err or ("crontab -l 退出码 %s" % proc.returncode)
    return "OK", proc.stdout or ""


def main(crontab_text=None) -> int:
    """`crontab_text` 只给自测用（喂合成文本）⇒ 生产路径永远读真实 crontab。

    ⚠ 本守卫**只读**：不写 crontab、不改任何配置。
    """
    now = time.time()
    stale = []
    for name, p in LOGS.items():
        if not p.exists():
            stale.append(f"{name}: 日志不存在（任务从未跑过）")
            continue
        age_h = (now - p.stat().st_mtime) / 3600
        if age_h > STALE_HOURS:
            stale.append(f"{name}: {age_h:.0f}h 未更新（阈值 {STALE_HOURS}h）")

    if crontab_text is None:
        cron_status, cron_body = read_crontab()
    else:
        cron_status, cron_body = "OK", crontab_text

    dup_lines = cron_duplicate_lines(cron_body) if cron_status == "OK" else []

    # ⚠ 失败项 = (输出前缀, 推送标题, 推送正文) ⇒ 打印与推送用同一份事实。
    problems = []
    if stale:
        problems.append(("SCHED_STALE", "调度链停跑告警", "; ".join(stale)))
    if dup_lines:
        problems.append((
            "SCHED_CRON_DUP", "调度链重复条目告警",
            "; ".join("%s（出现 %d 次）" % (line, n) for line, n in dup_lines),
        ))
    if problems:
        for prefix, _title, msg in problems:
            print(f"{prefix}: {msg}")
        if PUSH.exists():
            for _prefix, title, msg in problems:
                _br.run_compat([str(PUSH), title, msg], timeout=30)
        return 2

    for name, p in LOGS.items():
        print(f"OK {name}: {((now - p.stat().st_mtime) / 3600):.1f}h 前更新")
    if cron_status == "OK":
        print("OK crontab: 无重复条目")
    elif cron_status == "EMPTY":
        print("OK crontab: 该用户没有 crontab（无重复条目）")
    else:
        # ⚠ 不可判 ≠ 通过：明说没读到，不假装判过。
        print(f"WARN crontab: 读不到，重复检测不可判（{cron_body}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

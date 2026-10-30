#!/usr/bin/env python3
# 调度链健康守卫：cards/kems 两条每日 cron 的产物新鲜度机检。
# 判据：kems-daily.log 与 cards-daily.log 的 mtime 距今 ≤ 30h（每日任务 + 6h 宽限）；
# 超期即 Bark 推送 + 非零退出（「守卫不跑没人看见」是 §5.77 的教训——本守卫自己也挂 cron）。
import pathlib
import subprocess
import sys
import time

LOGS = {
    "kems-daily.log": pathlib.Path.home() / ".local/log/kems-daily.log",
    "cards-daily.log": pathlib.Path.home() / ".local/log/cards-daily.log",
}
STALE_HOURS = 30
PUSH = pathlib.Path.home() / "Project/work-agent/scripts/push_alert.sh"


def main() -> int:
    now = time.time()
    stale = []
    for name, p in LOGS.items():
        if not p.exists():
            stale.append(f"{name}: 日志不存在（任务从未跑过）")
            continue
        age_h = (now - p.stat().st_mtime) / 3600
        if age_h > STALE_HOURS:
            stale.append(f"{name}: {age_h:.0f}h 未更新（阈值 {STALE_HOURS}h）")
    if stale:
        msg = "; ".join(stale)
        print(f"SCHED_STALE: {msg}")
        if PUSH.exists():
            subprocess.run([str(PUSH), "调度链停跑告警", msg],
                           capture_output=True, timeout=30)
        return 2
    for name, p in LOGS.items():
        print(f"OK {name}: {((now - p.stat().st_mtime) / 3600):.1f}h 前更新")
    return 0


if __name__ == "__main__":
    sys.exit(main())

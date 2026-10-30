#!/usr/bin/env python3
# 周裁决进度守卫：本周合格 episode < 3 则 Bark 推送（北极星周达标口径）。
# 判据复用 goal_vision_probe 的台账查询（只读 mode=ro；合格=12 段链完整，源码推导口径）。
import datetime as dt
import pathlib
import sqlite3
import subprocess
import sys

DB = pathlib.Path.home() / "Workspace/runtime/omo/event-ledger.sqlite3"
PUSH = pathlib.Path.home() / "Project/work-agent/scripts/push_alert.sh"
LEG = {"SignalObserved.v1", "RoleContextAssigned.v1", "ResponsibilityLinked.v1",
       "DecisionProposed.v1", "HumanAdjudication.v1", "MandateGranted.v1",
       "ActionSucceeded.v1", "EvidenceRecorded.v1", "OutcomeObserved.v1",
       "AdjudicationRecorded.v1", "MemoryCandidateProposed.v1", "EpisodeClosed.v1"}
WEEKLY_NEED = 3


def qualifying_this_week() -> int:
    monday = (dt.date.today() - dt.timedelta(days=dt.date.today().weekday())).isoformat()
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = list(con.execute(
        "SELECT episode_id, event_type, occurred_at FROM event_log"
        " WHERE occurred_at >= ?", (monday,)))
    con.close()
    chains: dict[str, set[str]] = {}
    for eid, etype, _ts in rows:
        if etype in LEG:
            chains.setdefault(str(eid), set()).add(etype)
    return sum(1 for s in chains.values() if LEG <= s)


def main() -> int:
    n = qualifying_this_week()
    print(f"本周合格裁决: {n} / {WEEKLY_NEED}")
    if n < WEEKLY_NEED:
        if PUSH.exists():
            subprocess.run([str(PUSH), "周裁决进度",
                            f"本周合格裁决 {n}/{WEEKLY_NEED}，按 runbook 补 {WEEKLY_NEED-n} 次"],
                           capture_output=True, timeout=30)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

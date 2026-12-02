# C08 unified observation correlation contract — read-only review

**Scope.** Review limited to the C08 contract proposal and U08/progress additions in `docs/architecture/infrastructure-landscape/EVIDENCE_AND_SCENARIOS.md` and `tasks/PROGRESS.md`. The reviewer made no changes to either reviewed target; this report is the required review artifact.

**Evidence inspected.**

- `.omo/evidence/c08-runtime-observation-check-20261106T172124Z.json` (`0600`): 9 rows; LaunchAgent `DRIFT=3`, `INTACT=1`; crontab `UNJUDGEABLE=5`; audit `2026-11-06T17:21:24Z`; snapshot `11:44:25Z`; no SSH measurement; scheduler result `UNJUDGEABLE`.
- `.omo/evidence/fib02-fib03-live-recheck-20261106T165816Z.json` (`0600`): the four reported log mtimes, the brief revision/timestamps, Dashboard connection refusal, and its explicit limitation that mtime proves neither producer stop nor cause.
- `.omo/evidence/phase4-live-recheck-20261107T0022Z.json` (`0600`): the second Dashboard connection-refused sample.
- Current `scripts/daily_readings.py` / `tests/test_daily_readings.py`: the runtime snapshot registry entry currently passes `--json --no-ssh` and its contract assertion requires that tuple.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None.

## Review conclusions

The factual assertions in U08 and the corresponding progress entry match the read-only receipts. They retain their measurement and causality boundaries: the two refused Dashboard samples are not generalized to sustained downtime; logfile mtime is not promoted to a producer/event receipt; and the absence of a common trace identifier is retained. The text correctly distinguishes the historical receipt's earlier registry argument (`--json`) from the current registry state (`--json --no-ssh`).

The proposal is unambiguously labelled **target, not implemented**. It preserves original writers and explicitly rejects a new event database, fact writer, task ledger, and dispatcher. The five gates cover the requested Node/Service/Data/Outcome separation; `observed_at`, source/ingest/generated/copied time and TTL; stale/missing/read failure/unknown states; owner-defined de-duplication; and the rule that HTTP 200, file existence, or mtime cannot establish business success. The continuing scheduler state is accurately retained as `UNJUDGEABLE`.

## Skill-perspective check

The requested `remove-ai-slops` and `programming` skills are not available in the supplied skill catalog or filesystem skill roots, so their documents could not be loaded. Applied their requested review criteria directly: this documentation-only scope adds no production parsing, normalization, abstraction, or implementation-mirroring tests; it does not contain deletion-only, tautological, or brittle prompt tests. No violation identified.

## Verdict

- `codeQualityStatus`: `CLEAR`
- `recommendation`: `APPROVE`
- `blockers`: none

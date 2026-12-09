# Network health integration — code review

Scope: read-only review of `/Users/xiamingxing/Project/fleet-ops-worktrees/2026-12-06-network-health-integrated`, compared with `f6a1ca5`. Reviewed the complete diff in `tools/cycle.sh`, `tools/service_health.py`, `tools/service_health_monitor.py`, and `tests/test_service_health_monitor.py`. No tests, deployments, production hosts, or configuration were run or changed during this review.

## Verdict

- `codeQualityStatus`: **BLOCK**
- `recommendation`: **REQUEST_CHANGES**

## Findings

### HIGH — the scheduled first-run state directory is normally rejected by the new monitor

`tools/cycle.sh:13` creates `$STATE` with plain `mkdir -p`. Under the normal launchd shell umask this creates a `0755` directory. The new monitor is then invoked against `$STATE/service-health.json` at `tools/cycle.sh:94-96`. `_secure_parent()` ultimately requires that the output parent be owned by the user and have no group/other bits (`parent.st_mode & 0o077`) at `tools/service_health_monitor.py:61-64`. Thus a fresh (or existing standard `0755`) Fleet Ops state directory makes the scheduled monitor exit `UNREADABLE` before it can sample or reconcile.

The tests pre-create their successful parent as `0700` (`tests/test_service_health_monitor.py:73-80`) and do not exercise the actual cycle/bootstrap path. Make the state-directory ownership/mode contract explicit and established before the monitor runs, or choose an already-private dedicated state parent; add a regression covering a freshly initialized cycle state directory.

### HIGH — a syntactically valid but malformed pending receipt can permanently freeze future sampling

`_load_receipt()` validates only that `snapshot.endpoints` is a dictionary (`tools/service_health_monitor.py:119-128`). During reconciliation, `result_by_id.get(endpoint_id, {}).get("checks", {})` assumes each endpoint value is a mapping (`tools/service_health_monitor.py:160`). A receipt such as `{"endpoints":{"dns-a":null}}`, or a non-mapping row for any registered ID, raises `AttributeError`.

If this occurs in the pending-recovery branch (`tools/service_health_monitor.py:194-199`), no completion receipt is written and every subsequent cycle retries the same malformed receipt before sampling, so service-health collection remains stuck. `main()` also does not catch `AttributeError` (`tools/service_health_monitor.py:220-224`), producing an unstructured traceback rather than the declared `UNREADABLE` result. Validate endpoint rows before accessing `.get`, quarantine/mark an invalid receipt as recoverably unreadable, and ensure a malformed recovery record cannot block new observations indefinitely. Add a test for an on-disk pending receipt with an invalid endpoint row.

### LOW — the cycle integration test mirrors formatting rather than the behavior contract

`tests/test_service_health_monitor.py:27-34` asserts an exact multi-line shell fragment, including indentation and line continuations. It will fail on harmless shell formatting changes yet does not prove that the monitor can run with `python -I` or that the selected state directory satisfies the monitor's private-state contract. Prefer a small behavior-oriented test using a temporary state/config environment (or a less formatting-sensitive assertion) and add direct isolated-entrypoint coverage.

## Positive observations

- The local `tools` bootstrap at `tools/service_health.py:19-25` and `tools/service_health_monitor.py:17-25` is a minimal, explicit fix for sibling imports under `python -I`; it does not re-enable `PYTHONPATH` or user-site imports.
- Snapshot replacement is atomic and fsynced; target/parent symlink and permission checks are deliberate (`tools/service_health_monitor.py:30-93`).
- The pending receipt is written before reconciliation and is replayed before a new sample (`tools/service_health_monitor.py:194-205`), which is the right ordering for interruption recovery.
- The tests cover missing checks, retirement resolution, alert-delivery failure, symlink attacks, and an interrupted reconcile. They do not cover the two failure paths above.

## Skill-perspective check

The requested `remove-ai-slops` and `programming` skills are not installed or listed in this session (`/Users/xiamingxing/.codex/skills/remove-ai-slops/SKILL.md` and `.../programming/SKILL.md` are absent), so their documented perspectives were applied manually. The diff does not add prompt-style tests, untyped escape hatches, or needless production parsing for the stated goal. The exact shell-fragment test is implementation-mirroring/brittle (LOW); the more consequential gaps are the untested state bootstrap contract and malformed-receipt recovery (HIGH).

## Blockers before approval

1. Establish and verify a private writable state parent in the actual cycle/bootstrap path, including a fresh-install regression test.
2. Make malformed pending receipts recoverable so they cannot indefinitely prevent new sampling; emit the documented structured failure state and add coverage.

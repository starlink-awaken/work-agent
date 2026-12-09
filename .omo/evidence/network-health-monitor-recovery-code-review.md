# Code review: network health monitor recovery (final re-review, corrected test)

Scope: the revised pending-reconcile receipt/replay and ancestor-path hardening in
`/Users/xiamingxing/Project/fleet-ops-worktrees/2026-12-06-network-health-cycle`.

## Verdict

- `codeQualityStatus`: **CLEAR**
- `recommendation`: **APPROVE**
- `blockers`: none

## Findings

### CRITICAL

None.

### HIGH

None. The former sampling-freeze fault is resolved: a pending receipt is replayed
at `tools/service_health_monitor.py:187-192`, then fresh observation and output
persistence continue unconditionally at `:194-200`. Delivery failure remains in
the combined report, while `notify.send` remains the durable per-alert retry
mechanism.

### MEDIUM

None.

### LOW

None.

## Review notes

- Pending evidence is persisted before reconciliation (`:196`). A crash before or
  during reconciliation leaves replayable evidence; a crash during the atomic
  final `complete` write leaves the pending receipt and triggers replay.
- `reconcile` now resolves notifier defaults at call time (`:139-144`), making
  real notifier behavior patchable in tests rather than captured at definition.
- The symlink exception is limited to root-owned `/tmp` and `/var` (`:36-43`),
  whose resolved targets still undergo directory/owner/mode checks (`:44-48`).
  Arbitrary symlink ancestors remain rejected.
- The delivery-failure regression test uses real `reconcile` with injected
  notify behavior and proves a new sample updates the persisted output
  (`tests/test_service_health_monitor.py:146-173`). The interruption test covers
  the crash/replay boundary (`:121-151`).
- The cycle contract test now matches the complete two-line shell invocation
  (`tests/test_service_health_monitor.py:27-34`), including both the M4-proven
  `--trust-dir "$STATE/service-health-trust"` and the output path. It also rejects
  the former `$CONF/service-trust` route. This protects the complete command,
  rather than merely matching a token on one continued shell line.

## Verification

- `/opt/homebrew/bin/python3.13 -B -m unittest tests.test_service_health_monitor`:
  **12 passed**.
- `/opt/homebrew/bin/python3.13 -B -m py_compile tools/service_health_monitor.py`:
  **passed**.
- `bash -n tools/cycle.sh`: **passed**.
- `git diff --check`: **passed**.
- Executor evidence reports targeted tests **24 passed**, full `make test`
  **705 passed, 1 skipped**, and `make check` passed.

## Skill-perspective check

The requested `remove-ai-slops` and `programming` skills were unavailable in the
supplied catalog and local skill roots, so their stated criteria were applied
manually. The revised tests exercise concrete failure/recovery behavior rather
than deletion-only, tautological, or implementation-constant assertions. The
receipt and bounded alias handling are necessary to the goal; no needless parsing,
abstraction, or untyped escape hatch was found in the reviewed scope.

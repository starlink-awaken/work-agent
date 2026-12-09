# Code review: network health cycle (final staged re-review)

## Scope and evidence

- Read-only staged candidate: `/Users/xiamingxing/Project/fleet-ops-worktrees/2026-12-06-network-health-cycle`, branch `codex/network-health-cycle-20261206`, current HEAD `5e3995d`.
- Reviewed the complete staged diff: `tools/cycle.sh`, `tools/service_health_monitor.py`, and `tests/test_service_health_monitor.py` (227 additions).
- `git diff --cached --check` is clean. All three files are staged; no required implementation file remains untracked.
- The executor reports 19 directed tests and `sh -n` passed. They were not rerun in this read-only review. No deployment, restart, or live cycle was run.
- Skill-perspective check: the required `remove-ai-slops` and `programming` skills are unavailable in the supplied catalog/local roots. Their stated criteria were applied manually. No deletion-only, tautological, implementation-mirroring, or needless parsing/abstraction issue was found.

## Re-verified outcome

- The hook is only reachable on the M4 authoritative hub (`ME=unit-mac-03` and `HUB=unit-mac-03`) at `tools/cycle.sh:93-96`; non-owner hubs cannot create competing snapshots or alert mutations.
- The M4 hook now uses the existing known-good launchd interpreter, `/opt/homebrew/bin/python3.13 -I -B`, rather than the explicitly unreliable `uv` path (`tools/cycle.sh:45-50,94`).
- The delivery receipt contract is correctly consumed: `delivery_status == "failed"` produces `ALERT_DELIVERY_FAILED` and a nonzero exit (`tools/service_health_monitor.py:95-97,130-132`).
- Missing checks remain `unknown` and do not resolve stored endpoint alerts; retired endpoints resolve known stable keys (`:69-100`).
- Snapshot writing rejects non-private/symlinked parents and output files, writes a `0600` temporary file, fsyncs it, atomically replaces the destination, then fsyncs the parent directory (`:23-52`). The snapshot is persisted before alert reconciliation (`:111-114`), so a total probe/snapshot failure does not clear endpoint alerts.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

1. **A mid-reconcile state-store exception is not explicitly replay-marked.**

   - Location: `tools/service_health_monitor.py:113-114,92-98`.
   - Evidence: the snapshot is durable before `reconcile()`, while individual `notify.resolve()` / `notify.send()` calls follow sequentially. An exception after one successful alert mutation leaves a valid snapshot with only a subset of alert mutations applied; `main()` then reports `UNREADABLE` (`:125-129`).
   - Impact: this is non-green and does not erase old endpoint alerts, but a later operator cannot infer reconciliation completion solely from the snapshot.
   - Follow-up: make reconciliation replay completion explicit if the operational model requires forensic proof that every endpoint alert mutation was applied. This is not a release blocker because alert operations are keyed/idempotent and failure returns nonzero.

### LOW

1. **Filesystem-negative coverage is incomplete for the hardened parent checks.**

   - Location: `tests/test_service_health_monitor.py:63-80`.
   - Evidence: the test covers output-symlink rejection and normal private modes, but not a symlinked or group/world-readable parent.
   - Follow-up: add hermetic parent-symlink and unsafe-parent-mode cases in a later hardening pass.

## Verdict

- `codeQualityStatus`: WATCH
- `recommendation`: APPROVE
- `reportPath`: `/Users/xiamingxing/Project/work-agent/.omo/evidence/network-health-cycle-code-review.md`
- `blockers`: none.

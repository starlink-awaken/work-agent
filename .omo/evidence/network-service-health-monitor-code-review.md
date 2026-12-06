# Code review: network service health monitor

## Scope and evidence

- Candidate: `/private/tmp/fo-network-service-health-monitor`
- Declared base: `2abfed62d70a963169fd8276b5423887d40d4b19`
- Inspected only; no tests, deployment, service restart, or live cycle run was performed.
- `git diff --check 2abfed6` is clean for tracked changes.
- Skill-perspective check: `remove-ai-slops` and `programming` were not available in the supplied skill catalog or under the configured local skill roots. Applied their stated criteria manually. The implementation has no test additions to classify as deletion-only, tautological, prompt-mirroring, or implementation-constant tests; it does not introduce an untyped escape hatch or needless parsing abstraction. The missing regression coverage below remains material.

## Findings

### CRITICAL

None.

### HIGH

1. **The cycle invokes a file that is not in the candidate change set.**

   - Evidence: `git status --short --branch` reports ` M tools/cycle.sh` and `?? tools/network_service_monitor.py`; `git ls-files --error-unmatch tools/network_service_monitor.py` fails. `git diff --stat 2abfed6` contains only `tools/cycle.sh`.
   - Location: `tools/cycle.sh:52-55`; intended implementation is the untracked `tools/network_service_monitor.py:1-124`.
   - Impact: if this candidate is committed/merged or deployed from its tracked diff, the M4-only hook will run `/opt/homebrew/bin/python3.13 -B tools/network_service_monitor.py` against a file that is absent. The shell continues after logging the failure, so the fleet can appear to have completed its cycle while network-service monitoring and alert lifecycle handling never execute.
   - Required fix: add the monitor file to version control and re-review the resulting complete diff before deployment. Do not deploy the `cycle.sh` hunk independently.

### MEDIUM

1. **No regression/contract coverage accompanies the new alert and snapshot lifecycle.**

   - Location: `tools/network_service_monitor.py:25-120`.
   - Evidence: repository searches found no references to `network_service_monitor`, `network-service-observer`, or `network-service-` under `tests/`; the new module is untracked, so the existing service-health tests cannot exercise it.
   - Impact: the required behaviors are subtle and safety-relevant: a total probe error must retain prior endpoint alerts while opening only the observer alert (`:75-90`); `PASS` must resolve exactly the stable endpoint key (`:56-68`); retired endpoints must resolve their former key (`:103-109`); and the replacement snapshot must remain private/durable (`:25-53`). A future edit can silently invert any of these semantics or create duplicate alerts without a focused test.
   - Required fix: add focused hermetic tests with a temporary state root and mocked `observe`/`notify`, covering success/resolve, repeated degradation (dedupe/cooldown), overall-probe exception preserving existing endpoint alert state, retired resolution, notify-write error non-green exit, and snapshot directory/file permissions plus atomic-replacement behavior. These should assert observable lifecycle behavior, not implementation constants.

### LOW

None.

## Positive review notes

- `tools/cycle.sh:52-56` scopes the hook to `ME=unit-mac-03` and `HUB=unit-mac-03`, so the proposed scheduler path does not make other hubs write this snapshot or alert state.
- `tools/network_service_monitor.py:37-53` stages the JSON in the target directory, sets file mode `0600`, fsyncs the file and directory, then atomically replaces `current.json`; `:25-30` rejects an unsafe snapshot directory. This is an appropriate pattern for the stated single-writer snapshot.
- The broad exception boundary at `:75-90` occurs before endpoint resolve/send processing. Thus a complete inventory/probe/snapshot failure does not resolve older endpoint alerts; it raises a distinct observer alert and exits nonzero.
- Stable keys use `host/network-service-<endpoint-id>` (`:56-66`) and `notify` serializes per-key writes, so a normal repeated failed endpoint is subject to the existing dedupe/cooldown behavior rather than creating a new alert key each cycle.

## Remaining deployment acceptance after fixes

1. Inspect the complete tracked diff and run its targeted hermetic tests.
2. On M4, verify the installed checkout contains both `tools/cycle.sh` and `tools/network_service_monitor.py`, then run exactly one controlled non-production invocation with an isolated `FLEET_OPS_STATE`.
3. Confirm mode/owner of `network-service-health/` and `current.json`, endpoint failure and recovery events, and that a forced observer failure preserves a pre-existing endpoint firing entry.
4. Only then allow the existing M4 cycle to call it; do not restart or change live scheduling as part of this review.

## Verdict

- `codeQualityStatus`: BLOCK
- `recommendation`: REQUEST_CHANGES
- `blockers`: Add `tools/network_service_monitor.py` to the tracked candidate diff, then add focused lifecycle/atomic-snapshot regression coverage and obtain a fresh review of that complete diff.

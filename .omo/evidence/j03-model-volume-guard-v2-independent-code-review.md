# J03 Model Volume Guard v2 — independent code review

## Scope and evidence

- Reviewed only the untracked isolated candidate `ops/studio/candidates/j03-model-volume-guard-v2/` in worktree `/private/tmp/work-agent-j03-mount-guard-20261210`.
- Candidate base: `ebf22432d1b52df62ade9c3126dc54f8fbb272ef`; current `origin/main`: `e92babe`. `git diff ebf22432..origin/main -- ops/studio` was empty, so the source-side comparison baseline for this candidate has not drifted in its target area.
- This review did not run tests, contact a machine, modify files outside this report, or deploy anything.
- The documented live state still has a system daemon on the internal native root and three distinct Model-volume consumers. See `docs/2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md:1592-1606`. The candidate's README correctly states it is not an installer or deployment artifact.

## Required skill-perspective check

The review instruction requires the `remove-ai-slops` and `programming` skills. Neither `SKILL.md` was available under `/Users/xiamingxing/.codex/skills` in this runtime, so their documented text could not be loaded. I applied their requested review criteria directly: reject tautological or implementation-mirroring tests, unnecessary parsing/normalization, needless abstractions, and scope drift.

- `remove-ai-slops` perspective: no deletion-only test or prose-only success claim found. The tests exercise timeout cleanup, inherited lock lifetime, malformed child output, and multiple declared-shard cases. They are relevant to the candidate's safety boundary.
- `programming` perspective: the JSON/plist parsing is directly needed for the bounded physical-volume check. The candidate keeps its integration deliberately absent. I found no untyped escape hatch or unnecessary abstraction in the changed logic.

## Findings

### CRITICAL

None.

### HIGH

None in the isolated candidate.

### MEDIUM

None in the isolated candidate.

### LOW

1. The stated 20-second parent boundary does not prove immediate recoverability after an uninterruptible removable-volume read. The child inherits the advisory lock and can retain it after the parent returns; later starts then deliberately return `MODEL_VOLUME_PROBE_ALREADY_RUNNING`. This is a fail-closed choice, described by the README, but the operator recovery path is not encoded or tested. Evidence: `run-local-omlx.py:306-342`, `README.md:34-43`. Require an operator runbook and live maintenance-window verification before any installation.

2. The external-root test patches `bounded_external_volume_probe`, so it verifies the fail-closed branch but not the actual child JSON/probe protocol for that configuration. The standalone protocol tests cover timeout and malformed JSON separately. Evidence: `test_run_local_omlx.py:213-242`, `:107-122`, `:201-205`. This is adequate for an isolated candidate but should not be treated as an end-to-end readiness test.

## Deployment gates outside this code review

The current production facts show the native internal-root daemon and independent external gateway/resident/autostart services; replacing or merging them is out of scope and unsafe without a maintenance window. The candidate also intentionally refuses external-root launch until an authenticated post-start contract can prove the selected external Qwen path and MiniCPM5 default. Therefore this review does **not** establish TCC authorization, model discovery, authenticated catalog mapping, inference, cold boot, unplug behavior, rollback, or Fleet Ops consumption.

## Verdict

- `codeQualityStatus`: **WATCH**
- `recommendation`: **APPROVE** for preservation as an isolated, fail-closed candidate only.
- `blockers`: no code defect blocks the isolated candidate. Production installation remains blocked by the separate runtime and authorization gates above.

# Network health integration — re-review

Scope: read-only re-review of `/Users/xiamingxing/Project/fleet-ops-worktrees/2026-12-06-network-health-integrated` against `f6a1ca5`, after the reported state-directory and pending-receipt changes. I did not run tests, access nodes, deploy, or change Fleet Ops files. The stated 14/14 result is executor evidence and was not independently re-run.

## Verdict

- `codeQualityStatus`: **BLOCK**
- `recommendation`: **REQUEST_CHANGES**

## Original HIGH findings

1. **State-directory bootstrap — resolved.** `tools/cycle.sh:95` now writes beneath `$STATE/service-health/`. `_secure_parent()` accepts the ordinary shared state ancestor and creates this final child with `0700` (`tools/service_health_monitor.py:30-64`). The new regression at `tests/test_service_health_monitor.py:91-98` covers a `0755` shared parent and proves the child/output permissions.

2. **Malformed endpoint-row in a pending receipt — resolved.** `_load_receipt()` validates endpoint rows/check maps before returning a receipt (`tools/service_health_monitor.py:129-145`), and `reconcile()` defensively treats a non-mapping endpoint result as unknown (`tools/service_health_monitor.py:176-179`). The new test at `tests/test_service_health_monitor.py:100-126` covers `dns-a: null`, quarantines it, and confirms a fresh sample completes.

## Findings

### HIGH — malformed `snapshot` container still crashes before quarantine and keeps every cycle stuck

The new validator computes `receipt.get("snapshot", {}).get("endpoints")` at `tools/service_health_monitor.py:129` before verifying that `snapshot` is a dictionary. A valid JSON receipt such as:

```json
{"schema":1,"state":"pending","snapshot":[]}
```

raises `AttributeError` at that expression. It is neither quarantined nor caught by `main()` (`tools/service_health_monitor.py:245-249` catches no `AttributeError`). The pending receipt remains in place; the next run repeats the same failure before `observe()`, so the monitor again freezes exactly in the recovery path the patch aims to harden.

Validate `snapshot`'s type before accessing `.get("endpoints")`, route this malformed receipt through the same private quarantine path, and add a regression for a list/string/null `snapshot` container.

### MEDIUM — isolated `python -I` runtime remains untested

The production path explicitly relies on direct isolated execution (`tools/cycle.sh:94`), and the implementation adds a local tools-directory import bootstrap (`tools/service_health_monitor.py:17-25`, `tools/service_health.py:19-25`). The test module itself pre-populates `sys.path` (`tests/test_service_health_monitor.py:9`), so it cannot prove the `-I` import behavior that caused the original startup failure. Add a small subprocess regression invoking `python -I -B tools/service_health_monitor.py --help` (or another no-network entrypoint) and assert it exits cleanly.

### LOW — shell-fragment test remains formatting-coupled

`tests/test_service_health_monitor.py:27-34` asserts a fully formatted multi-line shell fragment. It verifies an important intended path but fails on harmless layout changes and does not exercise shell behavior. A behavior-oriented test would reduce upkeep.

## Skill-perspective check

`remove-ai-slops` and `programming` are unavailable in this session (neither skill exists under `/Users/xiamingxing/.codex/skills` nor is listed as available), so I applied their stated review perspective manually. There are no prompt-style tests, untyped escape hatches, or unnecessary new data parsing. The exact shell-fragment assertion is brittle implementation-mirroring (LOW). The residual malformed-container path is a correctness/recovery failure (HIGH), not a style concern.

## Blockers before approval

1. Quarantine a pending receipt whose `snapshot` is any non-dictionary value before calling `.get` on it; cover this with a regression and verify a subsequent fresh sample completes.


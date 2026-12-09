# J01-C1 Amendment 01 follow-up code review — 99b956c597a86099eede8db93d1587ea8bf1e249

## Scope and method

- Reviewed immutable Git objects only: `cd41ac14b51bdd4dc96f232fae9223169df569cf` through `99b956c597a86099eede8db93d1587ea8bf1e249`.
- The target's direct parent is `9a77080c3f285d06d42930e64888f1ed680bbe59`; its only changes add bounded incident-counter handling and one regression test.
- No mutable worktree content was used. Per assignment, no tests were run.
- `git diff --check cd41ac14..99b956c` was clean.

## Skill-perspective check

`remove-ai-slops` and `programming` skills were not available in the configured skill roots, so their stated review criteria were applied manually. The new incident-counter test is a relevant behavioral regression test, not tautological or deletion-only. The helper is a small justified boundary validator. It does not resolve the two existing contract gaps below.

## Findings

### MEDIUM — still converts top-level `status: STALE` to `NORMAL/FRESH`

`world_observatory/collectors.py:126-129,174-186,204-205,293-309` still reads `top_status`, but does not recognize `stale` in either freshness classification or degradation tokens. A payload with `state: FRESH`, `status: STALE`, valid recent `observed_at`, and `age_seconds: 20` reaches the `NORMAL/FRESH` branch. The direct predecessor finding remains unfixed.

This violates the J01-C1 fail-closed requirement that an upstream stale state cannot become NORMAL/FRESH because the request succeeds or a local/current timestamp is fresh. `tests/test_world_observatory_agy.py:749-791` still covers only `state: STALE` and age-derived stale data, not status-based stale data.

Required fix: include top-level `status: stale` in fail-closed freshness handling and add View A and View B regression coverage.

### MEDIUM — View B still forwards arbitrary upstream service-health fields

`world_observatory/collectors.py:770-787` still creates View B data with `{**sh_data, "degradation_summary": ...}`. Thus `/api/observatory/topology` exposes any arbitrary source field, even though View A switched to a bounded projection. `tests/test_world_observatory_agy.py:1036-1062` continues to prove privacy only for View A.

This directly conflicts with the payload-privacy scope. The new incident counter handling does not help: a malformed/extreme original `service_incidents` object remains in View B through the spread even while the separate `degradation_summary` contains sanitized values.

Required fix: replace the View B spread with an explicit allowlist/projection that retains required source status, timing, coverage, unpaired/pair reasons, incidents, and anomaly detail but omits arbitrary source fields; add a View B marker-redaction test.

### LOW — the new counter cap uses an epoch bound, not a domain count bound

`world_observatory/collectors.py:98-112` accepts incident counts up to `MAX_SAFE_EPOCH_SECONDS` (year-9999 epoch), a timestamp-oriented ceiling. It prevents representation exceptions but is far above any plausible incident count and does not protect the View B raw-source forwarding noted above. This is not independently blocking once View B stops copying raw data, but a dedicated small incident-count limit would make the validation policy clearer.

## Verdict

- **codeQualityStatus:** WATCH
- **recommendation:** REQUEST_CHANGES
- **adoption:** Not self-approved.

The target addresses a separate integer-boundary issue but does not close either of the two previous MEDIUM findings, so it is not sufficient for the requested J01-C1 final acceptance.

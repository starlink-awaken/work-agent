# J01-C1 Amendment 01 code review — 9a77080c3f285d06d42930e64888f1ed680bbe59

## Scope and method

- Reviewed immutable Git objects only: `cd41ac14b51bdd4dc96f232fae9223169df569cf` through `9a77080c3f285d06d42930e64888f1ed680bbe59`.
- The mutable worktree was not used as evidence and was not changed.
- Scope was the three changed files: `world_observatory/collectors.py`, `world_observatory/web/world.js`, and `tests/test_world_observatory_agy.py`.
- `git diff --check cd41ac14..9a77080` was clean.

## Evidence

- In an archive made from the exact target SHA, `uv run --offline --with pytest --with pyyaml python -B -m pytest -p no:cacheprovider -q tests/test_world_observatory_agy.py` passed: **29 passed**.
- The full repository suite was attempted only from that archive. Collection could not start because the offline Python 3.14 environment lacks a compatible cached `aiohttp` wheel. This is an environment limitation, not a passing full-suite result.
- Direct archive-only probes reproduced both findings below.

## Skill-perspective check

The required `remove-ai-slops` and `programming` skills were not available in either configured skill root. I applied their stated perspectives manually: tests were checked for tautology/implementation mirroring and production changes for needless parsing/normalization or unnecessary abstraction. The bounded health evaluator is justified by the requirement; the added behavioral tests are generally relevant rather than deletion-only or tautological. The two missing cases below leave material goal coverage incomplete.

## Findings

### MEDIUM — top-level `status: STALE` is converted to `NORMAL/FRESH`

`world_observatory/collectors.py:109-112,166-169,183-188,285-296` treats `top_status` as a source-health signal but does not recognize `"stale"` as stale. It is neither a degraded token nor a freshness condition. With an otherwise fresh timestamp, the exact target produces `state=NORMAL`, `freshness=FRESH` for:

```json
{"state":"FRESH","status":"STALE","observed_at":<now-20s>,"age_seconds":20}
```

This violates the Amendment's fail-closed requirement: a supplied upstream stale status must not become NORMAL/FRESH solely because HTTP succeeded and its timestamp is recent. The repository already uses status-based stale semantics in `tools/service_health.py:173-178`, so this is a plausible source shape rather than a purely hypothetical malformed payload. `tests/test_world_observatory_agy.py:749-791` covers `state: STALE` and age-derived staleness, but not `status: STALE`.

Required fix: make a top-level stale status produce at least `freshness=STALE` (and preserve an anomaly if another degradation exists), then add View A and View B regression coverage.

### MEDIUM — View B returns the complete upstream service-health body, including arbitrary private fields

`world_observatory/collectors.py:757-774` builds View B using `{**sh_data, "degradation_summary": ...}`. Unlike View A (`lines 368-385`), this copies every upstream key to `/api/observatory/topology` (`world_observatory/server.py:191-193`). An archive-only probe with an `internal_diagnostic_blob` retained that marker in the serialized View B response.

The candidate adds a View A privacy test at `tests/test_world_observatory_agy.py:1006-1032`, but it does not cover View B. Because the stated scope includes payload privacy and the consumer has already adopted a bounded projection for View A, View B should also use an explicit allowlist/projection for source state, source timestamp, age, coverage, incidents, and other required facts rather than forwarding arbitrary diagnostic data.

Required fix: replace the View B spread with a bounded projection and add a regression test confirming an arbitrary private marker is absent while required coverage/unpaired facts remain present.

### LOW — full-suite evidence is incomplete in this review environment

The focused target test file passed, but repository-wide test collection could not run under the only offline runner available because `aiohttp` was unavailable for CPython 3.14. This is not a defect in the commit and should be rerun in the project-supported dependency environment before adoption.

## Verdict

- **codeQualityStatus:** WATCH
- **recommendation:** REQUEST_CHANGES
- **adoption:** Not self-approved. Production integration, deployment, and adoption remain outside this review's authority.

The candidate makes meaningful fail-closed improvements (invalid/missing/future timestamps, mismatched ages, non-finite values, and several nested conditions), but the two MEDIUM findings prevent asserting the stated J01-C1 source-health and privacy contract is fully met.

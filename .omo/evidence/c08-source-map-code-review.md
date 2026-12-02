# C08 source-key mapping — read-only review

**Scope.** Read-only review of the C08 source-key mapping additions in `docs/architecture/infrastructure-landscape/EVIDENCE_AND_SCENARIOS.md` and `tasks/PROGRESS.md`, plus `.omo/evidence/c08-omo-correlation-source-map-20261106T182730Z.json`. The reviewer made no changes to the reviewed targets; this is the review artifact.

**Evidence inspected.**

- Workspace parent `main` gitlink: `b22152e77a851f3825105a73fc8577724fd7fc3c` for `projects/omo`.
- Local OMO submodule HEAD: `3f52c6ba8cd0d49e8edbac9aa51811a37df51127`, with only `uv.lock` dirty.
- Both Git object trees contain the reported key families. `ledger_trace.py` groups events under `workflow_run_id` falling back to `trace_id`; `omo_external_observation_run.py` requires the reported observation fields; `publisher.py` uses the outbox `event_id` and a destination receipt.
- The cited C08 source-map receipt correctly records static field presence and explicitly limits it to no deployment/runtime proof.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None. The earlier receipt-derivation finding was corrected and rechecked: `EVIDENCE_AND_SCENARIOS.md:95` now says `receipt_id` is derived only from `run_id`, while normalized content is separately retained as `run_digest` for conflicting-duplicate detection. This matches `Workspace/projects/omo/src/omo/omo_external_observation_run.py:226-240`.

### LOW

None.

## Review conclusions

The mapping keeps the identifier layers distinct: a workflow trace is not an outbox event or destination receipt; `catalog_observation_id` remains an observation/catalog reference; and the documentation correctly says static source presence does not demonstrate installation, deployment, runtime invocation, or cross-source propagation. The explicit limitations around FIB-03 and local snapshot keys are also accurate.

## Skill-perspective check

The requested `remove-ai-slops` and `programming` skills are unavailable in the provided skill catalog and local skill roots, so their documents could not be loaded. Applying their stated criteria directly, the documentation-only scope adds no production parsing/normalization, needless abstraction, or brittle/implementation-mirroring test. The inaccurate derivation statement is nevertheless a material documentation correctness issue.

## Verdict

- `codeQualityStatus`: `CLEAR`
- `recommendation`: `APPROVE`
- `blockers`: none

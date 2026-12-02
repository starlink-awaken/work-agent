# C08 generated-service read-only comparison — review

**Scope.** Reviewed the new generated-service comparison statements in `EVIDENCE_AND_SCENARIOS.md:108` and `tasks/PROGRESS.md:3405`, plus the executed read-only command path.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None. The prior source-scope finding was corrected and independently rechecked: `canonical_root()` defaults to `~/Workspace` when `OMOSTATION_ROOT` is unset and its marker exists; explicit `OMOSTATION_ROOT=/Users/xiamingxing/Workspace` and `OMOSTATION_ROOT=/Users/xiamingxing/.local/opt/omostation-publisher` runs each returned the same two drift labels. The revised documentation correctly retains the distinct registry SHA values and describes these as two separate local comparisons.

### LOW

None.

## Confirmed points

- The two explicitly rooted commands each returned `ok=false`, `drift_count=2`, naming only republisher and materializer, and exited nonzero.
- Its `--check` path only reads existing files and compares text; it does not enter the `args.write` write branch.
- `generate:false` fullrefresh is skipped, so the text correctly avoids an equivalence/no-drift conclusion for it.
- Both passages correctly avoid treating the static result as upstream-current or runtime evidence.

## Skill-perspective check

`remove-ai-slops` and `programming` are unavailable in the supplied catalog and local skill roots. Applying the stated criteria directly found no implementation or test slop; the remaining issue is source-scope accuracy.

## Verdict

- `codeQualityStatus`: `CLEAR`
- `recommendation`: `APPROVE`
- `blockers`: none

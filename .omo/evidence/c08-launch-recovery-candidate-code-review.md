# C08 launchd and historical-recovery-candidate increment — review

**Scope.** Reviewed `EVIDENCE_AND_SCENARIOS.md:104,106` and `tasks/PROGRESS.md:3407` against the current `launchctl` result, historical T10-237 receipt, artifact files, and the stated scan roots.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

1. `EVIDENCE_AND_SCENARIOS.md:106` and `tasks/PROGRESS.md:3407` undercount both the scan and matching artifacts. The three named roots contain 200 `.plist` files, not 211: controller artifacts 49, `.omo/_delivery` 2, and LaunchAgents 149. The old XML SHA `d08c1e0e...` occurs in three valid XML files, not two: two 10/15 artifacts and a native-restore original with 10/23 mtime. Correct the counts/description before approval.

### LOW

None.

## Confirmed points

- The 10/17 receipt records `d08c1e0e...`; this differs from the T10-237 10/29 historical observation SHA `357fa625...`.
- `launchctl print gui/501/<label>` exits 141 and provides no parseable state field (`Could not print domain: 141: Reentrancy avoided`); declaring current load/schedule unjudgeable is appropriately conservative.
- Neither passage recommends restoring an old XML; both correctly say it cannot directly replace the current file.

## Skill-perspective check

`remove-ai-slops` and `programming` are unavailable in the supplied catalog and local skill roots. Applied directly, their criteria find no production or test change in this documentation-only increment; the two counting inaccuracies are factual documentation defects.

## Verdict

- `codeQualityStatus`: `WATCH`
- `recommendation`: `REQUEST_CHANGES`
- `blockers`: Correct the asserted 211-file scan total and two-file `d08c...` candidate count.

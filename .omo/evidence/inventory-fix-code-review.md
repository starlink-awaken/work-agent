# Code review: inventory-fix

## Scope

- `scripts/mini_inventory.sh`
- `config/runtime-snapshot.json`

The requested change aligns the human-facing inventory with the repository's
existing `*.plist` measurement rule and refreshes the MBP snapshot from a live
read.

## Evidence reviewed

- `git diff --check` passed.
- `bash -n scripts/mini_inventory.sh` passed.
- `python3 -B -m unittest discover -s tests -p 'test_runtime_snapshot_audit.py' -v`
  passed: 28 tests.
- `python3 scripts/runtime_snapshot_audit.py --json --no-ssh` reported
  `INTACT` for all 9 MBP snapshot rows, including 96 plist files, 25
  `com.local.*` entries, 3 `com.fleetops.*` entries, and all crontab buckets.
- The current top-level LaunchAgents entries matching `*.plist` were checked:
  all 96 were regular files. The script's use of BSD `find -maxdepth 1` ran
  successfully on this macOS host.

## Skill-perspective check

The requested `remove-ai-slops` and `programming` skills were not present in
the available skill roots, so their criteria were applied directly. The diff
does not add prompt-shaped or tautological tests, deletion-only tests,
implementation-mirroring tests, untyped escape hatches, needless abstractions,
or unnecessary parsing/normalization. It is a small direct shell correction
and an evidence-backed snapshot refresh.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None. There is no dedicated shell-fixture test for `mini_inventory.sh`, but
the production behavior was directly exercised on the target macOS host and
the canonical Python measurement contract independently produced the same
snapshot. For this narrow output-only correction, that is sufficient evidence.

## Verdict

- `codeQualityStatus`: `CLEAR`
- `recommendation`: `APPROVE`
- `blockers`: none


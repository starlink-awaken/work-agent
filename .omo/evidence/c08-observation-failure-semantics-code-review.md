# C08 observation failure semantics and SSH boundary — review

**Scope.** Read-only review of `scripts/mini_inventory.sh`, `scripts/runtime_snapshot_audit.py`, `scripts/daily_readings.py`, and their two focused test modules.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None.

## Confirmed points

- `crontab -l` returns an empty plan only for macOS’s explicit “no crontab” response; UID/permission and other read failures become `UNJUDGEABLE`.
- `mini_inventory.sh` keeps disk, Remote Login and crontab failures distinct from empty/negative state. SSH local config resolution failure is marked unjudgeable before any network attempt; a completed connection/auth attempt is not labeled unreachable.
- LaunchAgent counts now intentionally use top-level `*.plist` files, matching the runtime-audit measurement contract rather than all directory entries.
- `daily_readings` invokes the runtime audit with `--json --no-ssh`; the contract test locks that exact registry entry.
- Verified `bash -n scripts/mini_inventory.sh` and `python3 -m unittest tests.test_runtime_snapshot_audit tests.test_daily_readings tests.test_agents_md_contracts`: 90 passed, 1 existing conditional skip.

## Skill-perspective check

`remove-ai-slops` and `programming` are unavailable in the supplied catalog and local skill roots. Applied directly, their criteria find the new tests behavior-focused rather than implementation-mirroring; no needless abstraction or parsing was added.

## Verdict

- `codeQualityStatus`: `CLEAR`
- `recommendation`: `APPROVE`
- `blockers`: none

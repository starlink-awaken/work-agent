# HOP3/T01 Linux collector independent code review

## Scope and evidence

- Reviewed isolated worktree `/tmp/work-agent-hop3-linux-collector-20261107` at base `7f3065eda78d262fca53aca042949d60d03f0c0e`.
- Reviewed changed/new files: `scripts/_bounded_read.py`, `ops/home-office/collect_host.py`, `ops/home-office/README.md`, and `tests/test_home_office_collect_host.py`.
- `git diff --check`: PASS.
- Hermetic targeted suite: `python3 -B -m unittest tests.test_home_office_collect_host tests.test_bounded_subprocess_contract` -> PASS, 31 tests.
- Additional hermetic descendant check: a successful limited-capture command spawned a sleeping descendant with its output redirected; the command returned `OK` and the descendant was reaped. A descendant retaining the capture pipe instead made the wrapper return `TIMEOUT` and was reaped, which is the conservative/strict result.
- No collector CLI was run against a host. No network or PVE command was run.

## Requirement review

- Renderer compatibility: PASS. The legacy contract fields (`schema_version=1`, `read_only_inventory`, `logical_role`, `actual_hostname`, `os_release`, and `commands.virtualization_context`) remain present; the collector adds state metadata rather than replacing them (`ops/home-office/collect_host.py:140-164`).
- Strict bounded outcomes: PASS. File reads retain `MISSING`/`FAILED`/`TIMEOUT` and add an explicit `OUTPUT_LIMIT` distinction (`ops/home-office/collect_host.py:56-64`); fixed commands are time- and combined-output-bounded and cannot convert a failed read into an empty success (`ops/home-office/collect_host.py:67-92`; `scripts/_bounded_read.py:165-232`).
- Default scope and authority: PASS. Network/PVE commands are only added by explicit flags (`ops/home-office/collect_host.py:47-53`); there is no SSH, sudo, network client, write operation, deployment, or state/ledger mutation in production collector code. The README accurately declares this boundary (`ops/home-office/README.md:3-19`).
- Backward compatibility: PASS. The old `run_bounded` path is unchanged when `max_output_bytes` is absent; `run_compat` remains on that default path (`scripts/_bounded_read.py:75-161`, `247-277`).
- Descendant cleanup: PASS for the new opt-in capped path. It starts a private session and kills its process group on terminal/overflow paths (`scripts/_bounded_read.py:165-232`); the focused hermetic check above verified reaping.

## Skill-perspective check

`remove-ai-slops` and `programming` were not available in the listed skill roots (verified by exact skill-path search), so their requested review criteria were applied directly. No violation found: the tests exercise observable contracts (combined output cap, strict statuses, default opt-ins, compatibility payload) rather than deletion-only or prompt-string assertions; the production additions are scoped to the required bounded-read boundary and do not add unrelated extraction, normalization, parsing, or abstractions.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None.

## Verdict

- Human review result: **CLEAR**.
- `codeQualityStatus`: **CLEAR**.
- `recommendation`: **APPROVE**.
- `blockers`: none.

This verdict is limited to the reviewed source and hermetic checks. It is not a deployment, target-host, network, PVE, renderer, or authorization acceptance result.

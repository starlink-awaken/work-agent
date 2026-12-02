# HOP3 Ubuntu baseline independent code review

## Scope and evidence

- Read-only review of `/tmp/work-agent-hop3-ubuntu-baseline-20261107` at base `7f3065eda78d262fca53aca042949d60d03f0c0e`.
- Reviewed `ops/home-office/verify_baseline_candidate.py`, `ops/home-office/target_preflight.py`, `ops/home-office/ubuntu-baseline.yml`, `ops/home-office/collect_host.py`, `tests/test_home_office_baseline.py`, `tests/test_home_office_collect_host.py`, the HOP3 README append, and the new final section of `docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md`.
- `git diff --check`: PASS.
- Independent hermetic suite executed during review: `python3 -B -m unittest tests.test_home_office_inventory tests.test_home_office_collect_host tests.test_home_office_baseline tests.test_bounded_subprocess_contract tests.test_module_hygiene_contract` -> PASS, 88 tests.
- Controller-only synthetic Ansible smoke and syntax/list-task checks were supplied by the parent as additional evidence: normal gate passed with no remote attempt; injected `ansible_ssh_extra_args` was rejected by the first local gate before a remote task.
- No target collector, SSH/Ansible target run, package installation, PVE command, or deployment was executed in this review.

## Requirement review

- Candidate/source/controller gate: PASS. Before the first remote task, the controller re-reads observed/audit/anchors/known-hosts sources, regenerates every candidate host, performs an exact typed JSON comparison, and rejects any runtime destination or listed connection/escalation override (`verify_baseline_candidate.py:43-82`; `ubuntu-baseline.yml:47-55`).
- Live target gate: PASS. The first remote action is unprivileged and bounded; the subsequent controller gate rechecks all sources before allowing mutation and compares machine-id digest, hostname, Ubuntu release, numeric-shaped non-PVE kernel, PVE absence, virtualization, safe paths, and guest QGA channel (`target_preflight.py:13-100`; `verify_baseline_candidate.py:85-107`; `ubuntu-baseline.yml:57-82`). The detector now combines stderr into the compared value (`2>&1`), so a diagnostic cannot be discarded and then mistaken for the collector's exact `none`/empty-stderr bare-metal contract; the structural test asserts this (`ubuntu-baseline.yml:65`; `tests/test_home_office_baseline.py:324-333`).
- Check mode and mutation boundary: PASS. Facts are disabled, preflight tasks explicitly run unprivileged and unchanged, and the complete mutation block is gated by `not ansible_check_mode` (`ubuntu-baseline.yml:3-7`, `47-96`).
- Directory and role-specific behavior: PASS. Existing `/srv/apps` is only checked, not rewritten; a missing directory is created as root:root 0750, and final uid/gid/mode conservation is asserted. QGA installation/start and active-state assertion are guest-only; ops has a separately proven bare-metal contract (`ubuntu-baseline.yml:104-190`).
- Offline-authority boundary: PASS. README and integration notes consistently mark this as an owner-controlled, offline candidate and require current source/identity/key rechecks. They do not grant deployment authorization or claim real-host acceptance.

## Resolved review finding

### HIGH (resolved before final verdict)

The first review found an impossible producer/consumer contract for `ops-01`: the prior collector collapsed `systemd-detect-virt` `none`/exit-1 into `FAILED`/empty output while the verifier demanded `OK`/`none`. The final revision fixes this narrowly in `ops/home-office/collect_host.py:81-101`: only the fixed detector with `ran is True`, strict integer exit `1`, `stdout == none`, empty stderr, and no overflow is represented as `status=nonzero`, `read_status=OK`; all other failures remain failures. The baseline test now passes the actual collector producer shape through renderer/verifier rather than hand-authoring an impossible report (`tests/test_home_office_baseline.py:206-230`), and negative variants are covered in `tests/test_home_office_collect_host.py:125-144`.

## Skill-perspective check

`remove-ai-slops` and `programming` were not available in the listed skill roots (exact-path search returned none), so their criteria were applied directly. No remaining violation found. The tests exercise source regeneration, typed comparison, input/runtime/live failure boundaries, check-mode structure, and the real collector-to-verifier contract; they are not deletion-only, tautological, or prompt-string tests. The added parsing and normalization is constrained to required trust, live-evidence, and fixed-command boundaries; no untyped escape hatch or needless production abstraction remains.

## Findings

### CRITICAL

None.

### HIGH

None remaining.

### MEDIUM

None.

### LOW

None.

## Verdict

- Independent agent review result: **CLEAR**.
- `codeQualityStatus`: **CLEAR**.
- `recommendation`: **APPROVE**.
- `blockers`: none.

This is a code and hermetic-evidence verdict only. It is not a real target identity check, SSH host-key authentication, package-install verification, QGA functional test, deployment authorization, or production acceptance.

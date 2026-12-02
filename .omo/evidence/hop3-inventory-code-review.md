# HOP3/T01 offline inventory renderer independent code review

## Scope and evidence

- Read-only review of `/tmp/work-agent-hop3-inventory-20261107` at base `7f3065eda78d262fca53aca042949d60d03f0c0e`.
- Reviewed `ops/home-office/render_inventory.py`, `tests/test_home_office_inventory.py`, and the renderer section of `ops/home-office/README.md`; compared the renderer with `materials/extracted/home-office-platform-v3-20261106/scripts/render_ansible_inventory.py`.
- `git diff --check`: PASS.
- Hermetic verification: `python3 -B -m unittest tests.test_home_office_inventory tests.test_bounded_subprocess_contract tests.test_module_hygiene_contract` -> PASS, 46 tests.
- No collector source, real evidence, SSH, Ansible, DNS, network, or host command was run.

## Requirement review

- Fixed target boundary: PASS. Only the four declared node IDs can be selected; duplicates and any registered-address collision, including an unselected node, reject the run (`ops/home-office/render_inventory.py:26-27`, `270-281`).
- Anchor and exact-byte binding: PASS. Input is binary-read under a 2 MiB limit, digested before decoding, and `anchors_sha256`, `known_hosts_sha256`, and each audit digest are compared against the exact source bytes; CRLF is intentionally not normalized (`45-106`, `242-250`, `287-306`). The selected audit machine-id digest is recomputed from the original anchor's `machine_id` value and compared in constant time; selected targets must also have distinct anchor IDs and machine-id digests (`301-310`). The new negative test exercises both cloned-identity and reused-anchor rejection.
- Explicit freshness: PASS. A positive finite `--max-age-seconds` is mandatory; audit timestamps require a timezone and reject stale/future input inclusively at the boundary (`228-236`, `239-245`, `325-341`).
- Bounded, safe local input: PASS. Evidence paths reject absolute/traversal/backslash/colon forms, symlinks and non-regular files; directory-descriptor opening avoids check/open symlink swapping. Local reads go via the repository's bounded subprocess helper (`45-106`).
- Host-key trust: PASS. Exact and OpenSSH hashed host tokens are checked against the requested port token; matching revoked/CA, wildcard/negative, malformed, missing, conflicting, or fingerprint-mismatched records fail closed. The public-key wire blob's declared key type and payload structure are checked before deriving the SHA256 fingerprint (`149-225`). Multiple matching keys for one host also reject. This is an intentional availability restriction, not a defect: without additionally pinning `HostKeyAlgorithms`, allowing another trusted key could permit later SSH negotiation to select a key other than the rendered fingerprint.
- SSH argument safety and output atomicity: PASS. Known-hosts paths are restricted so a later OpenSSH parser cannot split/expand them; generated options disable ambient SSH configuration/trust and use quoted tokens. The renderer accepts no output path and prints JSON only after full validation, so rejected input produces no partial stdout inventory (`251-322`, `325-343`).
- Scope boundary: PASS. The README accurately says this is offline consistency evidence, explicitly requires a pre-execution recheck, and does not present renderer success as real-time identity authentication or deployment authorization (`ops/home-office/README.md:47-51`).

## Skill-perspective check

`remove-ai-slops` and `programming` were not available in the listed skill roots (exact-path search returned none). Their criteria were applied manually. No violation found: tests target meaningful behaviors and security boundaries (raw-byte hashes, trust conflicts, path escape, stale evidence, no partial stdout), not removals or implementation constants; production parsing is necessary at the trust and input boundaries and no needless abstraction or untyped bypass was introduced.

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

The conclusion only approves the offline renderer's local-consistency behavior. It does not authorize execution, deployment, or a claim that the later SSH target still has the same machine identity/key or that the source files have not changed after rendering.

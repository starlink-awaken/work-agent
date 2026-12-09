# Mac03 v4 Tailscale rollback candidate — independent code review

## Scope and evidence

Read-only review of the un-deployed local candidate and its offline harness:

- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh` — SHA-256 `25826f5e0e6107a3cfdff9f2896ef91ee0d9392ff07eab6e0ac34c12ca4af569`
- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v4-rollback-contract.py` — SHA-256 `df8ff082338f3c8b85bc6767dd7d718667196d3d5dba9020935021c1185a1724`
- `.omo/evidence/verify-v4-rollback-contract.py` — byte-identical to the closeout harness.

No device, SSH, network, launchd, ACL, service, upload, or deployment action was performed. `bash -n` passed, and the isolated Python harness passed 6/6. Those are code-level results only; they do not establish that the original macOS `launchctl bootstrap` EIO is resolved or that cold-boot recovery works.

The v3 `bootout` false-success fault is closed in this candidate: it re-reads launchd after bootout and returns recovery-required status 70 if the service remains loaded ([candidate:47-55](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L47-L55), [candidate:89-109](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L89-L109)).

## Skill-perspective check

I checked the available skill roots for `remove-ai-slops` and `programming`; neither skill was available in this session. Their stated criteria were applied manually.

- No deletion-only test, prompt test, untyped escape hatch, or unnecessary production parsing was found.
- The end-to-end harness cases use meaningful failure modes, rather than merely asserting the requested removal.
- One test is implementation-marker-based instead of behavioural, and the core generation-proof claim is not actually simulated; this is recorded below.

## Findings

### CRITICAL

None.

### HIGH

**H1 — `generation=reloaded` and `TAILSCALE_ROLLBACK_VERIFIED` are not proven to describe the daemon serving the Tailnet socket.**

The success path proves that the launchd label can no longer be printed after bootout and that a later label is `state = running` with the expected program string ([candidate:47-76](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L47-L76)). It never records the pre-bootout `tailscaled` PID, verifies that it exits, or reads and verifies the post-bootstrap service PID. The final Tailnet check is solely a client query to the stable socket ([candidate:79-83](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L79-L83)).

Consequently, a residual old/unmanaged daemon can still own the socket and answer `Running/Online` while launchd has separately registered a restored job that has not demonstrably become the active control-plane daemon. The script would print a false `generation=reloaded` success in that state. The prior fault was about the wrong generation surviving; this is the remaining process-level form of the same truthfulness risk.

Require a generation proof before the verified marker: capture the original launchd PID, require it to be gone after bootout, require a nonempty post-bootstrap launchd PID different from the original and alive, then run the socket health query. If the PID cannot be obtained or its transition cannot be verified, return a distinct local-recovery/unverified result, not `TAILSCALE_ROLLBACK_VERIFIED`.

### MEDIUM

**M1 — unloaded and unknown launchd states are not exercised dynamically.**

The code correctly intends to fail closed except for a recognized `Could not find service` response ([candidate:29-55](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L29-L55)). But the only corresponding harness test just checks that two literals exist in extracted source ([harness:123-126](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v4-rollback-contract.py#L123-L126)). It does not run an unregistered state through `on_exit`, nor inject an unexpected `launchctl print` failure and assert exit 70 plus absence of the verified marker.

Add executable fixtures for (a) known-unloaded → bootstrap → verified only when all later checks pass, and (b) non-not-found print error → status 70/no verified marker.

**M2 — the harness cannot detect a stale-socket false positive.**

The fixture has a single `LOADED` boolean and its `tailscale_cmd` independently emits online JSON based on `TAILNET_ONLINE` ([harness:40-75](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v4-rollback-contract.py#L40-L75)). It cannot represent an absent launchd registration plus a residual old daemon/socket, so its full success test ([harness:117-121](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v4-rollback-contract.py#L117-L121)) is insufficient support for the `generation=reloaded` claim.

After implementing H1, add a fixture with distinct old/new PIDs and a stale online socket; it must never emit the verified marker until the old PID is confirmed gone and the new PID is live.

### LOW

**L1 — `bootout_rc` is only logged, not otherwise used.**

This is not unsafe by itself because the second `launchctl print` is the controlling check. However, assigning `bootout_rc=0` and retaining `bootout_rc` obscures that return status is intentionally advisory ([candidate:31-38](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L31-L38)). Either use it in a documented state receipt or omit the redundant success assignment.

## Positive observations

- The EXIT trap preserves the original candidate-operation status only after an explicitly successful restore; recovery failure has distinct exit statuses 70 and 72 ([candidate:86-109](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L86-L109)). This closes v3's `errexit`/conditional failure masking.
- The candidate validates the restored plist bytes before touching launchd ([candidate:16-27](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v4-generation-verified-rollback-candidate.sh#L16-L27)).
- A failed bootstrap, a loaded old launchd service, and an online-state failure are individually reported and have behavioural regression cases ([harness:98-115](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v4-rollback-contract.py#L98-L115)).
- The candidate remains narrowly scoped to the existing `com.tailscale.tailscaled` plist and its proxy bypass lists; this review found no broadened production or network action.

## Verdict

`codeQualityStatus`: **BLOCK**  
`recommendation`: **REQUEST_CHANGES**

### Blockers

1. Do not emit `TAILSCALE_ROLLBACK_VERIFIED generation=reloaded` until the old daemon PID is proven gone and the post-bootstrap launchd PID is proven new and live.
2. Add executable offline coverage for known-unloaded and unknown launchd print states, and for a residual-old-daemon/stale-socket scenario.

The candidate should remain local and un-deployed pending those corrections and a later specifically approved, recoverable live test.

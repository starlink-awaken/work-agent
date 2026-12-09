# Mac03 v5 Tailscale rollback candidate — independent code review

## Scope and evidence

Read-only review of the un-deployed local candidate and its offline harness:

- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh` — SHA-256 `a2fc6c838759e984b41e356b4608040cfc73aa844c7e378c100037c78bfb0d56`
- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v5-rollback-contract.py` — SHA-256 `a95d0b4621a82a3ae33721d246ef55866813747397dbc046f9024947fbaa39e4`
- `.omo/evidence/verify-v5-rollback-contract.py` — byte-identical to the closeout harness.

No device, SSH, network, launchd, service, ACL, upload, or deployment action was performed. `bash -n` passed, and the isolated harness passed 9/9. The results do not establish that the original macOS `launchctl bootstrap` EIO is resolved or that cold boot is safe.

## Skill-perspective check

The available skill roots did not contain `remove-ai-slops` or `programming`; their stated review criteria were applied manually.

- The 9 behavioural shell-fixture cases are neither deletion-only nor tautological. They exercise `on_exit` and distinguish exit 70, 72, and preserved primary status.
- The source extraction/replacement fixture is coupled to implementation paths, but it is justified for a local shell rollback candidate and tests meaningful state transitions.
- No unnecessary production data extraction, validation layer, prompt test, untyped escape hatch, or needless abstraction was found.

## Findings

### CRITICAL

None.

### HIGH

**H1 — the candidate’s successful *apply* path can still falsely claim the changed daemon generation is online.**

The v5 PID/generation proof exists only in `restore()` ([candidate:29-153](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L29-L153)). The primary mutation path replaces the plist, runs `bootout` and `bootstrap`, then accepts only `tailscale --socket ... status` as evidence before printing `TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED` and disabling rollback ([candidate:221-231](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L221-L231)).

Thus, if an old/orphaned `tailscaled` retains `/var/run/tailscale.brew.sock` while the new changed generation is merely registered or has failed to become the socket-serving daemon, the old daemon can return `Running/Online`. The script would mark the bypass applied and set `changed=0`, so it would not execute the now-robust rollback logic. This is the same false-success class that v5 correctly excludes during rollback, but it remains on the success path.

Before the applied marker, use the same generation proof as rollback: capture the old PID before bootout, verify no unowned `tailscaled` remains, require a distinct post-bootstrap launchd PID which is alive and has the expected command/socket, then check Tailnet status. Otherwise fail into the rollback path without setting `changed=0`.

### MEDIUM

**M1 — the offline suite proves rollback only, not the changed-generation apply success contract.**

All nine tests inject `changed=1`, exit 23, and evaluate extracted `restore()` plus `on_exit()` ([harness:40-121](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v5-rollback-contract.py#L40-L121)). None executes the main section that mutates the temporary plist, bootstraps the changed plist, emits `TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED`, or suppresses the EXIT trap ([candidate:205-231](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L205-L231)). This leaves H1 untested.

Add a fixture for a successful apply attempt where an old daemon/socket remains after a nominal bootout; it must not emit the applied marker and must enter rollback. Add a success fixture showing the old PID exits and the distinct new PID becomes the sole matching process before the applied marker.

### LOW

**L1 — `bootout_rc=0` is redundant.**

`bootout_rc` is only printed on failure; assigning it on success adds state but no decision ([candidate:65-71](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L65-L71)). Removing that assignment would make the proof flow easier to read.

## Previously blocked rollback concerns now closed

- The previous service-generation false success is closed for rollback: an old still-loaded service returns 11; a recognized unloaded state is the only state allowed to bootstrap; other `launchctl print` errors fail closed ([candidate:74-83](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L74-L83)).
- It inventories all `tailscaled` PIDs before bootstrap, waits for the original PID to disappear, requires a distinct new PID, checks it is alive, verifies process command and single-process set, and verifies the declared socket ([candidate:85-153](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L85-L153)).
- The harness dynamically covers old service remains loaded, unowned orphan, old process surviving bootout, unknown print failure, bootstrap failure, Tailnet failure, clean known-unloaded start, and unchanged PID ([harness:124-177](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v5-rollback-contract.py#L124-L177)).
- EXIT trap status handling remains explicit and correctly distinguishes recovery-required (70) from Tailnet-unverified (72) ([candidate:156-179](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v5-pid-generation-verified-rollback-candidate.sh#L156-L179)).

## Verdict

`codeQualityStatus`: **BLOCK**  
`recommendation`: **REQUEST_CHANGES**

### Blockers

1. Apply the PID/single-instance/socket generation proof to the primary changed-plist success path before `TAILSCALE_DIRECT_CONTROL_BYPASS_APPLIED` and before `changed=0`.
2. Add behavioural offline tests for both the false-success and verified-success apply paths.

The rollback half is materially improved and clears the prior rollback-specific blocker. The full candidate remains local and un-deployed until its apply half meets the same truthfulness standard.

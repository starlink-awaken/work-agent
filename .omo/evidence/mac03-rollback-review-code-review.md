# Mac03 Tailscale rollback candidate — code review

## Scope and evidence

Read-only review of the local, un-deployed candidate:

- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh`
- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v3-rollback-contract.py`

No device, service, ACL, or network action was performed. `bash -n` passed and the offline harness passed 4/4 on 2026-12-09. Neither result establishes the original macOS `launchctl bootstrap` EIO cause as fixed.

Skill-perspective check: attempted to locate `remove-ai-slops` and `programming` skills in the available skill roots; neither was available. Applied their stated review criteria manually. The production change is small and avoids needless parsing/abstraction. The harness is not a deletion-only or tautological test, but it partially mirrors implementation output and leaves the critical orchestration boundary untested (finding M2).

## Findings

### HIGH

**H1 — a failed `bootout` can still be reported as a verified rollback.**

At [apply-v3-truthful-rollback-candidate.sh:26](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L26), `launchctl bootout` is explicitly ignored. If it fails, the pre-rollback daemon can remain loaded with the modified launchd environment. A later `bootstrap` may fail because that old job still exists ([line 28](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L28)); the function only logs that failure ([lines 30-33](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L30-L33)). If `launchctl print` finds the still-running old job and `tailscale status` is online, it prints `TAILSCALE_ROLLBACK_VERIFIED` ([lines 35-49](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L35-L49)). This does not establish that the active daemon was relaunched from the restored plist, so it can falsely claim the environment rollback succeeded.

Require a successful bootout and bootstrap before the `VERIFIED` state, or emit a distinct degraded state that explicitly says the plist was restored at rest while the active daemon generation could not be proven replaced. Do not call the latter verified.

### MEDIUM

**M1 — recovery failure is not reflected in the process exit status.**

`on_exit` captures a recovery failure and prints an indicator ([lines 52-63](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L52-L63)), but always exits with the original failure code ([line 66](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L66)). Automation therefore cannot distinguish “candidate operation timed out but rollback is verified” from “candidate operation timed out and local recovery is required” without fragile stdout parsing. Preserve the primary error in a structured report if needed, but return a distinct nonzero code for rollback failure/unverified Tailnet, or document a stable machine-readable receipt.

**M2 — the 4/4 harness does not test the actual EXIT-trap path and omits the unsafe success combination.**

The harness extracts and executes only `restore()` ([verify-v3-rollback-contract.py:14-27](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v3-rollback-contract.py#L14-L27), [lines 54-61](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v3-rollback-contract.py#L54-L61)); it never executes `on_exit`, checks `changed`, or asserts final shell status. Thus it does not prove the original conditional/`errexit` failure mode is correctly handled end-to-end. Further, the stubs always make `bootout` succeed ([line 40](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v3-rollback-contract.py#L40)), and no case covers `bootstrap_fail=True`, `launchd_running=True`, `tailnet_online=True` ([lines 81-100](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v3-rollback-contract.py#L81-L100)). That is exactly the case in H1 that currently produces a false `VERIFIED` result.

Add an end-to-end shell fixture for the EXIT trap, and a stub case where bootout/bootstrap fail while the old daemon appears running and online; it must not emit `TAILSCALE_ROLLBACK_VERIFIED`.

### LOW

**L1 — the candidate records `bootstrap_rc` only for display, so a nonzero bootstrap result is intentionally discarded.**

At [apply-v3-truthful-rollback-candidate.sh:27-33](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L27-L33), `bootstrap_rc` has no effect beyond one log line. This is the immediate mechanism that enables H1. Once H1 is addressed, either use it in the return-state decision or remove it.

## Positive observations

- The author correctly recognizes that invoking `restore` from `if restore; then` suppresses Bash `errexit` inside the function, and most recovery steps now have explicit checks.
- Plist copy and `plutil` validation are guarded ([lines 17-24](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L17-L24)).
- Launchd-running and Tailnet-online are kept distinct ([lines 35-49](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v3-truthful-rollback-candidate.sh#L35-L49)); that is a useful truth-preserving direction.

## Verdict

`codeQualityStatus`: **BLOCK**  
`recommendation`: **REQUEST_CHANGES**

The candidate is **not safe for further offline acceptance as a truthful-rollback candidate** until H1 is fixed and covered. It is syntactically valid and its narrow offline harness passes, but those facts do not clear the misleading verified-success path. This review makes no finding that the original `launchctl` EIO root cause is resolved.

### Blockers

1. Prevent `TAILSCALE_ROLLBACK_VERIFIED` when the active launchd generation was not proven replaced after a failed/ignored `bootout` or failed `bootstrap`.
2. Extend offline testing to cover that combination and the actual EXIT-trap return/reporting path.

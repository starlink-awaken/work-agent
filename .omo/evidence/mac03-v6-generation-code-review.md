# Mac03 v6 Tailscale generation candidate — independent code review

## Scope and evidence

Read-only review of the un-deployed local candidate and its two offline harnesses:

- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh`
- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v6-rollback-contract.py`
- `/Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v6-apply-gate.py`

No device, SSH, network, launchd, service, ACL, upload, or deployment action was performed.

Independent local results:

- `bash -n apply-v6-apply-and-rollback-generation-verified-candidate.sh`: PASS.
- `verify-v6-rollback-contract.py`: 9/9 PASS.
- `verify-v6-apply-gate.py`: 5/5 PASS.
- Both evidence mirrors are byte-identical to their closeout harnesses.

These results validate only the candidate's offline logic. They do not establish the original `launchctl bootstrap` EIO cause, cold-boot behavior, or operational authorization for a live run.

## Skill-perspective check

The available skill roots did not contain `remove-ai-slops` or `programming`; their stated criteria were applied manually.

- Tests are behavioural shell fixtures for real failure modes; they are not deletion-only, tautological, or prompt tests.
- The source extraction/replacement approach is implementation-coupled, but remains proportionate for verifying an isolated local shell candidate and is paired with end-to-end EXIT-trap fixtures.
- No unnecessary production parsing, untyped escape hatch, or needless abstraction was found.

## Findings

### CRITICAL

None.

### HIGH

None.

### MEDIUM

None.

### LOW

None.

## Verified safety properties

- Before mutation, the candidate requires the currently loaded daemon to have a launchd PID, the intended binary and socket, a live matching process, and exactly one `tailscaled` process ([candidate:13-39](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L13-L39)).
- Apply success now calls the same `verify_running_generation` gate before clearing `changed` or disabling the EXIT trap ([candidate:57-66](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L57-L66), [candidate:260-269](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L260-L269)). The gate requires a different PID, a sole live `tailscaled`, expected binary/socket, then Tailnet `Running` and `Online` ([candidate:41-55](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L41-L55)).
- Failed apply verification leaves `changed=1`, reaches the EXIT trap, and invokes rollback rather than emitting the applied marker ([candidate:188-211](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L188-L211), [candidate:260-269](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L260-L269)).
- Rollback fails closed for unknown launchd state, any unowned daemon, old PID that survives bootout, invalid/new-but-same PID, multiple `tailscaled` processes, and Tailnet failure ([candidate:84-185](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/apply-v6-apply-and-rollback-generation-verified-candidate.sh#L84-L185)).
- The two harnesses dynamically cover those conditions, including the previous stale-socket success class and the main-loop ordering guarantee ([rollback harness:124-178](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v6-rollback-contract.py#L124-L178), [apply harness:67-94](file:///Users/xiamingxing/.local/state/work-agent/closeouts/20261208-unit-mac03-ts-control-bypass/verify-v6-apply-gate.py#L67-L94)).

## Verdict

`codeQualityStatus`: **CLEAR**  
`recommendation`: **APPROVE**

### Blockers

None for this local candidate's code quality and offline acceptance. It remains intentionally un-deployed; any live execution still requires its already stated maintenance authorization, independent recovery path, and operational validation.

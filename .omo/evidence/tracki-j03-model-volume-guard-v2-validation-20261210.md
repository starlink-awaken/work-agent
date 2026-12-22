# J03 Model-volume guard v2 candidate validation

Worktree: `/private/tmp/work-agent-j03-mount-guard-20261210`

## Candidate scope

The preserved v1 candidate and the independent review were not changed. v2 is
only `ops/studio/candidates/j03-model-volume-guard-v2/`.

## Executed scenarios and binary observables

| Scenario | Invocation | Observable | Result |
| --- | --- | --- | --- |
| Existing bounded probe behavior | `python3 -B -m unittest ops/studio/candidates/j03-model-volume-guard-v2/test_run_local_omlx.py` | inherited lock, bounded timeout/reap, safe reason filtering, and invalid child result cases remain covered | PASS |
| External import contract | same | future external-first roots call the bounded probe, then raise `EXTERNAL_RUNTIME_MAPPING_REQUIRED` before `execve` | PASS |
| Manifest completeness | same | missing shard listed by `model.safetensors.index.json` raises `EXTERNAL_MODEL_SHARD_MISSING` | PASS |
| Manifest positive path | same | two declared, readable same-device shards are both accepted by the probe | PASS |
| No-index ambiguity | same | two unindexed shards raise `EXTERNAL_MODEL_MANIFEST_REQUIRED` | PASS |
| Syntax | `python3 -m py_compile ops/studio/candidates/j03-model-volume-guard-v2/run-local-omlx.py ops/studio/candidates/j03-model-volume-guard-v2/test_run_local_omlx.py` | exit status 0 | PASS |
| Whitespace | `git diff --check` plus `git diff --no-index --check /dev/null <each v2 file>` | no whitespace errors | PASS |

Actual isolated test output: `Ran 11 tests ... OK`.

## Source hashes

- `run-local-omlx.py`: `83c05a9ded1e972ceb85f8ccb45e3480e3265c41c43fe5d69194c058d5c4a017`
- `test_run_local_omlx.py`: `d91b1958e122ecabb7dca11a6d53baa30719c2bc9161a6430397ee38cd81d7c3`
- `README.md`: `9fd532b39c4418067fec82bc75da15cf9739411c7fd33cef438099af8dbd5b6f`

## Boundary and remaining limits

No connection to a Studio, external Model volume, oMLX control endpoint, or
Fleet Ops occurred. No settings, launchd job, service, permission, model file,
deployment, restart, or commit occurred. The physical probe is isolated but has
not been exercised under macOS system LaunchDaemon/TCC or real removable-volume
stall conditions. Authenticated catalog-to-path/default checks, actual
MiniCPM5 default verification, authorized Qwen inference, degraded-reason
retention/Fleet Ops consumption, and rollback testing remain separate gates.

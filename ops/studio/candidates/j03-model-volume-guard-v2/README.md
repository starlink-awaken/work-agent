# J03 external Model mount guard v2 — isolated candidate

This directory is a new isolated candidate derived from v1. It is not an
installer and must not be copied to a live Studio. It does not modify oMLX
settings, LaunchDaemons, model files, volume state, permissions, or Fleet Ops.

## Why v2 exists

The v1 candidate correctly moved external-volume work into a bounded probe, but
its successful probe still allowed oMLX to start with an external-first root.
That did not prove either of these required runtime facts:

1. `MiniCPM5-1B-MLX` remains the actual default model.
2. `Qwen3-4B-Instruct-2507-MLX-4bit` resolves to the exact external-volume
   artifact, rather than a same-named internal artifact.

No supported authenticated catalog/control contract has been approved to verify
those facts. Therefore v2 is deliberately fail-closed: if the future external
root arrangement is detected, it first runs the bounded physical-volume probe,
then exits with `EXTERNAL_RUNTIME_MAPPING_REQUIRED`. It never invokes oMLX
`execve` for that mode. The current internal-only settings remain the only
candidate-accepted startup mode.

An authorized future controlled change needs a post-start contract that:

- authenticates to the supported oMLX catalog/control surface;
- verifies the exact Qwen ID maps to the expected external path;
- verifies `MiniCPM5-1B-MLX` as actual runtime default; and
- rolls back/stops the new service when either assertion fails.

Until then, this candidate prevents a misleading “external import succeeded”
claim and avoids a silent same-name internal fallback.

## Bounded physical probe

Production `settings_for_launch()` performs no external-volume metadata,
directory enumeration, file reads, or `diskutil` call. It only compares model
root strings and launches `bounded_external_volume_probe()`. All `/Volumes/Model`
operations occur in the separately spawned `--probe-external-volume` process,
which is launched in a private process group with a 20-second parent deadline.
Timeout handling sends `SIGKILL`, waits no more than one second, closes pipes,
and returns a safe `DEGRADED` reason. The inherited lock prevents overlapping
retries if macOS leaves a removable-volume I/O child uninterruptible.

Inside that child, v2 still requires the exact APFS volume UUID
`74AFF121-F175-4001-BC1B-41108B19DB9B` and mountpoint `/Volumes/Model`. It also
requires Qwen's `config.json` to identify `model_type` `qwen3`. If
`model.safetensors.index.json` exists, every unique `weight_map` shard name must
be a safe basename and each listed shard must be a regular, same-device,
nonempty file that can be opened and read. Without an index, exactly one
`.safetensors` file is allowed; multiple unindexed shards fail with
`EXTERNAL_MODEL_MANIFEST_REQUIRED` rather than pretending that one arbitrary
file demonstrates a loadable model.

These are bounded mount/readability checks, not model integrity, catalog,
loadability, inference, TCC, or cold-start acceptance.

## Offline validation

From `/private/tmp/work-agent-j03-mount-guard-20261210`:

```sh
python3 -B -m unittest ops/studio/candidates/j03-model-volume-guard-v2/test_run_local_omlx.py
python3 -m py_compile \
  ops/studio/candidates/j03-model-volume-guard-v2/run-local-omlx.py \
  ops/studio/candidates/j03-model-volume-guard-v2/test_run_local_omlx.py
git diff --check
```

The isolated suite does not access `/Volumes/Model`. It covers bounded timeout
cleanup and inherited lock behavior from v1, the new fail-closed external-root
contract, rejection of a missing manifest shard, and acceptance only after all
declared shards are readable.

## Remaining deployment gates

The reviewer report and v1 remain preserved. Before any installation or import,
an owner-approved supported authenticated catalog/default verification contract,
real system-LaunchDaemon TCC/removable-volume testing, failure-reason retention
and Fleet Ops consumption, one authorized Qwen inference, and rollback testing
are still required.

# Passive coverage observation export

The Work-Agent ops digest remains a local, passive summary of previously collected
inputs. The aggregate-only envelope provides a small versioned read contract to
a separately approved operator console:

```sh
python3 -B scripts/ops_digest.py --repo-root /absolute/work-agent --coverage-json
```

The command writes JSON to stdout only. It does not run a collector, open an SSH
session, refresh an observation, activate a schedule, dispatch a task, repair a
service, or change the authoritative OMO Ledger. Existing `--refresh` is the
separate private-report writer; the two modes are mutually exclusive.

`work-agent.coverage-observation/v1` contains the digest generation time, exact
source revision/script digest (or UNKNOWN), original selected snapshot
observation time and expiration, registry/snapshot states, and aggregate
coverage counts. Missing evidence is null, a successful observation with zero
items is zero, and a stale/future/invalid snapshot stays explicitly noncurrent.
Reading/exporting again never renews its original observation expiration. The
declared inventory is a coverage denominator, not a probe obligation; successful
SSH observations are not proof of a business service's health. Business health
remains UNKNOWN and execution authority remains false.

The aggregate excludes asset identifiers, raw host fields, input filenames,
individual observation rows, network details, commands, and private report
content. It remains user-private unless an operator explicitly chooses a
consumer and audience. Consumers should independently check schema, source
identity, counts, original timestamps and expiration; do not treat this export
as a command, runtime or authority receipt.

#!/usr/bin/env python3
"""Publish the 235H listener reconciliation from control-01 to its private A receiver."""

import hashlib
import json
from pathlib import Path
import subprocess

import listener_reconcile
import preflight


SOURCE_FILE = Path.home() / ".config/fleet-ops/host"
MAX_PROJECTION = 2**20
MAX_OBSERVATION = 32768
PUBLISH_TIMEOUT = 16
RECEIVER = "unit-ops-01"
RECEIVED = b"LISTENER_PUBLISHED\n"
REMOTE = r"""
set -eu
umask 077
export LC_ALL=C
[ "$(/usr/bin/hostname -s)" = unit-ops-01 ]
[ "$(/usr/bin/id -un)" = ops ]
uid=$(/usr/bin/id -u)
directory="$HOME/.local/state/work-agent-service-monitor"
[ -d "$directory" ] && [ ! -L "$directory" ]
[ "$(/usr/bin/realpath -- "$directory")" = "$directory" ]
[ "$(/usr/bin/stat -c '%u:%a' -- "$directory")" = "$uid:700" ]
lock="$directory/.listener-reconcile.lock"
target="$directory/listener-reconcile.json"
private_file() {
    [ ! -L "$1" ] && { [ ! -e "$1" ] ||
        { [ -f "$1" ] && [ "$(/usr/bin/stat -c '%u:%a' -- "$1")" = "$uid:600" ]; }; }
}
private_file "$lock"
exec 9>>"$lock"
private_file "$lock"
/usr/bin/flock -w 3 9
private_file "$target"
temp=$(/usr/bin/mktemp "$directory/.listener-incoming.XXXXXX")
trap '/usr/bin/rm -f -- "$temp"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
/usr/bin/head -c 32769 > "$temp"
[ "$(/usr/bin/wc -c < "$temp")" -le 32768 ]
"$HOME/.local/bin/fleet-listener-status" --validate "$temp" >/dev/null 2>&1
/usr/bin/mv -fT -- "$temp" "$target"
printf 'LISTENER_PUBLISHED\n'
"""


class PublishError(Exception):
    """A fixed diagnostic label with no snapshot content."""


def build_snapshot(read, scan):
    status, source = read(SOURCE_FILE, timeout=2, limit=129)
    if status != preflight.STATUS_OK or source.strip() != "control-01" or len(source) > 128:
        raise PublishError("SOURCE_NOT_CONTROL_01")
    status, raw = read(listener_reconcile.PORTS, timeout=3, limit=MAX_PROJECTION + 1)
    try:
        if status != preflight.STATUS_OK or len(raw.encode("utf-8")) > MAX_PROJECTION:
            raise ValueError
        rows = listener_reconcile.projection_rows(raw)
    except (ValueError, TypeError, AttributeError, RecursionError):
        raise PublishError("PROJECTION_INVALID") from None
    report = scan(rows)
    if not isinstance(report, dict) or report.get("status") not in {"PASS", "REVIEW"}:
        raise PublishError("OBSERVATION_INVALID")
    # Preserve the scanner contract and hold source identity outside its control.
    envelope = {
        "schema": 1, "source": "control-01",
        "status": report["status"], "observed_at": report.get("observed_at"), "nodes": report.get("nodes"),
        "projection": {"source": "inventory/hosts.toml", "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest()},
    }
    try:
        payload = (json.dumps(envelope, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise PublishError("OBSERVATION_INVALID") from None
    if len(payload) > MAX_OBSERVATION:
        raise PublishError("OBSERVATION_TOO_LARGE")
    return report["status"], payload


def send_snapshot(payload, run):
    pin = preflight.NODES[RECEIVER][0]
    argv = ["/usr/bin/ssh", "-T"]
    for option in (*preflight.SSH_OPTIONS, f"HostName={pin}", f"HostKeyAlias={pin}",
                   "ServerAliveInterval=4", "ServerAliveCountMax=2"):
        argv.extend(("-o", option))
    try:
        result = run([*argv, RECEIVER, REMOTE], input=payload, timeout=PUBLISH_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise PublishError("PUBLICATION_TIMEOUT") from None
    except OSError:
        raise PublishError("PUBLICATION_UNAVAILABLE") from None
    if result.returncode != 0 or result.stdout != RECEIVED:
        raise PublishError("PUBLICATION_REJECTED")


def main(*, read=preflight.read_text_bounded, scan=listener_reconcile.collect, run=preflight.run_compat):
    try:
        outcome, payload = build_snapshot(read, scan)
        send_snapshot(payload, run)
    except PublishError as error:
        print(json.dumps({"status": "ERROR", "reason": str(error)}))
        return 1
    print(json.dumps({"status": "PUBLISHED", "observation": outcome, "bytes": len(payload)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Read the Fleet Ops summary through B HTTPS or the existing strict M6 SSH path."""

from __future__ import annotations

import argparse
import collections
import contextlib
import http.client
import json
import os
import re
import selectors
import signal
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

PRIMARY_HOST = "ops.remote.svc.unit.internal"
PRIMARY_PORT = 9443
PRIMARY_PATH = "/ops/summary"
PRIMARY_BUDGET = 7
M6_BUDGET = 12
MAX_REPORT = 1024 * 1024
MAX_AGE_SECONDS = 900
MAX_FUTURE_SKEW_SECONDS = 30
SOURCE = "control-01"
STATES = {"PASS", "PENDING", "BLOCKED", "INVALID"}
HOST_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
SSH_COMMAND = (
    "/usr/bin/ssh", "-nT", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
    "-o", "UpdateHostKeys=no", "-o", "ControlPath=none", "-o", "ConnectTimeout=4",
    "home-mac-01",
    "cd ~/Project/fleet-ops && /opt/homebrew/bin/uv run --offline --script tools/maintenance_check.py --json",
)
WORKER_FLAG = "--_primary-worker"


class SummaryError(Exception):
    def __init__(self, code, *, fallback=False, primary_failure=None):
        super().__init__(code)
        self.code = code
        self.fallback = fallback
        self.primary_failure = primary_failure


class CaptureError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def capture(argv, budget, limit):
    """Read only a bounded pipe and kill the process group when the deadline expires."""
    end = time.monotonic() + budget
    try:
        process = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, start_new_session=True, bufsize=0,
        )
    except OSError:
        raise CaptureError("start") from None

    def remaining():
        seconds = end - time.monotonic()
        if seconds <= 0:
            raise CaptureError("timeout")
        return seconds

    try:
        buf = bytearray()
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                if not selector.select(remaining()):
                    raise CaptureError("timeout")
                chunk = os.read(process.stdout.fileno(), min(65536, limit + 1 - len(buf)))
                if not chunk:
                    break
                buf.extend(chunk)
                if len(buf) > limit:
                    raise CaptureError("oversize")
        while process.poll() is None:
            time.sleep(min(0.02, remaining()))
        return process.returncode, bytes(buf)
    except OSError:
        raise CaptureError("io") from None
    finally:
        if process.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
        process.stdout.close()
        if process.poll() is None:
            # Reap without making the deadline depend on the child exiting.
            threading.Thread(target=process.wait, daemon=True).start()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def parse_integer(value):
    if len(value) > 20:
        raise ValueError
    return int(value)


def deny_nonfinite(_value):
    raise ValueError


def decode(body, error):
    try:
        document = json.loads(
            body.decode("utf-8"), object_pairs_hook=unique_pairs, parse_int=parse_integer,
            parse_constant=deny_nonfinite,
        )
    except (ValueError, RecursionError):
        raise SummaryError(error) from None
    if not isinstance(document, dict):
        raise SummaryError(error)
    return document


def count(value):
    return type(value) is int and 0 <= value <= 2 ** 53 - 1


def valid_tallies(tallies):
    return isinstance(tallies, dict) and tallies.keys() == STATES and all(
        count(value) for value in tallies.values()
    ) and sum(tallies.values()) > 0


def project_primary(report, *, now=None):
    error = "primary-malformed"
    if not isinstance(report, dict) or report.get("source") != SOURCE or type(report.get("stale")) is not bool:
        raise SummaryError(error)
    if report["stale"]:
        raise SummaryError("primary-stale")
    observed = report.get("state_ts")
    sampled = report.get("hosts")
    alerts = report.get("active_alerts")
    tallies = report.get("maintenance")
    if (
        type(observed) not in (int, float) or not 0 < observed <= 253402300799
        or not count(sampled) or not count(alerts) or not valid_tallies(tallies)
        or sampled > sum(tallies.values())
    ):
        raise SummaryError(error)
    current = time.time() if now is None else now
    if not current - MAX_AGE_SECONDS <= observed <= current + MAX_FUTURE_SKEW_SECONDS:
        raise SummaryError("primary-stale")
    return {
        "source": SOURCE, "access_path": "b-https", "sampled_hosts": sampled,
        "inventory_hosts": sum(tallies.values()), "active_alerts": alerts,
        "observed_at": observed, "maintenance": tallies,
    }


def project_fallback(report):
    error = "m6-malformed"
    if not isinstance(report, dict) or type(report.get("schema")) is not int or report["schema"] != 1:
        raise SummaryError(error)
    if report.get("inventory_status") != "OK":
        raise SummaryError(error)
    if report.get("snapshot_status") == "STALE":
        raise SummaryError("m6-stale")
    if report.get("snapshot_status") != "FRESH":
        raise SummaryError(error)
    tallies = report.get("summary")
    hosts = report.get("hosts")
    if not valid_tallies(tallies) or not isinstance(hosts, list) or len(hosts) != sum(tallies.values()):
        raise SummaryError(error)
    seen = set()
    totals = collections.Counter()
    for row in hosts:
        identity = row.get("id") if isinstance(row, dict) else None
        if not isinstance(identity, str) or not HOST_ID.fullmatch(identity) or identity in seen:
            raise SummaryError(error)
        status = row.get("status")
        if not isinstance(status, str) or status not in STATES:
            raise SummaryError(error)
        seen.add(identity)
        totals[status] += 1
    if any(totals[state] != tallies[state] for state in STATES):
        raise SummaryError(error)
    return {"source": SOURCE, "access_path": "m6-ssh", "inventory_hosts": len(hosts), "maintenance": tallies}


def fetch_primary(ca_file):
    try:
        context = ssl.create_default_context(cafile=ca_file)
    except (ValueError, OSError):
        raise SummaryError("primary-ca") from None
    connection = None
    try:
        # http.client makes one direct request. It does not use proxy environment
        # configuration or follow redirects, and TLS checks the fixed hostname.
        connection = http.client.HTTPSConnection(PRIMARY_HOST, PRIMARY_PORT, context=context, timeout=4)
        connection.request("GET", PRIMARY_PATH, headers={"Accept": "application/json", "Connection": "close"})
        response = connection.getresponse()
        if response.status != 200:
            raise SummaryError(f"primary-http-{response.status}", fallback=500 <= response.status <= 599)
        body = response.read(MAX_REPORT + 1)
        if len(body) > MAX_REPORT:
            raise SummaryError("primary-oversize")
    except ssl.SSLError:
        raise SummaryError("primary-tls") from None
    except OSError:
        raise SummaryError("primary-transport", fallback=True) from None
    except http.client.HTTPException:
        raise SummaryError("primary-protocol") from None
    finally:
        if connection is not None:
            with contextlib.suppress(OSError):
                connection.close()
    return project_primary(decode(body, "primary-malformed"))


def primary_worker(ca_file):
    try:
        result = fetch_primary(ca_file)
    except SummaryError as error:
        print(json.dumps({"error": error.code, "fallback": error.fallback}))
        return 1
    print(json.dumps(result, allow_nan=False))
    return 0


def read_primary(ca_file):
    try:
        code, body = capture(
            [sys.executable, "-I", "-B", str(Path(__file__).resolve()), WORKER_FLAG, ca_file],
            PRIMARY_BUDGET, 8192,
        )
    except CaptureError as error:
        raise SummaryError("primary-" + error.code, fallback=error.code == "timeout") from None
    result = decode(body, "primary-worker-failed")
    if code == 0:
        return result
    if code == 1 and set(result) == {"error", "fallback"} and isinstance(result["error"], str) and (
        re.fullmatch(r"primary-(?:[a-z]+|http-[1-5][0-9]{2})", result["error"])
        and type(result["fallback"]) is bool
    ):
        raise SummaryError(result["error"], fallback=result["fallback"])
    raise SummaryError("primary-worker-failed")


def read_fallback():
    try:
        code, body = capture(SSH_COMMAND, M6_BUDGET, MAX_REPORT)
    except CaptureError as error:
        raise SummaryError("m6-" + error.code) from None
    if code != 0:
        raise SummaryError("m6-ssh-failed")
    return decode(body, "m6-malformed")


def collect(ca_file, *, direct=False):
    primary_failure = None
    if not direct:
        try:
            return read_primary(ca_file)
        except SummaryError as error:
            if not error.fallback:
                raise
            primary_failure = error.code
    try:
        result = project_fallback(read_fallback())
    except SummaryError as error:
        raise SummaryError(error.code, primary_failure=primary_failure) from None
    if primary_failure:
        result["primary_failure"] = primary_failure
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise SummaryError("invalid-arguments")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == WORKER_FLAG:
        return primary_worker(argv[1])
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--ca-file", help="Verified public CA PEM for the fixed B HTTPS endpoint")
    parser.add_argument("--direct", action="store_true", help="Read the fixed M6 fallback directly")
    try:
        args = parser.parse_args(argv)
        if not args.direct and not args.ca_file:
            raise SummaryError("missing-ca-file")
        result = collect(args.ca_file, direct=args.direct)
    except SummaryError as error:
        result = {"error": error.code}
        if error.primary_failure:
            result["primary_failure"] = error.primary_failure
        print(json.dumps(result, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Report closed 235H shadow collection slots without changing the collector.

Pass --start-epoch followed by the audited first slot's UTC epoch seconds for
the fixed seven-day assessment. Append --manager-proof to require separate
systemd manager evidence. Use --preview for a rolling historical view.
The scheduled slot closes 30 seconds after its nominal start. This is stricter
than the producer's 30-second elapsed-time allowance after the actual trigger.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import re
import select
import socket
import stat
import subprocess
import sys
import time


SITE = "infra-ops-01"
OS_HOSTNAME = "unit-ops-01"
CENTRAL = "control-01"
HOSTS = (SITE, "infra-net-01", "exec-host-01", "vm-code-01", "vm-browser-01")
COHORT = frozenset(HOSTS)
COMPARISON = Path("/var/lib/work-agent-fleet-shadow-site/comparison.json")
MANAGER_PROOFS = Path("/var/lib/work-agent-fleet-shadow-proof/proofs.json")
LEGACY_PROVENANCE = object()
TIMER = "work-agent-fleet-shadow-site.timer"
CALENDAR = "*-*-* *:04/5:00 Asia/Shanghai"
INTERVAL = 300
PHASE = 240
GRACE = 30
MICROSECONDS = 1_000_000
TRIGGER_ACCURACY = 10
MAX_EPOCH = 4_102_444_800
SLOTS = 2016
MAX_CYCLES = 2304
MAX_BYTES = 4 * 1024 * 1024
EXAMPLE_LIMIT = 4
SHANGHAI = timezone(timedelta(hours=8))
SLOT_STATES = (
    "unobserved_before_cohort",
    "pending_not_due",
    "native",
    "missing_whole_slot",
    "recorded_without_native",
    "ambiguous_native",
    "invalid_recorded",
    "other_cohort_only",
    "off_grid_only",
    "recorded_without_manager_proof",
    "ambiguous_manager_proof",
)
CYCLE_STATES = (
    "malformed", "out_of_slot", "invalid_timer_provenance", "other_cohort",
    "outside_closed_window", "multiple_legacy_slots",
    "missing_manager_proof", "ambiguous_manager_proof", "invalid_manager_proof",
)


class CadenceError(ValueError):
    """An input or verification failure that can be reported without exposing data."""


def _reject_duplicate_keys(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("duplicate JSON key")
        values[key] = value
    return values


def _reject_constant(_value):
    raise ValueError("invalid JSON constant")


def _load_private_json(path, label, owner):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != owner or stat.S_IMODE(info.st_mode) != 0o600:
                raise CadenceError(f"{label}_file_identity_invalid")
            if info.st_size > MAX_BYTES:
                raise CadenceError(f"{label}_file_too_large")
            data = stream.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise CadenceError(f"{label}_file_too_large")
    except OSError:
        raise CadenceError(f"{label}_file_unavailable") from None
    try:
        return json.loads(data, object_pairs_hook=_reject_duplicate_keys, parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise CadenceError(f"{label}_json_invalid") from None


def load_comparison(path=COMPARISON, *, owner=0):
    return _load_private_json(path, "comparison", owner)


def load_manager_proofs(path=MANAGER_PROOFS, *, owner=0):
    return _load_private_json(path, "manager_proof", owner)


def _query_bounded(*argv):
    try:
        process = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env={"LANG": "C", "LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        )
    except OSError:
        raise CadenceError("systemd_query_unavailable") from None

    deadline = time.monotonic() + 3
    data = bytearray()
    try:
        with process.stdout as stdout:
            while time.monotonic() < deadline:
                ready, _, _ = select.select([stdout], [], [], max(0, deadline - time.monotonic()))
                if not ready:
                    break
                chunk = os.read(stdout.fileno(), 4096)
                if not chunk:
                    if process.wait(timeout=max(0, deadline - time.monotonic())) == 0:
                        return data.decode("ascii").strip()
                    raise CadenceError("systemd_query_failed")
                data.extend(chunk)
                if len(data) > 8192:
                    raise CadenceError("systemd_query_output_too_large")
        raise CadenceError("systemd_query_timed_out")
    except subprocess.TimeoutExpired:
        raise CadenceError("systemd_query_timed_out") from None
    except (OSError, UnicodeError):
        raise CadenceError("systemd_query_failed") from None
    finally:
        if process.poll() is None:
            process.kill()


def verify_environment(hostname, timer, clock):
    if hostname != OS_HOSTNAME:
        raise CadenceError("unexpected_site_host")
    if clock != "yes":
        raise CadenceError("site_clock_not_synchronized")
    properties = dict(line.split("=", 1) for line in timer.splitlines() if "=" in line)
    if properties.get("ActiveState") != "active":
        raise CadenceError("site_timer_inactive")
    calendar = properties.get("TimersCalendar", "")
    calendar_record = r"\{ OnCalendar=" + re.escape(CALENDAR) + r" ; next_elapse=[^{}\n]+ \}"
    if (not re.fullmatch(calendar_record, calendar)
            or properties.get("TimersMonotonic", "") != ""
            or properties.get("AccuracyUSec") != "10s"
            or properties.get("RandomizedDelayUSec") != "0"):
        raise CadenceError("site_timer_schedule_drift")


def _timestamp(value, latest):
    return type(value) in (int, float) and 0 < value <= latest


def _slot_floor(stamp):
    return math.floor((stamp - PHASE) / INTERVAL) * INTERVAL + PHASE


def _wall_time(stamp):
    return datetime.fromtimestamp(stamp, SHANGHAI).isoformat()


def _validate_record(data, now):
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise CadenceError("comparison_envelope_invalid")
    if data.get("site_source") != SITE or data.get("central_source") != CENTRAL:
        raise CadenceError("comparison_sources_invalid")
    rows = data.get("rows")
    if not isinstance(rows, dict) or rows.keys() != COHORT:
        raise CadenceError("comparison_current_cohort_invalid")
    if not _timestamp(data.get("checked_at"), now):
        raise CadenceError("comparison_time_invalid")
    cycles = data.get("cycles")
    if not isinstance(cycles, list) or len(cycles) > MAX_CYCLES:
        raise CadenceError("comparison_cycles_invalid")
    return cycles


def _valid_results(results):
    return (isinstance(results, dict) and bool(results)
            and all(isinstance(value, str) and 0 < len(value) <= 128 for value in results.values()))


def _native_stamp_valid(stamp, slot, completed_us):
    if type(stamp) is not int:
        return False
    delay_us = stamp - slot * MICROSECONDS
    age_us = completed_us - stamp
    return (-1 <= delay_us <= TRIGGER_ACCURACY * MICROSECONDS + 1
            and -1 <= age_us <= GRACE * MICROSECONDS + 1)


def _valid_invocation_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value) is not None


def validate_proofs(document):
    if (not isinstance(document, dict) or document.keys() != {"version", "proofs"}
            or type(document["version"]) is not int or document["version"] != 1):
        raise CadenceError("manager_proof_envelope_invalid")
    proofs = document["proofs"]
    if not isinstance(proofs, list) or len(proofs) > MAX_CYCLES:
        raise CadenceError("manager_proof_rows_invalid")

    index = defaultdict(list)
    for row in proofs:
        if (not isinstance(row, dict) or row.keys() != {"invocation_id", "timer_at_us", "checked_at_us"}
                or not _valid_invocation_id(row["invocation_id"])
                or any(type(row[key]) is not int or not 0 < row[key] <= MAX_EPOCH * MICROSECONDS
                       for key in ("timer_at_us", "checked_at_us"))):
            raise CadenceError("manager_proof_row_invalid")
        index[row["invocation_id"]].append(row)
    return index


def _manager_proof_status(item, proof_index, invocation_counts, slot, completed_us):
    if "invocation_id" not in item:
        return "missing_manager_proof", "recorded_without_manager_proof"
    invocation_id = item["invocation_id"]
    if not _valid_invocation_id(invocation_id):
        return "invalid_manager_proof", "invalid_recorded"
    matches = proof_index.get(invocation_id, ())
    if len(matches) > 1 or invocation_counts[invocation_id] > 1:
        return "ambiguous_manager_proof", "ambiguous_manager_proof"
    if not matches:
        return "missing_manager_proof", "recorded_without_manager_proof"
    proof = matches[0]
    if proof["checked_at_us"] != completed_us or not _native_stamp_valid(proof["timer_at_us"], slot, completed_us):
        return "invalid_manager_proof", "invalid_recorded"
    return None, "native"


def _tally(nodes, results):
    for host, status in results.items():
        nodes[host]["paired" if status == "PAIRED" else "failed"] += 1


def report(data, now, *, start=None, proofs=LEGACY_PROVENANCE):
    if not _timestamp(now, MAX_EPOCH):
        raise CadenceError("report_time_invalid")
    if start is not None and (type(start) is not int or not 0 < start <= MAX_EPOCH
                              or (start - PHASE) % INTERVAL):
        raise CadenceError("start_epoch_not_on_timer_schedule")
    cycles = _validate_record(data, now)
    manager_mode = proofs is not LEGACY_PROVENANCE
    if manager_mode:
        if start is None:
            raise CadenceError("manager_proof_requires_fixed_window")
        proof_index = validate_proofs(proofs)
        invocation_counts = Counter(
            row["invocation_id"] for row in cycles
            if isinstance(row, dict) and _valid_invocation_id(row.get("invocation_id"))
        )
    latest_closed = _slot_floor(now - GRACE)
    first = latest_closed - (SLOTS - 1) * INTERVAL if start is None else start
    final = first + (SLOTS - 1) * INTERVAL
    last = min(latest_closed, final)
    closed_slots = max(0, (last - first) // INTERVAL + 1)

    cycle_counts = dict.fromkeys(CYCLE_STATES, 0)
    recorded = defaultdict(set)
    native = defaultdict(list)
    legacy = defaultdict(list)
    first_observed_slot = None

    for item in cycles:
        if not isinstance(item, dict) or not _timestamp(item.get("checked_at"), data["checked_at"]):
            cycle_counts["malformed"] += 1
            continue
        completed = item["checked_at"]
        completed_us = round(completed * MICROSECONDS)
        slot = ((completed_us - PHASE * MICROSECONDS + 1) //
                (INTERVAL * MICROSECONDS)) * INTERVAL + PHASE
        on_slot = completed_us - slot * MICROSECONDS <= GRACE * MICROSECONDS
        results = item.get("results")
        valid = _valid_results(results)
        current = valid and results.keys() == COHORT
        if current:
            observed = slot if on_slot else slot + INTERVAL
            first_observed_slot = observed if first_observed_slot is None else min(first_observed_slot, observed)
        if not first <= slot <= last:
            cycle_counts["outside_closed_window"] += 1
            continue

        if not on_slot:
            cycle_counts["out_of_slot"] += 1
            recorded[slot].add("off_grid_only")
        elif not valid:
            cycle_counts["malformed"] += 1
            recorded[slot].add("invalid_recorded")
        elif not current:
            cycle_counts["other_cohort"] += 1
            recorded[slot].add("other_cohort_only")
        elif manager_mode:
            reason, state = _manager_proof_status(item, proof_index, invocation_counts, slot, completed_us)
            if reason is None:
                native[slot].append(results)
            else:
                cycle_counts[reason] += 1
                recorded[slot].add(state)
        elif "timer_at_us" not in item:
            legacy[slot].append(results)
        elif not _native_stamp_valid(item["timer_at_us"], slot, completed_us):
            cycle_counts["invalid_timer_provenance"] += 1
            recorded[slot].add("invalid_recorded")
        else:
            native[slot].append(results)

    slot_counts = dict.fromkeys(SLOT_STATES, 0)
    slot_counts["pending_not_due"] = SLOTS - closed_slots
    examples = {state: [] for state in SLOT_STATES if state not in (
        "native", "unobserved_before_cohort", "pending_not_due",
    )}
    nodes = {host: {"paired": 0, "failed": 0} for host in HOSTS}
    legacy_nodes = {host: {"paired": 0, "failed": 0} for host in HOSTS}
    for slot in range(first, last + 1, INTERVAL):
        if start is None and (first_observed_slot is None or slot < first_observed_slot):
            state = "unobserved_before_cohort"
        elif "ambiguous_manager_proof" in recorded[slot]:
            state = "ambiguous_manager_proof"
        elif len(native[slot]) == 1:
            state = "native"
            _tally(nodes, native[slot][0])
        elif native[slot]:
            state = "ambiguous_native"
        elif legacy[slot]:
            state = "recorded_without_native"
            if len(legacy[slot]) == 1:
                _tally(legacy_nodes, legacy[slot][0])
            else:
                cycle_counts["multiple_legacy_slots"] += 1
        else:
            priority = ("invalid_recorded", "recorded_without_manager_proof", "other_cohort_only", "off_grid_only")
            state = next((key for key in priority if key in recorded[slot]), "missing_whole_slot")
        slot_counts[state] += 1
        if state in examples and len(examples[state]) < EXAMPLE_LIMIT:
            examples[state].append(_wall_time(slot))

    return {
        "window": {
            "mode": "preview" if start is None else "fixed",
            "native_provenance": "manager" if manager_mode else "cycle_stamp",
            "first_slot": _wall_time(first), "last_closed_slot": _wall_time(last) if closed_slots else None,
            "last_expected_slot": _wall_time(final), "evaluated_at": _wall_time(now),
            "expected_slots": SLOTS, "closed_slots": closed_slots,
            "all_slots_due": closed_slots == SLOTS,
            "all_slots_native": slot_counts["native"] == SLOTS,
            "grace_seconds": GRACE, "calendar": CALENDAR,
        },
        "slots": slot_counts,
        "cycles": cycle_counts,
        "nodes": nodes,
        "legacy_nodes": legacy_nodes,
        "examples": examples,
        "authorizes_switch": False,
    }


def parse_arguments(argv):
    if argv == ["--preview"]:
        return None, False
    manager_mode = argv.count("--manager-proof") == 1
    if manager_mode:
        argv = [arg for arg in argv if arg != "--manager-proof"]
    if len(argv) == 2 and argv[0] == "--start-epoch" and re.fullmatch(r"[0-9]{1,10}", argv[1]):
        return int(argv[1]), manager_mode
    raise CadenceError("expected_start_epoch_or_explicit_preview")


def main():
    try:
        start, manager_mode = parse_arguments(sys.argv[1:])
        timer = _query_bounded(
            "/usr/bin/systemctl", "show", "--no-pager", TIMER,
            "-p", "ActiveState", "-p", "TimersCalendar", "-p", "TimersMonotonic",
            "-p", "AccuracyUSec", "-p", "RandomizedDelayUSec",
        )
        clock = _query_bounded("/usr/bin/timedatectl", "show", "-p", "NTPSynchronized", "--value")
        verify_environment(socket.gethostname(), timer, clock)
        data = load_comparison()
        proofs = load_manager_proofs() if manager_mode else LEGACY_PROVENANCE
        result = report(data, time.time(), start=start, proofs=proofs)
        result["current_environment"] = {
            "host": SITE, "central_source": CENTRAL, "timer_active": True, "clock_synchronized": True,
        }
    except CadenceError as error:
        print(json.dumps({"error": str(error), "authorizes_switch": False}, sort_keys=True))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

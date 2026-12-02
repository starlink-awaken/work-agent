"""Record independent per-invocation evidence from the local systemd manager."""

from dataclasses import dataclass
import fcntl
import json
import math
import os
from pathlib import Path
import re
import select
import socket
import stat
import subprocess
import tempfile
import time


SITE = "infra-ops-01"
OS_HOSTNAME = "unit-ops-01"
CENTRAL = "control-01"
SERVICE = "work-agent-fleet-shadow-site.service"
TIMER = "work-agent-fleet-shadow-site.timer"
COMPARISON = Path("/var/lib/work-agent-fleet-shadow-site/comparison.json")
LEDGER = Path("/var/lib/work-agent-fleet-shadow-proof/proofs.json")
BUS = "org.freedesktop.systemd1"
UNIT_PATH = "/org/freedesktop/systemd1/unit/work_2dagent_2dfleet_2dshadow_2dsite_2e"
US = 1_000_000
MAX_ROWS = 2304
MAX_COMPARISON_BYTES = 4 * 1024 * 1024
MAX_LEDGER_BYTES = 1024 * 1024
MAX_OBSERVER_DELAY_US = 40 * US
INVOCATION = re.compile(r"[a-f0-9]{32}")
REVERSE_ACTIVATORS = (
    "WantedBy", "RequiredBy", "RequisiteOf", "BoundBy", "UpheldBy",
    "OnSuccessOf", "OnFailureOf", "ConsistsOf",
)


class ProofError(ValueError):
    """Current manager evidence or private state was insufficient."""


@dataclass(frozen=True, slots=True)
class ManagerSample:
    timer_target: str
    trigger_us: int
    trigger_mono_us: int
    name: str
    names: tuple[str, ...]
    triggered_by: tuple[str, ...]
    refuse_manual_start: bool
    invocation_id: str
    inactive_exit_mono_us: int
    active_state: str
    follow: str
    reverse_activators: tuple[str, ...]
    result: str
    exec_start_mono_us: int
    exec_exit_us: int
    exec_exit_mono_us: int


def run_bounded(argv, *, timeout=2, max_bytes=8192):
    """Read no more than the specified byte or time limits from one fixed query."""
    deadline = time.monotonic() + timeout
    output = bytearray()
    try:
        process = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        raise ProofError("manager_query_unavailable") from exc
    try:
        if process.stdout is None:
            raise ProofError("manager_query_unavailable")
        with process.stdout as pipe:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([pipe], [], [], remaining)[0]:
                    raise ProofError("manager_query_timeout")
                chunk = os.read(pipe.fileno(), max_bytes + 1 - len(output))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > max_bytes:
                    raise ProofError("manager_query_oversize")
        if process.wait(timeout=max(0, deadline - time.monotonic())) != 0:
            raise ProofError("manager_query_failed")
    except subprocess.TimeoutExpired as exc:
        raise ProofError("manager_query_timeout") from exc
    except OSError as exc:
        raise ProofError("manager_query_failed") from exc
    finally:
        if process.poll() is None:
            try:
                process.kill()
                process.wait(timeout=0.1)
            except (OSError, subprocess.TimeoutExpired):
                pass
    return bytes(output)


def strict_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ProofError("duplicate_json_key")
        value[key] = item
    return value


def reject_constant(_value):
    raise ProofError("invalid_json_constant")


def decode_json(raw):
    try:
        return json.loads(raw, object_pairs_hook=strict_object, parse_constant=reject_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ProofError("invalid_json") from exc


def integer(value):
    return type(value) is int and 0 <= value < 1 << 64


def exact_string_list(value):
    return type(value) is list and all(type(item) is str for item in value)


def exact_byte_list(value):
    return type(value) is list and all(type(item) is int and 0 <= item <= 255 for item in value)


TYPE_VALIDATORS = {
    "s": lambda v: type(v) is str,
    "b": lambda v: type(v) is bool,
    "t": integer,
    "as": exact_string_list,
    "ay": exact_byte_list,
}


def parse_properties(raw, signatures):
    lines = raw.splitlines()
    if len(lines) != len(signatures):
        raise ProofError("manager_reply_count")
    result = []
    for line, signature in zip(lines, signatures, strict=True):
        reply = decode_json(line)
        if (type(reply) is not dict or set(reply) != {"type", "data"}
                or reply["type"] != signature or not TYPE_VALIDATORS[signature](reply["data"])):
            raise ProofError("manager_reply_type")
        result.append(reply["data"])
    return tuple(result)


def query_properties(object_name, interface, names, signatures, runner):
    argv = (
        "/usr/bin/busctl", "--system", "--no-pager", "--json=short", "--timeout=2s",
        "get-property", BUS, UNIT_PATH + object_name, BUS + "." + interface, *names,
    )
    return parse_properties(runner(argv), signatures)


def read_manager(runner=run_bounded):
    target, trigger_us, trigger_mono_us = query_properties(
        "timer", "Timer", ("Unit", "LastTriggerUSec", "LastTriggerUSecMonotonic"),
        ("s", "t", "t"), runner,
    )
    name, names, sources, refuse, identity, start, state, following, *reverse = query_properties(
        "service", "Unit",
        ("Id", "Names", "TriggeredBy", "RefuseManualStart", "InvocationID",
         "InactiveExitTimestampMonotonic", "ActiveState", "Following", *REVERSE_ACTIVATORS),
        ("s", "as", "as", "b", "ay", "t", "s", "s", *("as",) * len(REVERSE_ACTIVATORS)),
        runner,
    )
    result, exec_start, exit_us, exit_mono = query_properties(
        "service", "Service", ("Result", "ExecMainStartTimestampMonotonic", "ExecMainExitTimestamp",
                               "ExecMainExitTimestampMonotonic"), ("s", "t", "t", "t"), runner,
    )
    if len(identity) != 16 or not any(identity):
        raise ProofError("manager_invocation_invalid")
    return ManagerSample(
        target, trigger_us, trigger_mono_us, name, tuple(names), tuple(sources), refuse,
        bytes(identity).hex(), start, state, following, tuple(item for items in reverse for item in items),
        result, exec_start, exit_us, exit_mono,
    )


def exact_invocation(value):
    return type(value) is str and INVOCATION.fullmatch(value) is not None and value != "0" * 32


def approved_schedule(stamp):
    return (integer(stamp) and stamp > 0
            and 240 * US <= stamp % (300 * US) <= 250 * US)


def timestamp_us(value):
    if not (type(value) in (int, float) and 0 < value <= 4_102_444_800 and math.isfinite(value)):
        raise ProofError("comparison_timestamp_invalid")
    return round(value * US)


def validate_sample(manager, comparison):
    if (manager.timer_target != SERVICE or manager.name != SERVICE or manager.names != (SERVICE,)
            or manager.triggered_by != (TIMER,) or manager.refuse_manual_start is not True
            or manager.follow or manager.reverse_activators):
        raise ProofError("manager_activation_not_exclusive")
    if manager.result != "success" or manager.active_state != "inactive":
        raise ProofError("source_invocation_unfinished")
    if (not approved_schedule(manager.trigger_us)
            or not 0 < manager.trigger_mono_us <= manager.inactive_exit_mono_us
            <= manager.exec_start_mono_us <= manager.exec_exit_mono_us
            or manager.inactive_exit_mono_us - manager.trigger_mono_us > 10 * US
            or manager.exec_exit_mono_us - manager.trigger_mono_us > 30 * US):
        raise ProofError("manager_timing_invalid")
    if (type(comparison) is not dict or comparison.get("version") != 1
            or type(comparison.get("version")) is not int or comparison.get("site_source") != SITE
            or comparison.get("central_source") != CENTRAL):
        raise ProofError("comparison_identity_invalid")
    cycles = comparison.get("cycles")
    if type(cycles) is not list or not 1 <= len(cycles) <= MAX_ROWS or type(cycles[-1]) is not dict:
        raise ProofError("comparison_cycles_invalid")
    latest = cycles[-1]
    identity = latest.get("invocation_id")
    if not exact_invocation(identity) or identity != manager.invocation_id:
        raise ProofError("comparison_invocation_mismatch")
    if type(latest.get("results")) is not dict:
        raise ProofError("comparison_results_invalid")
    checked = timestamp_us(latest.get("checked_at"))
    if (checked != timestamp_us(comparison.get("checked_at"))
            or not manager.trigger_us <= checked <= manager.trigger_us + 30 * US
            or checked > manager.exec_exit_us + 1):
        raise ProofError("comparison_outside_native_invocation")
    return {"invocation_id": identity, "timer_at_us": manager.trigger_us, "checked_at_us": checked}


def open_private_directory(path, owner):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        raise ProofError("private_directory_unavailable") from exc
    try:
        info = os.fstat(descriptor)
        if info.st_uid != owner or stat.S_IMODE(info.st_mode) != 0o700:
            raise ProofError("private_directory_permissions")
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def checked_file(descriptor, owner):
    info = os.fstat(descriptor)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != owner or stat.S_IMODE(info.st_mode) != 0o600:
        raise ProofError("private_file_permissions")
    return info


def read_at(parent, filename, owner, limit):
    descriptor = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(descriptor, "rb") as stream:
        if checked_file(stream.fileno(), owner).st_size > limit:
            raise ProofError("private_file_oversize")
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ProofError("private_file_oversize")
    return decode_json(raw)


def read_private_json(path, *, owner=0):
    descriptor = open_private_directory(path.parent, owner)
    try:
        return read_at(descriptor, path.name, owner, MAX_COMPARISON_BYTES)
    except OSError as exc:
        raise ProofError("private_file_unavailable") from exc
    finally:
        os.close(descriptor)


def validate_row(row):
    if (type(row) is not dict or set(row) != {"invocation_id", "timer_at_us", "checked_at_us"}
            or not exact_invocation(row["invocation_id"]) or not approved_schedule(row["timer_at_us"])
            or not integer(row["checked_at_us"])
            or not row["timer_at_us"] <= row["checked_at_us"] <= row["timer_at_us"] + 30 * US):
        raise ProofError("proof_row_invalid")


def strictly_later(new, old):
    return all(new[key] > old[key] for key in ("timer_at_us", "checked_at_us"))


def history_rows(document):
    if (type(document) is not dict or set(document) != {"version", "proofs"}
            or type(document["version"]) is not int or document["version"] != 1
            or type(document["proofs"]) is not list or len(document["proofs"]) > MAX_ROWS):
        raise ProofError("proof_ledger_invalid")
    seen = set()
    previous = None
    for row in document["proofs"]:
        validate_row(row)
        identity = row["invocation_id"]
        if identity in seen or (previous is not None and not strictly_later(row, previous)):
            raise ProofError("proof_ledger_order")
        seen.add(identity)
        previous = row
    return document["proofs"]


def replace_ledger(parent, path, rows):
    descriptor, filename = tempfile.mkstemp(prefix=".proofs-", dir=path.parent)
    temporary = Path(filename).name
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump({"version": 1, "proofs": rows}, stream, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path.name, src_dir_fd=parent, dst_dir_fd=parent)
        os.fsync(parent)
    finally:
        try:
            os.unlink(temporary, dir_fd=parent)
        except FileNotFoundError:
            pass


def record_proof(path, candidate, *, owner=0):
    validate_row(candidate)
    parent = open_private_directory(path.parent, owner)
    try:
        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
        descriptor = os.open(".proofs.lock", flags, mode=0o600, dir_fd=parent)
        with os.fdopen(descriptor, "r+b") as lock:
            checked_file(lock.fileno(), owner)
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                history = history_rows(read_at(parent, path.name, owner, MAX_LEDGER_BYTES))
            except FileNotFoundError:
                history = []
            for row in history:
                if row["invocation_id"] == candidate["invocation_id"]:
                    if row != candidate:
                        raise ProofError("proof_invocation_conflict")
                    return False
            if history and not strictly_later(candidate, history[-1]):
                raise ProofError("proof_backfill_denied")
            replace_ledger(parent, path, [*history, candidate][-MAX_ROWS:])
            return True
    except OSError as exc:
        raise ProofError("proof_ledger_unavailable") from exc
    finally:
        os.close(parent)


def observe(manager, comparison, destination, *, owner=0, now_us=None):
    before = manager()
    cycle_data = read_private_json(comparison, owner=owner)
    after = manager()
    if before != after:
        raise ProofError("manager_changed_during_read")
    candidate = validate_sample(after, cycle_data)
    observed_at = time.time_ns() // 1000 if now_us is None else now_us
    if not after.exec_exit_us <= observed_at <= after.trigger_us + MAX_OBSERVER_DELAY_US:
        raise ProofError("proof_observer_outside_invocation")
    return record_proof(destination, candidate, owner=owner)


def main():
    if os.geteuid() != 0 or socket.gethostname() != OS_HOSTNAME:
        print("manager_proof=UNAVAILABLE reason=host_identity")
        return 1
    try:
        created = observe(read_manager, COMPARISON, LEDGER)
    except ProofError as exc:
        print(f"manager_proof=UNAVAILABLE reason={exc}")
        return 1
    print("manager_proof=RECORDED" if created else "manager_proof=ALREADY_RECORDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

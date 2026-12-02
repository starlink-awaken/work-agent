#!/usr/bin/python3
"""Seal the approved 235H observation window on its site manager."""

import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import stat
import sys
import tempfile
import time

CHECKER_PATH = Path(__file__).resolve().with_name("check_shadow_cadence.py")
CHECKER_SPEC = importlib.util.spec_from_file_location("work_agent_shadow_cadence", CHECKER_PATH)
CHECKER = importlib.util.module_from_spec(CHECKER_SPEC)
CHECKER_SPEC.loader.exec_module(CHECKER)

START_EPOCH = 1795776840
CAPTURE_EPOCH = START_EPOCH + 7 * 86400 + 45
STATE_ROOT = Path("/var/lib/work-agent-fleet-shadow-cadence")
WINDOW_NAME = f"window-{START_EPOCH}"
RECEIPT_NAME = "receipt.json"
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class CaptureRefused(ValueError):
    """A refusal that can safely be printed to the unit journal."""


def verify_site():
    timer = CHECKER._query_bounded(
        "/usr/bin/systemctl", "show", "--no-pager", CHECKER.TIMER,
        "-p", "ActiveState", "-p", "TimersCalendar", "-p", "TimersMonotonic",
        "-p", "AccuracyUSec", "-p", "RandomizedDelayUSec",
    )
    clock = CHECKER._query_bounded("/usr/bin/timedatectl", "show", "-p", "NTPSynchronized", "--value")
    CHECKER.verify_environment(socket.gethostname(), timer, clock)


def read_input(path, label, owner):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        with os.fdopen(os.open(path, flags), "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise CHECKER.CadenceError(f"{label}_file_identity_invalid")
            if info.st_size > CHECKER.MAX_BYTES:
                raise CHECKER.CadenceError(f"{label}_file_too_large")
            raw = stream.read(CHECKER.MAX_BYTES + 1)
    except OSError:
        raise CHECKER.CadenceError(f"{label}_file_unavailable") from None
    if len(raw) > CHECKER.MAX_BYTES:
        raise CHECKER.CadenceError(f"{label}_file_too_large")
    try:
        return raw, json.loads(raw, object_pairs_hook=CHECKER._reject_duplicate_keys,
                               parse_constant=CHECKER._reject_constant)
    except (ValueError, RecursionError):
        raise CHECKER.CadenceError(f"{label}_json_invalid") from None


def write_file(path, data, mode):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags, mode), "wb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def destination_absent(root_fd):
    try:
        os.stat(WINDOW_NAME, dir_fd=root_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise CaptureRefused("archive_exists")


def assess(report):
    nodes = report["nodes"]
    verified = (
        report["window"]["native_provenance"] == "manager"
        and report["window"]["all_slots_due"]
        and report["window"]["all_slots_native"]
        and report["slots"]["native"] == CHECKER.SLOTS
        and nodes.keys() == CHECKER.COHORT
        and all(row == {"paired": CHECKER.SLOTS, "failed": 0} for row in nodes.values())
    )
    if verified:
        return "VERIFIED", "COMPLETE_PAIRS"
    return "INCOMPLETE", "SOME_PAIRS" if any(row["paired"] for row in nodes.values()) else "NO_PAIRS"


def collect_inputs(comparison, manager_proofs, owner, now, verify):
    errors = []
    documents = {}
    try:
        verify()
    except CHECKER.CadenceError as error:
        errors.append(str(error))

    for name, source, label in (("comparison.json", comparison, "comparison"),
                                ("proofs.json", manager_proofs, "manager_proof")):
        try:
            documents[name] = read_input(source, label, owner)
        except CHECKER.CadenceError as error:
            errors.append(str(error))

    evaluated = time.time() if now is None else now
    if evaluated < CAPTURE_EPOCH:
        raise CaptureRefused("before_capture_deadline")
    for name, (_, data) in tuple(documents.items()):
        try:
            if name == "comparison.json":
                CHECKER._validate_record(data, evaluated)
            else:
                CHECKER.validate_proofs(data)
        except CHECKER.CadenceError as error:
            errors.append(str(error))
            del documents[name]
    return documents, evaluated, errors


def capture(root, comparison, manager_proofs, *, now=None, verify=verify_site, owner=0, group=None):
    if (time.time() if now is None else now) < CAPTURE_EPOCH:
        raise CaptureRefused("before_capture_deadline")
    if group is None:
        group = os.getegid()
    root_fd = os.open(root, DIRECTORY_FLAGS)
    try:
        metadata = os.fstat(root_fd)
        if (metadata.st_uid != owner or metadata.st_gid != group
                or stat.S_IMODE(metadata.st_mode) != 0o750):
            raise CaptureRefused("state_directory_identity_invalid")
        destination_absent(root_fd)
        documents, evaluated, errors = collect_inputs(comparison, manager_proofs, owner, now, verify)
        report = None
        if not errors:
            try:
                report = CHECKER.report(documents["comparison.json"][1], evaluated, start=START_EPOCH,
                                        proofs=documents["proofs.json"][1])
            except CHECKER.CadenceError as error:
                errors.append(str(error))
        status, source_health = ("CAPTURE_ERROR", "FAILED") if errors else assess(report)
        receipt = {
            "schema": 1,
            "status": status,
            "source_health": source_health,
            "site": CHECKER.SITE,
            "central_source": CHECKER.CENTRAL,
            "window_start_epoch": START_EPOCH,
            "capture_due_epoch": CAPTURE_EPOCH,
            "captured_at_epoch": evaluated,
            "authorizes_switch": False,
            "errors": errors,
            "inputs": {name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                       for name, (raw, _) in documents.items()},
        }
        if report is not None:
            receipt["report"] = report
        with tempfile.TemporaryDirectory(prefix=f".{WINDOW_NAME}.", dir=root) as directory:
            stage = Path(directory)
            for name, (raw, _) in documents.items():
                write_file(stage / name, raw, 0o600)
            encoded = (json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
            write_file(stage / RECEIPT_NAME, encoded, 0o640)
            stage_fd = os.open(stage, DIRECTORY_FLAGS)
            try:
                os.fchmod(stage_fd, 0o750)
                os.fsync(stage_fd)
                destination_absent(root_fd)
                # A prior legitimate capture has a receipt. rename cannot overwrite a nonempty directory.
                try:
                    os.rename(stage.name, WINDOW_NAME, src_dir_fd=root_fd, dst_dir_fd=root_fd)
                except OSError as error:
                    if error.errno in (errno.EEXIST, errno.ENOTEMPTY, errno.ENOTDIR):
                        raise CaptureRefused("archive_exists") from None
                    raise
                os.fsync(root_fd)
            finally:
                os.close(stage_fd)
        return receipt
    finally:
        os.close(root_fd)


def main():
    try:
        if sys.argv[1:]:
            raise CaptureRefused("unexpected_arguments")
        if os.geteuid() != 0:
            raise CaptureRefused("requires_root")
        receipt = capture(STATE_ROOT, CHECKER.COMPARISON, CHECKER.MANAGER_PROOFS)
    except (CaptureRefused, OSError) as error:
        reason = str(error) if isinstance(error, CaptureRefused) else "archive_io_failed"
        print(json.dumps({"status": "CAPTURE_REFUSED", "error": reason, "authorizes_switch": False}))
        return 2
    print(json.dumps({"status": receipt["status"], "archive": str(STATE_ROOT / WINDOW_NAME / RECEIPT_NAME),
                      "authorizes_switch": False}))
    return 2 if receipt["status"] == "CAPTURE_ERROR" else 0


if __name__ == "__main__":
    raise SystemExit(main())

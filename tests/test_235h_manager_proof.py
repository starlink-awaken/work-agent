"""Exercise the read-only manager evidence and its separate proof ledger."""

from dataclasses import replace
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ENTRYPOINT = Path(__file__).resolve().parents[1] / "ops" / "235h-field" / "manager_proof.py"
SPEC = importlib.util.spec_from_file_location("manager_proof", ENTRYPOINT)
proof = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proof)


FIRST_SLOT_US = 1_795_772_640_000_000
TRIGGER_US = FIRST_SLOT_US + 2_043_065
INVOCATION = "c011ec7055f04df88047abd7ad010701"
SECOND_INVOCATION = "c011ec7055f04df88047abd7ad010702"


def manager(**changes):
    snapshot = proof.ManagerSample(
        timer_target=proof.SERVICE,
        trigger_us=TRIGGER_US,
        trigger_mono_us=85_783_920_739,
        name=proof.SERVICE,
        names=(proof.SERVICE,),
        triggered_by=(proof.TIMER,),
        refuse_manual_start=True,
        invocation_id=INVOCATION,
        inactive_exit_mono_us=85_783_923_749,
        active_state="inactive",
        follow="",
        reverse_activators=(),
        result="success",
        exec_start_mono_us=85_784_020_739,
        exec_exit_us=TRIGGER_US + 170_000,
        exec_exit_mono_us=85_784_090_739,
    )
    return replace(snapshot, **changes)


def comparison(**changes):
    latest = dict(
        invocation_id=INVOCATION,
        checked_at=(TRIGGER_US + 163_612) / 1_000_000,
        results={"a": "PAIRED", "b": "MISSED"},
        timer_at_us=TRIGGER_US - 300_000_000,  # legacy stale env ignored
    )
    latest.update(changes)
    return {"version": 1, "checked_at": latest["checked_at"],
            "site_source": "infra-ops-01", "central_source": "control-01",
            "cycles": [{"invocation_id": SECOND_INVOCATION, "checked_at": 1.0}, latest]}


class ManagerProofTest(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(proof, "manager proof observer has not been implemented")

    def test_only_root_on_current_ops_host_can_record(self):
        for uid, hostname, expected in (
            (0, "unit-ops-01", 0), (0, "infra-ops-01", 1),
            (0, "unit-net-01", 1), (501, "unit-ops-01", 1),
        ):
            with self.subTest(uid=uid, hostname=hostname), \
                    mock.patch.object(proof.os, "geteuid", return_value=uid), \
                    mock.patch.object(proof.socket, "gethostname", return_value=hostname), \
                    mock.patch.object(proof, "observe", return_value=True) as observe, \
                    mock.patch("builtins.print"):
                self.assertEqual(proof.main(), expected)
                self.assertEqual(observe.call_count, int(expected == 0))

    def test_proof_uses_native_manager_timestamp_for_latest_invocation(self):
        self.assertEqual(
            proof.validate_sample(manager(), comparison()),
            {"invocation_id": INVOCATION, "timer_at_us": TRIGGER_US,
             "checked_at_us": TRIGGER_US + 163_612},
        )

    def test_rejects_ambiguous_manual_dependencies_or_unfinished_oneshot(self):
        cases = (
            {"timer_target": "wrong.service"}, {"name": "wrong.service"},
            {"names": (proof.SERVICE, "alias.service")},
            {"triggered_by": (proof.TIMER, "other.timer")},
            {"refuse_manual_start": False}, {"follow": "other.service"},
            {"reverse_activators": ("boot.target",)}, {"result": "exit-code"},
            {"active_state": "activating"}, {"exec_start_mono_us": 85_783_920_739},
            {"exec_exit_mono_us": 85_783_999_999},
        )
        for case in cases:
            with self.subTest(case=case), self.assertRaises(proof.ProofError):
                proof.validate_sample(manager(**case), comparison())

    def test_rejects_stale_other_invocation_invalid_timing_and_historical_cycle(self):
        cases = (
            (manager(invocation_id=SECOND_INVOCATION), comparison()),
            (manager(trigger_mono_us=85_783_923_750), comparison()),
            (manager(trigger_mono_us=85_773_923_748), comparison()),
            (manager(trigger_us=FIRST_SLOT_US + 10_000_001), comparison()),
            (manager(), comparison(checked_at=(TRIGGER_US - 1) / 1_000_000)),
            (manager(), comparison(checked_at=(TRIGGER_US + 30_000_001) / 1_000_000)),
            (manager(exec_exit_us=TRIGGER_US + 1), comparison()),
            (manager(), comparison(invocation_id=None)),
            (manager(), dict(comparison(), checked_at=0.0)),
            (manager(), dict(comparison(), site_source="wrong")),
            (manager(), dict(comparison(), site_source="unit-ops-01")),
        )
        for case in cases:
            with self.subTest(case=case), self.assertRaises(proof.ProofError):
                proof.validate_sample(*case)

    def test_guarded_record_is_idempotent_and_never_backfills(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            src = root / "src"
            dst = root / "dst"
            src.mkdir(mode=0o700)
            dst.mkdir(mode=0o700)
            state = src / "comparison.json"
            state.write_text(json.dumps(comparison()))
            state.chmod(0o600)
            output = dst / "proofs.json"
            owner = os.getuid()
            calls = []
            def current():
                calls.append(True)
                return manager()
            self.assertTrue(proof.observe(current, state, output, owner=owner, now_us=TRIGGER_US + 1_000_000))
            self.assertEqual(len(calls), 2)
            first_out = output.read_bytes()
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            self.assertFalse(proof.observe(current, state, output, owner=owner, now_us=TRIGGER_US + 1_000_000))
            self.assertEqual(output.read_bytes(), first_out)
            with self.assertRaisesRegex(proof.ProofError, "proof_observer_outside_invocation"):
                proof.observe(current, state, output, owner=owner,
                              now_us=TRIGGER_US + proof.MAX_OBSERVER_DELAY_US + 1)
            self.assertEqual(output.read_bytes(), first_out)
            newer = {
                "invocation_id": SECOND_INVOCATION,
                "timer_at_us": TRIGGER_US + 300_000_000,
                "checked_at_us": TRIGGER_US + 300_163_612,
            }
            self.assertTrue(proof.record_proof(output, newer, owner=owner))
            older = {
                "invocation_id": "c011ec7055f04df88047abd7ad010703",
                "timer_at_us": TRIGGER_US,
                "checked_at_us": TRIGGER_US + 190_000,
            }
            with self.assertRaises(proof.ProofError):
                proof.record_proof(output, older, owner=owner)
            self.assertEqual(len(json.loads(output.read_bytes())["proofs"]), 2)

    def test_changed_manager_state_cannot_write_a_proof(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state = root / "comparison.json"
            state.write_text(json.dumps(comparison()))
            state.chmod(0o600)
            output = root / "proofs.json"
            snapshot = iter([manager(), manager(invocation_id=SECOND_INVOCATION)])
            with self.assertRaises(proof.ProofError):
                proof.observe(lambda: next(snapshot), state, output, owner=os.getuid())
            self.assertFalse(output.exists())

    def test_unsafe_source_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state = root / "comparison.json"
            state.touch(mode=0o644)
            with self.assertRaises(proof.ProofError):
                proof.read_private_json(state, owner=os.getuid())
            state.unlink()
            state.symlink_to(root / "absent")
            with self.assertRaises(proof.ProofError):
                proof.read_private_json(state, owner=os.getuid())
            state.unlink()
            os.mkfifo(state, 0o600)
            with self.assertRaises(proof.ProofError):
                proof.read_private_json(state, owner=os.getuid())

    def test_exact_bus_reply_shape(self):
        raw = b'{"type":"t","data":1795772642043065}\n{"type":"as","data":["x"]}\n'
        self.assertEqual(proof.parse_properties(raw, ("t", "as")), (1795772642043065, ["x"]))
        for malformed in (raw + raw, raw.replace(b'"t"', b'"s"'), raw.replace(b'1795772642043065', b'true'), b'garbage'):
            with self.subTest(malformed=malformed), self.assertRaises(proof.ProofError):
                proof.parse_properties(malformed, ("t", "as"))

    def test_bounded_reader_caps_output_and_execution(self):
        self.assertEqual(proof.run_bounded((sys.executable, "-c", 'print("ok")')), b"ok\n")
        with self.assertRaises(proof.ProofError):
            proof.run_bounded((sys.executable, "-c", 'print("x" * 8192)'), max_bytes=128)
        with self.assertRaises(proof.ProofError):
            proof.run_bounded((sys.executable, "-c", "import time; time.sleep(5)"), timeout=0.08)


if __name__ == "__main__":
    unittest.main()

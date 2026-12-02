"""Contract tests for the read-only 235H timer assessment."""

import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest

ENTRYPOINT = Path(__file__).resolve().parents[1] / "ops" / "235h-field" / "check_shadow_cadence.py"
SPEC = importlib.util.spec_from_file_location("check_shadow_cadence", ENTRYPOINT)
cadence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cadence)


BASE = 1_795_764_240
STEP = 300


def cycle(slot, *, offset=2, native=True, results=None):
    row = {
        "checked_at": slot + offset,
        "results": dict.fromkeys(cadence.HOSTS, "PAIRED") if results is None else results,
    }
    if native:
        row["timer_at_us"] = slot * 1_000_000 + 1
    return row


def record(cycles, now):
    return {
        "version": 1,
        "site_source": "infra-ops-01",
        "central_source": "control-01",
        "checked_at": now,
        "rows": dict.fromkeys(cadence.HOSTS, {}),
        "cycles": cycles,
        "history": ["should never appear"],
    }


class CadenceTest(unittest.TestCase):
    def evaluate(self, rows, *, last=BASE, now=None):
        now = last + 30 if now is None else now
        return cadence.report(record(rows, now), now)

    def test_complete_window_with_per_node_failure(self):
        last = BASE + 2015 * STEP
        rows = [cycle(BASE + index * STEP) for index in range(2016)]
        rows[100]["results"][cadence.HOSTS[0]] = "private failure"
        result = self.evaluate(rows, last=last)
        self.assertEqual(result["window"]["expected_slots"], 2016)
        self.assertEqual(result["slots"]["native"], 2016)
        self.assertEqual(result["slots"]["unobserved_before_cohort"], 0)
        self.assertTrue(result["window"]["all_slots_due"])
        self.assertTrue(result["window"]["all_slots_native"])
        self.assertEqual(result["nodes"][cadence.HOSTS[0]], {"paired": 2015, "failed": 1})
        self.assertEqual(result["nodes"][cadence.HOSTS[-1]], {"paired": 2016, "failed": 0})
        self.assertNotIn("private failure", json.dumps(result))
        self.assertNotIn("should never appear", json.dumps(result))
        self.assertFalse(result["authorizes_switch"])

    def test_initial_observation_and_empty_evidence(self):
        result = self.evaluate([cycle(BASE)], last=BASE + 2 * STEP)
        self.assertEqual(result["slots"]["unobserved_before_cohort"], 2013)
        self.assertTrue(result["window"]["all_slots_due"])
        self.assertFalse(result["window"]["all_slots_native"])
        self.assertEqual(result["slots"]["missing_whole_slot"], 2)
        self.assertEqual(len(result["examples"]["missing_whole_slot"]), 2)
        self.assertEqual(result["slots"]["native"], 1)
        blank = self.evaluate([])
        self.assertEqual(blank["slots"]["unobserved_before_cohort"], 2016)
        self.assertEqual(blank["slots"]["missing_whole_slot"], 0)

    def test_excludes_slot_until_grace_passes(self):
        for now, expected in ((BASE + 29.99, 0), (BASE + 30, 1)):
            with self.subTest(now=now):
                result = self.evaluate([cycle(BASE)], now=now)
                self.assertEqual(result["slots"]["native"], expected)

    def test_legacy_duplicate_bad_trigger_and_off_grid(self):
        rows = [
            cycle(BASE),
            cycle(BASE + STEP, native=False),
            cycle(BASE + 2 * STEP, native=False),
            cycle(BASE + 2 * STEP),
            cycle(BASE + 2 * STEP, offset=3),
            cycle(BASE + 3 * STEP, offset=31),
            cycle(BASE + 4 * STEP),
            cycle(BASE + 5 * STEP),
        ]
        rows[-2]["timer_at_us"] = True
        rows[-1]["timer_at_us"] = (BASE + 5 * STEP + 4) * 1_000_000
        result = self.evaluate(rows, last=BASE + 5 * STEP)
        self.assertEqual(result["slots"]["recorded_without_native"], 1)
        self.assertEqual(result["slots"]["ambiguous_native"], 1)
        self.assertEqual(result["slots"]["missing_whole_slot"], 0)
        self.assertEqual(result["slots"]["off_grid_only"], 1)
        self.assertEqual(result["slots"]["invalid_recorded"], 2)
        self.assertEqual(result["cycles"]["out_of_slot"], 1)
        self.assertEqual(result["cycles"]["invalid_timer_provenance"], 2)
        self.assertEqual(result["nodes"][cadence.HOSTS[0]], {"paired": 1, "failed": 0})
        self.assertEqual(result["legacy_nodes"][cadence.HOSTS[0]], {"paired": 1, "failed": 0})

    def test_other_cohort_cannot_cover_current_cohort(self):
        partial = dict.fromkeys(cadence.HOSTS[:3], "PAIRED")
        rows = [
            cycle(BASE, results=partial),
            cycle(BASE + STEP, native=False),
            cycle(BASE + 2 * STEP, results=partial),
            cycle(BASE + 3 * STEP),
        ]
        result = self.evaluate(rows, last=BASE + 3 * STEP)
        self.assertEqual(result["slots"]["unobserved_before_cohort"], 2013)
        self.assertEqual(result["slots"]["other_cohort_only"], 1)
        self.assertEqual(result["slots"]["missing_whole_slot"], 0)
        self.assertEqual(result["cycles"]["other_cohort"], 2)

    def test_off_grid_first_cohort_starts_coverage_at_next_slot(self):
        rows = [cycle(BASE, offset=45, native=False), cycle(BASE + 2 * STEP)]
        result = self.evaluate(rows, last=BASE + 2 * STEP)
        self.assertEqual(result["slots"]["unobserved_before_cohort"], 2014)
        self.assertEqual(result["slots"]["missing_whole_slot"], 1)

    def test_malformed_results_do_not_look_like_a_whole_gap(self):
        broken = cycle(BASE + STEP)
        broken["results"][cadence.HOSTS[0]] = False
        result = self.evaluate([cycle(BASE), broken, {"checked_at": "garbage"}], last=BASE + STEP)
        self.assertEqual(result["slots"]["invalid_recorded"], 1)
        self.assertEqual(result["slots"]["missing_whole_slot"], 0)
        self.assertEqual(result["cycles"]["malformed"], 2)

    def test_pinned_window_cannot_slide_or_reset(self):
        data = record([cycle(BASE + 2 * STEP)], BASE + 2 * STEP + 31)
        result = cadence.report(data, data["checked_at"], start=BASE)
        self.assertEqual(result["window"]["mode"], "fixed")
        self.assertEqual(result["window"]["closed_slots"], 3)
        self.assertEqual(result["slots"]["pending_not_due"], 2013)
        self.assertEqual(result["slots"]["missing_whole_slot"], 2)
        self.assertEqual(result["slots"]["native"], 1)

        later = BASE + 2016 * STEP + 31
        after_end = cadence.report(record([cycle(BASE + 2016 * STEP)], later), later, start=BASE)
        self.assertEqual(after_end["window"]["first_slot"], result["window"]["first_slot"])
        self.assertEqual(after_end["window"]["closed_slots"], 2016)
        self.assertTrue(after_end["window"]["all_slots_due"])
        self.assertFalse(after_end["window"]["all_slots_native"])
        self.assertEqual(after_end["slots"]["native"], 0)
        self.assertEqual(after_end["slots"]["missing_whole_slot"], 2016)
        self.assertEqual(after_end["cycles"]["outside_closed_window"], 1)

    def test_pinned_window_not_due_before_first_grace(self):
        now = BASE + 29.9
        result = cadence.report(record([cycle(BASE)], now), now, start=BASE)
        self.assertEqual(result["window"]["closed_slots"], 0)
        self.assertIsNone(result["window"]["last_closed_slot"])
        self.assertEqual(result["slots"]["pending_not_due"], 2016)

    def test_producer_microsecond_tolerance_and_trigger_accuracy(self):
        rows = [cycle(BASE), cycle(BASE + STEP, offset=10.000001), cycle(BASE + 2 * STEP, offset=11)]
        rows[0]["timer_at_us"] = BASE * 1_000_000 - 1
        rows[1]["timer_at_us"] = (BASE + STEP + 10) * 1_000_000 + 1
        rows[2]["timer_at_us"] = (BASE + 2 * STEP + 10) * 1_000_000 + 2
        result = self.evaluate(rows, last=BASE + 2 * STEP)
        self.assertEqual(result["slots"]["native"], 2)
        self.assertEqual(result["slots"]["invalid_recorded"], 1)

    def test_completion_grace_is_measured_from_schedule_not_trigger(self):
        rows = [cycle(BASE, offset=30), cycle(BASE + STEP, offset=30.000001)]
        rows[0]["timer_at_us"] = (BASE + 10) * 1_000_000
        rows[1]["timer_at_us"] = (BASE + STEP + 10) * 1_000_000
        result = self.evaluate(rows, last=BASE + STEP, now=BASE + STEP + 31)
        self.assertEqual(result["slots"]["native"], 1)
        self.assertEqual(result["slots"]["off_grid_only"], 1)

    def test_pinned_start_validation(self):
        for value in (True, BASE + 1, -BASE):
            with self.subTest(value=value):
                with self.assertRaises(cadence.CadenceError):
                    cadence.report(record([], BASE), BASE, start=value)

    def test_source_and_current_cohort_checked(self):
        for key, value in (("site_source", "wrong"), ("central_source", "wrong"),
                           ("rows", {}), ("checked_at", True), ("cycles", {})):
            with self.subTest(key=key):
                data = record([], BASE)
                data[key] = value
                with self.assertRaises(cadence.CadenceError):
                    cadence.report(data, BASE)


def manager_proof(rows):
    return {"version": 1, "proofs": rows}


def invocation(slot, number=1, offset=2):
    row = cycle(slot, offset=offset)
    row["invocation_id"] = f"{number:032x}"
    proof = {
        "invocation_id": row["invocation_id"],
        "timer_at_us": row["timer_at_us"],
        "checked_at_us": round(row["checked_at"] * 1_000_000),
    }
    return row, proof


class ManagerProofTest(unittest.TestCase):
    def evaluate(self, rows, proofs, *, last=BASE):
        now = last + 30
        return cadence.report(record(rows, now), now, start=BASE, proofs=manager_proof(proofs))

    def test_matching_proof_alone_counts(self):
        first, proof = invocation(BASE)
        first["timer_at_us"] = False
        second, ignored = invocation(BASE + STEP, number=2)
        result = self.evaluate([first, second], [proof], last=BASE + STEP)
        self.assertEqual(result["window"]["native_provenance"], "manager")
        self.assertEqual(result["slots"]["native"], 1)
        self.assertEqual(result["slots"]["recorded_without_manager_proof"], 1)
        self.assertEqual(result["cycles"]["missing_manager_proof"], 1)
        self.assertEqual(result["nodes"][cadence.HOSTS[0]], {"paired": 1, "failed": 0})
        self.assertNotIn(first["invocation_id"], json.dumps(result))

    def test_legacy_stamp_without_invocation_counts_as_missing_proof(self):
        row = cycle(BASE)
        result = self.evaluate([row], [])
        self.assertEqual(result["slots"]["native"], 0)
        self.assertEqual(result["slots"]["recorded_without_manager_proof"], 1)

    def test_wrong_timestamp_stale_trigger_and_malformed_cycle(self):
        rows, proofs = zip(*(invocation(BASE + STEP * i, number=i + 1) for i in range(3)))
        proofs[0]["checked_at_us"] += 1
        proofs[1]["timer_at_us"] -= STEP * 1_000_000
        rows[2]["invocation_id"] = "not-an-id"
        result = self.evaluate(list(rows), list(proofs), last=BASE + 2 * STEP)
        self.assertEqual(result["slots"]["native"], 0)
        self.assertEqual(result["slots"]["invalid_recorded"], 3)
        self.assertEqual(result["cycles"]["invalid_manager_proof"], 3)

    def test_duplicate_proofs_and_duplicate_cycle_invocations_are_ambiguous(self):
        first, proof = invocation(BASE)
        second, second_proof = invocation(BASE + STEP, number=2)
        rows = [first, second, dict(second, checked_at=second["checked_at"] + 1)]
        result = self.evaluate(rows, [proof, dict(proof), second_proof], last=BASE + STEP)
        self.assertEqual(result["slots"]["native"], 0)
        self.assertEqual(result["slots"]["ambiguous_manager_proof"], 2)
        self.assertEqual(result["cycles"]["ambiguous_manager_proof"], 3)

    def test_two_distinct_proofs_in_same_slot_still_ambiguous(self):
        first, proof = invocation(BASE)
        second, second_proof = invocation(BASE, number=2, offset=3)
        result = self.evaluate([first, second], [proof, second_proof])
        self.assertEqual(result["slots"]["native"], 0)
        self.assertEqual(result["slots"]["ambiguous_native"], 1)

    def test_entire_document_is_validated_even_when_proof_is_unused(self):
        _, proof = invocation(BASE)
        malformed = (
            None, {}, {"version": True, "proofs": []}, manager_proof({}),
            manager_proof([proof] * 2305),
            manager_proof([dict(proof, invocation_id="ABC")]),
            manager_proof([dict(proof, checked_at_us=True)]),
            manager_proof([dict(proof, checked_at_us=0)]),
            manager_proof([dict(proof, timer_at_us=-1)]),
            manager_proof([dict(proof, timer_at_us="1")]),
            manager_proof([dict(proof, extra="unexpected")]),
        )
        for document in malformed:
            with self.subTest(document_type=type(document)):
                with self.assertRaisesRegex(cadence.CadenceError, "manager_proof"):
                    cadence.validate_proofs(document)

    def test_manager_proof_preserves_strict_scheduled_grace(self):
        row, proof = invocation(BASE, offset=31)
        proof["timer_at_us"] = (BASE + 8) * 1_000_000
        now = BASE + 40
        result = cadence.report(record([row], now), now, start=BASE, proofs=manager_proof([proof]))
        self.assertEqual(result["slots"]["native"], 0)
        self.assertEqual(result["slots"]["off_grid_only"], 1)

    def test_proof_cli_switch_requires_explicit_fixed_window(self):
        self.assertEqual(cadence.parse_arguments(["--start-epoch", str(BASE)]), (BASE, False))
        self.assertEqual(cadence.parse_arguments(["--start-epoch", str(BASE), "--manager-proof"]), (BASE, True))
        self.assertEqual(cadence.parse_arguments(["--manager-proof", "--start-epoch", str(BASE)]), (BASE, True))
        self.assertEqual(cadence.parse_arguments(["--preview"]), (None, False))
        with self.assertRaises(cadence.CadenceError):
            cadence.parse_arguments(["--preview", "--manager-proof"])


class LiveGuardTest(unittest.TestCase):
    def test_regular_private_bounded_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.json"
            path.write_text('{"version":1}', encoding="utf-8")
            path.chmod(0o600)
            self.assertEqual(cadence.load_comparison(path, owner=os.getuid()), {"version": 1})
            path.chmod(0o644)
            with self.assertRaises(cadence.CadenceError):
                cadence.load_comparison(path, owner=os.getuid())
            path.chmod(0o600)
            with path.open("wb") as stream:
                stream.truncate(cadence.MAX_BYTES + 1)
            with self.assertRaises(cadence.CadenceError):
                cadence.load_comparison(path, owner=os.getuid())
            link = path.with_name("redirect")
            link.symlink_to(path)
            with self.assertRaises(cadence.CadenceError):
                cadence.load_comparison(link, owner=os.getuid())
            fifo = path.with_name("fifo")
            os.mkfifo(fifo, 0o600)
            with self.assertRaises(cadence.CadenceError):
                cadence.load_comparison(fifo, owner=os.getuid())

    def test_effective_timer_and_clock(self):
        timer = (
            "ActiveState=active\n"
            "TimersCalendar={ OnCalendar=*-*-* *:04/5:00 Asia/Shanghai ; next_elapse=Fri sample }\n"
            "AccuracyUSec=10s\nRandomizedDelayUSec=0\n"
        )
        cadence.verify_environment("unit-ops-01", timer, "yes")
        variants = (
            ("other", timer, "yes"),
            ("infra-ops-01", timer, "yes"),
            ("unit-ops-01", timer, "no"),
            ("unit-ops-01", timer.replace("active", "inactive"), "yes"),
            ("unit-ops-01", timer.replace("Asia/Shanghai", "UTC"), "yes"),
            ("unit-ops-01", timer.replace(":04/5", ":03/5"), "yes"),
            ("unit-ops-01", timer + "TimersMonotonic={ x }\n", "yes"),
            ("unit-ops-01", timer.replace("AccuracyUSec=10s", "AccuracyUSec=1min"), "yes"),
            ("unit-ops-01", timer.replace("RandomizedDelayUSec=0", "RandomizedDelayUSec=20s"), "yes"),
        )
        for hostname, timer_state, clock in variants:
            with self.subTest(hostname=hostname, timer_state=timer_state, clock=clock):
                with self.assertRaises(cadence.CadenceError):
                    cadence.verify_environment(hostname, timer_state, clock)


if __name__ == "__main__":
    unittest.main()

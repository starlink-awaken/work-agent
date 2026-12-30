"""Hermetic guarded Worker request identity and restart readback contracts.

Use actual handler methods with in-memory HTTP bodies; spawn is mocked, SQLite
is in a temp directory, no sockets/host commands or production state.
"""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


APP = Path(__file__).resolve().parents[1] / "services/lb-worker/app.py"


class WorkerIdentityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        key_file = root / "auth"
        key_file.write_text("fixture-only", encoding="utf-8")
        lease_file = root / "lease.json"
        lease_file.write_text('{"fixture-lease":"2099-01-01T00:00:00Z"}', encoding="utf-8")
        spec = importlib.util.spec_from_file_location("fixture_worker", APP)
        self.worker = importlib.util.module_from_spec(spec)
        with patch.dict("os.environ", {
            "LB_STATE_DB": str(root / "attempts.sqlite"),
            "LB_AUTH_KEY_FILE": str(key_file),
            "LB_IDENTITY_FILE": "",
            "LB_PLACEMENT_SECRET_FILE": "",
            "LB_EPOCH_FILE": "",
            "LB_LEASE_FILE": str(lease_file),
            "LB_GUARD_AUTH": "1",
            "LB_GUARD_LEASE": "1",
            "LB_GUARD_DOMAIN": "1",
            "LB_GUARD_TARGET_HOST": "1",
            "LB_REQUIRE_TARGET_HOST": "1",
            "LB_ALLOWED_DOMAINS": "fixture",
            "LB_GUARD_PERSIST": "1",
        }, clear=True):
            spec.loader.exec_module(self.worker)
        self.worker.HOSTNAME = "fixture-host"
        self.worker.CURRENT_EPOCH_ENV = 7
        spawn = patch.object(self.worker, "_spawn")
        self.spawn = spawn.start()
        self.addCleanup(spawn.stop)
        self.payload = {
            "cmd": "python3", "args": ["-c", "fixture-only"], "timeout": 30,
            "data_class": "public", "domain": "fixture",
            "epoch": 7, "lease_id": "fixture-lease",
            "lease_expires_at": "2099-01-01T00:00:00Z",
            "target_host": "fixture-host", "idempotency_key": "fixture-task",
        }

    def call(self, method, path="/jobs", payload=None, *, auth=True, key_id="fixture"):
        raw = json.dumps(payload) if payload is not None else ""
        handler = self.worker.LBTaskHandler.__new__(self.worker.LBTaskHandler)
        handler.path = path
        handler.rfile = io.BytesIO(raw.encode("utf-8"))
        handler.headers = {"Content-Length": str(len(raw.encode("utf-8")))}
        if auth:
            message = raw if method == "POST" else path
            handler.headers.update({
                "X-LB-Auth-Key": key_id,
                "X-LB-Signature": self.worker._hmac_hex("fixture-only", key_id + ":" + message),
            })
        answers = []
        handler._send_json = lambda status, body: answers.append((status, dict(body)))
        getattr(handler, "do_" + method)()
        self.assertEqual(len(answers), 1)
        return answers[0]

    def submit(self, **changes):
        payload = dict(self.payload, **changes)
        code, reply = self.call("POST", payload=payload)
        return code, reply

    def initial(self):
        code, result = self.submit()
        self.assertEqual(code, 202)
        self.assertEqual(len(result["request_sha256"]), 64)
        self.assertNotIn("request_caller_id", result)
        self.spawn.assert_called_once_with(result["job_id"])
        return result

    def restart(self):
        self.worker.JOBS.clear()
        self.worker.RUNNING.clear()
        self.worker.QUEUE.clear()

    def test_canonical_same_request_deduplicates_without_rescheduling(self):
        initial = self.initial()
        code, repeat = self.call("POST", payload=dict(reversed(list(self.payload.items()))))
        self.assertEqual((code, repeat["job_id"]), (200, initial["job_id"]))
        self.assertTrue(repeat["deduplicated"])
        self.assertEqual(repeat["request_sha256"], initial["request_sha256"])
        self.spawn.assert_called_once()

    def test_changed_payload_or_caller_conflicts(self):
        first = self.initial()
        for changed in ({"args": ["-c", "different"]}, {"timeout": 31}, {"data_class": "internal"}):
            code, reply = self.submit(**changed)
            self.assertEqual((code, reply["error"], reply["job_id"]),
                             (409, "idempotency_conflict", first["job_id"]))
        code, reply = self.call("POST", payload=self.payload, key_id="other-fixture")
        self.assertEqual((code, reply["error"]), (409, "idempotency_conflict"))
        self.assertNotIn("job_id", reply)
        self.spawn.assert_called_once()

    def test_pending_restart_readback_is_unknown_not_another_attempt(self):
        first = self.initial()
        path = "/jobs/" + first["job_id"]
        self.assertEqual(self.call("GET", path, auth=False)[0], 401)
        self.assertEqual(self.call("GET", path, key_id="other-fixture")[0], 404)
        code, live = self.call("GET", path)
        self.assertEqual((code, live["job_id"], live["status"]),
                         (200, first["job_id"], "pending"))
        self.assertNotIn("request_caller_id", self.call("GET", path)[1])
        self.restart()
        code, reply = self.submit()
        self.assertEqual((code, reply["status"], reply["exit_code"]),
                         (200, "outcome_unknown", None))
        self.assertEqual(reply["job_id"], first["job_id"])
        self.assertEqual(self.call("GET", path, auth=False)[0], 401)
        self.assertEqual(self.call("GET", path, key_id="other-fixture")[0], 404)
        code, reply = self.call("GET", path)
        self.assertEqual((code, reply["status"], reply["job_id"]),
                         (200, "outcome_unknown", first["job_id"]))
        self.assertEqual(self.submit(args=["-c", "different"])[0], 409)
        self.spawn.assert_called_once()

    def test_terminal_readback_after_restart(self):
        first = self.initial()
        job_id = first["job_id"]
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture result", "")) as run, \
             patch.object(self.worker, "_cgroup_snapshot", return_value={}):
            self.worker.execute_job_async(job_id)
            run.assert_called_once()
        self.restart()
        code, reply = self.submit()
        self.assertEqual((code, reply["status"], reply["exit_code"], reply["stdout"]),
                         (200, "succeeded", 0, "fixture result"))
        self.assertEqual(reply["output_sha256"], self.worker._sha256_hex("fixture result"))
        self.assertEqual(self.call("GET", "/jobs/" + job_id)[1]["job_id"], job_id)
        self.assertEqual(self.call("GET", "/jobs/unknown-fixture")[0], 404)
        self.spawn.assert_called_once()

    def test_damaged_terminal_snapshot_does_not_report_success(self):
        first = self.initial()
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture result", "")), \
             patch.object(self.worker, "_cgroup_snapshot", return_value={}):
            self.worker.execute_job_async(first["job_id"])
        self.restart()
        row = self.worker._state_get_idem("fixture-task")
        snapshot = json.loads(row["snapshot"])
        snapshot["stdout"] = "different"
        self.worker._state_put_idem("fixture-task", job_id=first["job_id"],
                                   state="succeeded", snapshot=json.dumps(snapshot))
        self.assertEqual(self.submit()[1]["status"], "outcome_unknown")
        self.assertEqual(self.call("GET", "/jobs/" + first["job_id"])[1]["status"],
                         "outcome_unknown")
        self.spawn.assert_called_once()

    def test_existing_reservation_cannot_be_replaced_by_new_attempt(self):
        first = self.initial()
        with self.assertRaises(self.worker.sqlite3.IntegrityError):
            self.worker._state_put_idem("fixture-task", job_id="another", state="pending")
        self.assertEqual(self.worker._state_get_idem("fixture-task")["job_id"], first["job_id"])
        self.spawn.assert_called_once()

    def test_legacy_unverified_key_never_reexecutes(self):
        self.worker._state_put_idem(
            "fixture-task", job_id="legacy-job", state="pending", snapshot="{}")
        code, reply = self.submit()
        self.assertEqual((code, reply["reason"]), (409, "identity_unverified"))
        self.assertNotIn("job_id", reply)
        self.assertEqual(self.call("GET", "/jobs/legacy-job")[0], 404)
        self.spawn.assert_not_called()

    def test_guards_precede_dedup_and_missing_key_is_rejected(self):
        self.initial()
        self.assertEqual(self.call("POST", payload=self.payload, auth=False)[0], 401)
        self.assertEqual(self.submit(epoch=6)[1]["error"], "stale_lease")
        self.assertEqual(self.submit(domain="foreign")[1]["error"], "domain_not_allowed")
        self.assertEqual(self.submit(target_host="wrong")[1]["error"], "wrong_host")
        self.assertEqual(self.submit(idempotency_key="")[0], 400)
        self.spawn.assert_called_once()

    def test_revoked_attempt_not_overwritten_by_completion(self):
        first = self.initial()
        self.worker._state_revoke("fixture-task")
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture result", "")), \
             patch.object(self.worker, "_cgroup_snapshot", return_value={}):
            self.worker.execute_job_async(first["job_id"])
        self.assertEqual(self.worker.JOBS[first["job_id"]]["status"], "succeeded")
        self.assertEqual(self.call("GET", "/jobs/" + first["job_id"])[1]["status"], "revoked")
        self.restart()
        self.assertEqual(self.submit()[1]["error"], "revoked")
        self.assertEqual(self.call("GET", "/jobs/" + first["job_id"])[1]["status"], "revoked")
        code, reply = self.call("POST", payload=self.payload, key_id="other-fixture")
        self.assertEqual((code, reply["error"]), (409, "idempotency_conflict"))
        self.assertNotIn("job_id", reply)

    def test_live_terminal_without_durable_completion_is_unknown(self):
        first = self.initial()
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture result", "")), \
             patch.object(self.worker, "_cgroup_snapshot", return_value={}), \
             patch.object(self.worker, "_state_put_idem",
                          side_effect=self.worker.sqlite3.OperationalError("fixture store failure")):
            self.worker.execute_job_async(first["job_id"])
        self.assertEqual(self.worker.JOBS[first["job_id"]]["status"], "succeeded")
        code, reply = self.call("GET", "/jobs/" + first["job_id"])
        self.assertEqual((code, reply["status"], reply["exit_code"]),
                         (200, "outcome_unknown", None))
        self.assertEqual(self.submit()[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()

    def test_live_memory_cannot_bypass_missing_or_unavailable_store(self):
        first = self.initial()
        path = "/jobs/" + first["job_id"]
        self.worker.JOBS[first["job_id"]]["status"] = "succeeded"
        with patch.object(self.worker, "_state_get_idem", return_value=None):
            code, reply = self.call("GET", path)
            self.assertEqual((code, reply["reason"]), (404, "durable_attempt_not_found"))
        with patch.object(self.worker, "_state_get_idem",
                          side_effect=self.worker.sqlite3.OperationalError("fixture store failure")):
            code, reply = self.call("GET", path)
            self.assertEqual((code, reply["error"]), (503, "state_store_unavailable"))
        self.spawn.assert_called_once()

    def test_reservation_conflict_never_spawns_second_job(self):
        first = self.initial()
        with patch.object(self.worker, "_state_get_idem", return_value=None):
            code, reply = self.submit()
        self.assertEqual((code, reply["reason"]), (409, "reservation_exists_reconcile"))
        self.assertNotIn("job_id", reply)
        self.assertEqual(self.worker._state_get_idem("fixture-task")["job_id"], first["job_id"])
        self.spawn.assert_called_once()

    def test_default_unguarded_no_persistence_preserves_legacy_submission(self):
        self.worker.GUARD_PERSIST = False
        code, reply = self.submit(idempotency_key=None)
        self.assertEqual(code, 202)
        self.assertNotIn("request_sha256", reply)
        self.assertIsNone(self.worker._state_get_idem("fixture-task"))


if __name__ == "__main__":
    unittest.main()

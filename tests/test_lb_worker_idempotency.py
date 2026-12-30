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

    def call(self, method, path="/jobs", payload=None, *, auth=True, key_id="fixture", signature_message=None,
             signature_override=None):
        raw = json.dumps(payload) if payload is not None else ""
        handler = self.worker.LBTaskHandler.__new__(self.worker.LBTaskHandler)
        handler.path = path
        handler.rfile = io.BytesIO(raw.encode("utf-8"))
        handler.headers = {"Content-Length": str(len(raw.encode("utf-8")))}
        if auth:
            if signature_message is not None:
                message = signature_message
            elif method == "DELETE" or (method == "POST" and path.endswith("/revoke")):
                message = f"control:{method}:{path}"
            else:
                message = raw if method == "POST" else path
            handler.headers.update({
                "X-LB-Auth-Key": key_id,
                "X-LB-Signature": (signature_override if signature_override is not None
                                   else self.worker._hmac_hex("fixture-only", key_id + ":" + message)),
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


    def _control_routes(self, job_id):
        self.worker.GUARD_CANCEL = True
        return [("POST", f"/jobs/{job_id}/revoke"), ("DELETE", f"/jobs/{job_id}")]

    def _guarded_state(self, job_id):
        return (
            dict(self.worker._state_get_idem(job_id, by_job_id=True) or {}),
            json.dumps(self.worker.JOBS.get(job_id), sort_keys=True),
            set(self.worker.RUNNING), list(self.worker.QUEUE), set(self.worker.CANCELLED),
            json.dumps(self.worker.METRICS, sort_keys=True),
        )

    def test_control_denials_are_method_bound_and_side_effect_free(self):
        first = self.initial()
        job_id = first["job_id"]
        before = self._guarded_state(job_id)
        with patch.object(self.worker, "_release_slot", wraps=self.worker._release_slot) as release, \
                patch.object(self.worker, "_state_revoke", wraps=self.worker._state_revoke) as revoke:
            for method, path in self._control_routes(job_id):
                for auth, key, msg, expected in (
                    (False, "fixture", None, 401),
                    (True, "other-fixture", None, 404),
                    (True, "fixture", path, 401),
                    (True, "fixture", "", 401),
                    (True, "fixture", f"control:GET:{path}", 401),
                ):
                    with self.subTest(method=method, auth=auth, key=key, message=msg):
                        code, reply = self.call(method, path, auth=auth, key_id=key,
                                                signature_message=msg)
                        self.assertEqual(code, expected)
                        self.assertNotIn("job_id", reply)
                        self.assertEqual(self._guarded_state(job_id), before)
            release.assert_not_called()
            revoke.assert_not_called()
        self.spawn.assert_called_once()

    def test_malformed_signatures_fail_closed(self):
        first = self.initial()
        job_id = first["job_id"]
        before = self._guarded_state(job_id)
        for method, path in self._control_routes(job_id):
            for invalid in ("", "a" * 63, "é" * 64, "z" * 64):
                with self.subTest(method=method, length=len(invalid)):
                    code, reply = self.call(method, path, signature_override=invalid)
                    self.assertEqual(code, 401)
                    self.assertNotIn("job_id", reply)
                    self.assertEqual(self._guarded_state(job_id), before)

    def test_duplicate_or_conflicting_durable_reservation_fails_closed(self):
        first = self.initial()
        job_id = first["job_id"]
        row = self.worker._state_get_idem(job_id, by_job_id=True)
        before = self._guarded_state(job_id)
        for method, path in self._control_routes(job_id):
            with patch.object(self.worker, "_state_get_idem", return_value=dict(row, key="different-key")):
                code, reply = self.call(method, path)
            self.assertEqual(code, 404)
            self.assertNotIn("job_id", reply)
            self.assertEqual(self._guarded_state(job_id), before)
        # Actual disposable SQLite permits legacy duplicates by job_id; an
        # ambiguous reservation is not authority to mutate either row.
        self.worker._state_put_idem("fixture-other", job_id=job_id, state="pending", snapshot=row["snapshot"])
        for method, path in self._control_routes(job_id):
            code, reply = self.call(method, path)
            self.assertEqual(code, 503)
            self.assertNotIn("job_id", reply)
        self.assertFalse(self.worker._state_get_idem("fixture-task")["revoked"])
        self.assertFalse(self.worker._state_get_idem("fixture-other")["revoked"])
        self.assertEqual(self.worker.JOBS[job_id]["status"], "pending")
        self.spawn.assert_called_once()

    def test_controls_do_not_signal_a_process_on_denial(self):
        first = self.initial()
        job_id = first["job_id"]
        self.worker.GUARD_CANCEL = True
        with patch.dict(self.worker.PROCS, {job_id: unittest.mock.Mock()}):
            proc = self.worker.PROCS[job_id]
            before = self._guarded_state(job_id)
            code, reply = self.call("DELETE", f"/jobs/{job_id}", key_id="other-fixture")
            self.assertEqual(code, 404)
            self.assertNotIn("job_id", reply)
            proc.terminate.assert_not_called()
            proc.kill.assert_not_called()
            self.assertEqual(self._guarded_state(job_id), before)

    def test_durable_control_identity_unavailable_never_falls_back(self):
        first = self.initial()
        job_id = first["job_id"]
        before = self._guarded_state(job_id)
        for method, path in self._control_routes(job_id):
            for defect, expected in ((None, 404), (OSError("fixture storage unavailable"), 503)):
                with self.subTest(method=method, defect=type(defect).__name__):
                    if defect is None:
                        context = patch.object(self.worker, "_state_get_idem", return_value=None)
                    else:
                        context = patch.object(self.worker, "_state_get_idem", side_effect=defect)
                    with context:
                        code, reply = self.call(method, path)
                    self.assertEqual(code, expected)
                    self.assertNotIn("job_id", reply)
                    self.assertEqual(self._guarded_state(job_id), before)
        self.spawn.assert_called_once()

    def test_legacy_or_mismatched_durable_control_binding_denied(self):
        first = self.initial()
        job_id = first["job_id"]
        row = self.worker._state_get_idem(job_id, by_job_id=True)
        for field in ("request_caller_id", "request_sha256", "idempotency_key", "job_id"):
            snapshot = json.loads(row["snapshot"])
            snapshot.pop(field)
            altered = dict(row, snapshot=json.dumps(snapshot))
            for method, path in self._control_routes(job_id):
                with self.subTest(field=field, method=method):
                    with patch.object(self.worker, "_state_get_idem", return_value=altered):
                        code, reply = self.call(method, path)
                    self.assertEqual(code, 404)
                    self.assertNotIn("job_id", reply)
        self.assertEqual(self.worker._state_get_idem(job_id, by_job_id=True), row)
        self.assertEqual(self.worker.JOBS[job_id]["status"], "pending")
        self.spawn.assert_called_once()

    def test_durable_control_refuses_conflicting_live_attempt(self):
        first = self.initial()
        job_id = first["job_id"]
        self.worker.JOBS[job_id]["request_sha256"] = "a" * 64
        before = self._guarded_state(job_id)
        for method, path in self._control_routes(job_id):
            with self.subTest(method=method):
                code, reply = self.call(method, path)
                self.assertEqual(code, 404)
                self.assertNotIn("job_id", reply)
                self.assertEqual(self._guarded_state(job_id), before)

    def test_own_signed_revoke_preserves_existing_durable_semantics(self):
        first = self.initial()
        job_id = first["job_id"]
        code, reply = self.call("POST", f"/jobs/{job_id}/revoke")
        self.assertEqual((code, reply["job_id"], reply["status"]), (200, job_id, "revoked"))
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "revoked")
        self.assertEqual(self.submit()[1]["error"], "revoked")
        self.spawn.assert_called_once()

    def test_own_signed_conclusively_unstarted_cancel_is_verified_and_fenced(self):
        first = self.initial()
        self.worker.GUARD_CANCEL = True
        job_id = first["job_id"]
        code, reply = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual((code, reply["job_id"], reply["status"]), (200, job_id, "cancelled"))
        self.assertEqual(reply["cancel_evidence"], "never_started")
        self.assertTrue(reply["idempotency_persisted"])
        self.assertIn(job_id, self.worker.CANCELLED)
        self.assertNotIn(job_id, self.worker.RUNNING)
        with patch.object(self.worker, "_run_bounded") as runner:
            self.worker.execute_job_async(job_id)  # delayed thread entry
            runner.assert_not_called()
        readback = self.call("GET", f"/jobs/{job_id}")[1]
        self.assertEqual(readback["status"], "cancelled")
        self.assertEqual(readback["cancel_evidence"], "never_started")
        self.assertIsNone(readback["direct_process_exit_code"])
        self.restart()
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["cancel_evidence"], "never_started")
        self.assertEqual(self.submit()[1]["status"], "cancelled")
        self.spawn.assert_called_once()

    def test_nonpersistent_authenticated_cancel_uses_private_caller(self):
        self.worker.GUARD_PERSIST = False
        self.worker.GUARD_CANCEL = True
        code, reply = self.submit()
        self.assertEqual(code, 202)
        job_id = reply["job_id"]
        self.assertNotIn("request_caller_id", reply)
        self.assertNotIn("request_caller_id", self.submit()[1])
        self.assertNotIn("request_caller_id", self.call("GET", f"/jobs/{job_id}")[1])
        before = self._guarded_state(job_id)
        self.assertEqual(self.call("DELETE", f"/jobs/{job_id}", auth=False)[0], 401)
        self.assertEqual(self.call("DELETE", f"/jobs/{job_id}", key_id="other-fixture")[0], 404)
        self.assertEqual(self._guarded_state(job_id), before)
        self.assertEqual(self.call("DELETE", f"/jobs/{job_id}")[0], 200)
        self.spawn.assert_called_once()

    def test_disabled_mutable_controls_remain_unsupported(self):
        self.worker.GUARD_PERSIST = False
        self.worker.GUARD_CANCEL = False
        self.assertEqual(self.call("POST", "/jobs/fixture/revoke", auth=False)[0], 501)
        self.assertEqual(self.call("DELETE", "/jobs/fixture", auth=False)[0], 501)
        self.spawn.assert_not_called()


    def test_cancel_claimed_before_handle_retains_slot_until_worker_observes_exit(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        process = unittest.mock.Mock()
        requests = []

        def runner(*args, on_start=None, **kwargs):
            # This controlled boundary has executor ownership but no handle.
            status, response = self.call("DELETE", f"/jobs/{job_id}")
            requests.append(response)
            self.assertEqual((status, response["status"]), (202, "cancel_requested"))
            self.assertIn(job_id, self.worker.RUNNING)
            self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "cancel_requested")
            on_start(process)
            self.assertIn(job_id, self.worker.RUNNING)
            # A completed bounded runner observes direct process exit.
            return subprocess.CompletedProcess([], -15, "fixture", "")

        with patch.object(self.worker, "_run_bounded", side_effect=runner) as mock_run, \
                patch.object(self.worker, "_request_process_stop") as signal:
            self.worker.execute_job_async(job_id)
            mock_run.assert_called_once()
            # An early request has no handle; registration must carry it forward.
            self.assertEqual([c.args[0] for c in signal.call_args_list], [None, process])
        self.assertEqual(len(requests), 1)
        self.assertNotIn(job_id, self.worker.RUNNING)
        result = self.call("GET", f"/jobs/{job_id}")[1]
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["cancel_evidence"], "direct_process_exit_observed")
        self.assertEqual(result["direct_process_exit_code"], -15)
        self.restart()
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "cancelled")
        self.spawn.assert_called_once()

    def test_unconfirmed_process_exit_retains_capacity_and_unknown_readback(self):
        self.worker.GUARD_CANCEL = True
        self.worker.GUARD_CONCURRENCY = True
        first = self.initial()
        job_id = first["job_id"]
        process = unittest.mock.Mock()
        process.poll.return_value = None

        def runner(*args, on_start=None, **kwargs):
            on_start(process)
            with patch.object(self.worker.time, "monotonic", side_effect=[0, 3]):
                code, response = self.call("DELETE", f"/jobs/{job_id}")
            self.assertEqual((code, response["status"]), (202, "cancel_requested"))
            self.assertIn(job_id, self.worker.RUNNING)
            process.terminate.assert_called_once()
            process.kill.assert_called_once()
            raise subprocess.TimeoutExpired([], 1)

        with patch.object(self.worker, "_run_bounded", side_effect=runner):
            self.worker.execute_job_async(job_id)
        self.assertIn(job_id, self.worker.RUNNING)
        self.assertIs(self.worker.PROCS[job_id], process)
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        code, reply = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual((code, reply["status"]), (409, "outcome_unknown"))
        next_code, next_reply = self.submit(idempotency_key="fixture-next")
        self.assertEqual((next_code, next_reply["status"]), (202, "queued"))
        self.assertIn(next_reply["job_id"], self.worker.QUEUE)
        self.assertIn(job_id, self.worker.RUNNING)
        self.spawn.assert_called_once()

    def test_cancelled_queued_job_never_launches_or_releases_running_slot(self):
        self.worker.GUARD_CANCEL = True
        self.worker.GUARD_CONCURRENCY = True
        first = self.initial()
        code, queued = self.submit(idempotency_key="fixture-queued")
        self.assertEqual((code, queued["status"]), (202, "queued"))
        pending = queued["job_id"]
        running = first["job_id"]
        code, receipt = self.call("DELETE", f"/jobs/{pending}")
        self.assertEqual((code, receipt["cancel_evidence"]), (200, "never_started"))
        self.assertIn(running, self.worker.RUNNING)
        self.assertNotIn(pending, self.worker.RUNNING)
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture", "")) as mock_run, \
                patch.object(self.worker, "_cgroup_snapshot", return_value={}):
            self.worker.execute_job_async(running)
            self.worker.execute_job_async(pending)
            self.assertEqual(mock_run.call_count, 1)
        self.assertNotIn(pending, self.worker.QUEUE)
        self.assertEqual(self.call("GET", f"/jobs/{pending}")[1]["cancel_evidence"], "never_started")
        self.assertEqual(self.call("GET", f"/jobs/{running}")[1]["status"], "succeeded")
        self.spawn.assert_called_once()

    def test_cancel_persist_failure_never_unfences_a_late_executor(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        with patch.object(self.worker, "_state_put_idem", side_effect=OSError("fixture durable failure")):
            code, response = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual((code, response["status"]), (503, "outcome_unknown"))
        with patch.object(self.worker, "_run_bounded") as run:
            self.worker.execute_job_async(job_id)
            run.assert_not_called()
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.assertEqual(self.call("DELETE", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.assertEqual(self.submit()[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()

    def test_cancel_owned_without_registered_handle_retains_capacity_if_runner_fails(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]

        def runner(*args, **kwargs):
            code, receipt = self.call("DELETE", f"/jobs/{job_id}")
            self.assertEqual((code, receipt["status"]), (202, "cancel_requested"))
            self.assertIn(job_id, self.worker.RUNNING)
            raise OSError("fixture unverified launch")

        with patch.object(self.worker, "_run_bounded", side_effect=runner):
            self.worker.execute_job_async(job_id)
        self.assertIn(job_id, self.worker.RUNNING)
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()

    def test_cancel_terminal_write_refuses_changed_durable_reservation(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        put = self.worker._state_put_idem
        prior = self.worker._state_get_idem("fixture-task")
        changed = json.loads(prior["snapshot"])
        changed["request_sha256"] = "e" * 64

        def concurrent_update(key, **fields):
            put(key, job_id=job_id, state="running", snapshot=json.dumps(changed))
            return put(key, **fields)

        with patch.object(self.worker, "_state_put_idem", side_effect=concurrent_update):
            code, receipt = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual((code, receipt["status"]), (503, "outcome_unknown"))
        row = self.worker._state_get_idem("fixture-task")
        self.assertEqual(row["state"], "running")
        self.assertEqual(json.loads(row["snapshot"])["request_sha256"], "e" * 64)
        with patch.object(self.worker, "_run_bounded") as run:
            self.worker.execute_job_async(job_id)
            run.assert_not_called()
        self.spawn.assert_called_once()

    def test_guarded_timeout_without_exit_observation_retains_slot(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        process = unittest.mock.Mock()
        process.poll.return_value = None

        def runner(*args, on_start=None, **kwargs):
            on_start(process)
            raise subprocess.TimeoutExpired([], 1)

        with patch.object(self.worker, "_run_bounded", side_effect=runner):
            self.worker.execute_job_async(job_id)
        self.assertIn(job_id, self.worker.RUNNING)
        self.assertIs(self.worker.PROCS[job_id], process)
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()

    def test_guarded_timeout_with_direct_exit_and_feature_off_preserve_failure(self):
        for guarded in (True, False):
            with self.subTest(guarded=guarded):
                self.worker.GUARD_CANCEL = guarded
                code, first = self.submit(idempotency_key=f"fixture-timeout-{guarded}")
                self.assertEqual(code, 202)
                job_id = first["job_id"]
                process = unittest.mock.Mock()
                process.poll.return_value = -9

                def runner(*args, on_start=None, **kwargs):
                    if on_start:
                        on_start(process)
                    raise subprocess.TimeoutExpired([], 1)

                with patch.object(self.worker, "_run_bounded", side_effect=runner),                         patch.object(self.worker, "_cgroup_snapshot", return_value={}):
                    self.worker.execute_job_async(job_id)
                self.assertNotIn(job_id, self.worker.RUNNING)
                self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "failed")

    def test_cancel_after_durable_success_does_not_reclassify_it(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        with patch.object(self.worker, "_run_bounded",
                          return_value=subprocess.CompletedProcess([], 0, "fixture", "")), \
                patch.object(self.worker, "_cgroup_snapshot", return_value={}):
            self.worker.execute_job_async(job_id)
        code, receipt = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual((code, receipt["status"]), (200, "succeeded"))
        self.assertNotIn(job_id, self.worker.CANCELLED)
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "succeeded")

    def test_cancel_evidence_digest_rejects_corrupted_terminal_classification(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        code, receipt = self.call("DELETE", f"/jobs/{job_id}")
        self.assertEqual(code, 200)
        self.assertEqual(len(receipt["cancel_evidence_sha256"]), 64)
        row = self.worker._state_get_idem("fixture-task")
        snapshot = json.loads(row["snapshot"])
        # A structurally plausible alternative classification is not the
        # cancellation evidence originally bound to this reservation.
        snapshot.update(cancel_evidence="direct_process_exit_observed",
                        execution_claimed=True, direct_process_exit_code=-15)
        self.worker._state_put_idem("fixture-task", job_id=job_id, state="cancelled",
                                    snapshot=json.dumps(snapshot))
        self.restart()
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()

    def test_legacy_cancelled_snapshot_without_exit_evidence_is_unknown(self):
        self.worker.GUARD_CANCEL = True
        first = self.initial()
        job_id = first["job_id"]
        self.assertEqual(self.call("DELETE", f"/jobs/{job_id}")[0], 200)
        row = self.worker._state_get_idem("fixture-task")
        snapshot = json.loads(row["snapshot"])
        snapshot.pop("cancel_evidence")
        self.worker._state_put_idem("fixture-task", job_id=job_id, state="cancelled",
                                    snapshot=json.dumps(snapshot))
        self.restart()
        self.assertEqual(self.call("GET", f"/jobs/{job_id}")[1]["status"], "outcome_unknown")
        self.assertEqual(self.submit()[1]["status"], "outcome_unknown")
        self.spawn.assert_called_once()


if __name__ == "__main__":
    unittest.main()

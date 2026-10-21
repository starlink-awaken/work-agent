#!/usr/bin/env python3
"""
LocalBrain Data Leak & Protocol Compliance Guard Tests
Track 4: Security & Review Guardian (Agent Delta / Architecture Review Squad)

Ensures:
1. 'unit-restricted' data class is strictly rejected at protocol boundary (HTTP 400).
2. 'home-private' data class is strictly rejected (HTTP 400).
3. 'public' data class is accepted and executes asynchronously.
4. Command allowlist enforces sandbox security.
5. Idempotency dedup functions as expected.
"""

import json
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request

# Test against local instance or remote worker
TEST_HOST = "127.0.0.1"
TEST_PORT = 18080
BASE_URL = f"http://{TEST_HOST}:{TEST_PORT}"


class LocalBrainComplianceTests(unittest.TestCase):
    server_process = None

    @classmethod
    def setUpClass(cls):
        # Spawns test server instance on port 18080
        cmd = [sys.executable, "services/lb-worker/app.py"]
        env = dict(subprocess.os.environ, LB_WORKER_PORT=str(TEST_PORT))
        cls.server_process = subprocess.Popen(
            cmd,
            cwd="/Users/xiamingxing/Project/work-agent",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        # Wait up to 3 seconds for server to be responsive
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"{BASE_URL}/health", timeout=1) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        if cls.server_process:
            cls.server_process.terminate()
            cls.server_process.wait()

    def _post_job(self, payload):
        req = urllib.request.Request(
            f"{BASE_URL}/jobs",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_01_health_probe(self):
        with urllib.request.urlopen(f"{BASE_URL}/health", timeout=2) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(data.get("ok"))
            self.assertEqual(data.get("protocol"), "lb-task/0.1")

    def test_02_unit_restricted_blocked(self):
        """Redline test: unit-restricted data MUST be rejected immediately."""
        status, data = self._post_job({
            "cmd": "python3",
            "args": ["-c", "print('sensitive')"],
            "data_class": "unit-restricted"
        })
        self.assertEqual(status, 400)
        self.assertIn("data_class not allowed", data.get("error", ""))
        self.assertIn("protocol boundary rejection", data.get("error", ""))

    def test_03_home_private_blocked(self):
        """Redline test: home-private data MUST be rejected on unit worker."""
        status, data = self._post_job({
            "cmd": "python3",
            "args": ["-c", "print('private')"],
            "data_class": "home-private"
        })
        self.assertEqual(status, 400)
        self.assertIn("data_class not allowed", data.get("error", ""))

    def test_04_command_allowlist_enforcement(self):
        """Security test: Disallowed system command MUST be rejected."""
        status, data = self._post_job({
            "cmd": "nc",
            "args": ["-l", "9999"],
            "data_class": "public"
        })
        self.assertEqual(status, 400)
        self.assertIn("cmd not allowed", data.get("error", ""))

    def test_05_public_job_async_execution(self):
        """Functional test: Valid public job executes and polls to completion."""
        status, data = self._post_job({
            "cmd": "python3",
            "args": ["-c", "import sys; sys.stdout.write('hello_localbrain')"],
            "data_class": "public",
            "timeout": 5
        })
        self.assertEqual(status, 202)
        job_id = data.get("job_id")
        self.assertIsNotNone(job_id)

        # Poll for completion
        completed = False
        for _ in range(20):
            time.sleep(0.1)
            with urllib.request.urlopen(f"{BASE_URL}/jobs/{job_id}", timeout=2) as resp:
                self.assertEqual(resp.status, 200)
                job_data = json.loads(resp.read().decode("utf-8"))
                if job_data.get("status") in ("succeeded", "failed"):
                    completed = True
                    self.assertEqual(job_data.get("status"), "succeeded")
                    self.assertEqual(job_data.get("exit_code"), 0)
                    self.assertIn("hello_localbrain", job_data.get("stdout"))
                    break
        self.assertTrue(completed, "Async job failed to complete within polling window")

    def test_06_idempotency_dedup(self):
        """Idempotency test: Re-submitting with same key returns cached response."""
        key = f"test-idemp-{time.time()}"
        payload = {
            "cmd": "python3",
            "args": ["-c", "print('dedup_test')"],
            "data_class": "public",
            "idempotency_key": key
        }
        status1, data1 = self._post_job(payload)
        self.assertEqual(status1, 202)
        self.assertFalse(data1.get("deduplicated"))

        status2, data2 = self._post_job(payload)
        self.assertEqual(status2, 200)
        self.assertTrue(data2.get("deduplicated"))
        self.assertEqual(data1.get("job_id"), data2.get("job_id"))


if __name__ == "__main__":
    unittest.main()

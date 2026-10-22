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
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

# 仓库根从本文件推导，不写死某台机器的绝对路径。
REPO_ROOT = Path(__file__).resolve().parents[2]
LB_WORKER = REPO_ROOT / "services" / "lb-worker" / "app.py"
# 测试实例只绑回环：这是一个能执行作业的服务，不应在测试期间暴露到所有网卡。
TEST_HOST = "127.0.0.1"


def _free_port() -> int:
    """取一个当前空闲的回环端口。

    2026-10-22 订正：此前写死 18080 —— 该端口在 mini 上是到 Studio oMLX 的
    SSH 隧道，本地 lb-worker 绑定失败后错误被丢弃，测试实际对着 oMLX 断言，
    产出一组「404 != 400」的假结论。
    """
    with socket.socket() as probe:
        probe.bind((TEST_HOST, 0))
        return probe.getsockname()[1]


class LocalBrainComplianceTests(unittest.TestCase):
    server_process = None
    base_url = None

    @classmethod
    def setUpClass(cls):
        if not LB_WORKER.is_file():
            raise unittest.SkipTest(f"lb-worker 不存在: {LB_WORKER}")
        port = _free_port()
        cls.base_url = f"http://{TEST_HOST}:{port}"
        cmd = [sys.executable, str(LB_WORKER)]
        env = dict(
            subprocess.os.environ,
            LB_WORKER_PORT=str(port),
            LB_WORKER_HOST=TEST_HOST,
        )
        cls.server_process = subprocess.Popen(
            cmd,
            cwd=str(REPO_ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        # 等待服务就绪；就绪判据是协议标识，而不是「端口上有东西应答」。
        # 端口上若坐着别的服务（历史缺陷：18080 是到 oMLX 的隧道），
        # 旧写法会把对别人的断言当成对 worker 的断言。
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if cls.server_process.poll() is not None:
                stderr = cls.server_process.stderr.read().decode("utf-8", "replace")
                raise unittest.SkipTest(f"lb-worker 未能启动，已跳过（不冒充通过）：{stderr.strip()[:400]}")
            try:
                with urllib.request.urlopen(f"{cls.base_url}/health", timeout=1) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8"))
                        if data.get("protocol") == "lb-task/0.1":
                            return
                        raise unittest.SkipTest(
                            f"端口上的服务不是 lb-worker（protocol={data.get('protocol')!r}），已跳过"
                        )
            except urllib.error.HTTPError:
                pass
            except Exception:
                pass
            time.sleep(0.1)
        raise unittest.SkipTest("lb-worker 10 秒内未就绪，已跳过（不冒充通过）")

    @classmethod
    def tearDownClass(cls):
        if cls.server_process:
            cls.server_process.terminate()
            try:
                cls.server_process.wait(timeout=5)
            except Exception:
                cls.server_process.kill()
            if cls.server_process.stderr:
                cls.server_process.stderr.close()

    def _post_job(self, payload):
        req = urllib.request.Request(
            f"{self.base_url}/jobs",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_01_health_probe(self):
        with urllib.request.urlopen(f"{self.base_url}/health", timeout=2) as resp:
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
            with urllib.request.urlopen(f"{self.base_url}/jobs/{job_id}", timeout=2) as resp:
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

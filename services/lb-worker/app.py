#!/usr/bin/env python3
"""
LocalBrain Worker Daemon - Extended lb-task/0.1 Implementation
Track 2: Worker Fleet & Protocol Orchestrator (Agent Beta / Delivery Squad)

Implements:
- GET /health: Health probe
- GET /metrics: Metric counters
- POST /jobs: Asynchronous job submission with strict data_class guard
- GET /jobs/<id>: Async job polling with status, stdout, stderr
Zero third-party pip dependencies required (Python 3.8+ standard library).
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# Global state
HOSTNAME = socket.gethostname()
START_TIME = time.time()
JOBS = {}
JOBS_LOCK = threading.Lock()
METRICS = {
    "total": 0,
    "succeeded": 0,
    "failed": 0,
    "rejected": 0,
    "by_cmd": {}
}
METRICS_LOCK = threading.Lock()

# Security Allowlist for Commands
ALLOWED_COMMANDS = {
    "python3", "python", "bash", "sh", "node", "curl", "wget", "jq", "cat", "ls", "docker"
}

# Data classification policy
def _run_bounded(argv, timeout, capture_output=True, text=True):
    """跑一个子进程，**到点就杀，杀完不回收**，**超时照抛 `TimeoutExpired`**。

    ⚠⚠⚥⚠▣ **⚠ 这里原本是 `subprocess.run(..., timeout=)`** ——
      ⚠ **POSIX 上它在超时后调 `process.wait()`（无限等）**
      ⇒ ⇒ ⚠ **子进程卡在【不可中断】的 I/O 里时，父进程跟着一起挂死**
      ⇒ ⇒ ⚠ **⇒ 而这是一个【常驻服务】** ⇒ ⇒ **挂死 ⇒ ⇒ 整个服务不再接活**
      ⇒ ⇒ ✅ **⇒ 改成【轮询 + 到点就杀 + 杀完不回收】**

    ⚠ **⚠ 这是一份【第二实现】**（⚠ 仓里的 `scripts/_bounded_read.py` 是第一份）
      ⇒ ⇒ ⚠ **⚠ 为什么不能直接用它**：⚠ **本服务是独立部署的**
      （⚠ 自带 `worker.service` · ⚠ 零第三方依赖）⇒ ⇒ ⚠ **只能自带**
      ⇒ ⇒ ⚠ **两份实现不许分叉** ⇒ ⇒ ⚠ **判据必须【两个都钉住】**

    ⚠ **⚠ 超时必须照抛 `TimeoutExpired`**（⚠ 调用方靠它判「超时」）
      ⇒ ⇒ ⚠ **⇒ 与原版的唯一差别**：⚠ **原版超时后无限等，本版到点就杀**
    """
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    deadline = time.time() + timeout
    while True:
        try:
            _wait = max(0.0005, min(0.2, deadline - time.time()))
            out, err = proc.communicate(timeout=_wait)
            break
        except subprocess.TimeoutExpired:
            if time.time() >= deadline:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=0.5)
                except Exception:
                    pass
                # ⚠⚠⚥ **⚠ 照抛**（⚠ 调用方的 `except subprocess.TimeoutExpired` 靠它）
                raise subprocess.TimeoutExpired(argv, timeout)
    if text:
        out = out.decode('utf-8', 'replace') if out is not None else None
        err = err.decode('utf-8', 'replace') if err is not None else None
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


ALLOWED_DATA_CLASSES = {"public", "internal"}
FORBIDDEN_DATA_CLASSES = {"unit-restricted", "home-private"}

def execute_job_async(job_id, cmd, args, timeout):
    full_cmd = [cmd] + args
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    try:
        # ⚠⚠⚥ **⚠ 原本是 `subprocess.run(..., timeout=timeout)`**
        #   ⚠ **POSIX 陷阱**：⚠ 超时后 `process.wait()` ⇒ **无限等**
        #   ⇒ ⇒ ⚠ **⇒ 这是常驻服务 ⇒ ⇒ 挂死 ⇒ ⇒ 整个服务不再接活**
        #   ⇒ ⇒ ✅ **⇒ 改成有界执行**（⚠ 语义对齐：⚠ 超时照抛 `TimeoutExpired`）
        proc = _run_bounded(full_cmd, timeout, capture_output=True, text=True)
        exit_code = proc.returncode
        stdout = proc.stdout[:4000]
        stderr = proc.stderr[:2000]
        status = "succeeded" if exit_code == 0 else "failed"
    except subprocess.TimeoutExpired:
        exit_code = -1
        stdout = ""
        stderr = f"Job timed out after {timeout} seconds"
        status = "failed"
    except Exception as e:
        exit_code = -2
        stdout = ""
        stderr = f"Execution error: {str(e)}"
        status = "failed"

    with JOBS_LOCK:
        JOBS[job_id]["status"] = status
        JOBS[job_id]["exit_code"] = exit_code
        JOBS[job_id]["stdout"] = stdout
        JOBS[job_id]["stderr"] = stderr
        JOBS[job_id]["completed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    with METRICS_LOCK:
        if status == "succeeded":
            METRICS["succeeded"] += 1
        else:
            METRICS["failed"] += 1


class LBTaskHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/health":
            self._send_json(200, {
                "ok": True,
                "worker_id": HOSTNAME,
                "protocol": "lb-task/0.1",
                "uptime_seconds": int(time.time() - START_TIME)
            })
            return

        if path == "/metrics":
            with METRICS_LOCK:
                metrics_copy = dict(METRICS)
            self._send_json(200, {
                "worker_id": HOSTNAME,
                "metrics": metrics_copy
            })
            return

        if path.startswith("/jobs/"):
            job_id = path[len("/jobs/"):]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json(404, {"error": f"job not found: {job_id}"})
                return
            self._send_json(200, job)
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path != "/jobs":
            self._send_json(404, {"error": "not found"})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length <= 0 or content_length > 65536:
            self._send_json(400, {"error": "invalid content length"})
            return

        try:
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body)
        except Exception as e:
            self._send_json(400, {"error": f"invalid json: {str(e)}"})
            return

        cmd = data.get("cmd")
        args = data.get("args", [])
        timeout = min(int(data.get("timeout", 30)), 3600)  # max 1 hour for crawlers
        data_class = data.get("data_class")
        idempotency_key = data.get("idempotency_key")

        # 1. Validate data classification boundary
        if data_class in FORBIDDEN_DATA_CLASSES:
            with METRICS_LOCK:
                METRICS["rejected"] += 1
            self._send_json(400, {
                "error": f"data_class not allowed: {data_class} (protocol boundary rejection)",
                "data_class": data_class
            })
            return

        if data_class not in ALLOWED_DATA_CLASSES:
            with METRICS_LOCK:
                METRICS["rejected"] += 1
            self._send_json(400, {
                "error": f"unrecognized data_class: {data_class}",
                "allowed": list(ALLOWED_DATA_CLASSES)
            })
            return

        # 2. Validate command allowlist
        if not cmd or cmd not in ALLOWED_COMMANDS:
            with METRICS_LOCK:
                METRICS["rejected"] += 1
            self._send_json(400, {
                "error": f"cmd not allowed: {cmd}",
                "allowed": list(ALLOWED_COMMANDS)
            })
            return

        # 3. Idempotency Check
        if idempotency_key:
            with JOBS_LOCK:
                for jid, existing in JOBS.items():
                    if existing.get("idempotency_key") == idempotency_key:
                        self._send_json(200, {
                            **existing,
                            "deduplicated": True
                        })
                        return

        # 4. Generate Job
        job_id = uuid.uuid4().hex[:12]
        job_record = {
            "protocol": "lb-task/0.1",
            "job_id": job_id,
            "status": "pending",
            "cmd": cmd,
            "args": args,
            "data_class": data_class,
            "idempotency_key": idempotency_key,
            "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "exit_code": None,
            "stdout": "",
            "stderr": "",
            "deduplicated": False
        }

        with JOBS_LOCK:
            JOBS[job_id] = job_record

        with METRICS_LOCK:
            METRICS["total"] += 1
            METRICS["by_cmd"][cmd] = METRICS["by_cmd"].get(cmd, 0) + 1

        # Spawns async thread
        worker_thread = threading.Thread(
            target=execute_job_async,
            args=(job_id, cmd, args, timeout),
            daemon=True
        )
        worker_thread.start()

        # Return 202 Accepted with job descriptor
        self._send_json(202, job_record)

    def log_message(self, format, *args):
        # Concise logging
        sys.stderr.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {format % args}\n")


def run_server(port=8080, host=None):
    # 默认监听所有网卡（worker 面向实验网提供执行面，由 PVE 防火墙与协议层把关）。
    # 测试实例用 LB_WORKER_HOST=127.0.0.1 只绑回环，避免把可执行作业的服务暴露到所有网卡。
    server_address = (host or os.environ.get("LB_WORKER_HOST") or "0.0.0.0", port)
    httpd = HTTPServer(server_address, LBTaskHandler)
    sys.stderr.write(f"[LB-WORKER] Server listening on http://{server_address[0]}:{port} (host={HOSTNAME})\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("\n[LB-WORKER] Stopping server...\n")
        httpd.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("LB_WORKER_PORT", 8080))
    run_server(port)

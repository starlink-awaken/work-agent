#!/usr/bin/env python3
"""J03 外置卷守卫候选的隔离回归测试；不访问 /Volumes/Model。"""

import importlib.util
import json
import os
from pathlib import Path
import plistlib
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


HERE = Path(__file__).resolve().parent
RUNNER_PATH = HERE / "run-local-omlx.py"
SPEC = importlib.util.spec_from_file_location("j03_model_volume_guard", RUNNER_PATH)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def make_safe_home(root):
    lock_dir = root / ".local/state/work-agent/studio128-durable-model-v1"
    lock_dir.mkdir(parents=True, mode=0o700)
    os.chmod(lock_dir, 0o700)
    return root


def lock_attempt(lock_path):
    source = """import fcntl, os, sys
fd = os.open(sys.argv[1], os.O_RDWR | os.O_NOFOLLOW)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise SystemExit(1)
raise SystemExit(0)
"""
    process = subprocess.Popen(
        [sys.executable, "-c", source, str(lock_path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return process.wait(timeout=3)


def wait_for_lock_result(lock_path, expected):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        if lock_attempt(lock_path) == expected:
            return
        time.sleep(0.05)
    raise AssertionError(f"lock result did not become {expected}")


def read_pipe_bounded(proc, timeout=3):
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
        if proc.stdout is not None:
            proc.stdout.close()
        raise
    return out


class FakePipe:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class StuckProcess:
    def __init__(self):
        self.pid = 424242
        self.stdout = FakePipe()
        self.stderr = FakePipe()
        self.returncode = None
        self.wait_timeouts = []

    def communicate(self, timeout):
        raise subprocess.TimeoutExpired("probe", timeout)

    def wait(self, timeout):
        self.wait_timeouts.append(timeout)
        raise subprocess.TimeoutExpired("probe", timeout)

    def kill(self):
        return None


class CompletedProcess:
    def __init__(self, output):
        self.stdout = FakePipe()
        self.stderr = FakePipe()
        self.returncode = 0
        self.output = output

    def communicate(self, timeout):
        return self.output, b""


class BoundedExternalVolumeProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = make_safe_home(Path(self.temp_dir.name))
        runner._probe_lock_fd = None

    def tearDown(self):
        if runner._probe_lock_fd is not None:
            runner.release_probe_lock(runner._probe_lock_fd)
        self.temp_dir.cleanup()

    def test_timeout_returns_structured_reason_after_bounded_cleanup(self):
        process = StuckProcess()
        with mock.patch.object(runner.subprocess, "Popen", return_value=process) as popen, \
                mock.patch.object(runner.os, "killpg") as killpg:
            with self.assertRaisesRegex(runner.PreflightError, "^EXTERNAL_MODEL_PROBE_TIMEOUT$"):
                runner.bounded_external_volume_probe(self.home)
        self.assertEqual(process.wait_timeouts, [runner.CHILD_REAP_TIMEOUT_SECONDS])
        self.assertTrue(process.stdout.closed)
        self.assertTrue(process.stderr.closed)
        killpg.assert_called_once_with(process.pid, signal.SIGKILL)
        self.assertIsNone(runner._probe_lock_fd)
        inherited = popen.call_args.kwargs["pass_fds"]
        self.assertEqual(len(inherited), 1)
        self.assertEqual(
            popen.call_args.kwargs["env"][runner.PROBE_LOCK_FD_ENV], str(inherited[0])
        )

    def test_inherited_lock_blocks_second_process_until_stuck_child_is_stopped(self):
        lock_fd = runner.acquire_probe_lock(self.home)
        lock_path = runner._lock_directory(self.home) / ".model-volume-probe.lock"
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            pass_fds=(lock_fd,),
            start_new_session=True,
        )
        runner.release_probe_lock(lock_fd)
        try:
            self.assertEqual(lock_attempt(lock_path), 1)
            runner._stop_child_bounded(child, kill_group=True)
            self.assertEqual(lock_attempt(lock_path), 0)
        finally:
            runner._stop_child_bounded(child, kill_group=True)

    def test_two_hop_inheritance_keeps_lock_after_probe_exits(self):
        lock_fd = runner.acquire_probe_lock(self.home)
        lock_path = runner._lock_directory(self.home) / ".model-volume-probe.lock"
        probe_source = """import fcntl, os, subprocess, sys
fd = int(os.environ[sys.argv[1]])
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
child = subprocess.Popen(
    [sys.executable, '-c', 'import time; time.sleep(30)'],
    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    pass_fds=(fd,),
)
print(child.pid, flush=True)
"""
        environment = dict(os.environ)
        environment[runner.PROBE_LOCK_FD_ENV] = str(lock_fd)
        probe = subprocess.Popen(
            [sys.executable, "-c", probe_source, runner.PROBE_LOCK_FD_ENV],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=environment,
            pass_fds=(lock_fd,),
        )
        runner.release_probe_lock(lock_fd)
        grandchild_pid = None
        try:
            output = read_pipe_bounded(probe, timeout=3)
            grandchild_pid = int(output.decode("ascii").strip())
            self.assertEqual(lock_attempt(lock_path), 1)
            os.kill(grandchild_pid, signal.SIGKILL)
            wait_for_lock_result(lock_path, 0)
        finally:
            runner._stop_child_bounded(probe)
            if grandchild_pid is not None:
                try:
                    os.kill(grandchild_pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_volume_info_rejects_non_mapping_plist(self):
        lock_fd = runner.acquire_probe_lock(self.home)
        process = CompletedProcess(plistlib.dumps(["not", "a", "mapping"]))
        try:
            with mock.patch.object(runner.subprocess, "Popen", return_value=process) as popen:
                with self.assertRaisesRegex(runner.PreflightError, "^MODEL_VOLUME_INFO_INVALID$"):
                    runner.volume_info()
            self.assertEqual(popen.call_args.kwargs["pass_fds"], (lock_fd,))
        finally:
            runner.release_probe_lock(lock_fd)
        self.assertIsNone(runner._probe_lock_fd)

    def test_start_failure_releases_parent_lock_for_a_later_probe(self):
        with mock.patch.object(runner.subprocess, "Popen", side_effect=OSError("denied")):
            with self.assertRaisesRegex(runner.PreflightError, "^EXTERNAL_MODEL_PROBE_START_FAILED$"):
                runner.bounded_external_volume_probe(self.home)
        lock_path = runner._lock_directory(self.home) / ".model-volume-probe.lock"
        self.assertEqual(lock_attempt(lock_path), 0)
        self.assertIsNone(runner._probe_lock_fd)

    def test_non_object_json_from_child_is_a_safe_structured_failure(self):
        process = CompletedProcess(b"[]")
        with mock.patch.object(runner.subprocess, "Popen", return_value=process):
            with self.assertRaisesRegex(runner.PreflightError, "^EXTERNAL_MODEL_PROBE_INVALID$"):
                runner.bounded_external_volume_probe(self.home)

    def test_untrusted_reason_never_serializes_a_path(self):
        self.assertEqual(
            runner._safe_probe_reason("/Volumes/Model/private-model", "EXTERNAL_MODEL_PROBE_REJECTED"),
            "EXTERNAL_MODEL_PROBE_REJECTED",
        )

    def test_external_root_fails_closed_without_verified_runtime_mapping_contract(self):
        settings_dir = self.home / ".omlx"
        settings_dir.mkdir(mode=0o700)
        internal_root = self.home / ".local/share/work-agent/models"
        settings = {
            "server": {
                "host": "127.0.0.1", "port": 8000,
                "auto_start_on_launch": False, "distributed_inference_enabled": False,
            },
            "auth": {
                "skip_api_key_verification": False,
                "allow_unauthenticated_inference": False,
                "api_key": "local-test-key",
            },
            "mcp": {"config_path": ""},
            "model": {
                "model_dir": str(internal_root),
                "model_fallback": False,
                "model_dirs": [str(runner.EXTERNAL_MODEL_ROOT), str(internal_root)],
            },
        }
        settings_path = settings_dir / "settings.json"
        settings_path.write_text(json.dumps(settings), encoding="utf-8")
        os.chmod(settings_path, 0o600)
        with mock.patch.object(runner, "bounded_external_volume_probe") as probe:
            with self.assertRaisesRegex(
                runner.PreflightError, "^EXTERNAL_RUNTIME_MAPPING_REQUIRED$"
            ):
                runner.settings_for_launch(self.home)
        probe.assert_called_once_with(self.home)

    def test_shard_manifest_requires_every_declared_weight_to_be_readable(self):
        volume = self.home.resolve() / "model-volume"
        model = volume / "LMStudio/lmstudio-community" / runner.MODEL
        model.mkdir(parents=True)
        (model / "config.json").write_text('{"model_type":"qwen3"}', encoding="utf-8")
        (model / "model-00001-of-00002.safetensors").write_bytes(b"first")
        (model / "model.safetensors.index.json").write_text(
            json.dumps(
                {
                    "weight_map": {
                        "a": "model-00001-of-00002.safetensors",
                        "b": "model-00002-of-00002.safetensors",
                    }
                }
            ),
            encoding="utf-8",
        )
        with mock.patch.object(runner, "MODEL_VOLUME", volume), \
                mock.patch.object(runner, "volume_info", return_value={}):
            with self.assertRaisesRegex(runner.PreflightError, "^EXTERNAL_MODEL_SHARD_MISSING$"):
                runner.require_readable_model(model, volume.stat().st_dev)

    def test_shard_manifest_accepts_only_after_every_declared_weight_is_readable(self):
        volume = self.home.resolve() / "model-volume"
        model = volume / "LMStudio/lmstudio-community" / runner.MODEL
        model.mkdir(parents=True)
        (model / "config.json").write_text('{"model_type":"qwen3"}', encoding="utf-8")
        shards = ["model-00001-of-00002.safetensors", "model-00002-of-00002.safetensors"]
        for shard in shards:
            (model / shard).write_bytes(shard.encode("ascii"))
        (model / runner.MANIFEST_NAME).write_text(
            json.dumps({"weight_map": {str(index): shard for index, shard in enumerate(shards)}}),
            encoding="utf-8",
        )
        with mock.patch.object(runner, "MODEL_VOLUME", volume), \
                mock.patch.object(runner, "volume_info", return_value={}):
            runner.require_readable_model(model, volume.stat().st_dev)

    def test_multiple_unindexed_shards_are_rejected(self):
        volume = self.home.resolve() / "model-volume"
        model = volume / "LMStudio/lmstudio-community" / runner.MODEL
        model.mkdir(parents=True)
        (model / "config.json").write_text('{"model_type":"qwen3"}', encoding="utf-8")
        (model / "model-00001-of-00002.safetensors").write_bytes(b"first")
        (model / "model-00002-of-00002.safetensors").write_bytes(b"second")
        with mock.patch.object(runner, "MODEL_VOLUME", volume), \
                mock.patch.object(runner, "volume_info", return_value={}):
            with self.assertRaisesRegex(runner.PreflightError, "^EXTERNAL_MODEL_MANIFEST_REQUIRED$"):
                runner.require_readable_model(model, volume.stat().st_dev)


if __name__ == "__main__":
    unittest.main()

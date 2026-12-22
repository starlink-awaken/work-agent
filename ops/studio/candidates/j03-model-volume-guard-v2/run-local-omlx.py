#!/usr/bin/env python3
"""使用 Studio 原生设置启动有认证的回环 oMLX。"""

import fcntl
import json
import os
from pathlib import Path
import plistlib
import subprocess
import re
import signal
import socket
import stat
import sys


CLI = "/Applications/oMLX.app/Contents/MacOS/omlx-cli"
MODEL = "Qwen3-4B-Instruct-2507-MLX-4bit"


class PreflightError(ValueError):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


MODEL_VOLUME = Path("/Volumes/Model")
MODEL_VOLUME_UUID = "74AFF121-F175-4001-BC1B-41108B19DB9B"
EXTERNAL_MODEL_ROOT = MODEL_VOLUME / "LMStudio/lmstudio-community"
MANIFEST_NAME = "model.safetensors.index.json"
MAX_EXTERNAL_METADATA_BYTES = 4 * 1024 * 1024
MAX_EXTERNAL_SHARDS = 4096
PROBE_LOCK_FD_ENV = "WORK_AGENT_MODEL_PROBE_LOCK_FD"
PROBE_TIMEOUT_SECONDS = 20
CHILD_REAP_TIMEOUT_SECONDS = 1


def _stop_child_bounded(process, kill_group=False):
    """终止后只给有限回收时间；不可中断 I/O 不得拖住调用方。"""
    try:
        if kill_group:
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except ProcessLookupError:
        pass
    except OSError:
        try:
            process.kill()
        except OSError:
            pass
    try:
        process.wait(timeout=CHILD_REAP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    for stream in (process.stdout, process.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


_probe_lock_fd = None


def _lock_directory(home):
    return home / ".local/state/work-agent/studio128-durable-model-v1"


def _verify_probe_lock_fd(fd, lock_path):
    info = os.fstat(fd)
    path_info = os.stat(lock_path, follow_symlinks=False)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or (info.st_dev, info.st_ino) != (path_info.st_dev, path_info.st_ino)):
        raise PreflightError("MODEL_VOLUME_PROBE_LOCK_UNSAFE")


def acquire_probe_lock(home):
    global _probe_lock_fd
    lock_dir = _lock_directory(home)
    dir_info = lock_dir.stat()
    if (not stat.S_ISDIR(dir_info.st_mode) or dir_info.st_uid != os.getuid()
            or stat.S_IMODE(dir_info.st_mode) & 0o077):
        raise PreflightError("MODEL_VOLUME_PROBE_LOCK_DIR_UNSAFE")
    lock_path = lock_dir / ".model-volume-probe.lock"
    inherited_fd = os.environ.get(PROBE_LOCK_FD_ENV)
    if inherited_fd is not None:
        try:
            fd = int(inherited_fd, 10)
            if fd < 3:
                raise ValueError
            _verify_probe_lock_fd(fd, lock_path)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (OSError, ValueError):
            raise PreflightError("MODEL_VOLUME_PROBE_LOCK_UNSAFE") from None
        _probe_lock_fd = fd
        return fd
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        _verify_probe_lock_fd(fd, lock_path)
    except PreflightError:
        os.close(fd)
        raise
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        raise PreflightError("MODEL_VOLUME_PROBE_ALREADY_RUNNING") from None
    _probe_lock_fd = fd
    return fd


def release_probe_lock(fd):
    global _probe_lock_fd
    if _probe_lock_fd == fd:
        _probe_lock_fd = None
    try:
        os.close(fd)
    except OSError:
        pass


def run_diskutil_bounded(command, timeout=5):
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        pass_fds=(_probe_lock_fd,) if _probe_lock_fd is not None else (),
    )
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except OSError:
            pass
        try:
            process.wait(timeout=CHILD_REAP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            pass
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                stream.close()
        raise PreflightError("DISKUTIL_TIMEOUT") from None
    if process.returncode != 0:
        raise PreflightError("MODEL_VOLUME_NOT_MOUNTED")
    return output


def volume_info():
    command = ["/usr/sbin/diskutil", "info", "-plist", str(MODEL_VOLUME)]
    output = run_diskutil_bounded(command, timeout=5)
    try:
        info = plistlib.loads(output)
    except (plistlib.InvalidFileException, ValueError, TypeError):
        raise PreflightError("MODEL_VOLUME_INFO_INVALID") from None
    if not isinstance(info, dict):
        raise PreflightError("MODEL_VOLUME_INFO_INVALID")
    if info.get("VolumeUUID") != MODEL_VOLUME_UUID:
        raise PreflightError("MODEL_VOLUME_UUID_MISMATCH")
    if info.get("MountPoint") != str(MODEL_VOLUME):
        raise PreflightError("MODEL_VOLUME_MOUNTPOINT_MISMATCH")
    return info


def _open_external_file(path, volume_device, *, missing_reason, invalid_reason, maximum_size):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        raise PreflightError(missing_reason) from None
    except OSError:
        raise PreflightError(invalid_reason) from None
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_dev != volume_device
                or not 0 < info.st_size <= maximum_size):
            raise PreflightError(invalid_reason)
        with os.fdopen(fd, "rb") as handle:
            fd = None
            return handle.read(maximum_size + 1)
    except PreflightError:
        raise
    except OSError:
        raise PreflightError(invalid_reason) from None
    finally:
        if fd is not None:
            os.close(fd)


def _external_metadata(path, volume_device, *, missing_reason, invalid_reason):
    payload = _open_external_file(
        path,
        volume_device,
        missing_reason=missing_reason,
        invalid_reason=invalid_reason,
        maximum_size=MAX_EXTERNAL_METADATA_BYTES,
    )
    if len(payload) > MAX_EXTERNAL_METADATA_BYTES:
        raise PreflightError(invalid_reason)
    try:
        result = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PreflightError(invalid_reason) from None
    if not isinstance(result, dict):
        raise PreflightError(invalid_reason)
    return result


def _safe_shard_name(name):
    return (isinstance(name, str) and name.endswith(".safetensors")
            and Path(name).name == name and name not in ("", ".", ".."))


def _manifest_shards(model, volume_device):
    manifest = model / MANIFEST_NAME
    try:
        document = _external_metadata(
            manifest,
            volume_device,
            missing_reason="EXTERNAL_MODEL_MANIFEST_ABSENT",
            invalid_reason="EXTERNAL_MODEL_MANIFEST_INVALID",
        )
    except PreflightError as error:
        if error.reason != "EXTERNAL_MODEL_MANIFEST_ABSENT":
            raise
        return None
    weight_map = document.get("weight_map")
    if not isinstance(weight_map, dict) or not 0 < len(weight_map) <= MAX_EXTERNAL_SHARDS:
        raise PreflightError("EXTERNAL_MODEL_MANIFEST_INVALID")
    names = set(weight_map.values())
    if (not names or len(names) > MAX_EXTERNAL_SHARDS
            or any(not _safe_shard_name(name) for name in names)):
        raise PreflightError("EXTERNAL_MODEL_MANIFEST_INVALID")
    return [model / name for name in sorted(names)]


def _unindexed_shards(model):
    names = []
    try:
        with os.scandir(model) as entries:
            for entry in entries:
                if entry.name.endswith(".safetensors"):
                    if not _safe_shard_name(entry.name):
                        raise PreflightError("EXTERNAL_MODEL_MANIFEST_INVALID")
                    names.append(entry.name)
                    if len(names) > 1:
                        raise PreflightError("EXTERNAL_MODEL_MANIFEST_REQUIRED")
    except PreflightError:
        raise
    except OSError:
        raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE") from None
    if not names:
        raise PreflightError("EXTERNAL_MODEL_WEIGHTS_MISSING")
    return [model / names[0]]


def _probe_shard(path, volume_device):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        raise PreflightError("EXTERNAL_MODEL_SHARD_MISSING") from None
    except OSError:
        raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_dev != volume_device or info.st_size <= 0:
            raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE")
        with os.fdopen(fd, "rb") as handle:
            fd = None
            if not handle.read(1):
                raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE")
    except PreflightError:
        raise
    except OSError:
        raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE") from None
    finally:
        if fd is not None:
            os.close(fd)


def require_readable_model(model, volume_device):
    try:
        volume_stat = MODEL_VOLUME.stat()
        if (MODEL_VOLUME.resolve(strict=True) != MODEL_VOLUME or not stat.S_ISDIR(volume_stat.st_mode)
                or volume_stat.st_dev != volume_device):
            raise PreflightError("MODEL_VOLUME_CHANGED")
        if model.resolve(strict=True) != model or not model.is_dir() or model.stat().st_dev != volume_device:
            raise PreflightError("EXTERNAL_MODEL_PATH_INVALID")
        config = _external_metadata(
            model / "config.json",
            volume_device,
            missing_reason="EXTERNAL_MODEL_CONFIG_MISSING",
            invalid_reason="EXTERNAL_MODEL_CONFIG_INVALID",
        )
        if config.get("model_type") != "qwen3":
            raise PreflightError("EXTERNAL_MODEL_CONFIG_INVALID")
        shards = _manifest_shards(model, volume_device)
        if shards is None:
            shards = _unindexed_shards(model)
        for shard in shards:
            _probe_shard(shard, volume_device)
        volume_info()
        if MODEL_VOLUME.stat().st_dev != volume_device:
            raise PreflightError("MODEL_VOLUME_CHANGED")
    except PreflightError:
        raise
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        raise PreflightError("EXTERNAL_MODEL_CONTENT_UNREADABLE") from None


def probe_external_volume(home):
    acquire_probe_lock(home)
    volume_info()
    volume_stat = MODEL_VOLUME.stat()
    if (MODEL_VOLUME.resolve(strict=True) != MODEL_VOLUME
            or not stat.S_ISDIR(volume_stat.st_mode)):
        raise PreflightError("MODEL_VOLUME_PATH_INVALID")
    require_readable_model(EXTERNAL_MODEL_ROOT / MODEL, volume_stat.st_dev)


def spawn_external_probe_bounded(command, environment, lock_fd, timeout):
    try:
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment,
            pass_fds=(lock_fd,), start_new_session=True,
        )
    except (OSError, ValueError):
        raise PreflightError("EXTERNAL_MODEL_PROBE_START_FAILED") from None
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            process.kill()
        except OSError:
            pass
        try:
            process.wait(timeout=CHILD_REAP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            pass
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                stream.close()
        raise PreflightError("EXTERNAL_MODEL_PROBE_TIMEOUT") from None
    return process.returncode, output


def bounded_external_volume_probe(home):
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--probe-external-volume"]
    lock_fd = acquire_probe_lock(home)
    environment = {
        "HOME": str(home),
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        PROBE_LOCK_FD_ENV: str(lock_fd),
    }
    try:
        returncode, output = spawn_external_probe_bounded(
            command, environment, lock_fd, PROBE_TIMEOUT_SECONDS,
        )
    finally:
        # 子进程已继承同一 open-file-description；父进程不得保留锁，
        # 否则一次正常返回会把后续启动永久挡住。
        release_probe_lock(lock_fd)
    try:
        result = json.loads(output)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PreflightError("EXTERNAL_MODEL_PROBE_INVALID") from None
    if not isinstance(result, dict):
        raise PreflightError("EXTERNAL_MODEL_PROBE_INVALID")
    if returncode != 0 or result.get("status") != "READY":
        reason = result.get("reason")
        if not isinstance(reason, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", reason):
            reason = "EXTERNAL_MODEL_PROBE_FAILED"
        raise PreflightError(reason)


def _safe_probe_reason(reason, fallback):
    if isinstance(reason, str) and re.fullmatch(r"[A-Z0-9_]{1,64}", reason):
        return reason
    return fallback


def settings_for_launch(home):
    base = home / ".omlx"
    path = base / "settings.json"
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as handle:
        info = os.fstat(handle.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or not 0 < info.st_size <= 65536):
            raise ValueError("unsafe native settings")
        settings = json.load(handle)
    server, auth = settings["server"], settings["auth"]
    if (server["host"] != "127.0.0.1" or server["port"] != 8000
            or server["auto_start_on_launch"] is not False
            or server["distributed_inference_enabled"] is not False
            or auth["skip_api_key_verification"] is not False
            or auth["allow_unauthenticated_inference"] is not False
            or not isinstance(auth["api_key"], str) or not re.fullmatch(r"[!-~]{1,512}", auth["api_key"])
            or settings["mcp"]["config_path"]):
        raise ValueError("unsupported native bind or authentication settings")
    root = home / ".local/share/work-agent/models"
    model_settings = settings["model"]
    internal_dirs = [str(root)]
    external_dirs = [str(EXTERNAL_MODEL_ROOT), str(root)]
    if model_settings["model_dir"] != str(root) or model_settings["model_fallback"] is not False:
        raise ValueError("unsupported native model selection or fallback")
    configured_dirs = model_settings["model_dirs"]
    if configured_dirs == internal_dirs:
        model = root / MODEL
        if (model.resolve(strict=True) != model or not model.is_dir()
                or model.stat().st_dev != home.stat().st_dev):
            raise ValueError("internal model unavailable")
    elif configured_dirs == external_dirs:
        bounded_external_volume_probe(home)
        # oMLX catalog ID-to-path and actual default selection are only observable
        # after authenticated runtime startup. External import remains paused until
        # that separately authorized post-start contract exists.
        raise PreflightError("EXTERNAL_RUNTIME_MAPPING_REQUIRED")
    else:
        raise ValueError("unsupported native model roots")
    return base, auth["api_key"]


def main():
    os.umask(0o077)
    home = Path.home()
    if socket.gethostname().split(".")[0] != "unit-mac-04":
        raise SystemExit("unexpected Studio")
    if sys.argv[1:] == ["--probe-external-volume"]:
        try:
            probe_external_volume(home)
        except (OSError, ValueError, KeyError, TypeError) as error:
            reason = _safe_probe_reason(
                error.reason if isinstance(error, PreflightError) else None,
                "EXTERNAL_MODEL_PROBE_REJECTED",
            )
            print(json.dumps({"status": "DEGRADED", "reason": reason}, separators=(",", ":")), flush=True)
            raise SystemExit(75) from None
        print(json.dumps({"status": "READY"}, separators=(",", ":")), flush=True)
        return
    try:
        base, _key = settings_for_launch(home)
    except (OSError, ValueError, KeyError, TypeError) as error:
        reason = _safe_probe_reason(
            error.reason if isinstance(error, PreflightError) else None,
            "NATIVE_PREFLIGHT_REJECTED",
        )
        receipt = {"status": "DEGRADED", "service": "native-omlx", "reason": reason}
        print(json.dumps(receipt, separators=(",", ":")), file=sys.stderr, flush=True)
        raise SystemExit(75) from None
    if sys.argv[1:] == ["--check"]:
        print("STUDIO_LOCAL_OMLX_PREFLIGHT_OK")
        return
    if sys.argv[1:]:
        raise SystemExit("unsupported argument")
    env = {
        "HOME": str(home), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "en_US.UTF-8",
        "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false",
    }
    os.execve(CLI, [CLI, "serve", "--base-path", str(base), "--headless"], env)


if __name__ == "__main__":
    main()

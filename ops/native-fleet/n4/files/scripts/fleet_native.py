#!/usr/bin/env python3
"""Native fleet candidate: default plan; policy-gated collection and operator commands.

Legacy notifications and port probes are deliberately NOT executed here. Keep
the old deployed jobs until a reviewed migration updates modes and consumers.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
import time
import uuid

try:
    import yaml
except ImportError:
    yaml = None

if yaml is not None:
    class StrictSafeLoader(yaml.SafeLoader):
        """Explicit mappings only: duplicate, merge, alias and complex keys fail closed."""

        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise ValueError("YAML_ALIASES_NOT_SUPPORTED")
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            if not isinstance(node, yaml.MappingNode):
                raise ValueError("YAML_MAPPING_REQUIRED")
            mapping = {}
            for key_node, value_node in node.value:
                if key_node.tag == "tag:yaml.org,2002:merge" or key_node.value == "<<":
                    raise ValueError("YAML_MERGE_NOT_SUPPORTED")
                if not isinstance(key_node, yaml.ScalarNode) or key_node.tag != "tag:yaml.org,2002:str":
                    raise ValueError("YAML_MAPPING_KEY_MUST_BE_STRING")
                key = self.construct_object(key_node, deep=deep)
                if key in mapping:
                    raise ValueError("YAML_DUPLICATE_MAPPING_KEY")
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping
else:
    StrictSafeLoader = None


SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,253}")
USER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.@-]{0,63}")
WATCH_COMMAND = "echo FLEET_NATIVE_OK"
LINUX_METRICS = r"""LC_ALL=C
export LC_ALL
C=$(getconf _NPROCESSORS_ONLN) || exit 2
L=$(awk '{print $1}' /proc/loadavg) || exit 2
CPU=$(awk -v load="$L" -v cores="$C" 'BEGIN {if (cores <= 0) exit 2; printf "%.0f", load / cores * 100}') || exit 2
MEM=$(awk '/MemTotal:/ {total=$2} /MemAvailable:/ {available=$2} END {if (total <= 0 || available == "") exit 2; printf "%.0f", (total-available)/total*100}' /proc/meminfo) || exit 2
DISK=$(df -Pk / | awk 'NR==2 {gsub(/%/, "", $5); print $5}') || exit 2
printf 'FLEET_METRICS %s %s %s\n' "$CPU" "$MEM" "$DISK"
"""
MAC_METRICS = r"""LC_ALL=C
export LC_ALL
C=$(sysctl -n hw.ncpu) || exit 2
L=$(sysctl -n vm.loadavg | awk '{print $2}') || exit 2
CPU=$(awk -v load="$L" -v cores="$C" 'BEGIN {if (cores <= 0) exit 2; printf "%.0f", load / cores * 100}') || exit 2
FREE=$(memory_pressure | awk '/free percentage/ {gsub(/%/, "", $5); print $5}') || exit 2
MEM=$(awk -v free="$FREE" 'BEGIN {if (free == "") exit 2; printf "%.0f", 100-free}') || exit 2
DISK=$(df -Pk / | awk 'NR==2 {gsub(/%/, "", $5); print $5}') || exit 2
printf 'FLEET_METRICS %s %s %s\n' "$CPU" "$MEM" "$DISK"
"""


POLICY_VERSION = "native-fleet.policy/v2"
ASSET_ALIASES = dict(zip(
    ("mac-mini", "mbp", "y7000p", "embp2014", "tencent-sh", "tencent-sv", "aly", "bj-aly", "bd-bj", "bwg2", "bwg3", "hk-vm"),
    ("mini", "mbp", "y7000p", "embp2014", "tencent-sh", "tencent-sv", "aly", "bj-aly", "bd-bj", "bwg2", "bwg3", "hk-vm")))
METADATA_KEYS = set("cert id ip ipv6 kiwivm lmstudio maintenance node_prefix note optional os provider proxy region role services ssh_alias ssh_user sshd tailscale ts_name allowed_actions inventory_only".split())
TEMPFILES = set()


class CollectionInterrupted(BaseException):
    def __init__(self, signum):
        self.signum = signum


def interrupted(signum, _frame):
    raise CollectionInterrupted(signum)


@contextlib.contextmanager
def defer_interrupts():
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT})
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_fleet(path):
    if yaml is None:
        raise ValueError("PYYAML_UNAVAILABLE_NO_INSTALL_ATTEMPTED")
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise ValueError("FLEET_FILE_INVALID")
    raw = path.read_bytes()
    data = yaml.load(raw, Loader=StrictSafeLoader)
    if not isinstance(data, dict) or not isinstance(data.get("machines"), list):
        raise ValueError("FLEET_SCHEMA_INVALID")
    if not 1 <= len(data["machines"]) <= 250:
        raise ValueError("MACHINE_COUNT_INVALID")
    if set(data) - {"schema_version", "machines"}:
        raise ValueError("POLICY_TOPLEVEL_UNKNOWN_KEY")
    version = data.get("schema_version")
    if "schema_version" in data and version != POLICY_VERSION:
        raise ValueError("POLICY_VERSION_INVALID")
    machines = []
    ids = set()
    for row in data["machines"]:
        if not isinstance(row, dict) or set(row) - METADATA_KEYS:
            raise ValueError("MACHINE_UNKNOWN_KEY_OR_TYPE")
        ident, alias = row.get("id"), row.get("ssh_alias")
        if not isinstance(ident, str) or not SAFE_NAME.fullmatch(ident) or ident in ids:
            raise ValueError("MACHINE_ID_INVALID_OR_DUPLICATE")
        if ident not in ASSET_ALIASES and ident not in {"gcp", "studio"}:
            raise ValueError("ASSET_OUTSIDE_CODE_CEILING")
        if alias is not None and (not isinstance(alias, str) or not SAFE_NAME.fullmatch(alias)):
            raise ValueError("SSH_ALIAS_INVALID")
        if ident in ASSET_ALIASES and alias != ASSET_ALIASES[ident]:
            raise ValueError("ASSET_ALIAS_MISMATCH")
        if ident in {"gcp", "studio"} and alias not in {None, ident}:
            raise ValueError("ASSET_ALIAS_MISMATCH")
        ids.add(ident)
        for key in ("maintenance", "optional", "inventory_only"):
            if key in row and type(row[key]) is not bool:
                raise ValueError("POLICY_FLAG_MUST_BE_BOOLEAN")
        for key in ("os", "region", "role"):
            if key in row and not isinstance(row[key], str):
                raise ValueError("POLICY_STRING_TYPE_INVALID")
        actions = row.get("allowed_actions")
        if version == POLICY_VERSION or actions is not None:
            if (not isinstance(actions, list) or any(not isinstance(x, str) for x in actions)
                    or len(set(actions)) != len(actions)
                    or set(actions) - {"watch", "metrics", "command"}):
                raise ValueError("ALLOWED_ACTIONS_INVALID_OR_MISSING")
        if row.get("inventory_only") and actions != []:
            raise ValueError("INVENTORY_ACTIONS_MUST_BE_EMPTY")
        if ident in {"gcp", "studio"} and (not row.get("inventory_only") or actions != []):
            raise ValueError("ASSET_INVENTORY_ONLY")
        machines.append({"id": ident, "alias": alias, "os": row.get("os", "").lower(),
                         "maintenance": row.get("maintenance", False),
                         "optional": row.get("optional", False),
                         "inventory_only": row.get("inventory_only", False),
                         "allowed_actions": actions or [], "policy_version": version,
                         "region": row.get("region", ""), "role": row.get("role", "")})
    return machines, digest(raw)


def skip_reason(machine, kind):
    # Policy is authoritative even when stale cache says up; no cache is read.
    if machine["maintenance"]:
        return "MAINTENANCE"
    if machine["inventory_only"]:
        return "INVENTORY_ONLY"
    if machine["policy_version"] != POLICY_VERSION:
        return "LEGACY_POLICY_PLAN_ONLY"
    if ("command" if kind == "cmd" else kind) not in machine["allowed_actions"]:
        return "ACTION_NOT_ALLOWED"
    if not machine["alias"]:
        return "NO_SSH_ALIAS"
    if kind in {"metrics", "cmd"} and "windows" in machine["os"]:
        return "WINDOWS_METRICS_UNSUPPORTED" if kind == "metrics" else "WINDOWS_COMMAND_UNSUPPORTED"
    if kind == "metrics" and not any(x in machine["os"] for x in
                                     ("mac", "darwin", "linux", "rocky", "alma", "debian", "ubuntu", "centos")):
        return "OS_REQUIRES_REVIEW"
    return None


def data_only_endpoints(config, aliases):
    # No ssh -G, Include, Match exec, shell eval or executable SSH directives.
    if not config.is_file() or config.stat().st_size > 1024 * 1024:
        return {}
    records = {}
    # Global options apply before the first Host. Never run configuration code.
    current = list(aliases)
    uncertain = False
    for line in config.read_text().splitlines():
        try:
            parts = shlex.split(line, comments=True)
        except ValueError:
            uncertain = True
            continue
        if not parts:
            continue
        if len(parts) == 1 and "=" in parts[0]:
            parts = parts[0].split("=", 1)
        elif len(parts) > 1 and "=" in parts[0]:
            first, value = parts[0].split("=", 1)
            parts = [first, value] + parts[1:]
        key = parts[0].lower()
        if key == "host":
            patterns = parts[1:]
            # Only OpenSSH's simple *, ? and leading ! pattern subset is
            # evaluated. Unsupported or malformed syntax blocks every target.
            if (not patterns or any(not re.fullmatch(r"!?[A-Za-z0-9_.*?-]+", p)
                                    for p in patterns)):
                uncertain = True
                current = []
                continue
            positive = [p for p in patterns if not p.startswith("!")]
            negative = [p[1:] for p in patterns if p.startswith("!")]

            def matches(alias, pattern):
                expression = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
                return re.fullmatch(expression, alias, re.IGNORECASE) is not None

            current = [a for a in aliases
                       if any(matches(a, p) for p in positive)
                       and not any(matches(a, p) for p in negative)]
        elif key in {"match", "include"}:
            # Match conditions and included files cannot be safely evaluated
            # here. In particular do not execute Match exec or read Include.
            uncertain = True
            current = []
        elif key in {"proxycommand", "proxyjump"}:
            for alias in current:
                records.setdefault(alias, {})["route_requires_review"] = True
        elif key in {"hostname", "user", "port", "identityagent"} and len(parts) == 2:
            for alias in current:
                records.setdefault(alias, {}).setdefault(key, parts[1])
        elif key == "identityfile" and len(parts) == 2:
            for alias in current:
                records.setdefault(alias, {}).setdefault("identityfiles", []).append(parts[1])
    accepted = {}
    for alias, record in records.items():
        hostname = record.get("hostname", "")
        port = record.get("port", "22")
        user = record.get("user", "")
        if (not HOST.fullmatch(hostname) or not port.isdecimal() or not 1 <= int(port) <= 65535
                or not USER.fullmatch(user)):
            continue
        paths = record.get("identityfiles", []) + ([record["identityagent"]]
                                                  if "identityagent" in record else [])
        # Paths are passed as data only; no token/environment/shell expansion.
        if any(not (p.startswith("/") or p.startswith("~/"))
               or any(c in p for c in ("%", "$", "\n", "\r", "\x00"))
               for p in paths):
            continue
        accepted[alias] = record
    if uncertain:
        for alias in aliases:
            accepted.setdefault(alias, {})["route_requires_review"] = True
    return accepted


def ssh_command(binary, known_hosts, alias, endpoint, command):
    args = [str(binary), "-F", "/dev/null", "-T",
            "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "ConnectTimeout=6", "-o", "ConnectionAttempts=1",
            "-o", "NumberOfPasswordPrompts=0", "-o", "PermitLocalCommand=no",
            "-o", "ProxyCommand=none", "-o", "ProxyJump=none",
            "-o", "ForwardAgent=no", "-o", "ForwardX11=no",
            "-o", "ClearAllForwardings=yes", "-o", "UpdateHostKeys=no",
            "-o", "ControlMaster=no", "-o", "ControlPath=none",
            "-o", "GlobalKnownHostsFile=/dev/null", "-o", "VerifyHostKeyDNS=no",
            "-o", "UserKnownHostsFile=" + str(known_hosts),
            "-o", "HostName=" + endpoint["hostname"],
            "-p", endpoint.get("port", "22"), "-l", endpoint["user"]]
    for identity in endpoint.get("identityfiles", []):
        args += ["-i", str(Path(identity).expanduser())]
    if endpoint.get("identityagent"):
        args += ["-o", "IdentityAgent=" + str(Path(endpoint["identityagent"]).expanduser())]
    return args + [alias, command]


def classify(stderr):
    text = stderr.lower()
    if any(word in text for word in ("host key verification", "remote host identification",
                                     "no host key is known", "offending ")):
        return "HOSTKEY"
    if any(word in text for word in ("permission denied", "authentication failed",
                                     "too many authentication")):
        return "UNAUTHORIZED"
    if "timed out" in text or "timeout" in text:
        return "TIMEOUT"
    return "SSH_FAILED"


def kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_once(command, timeout_seconds, stdin_data=None, command_mode=False):
    """Bounded pipes, elapsed deadline and process-group cleanup; no raw output."""
    started = time.monotonic()
    deadline = started + timeout_seconds
    work_deadline = deadline - min(0.2, timeout_seconds * 0.2)
    process = None
    selector = selectors.DefaultSelector()
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    reason = None
    written = 0
    try:
        # A pending interrupt cannot land between spawn and storing the handle.
        with defer_interrupts():
            process = subprocess.Popen(command, stdin=subprocess.PIPE if stdin_data is not None else subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       bufsize=0, start_new_session=True)
        for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        if stdin_data is not None:
            os.set_blocking(process.stdin.fileno(), False)
            selector.register(process.stdin, selectors.EVENT_WRITE, "stdin")
        while True:
            remaining = work_deadline - time.monotonic()
            if remaining <= 0:
                reason = "TIMEOUT"
                break
            for key, _ in selector.select(min(0.1, remaining)):
                if key.data == "stdin":
                    try:
                        written += os.write(key.fileobj.fileno(), stdin_data[written:written + 4096])
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        reason = "STDIN_REJECTED"
                    if written == len(stdin_data) or reason:
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
                    continue
                try:
                    chunk = os.read(key.fileobj.fileno(), 4096)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                target = buffers[key.data]
                if len(target) + len(chunk) > 65536:
                    reason = "OUTPUT_LIMIT"
                    break
                target.extend(chunk)
            if reason:
                break
            if process.poll() is not None and not selector.get_map():
                break
        if command_mode:
            code = process.poll()
            status = reason or ("OK" if code == 0 else classify(buffers["stderr"].decode("utf-8", errors="replace")))
            return status, {"exit_code": code,
                            "stdout": buffers["stdout"].decode("utf-8", errors="replace"),
                            "stderr": buffers["stderr"].decode("utf-8", errors="replace")}, time.monotonic() - started
        if reason:
            return reason, "", time.monotonic() - started
        if process.returncode:
            return classify(buffers["stderr"].decode("utf-8", errors="replace")), "", time.monotonic() - started
        return "OK", buffers["stdout"].decode("utf-8", errors="replace"), time.monotonic() - started
    except OSError:
        return "PROCESS_START_FAILED", ({"exit_code": None, "stdout": "", "stderr": ""} if command_mode else ""), time.monotonic() - started
    finally:
        # Never communicate() after timeout: a setsid descendant can retain a
        # pipe forever. Closing our read ends and bounded wait cannot hang.
        if process is not None:
            kill_group(process)
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    with contextlib.suppress(OSError):
                        stream.close()
            remaining = min(0.2, max(0.0, deadline - time.monotonic()))
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(timeout=remaining)
        selector.close()


def parse_probe(kind, output):
    if kind == "watch":
        return {} if output.strip() == "FLEET_NATIVE_OK" else None
    matches = [re.fullmatch(r"FLEET_METRICS ([0-9]+) ([0-9]+) ([0-9]+)", line)
               for line in output.splitlines()]
    matches = [m for m in matches if m]
    if len(matches) != 1:
        return None
    values = [int(x) for x in matches[0].groups()]
    if values[0] > 1000000 or any(x > 100 for x in values[1:]):
        return None
    return dict(zip(("load_per_cpu_percent", "memory_percent", "root_disk_percent"), values))


def observe(machines, endpoints, args):
    results = []
    seen = set()
    for machine in machines:
        reason = skip_reason(machine, args.kind)
        record = {"id": machine["id"], "alias": machine["alias"],
                  "maintenance": machine["maintenance"], "optional": machine["optional"],
                  "inventory_only": machine["inventory_only"],
                  "observed_at": iso(), "alert_eligible": False, "attempts": 0,
                  "status": "SKIPPED", "reason": reason, "facts": {}}
        endpoint = endpoints.get(machine["alias"])
        if not reason:
            if endpoint is None:
                record.update(status="UNKNOWN", reason="EXPLICIT_SSH_DATA_MISSING")
            elif endpoint.get("route_requires_review"):
                record.update(status="UNKNOWN", reason="SSH_ROUTE_REQUIRES_REVIEW")
            else:
                identity = (endpoint["hostname"].lower(), int(endpoint.get("port", "22")))
                if identity in seen:
                    record.update(reason="DUPLICATE_ENDPOINT")
                else:
                    seen.add(identity)
                    remote = WATCH_COMMAND if args.kind == "watch" else (
                        MAC_METRICS if any(x in machine["os"] for x in ("mac", "darwin"))
                        else LINUX_METRICS)
                    command = ssh_command(args.ssh_binary, args.known_hosts,
                                          machine["alias"], endpoint, remote)
                    status, output, duration = run_once(command, args.timeout_seconds)
                    record.update(status=status, reason=None if status == "OK" else status,
                                  attempts=1, duration_seconds=round(duration, 3))
                    if status == "OK":
                        facts = parse_probe(args.kind, output)
                        if facts is None:
                            record.update(status="OUTPUT_INVALID", reason="PROBE_OUTPUT_INVALID")
                        else:
                            record["facts"] = facts
        # Notifications are intentionally disabled in N1. Optional never alerts.
        results.append(record)
    return results


def legacy_text(kind, results):
    lines = []
    for record in results:
        if kind == "watch":
            lines.append(record["id"] + ("|up" if record["status"] == "OK" else "|down"))
        elif record["reason"] != "WINDOWS_METRICS_UNSUPPORTED":
            if record["status"] == "OK":
                facts = record["facts"]
                fields = [str(facts[k]) for k in
                          ("load_per_cpu_percent", "memory_percent", "root_disk_percent")]
                lines.append(record["id"] + "|ok|" + "|".join(fields))
            else:
                state = "down" if record["status"] == "SKIPPED" else "unreach"
                lines.append(record["id"] + "|" + state + "|-|-|-")
    return "\n".join(lines) + ("\n" if lines else "")


def prepare_root(root):
    if root.is_symlink():
        raise ValueError("OUTPUT_ROOT_SYMLINK")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    st = root.stat()
    if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) & 0o022:
        raise ValueError("OUTPUT_ROOT_NOT_OWNED_OR_WRITABLE_BY_OTHERS")


@contextlib.contextmanager
def collection_lock(root):
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(root / ".fleet-native.lock"), flags, 0o600)
    try:
        os.fchmod(fd, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("COLLECTION_LOCK_BUSY") from None
        yield
    finally:
        os.close(fd)


def stage(root, content):
    with defer_interrupts():
        fd, name = tempfile.mkstemp(prefix=".fleet-native-", dir=str(root))
        path = Path(name)
        TEMPFILES.add(path)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        TEMPFILES.discard(path)
        raise
    return path


def recovery_copy(root, name, previous):
    """Keep old reason bytes recoverable even if the rollback rename itself fails."""
    if previous is None:
        return None
    path = root / (name + ".recovery-" + uuid.uuid4().hex + ".json")
    with defer_interrupts():
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL
                     | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(previous)
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    return path


def publish(root, kind, text, receipt):
    """Whole-file replacements plus explicit rollback, NOT a two-file transaction.

    A power loss/process crash between renames can expose different generations.
    Readers MUST match legacy_sha256 to the legacy bytes before using reasons.
    """
    legacy = text.encode()
    receipt["legacy_sha256"] = digest(legacy)
    receipt["publication_protocol"] = "atomic-per-file-with-locked-reason-rollback"
    receipt["reader_contract"] = "require legacy_sha256 match; crash window is not a transaction"
    data = (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode()
    name = "fleet-states" if kind == "watch" else "fleet-metrics"
    legacy_path = root / name
    reason_path = root / (name + ".reasons.json")
    for target in (legacy_path, reason_path):
        if target.is_symlink():
            raise ValueError("OUTPUT_TARGET_SYMLINK")
    if reason_path.exists() and (not reason_path.is_file() or reason_path.stat().st_size > 4 * 1024 * 1024):
        raise ValueError("PREVIOUS_REASON_INVALID")
    previous = reason_path.read_bytes() if reason_path.exists() else None
    first = None
    second = None
    recovery = None
    keep_recovery = False
    try:
        first = stage(root, legacy)
        second = stage(root, data)
        recovery = recovery_copy(root, name, previous)
        with defer_interrupts():
            os.replace(str(second), str(reason_path))
            try:
                os.replace(str(first), str(legacy_path))
            except OSError:
                # The global collection lock still owns this publication.
                # Do not claim success or leave a new reason over old legacy.
                try:
                    if recovery is not None:
                        os.replace(str(recovery), str(reason_path))
                    else:
                        reason_path.unlink()
                except OSError:
                    keep_recovery = recovery is not None
                    raise ValueError("PUBLISH_ROLLBACK_FAILED_RECOVERY_RETAINED") from None
                raise ValueError("PUBLISH_FAILED_PREVIOUS_REASON_RESTORED") from None
            dirfd = os.open(str(root), os.O_RDONLY)
            try:
                os.fsync(dirfd)
            finally:
                os.close(dirfd)
    finally:
        for temp in (first, second):
            if temp is not None:
                temp.unlink(missing_ok=True)
                TEMPFILES.discard(temp)
        if recovery is not None and not keep_recovery:
            recovery.unlink(missing_ok=True)


def redact_output(value):
    """Known formats only; this is not a general secret scanner."""
    value = re.sub(r"-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|$)",
                   "[REDACTED_PEM]", value, flags=re.S)
    value = re.sub(r"(?im)(authorization\s*[:=]\s*)[^\r\n]*", r"\1[REDACTED]", value)
    value = re.sub(r"(?i)((?:password|passwd|token|api[_-]?key|secret)\s*[:=]\s*)(?:[\"'][^\"']*[\"']|[^\s;]+)",
                   r"\1[REDACTED]", value)
    return re.sub(r"\b(?:sk-[A-Za-z0-9_-]{16,}|AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,})\b",
                  "[REDACTED_KEY]", value)


def prepare_audit(root):
    audit = root / "command-audit"
    if audit.is_symlink():
        raise ValueError("OUTPUT_TARGET_SYMLINK")
    audit.mkdir(mode=0o700, exist_ok=True)
    info = audit.stat()
    if not audit.is_dir() or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("AUDIT_DIRECTORY_NOT_PRIVATE")
    return audit


def command_receipt(root, receipt):
    audit = prepare_audit(root)
    path = audit / (receipt["run_id"] + ".json")
    with defer_interrupts():
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump(receipt, stream, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        dirfd = os.open(str(audit), os.O_RDONLY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)


def execute_commands(machines, endpoints, args, root, fleet_hash):
    prepare_audit(root)
    receipt = {"schema": "native-fleet.command-audit/v1", "run_id": uuid.uuid4().hex,
               "generated_at": iso(), "action": "command", "policy_version": POLICY_VERSION,
               "policy_sha256": fleet_hash, "helper_sha256": digest(Path(__file__).read_bytes()),
               "command_sha256": digest(args.command_data), "records": [], "state": "RUNNING"}
    seen = set()
    try:
        for machine in machines:
            reason = skip_reason(machine, "cmd")
            record = {"target": machine["id"], "action": "command", "attempts": 0,
                      "status": "SKIPPED", "reason": reason, "exit_code": None}
            receipt["records"].append(record)
            endpoint = endpoints.get(machine["alias"])
            if reason:
                continue
            if endpoint is None or endpoint.get("route_requires_review"):
                record.update(status="UNKNOWN", reason="SSH_DATA_MISSING_OR_ROUTE_REQUIRES_REVIEW")
                continue
            identity = (endpoint["hostname"].lower(), int(endpoint.get("port", "22")))
            if identity in seen:
                record.update(status="UNKNOWN", reason="DUPLICATE_ENDPOINT")
                continue
            seen.add(identity)
            record.update(status="INTERRUPTED_OR_UNCERTAIN", reason="EXECUTION_STARTED", attempts=1)
            status, output, duration = run_once(
                ssh_command(args.ssh_binary, args.known_hosts, machine["alias"], endpoint, "sh -s --"),
                args.timeout_seconds, args.command_data, command_mode=True)
            record.update(status=status, reason=None if status == "OK" else status,
                          exit_code=output["exit_code"], duration_seconds=round(duration, 3))
            if args.show_output:
                print(json.dumps({"target": machine["id"], "stdout": redact_output(output["stdout"]),
                                  "stderr": redact_output(output["stderr"])}, ensure_ascii=False))
        receipt["state"] = "FINISHED"
    except BaseException:
        receipt["state"] = "INTERRUPTED_OR_UNCERTAIN"
        raise
    finally:
        command_receipt(root, receipt)
    failures = sum(r["status"] != "OK" for r in receipt["records"])
    print(json.dumps({"mode": "EXECUTE_COMMAND", "failures": failures, "records": receipt["records"]}))
    return 1 if failures else 0


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("CLI_ARGUMENTS_INVALID")


def main():
    parser = SafeArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("watch", "metrics", "cmd"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="default: no SSH and no writes")
    mode.add_argument("--collect", action="store_true", help="explicit SSH-only collection")
    mode.add_argument("--execute", action="store_true", help="cmd only: explicit targets and command file required")
    parser.add_argument("--target", action="append", default=[])
    parser.add_argument("--command-file", type=Path)
    parser.add_argument("--show-output", action="store_true", help="explicit bounded output; known secret formats redacted")
    parser.add_argument("-l", "--list", action="store_true")
    parser.add_argument("-g", "--group")
    parser.add_argument("--fleet", type=Path, default=Path(__file__).resolve().parents[1] / "fleet.yaml")
    parser.add_argument("--ssh-config", type=Path, default=Path.home() / ".ssh/config")
    parser.add_argument("--known-hosts", type=Path, default=Path.home() / ".ssh/known_hosts")
    parser.add_argument("--state-root", type=Path, default=Path.home() / ".local/log")
    parser.add_argument("--ssh-binary", type=Path, default=Path("/usr/bin/ssh"),
                        help="offline fake-SSH validation only; production installation must pin /usr/bin/ssh")
    parser.add_argument("--timeout-seconds", type=float, default=15.0)
    parser.add_argument("positional_command", nargs="*")
    args = parser.parse_args()
    if not 0 < args.timeout_seconds <= 15:
        raise ValueError("TIMEOUT_MUST_BE_AT_MOST_15_SECONDS")
    if args.kind != "cmd" and (args.execute or args.target or args.command_file or args.show_output
                               or args.list or args.group is not None or args.positional_command):
        raise ValueError("CLI_MODE_CONFLICT")
    if args.kind == "cmd" and (args.collect or (args.execute and (args.list or args.group is not None or args.positional_command))):
        raise ValueError("CLI_MODE_CONFLICT")
    if args.positional_command and args.command_file is not None:
        raise ValueError("CLI_MODE_CONFLICT")
    if args.show_output and not args.execute:
        raise ValueError("CLI_MODE_CONFLICT")
    machines, fleet_hash = load_fleet(args.fleet.expanduser())
    active = args.collect or args.execute
    if active and any(m["policy_version"] != POLICY_VERSION for m in machines):
        raise ValueError("POLICY_V2_REQUIRED_FOR_ACTION")
    if args.kind == "cmd":
        targets = set(args.target)
        if len(targets) != len(args.target) or targets - {m["id"] for m in machines}:
            raise ValueError("TARGET_UNKNOWN_OR_DUPLICATE")
        if args.execute and (not targets or args.command_file is None):
            raise ValueError("EXPLICIT_TARGET_AND_COMMAND_FILE_REQUIRED")
        if targets:
            machines = [m for m in machines if m["id"] in targets]
        if args.group is not None:
            group = args.group.lower()
            machines = [m for m in machines if group in (m["id"] + m["region"] + m["role"]).lower()]
        if not machines:
            raise ValueError("NO_MATCHING_TARGETS")
        if args.execute:
            command_file = args.command_file.expanduser()
            if command_file.is_symlink() or not command_file.is_file():
                raise ValueError("COMMAND_FILE_INVALID")
            with command_file.open("rb") as stream:
                args.command_data = stream.read(65537)
            if not args.command_data.strip() or len(args.command_data) > 65536 or b"\x00" in args.command_data:
                raise ValueError("COMMAND_INPUT_LIMIT_OR_EMPTY")
            args.command_data.decode("utf-8", errors="strict")
    if not active:
        print(json.dumps({"mode": "PLAN_NO_CONNECTIONS_NO_WRITES", "kind": args.kind,
                          "machines": [{"id": m["id"], "alias": m["alias"],
                                        "action": "SKIP" if skip_reason(m, args.kind) else "SSH_ON_EXPLICIT_INTENT",
                                        "reason": skip_reason(m, args.kind), "optional": m["optional"]}
                                       for m in machines],
                          "notifications": "NOT_MIGRATED_DISABLED", "port_probes": "NOT_MIGRATED_DISABLED"},
                         ensure_ascii=False))
        return 0
    root = args.state_root.expanduser().absolute()
    prepare_root(root)
    with collection_lock(root):
        endpoints = data_only_endpoints(args.ssh_config.expanduser(), {m["alias"] for m in machines if m["alias"]})
        if args.kind == "cmd":
            return execute_commands(machines, endpoints, args, root, fleet_hash)
        results = observe(machines, endpoints, args)
        failures = sum(r["status"] not in {"OK", "SKIPPED"} for r in results)
        receipt = {"schema": "native-fleet.ssh-observation/v1", "run_id": uuid.uuid4().hex,
                   "generated_at": iso(), "kind": args.kind, "fleet_sha256": fleet_hash,
                   "helper_sha256": digest(Path(__file__).read_bytes()),
                   "notifications": "NOT_MIGRATED_DISABLED", "port_probes": "NOT_MIGRATED_DISABLED",
                   "failures": failures, "records": results}
        publish(root, args.kind, legacy_text(args.kind, results), receipt)
    print(json.dumps({"mode": "COLLECT_SSH_ONLY", "kind": args.kind, "failures": failures,
                      "records": len(results), "notifications": False, "port_probes": False}))
    return 1 if failures else 0


def cli():
    previous = {signum: signal.signal(signum, interrupted)
                for signum in (signal.SIGTERM, signal.SIGINT)}
    try:
        return main()
    except CollectionInterrupted as exc:
        print("FLEET_NATIVE_INTERRUPTED: no retry; uncommitted cache retained", file=sys.stderr)
        return 128 + exc.signum
    except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError if yaml else ValueError) as exc:
        safe_codes = {
            "POLICY_TOPLEVEL_UNKNOWN_KEY", "POLICY_VERSION_INVALID", "MACHINE_UNKNOWN_KEY_OR_TYPE",
            "ASSET_OUTSIDE_CODE_CEILING", "ASSET_ALIAS_MISMATCH", "POLICY_STRING_TYPE_INVALID",
            "ALLOWED_ACTIONS_INVALID_OR_MISSING", "INVENTORY_ACTIONS_MUST_BE_EMPTY", "ASSET_INVENTORY_ONLY",
            "CLI_ARGUMENTS_INVALID", "AUDIT_DIRECTORY_NOT_PRIVATE", "CLI_MODE_CONFLICT", "POLICY_V2_REQUIRED_FOR_ACTION",
            "TARGET_UNKNOWN_OR_DUPLICATE", "EXPLICIT_TARGET_AND_COMMAND_FILE_REQUIRED", "NO_MATCHING_TARGETS",
            "COMMAND_FILE_INVALID", "COMMAND_INPUT_LIMIT_OR_EMPTY",
            "PYYAML_UNAVAILABLE_NO_INSTALL_ATTEMPTED", "FLEET_FILE_INVALID", "FLEET_SCHEMA_INVALID",
            "MACHINE_NOT_OBJECT", "MACHINE_ID_INVALID_OR_DUPLICATE", "SSH_ALIAS_INVALID",
            "POLICY_FLAG_MUST_BE_BOOLEAN", "OS_HINT_INVALID", "OUTPUT_ROOT_SYMLINK",
            "YAML_ALIASES_NOT_SUPPORTED", "YAML_MAPPING_REQUIRED", "YAML_MERGE_NOT_SUPPORTED",
            "YAML_MAPPING_KEY_MUST_BE_STRING", "YAML_DUPLICATE_MAPPING_KEY", "MACHINE_COUNT_INVALID",
            "PREVIOUS_REASON_INVALID", "PUBLISH_FAILED_PREVIOUS_REASON_RESTORED",
            "PUBLISH_ROLLBACK_FAILED_RECOVERY_RETAINED",
            "OUTPUT_ROOT_NOT_OWNED_OR_WRITABLE_BY_OTHERS", "COLLECTION_LOCK_BUSY",
            "OUTPUT_TARGET_SYMLINK", "TIMEOUT_MUST_BE_AT_MOST_15_SECONDS",
        }
        reason = str(exc) if str(exc) in safe_codes else "INPUT_OR_IO_INVALID"
        print("FLEET_NATIVE_FAILED: " + reason, file=sys.stderr)
        return 2
    finally:
        for path in list(TEMPFILES):
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
            TEMPFILES.discard(path)
        for signum, handler in previous.items():
            signal.signal(signum, handler)


if __name__ == "__main__":
    raise SystemExit(cli())

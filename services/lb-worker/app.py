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

import datetime
import hashlib
import hmac
import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# Global state


def _local_identity():
    """本机稳定标识（**机器事实** ⇒ **不接受请求方声明**）。

    ⚠ 默认取 `socket.gethostname()`（这台机器上实测 = `bot-0X`）。
    ⚠ `LB_IDENTITY_FILE` 指向的身份文件是**可选覆盖**（提案 §1.6 建议：
      由 work-agent `config/machine-anchors.json` 的那一条 anchor 落下来）。
      ⚠ 读不到 ⇒ 退回 hostname 并**写 stderr**（不静默吞掉配置错误）。
    """
    path = (os.environ.get("LB_IDENTITY_FILE") or "").strip()
    if path:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = (fh.read() or "").strip()
            if text:
                return text.splitlines()[0].strip()
        except OSError:
            sys.stderr.write("[LB-WORKER] identity file unreadable, fallback to hostname: %s\n" % path)
    return socket.gethostname()


HOSTNAME = _local_identity()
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

# ============================================================================
# lb-task/0.2 · P1 守卫层（**默认全部关闭** ⇒ 0.1 行为逐字节不变）
# ============================================================================
# ⚠ **为什么默认关**：改协议 = 改所有执行节点的 worker 代码 ⇒ 会破坏现有调用方
#   ⇒ 提案 `staging/protocol/LB-TASK-0.2-PROPOSAL-20261028.md` §2 的 **P1** 要求
#   「**只加代码、开关默认关**」，**P2** 才在单节点开开关复测。
# ⚠ **开关口径**：全部来自**环境变量**（部署时用 systemd drop-in 注入）
#   ⇒ **关掉开关即恢复 0.1 行为**（提案 §2 的回退口径），**不需要回滚代码**。
# ⚠ **协议版本号仍是 `lb-task/0.1`**（提案 **P4**：只加能力、不改契约）⇒ 所有 0.1 调用方不受影响。
# ⚠ **本机标识只从机器事实取**（`socket.gethostname()`），**不接受请求方声明**
#   （提案 §1.6）⇒ 伪造 `X-Worker-Id` 头不会改变归属判定。
# ⚠ **秘密只从文件读**（不走 argv / 不走环境变量）⇒ 不进 `ps`、不进 systemd 清单。

def _env_flag(name, default="0"):
    v = (os.environ.get(name, default) or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _env_int(name, default):
    try:
        return int((os.environ.get(name) or "").strip() or default)
    except ValueError:
        return int(default)


GUARD_AUTH = _env_flag("LB_GUARD_AUTH")
GUARD_LEASE = _env_flag("LB_GUARD_LEASE")
GUARD_DOMAIN = _env_flag("LB_GUARD_DOMAIN")
GUARD_TARGET = _env_flag("LB_GUARD_TARGET_HOST")
GUARD_CONCURRENCY = _env_flag("LB_GUARD_CONCURRENCY")
GUARD_PERSIST = _env_flag("LB_GUARD_PERSIST")
GUARD_CANCEL = _env_flag("LB_GUARD_CANCEL")
REQUIRE_TARGET_HOST = _env_flag("LB_REQUIRE_TARGET_HOST")

MAX_CONCURRENCY = max(1, _env_int("LB_MAX_CONCURRENCY", 1))
QUEUE_MAX = max(1, _env_int("LB_QUEUE_MAX", 8))
ALLOWED_DOMAINS = tuple(sorted({
    d.strip() for d in (os.environ.get("LB_ALLOWED_DOMAINS") or "").split(",") if d.strip()
}))
STATE_DB_PATH = os.environ.get("LB_STATE_DB") or "/var/lib/lb-worker/state.sqlite"
AUTH_KEY_FILE = os.environ.get("LB_AUTH_KEY_FILE") or ""
PLACEMENT_SECRET_FILE = os.environ.get("LB_PLACEMENT_SECRET_FILE") or ""
LEASE_FILE = os.environ.get("LB_LEASE_FILE") or ""
CURRENT_EPOCH_ENV = _env_int("LB_CURRENT_EPOCH", 0)
# ⚠ **epoch 的权威源**（提案 §4 第 4 点）：ops-engine 单点签发，写这个文件；
#   worker **只校验**（不签发、不新建服务）⇒ 原子替换文件即可提升 epoch，**不必重启 worker**
EPOCH_FILE = (os.environ.get("LB_EPOCH_FILE") or "").strip()

# ---- 槽位与队列（并发闸）----
SLOT_LOCK = threading.Lock()
RUNNING = set()
QUEUE = []
PROCS = {}          # job_id → 子进程句柄（取消用）
CANCELLED = set()   # job_id → 已请求取消（执行线程据此保留 cancelled 语义）
JOB_CANCEL_LOCK = threading.Lock()


def _read_secret_file(path):
    """⚠ **秘密只从文件读**；读不到 ⇒ 空串（⇒ 鉴权必然失败 ⇒ 不会静默放行）。"""
    if not path:
        return ""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _hmac_hex(key, payload):
    return hmac.new(key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def _sha256_hex(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 幂等状态持久化（提案 §1.3）
# ---------------------------------------------------------------------------
_STATE_LOCK = threading.Lock()


def _state_conn():
    """打开/建库。⚠ **打不开 ⇒ 抛**（⇒ 守卫开着时不静默退化成内存幂等）。"""
    d = os.path.dirname(STATE_DB_PATH)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    conn = sqlite3.connect(STATE_DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS idem ("
        " key TEXT PRIMARY KEY, job_id TEXT, state TEXT, snapshot TEXT,"
        " output_sha256 TEXT, effect_digest TEXT, epoch INTEGER,"
        " created_at TEXT, completed_at TEXT, revoked INTEGER DEFAULT 0)"
    )
    conn.commit()
    return conn


def _state_get_idem(key, *, by_job_id=False):
    with _STATE_LOCK:
        conn = _state_conn()
        try:
            cur = conn.execute(
                "SELECT job_id, state, snapshot, output_sha256, effect_digest, epoch,"
                " created_at, completed_at, revoked, key FROM idem WHERE "
                + ("job_id" if by_job_id else "key") + " = ?", (key,))
            row = cur.fetchone()
            # A job ID must bind exactly one reservation, even for legacy
            # databases without a unique index on job_id.
            if by_job_id and cur.fetchone() is not None:
                raise ValueError("ambiguous durable job identity")
        finally:
            conn.close()
    if not row:
        return None
    keys = ("job_id", "state", "snapshot", "output_sha256", "effect_digest", "epoch",
            "created_at", "completed_at", "revoked", "key")
    return dict(zip(keys, row))


def _state_put_idem(key, *, expected_snapshot=None, **fields):
    cols = ["key"]
    vals = [key]
    for k, v in fields.items():
        cols.append(k)
        vals.append(v)
    with _STATE_LOCK:
        conn = _state_conn()
        try:
            # A reservation must not replace another attempt or a revoked key.
            if fields.get("state") == "pending":
                conn.execute("INSERT INTO idem (%s) VALUES (%s)"
                             % (",".join(cols), ",".join(["?"] * len(cols))), vals)
            else:
                updates = [name for name in fields if name != "job_id"]
                where = " WHERE key = ? AND job_id = ? AND revoked = 0"
                values = [fields[name] for name in updates] + [key, fields["job_id"]]
                if expected_snapshot is not None:
                    where += " AND snapshot = ?"
                    values.append(expected_snapshot)
                cursor = conn.execute(
                    "UPDATE idem SET " + ",".join(name + " = ?" for name in updates) + where,
                    values,
                )
                if expected_snapshot is not None and cursor.rowcount != 1:
                    raise ValueError("durable reservation changed before completion")
            conn.commit()
        finally:
            conn.close()


def _request_digest(data, headers):
    """Bind a key to canonical request content and authenticated caller identity."""
    envelope = {
        "request": data,
        "caller": headers.get("X-LB-Auth-Key", "") if GUARD_AUTH else None,
    }
    return _sha256_hex(json.dumps(envelope, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False, allow_nan=False))


def _persisted_snapshot(row):
    try:
        snapshot = json.loads(row.get("snapshot") or "{}")
    except (TypeError, ValueError):
        return {}
    return snapshot if isinstance(snapshot, dict) else {}


def _public_receipt(snapshot):
    return {key: value for key, value in snapshot.items() if key != "request_caller_id"}


def _readback(row):
    """Return a correlated attempt; never invent terminal state after restart."""
    snapshot = _persisted_snapshot(row)
    job_id = row["job_id"]
    with JOBS_LOCK:
        live = JOBS.get(job_id)
        live = dict(live) if live is not None else None
    if row.get("revoked"):
        status = "revoked"
    elif (row.get("state") in ("succeeded", "failed", "cancelled")
          and snapshot.get("status") == row["state"]
          and snapshot.get("job_id") == job_id
          and isinstance(snapshot.get("request_sha256"), str)
          and len(snapshot["request_sha256"]) == 64
          and snapshot.get("completed_at") == row.get("completed_at")
          and row.get("completed_at")
          and isinstance(snapshot.get("exit_code"), int)
          and ((row["state"] == "succeeded") == (snapshot["exit_code"] == 0))
          and (row["state"] != "cancelled" or _valid_cancel_evidence(snapshot))
          and isinstance(snapshot.get("stdout"), str)
          and isinstance(snapshot.get("stderr"), str)
          and row.get("output_sha256") == _sha256_hex(snapshot["stdout"])
          and row.get("effect_digest") == _sha256_hex(snapshot["stdout"] + "\n" + snapshot["stderr"])):
        status = row["state"]
        snapshot["output_sha256"] = row["output_sha256"]
        snapshot["effect_digest"] = row["effect_digest"]
    elif (live is not None and live.get("request_sha256")
          and live["request_sha256"] == snapshot.get("request_sha256")
          and live.get("status") in ("pending", "queued", "running", "cancel_requested")):
        snapshot = live
        status = live["status"]
    else:
        status = "outcome_unknown"
    if status in ("revoked", "outcome_unknown"):
        snapshot = {key: snapshot[key] for key in ("idempotency_key", "request_sha256")
                    if key in snapshot}
        snapshot["exit_code"] = None
        if status == "outcome_unknown":
            snapshot["reason"] = "persisted_attempt_not_verified"
    snapshot.update(job_id=job_id, status=status, idempotency_persisted=True)
    return _public_receipt(snapshot)


def _state_revoke(key):
    with _STATE_LOCK:
        conn = _state_conn()
        try:
            conn.execute("UPDATE idem SET revoked = 1, state = 'revoked' WHERE key = ?", (key,))
            conn.commit()
        finally:
            conn.close()


def _state_current_epoch():
    """本机当前 epoch（**worker 只校验，不签发** —— 提案 §4 第 4 点）。

    ⚠ **权威源 = `LB_EPOCH_FILE`**（ops-engine 单点签发、原子替换）
      ⇒ 提升 epoch **不需要重启 worker**。
    ⚠ `LB_CURRENT_EPOCH` 是**兜底下限**（文件缺失/损坏时用它）。
    """
    cur = CURRENT_EPOCH_ENV
    if EPOCH_FILE:
        try:
            with open(EPOCH_FILE, "r", encoding="utf-8") as fh:
                val = int((fh.read() or "0").strip())
            cur = max(cur, val)
        except (OSError, ValueError):
            pass
    return int(cur)


def _lease_known(lease_id, expires_at):
    """租约是否已知。

    ⚠ **两种口径**（缺 `LB_LEASE_FILE` 时是**弱口径**，必须如实标注）：
      ① 配了租约文件 ⇒ 只认文件里登记过的 `lease_id`；
      ② 没配 ⇒ **只校验 `lease_expires_at` 未过期**（任何未过期的 lease_id 都算已知）。
    """
    if LEASE_FILE:
        try:
            with open(LEASE_FILE, "r", encoding="utf-8") as fh:
                table = json.load(fh)
            if lease_id not in table:
                return False
            exp = table.get(lease_id)
            if exp and _expired(exp):
                return False
            return True
        except (OSError, ValueError):
            return False
    return True


def _expired(expires_at):
    """`lease_expires_at` 是否已过期（ISO8601；解析不了 ⇒ 按**过期**处理，不静默放行）。"""
    if not expires_at:
        return False
    text = str(expires_at).strip().replace("Z", "+00:00")
    try:
        when = datetime.datetime.fromisoformat(text)
    except ValueError:
        return True
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    return when.timestamp() <= time.time()


# ---------------------------------------------------------------------------
# P1 守卫判定（一次跑完；命中即拒，**按提案 §1.2 的语义分句**）
# ---------------------------------------------------------------------------
def _guard_reject(headers, raw_body, data):
    """返回 (HTTP 码, body) 或 None（None = 放行）。

    ⚠ **顺序有讲究**：鉴权(401) → 租约/epoch(409) → 域(403) → 目标主机(409)
      ⇒ **「未授权」与「身份过期」与「目的地不对」三件事可区分**
      （提案 §1.2 强调：409 与 429 与 401 的区分很关键）。
    """
    if GUARD_AUTH:
        key_id = headers.get("X-LB-Auth-Key", "")
        signature = headers.get("X-LB-Signature", "")
        secret = _read_secret_file(AUTH_KEY_FILE)
        if not secret or not key_id or not signature:
            return 401, {"error": "unauthorized", "reason": "missing_or_invalid_token"}
        expect = _hmac_hex(secret, key_id + ":" + raw_body)
        if not hmac.compare_digest(expect, signature):
            return 401, {"error": "unauthorized", "reason": "missing_or_invalid_token"}

    if GUARD_LEASE:
        cur = _state_current_epoch()
        epoch = data.get("epoch")
        if epoch is not None:
            try:
                epoch_num = int(epoch)
            except (TypeError, ValueError):
                # ⚠ 解析不了 ⇒ 按**旧租约**拒（⚠ 不静默放行，也不得 500）
                return 409, {"error": "stale_lease", "current_epoch": cur,
                             "reason": "epoch_unparsable"}
            if epoch_num < cur:
                return 409, {"error": "stale_lease", "current_epoch": cur}
        lease_id = data.get("lease_id")
        expires_at = data.get("lease_expires_at")
        if expires_at and _expired(expires_at):
            return 409, {"error": "stale_lease", "current_epoch": cur,
                         "lease_expires_at": expires_at}
        if lease_id and not _lease_known(lease_id, expires_at):
            return 409, {"error": "stale_lease", "current_epoch": cur,
                         "lease_expires_at": expires_at}
        if not lease_id and not expires_at and epoch is None:
            return 409, {"error": "stale_lease", "current_epoch": cur, "reason": "lease_required"}

    if GUARD_DOMAIN:
        domain = data.get("domain")
        if not domain or domain not in ALLOWED_DOMAINS:
            return 403, {"error": "domain_not_allowed", "domain": domain,
                         "allowed": list(ALLOWED_DOMAINS)}

    if GUARD_TARGET:
        target_host = data.get("target_host")
        if not target_host:
            if REQUIRE_TARGET_HOST:
                return 409, {"error": "wrong_host", "target_host": None, "this_host": HOSTNAME,
                             "reason": "target_host_required"}
            # ⚠ **弱口径**（如实标注）：未强制要求 target_host ⇒ **不做归属判定**
            #   ⇒ 这是降级模式；复测部署必须同时开 `LB_REQUIRE_TARGET_HOST=1`
        else:
            # ⚠ **请求方声明的本机身份**：**不接受**，但要**交叉核对**
            #   ⇒ 声明与 target_host 矛盾 ⇒ 409（= 「伪造身份头」的可执行负例）
            declared = headers.get("X-Worker-Id") or headers.get("X-Host") or ""
            if declared and declared != target_host:
                return 409, {"error": "wrong_host", "target_host": target_host,
                             "this_host": HOSTNAME, "reason": "identity_header_conflict"}
            if target_host != HOSTNAME:
                return 409, {"error": "wrong_host", "target_host": target_host, "this_host": HOSTNAME}
            secret = _read_secret_file(PLACEMENT_SECRET_FILE)
            if secret:
                token = data.get("placement_token") or ""
                epoch = data.get("epoch") or 0
                expires_at = data.get("lease_expires_at") or ""
                expect = _hmac_hex(secret, "%s|%s|%s" % (target_host, epoch, expires_at))
                if not token or not hmac.compare_digest(expect, token):
                    return 409, {"error": "wrong_host", "target_host": target_host,
                                 "this_host": HOSTNAME, "reason": "placement_token_invalid"}
    return None


# ---------------------------------------------------------------------------
# 并发闸（提案 §1.4）：超限 ⇒ **排队**，不是并发跑
# ---------------------------------------------------------------------------
def _spawn(job_id):
    """起执行线程（⚠ 锁外调用，避免嵌套持锁）。"""
    thread = threading.Thread(target=execute_job_async, args=(job_id,), daemon=True)
    thread.start()


def _reserve_slot(job_id):
    """**原子地**占槽或排队。

    ⚠ **占槽与排队上限必须在同一个锁内判定** ⇒ 否则「队列已满」也会先占掉一个槽。
    ⚠ 返回 `("started", None)` / `("queued", pos)` / `("rejected", None)`。
    """
    with SLOT_LOCK:
        if not GUARD_CONCURRENCY or len(RUNNING) < MAX_CONCURRENCY:
            RUNNING.add(job_id)
            return "started", None
        if len(QUEUE) >= QUEUE_MAX:
            return "rejected", None
        QUEUE.append(job_id)
        return "queued", len(QUEUE)


def _release_slot(job_id):
    """释放槽位并把队列头拉起来（⚠ 锁外起线程，避免嵌套持锁）。

    ⚠⚠⚥ **P1 修正**：已被取消的排队任务**不得再被执行**
      ⇒ 否则「取消」只是改了状态字，副作用照样发生（= 取消是假的）。

    ⚠⚠⚥ **一次性守卫**：只由已确认不启动/退出的收尾释放槽位；迟到的重复收尾
      不得再次拉队列。取消请求本身不是释放依据。
    """
    nxt = None
    with SLOT_LOCK:
        with JOBS_LOCK:
            rec = JOBS.get(job_id)
            if rec is not None and rec.get("slot_released"):
                return          # ⚠ 已释放过 ⇒ 直接返回（幂等）
            if rec is not None:
                rec["slot_released"] = True
        RUNNING.discard(job_id)
        while QUEUE:
            cand = QUEUE.pop(0)
            with JOB_CANCEL_LOCK:
                was_cancelled = cand in CANCELLED
            if was_cancelled:
                # The cancellation lifecycle owns evidence; queue removal
                # does not itself create a terminal job state.
                continue
            if GUARD_CONCURRENCY and len(RUNNING) >= MAX_CONCURRENCY:
                QUEUE.insert(0, cand)   # ⚠ 槽位已被别人抢走 ⇒ 放回队首
                break
            RUNNING.add(cand)
            nxt = cand
            break
    if nxt is None:
        return
    with JOB_CANCEL_LOCK:
        if GUARD_CANCEL and nxt in CANCELLED:
            # A concurrent pre-start cancellation owns finalization/release.
            return
        if not GUARD_CANCEL:
            with JOBS_LOCK:
                job = JOBS.get(nxt)
                if job is not None:
                    job["status"] = "running"
                    job["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    _spawn(nxt)


def _cgroup_self_dir():
    """本进程所在 cgroup 目录（cgroup v2）。

    ⚠ **必须走 `/proc/self/cgroup` 取相对路径** ⇒ 直接读 `/sys/fs/cgroup/memory.peak`
      拿到的是**根 cgroup（整机）**的峰值 ⇒ 归因错误。
    """
    try:
        with open("/proc/self/cgroup", "r", encoding="utf-8") as fh:
            for line in fh:
                parts = line.strip().split(":", 2)
                if len(parts) == 3 and parts[0] == "0" and parts[1] == "":
                    return "/sys/fs/cgroup" + parts[2]
    except OSError:
        pass
    return "/sys/fs/cgroup"


def _cgroup_snapshot():
    """服务级 cgroup 观测值（⚠ **不是每任务归因** —— 任务共享同一个 service cgroup）。

    ⚠ 提案 §1.4 要求回写「实际峰值与**是否触闸**」⇒ 这里同时读上限与节流计数。
    """
    out = {"memory_peak_kb": None, "memory_limit_kb": None, "memory_limit_hit": None,
           "cpu_usage_usec": None, "cpu_limit": None, "cpu_throttled_count": None,
           "cpu_limit_hit": None, "attribution": "service_cgroup_not_per_job"}
    cg = _cgroup_self_dir()
    out["cgroup_path"] = cg
    try:
        with open(os.path.join(cg, "memory.peak"), "r", encoding="utf-8") as fh:
            out["memory_peak_kb"] = int(fh.read().strip()) // 1024
    except (OSError, ValueError):
        try:
            with open(os.path.join(cg, "memory.current"), "r", encoding="utf-8") as fh:
                out["memory_peak_kb"] = int(fh.read().strip()) // 1024
        except (OSError, ValueError):
            pass
    try:
        with open(os.path.join(cg, "memory.max"), "r", encoding="utf-8") as fh:
            raw = fh.read().strip()
        if raw != "max":
            out["memory_limit_kb"] = int(raw) // 1024
            if out["memory_peak_kb"] is not None:
                out["memory_limit_hit"] = out["memory_peak_kb"] >= out["memory_limit_kb"]
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(cg, "cpu.stat"), "r", encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 2:
                    continue
                if parts[0] == "usage_usec":
                    out["cpu_usage_usec"] = int(parts[1])
                elif parts[0] == "nr_throttled":
                    out["cpu_throttled_count"] = int(parts[1])
    except (OSError, ValueError, IndexError):
        pass
    if out["cpu_throttled_count"] is not None:
        out["cpu_limit_hit"] = out["cpu_throttled_count"] > 0
    try:
        with open(os.path.join(cg, "cpu.max"), "r", encoding="utf-8") as fh:
            raw = fh.read().split()
        if len(raw) == 2 and raw[0] != "max":
            out["cpu_limit"] = {"quota_us": int(raw[0]), "period_us": int(raw[1])}
    except (OSError, ValueError, IndexError):
        pass
    return out



# Security Allowlist for Commands
ALLOWED_COMMANDS = {
    "python3", "python", "bash", "sh", "node", "curl", "wget", "jq", "cat", "ls", "docker"
}

# Data classification policy
def _run_bounded(argv, timeout, capture_output=True, text=True, on_start=None):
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
    # ⚠⚠⚥ **P1 新增**：`on_start` 钩子（⚠ **取消语义**要拿到子进程句柄才能终止它）。
    #   ⚠ **不新增任何 `subprocess.*` 调用点** ⇒ 仓库的「POSIX 陷阱逐处登记」判据不受影响。
    if on_start is not None:
        try:
            on_start(proc)
        except Exception:
            pass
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

def _cancel_evidence_digest(snapshot):
    fields = ("job_id", "idempotency_key", "request_sha256", "cancel_evidence",
              "execution_claimed", "direct_process_exit_code", "completed_at",
              "exit_code", "stdout", "stderr", "cancelled_by_client")
    body = {key: snapshot.get(key) for key in fields}
    return _sha256_hex(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=False, allow_nan=False))


def _valid_cancel_evidence(snapshot):
    if snapshot.get("exit_code") != -3 or snapshot.get("cancelled_by_client") is not True:
        return False
    try:
        if snapshot.get("cancel_evidence_sha256") != _cancel_evidence_digest(snapshot):
            return False
    except (TypeError, ValueError):
        return False
    kind = snapshot.get("cancel_evidence")
    claimed = snapshot.get("execution_claimed")
    direct_exit = snapshot.get("direct_process_exit_code")
    if kind == "never_started":
        return claimed is False and direct_exit is None
    if kind == "direct_process_exit_observed":
        return claimed is True and type(direct_exit) is int
    return False


def _direct_exit(proc):
    if proc is None:
        return None
    try:
        code = proc.poll()
    except Exception:
        return None
    return code if type(code) is int else None


def _request_process_stop(proc):
    """Bound the signal attempt; no signal call itself proves termination."""
    if proc is None or _direct_exit(proc) is not None:
        return
    try:
        proc.terminate()
    except Exception:
        pass
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        if _direct_exit(proc) is not None:
            return
        time.sleep(0.05)
    if _direct_exit(proc) is None:
        try:
            proc.kill()
        except Exception:
            pass


def _complete_guarded_cancel(job_id, evidence, stdout="", stderr="", direct_exit=None):
    """Publish only a fenced no-launch or an observed direct-process exit."""
    with JOB_CANCEL_LOCK:
        with JOBS_LOCK:
            job = JOBS[job_id]
            claimed = bool(job.get("execution_claimed"))
            if not ((evidence == "never_started" and not claimed and job_id not in PROCS and direct_exit is None)
                    or (evidence == "direct_process_exit_observed" and claimed and type(direct_exit) is int)):
                job.update(status="outcome_unknown", exit_code=None)
                return 409, {"job_id": job_id, "status": "outcome_unknown", "exit_code": None}
            job.update(
                status="cancelled", exit_code=-3, stdout=stdout or "",
                stderr=stderr or "cancelled by client",
                completed_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                cancelled_by_client=True, cancel_evidence=evidence,
                execution_claimed=claimed,
                direct_process_exit_code=direct_exit,
            )
            job["cancel_evidence_sha256"] = _cancel_evidence_digest(job)
            snapshot = dict(job)
        PROCS.pop(job_id, None)
    if not _valid_cancel_evidence(snapshot):
        # Callers cannot certify a terminal state without qualifying evidence.
        with JOBS_LOCK:
            JOBS[job_id]["status"] = "outcome_unknown"
            JOBS[job_id]["exit_code"] = None
        return 409, {"job_id": job_id, "status": "outcome_unknown", "exit_code": None}

    # The execution itself is now fenced or directly observed ended. Durable
    # proof and capacity are independent: storage failure must not cause replay.
    if GUARD_PERSIST:
        try:
            prior = _state_get_idem(job_id, by_job_id=True)
            original = _persisted_snapshot(prior) if prior else {}
            if (not prior or prior.get("revoked")
                    or prior.get("key") != snapshot.get("idempotency_key")
                    or prior.get("state") not in ("pending", "queued", "running", "cancel_requested")
                    or original.get("job_id") != job_id
                    or original.get("idempotency_key") != snapshot.get("idempotency_key")
                    or not snapshot.get("request_sha256")
                    or original.get("request_sha256") != snapshot.get("request_sha256")
                    or original.get("request_caller_id") != snapshot.get("request_caller_id")):
                raise ValueError("durable reservation identity not verified")
            _state_put_idem(
                snapshot["idempotency_key"], job_id=job_id, state="cancelled",
                expected_snapshot=prior["snapshot"],
                snapshot=json.dumps(snapshot, ensure_ascii=False),
                output_sha256=_sha256_hex(snapshot["stdout"]),
                effect_digest=_sha256_hex(snapshot["stdout"] + "\n" + snapshot["stderr"]),
                epoch=snapshot.get("epoch"), completed_at=snapshot["completed_at"],
            )
            row = _state_get_idem(job_id, by_job_id=True)
            receipt = _readback(row) if row else {}
        except Exception:
            receipt = {}
        if (receipt.get("status") != "cancelled" or receipt.get("cancel_evidence") != evidence
                or receipt.get("request_sha256") != snapshot["request_sha256"]
                or receipt.get("idempotency_key") != snapshot["idempotency_key"]
                or receipt.get("direct_process_exit_code") != direct_exit
                or receipt.get("cancel_evidence_sha256") != snapshot["cancel_evidence_sha256"]):
            _release_slot(job_id)
            return 503, {
                "job_id": job_id, "status": "outcome_unknown", "exit_code": None,
                "reason": "durable_cancel_not_verified",
            }
    else:
        receipt = _public_receipt(snapshot)
        receipt["idempotency_persisted"] = False
    _release_slot(job_id)
    return 200, {
        "job_id": job_id, "status": "cancelled", "exit_code": -3,
        "cancel_evidence": evidence, "direct_process_exit_code": direct_exit,
        "cancel_evidence_sha256": snapshot["cancel_evidence_sha256"],
        "idempotency_persisted": receipt.get("idempotency_persisted", False),
    }

def execute_job_async(job_id):
    """执行一个 job（⚠⚠⚥ **P1：参数只剩 job_id** —— 命令/参数/超时从 `JOBS` 读，
    这样**排队中的任务**可以在被拉起时再取参数 ⇒ 支持并发闸与取消语义）。"""
    # The same lock serializes cancellation with ownership of executor entry.
    # A job cancelled before ownership is fenced even if a spawn was queued.
    with JOB_CANCEL_LOCK:
        with JOBS_LOCK:
            job = JOBS.get(job_id)
            if job is None or (GUARD_CANCEL and (
                    job_id in CANCELLED or job.get("execution_claimed")
                    or job.get("status") in ("succeeded", "failed", "cancelled", "outcome_unknown"))):
                return
            if GUARD_CANCEL:
                job["execution_claimed"] = True
            cmd = job.get("cmd")
            args = job.get("args", [])
            timeout = job.get("timeout", 30)
            job["status"] = "running"
            job["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    full_cmd = [cmd] + args

    def _register(proc):
        with JOB_CANCEL_LOCK:
            PROCS[job_id] = proc
            requested = job_id in CANCELLED
        if requested:
            # Control may have arrived between ownership and process-handle
            # registration. Do not lose it, and do not release capacity here.
            _request_process_stop(proc)

    completed = False
    runner_exit_code = None
    try:
        # ⚠⚠⚥ **⚠ 原本是 `subprocess.run(..., timeout=timeout)`**
        #   ⚠ **POSIX 陷阱**：⚠ 超时后 `process.wait()` ⇒ **无限等**
        #   ⇒ ⇒ ⚠ **⇒ 这是常驻服务 ⇒ ⇒ 挂死 ⇒ ⇒ 整个服务不再接活**
        #   ⇒ ⇒ ✅ **⇒ 改成有界执行**（⚠ 语义对齐：⚠ 超时照抛 `TimeoutExpired`）
        proc = _run_bounded(full_cmd, timeout, capture_output=True, text=True,
                            on_start=_register if GUARD_CANCEL else None)
        completed = True
        runner_exit_code = proc.returncode
        exit_code = runner_exit_code
        stdout = (proc.stdout or "")[:4000]
        stderr = (proc.stderr or "")[:2000]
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

    # Serialize the terminal decision with a cancellation request. A normal
    # completion that won the lock remains a normal completion.
    with JOB_CANCEL_LOCK:
        requested = GUARD_CANCEL and job_id in CANCELLED
        handle = PROCS.get(job_id)
        observed_exit = runner_exit_code if completed and type(runner_exit_code) is int else _direct_exit(handle)
        if not requested and GUARD_CANCEL and observed_exit is None:
            # The same safety fence applies to an uncertain failure/timeout
            # while guarded execution owns a slot, not only after DELETE.
            with JOBS_LOCK:
                JOBS[job_id].update(status="outcome_unknown", exit_code=None,
                                    execution_evidence="exit_unconfirmed")
            return
        if not requested:
            with JOBS_LOCK:
                JOBS[job_id]["status"] = status
                JOBS[job_id]["exit_code"] = exit_code
                JOBS[job_id]["stdout"] = stdout
                JOBS[job_id]["stderr"] = stderr
                JOBS[job_id]["completed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                if GUARD_PERSIST:
                    JOBS[job_id]["resource_sample"] = _cgroup_snapshot()
            PROCS.pop(job_id, None)
    if requested:
        if observed_exit is None:
            # The bounded runner returned but direct-process exit is unknown.
            # Preserve the handle and the slot: no successor or retry may be
            # admitted on the assumption that cancellation succeeded.
            with JOBS_LOCK:
                JOBS[job_id].update(status="outcome_unknown", exit_code=None,
                                    cancel_evidence="exit_unconfirmed")
            return
        _complete_guarded_cancel(job_id, "direct_process_exit_observed",
                                 stdout=stdout, stderr=stderr, direct_exit=observed_exit)
        return

    with METRICS_LOCK:
        if status == "succeeded":
            METRICS["succeeded"] += 1
        elif status != "cancelled":
            METRICS["failed"] += 1

    # ⚠⚠⚥ **P1**：幂等状态持久化落库（提案 §1.3）⇒ **跨 worker 重启**同键仍可命中
    if GUARD_PERSIST:
        key = JOBS.get(job_id, {}).get("idempotency_key")
        if key:
            try:
                _state_put_idem(
                    key,
                    job_id=job_id,
                    state=status,
                    snapshot=json.dumps(JOBS.get(job_id, {}), ensure_ascii=False),
                    output_sha256=_sha256_hex(stdout),
                    effect_digest=_sha256_hex((stdout or "") + "\n" + (stderr or "")),
                    epoch=JOBS.get(job_id, {}).get("epoch"),
                    completed_at=JOBS.get(job_id, {}).get("completed_at"),
                )
            except Exception as e:
                sys.stderr.write("[LB-WORKER] idempotency persist failed: %s\n" % e)

    # ⚠⚠⚥ **P1**：释放槽位并把队列头拉起来
    _release_slot(job_id)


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
                "uptime_seconds": int(time.time() - START_TIME),
                # ⚠⚠⚥ **P1（附加字段，不改 0.1 契约）**：当前开着的守卫开关
                #   ⇒ 复测时能确认「这台机到底开了哪些闸」（⚠ 0.1 调用方不受影响）
                "guards": {
                    "auth": GUARD_AUTH,
                    "lease": GUARD_LEASE,
                    "domain": GUARD_DOMAIN,
                    "target_host": GUARD_TARGET,
                    "concurrency": GUARD_CONCURRENCY,
                    "persist": GUARD_PERSIST,
                    "cancel": GUARD_CANCEL,
                    "require_target_host": REQUIRE_TARGET_HOST,
                    "max_concurrency": MAX_CONCURRENCY,
                    "allowed_domains": list(ALLOWED_DOMAINS),
                    "current_epoch": _state_current_epoch() if GUARD_LEASE else CURRENT_EPOCH_ENV,
                    "state_db": STATE_DB_PATH if GUARD_PERSIST else None,
                    "running": len(RUNNING),
                    "queued": len(QUEUE)
                }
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
            key_id = None
            if GUARD_PERSIST and GUARD_AUTH:
                # Both live and durable receipts require the same signed GET path.
                key_id = self.headers.get("X-LB-Auth-Key", "")
                signature = self.headers.get("X-LB-Signature", "")
                secret = _read_secret_file(AUTH_KEY_FILE)
                if not secret or not key_id or not signature or not hmac.compare_digest(
                        _hmac_hex(secret, key_id + ":" + path), signature):
                    self._send_json(401, {"error": "unauthorized",
                                         "reason": "missing_or_invalid_token"})
                    return
            if GUARD_PERSIST:
                # The durable reservation is authoritative even while JOBS
                # exists. Memory cannot supersede revocation or certify a
                # terminal result whose persistence failed.
                try:
                    row = _state_get_idem(job_id, by_job_id=True)
                except Exception as e:
                    self._send_json(503, {"error": "state_store_unavailable",
                                         "reason": type(e).__name__})
                    return
                if row:
                    if GUARD_AUTH and _persisted_snapshot(row).get("request_caller_id") != key_id:
                        self._send_json(404, {"error": "job not found"})
                        return
                    self._send_json(200, _readback(row))
                    return
                self._send_json(404, {"error": "job not found",
                                     "reason": "durable_attempt_not_found"})
                return
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json(404, {"error": f"job not found: {job_id}"})
                return
            self._send_json(200, _public_receipt(job))
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # ⚠⚠⚥ **P1：撤回（revoke）** —— 同键重提必须 409 且**不得重放副作用**（提案 §1.3）
        if path.startswith("/jobs/") and path.endswith("/revoke"):
            self._handle_revoke(path[len("/jobs/"):-len("/revoke")])
            return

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

        # ⚠⚠⚥ **P1 守卫（默认关 ⇒ 0.1 下整段跳过）**
        if not isinstance(data, dict):
            self._send_json(400, {"error": "invalid json: body must be an object"})
            return
        guard = _guard_reject(self.headers, body, data)
        if guard is not None:
            code, payload = guard
            with METRICS_LOCK:
                METRICS["rejected"] += 1
            self._send_json(code, payload)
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
        request_digest = None
        if GUARD_PERSIST:
            if not isinstance(idempotency_key, str) or not idempotency_key.strip():
                self._send_json(400, {"error": "idempotency_key_required"})
                return
            try:
                request_digest = _request_digest(data, self.headers)
            except (TypeError, ValueError):
                self._send_json(400, {"error": "invalid_request_identity"})
                return
        # ⚠⚠⚥ **P1**：持久化优先（提案 §1.3）⇒ **跨 worker 重启**同键仍命中；
        #   **撤回了的键 ⇒ 409 revoked**（不得重放副作用）。
        if idempotency_key:
            if GUARD_PERSIST:
                try:
                    row = _state_get_idem(idempotency_key)
                except Exception as e:
                    with METRICS_LOCK:
                        METRICS["rejected"] += 1
                    self._send_json(503, {"error": "state_store_unavailable", "reason": type(e).__name__})
                    return
                if row:
                    prior = _persisted_snapshot(row)
                    if GUARD_AUTH and prior.get("request_caller_id") != self.headers.get("X-LB-Auth-Key"):
                        with METRICS_LOCK:
                            METRICS["rejected"] += 1
                        self._send_json(409, {"error": "idempotency_conflict",
                                             "reason": "identity_unverified"})
                        return
                    prior_digest = prior.get("request_sha256")
                    if not prior_digest or prior_digest != request_digest:
                        with METRICS_LOCK:
                            METRICS["rejected"] += 1
                        self._send_json(409, {
                            "error": "idempotency_conflict",
                            "reason": "request_mismatch" if prior_digest else "identity_unverified",
                            "job_id": row.get("job_id"),
                        })
                        return
                    if row.get("revoked"):
                        with METRICS_LOCK:
                            METRICS["rejected"] += 1
                        self._send_json(409, {
                            "error": "revoked",
                            "idempotency_key": idempotency_key,
                            "job_id": row.get("job_id")
                        })
                        return
                    snapshot = _readback(row)
                    snapshot["deduplicated"] = True
                    self._send_json(200, snapshot)
                    return
            else:
                with JOBS_LOCK:
                    for jid, existing in JOBS.items():
                        if existing.get("idempotency_key") == idempotency_key:
                            self._send_json(200, _public_receipt({
                                **existing,
                                "deduplicated": True
                            }))
                            return

        # 4. Generate Job
        job_id = uuid.uuid4().hex[:12]
        job_record = {
            "protocol": "lb-task/0.1",
            "job_id": job_id,
            "status": "pending",
            "cmd": cmd,
            "args": args,
            "timeout": timeout,
            "data_class": data_class,
            "idempotency_key": idempotency_key,
            "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "exit_code": None,
            "stdout": "",
            "stderr": "",
            "deduplicated": False
        }
        if GUARD_PERSIST:
            job_record["request_sha256"] = request_digest
        if GUARD_AUTH:
            # Required by authenticated control even in legacy nonpersistent mode.
            # _public_receipt keeps this private binding out of wire responses.
            job_record["request_caller_id"] = self.headers.get("X-LB-Auth-Key")
        # ⚠⚠⚥ **P1**：把 0.2 的归属字段**回显**（便于取证：谁派给谁的）
        for _field in ("domain", "epoch", "lease_id", "lease_expires_at", "target_host"):
            if _field in data:
                job_record[_field] = data[_field]

        with JOBS_LOCK:
            JOBS[job_id] = job_record

        with METRICS_LOCK:
            METRICS["total"] += 1
            METRICS["by_cmd"][cmd] = METRICS["by_cmd"].get(cmd, 0) + 1

        # ⚠⚠⚥ **P1：并发闸**（提案 §1.4）—— 超限 ⇒ **排队**（202 + queued=true），不是并发跑
        # ⚠ **顺序很重要**：**先占槽/排队，再落幂等状态**
        #   ⇒ 队列满（429）时**不留 pending 幂等行**
        #   （否则同键重提会被误判成「已去重」，而那个任务其实从没跑过）
        outcome, position = _reserve_slot(job_id)
        if outcome == "rejected":
            with JOBS_LOCK:
                JOBS.pop(job_id, None)
            with METRICS_LOCK:
                METRICS["rejected"] += 1
            self._send_json(429, {
                "error": "queue_full",
                "queued": len(QUEUE),
                "running": len(RUNNING),
                "max_concurrency": MAX_CONCURRENCY,
                "queue_max": QUEUE_MAX
            })
            return

        # ⚠⚠⚥ **P1：先落幂等状态**（⚠ 崩溃/重启后同键仍能命中 ⇒ 不会重放副作用）
        if GUARD_PERSIST and idempotency_key:
            try:
                _state_put_idem(
                    idempotency_key,
                    job_id=job_id,
                    state="pending",
                    snapshot=json.dumps(job_record, ensure_ascii=False),
                    epoch=data.get("epoch"),
                    created_at=job_record["submitted_at"],
                )
            except Exception as e:
                # ⚠⚠⚥ **落库失败 ⇒ 不静默退化**：撤掉占槽、撤掉任务、报 503
                #   （否则任务会跑，但**幂等保护已失效** ⇒ 崩溃重放无从谈起）
                sys.stderr.write("[LB-WORKER] idempotency persist failed: %s\n" % e)
                _release_slot(job_id)
                with JOBS_LOCK:
                    JOBS.pop(job_id, None)
                with METRICS_LOCK:
                    METRICS["rejected"] += 1
                if isinstance(e, sqlite3.IntegrityError):
                    self._send_json(409, {"error": "idempotency_conflict",
                                         "reason": "reservation_exists_reconcile"})
                    return
                self._send_json(503, {"error": "state_store_unavailable",
                                      "reason": type(e).__name__})
                return

        if outcome == "queued":
            with JOBS_LOCK:
                JOBS[job_id]["status"] = "queued"
                JOBS[job_id]["queued"] = True
                JOBS[job_id]["queue_position"] = position
        else:
            _spawn(job_id)

        # Return 202 Accepted with job descriptor
        self._send_json(202, _public_receipt(job_record))

    def _authorize_control(self, method, path, job_id):
        """Guard mutable controls before any job disclosure or side effect."""
        if not GUARD_AUTH:
            return True
        key_id = self.headers.get("X-LB-Auth-Key", "")
        signature = self.headers.get("X-LB-Signature", "")
        secret = _read_secret_file(AUTH_KEY_FILE)
        # Control signatures cannot be replayed from GET or submission bodies.
        message = f"control:{method}:{path}"
        if (not secret or not key_id or len(signature) != 64
                or any(c not in "0123456789abcdef" for c in signature)
                or not hmac.compare_digest(_hmac_hex(secret, key_id + ":" + message), signature)):
            self._send_json(401, {"error": "unauthorized", "reason": "missing_or_invalid_token"})
            return False

        if GUARD_PERSIST:
            try:
                row = _state_get_idem(job_id, by_job_id=True)
            except Exception as e:
                self._send_json(503, {"error": "state_store_unavailable", "reason": type(e).__name__})
                return False
            persisted = _persisted_snapshot(row) if row else {}
            request_digest = persisted.get("request_sha256")
            key = persisted.get("idempotency_key")
            if (not row or row.get("job_id") != job_id
                    or persisted.get("job_id") != job_id
                    or persisted.get("request_caller_id") != key_id
                    or not isinstance(key, str) or not key.strip() or row.get("key") != key
                    or not isinstance(request_digest, str) or len(request_digest) != 64
                    or any(c not in "0123456789abcdef" for c in request_digest)):
                self._send_json(404, {"error": "job not found"})
                return False
            # The in-memory handle, when present, must belong to the durable
            # reservation; memory cannot authorize another caller or attempt.
            with JOBS_LOCK:
                live = JOBS.get(job_id)
                matches = live is None or (
                    live.get("job_id") == job_id
                    and live.get("request_caller_id") == key_id
                    and live.get("request_sha256") == request_digest
                    and live.get("idempotency_key") == key
                )
            if not matches:
                self._send_json(404, {"error": "job not found"})
                return False
        else:
            with JOBS_LOCK:
                live = JOBS.get(job_id)
                matches = live is not None and live.get("request_caller_id") == key_id
            if not matches:
                self._send_json(404, {"error": "job not found"})
                return False
        return True

    # ⚠⚠⚥ **P1：撤回（revoke）** —— 把幂等键标成 revoked ⇒ 同键重提 409
    def _handle_revoke(self, job_id):
        if not GUARD_PERSIST:
            self._send_json(501, {"error": "revoke_not_enabled", "protocol": "lb-task/0.1"})
            return
        if not self._authorize_control("POST", f"/jobs/{job_id}/revoke", job_id):
            return
        with JOBS_LOCK:
            job = JOBS.get(job_id)
        if not job:
            self._send_json(404, {"error": f"job not found: {job_id}"})
            return
        key = job.get("idempotency_key")
        if not key:
            self._send_json(400, {"error": "job has no idempotency_key"})
            return
        try:
            _state_revoke(key)
        except Exception as e:
            self._send_json(503, {"error": "state_store_unavailable", "reason": type(e).__name__})
            return
        with JOBS_LOCK:
            job["revoked"] = True
        self._send_json(200, {"job_id": job_id, "status": "revoked", "idempotency_key": key})

    # ⚠⚠⚥ **P1：取消（cancel）** —— 终止子进程 + 释放槽位（提案 §1.4）
    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/jobs/"):
            self._send_json(404, {"error": "not found"})
            return
        job_id = path[len("/jobs/"):]
        if not GUARD_CANCEL:
            # ⚠ 开关关 ⇒ 与 0.1 一致（未实现的方法由基类返回 501）
            self._send_json(501, {"error": "cancel_not_enabled", "protocol": "lb-task/0.1"})
            return
        if not self._authorize_control("DELETE", path, job_id):
            return
        with JOB_CANCEL_LOCK:
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job is None:
                    action = "missing"
                elif job.get("status") in ("succeeded", "failed", "cancelled"):
                    action = "terminal"
                    terminal = dict(job)
                else:
                    handle = PROCS.get(job_id)
                    claimed = bool(job.get("execution_claimed") or handle is not None)
                    CANCELLED.add(job_id)
                    if job.get("status") == "outcome_unknown":
                        action = "unknown"
                    else:
                        job["status"] = "cancel_requested"
                        job["exit_code"] = None
                        action = "request" if claimed else "never_started"
        if action == "missing":
            self._send_json(404, {"error": "job not found"})
            return
        if action == "terminal":
            if GUARD_PERSIST:
                try:
                    row = _state_get_idem(job_id, by_job_id=True)
                    terminal = _readback(row) if row else {}
                except Exception:
                    terminal = {}
            if terminal.get("status") not in ("succeeded", "failed", "cancelled") or (
                    terminal.get("status") == "cancelled" and not _valid_cancel_evidence(terminal)):
                self._send_json(503, {"job_id": job_id, "status": "outcome_unknown", "exit_code": None,
                                      "reason": "durable_terminal_not_verified"})
                return
            self._send_json(200, {key: terminal[key] for key in (
                "job_id", "status", "exit_code", "cancel_evidence", "direct_process_exit_code",
                "cancel_evidence_sha256", "idempotency_persisted") if key in terminal})
            return
        if action == "never_started":
            code, receipt = _complete_guarded_cancel(job_id, "never_started")
            self._send_json(code, receipt)
            return
        if action == "unknown":
            self._send_json(409, {"job_id": job_id, "status": "outcome_unknown",
                                  "exit_code": None, "reason": "exit_unconfirmed",
                                  "capacity_retained": True})
            return
        # Requests for owned executions are not terminal responses. The
        # executor owns confirmation and slot release, even if signal succeeds.
        _request_process_stop(handle)
        self._send_json(202, {"job_id": job_id, "status": "cancel_requested",
                              "exit_code": None, "capacity_release_policy": "after_exit_evidence"})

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

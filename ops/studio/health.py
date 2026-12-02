#!/usr/bin/env python3
"""Local, quiet health receipt; does not infer business success from HTTP health."""
from __future__ import annotations

import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from studio_config import DEFAULT_CONFIG, base_url, declared_port, loopback_url


# ⚠⚠⚥⚠▣ **鉴权材料在哪里** —— ⚠ **只报存在性与权限，绝不报值**
#:
#: ⚠ **omlx 的 admin key 落在 `~/.omlx/admin_api_key`**（⚠ 实测 2026-11-08：
#:   两台 studio 的这个文件与 `~/.omlx/settings.json` 的 `auth.api_key`
#:   **指纹完全一致** ⇒ 这个文件就是 `auth.api_key` 的落盘）
ADMIN_KEY_FILE = '.omlx/admin_api_key'

#: ⚠ **每机自持的节点身份**（⚠ **不进 git、不进 release** ⇒ 天然按机分）
NODE_ID_FILE = '.local/share/work-agent/node-id'


def _run_bounded(argv, timeout):
    """跑一个子进程，**到点就杀，杀完不回收**。

    ⚠⚠⚥⚠▣ **⚠ 这里原本是 `subprocess.run(..., timeout=)`** ——
      ⚠ **POSIX 上它在超时后调 `process.wait()`（无限等）**
      ⇒ ⇒ ⚠ **子进程卡在【不可中断】的 I/O 里时，父进程跟着一起挂死**
      ⇒ ⇒ ⚠ **⇒ 而这个文件跑在【每 15 分钟一次】的调度里**
      ⇒ ⇒ ⚠ **⇒ 一次挂死 ⇒ ⇒ 那条调度就永远卡住**
      ⇒ ⇒ ✅ **⇒ 改成【轮询 + 到点就杀 + 杀完不回收】**

    ⚠ **⚠ 这是一份【第二实现】**（⚠ 仓里的 `scripts/_bounded_read.py` 是第一份）
      ⇒ ⇒ ⚠ **⚠ 为什么不能直接用它**：⚠ **本文件会进 release 快照**
      （⚠ 跑在目标机上 ⇒ ⚠ **那个仓不一定存在**）⇒ ⇒ ⚠ **只能自带**
      ⇒ ⇒ ⚠ **两份实现不许分叉** ⇒ ⇒ ⚠ **判据必须【两个都钉住】**
    """
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    except Exception:
        return None, None
    deadline = time.time() + timeout
    while True:
        try:
            _wait = max(0.0005, min(0.2, deadline - time.time()))
            out, err = proc.communicate(timeout=_wait)
            return out, err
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
                return None, None



def health_endpoint(config_path: Path | None = None) -> str:
    endpoint = os.environ.get('WORK_AGENT_BACKEND_HEALTH_URL')
    if endpoint is None:
        endpoint = base_url(declared_port(config_path)) + '/v1/models'
    return loopback_url(endpoint, '/v1/models')


# ⚠⚠⚥⚠▣ **鉴权材料** —— ⚠ **只报存在性与权限，绝不报值**
def read_admin_key(home: Path | None = None):
    """读本机的 omlx admin key ⇒ **(key, source, mode)**。

    ⚠⚠⚥ **⚠ 绝不回显值**（⚠ 密钥只进 HTTP 头 ⇒ 不进 argv、不进日志、不进回执）
    ⚠⚠⚥ **⚠ 读不到就是读不到**（⚠ **不许折成「没设鉴权」** ⇒ 那是另一回事）
    ⚠ **口令文件应当是 600**（⚠ 回执里带 mode ⇒ 权限松了能被看见）
    """
    root = Path(home) if home is not None else Path.home()
    path = root / ADMIN_KEY_FILE
    try:
        raw = path.read_text(encoding='utf-8', errors='replace')
    except (OSError, ValueError):
        return None, 'ABSENT', None
    key = raw.strip()
    if not key:
        return None, 'EMPTY', None
    try:
        mode = oct(path.stat().st_mode & 0o777)
    except OSError:
        mode = None
    return key, 'FILE', mode


# ⚠⚠⚥⚠▣ **本机身份（node_id）** —— ⚠ **不许拿「配置里声明的」当「本机的」**
def resolve_node_id(config_path: Path | None = None, home: Path | None = None):
    """「这台机器是哪个节点」⇒ **(node_id, source, state)**。

    ⚠⚠⚥⚠▣ **⚠ 为什么不能直接用 `config/studio.json` 的 `node_id`**：
      ⚠ **那份配置随 release 下发到每一台机** ⇒ ⇒ **两台机读到的 `node_id` 一模一样**
      ⇒ ⇒ **回执就串机了**（⚠ 实测：两台 studio 的回执都写 `ai-infer-01`）
      ⇒ ⇒ ⚠ **所以「配置里声明的 id」只是【声明】，不是【本机身份】**

    ⚠⚠⚥ **⚠ 状态必须分三态**（⚠ §5.65 的纪律：⚠ **候选不是判定**）：
      · `PROVEN`   —— 来自**每机自持**的来源（环境变量 / 本机文件）⇒ 真能区分机器
      · `DECLARED` —— 来自随 release 下发的配置 ⇒ **区分不了机器**
      · `HOSTNAME` —— 兜底用本机主机名（⚠ 是这台机的事实，⚠ 但不是舰队节点身份）
    """
    root = Path(home) if home is not None else Path.home()
    env = os.environ.get('WORK_AGENT_NODE_ID')
    if env and env.strip():
        return env.strip(), 'ENV', 'PROVEN'
    try:
        raw = (root / NODE_ID_FILE).read_text(encoding='utf-8', errors='replace').strip()
    except (OSError, ValueError):
        raw = ''
    if raw:
        return raw, 'LOCAL_FILE', 'PROVEN'
    declared = ''
    try:
        data = json.loads(Path(config_path or DEFAULT_CONFIG).read_text())
        declared = str(data.get('node_id') or '').strip()
    except (OSError, ValueError, TypeError):
        declared = ''
    if declared:
        return declared, 'DECLARED_CONFIG', 'DECLARED'
    return platform.node() or 'unknown-host', 'HOSTNAME', 'HOSTNAME'


def probe_backend(endpoint: str, api_key: str | None = None) -> dict:
    """探后端 ⇒ **回执片段**。

    ⚠⚠⚥⚠▣ **⚠ 为什么要带鉴权**（⚠ **这是本文件最贵的一条实测**）：
      ⚠ **omlx 的 `auth.allow_unauthenticated_inference = False`**（⚠ 两台 studio 都实测过）
      ⇒ ⇒ **无鉴权探 `/v1/models` 必然得 401**
      ⇒ ⇒ **而 `HTTPError` 是 `URLError` 的子类** ⇒ ⇒ **旧代码那个
        `except (OSError, URLError): pass` 把 401 一起吞了**
      ⇒ ⇒ **⇒ 无论后端活没活，回执都写 `NOT_RUNNING_OR_UNREACHABLE`** ⇒ ⇒ **恒假阴性**
      （⚠ **实测：2026-11-08 两台 studio 的 omlx 都活着，回执却一直在说「不在」**）

    ⚠⚠⚥ **⚠ 401 与「连不上」必须分成不同的态**：
      ⚠ **收到 401 ⇒ 【服务器是活的】**（⚠ 这是被 401 证实的）
      ⇒ ⇒ **不许折成 `NOT_RUNNING_OR_UNREACHABLE`**（⚠ 那是把「要凭据」说成「不存在」）
    """
    request = urllib.request.Request(endpoint)
    if api_key:
        # ⚠ **密钥只进 HTTP 头**（⚠ 不进 argv ⇒ 不会出现在 `ps` 里）
        request.add_header('Authorization', 'Bearer ' + api_key)
    # ⚠⚠⚥ **⚠ 必须显式禁代理**（⚠ 本机 7890 代理会把「连不上」答成 502 ⇒ 假阳性）
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=3) as response:
            return {'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED',
                    'http_status': response.status}
    except urllib.error.HTTPError as exc:
        # ⚠⚠⚥ **⚠ 必须排在 `URLError` 之前**（⚠ `HTTPError` 是它的子类 ⇒ 顺序反了就吞掉）
        code = int(getattr(exc, 'code', 0) or 0)
        if code in (401, 403):
            return {'status': 'REACHABLE_AUTH_REQUIRED', 'http_status': code}
        return {'status': 'REACHABLE_BUT_REFUSED', 'http_status': code}
    except (OSError, urllib.error.URLError):
        return {'status': 'NOT_RUNNING_OR_UNREACHABLE', 'http_status': None}


def backup_status(path, now=None, runner=None):
    """有界读取已有回执；新鲜仅代表自报时间，不证明第二物理主机。"""
    reader = r'''
import json, os, stat, sys
def read():
    try:
        fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                return {'read_status': 'INVALID_BACKUP_RECEIPT'}
            if info.st_size > 65536:
                return {'read_status': 'INVALID_BACKUP_RECEIPT'}
            raw = stream.read(65537)
            after = os.fstat(stream.fileno())
            if len(raw) > 65536 or (info.st_size, info.st_mtime_ns, info.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                return {'read_status': 'INVALID_BACKUP_RECEIPT'}
        observed = json.loads(raw)
        if not isinstance(observed, dict):
            return {'read_status': 'INVALID_BACKUP_RECEIPT'}
        stamp = observed.get('observed_at')
        if not isinstance(stamp, str) or len(stamp) > 80:
            stamp = None
        restore = observed.get('restore_drill')
        if restore not in ('NOT_RUN', 'PASS_CONFIG_FILES_TO_ISOLATED_DIRECTORY', 'PASS', 'FAILED'):
            restore = 'UNKNOWN'
        return {'read_status': 'READ', 'observed_at': stamp, 'restore_drill': restore}
    except FileNotFoundError:
        return {'read_status': 'MISSING_BACKUP_RECEIPT'}
    except (ValueError, UnicodeError):
        return {'read_status': 'INVALID_BACKUP_RECEIPT'}
    except OSError:
        return {'read_status': 'UNREADABLE_BACKUP_RECEIPT'}
print(json.dumps(read()))
'''
    run = runner or _run_bounded
    out, _ = run([sys.executable, '-B', '-c', reader, str(path)], 5)
    result = {'status': 'UNREADABLE_OR_TIMEOUT_BACKUP_RECEIPT', 'restore_drill': 'UNKNOWN',
              'evidence': 'RECEIPT_SELF_REPORT_ONLY',
              'physical_failure_domain': 'UNPROVEN', 'source_identity': 'UNKNOWN',
              'coverage_completeness': 'UNKNOWN',
              'scope': 'allowlisted configuration; not full machine or offsite backup'}
    if out is None:
        return result
    try:
        observed = json.loads(out)
        if not isinstance(observed, dict):
            return result
        if observed.get('read_status') != 'READ':
            result['status'] = observed.get('read_status', result['status'])
            return result
        result['restore_drill'] = observed.get('restore_drill', 'UNKNOWN')
        stamp = observed['observed_at']
        moment = dt.datetime.fromisoformat(stamp)
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError('timezone missing')
        age = ((now or dt.datetime.now(dt.timezone.utc)) - moment).total_seconds()
        result.update(observed_at=stamp, age_seconds=round(age))
        result['status'] = ('FUTURE_BACKUP_RECEIPT' if age < 0 else
                            'STALE_CONFIG_BACKUP' if age > 172800 else
                            'RECENT_BACKUP_RECEIPT_UNVERIFIED')
    except (ValueError, TypeError, KeyError, OverflowError):
        result['status'] = 'INVALID_BACKUP_TIME'
    return result




def main() -> int:
    endpoint = health_endpoint()
    home = Path.home()
    state = Path(os.environ.get('WORK_AGENT_STATE_ROOT', home / 'Library/Application Support/WorkAgent'))
    state.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(home)
    # ⚠⚠⚥ **⚠ 探针必须带鉴权**（⚠ 不带 ⇒ 必然 401 ⇒ 必然假阴性）
    #   ⚠ **密钥只进 HTTP 头**（⚠ 不进 argv ⇒ 不会出现在 `ps` 里）
    #   ⚠ **回执里只报【有没有】与【权限】**（⚠ **绝不回显值**）
    api_key, key_source, key_mode = read_admin_key(home)
    service = probe_backend(endpoint, api_key)
    service['auth'] = {'attempted': bool(api_key), 'key_present': bool(api_key),
                        'key_source': key_source, 'key_file_mode': key_mode}
    if service['http_status'] in (401, 403):
        # ⚠⚠⚥ **⚠ 401 区分两种情况**（⚠ **不许折**）：
        #   ⚠ 有 key 却被拒 ⇒ **key 过期/不对**（⇒ 要轮换）
        #   ⚠ 没 key ⇒ **本机没配凭据**（⇒ 要落凭据）
        service['status'] = ('REACHABLE_AUTH_REJECTED' if api_key
                             else 'REACHABLE_AUTH_REQUIRED')
        service['auth']['outcome'] = 'KEY_REJECTED' if api_key else 'NO_KEY_AVAILABLE'
    # ⚠⚠⚥ **⚠ 这一行原本是 `subprocess.run(..., timeout=10)`**
    #   ⚠ **POSIX 陷阱**：⚠ 超时后 `process.wait()` ⇒ **无限等**
    #   ⇒ ⇒ ⚠ **而这里跑在【每 15 分钟一次】的调度里** ⇒ ⇒ **一次挂死就永远卡住**
    #   ⇒ ⇒ ✅ **⇒ 改成有界执行**（⚠ 语义不变：⚠ 退出码 0 ＋ 输出）
    _pmset_out, _pmset_err = _run_bounded(['/usr/bin/pmset', '-g', 'custom'], 10)
    # ⚠⚠⚥ **⚠ 语义对齐**：⚠ 原先那行是 `text=True` ⇒ ⇒ **stdout 是 str**
    #   ⇒ ⇒ ⚠ **⇒ 解码**（⚠ 不解码 ⇒ ⇒ 回执 JSON 里会混进 bytes ⇒ ⇒ **序列化炸**）
    #   ⇒ ⇒ ⚠ **⇒ 超时 ⇒ ⇒ 退出码非 0 ＋ 空输出**（⚠ 与原版的超时行为一致）
    pmset = subprocess.CompletedProcess(
        ['/usr/bin/pmset', '-g', 'custom'], 0 if _pmset_out is not None else 1,
        (_pmset_out or b'').decode('utf-8', 'replace'),
        (_pmset_err or b'').decode('utf-8', 'replace'))
    backup = backup_status(home / '.local/share/work-agent/second-host-backup.json')
    # ⚠⚠⚥⚠▣ **⚠ 本机身份不许硬编码**（⚠ 硬编码 `ai-infer-01` ⇒ **两台 studio 的回执串机**）
    #   ⚠ **解析链**（⚠ 每机自持优先 ⇒ 真能区分机器）：
    #     `WORK_AGENT_NODE_ID` 环境变量 → `~/.local/share/work-agent/node-id`
    #     → `config/studio.json` 的 `node_id`（⚠ **只是声明**）→ 主机名
    node_id, node_source, node_state = resolve_node_id()
    identity = {'node_id': node_id, 'node_id_source': node_source,
                'node_id_state': node_state}
    if node_state == 'DECLARED':
        # ⚠⚠⚥ **⚠ 声明的 id 区分不了机器**（⚠ 那份配置随 release 下发到每台机）
        #   ⚠ ⇒ **要真能区分 ⇒ 落一个每机自持的 node-id 文件**
        hostname = platform.node() or ''
        identity['node_id_conflict'] = bool(hostname) and hostname != node_id
        identity['node_id_hint'] = ('声明的 id 与本机主机名不同 ⇒ '
                                    '多台机会共用这一个 id ⇒ 落 %s' % NODE_ID_FILE)
    result = {
        'schema': 'work-agent.node-health/v1',
        'node_id': node_id,
        'identity': identity,
        'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'node': {'free_bytes': disk.free, 'free_fraction': round(disk.free / disk.total, 4),
                 'status': 'OK' if disk.free / disk.total >= 0.2 else 'LOW_DISK'},
        'service': service,
        'data': backup,
        'outcome': {'status': 'NOT_MEASURED'},
        'power_policy': pmset.stdout.strip(),
    }
    temporary = state / 'health-latest.tmp'
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(state / 'health-latest.json')
    print(json.dumps({'node_id': result['node_id'], 'observed_at': result['observed_at'],
                      'node': result['node']['status'], 'service': service['status'],
                      'node_id_state': node_state}))
    return 0 if result['node']['status'] == 'OK' else 1


if __name__ == '__main__':
    raise SystemExit(main())

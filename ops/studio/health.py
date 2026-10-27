#!/usr/bin/env python3
"""Local, quiet health receipt; does not infer business success from HTTP health."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from studio_config import base_url, declared_port, loopback_url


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


def main() -> int:
    endpoint = health_endpoint()
    home = Path.home()
    state = Path(os.environ.get('WORK_AGENT_STATE_ROOT', home / 'Library/Application Support/WorkAgent'))
    state.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(home)
    service = {'status': 'NOT_RUNNING_OR_UNREACHABLE', 'http_status': None}
    # Physical backend only. This probe does not invoke generation or cloud fallback.
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(endpoint, timeout=3) as response:
            service = {'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED', 'http_status': response.status}
    except (OSError, urllib.error.URLError):
        pass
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
    backup = {'status': 'LOCAL_SNAPSHOT_ONLY_SECOND_HOST_NOT_VERIFIED'}
    backup_receipt = home / '.local/share/work-agent/second-host-backup.json'
    if backup_receipt.is_file():
        observed = json.loads(backup_receipt.read_text())
        backup_time = dt.datetime.fromisoformat(observed['observed_at'])
        age = (dt.datetime.now(dt.timezone.utc) - backup_time).total_seconds()
        backup = {'status': 'SECOND_HOST_CONFIG_VERIFIED' if 0 <= age <= 172800 else 'STALE_CONFIG_BACKUP',
                  'observed_at': observed['observed_at'], 'age_seconds': round(age),
                  'restore_drill': observed.get('restore_drill', 'NOT_RUN'),
                  'scope': 'allowlisted configuration; not full machine or offsite backup'}
    result = {
        'schema': 'work-agent.node-health/v1',
        'node_id': 'ai-infer-01',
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
                      'node': result['node']['status'], 'service': service['status']}))
    return 0 if result['node']['status'] == 'OK' else 1


if __name__ == '__main__':
    raise SystemExit(main())

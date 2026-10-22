#!/usr/bin/env python3
"""Local, quiet health receipt; does not infer business success from HTTP health."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from studio_config import base_url, declared_port, loopback_url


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
    pmset = subprocess.run(['/usr/bin/pmset', '-g', 'custom'], check=False, capture_output=True, text=True, timeout=10)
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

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


def main() -> int:
    home = Path.home()
    state = Path(os.environ.get('WORK_AGENT_STATE_ROOT', home / 'Library/Application Support/WorkAgent'))
    state.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(home)
    service = {'status': 'NOT_RUNNING_OR_UNREACHABLE', 'http_status': None}
    # Physical backend only. This probe does not invoke generation or cloud fallback.
    endpoint = os.environ.get('WORK_AGENT_BACKEND_HEALTH_URL', 'http://127.0.0.1:18080/v1/models')
    if not endpoint.startswith('http://127.0.0.1:'):
        raise SystemExit('Health probe is restricted to loopback')
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(endpoint, timeout=3) as response:
            service = {'status': 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED', 'http_status': response.status}
    except (OSError, urllib.error.URLError):
        pass
    pmset = subprocess.run(['/usr/bin/pmset', '-g', 'custom'], capture_output=True, text=True, timeout=10)
    result = {
        'schema': 'work-agent.node-health/v1',
        'node_id': 'ai-infer-01',
        'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'node': {'free_bytes': disk.free, 'free_fraction': round(disk.free / disk.total, 4),
                 'status': 'OK' if disk.free / disk.total >= 0.2 else 'LOW_DISK'},
        'service': service,
        'data': {'backup_status': 'LOCAL_SNAPSHOT_ONLY_OFFSITE_NOT_VERIFIED'},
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

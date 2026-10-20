#!/bin/bash
# 在 mini 上拉取 Studio 的白名单配置快照；追加复制，不传播删除。
set -euo pipefail
studio_target=${WORK_AGENT_STUDIO_SSH:-studio}
backup_root=${WORK_AGENT_STUDIO_BACKUP_ROOT:-"$HOME/Backups/studio-work-agent"}
mkdir -p "$backup_root"
chmod 700 "$backup_root"
rsync -a --ignore-existing -e 'ssh -o BatchMode=yes -o ConnectTimeout=12' \
  "$studio_target:.local/share/work-agent/config-snapshots/" "$backup_root/"
python3 - "$backup_root" <<'PY'
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
root = Path(sys.argv[1])
verified = []
for receipt_path in sorted(root.glob('*.receipt.json')):
    receipt = json.loads(receipt_path.read_text())
    name = receipt['archive']
    if Path(name).name != name:
        raise SystemExit('Invalid archive name')
    archive = root / name
    if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != receipt['sha256']:
        raise SystemExit('BACKUP_DIGEST_MISMATCH')
    verified.append(name)
if not verified:
    raise SystemExit('NO_CONFIG_SNAPSHOTS')
result = {'schema': 'work-agent.backup/v1', 'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
          'scope': 'second physical host; allowlisted configuration only',
          'verified_archive_count': len(verified), 'latest_archive': verified[-1],
          'restore_drill': 'NOT_RUN', 'retention_cleanup': 'DISABLED'}
(root / 'last-sync.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
PY

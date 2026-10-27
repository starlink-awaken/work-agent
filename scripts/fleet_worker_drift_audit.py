#!/usr/bin/env python3
"""**节点上跑的那份 worker —— 仓里修好的那份，到了没有**（只读 · §5.124）。

⚠⚠⚥⚠▣ **这一波问的是「仓里修好的东西，下发到节点上了吗」** ——

⚠ **§5.119 在仓内修掉了 5 处 POSIX 陷阱**（⚠ 含 `services/lb-worker/app.py` 那 1 处）
⚠ **⇒ ⇒ 而 §5.119 记的是【仓里那份】的债**
⚠ **⇒ ⇒ ⚠ 而节点上跑的那份，⚠ 没有任何人核对过**

⚠⚠⚥ **⚠ 实测（2026-10-27 · 经 MBP 中转 · `measured_from 2026-10-27T14:45Z`）** ——
⚠ **bot-01…04 上 `/opt/lb-worker/app.py` 的 sha256 全部一致**（⚠ 同一次部署）
⚠ **⇒ ⇒ 而它与仓里那份【不同】**
⚠ **⇒ ⇒ ⚠ 而节点那份里【有 1 处 `subprocess.run(timeout=)`】**（⚠ POSIX 陷阱）
⚠ **⇒ ⇒ ⚠ 仓里那份是【零处】**（⚠ §5.119 把它换成了自管超时的 `_run_bounded`）
⚠ **⇒ ⇒ ⚠ 函数级对拍：⚠ 节点那份【只缺 `_run_bounded`】，⚠ 其余 6 个函数与仓里一致**
⚠ **⇒ ⇒ ⚠ 那处陷阱在 `execute_job_async`（⚠ 执行派工作业的那个函数）⇒ ⇒ 它是【活的】**

⚠⚠⚥⚠▣ **⚠ 而且「按单元名认机器」是错的** ——
⚠ **⚠ `worker.service` 这个名字在舰队里【指两个不同的东西】**：
⚠ **① bot-01…04 上**＝ `LocalBrain lb-task/0.1 Worker Daemon`（⚠ `/usr/bin/python3 /opt/lb-worker/app.py`）
⚠ **② vm-browser-01 上**＝ `uvicorn app:app --app-dir /opt/worker`（⚠ **浏览器服务**）
⇒ ⇒ ⚠ **所以判据必须按【单元文件的内容】认，⚠ 不能按【名字】认**

⚠⚠⚥⚠▣ **⚠ 危害要单独说（推广规则第三百零二版）** ——
⚠ **⚠ 现在还踩不到**：⚠ **零工单**（⚠ 那条路径没被真实流量压过）
⚠ **⇒ ⇒ ⚠ 风险在【第一次派工】—— 而 #22（bot 池接不接派工目标）正要撞上它**
⚠ **⇒ ⇒ ⚠ 而「节点上那份是不是仓里那份」这件事，⚠ 没有任何判据知道**

⚠⚠⚥⚠▣ **⚠ 所以这一波要产出的是【看得见】，不是【下发】** ——
⚠ **① 节点清单【自动发现】**（⚠ 从 `config/machine-anchors.json` 的 `domain` 取，⚠ 不写死 IP）
⚠ **② 【按单元内容】认它是不是仓里那个 worker**（⚠ 字节比对，⚠ 不按名字）
⚠ **③ 是同一个 ⇒ 才比代码**：⚠ 仓里那份 ↔ 节点那份逐文件对账（⚠ 映射【从下发脚本里读】）
⚠ **④ 节点上那份，用【仓内同一份】形状判据扫**（⚠ ⇒ ⇒ 节点上的债第一次被看见）
⚠ **⑤ 三态分开**：**读到了 / 那个文件没有 / 连不上**（⚠ 读不到 ≠ 没有）

**只读**：远端只跑 `sha256sum` / `wc` / `base64` / `systemctl show|is-active` / `ss -ltn`。
**不写远端、不重启服务、不改单元、不下发任何东西。**
⚠ **⚠ 本地为了做形状判定会落一个临时文件（⚠ 用完即删 · ⚠ 合同测试断言不留残迹）。**

⚠⚠⚥⚠▣ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ CI 上的真闸是合同测试**

⚠⚠⚥⚠▣ **⚠ 通道**：⚠ **mini 到 `192.168.77.0/24` 不通** ⇒ ⇒ **必须经 MBP 中转**
⚠ **⇒ ⇒ `--peer` ＝ 中转机（⚠ 默认 `mbp`）**，⚠ 私钥在中转机上展开（⚠ 默认 `~/.ssh/id_ed25519_um870`）

用法：
    python3 scripts/fleet_worker_drift_audit.py --peer mbp
    python3 scripts/fleet_worker_drift_audit.py --peer mbp --json
    python3 scripts/fleet_worker_drift_audit.py --nodes bot-01,bot-02
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源（⚠ 不许用 subprocess.run）

# ⚠⚠⚥⚠▣ **⚠ 形状判定【复用】仓内契约测试那一份**（⚠ 唯一实现不许复制）——
# ⚠ **⇒ ⇒ 节点上那份，用的是【仓内同一个尺子】**
from test_bounded_subprocess_contract import (  # noqa: E402
    _run_call_sites,
    _communicate_timeout_outside_bounded,
)

#: ⚠ **锚点表**（⚠ 节点清单的唯一真源 · ⚠ 可注入 ⇒ 夹具可测）
DEFAULT_ANCHORS = 'config/machine-anchors.json'

#: ⚠ **下发脚本**（⚠ 部署映射的唯一真源 · ⚠ 可注入 ⇒ 夹具可测）
DEFAULT_PROVISIONER = 'scripts/fleet/provision-workers.sh'

#: ⚠ **要审的域**（⚠ 从锚点表里取的 · ⚠ 单位实验网）
TARGET_DOMAIN = 'work_lab'

#: ⚠ **中转机**（⚠ mini 到实验网不通 ⇒ 必须中转）
DEFAULT_PEER = 'mbp'

#: ⚠ **中转机上的私钥**（⚠ §5.39 实测：实验网用 um870 key）
DEFAULT_IDENTITY = '~/.ssh/id_ed25519_um870'

#: ⚠ **远端只读采集片段**（⚠ POSIX sh · ⚠ 只读）
#: ⚠ ⚠ **`__APP_PATH__` 是占位符**（⚠ 由【仓里那份单元】的 `ExecStart=` 推出来）
REMOTE_SNIPPET = r'''
set -u
app="__APP_PATH__"
unit="__UNIT_PATH__"
if [ -f "$app" ]; then
  printf 'app_sha256 %s\n' "$(sha256sum "$app" | cut -d" " -f1)"
  printf 'app_bytes %s\n' "$(wc -c < "$app" | tr -d " ")"
  printf 'app_b64 %s\n' "$(base64 -w0 "$app" 2>/dev/null || echo UNAVAILABLE)"
else
  printf 'app_sha256 -\n'
  printf 'app_bytes -\n'
  printf 'app_b64 -\n'
fi
if [ -f "$unit" ]; then
  printf 'unit_sha256 %s\n' "$(sha256sum "$unit" | cut -d" " -f1)"
  printf 'unit_b64 %s\n' "$(base64 -w0 "$unit" 2>/dev/null || echo UNAVAILABLE)"
else
  printf 'unit_sha256 -\n'
  printf 'unit_b64 -\n'
fi
printf 'unit_state %s\n' "$([ -f "$unit" ] && systemctl is-active __UNIT_NAME__ 2>/dev/null)"
printf 'port_listening %s\n' "$( (ss -ltn 2>/dev/null || netstat -ltn 2>/dev/null) | grep -c ":8080" || true)"
'''

#: ⚠ **远端片段的输出上限**（⚠ 有界读 · ⚠ 超过就是「不可判」）
MAX_REMOTE_BYTES = 4 * 1024 * 1024

#: ⚠ **单元里 `ExecStart=` 的解析**（⚠ 取【脚本】那一段，⚠ 解释器不算）
_EXEC_START_RE = re.compile(r'^ExecStart=(.*)$', re.M)


# ══════════════════════════════════════════════════════════════
#  ① 节点清单（⚠ 自动发现）
# ══════════════════════════════════════════════════════════════

def read_text(path):
    """⇒ 读一个文本文件（⚠ 读不到 ⇒ 抛异常 ⇒ 调用方判「不可判」）。"""
    with open(path, 'r', encoding='utf-8') as fh:
        return fh.read()


def read_anchors(path):
    """⇒ 锚点表（⚠ 读不到 ⇒ `None` ⇒ 不可判）。"""
    try:
        data = json.loads(read_text(path))
    except Exception:
        return None
    anchors = data.get('anchors') if isinstance(data, dict) else None
    if not isinstance(anchors, list):
        return None
    return anchors


def target_nodes(anchors, domain=TARGET_DOMAIN):
    """⇒ 要审的节点（⚠ **从锚点表自动发现** · ⚠ 不写死 IP）。"""
    out = []
    for anchor in anchors or []:
        if not isinstance(anchor, dict):
            continue
        if anchor.get('domain') != domain:
            continue
        endpoints = anchor.get('endpoints') or {}
        primary = endpoints.get('primary')
        if not primary or not re.match(r'^\d{1,3}(\.\d{1,3}){3}$', str(primary)):
            continue
        out.append({
            'anchor_id': anchor.get('anchor_id'),
            'fleet_name': anchor.get('fleet_name'),
            'ip': str(primary),
        })
    return out


# ══════════════════════════════════════════════════════════════
#  ② 部署映射（⚠ 从下发脚本里读）
# ══════════════════════════════════════════════════════════════

_SCP_RE = re.compile(r'scp\s+(\S+)\s+\S+:/tmp/([A-Za-z0-9._-]+)')
_CP_RE = re.compile(r'cp\s+"?/tmp/([A-Za-z0-9._-]+)"?\s+(\S+)')


def deploy_map(provisioner_path):
    """⇒ 下发脚本里声明的「仓里哪份 ⇒ 节点上哪个路径」。

    ⚠⚠⚥⚠▣ **⚠ 为什么从下发脚本里读** ——
    ⚠ **⚠ 映射就是那个脚本写下的**（⚠ `scp <仓内路径> …:/tmp/x` ＋ `cp /tmp/x <节点路径>`）
    ⚠ **⇒ ⇒ 不许在判据里复制一份**（⚠ 那份映射会腐 —— §5.118 的教训）
    ⚠ **⇒ ⇒ 而且下发脚本改了部署目标，⚠ 判据自动跟着改**
    """
    try:
        text = read_text(provisioner_path)
    except Exception:
        return None
    repo_by_staging = {}
    for match in _SCP_RE.finditer(text):
        repo_by_staging[match.group(2)] = match.group(1)
    dest_by_staging = {}
    for match in _CP_RE.finditer(text):
        dest_by_staging[match.group(1)] = match.group(2)
    files = []
    for staging in sorted(set(repo_by_staging) & set(dest_by_staging)):
        files.append({
            'staging': staging,
            'repo_path': repo_by_staging[staging],
            'node_path': dest_by_staging[staging],
        })
    return {'files': files,
            'repo_dir': (os.path.dirname(files[0]['repo_path'])
                         if files else None),
            'node_dir': (os.path.dirname(files[0]['node_path'])
                         if files else None)}


def exec_start_target(unit_text):
    """⇒ 单元里 `ExecStart=` 指向的**那个脚本**（⚠ 解释器不算）。

    ⚠⚠⚥⚠▣ **⚠ 为什么从【单元文件的内容】里取，而不是从【进程】里取** ——
    ⚠ **⚠ 单元名在舰队里撞形**（⚠ `worker.service` 指两个不同的东西）
    ⇒ ⇒ **⇒ 路径必须跟着【内容】走**
    """
    if not unit_text:
        return None
    match = _EXEC_START_RE.search(unit_text)
    if not match:
        return None
    argv = match.group(1).strip().split()
    if not argv:
        return None
    # ⚠ 第一个是解释器 ⇒ 脚本是第二个；⚠ 若只有一个 ⇒ 它自己就是脚本
    candidate = argv[1] if len(argv) > 1 else argv[0]
    if candidate.startswith('-'):
        return None
    if '/' not in candidate:
        # ⚠ 像 `app:app`（⚠ uvicorn 那种）⇒ ⚠ 不是一个路径 ⇒ ⚠ 不可判
        return None
    return candidate


# ══════════════════════════════════════════════════════════════
#  ③ 远端只读采集
# ══════════════════════════════════════════════════════════════

def default_runner(peer, ip, snippet, identity, timeout):
    """⇒ 真实通道（⚠ 经中转机两跳 · ⚠ 全程只读 · ⚠ 有界）。"""
    cmd = [
        'ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
        peer,
        'ssh -T -o BatchMode=yes -o StrictHostKeyChecking=accept-new '
        '-o ConnectTimeout=5 -i %s root@%s bash -s' % (identity, ip),
    ]
    return _br.run_compat(cmd, input=snippet, capture_output=True,
                          text=True, check=False, timeout=timeout)


def collect_node(peer, ip, snippet, runner, identity, timeout):
    """⇒ 一个节点的只读采集（⚠ **三态分开**：读到 / 那个文件没有 / 连不上）。"""
    blank = {'app_sha256': None, 'app_bytes': None, 'app_b64': None,
             'unit_sha256': None, 'unit_b64': None, 'unit_state': None,
             'port_listening': None, 'remote_returncode': None}
    try:
        proc = runner(peer, ip, snippet, identity, timeout)
    except Exception as exc:
        out = dict(blank)
        out.update({'state': 'UNREACHABLE', 'detail': str(exc)[:200]})
        return out
    stdout = proc.stdout or ''
    if proc.returncode != 0:
        # ⚠⚠⚥ **⚠ 远端命令没成功 ⇒ ⇒ 这一台的读数【不可信】**
        # ⚠ **⚠ 不是「读到了但没漂移」⇒ ⇒ 一律报「连不上」**
        out = dict(blank)
        out.update({'state': 'UNREACHABLE',
                    'detail': ((proc.stderr or '').strip()
                               or ('远端退出码 %s' % proc.returncode))[:200],
                    'remote_returncode': proc.returncode})
        return out
    if len(stdout) > MAX_REMOTE_BYTES:
        out = dict(blank)
        out.update({'state': 'UNREACHABLE', 'detail': '远端输出超过上限'})
        return out
    out = dict(blank)
    out.update({'state': 'READ', 'detail': None,
                'remote_returncode': proc.returncode})
    for line in stdout.splitlines():
        key, _, value = line.partition(' ')
        value = value.strip()
        if key == 'app_sha256':
            out['app_sha256'] = None if value == '-' else value
        elif key == 'app_bytes':
            out['app_bytes'] = _maybe_int(value)
        elif key == 'app_b64':
            out['app_b64'] = None if value in ('-', 'UNAVAILABLE') else value
        elif key == 'unit_sha256':
            out['unit_sha256'] = None if value == '-' else value
        elif key == 'unit_b64':
            out['unit_b64'] = None if value in ('-', 'UNAVAILABLE') else value
        elif key == 'unit_state':
            out['unit_state'] = (None if (not value or value == '-'
                                  or value.lower() == 'unknown')
                                 else value)
        elif key == 'port_listening':
            out['port_listening'] = value not in ('0', '', '-')
    return out


# ══════════════════════════════════════════════════════════════
#  ④ 形状判定（⚠ 复用仓内那一份）
# ══════════════════════════════════════════════════════════════

def shape_sites_of_source(source):
    """⇒ 一段源码里的禁形（⚠ 用仓内同一把尺子）。

    ⚠⚠⚥⚠▣ **⚠ 为什么落一个临时文件** ——
    ⚠ **⚠ 仓内那份判据的入口是【路径】**（⚠ `_run_call_sites(path)`）
    ⚠ **⇒ ⇒ 复用它就得给它一个文件**
    ⚠ **⇒ ⇒ ⚠ 用完即删（⚠ 合同测试断言不留残迹）**
    """
    tmpdir = tempfile.mkdtemp(prefix='wa-fleet-shape-')
    try:
        path = Path(tmpdir) / 'copy.py'
        path.write_bytes(source)
        runs = _run_call_sites(str(path))
        comms = _communicate_timeout_outside_bounded(str(path))
        sites = []
        for lineno, what in runs:
            sites.append({'lineno': lineno, 'shape': what,
                          'posix_trap': '(timeout=)' in what})
        for lineno, func in comms:
            sites.append({
                'lineno': lineno,
                'shape': 'Popen().communicate(timeout=)［在 `%s` 里］' % func,
                'posix_trap': True,
            })
        sites.sort(key=lambda s: s['lineno'])
        return sites
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _maybe_int(value):
    """⇒ 一个整数读数（⚠ 空 / 坏值 ⇒ 【不可判】，⚠ 不是 0）。"""
    if value in (None, '', '-'):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _tri(value):
    """⇒ 三态的显示（⚠ 不可判不许显示成「否」）。"""
    if value is None:
        return '⚠ 不可判'
    return '是' if value else '否'


def _num(value):
    """⇒ 一个计数的显示（⚠ 不可判不许显示成 0）。"""
    return '⚠ 不可判' if value is None else str(value)


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _b64_to_bytes(value):
    if not value:
        return None
    try:
        return base64.b64decode(value, validate=False)
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════
#  ⑤ 审计
# ══════════════════════════════════════════════════════════════

def audit(root=ROOT, anchors_path=None, provisioner_path=None, peer=None,
          identity=None, timeout=60, nodes=None, runner=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    anchors_path = anchors_path or str(root / DEFAULT_ANCHORS)
    provisioner_path = provisioner_path or str(root / DEFAULT_PROVISIONER)
    peer = peer or DEFAULT_PEER
    identity = identity or DEFAULT_IDENTITY

    anchors = read_anchors(anchors_path)
    mapping = deploy_map(provisioner_path)
    target = target_nodes(anchors)
    if nodes:
        wanted = set(nodes)
        target = [n for n in target
                  if n['anchor_id'] in wanted or n['fleet_name'] in wanted]

    # ⚠⚠⚥ **⚠ 显式分类**（⚠ 不许「最后一个非 .py 就是单元」——
    # ⚠ **⚠ 那是静态假定 ⇒ ⇒ 下发脚本多一个文件就会静默认错**）
    code_items = []
    unit_items = []
    if mapping and mapping['files']:
        for item in mapping['files']:
            if item['repo_path'].endswith('.py'):
                code_items.append(item)
            elif item['repo_path'].endswith('.service'):
                unit_items.append(item)
    app_file = code_items[0] if code_items else None
    unit_file = unit_items[0] if unit_items else None

    # ⚠ **仓里那份**（⚠ app.py ＋ 单元文件）
    repo_source = None
    repo_sites = []
    repo_sha = None
    if app_file:
        candidate = root / app_file['repo_path']
        if candidate.is_file():
            repo_source = candidate.read_bytes()
            repo_sha = _sha256_bytes(repo_source)
            repo_sites = shape_sites_of_source(repo_source)
    repo_unit_bytes = None
    repo_unit_sha = None
    if unit_file:
        candidate = root / unit_file['repo_path']
        if candidate.is_file():
            repo_unit_bytes = candidate.read_bytes()
            repo_unit_sha = _sha256_bytes(repo_unit_bytes)
    # ⚠⚠⚥⚠▣ **⚠ 节点上那个脚本路径【跟着仓里那份单元走】**
    # ⚠ **⚠ 不按单元【名字】认（⚠ 名字在舰队里撞形）**
    app_node_path = exec_start_target(
        repo_unit_bytes.decode('utf-8', 'replace')
        if repo_unit_bytes else None)
    if app_node_path is None and app_file:
        app_node_path = app_file['node_path']
    # ⚠⚠⚥⚠▣ **⚠ 节点上那个单元的路径【从下发脚本推】**（⚠ 不许写死）
    unit_node_path = unit_file['node_path'] if unit_file else None
    unit_name = Path(unit_node_path).name if unit_node_path else None

    runner = runner or default_runner
    identity_arg = os.path.expanduser(identity)
    snippet = REMOTE_SNIPPET.replace(
        '__APP_PATH__', app_node_path or '/nonexistent')
    snippet = snippet.replace(
        '__UNIT_PATH__', unit_node_path or '/nonexistent')
    snippet = snippet.replace(
        '__UNIT_NAME__', unit_name or 'nonexistent.service')

    results = []
    for node in target:
        collected = collect_node(peer, node['ip'], snippet, runner,
                                 identity_arg, timeout)
        entry = dict(node)
        entry.update(collected)
        entry['app_repo_path'] = app_file['repo_path'] if app_file else None
        entry['app_node_path'] = app_node_path
        entry['unit_repo_path'] = unit_file['repo_path'] if unit_file else None
        entry['repo_app_sha256'] = repo_sha
        entry['repo_unit_sha256'] = repo_unit_sha

        node_unit_bytes = _b64_to_bytes(collected.get('unit_b64'))
        entry['node_unit_exec_start'] = exec_start_target(
            node_unit_bytes.decode('utf-8', 'replace')
            if node_unit_bytes else None)
        # ⚠⚠⚥⚠▣ **⚠ ① 它是不是【仓里那个】worker？（⚠ 按内容，不按名字）**
        if collected['unit_sha256'] is None or repo_unit_sha is None:
            entry['unit_matches_repo'] = None
            entry['same_worker'] = None
        else:
            entry['unit_matches_repo'] = (
                collected['unit_sha256'] == repo_unit_sha)
            entry['same_worker'] = entry['unit_matches_repo']
        # ⚠⚠⚥⚠▣ **⚠ ② 同一个 ⇒ 才比代码**
        if entry['same_worker'] is True:
            entry['app_matches_repo'] = (
                None if (collected['app_sha256'] is None or repo_sha is None)
                else collected['app_sha256'] == repo_sha)
        else:
            # ⚠⚠⚥ **⚠ 不是同一个 ⇒ ⇒ 这一问【不适用】⇒ ⇒ 不是「没有漂移」**
            entry['app_matches_repo'] = None

        node_source = _b64_to_bytes(collected.get('app_b64'))
        node_sites = []
        if node_source is not None:
            node_sites = shape_sites_of_source(node_source)
        entry['node_trap_sites'] = node_sites
        entry['repo_trap_sites'] = repo_sites
        entry['node_source_sha256'] = (_sha256_bytes(node_source)
                                       if node_source is not None else None)
        repo_counts = {}
        for site in repo_sites:
            repo_counts[site['shape']] = repo_counts.get(site['shape'], 0) + 1
        node_counts = {}
        for site in node_sites:
            node_counts[site['shape']] = node_counts.get(site['shape'], 0) + 1
        extra = {k: v for k, v in node_counts.items()
                 if v > repo_counts.get(k, 0)}
        entry['trap_only_on_node'] = sorted(extra)
        entry['trap_only_on_node_count'] = sum(extra.values())
        # ⚠⚠⚥ **⚠ ③ 那个 worker 在不在跑（⚠ 且【是仓里那个】）**
        if collected['state'] != 'READ':
            entry['worker_live'] = None
        elif entry['same_worker'] is None:
            # ⚠⚠⚥ **⚠ 单元读不到 ⇒ ⇒ 「是不是仓里那个」不可判**
            # ⚠ **⇒ ⇒ 「在不在跑」也不可判（⚠ 不是 False）**
            entry['worker_live'] = None
        elif entry['same_worker'] is False:
            entry['worker_live'] = False
        else:
            entry['worker_live'] = bool(
                collected['unit_state'] == 'active'
                and collected['port_listening'])
        results.append(entry)

    read_nodes = [r for r in results if r['state'] == 'READ']
    stale = [r for r in read_nodes if r['app_matches_repo'] is False]
    traps = [r for r in read_nodes if r['trap_only_on_node_count']]
    other = [r for r in read_nodes if r['same_worker'] is False]
    live = [r for r in results if r.get('worker_live') is True]
    summary = {
        'anchors_present': anchors is not None,
        'deploy_map_present': bool(mapping and mapping['files']),
        # ⚠⚠⚥ **⚠ 锚点表读不到 ⇒ ⇒ 节点数【不可判】**（⚠ 不是「零个节点」）
        'nodes_total': len(results) if anchors is not None else None,
        'nodes_read': len(read_nodes) if anchors is not None else None,
        'nodes_unreachable': (len([r for r in results
                                   if r['state'] == 'UNREACHABLE'])
                              if anchors is not None else None),
        'nodes_running_repo_worker': (len(live)
                                      if anchors is not None else None),
        'nodes_with_other_worker_unit': sorted(r['anchor_id'] for r in other),
        'nodes_with_stale_app': sorted(r['anchor_id'] for r in stale),
        'nodes_with_trap_only_on_node': sorted(r['anchor_id'] for r in traps),
        'traps_only_on_node_total': (sum(r['trap_only_on_node_count']
                                         for r in results)
                                        if anchors is not None else None),
        'repo_app_sha256': repo_sha,
        'repo_trap_sites_total': len(repo_sites),
        'unit_matches_everywhere': (
            all(r['unit_matches_repo'] is True for r in read_nodes)
            if read_nodes else None),
    }
    return {
        'provenance': provenance(),
        'audit': 'fleet_worker_drift_audit',
        'root': str(root),
        'peer': peer,
        'identity': identity_arg,
        'deploy_map': mapping,
        'app_node_path': app_node_path,
        'nodes': results,
        'summary': summary,
    }


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('节点上的 worker 副本 漂移审计（§5.124）')
    lines.append('  测量时刻 %s ｜ 机器 %s ｜ 中转 %s' % (
        prov['measured_from'], prov['machine_node'], data['peer']))
    lines.append('  节点上那个脚本路径（⚠ 跟着仓里那份单元走）：%s' % (
        data.get('app_node_path') or '⚠ 不可判'))
    lines.append('  仓里那份 app.py sha256：%s' % (
        s['repo_app_sha256'] or '⚠ 不可判'))
    lines.append('  仓里那份的禁形：%d 处' % s['repo_trap_sites_total'])
    lines.append('')
    if not s['anchors_present']:
        lines.append('⚠ 锚点表读不到 ⇒ ⇒ 不可判（⚠ 不是「零个节点」）')
        return '\n'.join(lines)
    if not s['deploy_map_present']:
        lines.append('⚠ 下发映射读不到 ⇒ ⇒ 不可判（⚠ 不是「没有漂移」）')
        return '\n'.join(lines)
    lines.append('【节点】%s 个 ｜ 读到 %s ｜ 连不上 %s ｜ 仓里那个 worker 在跑 %s' % (
        _num(s['nodes_total']), _num(s['nodes_read']),
        _num(s['nodes_unreachable']),
        _num(s['nodes_running_repo_worker'])))
    for node in data['nodes']:
        lines.append('  ── %s（%s · %s）' % (
            node['anchor_id'], node['fleet_name'], node['ip']))
        if node['state'] != 'READ':
            lines.append('     ⚠ 连不上 ⇒ ⇒ **不可判**（⚠ 不是「没有漂移」）')
            lines.append('        %s' % (node.get('detail') or ''))
            continue
        if node['same_worker'] is False:
            lines.append('     ⚠⚠ 单元文件与仓里那份【不一致】⇒ ⇒ **它跑的是另一套东西**'
                         '（⚠ 单元名撞形）')
            lines.append('        · 它自己的 ExecStart：%s' % (
                node.get('node_unit_exec_start') or '⚠ 不可判'))
            lines.append('     · 单元状态：%s ｜ 端口 8080 在听：%s' % (
                node['unit_state'] or '⚠ 不可判',
                _tri(node['port_listening'])))
            continue
        if node['same_worker'] is None:
            lines.append('     ⚠ 单元读不到 ⇒ ⇒ **不可判**（⚠ 不是「同一个」）')
            continue
        if node['app_sha256'] is None:
            lines.append('     · 没有 %s ⇒ ⇒ 它没在跑仓里那个 worker' % (
                node['app_node_path']))
            continue
        lines.append('     节点那份 sha256：%s' % node['app_sha256'])
        if node['app_matches_repo'] is None:
            lines.append('     ⚠ 与仓里那份一致吗：⚠ **不可判**')
        elif node['app_matches_repo']:
            lines.append('     ⚠ 与仓里那份一致吗：✅ 一致')
        else:
            lines.append('     ⚠ 与仓里那份一致吗：⚠ **不一致**（仓里那份 %s）'
                         % (node['repo_app_sha256'] or '?'))
        lines.append('     · 单元状态：%s ｜ 端口 8080 在听：%s ｜ 那个 worker 在跑：%s' % (
            node['unit_state'] or '⚠ 不可判',
            _tri(node['port_listening']), _tri(node['worker_live'])))
        if node['trap_only_on_node']:
            lines.append('     ⚠⚠ 节点上有、仓里没有的禁形（%d 处）：' % (
                node['trap_only_on_node_count']))
            for shape in node['trap_only_on_node']:
                lines.append('        ⚠ %s' % shape)
    lines.append('')
    lines.append('【结论】')
    lines.append('  ⚠ 节点上跑的那份落后于仓里的：%s' % (
        ', '.join(s['nodes_with_stale_app'])
        if s['nodes_total'] is not None else '⚠ 不可判'))
    lines.append('  ⚠ 节点上有、仓里已经修掉的禁形：%s 处（⚠ %s）' % (
        _num(s['traps_only_on_node_total']),
        ', '.join(s['nodes_with_trap_only_on_node']) or '无'))
    lines.append('  ⚠ 单元名相同但内容不同的节点：%s' % (
        ', '.join(s['nodes_with_other_worker_unit']) or '（无）'))
    lines.append('  ⇒ ⇒ ⚠ **仓里的形状判据只扫仓内，⚠ 节点上跑的那份没人看**')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='节点上的 worker 副本漂移审计（只读，§5.124）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--anchors', default=None, help='锚点表（可注入）')
    parser.add_argument('--provisioner', default=None, help='下发脚本（可注入）')
    parser.add_argument('--peer', default=DEFAULT_PEER, help='中转机')
    parser.add_argument('--identity', default=DEFAULT_IDENTITY,
                        help='中转机上的私钥')
    parser.add_argument('--timeout', type=int, default=60, help='单节点超时')
    parser.add_argument('--nodes', default=None,
                        help='只审这些节点（anchor_id 或 fleet_name，逗号分隔）')
    args = parser.parse_args(argv)

    nodes = [n for n in (args.nodes or '').split(',') if n] or None
    data = audit(root=args.root, anchors_path=args.anchors,
                 provisioner_path=args.provisioner, peer=args.peer,
                 identity=args.identity, timeout=args.timeout, nodes=nodes)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())

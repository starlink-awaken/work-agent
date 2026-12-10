"""**节点上跑的那份 worker ⇄ 仓里修好的那份 对账的合同测试**（§5.124）。

⚠⚠⚥⚠▣ **这一波问的是「仓里修好的东西，下发到节点上了吗」** ——

⚠ `scripts/fleet_worker_drift_audit.py` 审的是**仓里那份**与**节点上正在跑的那份**之间的差
⚠ **⇒ ⇒ 而 §5.119 修的是【仓里那份】⇒ ⇒ ⚠ 节点上那份，⚠ 没有任何人核对过**
⚠ **⇒ ⇒ 而实测（2026-10-27）：四个 bot 上跑的那份还是修好之前的副本**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的九条纪律** ——

① **节点清单不许写死 IP**（⚠ 必须从锚点表按域自动发现 ⇒ ⇒ 锚点表是唯一真源）
② **部署映射不许复制一份**（⚠ 必须从下发脚本里读 ⇒ ⇒ 那份映射会腐）
③ **按【单元名】认机器是错的**（⚠ `worker.service` 在舰队里指两个程序 ⇒ ⇒ **按内容认**）
④ **「是不是同一个」不可判时，不许拿「代码一不一样」去比**
   （⚠ 那是另一个问题 ⇒ ⇒ 不是「没有漂移」）
⑤ **节点上的禁形要用【仓内同一把尺子】扫**（⚠ 唯一实现不许复制）
⑥ **三态分开**：**读到 / 那个文件没有 / 连不上**（⚠ 读不到 ≠ 没有）
⑦ **不可判不许折成 0 / False / 空**（⚠ 单元读不到 ⇒ 「在不在跑」也是不可判）
⑧ **判据只读**（⚠ 不下发、不重启、不改单元、不写远端）
⑨ **临时件用完即删**（⚠ 本地为了做形状判定会落一个临时文件）

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带锚点表 ＋ 夹具下发脚本 ＋ 夹具仓内副本 ＋ **注入的 runner**
⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import base64
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'fleet_worker_drift_audit.py'

# ⚠⚠⚥⚠▣ **⚠ 子进程一律走共享实现**（§5.115）——
# ⚠ **⚠ 连夹具里也不许用 `subprocess.run(timeout=)`**（⚠ POSIX 陷阱形状）
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))


def load_module():
    spec = importlib.util.spec_from_file_location('fleet_worker_drift_audit',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具（⚠ 形状必须真的像它要抓的那个形状）
# ══════════════════════════════════════════════════════════════

#: ⚠ **仓里那份 app.py 的形状**（⚠ 自管超时 ⇒ 0 处禁形）
#: ⚠ ⚠ **它必须真的像 §5.119 修好之后的那份** ⇒ ⇒ `_run_bounded` 自己起 `Popen`
REPO_APP = '''#!/usr/bin/env python3
import subprocess


def _run_bounded(argv, timeout, capture_output=True, text=True):
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise subprocess.TimeoutExpired(argv, timeout)
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


def execute_job_async(job_id, cmd, args, timeout):
    proc = _run_bounded([cmd] + list(args), timeout)
    return proc.stdout
'''

#: ⚠ **节点上那份（旧的）app.py 的形状**（⚠ §5.119 修好之前的那份）
#: ⚠ ⚠ **⚠ 那处陷阱必须在【执行派工作业】的函数里** ⇒ ⇒ 它是【活的】
NODE_STALE_APP = '''#!/usr/bin/env python3
import subprocess


def execute_job_async(job_id, cmd, args, timeout):
    proc = subprocess.run([cmd] + list(args), timeout=timeout)
    return proc.stdout
'''

#: ⚠ **仓里那份单元**（⚠ ⚠ **⚠ 形状决定节点上那个脚本路径**）
REPO_UNIT = '''[Unit]
Description=LocalBrain lb-task/0.1 Worker Daemon

[Service]
Type=simple
User=root
WorkingDirectory=/opt/lb-worker
ExecStart=/usr/bin/python3 /opt/lb-worker/app.py
Restart=always

[Install]
WantedBy=multi-user.target
'''

#: ⚠⚠⚥ **⚠ 同一个单元名，另一套东西**（⚠ 实测：vm-browser-01 上的那个）
#: ⚠ **⚠ `app:app` 不是路径 ⇒ ⇒ ExecStart 指不出脚本** ⇒ ⇒ 这一台【不是仓里那个 worker】
OTHER_UNIT = '''[Unit]
Description=Browser Worker

[Service]
Type=simple
ExecStart=/opt/worker/venv/bin/uvicorn app:app --host 0.0.0.0 --port 8080 --app-dir /opt/worker

[Install]
WantedBy=multi-user.target
'''

#: ⚠ **夹具的下发脚本**（⚠ ⚠ **⚠ 部署映射必须从它里面读出来**）
PROVISIONER = '''#!/usr/bin/env bash
set -euo pipefail
# 前置检查：部署物必须先从 MBP 仓库侧推送到节点
for f in /tmp/app.py /tmp/worker.service; do
  if [ ! -f "${f}" ]; then
    echo "[ERROR] Missing staged file ${f}"
    exit 1
  fi
done
mkdir -p /opt/lb-worker
if [ -f "/tmp/app.py" ]; then
  cp "/tmp/app.py" /opt/lb-worker/app.py
  chmod +x /opt/lb-worker/app.py
fi
if [ -f "/tmp/worker.service" ]; then
  cp "/tmp/worker.service" /etc/systemd/system/worker.service
  systemctl daemon-reload
  systemctl enable --now worker.service
fi
'''

#: ⚠ **夹具的下发命令**（⚠ 那两段手工 `scp`）
SCP_LINES = '''  scp services/lb-worker/app.py         root@bot-01:/tmp/app.py
  scp services/lb-worker/worker.service root@bot-01:/tmp/worker.service
'''


def _sha(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()


class FakeProc(object):
    """⚠ **⚠ 假的子进程结果**（⚠ 只给判据要用的三个字段）。"""

    def __init__(self, stdout='', stderr='', returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def remote_text(app=None, unit=None, unit_state='active', port='1'):
    """⇒ 远端片段该打印出来的那几行（⚠ 形状与 `REMOTE_SNIPPET` 一致）。"""
    lines = []
    if app is None:
        lines += ['app_sha256 -', 'app_bytes -', 'app_b64 -']
    else:
        lines += ['app_sha256 %s' % _sha(app),
                  'app_bytes %d' % len(app.encode('utf-8')),
                  'app_b64 %s' % base64.b64encode(
                      app.encode('utf-8')).decode('ascii')]
    if unit is None:
        lines += ['unit_sha256 -', 'unit_b64 -', 'unit_state -']
    else:
        lines += ['unit_sha256 %s' % _sha(unit),
                  'unit_b64 %s' % base64.b64encode(
                      unit.encode('utf-8')).decode('ascii'),
                  'unit_state %s' % unit_state]
    lines.append('port_listening %s' % port)
    return '\n'.join(lines) + '\n'


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 锚点表 ＋ 下发脚本 ＋ 仓内副本 ＋ 注入的 runner）。"""

    def __init__(self, base):
        self.base = Path(base)
        self.repo = self.base / 'repo'
        (self.repo / 'config').mkdir(parents=True)
        (self.repo / 'scripts' / 'fleet').mkdir(parents=True)
        (self.repo / 'services' / 'lb-worker').mkdir(parents=True)

        self.write_anchors()
        self.write_provisioner()
        (self.repo / 'services' / 'lb-worker' / 'app.py').write_text(
            REPO_APP, encoding='utf-8')
        (self.repo / 'services' / 'lb-worker' / 'worker.service').write_text(
            REPO_UNIT, encoding='utf-8')

        #: ⚠ **⚠ 每个 IP 的远端读数**（⚠ 夹具自己定 ⇒ 不读真机）
        self.responses = {}
        #: ⚠ **⚠ 跑过的通道**（⚠ 用来断言「它问了哪些节点」）
        self.calls = []

    # ── 夹具的各个零件 ────────────────────────────────────────
    def write_anchors(self, nodes=None):
        payload = {
            'schema_version': 1,
            'anchors': nodes if nodes is not None else self.default_anchors(),
        }
        (self.repo / 'config' / 'machine-anchors.json').write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    @staticmethod
    def default_anchors():
        return [
            {'anchor_id': 'bot-01', 'fleet_name': 'bot-01',
             'domain': 'work_lab',
             'endpoints': {'primary': '192.168.77.21'}},
            {'anchor_id': 'bot-02', 'fleet_name': 'bot-02',
             'domain': 'work_lab',
             'endpoints': {'primary': '192.168.77.22'}},
            {'anchor_id': 'vm-browser-01', 'fleet_name': 'vm-browser-01',
             'domain': 'work_lab',
             'endpoints': {'primary': '192.168.77.12'}},
            # ⚠ **⚠ 另一个域 ⇒ 不许进这一轮的清单**
            {'anchor_id': 'control-01', 'fleet_name': None,
             'domain': 'home',
             'endpoints': {'primary': '100.64.110.118'}},
            # ⚠ **⚠ 主端点不是 IP ⇒ 不许进清单**
            {'anchor_id': 'weird-01', 'fleet_name': None,
             'domain': 'work_lab',
             'endpoints': {'primary': 'not-an-ip'}},
            # ⚠ **⚠ 没有端点 ⇒ 不许进清单**
            {'anchor_id': 'empty-01', 'fleet_name': None,
             'domain': 'work_lab', 'endpoints': {}},
        ]

    def write_provisioner(self, extra_scp=''):
        body = PROVISIONER + '\n# 下发（手工两段）：\n' + SCP_LINES + extra_scp
        (self.repo / 'scripts' / 'fleet' / 'provision-workers.sh').write_text(
            body, encoding='utf-8')

    # ── 注入的 runner ─────────────────────────────────────────
    def runner(self, peer, ip, snippet, identity, timeout):
        """⚠ **⚠ 注入的通道**（⚠ 夹具自己答 ⇒ 不碰真机）。"""
        self.calls.append({'peer': peer, 'ip': ip, 'snippet': snippet,
                           'identity': identity, 'timeout': timeout})
        reply = self.responses.get(ip)
        if reply is None:
            # ⚠⚠⚥ **⚠ 夹具的默认：一台【健康的】节点**
            # ⚠ **⚠ 没点名的节点不许自动变红（⚠ 否则数是夹具编的）**
            return FakeProc(stdout=remote_text(app=REPO_APP,
                                              unit=REPO_UNIT))
        if isinstance(reply, FakeProc):
            return reply
        return FakeProc(stdout=reply)

    # ── 跑一次审计 ────────────────────────────────────────────
    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'peer': 'fixture-peer',
                  'identity': '~/.ssh/id_fixture',
                  'timeout': 5,
                  'runner': self.runner}
        params.update(kwargs)
        return AUDIT.audit(**params)

    def node(self, data, anchor_id):
        for entry in data['nodes']:
            if entry['anchor_id'] == anchor_id:
                return entry
        return None


def tree_state(root):
    """⇒ 目录指纹（⚠ 用来证明「只读」）。"""
    out = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            out[path.relative_to(root).as_posix()] = path.stat().st_size
    return out


# ══════════════════════════════════════════════════════════════
#  ① 节点清单（⚠ 自动发现，不许写死 IP）
# ══════════════════════════════════════════════════════════════

class TestNodeDiscovery(unittest.TestCase):
    """⚠ **⚠ 节点清单的唯一真源是锚点表**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_nodes_are_discovered_by_domain(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['nodes_total'], 3)
        ids = sorted(n['anchor_id'] for n in data['nodes'])
        self.assertEqual(ids, ['bot-01', 'bot-02', 'vm-browser-01'])

    def test_a_node_in_another_domain_is_not_audited(self):
        """⚠⚠⚥ **⚠ 域边界**（⚠ `work_lab` 之外的机器不在这一轮里）。"""
        data = self.fx.audit()
        self.assertNotIn('control-01', [n['anchor_id'] for n in data['nodes']])

    def test_a_node_without_an_ip_endpoint_is_not_audited(self):
        """⚠⚠⚥ **⚠ 主端点不是 IP ⇒ 不许被当成一个节点**。"""
        data = self.fx.audit()
        ids = [n['anchor_id'] for n in data['nodes']]
        self.assertNotIn('weird-01', ids)
        self.assertNotIn('empty-01', ids)

    def test_a_missing_anchors_file_is_undetermined_not_zero(self):
        """⚠⚠⚥⚠▣ **⚠ 锚点表读不到 ⇒ ⇒ 节点数【不可判】**（⚠ 不是「零个节点」）。"""
        (self.fx.repo / 'config' / 'machine-anchors.json').unlink()
        data = self.fx.audit()
        self.assertIs(data['summary']['anchors_present'], False)
        self.assertIsNone(data['summary']['nodes_total'])
        self.assertIsNone(data['summary']['nodes_read'])
        self.assertIsNone(data['summary']['nodes_unreachable'])

    def test_a_malformed_anchors_file_is_undetermined_not_zero(self):
        """⚠⚠⚥ **⚠ 锚点表坏掉 ⇒ ⇒ 也是不可判**（⚠ 不是「零个节点」）。"""
        (self.fx.repo / 'config' / 'machine-anchors.json').write_text(
            '{ not json', encoding='utf-8')
        data = self.fx.audit()
        self.assertIs(data['summary']['anchors_present'], False)
        self.assertIsNone(data['summary']['nodes_total'])

    def test_the_node_filter_only_keeps_the_named_nodes(self):
        """⚠ **⚠ `--nodes` 只留点名的那些**（⚠ 别的域之外的也留不下）。"""
        data = self.fx.audit(nodes=['bot-01'])
        self.assertEqual([n['anchor_id'] for n in data['nodes']], ['bot-01'])


# ══════════════════════════════════════════════════════════════
#  ② 部署映射（⚠ 从下发脚本读，不许复制一份）
# ══════════════════════════════════════════════════════════════

class TestDeployMap(unittest.TestCase):
    """⚠ **⚠ 「仓里哪份 ⇒ 节点上哪个路径」是下发脚本写下的**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_map_is_parsed_from_the_provisioner(self):
        mapping = AUDIT.deploy_map(
            str(self.fx.repo / 'scripts' / 'fleet' / 'provision-workers.sh'))
        self.assertIsNotNone(mapping)
        by_repo = {item['repo_path']: item for item in mapping['files']}
        self.assertIn('services/lb-worker/app.py', by_repo)
        self.assertEqual(by_repo['services/lb-worker/app.py']['node_path'],
                         '/opt/lb-worker/app.py')
        self.assertEqual(
            by_repo['services/lb-worker/worker.service']['node_path'],
            '/etc/systemd/system/worker.service')

    def test_a_missing_provisioner_is_undetermined(self):
        mapping = AUDIT.deploy_map(str(self.fx.base / 'nope.sh'))
        self.assertIsNone(mapping)

    def test_the_unit_path_comes_from_the_map_not_from_a_literal(self):
        """⚠⚠⚥⚠▣ **⚠ 节点上那个单元的路径【从下发脚本推】**。

        ⚠ **⚠ 写死路径 ＝ 静态假定 ⇒ ⇒ 在跑另一个程序的节点上会静默判错**。
        """
        data = self.fx.audit()
        snippet = self.fx.calls[0]['snippet']
        self.assertIn('/etc/systemd/system/worker.service', snippet)
        self.assertNotIn('__UNIT_PATH__', snippet)
        self.assertNotIn('__UNIT_NAME__', snippet)

    def test_a_changed_provisioner_changes_the_audited_path(self):
        """⚠⚠⚥ **⚠ 下发脚本改了部署目标 ⇒ ⇒ 判据自动跟着改**。"""
        self.fx.write_provisioner()
        text = (self.fx.repo / 'scripts' / 'fleet'
                / 'provision-workers.sh').read_text(encoding='utf-8')
        text = text.replace('/etc/systemd/system/worker.service',
                            '/etc/systemd/system/lb-worker.service')
        (self.fx.repo / 'scripts' / 'fleet'
         / 'provision-workers.sh').write_text(text, encoding='utf-8')
        data = self.fx.audit()
        snippet = self.fx.calls[0]['snippet']
        self.assertIn('/etc/systemd/system/lb-worker.service', snippet)
        # ⚠⚠⚥ **⚠ 单元名也要跟着那个路径走**（⚠ 不许写死 `worker.service`）
        self.assertIn('systemctl is-active lb-worker.service', snippet)

    def test_a_missing_provisioner_makes_the_audit_undetermined(self):
        """⚠⚠⚥ **⚠ 下发映射读不到 ⇒ ⇒ 不可判**（⚠ 不是「没有漂移」）。"""
        (self.fx.repo / 'scripts' / 'fleet' / 'provision-workers.sh').unlink()
        data = self.fx.audit()
        self.assertIs(data['summary']['deploy_map_present'], False)
        self.assertIsNone(data['summary']['repo_app_sha256'])


# ══════════════════════════════════════════════════════════════
#  ③ 按【单元内容】认机器（⚠ 不许按名字）
# ══════════════════════════════════════════════════════════════

class TestUnitContentRecognition(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 按【单元名】认机器是错的**（⚠ 名字在舰队里撞形）。"""

    def test_the_script_path_comes_from_the_exec_start_line(self):
        self.assertEqual(
            AUDIT.exec_start_target(
                'ExecStart=/usr/bin/python3 /opt/lb-worker/app.py\n'),
            '/opt/lb-worker/app.py')

    def test_a_module_reference_is_not_a_path(self):
        """⚠⚠⚥ **⚠ `app:app`（uvicorn 那种）⇒ ⇒ 指不出脚本** ⇒ ⇒ 不可判。"""
        self.assertIsNone(AUDIT.exec_start_target(
            'ExecStart=/opt/worker/venv/bin/uvicorn app:app '
            '--host 0.0.0.0 --port 8080 --app-dir /opt/worker\n'))

    def test_a_unit_without_exec_start_is_undetermined(self):
        self.assertIsNone(AUDIT.exec_start_target('[Unit]\nDescription=x\n'))

    def test_an_empty_unit_is_undetermined(self):
        self.assertIsNone(AUDIT.exec_start_target(''))
        self.assertIsNone(AUDIT.exec_start_target(None))


# ══════════════════════════════════════════════════════════════
#  ④ 核心判定链（⚠ ① 按内容认 ⇒ ② 才比代码）
# ══════════════════════════════════════════════════════════════

class TestDriftJudgment(unittest.TestCase):
    """⚠⚠⚥ **⚠ 「是不是仓里那个」与「代码一不一样」是两个问题**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT)
        self.fx.responses['192.168.77.22'] = remote_text(
            app=NODE_STALE_APP, unit=REPO_UNIT)
        self.fx.responses['192.168.77.12'] = remote_text(
            app=None, unit=OTHER_UNIT)

    def test_a_synced_node_is_reported_as_matching(self):
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertIs(node['same_worker'], True)
        self.assertIs(node['app_matches_repo'], True)
        self.assertEqual(node['trap_only_on_node'], [])

    def test_a_stale_node_is_named(self):
        """⚠⚠⚥⚠▣ **⚠ 就是这一波要找的那一条**：⚠ **仓里修好了，节点上没到**。"""
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-02')
        self.assertIs(node['same_worker'], True)
        self.assertIs(node['app_matches_repo'], False)
        self.assertEqual(data['summary']['nodes_with_stale_app'], ['bot-02'])

    def test_a_node_running_another_program_is_not_compared(self):
        """⚠⚠⚥⚠▣ **⚠ 单元名相同但内容不同 ⇒ ⇒ 它跑的是另一套东西**。

        ⚠ **⇒ ⇒ 「代码一不一样」这一问【不适用】⇒ ⇒ 不是「没有漂移」**。
        """
        data = self.fx.audit()
        node = self.fx.node(data, 'vm-browser-01')
        self.assertIs(node['unit_matches_repo'], False)
        self.assertIs(node['same_worker'], False)
        self.assertIsNone(node['app_matches_repo'])
        self.assertEqual(data['summary']['nodes_with_other_worker_unit'],
                         ['vm-browser-01'])

    def test_the_other_program_is_not_counted_as_stale(self):
        """⚠⚠⚥ **⚠ 「跑着别的程序」不许混进「落后于仓里」那一桶**。"""
        data = self.fx.audit()
        self.assertNotIn('vm-browser-01',
                         data['summary']['nodes_with_stale_app'])

    def test_the_summary_separates_the_two_questions(self):
        """⚠⚠⚥ **⚠ 两个问题的答案必须分开报**（⚠ §5.116 的老毛病）。"""
        data = self.fx.audit()
        self.assertEqual(data['summary']['nodes_with_stale_app'], ['bot-02'])
        self.assertEqual(data['summary']['nodes_with_other_worker_unit'],
                         ['vm-browser-01'])


# ══════════════════════════════════════════════════════════════
#  ⑤ 节点上的禁形（⚠ 复用仓内同一把尺子）
# ══════════════════════════════════════════════════════════════

class TestTrapOnlyOnNode(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 节点上那份，用【仓内同一个尺子】扫**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)
        self.fx.responses['192.168.77.21'] = remote_text(
            app=NODE_STALE_APP, unit=REPO_UNIT)

    def test_the_repo_copy_has_no_forbidden_shape(self):
        """⚠⚠⚥ **⚠ 仓里那份是干净的**（⚠ §5.119 修好了）。"""
        data = self.fx.audit()
        self.assertEqual(data['summary']['repo_trap_sites_total'], 0)

    def test_the_node_copy_has_the_forbidden_shape(self):
        """⚠⚠⚥⚠▣ **⚠ 节点上那份的陷阱被第一次看见**。"""
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertEqual(node['trap_only_on_node'], ['subprocess.run(timeout=)'])
        self.assertEqual(node['trap_only_on_node_count'], 1)

    def test_the_trap_is_named_in_the_summary(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['nodes_with_trap_only_on_node'],
                         ['bot-01'])
        self.assertEqual(data['summary']['traps_only_on_node_total'], 1)

    def test_the_ruler_is_the_repo_one(self):
        """⚠⚠⚥⚠▣ **⚠ 尺子必须复用仓内那一份**（⚠ 唯一实现不许复制）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_run_call_sites', imported)
        self.assertIn('_communicate_timeout_outside_bounded', imported)

    def test_the_repo_ruler_and_the_audit_agree_on_the_stale_copy(self):
        """⚠⚠⚥ **⚠ 两条路读出来的数必须一样**（⚠ 夹具里的形状是真的）。"""
        from test_bounded_subprocess_contract import _run_call_sites
        tmp = tempfile.mkdtemp(prefix='wa74-ruler-')
        try:
            path = Path(tmp) / 'stale.py'
            path.write_text(NODE_STALE_APP, encoding='utf-8')
            sites = _run_call_sites(str(path))
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual([what for _lineno, what in sites],
                         ['subprocess.run(timeout=)'])

    def test_a_synced_node_reports_no_trap_only_on_node(self):
        """⚠ **⚠ 同样式但仓里也有 ⇒ ⇒ 不是「节点上才有」**（⚠ 豁免不许误报）。"""
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT)
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertEqual(node['trap_only_on_node'], [])


# ══════════════════════════════════════════════════════════════
#  ⑥ 三态分开（⚠ 读不到 ≠ 没有）
# ══════════════════════════════════════════════════════════════

class TestThreeStates(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 「读到 / 那个文件没有 / 连不上」必须分开数、分开点名**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_an_unreachable_node_is_not_a_clean_node(self):
        """⚠⚠⚥ **⚠ 连不上 ⇒ ⇒ 不可判**（⚠ 不是「没有漂移」）。"""
        self.fx.responses['192.168.77.21'] = FakeProc(
            stdout='', stderr='Connection reset by peer', returncode=255)
        self.fx.responses['192.168.77.22'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT)
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertEqual(node['state'], 'UNREACHABLE')
        self.assertIsNone(node['app_matches_repo'])
        self.assertIsNone(node['same_worker'])
        self.assertEqual(data['summary']['nodes_unreachable'], 1)

    def test_a_node_without_the_file_is_not_the_same_as_unreachable(self):
        """⚠⚠⚥ **⚠ 「那个文件没有」与「连不上」是两件事**。"""
        self.fx.responses['192.168.77.21'] = remote_text(
            app=None, unit=REPO_UNIT)
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertEqual(node['state'], 'READ')
        self.assertIsNone(node['app_sha256'])
        self.assertIsNone(node['app_matches_repo'])
        self.assertEqual(data['summary']['nodes_unreachable'], 0)

    def test_a_node_without_the_unit_file_is_undetermined(self):
        """⚠⚠⚥ **⚠ 单元读不到 ⇒ ⇒ 「是不是同一个」不可判**。"""
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=None)
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertIsNone(node['unit_matches_repo'])
        self.assertIsNone(node['same_worker'])

    def test_a_failing_remote_command_is_not_a_clean_read(self):
        """⚠⚠⚥ **⚠ 远端命令没成功 ⇒ ⇒ 这一台的读数不可信**。"""
        self.fx.responses['192.168.77.21'] = FakeProc(
            stdout='app_sha256 -\n', stderr='boom', returncode=2)
        data = self.fx.audit()
        node = self.fx.node(data, 'bot-01')
        self.assertEqual(node['state'], 'UNREACHABLE')
        self.assertEqual(node['remote_returncode'], 2)

    def test_the_unreachable_nodes_are_named_in_the_summary(self):
        self.fx.responses['192.168.77.21'] = FakeProc(
            stdout='', stderr='nope', returncode=255)
        data = self.fx.audit()
        self.assertEqual(data['summary']['nodes_read'], 2)
        self.assertEqual(data['summary']['nodes_unreachable'], 1)


# ══════════════════════════════════════════════════════════════
#  ⑦ 「在不在跑」（⚠ 三态）
# ══════════════════════════════════════════════════════════════

class TestWorkerLive(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 「那个 worker 在不在跑」也是三态**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_an_active_worker_with_the_port_listening_is_live(self):
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT, unit_state='active', port='1')
        data = self.fx.audit()
        self.assertIs(self.fx.node(data, 'bot-01')['worker_live'], True)

    def test_an_inactive_unit_is_not_live(self):
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT, unit_state='inactive', port='1')
        data = self.fx.audit()
        self.assertIs(self.fx.node(data, 'bot-01')['worker_live'], False)

    def test_a_closed_port_is_not_live(self):
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=REPO_UNIT, unit_state='active', port='0')
        data = self.fx.audit()
        self.assertIs(self.fx.node(data, 'bot-01')['worker_live'], False)

    def test_another_program_is_not_live(self):
        """⚠⚠⚥ **⚠ 跑着别的程序 ⇒ ⇒ 仓里那个 worker 不在跑**（⚠ 是 False）。"""
        self.fx.responses['192.168.77.21'] = remote_text(
            app=None, unit=OTHER_UNIT, unit_state='active', port='1')
        data = self.fx.audit()
        self.assertIs(self.fx.node(data, 'bot-01')['worker_live'], False)

    def test_an_undetermined_unit_is_undetermined_not_false(self):
        """⚠⚠⚥⚠▣ **⚠ 单元读不到 ⇒ ⇒ 「在不在跑」【不可判】**（⚠ 不是 False）。

        ⚠ **⚠ `assertFalse(None)` 也会通过** ⇒ ⇒ 必须写 `assertIs(..., None)`。
        """
        self.fx.responses['192.168.77.21'] = remote_text(
            app=REPO_APP, unit=None)
        data = self.fx.audit()
        self.assertIsNone(self.fx.node(data, 'bot-01')['worker_live'])

    def test_an_unreachable_node_is_undetermined_not_false(self):
        self.fx.responses['192.168.77.21'] = FakeProc(
            stdout='', stderr='nope', returncode=255)
        data = self.fx.audit()
        self.assertIsNone(self.fx.node(data, 'bot-01')['worker_live'])


# ══════════════════════════════════════════════════════════════
#  ⑧ 纪律（⚠ 只读 · 不判红 · 临时件不留残迹）
# ══════════════════════════════════════════════════════════════

class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)
        self.fx.responses['192.168.77.21'] = remote_text(
            app=NODE_STALE_APP, unit=REPO_UNIT)

    def test_the_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不下发、不重启、不改单元、不写远端）。"""
        before = tree_state(self.fx.base)
        self.fx.audit()
        after = tree_state(self.fx.base)
        self.assertEqual(before, after)

    def test_the_temporary_file_is_removed(self):
        """⚠⚠⚥ **⚠ 本地为了做形状判定会落一个临时文件 ⇒ ⇒ 用完即删**。"""
        import tempfile as _tf
        before = set(os.listdir(_tf.gettempdir()))
        self.fx.audit()
        after = set(os.listdir(_tf.gettempdir()))
        left = [n for n in (after - before)
                if n.startswith('wa-fleet-shape-')]
        self.assertEqual(left, [], '⚠⚠⚥ **临时件留残迹了**')

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ 门禁面仍是 41）。

        ⚠⚠⚥⚠▣ **⚠ 必须用 AST** —— ⚠ 文本扫会把 docstring 里的提及算进去
        （⚠ §5.65 的坑）。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        flags.append(arg.value)
        self.assertEqual([f for f in flags if f.startswith('--fail-on')], [])

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥ **⚠ 走共享实现**（⚠ §5.115）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in (
                    'run', 'check_output', 'check_call'):
                if isinstance(node.value, ast.Name) and node.value.id == 'subprocess':
                    bad.append(node.lineno)
        self.assertEqual(bad, [])

    def test_the_script_uses_the_shared_bounded_reader(self):
        """⚠⚠⚥ **⚠ §5.115 的唯一真源**（⚠ 不许自己起子进程）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
        self.assertIn('_bounded_read', imported)

    def test_main_returns_zero(self):
        """⚠⚠⚥ **⚠ 只产读数、不判红 ⇒ ⇒ 永远 exit 0**。"""
        # ⚠⚠⚥ **⚠ `--nodes` 点一个不存在的 ⇒ ⇒ 一个远端都不问**
        # ⚠ **⇒ ⇒ 这两条是 hermetic 的（⚠ 不碰真机、不碰网络）**
        self.assertEqual(AUDIT.main(['--root', str(self.fx.repo),
                                      '--anchors', str(
                                          self.fx.repo / 'config'
                                          / 'machine-anchors.json'),
                                      '--provisioner', str(
                                          self.fx.repo / 'scripts' / 'fleet'
                                          / 'provision-workers.sh'),
                                      '--peer', 'fixture-peer',
                                      '--nodes', 'no-such-node']),
                         0)

    def test_json_output_is_parseable(self):
        """⚠⚠⚥ **⚠ `--json` 的输出必须能被机器读**（⚠ 不许混进度行）。"""
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            # ⚠⚠⚥ **⚠ 同上：⚠ `--nodes` 点一个不存在的 ⇒ ⇒ 不碰网络**
            AUDIT.main(['--json', '--root', str(self.fx.repo),
                        '--anchors', str(
                            self.fx.repo / 'config' / 'machine-anchors.json'),
                        '--provisioner', str(
                            self.fx.repo / 'scripts' / 'fleet'
                            / 'provision-workers.sh'),
                        '--peer', 'fixture-peer',
                        '--nodes', 'no-such-node'])
        finally:
            sys.stdout = old
        data = json.loads(buf.getvalue())
        self.assertEqual(data['audit'], 'fleet_worker_drift_audit')
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_render_does_not_crash_on_an_empty_tree(self):
        """⚠⚠⚥ **⚠ 锚点表读不到时也要能渲染**（⚠ 不许抛异常）。"""
        (self.fx.repo / 'config' / 'machine-anchors.json').unlink()
        data = self.fx.audit()
        text = AUDIT.render(data)
        self.assertIn('不可判', text)

    def test_render_does_not_crash_when_a_node_is_unreachable(self):
        self.fx.responses['192.168.77.21'] = FakeProc(
            stdout='', stderr='nope', returncode=255)
        data = self.fx.audit()
        text = AUDIT.render(data)
        self.assertIn('不可判', text)


# ══════════════════════════════════════════════════════════════
#  ⑨ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════

class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_repo_provisioner_is_parsable(self):
        """⚠⚠⚥ **⚠ 真仓里那份下发脚本也要解析得出映射**（⚠ 判据没偷偷换源）。"""
        mapping = AUDIT.deploy_map(
            str(ROOT / 'scripts' / 'fleet' / 'provision-workers.sh'))
        self.assertIsNotNone(mapping)
        by_repo = {item['repo_path']: item for item in mapping['files']}
        self.assertIn('services/lb-worker/app.py', by_repo)
        self.assertIn('services/lb-worker/worker.service', by_repo)

    def test_the_repo_worker_copy_has_no_forbidden_shape(self):
        """⚠⚠⚥⚠▣ **⚠ 仓里那份是干净的**（⚠ §5.119 修好了 ⇒ ⇒ 0 处）。"""
        from test_bounded_subprocess_contract import _run_call_sites
        path = str(ROOT / 'services' / 'lb-worker' / 'app.py')
        self.assertEqual(_run_call_sites(path), [])

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.124', text)
        self.assertIn('fleet_worker_drift_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.124', etext)
        self.assertIn('tests/test_fleet_worker_drift_audit.py', atext)
        self.assertIn('tests.test_fleet_worker_drift_audit', atext)


if __name__ == '__main__':
    unittest.main()

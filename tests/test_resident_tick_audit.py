# -*- coding: utf-8 -*-
"""**「大脑常驻族」的四面对账** —— 合同测试（§5.131）

⚠⚠⚥⚠▣ **这一波查的是【谁在驱动同一个大脑状态机】** ——
⚠ §5.127 / §5.128 / §5.129 查的是【备份】那侧 ⇒ ⇒ 那是另一片

⚠⚠⚥ **⚠ 实测答案**：⚠ 9 个 job 驱动同一个状态机，⚠ 而它们跑的是【同一脚本的两份副本】
⚠ ① **声明面**（registry `services.yaml`）—— ⚠ **它没撒谎**（⚠ 根/间隔/状态根全对）
⚠ ② **实际面**（launchd plist ＋ `launchctl list`）—— ⚠ registry 说关着的 4 个，⚠ 全加载着
⚠ ③ **代码面** —— ⚠ 同一个仓库的两个检出根：⚠ 安装位 detached（落后数不出来）＋ 检出根脏
⚠ ④ **守卫面** —— ⚠ cron 里的 `--check` 观察者：⚠ 它在报 BEHIND，⚠ **但数不出落后几个提交**

⚠⚠⚥ **⚠ hermetic**：⚠ 夹具自带假仓根 ＋ 假 registry ＋ 假 plist ＋ 假 crontab
⚠ ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。

⚠⚠⚥ **⚠ 三态不许折**：⚠「读不到」≠「没加载」≠「没有」
⚠ ⇒ ⇒ `launchctl` 拿不到 ⇒ ⇒ 依赖它的读数是 `None`，⚠ **不是空列表**
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import plistlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'resident_tick_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

from _bounded_read import run_compat  # noqa: E402  —— 共享实现唯一一份字节


def load_module():
    spec = importlib.util.spec_from_file_location('resident_tick_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ─────────────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 夹具的 registry 必须【真的像那个形状】** ——
#: ⚠ 声明面：⚠ `enabled` / `runtime_root` / `environment` / `program` / `args`
#: ⚠ `disabled_reason`（⚠ 里面点名了那个替身）⇒ ⇒ 而那个替身【在另一个 id 下】
FIXTURE_REGISTRY = """services:
  - id: resident.decision
    enabled: true
    scheduler: launchd
    trigger: interval
    interval_sec: 120
    label: com.l4.resident.decision
    runtime_root: install
    environment:
      # ADR-0456 B4b 第一批: 代码根切安装位, 状态根显式指回检出根 ——
      # 保持状态连续(ledger/.omo/state 路径逐字节不变), 状态整体外迁留作下一批
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - decision
    resilience:
      keepalive: crashed
    notes: Resident 大脑决策 — 失败事件→决策提案 (2min)
  - id: resident.execute
    enabled: true
    scheduler: launchd
    interval_sec: 120
    label: com.l4.resident.execute
    runtime_root: install
    environment:
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - execute
    notes: 'TASK-F54F176A: 2026-09-28'
    interval_sec: 120
  - id: resident.inbox
    enabled: true
    scheduler: launchd
    interval_sec: 300
    label: com.l4.resident.inbox
    runtime_root: install
    environment:
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - inbox
  - id: resident.promote
    enabled: true
    scheduler: launchd
    interval_sec: 600
    label: com.l4.resident.promote
    runtime_root: install
    environment:
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - promote
  - id: resident.signals
    enabled: true
    scheduler: launchd
    interval_sec: 300
    label: com.l4.resident.signals
    runtime_root: install
    environment:
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - signals
  - id: resident.event_ingest
    enabled: true
    scheduler: launchd
    interval_sec: 300
    label: com.l4.resident.event-ingest
    runtime_root: install
    environment:
      OMOSTATION_STATE_ROOT: __CHECKOUT__
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-event-ingest.sh
    args: []
  - id: resident.heartbeat
    enabled: false
    scheduler: launchd
    interval_sec: 120
    label: com.l4.resident.heartbeat
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - heartbeat
    disabled_reason: "单角色 job 未加载; 同职能由 com.omostation.resident-daemon (omo resident daemon, 全 topic) 承担, `make resident-status` health=ok (sediment 192 runs/0 fail); 再启用会重复消费 (TASK-F54F176A, 2026-09-28)"
  - id: resident.monitor
    enabled: false
    scheduler: launchd
    interval_sec: 120
    label: com.l4.resident.monitor
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - monitor
    disabled_reason: "单角色 job 未加载; 同职能由 com.omostation.resident-daemon 承担; 再启用会重复消费"
  - id: resident.sediment
    enabled: false
    scheduler: launchd
    interval_sec: 120
    label: com.l4.resident.sediment
    program:
      interpreter: /bin/bash
      entrypoint: lib/resident-role-tick.sh
    args:
    - sediment
    disabled_reason: "单角色 job 未加载; 同职能由 com.omostation.resident-daemon 承担; 再启用会重复消费"
  - id: resident.orchestrator
    enabled: false
    scheduler: launchd
    interval_sec: 30
    label: com.l4.resident.orchestrator
    program:
      interpreter: stable-python3
      entrypoint: bin/ssot/resident-orchestrator-daemon.py
    args: []
    disabled_reason: "单角色 job 未加载; 同职能由 com.omostation.resident-daemon 承担; 再启用会重复消费"
  - id: omostation.resident-daemon
    enabled: true
    generate: false
    config_source: __PLISTDIR__/com.omostation.resident-daemon.plist
    content_digest: sha256:ec6a0be3d8fed632007aa0e5519b749f90321fe286113ede1fa3110be6809124
    scheduler: launchd
    trigger: keepalive
    label: com.omostation.resident-daemon
"""

#: ⚠⚠⚥ **⚠ 真守卫日志的原文**（⚠ 夹具必须像它要抓的那个形状：
#: ⚠ 落后数是 `?` ⇒ ⇒ 那是本波那个洞本身）
FIXTURE_GUARD_LOG = """锚点一致: 174676834e1d865b2a8030bb1d2024556d8388bc
锚点落后 ? 个提交 (锚点距今 0 天): 锚点=1e78c25b56df1e8a7f7f88ddccad7b9a7d03d5df 目标=8c47893e3d85a10f6587cded8c7b0ab5663aa6ae
  → 常驻族在跑旧代码; 重锚: bin/ssot/anchor-install-root.sh
锚点落后 ? 个提交 (锚点距今 1 天): 锚点=1e78c25b56df1e8a7f7f88ddccad7b9a7d03d5df 目标=8b82357b832e3c3a66f682f29f8c0559311638be
  → 常驻族在跑旧代码; 重锚: bin/ssot/anchor-install-root.sh
"""

#: ⚠ 守卫日志的「数得出来」那一种（⚠ 对照组）
FIXTURE_GUARD_LOG_COUNTABLE = """锚点落后 21 个提交 (锚点距今 2 天): 锚点=1e78c25b56df1e8a7f7f88ddccad7b9a7d03d5df 目标=8b82357b832e3c3a66f682f29f8c0559311638be
  → 常驻族在跑旧代码; 重锚: bin/ssot/anchor-install-root.sh
"""

INSTALL_ROLES = [
    ('com.l4.resident.decision', 120, 'resident-role-tick.sh', 'decision'),
    ('com.l4.resident.execute', 120, 'resident-role-tick.sh', 'execute'),
    ('com.l4.resident.inbox', 300, 'resident-role-tick.sh', 'inbox'),
    ('com.l4.resident.promote', 600, 'resident-role-tick.sh', 'promote'),
    ('com.l4.resident.signals', 300, 'resident-role-tick.sh', 'signals'),
    ('com.l4.resident.event-ingest', 300, 'resident-event-ingest.sh', None),
]
CHECKOUT_ROLES = [
    ('com.l4.resident.heartbeat', 120, 'resident-role-tick.sh', 'heartbeat'),
    ('com.l4.resident.monitor', 120, 'resident-role-tick.sh', 'monitor'),
    ('com.l4.resident.sediment', 120, 'resident-role-tick.sh', 'sediment'),
]


def _write_plist(path, argv, interval, env=None):
    payload = {
        'Label': path.stem,
        'ProgramArguments': list(argv),
        'StartInterval': interval,
        'RunAtLoad': True,
    }
    if env:
        payload['EnvironmentVariables'] = dict(env)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path), 'wb') as handle:
        plistlib.dump(payload, handle)


def _git(args, cwd=None):
    """⚠ 只读/自包含的 git 调用（⚠ 走 `run_compat` ⇒ ⚠ 不用 `subprocess.run`）。"""
    return run_compat(['git'] + list(args), cwd=cwd, timeout=30)


def _make_repo(path, contents, message):
    """造一个【独立】的 git 仓（⚠ 提交 ⇒ 它的 sha 与别的仓无关）。"""
    path.mkdir(parents=True, exist_ok=True)
    _git(['init', '-q', str(path)])
    for name, body in contents.items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(str(target), 'w', encoding='utf-8') as handle:
            handle.write(body)
    _git(['-C', str(path), 'add', '-A'])
    _git(['-C', str(path), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'commit', '-q', '-m', message])
    proc = _git(['-C', str(path), 'rev-parse', 'HEAD'])
    return proc.stdout.decode('utf-8', 'replace').strip()


def _make_checkout_repo(path):
    """检出根 ⇒ ⇒ 两个提交（⚠ 检出根每天往前走）。"""
    path.mkdir(parents=True, exist_ok=True)
    _git(['init', '-q', str(path)])
    for name, body in (('a.txt', 'one\n'), ('b.txt', 'two\n')):
        with open(str(path / name), 'w', encoding='utf-8') as handle:
            handle.write(body)
    _git(['-C', str(path), 'add', '-A'])
    _git(['-C', str(path), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'commit', '-q', '-m', 'first'])
    _git(['-C', str(path), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'commit', '-q', '--allow-empty', '-m', 'second'])
    proc = _git(['-C', str(path), 'rev-parse', 'HEAD'])
    return proc.stdout.decode('utf-8', 'replace').strip()


def _materialize_submodule(parent, rel, source, sha):
    """⚠ 在 `parent/rel` 造一个【同形的子模块工作区】（⚠ 自带 git 目录）。

    ⚠⚠⚥⚠§ **§5.175：这里【零 clone】** ⇒ ⇒ **零超时 ⇒ ⇒ 零连坐**
    ⚠ **而判据读到的三样东西一样不少**（⚠ 都还是真 git 读出来的 ⇒ ⇒ **不是行为巧合**）：
      ① `rev-parse HEAD` ⇒ ⇒ 指向**同一个 sha**（⚠ 两个根一致）
      ② `status --porcelain` ⇒ ⇒ 检出根那份**脏**、安装位那份**干净**
      ③ `.gitmodules` 里的 `path` ⇒ ⇒ 路径仍从仓里推导
    """
    sub = parent / rel
    sub.mkdir(parents=True, exist_ok=True)
    _git(['init', '-q', str(sub)])
    # ⚠ 对象：直接从源仓复制（⚠ 源仓只有一个小文件 ⇒ 复制是廉价的 ⇒ ⇒ 仍然零 clone）
    src_objects = source / '.git' / 'objects'
    if src_objects.is_dir():
        shutil.copytree(str(src_objects), str(sub / '.git' / 'objects'),
                        dirs_exist_ok=True)
    # ⚠ 索引：复制源仓的索引 ⇒ ⇒ `brain.py` 是【已跟踪】的
    src_index = source / '.git' / 'index'
    if src_index.is_file():
        shutil.copyfile(str(src_index), str(sub / '.git' / 'index'))
    # ⚠ HEAD 指向同一个 sha ⇒ ⇒ 两个根的子模块 HEAD 一致（⚠ 那正是本波要测的那条）
    _git(['-C', str(sub), 'symbolic-ref', 'HEAD', 'refs/heads/master'])
    _git(['-C', str(sub), 'update-ref', 'refs/heads/master', sha])
    # ⚠ 工作区文件：复制源仓的内容（⚠ 与索引对得上 ⇒ ⇒ 干净）
    for item in sorted(source.iterdir()):
        if item.name == '.git' or not item.is_file():
            continue
        shutil.copyfile(str(item), str(sub / item.name))


def _add_submodule(parent, source, rel, sha):
    """⚠ 造一个【本地子模块】（⚠ 同一份 gitlink，⚠ 两个根各一份）。

    ⚠⚠⚥⚠§ **§5.175：这里【不做 clone】** ——
    ⚠ 原实现跑的是真的 `git submodule add`（⚠ 那是一次本地 clone）
    ⇒ ⇒ **实测（MBP · 2026-11-02 · 负载 3.3～4.1）**：⚠ 它 **30 秒超时**
    ⇒ ⇒ ⇒ **一个 `setUp` 里的异常连坐 22 条**（⚠ 全套 844 秒 ⇒ 平常 174 秒）
    ⇒ ⇒ 而本仓的判据只读三样东西 ⇒ ⇒ ⇒ 那就按那三样【搭】出来 ⇒ ⇒ **零 clone**
    ⚠⚠⚥ **⚠ 而这一步也订正了 `#132` 里我原来写的处置**（⚠ 「建一次、复用」）
    ⇒ ⇒ **那会破坏测试隔离**（⚠ 这一族里有测试会**改/删**夹具里的 plist ⇒ ⇒ 共用一份 ⇒ ⇒ 后面的测试会读到前面改过的现场）
    ⇒ ⇒ ⇒ **所以是「零 clone」，不是「建一次」**
    """
    with open(str(parent / '.gitmodules'), 'w', encoding='utf-8') as handle:
        handle.write('[submodule "%s"]\n\tpath = %s\n\turl = %s\n'
                     % (rel, rel, source))
    _materialize_submodule(parent, rel, source, sha)
    _git(['-C', str(parent), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'add', '.gitmodules'])
    _git(['-C', str(parent), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'update-index', '--add', '--cacheinfo',
          '160000,%s,%s' % (sha, rel)])
    _git(['-C', str(parent), '-c', 'user.email=t@example.invalid',
          '-c', 'user.name=t', 'commit', '-q', '-m', 'add submodule %s' % rel])


class FixtureBundle(object):
    """⚠ 一整套假现场（⚠ 仓根 · registry · plist · crontab · 守卫日志 ＋ git 仓）。"""

    def __init__(self, root):
        self.root = Path(root)
        self.install_root = self.root / 'install'
        self.checkout_root = self.root / 'checkout'
        self.plist_dir = self.root / 'LaunchAgents'
        self.logs = self.root / 'logs'
        self.install_root.mkdir(parents=True, exist_ok=True)
        self.checkout_root.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)
        for rel in ('lib/resident-role-tick.sh', 'lib/resident-event-ingest.sh'):
            for base in (self.install_root, self.checkout_root):
                target = base / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(str(target), 'w', encoding='utf-8') as handle:
                    handle.write('#!/bin/sh\nexit 0\n')
        orch = self.checkout_root / 'bin' / 'ssot' / 'resident-orchestrator-daemon.py'
        orch.parent.mkdir(parents=True, exist_ok=True)
        with open(str(orch), 'w', encoding='utf-8') as handle:
            handle.write('# fixture\n')

        # ⚠ registry（⚠ 状态根指回检出根 ⇒ ⇒ 与真机同形）
        self.registry = self.root / 'services.yaml'
        with open(str(self.registry), 'w', encoding='utf-8') as handle:
            handle.write(FIXTURE_REGISTRY
                         .replace('__CHECKOUT__', str(self.checkout_root))
                         .replace('__PLISTDIR__', str(self.plist_dir)))

        # ⚠ plist
        for label, interval, script, role in INSTALL_ROLES:
            argv = ['/bin/bash', str(self.install_root / 'lib' / script)]
            if role:
                argv.append(role)
            _write_plist(self.plist_dir / ('%s.plist' % label), argv, interval,
                         {'OMOSTATION_STATE_ROOT': str(self.checkout_root)})
        for label, interval, script, role in CHECKOUT_ROLES:
            argv = ['/bin/bash', str(self.checkout_root / 'lib' / script), role]
            _write_plist(self.plist_dir / ('%s.plist' % label), argv, interval)
        _write_plist(
            self.plist_dir / 'com.l4.resident.orchestrator.plist',
            [str(self.checkout_root / 'bin' / 'ssot' / 'resident-orchestrator-daemon.py')],
            30)

        # ⚠ launchctl（⚠ 十个全加载）
        self.launchctl = 'PID\tStatus\tLabel\n'
        for label, _i, _s, _r in INSTALL_ROLES:
            if label == 'com.l4.resident.signals':
                continue
            self.launchctl += '-\t0\t%s\n' % label
        for label, _i, _s, _r in CHECKOUT_ROLES:
            self.launchctl += '-\t0\t%s\n' % label
        self.launchctl += '-\t0\tcom.l4.resident.orchestrator\n'
        # ⚠⚠⚥ **⚠ 故意留一条「声明开着、⚠ 实际没加载」的** ——
        # ⚠ 否则「声明开着却没加载」那个差集在夹具里【恒空】⇒ ⇒
        # ⚠ 「实际加载恒真」那条变异就成了【等价变异】⇒ ⇒ 抓不住
        # ⚠ （⚠ 真机上 10 条全加载，⚠ 但判据必须能【区分】这两种情况）
        self.launchctl += '1435\t0\tcom.omostation.agent-tick-daemon\n'

        # ⚠ 守卫（日志 + crontab）
        self.guard_log = self.logs / 'anchor.log'
        with open(str(self.guard_log), 'w', encoding='utf-8') as handle:
            handle.write(FIXTURE_GUARD_LOG)
        self.guard_script = self.checkout_root / 'bin' / 'ssot' / 'anchor-install-root.sh'
        self.guard_script.parent.mkdir(parents=True, exist_ok=True)
        with open(str(self.guard_script), 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\nexit 1\n')
        self.crontab = ('# fixture crontab\n'
                        '37 8 * * * /bin/bash %s --check >> %s 2>&1\n'
                        % (self.guard_script, self.guard_log))

        # ⚠ 子模块源（⚠ 两个根【共用同一个 gitlink】⇒ ⇒ 与真机同形）
        sub_src = self.root / 'sub_src'
        sub_src.mkdir(parents=True, exist_ok=True)
        _git(['init', '-q', str(sub_src)])
        with open(str(sub_src / 'brain.py'), 'w', encoding='utf-8') as handle:
            handle.write('# brain\n')
        _git(['-C', str(sub_src), 'add', '-A'])
        _git(['-C', str(sub_src), '-c', 'user.email=t@example.invalid',
              '-c', 'user.name=t', 'commit', '-q', '-m', 'brain'])
        # ⚠⚠⚥⚠§ **§5.175：子模块的 sha 显式取出来**（⚠ 不 clone 了 ⇒ ⇒ 不再靠 clone 顺带产出它）
        sub_sha = _git(['-C', str(sub_src), 'rev-parse',
                        'HEAD']).stdout.decode('utf-8', 'replace').strip()

        # ⚠ git 仓（⚠ 检出根两个提交；⚠ 安装位【不知道】检出根的最新提交）
        self.checkout_head = _make_checkout_repo(self.checkout_root)
        _add_submodule(self.checkout_root, sub_src, 'projects/omo', sub_sha)
        _make_repo(self.install_root, {'a.txt': 'other\n'}, 'install side')
        _add_submodule(self.install_root, sub_src, 'projects/omo', sub_sha)
        # ⚠⚠⚥ 安装位是【detached 在某个 SHA 上】的独立 clone ⇒ ⇒ 与真机同形
        install_head = _git(['-C', str(self.install_root), 'rev-parse',
                             'HEAD']).stdout.decode('utf-8', 'replace').strip()
        _git(['-C', str(self.install_root), 'checkout', '-q', '--detach',
              install_head])
        # ⚠⚠⚥ **检出根那份子模块是脏的**（⚠ 安装位那份是干净的）
        # ⚠ ⇒ ⇒ 这正是本波那个洞：⚠ 同一个 gitlink，⚠ 两种真身
        with open(str(self.checkout_root / 'projects' / 'omo' / 'local.py'),
                  'w', encoding='utf-8') as handle:
            handle.write('# local edit\n')

    def audit(self, **kwargs):
        params = dict(
            registry_path=str(self.registry),
            plist_dir=str(self.plist_dir),
            checkout_root=str(self.checkout_root),
            install_root=str(self.install_root),
            scope_prefix='resident.',
            launchctl_output=self.launchctl,
            crontab_text=self.crontab,
        )
        params.update(kwargs)
        return AUDIT.audit(**params)

    def by_label(self, data, label):
        for row in data['services']:
            if row['label'] == label:
                return row
        return None


# ─────────────────────────────────────────────────── ① registry 解析

class TestRegistryParsing(unittest.TestCase):
    def setUp(self):
        self.services = AUDIT.parse_registry(FIXTURE_REGISTRY)

    def test_every_service_block_is_parsed(self):
        self.assertEqual(len(self.services), 11)

    def test_enabled_true_and_false_are_distinguished(self):
        by_id = {item['id']: item for item in self.services}
        self.assertIs(by_id['resident.decision']['declared_enabled'], True)
        self.assertIs(by_id['resident.heartbeat']['declared_enabled'], False)

    def test_a_service_without_enabled_is_none_not_false(self):
        text = 'services:\n  - id: resident.x\n    label: com.l4.resident.x\n'
        row = AUDIT.parse_registry(text)[0]
        self.assertIsNone(row['declared_enabled'])

    def test_runtime_root_and_state_root_env_are_read(self):
        by_id = {item['id']: item for item in self.services}
        self.assertEqual(by_id['resident.decision']['declared_runtime_root'], 'install')
        self.assertEqual(by_id['resident.decision']['declared_state_root'],
                         '__CHECKOUT__')

    def test_comments_inside_the_environment_block_are_skipped(self):
        by_id = {item['id']: item for item in self.services}
        self.assertEqual(by_id['resident.decision']['declared_state_root'],
                         '__CHECKOUT__')

    def test_entrypoint_and_args_are_read(self):
        by_id = {item['id']: item for item in self.services}
        self.assertEqual(by_id['resident.decision']['declared_entrypoint'],
                         'lib/resident-role-tick.sh')
        self.assertEqual(by_id['resident.decision']['declared_args'], ['decision'])
        self.assertEqual(by_id['resident.event_ingest']['declared_args'], [])

    def test_a_value_containing_a_colon_does_not_break_the_block(self):
        """⚠⚠⚥ **⚠ 值里带冒号 ⇒ ⇒ 不许把后面的键吃掉**（⚠ 那是切块的经典坑）。"""
        by_id = {item['id']: item for item in self.services}
        self.assertEqual(by_id['resident.execute']['declared_interval_sec'], 120)

    def test_disabled_reason_is_kept_verbatim(self):
        by_id = {item['id']: item for item in self.services}
        reason = by_id['resident.heartbeat']['declared_disabled_reason']
        self.assertIn('com.omostation.resident-daemon', reason)
        self.assertIs(by_id['resident.heartbeat']['has_disabled_reason'], True)

    def test_config_source_and_content_digest_are_read(self):
        by_id = {item['id']: item for item in self.services}
        row = by_id['omostation.resident-daemon']
        self.assertTrue(row['declared_config_source'].endswith(
            'com.omostation.resident-daemon.plist'))
        self.assertTrue(row['declared_content_digest'].startswith('sha256:'))

    def test_a_nested_id_does_not_split_the_block(self):
        text = ('services:\n'
                '  - id: resident.a\n'
                '    label: com.l4.resident.a\n'
                '    depends_on:\n'
                '    - id: not-a-service\n'
                '    interval_sec: 60\n')
        services = AUDIT.parse_registry(text)
        self.assertEqual(len(services), 1)
        self.assertEqual(services[0]['id'], 'resident.a')
        self.assertEqual(services[0]['declared_interval_sec'], 60)


# ─────────────────────────────────────────────────── ② launchd 那一侧

class TestPlistReader(unittest.TestCase):
    def test_a_missing_plist_reports_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, status = AUDIT.read_plist(Path(tmp) / 'nope.plist')
        self.assertIsNone(data)
        self.assertEqual(status, 'MISSING')

    def test_a_corrupt_plist_reports_failed(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / 'broken.plist'
            with open(str(broken), 'w', encoding='utf-8') as handle:
                handle.write('not a plist at all')
            data, status = AUDIT.read_plist(broken)
        self.assertIsNone(data)
        self.assertEqual(status, 'FAILED')

    def test_the_arguments_and_interval_are_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'com.x.plist'
            _write_plist(path, ['/bin/bash', '/tmp/x.sh', 'role'], 120,
                         {'OMOSTATION_STATE_ROOT': '/tmp/state'})
            data, status = AUDIT.read_plist(path)
        self.assertEqual(status, 'OK')
        self.assertEqual(data['ProgramArguments'][1], '/tmp/x.sh')
        self.assertEqual(data['StartInterval'], 120)
        self.assertEqual(data['EnvironmentVariables']['OMOSTATION_STATE_ROOT'],
                         '/tmp/state')


class TestScriptOf(unittest.TestCase):
    def test_the_shell_wrapper_shape(self):
        """⚠ program 是壳 ⇒ ⇒ 真脚本在 argv[1]（⚠ §5.131 的方法学坑）。"""
        self.assertEqual(
            AUDIT.script_of(['/bin/bash', '/opt/x/resident-role-tick.sh', 'decision']),
            '/opt/x/resident-role-tick.sh')

    def test_the_script_as_program_shape(self):
        self.assertEqual(
            AUDIT.script_of(['/opt/x/resident-orchestrator-daemon.py']),
            '/opt/x/resident-orchestrator-daemon.py')

    def test_the_python_interpreter_shape(self):
        self.assertEqual(
            AUDIT.script_of(['/usr/bin/python3', '/opt/x/thing.py']),
            '/opt/x/thing.py')

    def test_an_unrecognisable_shape_is_none_not_a_guess(self):
        self.assertIsNone(AUDIT.script_of(['/usr/bin/python3', '-c', 'print(1)']))
        self.assertIsNone(AUDIT.script_of([]))


class TestCodeRootClassifier(unittest.TestCase):
    def setUp(self):
        self.roots = {'install': '/tmp/i', 'checkout': '/tmp/c'}

    def test_a_path_under_the_install_root(self):
        self.assertEqual(AUDIT.classify_code_root('/tmp/i/lib/x.sh', self.roots),
                         'install')

    def test_a_path_under_the_checkout_root(self):
        self.assertEqual(AUDIT.classify_code_root('/tmp/c/lib/x.sh', self.roots),
                         'checkout')

    def test_the_third_bucket_is_not_called_orphan(self):
        """⚠⚠⚥ 四仓布局下（§5.131）⚠「不在已声明的两个根里」**不等于「没人审」**。"""
        self.assertEqual(AUDIT.classify_code_root('/tmp/other/lib/x.sh', self.roots),
                         'outside_known_roots')
        self.assertNotEqual(AUDIT.ROOT_OUTSIDE, 'orphan')

    def test_no_path_is_none(self):
        self.assertIsNone(AUDIT.classify_code_root(None, self.roots))


class TestLaunchctlReader(unittest.TestCase):
    def test_the_labels_are_the_third_column(self):
        text = 'PID\tStatus\tLabel\n-\t0\tcom.a.b\n123\t0\tcom.c.d\n'
        self.assertEqual(AUDIT.parse_launchctl_list(text),
                         set(['com.a.b', 'com.c.d']))

    def test_an_unavailable_launchctl_is_none_not_an_empty_set(self):
        """⚠⚠⚥ 「一个都没加载」≠「读不到」⇒ ⇒ 不许折成空集。"""
        labels, status = AUDIT.read_launchctl(
            launchctl_output=None, runner=lambda: (None, 'UNAVAILABLE'))
        self.assertIsNone(labels)
        self.assertEqual(status, 'UNAVAILABLE')

    def test_an_injected_launchctl_output_wins(self):
        labels, status = AUDIT.read_launchctl(
            launchctl_output='PID\tStatus\tLabel\n-\t0\tcom.a\n',
            runner=lambda: (None, 'UNAVAILABLE'))
        self.assertEqual(labels, set(['com.a']))
        self.assertEqual(status, 'OK')


# ─────────────────────────────────────────────────── ③ crontab 与守卫

class TestCrontabParser(unittest.TestCase):
    def test_the_check_flag_is_seen(self):
        text = '37 8 * * * /bin/bash /tmp/x/anchor.sh --check >> /tmp/x/log 2>&1\n'
        entry = AUDIT.parse_crontab(text)[0]
        self.assertTrue(entry['has_check_flag'])
        self.assertEqual(entry['script'], '/tmp/x/anchor.sh')
        self.assertEqual(entry['log_path'], '/tmp/x/log')

    def test_an_entry_without_the_check_flag_is_not_a_watcher(self):
        text = '37 8 * * * /bin/bash /tmp/x/anchor.sh >> /tmp/x/log 2>&1\n'
        entry = AUDIT.parse_crontab(text)[0]
        self.assertFalse(entry['has_check_flag'])

    def test_comment_and_env_lines_are_ignored(self):
        text = ('# comment\n'
                'PATH=/usr/bin\n'
                '37 8 * * * /bin/bash /tmp/x/anchor.sh --check >> /tmp/x/log 2>&1\n')
        entries = AUDIT.parse_crontab(text)
        self.assertEqual(len(entries), 1)

    def test_a_short_line_is_ignored(self):
        self.assertEqual(AUDIT.parse_crontab('37 8 * * *\n'), [])


class TestGuardLogParser(unittest.TestCase):
    def test_the_last_record_is_behind_not_unknown(self):
        """⚠⚠⚥ **⚠ 按【行】算会读成 UNKNOWN** ⇒ ⇒ 那是一条假读数。"""
        parsed = AUDIT.parse_guard_log(FIXTURE_GUARD_LOG)
        self.assertEqual(parsed['last_status'], 'BEHIND')
        self.assertEqual(parsed['behind_records'], 2)
        self.assertEqual(parsed['aligned_records'], 1)

    def test_the_lag_is_not_countable(self):
        """⚠⚠⚥ **⚠ 落后数是 `?`** ⇒ ⇒ 那正是本波那个洞本身。"""
        parsed = AUDIT.parse_guard_log(FIXTURE_GUARD_LOG)
        self.assertIs(parsed['lag_countable'], False)
        self.assertIsNone(parsed['lag_count'])

    def test_the_countable_lag_is_read(self):
        parsed = AUDIT.parse_guard_log(FIXTURE_GUARD_LOG_COUNTABLE)
        self.assertIs(parsed['lag_countable'], True)
        self.assertEqual(parsed['lag_count'], 21)

    def test_it_says_the_family_runs_old_code(self):
        self.assertIs(AUDIT.parse_guard_log(FIXTURE_GUARD_LOG)['says_old_code'], True)

    def test_unfamiliar_wording_degrades_to_unknown_not_aligned(self):
        parsed = AUDIT.parse_guard_log('完全换了措辞的一行\n')
        self.assertEqual(parsed['last_status'], 'UNKNOWN')
        self.assertIs(parsed['says_old_code'], False)

    def test_an_empty_log(self):
        parsed = AUDIT.parse_guard_log('')
        self.assertIsNone(parsed['last_status'])
        self.assertEqual(parsed['records'], 0)


class TestMentionedLabels(unittest.TestCase):
    def test_the_named_substitute_is_found(self):
        known = ['com.l4.resident.heartbeat', 'com.omostation.resident-daemon']
        found = AUDIT.mentioned_labels(
            '同职能由 com.omostation.resident-daemon 承担', known)
        self.assertEqual(found, ['com.omostation.resident-daemon'])

    def test_a_longer_label_is_not_matched(self):
        known = ['com.l4.resident.decision']
        found = AUDIT.mentioned_labels('com.l4.resident.decision-extra 承担', known)
        self.assertEqual(found, [])


# ─────────────────────────────────────────────────── ④ 只读 git 读数

class TestGitState(unittest.TestCase):
    def test_a_missing_root_is_not_present(self):
        state = AUDIT.git_state('/nonexistent/path/for/this/test')
        self.assertIs(state['present'], False)
        self.assertIsNone(state['head'])
        self.assertIsNone(state['detached'])

    def test_a_detached_head_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            install = Path(tmp) / 'install'
            head = _make_repo(install, {'a.txt': 'one\n'}, 'first')
            _git(['-C', str(install), 'checkout', '-q', '--detach', head])
            state = AUDIT.git_state(install)
        self.assertIs(state['present'], True)
        self.assertIs(state['detached'], True)
        self.assertEqual(state['head'], head)

    def test_a_branch_head_is_not_detached(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            _make_repo(repo, {'a.txt': 'one\n'}, 'first')
            state = AUDIT.git_state(repo)
        self.assertIs(state['detached'], False)
        self.assertIsNotNone(state['branch'])

    def test_the_lag_is_counted_when_the_target_is_known(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'checkout'
            install = Path(tmp) / 'install'
            head = _make_checkout_repo(checkout)
            _git(['clone', '-q', str(checkout), str(install)])
            _git(['-C', str(install), 'checkout', '-q', '--detach',
                  head + '~1'])
            state = AUDIT.git_state(install, target_head=head)
        self.assertEqual(state['behind'], 1)
        self.assertIsNone(state['behind_count_error'])

    def test_the_lag_is_not_countable_when_the_target_is_unknown(self):
        """⚠⚠⚥ **⚠ 这正是守卫自己栽的地方** ⇒ ⇒ 不可判 ≠ 0。"""
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'checkout'
            install = Path(tmp) / 'install'
            head = _make_checkout_repo(checkout)
            _make_repo(install, {'a.txt': 'unrelated\n'}, 'other')
            state = AUDIT.git_state(install, target_head=head)
        self.assertIsNone(state['behind'])
        self.assertIsNotNone(state['behind_count_error'])

    def test_the_submodule_paths_are_read_from_gitmodules(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            repo.mkdir(parents=True)
            with open(str(repo / '.gitmodules'), 'w', encoding='utf-8') as handle:
                handle.write('[submodule "projects/omo"]\n'
                             '\tpath = projects/omo\n'
                             '\turl = git@example.invalid:o/omo.git\n')
            paths = AUDIT._submodule_paths(repo)
        self.assertEqual(paths, ['projects/omo'])


# ─────────────────────────────────────────────────── ⑤ 整场对账

class TestAuditIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bundle = FixtureBundle(self.tmp.name)
        self.data = self.bundle.audit()

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_code_root_is_split(self):
        """⚠⚠⚥ **⚠ 6 个跑安装位 · 4 个跑检出根** ⇒ ⇒ 「同一脚本的两份副本」。"""
        roots = self.data['code_roots']
        self.assertEqual(sorted(roots), ['checkout', 'install'])
        self.assertEqual(len(roots['install']), 6)
        self.assertEqual(len(roots['checkout']), 4)
        self.assertIs(self.data['split_across_code_roots'], True)

    def test_the_state_root_is_shared_by_both_code_roots(self):
        """⚠⚠⚥ **⚠ 代码根分裂，⚠ 状态根没分裂** ⇒ ⇒ 同一个状态机两份代码。"""
        self.assertEqual(len(self.data['distinct_state_roots']), 1)
        self.assertIs(self.data['shared_state_root_across_code_roots'], True)

    def test_the_declared_disabled_ones_are_loaded(self):
        """⚠⚠⚥ **⚠ 声明面说关着，⚠ 实际面说加载着** ⇒ ⇒ 4 个。"""
        self.assertEqual(
            sorted(self.data['gaps']['declared_disabled_but_loaded']),
            ['com.l4.resident.heartbeat', 'com.l4.resident.monitor',
             'com.l4.resident.orchestrator', 'com.l4.resident.sediment'])

    def test_a_declared_enabled_service_that_is_not_loaded_is_named(self):
        """⚠⚠⚥ **⚠ 声明开着、⚠ 实际没加载** ⇒ ⇒ 那条差集不许空。"""
        self.assertEqual(self.data['gaps']['declared_enabled_but_not_loaded'],
                         ['com.l4.resident.signals'])

    def test_without_launchctl_the_per_service_loaded_flag_is_none(self):
        """⚠⚠⚥ **⚠ 读不到 launchctl ⇒ ⇒ 每条服务的「实际加载」也是 `None`。"""
        data = self.bundle.audit(launchctl_output=None,
                                 launchctl_runner=lambda: (None, 'UNAVAILABLE'))
        for row in data['services']:
            self.assertIsNone(row['actual_loaded'])

    def test_the_named_substitute_is_not_running(self):
        """⚠⚠⚥ **⚠「关着，因为 X 承担」⇒ ⇒ 而 X 根本没跑**。"""
        pairs = self.data['gaps']['disabled_because_of_substitute_not_running']
        self.assertEqual(len(pairs), 4)
        for pair in pairs:
            self.assertTrue(pair.endswith('->com.omostation.resident-daemon'))
        for item in self.data['substitutes']:
            self.assertIs(item['substitute_loaded'], False)
            self.assertIs(item['substitute_plist_present'], False)

    def test_the_guard_reports_behind_and_cannot_count(self):
        """⚠⚠⚥ **⚠ 守卫在报警，⚠ 而它数不出落后几个提交**。"""
        self.assertEqual(self.data['watcher_count'], 1)
        watcher = self.data['watchers'][0]
        self.assertTrue(watcher['has_check_flag'])
        self.assertEqual(watcher['log']['last_status'], 'BEHIND')
        self.assertIs(watcher['log']['lag_countable'], False)
        self.assertIs(watcher['log']['says_old_code'], True)
        self.assertEqual(len(self.data['watchers_reporting_behind']), 1)
        self.assertEqual(len(self.data['watchers_lag_not_countable']), 1)

    def test_the_install_root_is_detached_and_its_lag_is_not_countable(self):
        """⚠⚠⚥ **⚠ 安装位 detached ⇒ ⇒ 落后数【数不出来】**（⚠ 同守卫那个盲点）。"""
        gitdata = self.data['git']
        self.assertIs(gitdata['install']['detached'], True)
        self.assertIsNone(gitdata['install']['behind'])
        self.assertIsNotNone(gitdata['install']['behind_count_error'])
        self.assertIs(gitdata['checkout']['detached'], False)

    def test_the_declared_runtime_root_matches_the_actual_one(self):
        """⚠⚠⚥ **⚠ registry 没撒谎** ⇒ ⇒ 这条差集必须是空的。"""
        self.assertEqual(self.data['gaps']['declared_runtime_root_mismatch'], [])
        self.assertEqual(self.data['gaps']['declared_interval_mismatch'], [])
        self.assertEqual(self.data['gaps']['declared_entrypoint_mismatch'], [])

    def test_the_intervals_are_read_from_the_plists(self):
        row = self.bundle.by_label(self.data, 'com.l4.resident.promote')
        self.assertEqual(row['declared_interval_sec'], 600)
        self.assertEqual(row['actual_interval_sec'], 600)

    def test_an_interval_mismatch_is_detected(self):
        """⚠⚠⚥ **⚠ 读得到但对不上** ⇒ ⇒ 与【读不到】分开。"""
        _write_plist(self.bundle.plist_dir / 'com.l4.resident.promote.plist',
                     ['/bin/bash', str(self.bundle.install_root / 'lib'
                                       / 'resident-role-tick.sh'), 'promote'], 999)
        data = self.bundle.audit()
        self.assertEqual(data['gaps']['declared_interval_mismatch'],
                         ['com.l4.resident.promote'])
        self.assertEqual(data['gaps']['declared_interval_unreadable'], [])

    def test_a_missing_plist_is_unreadable_not_equal(self):
        """⚠⚠⚥ **⚠ 没有 plist ≠ 「没有差异」** ⇒ ⇒ 不许把差集洗成空。"""
        os.remove(str(self.bundle.plist_dir / 'com.l4.resident.promote.plist'))
        data = self.bundle.audit()
        self.assertEqual(data['gaps']['declared_interval_mismatch'], [])
        self.assertEqual(data['gaps']['declared_interval_unreadable'],
                         ['com.l4.resident.promote'])

    def test_an_entrypoint_mismatch_is_detected(self):
        _write_plist(self.bundle.plist_dir / 'com.l4.resident.decision.plist',
                     ['/bin/bash', str(self.bundle.install_root / 'lib'
                                       / 'resident-event-ingest.sh'), 'decision'], 120,
                     {'OMOSTATION_STATE_ROOT': str(self.bundle.checkout_root)})
        data = self.bundle.audit()
        self.assertEqual(data['gaps']['declared_entrypoint_mismatch'],
                         ['com.l4.resident.decision'])

    def test_without_launchctl_the_loaded_dependent_gaps_are_none(self):
        """⚠⚠⚥ **⚠ 不可判不许折成空列表** ⇒ ⇒ 必须是 `None`。"""
        data = self.bundle.audit(launchctl_output=None,
                                 launchctl_runner=lambda: (None, 'UNAVAILABLE'))
        gaps = data['gaps']
        self.assertIsNone(gaps['declared_disabled_but_loaded'])
        self.assertIsNone(gaps['declared_enabled_but_not_loaded'])
        self.assertIsNone(data['launchctl']['labels'])

    def test_with_launchctl_the_loaded_dependent_gaps_are_lists(self):
        data = self.bundle.audit()
        self.assertIsInstance(data['gaps']['declared_disabled_but_loaded'], list)
        self.assertIsInstance(data['gaps']['declared_enabled_but_not_loaded'], list)

    def test_the_watchers_are_none_when_the_crontab_cannot_be_read(self):
        data = self.bundle.audit(crontab_text=None, crontab_path='/nonexistent/crontab')
        self.assertIsNone(data['watcher_count'])
        self.assertIsNone(data['watchers'])

    def test_a_runtime_root_mismatch_is_detected(self):
        """⚠⚠⚥ **⚠ 声明跑安装位，⚠ 实际跑检出根** ⇒ ⇒ 那条差集不许空。"""
        _write_plist(self.bundle.plist_dir / 'com.l4.resident.decision.plist',
                     ['/bin/bash', str(self.bundle.checkout_root / 'lib'
                                       / 'resident-role-tick.sh'), 'decision'],
                     120,
                     {'OMOSTATION_STATE_ROOT': str(self.bundle.checkout_root)})
        data = self.bundle.audit()
        self.assertEqual(data['gaps']['declared_runtime_root_mismatch'],
                         ['com.l4.resident.decision'])

    def test_the_checkout_submodule_is_dirty_and_the_install_one_is_clean(self):
        """⚠⚠⚥ **⚠ 同一个 gitlink，⚠ 两份真身**（⚠ 检出根那份脏）。"""
        gitdata = self.data['git']
        self.assertEqual(gitdata['submodule_dirty'], ['projects/omo'])
        self.assertEqual(gitdata['submodule_dirty_in_install'], [])
        self.assertEqual(gitdata['submodule_head_mismatch'], [])

    def test_the_declared_config_source_missing_is_reported(self):
        """⚠⚠⚥ 那个替身【声明了 config_source】⇒ ⇒ 而文件不存在。"""
        missing = self.data['gaps']['declared_config_source_missing']
        self.assertIn('com.omostation.resident-daemon', missing)

    def test_the_fixture_has_no_machine_relative_path(self):
        """⚠⚠⚥⚠▣ **⚠ 夹具不许引用这台机的真状态**（⚠ 两机复验抓出来的）。

        ⚠ ⚠⚠⚥ **实测（MBP）**：⚠ 夹具里的 `config_source` 原本写着
        ⚠ `~/Library/LaunchAgents/com.omostation.resident-daemon.plist`
        ⇒ ⇒ mini 上那个文件【不存在】⇒ ⇒ 读数非空
        ⇒ ⇒ 而 **MBP 上它【真的存在】** ⇒ ⇒ 读数空
        ⇒ ⇒ ⇒ **⇒ 同一个夹具在两台机上给出不同答案 ⇒ ⇒ 那不是 hermetic**
        """
        self.assertNotIn('~/', FIXTURE_REGISTRY)
        self.assertIn('__PLISTDIR__', FIXTURE_REGISTRY)
        row = self.bundle.by_label(self.data, 'com.omostation.resident-daemon')
        self.assertIsNone(row)  # ⚠ 它在 scope 之外
        declared = [item for item in AUDIT.parse_registry(
            FIXTURE_REGISTRY.replace('__CHECKOUT__', str(self.bundle.checkout_root))
            .replace('__PLISTDIR__', str(self.bundle.plist_dir)))
            if item['label'] == 'com.omostation.resident-daemon']
        self.assertEqual(len(declared), 1)
        self.assertTrue(declared[0]['declared_config_source'].startswith(
            str(self.bundle.plist_dir)))

    def test_the_readings_are_json_serialisable(self):
        payload = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertTrue(payload)

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)


class TestTheFixtureDoesNotClone(unittest.TestCase):
    """⚠⚠⚥⚠§ **§5.175：夹具里【不许有真 clone】** ——

    ⚠⚠⚥⚠§ **为什么**（⚠ 真机实测 · 2026-11-02 · MBP）：⚠ 真 `git submodule add`
    是一次**本地 clone** ⇒ ⇒ 在负载高时 **30 秒超时**
    ⇒ ⇒ ⇒ **一个 `setUp` 里的异常连坐 22 条**（⚠ 全套 844 秒 ⇒ 平常 174 秒）
    ⇒ ⇒ 而判据只读三样东西 ⇒ ⇒ ⇒ 那就按那三样【搭】出来 ⇒ ⇒ **零 clone**

    ⚠⚠⚥ **⚠ 而「零 clone」不许等于「少读一样东西」** ⇒ ⇒
      ① `.gitmodules` 里的 `path` · ② 子模块的 `rev-parse HEAD` · ③ 子模块的 `status --porcelain`
    ⇒ ⇒ ⇒ **三样都还是真 git 读出来的** ⇒ ⇒ ⇒ **不是行为巧合**（⚠ §5.52 的纪律）
    """

    def test_the_fixture_runs_no_submodule_command_at_all(self):
        """⚠⚠⚥ **⚠ 运行期形状合同**（⚠ 不是静态 grep —— ⚠ 那会撞上它自己）。

        ⚠ **判据**：⚠ 造夹具的整个过程里，⚠ **一条 `submodule` 子命令都不许跑**
        ⇒ ⇒ ⇒ 真 clone 不可能发生 ⇒ ⇒ ⇒ 慢机器上不会 30 秒超时 ⇒ ⇒ ⇒ 不会连坐一族
        """
        calls = []
        original = globals()['_git']

        def spy(args, cwd=None):
            calls.append(list(args))
            return original(args, cwd=cwd)

        globals()['_git'] = spy
        try:
            with tempfile.TemporaryDirectory() as tmp:
                FixtureBundle(tmp)
        finally:
            globals()['_git'] = original
        offenders = [call for call in calls if 'submodule' in call]
        self.assertEqual(offenders, [],
                         '⚠⚠ 造夹具时又跑了 submodule 子命令（⚠ 那意味着真 clone）⇒ ⇒ '
                         '慢机器上会 30 秒超时 ⇒ ⇒ 一个异常连坐一族（§5.175）：%s' % offenders)

    def test_the_two_roots_share_one_gitlink_sha(self):
        """⚠⚠⚥ **⚠ 两个根的子模块 HEAD 必须是同一个真 sha**（⚠ 不是 None、不是各编各的）。"""
        with tempfile.TemporaryDirectory() as tmp:
            bundle = FixtureBundle(tmp)
            checkout_head = _git(['-C', str(bundle.checkout_root / 'projects' / 'omo'),
                                  'rev-parse', 'HEAD']).stdout.decode('utf-8', 'replace').strip()
            install_head = _git(['-C', str(bundle.install_root / 'projects' / 'omo'),
                                 'rev-parse', 'HEAD']).stdout.decode('utf-8', 'replace').strip()
        self.assertEqual(len(checkout_head), 40,
                         '⚠⚠ 子模块 HEAD 不是真 sha：%r' % checkout_head)
        self.assertEqual(checkout_head, install_head,
                         '⚠⚠ 两个根的子模块 HEAD 不一致 ⇒ ⇒ 那不是「同一个 gitlink」')

    def test_the_submodule_worktrees_are_really_dirty_and_clean(self):
        """⚠⚠⚥ **⚠ 脏/干净仍由真 git 读出来**（⚠ 检出根那份脏 · ⚠ 安装位那份干净）。"""
        with tempfile.TemporaryDirectory() as tmp:
            bundle = FixtureBundle(tmp)
            checkout_status = _git(['-C', str(bundle.checkout_root / 'projects' / 'omo'),
                                    'status', '--porcelain']).stdout.decode('utf-8', 'replace')
            install_status = _git(['-C', str(bundle.install_root / 'projects' / 'omo'),
                                   'status', '--porcelain']).stdout.decode('utf-8', 'replace')
        self.assertIn('local.py', checkout_status,
                      '⚠⚠ 检出根那份子模块不脏 ⇒ ⇒ 判据读到的「两份真身」没了')
        self.assertEqual(install_status.strip(), '',
                         '⚠⚠ 安装位那份子模块也脏了：%r' % install_status)

    def test_the_submodule_path_is_still_derived_from_gitmodules(self):
        """⚠⚠⚥ **⚠ 路径不许写死**（⚠ 判据是从 `.gitmodules` 推出来的 ⇒ ⇒ 夹具必须真的写那份文件）。"""
        with tempfile.TemporaryDirectory() as tmp:
            bundle = FixtureBundle(tmp)
            text = (bundle.checkout_root / '.gitmodules').read_text(encoding='utf-8')
            paths = AUDIT._submodule_paths(bundle.checkout_root)
        self.assertIn('path = projects/omo', text)
        self.assertEqual(paths, ['projects/omo'])


# ─────────────────────────────────────────────────── ⑥ 真仓断言

class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。

    ⚠⚠⚥⚠▣ **⚠ 而且不许依赖【本机产物】**（⚠ 推广规则第三百三十版）——
    ⚠ `reports/*` 被 `.gitignore` 忽略 ⇒ ⇒ CI runner 上压根没有。
    """

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥⚠▣ **⚠ §5.115**：⚠ 不许 `subprocess.run` / `check_output` / `check_call`。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                    and fn.value.id == 'subprocess' \
                    and fn.attr in ('run', 'check_output', 'check_call'):
                bad.append(fn.attr)
        self.assertEqual(bad, [])

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 门禁面不变 41**（⚠ 遵守「不再加门禁」）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            text = fh.read()
        tree = ast.parse(text)
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.131', text)
        self.assertIn('resident_tick_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百三十四', '第三百三十五', '第三百三十六'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/resident_tick_audit.py', text)
        self.assertIn('tests/test_resident_tick_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(actions, encoding='utf-8') as fh:
            text = fh.read()
        # ⚠⚠⚥ USER-ACTIONS 的条目编号形态是 `**75.`
        self.assertRegex(text, r'(?m)^- \[.\] \*\*75\. ')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(workflow, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_resident_tick_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5131_MUTS', text)
        self.assertIn("'s5131'", text)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""**「大脑常驻族」的记账方对账** —— 谁在驱动同一个状态机？它们跑的是哪份代码？（只读 · §5.131）

⚠⚠⚥⚠▣ **这一波问的是「同一个大脑状态机，被几个 job 驱动、它们跑的是哪份代码」**

⚠ **⚠ 实测答案是：⚠ 9 个 job 驱动同一个状态机，⚠ 而它们跑的是【同一脚本的两份副本】**

⚠ ① **声明面** —— omostation 仓的 `.omo/_truth/registry/services.yaml`
⚠   ⇒ ⇒ 它给每个服务声明：`enabled` · `runtime_root` · `program.entrypoint`
⚠        · `interval_sec` · `environment.OMOSTATION_STATE_ROOT` · `disabled_reason`
⚠   ⇒ ⇒ ⚠ **它没说谎**（⚠ 实测：声明的代码根、间隔、状态根【全都对得上】）
⚠ ② **实际面** —— `~/Library/LaunchAgents/*.plist` ＋ `launchctl list`
⚠   ⇒ ⇒ ⚠ **但 registry 说 `enabled: false` 的 4 个，⚠ 实际全都加载着**
⚠   ⇒ ⇒ ⇒ 且 `com.l4.resident.orchestrator` **此刻有活 PID**
⚠ ③ **代码面** —— ⚠ **同一个仓库的两个检出根**：
⚠   · 安装位 `~/.local/opt/omostation`（⚠ **detached HEAD**）⇒ 6 个 job 跑它
⚠   · 检出根 `~/Workspace`（⚠ `main`）⇒ 3 个 job ＋ orchestrator 跑它
⚠   ⇒ ⇒ ⇒ **逐字节相同的是【入口脚本】，⚠ 不是它们背后的那棵树**
⚠   ⇒ ⇒ ⇒ 两棵树差 **21 个提交**，⚠ 而检出根那份的 `projects/omo` 子模块【是脏的】
⚠ ④ **守卫面** —— ⚠ **为这件事专门建的守卫**：⚠ cron 每天跑 `anchor-install-root.sh --check`
⚠   ⇒ ⇒ ⚠ 它**只报不修**（⚠ `--check` 分支只 `exit 1`）
⚠   ⇒ ⇒ ⚠ 它**连落后几个提交都数不出来**（⚠ 日志里写的是 `? 个提交`）
⚠   ⇒ ⇒ ⇒ ⇒ **⇒⇒ 守卫天天在喊「常驻族在跑旧代码」，⚠ 而喊给一个没人看的日志**

⚠⚠⚥⚠▣ **⚠ 危害（单独验）** —— 守卫脚本自己的注释写着：
⚠ 「不重锚则常驻族 6 条 `runtime_root=install` 的服务会**静默跑旧代码**」
⚠ ⇒ ⇒ ⚠ **这句话现在是真的**：⚠ 日志最后两条都写着「常驻族在跑旧代码」
⚠ ⇒ ⇒ ⚠ **危害不是「可能会发生」，⚠ 是「已经在发生，⚠ 只是没人看」**

⚠ **只读**：⚠ 只读 registry 文本 ＋ launchd plist ＋ `launchctl list` ＋ `crontab -l`
⚠ ＋ 守卫日志 ＋ 两个检出根的 **只读 git 读数**
⚠ ⇒ ⇒ **不写任何文件、不改任何注册、不重锚、不拉取、不启停任何服务**

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

⚠⚠⚥ **⚠ 三态不许折**（§5.60 家族）：⚠「读不到」≠「没加载」≠「没有」
⚠ ⇒ ⇒ `launchctl` 拿不到 ⇒ ⇒ **依赖它的读数是 `None`，⚠ 不是空列表**

用法：
    python3 scripts/resident_tick_audit.py
    python3 scripts/resident_tick_audit.py --json
    python3 scripts/resident_tick_audit.py --scope-prefix resident.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
from _bounded_read import run_compat  # noqa: E402  —— 共享实现唯一一份字节

#: ⚠ registry 里服务清单的相对路径（⚠ 相对【根】⇒ ⇒ 两个根各有一份）
DEFAULT_REGISTRY_REL = '.omo/_truth/registry/services.yaml'
DEFAULT_CHECKOUT_ROOT = '~/Workspace'
DEFAULT_INSTALL_ROOT = '~/.local/opt/omostation'
DEFAULT_PLIST_DIR = '~/Library/LaunchAgents'

#: ⚠ **scope 是 registry 里的 id 前缀**（⚠ 可注入 ⇒ ⇒ 判据不许把范围写死）
DEFAULT_SCOPE_PREFIX = 'resident.'

#: ⚠ 状态根的环境变量名（⚠ omostation 侧 ADR-0456 B4b 显式声明的那一个）
STATE_ROOT_ENV = 'OMOSTATION_STATE_ROOT'

#: ⚠ 两个已知代码根的**名字**（⚠ 路径可注入）
ROOT_INSTALL = 'install'
ROOT_CHECKOUT = 'checkout'
#: ⚠⚠⚥ **第三个桶不许叫「孤儿」** —— 四仓布局下（§5.131）⚠ 它可能在
#:   omostation / local-ops / dotfiles 仓里 ⇒ ⇒ 「不在已声明的两个根里」
#:   **不等于「没人审」** ⇒ ⇒ ⇒ 所以桶名必须写死口径
ROOT_OUTSIDE = 'outside_known_roots'

#: ⚠ 「真脚本」的后缀（⚠ 按【写法/调用点】全管：⚠ program 可能是壳）
SCRIPT_SUFFIXES = ('.sh', '.py', '.bash', '.zsh', '.pl', '.rb')

#: ⚠⚠⚥ **守卫日志的措辞来自 omostation 仓的 `bin/ssot/anchor-install-root.sh`**
#: ⚠ 措辞变了 ⇒ ⇒ 本判据的读数退化成 `UNKNOWN`（⚠ **不是假绿**）
GUARD_ALIGNED_MARK = '锚点一致'
GUARD_BEHIND_MARK = '锚点落后'
GUARD_OLD_CODE_MARK = '常驻族在跑旧代码'
GUARD_LAG_RE = re.compile(r'锚点落后\s+(\S+?)\s+个提交')

_ID_LINE = re.compile(r'^(\s*)-\s+id:\s*(\S+)\s*$')
_KEY_LINE = re.compile(r'^(\s*)([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$')


# ────────────────────────────────────────────────────────────── registry 解析

def _split_service_blocks(lines):
    """把 services.yaml 的行切成【每个服务一块】。

    ⚠ **只认与首个 `- id:` 同缩进**的那些行 ⇒ ⇒ 嵌套列表里的 `- id:` 不会误切。
    """
    blocks = []
    base = None
    cur = None
    for line in lines:
        matched = _ID_LINE.match(line)
        if matched:
            indent = len(matched.group(1))
            if base is None:
                base = indent
            if indent != base:
                if cur is not None:
                    cur['lines'].append(line)
                continue
            cur = {'id': matched.group(2), 'lines': []}
            blocks.append(cur)
            continue
        if cur is not None:
            cur['lines'].append(line)
    return blocks


def _block_keys(block):
    """块里所有 `key: value` 行 ⇒ `[(indent, key, value, index)]`（⚠ 注释不算）。"""
    out = []
    for index, line in enumerate(block['lines']):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        matched = _KEY_LINE.match(line)
        if matched:
            out.append((len(matched.group(1)), matched.group(2), matched.group(3), index))
    return out


def _base_indent(block):
    keys = _block_keys(block)
    return min((item[0] for item in keys), default=0)


def _top_scalar(block, key):
    """块【顶层】的 `key: value`（⚠ 嵌套子块里的同名字段不算）。"""
    base = _base_indent(block)
    for indent, name, value, _index in _block_keys(block):
        if name == key and indent == base:
            return value
    return None


def _sub_lines(block, key, allow_same_indent_list=False):
    """`key:` 那个子块里的行（⚠ 缩进更深的那几行）。

    ⚠⚠⚥ **⚠ YAML 的块序列可以与父键【同缩进】** ——
    ⚠ `args:` 下面那几行 `- decision` 就是同缩进的 ⇒ ⇒
    ⚠ 只认「更深缩进」⇒ ⇒ **列表永远是空的** ⇒ ⇒ 那是假读数。
    """
    base = _base_indent(block)
    for indent, name, _value, index in _block_keys(block):
        if name == key and indent == base:
            out = []
            for line in block['lines'][index + 1:]:
                if not line.strip():
                    continue
                current = len(line) - len(line.lstrip())
                if current > indent:
                    out.append(line)
                    continue
                if (allow_same_indent_list and current == indent
                        and line.strip().startswith('- ')):
                    out.append(line)
                    continue
                break
            return out
    return []


def _sub_scalar(block, parent, key):
    """`parent:` 子块里的 `key: value`（⚠ 注释行跳过）。"""
    for line in _sub_lines(block, parent):
        stripped = line.strip()
        if stripped.startswith('#'):
            continue
        matched = _KEY_LINE.match(stripped)
        if matched and matched.group(2) == key:
            return matched.group(3).strip()
    return None


def _sub_list(block, parent):
    """`parent:` 子块里的列表项（⚠ 去掉 `- ` 前缀）。"""
    out = []
    for line in _sub_lines(block, parent, allow_same_indent_list=True):
        stripped = line.strip()
        if stripped.startswith('#'):
            continue
        if stripped.startswith('- '):
            out.append(stripped[2:].strip())
    return out


def _as_bool(value):
    """⚠ 认不出就是 `None`（⚠ 不可判 ≠ False）。"""
    if value is None:
        return None
    low = value.strip().strip('"\'').lower()
    if low in ('true', 'yes'):
        return True
    if low in ('false', 'no'):
        return False
    return None


def _as_int(value):
    if value is None:
        return None
    try:
        return int(value.strip().strip('"\''))
    except (TypeError, ValueError):
        return None


def parse_registry(text):
    """解析 services.yaml ⇒ **服务声明列表**。

    ⚠ **只取需要的标量字段** ⇒ ⇒ 仓内项目检查要求 stdlib-only（⚠ 不引 PyYAML）。
    ⚠ **字段名不许有歧义**：⚠ `enabled` 是【registry 声明的开/关】，
    ⚠   不是【实际有没有加载】⇒ ⇒ 两者必须分两处读。
    """
    services = []
    for block in _split_service_blocks(text.splitlines()):
        services.append({
            'id': block['id'],
            'label': _top_scalar(block, 'label'),
            'declared_enabled': _as_bool(_top_scalar(block, 'enabled')),
            'declared_runtime_root': _top_scalar(block, 'runtime_root'),
            'declared_entrypoint': _sub_scalar(block, 'program', 'entrypoint'),
            'declared_interpreter': _sub_scalar(block, 'program', 'interpreter'),
            'declared_args': _sub_list(block, 'args'),
            'declared_interval_sec': _as_int(_top_scalar(block, 'interval_sec')),
            'declared_state_root': _sub_scalar(block, 'environment', STATE_ROOT_ENV),
            'declared_config_source': _top_scalar(block, 'config_source'),
            'declared_content_digest': _top_scalar(block, 'content_digest'),
            'declared_disabled_reason': _top_scalar(block, 'disabled_reason'),
            'has_disabled_reason': _top_scalar(block, 'disabled_reason') is not None,
        })
    return services


# ────────────────────────────────────────────────────────────── launchd 那一侧

def read_plist(path):
    """读一个 launchd plist ⇒ **(data|None, status)**。

    ⚠ status ∈ `OK` / `MISSING` / `FAILED` ⇒ ⇒ **三态不许折**。
    """
    # ⚠⚠⚥⚠▣ **§5.150：读法走共享那份**（⚠ 唯一真源 ⇒ ⇒ 三态不许折）
    read = _pr.read_plist(path)
    if read.get('state') == 'OK':
        return read.get('data'), 'OK'
    if read.get('state') == 'MISSING':
        return None, 'MISSING'
    return None, 'FAILED'


def script_of(argv):
    """从 `ProgramArguments` 里认出【真脚本】。

    ⚠⚠⚥ **两种形状都得管**（⚠ §5.131 的方法学坑）：
      ① program 就是脚本 ⇒ `['/x/y.py']`
      ② program 是壳   ⇒ `['/bin/bash', '/x/y.sh', 'role']`
    ⚠ **认不出就是 `None`**（⚠ 不可判 ≠ 没有）。
    """
    if not argv:
        return None
    for element in argv:
        text = str(element)
        if text.lower().endswith(SCRIPT_SUFFIXES):
            return text
    return None


def parse_launchctl_list(text):
    """`launchctl list` 的输出 ⇒ **label 集合**（⚠ 第 3 列是 label）。"""
    labels = set()
    for line in text.splitlines()[1:]:
        parts = line.split('\t')
        if len(parts) >= 3:
            name = parts[2].strip()
            if name:
                labels.add(name)
    return labels


def read_launchctl(launchctl_output=None, timeout=10, runner=None):
    """⇒ **(labels|None, status)**。

    ⚠⚠⚥ **拿不到 ⇒ `labels` 是 `None`**（⚠ 不可判）⇒ ⇒ 调用方不许折成空集
    ⚠ ⇒ ⇒ 【空集】＝【一个都没加载】⇒ ⇒ **那是假读数**。

    ⚠⚠⚥ **⚠ `runner` 是【可注入的读取器】** —— ⚠ 没有它，⚠ 这条路径在
    ⚠ 有 launchd 的机器上永远测不到 ⇒ ⇒ ⇒ **测不到的路径 = 假绿**。
    """
    if launchctl_output is not None:
        return parse_launchctl_list(launchctl_output), 'OK'
    if runner is not None:
        return runner()
    try:
        proc = run_compat(['/bin/launchctl', 'list'], timeout=timeout)
    except Exception:
        return None, 'UNAVAILABLE'
    out = proc.stdout
    if isinstance(out, bytes):
        out = out.decode('utf-8', 'replace')
    return parse_launchctl_list(out or ''), 'OK'


# ────────────────────────────────────────────────────────────── 根的归类

def _norm_forms(path):
    """一个路径的两种归一形式（⚠ 软链 / 挂载点两侧都要能对上）。"""
    expanded = os.path.expanduser(str(path))
    return (os.path.abspath(expanded), os.path.realpath(expanded))


def classify_code_root(path, roots):
    """脚本路径 ⇒ **代码根的名字**。

    ⚠⚠⚥ **第三个桶叫 `outside_known_roots`**（⚠ 不是「孤儿」）：
    ⚠ 四仓布局下（§5.131）⚠ 它可能在 omostation / local-ops / dotfiles 仓里
    ⚠ ⇒ ⇒ **「不在已声明的两个根里」≠「没人审」** ⇒ ⇒ 桶名必须写死口径。
    """
    if not path:
        return None
    for name in (ROOT_INSTALL, ROOT_CHECKOUT):
        root = roots.get(name)
        if not root:
            continue
        for root_form in _norm_forms(root):
            for path_form in _norm_forms(path):
                if path_form == root_form:
                    return name
                if path_form.startswith(root_form.rstrip(os.sep) + os.sep):
                    return name
    return ROOT_OUTSIDE


# ────────────────────────────────────────────────────────────── crontab / 守卫

def read_crontab(crontab_text=None, crontab_path=None, timeout=10):
    """`crontab -l` ⇒ **(text|None, status)**。

    ⚠⚠⚥ **读不到 ⇒ `None`**（⚠ 不可判）⇒ ⇒ 「有没有观察者」不许折成 0。
    ⚠⚠⚥ **三个来源不许混**：⚠ 注入的文本 ＋ 注入的路径 ＋ 真跑 ——
    ⚠ 「注入的路径读不到」必须报【读不到】，⚠ **不许悄悄回落到真跑**。
    """
    if crontab_text is not None:
        return crontab_text, 'OK'
    if crontab_path:
        return _text_at(crontab_path)
    proc = None
    for candidate in ('/usr/bin/crontab', '/bin/crontab'):
        try:
            proc = run_compat([candidate, '-l'], timeout=timeout)
            break
        except Exception:
            continue
    if proc is None:
        return None, 'UNAVAILABLE'
    out = proc.stdout
    if isinstance(out, bytes):
        out = out.decode('utf-8', 'replace')
    if proc.returncode:
        return None, 'FAILED'
    return out or '', 'OK'


def parse_crontab(text):
    """`crontab -l` 的输出 ⇒ **条目列表**。

    ⚠ **只读形状的判据**：⚠ 一条带 `--check` 的 cron 条目是【只读观察者】⇒ ⇒
    ⚠ 它的存在【不等于】它在修 ⇒ ⇒ **它只 exit 1 的话，⚠ 危害照旧**。
    """
    entries = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        parts = stripped.split()
        if len(parts) < 6:
            continue
        if '=' in parts[0]:
            continue
        schedule = parts[:5]
        rest = parts[5:]
        log_path = None
        if '>>' in rest:
            cut = rest.index('>>')
            tail = rest[cut + 1:]
            tail = [item for item in tail if item != '2>&1']
            log_path = tail[0] if tail else None
            rest = rest[:cut]
        while rest and rest[0] in ('&>', '>', '2>', '&'):
            rest = rest[1:]
        entries.append({
            'schedule': ' '.join(schedule),
            'argv': list(rest),
            'script': script_of(rest),
            'flags': [item for item in rest if item.startswith('-')],
            'has_check_flag': '--check' in rest,
            'log_path': log_path,
        })
    return entries


def parse_guard_log(text):
    """守卫日志 ⇒ **它自己说了什么**。

    ⚠⚠⚥ **落后【数不出来】是一个读数**（⚠ `?` ⇒ ⇒ 不可判 ≠ 0）。
    ⚠⚠⚥ **措辞来自 omostation 仓的那个脚本** ⇒ ⇒ 措辞变了 ⇒ ⇒ 退化成 `UNKNOWN`
    ⚠ ⇒ ⇒ **不是假绿**（⚠ 认不出就报认不出）。
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # ⚠⚠⚥ **一条记录 = 一行状态行 ＋ 它后面的后果行** ⇒ ⇒ 「最后一条」
    # ⚠ 必须按【记录】算（⚠ 按行算 ⇒ 最后那行是后果行 ⇒ ⇒ 会读成 UNKNOWN）
    records = []
    for line in lines:
        if GUARD_BEHIND_MARK in line or GUARD_ALIGNED_MARK in line:
            status = 'BEHIND' if GUARD_BEHIND_MARK in line else 'ALIGNED'
            records.append({'status': status, 'lines': [line]})
        elif records:
            records[-1]['lines'].append(line)
        else:
            records.append({'status': 'UNKNOWN', 'lines': [line]})
    statuses = [record['status'] for record in records]
    lag_count = None
    lag_countable = None
    matches = list(GUARD_LAG_RE.finditer(text))
    if matches:
        token = matches[-1].group(1)
        if token.isdigit():
            lag_count = int(token)
            lag_countable = True
        else:
            lag_count = None
            lag_countable = False
    return {
        'lines': len(lines),
        'records': len(records),
        'last_entry': ' | '.join(records[-1]['lines']) if records else None,
        'last_status': statuses[-1] if statuses else None,
        'behind_records': statuses.count('BEHIND'),
        'aligned_records': statuses.count('ALIGNED'),
        'lag_count': lag_count,
        'lag_countable': lag_countable,
        'says_old_code': any(GUARD_OLD_CODE_MARK in line for line in lines),
    }


# ────────────────────────────────────────────────────────────── 只读 git 读数

def _git(args, timeout=10):
    """跑一个**只读** git 命令 ⇒ **(returncode|None, stdout)**。

    ⚠ 拿不到 ⇒ `(None, '')`（⚠ 不可判 ≠ 退出码 0）。
    """
    try:
        proc = run_compat(['git'] + [str(item) for item in args], timeout=timeout)
    except Exception:
        return None, ''
    out = proc.stdout
    if isinstance(out, bytes):
        out = out.decode('utf-8', 'replace')
    return proc.returncode, out or ''


def _submodule_paths(root):
    """从 `.gitmodules` 读子模块路径（⚠ **不写死任何路径** ⇒ 路径从仓里推导）。"""
    try:
        text = (Path(root) / '.gitmodules').read_text(encoding='utf-8', errors='replace')
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        matched = re.match(r'^\s*path\s*=\s*(.+?)\s*$', line)
        if matched:
            value = matched.group(1).strip().strip('"\'')
            if value:
                out.append(value)
    return out


def git_state(root, target_head=None):
    """一个检出根的只读 git 读数。

    ⚠⚠⚥ **`behind` 数不出来是一个读数**（⚠ `behind_count_error` 带着 git 的原话）
    ⚠ ⇒ ⇒ 这正是 omostation 那个守卫自己栽的地方（⚠ 目标 SHA 不在安装位仓里
    ⚠ ⇒ ⇒ `rev-list` 失败 ⇒ ⇒ 日志写「`?` 个提交」）。
    """
    out = {
        'present': False,
        'head': None,
        'branch': None,
        'detached': None,
        'behind': None,
        'behind_count_error': None,
        'submodules': [],
    }
    if not root:
        return out
    root_path = Path(root)
    if not root_path.is_dir():
        return out
    out['present'] = True
    code, text = _git(['-C', str(root_path), 'rev-parse', 'HEAD'])
    if code == 0:
        out['head'] = text.strip() or None
    code, text = _git(['-C', str(root_path), 'rev-parse', '--abbrev-ref', 'HEAD'])
    if code == 0:
        branch = text.strip()
        out['branch'] = branch
        out['detached'] = (branch == 'HEAD')
    if out['head'] and target_head:
        code, text = _git(['-C', str(root_path), 'rev-list', '--count',
                           '%s..%s' % (out['head'], target_head)])
        if code == 0 and text.strip().isdigit():
            out['behind'] = int(text.strip())
        else:
            out['behind_count_error'] = (text.strip() or 'rev-list failed')[:200]
    for rel in _submodule_paths(root_path):
        sub = {'path': rel, 'head': None, 'dirty': None}
        sub_root = root_path / rel
        code, text = _git(['-C', str(sub_root), 'rev-parse', 'HEAD'])
        if code == 0:
            sub['head'] = text.strip() or None
        code, text = _git(['-C', str(sub_root), 'status', '--porcelain'])
        if code == 0:
            sub['dirty'] = len([line for line in text.splitlines() if line.strip()])
        out['submodules'].append(sub)
    return out


# ────────────────────────────────────────────────────────────── 主对账

def mentioned_labels(text, known_labels):
    """在自由文本里认出【被点到的已知服务 label】。

    ⚠⚠⚥ **替身不是猜的** —— ⚠ 它是 registry 自己写在 `disabled_reason` 里的
    ⚠ ⇒ ⇒ 这条接缝【从声明面长出来】⇒ ⇒ 判据不必写死「哪个是替身」。
    ⚠⚠⚥ **边界要卡住**：⚠ 不许 `com.l4.resident.decision` 命中
    ⚠ `com.l4.resident.decision-extra`。
    """
    if not text:
        return []
    found = []
    for label in known_labels:
        if not label:
            continue
        pattern = r'(?<![A-Za-z0-9_.\-])' + re.escape(label) + r'(?![A-Za-z0-9_.\-])'
        if re.search(pattern, text):
            found.append(label)
    return sorted(found)


def _registry_text(path):
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace'), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except OSError:
        return None, 'FAILED'


def _text_at(path):
    if not path:
        return None, 'MISSING'
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace'), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except OSError:
        return None, 'FAILED'


def audit(registry_path, plist_dir, checkout_root, install_root,
          scope_prefix=DEFAULT_SCOPE_PREFIX, launchctl_output=None,
          launchctl_runner=None, crontab_text=None, crontab_path=None,
          now=None, read_timeout=10):
    """**四面对账** ⇒ 读数。

    ⚠⚠⚥ **每个读数都带它是从【哪一面】来的** ⇒ ⇒ 「声明」与「实际」不许混。
    ⚠⚠⚥ **不可判就是 `None`** ⇒ ⇒ 不许折成 `False` / `[]` / `0`。
    """
    roots = {ROOT_INSTALL: install_root, ROOT_CHECKOUT: checkout_root}
    out = {'scope_prefix': scope_prefix}
    # ⚠⚠⚥ `~` 必须展开（⚠ 否则【读不到】会被误读成【没有 plist】⇒ ⇒ 假绿）
    plist_dir_path = Path(os.path.expanduser(str(plist_dir)))

    # ── ① 声明面
    text, reg_status = _registry_text(registry_path)
    out['registry'] = {'path': str(registry_path), 'read': reg_status}
    declarations = parse_registry(text) if text is not None else []
    scoped = [item for item in declarations
              if str(item['id']).startswith(scope_prefix)]
    out['registry']['services_total'] = len(declarations) if text is not None else None
    out['registry']['services_in_scope'] = len(scoped) if text is not None else None

    # ── ② 实际面
    loaded_labels, loaded_status = read_launchctl(
        launchctl_output, timeout=read_timeout, runner=launchctl_runner)
    out['launchctl'] = {'read': loaded_status,
                        'labels': len(loaded_labels) if loaded_labels is not None else None}
    can_check_loaded = loaded_labels is not None

    services = []
    for decl in scoped:
        label = decl['label']
        row = dict(decl)
        row['plist_path'] = str(plist_dir_path / ('%s.plist' % label)) if label else None
        data, plist_status = (None, 'MISSING')
        if label:
            data, plist_status = read_plist(plist_dir_path / ('%s.plist' % label))
        row['plist_read'] = plist_status
        argv = []
        interval = None
        env = {}
        if data is not None:
            argv = list(data.get('ProgramArguments') or [])
            interval = data.get('StartInterval')
            env = dict(data.get('EnvironmentVariables') or {})
        row['actual_program'] = argv[0] if argv else None
        row['actual_argv'] = argv
        row['actual_script'] = script_of(argv)
        row['actual_interval_sec'] = interval
        row['actual_env_state_root'] = env.get(STATE_ROOT_ENV)
        row['actual_loaded'] = (label in loaded_labels) if (can_check_loaded and label) else None
        row['actual_code_root'] = classify_code_root(row['actual_script'], roots)
        # ⚠ 状态根：⚠ 声明了就用声明的，⚠ 没声明就是【它自己的代码根】（⚠ 标出来源）
        if row['actual_env_state_root']:
            row['actual_state_root'] = row['actual_env_state_root']
            row['actual_state_root_source'] = 'declared_env'
        elif row['actual_code_root'] and roots.get(row['actual_code_root']):
            row['actual_state_root'] = str(Path(roots[row['actual_code_root']]).expanduser())
            row['actual_state_root_source'] = 'implied_by_code_root'
        else:
            row['actual_state_root'] = None
            row['actual_state_root_source'] = 'unknown'
        if decl['declared_config_source']:
            expanded = os.path.expanduser(decl['declared_config_source'])
            row['declared_config_source_exists'] = os.path.exists(expanded)
        else:
            row['declared_config_source_exists'] = None
        services.append(row)
    out['services'] = services

    # ── ③ 代码面
    code_roots = {}
    for row in services:
        root = row['actual_code_root']
        if not root:
            continue
        code_roots.setdefault(root, []).append(row['label'] or row['id'])
    out['code_roots'] = {name: sorted(labels) for name, labels in sorted(code_roots.items())}
    out['distinct_code_roots'] = sorted(code_roots)
    out['split_across_code_roots'] = (len(code_roots) > 1) if services else None

    state_roots = {}
    for row in services:
        state = row['actual_state_root']
        if not state:
            continue
        state_roots.setdefault(state, []).append(row['label'] or row['id'])
    out['state_roots'] = {name: sorted(labels) for name, labels in sorted(state_roots.items())}
    out['distinct_state_roots'] = sorted(state_roots)
    if len(code_roots) > 1 and state_roots:
        out['shared_state_root_across_code_roots'] = (len(state_roots) == 1)
    else:
        out['shared_state_root_across_code_roots'] = None

    # ── ④ 差集（声明面 vs 实际面）
    gaps = {}
    disabled = [row for row in services if row['declared_enabled'] is False]
    enabled = [row for row in services if row['declared_enabled'] is True]
    gaps['declared_disabled_but_loaded'] = (
        sorted(row['label'] for row in disabled
               if row['actual_loaded'] is True) if can_check_loaded else None)
    gaps['declared_enabled_but_not_loaded'] = (
        sorted(row['label'] for row in enabled
               if row['actual_loaded'] is False) if can_check_loaded else None)
    gaps['declared_enabled_but_no_plist'] = (
        sorted(row['label'] for row in enabled
               if row['plist_read'] == 'MISSING') if services else None)
    # ⚠⚠⚥ **全体声明**（⚠ 不受 scope 限制）—— ⚠ 那个「声明了替身、⚠ 而替身不存在」
    # ⚠ 的服务【本来就不在常驻族的 scope 里】⇒ ⇒ 只在 scope 内算就看不见它
    gaps['declared_config_source_missing'] = (
        sorted(item['label'] for item in declarations
               if item['declared_config_source']
               and not os.path.exists(os.path.expanduser(item['declared_config_source'])))
        if declarations else None)
    # ⚠⚠⚥⚠▣ **⚠ 没有 plist ≠ 「没有差异」** ⇒ ⇒ 这三个差集都必须
    # ⚠ 【读不到】与【读了但一样】分开报 ⇒ ⇒ 否则缺 plist 会把差集洗成空
    gaps['declared_interval_mismatch'] = (
        sorted(row['label'] for row in services
               if row['declared_interval_sec'] is not None
               and row['actual_interval_sec'] is not None
               and row['declared_interval_sec'] != row['actual_interval_sec'])
        if services else None)
    gaps['declared_interval_unreadable'] = (
        sorted(row['label'] for row in services
               if row['declared_interval_sec'] is not None
               and row['actual_interval_sec'] is None)
        if services else None)
    gaps['declared_entrypoint_mismatch'] = (
        sorted(row['label'] for row in services
               if row['declared_entrypoint'] and row['actual_script']
               and os.path.basename(row['declared_entrypoint'])
               != os.path.basename(row['actual_script']))
        if services else None)
    gaps['declared_entrypoint_unreadable'] = (
        sorted(row['label'] for row in services
               if row['declared_entrypoint'] and not row['actual_script'])
        if services else None)
    gaps['declared_runtime_root_mismatch'] = (
        sorted(row['label'] for row in services
               if row['declared_runtime_root'] and row['actual_code_root']
               and row['declared_runtime_root'] != row['actual_code_root'])
        if services else None)

    # ⚠⚠⚥⚠▣ **⚠ 禁用理由里点名的那个替身，⚠ 到底跑没跑** ——
    # ⚠ registry 说「这几个之所以关着，⚠ 是因为同职能由 X 承担」⇒ ⇒
    # ⚠ 那就必须问【X 在不在】⇒ ⇒ 而「声明禁用」与「实际加载」两个面
    # ⚠ 【同时错】的时候，⚠ 没有任何一个面会自己喊出来
    known_labels = sorted({item['label'] for item in declarations if item['label']})
    substitutes = []
    for row in services:
        if row['declared_enabled'] is not False:
            continue
        for label in mentioned_labels(row.get('declared_disabled_reason') or '',
                                      known_labels):
            if label == row['label']:
                continue
            substitutes.append({
                'service': row['label'],
                'substitute': label,
                'substitute_loaded': (
                    label in loaded_labels) if can_check_loaded else None,
                'substitute_plist_present': os.path.exists(
                    str(plist_dir_path / ('%s.plist' % label))),
            })
    out['substitutes'] = substitutes
    gaps['disabled_because_of_substitute_not_running'] = (
        sorted('%s->%s' % (item['service'], item['substitute'])
               for item in substitutes
               if item['substitute_loaded'] is False
               or item['substitute_plist_present'] is False)
        if substitutes else None)
    out['gaps'] = gaps

    # ── ⑤ 守卫面
    crontab_text, crontab_status = read_crontab(crontab_text, crontab_path)
    out['crontab'] = {'read': crontab_status}
    watchers = []
    if crontab_text is not None:
        for entry in parse_crontab(crontab_text):
            if not entry['has_check_flag']:
                continue
            if not entry['script']:
                continue
            if classify_code_root(entry['script'], roots) == ROOT_OUTSIDE:
                continue
            item = dict(entry)
            log_text, log_status = _text_at(entry['log_path'])
            item['log_read'] = log_status
            item['log'] = parse_guard_log(log_text) if log_text is not None else None
            watchers.append(item)
    out['watchers'] = watchers if crontab_text is not None else None
    out['watcher_count'] = len(watchers) if crontab_text is not None else None
    behind = [item for item in watchers
              if item['log'] and item['log']['last_status'] == 'BEHIND']
    out['watchers_reporting_behind'] = sorted(item['script'] for item in behind)
    not_countable = [item for item in watchers
                     if item['log'] and item['log']['lag_countable'] is False]
    out['watchers_lag_not_countable'] = sorted(item['script'] for item in not_countable)
    out['watchers_saying_old_code'] = sorted(
        item['script'] for item in watchers
        if item['log'] and item['log']['says_old_code'])

    # ── ⑥ 只读 git 读数（⚠ 两个根）
    checkout_git = git_state(checkout_root)
    install_git = git_state(install_root, target_head=checkout_git['head'])
    out['git'] = {ROOT_CHECKOUT: checkout_git, ROOT_INSTALL: install_git}
    out['git']['behind_countable'] = (
        install_git['behind'] is not None if install_git['present'] else None)
    # ⚠⚠⚥ **两个根的子模块对账** —— ⚠ 同一个 gitlink 钉在两个检出根里，
    # ⚠ 而【只有检出根那份是脏的】⇒ ⇒ 「同一份代码」的两种真身
    checkout_subs = {item['path']: item for item in checkout_git.get('submodules') or []}
    install_subs = {item['path']: item for item in install_git.get('submodules') or []}
    out['git']['submodule_head_mismatch'] = sorted(
        path for path in set(checkout_subs) & set(install_subs)
        if checkout_subs[path].get('head') != install_subs[path].get('head'))
    out['git']['submodule_dirty'] = sorted(
        path for path, item in checkout_subs.items() if (item.get('dirty') or 0) > 0)
    out['git']['submodule_dirty_in_install'] = sorted(
        path for path, item in install_subs.items() if (item.get('dirty') or 0) > 0)

    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「大脑常驻族」四面对账 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'), prov.get('machine_node')))
    lines.append('scope_prefix=%s  registry=%s(%s)' % (
        data.get('scope_prefix'), (data.get('registry') or {}).get('read'),
        (data.get('registry') or {}).get('services_in_scope')))
    lines.append('')
    lines.append('--- ② 实际面 vs ① 声明面 ---')
    header = '%-28s %-9s %-9s %-11s %-8s %-8s %s'
    lines.append(header % ('label', '声明开', '实际加载', '代码根', '声明间隔',
                            '实际间隔', '状态根'))
    for row in data.get('services') or []:
        lines.append(header % (
            row.get('label') or row.get('id'),
            'yes' if row.get('declared_enabled') else (
                'no' if row.get('declared_enabled') is False else '?'),
            'yes' if row.get('actual_loaded') else (
                'no' if row.get('actual_loaded') is False else '?'),
            row.get('actual_code_root') or '?',
            row.get('declared_interval_sec'),
            row.get('actual_interval_sec'),
            row.get('actual_state_root') or '?'))
    lines.append('')
    lines.append('--- 差集 ---')
    for name, value in sorted((data.get('gaps') or {}).items()):
        if isinstance(value, list) and len(value) > 6:
            lines.append('  %-40s %d 条（前 6：%s）' % (
                name, len(value), ', '.join(value[:6])))
        else:
            lines.append('  %-40s %s' % (name, value if value is not None else '不可判'))
    if data.get('substitutes'):
        lines.append('--- 禁用理由里点名的替身 ---')
        for item in data['substitutes']:
            lines.append('  %s 声明「关着，因为 %s 承担」' % (
                item['service'], item['substitute']))
            lines.append('      替身加载=%s  替身 plist 存在=%s' % (
                item['substitute_loaded'], item['substitute_plist_present']))
    lines.append('')
    lines.append('--- ③ 代码面（只读 git）---')
    for name in (ROOT_CHECKOUT, ROOT_INSTALL):
        state = (data.get('git') or {}).get(name) or {}
        lines.append('  %-9s present=%s head=%s detached=%s branch=%s behind=%s%s' % (
            name, state.get('present'), (state.get('head') or '?')[:12],
            state.get('detached'), state.get('branch'), state.get('behind'),
            ('  ⚠ 数不出来: %s' % state.get('behind_count_error'))
            if state.get('behind_count_error') else ''))
        for sub in state.get('submodules') or []:
            if not (sub.get('dirty') or 0):
                continue
            lines.append('      ⚠ submodule %-24s head=%s dirty=%s' % (
                sub.get('path'), (sub.get('head') or '?')[:12], sub.get('dirty')))
    gitdata = data.get('git') or {}
    if gitdata.get('submodule_head_mismatch'):
        lines.append('  ⚠ 两个根的子模块 HEAD 不一致: %s' % (
            ', '.join(gitdata['submodule_head_mismatch'])))
    if gitdata.get('submodule_dirty'):
        lines.append('  ⚠ 检出根侧脏的子模块: %s' % (
            ', '.join(gitdata['submodule_dirty'])))
    lines.append('')
    lines.append('--- ④ 守卫面 ---')
    count = data.get('watcher_count')
    lines.append('  只读观察者 %s 个' % (count if count is not None else '不可判'))
    for item in data.get('watchers') or []:
        log = item.get('log') or {}
        lines.append('  %s' % item.get('script'))
        lines.append('      日志=%s  最后一条=%s  落后数=%s（数得出来=%s）  说旧代码=%s' % (
            item.get('log_read'), log.get('last_status'),
            log.get('lag_count'), log.get('lag_countable'), log.get('says_old_code')))
        if log.get('last_entry'):
            lines.append('      ▸ %s' % log.get('last_entry'))
    return '\n'.join(lines)


def _parse_now(text):
    if not text:
        return None
    value = text.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「大脑常驻族」的四面对账（只读 · §5.131）')
    parser.add_argument('--registry', default=None,
                        help='⚠ registry 路径（⚠ 默认按两个根推导）')
    parser.add_argument('--checkout-root', default=DEFAULT_CHECKOUT_ROOT)
    parser.add_argument('--install-root', default=DEFAULT_INSTALL_ROOT)
    parser.add_argument('--plist-dir', default=DEFAULT_PLIST_DIR)
    parser.add_argument('--scope-prefix', default=DEFAULT_SCOPE_PREFIX)
    parser.add_argument('--launchctl-output', default=None,
                        help='⚠ 注入的 launchctl list 输出（⚠ CI hermetic 用）')
    parser.add_argument('--crontab-output', default=None,
                        help='⚠ 注入的 crontab -l 输出（⚠ CI hermetic 用）')
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    checkout_root = Path(os.path.expanduser(args.checkout_root))
    install_root = Path(os.path.expanduser(args.install_root))
    registry = args.registry
    if not registry:
        for candidate in (install_root, checkout_root):
            probe = candidate / DEFAULT_REGISTRY_REL
            if probe.exists():
                registry = str(probe)
                break
        if not registry:
            registry = str(install_root / DEFAULT_REGISTRY_REL)

    launchctl_output = None
    if args.launchctl_output:
        launchctl_output, _status = _text_at(args.launchctl_output)

    data = audit(registry, args.plist_dir, checkout_root, install_root,
                 scope_prefix=args.scope_prefix,
                 launchctl_output=launchctl_output,
                 crontab_path=args.crontab_output,
                 now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())

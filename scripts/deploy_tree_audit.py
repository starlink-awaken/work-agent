#!/usr/bin/env python3
"""**部署态快照审计** —— 只读（§5.122）。

⚠⚠⚥⚠▣ **这一波问的是「仓里判据全绿 ⇒ 实际在跑的那棵树也干净吗」** ——

⚠⚠⚥⚠▣ **⚠ 推广规则第三百零七版（「判据扫的树必须是实际跑的那棵树」）管的是【仓内】那一半** ——
⚠ **⇒ ⇒ ⚠ §5.119 让「发布清单」也受管（⚠ 那棵子树在仓里）**
⚠ **⇒ ⇒ ⚠ 而【部署态快照】在仓外 —— ⚠ 它是仓的另一份拷贝**
⚠ **⇒ ⇒ ⚠ 它在【另一台机器】上、而且【正在被 launchd 定期执行】**
⚠ **⇒ ⇒ ⚠ 而仓里的判据一眼都不看它**

⚠⚠⚥ **⚠ 实测（2026-10-27 · mini）** ——
⚠ **仓外有一份快照** `~/.local/share/work-agent/releases/be0d7cac5278/`
⚠ **⇒ ⇒ 它对应本仓的 commit `be0d7cac5278`（2026-10-19）⇒ ⇒ 落后当前 HEAD 268 个提交**
⚠ **⇒ ⇒ 16 个文件里 10 个已经与仓内不同**
⚠ **⇒ ⇒ 而 launchd 的 `com.local.work-agent.studio-pull-backup` 正在跑它**（⚠ 上次退出码 0）
⚠ **⇒ ⇒ ⚠ 而它的 `ops/studio/health.py` 里还有 1 处【仓内已禁的 POSIX 陷阱形状】**
⚠ **⇒ ⇒ ⚠ 而【仓内的同一个文件】早就修好了（§5.119 ⑥）⇒ ⇒ ⚠ **差异本身就是那处禁形**

⚠⚠⚥⚠▣ **⚠ 但危害要单独说（推广规则第三百零二版）** ——
⚠ **⚠ 那处陷阱【不在被执行的那条路径上】**（⚠ `pull-backups.sh` 不调 `health.py`）
⚠ **⇒ ⇒ ⚠ 「它不活跃」这个判断目前【成立】（⚠ 一跳口径）**
⚠ **⇒ ⇒ ⚠ 而【洞】在于：⚠ 「它不活跃」这件事【没有任何判据知道】** ——
⚠ **⇒ ⇒ ⚠ 下一次有人改 `health.py` 的调用关系，⚠ 没人会发现**

⚠⚠⚥⚠▣ **⚠ 所以这一波要产出的是【看得见】，不是【修】** ——
⚠ **① 快照 ↔ 仓 commit 的对应**（⚠ 目录名就是 commit ⇒ ⇒ **可验证**）
⚠ **② 落后多少个提交**（⚠ 需要 git ⇒ ⇒ 不可判时明说）
⚠ **③ 与仓内同名文件差在哪**（⚠ 逐文件 · ⚠ 含 sha256）
⚠ **④ 仓内已禁的形状，在那棵树上还有几处**（⚠ **复用仓内已有的判据**，⚠ 不复制第二份）
⚠ **⑤ 哪些 launchd 注册指向它**（⚠ ⇒ ⇒ 哪些快照是【活的】）
⚠ **⑥ 哪些文件【在仓里已修好、在快照里没修】**（⚠ **差异本身就是禁形** ⇒ ⇒ 最硬的一条）

**只读**：只读本仓的 git 历史 ＋ 仓外的快照目录 ＋ 可注入的 launchd 目录。
**不写任何文件、不重建快照、不改 launchd、不执行快照里的任何脚本。**

⚠⚠⚥⚠▣ **⚠ 只产读数、不判红**（⚠ 推广规则第〇条）⇒ ⇒ **本脚本永远 exit 0**
⚠ **⇒ ⇒ CI 上的真闸是合同测试 `tests/test_deploy_tree_audit.py`，⚠ 不是这个脚本的退出码**

用法：
    python3 scripts/deploy_tree_audit.py
    python3 scripts/deploy_tree_audit.py --json
    python3 scripts/deploy_tree_audit.py --releases-root /tmp/fake-releases
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源（⚠ 不许用 subprocess.run）

# ⚠⚠⚥⚠▣ **⚠ 复用仓内【已有的】形状判据**（§5.115）——
# ⚠ **「唯一实现不许复制」**（⚠ 推广规则第三百零七版的推论）
# ⚠ **⇒ ⇒ 这里不写第二份扫描器** ⇒ ⇒ **⇒ 仓内的判据一改，⚠ 这棵树上的审计自动跟着改**
# ⚠ **⇒ ⇒ 而且这份判据是【AST】的**（⚠ §5.65 的坑：⚠ 注释里提一句不算）
from test_bounded_subprocess_contract import (  # noqa: E402
    _trap_sites,
    _run_call_sites,
    _communicate_timeout_outside_bounded,
)

#: ⚠ **仓外快照根的默认位置**（⚠ 可注入 ⇒ ⇒ 夹具可测）
DEFAULT_RELEASES_ROOT = '~/.local/share/work-agent/releases'

#: ⚠ **launchd 注册目录**（⚠ 可注入 ⇒ ⇒ 夹具可测）
DEFAULT_LAUNCHAGENTS = '~/Library/LaunchAgents'

#: ⚠ **快照目录名 ⇒ commit sha**（⚠ 7–40 位十六进制）
_SHA_NAME_RE = re.compile(r'^[0-9a-f]{7,40}$')


def _sha256(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _git(repo, argv, timeout=30):
    """⇒ git 的输出（⚠ **走共享实现** —— ⚠ `subprocess.run(timeout=)` 是 POSIX 陷阱）。

    ⚠⚠⚥ **⚠ 跑不起来 ⇒ 返回 None（不可判），⚠ 不是「空」也不是「否」**。
    """
    try:
        res = _br.run_compat(['git', '-C', str(repo)] + list(argv),
                             capture_output=True, text=True, check=False,
                             timeout=timeout)
    except Exception:
        return None
    if res.returncode != 0:
        return None
    return (res.stdout or '').strip()


def _is_posix_trap(shape):
    """⚠ 这个形状是不是「POSIX 陷阱」（⚠ 超时后 `process.wait()` ⇒ ⇒ 无限等）。

    ⚠⚠⚥⚠▣ **⚠ 口径必须与仓内一致** ——
    ⚠ **⚠ `subprocess.run(timeout=)` ＝ 陷阱**
    ⚠ **⚠ `subprocess.run(no-timeout)` ＝ 另一种挂死（⚠ 无界等待），⚠ 但不是 POSIX 陷阱**
    """
    return '(timeout=)' in shape


def _shape_counts(sites):
    """⇒ 形状 ⇒ 计数（⚠ 逐形状比，⚠ 不用行号 —— ⚠ 行号会漂）。"""
    counts = {}
    for site in sites:
        counts[site['shape']] = counts.get(site['shape'], 0) + 1
    return counts


def trap_sites_of(path):
    """⇒ 用**仓内已有的**判据看这一个文件（⚠ ⇒ **唯一实现，不复制第二份**）。

    ⚠⚠⚥⚠▣ **⚠ 这里用的是仓内契约测试的【真实口径】，⚠ 不是「看起来像」** ——
    ⚠ **① `subprocess.run` / `check_output` / `check_call` ⇒ 一律是禁形**
    ⚠ **② `Popen().communicate(timeout=)` ⇒ 只许在 `*_bounded` 的函数里**
    ⚠ **⇒ ⇒ ⚠ 仓内 `ops/studio/health.py` 的 `_run_bounded` 是【合法豁免】**
    ⚠ **⇒ ⇒ ⚠ 所以判「快照有没有禁形」必须用【同一个口径】，⚠ 否则会误报**

    ⚠⚠⚥⚠▣ **⚠ 返回二元组 `(state, sites)`** ——
      ⚠ `'READ'` ⇒ ⇒ **真的读了**，⚠ `sites` 是读数
      ⚠ `'UNDETERMINED'` ⇒ ⇒ **读不懂** ⇒ ⇒ **不是「零处」**
      ⚠ `'ABSENT'` ⇒ ⇒ **文件不存在** ⇒ ⇒ **不是「零处」**
    ⚠ **⇒ ⇒ 不可判绝不许折成 0（⚠ 推广规则第五版）**
    """
    p = Path(path)
    if not p.is_file():
        return 'ABSENT', []
    try:
        runs = _run_call_sites(str(p))
        comms = _communicate_timeout_outside_bounded(str(p))
    except Exception:
        # ⚠⚠⚥ **⚠ 读不懂就是「不可判」，⚠ 不是「零处」**
        return 'UNDETERMINED', []
    if any(what == 'syntax_error' for _, what in runs):
        return 'UNDETERMINED', []
    sites = []
    for lineno, what in runs:
        sites.append({'lineno': lineno, 'shape': what,
                      'posix_trap': _is_posix_trap(what)})
    for lineno, func in comms:
        sites.append({
            'lineno': lineno,
            'shape': 'Popen().communicate(timeout=)［在 `%s` 里］' % func,
            'posix_trap': True,
        })
    sites.sort(key=lambda s: s['lineno'])
    return 'READ', sites


def _max_behind(snapshots):
    """⇒ 落后提交数的最大值（⚠ **全不可判 ⇒ `None`，⚠ 不是 0**）。

    ⚠⚠⚥⚠▣ **⚠ 为什么单独拎出来** ——
    ⚠ **⚠ 原来的写法是 `max([s['commits_behind_head'] or 0 for s in snapshots] or [0])`**
    ⚠ **⇒ ⇒ 全部不可判时它会给 `0`**（⚠ 而 `0` 的意思是「没落后」⇒ ⇒ **假绿**）
    ⚠ **⇒ ⇒ 不可判必须折成 `None`**（⚠ 推广规则第五版）
    """
    values = [s['commits_behind_head'] for s in snapshots
              if s['commits_behind_head'] is not None]
    return max(values) if values else None


def discover_snapshots(releases_root):
    """⇒ 快照清单（⚠ **自动发现**，⚠ 不手抄）。"""
    base = Path(releases_root).expanduser()
    out = []
    if not base.is_dir():
        return out
    for entry in sorted(base.iterdir()):
        if not entry.is_dir() or entry.name.startswith('.'):
            continue
        out.append({'name': entry.name, 'path': entry})
    return out


def scan_shape_judgement(snapshot_dir):
    """⇒ 用**仓内已有的**判据扫这棵树（⚠ ⇒ 那棵树的形状债第一次被看见）。"""
    hits = []
    for path in sorted(Path(snapshot_dir).rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        state, sites = trap_sites_of(path)
        if state == 'ABSENT':
            continue
        if state == 'UNDETERMINED':
            hits.append({'file': path.name, 'state': 'UNDETERMINED', 'sites': []})
            continue
        if sites:
            hits.append({'file': path.name, 'state': 'READ', 'sites': sites})
    return hits


def diff_against_repo(snapshot_dir, repo_root):
    """⇒ 快照与仓内同名文件的差异（⚠ 逐文件 · ⚠ 含 sha256）。

    ⚠⚠⚥⚠▣ **⚠ 顺带回答「差异【本身】是不是那处禁形」** ——
    ⚠ **⇒ 每个 `.py` 文件两侧各扫一次**（⚠ 两侧用的是【同一个】仓内判据）
    ⚠ **⇒ ⇒ `trap_divergence` ＝ 【同一种形状，仓里已经没有了】**
    ⚠ **⇒ ⇒ 那是最硬的一条证据：⚠ 不是「抄得旧」，⚠ 是「抄的正好是禁形」**
    ⚠ **⚠ 两侧都不可判 ⇒ ⇒ `trap_divergence_undetermined`（⚠ 不许折成「没分叉」）**
    """
    out = []
    base = Path(snapshot_dir)
    for path in sorted(base.rglob('*')):
        if path.is_dir() or '__pycache__' in path.parts:
            continue
        rel = path.relative_to(base).as_posix()
        counterpart = Path(repo_root) / rel
        snap_sha = _sha256(path)
        repo_sha = _sha256(counterpart)
        if repo_sha is None:
            status = 'ABSENT_IN_REPO'
        elif repo_sha == snap_sha:
            status = 'SAME'
        else:
            status = 'DIFFERENT'
        entry = {'path': rel, 'status': status,
                 'snapshot_sha256': snap_sha, 'repo_sha256': repo_sha}
        if path.suffix == '.py':
            s_state, s_sites = trap_sites_of(path)
            r_state, r_sites = trap_sites_of(counterpart)
            entry['snapshot_trap_state'] = s_state
            entry['repo_trap_state'] = r_state
            entry['snapshot_trap_sites'] = s_sites
            entry['repo_trap_sites'] = r_sites
            # ⚠⚠⚥⚠▣ **⚠ 逐形状比计数**（⚠ 不用行号 —— ⚠ 行号会漂）
            # ⚠ **⚠ 仓内那边不可判 ⇒ ⇒ 不可判 ≠ 没有 ⇒ ⇒ 不许判「已分叉」**
            missing = {k: v for k, v in _shape_counts(s_sites).items()
                       if v > _shape_counts(r_sites).get(k, 0)}
            entry['trap_divergence'] = bool(missing) and r_state == 'READ'
            entry['trap_divergence_undetermined'] = (bool(missing)
                                                     and r_state != 'READ')
            entry['trap_divergence_shapes'] = sorted(missing)
        out.append(entry)
    return out


def _plist_program_args(plist_path):
    """⇒ launchd 注册里的【可执行参数】（⚠ 读不出来 ⇒ `None` ⇒ 不可判）。

    ⚠⚠⚥⚠▣ **⚠ 为什么用真解析器而不是正则** ——
    ⚠ **⚠ 正则扫 plist 文本 = 【猜】**（⚠ 引号 / 换行 / XML 实体都会骗人）
    ⚠ **⇒ ⇒ plist 本身有标准解析器 ⇒ ⇒ 用它**
    ⚠⚠⚥⚠▣ **⚠ §5.150：读法走共享那份**（⚠ 唯一真源 ⇒ ⇒ 不许各处自己读）
    """
    read = _pr.read_plist(plist_path)
    if read.get('state') != 'OK':
        return None
    data = read.get('data')
    if not isinstance(data, dict):
        return None
    args = []
    prog = data.get('Program')
    if isinstance(prog, str):
        args.append(prog)
    pa = data.get('ProgramArguments')
    if isinstance(pa, list):
        args.extend([a for a in pa if isinstance(a, str)])
    return args


def launchd_pointing_at(releases_root, launchagents_dir):
    """⇒ 哪些 launchd 注册指向这些快照（⚠ ⇒ ⇒ 哪些快照是【活的】）。

    ⚠⚠⚥⚠▣ **⚠ 入口文件【从注册里解析】** ——
    ⚠ **⚠ 不许硬编码 `ops/studio/pull-backups.sh`**（⚠ 那是【猜】的）
    ⚠ **⇒ ⇒ 换一台机器 / 换一个注册 ⇒ ⇒ 入口自动跟着变**
    ⚠ **⇒ ⇒ 夹具也能自己造注册 ⇒ ⇒ 这段逻辑【可测】**
    """
    base = Path(launchagents_dir).expanduser()
    out = []
    if not base.is_dir():
        return out
    raw = str(Path(releases_root).expanduser())
    try:
        resolved = str(Path(raw).resolve())
    except OSError:
        resolved = raw
    # ⚠⚠⚥⚠▣ **⚠ 两边都解析后再比** ——
    # ⚠ **⚠ 注册里写的是 `/var/…`，而仓里算出来的是 `/private/var/…`（⚠ macOS 的符号链接）**
    # ⚠ **⇒ ⇒ 只比字符串 ⇒ ⇒ 那台机器上会【静默地看不见】那个注册**
    # ⚠ **⇒ ⇒ 「看不见」比「报错」更坏（⚠ 假绿）⇒ ⇒ 这里必须按【解析后】比**
    prefixes = []
    for cand in (resolved, raw):
        if cand and cand not in prefixes:
            prefixes.append(cand)
    # ⚠⚠⚥ **⚠ 快照目录清单**（⚠ **复用同一份发现逻辑**，⚠ 不复制第二份）
    snap_dirs = []
    for found in discover_snapshots(raw):
        try:
            snap_dirs.append((found['name'], str(found['path'].resolve())))
        except OSError:
            snap_dirs.append((found['name'], str(found['path'])))
    for plist in sorted(base.glob('*.plist')):
        try:
            text = plist.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        args = _plist_program_args(plist)
        state = 'READ' if args is not None else 'UNDETERMINED'
        args = args or []
        hits = []
        for arg in args:
            try:
                arg_resolved = str(Path(arg).resolve())
            except OSError:
                arg_resolved = arg
            for name, snap_dir in snap_dirs:
                if arg_resolved.startswith(snap_dir + '/'):
                    hits.append((arg, name))
                    break
        if not hits:
            # ⚠⚠⚥ **⚠ 注册【提到了】快照根，⚠ 但程序参数里没有 ⇒ ⇒ 指向方式不明**
            # ⚠ **⇒ ⇒ 不可判，⚠ 不是「没人指向它」**
            mentioned = any(pref in text for pref in prefixes) \
                or any(snap_dir in text for _, snap_dir in snap_dirs)
            if not mentioned:
                continue
            out.append({'job': plist.stem, 'snapshot': None, 'plist': str(plist),
                        'parse_state': state, 'reference_kind': 'NON_ARGUMENT',
                        'entry_args': []})
            continue
        for arg, name in hits:
            out.append({'job': plist.stem, 'snapshot': name,
                        'plist': str(plist), 'parse_state': state,
                        'reference_kind': 'PROGRAM_ARGUMENT',
                        'entry_args': [arg]})
    return out


def reachable_in_one_hop(snapshot_dir, entry_files):
    """⇒ 从入口文件出发【一跳】能碰到的快照内文件（⚠ **静态口径**，⚠ 只一跳）。

    ⚠⚠⚥⚠▣ **⚠ 为什么只一跳，而且为什么这么问** ——
    ⚠ **⚠ 本审计要回答的不是「那个文件会不会被执行」**（⚠ 那是运行期的事实）
    ⚠ **⚠ 而是「有没有判据知道它可不可能被执行」**
    ⇒ ⇒ ⚠ **一跳可达 ＝ 「它至少在调用链上出现过」**
    ⇒ ⇒ ⚠ **一跳都够不着 ⇒ ⇒ 「不活跃」在一跳口径下成立**
    ⇒ ⇒ ⚠ **⚠ 多跳不可判**（⚠ 静态口径到不了那儿）⇒ ⇒ **⇒ 那一层必须写下来**

    ⚠⚠⚥⚠▣ **⚠ 口径：⚠ 文本里【出现过文件名】就算可达** ——
    ⚠ **⇒ ⇒ 这是【偏保守】的方向**（⚠ 注释里提一句也算）
    ⚠ **⇒ ⇒ 偏保守 ⇒ ⇒ 【不会把「不活跃」说成假话】**（⚠ 这个方向才对）
    ⚠ **⇒ ⇒ 代价：⚠ 可能把「其实够不着」的文件算成够得着（⚠ 宁可多报）**
    """
    base = Path(snapshot_dir)
    names = {}
    for path in base.rglob('*'):
        if path.is_dir() or '__pycache__' in path.parts:
            continue
        names.setdefault(path.name, path)
    hit = set()
    for entry in entry_files:
        try:
            text = Path(entry).read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        entry_path = Path(entry)
        for name, path in names.items():
            if path == entry_path:
                continue
            rel = path.relative_to(base).as_posix()
            # ⚠ **⚠ 名字边界**：⚠ `health.py` 不许被 `health.pyc` 误命中
            pattern = r'(?<![\w-])%s(?![\w-])' % re.escape(name)
            if re.search(pattern, text) or re.search(re.escape(rel), text):
                hit.add(path.name)
    return sorted(hit)


def audit(root=ROOT, releases_root=None, launchagents_dir=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 路径都可注入 ⇒ 可测）。"""
    root = Path(root)
    releases_root = releases_root or DEFAULT_RELEASES_ROOT
    launchagents_dir = launchagents_dir or DEFAULT_LAUNCHAGENTS
    releases_present = Path(releases_root).expanduser().is_dir()
    launchagents_present = Path(launchagents_dir).expanduser().is_dir()

    head = _git(root, ['rev-parse', 'HEAD'])
    jobs = launchd_pointing_at(releases_root, launchagents_dir)

    snapshots = []
    for found in discover_snapshots(releases_root):
        name = found['name']
        commit = name if _SHA_NAME_RE.match(name) else None
        in_repo = None
        behind = None
        if commit:
            in_repo = _git(root, ['cat-file', '-e', '%s^{commit}' % commit]) is not None
            if in_repo and head:
                count = _git(root, ['rev-list', '--count', '%s..%s' % (commit, head)])
                behind = int(count) if count is not None and count.isdigit() else None
        files = diff_against_repo(found['path'], root)
        shapes = scan_shape_judgement(found['path'])
        live_jobs = [j for j in jobs if j['snapshot'] == name]
        # ⚠⚠⚥⚠▣ **⚠ 入口文件【从 launchd 注册的参数里取】**（⚠ 不硬编码）
        entry_files = []
        for job in live_jobs:
            for arg in job.get('entry_args', []):
                candidate = Path(arg)
                if candidate.is_file():
                    entry_files.append(candidate)
        entry_undetermined = any(j['parse_state'] != 'READ' for j in live_jobs)
        one_hop = reachable_in_one_hop(found['path'], entry_files) if entry_files else []
        trap_files = {h['file'] for h in shapes if h['sites']}
        reachable_traps = sorted(trap_files & set(one_hop))
        divergence = [f['path'] for f in files if f.get('trap_divergence')]
        snapshots.append({
            'name': name,
            'path': str(found['path']),
            'commit': commit,
            'commit_in_this_repo': in_repo,
            'commits_behind_head': behind,
            'files_total': len(files),
            'files_different': len([f for f in files if f['status'] == 'DIFFERENT']),
            'files_absent_in_repo': len([f for f in files
                                         if f['status'] == 'ABSENT_IN_REPO']),
            'files': files,
            'trap_shapes': shapes,
            # ⚠⚠⚥⚠▣ **⚠ 两类挂死形状必须分开报**（⚠ 一个数好几个口径 ⇒ 它不是数）
            # ⚠ **⇒ POSIX 陷阱（⚠ `timeout=` 那种）** vs **无界等待（⚠ 不给 `timeout=`）**
            'trap_sites_total': sum(len([x for x in s['sites']
                                         if x['posix_trap']]) for s in shapes),
            'unbounded_sites_total': sum(len([x for x in s['sites']
                                               if not x['posix_trap']])
                                         for s in shapes),
            'trap_state_undetermined': len([s for s in shapes
                                            if s['state'] == 'UNDETERMINED']),
            'trap_divergence_files': divergence,
            'referenced_by_jobs': live_jobs,
            'is_live': bool(live_jobs),
            'entry_files': [str(f) for f in entry_files],
            'entry_resolution_undetermined': entry_undetermined,
            'reachable_in_one_hop': one_hop,
            'trap_files': sorted(trap_files),
            'trap_files_reachable_in_one_hop': reachable_traps,
        })

    live = [s for s in snapshots if s['is_live']]
    total_traps = sum(s['trap_sites_total'] for s in snapshots)
    total_unbounded = sum(s['unbounded_sites_total'] for s in snapshots)
    divergence_all = [f for s in snapshots for f in s['trap_divergence_files']]
    divergence_undetermined = sum(len([f for f in s['files']
                                       if f.get('trap_divergence_undetermined')])
                                  for s in snapshots)
    summary = {
        'releases_root': str(Path(releases_root).expanduser()),
        'releases_present': releases_present,
        'launchagents_present': launchagents_present,
        'snapshots': len(snapshots),
        'live_snapshots': len(live),
        'snapshots_behind_head': len([s for s in snapshots
                                      if s['commits_behind_head']]),
        'max_commits_behind': _max_behind(snapshots),
        'files_different_total': sum(s['files_different'] for s in snapshots),
        'trap_sites_in_deployment_tree': total_traps,
        'unbounded_sites_in_deployment_tree': total_unbounded,
        'trap_state_undetermined': sum(s['trap_state_undetermined']
                                        for s in snapshots),
        'trap_divergence_undetermined': divergence_undetermined,
        'trap_divergence_files': divergence_all,
        'live_tree_has_repo_banned_shapes': (
            any(s['trap_sites_total'] for s in live)) if live else None,
        'banned_shapes_reachable_in_one_hop': (
            any(s['trap_files_reachable_in_one_hop'] for s in live)
            if live else None),
        'entry_resolution_undetermined': (
            any(s['entry_resolution_undetermined'] for s in live)
            if live else None),
        'head': head,
    }
    return {
        'provenance': provenance(),
        'audit': 'deploy_tree_audit',
        'root': str(root),
        'snapshots': snapshots,
        'launchd_jobs': jobs,
        'summary': summary,
    }


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('部署态快照审计（§5.122）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'],
                                             prov['machine_node']))
    lines.append('  快照根：%s（%s）' % (
        s['releases_root'], '在' if s['releases_present'] else '⚠ 不存在 ⇒ 不可判'))
    lines.append('')
    if not data['snapshots']:
        lines.append('⚠ 没有快照可审（⚠ 不可判 —— ⚠ 不是「零处」）')
        return '\n'.join(lines)
    lines.append('【快照】%d 个 ｜ 其中被 launchd 引用（活）的 %d 个' % (
        s['snapshots'], s['live_snapshots']))
    for snap in data['snapshots']:
        lines.append('  ── %s' % snap['name'])
        lines.append('     commit=%s（在本仓：%s）｜ 落后 HEAD：%s' % (
            (snap['commit'] or '⚠ 目录名不是 sha'),
            {True: '✅', False: '❌', None: '⚠ 不可判'}[snap['commit_in_this_repo']],
            snap['commits_behind_head']
            if snap['commits_behind_head'] is not None else '⚠ 不可判'))
        lines.append('     文件 %d 个 ｜ 与仓内不同 %d ｜ 仓内已无 %d' % (
            snap['files_total'], snap['files_different'],
            snap['files_absent_in_repo']))
        lines.append('     仓内已禁的形状（POSIX 陷阱）：%d 处'
                     '｜ 无界等待：%d 处%s' % (
                         snap['trap_sites_total'], snap['unbounded_sites_total'],
                         '（⚠ %d 个文件读不懂 ⇒ 不可判）' % snap['trap_state_undetermined']
                         if snap['trap_state_undetermined'] else ''))
        for hit in snap['trap_shapes']:
            for site in hit['sites']:
                lines.append('        %s %s:%s %s' % (
                    '⚠' if site['posix_trap'] else '·',
                    hit['file'], site['lineno'], site['shape']))
        for rel in snap['trap_divergence_files']:
            lines.append('        ⚠⚠ 差异【本身】就是禁形：%s（仓里已修好 · 快照里没修）' % rel)
        lines.append('     被 launchd 引用：%s' % (
            ', '.join(j['job'] for j in snap['referenced_by_jobs']) or '（无）'))
        if snap['is_live']:
            lines.append('     入口（从注册解析）：%s' % (
                ', '.join(snap['entry_files'])
                or '⚠ 没解析出（⚠ 注册不可判）'))
            lines.append('     一跳可达：%s' % (
                ', '.join(snap['reachable_in_one_hop']) or '（入口文件没提到任何快照内文件）'))
            lines.append('     ⚠ 陷阱文件在一跳内可达：%s' % (
                ', '.join(snap['trap_files_reachable_in_one_hop'])
                or '（否 ⇒ ⚠「不活跃」在一跳口径下成立；⚠ 多跳不可判）'))
    lines.append('')
    lines.append('【结论】')
    lines.append('  实际在跑的那棵树上，有仓内已禁的形状：%s' % (
        {True: '⚠ 有（%d 处）' % s['trap_sites_in_deployment_tree'],
         False: '✅ 没有', None: '⚠ 不可判（⚠ 没有活的快照）'}[
            s['live_tree_has_repo_banned_shapes']]))
    lines.append('  ⚠ 而它【一跳内】可达：%s' % (
        {True: '⚠ 是 ⇒ ⇒ 「不活跃」站不住',
         False: '否 ⇒ ⇒ 「不活跃」在【一跳】口径下成立（⚠ 多跳不可判）',
         None: '⚠ 不可判'}[s['banned_shapes_reachable_in_one_hop']]))
    lines.append('  ⚠ 「仓里已修好 · 快照里没修」的文件：%s' % (
        ', '.join(s['trap_divergence_files']) or '（无）'))
    lines.append('  ⚠ 分叉判定不可判的文件：%d' % s['trap_divergence_undetermined'])
    lines.append('  ⇒ ⇒ ⚠ **仓内的判据一眼都不看这棵树** ⇒ ⇒ ⚠ 「仓里全绿」不等于「跑着的那棵也干净」')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='部署态快照审计（只读，§5.122）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--releases-root', default=None,
                        help='仓外快照根（可注入）')
    parser.add_argument('--launchagents-dir', default=None,
                        help='launchd 注册目录（可注入）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, releases_root=args.releases_root,
                 launchagents_dir=args.launchagents_dir)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())

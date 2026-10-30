#!/usr/bin/env python3
"""**「模型常驻」的记账方对账** —— 谁在给「模型常驻」记账？它们记的是同一件事吗？（只读 · §5.130）

⚠⚠⚥⚠▣ **这一波问的是「模型常驻这件事，机器上说得清吗」** ——

⚠ §5.127 / §5.128 / §5.129 查的是【备份】那侧的记账方
⚠ **⇒ ⇒ 而这一波查的是【模型常驻】这侧的记账方**

⚠⚠⚥ **⚠ 实测答案是：⚠「模型常驻」有【三个记账方】，⚠ 而没有一个在判它**

⚠ ① **health.py**（⚠ 仓内 · 已发布 · 已备份）—— 端点 `:8000/v1/models`
⚠   ⇒ ⇒ **那是【清单面】**（⚠ 模型在不在清单里 ⇒ 与它此刻【常不常驻】无关）
⚠   ⇒ ⇒ ⇒ **而它的退出码【只看磁盘】**（⚠ `service` 一个字都没进退出码）
⚠ ② **studio-keepwarm.py**（⚠ **仓外孤儿**：⚠ 不在仓内 · 不在发布清单 · 不在备份白名单）
⚠   —— 端点 `:3425/v1/chat/completions`（⚠ 推理面 · ⚠ 比清单强）
⚠   ⇒ ⇒ **但它的失败不反映在退出码上**（⚠ 实测：⚠ 非零退出码 **0** 个）
⚠   ⇒ ⇒ ⇒ **而一次 chat 成功【也不证明常驻】**（⚠ omlx 有【按需加载】⇒ ⇒ 冷模型也会成功）
⚠ ③ **launchd `com.local.studio-keepwarm`**（⚠ 900 秒一次）—— ⚠ 它只看退出码
⚠   ⇒ ⇒ ⇒ **⇒ ⇒ 上面两条的失败，被它【一起吃掉】了**

⚠⚠⚥⚠▣ **⚠ 而【能判常驻的那个面】是存在的** ——
⚠ omlx-server 提供 `/v1/models/status` ⇒ `loaded` · `loaded_count` · `actual_size` · `last_access`
⚠ ⇒ ⇒ ⇒ **⇒ 仓内没有任何一处读它**
⚠ ⇒ ⇒ ⇒ **⇒（仓内那个读 `loaded` 的 `model_gateway_probe.py` 走的是【MBP 的 omlxcd Unix socket】，⚠ 覆盖不到 studio 的 :8000）**

⚠⚠⚥⚠▣ **⚠ 危害（单独验，同一份读数里就有对照组）** ——
⚠ `last_access` 是这个系统里【唯一】能回答「谁真的在用这个模型」的字段
⚠ ⇒ ⇒ 而 keepwarm 每 15 分钟打一次 ⇒ ⇒ **它把两个模型的 `last_access` 刷成了自己的时间戳**
⚠ ⇒ ⇒ ⇒ 而第三个常驻模型（⚠ 不在保活名单里）⇒ ⇒ 它的 `last_access` 是【真实业务时间】
⚠ ⇒ ⇒ ⇒ ⇒ **⇒⇒ 保活模型与非保活模型的 `last_access` 不可比**
⚠ ⇒ ⇒ ⇒ ⇒ **⇒⇒⇒ 【⇒ 保活机制抹掉了「模型是不是真的在被用」这个唯一的信号】**

⚠ **只读**：⚠ 只读仓内脚本源码（⚠ Python 侧按 AST 读）＋ 对端机器的三个只读面
⚠ （⚠ 保活脚本源码 · 两个 launchd plist · 常驻面 json）
⚠ **不写任何文件、不改任何回执、不动任何调度**（⚠ §5.122 纪律）。

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/model_residency_audit.py
    python3 scripts/model_residency_audit.py --peer studio --json
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import io
import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
from _bounded_read import run_compat  # noqa: E402  —— 共享实现唯一一份字节

#: ⚠ **仓内扫描范围**（⚠ 相对仓根；⚠ **路径是推导出来的，不写死**）
SCAN_DIRS = ('scripts', 'ops/studio')

#: ⚠ **默认的对端保活脚本**（⚠ 相对 home；⚠ 可注入）
DEFAULT_KEEPER = '.local/bin/studio-keepwarm.py'
#: ⚠ **默认的对端保活调度**（⚠ 相对 home；⚠ 可注入）
DEFAULT_KEEPER_PLIST = 'Library/LaunchAgents/com.local.studio-keepwarm.plist'
#: ⚠ **默认的对端健康调度**（⚠ 相对 home；⚠ 可注入）
DEFAULT_HEALTH_PLIST = 'Library/LaunchAgents/com.local.work-agent.studio-health.plist'
#: ⚠ **默认的【能判常驻的那个面】**（⚠ 可注入）
DEFAULT_STATUS_URL = 'http://127.0.0.1:8000/v1/models/status'
#: ⚠ **默认的【清单面】**（⚠ 可注入；⚠ 它是 health 查的那个面）
DEFAULT_CATALOG_URL = 'http://127.0.0.1:8000/v1/models'

#: ⚠ **⚠ 环境变量名**（⚠ health 调度用它覆盖健康端点）
HEALTH_URL_ENV = 'WORK_AGENT_BACKEND_HEALTH_URL'

#: ⚠ **面 ⇒ 路径尾缀**（⚠ 读数名【写死口径】：⚠ 「清单面」与「常驻面」不是一回事）
FACE_SUFFIX = (
    ('resident', '/v1/models/status'),
    ('catalog', '/v1/models'),
    ('inference', '/chat/completions'),
)

_URL_RE = re.compile(r'^https?://(?P<host>[^/:]+)(?::(?P<port>\d+))?(?P<path>/.*)?$')


# ══════════════════════════════════════════════════════════════
#  ① 仓内推导（⚠ 路径与清单【全部推导】出来 ⇒ 不在本仓复制一份）
# ══════════════════════════════════════════════════════════════


def _parse_module(path):
    """⇒ AST（⚠ 读不到 / 语法坏 ⇒ None ⇒ **不可判**，⚠ 不是「空」）"""
    try:
        return ast.parse(Path(path).read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, SyntaxError):
        return None


def studio_scripts(root):
    """⇒ 仓内 `ops/studio` 下的脚本（⚠ **推导**出来 ⇒ 不写死文件名）"""
    base = Path(root) / 'ops' / 'studio'
    if not base.is_dir():
        return []
    return sorted(p for p in base.glob('*.py') if p.is_file())


def find_health_script(root):
    """⇒ 仓内的健康脚本（⚠ 靠【它自己定义了 `health_endpoint`】认出来 ⇒ 不写死路径）

    ⚠⚠⚥ **⚠ 为什么不用「文件名是 health.py」认**：⚠ 那会把它和别的同形脚本混起来
    ⚠ ⇒ ⇒ **⚠ 按【它自己声明了什么】认，才是真的认**（⚠ §5.116 的同族问题）
    """
    found = []
    for path in studio_scripts(root):
        tree = _parse_module(path)
        if tree is None:
            continue
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == 'health_endpoint':
                found.append(path)
                break
    return found[0] if len(found) == 1 else None


def _module_string_tuples(tree):
    """⇒ 模块级的「全字符串元组」常量（⚠ 名字大写 ⇒ 那是清单，不是数据）"""
    out = []
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Tuple):
            continue
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        if not names or not all(n.isupper() for n in names):
            continue
        values = [e.value for e in node.value.elts
                  if isinstance(e, ast.Constant) and isinstance(e.value, str)]
        if len(values) == len(node.value.elts) and values:
            out.append(tuple(values))
    return out


def release_manifest(root, anchor_rel=None):
    """⇒ 发布清单（⚠ **唯一真源读法**：⚠ 从发布器里【读】那个元组 ⇒ 不在本仓复制一份）

    ⚠⚠⚥ **⚠ 怎么认哪个元组才是发布清单**：⚠ `ops/studio/` 里有好几个「全字符串元组」
    ⚠ ⇒ ⇒ **⇒ 判据是【它包不包含健康脚本那条】**（⚠ 那是发布清单的定义用途）
    ⚠ ⇒ ⇒ ⇒ 认不出 ⇒ ⇒ **不可判**（⚠ 不是「空清单」）
    """
    if not anchor_rel:
        return None
    for path in studio_scripts(root):
        tree = _parse_module(path)
        if tree is None:
            continue
        for candidate in _module_string_tuples(tree):
            if anchor_rel in candidate:
                return candidate
    return None


def _home_path_parts(node):
    """⇒ `home / 'a' / 'b'` 这条链上的字符串（⚠ 形状 ⇒ 不靠变量名）"""
    parts = []
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        if not (isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, str)):
            return None
        parts.append(node.right.value)
        node = node.left
    return parts


def backup_whitelist(root):
    """⇒ 备份白名单（⚠ **推导**出来：⚠ 那个【会归档】的模块里的一串 `home / '…'`）

    ⚠⚠⚥ **⚠ 为什么不用变量名认**：⚠ `ops/studio/` 里有 11 处「`home / '…'` 列表」
    ⚠ ⇒ ⇒ **⇒ 判据是【它是不是那个会写归档的模块】（⚠ 即：⚠ 它引了 `tarfile`）**
    ⚠ ⇒ ⇒ ⇒ 认不出 ⇒ ⇒ **不可判**（⚠ 不是「没白名单」）
    """
    for path in studio_scripts(root):
        tree = _parse_module(path)
        if tree is None:
            continue
        imports_tar = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == 'tarfile':
                        imports_tar = True
        if not imports_tar:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.List):
                continue
            if not node.value.elts:
                continue
            groups = []
            for elt in node.value.elts:
                parts = _home_path_parts(elt)
                if parts is None:
                    groups = []
                    break
                groups.append('/'.join(reversed(parts)))
            if groups:
                return sorted(set(groups))
    return None


def repo_basenames(root):
    """⇒ 仓内（扫描范围内）出现过的所有 basename（⚠ 用于「仓外孤儿」判定）"""
    out = set()
    base = Path(root)
    for top in SCAN_DIRS:
        directory = base / top
        if not directory.is_dir():
            continue
        for path in directory.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                out.add(path.name)
    return out


# ══════════════════════════════════════════════════════════════
#  ② 面的口径（⚠ 读数名【写死口径】：⚠ 清单面 ≠ 常驻面 ≠ 推理面）
# ══════════════════════════════════════════════════════════════


def face_of(path):
    """⇒ 一个 URL 路径属于【哪个面】（⚠ 清单面 / 常驻面 / 推理面 / 其它 / 未知）

    ⚠⚠⚥⚠▣ **⚠ 口径是【后缀】不是【前缀】** —— ⚠ 前缀口径下
    ⚠ `/v1/models/status` 会被 `/v1/models` 吃掉（⚠ 那是把「常驻面」读成
    ⚠ 「清单面」的经典错）⇒ ⇒ ⇒ **⇒ 而【后缀口径下两个后缀是互斥的】**
    ⚠ ⇒ ⇒ ⇒ **⇒⇒ 所以【顺序】根本不是判据的正确性来源**（⚠ 那是假说法）
    """
    if not path:
        return 'unknown'
    for face, suffix in FACE_SUFFIX:
        if path.endswith(suffix):
            return face
    return 'other'


def parse_url(value):
    """⇒ URL ⇒ {host, port, path}（⚠ 读不到 ⇒ None）"""
    if not isinstance(value, str):
        return None
    m = _URL_RE.match(value.strip())
    if not m:
        return None
    path = m.group('path') or '/'
    return {'url': value.strip(), 'host': m.group('host'),
            'port': int(m.group('port')) if m.group('port') else None,
            'path': path, 'face': face_of(path)}


# ══════════════════════════════════════════════════════════════
#  ③ 仓内的健康脚本（⚠ AST 权威）
# ══════════════════════════════════════════════════════════════


def _return_expr_names(func):
    """⇒ `func` 里所有 `return` 表达式引用的【名字】与【下标键】"""
    names = set()
    keys = set()
    for node in ast.walk(func):
        if not isinstance(node, ast.Return) or node.value is None:
            continue
        for sub in ast.walk(node.value):
            if isinstance(sub, ast.Name):
                names.add(sub.id)
            elif isinstance(sub, ast.Subscript) and isinstance(sub.slice, ast.Constant) \
                    and isinstance(sub.slice.value, str):
                keys.add(sub.slice.value)
    return names, keys


def health_profile(root):
    """⇒ 仓内健康脚本的口径（⚠ 端点面 ＋ 退出码依赖什么）"""
    script = find_health_script(root)
    out = {'script': None, 'face': 'unknown', 'declared_paths': [],
           'exit_names': [], 'exit_keys': [], 'exit_sees_service': None,
           'self_declares_unverified': False}
    if script is None:
        return out
    out['script'] = script.relative_to(Path(root)).as_posix()
    tree = _parse_module(script)
    if tree is None:
        return out
    # ⚠ 端点路径：⚠ 字符串常量里以 `/v1/` 开头的那些
    paths = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and node.value.startswith('/v1/'):
            paths.add(node.value)
    out['declared_paths'] = sorted(paths)
    out['face'] = face_of(sorted(paths)[0]) if len(paths) == 1 else (
        'unknown' if not paths else 'other')
    # ⚠ 退出码：⚠ `main` 的 return 表达式引用了什么
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'main':
            names, keys = _return_expr_names(node)
            out['exit_names'] = sorted(names)
            out['exit_keys'] = sorted(keys)
            out['exit_sees_service'] = 'service' in keys or 'service' in names
            break
    # ⚠ 它自己有没有承认「没验功能」
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value in ('REACHABLE_NOT_FUNCTIONALLY_VERIFIED', 'NOT_MEASURED'):
                out['self_declares_unverified'] = True
    return out


# ══════════════════════════════════════════════════════════════
#  ④ 对端的保活脚本（⚠ AST 权威）
# ══════════════════════════════════════════════════════════════


def keeper_profile(source):
    """⇒ 对端保活脚本的口径（⚠ 端点 · 模型 · 退出码 · 有没有无界等待）

    ⚠⚠⚥ **⚠ 退出码这一项是本波的核心** ——
    ⚠ **⚠ 失败必须能落到【退出码】上**，⚠ 否则调度层永远看不到它
    ⚠ ⇒ ⇒ **⚠ 所以「非零退出码有几个」是这一层唯一重要的读数**
    """
    out = {'read': False, 'endpoints': [], 'face': 'unknown', 'models': [],
           'exit_codes': [], 'nonzero_exit_codes': [], 'unbounded_subprocess': None,
           'parse_error': None}
    if not source:
        return out
    try:
        tree = ast.parse(source)
    except SyntaxError:
        out['parse_error'] = 'SyntaxError'
        return out
    out['read'] = True
    # ⚠ 端点：⚠ 字符串常量里的 http(s) URL
    urls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            parsed = parse_url(node.value)
            if parsed and parsed['path'] != '/':
                urls.append(parsed)
    out['endpoints'] = urls
    out['face'] = urls[0]['face'] if len(urls) == 1 else ('unknown' if not urls else 'other')
    # ⚠ 模型名单：⚠ 模块级的「全字符串、且带命名空间前缀」列表
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.List) \
                and node.value.elts:
            values = [e.value for e in node.value.elts
                      if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if len(values) == len(node.value.elts) and values \
                    and all('/' in v and not v.startswith('http') for v in values):
                out['models'] = sorted(set(values))
                break
    # ⚠ 退出码：⚠ `sys.exit(N)` / `raise SystemExit(N)` / `main` 的字面量 return
    codes = set()
    main_returns = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Attribute) and fn.attr == 'exit' \
                    and isinstance(fn.value, ast.Name) and fn.value.id == 'sys' \
                    and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, int):
                codes.add(node.args[0].value)
        if isinstance(node, ast.Raise) and node.exc is not None:
            exc = node.exc
            if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) \
                    and exc.func.id == 'SystemExit' and exc.args \
                    and isinstance(exc.args[0], ast.Constant) \
                    and isinstance(exc.args[0].value, int):
                codes.add(exc.args[0].value)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'main':
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and sub.value is not None \
                        and isinstance(sub.value, ast.Constant) \
                        and isinstance(sub.value.value, int):
                    main_returns.add(sub.value.value)
    # ⚠ `SystemExit(main())` ⇒ ⇒ main 的返回值就是退出码
    uses_main_exit = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Raise) and node.exc is not None:
            exc = node.exc
            if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name) \
                    and exc.func.id == 'SystemExit' and exc.args \
                    and isinstance(exc.args[0], ast.Call) \
                    and isinstance(exc.args[0].func, ast.Name) \
                    and exc.args[0].func.id == 'main':
                uses_main_exit = True
    if uses_main_exit:
        codes |= main_returns
    out['exit_codes'] = sorted(codes)
    out['nonzero_exit_codes'] = sorted(c for c in codes if c != 0)
    # ⚠ 无界等待：⚠ `subprocess.run` / `Popen` 没带 `timeout=`
    unbounded = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = None
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                    and fn.value.id == 'subprocess':
                name = fn.attr
            if name in ('run', 'Popen', 'check_output', 'check_call'):
                if not any(k.arg == 'timeout' for k in node.keywords):
                    unbounded = True
    out['unbounded_subprocess'] = unbounded
    return out


# ══════════════════════════════════════════════════════════════
#  ⑤ 对端采集（⚠ 一趟 ssh · ⚠ 远端脚本【自包含】· ⚠ 全程只读）
# ══════════════════════════════════════════════════════════════

REMOTE_SCRIPT = r'''
import json, os, sys, urllib.request

script_path, keeper_plist, health_plist, status_url, catalog_url = sys.argv[1:6]
out = {}

try:
    with open(script_path, 'r', encoding='utf-8', errors='replace') as fh:
        out['keeper_source'] = fh.read()
    out['keeper_read'] = True
except Exception as exc:
    out['keeper_read'] = False
    out['keeper_error'] = type(exc).__name__

for key, path in (('keeper_plist', keeper_plist), ('health_plist', health_plist)):
    # ⚠⚠⚥⚠▣ **§5.150：读法走共享那份**（⚠ 唯一真源）
    read = _pr.read_plist(path)
    d = read.get('data')
    if read.get('state') == 'OK' and isinstance(d, dict):
        out[key] = {'read': True, 'label': d.get('Label'),
                    'program_arguments': d.get('ProgramArguments'),
                    'start_interval': d.get('StartInterval'),
                    'env': d.get('EnvironmentVariables') or {}}
    else:
        out[key] = {'read': False, 'error': read.get('error') or 'READ_ERROR'}

try:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(status_url, timeout=8) as resp:
        out['status'] = {'read': True,
                         'body': json.loads(resp.read().decode('utf-8', 'replace'))}
except Exception as exc:
    out['status'] = {'read': False, 'error': type(exc).__name__}

try:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(catalog_url, timeout=8) as resp:
        out['catalog'] = {'read': True,
                          'body': json.loads(resp.read().decode('utf-8', 'replace'))}
except Exception as exc:
    out['catalog'] = {'read': False, 'error': type(exc).__name__}

print(json.dumps(out, ensure_ascii=False))
'''


def default_peer_reader(peer, keeper, keeper_plist, health_plist, status_url,
                        catalog_url=DEFAULT_CATALOG_URL, timeout=30):
    """⇒ 读对端机器的三个只读面（⚠ 读不到 ⇒ **不可判**，⚠ 不是「空」）

    ⚠⚠⚥ **⚠ 有界**：⚠ 一律走 `scripts/_bounded_read.py::run_compat`
    （⚠ §5.115 的 POSIX 陷阱纪律）⇒ ⇒ **不许用 `subprocess.run(timeout=)`**。

    ⚠⚠⚥ **⚠ 远端脚本走【stdin】**（⚠ §5.113）⇒ ⇒ **路径只当 argv 传，⚠ 源码不进 argv**
    """
    argv = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
            peer, 'python3', '-',
            keeper, keeper_plist, health_plist, status_url, catalog_url]
    try:
        completed = run_compat(argv, timeout=timeout, capture_output=True,
                               text=True, input=REMOTE_SCRIPT)
    except Exception:
        return None
    if completed.returncode != 0 or not completed.stdout:
        return None
    try:
        return json.loads(completed.stdout)
    except ValueError:
        return None


# ══════════════════════════════════════════════════════════════
#  ⑥ 常驻面（⚠ 唯一能回答「谁真的在用」的那份读数）
# ══════════════════════════════════════════════════════════════


def residency_profile(status, keeper_models):
    """⇒ 常驻面的读数（⚠ 按【保活名单】与【不在名单】分成两组）

    ⚠⚠⚥⚠▣ **⚠ 为什么要分组** ——
    ⚠ `last_access` 是系统里唯一能回答「谁真的在用这个模型」的字段
    ⚠ ⇒ ⇒ 而 keepwarm 每 15 分钟打一次 ⇒ ⇒ **它会把自己的时间戳写进去**
    ⚠ ⇒ ⇒ ⇒ **⇒ 保活模型的 `last_access` 与非保活模型的【不可比】**
    ⚠ ⇒ ⇒ ⇒ ⇒ **⇒⇒【⇒ 保活机制抹掉了「模型是不是真的在被用」这个唯一的信号】**
    """
    out = {'face_available': False, 'model_count': None, 'loaded_count': None,
           'all_ids': [], 'loaded_ids': [], 'paths': {},
           'keeper_last_access': {}, 'other_loaded_last_access': {},
           'keeper_models': {}, 'error': None}
    if not status or not status.get('read'):
        out['error'] = (status or {}).get('error') or 'NOT_READ'
        return out
    body = status.get('body') or {}
    models = body.get('models')
    if not isinstance(models, list):
        out['error'] = 'NO_MODELS'
        return out
    out['face_available'] = True
    out['model_count'] = body.get('model_count')
    out['loaded_count'] = body.get('loaded_count')
    keeper_basenames = set()
    for name in keeper_models or []:
        keeper_basenames.add(name.rsplit('/', 1)[-1])
    for m in models:
        if not isinstance(m, dict):
            continue
        mid = m.get('id')
        if not isinstance(mid, str):
            continue
        out['all_ids'].append(mid)
        if isinstance(m.get('model_path'), str):
            out['paths'][mid] = m['model_path']
        if not m.get('loaded'):
            continue
        out['loaded_ids'].append(mid)
        # ⚠ 按【basename】匹配（⚠ `omlx/Qwen…` 对上 `Qwen…`）⇒ ⚠ 名字空间前缀不算身份
        if mid.rsplit('/', 1)[-1] in keeper_basenames:
            out['keeper_last_access'][mid] = m.get('last_access')
            out['keeper_models'][mid] = True
        else:
            out['other_loaded_last_access'][mid] = m.get('last_access')
    out['loaded_ids'] = sorted(out['loaded_ids'])
    out['all_ids'] = sorted(out['all_ids'])
    return out


# ══════════════════════════════════════════════════════════════
#  ⑥-2 两个面的模型集（⚠ ⚠ 实测：⚠ 连【有几个模型】都不一样）
# ══════════════════════════════════════════════════════════════


def face_diff(catalog, residency):
    """⇒ 清单面与常驻面的模型集差（⚠ **两个面连模型数都可能不一样**）

    ⚠⚠⚥⚠▣ **⚠ 实测（studio · :8000）**：⚠ 清单面 **43** 条 ＋ 常驻面 **44** 个
    ⚠ ⇒ ⇒ **⇒ 差的那一个住在 `~/.local/share/work-agent/models`**
    ⚠ ⇒ ⇒ ⇒ **⇒⇒ 那正是 `config/studio.json` 声明的【内部基线模型根】**
    ⚠ ⇒ ⇒ ⇒ ⇒ **⇒⇒⇒ 【⇒ 仓内声明的基线模型根里的模型，⚠ 在 health 查的那个面上【看不见】】**

    ⚠⚠⚥ **⚠ 这不是「哪个面对」的偏好问题** —— ⚠ 是【两个面给出不同的事实】
    ⇒ ⇒ **⇒ 凡是拿模型数量/模型名单当读数的，⚠ 都得先说【哪个面】**
    """
    out = {'catalog_read': False, 'catalog_count': None, 'resident_count': None,
           'only_in_resident': [], 'only_in_catalog': [], 'resident_only_paths': {},
           'error': None}
    if not catalog or not catalog.get('read'):
        out['error'] = (catalog or {}).get('error') or 'NOT_READ'
        return out
    body = catalog.get('body') or {}
    items = body.get('data')
    if not isinstance(items, list):
        out['error'] = 'NO_ITEMS'
        return out
    cat = set()
    for m in items:
        if isinstance(m, dict) and isinstance(m.get('id'), str):
            cat.add(m['id'])
    res = set(residency.get('all_ids') or [])
    out['catalog_read'] = True
    out['catalog_count'] = len(cat)
    out['resident_count'] = len(res)
    out['only_in_resident'] = sorted(res - cat)
    out['only_in_catalog'] = sorted(cat - res)
    paths = residency.get('paths') or {}
    for mid in out['only_in_resident']:
        if mid in paths:
            out['resident_only_paths'][mid] = paths[mid]
    return out


def declared_model_roots(root):
    """⇒ 仓内声明的模型根（⚠ 从【声明文件】里读出来 ⇒ 不在本仓写死）

    ⚠⚠⚥ **⚠ 怎么找到那个声明文件**：⚠ 扫仓内 `config/*.json`，
    ⚠ 认【它声明了 `model_roots`】的那个 ⇒ ⇒ 不靠文件名
    """
    base = Path(root) / 'config'
    if not base.is_dir():
        return []
    for path in sorted(base.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if not isinstance(data, dict) or 'model_roots' not in data:
            continue
        roots = []
        for entry in data.get('model_roots') or []:
            if isinstance(entry, dict):
                rel = entry.get('relative_to_home')
                if isinstance(rel, str):
                    roots.append(rel)
                elif isinstance(entry.get('absolute'), str):
                    roots.append(entry['absolute'])
        return sorted(set(roots))
    return []


# ══════════════════════════════════════════════════════════════
#  ⑦ 汇总
# ══════════════════════════════════════════════════════════════


def audit(root=ROOT, peer=None, keeper=DEFAULT_KEEPER,
          keeper_plist=DEFAULT_KEEPER_PLIST, health_plist=DEFAULT_HEALTH_PLIST,
          status_url=DEFAULT_STATUS_URL, catalog_url=DEFAULT_CATALOG_URL,
          peer_reader=None, now=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）"""
    root = Path(root)
    now = now or dt.datetime.now(dt.timezone.utc).isoformat()
    health = health_profile(root)
    manifest = release_manifest(root, health.get('script'))
    whitelist = backup_whitelist(root)

    out = {
        'schema': 'work-agent.model-residency-audit/v1',
        'measured_at': now,
        'provenance': provenance(),
        'health': health,
        'release_manifest': list(manifest) if manifest else None,
        'backup_whitelist': list(whitelist) if whitelist else None,
        'keeper': {'read': False, 'endpoints': [], 'face': 'unknown', 'models': [],
                   'exit_codes': [], 'nonzero_exit_codes': [],
                   'unbounded_subprocess': None, 'parse_error': None},
        'keeper_schedule': None,
        'health_schedule': None,
        'orphan': {'not_in_repo': None, 'not_in_release_manifest': None,
                   'not_in_backup_whitelist': None},
        'seam': {'health_endpoint': None, 'keeper_endpoint': None,
                 'same_service': None, 'same_face': None,
                 'resident_face': None, 'health_face_is_resident': None},
        'residency': residency_profile(None, []),
        'face_diff': face_diff(None, []),
        'declared_model_roots': declared_model_roots(root),
        'peer': None,
    }
    # ⚠ 孤儿三问（⚠ 按【basename】比：⚠ 模块名 ↔ 路径不是一回事）
    # ⚠⚠⚥ **⚠ 读数名【写死口径】**：⚠ 这三个是「【不】在……」⇒ ⇒ True ＝ **确实不在**
    # ⚠ ⇒ ⇒ 名字要是写成「在仓内吗」⇒ ⇒ **读数的意思会反过来**（⚠ 假读数比不报更坏）
    keeper_name = os.path.basename(keeper)
    out['orphan']['not_in_repo'] = keeper_name not in repo_basenames(root)
    if manifest is not None:
        out['orphan']['not_in_release_manifest'] = keeper_name not in [
            os.path.basename(p) for p in manifest]
    if whitelist is not None:
        out['orphan']['not_in_backup_whitelist'] = keeper_name not in [
            os.path.basename(p) for p in whitelist]

    if peer is None:
        out['residency']['error'] = 'NO_PEER'
        return out
    reader = peer_reader or default_peer_reader
    bundle = reader(peer, keeper, keeper_plist, health_plist, status_url,
                   catalog_url)
    out['peer'] = peer
    if not bundle:
        out['residency']['error'] = 'PEER_UNREADABLE'
        return out

    keeper_source = bundle.get('keeper_source') if bundle.get('keeper_read') else None
    out['keeper'] = keeper_profile(keeper_source)
    kp = bundle.get('keeper_plist') or {}
    hp = bundle.get('health_plist') or {}
    if kp.get('read'):
        out['keeper_schedule'] = {'label': kp.get('label'),
                                  'program_arguments': kp.get('program_arguments'),
                                  'start_interval': kp.get('start_interval')}
    if hp.get('read'):
        out['health_schedule'] = {'label': hp.get('label'),
                                  'program_arguments': hp.get('program_arguments'),
                                  'start_interval': hp.get('start_interval'),
                                  'env': hp.get('env')}

    # ⚠ 接缝：⚠ health 实际查的是哪个端点（⚠ 调度用环境变量覆盖）
    health_url = None
    if hp.get('read'):
        health_url = (hp.get('env') or {}).get(HEALTH_URL_ENV)
    health_ep = parse_url(health_url) if health_url else None
    keeper_ep = out['keeper']['endpoints'][0] if out['keeper']['endpoints'] else None
    resident_ep = parse_url(status_url)
    out['seam'] = {
        'health_endpoint': health_ep,
        'keeper_endpoint': keeper_ep,
        'same_service': (None if not (health_ep and keeper_ep)
                         else health_ep['port'] == keeper_ep['port']),
        'same_face': (None if not (health_ep and keeper_ep)
                      else health_ep['face'] == keeper_ep['face']),
        'resident_face': resident_ep['face'] if resident_ep else 'unknown',
        'health_face_is_resident': (None if not health_ep
                                    else health_ep['face'] == 'resident'),
    }
    out['residency'] = residency_profile(bundle.get('status'),
                                          out['keeper']['models'])
    out['face_diff'] = face_diff(bundle.get('catalog'), out['residency'])
    return out


def render(data):
    """⇒ 人读的渲染（⚠ **只产读数，不判红** —— 遵守「不再加门禁」）"""
    lines = []
    h = data.get('health') or {}
    lines.append('「模型常驻」的记账方对账（§5.130）')
    lines.append('  测量时刻 %s ｜ 机器 %s'
                 % (data.get('measured_at'),
                    (data.get('provenance') or {}).get('machine_node')))
    lines.append('')
    lines.append('【记账方 ①】仓内健康脚本：%s' % (h.get('script') or '⚠ 认不出'))
    lines.append('  口径（面）：%s ｜ 声明的路径：%s'
                 % (h.get('face'), h.get('declared_paths')))
    lines.append('  退出码依赖：%s ｜ 退出码看见 service 吗：%s'
                 % (h.get('exit_keys'), h.get('exit_sees_service')))
    lines.append('  它自己承认没验功能：%s' % h.get('self_declares_unverified'))
    k = data.get('keeper') or {}
    lines.append('')
    lines.append('【记账方 ②】对端保活脚本（%s）' % (data.get('peer') or '未连'))
    lines.append('  口径（面）：%s ｜ 端点：%s'
                 % (k.get('face'), [e.get('url') for e in (k.get('endpoints') or [])]))
    lines.append('  保活名单：%s' % (k.get('models') or []))
    lines.append('  退出码：%s ｜ ⚠ 非零退出码：%s'
                 % (k.get('exit_codes'), k.get('nonzero_exit_codes')))
    lines.append('  ⚠ 有没有无界等待：%s' % k.get('unbounded_subprocess'))
    s = data.get('seam') or {}
    lines.append('')
    lines.append('【接缝】')
    lines.append('  health 端点：%s ｜ keeper 端点：%s'
                 % ((s.get('health_endpoint') or {}).get('url'),
                    (s.get('keeper_endpoint') or {}).get('url')))
    lines.append('  ⚠ 同一个服务吗：%s ｜ 同一个面吗：%s'
                 % (s.get('same_service'), s.get('same_face')))
    lines.append('  ⚠ health 查的是【能判常驻的那个面】吗：%s'
                 % s.get('health_face_is_resident'))
    o = data.get('orphan') or {}
    lines.append('')
    lines.append('【孤儿三问】保活脚本（⚠ 读数名【写死口径】：⚠ 「不在」⇒ ⇒ True ＝ 【确实不在】）')
    lines.append('  ⚠ 不在仓内：%s ｜ ⚠ 不在发布清单：%s ｜ ⚠ 不在备份白名单：%s'
                 % (o.get('not_in_repo'), o.get('not_in_release_manifest'),
                    o.get('not_in_backup_whitelist')))
    ks = data.get('keeper_schedule') or {}
    hs = data.get('health_schedule') or {}
    lines.append('')
    lines.append('【调度】')
    lines.append('  保活调度：%s ｜ 间隔：%s 秒'
                 % (ks.get('label'), ks.get('start_interval')))
    lines.append('  健康调度：%s ｜ 间隔：%s 秒'
                 % (hs.get('label'), hs.get('start_interval')))
    r = data.get('residency') or {}
    lines.append('')
    lines.append('【常驻面】%s' % ('读到了' if r.get('face_available')
                                   else '⚠ 读不到（%s）' % r.get('error')))
    if r.get('face_available'):
        lines.append('  模型总数：%s ｜ ⚠ 常驻数：%s'
                     % (r.get('model_count'), r.get('loaded_count')))
        lines.append('  ⚠ 保活名单里的模型：%s' % (r.get('keeper_models') or {}))
        lines.append('  ⚠ 保活模型的 last_access：%s' % (r.get('keeper_last_access') or {}))
        lines.append('  ⚠⚠⚥ 不在保活名单里的常驻模型 last_access：%s'
                     % (r.get('other_loaded_last_access') or {}))
    fd = data.get('face_diff') or {}
    lines.append('')
    lines.append('【⚠⚠⚥ 两个面的模型集】（⚠ 实测：⚠ 连【有几个模型】都不一样）')
    if fd.get('catalog_read'):
        lines.append('  清单面：%s 个 ｜ 常驻面：%s 个'
                     % (fd.get('catalog_count'), fd.get('resident_count')))
        lines.append('  ⚠ 只在常驻面：%s' % (fd.get('only_in_resident') or []))
        lines.append('  ⚠ 只在清单面：%s' % (fd.get('only_in_catalog') or []))
        for mid, path in (fd.get('resident_only_paths') or {}).items():
            lines.append('    · %s ⇒ 住在 %s' % (mid, path))
    else:
        lines.append('  ⚠ 读不到清单面（%s）' % fd.get('error'))
    lines.append('  仓内声明的模型根：%s' % (data.get('declared_model_roots') or []))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='模型常驻的记账方对账（只读）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--peer', default=None, help='⚠ 对端 ssh 别名')
    parser.add_argument('--keeper', default=DEFAULT_KEEPER)
    parser.add_argument('--keeper-plist', default=DEFAULT_KEEPER_PLIST)
    parser.add_argument('--health-plist', default=DEFAULT_HEALTH_PLIST)
    parser.add_argument('--status-url', default=DEFAULT_STATUS_URL)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    data = audit(root=Path(args.root), peer=args.peer, keeper=args.keeper,
                 keeper_plist=args.keeper_plist, health_plist=args.health_plist,
                 status_url=args.status_url)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

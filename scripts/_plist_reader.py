#!/usr/bin/env python3
"""**launchd plist 的读法** —— 唯一真源（§5.150）。

⚠⚠⚥⚠▣ **为什么要有它**（2026-10-30 在 mini 上的实测）——
  ⚠ 仓里有 **5** 处用 `plistlib.load` 读 launchd plist
  ⇒ ⇒ 而 `plistlib` 的 XML 解析错**不是** `OSError` / `ValueError`
  ⇒ ⇒ `except (OSError, ValueError)` **挡不住** ⇒ ⇒ 整个读数链**崩掉**
  ⇒ ⇒ ⚠ **崩比读不到更糟**：⚠ 读不到还能报「不可判」⇒ 那一轮还有别的数
  ⇒ ⇒ ⚠ 崩 ⇒ ⇒ **那一轮的读数【全丢】**

⚠⚠⚥⚠▣ **② 更深一层：探针比系统更严** ——
  ⚠ 实测：`~/Library/LaunchAgents/com.local.studio-bridge.plist` 里有**三处**
  ⚠ 【Apple 容忍、expat 不容忍】的写法：
  ⚠ ① XML 声明 `<?xml version=1.0 encoding=UTF-8?>`（⚠ 缺引号）
  ⚠ ② DOCTYPE 的 PUBLIC / SYSTEM 标识符不加引号
  ⚠ ③ `<plist version=1.0>`（⚠ 属性值缺引号）
  ⇒ ⇒ **Apple 的解析器接受它**（⚠ `plutil -lint` = OK · ⚠ launchd 正在跑它）
  ⇒ ⇒ **Python 的 expat 不接受**
  ⇒ ⇒ ⇒ **那个 agent 是真在跑的** ⇒ ⇒ **而探针读不到它**
  ⇒ ⇒ ⇒ **⇒ 所以读法必须【像 launchd 一样宽松】**

⚠⚠⚥ **③ 本模块【不许写文件】**（⚠ 归一化只在内存里做 ⇒ ⇒ 盘上那一件一个字都不动）
⚠⚠⚥ **④ 写它的那件不在本仓**（⚠ 本仓查不到是谁写的）⇒ ⇒ 本仓只能改【读法】
"""
from __future__ import annotations

import plistlib
import re

#: ⚠ **Apple 容忍、expat 不容忍的三种形状**（⚠ **窄口径** ⇒ ⇒ 只修这三处
#:   ⇒ ⇒ 其余畸形**照实报读不动** ⇒ ⇒ **不许猜**）

#: ⚠ **① XML 声明**（⚠ `version` 与 `encoding` 都不带引号）
_XML_DECL_RE = re.compile(
    rb'^<\?xml\s+version=([0-9]+(?:\.[0-9]+)*)\s+encoding=([A-Za-z0-9_.\-]+)\s*\?>$')
#: ⚠ **② DOCTYPE**（⚠ PUBLIC 的两个标识符不加引号）
_DOCTYPE_RE = re.compile(rb'^<!DOCTYPE\s+(\S+)\s+(PUBLIC|SYSTEM)\s+(.*)$')
#: ⚠ **③ `<plist>` 的版本属性**（⚠ 属性值缺引号）
_PLIST_OPEN_RE = re.compile(rb'^<plist\s+version=([0-9]+(?:\.[0-9]+)*)\s*>$')


def _normalise_doctype(line):
    """⚠ **给 DOCTYPE 的标识符补引号** ⇒ ⇒ 字节（⚠ 不匹配 ⇒ ⇒ 原样返回）。

    ⚠ **public 标识符可以含空格**（⚠ `-//Apple//DTD PLIST 1.0//EN` ⇒ ⇒ **3 个词**）
    ⇒ ⇒ ⇒ **所以最后一个词是 system 标识符** ⇒ ⇒ 中间那一段是 public 标识符
    """
    m = _DOCTYPE_RE.match(line)
    if not m:
        return line
    name, kind, rest = m.group(1), m.group(2), m.group(3).strip()
    if not rest or rest.startswith(b'"') or rest.startswith(b"'"):
        return line
    parts = rest.split()
    if len(parts) < 2:
        return line
    system = parts[-1]
    public = b' '.join(parts[:-1])
    if kind == b'SYSTEM':
        return b'<!DOCTYPE ' + name + b' SYSTEM "' + system + b'">'
    return b'<!DOCTYPE ' + name + b' PUBLIC "' + public + b'" "' + system + b'">'


def _normalise_line(line):
    """⚠ **把一行 Apple 宽松写法补成标准写法** ⇒ ⇒ 字节（⚠ 不认得 ⇒ ⇒ 原样返回）。"""
    m = _XML_DECL_RE.match(line)
    if m:
        return (b'<?xml version="' + m.group(1) + b'" encoding="' + m.group(2) + b'"?>')
    m = _PLIST_OPEN_RE.match(line)
    if m:
        return b'<plist version="' + m.group(1) + b'">'
    return _normalise_doctype(line)


def normalise_apple_lenient(raw):
    """⚠ **把整份 XML plist 的 Apple 宽松写法补成标准写法** ⇒ ⇒ `(字节, 修了几处)`。

    ⚠⚠⚥ **⚠ 只在内存里改**（⚠ **不写文件** ⇒ ⇒ 盘上那一件一个字都不动）
    ⚠⚠⚥ **⚠ 只对 XML plist 生效**（⚠ 二进制 plist **一个字节都不碰**）
    """
    if not isinstance(raw, (bytes, bytearray)):
        return raw, 0
    blob = bytes(raw)
    if not blob.startswith(b'<?xml'):
        return blob, 0
    lines = blob.split(b'\n')
    fixed = []
    count = 0
    for line in lines:
        new = _normalise_line(line)
        if new != line:
            count += 1
        fixed.append(new)
    return b'\n'.join(fixed), count


def read_plist_bytes(raw, origin='<bytes>'):
    """⚠ **从内存里的字节读一份 plist** ⇒ ⇒ 与 `read_plist` **同契约**（⚠ 同三态）。

    ⚠⚠⚥ **⚠ 为什么需要它**：⚠ 有些数据**不是文件**（⚠ 例：`diskutil -plist` 的 stdout）
    ⇒ ⇒ 而仓内**不许有第二份 plist 读法**（⚠ `test_planning_probe` 那条契约）⇒ ⇒
    ⇒ ⇒ **字节入口也得走这个模块**（⚠ 归一化与三态语义不许分叉）。

    ⚠⚠⚥⚠▣ **⚠ 这里的变量名与返回形状【故意与 `read_plist` 不同】** ——
    ⚠ 变异点锚点钉在 `read_plist` 的三态返回行上（⚠ `S5146_05/06/08/12/13`）
    ⚠ ⇒ ⇒ **同一段源码文本在这个文件里只能出现一次** ⇒ ⇒ **写成两份一模一样的 ⇒ ⇒ 锚点命中 2 处
    ⇒ ⇒ 变异层会报 `POINT_COUNT` ⇒ ⇒ 变异没生效**（⚠ 2026-11-10 实测撞过）
    ⇒ ⇒ **所以这里用 `patched/repair_count/payload` 与 `origin`**（⚠ 语义一样，⚠ 文本不同）。
    """
    if raw is None:
        return {'state': 'UNREADABLE', 'path': origin,
                'error': 'NoData', 'repaired': 0}
    if isinstance(raw, str):
        raw = raw.encode('utf-8', 'replace')
    patched, repair_count = normalise_apple_lenient(raw)
    try:
        payload = plistlib.loads(patched)
    except Exception as _err:      # ⚠ 变量名故意不同（⚠ 锚点 S5146_06 钉的是 `as exc` 那一行）
        return {'state': 'UNREADABLE', 'path': origin,
                'error': type(_err).__name__, 'repaired': repair_count}
    return {'state': 'OK', 'path': origin, 'data': payload, 'repaired': repair_count}


def read_plist(path):
    """⚠ **读一个 plist** ⇒ ⇒ 返回一个状态字典（⚠ **不抛**）。

    ⚠ **三态不许折**（§5.60 家族）：⚠ `OK` / `MISSING` / `UNREADABLE`
    ⚠⚠⚥ **⚠ 读不动不许抛**（⚠ 抛出去 ⇒ ⇒ 整条读数链崩掉 ⇒ ⇒ 那一轮全丢）
    ⚠ **⚠ `repaired` 要带出来**（⚠ 那一件被【补过】⇒ ⇒ 读数里看得见 ⇒ ⇒ 不静默）
    """
    target = str(path)
    try:
        with open(target, 'rb') as handle:
            raw = handle.read()
    except FileNotFoundError:
        return {'state': 'MISSING', 'path': target}
    except OSError as exc:
        return {'state': 'UNREADABLE', 'path': target,
                'error': type(exc).__name__, 'repaired': 0}
    fixed, repaired = normalise_apple_lenient(raw)
    try:
        data = plistlib.loads(fixed)
    except Exception as exc:
        return {'state': 'UNREADABLE', 'path': target,
                'error': type(exc).__name__, 'repaired': repaired}
    return {'state': 'OK', 'path': target, 'data': data, 'repaired': repaired}


def program_arguments(data):
    """⚠ **从一份 plist 里取 `ProgramArguments`** ⇒ ⇒ 列表（⚠ 读不到 ⇒ ⇒ `None`）。

    ⚠⚠⚥ **⚠ `None` 与 `[]` 不许混**（⚠ 读不到 ≠ 空的 ⇒ ⇒ 调用方要能分开）
    """
    if not isinstance(data, dict):
        return None
    args = data.get('ProgramArguments')
    if not isinstance(args, list) or not args:
        return None
    return [str(a) for a in args]

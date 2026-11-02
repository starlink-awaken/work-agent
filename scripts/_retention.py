#!/usr/bin/env python3
"""**状态目录留存的唯一真源**（§5.171）。

⚠⚠⚥⚠▣ **为什么要有这个文件** ——
  ⚠ **留存策略不是「某个脚本的私有细节」** —— ⚠ 它是一条**会被两个家族同时用到**的规矩
  （⚠ 读数包那一族 `readings-*.json` · ⚠ 观测产物那一族 `faces-*.json`）
  ⇒ ⇒ **⇒ 两份实现 ⇒ ⇒ 两条规矩 ⇒ ⇒ 将来只会剩一条**（⚠ §5.85「一份事实分成两路」的病）
  ⇒ ⇒ **⇒ 所以它是共享实现**（⚠ 与 `_bounded_read.py` / `_provenance.py` / `_ro_sqlite.py` 同族）

⚠⚠⚥ **六条硬边界**（⚠ §5.169 立 · ⚠ §5.171 提为共享）——
  ① ⚠ **只剪 `pattern` 指定的那一族**（⚠ 绝不碰 `latest.json` ⇒ ⇒ 也绝不碰别的任何东西）
  ② ⚠ **给新来的那份留一个位置** ⇒ ⇒ ⇒ **总数不超过 `keep`**
  ③ ⚠ **剪的是【最旧】的**（⚠ 按文件名排 ⇒ ⇒ **时刻戳是字典序可排的**）
  ④ ⚠ **剪了哪几个必须写出来**（⚠ 不许静默删）
  ⑤ ⚠ **剪不掉不算失败**（⚠ 剪是清理 ⇒ ⇒ 清理失败不该毁掉这一轮读数）
  ⑥ ⚠ **目录不存在 ⇒ ⇒ 剪 0 个**（⚠ 不许凭空造目录）

⚠ **只读 + 一次写**（⚠ 写的那一下就是「删掉过期的那些」）⇒ ⇒ **不许改任何别的东西**
"""
from __future__ import annotations

import os
from pathlib import Path


def prune_family(out_dir, pattern, keep, incoming_name=None):
    """⚠ **剪掉某一族过期的产物** ⇒ ⇒ **封顶**。

    ⚠⚠⚥ **六条硬边界**（⚠ 见模块 docstring）——
    ⚠ ① ⚠ **只剪 `pattern` 那一族**（⚠ 绝不碰 `latest.json` ⇒ ⇒ 也绝不碰别的任何东西）
    ⚠ ② ⚠ **给新来的那份留一个位置** ⇒ ⇒ ⇒ **总数不超过 `keep`**
    ⚠ ③ ⚠ **剪的是【最旧】的**（⚠ 按文件名排 ⇒ ⇒ **时刻戳是字典序可排的**）
    ⚠ ④ ⚠ **剪了哪几个必须写出来**（⚠ 不许静默删）
    ⚠ ⑤ ⚠ **剪不掉不算失败**（⚠ 剪是清理 ⇒ ⇒ 清理失败不该毁掉这一轮读数）
    ⚠ ⑥ ⚠ **目录不存在 ⇒ ⇒ 剪 0 个**（⚠ 不许凭空造目录）

    ⚠ 返回 `{'pruned': [文件名, …], 'kept': 剩余数}`。
    """
    base = Path(os.path.expanduser(out_dir))
    if not base.is_dir():
        return {'pruned': [], 'kept': 0}
    files = sorted(p for p in base.glob(pattern) if p.is_file())
    reserve = 0 if (incoming_name and incoming_name in [p.name for p in files]) else 1
    limit = max(1, keep - reserve)
    doomed = files[:max(0, len(files) - limit)]
    pruned = []
    for path in doomed:
        try:
            path.unlink()
            pruned.append(path.name)
        except OSError:
            continue
    remaining = len(files) - len(pruned) + (1 if reserve else 0)
    return {'pruned': pruned, 'kept': remaining}


def retention_receipt(pruned, keep):
    """⚠⚠⚥⚠▣ **留存回执**（⚠ §5.169）—— ⚠ **剪了什么、还剩多少 ⇒ ⇒ 必须写出来**。

    ⚠ **不许静默删**（⚠ 剪掉的那几个文件名要进包）
    ⇒ ⇒ ⚠ 这就是「留存策略」的那份**可复核的回执**
    """
    return {'keep': keep,
            'pruned': list(pruned['pruned']),
            'pruned_count': len(pruned['pruned']),
            'remaining': pruned['kept']}

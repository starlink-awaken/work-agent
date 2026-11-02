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

⚠⚠⚥⚠▣ **§5.172：留存策略要能剪【目录】** ——
  ⚠ **实测**：⚠ §5.172 那份采集产物**必须按次分目录**（⚠ `faces-<stamp>/`）
  ⇒ ⇒ **理由**：⚠ 「今天没采到某个探针」⇒ ⇒ **必须是【今天那份里就没有它】**
  ⇒ ⇒ **⇒ 若所有次都平铺在同一个目录 ⇒ ⇒ 昨天那个文件会被当成今天的** ⇒ ⇒ **假绿**
  ⇒ ⇒ **⇒ 所以「每次一份、各自一份目录」不是洁癖 ⇒ ⇒ 是防【陈旧文件冒充今天】**
  ⚠ **⇒ 而剪枝也得能剪目录** ⇒ ⇒ **⇒ 剪枝规矩只有一份 ⇒ ⇒ 文件与目录共用同一套实现**
  ⚠ **⇒ 而「哪几条规矩」不许写两遍**（⚠ §5.85「一份事实分成两路」的病）⇒ ⇒ **共用一个内核**

⚠ **只读 + 一次写**（⚠ 写的那一下就是「删掉过期的那些」）⇒ ⇒ **不许改任何别的东西**
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def _prune(out_dir, pattern, keep, incoming_name, is_target, remove):
    """⚠⚠⚥⚠▣ **剪枝的【唯一内核】**（⚠ 文件与目录共用这一套 ⇒ ⇒ **规矩只有一份**）。

    ⚠⚠⚥ **六条硬边界**（⚠ 见模块 docstring）——
    ⚠ ① ⚠ **只剪 `pattern` 那一族**（⚠ 绝不碰 `latest.json` ⇒ ⇒ 也绝不碰别的任何东西）
    ⚠ ② ⚠ **给新来的那份留一个位置** ⇒ ⇒ ⇒ **总数不超过 `keep`**
    ⚠ ③ ⚠ **剪的是【最旧】的**（⚠ 按文件名排 ⇒ ⇒ **时刻戳是字典序可排的**）
    ⚠ ④ ⚠ **剪了哪几个必须写出来**（⚠ 不许静默删）
    ⚠ ⑤ ⚠ **剪不掉不算失败**（⚠ 剪是清理 ⇒ ⇒ 清理失败不该毁掉这一轮读数）
    ⚠ ⑥ ⚠ **目录不存在 ⇒ ⇒ 剪 0 个**（⚠ 不许凭空造目录）

    ⚠ 返回 `{'pruned': [名字, …], 'kept': 剩余数}`。
    """
    base = Path(os.path.expanduser(out_dir))
    if not base.is_dir():
        return {'pruned': [], 'kept': 0}
    entries = sorted(p for p in base.glob(pattern) if is_target(p))
    reserve = 0 if (incoming_name and incoming_name in [p.name for p in entries]) else 1
    limit = max(1, keep - reserve)
    doomed = entries[:max(0, len(entries) - limit)]
    pruned = []
    for path in doomed:
        try:
            remove(path)
            pruned.append(path.name)
        except OSError:
            continue
    remaining = len(entries) - len(pruned) + (1 if reserve else 0)
    return {'pruned': pruned, 'kept': remaining}


def prune_family(out_dir, pattern, keep, incoming_name=None):
    """⚠ **剪掉某一族过期的【文件】** ⇒ ⇒ **封顶**。

    ⚠ **薄薄一层**（⚠ 内核在 `_prune` 那儿 ⇒ ⇒ **规矩只有一份**）。
    """
    return _prune(out_dir, pattern, keep, incoming_name,
                  lambda p: p.is_file(), lambda p: p.unlink())


def prune_family_dirs(out_dir, pattern, keep, incoming_name=None):
    """⚠⚠⚥⚠▣ **§5.172：剪掉某一族过期的【目录】** ⇒ ⇒ **封顶**。

    ⚠ **为什么需要它**（⚠ 见模块 docstring）——
    ⚠ 采集产物**按次分目录**（⚠ `faces-<stamp>/`）⇒ ⇒ **每次一份**
    ⇒ ⇒ **⇒ 那一族要剪的就是目录** ⇒ ⇒ **⇒ 而规矩不许写两遍** ⇒ ⇒ **⇒ 共用 `_prune`**

    ⚠ **剪目录是【不可逆】的**（⚠ 里面那一族读数一起没了）⇒ ⇒ **所以 `keep` 要给够**
    """
    return _prune(out_dir, pattern, keep, incoming_name,
                  lambda p: p.is_dir(),
                  lambda p: shutil.rmtree(str(p)))


def retention_receipt(pruned, keep):
    """⚠⚠⚥⚠▣ **留存回执**（⚠ §5.169）—— ⚠ **剪了什么、还剩多少 ⇒ ⇒ 必须写出来**。

    ⚠ **不许静默删**（⚠ 剪掉的那几个文件名要进包）
    ⇒ ⇒ ⚠ 这就是「留存策略」的那份**可复核的回执**
    """
    return {'keep': keep,
            'pruned': list(pruned['pruned']),
            'pruned_count': len(pruned['pruned']),
            'remaining': pruned['kept']}

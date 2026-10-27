#!/usr/bin/env python3
"""**WAL 感知的只读 SQLite 连接** —— 唯一实现（§5.120）。

⚠⚠⚥⚠▣ **为什么它必须是共享模块，而不是两份** ——

⚠ **一份已经在 `card_records_probe.py` 里**（§5.46 立的规矩）
⚠ **一份要出现在 §5.120 的温度口径审计里**（⚠ 那份审计要读 `ops.db`）
⇒ ⇒ **两处各写一份 = 「第二实现」**
⇒ ⇒ ⚠ **推广规则第三百零七版的推论**：⚠ **同一个东西有多份实现时，
  判据必须每个都钉住；更好的做法是【只留一份】**
⇒ ⇒ ⚠ **规矩是「唯一实现不许复制」** ⇒ ⇒ ✅ **抽出来，两边都引它**

⚠⚠⚥ **核心规矩（§5.46 · 别改）** ——

⚠ **`immutable=1` 看不见 `-wal` 里尚未 checkpoint 的行** ⇒ 读到的是**过期镜像**
⇒ ⇒ **那是假读数**
⇒ ⇒ ⚠ **它是「读不到 ≠ 0 ≠ 空 ≠ 不在」的近亲**：
  ⚠ **「读到了一个旧副本」也不等于「读到了真的」**
⇒ ⇒ **所以：先试 WAL 感知的 `mode=ro`**；
⇒ ⇒ **只有当 `-wal` 确实为空/不存在时**才允许退回 `immutable=1`
⇒ ⇒ **宁可报错，也不要给出假读数**
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

__all__ = ['open_ro_wal_aware']


def open_ro_wal_aware(db_path):
    """**WAL 感知**的只读连接（§5.46）。

    ⚠ **顺序不可颠倒**：
      ① 先试 `mode=ro`（**能看见 `-wal` 里未 checkpoint 的行**）；
      ② 只有 `-wal` **确实为空/不存在**时才退回 `mode=ro&immutable=1`；
      ③ `-wal` 非空而 `mode=ro` 失败 ⇒ **抛出去**（⚠ 不许给过期镜像）。

    ⚠ **只读**：全程不写任何东西 ⇒ 不建 `-wal`、不建 `-shm`。
    """
    con = sqlite3.connect('file:%s?mode=ro' % db_path, uri=True)
    try:
        con.execute('SELECT 1').fetchone()
    except sqlite3.Error:
        con.close()
        wal = Path(str(db_path) + '-wal')
        if wal.exists() and wal.stat().st_size:
            raise
        return sqlite3.connect('file:%s?mode=ro&immutable=1' % db_path, uri=True)
    return con

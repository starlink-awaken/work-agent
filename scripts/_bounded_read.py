#!/usr/bin/env python3
"""**有界外部读** —— 挂住 ⇒ 报「不可判」，**不是永不返回**（§5.113）。

⚠⚠⚥⚠⚥⚠⚥ **为什么必须有界**（2026-10-27 在 MBP 上的实测）：

  ⚠ **`stat()` 秒回**（3973 字节），⚠ **`open()` 永不返回**
  ⇒ ⇒ ⚠ **挂点就在 `open()`** —— ⚠ **不是「读不到」，是「挂住」**
  ⇒ ⇒ ⚠⚠⚥ **挂住比读不到更糟**：
     ⚠ **「读不到」还能报「不可判」**（⚠ **那一轮还有别的数**）
     ⚠ **「挂住」⇒ 探针永不返回 ⇒ 巡检器只能靠超时杀它 ⇒ ⇒ 那一轮的读数【全丢】**
     ⚠ **而且它会一路挂到「本轮所有探针的读数都出不来」**

⚠⚠⚥⚠⚥⚠⚥ **为什么不能用信号闹钟**（⚠ **这是本模块存在的理由**）：

  ⚠ **Python 的信号处理器只在解释器【拿回控制权】时才跑**
  ⇒ ⇒ ⚠ **卡在 C 调用里（`open()` / `sqlite3_step()` / `readdir()`）就永远跑不到**
  ⇒ ⇒ ⚠ **`signal.setitimer` 在真挂死上【打不断】** ⇒ ⇒ ⚠ **那是假的安全感**
  ⇒ ⇒ ✅ **⇒ 唯一的硬边界是【进程边界】** ⇒ ⇒ **子进程 ＋ 超时 ＋ 杀**

⚠⚠⚥ **超时之后为什么【不回收】子进程**（⚠ **最容易写错的一处**）：

  ⚠ **子进程可能卡在【不可中断】的 I/O 里**（⚠ **失效的外置卷 / FUSE / NFS**）
  ⇒ ⇒ ⚠ **`kill()` 发得出去，但它【不会立刻死】**
  ⇒ ⇒ ⚠ **如果这里再 `wait()` / `communicate()` ⇒ 就是【再挂一次】**
  ⇒ ⇒ ⚠⚠⚥ **⇒ 那是比「不设界」更坏的安全感**（⚠ **它看起来有界，其实没有**）
  ⇒ ⇒ ✅ **⇒ 超时就是超时：放弃回收，立刻返回 `TIMEOUT`**
  ⇒ ⇒ ⚠ **（那个子进程会被 init 收养 ⇒ 不会留下僵尸）**

⚠ **三态不许混**（§5.60 家族）：**「读不到」≠「挂住」≠「没有内容」**
⇒ ⇒ **本模块把这两者【分开报】**：`STATUS_MISSING` / `STATUS_TIMEOUT` / `STATUS_FAILED`
⇒ ⇒ **调用方不许把它们都折成 `None`**（⚠ **折成 `None` 就是把「不可判」说成「没有」**）。

⚠ **只读**：本模块只读文件、只跑子进程 ⇒ ⇒ **不写任何东西、不改任何配置**。

⚠⚠⚥⚠⚥ **⚠ 秘密不许走命令行**：⚠ **子进程的 argv 在 `ps` 里是公开的**
⇒ ⇒ ✅ **所以只有【路径】与【无敏感的参数】可以走 argv**
⇒ ⇒ ⚠ **env / 令牌 / 配置全文一律不许进 argv**（⚠ **要传就走子进程的 environ**）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

__all__ = [
    'DEFAULT_TIMEOUT', 'STATUS_OK', 'STATUS_MISSING', 'STATUS_TIMEOUT',
    'STATUS_FAILED', 'PATH_FILE', 'PATH_DIR', 'PATH_OTHER',
    'run_bounded', 'read_text_bounded', 'call_bounded', 'path_kind_bounded',
]

# ⚠ **默认超时（秒）** —— ⚠ **不是「够大」，是「够小」**：
#   ⚠ **有界的意义是【尽快承认读不到】** ⇒ ⇒ ⚠ **宁可慢一点也不许卡死**
#   ⚠ **⚠ 这个数是可注入的**（`--read-timeout`）⇒ ⇒ **不同机器可以各自调**
DEFAULT_TIMEOUT = 15

STATUS_OK = 'OK'
STATUS_MISSING = 'MISSING'
STATUS_TIMEOUT = 'TIMEOUT'
STATUS_FAILED = 'FAILED'

PATH_FILE = 'FILE'
PATH_DIR = 'DIR'
PATH_OTHER = 'OTHER'


def _python_exe():
    """跑子进程用的解释器 ⇒ **跟着本解释器走**（⚠ 不用裸 `python3`）。"""
    return sys.executable or 'python3'


def run_bounded(argv, timeout=DEFAULT_TIMEOUT, cwd=None, env=None, input=None):
    """在**子进程**里跑 ``argv``；超时 ⇒ **杀掉它，父进程立刻返回**。

    :param input: ⚠ **要喂给子进程 stdin 的文本**（⚠ **远端脚本走的就是这条路**
      —— ⚠ 脚本里有 ``[...]`` ⇒ ⚠ **不能走 argv**（⚠ 远端 zsh 会当 glob 展开））。
      ⚠ **秘密不许走这条路**（⚠ stdin 不在 `ps` 里 ⇒ ⚠ 比 argv 安全 ✓）。
    :returns: ``{'status', 'stdout', 'stderr', 'returncode'}`` ——
      · ``status`` ∈ ``OK`` / ``FAILED`` / ``TIMEOUT``
      · ``returncode`` —— ⚠ **子进程的退出码**（⚠ **`TIMEOUT` 时是 `None`**
        ⇒ ⇒ **调用方不许把它当成 0** ⇒ ⚠ **0 会被读成「跑成功了」**）
    """
    if not timeout or timeout <= 0:
        timeout = DEFAULT_TIMEOUT
    try:
        proc = subprocess.Popen(argv, cwd=cwd, env=env,
                                stdin=subprocess.PIPE if input is not None else None,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except (OSError, ValueError):
        return {'status': STATUS_FAILED, 'stdout': '', 'stderr': '',
                'returncode': None}
    try:
        out, err = proc.communicate(
            input=(input.encode('utf-8') if isinstance(input, str) else input)
            if input is not None else None,
            timeout=timeout)
    except subprocess.TimeoutExpired:
        # ⚠⚠⚥ **杀完就走，绝不 `wait()` / `communicate()`** ——
        #   ⚠ **子进程可能卡在不可中断的 I/O 里 ⇒ 等它就是再挂一次**
        try:
            proc.kill()
        except OSError:
            pass
        # ⚠⚠⚥ **⚠ 但可以「给一小段回收时间」** ——
        #   ⚠ **正常情况（`SIGKILL` 打得动）它马上就死** ⇒ ⇒ **回收掉 ⇒ 不留僵尸**
        #   ⚠ **⚠ 收不回来就放弃**（⚠ **它会被 init 收养**）⇒ ⇒ **父进程照样立刻返回**
        #   ⚠⚠⚥ **⚠ 这正是 `subprocess.run(timeout=)` 做不到的那一处** ——
        #   ⚠ **它在 POSIX 上超时后调 `process.wait()`（无限等）**
        #   ⚠ **⇒ 探针卡在不可中断 I/O 里时，它跟着一起挂死**
        #   ⚠ **⇒ 实测（2026-10-27 · MBP）：巡检器挂了 17 分钟没返回**
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
        for pipe in (proc.stdout, proc.stderr):
            try:
                if pipe is not None:
                    pipe.close()
            except OSError:
                pass
        return {'status': STATUS_TIMEOUT, 'stdout': '', 'stderr': '',
                'returncode': None}
    except (OSError, ValueError):
        return {'status': STATUS_FAILED, 'stdout': '', 'stderr': '',
                'returncode': None}
    text_out = (out or b'').decode('utf-8', 'replace')
    text_err = (err or b'').decode('utf-8', 'replace')
    if proc.returncode != 0:
        return {'status': STATUS_FAILED, 'stdout': text_out, 'stderr': text_err,
                'returncode': proc.returncode}
    return {'status': STATUS_OK, 'stdout': text_out, 'stderr': text_err,
            'returncode': proc.returncode}


# ⚠⚠⚥ **子进程里的读文件**（⚠ **只读**；⚠ **只认 argv[1] 是路径**）
_CHILD_READ = (
    "import json, sys\n"
    "path = sys.argv[1]\n"
    "limit = int(sys.argv[2])\n"
    "try:\n"
    "    handle = open(path, 'r', encoding='utf-8', errors='replace')\n"
    "except FileNotFoundError:\n"
    "    print(json.dumps({'status': 'MISSING'}))\n"
    "    raise SystemExit(0)\n"
    "except OSError as exc:\n"
    "    print(json.dumps({'status': 'FAILED',"
    " 'error': type(exc).__name__}))\n"
    "    raise SystemExit(0)\n"
    "try:\n"
    "    data = handle.read() if limit < 0 else handle.read(limit)\n"
    "finally:\n"
    "    handle.close()\n"
    "print(json.dumps({'status': 'OK', 'text': data}))\n"
)


def read_text_bounded(path, timeout=DEFAULT_TIMEOUT, limit=None):
    """有界地只读一个文本文件 ⇒ **(status, text)**。

    ⚠ **text 在任何非 `OK` 的状态下都是 `None`** ——
    ⚠ **「读不到」与「挂住」不许互相顶替**（§5.60）⇒ ⇒ **status 必须带出来**。
    """
    argv = [_python_exe(), '-c', _CHILD_READ, str(path),
            str(-1 if limit is None else int(limit))]
    res = run_bounded(argv, timeout=timeout)
    if res['status'] != STATUS_OK:
        return res['status'], None
    try:
        envelope = json.loads(res['stdout'])
    except (ValueError, TypeError):
        return STATUS_FAILED, None
    if not isinstance(envelope, dict):
        return STATUS_FAILED, None
    inner = envelope.get('status')
    if inner == STATUS_OK:
        return STATUS_OK, envelope.get('text')
    if inner == STATUS_MISSING:
        return STATUS_MISSING, None
    return STATUS_FAILED, None


# ⚠⚠⚥ **子进程里「加载模块 → 调一个函数」**（⚠ **用来把可能挂住的
#   sqlite / 目录遍历关进子进程**；⚠ **argv 里只有路径，没有秘密**）
_CHILD_CALL = (
    "import importlib.util, json, sys\n"
    "module_path, func_name, args_json = sys.argv[1], sys.argv[2], sys.argv[3]\n"
    "try:\n"
    "    spec = importlib.util.spec_from_file_location('bounded_target', module_path)\n"
    "    module = importlib.util.module_from_spec(spec)\n"
    "    sys.modules[spec.name] = module\n"
    "    spec.loader.exec_module(module)\n"
    "    payload = getattr(module, func_name)(*json.loads(args_json))\n"
    "except FileNotFoundError:\n"
    "    print(json.dumps({'status': 'MISSING'}))\n"
    "    raise SystemExit(0)\n"
    "except Exception as exc:\n"
    "    print(json.dumps({'status': 'FAILED', 'error': type(exc).__name__,"
    " 'detail': str(exc)[:400]}))\n"
    "    raise SystemExit(0)\n"
    "print(json.dumps({'status': 'OK', 'payload': payload}))\n"
)


def call_bounded(module_path, func_name, args=(), timeout=DEFAULT_TIMEOUT):
    """在**子进程**里加载某模块并调一个函数 ⇒ **(status, payload)**。

    ⚠ **被调的函数必须【只吃 JSON 可序列化的参数】、返回 JSON 可序列化的结果**
    ⇒ ⇒ ⚠ **绝不许把令牌 / env 传进去**（⚠ **argv 是公开的**）。

    ⚠⚠⚥ **⚠ 子进程里的模块是在【它自己的进程】里重新导入的**
    ⇒ ⇒ ⚠ **被调函数必须【不许】再回头调有界包装**（⚠ **会无限套娃**）
    ⇒ ⇒ ✅ **⇒ 实现与包装必须分成两个函数**（⚠ **`*_unsafe` 那个是实现**）。
    """
    argv = [_python_exe(), '-c', _CHILD_CALL, str(module_path), str(func_name),
            json.dumps(list(args))]
    res = run_bounded(argv, timeout=timeout)
    if res['status'] != STATUS_OK:
        return res['status'], None
    try:
        envelope = json.loads(res['stdout'])
    except (ValueError, TypeError):
        return STATUS_FAILED, None
    if not isinstance(envelope, dict):
        return STATUS_FAILED, None
    inner = envelope.get('status')
    if inner == STATUS_OK:
        return STATUS_OK, envelope.get('payload')
    if inner == STATUS_MISSING:
        return STATUS_MISSING, None
    return STATUS_FAILED, None


# ⚠⚠⚥ **子进程里判「文件还是目录」**（⚠ **`stat()` 也可能挂**）
_CHILD_PATH_KIND = (
    "import json, os, sys\n"
    "path = sys.argv[1]\n"
    "try:\n"
    "    kind = 'FILE' if os.path.isfile(path) else"
    " ('DIR' if os.path.isdir(path) else 'OTHER')\n"
    "    print(json.dumps({'status': 'OK', 'kind': kind}))\n"
    "except OSError as exc:\n"
    "    print(json.dumps({'status': 'FAILED', 'error': type(exc).__name__}))\n"
)


def path_kind_bounded(path, timeout=DEFAULT_TIMEOUT):
    """有界地判「这是文件 / 目录 / 别的」⇒ **(status, kind)**。

    ⚠ **kind 在非 `OK` 的状态下是 `None`** ⇒ ⇒ **不许折成 `False`**
    （⚠ **折成 `False` 就是把「读不到」说成「不在」**）。
    """
    argv = [_python_exe(), '-c', _CHILD_PATH_KIND, str(path)]
    res = run_bounded(argv, timeout=timeout)
    if res['status'] != STATUS_OK:
        return res['status'], None
    try:
        envelope = json.loads(res['stdout'])
    except (ValueError, TypeError):
        return STATUS_FAILED, None
    if not isinstance(envelope, dict):
        return STATUS_FAILED, None
    if envelope.get('status') == STATUS_OK:
        return STATUS_OK, envelope.get('kind')
    return STATUS_FAILED, None


# ⚠⚠⚥ **一个自检入口**（⚠ **人在真机上也能直接跑它** ⇒ ⇒ **它自己也得有界**）
def _self_check():
    """⚠ **不依赖任何外部路径** ⇒ ⇒ **CI 上恒定可跑**。"""
    results = []
    status, text = read_text_bounded(__file__, timeout=10, limit=32)
    results.append(('read_text_bounded', status, len(text or '')))
    status, kind = path_kind_bounded(__file__, timeout=10)
    results.append(('path_kind_bounded', status, kind))
    status, payload = call_bounded(os.path.abspath(__file__),
                                   'json_probe_payload', (), timeout=10)
    results.append(('call_bounded', status, payload))
    for name, status, value in results:
        print('%-22s %-10s %s' % (name, status, value))
    return 0 if all(r[1] == STATUS_OK for r in results) else 1


def json_probe_payload():
    """⚠ **给 `call_bounded` 的自检靶子**（⚠ **只回一个常数**）。"""
    return {'ok': True, 'note': 'bounded-read self check'}


if __name__ == '__main__':
    sys.exit(_self_check())

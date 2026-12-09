"""探针读数的**出处**（provenance）：**测量时刻** ＋ **机器身份**。

⚠⚠⚠ **§5.62 为什么要有这个文件**（两个**实测**出来的病）：

① **「`measured_from`」这个键名被拿来装主机名**（实测 **4 处**）——
   `channel_probe` / `planning_probe` 用 `os.uname().nodename` ·
   `memory_layer_probe` 用 `socket.gethostname()` ·
   `model_gateway_probe` 用 `route_host`
   ⇒ **四个都是主机名，一个都不是测量时刻**
   ⇒ 而 `plan_coverage_probe` 的 `MEASURED_FROM_RE` 把**同一个键名**当**日期**用
   ⇒ ⇒ **同名不同义** ⇒ 谁按「`measured_from` 是时间戳」消费，谁就拿到一个主机名。

② **§5.61 修好的那个「机器身份」其实不是机器身份** ——
   `system + release + machine` 拼出来的 `Darwin-27.0.0-arm64`
   在 **mini 与 MBP 上逐字相同**（实测）
   ⇒ 拿它跨机配对 ⇒ **两台不同的机器被认成一台**
   ⇒ 真正的机器区分位是 **`uname().node`**（= hostname：
   **跨解释器逐字稳定** · **跨机器唯一** · 实测 mini=`Mac-mini` / MBP=`mbp`）。

⇒ ⇒ 所以本模块把三件事**分开命名**，不许再混：

| 键 | 含义 | 跨解释器 | 跨机器 |
|---|---|---|---|
| `measured_from` | **测量时刻**（ISO 8601 UTC） | 会变（正常） | 会变（正常） |
| `machine_id` | **机器身份** ＝ `node` ＋ OS 三字段 | **逐字稳定** | **唯一** |
| `machine_node` | **机器区分位**（hostname） | **逐字稳定** | **唯一** |
| `os_system` / `os_release` / `os_machine` | OS 特征 | 逐字稳定 | **两机可能相同** |
| `python_version_raw` | 产这份读数的解释器版本 | **会变** | — |

⚠ **`python_version_raw` 带 `_raw` 后缀是刻意的** ——
它**必然**随解释器变 ⇒ **只许审计，不许当身份**（`test_portability_contract` 的纪律）。

⚠⚠⚥⚠▣ **§5.173：读数里「哪些字段天生会变」的知识也归这里** ——
⚠ **唯一真源** ⇒ ⇒ **谁要比读数 ⇒ ⇒ 从这儿引**（⚠ 不许自己抄一份）
⇒ ⇒ **抄了就会分叉** ⇒ ⇒ **而分叉的后果是【那个数≈恒真】**
⚠ ⇒ ⇒ ⚠ **真机实测（§5.173）**：⚠ 回执手抄了一份易变表 ⇒ ⇒ **漏了 `python_version_raw`**
⇒ ⇒ **⇒ 解释器从 3.13.18 换到 3.15.2 那天 ⇒ ⇒ 回执报「语义变了 33/35」**
⇒ ⇒ **⇒ 那个数≈恒真 ⇒ ⇒ 而真源里白纸黑字写着它「必然随解释器变」**
"""
from __future__ import annotations

import datetime as _dt
import os
import platform
import sys
from pathlib import Path

__all__ = ['machine_node', 'machine_id', 'os_identity', 'measured_from',
           'provenance', 'VOLATILE_FIELDS', 'ENVIRONMENT_FIELDS',
           'code_identity', 'CODE_STATE_CLEAN', 'CODE_STATE_DIRTY',
           'CODE_STATE_UNKNOWN', 'UNKNOWN_CODE_IDENTITY']

#: ⚠⚠⚥⚠▣ **易变面**（§5.173）—— ⇒ ⇒ **读数里「每次跑必变」的字段**（⚠ 钟走了）
#:
#: ⚠ **唯一真源** ⇒ ⇒ **谁要比读数 ⇒ ⇒ 从这儿引**（⚠ 不许自己抄一份）
#: ⇒ ⇒ **⚠ 键名是【叶子路径】的精确匹配**（⚠ `a.b` / `list[]`）
#: ⇒ ⇒ **⚠ 排除必须是登记，不是默认**（⚠ 仓库规矩）
#: ⇒ ⇒ **⚠ 它不许收「换环境才变」的字段**（⚠ 那属于【出处面】⇒ ⇒ 两面不许折）
VOLATILE_FIELDS = (
    ('provenance.measured_from',
     '⚠ 读数的测量时刻 ⇒ ⇒ 每次跑必变 ⇒ ⇒ 剥掉它'),
    ('measured_from',
     '⚠ 这一条自己的测量时刻（顶层）⇒ ⇒ 每次跑必变'),
    ('measured_at',
     '⚠ 测量时刻 ⇒ ⇒ 每次跑必变'),
    ('now',
     '⚠ 这一条自己的「现在」⇒ ⇒ 每次跑必变'),
    ('receipts[].age_seconds',
     '⚠ 回执的年龄 ⇒ ⇒ 每次跑必变'),
    ('snapshots[].age_days',
     '⚠ closeout 快照的年龄 ⇒ ⇒ 每次跑必变（closeout_retention_probe）'),
    ('receipts[].observed_at',
     '⚠ 观测时刻 ⇒ ⇒ 每次跑必变'),
    ('receipts[].values.observed_at',
     '⚠ 观测时刻 ⇒ ⇒ 每次跑必变'),
)

#: ⚠⚠⚥⚠▣ **出处面**（§5.173）—— ⇒ ⇒ **读数里「换环境才变」的字段**
#:
#: ⚠ **它不是「钟走了」** ⇒ ⇒ **不许折进易变面**（⚠ 那是一句假话）
#: ⇒ ⇒ **换环境 ≠ 每次都变** ⇒ ⇒ **剥它的时候必须把「环境变了」报出来**
#: ⇒ ⇒ **⚠ 这一面是 §5.173 抓到的那 23 条假变化的根**（⚠ 真机实测）
ENVIRONMENT_FIELDS = (
    ('provenance.python_version_raw',
     '⚠ 产这份读数的解释器版本 ⇒ ⇒ **换解释器才变** ⇒ ⇒ '
     '剥掉它（但要报「环境变了」）'),
    # ⚠⚠⚥⚠▣ **§5.177：顶层那条【已经不存在了】** ——
    #   ⇒ ⇒ ⚠ §5.173 真机实测抓到过「同一个东西、两种形状」
    #   ⇒ ⇒ ⚠（⚠ `rule_registry_scope_audit` 把出处平铺在顶层
    #   ⇒ ⇒ ⚠ ⇒ ⇒ 精确路径登记盖不住它 ⇒ ⇒ 那一条读数被算成「真变化」）
    #   ⇒ ⇒ ⚠ **⇒ ⇒ §5.177 把它拉齐成 `provenance` 块（#128②）⇒ ⇒ 这一条登记随之作废**
    #   ⇒ ⇒ ⚠ **⇒ ⇒ 形状回到【唯一一种】⇒ ⇒ 谁再平铺 ⇒ ⇒ 漏登记面当场抓到它**
)


def _uname():
    """返回 `(system, release, machine, node)` —— 四个都**跨解释器逐字稳定**。

    ⚠ **为什么不用 `platform.platform()`**（§5.61 实测）：
    同一台机器、同一份数据，3.9 给 `'macOS-27.0-arm64-arm-64bit'`、
    3.15 给 `'macOS-27.0-arm64-arm-64bit-Mach-O'` ⇒ **那是 CPython 的行为变更**。
    ⇒ `uname()` 的四个字段没有这个问题（实测 3.9 / 3.15 / 3.13 完全一致）。
    """
    getter = getattr(os, 'uname', None)
    if getter is not None:
        u = getter()
        return (u.sysname, u.release, u.machine, u.nodename)
    u = platform.uname()
    return (u.system, u.release, u.machine, u.node)


def machine_node() -> str:
    """**机器区分位**（hostname）—— 跨解释器稳定、跨机器唯一。"""
    node = _uname()[3]
    return node or 'unknown-host'


def os_identity() -> str:
    """**OS 身份**（`system-release-machine`）。

    ⚠⚠⚠ **它不是机器身份** —— 实测 mini 与 MBP 上**逐字相同**
    （两边都是 `Darwin-27.0.0-arm64`）⇒ **只许当 OS 特征，不许当配对键**。
    """
    system, release, machine, _ = _uname()
    return '%s-%s-%s' % (system, release, machine)


def machine_id() -> str:
    """**机器身份** ＝ `node` ＋ OS 三字段。

    ⚠⚠⚠ **为什么必须带 `node`**（§5.62 实测）：
    只用 OS 三字段 ⇒ `Darwin-27.0.0-arm64` 在 mini 与 MBP 上**逐字相同**
    ⇒ 跨机对账按它配对 ⇒ **两台不同的机器被认成一台** ⇒ 造出假差异。
    """
    system, release, machine, node = _uname()
    return '%s-%s-%s-%s' % (node or 'unknown-host', system, release, machine)


def parse_moment(value):
    """⚠ **ISO 8601 字符串 ⇒ 时刻对象**（⚠ 读数注入用）。

    ⚠⚠⚥⚠§ **⚠ 这一段是从 §5.140 的自踩里长出来的** ——
      ⇒ ⇒ ⚠ **`measured_from(now=…)` 收的是【时刻对象】，⚠ 不是【字符串】**
      ⇒ ⇒ ⚠ 而 CLI 的 `--now` 给的**就是字符串** ⇒ ⇒ **直传 ⇒ ⇒ 崩在 `astimezone`**
      ⇒ ⇒ ⚠ **⇒ ⇒ 所以解析放在【这一份真源】里**，⚠ 三份审计脚本共用
      （⚠ **「唯一实现不许复制」** ⇒ ⇒ **不许三个脚本各写一份**）

    ⚠⚠⚥ **Python 3.9 的 `fromisoformat` 不认 `Z`** ⇒ ⇒ **先换成 `+00:00`**
      （⚠ §5.52 那条纪律：⚠ **同一段解析在两台机上必须给出同一个答案**）
    ⚠ ⚠ **解析不了就返回 `None`**（⚠ 调用方自己决定是「用现在」还是「大声报错」）
    """
    if value is None or isinstance(value, _dt.datetime):
        return value
    text = str(value).strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        return _dt.datetime.fromisoformat(text)
    except ValueError:
        return None


def measured_from(now=None) -> str:
    """**测量时刻**（ISO 8601，UTC，秒级 ＋ `Z`）。

    ⚠⚠⚠ **它只许是时间戳**（§5.62 实测的病）：
    本仓一度有 4 处把**主机名**塞进这个键 ⇒ 而同一个键名在文档机检里是**日期**
    ⇒ **同名不同义** ⇒ 谁按时间戳消费谁就拿到一个主机名。

    ⚠⚠⚥⚠§ **⚠ `now` 现在【两种都收】**（⚠ 时刻对象 · ⚠ ISO 字符串）
      ⇒ ⇒ ⚠ **给了一个解析不了的字符串 ⇒ ⇒ 直接报错**
      （⚠ **静默改成「现在」比红更危险** —— ⚠ §5.52：⚠ 静默零比红更危险）
    """
    moment = parse_moment(now)
    if moment is None and now is not None:
        raise ValueError('⚠ **测量时刻解析不了**：%r' % (now,))
    moment = moment or _dt.datetime.now(_dt.timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=_dt.timezone.utc)
    return moment.astimezone(_dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def provenance(now=None) -> dict:
    """**读数的出处** —— 每个探针的 JSON 顶层都该带这一块。"""
    system, release, machine, node = _uname()
    return {
        'measured_from': measured_from(now),
        'machine_id': machine_id(),
        'machine_node': node or 'unknown-host',
        'os_system': system,
        'os_release': release,
        'os_machine': machine,
        # ⚠ 刻意的 `_raw` 后缀 —— 它**必然**随解释器变 ⇒ 只许审计，不许当身份
        'python_version_raw': platform.python_version(),
    }


# ⚠⚠⚥⚠§ **§5.175：代码身份（identity）** ——
#
# ⚠⚠⚥⚠§ **⚠ 它是【身份面】，不是【出处面】**（⚠ 两面不许折）——
#: ⚠ **出处面**（`provenance()`）说的是「**哪台机 · 哪个解释器 · 哪个时刻**」
#: ⇒ ⇒ **它从来不说「哪一份代码」**
#: ⇒ ⇒ 而 cron 那条读的是【**工作树**】（⚠ §5.174 实测）⇒ ⇒ **未提交的改动会进包**
#: ⇒ ⇒ ⇒ 同一份包对应哪一提交，**包本身判不出来**（⚠ 那就是 `#133` 那个洞）
#: ⇒ ⇒ ⇒ 所以它是【身份面】⇒ ⇒ **与 `tree_root` / `machine_id` 同族**
CODE_STATE_CLEAN = 'CLEAN'
CODE_STATE_DIRTY = 'DIRTY'
CODE_STATE_UNKNOWN = 'UNKNOWN'

#: ⚠ **「读不到代码身份」的那一份**（⚠ §5.173 的第六态 `UNIDENTIFIED` 的同一种口径）
UNKNOWN_CODE_IDENTITY = {
    'git_head': None,
    'git_dirty': None,
    'code_state': CODE_STATE_UNKNOWN,
}

#: ⚠ **git 子命令的上限**（⚠ §5.115：只用 `run_compat` ⇒ 不用 `subprocess.run(timeout=)`）
_CODE_TIMEOUT = 15


def _git_reader():
    """⚠ **迟一点再 import `_bounded_read`**（⚠ 这份真源被 13 个探针 import ⇒ ⇒ 不许在模块级拉依赖）。"""
    try:
        here = str(Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源

        def reader(argv):
            return _br.run_compat(argv, capture_output=True, text=True,
                                   timeout=_CODE_TIMEOUT, check=False)
        return reader
    except Exception:      # pragma: no cover —— ⚠ 依赖不在 ⇒ ⇒ 读不到 ⇒ ⇒ 不可判
        return None


def code_identity(root=None, reader=None) -> dict:
    """**代码身份**（§5.175）—— ⚠ 「这份读数对应哪一份代码」。

    ⚠⚠⚥⚠§ **三态，不许折**：

    | `code_state` | 含义 |
    |---|---|
    | `CLEAN` | ⚠ 工作树与 `HEAD` 一致 ⇒ ⇒ **代码身份可判**（= `git_head`） |
    | `DIRTY` | ⚠ 工作树脏 ⇒ ⇒ **代码身份【不可判】** |
    | `UNKNOWN` | ⚠ 读不到（⚠ 不是 git 仓 / git 失败）⇒ ⇒ **不可判** |

    ⚠⚠⚥ **⚠ 为什么 `DIRTY` 是【不可判】而不是【变了】** ——
    ⚠ 「不可判 ≠ 没变」（⚠ §5.170 的纪律）⇒ ⇒ **脏树那一份对应的是
    「HEAD ＋ 未提交的改动」⇒ ⇒ 没有哪个提交号能代表它**
    ⇒ ⇒ ⇒ 那是**判不出来**的事，**不是**一个「变了」的结论 ⇒ ⇒ **两者不许折**

    ⚠⚠⚥⚠§ **⚠ 它【不许进 `provenance()`】** ——
    ⚠ `provenance()` 的字段会被回执逐条比对（⚠ §5.173）⇒ ⇒ 而 `git_head` / `git_dirty`
    **既不是「钟走了」、也不是「换解释器了」**（⚠ 两面都不许收）
    ⇒ ⇒ ⇒ 放进去会变成**假变化**（⚠ 那正是 §5.173 抓到的那个病）
    ⇒ ⇒ ⇒ **所以它是包顶层的独立一块**（⚠ 与 `tree_root` 同级）⇒ ⇒ **不参与字段比对**
    """
    base = Path(root) if root else Path(__file__).resolve().parents[1]
    if reader is None:
        reader = _git_reader()
    if reader is None:
        return dict(UNKNOWN_CODE_IDENTITY)
    try:
        head_proc = reader(['git', '-C', str(base), 'rev-parse', 'HEAD'])
    except Exception:
        return dict(UNKNOWN_CODE_IDENTITY)
    head = ''
    try:
        head = (head_proc.stdout or '').strip()
    except Exception:
        head = ''
    if getattr(head_proc, 'returncode', 1) != 0 or not head:
        return dict(UNKNOWN_CODE_IDENTITY)
    try:
        status_proc = reader(['git', '-C', str(base), 'status', '--porcelain'])
        dirty = bool((status_proc.stdout or '').strip())
    except Exception:
        return {'git_head': head, 'git_dirty': None, 'code_state': CODE_STATE_UNKNOWN}
    return {
        'git_head': head,
        'git_dirty': dirty,
        'code_state': CODE_STATE_DIRTY if dirty else CODE_STATE_CLEAN,
    }

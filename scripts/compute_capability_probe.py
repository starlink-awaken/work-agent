#!/usr/bin/env python3
"""算力层只读探针：回答「谁有什么能力」以及「能不能用」。

**这是 §4.4 算力角度的第一个只读探针** —— 该角度此前**一个读数都没有**
（§5.13 自审实测出的 4 个缺口之一，补齐顺序 §4.5 → §4.1 → **§4.4** → §4.8）。

§4.4 的收口动作第 1 条是「**能力表单一化**（声明态），但**采集授权保持分离**」
—— 而「单一化」的前提是**先知道每处声明说的是不是同一台机器**。
本探针做四件事：

## ① 四处声明处对账（§5.15 推广规则第十二版）

「谁有什么能力」分散在**四处**：

| 声明处 | 文件 | 机器标识 |
|---|---|---|
| work-agent | `config/assets.json` | `asset_id`（23 条） |
| omostation | `~/.omo/_truth/registry/compute/nodes.yaml` | `id`（4 条） |
| local-ops | `~/local-ops/config/aictl/services.yaml` | `nodes` 的键（3 条） |
| omlxc | `~/.config/omlxc/config.toml` | `backends[].node_id`（6 条） |

⚠ **同一台机器有 5 套名字**：`mini` / `macmini` / `NODE-MACMINI` /
`macmini-m4pro-24g` / `intel-mini-01` 指的是**同一台**。
⇒ 探针报「**一台机器几个名字**」与**逐字交集**，**不猜**哪几个是同一台
（`assets.json` **不含 IP/host** ⇒ **跨库归一没有客观锚点**，这本身就是发现）。

## ② 差集才是真缺口（第十二版）

只在一处出现的机器 = **那一处之外没人知道它**。
探针报**逐处差集**，而不是报「共有几台」。

## ③ 声明自身的健康

`assets.json` 的 `observation_ttl_hours: 24` 之下，
**过期**、`observed_specs` 空、`observed_at` 为 null、
`control`/`billing`/`backup` 全 `UNKNOWN` —— 逐项计��。

## ④ 「能不能用」只对**已授权**的资产测（不变量 ①）

**登记 ≠ 采集授权**：域、`collection_policy` 和 `allowed_actions` 共同决定能不能碰。
探针**只测**「域在 `in_scope_domains` 内 ＋ `collection_policy == authorized_read_only`」
且动作数组包含 `read_system_facts` 的资产；其余**明确标「不测」**，一个都不碰。

⚠ 且探针**自查**：万一去测了未授权资产，退出码 **3**（安全门禁）。

**只读**：只发 `GET`、只做 SSH 连通性（远端只跑 `true`，不读任何数据）、
只读文件；**不写任何文件**、**不改任何配置**、**不碰未授权资产**。

用法：
    python3 scripts/compute_capability_probe.py                    # 离线声明对账（CI 用）
    python3 scripts/compute_capability_probe.py --probe-usability  # 加测已授权资产连通性
    python3 scripts/compute_capability_probe.py --json
    python3 scripts/compute_capability_probe.py --fail-on-registry-drift   # 退出码 2
    python3 scripts/compute_capability_probe.py --fail-on-coverage-gap      # 退出码 4

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-registry-drift` 且声明之间自相矛盾；
3 = **探针碰了未授权资产**（安全门禁，正常不该发生）；
4 = `--fail-on-coverage-gap` 且声明处之间存在差集（能力表没合一）。
5 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.88：比较逻辑的唯一真源

# ⚠⚠⚥⚠▣⚠▣ **§5.88：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
#   ⚠⚠⚥ **为什么 §4.4 这一行的数现在能被核了** ——
#   ⚠ **实测（§5.88 底片逐行复核）**：§0.1 §4.4 那行的「MBP 19 台」
#   ⚠ **是 §5.60 的订正【已经测出来、但从来没回填到 §0.1】** ⇒ ⇒ ⚠ **那一格在漂**
#   ⚠ ⇒ ⇒ **而 §4.4 当时一个声明都没有 ⇒ 没有探针认领 ⇒ 谁都看不见它腐**
#   ⇒ ⇒ ✅ **所以本探针接上第 14 面**（§5.55：**不新建探针** ⇒ 扩展它）
#   ⚠⚠⚥ **注意这五条是【读数】不是【契约】** —— ⚠ **它们会随台账变**
#   ⇒ ⇒ ⚠ **漂了会报 MISMATCH（在报告层）⇒ 那正是「这一行该刷新了」的信号**
#   ⇒ ⇒ 📌 **与 §5.86 的教训不冲突**：那条讲的是【探针自己的契约要挑恒为 0 的
#   不变量】；而这里是【方案文档要陈述的读数】—— ⇒ ⇒ ⚠ **两者是两种东西**
DECLARED_METRICS = {
    'compute_capability.declared_assets': ('assets', 'count'),
    'compute_capability.authorised_assets': ('authorisation', 'allowed_count'),
    'compute_capability.unauthorised_assets': ('authorisation', 'denied_count'),
    'compute_capability.one_place_assets': (
        'coverage_gaps', 'work-agent_assets', 'count'),
    'compute_capability.coverage_gap_total': ('summary', 'coverage_gap_total'),
}

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_CONFIG = 'config/assets.json'
OPS_CONFIG = 'scripts/ops_engine/config/ops_config.json'
ANCHOR_CONFIG = 'config/machine-anchors.json'
OMOSTATION_COMPUTE_DIR = '~/Workspace/.omo/_truth/registry/compute'
LOCAL_OPS_AICTL_DIR = '~/local-ops/config/aictl'
OMLXC_CONFIG_REL = '~/.config/omlxc/config.toml'

# 归一规则（**明示、可审计**）—— 只做去前缀/去域名尾缀，**不猜别名**
NORMALISE_STRIP_PREFIX = ('engine-', 'node-', 'node_')
NORMALISE_STRIP_SUFFIX = ('.local',)
# 「同族」判定：`intel-mini-0N` 与 `bot-0N` 是**编号一一对应**的两套叫法
# （`config/assets.json` 的 `authority_path` 指向 ops_config.json）。
# ⚠ §5.40 起，**逐机连线字段已经有了**（`config/machine-anchors.json`
#   的物理身份锚点）⇒ 这条规则**只用于差集归并**，
#   **不再**是「这几族是不是同一台机器」的唯一依据。
FAMILY_RULES = (
    ('intel-mini-', 'bot-'),
)


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def _read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def _yaml():
    """PyYAML 可能不在 —— 读不到就报「读不到」，**不折算成 0**。"""
    try:
        import yaml
    except ImportError:
        return None
    return yaml


def normalise(name):
    n = str(name or '').strip().lower()
    for p in NORMALISE_STRIP_PREFIX:
        if n.startswith(p):
            n = n[len(p):]
            break
    for s in NORMALISE_STRIP_SUFFIX:
        if n.endswith(s):
            n = n[:-len(s)]
            break
    return n


def family_key(name):
    """把同族命名归到同一个键（`intel-mini-01` 与 `bot-01` → `01`）。"""
    n = normalise(name)
    for src, dst in FAMILY_RULES:
        if n.startswith(src):
            return dst + n[len(src):]
    return n


# ── 声明处 ①：work-agent config/assets.json ────────────────────────

def load_assets(root, rel=ASSETS_CONFIG):
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'state': 'UNREADABLE', 'error': '读不到 %s' % rel,
                'source': rel, 'assets': []}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'state': 'READ_ERROR', 'error': '解析失败: %s' % exc,
                'source': rel, 'assets': []}
    assets = data.get('assets') or []
    coverage = data.get('coverage') or {}
    return {
        'state': 'READ',
        'source': rel,
        'updated_at': data.get('updated_at'),
        'observation_ttl_hours': data.get('observation_ttl_hours'),
        'in_scope_domains': sorted(coverage.get('in_scope_domains') or []),
        'out_of_scope_domains': sorted(coverage.get('out_of_scope_domains') or []),
        'assets': assets,
        'count': len(assets),
    }


# ⚠⚠⚠ **让 ISO 时间解析与解释器版本无关**（§5.52）——
# Python 3.11 之前 `datetime.fromisoformat` **只认 3 位或 6 位的小数秒**
# ⇒ `'...T09:00:00.5Z'` 在 **3.9** 上**直接 ValueError**
# ⇒ **同一个探针在两台机器上给出不同的判定**（MBP 的系统 `python3` 正是 3.9）。
# ⇒ ⇒ **小数秒统一补到 6 位** ⇒ 3.9 与 3.11+ 行为一致。
_RE_FRAC = re.compile(r'\.(\d+)')


def _normalize_iso(text):
    """ISO-8601 文本 ⇒ **跨解释器版本一致**的形态（小数秒补到 6 位）。"""
    m = _RE_FRAC.search(text)
    if not m:
        return text
    return text[:m.start()] + '.' + (m.group(1) + '000000')[:6] + text[m.end():]


def _parse_observed_at(value):
    """`observed_at` → datetime（容忍 `Z` / 纯日期 / 带时区偏移）。"""
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        stamp = dt.datetime.fromisoformat(_normalize_iso(text))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp


def assets_health(assets, ttl_hours=None, now=None):
    """`assets.json` 自身的声明健康 —— 逐项计数。

    ⚠ **逐条新鲜度**（§5.40）：文件级 `updated_at` **会掩盖逐条过期** ——
    今天改过这张表，不代表每条资产都是今天观测的 ⇒ 两层必须分开报。
    """
    total = len(assets or [])
    if not total:
        return {'total': 0}
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    h = {
        'total': total,
        'specs_empty': sum(1 for a in assets if not (a.get('observed_specs') or {})),
        'observed_at_null': sum(1 for a in assets if not a.get('observed_at')),
        'control_unknown': sum(1 for a in assets
                               if (a.get('control') or 'UNKNOWN') == 'UNKNOWN'),
        'billing_unknown': sum(1 for a in assets
                               if (a.get('billing') or 'UNKNOWN') == 'UNKNOWN'),
        'backup_unknown': sum(1 for a in assets
                               if (a.get('backup') or 'UNKNOWN') == 'UNKNOWN'),
        'actions_empty': sum(1 for a in assets if not (a.get('allowed_actions') or [])),
        'reachability_unknown': sum(1 for a in assets
                                    if (a.get('reachability') or 'UNKNOWN') == 'UNKNOWN'),
    }
    # ⚠ **逐条观测是否还在 TTL 内**（读不到时间的条目**不算过期** —— 那是「未观测」）
    stale = []
    if ttl_hours:
        limit = dt.timedelta(hours=float(ttl_hours))
        for a in assets:
            stamp = _parse_observed_at(a.get('observed_at'))
            if stamp is None:
                continue
            if now - stamp > limit:
                stale.append(a.get('asset_id'))
    h['observed_at_stale'] = len(stale)
    h['observed_at_stale_assets'] = stale
    # ⚠ **可达却没有任何被允许的动作** —— 可读性上像「能用」，实际被挡住
    h['reachable_but_no_actions'] = [
        a.get('asset_id') for a in assets
        if str(a.get('reachability') or '').endswith('_VERIFIED')
        and not (a.get('allowed_actions') or [])]
    return h


def _authorisation_reason(record, in_scope_domains):
    """固定 SSH true 属于 read_system_facts 的最小子集；逐项核准。"""
    if record.get('domain') not in (in_scope_domains or []):
        return '域不在观测范围内'
    if record.get('collection_policy') != 'authorized_read_only':
        return '采集未授权（%s）' % record.get('collection_policy')
    actions = record.get('allowed_actions')
    if (not isinstance(actions, list)
            or not all(isinstance(action, str) for action in actions)
            or 'read_system_facts' not in actions):
        return '动作未授权（需要 read_system_facts 字符串数组）'
    return None


def authorised_assets(assets, in_scope_domains):
    """**登记 ≠ 采集授权**：只有「域在范围内 ＋ 已授权只读 ＋ 动作获准」的才允许探测。

    返回 `(可测列表, 不可测列表)` —— 不可测的**一个都不碰**。
    """
    scope = set(in_scope_domains or [])
    allowed, denied = [], []
    for a in assets or []:
        reason = _authorisation_reason(a, scope)
        rec = {'asset_id': a.get('asset_id'), 'domain': a.get('domain'),
               'collection_policy': a.get('collection_policy'),
               'ssh_alias': a.get('ssh_alias'),
               'reachability': a.get('reachability'),
               'allowed_actions': a.get('allowed_actions'),
               'in_scope_domains': sorted(scope),
               'reason': reason}
        if reason is None:
            allowed.append(rec)
        else:
            denied.append(rec)
    return allowed, denied


def load_authorized_pool(root, rel=OPS_CONFIG):
    """读 `ops_config.json` 的**已授权 bot 池**（第五处声明处）。

    它与 `assets.json` 的 `intel-mini-0N` 是**编号对应但逐机无线**的两套叫法
    （§5.14 实测：连线强度只有**池级**）⇒ 探针把两处都列出来，
    让「一台机器两个名字」这件事**看得见**。

    ⚠ **两视图分开**（§5.39）：
      * `bots` / `count` ＝ **执行池**（`type == 'bot'`）⇒ 这是**可派工容量**；
      * `known` ＝ 这份权威文件**认识的全部机器**（`nodes` ＋ `bots_fleet`）
        ⇒ 这是「**哪几处声明认识这台机器**」。
    ⚠ 两者必须分开：只拿执行池当「认识的机器」⇒ 一台**被移出执行池**的机器
      （如 bot-05：PBS 宿主）会凭空变成「别处没人知道它」的**假差集**。
    """
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'state': 'UNREADABLE', 'source': rel, 'bots': [], 'known': [],
                'count': None}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'state': 'READ_ERROR', 'error': str(exc), 'source': rel,
                'bots': [], 'known': [], 'count': None}
    bots = [b for b in (data.get('bots_fleet') or [])
            if (b.get('type') or 'bot') == 'bot']
    known = list(data.get('nodes') or []) + list(data.get('bots_fleet') or [])
    return {'state': 'READ', 'source': rel, 'bots': bots,
            'known': known, 'count': len(bots)}


# ── 声明处 ②③：omostation / local-ops（YAML，多文档） ───────────────

def load_yaml_registry(path, list_key):
    """读一个 YAML 声明处 —— **支持多文档**（omostation 的 `nodes.yaml` 就是）。

    ⚠ PyYAML 不在 ⇒ `NO_PYYAML`（**读不到**，不是「0 条」）。
    """
    yaml = _yaml()
    if yaml is None:
        return {'state': 'NO_PYYAML', 'source': path, 'items': [],
                'count': None}
    text = _read(os.path.expanduser(path))
    if text is None:
        return {'state': 'UNREADABLE', 'source': path, 'items': [],
                'count': None}
    try:
        docs = list(yaml.safe_load_all(text))
    except Exception as exc:
        return {'state': 'READ_ERROR', 'source': path, 'items': [],
                'count': None, 'error': type(exc).__name__}
    items = []
    for d in docs:
        if isinstance(d, dict) and isinstance(d.get(list_key), list):
            items.extend(x for x in d[list_key] if isinstance(x, dict))
    return {'state': 'READ', 'source': path, 'items': items,
            'count': len(items), 'documents': len(docs)}


def load_local_ops_services(path):
    yaml = _yaml()
    if yaml is None:
        return {'state': 'NO_PYYAML', 'source': path, 'nodes': [],
                'services': [], 'capabilities': []}
    text = _read(os.path.expanduser(path))
    if text is None:
        return {'state': 'UNREADABLE', 'source': path, 'nodes': [],
                'services': [], 'capabilities': []}
    try:
        d = yaml.safe_load(text)
    except Exception as exc:
        return {'state': 'READ_ERROR', 'source': path, 'nodes': [],
                'services': [], 'capabilities': [], 'error': type(exc).__name__}
    if not isinstance(d, dict):
        return {'state': 'READ_ERROR', 'source': path, 'nodes': [],
                'services': [], 'capabilities': [], 'error': 'not a mapping'}
    return {'state': 'READ', 'source': path,
            'nodes': d.get('nodes') or {},
            'services': d.get('services') or {},
            'capabilities': d.get('capabilities') or {}}


# ── 解释器下限：自己选一个带 `tomllib` 的（§5.52 的纪律，§5.60 补齐）──
# ⚠⚠⚠ **为什么这里也必须有**（§5.60 实测）：
#   `model_gateway_probe` 早在 §5.52 就有了 `pick_local_python()`，
#   但**本探针没有** ⇒ **同一个病在第二个探针上复发**：
#   MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑本探针 ⇒
#   **omlxc 后端表整层读不到**（`NO_TOMLLIB`）⇒ 而**探针自己不会红**
#   ⇒ **静默降级** ⇒ 「读不到」被当成「没有」⇒
#   **能力表从 6 处塌成 5 处**，差集也少报 3 台机器。
#   ⚠ **实测（2026-10-24）**：MBP 上用系统 `python3`（3.9）⇒
#   `omlxcd_backends` = `NO_TOMLLIB` / count=`None`；
#   同一台机器改用 `/opt/homebrew/bin/python3.13` ⇒
#   **state=READ / count=6**，差集总数 **19 → 22**。
#   ⇒ **两机读数不同，不是数据不同，是尺子不同。**
#
# ⚠ **为什么不直接 import `model_gateway_probe` 的那份**：
#   两个探针必须**各自可单独运行**（CI 逐个跑、测试逐个加载）⇒
#   跨脚本 import 会把「跑一个探针」变成「跑两个探针的依赖图」。
#   ⇒ **同一套纪律、同一份候选清单，各自实现**（清单内容保持一致）。
TOML_PYTHON_CANDIDATES = (
    '/opt/homebrew/bin/python3',
    '/opt/homebrew/opt/python@3.13/bin/python3',
    '/opt/homebrew/opt/python@3.12/bin/python3',
    '/opt/homebrew/opt/python@3.11/bin/python3',
    '/usr/local/bin/python3',
    '/usr/bin/python3',
)

# ⚠ **环境变量哨兵** —— 防止「选出的解释器还是没有 tomllib」时无限重启。
REEXEC_SENTINEL = 'WORK_AGENT_COMPUTE_PROBE_REEXEC'


def _has_tomllib(interp):
    """这个解释器**能不能** `import tomllib`（omlxc 路由表层硬依赖它）。"""
    try:
        proc = _br.run_compat([interp, '-c', 'import tomllib'],
                              capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def _has_pyyaml(interp):
    """⚠⚠⚥ **§5.100：这个解释器能不能 `import yaml`**（四张 YAML 注册表硬依赖它）。

    ⚠ **为什么必须和 `_has_tomllib` 同等对待**（§5.100 实测）：
    ⚠ **mini 的 Homebrew `python3.13` 有 `tomllib`、却没有 `PyYAML`**
    ⇒ ⇒ ⚠ **旧口径只看 tomllib ⇒ 不重启** ⇒ ⇒ ⚠ **四张注册表整层读不到**
    ⇒ ⇒ ⚠ **差集少报 2 台（`one_place_assets` 16→18 / `coverage_gap_total` 22→24）**
    ⇒ ⇒ ⚠ **而探针自己不红 ⇒ §0.1 的声明与这个【降级读数】恰好相等 ⇒ 假绿**。
    """
    try:
        proc = _br.run_compat([interp, '-c', 'import yaml'],
                              capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def pick_local_python(candidates=None, has_tomllib=None, has_pyyaml=None):
    """⚠⚠⚥ **§5.100：本机上【`tomllib` 与 `yaml` 都有】的解释器**（找不到就退回 `sys.executable`）。

    ⚠⚠⚥ **为什么多了一个条件**（§5.100 实测）：
    ⚠ **旧口径只要求 `tomllib`** ⇒ ⇒ ⚠ **mini 的 `python3.13` 被选中**
    ⇒ ⇒ ⚠ **而它没有 PyYAML** ⇒ ⇒ ⚠ **四张 YAML 注册表整层读不到**
    ⇒ ⇒ ⚠ **差集少报 ⇒ 而 §0.1 的声明恰好等于那个降级读数 ⇒ 假绿**。
    ⇒ ⇒ ✅ **两个依赖都齐才叫「能读全」的尺子**（⚠ **半套尺子比没有尺子更危险**）。

    ⚠ **为什么要有这个**（§5.52 立、§5.60 补齐到本探针）：
    MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑本探针 ⇒
    **omlxc 后端表整层读不到** ⇒ 而探针自己不会红 ⇒ **静默降级**。

    ⚠ **两个参数都能注入** ⇒ 单测可以**不依赖本机到底装了哪些 python**
    （§5.52 纪律：**断言不许依赖「这台机器恰好在跑什么」**）。
    ⚠ **退回 `sys.executable` 而不是报错** ⇒ 真的一个都没有时，仍是**明确的
    `NO_TOMLLIB` 不可判**（而不是把探针整段打挂）。
    """
    default_path = candidates is None and has_tomllib is None
    if default_path:
        global _LOCAL_PYTHON
        if _LOCAL_PYTHON is not None:
            return _LOCAL_PYTHON
    cands = list(TOML_PYTHON_CANDIDATES if candidates is None else candidates)
    check = _has_tomllib if has_tomllib is None else has_tomllib
    check_yaml = _has_pyyaml if has_pyyaml is None else has_pyyaml

    def _full_reader(path):
        """⚠⚠⚥ **§5.100：两个依赖都齐** —— ⚠ **只齐一个 ⇒ 读数必然降级**。"""
        return check(path) and check_yaml(path)

    chosen = sys.executable
    if not _full_reader(chosen):
        for cand in cands:
            if os.path.exists(cand) and _full_reader(cand):
                chosen = cand
                break
    if default_path:
        _LOCAL_PYTHON = chosen
    return chosen


_LOCAL_PYTHON = None


def load_omlx_backends(path=OMLXC_CONFIG_REL):
    """读 omlxc 的后端声明（第四处）—— `config.toml` 里 `[[backends]]`。

    ⚠ **口径**：`NO_TOMLLIB` ＝ **当前解释器没有 `tomllib`**（**尺子问题**），
    `UNREADABLE` ＝ **文件读不到**（**数据问题**）—— **两者不可混为一谈**。
    ⚠ **为什么必须分开**（§5.60 实测）：混为一谈 ⇒ 「读不到」被当成「没有」
    ⇒ **静默降级** ⇒ 能力表从 6 处塌成 5 处、差集少报 3 台机器，
    而**探针自己不会红** ⇒ 读者拿到一个**看着完整、其实缺了一整层**的读数。
    """
    try:
        import tomllib
    except ImportError:
        return {'state': 'NO_TOMLLIB', 'source': path, 'backends': [],
                'count': None}
    text = _read(os.path.expanduser(path))
    if text is None:
        return {'state': 'UNREADABLE', 'source': path, 'backends': [],
                'count': None}
    try:
        d = tomllib.loads(text)
    except Exception as exc:
        return {'state': 'READ_ERROR', 'source': path, 'backends': [],
                'count': None, 'error': type(exc).__name__}
    backends = [b for b in (d.get('backends') or []) if isinstance(b, dict)]
    return {'state': 'READ', 'source': path, 'backends': backends,
            'count': len(backends)}


# ── 差集与命名倍数 ─────────────────────────────────────────────────

def collect_names(registries):
    """每处声明处的机器标识集合。

    `registries` = `[{'key': ..., 'names': [...]}, ...]`
    """
    out = {}
    for reg in registries:
        out[reg['key']] = sorted({str(n) for n in reg.get('names') or [] if n})
    return out


def identity_matrix(names_by_registry):
    """「同一台机器有几种写法」—— **逐字** 与 **归一后** 两层，分开报。

    ⚠ **不猜**哪几个归一是同一台：
      * **有客观锚点的族** ⇒ `config/machine-anchors.json` 说了算（§5.40）；
      * **没有锚点的族** ⇒ 这里只报「**编号对应**」（`intel-mini-01` 与 `bot-01`
        这种编号一一对应），**不判定是同一台**。

    所以这里报的是：
      * **逐字交集**（客观）
      * **同族倍数**（编号对应，不等于同一台）
      * **别名未归一的证据**：同一族在不同注册表里出现**不同拼法**
    """
    per_reg = names_by_registry
    all_names = sorted({n for names in per_reg.values() for n in names})
    fam = {}
    for n in all_names:
        fam.setdefault(family_key(n), []).append(n)
    families = {k: sorted(v) for k, v in fam.items() if len(v) > 1}
    verbatim = {}
    for k, names in per_reg.items():
        for n in names:
            verbatim.setdefault(n, []).append(k)
    shared = {n: ks for n, ks in verbatim.items() if len(ks) > 1}
    return {
        'per_registry': per_reg,
        'distinct_names': len(all_names),
        'families': families,
        'family_count': len(families),
        'verbatim_shared': shared,
        'verbatim_shared_count': len(shared),
    }


def load_anchor_coverage(root, names_by_registry=None, rel=ANCHOR_CONFIG):
    """**客观锚点**覆盖了哪些「同族」—— §5.40。

    `config/machine-anchors.json` 把「同一台机器的几种叫法」与它的**物理身份**
    钉在一起 ⇒ 被它覆盖的族是**客观归一的**，不再是「编号对应而已」。

    ⚠ 读不到 ⇒ `UNKNOWN`（**不可判**），**不是**「一族都没锚定」。
    """
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'state': 'UNREADABLE', 'source': rel, 'count': None,
                'anchored': {}, 'anchored_count': None,
                'unanchored_families': {}, 'unanchored_count': None,
                'error': '读不到 %s' % rel}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'state': 'READ_ERROR', 'source': rel, 'count': None,
                'anchored': {}, 'anchored_count': None,
                'unanchored_families': {}, 'unanchored_count': None,
                'error': '解析 %s 失败: %s' % (rel, exc)}
    if data.get('schema_version') != 'work-agent.machine-anchors/v1':
        return {'state': 'SCHEMA_UNKNOWN', 'source': rel, 'count': None,
                'anchored': {}, 'anchored_count': None,
                'unanchored_families': {}, 'unanchored_count': None,
                'error': '不认识的 schema_version: %r' % data.get('schema_version')}
    anchored = {}
    for a in data.get('anchors') or []:
        if not isinstance(a, dict):
            continue
        names = [a.get('anchor_id'), a.get('asset_id'), a.get('fleet_name'),
                 a.get('hostname')]
        names = [n for n in names if n]
        if not names:
            continue
        anchored[family_key(names[0])] = sorted(set(names))
    known = set()
    for names in (names_by_registry or {}).values():
        known.update(names)
    fam = {}
    for n in known:
        fam.setdefault(family_key(n), []).append(n)
    multi = {k: sorted(v) for k, v in fam.items() if len(v) > 1}
    unanchored = {k: v for k, v in multi.items() if k not in anchored}
    return {'state': 'READ', 'source': rel, 'count': len(anchored),
            'anchored': anchored, 'anchored_count': len(anchored),
            'multi_families': multi,
            'unanchored_families': unanchored,
            'unanchored_count': len(unanchored), 'error': None,
            'measured_at': data.get('measured_at')}


def coverage_gaps(names_by_registry):
    """**差集才是真缺口**（第十二版）—— 逐处报「只在我这儿有的」。"""
    per_reg = names_by_registry
    gaps = {}
    for key, names in per_reg.items():
        others = set()
        for k2, n2 in per_reg.items():
            if k2 != key:
                others |= {family_key(x) for x in n2}
        only = sorted({family_key(n) for n in names} - others)
        gaps[key] = {'only_here': only, 'count': len(only)}
    return gaps


# ── 「能不能用」：只对已授权资产 ───────────────────────────────────

def probe_ssh(alias, timeout=8):
    """只读连通性：远端**只跑 `true`**，不读任何数据、不改任何状态。"""
    if not isinstance(alias, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', alias):
        return {'state': 'ERROR', 'detail': '非法 ssh_alias'}
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5',
           '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
           alias, 'true']
    try:
        proc = _br.run_compat(cmd, capture_output=True, text=True,
                              timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'state': 'ERROR', 'detail': type(exc).__name__}
    err = (proc.stderr or '').strip()
    low = err.lower()
    if proc.returncode == 0:
        return {'state': 'REACHABLE', 'detail': None}
    if 'permission denied' in low:
        return {'state': 'AUTH_FAILED', 'detail': err[:120]}
    if 'could not resolve' in low or 'name or service not known' in low:
        return {'state': 'UNRESOLVABLE', 'detail': err[:120]}
    if 'connection refused' in low:
        return {'state': 'REFUSED', 'detail': err[:120]}
    if 'timed out' in low or 'timeout' in low:
        return {'state': 'TIMEOUT', 'detail': err[:120]}
    return {'state': 'UNKNOWN', 'detail': err[:120] or 'rc=%s' % proc.returncode}


def probe_usability(allowed):
    """对**已授权**资产做只读连通性探测。

    调用边界重新核对携带的域范围、policy 和动作；不完整记录明确不测。
    返回 tuple 和违规退出码接口保持不变。
    """
    results = []
    violations = []
    for rec in allowed:
        alias = rec.get('ssh_alias')
        reason = _authorisation_reason(rec, rec.get('in_scope_domains'))
        if reason is not None:
            results.append({'asset_id': rec.get('asset_id'), 'alias': alias,
                            'state': 'NOT_AUTHORIZED', 'detail': reason})
            continue
        if not alias:
            # 本机资产（reachability LOCAL_VERIFIED）—— 不需要连
            results.append({'asset_id': rec['asset_id'], 'alias': None,
                            'state': 'LOCAL' if rec.get('reachability')
                            == 'LOCAL_VERIFIED' else 'NO_ALIAS',
                            'detail': None})
            continue
        res = probe_ssh(alias)
        if not any(a.get('ssh_alias') == alias for a in allowed):
            violations.append(alias)
        results.append({'asset_id': rec['asset_id'], 'alias': alias,
                        'state': res['state'], 'detail': res.get('detail')})
    return results, violations


# ── 汇总 ───────────────────────────────────────────────────────────

def registry_drift(assets, health):
    """**声明的自相矛盾**（CI 能判的那一类）。

    ⚠ **只判「自相矛盾」，不判「尚未完成」** ——
    「过期」「UNKNOWN」「没连线」「可达但没给动作」都是**已知缺口**，
    判红就是**假红**（会把门禁训练成噪声）⇒ 缺口另进 `registry_gaps`。

    真矛盾只有两类：
      * 同一个 `asset_id` 出现两次（两个身份一个号）
      * `collection_policy` 说**已授权**，但 `allowed_actions` 为空
        （授权了却没动作 —— 授权声明自相矛盾）
    """
    drift = []
    seen = {}
    for a in assets.get('assets') or []:
        aid = a.get('asset_id')
        if not aid:
            drift.append({'kind': 'missing_asset_id', 'detail': str(a)[:80]})
            continue
        if aid in seen:
            drift.append({'kind': 'duplicate_asset_id', 'asset': aid,
                          'detail': '同一个 asset_id 出现两次'})
        seen[aid] = True
        policy = a.get('collection_policy') or ''
        if policy == 'authorized_read_only' and not (a.get('allowed_actions') or []):
            drift.append({'kind': 'authorised_but_no_actions', 'asset': aid,
                          'detail': 'collection_policy=%s 但 allowed_actions 为空'
                                    % policy})
    return drift


def registry_gaps(assets, health):
    """**已知缺口** —— 报告但**不判红**。"""
    gaps = []
    ttl = assets.get('observation_ttl_hours')
    if ttl and assets.get('updated_at'):
        gaps.append({'kind': 'ttl_expiry',
                     'detail': 'updated_at=%s，TTL=%sh ⇒ 观测已过期'
                               % (assets.get('updated_at'), ttl)})
    stale = health.get('observed_at_stale_assets') or []
    if stale:
        gaps.append({'kind': 'observed_at_stale',
                     'detail': '%d 条资产的逐条观测已超过 TTL=%sh：%s'
                               % (len(stale), ttl, ', '.join(sorted(stale)))})
    for aid in (health.get('reachable_but_no_actions') or []):
        gaps.append({'kind': 'reachable_but_no_actions', 'asset': aid,
                     'detail': '可达已核实，但 allowed_actions 为空 ⇒ 采集仍被挡住'})
    for kind, label in (('specs_empty', 'observed_specs 为空'),
                        ('observed_at_null', 'observed_at 为 null'),
                        ('control_unknown', 'control 为 UNKNOWN'),
                        ('billing_unknown', 'billing 为 UNKNOWN'),
                        ('backup_unknown', 'backup 为 UNKNOWN')):
        n = health.get(kind)
        if n:
            gaps.append({'kind': kind, 'count': n, 'detail': '%s：%d 条' % (label, n)})
    return gaps


def audit(root, probe_usability_flag=False, timeout=8,
          omostation_dir=OMOSTATION_COMPUTE_DIR,
          local_ops_dir=LOCAL_OPS_AICTL_DIR,
          omlxcd_config=OMLXC_CONFIG_REL):
    """四处声明处对账。

    ⚠ 三处**仓外**路径可注入 —— 否则探针在 CI 上会去读开发者本机的
    `~/Workspace`／`~/local-ops`，**测试就不可复跑**（CI 与本机读数会不同）。
    """
    assets = load_assets(root)
    health = assets_health(assets.get('assets') or [],
                           ttl_hours=assets.get('observation_ttl_hours'))
    allowed, denied = authorised_assets(assets.get('assets') or [],
                                         assets.get('in_scope_domains'))

    omo_nodes = load_yaml_registry(
        os.path.join(os.path.expanduser(omostation_dir), 'nodes.yaml'), 'nodes')
    omo_engines = load_yaml_registry(
        os.path.join(os.path.expanduser(omostation_dir), 'engines.yaml'),
        'engines')
    lo_services = load_local_ops_services(
        os.path.join(os.path.expanduser(local_ops_dir), 'services.yaml'))
    lo_macmini = load_local_ops_services(
        os.path.join(os.path.expanduser(local_ops_dir),
                     'services.macmini.yaml'))
    omlxc = load_omlx_backends(omlxcd_config)
    pool = load_authorized_pool(root)

    names = collect_names([
        {'key': 'work-agent_assets',
         'names': [a.get('asset_id') for a in assets.get('assets') or []]},
        {'key': 'omostation_nodes',
         'names': [n.get('id') for n in omo_nodes.get('items') or []]},
        {'key': 'omostation_engines',
         'names': [e.get('node_ref') for e in omo_engines.get('items') or []]},
        {'key': 'local-ops_nodes',
         'names': list((lo_services.get('nodes') or {}).keys())},
        {'key': 'omlxcd_backends',
         'names': [b.get('node_id') for b in omlxc.get('backends') or []]},
        {'key': 'ops_config',
         'names': [b.get('hostname') for b in pool.get('known') or []]},
    ])
    identity = identity_matrix(names)
    gaps = coverage_gaps(names)
    anchors = load_anchor_coverage(root, names)

    usability, violations = ([], [])
    if probe_usability_flag:
        usability, violations = probe_usability(allowed)

    drift = registry_drift(assets, health)
    gaps_list = registry_gaps(assets, health)

    # ⚠⚠⚥⚠▣ **§5.100：读数降级必须【显式】摆出来** ——
    # ⚠ **「读不到」被当成「空」⇒ 差集少报 ⇒ 而探针自己不红 ⇒ 假绿**
    # ⇒ ⇒ ✅ **把没读全的注册表逐张点名（含原因）**
    registries_map = {
        'work-agent_assets': {'state': assets.get('state'),
                               'count': assets.get('count'),
                               'source': assets.get('source')},
        'omostation_nodes': {'state': omo_nodes.get('state'),
                             'count': omo_nodes.get('count'),
                             'source': omo_nodes.get('source')},
        'omostation_engines': {'state': omo_engines.get('state'),
                               'count': omo_engines.get('count'),
                               'source': omo_engines.get('source')},
        'local-ops_services': {
            'state': lo_services.get('state'),
            # ⚠ **读不到就是 None**，不是 0（那是「0 台节点」）
            'count': (len(lo_services.get('nodes') or {})
                      if lo_services.get('state') == 'READ' else None),
            'source': lo_services.get('source')},
        'local-ops_services_macmini': {
            'state': lo_macmini.get('state'),
            'count': (len(lo_macmini.get('nodes') or {})
                      if lo_macmini.get('state') == 'READ' else None),
            'source': lo_macmini.get('source')},
        'omlxcd_backends': {'state': omlxc.get('state'),
                            'count': omlxc.get('count'),
                            'source': omlxc.get('source')},
        'ops_config_bots': {'state': pool.get('state'),
                            'count': pool.get('count'),
                            'source': pool.get('source')},
    }
    degraded_registries = []
    for _name, _reg in registries_map.items():
        _state = (_reg or {}).get('state')
        if _state and _state != 'READ':
            degraded_registries.append('%s:%s' % (_name, _state))
    degraded_registries = sorted(degraded_registries)

    out = {
        'generated_at': _now(),
        'root': root,
        'probe_usability': bool(probe_usability_flag),
        'registries': registries_map,
        'assets': assets,
        'assets_health': health,
        'authorisation': {'allowed': allowed, 'denied': denied,
                          'allowed_count': len(allowed),
                          'denied_count': len(denied)},
        'identity': identity,
        'anchor_coverage': anchors,
        'coverage_gaps': gaps,
        'local_ops_services': lo_services,
        'local_ops_services_macmini': lo_macmini,
        'omostation_nodes': omo_nodes,
        'omostation_engines': omo_engines,
        'omlxcd': omlxc,
        'usability': usability,
        'unauthorised_probes': violations,
        'registry_drift': drift,
        'registry_gaps': gaps_list,
        'summary': {
            'assets_declared': assets.get('count'),
            'allowed_to_probe': len(allowed),
            'denied_not_probed': len(denied),
            'distinct_machine_names': identity.get('distinct_names'),
            'name_families': identity.get('family_count'),
            'anchors_state': anchors.get('state'),
            'anchors_declared': anchors.get('count'),
            'families_anchored': anchors.get('anchored_count'),
            'families_unanchored': anchors.get('unanchored_count'),
            'verbatim_shared_names': identity.get('verbatim_shared_count'),
            'coverage_gap_total': sum(g.get('count', 0)
                                       for g in gaps.values()),
            'assets_specs_empty': health.get('specs_empty'),
            'assets_observed_at_null': health.get('observed_at_null'),
            'assets_observed_at_stale': health.get('observed_at_stale'),
            'assets_control_unknown': health.get('control_unknown'),
            'assets_billing_unknown': health.get('billing_unknown'),
            'assets_backup_unknown': health.get('backup_unknown'),
            'registry_drift': len(drift),
            'registry_gaps': len(gaps_list),
            'usability_probed': len(usability),
            'unauthorised_probes': len(violations),
            # ⚠⚠⚥⚠▣ **§5.100：读数降级必须【显式】摆出来** ——
            # ⚠ **旧口径把「读不到」当「空」⇒ 差集少报 ⇒ 而探针自己不红**
            # ⇒ ⇒ ⚠ **mini 的 3.13（无 PyYAML）实测：`one_place_assets` 16→18、
            #   `coverage_gap_total` 22→24 ⇒ 恰好等于 §0.1 的声明 ⇒ 假绿**
            # ⇒ ⇒ ✅ **这里点名：哪几张注册表没读全、因为什么**
            'reader_degraded': bool(degraded_registries),
            'reader_degraded_registries': degraded_registries,
        },
    }
    out['summary']['coverage_gap'] = out['summary']['coverage_gap_total'] > 0
    return out


def render(data):
    s = data['summary']
    lines = []
    lines.append('算力层现状（只读 · %s）—— §4.4 的第一个读数'
                 % ('声明对账' if not data['probe_usability']
                    else '声明对账 ＋ 已授权连通性'))
    lines.append('  声明处规模:')
    for key, rec in (data['registries'] or {}).items():
        lines.append(f"    {key:32s} {str(rec.get('state')):12s} "
                     f"{rec.get('count') if rec.get('count') is not None else '读不到'}")
    h = data['assets_health']
    lines.append(f"  资产声明健康: {h.get('total')} 条 —— "
                 f"specs 空 {h.get('specs_empty')} · observed_at null "
                 f"{h.get('observed_at_null')} · control/billing/backup UNKNOWN "
                 f"{h.get('control_unknown')}/{h.get('billing_unknown')}/"
                 f"{h.get('backup_unknown')}")
    if h.get('reachable_but_no_actions'):
        lines.append(f"    ⚠ **可达却没给任何动作**: "
                     f"{h['reachable_but_no_actions']}")
    lines.append(f"  授权面: 可测 {s['allowed_to_probe']} 项 · "
                 f"不测 {s['denied_not_probed']} 项"
                 f"（**登记 ≠ 采集授权**，不测的那些一个都不碰）")
    idn = data['identity']
    lines.append(f"  机器标识: 共 {s['distinct_machine_names']} 个不同写法 · "
                 f"同族 {s['name_families']} 组 · "
                 f"逐字跨处共有 {s['verbatim_shared_names']} 个")
    for fam, names in sorted((idn.get('families') or {}).items())[:6]:
        lines.append(f"    · 同族 {fam}: {names}")
    ac = data.get('anchor_coverage') or {}
    if ac.get('state') == 'READ':
        lines.append(f"  客观锚点（{ac.get('source')}）: **{ac.get('anchored_count')} 台**"
                     f" 已归一 · 未锚定的多写法族 **{ac.get('unanchored_count')}**"
                     f"（那些只有编号对应，**不判定是同一台**）")
        for fam, names in sorted((ac.get('unanchored_families') or {}).items())[:6]:
            lines.append(f"    ⚠ 未锚定族 {fam}: {names}")
    else:
        lines.append(f"  客观锚点: ⚠ **{ac.get('state')}**"
                     f"（{ac.get('error') or '读不到'}）—— **不可判**")
    lines.append('  差集（**只在一处出现** ＝ 别处没人知道它）:')
    for key, g in sorted((data['coverage_gaps'] or {}).items()):
        if g.get('count'):
            lines.append(f"    · {key}: {g['only_here']}")
    if data['probe_usability']:
        lines.append('  已授权连通性（远端只跑 `true`）:')
        for u in data['usability']:
            lines.append(f"    · {u['asset_id']:16s} {str(u.get('alias')):12s} "
                         f"{u['state']}")
    else:
        lines.append('  ⚠ 未测连通性（`--probe-usability` 才测，且**只测已授权的**）')
    if data['unauthorised_probes']:
        lines.append(f"  ⚠⚠ **探针碰了未授权资产**: {data['unauthorised_probes']}")
    if data['registry_drift']:
        lines.append(f"  声明矛盾: {len(data['registry_drift'])} 处")
        for d in data['registry_drift']:
            lines.append(f"    ⚠ {d['kind']}: {d['detail']}")
    else:
        lines.append('  声明矛盾: **0 处**')
    if data.get('registry_gaps'):
        lines.append(f"  已知缺口（**不判红**）: {len(data['registry_gaps'])} 处")
        for g in data['registry_gaps']:
            lines.append(f"    ○ {g['kind']}: {g['detail']}")
    lines.append(f"  判定: "
                 f"{'**有差集（能力表没合一）**' if s['coverage_gap'] else '✓ 差集为空'}"
                 f" · "
                 f"{'**有矛盾**' if s['registry_drift'] else '✓ 无矛盾'}")
    return "\n".join(lines)


def _tomllib_available():
    """当前解释器**能不能** `import tomllib`（omlxc 路由表层硬依赖它）。"""
    try:
        import tomllib  # noqa: F401
        return True
    except ImportError:
        return False


def _pyyaml_available():
    """⚠⚠⚥ **§5.100：当前解释器能不能 `import yaml`**（四张 YAML 注册表硬依赖它）。

    ⚠⚠⚥ **实测（mini）**：`/opt/homebrew/bin/python3.13` ⇒ **没有 PyYAML**
    ⇒ ⇒ ⚠ **四张注册表整层 `NO_PYYAML`** ⇒ ⇒ ⚠ **差集少报 ⇒ 假绿**。
    ⚠ **MBP 三个解释器都有 PyYAML** ⇒ ⇒ ⚠ **这条是 mini 专属**。
    """
    try:
        import yaml  # noqa: F401
        return True
    except ImportError:
        return False


def _should_reexec(has_tomllib=None, has_pyyaml=None, sentinel_set=None,
                    interp=None, current=None):
    """**纯判定**：要不要用另一个解释器重跑自己。

    ⚠ **为什么抽成纯函数**（§5.60 变异验证实测）：
    决策原本写在 `main()` 里 ⇒ **没法在不真的重启进程的前提下测它**
    ⇒ 变异 V84（哨兵失效）/ V85（守卫失效）**打不中**
    ⇒ ⇒ **「打不中」有两种含义：① 变异无效 ② 那段代码根本没人测** ——
    本条是**②** ⇒ 修法是**把决策抽出来让它可判**。

    ⚠ **四个输入全可注入** ⇒ 单测**不依赖本机到底有没有 tomllib**
    （§5.52 纪律：**断言不许依赖「这台机器恰好在跑什么」**）。

    返回 True ＝ 该重启；False ＝ 不该重启。
    """
    if has_tomllib is None:
        has_tomllib = _tomllib_available()
    if has_pyyaml is None:
        has_pyyaml = _pyyaml_available()
    if has_tomllib and has_pyyaml:
        return False                      # 本解释器两个都有 ⇒ **不换**
    # ⚠⚠⚥ **§5.100：只缺 `yaml` 也必须换** —— ⚠ **旧口径在这里放过 mini 的 3.13**
    # ⇒ ⇒ ⚠ **四张注册表读不到 ⇒ 差集少报 ⇒ 假绿**
    if sentinel_set is None:
        sentinel_set = bool(os.environ.get(REEXEC_SENTINEL))
    if sentinel_set:
        return False                      # 已经重启过一次 ⇒ 不再重启（防环）
    if interp is None:
        interp = pick_local_python()
    if current is None:
        current = sys.executable
    if not interp or os.path.abspath(interp) == os.path.abspath(current):
        return False                      # 找不到别的解释器 ⇒ 保持 NO_TOMLLIB
    return True


def _is_script_entrypoint():
    """**当前进程是不是「探针脚本自己」**（而不是被 import 进来的）。

    ⚠⚠⚠ **为什么这道闸必须存在**（§5.68 实测踩到）：
    `_needs_full_reader_reexec` 用的是 `os.execve` ⇒ **它替换整个进程映像**。
    ⇒ 一旦有人在**进程内**调 `main()`（**合同测试就是**），
    而当前解释器又**没有 `tomllib`**（MBP 的系统 `python3` 是 3.9）
    ⇒ ⇒ **调用方的进程被直接换掉**
    ⇒ **它后面的代码一行都不执行**，**退出码变成探针的退出码**（常常是 0）
    ⇒ ⇒ **测试套件「跑完了」却一行 summary 都没有**
    ⇒ **静默零比红更危险** —— 它看起来是绿的。

    ⇒ ⇒ **「重启自己」只允许发生在脚本入口**（那时换进程才是对的）。
    ⚠ **进程内调用时不做重启** ⇒ 探针退回当前解释器 ⇒
    **那一层报 `NO_TOMLLIB`（尺子问题）**，而不是**换掉调用方**。
    """
    try:
        argv0 = sys.argv[0] if sys.argv else ''
        if not argv0:
            return False
        return os.path.realpath(argv0) == os.path.realpath(__file__)
    except Exception:
        return False


def _needs_full_reader_reexec(argv=None):
    """⚠⚠⚥ **§5.100：当前解释器缺 `tomllib` 或 `yaml`** 时 ⇒ 用一个**读得全**的重跑自己。

    ⚠⚠⚠ **为什么是「重跑自己」而不是「只把这一层交给子进程」**（§5.60）：
    `tomllib` 在本探针里只用于**读一个 TOML 文件**，
    但**判据的其余部分也依赖解释器版本**（YAML 解析、路径语义…）⇒
    只换「读 TOML 的那一步」⇒ **尺子仍然不对称**（半新半旧）。
    ⇒ **整个探针在一个解释器下跑** ⇒ 两机读数**必然同源**。

    ⚠ **哨兵防环**：选出的解释器若仍无 `tomllib`（极不可能），
    靠环境变量**只重启一次** ⇒ 不会无限重启。
    ⚠ **只在真的需要时才重启** ⇒ CI 上（3.13）**一次都不发生**。
    ⚠ **不吞错误**：重启失败 ⇒ 退回当前解释器 ⇒ 仍是**明确的
    `NO_TOMLLIB` 不可判**（而不是把探针整段打挂）。
    ⚠⚠⚠ **只在脚本入口才重启**（§5.68）—— `os.execve` 会**换掉整个进程**；
    进程内调用（合同测试）时换掉的是**调用方** ⇒ **调用方后面的代码全不执行**
    ⇒ **套件静默退出 0、没有 summary** ⇒ **静默零比红更危险**。
    """
    if not _is_script_entrypoint():
        return False                      # ⚠⚠⚠ 进程内调用 ⇒ **绝不换掉调用方**
    if not _should_reexec():
        return False
    interp = pick_local_python()
    env = dict(os.environ)
    env[REEXEC_SENTINEL] = '1'
    script = os.path.abspath(__file__)
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        os.execve(interp, [interp, '-B', script] + argv, env)
    except OSError:
        return False                      # 重启失败 ⇒ 保持 NO_TOMLLIB
    return True                          # 理论上到不了这里（execve 不返回）


def declared_section(data, plan_path=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠▣⚠▣ **§5.88：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥ **只给【本机读到的】那几段** —— ⚠ **读不到就是读不到**
    （⚠ **`coverage_gaps` 读不到 ⇒ `one_place_assets` 就没有读数**
    ⇒ ⇒ ⚠ **不可判 ≠ 0**，§5.60）。
    """
    return _dvm.declared_vs_measured(
        {'assets': data.get('assets') or {},
         'authorisation': data.get('authorisation') or {},
         'coverage_gaps': data.get('coverage_gaps') or {},
         'summary': data.get('summary') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


def main(argv=None):
    # ⚠ **先解决解释器下限**（§5.60）—— 尺子先定，再量。
    _needs_full_reader_reexec(argv)

    ap = argparse.ArgumentParser(description='算力层只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--probe-usability', action='store_true',
                    help='加测**已授权**资产的连通性（远端只跑 `true`）')
    ap.add_argument('--omostation-dir', default=OMOSTATION_COMPUTE_DIR,
                    help='omostation 计算注册表目录（可注入，便于复跑）')
    ap.add_argument('--local-ops-dir', default=LOCAL_OPS_AICTL_DIR,
                    help='local-ops aictl 目录（可注入，便于复跑）')
    ap.add_argument('--omlxcd-config', default=OMLXC_CONFIG_REL,
                    help='omlxcd 路由表路径（可注入，便于复跑）')
    ap.add_argument('--timeout', type=int, default=8)
    ap.add_argument('--plan', default=None,
                    help='方案文档路径（§5.88：第 14 面读声明用）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-registry-drift', action='store_true',
                    help='声明之间自相矛盾时退出码 2（CI 用）')
    ap.add_argument('--fail-on-coverage-gap', action='store_true',
                    help='声明处之间存在差集时退出码 4')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 5')
    args = ap.parse_args(argv)

    data = audit(args.root, args.probe_usability, args.timeout,
                 args.omostation_dir, args.local_ops_dir, args.omlxcd_config)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    # ⚠⚠⚥⚠▣⚠▣ **§5.88：第 14 面接上** ——
    #   ⚠ **声明漂移【只进报告层、不进退出码】**（§5.85 决定 ③）
    #   ⇒ ⇒ ⚠ **CI 上的读数必然与本机不同 ⇒ 拿它当判据就是恒红**
    plan = args.plan or _dvm.default_plan_path()
    data['declared_vs_measured'] = declared_section(data, plan)
    data['provenance'] = provenance()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    s = data['summary']
    if data['unauthorised_probes']:
        print(f"⚠⚠ 探针碰了未授权资产: {data['unauthorised_probes']} —— "
              f"这不该发生", file=sys.stderr)
        return 3
    if args.fail_on_registry_drift and data['registry_drift']:
        for d in data['registry_drift']:
            print(f"声明漂移: {d['kind']}: {d['detail']}", file=sys.stderr)
        return 2
    if args.fail_on_coverage_gap and s['coverage_gap']:
        print(f"覆盖差集: {s['coverage_gap_total']} 处 —— "
              f"能力表还没合一", file=sys.stderr)
        return 4
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 5
    return 0


if __name__ == '__main__':
    sys.exit(main())

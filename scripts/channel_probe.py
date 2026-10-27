#!/usr/bin/env python3
"""治理层只读探针：§4.9 环 II 闭合标志「**bin 与调度入口数下降**」的可复现性 ＋ 活通道普查。

蓝图 §6 环 II 的闭合标志原文：

> 「bin 与调度入口数下降，而不是 scorecard 上升。」

三个模式：

  --mode inventory     **数通道** —— 每个分项按**多种口径**数一遍
                         （launchd 分用户级/系统级、bin 分全部/脚本/带可执行位、
                         排程分条目/带调度的 plist）。
  --mode reachability  **活通道普查** —— 每条排程条目判「它到底能不能真跑」：
                         脚本在不在 · 解释器解析到哪个 · 版本够不够。
  --mode criterion     **口径对账** —— 方案里声明的通道数与实测逐项比，
                         判「这个闭合标志能不能被客观验证」。
  --mode all           三个都跑（默认）。

⚠ **这一轮的三条判据纪律**（都写进了代码里）：

  ① **判据要问「有没有被兜住」**（推广规则第二十三版）——
     一个脚本 `from datetime import UTC` **被 `try/except ImportError` 包着**
     ⇒ 它在 3.9 上是**好的**；只看「有没有用到新特性」会把**已经修好的**
     重新算成「坏的」。探针用 **AST** 判断 import 有没有落在 `try` 里。
  ② **数通道要说清口径**（推广规则第二十二版）——
     「38 launchd + 812 bin + 9 调度器」这三个数**各自的口径是什么**，
     不写清就**没法复现**，于是「下降」也无从判定。
  ③ **「通道数」数的是条目，不是活着的通道** ——
     一条每 5 分钟崩一次的 cron，在 crontab 里**存在**，
     在「通道数」里**算一个**，但它**一次都没成功过**。

**只读**：本脚本不写任何文件、不改任何配置、不执行被检查的脚本。
⚠ 唯一会跑被检查文件的是 `compile()` —— 它**只编译不执行**，
**不会触发模块级代码**（连 `import` 都不会发生）。
解释器版本用 `python -V` 读。

用法：
    python3 scripts/channel_probe.py --mode all
    python3 scripts/channel_probe.py --mode reachability --json
    python3 scripts/channel_probe.py --mode criterion --plan docs/2026-10-22-GLOBAL-ITERATION-PLAN.md

退出码：0 = 正常；1 = 用法或输入错误。
⚠ **本探针刻意不加 `--fail-on-*` 退出码**（遵守方案 §4.9「不再加门禁」）——
   本轮所有读数**只报告、不拦**。
"""
from __future__ import annotations

import argparse
import ast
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
from _provenance import measured_from, machine_id  # noqa: E402  —— §5.62 键名只许是时间戳
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.86：比较逻辑的唯一真源

# ⚠⚠⚥⚠▣⚠▣ **§5.86：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
#   ⚠⚠⚥ **为什么只有这一条** —— ⚠ **「通道数」本身是趋势读数**（排程条目会天天变）
#   ⇒ ⇒ ⚠ **不能把「当前是多少」当契约** ⇒ ⇒ ⚠ **契约是那条【应该恒为 0 的不变量】**：
#   ⚠ **排程里不许有静态不可达的条目**（⚠ **它一次都没成功过，却算一个通道**）
DECLARED_METRICS = {
    'channel.statically_dead_entries': ('reachability', 'statically_dead_count'),
}

CRON_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'
LAUNCHD_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'

RE_PY_TOKEN = re.compile(r'(?:^|[\s;&|(=`])([^\s;&|)]*python3?(?:\.\d+)?)(?=[\s;&|)]|$)')
RE_SCRIPT = re.compile(r'([^\s;&|)]+\.(?:py|sh))')
RE_CD_BASE = re.compile(r'\bcd\s+(\S+)\s*&&')
RE_PY_VERSION = re.compile(r'Python\s+(\d+)\.(\d+)')
RE_DECLARED_CHANNEL = re.compile(r'(\d+)\s*(launchd|bin|调度器)')

COMPILE_SNIPPET = (
    "import sys; "
    "compile(open(sys.argv[1], 'r', encoding='utf-8', errors='replace').read(),"
    " sys.argv[1], 'exec')")


# ── 基础工具 ─────────────────────────────────────────────────────────────
def read_text(path):
    """读文本；读不到返回 None（**读不到 ≠ 空**）。"""
    if not path:
        return None
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as handle:
            return handle.read()
    except (OSError, IOError):
        return None


def python_version(executable):
    """`python -V` ⇒ (major, minor)；跑不了返回 None。"""
    if not executable or not os.path.exists(executable):
        return None
    try:
        proc = _br.run_compat([executable, '-V'], capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    match = RE_PY_VERSION.search((proc.stdout or '') + (proc.stderr or ''))
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)))


def resolve_interpreter(token, search_path):
    """把 `python3` 这种**裸命令**按给定的 PATH 解析成绝对路径。

    ⚠ cron 与 launchd 的 PATH 与交互 shell **不同** ——
    裸 `python3` 在那里落到**系统自带的老版本**。
    """
    if not token:
        return None
    token = expand_home(token)
    if token.startswith('/'):
        return token
    for directory in (search_path or '').split(os.pathsep):
        if not directory:
            continue
        candidate = os.path.join(directory, token)
        if os.path.exists(candidate):
            return candidate
    return None


def unguarded_datetime_utc(text):
    """AST：找**没有**被 `try/except ImportError` 兜住的
    `from datetime import UTC` ⇒ 它要求 **Python 3.11+**。

    ⚠ 判据要问「有没有被兜住」：被兜住的 import 在 3.9 上是**好的**。
    """
    if not text:
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    guarded_lines = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Try):
            continue
        catches_import_error = any(
            isinstance(inner, ast.Name) and inner.id == 'ImportError'
            for handler in node.handlers
            for inner in ast.walk(handler))
        if not catches_import_error:
            continue
        for branch in node.body:
            for inner in ast.walk(branch):
                if hasattr(inner, 'lineno'):
                    guarded_lines.add(inner.lineno)
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.module != 'datetime':
            continue
        for alias in node.names:
            if alias.name == 'UTC' and node.lineno not in guarded_lines:
                hits.append({'line': node.lineno,
                             'requires': (3, 11),
                             'because': 'from datetime import UTC（模块级、无兜底）'})
    return hits


def expand_home(path):
    """把 `$HOME` / `${HOME}` / `~` 都展开成绝对路径。

    ⚠⚠⚥⚠⚣ **为什么必须有这一步（§5.108 的实测 —— 一处【假红】）**：
    ⚠ **cron 条目里的命令几乎都写成 `$HOME/Workspace/...`**
    ⇒ ⇒ ⚠ **`os.path.expanduser()` 只认【开头的 `~】】，不认 `$HOME`**（实测）
    ⇒ ⇒ ⚠ **⇒ 脚本明明在，探针却判「脚本找不到」** ⇒ ⇒ **假红**
    ⇒ ⇒ ⚠⚠ **假红比假绿更危险** —— ⚠ **它会把一条【本来就对】的声明刷成「腐了」**
    ⇒ ⇒ ⚠⚠⚥ **而「按机器刷声明」是带偏移的写操作** ⇒ ⇒ **刷上去就再也回不来了**
    ⇒ ⇒ ✅ **所以：先把尺子修对，再谈刷声明**。

    ⚠ **实测的现场（mini · 2026-10-26）**：3 条 kems-v3 的 cron 条目
    ⇒ **脚本全都在**（`kems-pipe-accept.py` / `kems-follow.py` / `kems-frontmatter.py`）
    ⇒ ⇒ ⚠ **但探针判 3 条 SCRIPT_MISSING** ⇒ ⇒ **把 `channel.statically_dead_entries`
    从声明的 0 报成实测 3** ⇒ ⇒ ⚠ **差点把一条对的声明刷成假读数**。
    """
    if not path:
        return path
    home = os.path.expanduser('~')
    out = path.replace('${HOME}', home).replace('$HOME', home)
    return os.path.expanduser(out)


def script_candidates(command, base):
    """一条命令里它会执行的脚本候选（含**没有扩展名**的）。

    ⚠ local-ops 的 `bin/todo-sync`、`bin/test-all` **没有扩展名** ——
    只认 `.py|.sh` 会把它们误报成「脚本找不到」。
    """
    found = []
    for candidate in RE_SCRIPT.findall(command or ''):
        full = expand_home(candidate)
        if not os.path.isabs(full):
            full = os.path.join(base, full)
        found.append(full)
    if not found:
        for token in re.findall(r'([^\s;&|)]+/[^\s;&|)]+)', command or ''):
            token = token.strip('"\'')
            if token.startswith('-') or '/' not in token:
                continue
            full = expand_home(token)
            if not os.path.isabs(full):
                full = os.path.join(base, full)
            found.append(full)
    return found


def self_provided_interpreter(command):
    """这条命令**自带**解释器（`uv run`）⇒ 不受 cron/launchd 的 PATH 影响。

    ⚠ 「解释器必须归位判」—— `uv run --directory … python -m …`
    用的是 uv 自带的解释器，**拿系统 python 去判它是判错的**。
    """
    return bool(re.search(r'\buv\s+run\b', command or ''))


def compile_under(executable, script_path):
    """用目标解释器**只编译**（不执行）脚本 ⇒ 判「语法版本够不够」。

    ⚠ `compile()` 不会跑模块级代码，**不会触发任何副作用**。
    """
    if not executable or not os.path.exists(executable):
        return None
    if not script_path or not os.path.exists(script_path):
        return None
    try:
        proc = _br.run_compat([executable, '-c', COMPILE_SNIPPET, script_path],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode == 0:
        return {'ok': True, 'detail': ''}
    stderr = (proc.stderr or '').strip().splitlines()
    return {'ok': False,
            'detail': next((line for line in stderr if 'Error' in line), '')} or {
                'ok': False, 'detail': ''}


# ── 数通道 ───────────────────────────────────────────────────────────────
def count_launchd(dirs):
    """逐个 launchd 目录数 plist，并数其中**带调度**的。"""
    result = {}
    for directory in dirs:
        if not directory or not os.path.isdir(directory):
            result[directory] = None
            continue
        total = 0
        scheduled = 0
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            result[directory] = None
            continue
        for name in names:
            if not name.endswith('.plist'):
                continue
            total += 1
            body = read_text(os.path.join(directory, name))
            if body and ('StartCalendarInterval' in body or 'StartInterval' in body):
                scheduled += 1
        result[directory] = {'total': total, 'scheduled': scheduled}
    return result


def count_bin(root):
    """bin 目录的**多种口径** —— 因为「812 个可执行脚本」这种说法
    必须能说清是哪种口径。"""
    out = {'all_files': None, 'scripts': None, 'py': None, 'sh': None,
           'executable': None, 'executable_scripts': None}
    if not root or not os.path.isdir(root):
        return out
    counts = {'all_files': 0, 'scripts': 0, 'py': 0, 'sh': 0,
              'executable': 0, 'executable_scripts': 0}
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(dirpath, name)
            counts['all_files'] += 1
            is_script = name.endswith('.py') or name.endswith('.sh')
            if is_script:
                counts['scripts'] += 1
            if name.endswith('.py'):
                counts['py'] += 1
            if name.endswith('.sh'):
                counts['sh'] += 1
            try:
                executable = os.access(full, os.X_OK)
            except OSError:
                executable = False
            if executable:
                counts['executable'] += 1
                if is_script:
                    counts['executable_scripts'] += 1
    out.update(counts)
    return out


def parse_crontab_entries(text):
    """crontab ⇒ [{schedule, command}]（跳过注释与空行）。"""
    entries = []
    for line in (text or '').splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        parts = stripped.split(None, 5)
        if len(parts) < 6:
            continue
        entries.append({'schedule': ' '.join(parts[:5]), 'command': parts[5]})
    return entries


def read_crontab():
    """读本机 crontab —— **只读**，没有 crontab 时返回空串而不是报错。"""
    try:
        proc = _br.run_compat(['crontab', '-l'], capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ''
    return proc.stdout or ''


def parse_launchd_jobs(launchd_dir):
    """扫 LaunchAgents ⇒ [{name, args, has_schedule, env_path}]。"""
    jobs = []
    if not launchd_dir or not os.path.isdir(launchd_dir):
        return jobs
    try:
        names = sorted(os.listdir(launchd_dir))
    except OSError:
        return jobs
    for name in names:
        if not name.endswith('.plist'):
            continue
        body = read_text(os.path.join(launchd_dir, name)) or ''
        args = re.findall(r'<string>([^<]*)</string>', body)
        env = {}
        env_block = re.search(r'<key>EnvironmentVariables</key>\s*<dict>(.*?)</dict>',
                               body, re.S)
        if env_block:
            for key, value in re.findall(
                    r'<key>([^<]+)</key>\s*<string>([^<]*)</string>', env_block.group(1)):
                env[key] = value
        jobs.append({
            'name': name,
            'args': args,
            'has_schedule': ('StartCalendarInterval' in body or 'StartInterval' in body),
            'env_path': env.get('PATH'),
        })
    return jobs


# ── 静态可达性 ───────────────────────────────────────────────────────────
def audit_cron_entry(entry, workspace, cron_path=CRON_PATH):
    """一条 crontab 条目 ⇒ 「它到底能不能真跑」。**不执行它**。"""
    command = entry['command']
    result = {
        'schedule': entry['schedule'],
        'command': command,
        'kind': 'cron',
        'script': None,
        'interpreter_token': None,
        'interpreter': None,
        'interpreter_version': None,
        'requires': None,
        'verdict': 'OK',
        'reason': '',
    }
    tokens = RE_PY_TOKEN.findall(command)
    if not tokens:
        result['verdict'] = 'NOT_A_PYTHON_JOB'
        result['reason'] = '这条不是 python 作业（make/uv/其它）'
        return result
    result['interpreter_token'] = tokens[0]
    if self_provided_interpreter(command):
        # uv run 自带解释器 ⇒ **不受 cron PATH 影响**，不拿系统 python 判它
        result['interpreter'] = '(uv 自带)'
        result['interpreter_version'] = None
        result['verdict'] = 'SELF_PROVIDED_INTERPRETER'
        result['reason'] = 'uv run 自带解释器 ⇒ 不受排程 PATH 影响'
        return result
    result['interpreter'] = resolve_interpreter(tokens[0], cron_path)
    result['interpreter_version'] = python_version(result['interpreter'])
    base = workspace
    cd_match = RE_CD_BASE.search(command)
    if cd_match:
        base = expand_home(cd_match.group(1))
    candidates = script_candidates(command, base)
    if not candidates:
        result['verdict'] = 'NOT_A_PYTHON_JOB'
        result['reason'] = '命令里没有可识别的脚本'
        return result
    script = next((item for item in candidates if os.path.exists(item)), None)
    if script is None:
        result['verdict'] = 'SCRIPT_MISSING'
        result['reason'] = '命令里引用的脚本找不到'
        return result
    result['script'] = script
    if not script.endswith('.py'):
        return result
    text = read_text(script)
    hits = unguarded_datetime_utc(text)
    if hits:
        result['requires'] = {'major': hits[0]['requires'][0],
                              'minor': hits[0]['requires'][1],
                              'because': hits[0]['because']}
        version = result['interpreter_version']
        if version and version < (hits[0]['requires'][0], hits[0]['requires'][1]):
            result['verdict'] = 'INTERPRETER_TOO_OLD'
            result['reason'] = ('cron 的 `%s` 解析到 `%s`（Python %d.%d），'
                                '而脚本需要 %d.%d（%s）'
                                % (result['interpreter_token'],
                                   result['interpreter'],
                                   version[0], version[1],
                                   hits[0]['requires'][0], hits[0]['requires'][1],
                                   hits[0]['because']))
            return result
    # ⚠ **语法层检查必须无条件跑**（推广规则第二十五版）——
    #   上一版这里被 `datetime.UTC` 判据**短路**了：
    #   没有 UTC 依赖的脚本会提前返回，于是 **`match` 语句这类
    #   「3.10+ 才有的语法」永远测不到** ⇒ 一整类失败被漏掉。
    compiled = compile_under(result['interpreter'], script)
    if compiled is not None and not compiled['ok']:
        result['verdict'] = 'SYNTAX_TOO_OLD'
        result['reason'] = compiled['detail'] or '目标解释器编译不过'
    return result


def audit_launchd_job(job, workspace):
    """一个 LaunchAgent ⇒ 「它到底能不能真跑」。"""
    result = {
        'schedule': job['name'],
        'command': ' '.join(job['args'])[:200],
        'kind': 'launchd',
        'script': None,
        'interpreter_token': None,
        'interpreter': None,
        'interpreter_version': None,
        'requires': None,
        'verdict': 'OK',
        'reason': '',
    }
    script = None
    interpreter = None
    for token in job['args']:
        if not isinstance(token, str):
            continue
        if token.endswith('.py'):
            script = token
        elif os.path.basename(token).startswith('python') and interpreter is None:
            interpreter = token
    if script is None:
        result['verdict'] = 'NOT_A_PYTHON_JOB'
        result['reason'] = '这个作业不是 python 作业'
        return result
    full = expand_home(script)
    if not os.path.isabs(full):
        full = os.path.join(workspace, full)
    if not os.path.exists(full):
        result['verdict'] = 'SCRIPT_MISSING'
        result['reason'] = 'plist 里的脚本找不到'
        return result
    result['script'] = full
    if not interpreter:
        return result
    result['interpreter_token'] = interpreter
    result['interpreter'] = resolve_interpreter(interpreter,
                                                job.get('env_path') or LAUNCHD_PATH)
    result['interpreter_version'] = python_version(result['interpreter'])
    hits = unguarded_datetime_utc(read_text(full))
    if hits:
        result['requires'] = {'major': hits[0]['requires'][0],
                              'minor': hits[0]['requires'][1],
                              'because': hits[0]['because']}
        version = result['interpreter_version']
        if version and version < (hits[0]['requires'][0], hits[0]['requires'][1]):
            result['verdict'] = 'INTERPRETER_TOO_OLD'
            result['reason'] = ('解释器 `%s`（Python %d.%d）低于脚本需要的 %d.%d'
                                % (result['interpreter'], version[0], version[1],
                                   hits[0]['requires'][0], hits[0]['requires'][1]))
            return result
    # ⚠ 语法层检查**无条件**跑（与 cron 侧同一条纪律）
    compiled = compile_under(result['interpreter'], full)
    if compiled is not None and not compiled['ok']:
        result['verdict'] = 'SYNTAX_TOO_OLD'
        result['reason'] = compiled['detail'] or '目标解释器编译不过'
    return result


def audit_reachability(workspace, crontab_text, launchd_dir,
                       cron_path=CRON_PATH, launchd_path=LAUNCHD_PATH):
    """全部排程条目 ⇒ 逐条静态判定，并给「活/死」两个口径的数。

    ⚠⚠⚠ **§5.52：两个搜索路径都**可注入** ———
    不注入的话，判定会**依赖这台机器的 `/usr/bin/python3` 是什么版本**：
    macOS 是 **3.9.6**（⇒ 判「太老」）· Ubuntu 是 **3.12**（⇒ 不判），
    ⇒ **同一条断言在两台机器上一个绿一个红** ⇒ **测的是机器，不是行为**。
    ⇒ 默认值不变 ⇒ **运行时行为零变化**。
    """
    entries = []
    for entry in parse_crontab_entries(crontab_text):
        entries.append(audit_cron_entry(entry, workspace, cron_path=cron_path))
    for job in parse_launchd_jobs(launchd_dir):
        if not job['has_schedule']:
            continue
        job = dict(job)
        job.setdefault('env_path', launchd_path)
        entries.append(audit_launchd_job(job, workspace))
    counts = {}
    for item in entries:
        counts[item['verdict']] = counts.get(item['verdict'], 0) + 1
    dead = [item for item in entries if item['verdict'] in
            ('INTERPRETER_TOO_OLD', 'SYNTAX_TOO_OLD', 'SCRIPT_MISSING')]
    return {
        'entries': entries,
        'entry_count': len(entries),
        'verdict_counts': counts,
        'statically_dead_count': len(dead),
        'statically_dead': dead,
        'alive_by_entry_count': len(entries),
        'alive_by_reachability': len(entries) - len(dead),
    }


# ── 口径对账 ─────────────────────────────────────────────────────────────
def parse_declared_channels(plan_text):
    """从方案 §7 的「通道数」行解析**声明值**。

    形如：`| **通道数** | ↓ | 38 launchd + 812 bin + 9 调度器 + … |`。

    ⚠ **必须锚定「首格就是通道数」那一行**（推广规则第二十四版）——
    方案里**多行**提到通道数（§5 的验收问题表里就有一行
    「❌ 没有（通道数 38 launchd + 812 bin）」），
    只按「含通道数」找会抓到**第一处**而不是**声明处**，
    于是会漏掉「9 调度器」这个分项。
    """
    if not plan_text:
        return None
    for line in plan_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith('|'):
            continue
        cells = [cell.strip() for cell in stripped.strip('|').split('|')]
        if len(cells) < 3:
            continue
        if cells[0].replace('**', '').strip() != '通道数':
            continue
        target = cells[2]
        found = {}
        for number, label in RE_DECLARED_CHANNEL.findall(target):
            found[label] = int(number)
        if found:
            return {'declared': found, 'raw': target}
    return None


def reconcile_criterion(declared, measured, reachability):
    """声明的三个分项，与实测逐项对 —— 判「这个闭合标志能不能被客观验证」。"""
    out = {
        'readable': bool(declared),
        'declared': declared,
        'items': [],
        'reproducible': None,
        'verdict': 'UNKNOWN',
        'detail': '',
    }
    if not declared:
        out['detail'] = '方案里找不到「通道数」声明行 ⇒ 不可判'
        return out
    numbers = declared['declared']
    launchd = measured.get('launchd') or {}
    user_agents = launchd.get(measured.get('launchd_user_key')) or {}
    bin_counts = measured.get('bin') or {}
    checks = []
    if 'launchd' in numbers:
        candidates = {key: value['total'] for key, value in launchd.items()
                      if value}
        checks.append({
            'item': 'launchd',
            'declared': numbers['launchd'],
            'measured_candidates': candidates,
            'reproducible': numbers['launchd'] in candidates.values(),
        })
    if 'bin' in numbers:
        candidates = {key: value for key, value in bin_counts.items()
                      if isinstance(value, int)}
        checks.append({
            'item': 'bin',
            'declared': numbers['bin'],
            'measured_candidates': candidates,
            'reproducible': numbers['bin'] in candidates.values(),
        })
    if '调度器' in numbers:
        candidates = {
            'cron_entries': reachability.get('cron_entries'),
            'launchd_scheduled': reachability.get('launchd_scheduled'),
            'launchd_all': (measured.get('launchd_user_total')
                            + measured.get('launchd_system_total')),
            'cron_plus_launchd_scheduled': (
                (reachability.get('cron_entries') or 0)
                + (reachability.get('launchd_scheduled') or 0)),
        }
        candidates = {k: v for k, v in candidates.items() if isinstance(v, int)}
        checks.append({
            'item': '调度器',
            'declared': numbers['调度器'],
            'measured_candidates': candidates,
            'reproducible': numbers['调度器'] in candidates.values(),
        })
    out['items'] = checks
    broken = [item['item'] for item in checks if not item['reproducible']]
    out['reproducible'] = not broken
    if broken:
        out['verdict'] = 'NOT_REPRODUCIBLE'
        out['detail'] = ('声明的 %s **在任何实测口径下都对不上** ⇒ '
                         '「通道数下降」这个闭合标志**不可机检**'
                         % ' / '.join(broken))
    else:
        out['verdict'] = 'REPRODUCIBLE'
        out['detail'] = '三个分项都能在某个口径下复现'
    return out


# ── 主流程 ───────────────────────────────────────────────────────────────
def build_report(workspace=None, plan_path=None, launchd_dir=None,
                 bin_root=None, crontab_text=None):
    workspace = os.path.expanduser(workspace or os.path.join('~', 'Workspace'))
    launchd_dirs = [
        os.path.join(os.path.expanduser('~'), 'Library', 'LaunchAgents'),
        '/Library/LaunchAgents',
        '/Library/LaunchDaemons',
        os.path.join(os.path.expanduser('~'), 'Library', 'LaunchDaemons'),
    ]
    if launchd_dir:
        launchd_dirs = [launchd_dir]
    plan_text = read_text(plan_path)
    if crontab_text is None:
        crontab_text = read_crontab()
    bin_root = bin_root or os.path.join(workspace, 'bin')

    launchd = count_launchd(launchd_dirs)
    bin_counts = count_bin(bin_root)
    reach = audit_reachability(workspace, crontab_text, launchd_dirs[0])

    cron_entries = len(parse_crontab_entries(crontab_text))
    launchd_scheduled = sum(1 for job in parse_launchd_jobs(launchd_dirs[0])
                             if job['has_schedule'])
    measured = {
        'launchd': launchd,
        'launchd_user_key': launchd_dirs[0],
        'launchd_user_total': (launchd.get(launchd_dirs[0]) or {}).get('total') or 0,
        'launchd_system_total': sum(
            (launchd.get(d) or {}).get('total') or 0
            for d in launchd_dirs[1:]),
        'bin': bin_counts,
    }
    reach['cron_entries'] = cron_entries
    reach['launchd_scheduled'] = launchd_scheduled

    declared = parse_declared_channels(plan_text)
    criterion = reconcile_criterion(declared, measured, reach)

    report = {
        'inventory': {
            'launchd': launchd,
            'bin': bin_counts,
            'cron_entries': cron_entries,
            'launchd_scheduled': launchd_scheduled,
            'schedule_entries_total': cron_entries + launchd_scheduled,
        },
        'reachability': reach,
        'criterion': criterion,
        'meta': {
            # ⚠⚠⚠ **§5.62 订正**：这个键此前装的是 **`os.uname().nodename`** ——
            #   而 `measured_from` 在**文档机检**里是**日期**
            #   （`MEASURED_FROM_RE` 要它后头跟 `\d{4}-\d{2}-\d{2}`）
            #   ⇒ **同名不同义** ⇒ 谁按时间戳消费，谁就拿到一个主机名。
            #   ⇒ ⇒ **这里改回本义**（测量时刻）；**「哪台机器」归 `machine_id`**。
            'measured_from': measured_from(),
            'machine_id': machine_id(),
            'workspace': workspace,
            'bin_root': bin_root,
            'launchd_dirs': launchd_dirs,
            'plan_path': plan_path,
        },
    }
    return report


def declared_section(data, plan_path=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠▣⚠▣ **§5.86：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥⚠▣⚠▣ **为什么这里不用新加 `--plan-doc`** ——
    ⚠ **本探针本来就在读方案文档**（§4.9 的「声明的通道数」）
    ⇒ ⇒ ⚠ **同一份文档、同一个 `--plan`** ⇒ ⇒ ✅ **零新增读取**
    ⇒ ⇒ 📌 **能复用就别新开一个口子**（否则两个参数指向两份文档 ⇒ 又是一处分叉）
    """
    return _dvm.declared_vs_measured(
        {'reachability': data.get('reachability') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


def render(data):
    lines = ['治理层只读探针 —— 环 II 闭合标志「bin 与调度入口数下降」今天能验证吗',
             '=' * 66]
    inventory = data.get('inventory') or {}
    if inventory:
        lines.append('  通道数（**每种口径都报一遍**）：')
        for directory, value in (inventory.get('launchd') or {}).items():
            if not value:
                lines.append('    · %-44s **读不到**' % directory)
                continue
            lines.append('    · %-44s 共 %s · 带调度 %s' % (
                directory, value['total'], value['scheduled']))
        bin_counts = inventory.get('bin') or {}
        if bin_counts.get('all_files') is not None:
            lines.append('    · bin 目录 %s：全部文件 %s · py/sh %s · py %s · sh %s · '
                         '带可执行位 %s（其中 py/sh %s）' % (
                             (data.get('meta') or {}).get('bin_root', '?'),
                             bin_counts['all_files'], bin_counts['scripts'],
                             bin_counts['py'], bin_counts['sh'],
                             bin_counts['executable'],
                             bin_counts['executable_scripts']))
        lines.append('    · 排程条目：crontab **%s** · launchd 带调度 **%s** · '
                     '合计 **%s**' % (
                         inventory.get('cron_entries'),
                         inventory.get('launchd_scheduled'),
                         inventory.get('schedule_entries_total')))
    reach = data.get('reachability') or {}
    if reach:
        lines.append('  活通道普查: 排程条目 **%s** · 静态可达 **%s** · '
                     '**静态不可达 %s**' % (
                         reach.get('entry_count'), reach.get('alive_by_reachability'),
                         reach.get('statically_dead_count')))
        for key, value in sorted((reach.get('verdict_counts') or {}).items()):
            lines.append('    · %-24s %s' % (key, value))
        for item in (reach.get('statically_dead') or [])[:8]:
            lines.append('    ✗ [%s] %s' % (item.get('schedule'),
                                           (item.get('reason') or '')[:110]))
            if item.get('script'):
                lines.append('      %s' % item['script'])
    criterion = data.get('criterion') or {}
    if criterion:
        lines.append('  口径对账: 判定 **%s**' % criterion.get('verdict'))
        for item in criterion.get('items') or []:
            lines.append('    · %s：声明 %s · 可复现=%s' % (
                item.get('item'), item.get('declared'), item.get('reproducible')))
            for key, value in sorted((item.get('measured_candidates') or {}).items()):
                lines.append('        %-32s %s' % (key, value))
        if criterion.get('detail'):
            lines.append('    %s' % criterion.get('detail'))
    # ⚠⚠⚥⚠▣⚠▣ **§5.86：第 14 面的报告段**（⚠ **用共享渲染，那一份字节**）
    dm = data.get('declared_vs_measured') or {}
    if dm:
        lines.append('  方案声明 vs 本机读数（§5.86）:')
        lines.extend(_dvm.render_declared_section(dm))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='治理层只读探针（§4.9 环 II 闭合标志「通道数下降」）')
    parser.add_argument('--mode', default='all',
                        choices=['inventory', 'reachability', 'criterion', 'all'])
    parser.add_argument('--workspace', default=None,
                        help='omostation 工作区根（默认 ~/Workspace）')
    parser.add_argument('--plan', default=None,
                        help='方案文档路径（用来读声明的通道数）')
    parser.add_argument('--bin-root', default=None, help='bin 目录路径')
    parser.add_argument('--launchd-dir', default=None, help='launchd 目录')
    parser.add_argument('--crontab-file', default=None,
                        help='crontab 文本文件（不给就读本机 crontab）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    plan = args.plan or os.path.join(
        here, 'docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md')
    crontab_text = None
    if args.crontab_file:
        crontab_text = read_text(args.crontab_file)
        if crontab_text is None:
            print('读不到 crontab 文件: %s' % args.crontab_file, file=sys.stderr)
            return 1

    report = build_report(workspace=args.workspace, plan_path=plan,
                          launchd_dir=args.launchd_dir, bin_root=args.bin_root,
                          crontab_text=crontab_text)
    if args.mode != 'all':
        report = {args.mode: report.get(args.mode), 'meta': report.get('meta')}
    # ⚠⚠⚥⚠▣⚠▣ **§5.86：第 14 面接上** ——
    #   ⚠ **声明漂移【只进报告层、不进退出码】**（§5.85 决定 ③）
    #   ⇒ ⇒ ⚠ **CI 上的读数必然与本机不同 ⇒ 拿它当判据就是恒红**
    report['declared_vs_measured'] = declared_section(report, plan)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    report['provenance'] = provenance()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())

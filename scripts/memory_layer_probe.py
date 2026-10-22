#!/usr/bin/env python3
"""记忆层只读探针：知识摄入边界 ＋ 记忆台账跨机对照。

两个模式（对应全局方案 v2 的 W0-6）：

  --mode ingest     知识摄入边界：哪些组件在读 `~/Documents`、覆盖了哪些 `@域`、
                    其中哪些属于单位域（`unit-restricted`）与家庭域（`home-private`）。
  --mode inventory  台账跨机对照：`docs/MEMORY-INVENTORY.md` 声明的每条路径，
                    在**本机**是否存在、实测体量多少。
  --mode all        两个都跑（默认）。

**只读**：本脚本不写任何文件、不改任何配置、不触碰记忆面、不调用任何索引或服务。
**无 PyYAML 依赖**：域注册表用极简行解析器读 —— PyYAML 只装在 user site-packages，
换机器就没了，依赖它的闸门在 CI 上永远不可能阻断（本仓既有教训，见
`docs/MEMORY-INVENTORY.md` §8「静默零 ④」）。

用法：
    python3 scripts/memory_layer_probe.py --mode ingest
    python3 scripts/memory_layer_probe.py --mode inventory
    python3 scripts/memory_layer_probe.py --mode all --json
    python3 scripts/memory_layer_probe.py --mode ingest --fail-on-unit-exposure   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；2 = 仅当 `--fail-on-unit-exposure`
且检出单位域资料落在个人检索层覆盖范围内。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import socket
import sys

# 四级分级取自本仓 docs/TASK-PROTOCOL.md §4（协议层对 unit-restricted / home-private 拒收）。
DATA_CLASSES = ('public', 'internal', 'unit-restricted', 'home-private')

DEFAULT_REGISTRY_RELPATH = os.path.join('@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')

# 路径反引号（台账里路径一律用反引号包裹）
BACKTICK_PATH_RE = re.compile(r'`(~[^`]+)`')
# 任意反引号片段（用于把「相对片段」接回上一个绝对路径）
BACKTICK_ANY_RE = re.compile(r'`([^`]+)`')
# 台账里的「订正/对照」段落自带路径（如整树根 ~/Documents），会把对照结果混进「台账声明」，
# 形成自指污染。台账在该段落前放一行标记，探针读到即停止收集。
PROBE_IGNORE_MARKER = 'memory-layer-probe: ignore-below'
# 体量字面量
SIZE_RE = re.compile(r'(\d[\d.,]*)\s*(B|KB|MB|GB|TB|KiB|MiB|GiB|TiB)\b')
# 单元格里的数字与单位（用于复合体量）
NUMBER_RE = re.compile(r'\d[\d.,]*')
UNIT_RE = re.compile(r'\b([KMGT]i?B|B)\b')
# 域注册表行
MANIFEST_ID_RE = re.compile(r'^-\s+id:\s*(\S+)\s*$')
MANIFEST_PATH_RE = re.compile(r'^path:\s*(\S+)\s*$')

SIZE_UNITS = {
    'B': 1, 'KB': 1024, 'MB': 1024 ** 2, 'GB': 1024 ** 3, 'TB': 1024 ** 4,
    'KiB': 1024, 'MiB': 1024 ** 2, 'GiB': 1024 ** 3, 'TiB': 1024 ** 4,
}


# --------------------------------------------------------------------------
# 域 → data_class
# --------------------------------------------------------------------------
def classify_domain(domain_id, manifest_path):
    """域 → data_class。规则显式、可审计、随输出打印。

    域清单（各域 `DOMAIN.yaml`）只有域级统一的 `default_sensitivity`，**区分不出**
    单位域与家庭域；因此判据取自域注册表的 id 前缀与路径：

      · id 以 ``work-`` 开头 或 path 含 ``@工作文档`` → ``unit-restricted``
      · id 为 ``family``      或 path 含 ``@家庭生活`` → ``home-private``
      · 其余                                             → ``internal``

    这是本脚本内的**探针规则**，不是新裁决；真正的裁决仍在上层方案
    （`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §3.1 第 6 条，待用户点头）。
    """
    path = manifest_path or ''
    if (domain_id or '').startswith('work-') or '@工作文档' in path:
        return 'unit-restricted'
    if (domain_id or '') == 'family' or '@家庭生活' in path:
        return 'home-private'
    return 'internal'


CLASSIFY_RULE_TEXT = (
    'id 以 "work-" 开头或 path 含 "@工作文档" → unit-restricted；'
    'id 为 "family" 或 path 含 "@家庭生活" → home-private；其余 → internal'
)


# --------------------------------------------------------------------------
# 体量测量（只读）
# --------------------------------------------------------------------------
def measure_path(path):
    """返回 (存在?, 文件数, 字节数)。只读；符号链接不跟随，避免重复计数。"""
    if not os.path.exists(path):
        return False, 0, 0
    if os.path.isfile(path):
        try:
            return True, 1, os.path.getsize(path)
        except OSError:
            return True, 1, 0
    files = 0
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path, followlinks=False):
        for name in filenames:
            files += 1
            try:
                total += os.lstat(os.path.join(dirpath, name)).st_size
            except OSError:
                continue
    return True, files, total


def human_bytes(num):
    if num is None:
        return '—'
    step = float(num)
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB'):
        if step < 1024 or unit == 'TiB':
            if unit == 'B':
                return '%d B' % int(step)
            return '%.1f %s' % (step, unit)
        step /= 1024
    return '%d B' % num


def parse_size_literal(text):
    """'8.8 GB' → 字节数；'—' / 解析不出 → None。"""
    if not text:
        return None
    m = SIZE_RE.search(text)
    if not m:
        return None
    try:
        value = float(m.group(1).replace(',', ''))
    except ValueError:
        return None
    unit = m.group(2)
    return int(value * SIZE_UNITS.get(unit, 1))


# --------------------------------------------------------------------------
# 域注册表（极简行解析，不依赖 PyYAML）
# --------------------------------------------------------------------------
def parse_domain_registry(text):
    """从 L4-DOMAIN-REGISTRY.yaml 抽出 manifests 的 (id, path) 对。

    只读 `manifests:` 块内的 `- id:` / `path:` 两类行；其余内容（含注释）忽略。
    故意**不**做通用 YAML 解析：解析器差异会让「静默零」变成「静默错」。
    """
    entries = []
    in_manifests = False
    current = None
    for raw in text.split('\n'):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        if not in_manifests:
            if raw.rstrip() == 'manifests:':
                in_manifests = True
            continue
        # manifests 块结束：出现无缩进的非列表行
        if raw[:1] not in (' ', '\t') and not raw.lstrip().startswith('-'):
            break
        stripped = raw.strip()
        m = MANIFEST_ID_RE.match(stripped)
        if m:
            current = {'id': m.group(1), 'path': None}
            entries.append(current)
            continue
        m = MANIFEST_PATH_RE.match(stripped)
        if m and current is not None:
            current['path'] = m.group(1)
    return entries


def resolve_domain_dir(registry_path, manifest_path):
    """manifest 的 path 相对**注册表文件所在目录**解析；去掉末级 DOMAIN.yaml。"""
    if not manifest_path:
        return None
    base = os.path.dirname(os.path.abspath(registry_path))
    resolved = os.path.normpath(os.path.join(base, manifest_path))
    if os.path.basename(resolved) == 'DOMAIN.yaml':
        resolved = os.path.dirname(resolved)
    return resolved


# --------------------------------------------------------------------------
# 摄入根解析
# --------------------------------------------------------------------------
def read_claude_mcp_env(claude_json_path):
    """读 ~/.claude.json 的 mcpServers.<name>.env。读不到就返回 {}（不报错）。"""
    if not claude_json_path or not os.path.isfile(claude_json_path):
        return {}
    try:
        with open(claude_json_path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    servers = data.get('mcpServers') or {}
    envs = {}
    for name, spec in servers.items():
        if isinstance(spec, dict) and isinstance(spec.get('env'), dict):
            envs[name] = dict(spec['env'])
    return envs


def resolve_ingest_roots(mcp_envs, environ):
    """解析「谁在读 ~/Documents」。每个根都带来源说明，便于审计。

    `KOS_HOME` 是**索引 home**（不是摄入根），单列，避免与摄入根混为一谈。
    """
    roots = []

    kos_l4 = environ.get('KOS_L4_ROOT')
    if kos_l4:
        kos_source = 'env:KOS_L4_ROOT'
    else:
        kos_l4 = os.path.join(os.path.expanduser('~'), 'Documents')
        kos_source = 'KOS 包默认值 Path.home()/"Documents"（未设 KOS_L4_ROOT）'
    roots.append({
        'id': 'kos.l4_root',
        'consumer': 'KOS 索引',
        'root': os.path.abspath(os.path.expanduser(kos_l4)),
        'source': kos_source,
    })

    cockpit_env = mcp_envs.get('cockpit') or {}
    cockpit_root = cockpit_env.get('L4_DOCUMENTS_ROOT')
    if cockpit_root:
        roots.append({
            'id': 'cockpit.l4_documents_root',
            'consumer': 'cockpit MCP',
            'root': os.path.abspath(os.path.expanduser(cockpit_root)),
            'source': '~/.claude.json → mcpServers.cockpit.env.L4_DOCUMENTS_ROOT',
        })

    kos_home = (mcp_envs.get('kos') or {}).get('KOS_HOME')
    index_homes = []
    if kos_home:
        index_homes.append({
            'id': 'kos.home',
            'consumer': 'KOS MCP',
            'path': os.path.abspath(os.path.expanduser(kos_home)),
            'source': '~/.claude.json → mcpServers.kos.env.KOS_HOME',
        })
    return roots, index_homes


def is_under(root, path):
    """path 是否位于 root 之下（按路径分量比较，不做字符串前缀的误判）。"""
    if not root or not path:
        return False
    try:
        root_abs = os.path.abspath(root)
        path_abs = os.path.abspath(path)
        return os.path.commonpath([root_abs, path_abs]) == root_abs
    except ValueError:
        return False


def dedupe_nested(domains):
    """把被父域包含的子域剔出来，避免体量重复计数。

    域注册表里 `work-docs`（`@工作文档`）**包含** `work-weijian` / `work-guozhuan` /
    `work-liyongke` / `work-contracts` 四个子域。直接相加会把单位域暴露体量算大一倍
    （19 GiB 的父域 + 19 GiB 的子域 = 38 GiB），这是**聚合口径错误**，不是事实。

    返回 (计入总量的域, 被判定为嵌套的域)。按路径长度升序处理，父域必然先于子域。
    """
    kept = []
    nested = []
    for domain in sorted(domains, key=lambda d: (len(d.get('dir') or ''), d.get('id') or '')):
        parent_kept = False
        for candidate in kept:
            if candidate.get('dir') and domain.get('dir') \
                    and is_under(candidate['dir'], domain['dir']):
                parent_kept = True
                break
        if parent_kept:
            nested.append(domain)
        else:
            kept.append(domain)
    return kept, nested


# --------------------------------------------------------------------------
# ingest 模式
# --------------------------------------------------------------------------
def build_ingest_report(registry_path, mcp_envs, environ, with_sizes=True):
    """产出摄入边界报告。"""
    report = {
        'registry': registry_path,
        'registry_found': bool(registry_path and os.path.isfile(registry_path)),
        'roots': [],
        'index_homes': [],
        'domains': [],
        'classification_rule': CLASSIFY_RULE_TEXT,
        'data_class_taxonomy': 'docs/TASK-PROTOCOL.md §4（public/internal/unit-restricted/home-private）',
    }

    roots, index_homes = resolve_ingest_roots(mcp_envs, environ)
    report['roots'] = roots
    report['index_homes'] = index_homes

    domains = []
    if report['registry_found']:
        try:
            with open(registry_path, 'r', encoding='utf-8') as handle:
                text = handle.read()
        except OSError:
            text = ''
        for entry in parse_domain_registry(text):
            domain_dir = resolve_domain_dir(registry_path, entry['path'])
            data_class = classify_domain(entry['id'], entry['path'])
            row = {
                'id': entry['id'],
                'manifest_path': entry['path'],
                'dir': domain_dir,
                'data_class': data_class,
                'exists': bool(domain_dir and os.path.isdir(domain_dir)),
                'covered_by': [],
                'files': None,
                'bytes': None,
            }
            for root in roots:
                if domain_dir and is_under(root['root'], domain_dir):
                    row['covered_by'].append(root['id'])
            if with_sizes and row['exists']:
                _exists, files, total = measure_path(domain_dir)
                row['files'] = files
                row['bytes'] = total
            domains.append(row)
    report['domains'] = domains

    unit_rows = [d for d in domains if d['data_class'] == 'unit-restricted' and d['covered_by']]
    home_rows = [d for d in domains if d['data_class'] == 'home-private' and d['covered_by']]
    unit_kept, unit_nested = dedupe_nested(unit_rows)
    home_kept, home_nested = dedupe_nested(home_rows)
    for domain in unit_nested + home_nested:
        domain['nested_in'] = True
    for domain in unit_kept + home_kept:
        domain.setdefault('nested_in', False)
    report['exposure'] = {
        'unit_restricted_domains': [d['id'] for d in unit_kept],
        'unit_restricted_nested_domains': [d['id'] for d in unit_nested],
        'unit_restricted_files': sum(d['files'] or 0 for d in unit_kept),
        'unit_restricted_bytes': sum(d['bytes'] or 0 for d in unit_kept),
        'home_private_domains': [d['id'] for d in home_kept],
        'home_private_nested_domains': [d['id'] for d in home_nested],
        'home_private_files': sum(d['files'] or 0 for d in home_kept),
        'home_private_bytes': sum(d['bytes'] or 0 for d in home_kept),
    }
    report['unit_exposed'] = bool(unit_kept)
    return report


# --------------------------------------------------------------------------
# inventory 模式：台账跨机对照
# --------------------------------------------------------------------------
RANGE_SIZE_RE = re.compile(
    r'(\d[\d.,]*)\s*[–—~-]\s*(\d[\d.,]*)\s*([KMGT]i?B|B)\b')


def parse_compound_sizes(text):
    """从体量单元格里取出**有序**的 (值, 单位) 列表。

    支持四种真实写法：
      '8.8 GB'             → [(8.8, 'GB')]
      '8.1 GB · 222 MB'    → [(8.1, 'GB'), (222, 'MB')]
      '1.9 + 1.1 + 0.2 GB' → [(1.9,'GB'), (1.1,'GB'), (0.2,'GB')]  （末尾单位适用于全部）
      '20–28 KB'           → [(28,'KB')]                            （区间取上界，更保守）
    """
    if not text:
        return []
    pairs = []
    # 先摘掉区间写法（'20–28 KB' 是一个测量值，不是两个值）
    residual = []
    cursor = 0
    for match in RANGE_SIZE_RE.finditer(text):
        residual.append(text[cursor:match.start()])
        try:
            low = float(match.group(1).replace(',', ''))
            high = float(match.group(2).replace(',', ''))
        except ValueError:
            low = high = 0.0
        pairs.append((max(low, high), match.group(3)))
        cursor = match.end()
    residual.append(text[cursor:])
    rest = ''.join(residual)

    numbers = []
    for m in NUMBER_RE.finditer(rest):
        try:
            numbers.append((float(m.group(0).replace(',', '')), m.start()))
        except ValueError:
            continue
    if not numbers:
        return pairs
    units = [(m.group(1), m.start()) for m in UNIT_RE.finditer(rest)]
    if len(units) == len(numbers):
        parsed = [(numbers[i][0], units[i][0]) for i in range(len(numbers))]
    elif len(units) == 1:
        parsed = [(value, units[0][0]) for value, _pos in numbers]
    elif units:
        parsed = []
        for value, pos in numbers:
            unit = None
            for uname, upos in units:
                if upos >= pos:
                    unit = uname
                    break
            if unit is None:
                unit = units[-1][0]
            parsed.append((value, unit))
    else:
        parsed = [(value, None) for value, _pos in numbers]
    return pairs + parsed


def sizes_to_bytes(sizes):
    """有序 (值, 单位) → 字节列表；单位缺失时跳过。"""
    out = []
    for value, unit in sizes or []:
        factor = SIZE_UNITS.get(unit)
        if factor is None:
            continue
        out.append(int(value * factor))
    return out


def _cell_path_tokens(cell):
    """从单元格取出路径 token（出现顺序）。

    台账里的路径写法有三种前缀，分别处理：

    · ``~/...``        —— 绝对家目录路径，直接收
    · ``.codex/...``  —— **省略了 ``~/`` 的家目录简写**（台账里成片出现，
      §5 还专门订正过同一处混淆），展开成 ``~/.codex/...``
    · ``archived_sessions`` / ``vectors/entities.lance`` —— 相对片段，
      按「上一个 token 的**父目录**」补全（台账里成对出现的写法）

    含 `://` 的（如 `bos://memory/mos/*`）不是文件路径，跳过。
    """
    tokens = []
    for fragment in re.split(r'[·+]', cell):
        for token in BACKTICK_ANY_RE.findall(fragment):
            if '://' in token:
                continue
            if token.startswith('~'):
                tokens.append(token)
            elif token.startswith('.'):
                # 省略 ~/ 的家目录简写：`.codex/...` → `~/.codex/...`
                suffix = token[2:] if token.startswith('./') else token
                tokens.append('~/' + suffix)
            elif tokens and tokens[-1].startswith('~'):
                # 相对片段：接在上一个路径的父目录下
                parent = os.path.dirname(tokens[-1])
                tokens.append(os.path.join(parent, token))
    return tokens


def parse_ledger(ledger_text):
    """从台账 markdown 里抽出 (路径, 声明体量) 对。

    台账的体量写在表格单元格里，形状随章节不同（§1 是第 3 列、§2 是第 2 列），
    因此统一用「路径单元之后的**第一个**含体量的单元」作为声明值；
    该单元里若有多个体量（`8.1 GB · 222 MB`），按**出现顺序**与同格的多个路径一一对应，
    对应不上时判为「歧义」而不是猜。
    """
    rows = []
    seen = set()
    stopped_at_marker = None
    for line in ledger_text.split('\n'):
        if PROBE_IGNORE_MARKER in line:
            stopped_at_marker = line.strip()
            break
        is_row = line.lstrip().startswith('|')
        if is_row:
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
        else:
            cells = [line]

        for index, cell in enumerate(cells):
            tokens = _cell_path_tokens(cell)
            if not tokens:
                continue
            declared = None
            if is_row:
                for follower in cells[index + 1:]:
                    sizes = sizes_to_bytes(parse_compound_sizes(follower))
                    if sizes:
                        declared = sizes
                        break
                    if follower in ('—', '-', ''):
                        declared = []
                        break
            if declared is None:
                per_path = [None] * len(tokens)
            elif len(declared) == len(tokens):
                per_path = list(declared)
            elif len(declared) == 1:
                per_path = [declared[0]] * len(tokens)
            else:
                per_path = [None] * len(tokens)

            for token, value in zip(tokens, per_path):
                if token in seen:
                    continue
                seen.add(token)
                rows.append({'path': token, 'declared_bytes': value})
    return rows, stopped_at_marker


def normalise_ledger_path(path):
    """归一化台账路径，返回可解析的绝对路径列表（0 / 1 / 多个）。

    · 含 `…` / `<` / `>` 的是占位写法，无法解析 → []
    · 含 `*` 的按 glob 展开 → 可能 0 条或多条
    """
    if any(token in path for token in ('…', '<', '>')):
        return []
    cleaned = path.rstrip('/')
    if not cleaned.startswith('~'):
        return []
    if '*' in cleaned:
        pattern = os.path.expanduser(cleaned)
        return sorted(os.path.abspath(p) for p in glob.glob(pattern))
    return [os.path.abspath(os.path.expanduser(cleaned))]


def build_inventory_report(ledger_path, with_sizes=True):
    """产出台账跨机对照报告。

    统计口径：**按台账声明的路径**（组）算，而不是按 glob 展开后的条目算 ——
    否则 `~/.qwen/*` 命中 20 个条目会把「命中率」算虚高，掩盖「台账描述的不是本机」这个事实。
    """
    report = {
        'ledger': ledger_path,
        'ledger_found': bool(ledger_path and os.path.isfile(ledger_path)),
        'groups': [],
        'host': {
            'hostname': socket.gethostname(),
            'platform': platform.platform(),
            'machine': platform.machine(),
        },
    }
    if not report['ledger_found']:
        report['summary'] = {
            'paths_total': 0, 'resolvable': 0, 'present': 0, 'partial': 0,
            'missing': 0, 'unresolvable': 0, 'present_ratio': None,
        }
        return report

    with open(ledger_path, 'r', encoding='utf-8') as handle:
        text = handle.read()

    groups = []
    parsed_rows, stopped_at_marker = parse_ledger(text)
    report['stopped_at_marker'] = stopped_at_marker
    seen_resolved = {}
    for entry in parsed_rows:
        path = entry['path']
        resolved_list = normalise_ledger_path(path)
        # 同一实体可能被台账用不同写法重复声明（`~/.claude-mem` 与 `~/.claude-mem/`），
        # 按解析后的绝对路径去重，否则体量会被重复计入。
        key = tuple(resolved_list) if resolved_list else ('\x00unresolvable:%s' % path,)
        if key in seen_resolved:
            continue
        seen_resolved[key] = True
        group = {
            'path': path,
            'declared_bytes': entry['declared_bytes'],
            'resolved': resolved_list,
            'present_count': 0,
            'missing_count': 0,
            'files': None,
            'bytes': None,
            'status': 'unresolvable',
        }
        if resolved_list:
            total_files = 0
            total_bytes = 0
            for resolved in resolved_list:
                if os.path.exists(resolved):
                    group['present_count'] += 1
                    if with_sizes:
                        _exists, files, total = measure_path(resolved)
                        total_files += files
                        total_bytes += total
                else:
                    group['missing_count'] += 1
            group['files'] = total_files if with_sizes else None
            group['bytes'] = total_bytes if with_sizes else None
            if group['present_count'] == 0:
                group['status'] = 'missing'
            elif group['missing_count'] == 0:
                group['status'] = 'present'
            else:
                group['status'] = 'partial'
        groups.append(group)
    report['groups'] = groups

    resolvable = [g for g in groups if g['status'] != 'unresolvable']
    present = [g for g in resolvable if g['status'] == 'present']
    partial = [g for g in resolvable if g['status'] == 'partial']
    missing = [g for g in resolvable if g['status'] == 'missing']
    declared_total = sum(g['declared_bytes'] or 0 for g in resolvable)
    measured_total = sum(g['bytes'] or 0 for g in present + partial)
    report['summary'] = {
        'paths_total': len(groups),
        'resolvable': len(resolvable),
        'present': len(present),
        'partial': len(partial),
        'missing': len(missing),
        'unresolvable': len(groups) - len(resolvable),
        'present_ratio': (len(present) / len(resolvable)) if resolvable else None,
        'declared_bytes_total': declared_total,
        'measured_bytes_total': measured_total,
        'volume_ratio': (measured_total / declared_total) if declared_total else None,
        'declared_paths_with_volume': sum(1 for g in resolvable if g['declared_bytes']),
        'sizes_computed': bool(with_sizes),
    }
    report['groups'] = sorted(groups, key=lambda g: (
        g['status'] not in ('missing',), g['status'] == 'partial', g['path']))
    return report


# --------------------------------------------------------------------------
# 输出
# --------------------------------------------------------------------------
def print_ingest(report):
    print('=' * 78)
    print('知识摄入边界（只读探针）')
    print('=' * 78)
    print('规则：%s' % report['classification_rule'])
    print('分级来源：%s' % report['data_class_taxonomy'])
    print()
    print('— 摄入根（谁在读 ~/Documents）—')
    for root in report['roots']:
        exists = os.path.isdir(root['root'])
        print('  [%s] %-28s %s' % ('有' if exists else '无', root['id'], root['root']))
        print('        消费者=%s ｜ 来源=%s' % (root['consumer'], root['source']))
    if report['index_homes']:
        print('— 索引 home（不是摄入根，单列避免混淆）—')
        for home in report['index_homes']:
            exists = os.path.isdir(home['path'])
            print('  [%s] %-28s %s' % ('有' if exists else '无', home['id'], home['path']))
    print()
    if not report['registry_found']:
        print('! 未找到域注册表：%s' % report['registry'])
        return
    print('— 域覆盖情况 —')
    print('  %-18s %-16s %-8s %-12s %-6s %s' % (
        '域 id', 'data_class', '存在', '体量', '嵌套', '被哪些根覆盖'))
    for row in report['domains']:
        size = human_bytes(row['bytes']) if row['bytes'] is not None else '—'
        covered = ','.join(row['covered_by']) if row['covered_by'] else '—'
        print('  %-18s %-16s %-8s %-12s %-6s %s' % (
            row['id'], row['data_class'],
            '是' if row['exists'] else '否', size,
            '是' if row.get('nested_in') else '否', covered))
    print()
    exposure = report['exposure']
    print('— 暴露汇总（嵌套子域已去重，避免重复计数）—')
    print('  单位域（unit-restricted）落在覆盖范围内：%d 个域 ｜ %s ｜ %s 文件' % (
        len(exposure['unit_restricted_domains']),
        human_bytes(exposure['unit_restricted_bytes']),
        exposure['unit_restricted_files']))
    print('    计入：%s' % (', '.join(exposure['unit_restricted_domains']) or '—'))
    if exposure['unit_restricted_nested_domains']:
        print('    嵌套在父域内（已计入父域，不重复计）：%s' % (
            ', '.join(exposure['unit_restricted_nested_domains'])))
    print('  家庭域（home-private）落在覆盖范围内：%d 个域 ｜ %s ｜ %s 文件' % (
        len(exposure['home_private_domains']),
        human_bytes(exposure['home_private_bytes']),
        exposure['home_private_files']))
    print('    计入：%s' % (', '.join(exposure['home_private_domains']) or '—'))


def print_inventory(report):
    print('=' * 78)
    print('记忆台账跨机对照（只读探针）')
    print('=' * 78)
    host = report['host']
    print('本机：%s ｜ %s ｜ %s' % (host['hostname'], host['machine'], host['platform']))
    print('台账：%s' % report['ledger'])
    if report.get('stopped_at_marker'):
        print('已按标记停止收集：%s（该标记之后的内容不计入「台账声明」）' % (
            report['stopped_at_marker'],))
    print()
    if not report['ledger_found']:
        print('! 未找到台账文件')
        return
    print('  %-56s %-12s %-12s %s' % ('台账路径', '声明体量', '本机实测', '状态'))
    for group in report['groups']:
        declared = human_bytes(group['declared_bytes']) if group['declared_bytes'] is not None else '—'
        if group['status'] == 'present':
            measured = human_bytes(group['bytes'])
        elif group['status'] == 'unresolvable':
            measured = '（含占位符）'
        else:
            measured = '不存在'
        status = group['status']
        if group['status'] == 'partial':
            status = 'partial %d/%d' % (group['present_count'],
                                         group['present_count'] + group['missing_count'])
        print('  %-56s %-12s %-12s %s' % (
            group['path'][:56], declared, measured, status))
    summary = report['summary']
    print()
    print('— 汇总（按台账声明的路径计，非 glob 展开条目）—')
    print('  台账路径 %d 条 ｜ 可解析 %d 条 ｜ 本机存在 %d 条 ｜ 部分存在 %d 条 ｜ 本机缺失 %d 条 ｜ 无法解析 %d 条' % (
        summary['paths_total'], summary['resolvable'], summary['present'],
        summary['partial'], summary['missing'], summary['unresolvable']))
    if summary['resolvable'] and summary['present_ratio'] is not None:
        print('  本机完整命中率：%.0f%%' % (summary['present_ratio'] * 100))
    if summary['declared_bytes_total'] and summary.get('sizes_computed'):
        print('  声明体量合计：%s ｜ 本机实测合计：%s ｜ 体积比：%.1f%%（声明侧有体量的路径 %d 条）' % (
            human_bytes(summary['declared_bytes_total']),
            human_bytes(summary['measured_bytes_total']),
            summary['volume_ratio'] * 100,
            summary['declared_paths_with_volume']))
        print('  注：声明侧**只统计有可解析声明体量的路径**，实测侧是全量 —— '
              '故本比值在「实测远小于声明」时是**差距的上界**，在「实测大于声明」时不可直接解读。')
        if summary['volume_ratio'] is not None and summary['volume_ratio'] < 0.5:
            print('  ⇒ 判定：**本台账描述的不是本机**。按条数命中率可能过半，'
                  '但按体量算实测远小于声明 ——')
            print('     台账未标注采样主机，直接当「本机现状」读会得出错误结论。')
    elif summary['declared_bytes_total']:
        print('  声明体量合计：%s ｜ 本机实测合计：（--no-sizes 未统计）' % (
            human_bytes(summary['declared_bytes_total']),))
    if summary['present_ratio'] is not None and summary['present_ratio'] < 0.5:
        print('  ⇒ 判定：**本台账描述的不是本机**（按条数命中率过半以下）。')


# --------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(
        description='记忆层只读探针：知识摄入边界 + 台账跨机对照')
    parser.add_argument('--mode', choices=('ingest', 'inventory', 'all'), default='all',
                        help='探针模式（默认 all）')
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--no-sizes', dest='sizes', action='store_false',
                        help='跳过体量统计（更快，但拿不到暴露体量）')
    parser.add_argument('--registry', default=None,
                        help='域注册表路径（默认从 MCP 配置解析，回落 @公共/_control）')
    parser.add_argument('--ledger', default=None,
                        help='记忆台账路径（默认 docs/MEMORY-INVENTORY.md）')
    parser.add_argument('--fail-on-unit-exposure', action='store_true',
                        help='检出单位域暴露时以退出码 2 结束（CI 用）')
    args = parser.parse_args(argv)

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    home = os.path.expanduser('~')
    claude_json = os.path.join(home, '.claude.json')
    mcp_envs = read_claude_mcp_env(claude_json)

    registry = args.registry
    if not registry:
        registry = (mcp_envs.get('cockpit') or {}).get('L4_DOMAIN_REGISTRY')
    if not registry:
        registry = os.path.join(home, DEFAULT_REGISTRY_RELPATH)
    registry = os.path.abspath(os.path.expanduser(registry))

    ledger = args.ledger or os.path.join(repo_root, 'docs', 'MEMORY-INVENTORY.md')
    ledger = os.path.abspath(os.path.expanduser(ledger))

    payload = {'mode': args.mode, 'generated_by': 'scripts/memory_layer_probe.py'}

    if args.mode in ('ingest', 'all'):
        payload['ingest'] = build_ingest_report(registry, mcp_envs, os.environ, args.sizes)
    if args.mode in ('inventory', 'all'):
        payload['inventory'] = build_inventory_report(ledger, args.sizes)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        if 'ingest' in payload:
            print_ingest(payload['ingest'])
            print()
        if 'inventory' in payload:
            print_inventory(payload['inventory'])

    if args.fail_on_unit_exposure and payload.get('ingest', {}).get('unit_exposed'):
        print('\n! 检出单位域资料落在个人检索层覆盖范围内（退出码 2）')
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

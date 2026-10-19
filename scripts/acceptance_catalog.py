#!/usr/bin/env python3
"""追溯候选test引用；只读设计合同，绝不运行源脚本或授予Gate。"""
# ruff: noqa: UP017  # CLI deliberately supports system Python 3.9 UTC APIs.
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
SHORT_ID = re.compile(r"[ASVMGOR]\d{2}")
KINDS = {'ORIGINAL_CONTRACT_PROPOSAL', 'SCENARIO_CONTRACT_PROPOSAL', 'HEAT_RESEARCH', 'CANDIDATE_REFERENCE'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def references(pool):
    tasks = pool['tasks']
    if len(tasks) != 61 or len({t['id'] for t in tasks}) != 61:
        raise ValueError('必须保持61个不同候选任务')
    result = defaultdict(list)
    for task in tasks:
        if not isinstance(task['tests'], list) or not task['tests']:
            raise ValueError('候选任务tests为空或无效')
        for test_id in task['tests']:
            if not isinstance(test_id, str) or not SAFE_ID.fullmatch(test_id):
                raise ValueError('未知test ID语法，需人工审议')
            if task['id'] in result[test_id]:
                raise ValueError('同一任务重复引用test ID')
            result[test_id].append(task['id'])
    return {key: sorted(value) for key, value in sorted(result.items())}


def source_specs(policy):
    if policy.get('schema') != 'work-agent.acceptance-sources/v1':
        raise ValueError('无效来源策略')
    sources = {}
    for item in policy['sources']:
        path = PurePosixPath(item['path'])
        if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != 'extracted':
            raise ValueError('来源必须位于materials/extracted')
        if item['path'] in sources or not re.fullmatch('[a-f0-9]{64}', item['sha256']):
            raise ValueError('重复来源或无效摘要')
        if type(item['line_count']) is not int or item['line_count'] < 1:
            raise ValueError('无效来源行数')
        if item['classification'] not in KINDS | {'MENTION_ONLY'}:
            raise ValueError('无效来源类型')
        rule = item['definition_rule']
        if rule is not None and (rule.get('item_key') not in {'test_id', 'check_id'}
                                 or rule.get('collection') not in {'tests', 'checks'}
                                 or not rule.get('requires_fields')):
            raise ValueError('不支持的定义规则')
        approved = item.get('approved_definitions', [])
        if not isinstance(approved, list) or (approved and rule is None):
            raise ValueError('无效的已审议定义定位表')
        seen = set()
        for record in approved:
            if (not isinstance(record, dict) or not SAFE_ID.fullmatch(record.get('test_id', ''))
                    or type(record.get('line_start')) is not int
                    or type(record.get('line_end')) is not int
                    or not 1 <= record['line_start'] <= record['line_end'] <= item['line_count']
                    or record['test_id'] in seen):
                raise ValueError('无效或重复的已审议定义')
            seen.add(record['test_id'])
        sources[item['path']] = item
    return sources


def read_source(materials, spec):
    path = materials / spec['path']
    if path.is_symlink() or not path.is_file() or materials not in path.resolve().parents:
        raise ValueError('来源缺失、符号链接或越界')
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    if sha(raw) != spec['sha256'] or len(text.splitlines()) != spec['line_count']:
        raise ValueError('来源摘要/行数漂移，须人工更新策略')
    return text.splitlines()


def definitions(lines, rule):
    """识别已审阅的平坦YAML记录子集；不把任意YAML解析或grep命中当定义。"""
    if rule is None:
        return []
    if lines.count(rule['collection'] + ':') != 1:
        raise ValueError('定义集合结构不符')
    collection_start = lines.index(rule['collection'] + ':')
    item = re.compile(r'^- ' + re.escape(rule['item_key']) + r': ([A-Z0-9-]+)$')
    starts = [(i, item.fullmatch(line)) for i, line in enumerate(lines) if i > collection_start]
    starts = [(i, match.group(1)) for i, match in starts if match]
    result = []
    for offset, (start, test_id) in enumerate(starts):
        end = starts[offset + 1][0] if offset + 1 < len(starts) else len(lines)
        body = lines[start + 1:end]
        if any(line and not line.startswith((' ', '- ')) for line in body):
            raise ValueError('定义记录出现不支持的顶层结构')
        for field in rule['requires_fields']:
            matches = [line for line in body if line.startswith('  ' + field + ':')]
            value = matches[0].partition(':')[2].strip() if len(matches) == 1 else ''
            scalar = value.split(' #', 1)[0].strip()
            if (not scalar or scalar.startswith('#')
                    or scalar.lower() in {'null', '~', "''", '""'}
                    or re.fullmatch(r'[|>](?:[1-9][+-]?|[+-][1-9]?)?', scalar)):
                raise ValueError('定义记录缺少完整判据字段')
        result.append((test_id, start + 1, end))
    if not result:
        raise ValueError('明确合同没有识别到定义')
    return result


def classification(test_id, candidates):
    if test_id.startswith('HEAT-'):
        return 'HEAT_RESEARCH'
    if candidates:
        return 'SCENARIO_CONTRACT_PROPOSAL' if test_id.startswith('SCAT-') else 'ORIGINAL_CONTRACT_PROPOSAL'
    return 'CANDIDATE_REFERENCE'


def resolution(test_id, candidates):
    if not candidates:
        return 'NO_DEFINITION'
    if len(candidates) > 1:
        return 'AMBIGUOUS_DEFINITIONS'
    if SHORT_ID.fullmatch(test_id):
        return 'CROSS_PACKAGE_BINDING_UNCONFIRMED'
    return 'UNIQUE_CANDIDATE_DEFINITION'


def build(refs, specs, materials):
    evidence = defaultdict(list)
    mention_pattern = re.compile(
        r'(?<![A-Za-z0-9_-])(?:' +
        '|'.join(re.escape(key) for key in sorted(refs, key=lambda key: (-len(key), key))) +
        r')(?![A-Za-z0-9_-])'
    )
    for spec in sorted(specs.values(), key=lambda s: (s['priority'], s['path'])):
        lines = read_source(materials, spec)
        found = definitions(lines, spec['definition_rule'])
        approved = [(r['test_id'], r['line_start'], r['line_end'])
                    for r in spec.get('approved_definitions', [])]
        if found != approved:
            raise ValueError('来源定义与已审议定位表不同，须人工更新策略')
        covered = set()
        for test_id, start, end in found:
            if test_id not in refs:
                continue
            evidence[test_id].append({
                'path': spec['path'], 'package': spec['package'], 'sha256': spec['sha256'],
                'line_start': start, 'line_end': end,
                'section': spec['definition_rule']['collection'] + '/' + spec['definition_rule']['item_key'] + '=' + test_id,
                'is_definition': True, 'source_type': spec['classification'],
            })
            covered.add((test_id, start))
        for index, line in enumerate(lines, 1):
            for test_id in sorted(set(mention_pattern.findall(line)) & refs.keys()):
                if (test_id, index) in covered:
                    continue
                evidence[test_id].append({
                    'path': spec['path'], 'package': spec['package'], 'sha256': spec['sha256'],
                    'line_start': index, 'line_end': index,
                    'section': 'mention/' + str(index), 'is_definition': False,
                    'source_type': 'MENTION_ONLY',
                })
    entries = []
    for test_id, tasks in refs.items():
        candidates = [e for e in evidence[test_id] if e['is_definition']]
        reason = resolution(test_id, candidates)
        entries.append({
            'test_id': test_id, 'referenced_by': tasks, 'type': classification(test_id, candidates),
            'definition_status': 'NONE' if not candidates else 'UNIQUE' if len(candidates) == 1 else 'AMBIGUOUS',
            'definition_candidates': candidates,
            'mentions': [e for e in evidence[test_id] if not e['is_definition']],
            'binding_status': 'CANDIDATE_ONLY' if reason == 'UNIQUE_CANDIDATE_DEFINITION' else 'UNRESOLVED',
            'binding_reason': reason,
            'implementation': None, 'implementation_status': 'UNRESOLVED',
            'native_gate': None, 'native_gate_status': 'UNRESOLVED',
            'oracle': None, 'oracle_status': 'NOT_RUN',
            'execution_status': 'NOT_RUN', 'execution_authorized': False,
        })
    return entries


def validate(registry, refs, specs, policy):
    if registry.get('authority') != 'CANDIDATE_PROVENANCE_ONLY_NOT_NATIVE_ACCEPTANCE':
        raise ValueError('invalid provenance authority')
    if registry.get('schema') != 'work-agent.acceptance-registry/v1':
        raise ValueError('无效注册表schema')
    if registry.get('task_references_sha256') != sha(encoded(refs)) or registry.get('source_policy_sha256') != sha(encoded(policy)):
        raise ValueError('任务引用或来源策略摘要不一致')
    entries = registry['entries']
    if len(entries) != len(refs) or {e['test_id'] for e in entries} != set(refs):
        raise ValueError('test引用未完整覆盖或重复')
    for entry in entries:
        test_id = entry['test_id']
        if entry['referenced_by'] != refs[test_id]:
            raise ValueError('候选任务反向引用不一致')
        candidates = entry['definition_candidates']
        expected_candidates = []
        for spec in sorted(specs.values(), key=lambda s: (s['priority'], s['path'])):
            for locator in spec.get('approved_definitions', []):
                if locator['test_id'] == test_id:
                    expected_candidates.append({
                        'path': spec['path'], 'package': spec['package'], 'sha256': spec['sha256'],
                        'line_start': locator['line_start'], 'line_end': locator['line_end'],
                        'section': spec['definition_rule']['collection'] + '/' +
                                   spec['definition_rule']['item_key'] + '=' + test_id,
                        'is_definition': True, 'source_type': spec['classification'],
                    })
        if candidates != expected_candidates:
            raise ValueError('定义候选偏离已审议策略定位表')
        expected_definition = 'NONE' if not candidates else 'UNIQUE' if len(candidates) == 1 else 'AMBIGUOUS'
        reason = resolution(test_id, candidates)
        if (entry['definition_status'] != expected_definition or entry['binding_reason'] != reason
                or entry['type'] != classification(test_id, candidates)
                or entry['binding_status'] != ('CANDIDATE_ONLY' if reason == 'UNIQUE_CANDIDATE_DEFINITION' else 'UNRESOLVED')):
            raise ValueError('类型、定义或歧义状态错误')
        for field, expected_status in [('implementation', 'UNRESOLVED'), ('native_gate', 'UNRESOLVED'), ('oracle', 'NOT_RUN')]:
            if entry[field] is not None or entry[field + '_status'] != expected_status:
                raise ValueError('没有核验的运行映射不得非空')
        if entry['execution_status'] != 'NOT_RUN' or entry['execution_authorized'] is not False:
            raise ValueError('静态来源不得生成PASS或执行许可')
        seen = set()
        for record in candidates + entry['mentions']:
            spec = specs.get(record['path'])
            if not spec or record['sha256'] != spec['sha256'] or record['package'] != spec['package']:
                raise ValueError('证据来源或摘要不匹配')
            start, end = record['line_start'], record['line_end']
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= spec['line_count']:
                raise ValueError('行边界错误')
            is_definition = record in candidates
            if record['is_definition'] is not is_definition:
                raise ValueError('提及与定义混淆')
            expected_type = spec['classification'] if is_definition else 'MENTION_ONLY'
            expected_section = (
                spec['definition_rule']['collection'] + '/' +
                spec['definition_rule']['item_key'] + '=' + test_id
            ) if is_definition and spec['definition_rule'] else 'mention/' + str(start)
            if record['section'] != expected_section or (not is_definition and start != end):
                raise ValueError('invalid section locator')
            if record['source_type'] != expected_type or (is_definition and spec['definition_rule'] is None):
                raise ValueError('未授定义规则的来源被当作定义')
            marker = (record['path'], start, end, is_definition)
            if marker in seen:
                raise ValueError('重复证据')
            seen.add(marker)
    if registry.get('summary') != summary(entries):
        raise ValueError('摘要统计不一致')


def summary(entries):
    return {
        'tasks': 61, 'distinct_test_ids': len(entries),
        'task_test_links': sum(len(e['referenced_by']) for e in entries),
        'definition_status': dict(sorted(Counter(e['definition_status'] for e in entries).items())),
        'binding_status': dict(sorted(Counter(e['binding_status'] for e in entries).items())),
        'binding_reason': dict(sorted(Counter(e['binding_reason'] for e in entries).items())),
        'executed_tests': 0,
    }


def render(registry):
    rows = ['# 候选验收引用注册表', '',
            '这是RA-05来源追溯交付，非正式验收、运行实现或生产Gate。原61任务及test ID不改；所有执行状态NOT_RUN，implementation/native_gate/oracle均未核验，保留null。', '',
            '## 使用', '', '```sh',
            'python3 scripts/acceptance_catalog.py --check-static  # CI不需要本地原件',
            'python3 scripts/acceptance_catalog.py --check  # 本地另核来源SHA与实际定义/提及',
            'python3 scripts/acceptance_catalog.py --refresh  # 明确更新两个派生文件，不执行源脚本', '```', '',
            '隔离worktree可加`--materials-root /Users/xiamingxing/Project/work-agent/materials --task-pool /Users/xiamingxing/Project/work-agent/.omo/task-pool.json`，输出始终位于脚本所属仓库。标准库Python3.9+；来源策略变更须先人工审议`config/acceptance-sources.json`，不静默接纳变更文件。', '',
            '## 来源判断与未解决项', '',
            '显式策略仅允许三个完整YAML合同的平坦test_id/check_id记录定义验收；要求集合、记录边界及判据字段。其他Markdown/YAML/JSON命中只算提及，不因首次grep、版本更新或任务图引用变成定义。源码、脚本、演示账本不执行，原文不全文复制到注册表。', '',
            '来源策略另固定150条已独立审阅的定义定位（含未被任务引用项）。CI逐项比对候选与此表，防止只修改派生注册表伪造定义；本地检查还核对真实原文。定位表和来源SHA的策略变更仍须人工审议，CI不能自行证明原件真实性。空值、null、空字符串与未展开的块标记不作为完整判据。', '',
            '优先级只控制排列，全部同名候选保留；多条定义为AMBIGUOUS。短ID A/S/V/M/G/O/R跨包复用，虽可找到v3.2.1唯一记录，仍不能推定v3.3任务语义与它一致，绑定为UNRESOLVED/CROSS_PACKAGE_BINDING_UNCONFIRMED。HW-A与A、GATE与DG不做自动别名转换。HEAT始终HEAT_RESEARCH，不能升硬门。', '',
            '未知新test ID仍保留为CANDIDATE_REFERENCE与NO_DEFINITION，不因没有匹配源而消失。本地--check复核配置中全部来源及重建证据；CI--check-static仅核引用完整、策略摘要、类型/行边界/定义状态和无伪PASS，不宣称原件真实性或场景业务通过。未入来源策略的新文件不会自动成为可信定义，需要人工增补后refresh。', '',
            '统计：`' + json.dumps(registry['summary'], ensure_ascii=False, sort_keys=True) + '`。', '',
            '## 原ID与反向引用', '', '| test ID | 类型 | 定义状态 | 绑定原因 | 引用任务 | 定义证据 |', '|---|---|---|---|---|---|']
    for entry in registry['entries']:
        evidence = '; '.join('`{}:{}-{}`'.format(e['path'], e['line_start'], e['line_end']) for e in entry['definition_candidates']) or 'UNRESOLVED；提及详见JSON'
        rows.append('| {} | {} | {} | {} | {} | {} |'.format(entry['test_id'], entry['type'], entry['definition_status'], entry['binding_reason'], ', '.join(entry['referenced_by']), evidence))
    rows.extend(['', '下一步：维护者逐项核准跨包绑定；为HW-A/GATE补准确合同而非猜别名；随后在原生仓明确实现、独立oracle、权限与真实Run/Claim。未解决不消失，静态检查允许UNRESOLVED并不授予执行权。', ''])
    return '\n'.join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for option in ('refresh', 'check', 'check-static'):
        mode.add_argument('--' + option, action='store_true')
    parser.add_argument('--materials-root', type=Path, default=ROOT / 'materials')
    parser.add_argument('--task-pool', type=Path, default=ROOT / '.omo/task-pool.json')
    args = parser.parse_args()
    policy = json.loads((ROOT / 'config/acceptance-sources.json').read_text(encoding='utf-8'))
    specs = source_specs(policy)
    refs = references(json.loads(args.task_pool.read_text(encoding='utf-8')))
    target = ROOT / '.omo/acceptance-registry.json'
    doc = ROOT / 'docs/ACCEPTANCE_REGISTRY.md'
    if args.refresh:
        registry = {'schema': 'work-agent.acceptance-registry/v1',
                    'generated_at': datetime.now(timezone.utc).isoformat(),
                    'authority': 'CANDIDATE_PROVENANCE_ONLY_NOT_NATIVE_ACCEPTANCE',
                    'task_references_sha256': sha(encoded(refs)), 'source_policy_sha256': sha(encoded(policy)),
                    'entries': build(refs, specs, args.materials_root.resolve())}
        registry['summary'] = summary(registry['entries'])
        validate(registry, refs, specs, policy)
        target.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        doc.write_text(render(registry), encoding='utf-8')
    else:
        registry = json.loads(target.read_text(encoding='utf-8'))
        validate(registry, refs, specs, policy)
        if not args.check_static and registry['entries'] != build(refs, specs, args.materials_root.resolve()):
            raise ValueError('源定义/提及与注册表不一致')
        if doc.read_text(encoding='utf-8') != render(registry):
            raise ValueError('导航文档与注册表不一致')
    print('ACCEPTANCE_CATALOG_OK: ' + json.dumps(registry['summary'], sort_keys=True))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError):
        print('ACCEPTANCE_CATALOG_FAILED: 缺失/变动/结构无效，未输出源内容；需人工审议', file=sys.stderr)
        sys.exit(1)

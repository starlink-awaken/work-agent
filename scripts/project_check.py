#!/usr/bin/env python3
"""Offline repository checks; never contacts devices or imports archived code."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path


def check(root: Path, local_materials: bool = False) -> list[str]:
    errors: list[str] = []
    pool = json.loads((root / '.omo/task-pool.json').read_text())
    tasks = pool['tasks']
    ids = [t['id'] for t in tasks]
    if len(ids) != 61 or len(set(ids)) != len(ids):
        errors.append('expected 61 unique candidate task IDs')
    categories = Counter(t['category'] for t in tasks)
    if categories != {'CORE_WP': 31, 'SCENE_WP': 14, 'HW_FLEET': 8, 'HARNESS_FIX': 8}:
        errors.append(f'unexpected task categories: {dict(categories)}')
    known = set(ids)
    pending = {t['id']: set(t['depends_on']) for t in tasks}
    for task in tasks:
        if set(task['depends_on']) - known:
            errors.append(f"{task['id']}: missing dependency")
        if task['owner_role'] == task['verifier_role']:
            errors.append(f"{task['id']}: owner/verifier role collision")
        if task['status'] not in {'planned', 'hold', 'in_progress', 'verified'}:
            errors.append(f"{task['id']}: demo or unsupported status")
        if task['status'] == 'verified' and not all(
            task.get(field) for field in ('runtime_task_ref', 'evidence_ref')
        ):
            errors.append(f"{task['id']}: verified requires native task and evidence")
    while pending:
        ready = {key for key, deps in pending.items() if not deps}
        if not ready:
            errors.append('dependency graph contains a cycle or missing node')
            break
        pending = {key: deps - ready for key, deps in pending.items() if key not in ready}
    table = (root / '.omo/TASK_POOL.md').read_text()
    table_ids = re.findall(r'^\| ((?:WP|SC-WP|HW-P|FIX)-?\d+) \|', table, re.MULTILINE)
    if table_ids != ids:
        errors.append('TASK_POOL.md ID order differs from task-pool.json')
    for wave in sorted({t['wave'] for t in tasks}):
        prompt = root / f'.omo/task-prompts/wave-{wave.lower()}.md'
        if not prompt.is_file():
            errors.append(f'{wave}: missing task prompt')
    required = [
        'AGENTS.md', 'CLAUDE.md', 'docs/START_HERE.md',
        'docs/2026-10-19-GAP-ANALYSIS.md', 'docs/GITHUB_MAINTENANCE.md',
        'docs/value-experiment.md', 'materials/README.md',
        '.omo/STATE.md', '.omo/GOVERNANCE_PLAN.md', '.omo/HEALTH_DASHBOARD.md',
        '.omo/plans/2026-10-19-landing-plan.md', 'ops/studio/README.md',
        'config/studio.json',
        'config/assets.json', 'reports/README.md', 'reports/source-catalog.json',
        'docs/ITERATION_PLAN.md', 'docs/SLICE_ADMISSION.md', 'docs/FLEET_OPERATIONS.md',
        'config/acceptance-sources.json', '.omo/acceptance-registry.json',
        'docs/ACCEPTANCE_REGISTRY.md', 'docs/FLEET_CONVERGENCE_PLAN.md',
        'docs/OMO_EXECUTION_HANDOFF.md',
        'docs/OPS_REPORTING.md', 'scripts/ops_digest.py',
    ]
    for name in required:
        if not (root / name).is_file():
            errors.append(f'missing {name}')
    catalog = json.loads((root / 'reports/source-catalog.json').read_text())
    if catalog.get('schema') != 'reports-source-catalog/v1':
        errors.append('invalid reports catalog schema')
    for source in catalog.get('sources', []):
        if not re.fullmatch(r'[a-f0-9]{64}', source.get('sha256') or ''):
            errors.append('invalid reports source digest')
        if source.get('review_status') not in {'REVIEWED', 'UNREVIEWED'}:
            errors.append('invalid reports review status')
    fleet = subprocess.run(
        ['python3', str(root / 'scripts/fleet_observe.py'), '--check-registry'],
        check=False, capture_output=True, text=True,
    )
    if fleet.returncode:
        errors.append('fleet registry validation failed')
    acceptance = subprocess.run(
        ['python3', str(root / 'scripts/acceptance_catalog.py'), '--check-static'],
        check=False, capture_output=True, text=True,
    )
    if acceptance.returncode:
        errors.append('candidate acceptance provenance validation failed')
    for name in ('acceptance_catalog.py', 'ops_digest.py'):
        try:
            ast.parse((root / 'scripts' / name).read_text(), feature_version=(3, 9))
        except SyntaxError:
            errors.append(name + ': invalid Python 3.9 syntax')
    manifest = json.loads((root / 'materials/source-manifest.json').read_text())
    if len(manifest['sources']) != 5:
        errors.append('expected five original materials')
    for item in manifest['sources']:
        if not re.fullmatch(r'[a-f0-9]{64}', item['sha256']):
            errors.append('invalid original source digest')
        if local_materials:
            path = root / 'materials/originals' / item['filename']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
                errors.append(f"source changed or missing: {item['filename']}")
    tracked = subprocess.run(
        ['git', '-C', str(root), 'ls-files', '-z'], check=True, capture_output=True
    ).stdout.decode().split('\0')
    for name in filter(None, tracked):
        if name.startswith(('.secrets/', 'materials/originals/', 'materials/extracted/',
                            'materials/derived/', 'reports/local/')) or name.endswith('.iso'):
            errors.append(f'local-only artifact is tracked: {name}')
        if name.startswith('reports/') and name not in {
            'reports/README.md', 'reports/CATALOG.md', 'reports/source-catalog.json',
            'reports/UM870_AUDIT.md',
        }:
            errors.append(f'unreviewed raw report is tracked: {name}')
    for path in sorted((root / 'scripts').rglob('*.sh')) + sorted((root / 'ops').rglob('*.sh')):
        result = subprocess.run(['bash', '-n', str(path)], check=False, capture_output=True, text=True)
        if result.returncode:
            errors.append(f'{path.relative_to(root)}: {result.stderr.strip()}')
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-materials', action='store_true', help='also hash local originals')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        errors = check(root, args.local_materials)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'PROJECT_CHECK_FAILED: {type(exc).__name__}: {exc}')
        return 1
    if errors:
        print('\n'.join(f'FAIL: {error}' for error in errors))
        return 1
    print('PROJECT_CHECK_PASSED: 61 candidate tasks, DAG, sources, documents, shell syntax')
    print('Scope: repository preparation only; no claim about runtime or business outcomes.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Offline repository checks; never contacts devices or imports archived code."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


def check_native_drafts(root: Path, pool: dict, local_materials: bool) -> None:
    """Validate preparation only; never imports or invokes the native runtime."""
    def require(condition: bool) -> None:
        if not condition:
            raise ValueError('native draft constraint invalid')

    data = json.loads((root / '.omo/native-task-drafts.json').read_text())
    require(data['schema'] == 'work-agent.native-task-drafts/v1')
    require(data['status'] == 'DRAFT_NOT_SUBMITTABLE')
    require(data['approved'] is False and data['submission_enabled'] is False)
    require((data['draft_count'], data['total_candidate_count'], data['remaining_unmapped_count']) == (3, 61, 58))
    require(data['approved_source_sha'] == 'UNKNOWN')
    expected_inputs = {'.omo/task-pool.json', '.omo/acceptance-registry.json',
                       'docs/OMO_EXECUTION_HANDOFF.md', 'docs/RUNTIME_AUTHORITY_REVIEW.md',
                       'materials/source-manifest.json'}
    require(len(data['inputs']) == len(expected_inputs))
    require({item['path'] for item in data['inputs']} == expected_inputs)
    for item in data['inputs']:
        require(hashlib.sha256((root / item['path']).read_bytes()).hexdigest() == item['sha256'])
    manifest = json.loads((root / 'materials/source-manifest.json').read_text())
    packages = {item['filename']: item['sha256'] for item in manifest['sources']}
    require(packages[data['source_package_filename']] == data['source_package_sha'])
    registry = json.loads((root / '.omo/acceptance-registry.json').read_text())
    acceptance = {entry['test_id']: entry for entry in registry['entries']}
    tasks = {task['id']: task for task in pool['tasks']}
    require([draft['candidate_id'] for draft in data['drafts']] == ['WP-001', 'WP-002', 'WP-003'])
    refs = ('formal_task_id', 'runtime_task_ref', 'run_id', 'run_ref', 'claim_id', 'claim_ref',
            'assigned_to', 'dispatch_id', 'review_ref', 'approval_ref', 'evidence_ref', 'source_ref')
    unknown_fields = {'target_host', 'target_network_domain', 'source_authority_root', 'source_code_root',
                      'source_release_sha', 'approved_source_sha', 'formal_owner_identity',
                      'independent_verifier_identity', 'native_authority_host', 'native_state_root',
                      'native_install_root', 'native_ingress_root', 'claims_effective_authority',
                      'existing_formal_task_match', 'bet_id', 'work_packet_identity'}
    metadata_fields = {'wave', 'milestone', 'category', 'owner_role', 'verifier_role',
                       'target_node', 'op_level', 'status'}
    for draft in data['drafts']:
        task = tasks[draft['candidate_id']]
        require(task['op_level'] == 'L0')
        require(all(draft[field] is None for field in refs))
        require(draft['approved'] is False and draft['submission_enabled'] is False)
        require(draft['state'] == 'DRAFT_NOT_SUBMITTABLE' and draft['approved_source_sha'] == 'UNKNOWN')
        require(draft['source_package_sha'] == data['source_package_sha'])
        require(draft['source_path'] == pool['source'])
        require(re.fullmatch('[a-f0-9]{64}', draft['source_file_sha256']))
        if local_materials:
            require(hashlib.sha256((root / draft['source_path']).read_bytes()).hexdigest() == draft['source_file_sha256'])
        require(draft['tests'] == task['tests'] and draft['depends_on'] == task['depends_on'])
        require(set(draft['unknowns']) == unknown_fields)
        require(set(draft['candidate_metadata']) == metadata_fields)
        require(draft['title'] == task['title'] and all(v == 'UNKNOWN' for v in draft['unknowns'].values()))
        require(all(value == task[key] for key, value in draft['candidate_metadata'].items()))
        require(draft['proposed_native_create_args']['source_ref'] is None)
        require(draft['proposed_native_create_args']['risk_level'] == 'L0')
        require(draft['proposed_native_create_args']['allowed_operation_level'] == 'L0')
        require(draft['source_ref_template'] == 'work-agent:{APPROVED_SOURCE_SHA}:candidate:' + draft['candidate_id'])
        require([b['test_id'] for b in draft['acceptance_bindings']] == task['tests'])
        for binding in draft['acceptance_bindings']:
            source = acceptance[binding['test_id']]
            require(binding['execution_authorized'] is False)
            for field in ('type', 'definition_status', 'binding_status', 'binding_reason',
                          'implementation', 'implementation_status', 'native_gate', 'native_gate_status',
                          'oracle', 'oracle_status', 'execution_status', 'execution_authorized'):
                require(binding[field] == source[field])
            require(len(binding['definition_candidates']) == len(source['definition_candidates']))
            for candidate, original in zip(binding['definition_candidates'], source['definition_candidates']):
                require(candidate['source_path'] == 'materials/' + original['path'])
                require(candidate['source_sha256'] == original['sha256'])
                require(all(candidate[k] == original[k] for k in ('package', 'section', 'line_start', 'line_end')))
                require(re.fullmatch('[a-f0-9]{64}', candidate['definition_sha256']))
                require(candidate['authority'] == 'CANDIDATE_DEFINITION_NOT_BOUND')
                require('verbatim_candidate_definition' not in candidate)
                if local_materials:
                    raw = (root / candidate['source_path']).read_bytes()
                    require(hashlib.sha256(raw).hexdigest() == candidate['source_sha256'])
                    block = b''.join(raw.splitlines(keepends=True)[candidate['line_start'] - 1:candidate['line_end']])
                    require(hashlib.sha256(block).hexdigest() == candidate['definition_sha256'])


def check_native_patch(root: Path, stage: str = 'N1') -> None:
    """Reconstruct frozen complete-file candidates without applying or running them."""
    directory = root / 'ops/native-fleet'
    names = ['fleet-watch.sh', 'fleet-metrics.sh', 'fleet_native.py']
    schema = 'work-agent.native-fleet-candidate/v1'
    if stage == 'N2':
        directory /= 'n2'
        names.append('fleet-cmd.sh')
        schema = 'work-agent.native-fleet-candidate/v2'
    elif stage != 'N1':
        raise ValueError('unsupported native candidate stage')
    data = json.loads((directory / 'candidate-manifest.json').read_text())
    patch = (directory / 'candidate.patch').read_bytes()
    expected = {'sharedconf/ClashConfig/scripts/' + name for name in names}
    if (data['schema'] != schema
            or data['status'] != 'OFFLINE_VERIFIED_NOT_DEPLOYED'
            or data['deployment_enabled'] is not False
            or data['source_base_sha'] != 'f1e22939987ce92de585748f8b0349e1497fb455'
            or hashlib.sha256(patch).hexdigest() != data['patch_sha256']
            or len(data['files']) != len(expected) or {f['path'] for f in data['files']} != expected):
        raise ValueError('invalid native candidate manifest')
    if stage == 'N2' and (data['stage'] != 'N2'
                          or data['policy_schema'] != 'native-fleet.policy/v2'
                          or data['independent_review'] != 'APPROVED'):
        raise ValueError('native action gates require completed offline review')
    sections = re.split(r'^diff --git ', patch.decode(), flags=re.MULTILINE)[1:]
    if len(sections) != len(expected):
        raise ValueError('native candidate file section count differs')
    file_metadata = {item['path']: item for item in data['files']}
    reconstructed = {}
    for section in sections:
        lines = section.splitlines(keepends=True)
        paths = lines[0].rstrip().split(' ')
        if len(paths) != 2 or not paths[0].startswith('a/') or paths[1] != 'b/' + paths[0][2:]:
            raise ValueError('invalid native candidate path')
        path = paths[0][2:]
        hunks = [i for i, line in enumerate(lines) if line.startswith('@@ ')]
        if path not in expected or path in reconstructed or len(hunks) != 1:
            raise ValueError('candidate must contain unique complete-file hunks')
        header = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', lines[hunks[0]])
        if not header or int(header.group(3)) != 1:
            raise ValueError('candidate file hunk must start at line one')
        body = lines[hunks[0] + 1:]
        if any(not line.startswith(('+', '-', ' ')) for line in body):
            raise ValueError('unsupported native patch record')
        content = ''.join(line[1:] for line in body if line.startswith(('+', ' ')))
        old_content = ''.join(line[1:] for line in body if line.startswith(('-', ' ')))
        old_count, new_count = int(header.group(2) or 1), int(header.group(4) or 1)
        if (len(content.splitlines()) != new_count or len(old_content.splitlines()) != old_count
                or int(header.group(1)) != (1 if old_count else 0)):
            raise ValueError('incomplete native candidate file')
        executable = file_metadata[path]['executable']
        if type(executable) is not bool or (path.endswith('.sh') and not executable):
            raise ValueError('native candidate executable metadata invalid')
        prefix = ([] if old_count else ['new file mode ' + ('100755' if executable else '100644') + '\n'])
        prefix += ['--- ' + ('a/' + path if old_count else '/dev/null') + '\n', '+++ b/' + path + '\n']
        if lines[1:hunks[0]] != prefix:
            raise ValueError('unsupported native candidate path or mode metadata')
        reconstructed[path] = (old_content, content)
    for item in data['files']:
        old_content, content = reconstructed[item['path']]
        if item['base_sha256'] is None:
            if old_content or not item['path'].endswith('/fleet_native.py'):
                raise ValueError('unexpected new native candidate file')
        elif hashlib.sha256(old_content.encode()).hexdigest() != item['base_sha256']:
            raise ValueError('native candidate baseline content differs from manifest')
        if hashlib.sha256(content.encode()).hexdigest() != item['candidate_sha256']:
            raise ValueError('native candidate content differs from manifest')
        if item['path'].endswith('.py'):
            ast.parse(content, feature_version=(3, 9))
        elif _br.run_compat(['bash', '-n'], input=content, text=True, capture_output=True,
                          check=False, timeout=10).returncode:
            raise ValueError('native wrapper syntax invalid')


def check_native_readers(root: Path) -> None:
    """Validate frozen N3 full files without importing or executing candidates."""
    directory = root / 'ops/native-fleet/n3'
    data = json.loads((directory / 'candidate-manifest.json').read_text())
    expected = {'sharedconf/ClashConfig/scripts/fleet_cache.py': ('files/scripts/fleet_cache.py',
                                                       '4e85221a20f7972cf8d1ae22fb3f017b8b4a56ad6b6bdbd650dae05221ca2c80',
                                                       None,
                                                       False),
     'sharedconf/ClashConfig/scripts/fleet_view.py': ('files/scripts/fleet_view.py',
                                                      '64ea8d80259ae4eb8c065c44d7bca3347e7cf8092f6b06aeab61df2a72c80646',
                                                      None,
                                                      False),
     'sharedconf/ClashConfig/scripts/clash-dashboard.sh': ('files/scripts/clash-dashboard.sh',
                                                           '7491e3828176d45cccae6b2aafa57f5e6bc6a961c809bbe3f1eb1fc461f5d3e6',
                                                           'ba58ec1511f2e12a8b5c9e8f68738d36da2217199aad3dc0d7879d56a068b875',
                                                           True),
     'sharedconf/ClashConfig/scripts/clash-inventory.sh': ('files/scripts/clash-inventory.sh',
                                                           '2153be4b0d1b9d9de83686a32c03a1274dbef08e98c68fe9c90b826b0aecf50e',
                                                           'afcd8f1e50ddbd19d8c0e273417bc8790c4e78e3ba9c49d5a1ffcb161d3b40d3',
                                                           True),
     'sharedconf/ClashConfig/swiftbar/proxy-fleet.30s.sh': ('files/swiftbar/proxy-fleet.30s.sh',
                                                            '8a6c9a8a0428a9ddb9f77203194be8aa52b452afe9dd0046eea30495c14cfc69',
                                                            'b0988448e4ba7d64a7fc5935769a5ed1b6376fc7d3811ee998b24f5f675d7ad1',
                                                            True)}
    dependency = {'stage': 'N2', 'path': 'sharedconf/ClashConfig/scripts/fleet_native.py', 'candidate_sha256': 'acfc663b04950fa53caa0ce8f6dc78d5f03a8d0ac20d444c83b7fc3bcb75111f'}
    required = {'schema': 'work-agent.native-fleet-reader-candidate/v1', 'stage': 'N3', 'source_base_sha': 'f1e22939987ce92de585748f8b0349e1497fb455', 'status': 'OFFLINE_VERIFIED_NOT_DEPLOYED', 'independent_review': 'APPROVED'}
    if any(data.get(key) != value for key, value in required.items()):
        raise ValueError('invalid native reader stage or review')
    if data.get('deployment_enabled') is not False or data.get('dependency') != dependency:
        raise ValueError('invalid native reader deployment or dependency')
    n2 = json.loads((root / 'ops/native-fleet/n2/candidate-manifest.json').read_text())
    dependencies = [item for item in n2['files'] if item['path'] == dependency['path']]
    if len(dependencies) != 1 or dependencies[0]['candidate_sha256'] != dependency['candidate_sha256']:
        raise ValueError('native reader N2 dependency drift')
    files = data['files']
    if len(files) != len(expected) or {item['path'] for item in files} != set(expected):
        raise ValueError('native reader paths must be unique and exact')
    for item in files:
        bundle, digest, baseline, executable = expected[item['path']]
        if (item.get('bundle_path') != bundle or item.get('base_sha256') != baseline
                or item.get('candidate_sha256') != digest
                or type(item.get('executable')) is not bool or item['executable'] != executable):
            raise ValueError('native reader metadata drift')
        source = directory / bundle
        if any(part.is_symlink() for part in (source, *source.parents) if part != root and root in part.parents):
            raise ValueError('native reader bundle symlink rejected')
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('native reader bytes drift')
        content = raw.decode()
        if bundle.endswith('.py'):
            ast.parse(content, feature_version=(3, 9))
            continue
        if _br.run_compat(['bash', '-n'], input=content, text=True, capture_output=True,
                          check=False, timeout=10).returncode:
            raise ValueError('native reader shell syntax invalid')
        lines = content.splitlines(keepends=True)
        index = 0
        while index < len(lines):
            line = lines[index]
            # Both the literal python3 dispatch and the fixed "$PY" consumer use heredocs.
            match = re.search(r"<<(-?)\s*['\"]?([A-Za-z_][A-Za-z_0-9]*)['\"]?", line)
            index += 1
            if not match:
                continue
            delimiter, strip_tabs = match.group(2), bool(match.group(1))
            body = []
            while index < len(lines):
                record = lines[index]
                index += 1
                actual = record.lstrip('\t') if strip_tabs else record
                if actual.rstrip('\r\n') == delimiter:
                    break
                body.append(actual)
            else:
                raise ValueError('native reader unterminated heredoc')
            if 'python' in line or '"$PY"' in line:
                ast.parse(''.join(body), feature_version=(3, 9))


def check_native_release(root: Path) -> None:
    """Check the pinned source bundle only; never import or execute its entrypoints."""
    directory = root / 'ops/native-fleet/n4'
    expected = {'sharedconf/ClashConfig/scripts/fleet-watch.sh': {'path': 'sharedconf/ClashConfig/scripts/fleet-watch.sh',
                                                       'bundle_path': 'files/scripts/fleet-watch.sh',
                                                       'candidate_sha256': '09b773f108876a89a0d6df9eda2624bb4fe5e1883c8d5bb6c5c86f6a3f6148b8',
                                                       'base_sha256': '09b773f108876a89a0d6df9eda2624bb4fe5e1883c8d5bb6c5c86f6a3f6148b8',
                                                       'source_stage': 'N2',
                                                       'executable': True},
     'sharedconf/ClashConfig/scripts/fleet-metrics.sh': {'path': 'sharedconf/ClashConfig/scripts/fleet-metrics.sh',
                                                         'bundle_path': 'files/scripts/fleet-metrics.sh',
                                                         'candidate_sha256': 'e609998bb1f8bd407459a37765b74f4c0486adfb42a5d0ae96f637179da3768b',
                                                         'base_sha256': 'e609998bb1f8bd407459a37765b74f4c0486adfb42a5d0ae96f637179da3768b',
                                                         'source_stage': 'N2',
                                                         'executable': True},
     'sharedconf/ClashConfig/scripts/fleet-cmd.sh': {'path': 'sharedconf/ClashConfig/scripts/fleet-cmd.sh',
                                                     'bundle_path': 'files/scripts/fleet-cmd.sh',
                                                     'candidate_sha256': 'ba84a4a099ee8c1c36984f5958bb9b729f47edd93a756be6b3828ff0e69f5a03',
                                                     'base_sha256': 'ba84a4a099ee8c1c36984f5958bb9b729f47edd93a756be6b3828ff0e69f5a03',
                                                     'source_stage': 'N2',
                                                     'executable': True},
     'sharedconf/ClashConfig/scripts/fleet_native.py': {'path': 'sharedconf/ClashConfig/scripts/fleet_native.py',
                                                        'bundle_path': 'files/scripts/fleet_native.py',
                                                        'candidate_sha256': 'acfc663b04950fa53caa0ce8f6dc78d5f03a8d0ac20d444c83b7fc3bcb75111f',
                                                        'base_sha256': 'acfc663b04950fa53caa0ce8f6dc78d5f03a8d0ac20d444c83b7fc3bcb75111f',
                                                        'source_stage': 'N2',
                                                        'executable': False},
     'sharedconf/ClashConfig/scripts/fleet_cache.py': {'path': 'sharedconf/ClashConfig/scripts/fleet_cache.py',
                                                       'bundle_path': 'files/scripts/fleet_cache.py',
                                                       'candidate_sha256': '4e85221a20f7972cf8d1ae22fb3f017b8b4a56ad6b6bdbd650dae05221ca2c80',
                                                       'base_sha256': '4e85221a20f7972cf8d1ae22fb3f017b8b4a56ad6b6bdbd650dae05221ca2c80',
                                                       'source_stage': 'N3',
                                                       'executable': False},
     'sharedconf/ClashConfig/scripts/fleet_view.py': {'path': 'sharedconf/ClashConfig/scripts/fleet_view.py',
                                                      'bundle_path': 'files/scripts/fleet_view.py',
                                                      'candidate_sha256': '64ea8d80259ae4eb8c065c44d7bca3347e7cf8092f6b06aeab61df2a72c80646',
                                                      'base_sha256': '64ea8d80259ae4eb8c065c44d7bca3347e7cf8092f6b06aeab61df2a72c80646',
                                                      'source_stage': 'N3',
                                                      'executable': False},
     'sharedconf/ClashConfig/scripts/clash-dashboard.sh': {'path': 'sharedconf/ClashConfig/scripts/clash-dashboard.sh',
                                                           'bundle_path': 'files/scripts/clash-dashboard.sh',
                                                           'candidate_sha256': '7491e3828176d45cccae6b2aafa57f5e6bc6a961c809bbe3f1eb1fc461f5d3e6',
                                                           'base_sha256': '7491e3828176d45cccae6b2aafa57f5e6bc6a961c809bbe3f1eb1fc461f5d3e6',
                                                           'source_stage': 'N3',
                                                           'executable': True},
     'sharedconf/ClashConfig/scripts/clash-inventory.sh': {'path': 'sharedconf/ClashConfig/scripts/clash-inventory.sh',
                                                           'bundle_path': 'files/scripts/clash-inventory.sh',
                                                           'candidate_sha256': '2a0cdbcdb38b38d6fbbe6bc9a566717ba20f239580f11c9e4bcefb210d9a8939',
                                                           'base_sha256': '2153be4b0d1b9d9de83686a32c03a1274dbef08e98c68fe9c90b826b0aecf50e',
                                                           'source_stage': 'N4-A',
                                                           'executable': True},
     'sharedconf/ClashConfig/swiftbar/proxy-fleet.30s.sh': {'path': 'sharedconf/ClashConfig/swiftbar/proxy-fleet.30s.sh',
                                                            'bundle_path': 'files/swiftbar/proxy-fleet.30s.sh',
                                                            'candidate_sha256': '3923950d47fdc38fe9b944f4d6811064e0bb8797678ea11f781da82629e91a79',
                                                            'base_sha256': '8a6c9a8a0428a9ddb9f77203194be8aa52b452afe9dd0046eea30495c14cfc69',
                                                            'source_stage': 'N4-A',
                                                            'executable': True}}
    required = {'schema': 'work-agent.native-fleet-release-candidate/v1',
     'stage': 'N4',
     'source_base_sha': 'f1e22939987ce92de585748f8b0349e1497fb455',
     'status': 'OFFLINE_VERIFIED_NOT_DEPLOYED',
     'deployment_enabled': False,
     'independent_review': 'APPROVED',
     'policy_binding': 'SCRIPT_REALPATH_ADJACENT',
     'runtime_policy': 'PRIVATE_NOT_INCLUDED',
     'runtime_dependencies': 'NOT_PACKAGED_WITH_SOURCE_BUNDLE'}
    dependencies = [{'stage': 'N2',
      'path': 'ops/native-fleet/n2/candidate-manifest.json',
      'sha256': '3beaa4194af7deff3582a164e826dde85da4a43cc190de23b618c374f22ad8b4'},
     {'stage': 'N3',
      'path': 'ops/native-fleet/n3/candidate-manifest.json',
      'sha256': '07dc3d37bdcc289e48d18c6bf630185e8f7177c276c33a9ffc9cc3c2545d5104'}]

    def require(condition: bool) -> None:
        if not condition:
            raise ValueError('native release bundle constraint invalid')

    data = json.loads((directory / 'candidate-manifest.json').read_text())
    require(all(type(data.get(key)) is type(value) and data[key] == value
                for key, value in required.items()))
    require(data.get('dependencies') == dependencies)
    for dependency in dependencies:
        require(hashlib.sha256((root / dependency['path']).read_bytes()).hexdigest()
                == dependency['sha256'])
    files = data.get('files')
    require(type(files) is list and len(files) == len(expected))
    require(all(type(item) is dict and type(item.get('path')) is str for item in files))
    require({item['path'] for item in files} == set(expected))
    physical = set()
    base = directory / 'files'
    require(not any(p.is_symlink() for p in (directory, directory.parent, base)))
    for source in base.rglob('*'):
        require(not source.is_symlink())
        if source.is_dir():
            continue
        require(source.is_file())
        physical.add(str(source.relative_to(directory)))
    require(physical == {item['bundle_path'] for item in expected.values()})
    for item in files:
        fixed = expected[item['path']]
        require(set(item) == set(fixed))
        require(all(type(item[key]) is type(value) and item[key] == value
                    for key, value in fixed.items()))
        source = directory / fixed['bundle_path']
        require(bool(source.stat().st_mode & 0o111) == fixed['executable'])
        raw = source.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == fixed['candidate_sha256'])
        content = raw.decode()
        if source.suffix == '.py':
            ast.parse(content, feature_version=(3, 9))
            continue
        require(_br.run_compat(['bash', '-n'], input=content, text=True,
                               capture_output=True, check=False,
                               timeout=10).returncode == 0)
        lines = content.splitlines(keepends=True)
        index = 0
        while index < len(lines):
            line = lines[index]
            match = re.search(r"<<(-?)\s*['\"]?([A-Za-z_][A-Za-z_0-9]*)['\"]?", line)
            index += 1
            if not match:
                continue
            delimiter, strip_tabs = match.group(2), bool(match.group(1))
            body = []
            while index < len(lines):
                record = lines[index]
                index += 1
                actual = record.lstrip('\t') if strip_tabs else record
                if actual.rstrip('\r\n') == delimiter:
                    break
                body.append(actual)
            else:
                raise ValueError('native release unterminated heredoc')
            if 'python' in line or '"$PY"' in line:
                ast.parse(''.join(body), feature_version=(3, 9))



def check_native_c2(root: Path) -> None:
    """Validate the reviewed offline C2 bundle independently of frozen N1–N4."""
    directory = root / 'ops/native-fleet/n4-c2'
    parent = root / 'ops/native-fleet/n4'

    def require(condition: bool) -> None:
        if not condition:
            raise ValueError('native C2 candidate constraint invalid')

    required = dict(schema='work-agent.native-fleet-release-candidate/v2', stage='N4-C2',
                    source_base_sha='b3b6df05265ffeb2989d4e530376110c114429b3',
                    parent_manifest_sha256='6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868',
                    status='OFFLINE_VERIFIED_NOT_DEPLOYED', deployment_enabled=False,
                    migration_ready=False, independent_review='APPROVED', runtime_policy='PRIVATE_NOT_INCLUDED')
    manifest_raw = (directory / 'candidate-manifest.json').read_bytes()
    require(hashlib.sha256(manifest_raw).hexdigest() == '2204efa97854bbdfa3bf0b0ddd55e5d7a39e3a296e7be9899490afec2f195bbc')
    data = json.loads(manifest_raw)
    require(set(data) == set(required) | {'files'})
    require(all(type(data.get(k)) is type(v) and data[k] == v for k, v in required.items()))
    require(hashlib.sha256((parent / 'candidate-manifest.json').read_bytes()).hexdigest()
            == required['parent_manifest_sha256'])
    sources = json.loads((parent / 'candidate-manifest.json').read_text())['files']
    require(type(data['files']) is list and len(data['files']) == len(sources) == 9)
    require([item['bundle_path'] for item in data['files']] == [item['bundle_path'] for item in sources])
    base = directory / 'files'
    require(not any(p.is_symlink() for p in (directory, base, directory / 'candidate-manifest.json')))
    physical = set()
    for path in base.rglob('*'):
        require(not path.is_symlink())
        if path.is_dir():
            continue
        require(path.is_file())
        physical.add(str(path.relative_to(directory)))
    require(physical == {item['bundle_path'] for item in data['files']})
    for item, source in zip(data['files'], sources):
        require(set(item) == {'path', 'bundle_path', 'source_stage', 'source_sha256', 'candidate_sha256', 'executable'})
        require(item['path'] == source['path'] and item['source_stage'] == 'N4')
        require(item['source_sha256'] == hashlib.sha256((parent / source['bundle_path']).read_bytes()).hexdigest())
        path = directory / item['bundle_path']
        raw = path.read_bytes()
        require(type(item['executable']) is bool and item['executable'] == source['executable'])
        require(bool(path.stat().st_mode & 0o111) == item['executable'])
        require(hashlib.sha256(raw).hexdigest() == item['candidate_sha256'])
        if path.suffix == '.py':
            ast.parse(raw.decode(), feature_version=(3, 9))
        else:
            require(raw == (parent / source['bundle_path']).read_bytes())
            require(_br.run_compat(['bash', '-n', str(path)], capture_output=True,
                                 check=False, timeout=10).returncode == 0)


def check_native_c2_launch(root: Path) -> None:
    """Static source contract only: never import/execute the installed launcher."""
    directory = root / 'ops/native-fleet/n4-c2/launch'
    source = directory / 'native_fleet_launch.py'
    readme = directory / 'README.md'
    if not source.is_file() or not readme.is_file():
        raise ValueError('C2 launcher source/documentation missing')
    tree = ast.parse(source.read_text(), feature_version=(3, 9))
    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {
                        'CODE_PIN', 'YAML_PIN', 'LAUNCH_SCHEMA', 'INPUTS_SCHEMA', 'INSTALL_SCHEMA'}:
                    constants[target.id] = ast.literal_eval(node.value)
    expected = {
        'CODE_PIN': hashlib.sha256((directory.parent / 'candidate-manifest.json').read_bytes()).hexdigest(),
        'YAML_PIN': 'a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221',
        'LAUNCH_SCHEMA': 'work-agent.native-fleet-launch/v2',
        'INPUTS_SCHEMA': 'work-agent.native-fleet-install-inputs/v2',
        'INSTALL_SCHEMA': 'work-agent.native-fleet-installation/v2',
    }
    if constants != expected or any(value not in readme.read_text() for value in expected.values()):
        raise ValueError('C2 launcher schema or frozen pins differ')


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
        '.omo/native-task-drafts.json', 'docs/NATIVE_TASK_ADMISSION.md',
        'docs/FLEET_COMPATIBILITY_REVIEW.md', 'docs/CLOUD_OPERATIONS.md',
        'docs/AUTHORITY_SOURCE_REVIEW.md', 'ops/native-fleet/README.md',
        'ops/native-fleet/candidate.patch', 'ops/native-fleet/candidate-manifest.json',
        'ops/native-fleet/n2/README.md', 'ops/native-fleet/n2/candidate.patch',
        'ops/native-fleet/n2/candidate-manifest.json',
        'docs/FLEET_CACHE_READER_PLAN.md',
        'ops/native-fleet/launch/native_fleet_launch.py',
        'ops/native-fleet/launch/README.md',
        'ops/native-fleet/n4-c2/launch/native_fleet_launch.py',
        'ops/native-fleet/n4-c2/launch/README.md',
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
    fleet = _br.run_compat(
        ['python3', str(root / 'scripts/fleet_observe.py'), '--check-registry'],
        check=False, capture_output=True, text=True, timeout=60,
    )
    if fleet.returncode:
        errors.append('fleet registry validation failed')
    acceptance = _br.run_compat(
        ['python3', str(root / 'scripts/acceptance_catalog.py'), '--check-static'],
        check=False, capture_output=True, text=True, timeout=60,
    )
    if acceptance.returncode:
        errors.append('candidate acceptance provenance validation failed')
    try:
        check_native_drafts(root, pool, local_materials)
    except (AssertionError, KeyError, TypeError, ValueError, OSError):
        errors.append('native task drafts differ from source or preparation boundaries')
    try:
        check_native_patch(root)
        check_native_patch(root, 'N2')
        check_native_readers(root)
        check_native_release(root)
        check_native_c2(root)
        check_native_c2_launch(root)
    except (KeyError, TypeError, ValueError, OSError, SyntaxError):
        errors.append('native fleet candidate patch or preparation boundary invalid')
    for name in ('acceptance_catalog.py', 'ops_digest.py'):
        try:
            ast.parse((root / 'scripts' / name).read_text(), feature_version=(3, 9))
        except SyntaxError:
            errors.append(name + ': invalid Python 3.9 syntax')
    try:
        ast.parse((root / 'ops/native-fleet/launch/native_fleet_launch.py').read_text(),
                  feature_version=(3, 9))
    except SyntaxError:
        errors.append('native fleet launcher: invalid Python 3.9 syntax')
    manifest = json.loads((root / 'materials/source-manifest.json').read_text())
    if len(manifest['sources']) != 6:
        errors.append('expected six original materials')
    for item in manifest['sources']:
        if not re.fullmatch(r'[a-f0-9]{64}', item['sha256']):
            errors.append('invalid original source digest')
        if local_materials:
            path = root / 'materials/originals' / item['filename']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
                errors.append(f"source changed or missing: {item['filename']}")
    tracked = _br.run_compat(
        ['git', '-C', str(root), 'ls-files', '-z'], check=True, capture_output=True,
        timeout=15,
    ).stdout.decode().split('\0')
    for name in filter(None, tracked):
        if name.startswith(('.secrets/', 'materials/originals/', 'materials/extracted/',
                            'materials/derived/', 'reports/local/')) or name.endswith('.iso') or (
                                name.startswith('preseed/') and name.endswith('.seed')):
            errors.append(f'local-only artifact is tracked: {name}')
        if name.startswith('reports/') and name not in {
            'reports/README.md', 'reports/CATALOG.md', 'reports/source-catalog.json',
            'reports/UM870_AUDIT.md',
            'reports/HOME-INVENTORY-20261020.md',
            'reports/REPO-SURVEY-20261020-1921.md',
            'reports/PROJECT-STATUS-20261021-1600.md',
            'reports/OMLXC-DEAD-REFS-20261024.md',
            'reports/FLEET-DEEP-CHECK-20261025.md',
        } and not name.startswith('reports/evidence/'):
            errors.append(f'unreviewed raw report is tracked: {name}')
    for path in sorted((root / 'scripts').rglob('*.sh')) + sorted((root / 'ops').rglob('*.sh')):
        result = _br.run_compat(['bash', '-n', str(path)], check=False,
                                capture_output=True, text=True, timeout=10)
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

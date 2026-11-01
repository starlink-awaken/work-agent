#!/usr/bin/env python3
"""Maintain selected monitors without changing installed release or unrelated jobs."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import plistlib
import re
from agent_support import agent_present, install_agent, read_input
from studio_config import base_url, declared_port, loopback_url

GATEWAY_RELEASE_FILES = (
    'scripts/model_gateway_probe.py',
    'scripts/_bounded_read.py',
    'scripts/_plist_reader.py',
    'scripts/_provenance.py',
    'scripts/_declared_vs_measured.py',
    'config/ports.json',
    'config/machine-anchors.json',
    'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
)

MONITOR_SCRIPTS = {
    'health': 'ops/studio/health.py',
    'snapshot': 'ops/studio/snapshot.py',
    'gateway': 'scripts/model_gateway_probe.py',
}

GATEWAY_ARGUMENTS = ('--mode', 'offline', '--json')


def release_root(home: Path, script_root: Path, expected_tail: tuple[str, ...]) -> Path:
    root = Path(script_root)
    releases = home / '.local/share/work-agent/releases'
    if root.resolve(strict=True) != root:
        raise ValueError('Script root must not use symlinks')
    parts = root.relative_to(releases).parts
    prefix_length = len(parts) - len(expected_tail)
    if (prefix_length != 1 or not re.fullmatch('[0-9a-f]{12,40}', parts[0])
            or tuple(parts[prefix_length:]) != expected_tail):
        raise ValueError('Explicit fixed-release monitor script required; checkout is not deployment')
    return releases / parts[0]


def plan_agent(suffix: str, *, home: Path, script_root: Path | None = None,
               reviewed_hashes: dict | None = None, health_url: str | None = None,
               config_path: Path | None = None) -> dict:
    if suffix not in {'health', 'snapshot', 'gateway'}:
        raise ValueError('Unknown monitor')
    label = 'com.local.work-agent.studio-' + suffix
    path = home / 'Library/LaunchAgents' / (label + '.plist')
    presence = {domain: agent_present(label, domain) for domain in ('gui', 'user')}
    if all(presence.values()):
        raise RuntimeError('Monitor is loaded in both domains; refusing maintenance')
    python = home / '.local/share/work-agent/venv/bin/python'
    dependencies = []
    observed = {}
    original = None
    if path.exists() or path.is_symlink():
        original = read_input(path)
        data = plistlib.loads(original['raw'])
        argv = data.get('ProgramArguments', [])
        script_relative = MONITOR_SCRIPTS[suffix]
        expected_length = 5 if suffix == 'gateway' else 2
        if (not isinstance(argv, list) or len(argv) != expected_length
                or any(not isinstance(argument, str) for argument in argv)):
            raise ValueError('Installed monitor arguments require review')
        installed_script = Path(argv[1])
        if installed_script.resolve(strict=True) != installed_script:
            raise ValueError('Installed monitor arguments require review')
        if suffix == 'gateway':
            release = release_root(
                home, installed_script.parent, ('scripts',))
        else:
            release = release_root(
                home, installed_script.parent, ('ops', 'studio'))
        installed_root = release.joinpath(*(
            ('scripts',) if suffix == 'gateway' else ('ops', 'studio')))
        expected_argv = [str(python), str(release / script_relative)]
        if suffix == 'gateway':
            expected_argv.extend(GATEWAY_ARGUMENTS)
        if (data.get('Label') != label or argv != expected_argv):
            raise ValueError('Installed monitor arguments require review')
        if script_root is not None and Path(script_root) != installed_root:
            raise ValueError('Maintenance does not replace the installed script root')
        domains = [domain for domain, present in presence.items() if present]
        if len(domains) != 1:
            raise RuntimeError('Installed monitor is not loaded; explicit recovery required')
        domain = domains[0]
        session = data.get('LimitLoadToSessionType')
        if (domain == 'user' and session != 'Background') or (domain == 'gui' and session not in (None, 'Aqua')):
            raise ValueError('Installed session and domain disagree; explicit migration required')
        mode = 'existing'
        if suffix == 'gateway':
            dependencies.extend(release / relative for relative in GATEWAY_RELEASE_FILES)
        else:
            dependencies.append(Path(argv[1]))
    else:
        if any(presence.values()):
            raise RuntimeError('Loaded monitor has no known installed plist')
        if script_root is None or reviewed_hashes is None:
            raise ValueError('Fresh installation requires --script-root and caller-reviewed source manifest')
        script_root = Path(script_root)
        release = release_root(home, script_root, ('ops', 'studio'))
        if suffix == 'health' and config_path is not None and Path(config_path) != release / 'config/studio.json':
            raise ValueError('Fresh health config must be the reviewed release declaration')
        if suffix == 'gateway':
            required = list(GATEWAY_RELEASE_FILES)
        else:
            required = [f'ops/studio/{suffix}.py']
            if suffix == 'health':
                required += ['ops/studio/studio_config.py', 'config/studio.json']
        missing = sorted(set(required) - set(reviewed_hashes))
        unexpected = sorted(set(reviewed_hashes) - set(required))
        if missing or unexpected:
            raise ValueError(
                'Reviewed source manifest must exactly match the required release files; '
                f'missing={missing}; unexpected={unexpected}')
        for relative in required:
            source = release / relative
            value = read_input(source)
            expected = reviewed_hashes.get(relative)
            if not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected) or value['sha256'] != expected:
                raise ValueError('Caller-reviewed source manifest missing or mismatches bytes')
            dependencies.append(source)
            observed[source] = value
        domain = 'user' if suffix == 'health' else 'gui'
        logs = home / 'Library/Logs/WorkAgent'
        script_relative = MONITOR_SCRIPTS[suffix]
        argv = [str(python), str(release / script_relative)]
        if suffix == 'gateway':
            argv.extend(GATEWAY_ARGUMENTS)
        data = {'Label': label, 'ProgramArguments': argv,
                'RunAtLoad': True, 'ProcessType': 'Background',
                'StandardOutPath': str(logs / f'{suffix}.log'),
                'StandardErrorPath': str(logs / f'{suffix}.error.log')}
        if suffix == 'health':
            data.update(StartInterval=900, LimitLoadToSessionType='Background')
            config_path = config_path or release / 'config/studio.json'
        elif suffix == 'gateway':
            data['StartCalendarInterval'] = {'Hour': 3, 'Minute': 30}
        else:
            data['StartCalendarInterval'] = {'Hour': 3, 'Minute': 15}
        mode = 'fresh'
    if suffix == 'health':
        environment = data.get('EnvironmentVariables', {})
        if not isinstance(environment, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in environment.items()):
            raise ValueError('Installed environment requires review')
        endpoint = health_url if health_url is not None else environment.get('WORK_AGENT_BACKEND_HEALTH_URL')
        if endpoint is None:
            endpoint = base_url(declared_port(config_path)) + '/v1/models'
        endpoint = loopback_url(endpoint, '/v1/models')
        data['EnvironmentVariables'] = dict(environment, WORK_AGENT_BACKEND_HEALTH_URL=endpoint)
    # Only these observed files are guarded, not every possible interpreter/import dependency.
    dependencies += [Path(__file__).resolve(), Path(__file__).with_name('agent_support.py').resolve(),
                     Path(__file__).with_name('studio_config.py').resolve()]
    dependencies = list(dict.fromkeys(dependencies))
    for source in dependencies:
        if source not in observed:
            observed[source] = read_input(source)
    digests = {str(p): value['sha256'] for p, value in observed.items()}
    return {'data': data, 'domain': domain, 'mode': mode, 'execution_inputs': observed,
            'installed_input': original,
            'source_digests': digests,
            'review_scope': 'Hashes verify supplied bytes; a directory name or digest is not governance approval'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replace', action='store_true')
    parser.add_argument('--only', choices=['health', 'snapshot', 'gateway', 'all'], default='all')
    parser.add_argument('--script-root', type=Path)
    parser.add_argument('--reviewed-source-manifest', type=Path,
                        help='Caller-reviewed JSON map of release-relative paths to SHA256')
    parser.add_argument('--reviewed-snapshot-source-manifest', type=Path,
                        help='Caller-reviewed snapshot manifest required by --only all')
    parser.add_argument('--reviewed-gateway-source-manifest', type=Path,
                        help='Caller-reviewed gateway manifest required by --only all')
    parser.add_argument('--health-url')
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    if args.only == 'snapshot' and args.health_url is not None:
        parser.error('--health-url requires health selection')
    manifests = {}
    for argument, option in (
        (args.reviewed_source_manifest, '--reviewed-source-manifest'),
        (args.reviewed_snapshot_source_manifest, '--reviewed-snapshot-source-manifest'),
        (args.reviewed_gateway_source_manifest, '--reviewed-gateway-source-manifest'),
    ):
        if argument is None:
            continue
        try:
            reviewed = json.loads(argument.read_text())
        except (OSError, json.JSONDecodeError) as error:
            parser.error(f'{option} is not readable JSON: {error}')
        if not isinstance(reviewed, dict):
            parser.error('Reviewed manifest must be a path-to-SHA256 object')
        manifests[option] = reviewed
    if args.only == 'all':
        if args.reviewed_snapshot_source_manifest is None:
            parser.error('--only all with a fresh manifest requires --reviewed-snapshot-source-manifest')
        if args.reviewed_gateway_source_manifest is None:
            parser.error('--only all with a fresh manifest requires --reviewed-gateway-source-manifest')
    elif args.reviewed_snapshot_source_manifest is not None:
        parser.error('--reviewed-snapshot-source-manifest requires --only all')
    elif args.reviewed_gateway_source_manifest is not None:
        parser.error('--reviewed-gateway-source-manifest requires --only all')
    selected = ['health', 'snapshot', 'gateway'] if args.only == 'all' else [args.only]
    # Preflight only the selected jobs; no filesystem mutation before every selected plan is valid.
    plans = []
    for suffix in selected:
        if suffix == 'snapshot' and args.reviewed_source_manifest is not None:
            reviewed_hashes = manifests['--reviewed-snapshot-source-manifest']
        elif suffix == 'gateway' and args.reviewed_source_manifest is not None:
            reviewed_hashes = manifests['--reviewed-gateway-source-manifest']
        else:
            reviewed_hashes = manifests.get('--reviewed-source-manifest')
        plans.append(plan_agent(
            suffix, home=Path.home(), script_root=args.script_root,
            reviewed_hashes=reviewed_hashes, health_url=args.health_url,
            config_path=args.config))
    for plan in plans:
        outcome = install_agent(plan['data'], replace=args.replace, domain=plan['domain'],
                                execution_inputs=plan['execution_inputs'], expected_plist=plan['installed_input'])
        print(json.dumps({'monitor': plan['data']['Label'], 'mode': plan['mode'], 'domain': plan['domain'],
                          'outcome': outcome, 'source_digests': plan['source_digests'],
                          'review_scope': plan['review_scope']}))


if __name__ == '__main__':
    main()

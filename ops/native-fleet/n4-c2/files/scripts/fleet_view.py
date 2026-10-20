"""Pure fleet renderers and explicit-path, read-only CLI."""
import argparse
import hashlib
import sys
# Resolve the dependency by its installed file, never via environment import search.
import importlib.util
import pathlib
try:
    _cache_path = pathlib.Path(__file__).resolve(strict=True).parent / 'fleet_cache.py'
    if not _cache_path.is_file() or _cache_path.is_symlink():
        raise ImportError('fixed helper unavailable')
    _cache_spec = importlib.util.spec_from_file_location('fleet_cache', _cache_path)
    _cache = importlib.util.module_from_spec(_cache_spec)
    exec(compile(_cache_path.read_bytes(), str(_cache_path), 'exec'), _cache.__dict__)
    CacheError, canonical, parse_json = _cache.CacheError, _cache.canonical, _cache.parse_json
    read_bundle, read_bytes = _cache.read_bundle, _cache.read_bytes
except (Exception, SystemExit):
    print('Fleet UNKNOWN · helper缺失或无效')
    raise SystemExit(2) from None


def escaped(value, format):
    text = ''.join(' ' if ord(char) < 32 or ord(char) == 127 else char for char in str(value))
    if format == 'swiftbar':
        # No SwiftBar grammar or submenu prefix can originate in metadata.
        text = text.replace('|', '¦').replace('=', '≔')
        text = text.lstrip('-')
    else:
        text = text.replace('|', '\\|')
    return text[:256]


def _value(value):
    return '—' if value is None else '%g%%' % value


def _age(value):
    return '未知' if value is None else '%gs' % round(value, 1)


def unknown_document(code='INPUT_INVALID'):
    return dict(nodes={}, summary=dict(healthy=0, health_denominator=0, healthy_ratio=None),
                sources={}, technical_errors=[code], diagnostics=[code])


def render_fleet(document, format, inventory=None, include_title=True):
    """Render only supplied data; no filesystem, configuration, or I/O calls."""
    if format not in ('swiftbar', 'dashboard', 'inventory'):
        raise CacheError('FORMAT_INVALID')
    nodes = dict(document.get('nodes', {}))
    metadata = {}
    seen = {canonical(mid): mid for mid in nodes}
    if len(seen) != len(nodes):
        raise CacheError('DOCUMENT_ID_CONFLICT')
    if inventory is not None:
        if not isinstance(inventory, list) or len(inventory) > 250:
            raise CacheError('INVENTORY_INVALID')
        for item in inventory:
            if not isinstance(item, dict):
                raise CacheError('INVENTORY_INVALID')
            mid = item.get('id')
            cid = canonical(mid)
            if mid in metadata or (cid in seen and seen[cid] != mid):
                raise CacheError('INVENTORY_ID_CONFLICT')
            seen[cid] = mid
            metadata[mid] = {key: escaped(item.get(key, '—'), format) for key in ('role', 'alias', 'address')}
            if mid not in nodes:
                missing = dict(status='UNKNOWN', reason_code='NO_OBSERVATION', freshness='UNKNOWN', age_seconds=None,
                               cpu_load_pct=None, mem_pct=None, disk_pct=None, invalid_fields=[])
                nodes[mid] = dict(id=mid, display_status='UNKNOWN', policy_mode='UNKNOWN', state=missing, metrics=missing)
    summary = document['summary']
    count = ('%s/%s SSH成功' % (summary['healthy'], summary['health_denominator'])
             if summary.get('health_denominator') else 'UNKNOWN · 无当前有效样本')
    lines = []
    if format == 'swiftbar':
        if include_title:
            lines.extend(['Fleet ' + count + ' | color=' + ('red' if summary.get('hard_failure') else 'orange' if document.get('technical_errors') or not summary.get('health_denominator') or summary.get('unknown') or summary.get('stale') or summary.get('future') else 'green'), '---'])
        lines.append('Fleet · SSH/采集观测（非业务健康）')
    else:
        lines.extend(['## Fleet · SSH/采集观测', '', count + '（非业务健康）'])
    c2 = document.get('c2', {'status': 'UNKNOWN', 'ports': None, 'notifications': None})
    notifications = c2.get('notifications')
    lines.append('C2: %s · 端口 %s · 通知 %s · 业务健康 NOT_ASSESSED · migration_ready=false' % (
        escaped(c2['status'], format), escaped(c2['status'], format),
        'disabled/DISABLED_NOT_SENT (%s changes)' % len(notifications['changes']) if notifications else 'UNKNOWN'))
    if c2.get('ports'):
        for port in c2['ports']['records']:
            lines.append('端口 %s/%s tcp:%s · %s/%s · attempts=%s' % tuple(
                escaped(v, format) for v in (port['machine_id'], port['grant_id'], port['port'], port['status'], port['reason'], port['attempts'])))
    for name, source in document.get('sources', {}).items():
        lines.append('%s: %s · %s · 年龄 %s · %s' % (name, source['availability'], source['freshness'],
                     _age(source['age_seconds']), source['reason_code']))
    if format == 'inventory':
        lines.extend(['', '| id | 角色 | 地址 | 登记别名 | 状态/策略 | SSH | 采集 | CPU | 内存 | 磁盘 |',
                      '|---|---|---|---|---|---|---|---|---|---|'])
    for mid, node in sorted(nodes.items()):
        state, metric = node['state'], node['metrics']
        label = escaped(mid, format)
        ssh = '%s/%s %s %s' % (state['status'], state['reason_code'], state['freshness'], _age(state['age_seconds']))
        sampling = '%s/%s %s %s%s' % (metric['status'], metric['reason_code'], metric['freshness'], _age(metric['age_seconds']),
                   ' partial/UNKNOWN:' + ','.join(metric['invalid_fields']) if metric.get('invalid_fields') else '')
        values = [_value(metric.get(field)) for field in ('cpu_load_pct', 'mem_pct', 'disk_pct')]
        if format == 'inventory':
            meta = metadata.get(mid, {})
            lines.append('| ' + ' | '.join([label, meta.get('role', '—'), meta.get('address', '—'), meta.get('alias', '—'),
                         node['display_status'] + '/' + node['policy_mode'], ssh, sampling] + values) + ' |')
        else:
            lines.append('%s · %s · %s · SSH %s · 采集 %s · C%s M%s D%s' %
                         (label, node['display_status'], node['policy_mode'], ssh, sampling, *values))
    if not nodes:
        lines.append('UNKNOWN · 无可验证节点观测')
    if document.get('technical_errors'):
        lines.append('UNKNOWN · ' + ', '.join(document['technical_errors']))
    return '\n'.join(lines) + '\n'


def load_yaml_module():
    """Load existing PyYAML only from interpreter/account installation directories.

    Isolated Python omits user-site; do not re-enable .pth processing or add that
    directory to module search. The package gets only its explicit package path.
    """
    import os
    import pwd
    import sysconfig
    directories = [pathlib.Path(sysconfig.get_path('purelib'))]
    if sys.platform == 'darwin':
        home = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)
        userbase = home / 'Library' / 'Python' / sysconfig.get_python_version()
        directories.append(pathlib.Path(sysconfig.get_path('purelib', scheme='osx_framework_user',
                                                           vars={'userbase': str(userbase)})))
    for directory in directories:
        package = directory / 'yaml' / '__init__.py'
        if not package.is_file() or package.is_symlink():
            continue
        spec = importlib.util.spec_from_file_location('yaml', package,
                    submodule_search_locations=[str(package.parent)])
        module = importlib.util.module_from_spec(spec)
        previous = sys.modules.get('yaml')
        sys.modules['yaml'] = module
        no_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            exec(compile(package.read_bytes(), str(package), 'exec'), module.__dict__)
            return module
        except Exception:
            if previous is None:
                sys.modules.pop('yaml', None)
            else:
                sys.modules['yaml'] = previous
            raise CacheError('METADATA_YAML_UNAVAILABLE') from None
        finally:
            sys.dont_write_bytecode = no_bytecode
    raise CacheError('METADATA_YAML_UNAVAILABLE')


def load_inventory_yaml(path):
    """Explicit ordinary-entry metadata adapter; never used by pure renderer.

    Uses the consumers' existing PyYAML dependency only on this explicit path.
    Metadata supplies display/click labels, never observation or permission.
    """
    yaml = load_yaml_module()
    class UniqueLoader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise CacheError('METADATA_YAML_ALIAS')
            return super().compose_node(parent, index)
        def construct_mapping(self, node, deep=False):
            result = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=deep)
                if not isinstance(key, str) or key in result or key == '<<':
                    raise CacheError('METADATA_YAML_KEY')
                result[key] = self.construct_object(value_node, deep=deep)
            return result
    try:
        data = yaml.load(read_bytes(path)[0].decode('utf-8'), Loader=UniqueLoader)
        if not isinstance(data, dict) or not isinstance(data.get('machines'), list) or len(data['machines']) > 250:
            raise CacheError('METADATA_SCHEMA_INVALID')
        result = []
        seen = set()
        for machine in data['machines']:
            if not isinstance(machine, dict):
                raise CacheError('METADATA_SCHEMA_INVALID')
            mid = machine.get('id')
            cid = canonical(mid)
            if cid in seen:
                raise CacheError('METADATA_ID_CONFLICT')
            seen.add(cid)
            if 'tailscale' in machine and type(machine['tailscale']) is not bool:
                raise CacheError('METADATA_TYPE_INVALID')
            item = dict(id=mid, role=machine.get('role') or '—', alias=machine.get('ssh_alias') or '—',
                        address=machine.get('ip') or ('tailnet' if machine.get('tailscale') else '待补'))
            if any(not isinstance(value, str) or len(value) > 512 for value in item.values()):
                raise CacheError('METADATA_TYPE_INVALID')
            result.append(item)
        return result
    except (yaml.YAMLError, UnicodeError, RecursionError, TypeError, ValueError) as exc:
        if isinstance(exc, CacheError):
            raise
        raise CacheError('METADATA_INVALID') from None


def load_document(states, states_reason, metrics, metrics_reason, *, policy_file=None,
                  expected_policy_sha256=None, now_epoch=None, expected_helper_sha256=None, expected_c2_policy_sha256=None):
    if policy_file is not None and expected_policy_sha256 is not None:
        raise CacheError('POLICY_ARGUMENT_CONFLICT')
    if policy_file is not None:
        expected_policy_sha256 = hashlib.sha256(read_bytes(policy_file)[0]).hexdigest()
    return read_bundle(states, states_reason, metrics, metrics_reason,
                       expected_policy_sha256=expected_policy_sha256, now_epoch=now_epoch,
                       expected_helper_sha256=expected_helper_sha256, expected_c2_policy_sha256=expected_c2_policy_sha256)


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise CacheError('CLI_ARGUMENTS_INVALID')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = SafeParser(description=__doc__)
    parser.add_argument('--format', choices=('swiftbar', 'dashboard', 'inventory'), default='dashboard')
    for flag in ('states', 'states-reason', 'metrics', 'metrics-reason'):
        parser.add_argument('--' + flag, required=True)
    pin = parser.add_mutually_exclusive_group()
    pin.add_argument('--policy-file')
    pin.add_argument('--expected-policy-sha256')
    parser.add_argument('--now-epoch', type=float)
    parser.add_argument('--expected-helper-sha256')
    parser.add_argument('--expected-c2-policy-sha256')
    metadata = parser.add_mutually_exclusive_group()
    metadata.add_argument('--inventory-json')
    metadata.add_argument('--inventory-yaml', help='explicit bounded ordinary-entry registration metadata')
    if not argv:
        parser.print_help()
        return 0
    format = 'swiftbar' if 'swiftbar' in argv else 'inventory' if 'inventory' in argv else 'dashboard'
    try:
        args = parser.parse_args(argv)
        format = args.format
        document = load_document(args.states, args.states_reason, args.metrics, args.metrics_reason,
                  policy_file=args.policy_file, expected_policy_sha256=args.expected_policy_sha256, now_epoch=args.now_epoch,
                  expected_helper_sha256=args.expected_helper_sha256, expected_c2_policy_sha256=args.expected_c2_policy_sha256)
        inventory = parse_json(read_bytes(args.inventory_json)[0]) if args.inventory_json else load_inventory_yaml(args.inventory_yaml) if args.inventory_yaml else None
        output = render_fleet(document, format, inventory=inventory)
        print(output, end='')
        return 2 if document['technical_errors'] else 0
    except (CacheError, OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        print(render_fleet(unknown_document(), format), end='')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

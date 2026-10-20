#!/usr/bin/env python3
"""Fixed N4-C2 staged native helper launcher; no arguments prints help without file reads."""
import ctypes
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

UID = 501
MODEL = 'Mac17,6'
CELLAR = Path('/opt/homebrew/Cellar/python@3.15/3.15.0/Frameworks/Python.framework/Versions/3.15/bin/python3.15')
CODE_PIN = '2204efa97854bbdfa3bf0b0ddd55e5d7a39e3a296e7be9899490afec2f195bbc'
YAML_PIN = 'a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221'
MODES = ('plan-watch', 'plan-metrics', 'plan-cmd', 'cache-dashboard',
         'cache-inventory', 'cache-swiftbar', 'collect-watch', 'collect-metrics')
ALIASES = {i: i for i in ('mbp', 'y7000p', 'embp2014', 'tencent-sh', 'tencent-sv',
                         'aly', 'bj-aly', 'bd-bj', 'bwg2', 'bwg3', 'hk-vm', 'gcp', 'studio')}
ALIASES['mac-mini'] = 'mini'
LIMIT = 1024 * 1024
HELP = 'usage: native_fleet_launch.py --manifest <private launch.json> <mode>\nmodes: ' + ', '.join(MODES)


class Rejected(Exception):
    """A fixed public reason, never underlying private data."""


def require(condition, reason='INVALID'):
    if not condition:
        raise Rejected(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True).encode()


def hexpin(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None)
    return value


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'JSON_INVALID')
        result[key] = value
    return result


def nonfinite(_value):
    raise Rejected('JSON_INVALID')


def finite_float(value):
    result = float(value)
    require(math.isfinite(result), 'JSON_INVALID')
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite,
                      parse_float=finite_float)


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def safe_stat(info, directory=False, private=False):
    require((stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)), 'FILE_TYPE')
    require(info.st_uid in (0, UID) and not info.st_mode & 0o022, 'FILE_PERMISSIONS')
    if private:
        require(not info.st_mode & 0o077, 'FILE_PRIVATE')


# Populated only after the fixed UID/model checks in host_home succeed.
_VERIFIED_HOME = None


def shared_directory(path):
    return _VERIFIED_HOME is not None and path in {
        _VERIFIED_HOME, _VERIFIED_HOME / '.local/log'}


class PathAccess:
    """Keep no-follow directory FDs until basename access and mapping checks finish."""

    def __init__(self, path, directory=False):
        self.path = Path(path)
        require(self.path.is_absolute() and str(self.path) == os.path.normpath(str(self.path))
                and not str(self.path).startswith('//') and '\x00' not in str(self.path),
                'PATH_INVALID')
        self.directory = directory
        self.anchors = []

    @staticmethod
    def _matches(path, current, before):
        return current[:5] == before[:5] if shared_directory(path) else current == before

    def _open_directory(self, path, parent_fd=None, name='/'):
        before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        safe_stat(before, directory=True)
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=parent_fd)
        try:
            require(self._matches(path, stamp(os.fstat(fd)), stamp(before)), 'FILE_CHANGED')
            self.anchors.append((path, fd, parent_fd, name, stamp(before)))
        except BaseException:
            os.close(fd)
            raise
        return fd

    def __enter__(self):
        try:
            self.fd = self._open_directory(Path('/'))
            parts = self.path.parts[1:] if self.directory else self.path.parts[1:-1]
            current = Path('/')
            for part in parts:
                current /= part
                self.fd = self._open_directory(current, self.fd, part)
            self.verify()
            return self
        except BaseException:
            self.close()
            raise

    def verify(self):
        for path, fd, parent_fd, name, before in self.anchors:
            current = os.fstat(fd)
            named = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            safe_stat(current, directory=True)
            safe_stat(named, directory=True)
            # Keep the complete observation; only these two exact verified paths
            # may vary in size/mtime/ctime. Mode/owner/identity always remain pinned.
            require(self._matches(path, stamp(current), before)
                    and self._matches(path, stamp(named), before), 'FILE_CHANGED')

    def stat(self):
        return os.stat(self.path.name, dir_fd=self.fd, follow_symlinks=False)

    def close(self):
        failure = None
        while self.anchors:
            try:
                os.close(self.anchors.pop()[1])
            except OSError as error:
                failure = failure or error
        if failure is not None:
            raise failure

    def __exit__(self, _kind, _value, _traceback):
        try:
            self.verify()
        finally:
            self.close()


def path_stat(path):
    """No-follow basename metadata with retained and rechecked parent mappings."""
    with PathAccess(path) as access:
        before = access.stat()
        require(stamp(access.stat()) == stamp(before), 'FILE_CHANGED')
        return before


def read_link(path):
    with PathAccess(path) as access:
        before = access.stat()
        require(stat.S_ISLNK(before.st_mode) and before.st_uid in (0, UID), 'RUNTIME_INVALID')
        target = os.readlink(access.path.name, dir_fd=access.fd)
        require(stamp(access.stat()) == stamp(before), 'FILE_CHANGED')
        return before, target


def read_file(path, expected=None, private=False, executable=None, exact_mode=None, install_base=None):
    """Bounded no-follow nonblocking basename read through retained directory FDs."""
    with PathAccess(path) as access:
        if install_base is not None:
            for parent, _fd, _parent_fd, _name, observed in access.anchors:
                if parent == install_base or install_base in parent.parents:
                    require(observed[3] == UID and stat.S_IMODE(observed[2]) == 0o700,
                            'INSTALL_PERMISSIONS')
        before = access.stat()
        safe_stat(before, private=private)
        if exact_mode is not None:
            require(before.st_uid == UID and stat.S_IMODE(before.st_mode) == exact_mode,
                    'INSTALL_PERMISSIONS')
        require(before.st_size <= LIMIT, 'FILE_SIZE')
        if executable is not None:
            require(bool(before.st_mode & 0o111) == executable, 'FILE_MODE')
        fd = os.open(access.path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=access.fd)
        try:
            require(stamp(os.fstat(fd)) == stamp(before), 'FILE_CHANGED')
            chunks = []
            total = 0
            while True:
                chunk = os.read(fd, min(65536, LIMIT + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                require(total <= LIMIT, 'FILE_SIZE')
            raw = b''.join(chunks)
            require(stamp(os.fstat(fd)) == stamp(before), 'FILE_CHANGED')
        finally:
            os.close(fd)
        require(stamp(access.stat()) == stamp(before), 'FILE_CHANGED')
    if expected is not None:
        require(digest(raw) == hexpin(expected), 'HASH_MISMATCH')
    return raw


def directory_names(path):
    with PathAccess(path, directory=True) as access:
        with os.scandir(access.fd) as entries:
            names = []
            for entry in entries:
                names.append(entry.name)
                require(len(names) <= 32, 'DIRECTORY_CONTENTS')
        return set(names)


def host_home():
    global _VERIFIED_HOME
    _VERIFIED_HOME = None
    require(os.getuid() == UID and os.geteuid() == UID, 'HOST_UID')
    lib = ctypes.CDLL(None, use_errno=True)
    size = ctypes.c_size_t(128)
    value = ctypes.create_string_buffer(size.value)
    require(lib.sysctlbyname(b'hw.model', value, ctypes.byref(size), None, 0) == 0, 'HOST_MODEL')
    require(value.value.decode('ascii') == MODEL, 'HOST_MODEL')
    home_value = pwd.getpwuid(UID).pw_dir
    require(type(home_value) is str, 'PATH_INVALID')
    home = Path(home_value)
    require(home.is_absolute() and home_value == str(home)
            and home_value == os.path.normpath(home_value)
            and not str(home).startswith('//') and '\x00' not in str(home), 'PATH_INVALID')
    _VERIFIED_HOME = home
    return home


def exact_path(value, expected):
    require(type(value) is str and value == str(expected), 'PATH_INVALID')
    return expected


def child_path(value, parent, pattern):
    require(type(value) is str, 'PATH_INVALID')
    path = Path(value)
    require(path.parent == parent and re.fullmatch(pattern, path.name) is not None
            and value == str(path), 'PATH_INVALID')
    return path


def check_policy(raw):
    policy = parse(raw)
    require(type(policy) is dict and set(policy) == {'schema_version', 'machines'}, 'POLICY_INVALID')
    require(policy['schema_version'] == 'native-fleet.policy/v2', 'POLICY_INVALID')
    rows = policy['machines']
    require(type(rows) is list and len(rows) == 14, 'POLICY_INVALID')
    found = set()
    allowed_keys = set('id ssh_alias os role provider region ip ipv6 maintenance optional node_prefix services note allowed_actions inventory_only'.split())
    inventory = {'y7000p', 'embp2014', 'gcp', 'studio'}
    for row in rows:
        require(type(row) is dict and not set(row) - allowed_keys, 'POLICY_INVALID')
        ident = row.get('id')
        require(type(ident) is str and ident in ALIASES and ident not in found, 'POLICY_INVALID')
        found.add(ident)
        require(row.get('ssh_alias') == ALIASES[ident], 'POLICY_INVALID')
        for flag, expected in (('maintenance', ident == 'aly'),
                               ('optional', ident == 'embp2014'),
                               ('inventory_only', ident in inventory)):
            actual = row.get(flag, False)
            require(type(actual) is bool and actual == expected, 'POLICY_INVALID')
        actions = [] if ident in inventory or ident == 'aly' else ['watch', 'metrics']
        require(row.get('allowed_actions') == actions, 'POLICY_INVALID')
    require(found == set(ALIASES), 'POLICY_INVALID')


def check_runtime_startup(runtime):
    """Require exact startup directory sets and three direct fixed Cellar links."""
    python = runtime / 'bin/python'
    snapshots = []
    for directory, expected in (
            (runtime, {'.gitignore', 'bin', 'include', 'lib', 'pyvenv.cfg'}),
            (python.parent, {'Activate.ps1', 'activate', 'activate.csh', 'activate.fish',
                             'python', 'python3', 'python3.15'}),
            (runtime / 'lib', {'python3.15'}),
            (runtime / 'lib/python3.15', {'site-packages'})):
        before = path_stat(directory)
        require(before.st_uid == UID and stat.S_IMODE(before.st_mode) == 0o700,
                'INSTALL_PERMISSIONS')
        names = directory_names(directory)
        require(not any(name.lower().endswith('._pth') for name in names), 'RUNTIME_STARTUP')
        require(names == expected, 'RUNTIME_CONTENTS')
        snapshots.append((directory, stamp(before)))
    for name in ('python', 'python3', 'python3.15'):
        link = python.parent / name
        before, target = read_link(link)
        require(before.st_uid == UID and target == str(CELLAR), 'RUNTIME_INVALID')
        snapshots.append((link, stamp(before)))
    for path, before in snapshots:
        require(stamp(path_stat(path)) == before, 'FILE_CHANGED')
    return python


def check_runtime(manifest, runtime):
    python = check_runtime_startup(runtime)
    read_file(CELLAR, manifest['interpreter_sha256'], executable=True)
    read_file(runtime / 'pyvenv.cfg', manifest['pyvenv_cfg_sha256'])
    pins = manifest['pyyaml_files']
    require(type(pins) is list and len(pins) == 17 and digest(canonical(pins)) == YAML_PIN, 'RUNTIME_INVALID')
    site = runtime / 'lib/python3.15/site-packages'
    require(directory_names(site) == {'yaml'}, 'RUNTIME_CONTENTS')
    expected = {pin['name'] for pin in pins}
    require(len(expected) == 17 and directory_names(site / 'yaml') == expected, 'RUNTIME_CONTENTS')
    for pin in pins:
        require(type(pin) is dict and set(pin) == {'name', 'sha256'}
                and re.fullmatch(r'[a-z_]+\.py', pin['name']) is not None, 'RUNTIME_INVALID')
        read_file(site / 'yaml' / pin['name'], pin['sha256'], executable=False)
    return python


def ssh_paths(manifest, manifest_path, collect):
    if not collect:
        # Only no-follow metadata absence; never read these explicit plan placeholders.
        result = [manifest_path.parent / 'absent-ssh-config', manifest_path.parent / 'absent-known-hosts']
        for path in result:
            try:
                path_stat(path)
            except FileNotFoundError:
                continue
            raise Rejected('PLAN_PLACEHOLDER_EXISTS')
        return result
    paths = []
    for key in ('ssh_config', 'known_hosts'):
        item = manifest[key]
        require(type(item) is dict and set(item) == {'path', 'sha256'}, 'SSH_INPUT_INVALID')
        require(type(item['path']) is str, 'SSH_INPUT_INVALID')
        path = Path(item['path'])
        read_file(path, item['sha256'])
        paths.append(path)
    return paths


LAUNCH_SCHEMA = 'work-agent.native-fleet-launch/v2'
INPUTS_SCHEMA = 'work-agent.native-fleet-install-inputs/v2'
INSTALL_SCHEMA = 'work-agent.native-fleet-installation/v2'
PARENT_PIN = '6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868'
CODE_PATHS = {'files/scripts/' + name: name.endswith('.sh') for name in (
    'fleet-watch.sh', 'fleet-metrics.sh', 'fleet-cmd.sh', 'fleet_native.py',
    'fleet_cache.py', 'fleet_view.py', 'clash-dashboard.sh', 'clash-inventory.sh')}
CODE_PATHS['files/swiftbar/proxy-fleet.30s.sh'] = True
PIN_FIELDS = {'launcher_sha256', 'interpreter_sha256', 'pyvenv_cfg_sha256',
              'policy_sha256', 'c2_policy_sha256'}
LAUNCH_FIELDS = PIN_FIELDS | {
    'schema', 'activation_enabled', 'migration_ready', 'expected_uid', 'expected_model',
    'release_root', 'release_id', 'installation_manifest_sha256', 'runtime_root',
    'pyyaml_files', 'state_root', 'ssh_config', 'known_hosts'}
INPUT_FIELDS = PIN_FIELDS | {'schema', 'stage', 'source_head', 'code_manifest_sha256',
                            'code_sha256', 'pyyaml_files', 'runtime_content_sha256'}
INSTALL_FIELDS = {'schema', 'stage', 'status', 'activation_enabled', 'migration_ready',
                  'uid', 'model', 'computer_name', 'created_at', 'source_head',
                  'release_id', 'release', 'runtime', 'inputs', 'preparation_boundary'}


def exact_object(value, fields, reason):
    require(type(value) is dict and set(value) == fields, reason)


def yaml_pins(pins):
    require(type(pins) is list and len(pins) == 17, 'RUNTIME_INVALID')
    names = []
    for pin in pins:
        exact_object(pin, {'name', 'sha256'}, 'RUNTIME_INVALID')
        require(type(pin['name']) is str and re.fullmatch(r'[a-z_]+\.py', pin['name'])
                is not None, 'RUNTIME_INVALID')
        names.append(pin['name'])
        hexpin(pin['sha256'])
    require(names == sorted(set(names)) and digest(canonical(pins)) == YAML_PIN,
            'RUNTIME_INVALID')


def installed_file(path, expected, mode, base):
    """Exact private modes are checked on the same retained anchors used to read."""
    return read_file(path, expected, private=True, executable=bool(mode & 0o111),
                     exact_mode=mode, install_base=base)


def check_source(source):
    expected = dict(schema='work-agent.native-fleet-release-candidate/v2', stage='N4-C2',
                    source_base_sha='b3b6df05265ffeb2989d4e530376110c114429b3',
                    parent_manifest_sha256=PARENT_PIN, status='OFFLINE_VERIFIED_NOT_DEPLOYED',
                    deployment_enabled=False, migration_ready=False,
                    independent_review='APPROVED', runtime_policy='PRIVATE_NOT_INCLUDED')
    exact_object(source, set(expected) | {'files'}, 'CODE_PIN')
    require(all(type(source[k]) is type(v) and source[k] == v for k, v in expected.items()),
            'CODE_PIN')
    require(type(source['files']) is list and len(source['files']) == 9, 'CODE_PIN')
    found = {}
    for item in source['files']:
        exact_object(item, {'path', 'bundle_path', 'source_stage', 'source_sha256',
                            'candidate_sha256', 'executable'}, 'CODE_PIN')
        name = item['bundle_path']
        require(type(name) is str and name in CODE_PATHS and name not in found, 'CODE_PIN')
        require(item['path'] == 'sharedconf/ClashConfig/' + name[6:]
                and item['source_stage'] == 'N4' and type(item['executable']) is bool
                and item['executable'] == CODE_PATHS[name], 'CODE_PIN')
        hexpin(item['source_sha256'])
        found[name] = hexpin(item['candidate_sha256'])
    require(set(found) == set(CODE_PATHS), 'CODE_PIN')
    return found


def check_c2(raw, policy_pin):
    policy = parse(raw)
    expected = {'schema': 'native-fleet.c2-policy/v1', 'fleet_sha256': policy_pin,
                'ports_enabled': False, 'port_grants': [],
                'notifications': {'mode': 'disabled', 'decision': 'PENDING_RECIPIENT'}}
    exact_object(policy, set(expected), 'C2_POLICY_INVALID')
    require(type(policy['ports_enabled']) is bool and type(policy['port_grants']) is list
            and policy == expected, 'C2_POLICY_INVALID')


def validate(manifest_path, mode):
    home = host_home()
    info = path_stat(manifest_path)
    require(info.st_uid == UID and stat.S_IMODE(info.st_mode) == 0o600, 'FILE_PRIVATE')
    manifest = parse(read_file(manifest_path, private=True, exact_mode=0o600))
    exact_object(manifest, LAUNCH_FIELDS, 'MANIFEST_INVALID')
    require(manifest['schema'] == LAUNCH_SCHEMA, 'MANIFEST_INVALID')
    for key in ('activation_enabled', 'migration_ready'):
        require(type(manifest[key]) is bool, 'MANIFEST_INVALID')
    require(type(manifest['expected_uid']) is int and manifest['expected_uid'] == UID
            and type(manifest['expected_model']) is str and manifest['expected_model'] == MODEL,
            'HOST_PIN')
    for key in PIN_FIELDS | {'release_id', 'installation_manifest_sha256'}:
        hexpin(manifest[key])
    yaml_pins(manifest['pyyaml_files'])
    for key in ('release_root', 'runtime_root', 'state_root'):
        value = manifest[key]
        require(type(value) is str and Path(value).is_absolute()
                and value == str(Path(value)) and value == os.path.normpath(value), 'PATH_INVALID')
    for key in ('ssh_config', 'known_hosts'):
        item = manifest[key]
        if item is not None:
            exact_object(item, {'path', 'sha256'}, 'SSH_INPUT_INVALID')
            value = item['path']
            require(type(value) is str and Path(value).is_absolute()
                    and value == str(Path(value)) and value == os.path.normpath(value), 'SSH_INPUT_INVALID')
            hexpin(item['sha256'])
    collect = mode.startswith('collect-')
    require(not collect or (manifest['activation_enabled'] and manifest['migration_ready']), 'INACTIVE')
    # This reviewed profile cannot be activated by flipping launch booleans.
    require(manifest['activation_enabled'] is False and manifest['migration_ready'] is False,
            'INSTALL_STATE')
    require(manifest['ssh_config'] is None and manifest['known_hosts'] is None, 'SSH_INPUT_INVALID')
    base = home / '.local/share/native-fleet'
    ident = manifest['release_id']
    release = exact_path(manifest['release_root'], base / 'releases' / ident)
    runtime = child_path(manifest['runtime_root'], base / 'runtimes', r'n4-c2-[A-Za-z0-9][A-Za-z0-9._-]{0,121}')
    state = exact_path(manifest['state_root'], home / '.local/log')
    directory = base / 'launchers' / ('n4-c2-' + ident)
    launcher = Path(__file__).absolute()
    require(launcher == directory / 'native_fleet_launch.py'
            and manifest_path == directory / 'launch.json', 'PATH_INVALID')
    installed_file(manifest_path, None, 0o600, base)
    installed_file(launcher, manifest['launcher_sha256'], 0o500, base)
    source = parse(installed_file(directory / 'code-manifest.json', CODE_PIN, 0o400, base))
    code = check_source(source)
    install = parse(installed_file(release / 'installation-manifest.json',
                                  manifest['installation_manifest_sha256'], 0o400, base))
    exact_object(install, INSTALL_FIELDS, 'INSTALL_STATE')
    fixed = dict(schema=INSTALL_SCHEMA, stage='N4-C2', status='STAGED_INACTIVE',
                 activation_enabled=False, migration_ready=False, uid=UID, model=MODEL,
                 computer_name='mbp', release_id=ident, release=str(release), runtime=str(runtime),
                 preparation_boundary='STATIC_PREPARATION_ONLY_MODES_NOT_YET_RUN')
    require(all(type(install[k]) is type(v) and install[k] == v for k, v in fixed.items()), 'INSTALL_PIN')
    created = install['created_at']
    require(type(created) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z', created)
            is not None, 'INSTALL_PIN')
    datetime.datetime.fromisoformat(created[:-1] + '+00:00')
    inputs = install['inputs']
    exact_object(inputs, INPUT_FIELDS, 'INSTALL_PIN')
    require(inputs['schema'] == INPUTS_SCHEMA and inputs['stage'] == 'N4-C2', 'INSTALL_PIN')
    head = inputs['source_head']
    require(type(head) is str and re.fullmatch('[0-9a-f]{40}', head) is not None
            and type(install['source_head']) is str and install['source_head'] == head, 'INSTALL_PIN')
    require(inputs['code_manifest_sha256'] == CODE_PIN, 'CODE_PIN')
    exact_object(inputs['code_sha256'], set(CODE_PATHS), 'CODE_PIN')
    require(inputs['code_sha256'] == code, 'CODE_PIN')
    for key in PIN_FIELDS:
        require(type(inputs[key]) is str and hexpin(inputs[key]) == manifest[key], 'INSTALL_PIN')
    yaml_pins(inputs['pyyaml_files'])
    require(inputs['pyyaml_files'] == manifest['pyyaml_files'], 'INSTALL_PIN')
    content = {key: inputs[key] for key in ('interpreter_sha256', 'pyvenv_cfg_sha256', 'pyyaml_files')}
    require(hexpin(inputs['runtime_content_sha256']) == digest(canonical(content))
            and digest(canonical(inputs)) == ident, 'INSTALL_PIN')
    for item in source['files']:
        installed_file(release / 'ClashConfig' / item['bundle_path'][6:],
                       item['candidate_sha256'], 0o500 if item['executable'] else 0o400, base)
    policy = release / 'ClashConfig/fleet.yaml'
    check_policy(installed_file(policy, manifest['policy_sha256'], 0o400, base))
    c2_policy = release / 'ClashConfig/fleet-c2.json'
    check_c2(installed_file(c2_policy, manifest['c2_policy_sha256'], 0o400, base), manifest['policy_sha256'])
    include = path_stat(runtime / 'include')
    require(stat.S_ISDIR(include.st_mode) and include.st_uid == UID
            and stat.S_IMODE(include.st_mode) == 0o700, 'INSTALL_PERMISSIONS')
    python = check_runtime(manifest, runtime)
    cfg = installed_file(runtime / 'pyvenv.cfg', manifest['pyvenv_cfg_sha256'], 0o600, base).decode('utf-8')
    cfg_fields = {}
    for line in cfg.splitlines():
        if '=' in line:
            key, value = (part.strip() for part in line.split('=', 1))
            require(key not in cfg_fields, 'RUNTIME_INVALID')
            cfg_fields[key] = value
    require(cfg_fields.get('home') == str(CELLAR.parent)
            and cfg_fields.get('include-system-site-packages') == 'false', 'RUNTIME_INVALID')
    for pin in manifest['pyyaml_files']:
        installed_file(runtime / 'lib/python3.15/site-packages/yaml' / pin['name'],
                       pin['sha256'], 0o400, base)
    ssh_config, known_hosts = ssh_paths(manifest, manifest_path, collect)
    return {'python': python, 'release': release, 'state': state, 'policy': policy,
            'c2_policy': c2_policy, 'helper_sha256': code['files/scripts/fleet_native.py'],
            'c2_policy_sha256': manifest['c2_policy_sha256'],
            'ssh_config': ssh_config, 'known_hosts': known_hosts}


def build_command(mode, pins):
    require(mode in MODES, 'ARGUMENTS')
    root = pins['release'] / 'ClashConfig'
    argv = [str(pins['python']), '-I', '-B']
    if mode.startswith('cache-'):
        argv += [str(root / 'scripts/fleet_view.py'), '--format', mode[6:]]
        for flag, filename in (('states', 'fleet-states'), ('states-reason', 'fleet-states.reasons.json'),
                               ('metrics', 'fleet-metrics'), ('metrics-reason', 'fleet-metrics.reasons.json')):
            argv += ['--' + flag, str(pins['state'] / filename)]
        argv += ['--policy-file', str(pins['policy']),
                 '--expected-helper-sha256', pins['helper_sha256'],
                 '--expected-c2-policy-sha256', pins['c2_policy_sha256']]
        if mode == 'cache-inventory':
            argv += ['--inventory-yaml', str(pins['policy'])]
        return argv
    action, kind = mode.split('-')
    argv += [str(root / 'scripts/fleet_native.py'), kind, '--' + ('collect' if action == 'collect' else 'plan'),
                   '--fleet', str(pins['policy']), '--ssh-config', str(pins['ssh_config']),
                   '--known-hosts', str(pins['known_hosts']), '--state-root', str(pins['state']),
                   '--ssh-binary', '/usr/bin/ssh', '--timeout-seconds', '15']
    if kind == 'watch':
        argv += ['--c2-policy', str(pins['c2_policy'])]
    return argv


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv == ['--help']:
        print(HELP)
        return 0
    if len(argv) != 3 or argv[0] != '--manifest' or argv[2] not in MODES or argv[1].startswith('-'):
        print('ARGUMENTS', file=sys.stderr)
        return 2
    try:
        path = Path(argv[1])
        require(path.is_absolute() and not argv[1].startswith('//') and '\x00' not in argv[1]
                and argv[1] == str(path)
                and argv[1] == os.path.normpath(argv[1]), 'PATH_INVALID')
        pins = validate(path, argv[2])
        result = subprocess.run(build_command(argv[2], pins), shell=False, stdin=subprocess.DEVNULL, check=False)
        return result.returncode if result.returncode >= 0 else 128 - result.returncode
    except Rejected as error:
        print(str(error), file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        print('VALIDATION_FAILED', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())

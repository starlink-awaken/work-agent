"""Bounded, read-only native fleet cache reader. Python 3.9+, stdlib only."""
import datetime
import hashlib
import json
import math
import os
import re
import stat
import time

LIMIT = 2 * 1024 * 1024
MAX_NODES = 250
STATUSES = {'OK', 'SKIPPED', 'UNKNOWN', 'HOSTKEY', 'UNAUTHORIZED', 'TIMEOUT',
            'SSH_FAILED', 'PROCESS_START_FAILED', 'OUTPUT_LIMIT', 'STDIN_REJECTED', 'OUTPUT_INVALID'}
REASONS = STATUSES | {'MAINTENANCE', 'INVENTORY_ONLY', 'LEGACY_POLICY_PLAN_ONLY',
    'ACTION_NOT_ALLOWED', 'NO_SSH_ALIAS', 'WINDOWS_METRICS_UNSUPPORTED', 'OS_REQUIRES_REVIEW',
    'EXPLICIT_SSH_DATA_MISSING', 'SSH_ROUTE_REQUIRES_REVIEW', 'SSH_BUDGET_EXHAUSTED', 'DUPLICATE_ENDPOINT', 'PROBE_OUTPUT_INVALID'}
FIELDS = ('cpu_load_pct', 'mem_pct', 'disk_pct')
FACTS = ('load_per_cpu_percent', 'memory_percent', 'root_disk_percent')

class CacheError(ValueError):
    pass

def canonical(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', value):
        raise CacheError('ID_INVALID')
    return 'mini' if value == 'mac-mini' else value

def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def read_bytes(path):
    """O_NONBLOCK prevents a substituted FIFO from blocking during open."""
    for attempt in range(2):
        fd = None
        try:
            before = os.lstat(path)
            if not stat.S_ISREG(before.st_mode):
                raise CacheError('NOT_REGULAR')
            if before.st_size > LIMIT:
                raise CacheError('SIZE_LIMIT')
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0))
            first = os.fstat(fd)
            if not stat.S_ISREG(first.st_mode):
                raise CacheError('NOT_REGULAR')
            chunks = []
            length = 0
            while length <= LIMIT:
                chunk = os.read(fd, min(65536, LIMIT + 1 - length))
                if not chunk:
                    break
                chunks.append(chunk)
                length += len(chunk)
            if length > LIMIT:
                raise CacheError('SIZE_LIMIT')
            last = os.fstat(fd)
            current = os.lstat(path)
            if _identity(before) == _identity(first) == _identity(last) == _identity(current):
                return b''.join(chunks), first
        except FileNotFoundError:
            raise CacheError('MISSING') from None
        except OSError:
            raise CacheError('IO_INVALID') from None
        finally:
            if fd is not None:
                os.close(fd)
    raise CacheError('UNSTABLE')

def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise CacheError('DUPLICATE_JSON_KEY')
        result[key] = value
    return result

def _json_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise CacheError('NONFINITE_JSON')
    return number

def parse_json(raw):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs, parse_float=_json_float,
                          parse_constant=lambda value: (_ for _ in ()).throw(CacheError('NONFINITE_JSON')))
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise CacheError('JSON_INVALID') from None

def _epoch(value):
    if not isinstance(value, str):
        raise CacheError('TIME_INVALID')
    try:
        date = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
        if date.tzinfo is None:
            raise ValueError()
        return date.timestamp()
    except (ValueError, OverflowError):
        raise CacheError('TIME_INVALID') from None

def _number(value, index):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        if not math.isfinite(number) or number < 0 or (index > 0 and number > 100):
            return None
        return number
    except (ValueError, TypeError, OverflowError):
        return None

def _fresh(times, now, ttl):
    ages = [now - value for value in times]
    return ('FUTURE' if min(ages) < 0 else 'STALE' if max(ages) > ttl else 'FRESH', max(ages))

def require_no_recovery(legacy_path):
    """Existing recovery names are a hold, regardless of entry type/content.

    Never follow or read recovery entries. Bound directory scanning and use
    fixed errors; an inaccessible/oversized directory cannot prove recovery.
    """
    directory = os.path.dirname(os.path.abspath(legacy_path))
    pattern = re.escape(os.path.basename(legacy_path)) + r'\.recovery-[0-9a-f]{32}\.json'
    try:
        with os.scandir(directory) as entries:
            for count, entry in enumerate(entries):
                if count >= 1024:
                    raise CacheError('RECOVERY_CHECK_FAILED')
                if re.fullmatch(pattern, entry.name):
                    raise CacheError('PUBLISH_RECOVERY_UNRESOLVED')
    except FileNotFoundError:
        # Pair reads retain their existing MISSING result for an absent root.
        return
    except OSError:
        raise CacheError('RECOVERY_CHECK_FAILED') from None


def _source(legacy_path, reason_path, kind, pin, now, ttl, helper_pin=None):
    source = dict(availability='UNKNOWN', freshness='UNKNOWN', age_seconds=None,
                  pair_verified=False, policy_current=False, reason_code='UNKNOWN')
    try:
        # Recheck both path identities after the pair has been read. This is not
        # a multi-file transaction: digest disagreement always fails closed.
        require_no_recovery(legacy_path)
        legacy, li = read_bytes(legacy_path)
        reason, ri = read_bytes(reason_path)
        if (_identity(os.lstat(legacy_path)) != _identity(li) or
                _identity(os.lstat(reason_path)) != _identity(ri)):
            raise CacheError('UNSTABLE')
        require_no_recovery(legacy_path)
        data = parse_json(reason)
        if not isinstance(data, dict) or data.get('schema') != 'native-fleet.ssh-observation/v1' or data.get('kind') != kind:
            raise CacheError('SCHEMA_INVALID')
        if not isinstance(data.get('run_id'), str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', data['run_id']):
            raise CacheError('RUN_ID_INVALID')
        for key in ('fleet_sha256', 'helper_sha256', 'legacy_sha256'):
            if not isinstance(data.get(key), str) or not re.fullmatch('[0-9a-f]{64}', data[key]):
                raise CacheError('DIGEST_INVALID')
        if helper_pin is not None and data['helper_sha256'] != helper_pin:
            raise CacheError('HELPER_PIN_CHANGED')
        if hashlib.sha256(legacy).hexdigest() != data['legacy_sha256']:
            raise CacheError('PAIR_DIGEST_MISMATCH')
        records = data.get('records')
        if not isinstance(records, list) or len(records) > MAX_NODES:
            raise CacheError('RECORDS_INVALID')
        generated = _epoch(data.get('generated_at'))
        try:
            lines = legacy.decode('utf-8').splitlines()
        except UnicodeError:
            raise CacheError('UTF8_INVALID') from None
        if len(lines) > MAX_NODES:
            raise CacheError('NODE_LIMIT')
        rows = {}
        aliases = set()
        for line in lines:
            parts = line.split('|')
            cid = canonical(parts[0])
            if parts[0] in rows or cid in aliases:
                raise CacheError('DUPLICATE_OR_CANONICAL_ID')
            if kind == 'watch':
                if len(parts) != 2 or parts[1] not in ('up', 'down'):
                    raise CacheError('LEGACY_FORMAT_INVALID')
            elif len(parts) != 5 or parts[1] not in ('ok', 'down', 'unreach'):
                raise CacheError('LEGACY_FORMAT_INVALID')
            rows[parts[0]] = parts[1:]
            aliases.add(cid)
        result = {}
        aliases = set()
        expected_ids = set()
        all_times = [li.st_mtime, ri.st_mtime, generated]
        for record in records:
            if not isinstance(record, dict):
                raise CacheError('RECORD_INVALID')
            mid = record.get('id')
            cid = canonical(mid)
            if mid in result or cid in aliases:
                raise CacheError('DUPLICATE_OR_CANONICAL_ID')
            aliases.add(cid)
            for flag in ('maintenance', 'optional', 'inventory_only'):
                if type(record.get(flag)) is not bool:
                    raise CacheError('FLAG_INVALID')
            inventory_null = (record.get('alias') is None and mid in {'gcp', 'studio'}
                              and record['inventory_only'] and record.get('status') == 'SKIPPED'
                              and record.get('reason') in {'INVENTORY_ONLY', 'MAINTENANCE'}
                              and type(record.get('attempts')) is int and record['attempts'] == 0
                              and record.get('facts') == {})
            if not inventory_null and (not isinstance(record.get('alias'), str) or len(record['alias']) > 128):
                raise CacheError('ALIAS_INVALID')
            status = record.get('status')
            reason_code = record.get('reason')
            if status not in STATUSES or (reason_code is not None and reason_code not in REASONS):
                raise CacheError('STATUS_INVALID')
            skips = {'MAINTENANCE', 'INVENTORY_ONLY', 'LEGACY_POLICY_PLAN_ONLY', 'ACTION_NOT_ALLOWED', 'NO_SSH_ALIAS', 'WINDOWS_METRICS_UNSUPPORTED', 'OS_REQUIRES_REVIEW', 'DUPLICATE_ENDPOINT'}
            if status == 'SKIPPED' and reason_code not in skips:
                raise CacheError('STATUS_REASON_CONFLICT')
            if status == 'UNKNOWN' and reason_code not in {'EXPLICIT_SSH_DATA_MISSING', 'SSH_ROUTE_REQUIRES_REVIEW', 'SSH_BUDGET_EXHAUSTED'}:
                raise CacheError('STATUS_REASON_CONFLICT')
            if status not in {'OK', 'SKIPPED', 'UNKNOWN', 'OUTPUT_INVALID'} and reason_code != status:
                raise CacheError('STATUS_REASON_CONFLICT')
            if status == 'OUTPUT_INVALID' and reason_code != 'PROBE_OUTPUT_INVALID':
                raise CacheError('STATUS_REASON_CONFLICT')
            if status == 'OK' and reason_code is not None:
                raise CacheError('STATUS_REASON_CONFLICT')
            if status != 'OK' and reason_code is None:
                raise CacheError('STATUS_REASON_CONFLICT')
            if record['maintenance'] and (status != 'SKIPPED' or reason_code != 'MAINTENANCE'):
                raise CacheError('POLICY_REASON_CONFLICT')
            if record['inventory_only'] and not record['maintenance'] and (status != 'SKIPPED' or reason_code != 'INVENTORY_ONLY'):
                raise CacheError('POLICY_REASON_CONFLICT')
            if reason_code == 'MAINTENANCE' and not record['maintenance']:
                raise CacheError('POLICY_REASON_CONFLICT')
            if reason_code == 'INVENTORY_ONLY' and not record['inventory_only']:
                raise CacheError('POLICY_REASON_CONFLICT')
            if type(record.get('attempts')) is not int or record['attempts'] not in (0, 1):
                raise CacheError('ATTEMPTS_INVALID')
            if (status in {'OK', 'SSH_FAILED', 'TIMEOUT', 'HOSTKEY', 'UNAUTHORIZED', 'OUTPUT_INVALID', 'OUTPUT_LIMIT', 'STDIN_REJECTED', 'PROCESS_START_FAILED'} and record['attempts'] != 1) or (status in {'SKIPPED', 'UNKNOWN'} and record['attempts'] != 0):
                raise CacheError('ATTEMPTS_CONFLICT')
            facts = record.get('facts')
            if not isinstance(facts, dict):
                raise CacheError('FACTS_INVALID')
            if (kind == 'watch' or status != 'OK') and facts:
                raise CacheError('FACTS_CONFLICT')
            observed = _epoch(record.get('observed_at'))
            all_times.append(observed)
            row = rows.get(mid)
            omitted = kind == 'metrics' and reason_code == 'WINDOWS_METRICS_UNSUPPORTED'
            if not omitted:
                expected_ids.add(mid)
            if omitted:
                if row is not None or status != 'SKIPPED':
                    raise CacheError('LEGACY_STATUS_CONFLICT')
            elif row is None:
                raise CacheError('ID_SET_MISMATCH')
            elif kind == 'watch':
                if row[0] != ('up' if status == 'OK' else 'down'):
                    raise CacheError('LEGACY_STATUS_CONFLICT')
            else:
                expected_status = 'ok' if status == 'OK' else 'down' if status == 'SKIPPED' else 'unreach'
                if row[0] != expected_status:
                    raise CacheError('LEGACY_STATUS_CONFLICT')
                if status != 'OK' and row[1:] != ['-', '-', '-']:
                    raise CacheError('FACTS_CONFLICT')
            numbers = dict.fromkeys(FIELDS)
            invalid = []
            if kind == 'metrics' and status == 'OK':
                if set(facts) != set(FACTS):
                    raise CacheError('FACTS_INVALID')
                for index, (field, fact) in enumerate(zip(FIELDS, FACTS)):
                    left = _number(row[index + 1], index)
                    right = _number(facts[fact], index)
                    if left != right or (left is None and str(row[index + 1]) != str(facts[fact])):
                        raise CacheError('FACTS_CONFLICT')
                    numbers[field] = right
                    if right is None:
                        invalid.append(field)
            freshness, age = _fresh([li.st_mtime, ri.st_mtime, generated, observed], now, ttl)
            result[mid] = dict(id=mid, canonical_id=cid, status=status,
                reason_code=reason_code or 'OK', freshness=freshness, age_seconds=age,
                pair_verified=True, maintenance=record['maintenance'], optional=record['optional'],
                inventory_only=record['inventory_only'], invalid_fields=invalid, **numbers)
        if set(rows) != expected_ids:
            raise CacheError('ID_SET_MISMATCH')
        freshness, age = _fresh(all_times, now, ttl)
        current = bool(pin and pin == data['fleet_sha256'])
        source.update(availability='AVAILABLE', freshness=freshness, age_seconds=age,
                      pair_verified=True, policy_current=current,
                      reason_code='OK' if current else 'POLICY_UNPINNED_OR_CHANGED')
        errors = [] if current else ['POLICY_UNPINNED_OR_CHANGED']
        for rec in result.values():
            if rec['status'] in {'HOSTKEY', 'UNAUTHORIZED', 'PROCESS_START_FAILED', 'OUTPUT_LIMIT', 'STDIN_REJECTED', 'OUTPUT_INVALID', 'UNKNOWN'}:
                errors.append(rec['reason_code'])
        source["_snapshot"] = data
        return source, result, errors
    except (CacheError, OSError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        code = str(exc) if isinstance(exc, CacheError) else 'INPUT_INVALID'
        source['reason_code'] = code
        return source, {}, [code]


PORT_REASONS = {"TCP_CONNECTED", "CONNECTION_REFUSED", "CONNECT_TIMEOUT", "NETWORK_ERROR", "BUDGET_EXHAUSTED",
    "DISABLED", "MAINTENANCE", "INVENTORY_ONLY", "LEGACY_POLICY_PLAN_ONLY", "ACTION_NOT_ALLOWED", "NO_SSH_ALIAS",
    "ROUTE_REQUIRES_REVIEW", "SSH_NOT_SUCCESSFUL", "VANTAGE_MISMATCH", "OPTIONAL_SUPPRESSED"}


def _pin(value, nullable=False):
    return (nullable and value is None) or (isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None)


def _exact(value, keys):
    if type(value) is not dict or set(value) != set(keys.split()):
        raise CacheError('C2_STRUCTURE_INVALID')


def _validate_extensions(extension, data, c2_pin, now, ttl):
    _exact(extension, 'schema c2_policy_sha256 ports notifications')
    if extension['schema'] != 'native-fleet.c2-observation/v1' or not _pin(extension['c2_policy_sha256'], True):
        raise CacheError('C2_SCHEMA_INVALID')
    if extension['c2_policy_sha256'] != c2_pin:
        raise CacheError('C2_POLICY_PIN_CHANGED')
    ports, notifications = extension['ports'], extension['notifications']
    _exact(ports, 'coverage records')
    if ports['coverage'] not in {'NOT_CONFIGURED', 'DISABLED', 'CONFIGURED'} or type(ports['records']) is not list or len(ports['records']) > 64:
        raise CacheError('C2_PORTS_INVALID')
    if (ports['coverage'] == 'NOT_CONFIGURED') != (c2_pin is None):
        raise CacheError('C2_COVERAGE_CONFLICT')
    ssh = {r['id']: r for r in data['records']}
    grants, targets = set(), set()
    for record in ports['records']:
        _exact(record, 'grant_id machine_id protocol port route vantage status reason attempts observed_at duration_seconds business_health')
        gid = record['grant_id']
        canonical(gid)
        mid = record['machine_id']
        if mid not in ssh or gid in grants or (mid, record['port']) in targets:
            raise CacheError('C2_PORT_ID_INVALID')
        grants.add(gid)
        targets.add((mid, record['port']))
        if record['protocol'] != 'tcp' or type(record['port']) is not int or not 1 <= record['port'] <= 65535 or record['route'] != 'DIRECT' or record['vantage'] != 'MBP_UID501_Mac17,6':
            raise CacheError('C2_PORT_TARGET_INVALID')
        if record['status'] not in {'OPEN', 'CLOSED', 'TIMEOUT', 'UNKNOWN', 'SKIPPED'} or record['reason'] not in PORT_REASONS:
            raise CacheError('C2_PORT_STATUS_INVALID')
        expected = {'OPEN': 'TCP_CONNECTED', 'CLOSED': 'CONNECTION_REFUSED', 'TIMEOUT': 'CONNECT_TIMEOUT', 'UNKNOWN': 'NETWORK_ERROR'}
        if type(record['attempts']) is not int or record['attempts'] not in ({0, 1} if record['status'] == 'UNKNOWN' else {0} if record['status'] == 'SKIPPED' else {1}):
            raise CacheError('C2_PORT_ATTEMPTS_INVALID')
        if ((record['status'] in expected and record['reason'] != expected[record['status']]) or
                (record['status'] == 'SKIPPED' and record['reason'] in set(expected.values()))):
            raise CacheError('C2_PORT_STATUS_CONFLICT')
        if record['attempts'] and (ssh[mid]['status'] != 'OK' or ssh[mid]['attempts'] != 1 or ssh[mid]['maintenance'] or ssh[mid]['inventory_only'] or ports['coverage'] != 'CONFIGURED'):
            raise CacheError('C2_PORT_PERMISSION_CONFLICT')
        duration = record['duration_seconds']
        if type(duration) not in (int, float) or not math.isfinite(duration) or not 0 <= duration <= 15 or record['business_health'] != 'NOT_ASSESSED':
            raise CacheError('C2_PORT_DURATION_INVALID')
        freshness, _ = _fresh([_epoch(record['observed_at'])], now, ttl)
        if freshness != 'FRESH':
            raise CacheError('C2_PORT_' + freshness)
    if ports['coverage'] == 'NOT_CONFIGURED' and ports['records']:
        raise CacheError('C2_COVERAGE_CONFLICT')
    _exact(notifications, 'mode decision delivery migration_ready baselines changes reasons')
    if notifications['mode'] != 'disabled' or notifications['decision'] != 'PENDING_RECIPIENT' or notifications['delivery'] != 'DISABLED_NOT_SENT' or notifications['migration_ready'] is not False:
        raise CacheError('C2_NOTIFICATION_MODE_INVALID')
    if type(notifications['baselines']) is not dict or len(notifications['baselines']) > MAX_NODES or type(notifications['changes']) is not list or len(notifications['changes']) > MAX_NODES:
        raise CacheError('C2_BASELINES_INVALID')
    reasons = notifications['reasons']
    if type(reasons) is not dict or set(reasons) != set(ssh) or any(not isinstance(v, str) or not re.fullmatch('[A-Z0-9_]{1,96}', v) for v in reasons.values()):
        raise CacheError('C2_NOTIFICATION_REASONS_INVALID')
    for mid, baseline in notifications['baselines'].items():
        if mid not in ssh or any(ssh[mid][flag] for flag in ('maintenance', 'inventory_only', 'optional')):
            raise CacheError('C2_BASELINE_ID_INVALID')
        _exact(baseline, 'state observed_at observation_id fleet_sha256 helper_sha256 c2_policy_sha256')
        if baseline['state'] not in {'UP', 'DOWN'} or not _pin(baseline['observation_id']) or any(baseline[k] != v for k, v in {'fleet_sha256': data['fleet_sha256'], 'helper_sha256': data['helper_sha256'], 'c2_policy_sha256': c2_pin}.items()):
            raise CacheError('C2_BASELINE_PIN_INVALID')
        # Expired definitive baselines are harmless carry candidates: the pure
        # calculator expires them. Future or after-publication times are invalid.
        when = _epoch(baseline['observed_at'])
        if when > now or when > _epoch(data['generated_at']) or when > _epoch(ssh[mid]['observed_at']):
            raise CacheError('C2_BASELINE_FUTURE')
        record = ssh[mid]
        state = ('UP' if record['status'] == 'OK' else 'DOWN' if record['status'] in {'SSH_FAILED', 'TIMEOUT'} else None) if record['attempts'] == 1 else None
        if state is not None:
            observation_id = hashlib.sha256(json.dumps([data['run_id'], mid], separators=(',', ':')).encode()).hexdigest()
            if baseline['state'] != state or baseline['observed_at'] != record['observed_at'] or baseline['observation_id'] != observation_id:
                raise CacheError('C2_BASELINE_OBSERVATION_CONFLICT')
    for mid, record in ssh.items():
        if record['attempts'] == 1 and record['status'] in {'OK', 'SSH_FAILED', 'TIMEOUT'} and not any(record[flag] for flag in ('maintenance', 'inventory_only', 'optional')) and mid not in notifications['baselines']:
            raise CacheError('C2_BASELINE_MISSING')
    seen = set()
    for event in notifications['changes']:
        _exact(event, 'machine_id previous_observation_id observation_id transition event_id delivery')
        mid = event['machine_id']
        if mid not in notifications['baselines'] or mid in seen or event['transition'] not in {'UP_TO_DOWN', 'DOWN_TO_UP'} or event['delivery'] != 'DISABLED_NOT_SENT':
            raise CacheError('C2_CHANGE_INVALID')
        seen.add(mid)
        if not all(_pin(event[k]) for k in ('previous_observation_id', 'observation_id', 'event_id')):
            raise CacheError('C2_CHANGE_ID_INVALID')
        content = {k: event[k] for k in ('machine_id', 'previous_observation_id', 'observation_id', 'transition')}
        if hashlib.sha256(json.dumps(content, sort_keys=True, separators=(',', ':')).encode()).hexdigest() != event['event_id']:
            raise CacheError('C2_CHANGE_ID_INVALID')
        baseline = notifications['baselines'][mid]
        if baseline['observation_id'] != event['observation_id'] or baseline['state'] != event['transition'].split('_TO_')[1]:
            raise CacheError('C2_CHANGE_BASELINE_CONFLICT')
    return extension


def read_watch_snapshot(states, reasons, expected_policy_sha256, expected_helper_sha256, expected_c2_policy_sha256, now_epoch):
    """One strict watch pair; does not touch metrics or create any file."""
    if type(now_epoch) not in (int, float) or not math.isfinite(now_epoch):
        raise CacheError('TIME_ARGUMENT_INVALID')
    if not _pin(expected_policy_sha256) or not _pin(expected_helper_sha256) or not _pin(expected_c2_policy_sha256, True):
        raise CacheError('EXPECTED_PIN_INVALID')
    source, records, errors = _source(states, reasons, 'watch', expected_policy_sha256, now_epoch, 7200, expected_helper_sha256)
    data = source.pop('_snapshot', {})
    result = dict(trusted=False, reason=source['reason_code'], source=source, records=[], extensions={}, run_id=data.get('run_id'))
    if not source['pair_verified'] or not source['policy_current']:
        return result
    if source['freshness'] != 'FRESH':
        result['reason'] = source['freshness']
        return result
    if 'extensions' not in data:
        result['reason'] = 'NOT_MIGRATED'
        return result
    try:
        extension = _validate_extensions(data['extensions'], data, expected_c2_policy_sha256, now_epoch, 7200)
    except (CacheError, TypeError, ValueError, KeyError, OverflowError) as exc:
        result['reason'] = str(exc) if isinstance(exc, CacheError) else 'C2_STRUCTURE_INVALID'
        return result
    result.update(trusted=True, reason='OK', records=data['records'], extensions=extension)
    return result


def read_bundle(states, states_reason, metrics, metrics_reason, *, expected_policy_sha256=None,
                ttl_seconds=7200, now_epoch=None, expected_helper_sha256=None, expected_c2_policy_sha256=None):
    now = time.time() if now_epoch is None else now_epoch
    if type(now) not in (float, int) or not math.isfinite(now) or type(ttl_seconds) not in (float, int) or not math.isfinite(ttl_seconds) or ttl_seconds < 0:
        raise CacheError('TIME_ARGUMENT_INVALID')
    if expected_policy_sha256 is not None and (not isinstance(expected_policy_sha256, str) or not re.fullmatch('[0-9a-f]{64}', expected_policy_sha256)):
        raise CacheError('POLICY_PIN_INVALID')
    ss, sr, se = _source(states, states_reason, 'watch', expected_policy_sha256, now, ttl_seconds)
    ms, mr, me = _source(metrics, metrics_reason, 'metrics', expected_policy_sha256, now, ttl_seconds)
    data = ss.pop('_snapshot', {})
    ms.pop('_snapshot', None)
    c2 = dict(status='UNKNOWN', ports=None, notifications=None, business_health='NOT_ASSESSED')
    try:
        if expected_helper_sha256 is not None and not _pin(expected_helper_sha256):
            raise CacheError('HELPER_PIN_INVALID')
        if not _pin(expected_c2_policy_sha256, True):
            raise CacheError('C2_POLICY_PIN_INVALID')
        if not ss['pair_verified'] or not ss['policy_current']:
            raise CacheError('C2_SSH_PAIR_UNKNOWN')
        if ss['freshness'] != 'FRESH':
            raise CacheError('C2_' + ss['freshness'])
        if 'extensions' not in data:
            c2['status'] = 'NOT_MIGRATED'
        else:
            if expected_helper_sha256 is None or data.get('helper_sha256') != expected_helper_sha256:
                raise CacheError('HELPER_UNPINNED_OR_CHANGED')
            extension = _validate_extensions(data['extensions'], data, expected_c2_policy_sha256, now, ttl_seconds)
            c2.update(status=extension['ports']['coverage'], ports=extension['ports'], notifications=extension['notifications'])
    except (CacheError, TypeError, ValueError, KeyError, OverflowError) as exc:
        se.append(str(exc) if isinstance(exc, CacheError) else 'C2_STRUCTURE_INVALID')
    # Reject collisions across the two independent sources too.
    ids = sorted(set(sr) | set(mr))
    seen = {}
    collision = False
    for mid in ids:
        cid = canonical(mid)
        if cid in seen and seen[cid] != mid:
            collision = True
        seen[cid] = mid
    if len(ids) > MAX_NODES:
        sr, mr, ids = {}, {}, []
        for source in (ss, ms):
            source.update(availability='UNKNOWN', pair_verified=False, reason_code='NODE_LIMIT')
        se.append('NODE_LIMIT')
    if collision:
        sr, mr = {}, {}
        for source in (ss, ms):
            source.update(availability='UNKNOWN', pair_verified=False, reason_code='CANONICAL_ID_CONFLICT')
        se.append('CANONICAL_ID_CONFLICT')
    nodes = {}
    summary = dict.fromkeys(('healthy', 'hard_failure', 'unknown', 'stale', 'future', 'maintenance', 'optional_offline', 'inventory_only'), 0)
    for mid in ids:
        outputs = []
        for source, records in ((ss, sr), (ms, mr)):
            rec = records.get(mid)
            base = dict(status='UNKNOWN', reason_code=source['reason_code'] if source['reason_code'] != 'OK' else 'NO_OBSERVATION', freshness=source['freshness'],
                        age_seconds=source['age_seconds'], pair_verified=source['pair_verified'],
                        cpu_load_pct=None, mem_pct=None, disk_pct=None, invalid_fields=[])
            if rec:
                base.update({key: rec[key] for key in base})
                if not source['policy_current']:
                    base.update(status='UNKNOWN', reason_code='POLICY_UNPINNED_OR_CHANGED')
                elif rec['freshness'] != 'FRESH':
                    base.update(status=rec['freshness'], reason_code=rec['freshness'])
            if base['status'] != 'OK':
                for field in FIELDS:
                    base[field] = None
            outputs.append(base)
        state, metric = outputs
        record = sr.get(mid)
        valid_state = bool(record and ss['policy_current'] and record['freshness'] == 'FRESH')
        mode = 'UNKNOWN'
        display = state['status']
        if valid_state:
            mode = 'REQUIRED'
            if record['maintenance']:
                mode = display = 'MAINTENANCE'
            elif record['inventory_only']:
                mode = display = 'INVENTORY_ONLY'
            elif record['optional']:
                mode = 'OPTIONAL'
                if state['status'] in ('SSH_FAILED', 'TIMEOUT'):
                    display = 'OPTIONAL_OFFLINE'
            if display not in ('OK', 'SSH_FAILED', 'TIMEOUT', 'MAINTENANCE', 'INVENTORY_ONLY', 'OPTIONAL_OFFLINE'):
                display = 'UNKNOWN'
        hard = valid_state and display in ('SSH_FAILED', 'TIMEOUT')
        eligible = valid_state and (display == 'OK' or hard)
        key = 'healthy' if display == 'OK' else 'hard_failure' if hard else display.lower()
        summary[key if key in summary else 'unknown'] += 1
        nodes[mid] = dict(id=mid, canonical_id=canonical(mid), state=state, metrics=metric,
                          policy_mode=mode, health_eligible=bool(eligible), hard_failure=bool(hard),
                          display_status=display)
    denominator = summary['healthy'] + summary['hard_failure']
    summary.update(health_denominator=denominator, healthy_ratio=summary['healthy'] / denominator if denominator else None)
    return dict(schema='native-fleet.cache-view/v1', generated_at=datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat(),
                ttl_seconds=ttl_seconds, sources=dict(states=ss, metrics=ms), nodes=nodes,
                c2=c2, summary=summary, diagnostics=sorted(set(se + me)), technical_errors=sorted(set(se + me)))

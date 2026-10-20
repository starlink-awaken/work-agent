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
    'EXPLICIT_SSH_DATA_MISSING', 'SSH_ROUTE_REQUIRES_REVIEW', 'DUPLICATE_ENDPOINT', 'PROBE_OUTPUT_INVALID'}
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

def _source(legacy_path, reason_path, kind, pin, now, ttl):
    source = dict(availability='UNKNOWN', freshness='UNKNOWN', age_seconds=None,
                  pair_verified=False, policy_current=False, reason_code='UNKNOWN')
    try:
        # Recheck both path identities after the pair has been read. This is not
        # a multi-file transaction: digest disagreement always fails closed.
        legacy, li = read_bytes(legacy_path)
        reason, ri = read_bytes(reason_path)
        if (_identity(os.lstat(legacy_path)) != _identity(li) or
                _identity(os.lstat(reason_path)) != _identity(ri)):
            raise CacheError('UNSTABLE')
        data = parse_json(reason)
        if not isinstance(data, dict) or data.get('schema') != 'native-fleet.ssh-observation/v1' or data.get('kind') != kind:
            raise CacheError('SCHEMA_INVALID')
        if not isinstance(data.get('run_id'), str) or not data['run_id'] or len(data['run_id']) > 128:
            raise CacheError('RUN_ID_INVALID')
        for key in ('fleet_sha256', 'helper_sha256', 'legacy_sha256'):
            if not isinstance(data.get(key), str) or not re.fullmatch('[0-9a-f]{64}', data[key]):
                raise CacheError('DIGEST_INVALID')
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
            if not isinstance(record.get('alias'), str) or len(record['alias']) > 128:
                raise CacheError('ALIAS_INVALID')
            status = record.get('status')
            reason_code = record.get('reason')
            if status not in STATUSES or (reason_code is not None and reason_code not in REASONS):
                raise CacheError('STATUS_INVALID')
            skips = {'MAINTENANCE', 'INVENTORY_ONLY', 'LEGACY_POLICY_PLAN_ONLY', 'ACTION_NOT_ALLOWED', 'NO_SSH_ALIAS', 'WINDOWS_METRICS_UNSUPPORTED', 'OS_REQUIRES_REVIEW', 'DUPLICATE_ENDPOINT'}
            if status == 'SKIPPED' and reason_code not in skips:
                raise CacheError('STATUS_REASON_CONFLICT')
            if status == 'UNKNOWN' and reason_code not in {'EXPLICIT_SSH_DATA_MISSING', 'SSH_ROUTE_REQUIRES_REVIEW'}:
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
        return source, result, errors
    except (CacheError, OSError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        code = str(exc) if isinstance(exc, CacheError) else 'INPUT_INVALID'
        source['reason_code'] = code
        return source, {}, [code]

def read_bundle(states, states_reason, metrics, metrics_reason, *, expected_policy_sha256=None,
                ttl_seconds=7200, now_epoch=None):
    now = time.time() if now_epoch is None else now_epoch
    if type(now) not in (float, int) or not math.isfinite(now) or type(ttl_seconds) not in (float, int) or not math.isfinite(ttl_seconds) or ttl_seconds < 0:
        raise CacheError('TIME_ARGUMENT_INVALID')
    if expected_policy_sha256 is not None and (not isinstance(expected_policy_sha256, str) or not re.fullmatch('[0-9a-f]{64}', expected_policy_sha256)):
        raise CacheError('POLICY_PIN_INVALID')
    ss, sr, se = _source(states, states_reason, 'watch', expected_policy_sha256, now, ttl_seconds)
    ms, mr, me = _source(metrics, metrics_reason, 'metrics', expected_policy_sha256, now, ttl_seconds)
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
                summary=summary, diagnostics=sorted(set(se + me)), technical_errors=sorted(set(se + me)))

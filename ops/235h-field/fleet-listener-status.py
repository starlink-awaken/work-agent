#!/usr/bin/python3
"""Display the most recent M6 comparison of the two 235H listener tables."""

import argparse
from datetime import datetime, timezone
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import stat


SNAPSHOT = Path.home() / ".local/state/work-agent-service-monitor/listener-reconcile.json"
NODES = {"infra-ops-01": "unit-ops-01", "infra-net-01": "unit-net-01"}
STATUSES = {"PASS": 0, "REVIEW": 1, "STALE": 2, "UNAVAILABLE": 3}
MAX_AGE_SECONDS = 660
MAX_FUTURE_SECONDS = 15
MAX_BYTES = 32768
PROJECTION_SOURCE = "inventory/hosts.toml"
NODE_REASONS = (
    "probe_unavailable", "source_identity_mismatch", "tailnet_identity_unavailable",
    "peer_api_metadata_unavailable", "listener_scan_incomplete",
)
ENDPOINT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,95}")
UTC_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:\+00:00|Z)")


def invalid_json(_value):
    raise ValueError("invalid_json")


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("invalid_json")
    return result


def parse_stamp(value):
    if not isinstance(value, str) or not UTC_STAMP.fullmatch(value):
        raise ValueError("invalid_time")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid_time") from None


def parse_port(value):
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError("invalid_report")
    return value


def parse_address(value):
    if not isinstance(value, str) or len(value) > 45 or "%" in value:
        raise ValueError("invalid_report")
    try:
        return ip_address(value)
    except ValueError:
        raise ValueError("invalid_report") from None


def socket_list(rows):
    if not isinstance(rows, list):
        raise ValueError("invalid_report")
    result = []
    for row in rows:
        if not isinstance(row, dict) or row.get("transport") not in ("tcp", "udp"):
            raise ValueError("invalid_report")
        address = parse_address(row.get("address"))
        if type(row.get("family")) is not int or row["family"] != address.version:
            raise ValueError("invalid_report")
        result.append({
            "family": address.version, "transport": row["transport"],
            "address": str(address), "port": parse_port(row.get("port")),
        })
    return result


def binding_set(sockets):
    return {(row["transport"], row["address"], row["port"]) for row in sockets}


def endpoint(row, undetermined):
    if not isinstance(row, dict):
        raise ValueError("invalid_report")
    status = row.get("status")
    if undetermined and status == "UNDETERMINED":
        return {"status": status}
    if undetermined:
        raise ValueError("invalid_report")
    declared = row.get("declared_bind")
    declared = "*" if declared == "*" else str(parse_address(declared))
    if status == "BIND_FAMILY_UNDECLARED" and declared == "*":
        return {"status": status, "declared_bind": "*", "port": parse_port(row.get("port")), "protocols": []}
    if status not in ("PASS", "MISSING", "BIND_MISMATCH"):
        raise ValueError("invalid_report")
    expected = socket_list(row.get("expected"))
    actual = socket_list(row.get("actual"))
    missing = socket_list(row.get("missing"))
    targets, readings = binding_set(expected), binding_set(actual)
    ports = {socket["port"] for socket in expected}
    protocols = {socket["transport"] for socket in expected}
    target_address = "0.0.0.0" if declared == "*" else declared
    if (
        len(ports) != 1 or len(expected) != len(protocols)
        or any(socket["address"] != target_address for socket in expected)
        or any(socket["port"] not in ports or socket["transport"] not in protocols for socket in actual)
        or binding_set(missing) != targets - readings
    ):
        raise ValueError("invalid_report")
    verified = "BIND_MISMATCH" if readings - targets else "MISSING" if missing else "PASS"
    if status != verified:
        raise ValueError("invalid_report")
    return {
        "status": status, "declared_bind": declared, "port": next(iter(ports)),
        "protocols": sorted(protocols), "expected": expected, "actual": actual, "missing": missing,
    }


def node_summary(host, row):
    if not isinstance(row, dict) or row.get("status") not in ("PASS", "REVIEW", "UNDETERMINED"):
        raise ValueError("invalid_report")
    status = row["status"]
    nodes_endpoints = row.get("endpoints")
    if not isinstance(nodes_endpoints, dict) or not nodes_endpoints or any(
        not ENDPOINT_ID.fullmatch(name) for name in nodes_endpoints
    ):
        raise ValueError("invalid_report")
    undetermined = status == "UNDETERMINED"
    candidates = {}
    for socket in socket_list(row.get("unregistered_candidates")):
        key = (socket["address"], socket["transport"], socket["port"])
        candidates[key] = socket
    unknown = len(candidates)
    platform = len(socket_list(row.get("platform")))
    endpoints = {key: endpoint(value, undetermined) for key, value in nodes_endpoints.items()}
    reason = None
    if undetermined:
        reason = row.get("reason")
        if reason not in NODE_REASONS or unknown or platform:
            raise ValueError("invalid_report")
    else:
        if row.get("hostname") != NODES[host] or row.get("observer_transport") != "strict_ssh_tailnet":
            raise ValueError("invalid_report")
        matched = not unknown and all(ep["status"] == "PASS" for ep in endpoints.values())
        if (status == "PASS") != matched:
            raise ValueError("invalid_report")
    return {
        "status": status, "reason": reason, "endpoint_count": len(endpoints), "endpoints": endpoints,
        "unknown_count": None if undetermined else unknown,
        "unregistered_candidates": list(candidates.values()),
    }


def unavailable(reason):
    return {
        "status": "UNAVAILABLE", "freshness": "UNAVAILABLE", "reported_status": None,
        "observed_at": None, "age_seconds": None, "reason": reason, "nodes": {},
        "projection_sha256": None,
    }


def summarize(payload, now):
    try:
        if (
            not isinstance(payload, dict) or type(payload.get("schema")) is not int or payload["schema"] != 1
            or payload.get("source") != "control-01" or payload.get("status") not in ("PASS", "REVIEW")
            or not isinstance(payload.get("nodes"), dict) or payload["nodes"].keys() != NODES.keys()
        ):
            raise ValueError("invalid_report")
        projection = payload.get("projection")
        if (
            not isinstance(projection, dict) or projection.get("source") != PROJECTION_SOURCE
            or not isinstance(projection.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", projection["sha256"])
        ):
            raise ValueError("invalid_report")
        observed_at = parse_stamp(payload.get("observed_at"))
        age = (now - observed_at).total_seconds()
        if age < -MAX_FUTURE_SECONDS:
            raise ValueError("future_snapshot")
        nodes = {host: node_summary(host, payload["nodes"][host]) for host in NODES}
        verdict = payload["status"]
        if (verdict == "PASS") != all(node["status"] == "PASS" for node in nodes.values()):
            raise ValueError("invalid_report")
    except ValueError as error:
        return unavailable(str(error))
    stale = age > MAX_AGE_SECONDS
    return {
        "status": "STALE" if stale else verdict, "freshness": "STALE" if stale else "FRESH",
        "reported_status": verdict, "observed_at": observed_at.isoformat(),
        "age_seconds": max(0, int(age)), "reason": "snapshot_expired" if stale else None,
        "nodes": {} if stale else nodes, "projection_sha256": projection["sha256"],
    }


def read_status(path, now):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
                return unavailable("invalid_file")
            raw = stream.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return unavailable("snapshot_missing")
    except OSError:
        return unavailable("snapshot_unreadable")
    if len(raw) > MAX_BYTES:
        return unavailable("invalid_file")
    try:
        payload = json.loads(raw, object_pairs_hook=unique_fields, parse_constant=invalid_json)
    except (ValueError, RecursionError):
        return unavailable("invalid_json")
    return summarize(payload, now)


def socket_text(row):
    address = row["address"]
    if row["family"] == 6:
        address = "[" + address + "]"
    return f'{row["transport"]}/IPv{row["family"]} {address}:{row["port"]}'


def display(view):
    print(f'{view["status"]} ({view["freshness"]})')
    if view["observed_at"]:
        print(f'M6 observation {view["observed_at"]}, age {view["age_seconds"]}s, recorded {view["reported_status"]}')
    if view["reason"]:
        print(view["reason"])
    if view["projection_sha256"]:
        print(f'projection SHA-256 {view["projection_sha256"]}')
    for host, node in view["nodes"].items():
        unknowns = node["unknown_count"] if node["unknown_count"] is not None else "unknown"
        reason = f' ({node["reason"]})' if node["reason"] else ""
        print(f'{host} {node["status"]}{reason}, endpoints {node["endpoint_count"]}, unknown listeners {unknowns}')
        for socket in node["unregistered_candidates"]:
            print(f"  unregistered {socket_text(socket)}")
        for name, endpoint in sorted(node["endpoints"].items()):
            print(f'  {name} {endpoint["status"]}')
            if "declared_bind" in endpoint:
                protocols = "+".join(endpoint["protocols"]) or "unknown transport"
                print(f'    declared {protocols} {endpoint["declared_bind"]} port {endpoint["port"]}')
            for key in ("expected", "actual", "missing"):
                if key in endpoint:
                    sockets = ", ".join(map(socket_text, endpoint[key])) or "none"
                    print(f"    {key} {sockets}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    paths = parser.add_mutually_exclusive_group()
    paths.add_argument("--snapshot", type=Path, default=SNAPSHOT, help="read a local snapshot")
    paths.add_argument("--validate", type=Path, help="silently validate a fresh PASS or REVIEW snapshot")
    parser.add_argument("--json", action="store_true", help="display the summary as JSON")
    args = parser.parse_args(argv)
    view = read_status(args.validate or args.snapshot, datetime.now(timezone.utc))
    if args.validate:
        return 0 if view["freshness"] == "FRESH" else STATUSES[view["status"]]
    if args.json:
        print(json.dumps(view, sort_keys=True))
    else:
        display(view)
    return STATUSES[view["status"]]


if __name__ == "__main__":
    raise SystemExit(main())

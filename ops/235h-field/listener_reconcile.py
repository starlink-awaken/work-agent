#!/usr/bin/env python3
"""Compare pinned observations of two 235H listener tables with the fleet port projection."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
from ipaddress import ip_address
import json
from pathlib import Path
import re
import shlex
from urllib.parse import urlsplit

import preflight


NODES = {"infra-ops-01": "unit-ops-01", "infra-net-01": "unit-node-02"}
PORTS = Path.home() / "Project/fleet-ops/generated/ports.json"
TRANSPORTS = {"tcp": ("tcp",), "udp": ("udp",), "tcp+udp": ("tcp", "udp"),
              "http": ("tcp",), "https": ("tcp",)}
# The commissioning plan and the actual Nginx site declare an IPv4 wildcard.
IPV4_WILDCARD = {"infra-net-01-ops-https"}
REMOTE_PROBE = '''
import json
import socket
import subprocess

def read(argv, max_bytes):
    try:
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=2, check=False)
        if result.returncode == 0 and len(result.stdout) <= max_bytes:
            return result.stdout.decode("utf-8")
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    return None

listeners = {version: read(["/usr/bin/ss", "-H", "-" + version, "-lntu"], 65536)
             for version in ("4", "6")}
tailnet = None
raw = read(["/usr/bin/tailscale", "status", "--json"], 1048576)
try:
    status = json.loads(raw)
    if status["BackendState"] == "Running":
        self_peer = status["Self"]
        tailnet = {"ips": self_peer["TailscaleIPs"], "peer_api": self_peer["PeerAPIURL"]}
except (ValueError, TypeError, KeyError):
    pass
probe = {"hostname": socket.gethostname().split(".")[0], "listeners": listeners, "tailnet": tailnet}
if probe["hostname"] == "unit-ops-01":
    # A device filter makes iproute2 omit dev, which the receiver must verify.
    routes = read(["/usr/sbin/ip", "-j", "-4", "route", "show", "default"], 4096)
    try:
        probe["ops_default_routes"] = json.loads(routes)
    except (ValueError, TypeError):
        pass
print(json.dumps(probe))
'''


@dataclass(frozen=True, order=True)
class Listener:
    family: int
    transport: str
    address: str
    port: int
    interface: str = ""

    def binding(self):
        return (self.family, self.transport, self.address, self.port)

    def json(self):
        return asdict(self)


def projection_rows(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("generated_from") != "inventory/hosts.toml":
        raise ValueError("unexpected projection source")
    endpoints = data.get("endpoints")
    if not isinstance(endpoints, list) or any(not isinstance(row, dict) for row in endpoints):
        raise ValueError("invalid projected endpoints")
    rows = [row for row in endpoints if row.get("host") in NODES and row.get("status") == "active"]
    for row in rows:
        endpoint_id = row.get("id")
        if (not isinstance(endpoint_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", endpoint_id)
                or type(row.get("port")) is not int or not 1 <= row["port"] <= 65535
                or row.get("transport") not in TRANSPORTS or not isinstance(row.get("bind"), str)):
            raise ValueError("invalid 235H endpoint")
        if row["bind"] != "*":
            ip_address(row["bind"])
    if set(NODES) != {row["host"] for row in rows} or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("missing node or duplicate endpoint in projection")
    return rows


def parse_ss(output, family):
    if not isinstance(output, str) or len(output) > 65536:
        raise ValueError("listener family unavailable")
    result = set()
    for line in output.splitlines():
        fields = line.split()
        if len(fields) != 6 or (fields[0], fields[1]) not in {("tcp", "LISTEN"), ("udp", "UNCONN")}:
            raise ValueError("malformed listener record")
        host, port = fields[4].rsplit(":", 1)
        host, _, interface = host.partition("%")
        if host.startswith("[") and host.endswith("]"):
            host = host[1:-1]
        if host == "*":
            host = "0.0.0.0" if family == 4 else "::"
        address = ip_address(host)
        if (address.version != family or not re.fullmatch(r"[0-9]{1,5}", port)
                or not 1 <= int(port) <= 65535 or not re.fullmatch(r"[a-zA-Z0-9_.-]{0,32}", interface)):
            raise ValueError("invalid listener binding")
        result.add(Listener(family, fields[0], str(address), int(port), interface))
    return result


def peer_bindings(tailnet, pin):
    if not isinstance(tailnet, dict):
        raise ValueError("tailnet_identity_unavailable")
    ips, urls = tailnet.get("ips"), tailnet.get("peer_api")
    try:
        if not isinstance(ips, list) or not isinstance(urls, list) or len(ips) > 16 or len(urls) > 16:
            raise ValueError
        addresses = {ip_address(item) for item in ips if isinstance(item, str)}
    except ValueError:
        raise ValueError("tailnet_identity_unavailable") from None
    if ip_address(pin) not in addresses:
        raise ValueError("source_identity_mismatch")
    result = set()
    for item in urls:
        try:
            if not isinstance(item, str) or len(item) > 128:
                raise ValueError
            url = urlsplit(item)
            address = ip_address(url.hostname)
            if (url.scheme != "http" or address not in addresses or not url.port
                    or url.username or url.password or url.path not in {"", "/"} or url.query or url.fragment):
                raise ValueError
            result.add((address.version, "tcp", str(address), url.port))
        except (ValueError, TypeError):
            raise ValueError("peer_api_metadata_unavailable") from None
    return result


def ops_dhcp_binding(routes):
    if not isinstance(routes, list) or len(routes) != 1 or not isinstance(routes[0], dict):
        return None
    route = routes[0]
    source = route.get("prefsrc")
    if (route.get("dst") != "default" or route.get("protocol") != "dhcp"
            or route.get("dev") != "enp171s0" or route.get("gateway") != preflight.ROUTER
            or route.get("flags") != [] or not preflight.lan_host(source) or source == preflight.ROUTER):
        return None
    return Listener(4, "udp", source, 68, "enp171s0")


def platform_name(socket, alias, peer_api, ops_dhcp):
    transport, address, port, interface = socket.transport, socket.address, socket.port, socket.interface
    if transport == "tcp" and port == 22 and address in {"0.0.0.0", "::"} and not interface:
        return "ssh_management"
    if port == 53 and address in {"127.0.0.53", "127.0.0.54"} and interface in {"", "lo"}:
        return "resolved_stub"
    if transport == "udp" and port == 323 and address in {"127.0.0.1", "::1"} and interface in {"", "lo"}:
        return "chrony_control"
    if transport == "udp" and port == 41641 and address in {"0.0.0.0", "::"} and not interface:
        return "tailscale_transport"
    if socket.binding() in peer_api and interface in {"tailscale0", ""}:
        return "tailscale_peer_api"
    if alias == "unit-ops-01" and socket == ops_dhcp:
        return "dhcp_client"
    if alias == "unit-node-02" and transport == "udp" and interface == preflight.NODES[alias][2]:
        if (socket.family == 4 and port == 68 and preflight.lan_host(address)) or (
            socket.family == 6 and port == 546 and ip_address(address).is_link_local
        ):
            return "dhcp_client"
    return None


def expected_listeners(row):
    address = row["bind"]
    if address == "*":
        if row["id"] not in IPV4_WILDCARD:
            return set()
        address = "0.0.0.0"
    numeric = ip_address(address)
    return {Listener(numeric.version, protocol, str(numeric), row["port"])
            for protocol in TRANSPORTS[row["transport"]]}


def compare_endpoint(row, expected, sockets, declared_bindings, known_platform):
    if not expected:
        return {"status": "BIND_FAMILY_UNDECLARED", "declared_bind": row["bind"], "port": row["port"]}, set()
    protocols = TRANSPORTS[row["transport"]]
    bindings = {item.binding() for item in expected}
    matches = {item for item in sockets if item.binding() in bindings}
    observed = {item.binding() for item in matches}
    missing = {item for item in expected if item.binding() not in observed}
    wrong = {
        item for item in sockets
        if item.port == row["port"] and item.transport in protocols
        and item.binding() not in declared_bindings and item not in known_platform
    }
    result = {
        "status": "BIND_MISMATCH" if wrong else "MISSING" if missing else "PASS",
        "declared_bind": row["bind"],
        "expected": [item.json() for item in sorted(expected)],
        "actual": [item.json() for item in sorted(matches | wrong)],
        "missing": [item.json() for item in sorted(missing)],
    }
    return result, matches


def reconcile(host, rows, probe):
    alias = NODES[host]
    pin, expected_name, _ = preflight.NODES[alias]

    def unavailable(reason):
        return {
            "status": "UNDETERMINED", "reason": reason,
            "endpoints": {row["id"]: {"status": "UNDETERMINED"} for row in rows},
            "platform": [], "unregistered_candidates": [],
        }

    if not isinstance(probe, dict):
        return unavailable("probe_unavailable")
    if probe.get("hostname") != expected_name:
        return unavailable("source_identity_mismatch")
    try:
        peer_api = peer_bindings(probe.get("tailnet"), pin)
    except ValueError as error:
        return unavailable(str(error))
    try:
        snapshots = probe["listeners"]
        if not isinstance(snapshots, dict):
            raise ValueError
        sockets = parse_ss(snapshots["4"], 4) | parse_ss(snapshots["6"], 6)
    except (ValueError, KeyError):
        return unavailable("listener_scan_incomplete")

    ops_dhcp = ops_dhcp_binding(probe.get("ops_default_routes"))
    platform = {}
    for item in sorted(sockets):
        name = platform_name(item, alias, peer_api, ops_dhcp)
        if name:
            platform[item] = name
    endpoints = {}
    admitted = set()
    expected = {row["id"]: expected_listeners(row) for row in rows}
    known_bindings = {item.binding() for listeners in expected.values() for item in listeners}
    for row in rows:
        result, matches = compare_endpoint(row, expected[row["id"]], sockets, known_bindings, platform)
        endpoints[row["id"]] = result
        admitted.update(matches)
    candidates = [item.json() for item in sorted(sockets - admitted - set(platform))]
    return {
        "status": "PASS" if not candidates and all(r["status"] == "PASS" for r in endpoints.values()) else "REVIEW",
        "hostname": expected_name,
        "observer_transport": "strict_ssh_tailnet",
        "endpoints": endpoints,
        "platform": [{**item.json(), "category": category} for item, category in platform.items() if item not in admitted],
        "unregistered_candidates": candidates,
    }


def collect(rows, *, run=preflight.run_compat):
    reports = {}
    command = shlex.join(["/usr/bin/python3", "-I", "-B", "-c", REMOTE_PROBE])
    for host, alias in NODES.items():
        pin = preflight.NODES[alias][0]
        raw = preflight.ssh(run, alias, pin, command)
        try:
            probe = json.loads(raw) if raw is not None and len(raw) <= 300000 else None
        except (ValueError, RecursionError):
            probe = None
        reports[host] = reconcile(host, [row for row in rows if row["host"] == host], probe)
    return {
        "status": "PASS" if all(row["status"] == "PASS" for row in reports.values()) else "REVIEW",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "nodes": reports,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ports", type=Path, default=PORTS)
    arguments = parser.parse_args()
    status, raw = preflight.read_text_bounded(arguments.ports, timeout=3, limit=2**20)
    if status != preflight.STATUS_OK:
        parser.error("could not read the generated port projection")
    try:
        rows = projection_rows(raw)
    except (ValueError, TypeError, RecursionError):
        parser.error("the generated port projection is invalid")
    report = collect(rows)
    report["projection"] = {"source": "inventory/hosts.toml", "sha256": hashlib.sha256(raw.encode()).hexdigest()}
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

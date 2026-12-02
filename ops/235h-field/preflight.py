#!/usr/bin/env python3
"""Collect read-only MBP observations before moving the two 235H nodes."""

import argparse
from ipaddress import IPv4Address, IPv4Network
import json
from pathlib import Path
import re
import subprocess
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _bounded_read import PATH_FILE, STATUS_OK, path_kind_bounded, read_text_bounded, run_compat


ROUTER = "192.168.77.1"
ROUTER_NAME = "router.unit.internal"
LAN = IPv4Network("192.168.77.0/24")
NODES = {
    "unit-ops-01": ("100.111.221.105", "unit-ops-01", "enp170s0"),
    "unit-node-02": ("100.127.82.84", "unit-net-01", "enp171s0"),
}
SUMMARY_NAME = "ops.remote.svc.unit.internal"
TAILNET_DNS_ZONE = "remote.svc.unit.internal."
HAWKUI_CONFIG = Path.home() / "Project/fleet-ops/hawkui/config.json"
SITES = ("home-staging", "office")
SSH_OPTIONS = (
    "BatchMode=yes", "StrictHostKeyChecking=yes", "UpdateHostKeys=no",
    "ConnectTimeout=4", "ConnectionAttempts=1", "ControlPath=none",
    "ProxyJump=none", "ProxyCommand=none", "ClearAllForwardings=yes",
    "ForwardAgent=no", "ForwardX11=no", "PermitLocalCommand=no",
    "PreferredAuthentications=publickey",
)


def query(run, argv, timeout=3):
    try:
        result = run(argv, timeout=timeout, text=True, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def lan_host(value):
    if not isinstance(value, str):
        return False
    try:
        address = IPv4Address(value)
    except ValueError:
        return False
    return address in LAN and address not in (LAN.network_address, LAN.broadcast_address)


def direct_interface(run, address):
    output = query(run, ["/sbin/route", "-n", "get", address]) or ""
    interface = re.search(r"^\s*interface:\s*(en[0-9]+)\s*$", output, re.MULTILINE)
    flags = re.search(r"^\s*flags:\s*<([A-Z,]+)>", output, re.MULTILINE)
    ipv4_gateway = re.search(r"^\s*gateway:\s*[0-9.]+\s*$", output, re.MULTILINE)
    if not interface or not flags or ipv4_gateway:
        return None
    route_flags = set(flags[1].split(","))
    if "UP" not in route_flags or route_flags & {"GATEWAY", "BLACKHOLE", "REJECT", "TUNNEL"}:
        return None
    return interface[1]


def router_path(run):
    interface = direct_interface(run, ROUTER)
    if not interface:
        return {"status": "BLOCKED", "reason": "no_direct_router_route"}
    output = query(run, ["/sbin/ifconfig", interface]) or ""
    addresses = [
        address
        for address in re.findall(r"^\s*inet ([0-9.]+) netmask 0xffffff00\s", output, re.MULTILINE)
        if lan_host(address) and address != ROUTER
    ]
    if len(addresses) != 1:
        return {"status": "BLOCKED", "interface": interface, "reason": "no_unique_lan_source_24"}
    return {"status": "PASS", "interface": interface, "source_ipv4": addresses[0]}


def ssh(run, alias, host, command, source=None):
    address = NODES[alias][0]
    argv = ["/usr/bin/ssh", "-T"]
    for option in (*SSH_OPTIONS, f"HostName={host}", f"HostKeyAlias={address}"):
        argv.extend(("-o", option))
    if source:
        argv.extend(("-b", source))
    return query(run, [*argv, alias, command], timeout=8)


def discover(run, alias):
    tailnet_ip, expected_name, primary_interface = NODES[alias]
    approved_interfaces = {primary_interface}
    if alias == "unit-ops-01":
        approved_interfaces.add("enp171s0")
    result = {
        "tailnet_ipv4": tailnet_ip, "expected_hostname": expected_name, "interface": None,
        "ipv4": None, "gateway": {"status": "BLOCKED"},
    }
    command = (
        "hostname -s && ip -j -4 addr show up scope global && "
        "ip -j -4 route show default"
    )
    output = ssh(run, alias, tailnet_ip, command)
    if output is None:
        result["tailnet_ssh"] = {"status": "UNREACHABLE"}
        return result
    try:
        name, addresses_line, routes_line = output.strip().splitlines()
        if name != expected_name:
            result["tailnet_ssh"] = {"status": "MISMATCH", "reason": "unexpected_hostname"}
            return result
        devices = json.loads(addresses_line)
        candidates = [
            dev for dev in devices
            if dev.get("ifname") in approved_interfaces
            and {"UP", "LOWER_UP"}.issubset(dev["flags"])
            and dev.get("addr_info")
        ]
        device, = candidates
        interface = device["ifname"]
        address, = device["addr_info"]
        ipv4 = address["local"]
        routes = json.loads(routes_line)
        gateways = [
            route.get("gateway") for route in routes
            if route.get("dst") == "default" and route.get("dev") == interface
            and "linkdown" not in route.get("flags", [])
        ]
    except (ValueError, TypeError, KeyError, AttributeError):
        result["tailnet_ssh"] = {"status": "MISMATCH", "reason": "unexpected_interface_reading"}
        return result
    if (
        address.get("family") != "inet"
        or address.get("scope") != "global" or address.get("prefixlen") != 24
        or not lan_host(ipv4) or ipv4 == ROUTER
    ):
        result["tailnet_ssh"] = {"status": "MISMATCH", "reason": "unexpected_lan_address"}
        return result
    result.update({"interface": interface, "ipv4": ipv4, "tailnet_ssh": {"status": "PASS"}})
    result["gateway"] = {"status": "PASS" if gateways == [ROUTER] else "MISMATCH"}
    if len(gateways) == 1 and lan_host(gateways[0]):
        result["gateway"]["ipv4"] = gateways[0]
    return result


def lan_ssh(run, alias, address, router, duplicate):
    if not address or router["status"] != "PASS":
        return {"status": "BLOCKED", "reason": "no_validated_lan_path"}
    if duplicate or address == router["source_ipv4"]:
        return {"status": "BLOCKED", "reason": "duplicate_lan_address"}
    if direct_interface(run, address) != router["interface"]:
        return {"status": "BLOCKED", "reason": "target_route_differs_from_router"}
    output = ssh(run, alias, address, "hostname -s", source=router["source_ipv4"])
    if output is None:
        return {"status": "UNREACHABLE"}
    return {"status": "PASS" if output.strip() == NODES[alias][1] else "MISMATCH"}


def router_dns(run, router, name, address):
    results = {}
    for protocol, option in (("udp", "+notcp"), ("tcp", "+tcp")):
        if router["status"] != "PASS":
            results[protocol] = {"status": "BLOCKED", "reason": "no_validated_router_path"}
            continue
        argv = [
            "/usr/bin/dig", "-b", router["source_ipv4"], f"@{ROUTER}", name, "A",
            "+time=1", "+tries=1", "+nosearch", "+nocmd", "+noall", "+comments", "+answer", "+ignore", option,
        ]
        output = query(run, argv)
        header = re.search(r"status: ([A-Z]+),", output or "")
        if not header:
            results[protocol] = {"status": "UNREACHABLE"}
            continue
        answers = re.findall(
            rf"^{re.escape(name)}\.\s+\d+\s+IN\s+A\s+([0-9.]+)\s*$",
            output, re.IGNORECASE | re.MULTILINE,
        )
        status = header[1]
        if status == "NOERROR":
            if not answers:
                status = "NO_A_RECORD"
            elif not address:
                status = "NO_EXPECTED_ADDRESS"
            else:
                status = "PASS" if set(answers) == {address} else "MISMATCH"
        results[protocol] = {"status": status}
    return results


def dns_u32(value):
    return re.fullmatch(r"[0-9]{1,10}", value) is not None and int(value) < 2**32


def authority_answer(output, name, rrtype, expected_address):
    if output is None:
        return {"status": "UNREACHABLE"}
    headers = re.findall(
        r"^;; ->>HEADER<<- opcode: QUERY, status: ([A-Z][A-Z0-9]*), id: [0-9]+$",
        output, re.MULTILINE,
    )
    flag_rows = re.findall(
        r"^;; flags: ([a-z ]+); QUERY: 1, ANSWER: ([0-9]{1,5}),",
        output, re.MULTILINE,
    )
    if len(headers) != 1 or len(flag_rows) != 1:
        return {"status": "MALFORMED"}
    flags, answer_count = flag_rows[0]
    flags = set(flags.split())
    if "qr" not in flags or "rd" in flags:
        return {"status": "MALFORMED"}
    if "tc" in flags:
        return {"status": "TRUNCATED"}
    status = headers[0]
    if status != "NOERROR":
        return {"status": status if status in {"REFUSED", "NXDOMAIN", "SERVFAIL", "FORMERR", "NOTIMP"} else "DNS_ERROR"}
    if "aa" not in flags:
        return {"status": "NOT_AUTHORITATIVE"}

    rows = [line.strip().split() for line in output.splitlines() if line.strip() and not line.lstrip().startswith(";")]
    if len(rows) != int(answer_count):
        return {"status": "MALFORMED"}
    if not rows:
        return {"status": "NO_ANSWER"}
    if len(rows) != 1:
        return {"status": "MISMATCH", "reason": "expected_single_answer"}
    if len(rows[0]) < 5:
        return {"status": "MALFORMED"}
    owner, ttl, dns_class, kind, *data = rows[0]
    if not dns_u32(ttl):
        return {"status": "MALFORMED"}
    if owner.lower() != name or dns_class.upper() != "IN" or kind.upper() != rrtype:
        return {"status": "MISMATCH", "reason": "unexpected_record"}
    if rrtype == "A":
        try:
            if len(data) != 1:
                return {"status": "MALFORMED"}
            address = IPv4Address(data[0])
        except ValueError:
            return {"status": "MALFORMED"}
        return {"status": "PASS" if str(address) == expected_address else "MISMATCH"}
    if (
        len(data) != 7
        or not all(re.fullmatch(r"(?:[A-Za-z0-9_-]{1,63}[.])+", item) for item in data[:2])
        or not all(dns_u32(item) for item in data[2:])
    ):
        return {"status": "MALFORMED"}
    return {"status": "PASS", "serial": int(data[2])}


def tailnet_dns(run):
    replicas = {}
    serials = set()
    all_answers_pass = True
    questions = (("a", f"{SUMMARY_NAME}.", "A"), ("soa", TAILNET_DNS_ZONE, "SOA"))
    expected_address = NODES["unit-node-02"][0]
    for alias, (address, _, _) in NODES.items():
        transports = {}
        for protocol, option in (("udp", "+notcp"), ("tcp", "+tcp")):
            answers = {}
            for key, name, rrtype in questions:
                output = query(run, [
                    "/usr/bin/dig", f"@{address}", name, rrtype, "+time=1", "+tries=1",
                    "+nosearch", "+nocmd", "+noall", "+comments", "+answer", "+ignore", "+norecurse", option,
                ])
                result = authority_answer(output, name, rrtype, expected_address)
                answers[key] = result
                all_answers_pass = all_answers_pass and result["status"] == "PASS"
                if key == "soa" and result["status"] == "PASS":
                    serials.add(result["serial"])
            transports[protocol] = answers
        replicas[alias] = {"address": address, **transports}
    if len(serials) > 1:
        return {"status": "DIVERGENT", "serials": sorted(serials), "replicas": replicas}
    if not all_answers_pass:
        return {"status": "DEGRADED", "replicas": replicas}
    return {"status": "PASS", "serial": serials.pop(), "replicas": replicas}


def certificate_path():
    status, config = read_text_bounded(HAWKUI_CONFIG, limit=65536, timeout=2)
    if status != STATUS_OK:
        return None
    try:
        cert = Path(json.loads(config)["service_health"]["cert_path"]).expanduser()
    except (ValueError, TypeError, KeyError, RuntimeError):
        return None
    if not cert.is_absolute():
        cert = HAWKUI_CONFIG.parent / cert
    status, kind = path_kind_bounded(cert, timeout=2)
    return cert if (status, kind) == (STATUS_OK, PATH_FILE) else None


def summary_path(run, certificate):
    output = query(run, ["/usr/bin/dscacheutil", "-q", "host", "-a", "name", SUMMARY_NAME])
    expected_ip = NODES["unit-node-02"][0]
    ipv4 = re.findall(r"^ip_address: ([0-9.]+)\s*$", output or "", re.MULTILINE)
    dns_status = "UNREACHABLE" if not ipv4 else "PASS" if set(ipv4) == {expected_ip} else "MISMATCH"
    checks = {"native_dns": {"status": dns_status}}
    if dns_status != "PASS" or certificate is None:
        reason = "native_dns_unverified" if dns_status != "PASS" else "certificate_unavailable"
        checks["https"] = {"status": "BLOCKED", "reason": reason}
        return checks

    output = query(run, [
        "/usr/bin/curl", "-q", "--noproxy", "*", "--ipv4", "-fsS",
        "--max-time", "5", "--max-filesize", "262144", "--cacert", str(certificate),
        "--write-out", "\n%{remote_ip}\n", f"https://{SUMMARY_NAME}:9443/ops/summary",
    ], timeout=7)
    if output is None:
        checks["https"] = {"status": "UNREACHABLE", "reason": "verified_https_failed"}
        return checks
    try:
        body, address = output.strip().rsplit("\n", 1)
        payload = json.loads(body)
        correct = address == expected_ip and payload["source"] == "control-01" and payload["stale"] is False
    except (ValueError, TypeError, KeyError):
        correct = False
    checks["https"] = {"status": "PASS" if correct else "MISMATCH"}
    return checks


def collect(site, *, run=run_compat, certificate=None):
    if site not in SITES:
        raise ValueError("invalid site declaration")
    router = router_path(run)
    router["dns"] = router_dns(run, router, ROUTER_NAME, ROUTER)
    nodes = {alias: discover(run, alias) for alias in NODES}
    addresses = [node["ipv4"] for node in nodes.values()]
    for alias, node in nodes.items():
        address = node["ipv4"]
        node["lan_ssh"] = lan_ssh(run, alias, address, router, addresses.count(address) > 1)
        node["router_dns"] = router_dns(run, router, f"{alias}.unit.internal", address)
    summary = summary_path(run, certificate)
    dns = tailnet_dns(run)
    checks = [router, *router["dns"].values(), *summary.values(), dns]
    for node in nodes.values():
        checks.extend((node["tailnet_ssh"], node["gateway"], node["lan_ssh"], *node["router_dns"].values()))
    return {
        "site": site,
        "site_source": "operator_declaration",
        "office_accepted": False,
        "checks_passed": all(check["status"] == "PASS" for check in checks),
        "router": router,
        "nodes": nodes,
        "summary": summary,
        "tailnet_dns": dns,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", choices=SITES, required=True, help="Operator-declared location")
    args = parser.parse_args()
    report = collect(args.site, certificate=certificate_path())
    print(json.dumps(report, indent=2))
    return 0 if report["checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

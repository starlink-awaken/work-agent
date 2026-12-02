#!/usr/bin/env python3
"""Choose a verified management path for the two 235H nodes and open one SSH session."""

import argparse
import json
import os
import re
import shlex
import sys

import preflight


def wired_router(run):
    router = preflight.router_path(run)
    if router["status"] != "PASS":
        return router
    output = preflight.query(run, ["/sbin/ifconfig", router["interface"]]) or ""
    media = re.search(r"^\s*media:\s*(.+)$", output, re.MULTILINE)
    subtype = re.search(r"\(([0-9]+[GMT]?base[-A-Z0-9]+)(?:\s|\))", media[1], re.IGNORECASE) if media else None
    if not subtype or not re.search(r"^\s*status:\s*active\s*$", output, re.MULTILINE):
        return {**router, "status": "BLOCKED", "reason": "no_active_ethernet_media"}
    return router


def router_address(run, alias, source):
    name = f"{alias}.unit.internal."
    output = preflight.query(run, [
        "/usr/bin/dig", "-b", source, f"@{preflight.ROUTER}", name, "A",
        "+time=1", "+tries=1", "+nosearch", "+nocmd", "+noall", "+comments",
        "+answer", "+ignore", "+norecurse", "+notcp",
    ])
    if output is None:
        return None
    headers = re.findall(
        r"^;; ->>HEADER<<- opcode: QUERY, status: ([A-Z]+), id: [0-9]+$", output, re.MULTILINE,
    )
    flags = re.findall(r"^;; flags: ([a-z ]+); QUERY: 1, ANSWER: 1,", output, re.MULTILINE)
    if headers != ["NOERROR"] or len(flags) != 1:
        return None
    bits = set(flags[0].split())
    if "qr" not in bits or bits & {"tc", "rd"}:
        return None
    rows = [line.split() for line in output.splitlines() if line.strip() and not line.lstrip().startswith(";")]
    if len(rows) != 1 or len(rows[0]) != 5:
        return None
    owner, ttl, dns_class, rrtype, address = rows[0]
    if owner.lower() != name or not ttl.isdecimal() or (dns_class.upper(), rrtype.upper()) != ("IN", "A"):
        return None
    if not preflight.lan_host(address) or address in {source, preflight.ROUTER}:
        return None
    return address


def choose(run, alias, via):
    tailnet, hostname, _ = preflight.NODES[alias]
    report = {
        "alias": alias, "requested_via": via, "selected_via": None, "status": "UNREACHABLE",
        "attempts": {},
    }
    attempts = report["attempts"]
    if via != "tailnet":
        router = wired_router(run)
        attempts["wired_router"] = router
        if router["status"] == "PASS":
            source = router["source_ipv4"]
            address = router_address(run, alias, source)
            attempts["router_dns"] = {"status": "CANDIDATE" if address is not None else "UNVERIFIED"}
            if address is not None:
                attempts["router_dns_lan_ssh"] = preflight.lan_ssh(run, alias, address, router, duplicate=False)
                if attempts["router_dns_lan_ssh"]["status"] == "PASS":
                    return {
                        **report, "selected_via": "lan", "status": "PASS", "ipv4": address,
                        "source_ipv4": source, "discovered_by": "router_dns",
                    }

            discovered = preflight.discover(run, alias)
            attempts["tailnet_discovery"] = discovered["tailnet_ssh"]
            current = discovered.get("ipv4")
            if current and current not in {address, source, preflight.ROUTER}:
                attempts["discovered_lan_ssh"] = preflight.lan_ssh(run, alias, current, router, duplicate=False)
                if attempts["discovered_lan_ssh"]["status"] == "PASS":
                    return {
                        **report, "selected_via": "lan", "status": "PASS", "ipv4": current,
                        "source_ipv4": source, "discovered_by": "tailnet_ssh",
                    }

    if via != "lan":
        output = preflight.ssh(run, alias, tailnet, "hostname -s")
        if output is None:
            attempts["tailnet_ssh"] = {"status": "UNREACHABLE"}
        elif output.strip() != hostname:
            attempts["tailnet_ssh"] = {"status": "MISMATCH", "reason": "unexpected_hostname"}
        else:
            attempts["tailnet_ssh"] = {"status": "PASS"}
            return {
                **report, "selected_via": "tailnet", "status": "PASS", "ipv4": tailnet,
                "discovered_by": "tailnet_pin",
            }
    return report


def ssh_argv(report, command):
    alias = report["alias"]
    pin = preflight.NODES[alias][0]
    argv = ["/usr/bin/ssh", "-T" if command else "-t"]
    for option in (*preflight.SSH_OPTIONS, f"HostName={report['ipv4']}", f"HostKeyAlias={pin}"):
        argv.extend(("-o", option))
    if report["selected_via"] == "lan":
        argv.extend(("-b", report["source_ipv4"]))
    argv.append(alias)
    if command:
        argv.append(shlex.join(command))
    return argv


def main(argv=None, *, run=preflight.run_compat, exec_ssh=os.execv):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__, epilog="Pass a remote command as -- COMMAND [ARG ...].")
    parser.add_argument("alias", choices=tuple(preflight.NODES))
    parser.add_argument(
        "--via", choices=("auto", "lan", "tailnet"), default="auto",
        help="Choose the SSH path. LAN mode may query the current address via Tailnet.",
    )
    parser.add_argument("--check", action="store_true", help="Report the verified path without opening a session")
    command = []
    if "--" in argv:
        split = argv.index("--")
        command = argv[split + 1:]
        argv = argv[:split]
        if not command:
            parser.error("expected a remote command after --")
    args = parser.parse_args(argv)
    if args.check and command:
        parser.error("--check does not accept a remote command")
    report = choose(run, args.alias, args.via)
    if args.check:
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "PASS" else 1
    if report["status"] != "PASS":
        print(f"{args.alias}: no verified {args.via} management path. Use --check for details.", file=sys.stderr)
        return 1
    selected = ssh_argv(report, command)
    try:
        return exec_ssh(selected[0], selected)
    except OSError:
        print("Could not start /usr/bin/ssh.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

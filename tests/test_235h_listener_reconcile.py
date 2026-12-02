from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "235h-field"))
try:
    import listener_reconcile as audit
finally:
    sys.path.pop(0)

A = "infra-ops-01"
B = "infra-net-01"
A_IP = "100.111.221.105"
B_IP = "100.127.82.84"


def entry(host, suffix, bind, port, transport):
    return {
        "id": f"{host}-{suffix}", "host": host, "bind": bind, "port": port,
        "transport": transport, "status": "active",
    }


def scan(hostname="unit-ops-01", ipv4=A_IP, *, v4="", v6="", urls=None):
    return {
        "hostname": hostname,
        "listeners": {"4": v4, "6": v6},
        "tailnet": {
            "ips": [ipv4, "fd7a:115c:a1e0::123"],
            "peer_api": [] if urls is None else urls,
        },
    }


class ListenerReconcileTest(unittest.TestCase):
    def test_exact_dns_requires_both_protocols(self):
        endpoints = [entry(A, "coredns", A_IP, 53, "tcp+udp")]
        probe = scan(v4="tcp LISTEN 0 2 100.111.221.105:53 0.0.0.0:*")
        report = audit.reconcile(A, endpoints, probe)
        result = report["endpoints"][f"{A}-coredns"]
        self.assertEqual(result["status"], "MISSING")
        self.assertEqual([item["transport"] for item in result["missing"]], ["udp"])
        self.assertEqual([item["transport"] for item in result["actual"]], ["tcp"])
        probe["listeners"]["4"] += "\nudp UNCONN 0 0 100.111.221.105:53 0.0.0.0:*"
        self.assertEqual(audit.reconcile(A, endpoints, probe)["status"], "PASS")

    def test_ipv6_wildcard_does_not_match_approved_ipv4(self):
        endpoints = [entry(B, "ops-https", "*", 9443, "https")]
        probe = scan("unit-net-01", B_IP, v6="tcp LISTEN 0 10 *:9443 *:*")
        result = audit.reconcile(B, endpoints, probe)["endpoints"][f"{B}-ops-https"]
        self.assertEqual(result["status"], "BIND_MISMATCH")
        self.assertEqual(result["actual"][0]["family"], 6)
        self.assertEqual(result["missing"][0]["address"], "0.0.0.0")
        probe["listeners"]["4"] = "tcp LISTEN 0 10 *:9443 *:*"
        self.assertEqual(audit.reconcile(B, endpoints, probe)["endpoints"][f"{B}-ops-https"]["status"],
                         "BIND_MISMATCH")
        probe["listeners"]["6"] = ""
        self.assertEqual(audit.reconcile(B, endpoints, probe)["status"], "PASS")

    def test_unrecognized_wildcard_needs_family_declaration(self):
        probe = scan(v4="tcp LISTEN 0 5 0.0.0.0:9443 0.0.0.0:*")
        result = audit.reconcile(A, [entry(A, "other", "*", 9443, "tcp")], probe)
        self.assertEqual(result["endpoints"][f"{A}-other"]["status"], "BIND_FAMILY_UNDECLARED")

    def test_two_services_can_bind_different_addresses_on_the_same_port(self):
        endpoints = [entry(A, "lan-app", "192.168.77.31", 9443, "https"),
                     entry(A, "tailnet-app", A_IP, 9443, "https")]
        probe = scan(v4="\n".join([
            "tcp LISTEN 0 10 192.168.77.31:9443 *:*",
            f"tcp LISTEN 0 10 {A_IP}:9443 *:*",
        ]))
        report = audit.reconcile(A, endpoints, probe)
        self.assertEqual(report["status"], "PASS")
        self.assertFalse(report["unregistered_candidates"])
        probe["listeners"]["4"] += "\ntcp LISTEN 0 10 127.0.0.1:9443 *:*"
        report = audit.reconcile(A, endpoints, probe)
        self.assertEqual(report["status"], "REVIEW")
        self.assertEqual(report["unregistered_candidates"][0]["address"], "127.0.0.1")

    def test_incomplete_family_and_malformed_rows_never_prove_absence(self):
        endpoints = [entry(A, "coredns", A_IP, 53, "tcp+udp")]
        for bad in (None, "not a full ss row", "tcp LISTEN 0 10 999.111.221.105:53 *:*"):
            with self.subTest(value=bad):
                report = audit.reconcile(A, endpoints, scan(v4=bad))
                self.assertEqual(report["status"], "UNDETERMINED")
                self.assertEqual(report["endpoints"][f"{A}-coredns"]["status"], "UNDETERMINED")
                self.assertEqual(report["unregistered_candidates"], [])

    def test_tailnet_dynamic_exemption_exact_and_platform_local(self):
        listeners = "\n".join([
            "tcp LISTEN 0 10 100.111.221.105%tailscale0:47009 0.0.0.0:*",
            "tcp LISTEN 0 10 100.111.221.105%tailscale0:47010 0.0.0.0:*",
            "tcp LISTEN 0 10 127.0.0.53%lo:53 0.0.0.0:*",
            "udp UNCONN 0 0 0.0.0.0:41641 0.0.0.0:*",
        ])
        probe = scan(v4=listeners, urls=["http://100.111.221.105:47009"])
        report = audit.reconcile(A, [], probe)
        self.assertEqual({row["category"] for row in report["platform"]},
                         {"tailscale_peer_api", "resolved_stub", "tailscale_transport"})
        self.assertEqual([row["port"] for row in report["unregistered_candidates"]], [47010])
        probe["tailnet"]["peer_api"] = None
        partial = audit.reconcile(A, [], probe)
        self.assertEqual(partial["status"], "UNDETERMINED")
        self.assertEqual(partial["unregistered_candidates"], [])

    def test_ops_dhcp_listener_requires_active_exact_kernel_route(self):
        address, device = "192.168.77.236", "enp171s0"
        route = {"dst": "default", "protocol": "dhcp", "gateway": "192.168.77.1",
                 "dev": device, "prefsrc": address, "flags": []}
        probe = scan(v4=f"udp UNCONN 0 0 {address}%{device}:68 0.0.0.0:*")
        for routes in (None, {}, [], [route, route], [None], [dict(route, protocol="static")],
                       [dict(route, dev="enp170s0")], [dict(route, gateway="192.168.77.2")],
                       [dict(route, prefsrc="192.168.77.235")], [dict(route, flags=["linkdown"])]):
            with self.subTest(routes=routes):
                probe["ops_default_routes"] = routes
                report = audit.reconcile(A, [], probe)
                self.assertEqual(report["status"], "REVIEW")
                self.assertEqual(len(report["unregistered_candidates"]), 1)
        probe["ops_default_routes"] = [route]
        report = audit.reconcile(A, [], probe)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual([s["category"] for s in report["platform"]], ["dhcp_client"])

        for protocol, bound, iface, port in (
            ("udp", "0.0.0.0", device, 68), ("udp", address, "wlan0", 68),
            ("udp", address, "", 68), ("tcp", address, device, 68),
            ("udp", address, device, 67), ("udp", "192.168.88.236", device, 68),
            ("udp", "192.168.77.1", device, 68),
        ):
            with self.subTest(protocol=protocol, bound=bound, iface=iface, port=port):
                state = "UNCONN" if protocol == "udp" else "LISTEN"
                local = f"{bound}%{iface}" if iface else bound
                probe["listeners"]["4"] = f"{protocol} {state} 0 0 {local}:{port} 0.0.0.0:*"
                probe["ops_default_routes"] = [dict(route, prefsrc=bound)]
                self.assertEqual(audit.reconcile(A, [], probe)["status"], "REVIEW")

    def test_probe_reads_unfiltered_default_routes_to_preserve_kernel_device_name(self):
        ip = ["/usr/sbin/ip", "-j", "-4", "route", "show", "default"]
        filtered_row = {"dst": "default", "gateway": "192.168.77.1", "protocol": "dhcp",
                        "prefsrc": "192.168.77.236", "metric": 200, "flags": []}
        full_row = dict(filtered_row, dev="enp171s0")

        def kernel(argv, **_):
            if argv == ip:
                raw = json.dumps([full_row])
            elif argv == [*ip, "dev", "enp171s0"]:
                raw = json.dumps([filtered_row])
            elif argv[0] == "/usr/bin/tailscale":
                raw = json.dumps({"BackendState": "Running", "Self": {"TailscaleIPs": [A_IP], "PeerAPIURL": []}})
            elif argv[0] == "/usr/bin/ss":
                raw = "udp UNCONN 0 0 192.168.77.236%enp171s0:68 0.0.0.0:*" if "-4" in argv else ""
            else:
                self.fail(f"unexpected probe command {argv}")
            return subprocess.CompletedProcess(argv, 0, raw.encode(), b"")

        out = io.StringIO()
        with mock.patch("socket.gethostname", return_value="unit-ops-01"), \
                mock.patch("subprocess.run", side_effect=kernel), redirect_stdout(out):
            exec(audit.REMOTE_PROBE, {})
        probe = json.loads(out.getvalue())
        self.assertEqual(probe["ops_default_routes"], [full_row])
        self.assertEqual(audit.reconcile(A, [], probe)["status"], "PASS")
        probe["ops_default_routes"] = [filtered_row]
        self.assertEqual(audit.reconcile(A, [], probe)["status"], "REVIEW")

    def test_source_identity_mismatch_never_reports_listener_data(self):
        for wrong in (scan(hostname="unknown"), scan(ipv4=B_IP)):
            with self.subTest(source=wrong):
                wrong["listeners"]["4"] = "tcp LISTEN 0 10 0.0.0.0:9999 0.0.0.0:*"
                result = audit.reconcile(A, [entry(A, "coredns", A_IP, 53, "tcp")], wrong)
                self.assertEqual(result["reason"], "source_identity_mismatch")
                self.assertEqual(result["platform"], [])
                self.assertEqual(result["unregistered_candidates"], [])

    def test_pinned_transport_and_source_limit(self):
        requested = []

        def run(argv, *, timeout, text, stdin):
            requested.append(argv)
            report = scan() if argv[-2] == "unit-ops-01" else scan("unit-net-01", B_IP)
            return subprocess.CompletedProcess(argv, 0, json.dumps(report), "private stderr")

        result = audit.collect([], run=run)
        self.assertEqual(set(result["nodes"]), {A, B})
        self.assertEqual(len(requested), 2)
        for argv, pin in zip(requested, (A_IP, B_IP)):
            self.assertIn("StrictHostKeyChecking=yes", argv)
            self.assertIn("ControlPath=none", argv)
            self.assertIn(f"HostKeyAlias={pin}", argv)
            self.assertIn(f"HostName={pin}", argv)

    def test_projection_checks_both_nodes_and_ignores_inactive(self):
        rows = [entry(A, "coredns", A_IP, 53, "tcp+udp"), entry(B, "ops-https", "*", 9443, "https")]
        rows += [{**entry(A, "retired", A_IP, 2222, "tcp"), "status": "retired"}]
        payload = {"generated_from": "inventory/hosts.toml", "endpoints": rows}
        self.assertEqual(audit.projection_rows(json.dumps(payload)), rows[:2])
        payload["endpoints"] = rows[:1]
        with self.assertRaisesRegex(ValueError, "node"):
            audit.projection_rows(json.dumps(payload))


if __name__ == "__main__":
    unittest.main()

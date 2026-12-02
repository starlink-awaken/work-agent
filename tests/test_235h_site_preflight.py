"""Contract tests for the read-only MBP field preflight."""

import importlib.util
import json
from pathlib import Path
import subprocess
import unittest


ENTRYPOINT = Path(__file__).resolve().parents[1] / "ops" / "235h-field" / "preflight.py"
SPEC = importlib.util.spec_from_file_location("field_preflight", ENTRYPOINT)
PREFLIGHT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREFLIGHT)


class FieldFixture:
    def __init__(self):
        self.commands = []
        self.addresses = {"unit-ops-01": "192.168.77.31", "unit-node-02": "192.168.77.209"}
        self.hostnames = {"unit-ops-01": "unit-ops-01", "unit-node-02": "unit-net-01"}
        self.interfaces = {"unit-ops-01": "enp170s0", "unit-node-02": "enp171s0"}
        self.extra_devices = {}
        self.extra_routes = {}
        self.source = "192.168.77.2"
        self.target_interfaces = {}
        self.target_gateways = {}
        self.prefixes = {}
        self.gateways = {}
        self.dns_responses = {}
        self.tailnet_dns_responses = {}
        self.native_address = "100.127.82.84"
        self.stale_summary = False

    def run(self, argv, *, timeout, text, stdin):
        self.commands.append(argv)
        program = Path(argv[0]).name
        stdout = ""
        code = 0
        if program == "route":
            interface = self.target_interfaces.get(argv[-1], "en7")
            stdout = f"interface: {interface}\nflags: <UP,HOST,DONE>\n"
            if argv[-1] in self.target_gateways:
                stdout += f"gateway: {self.target_gateways[argv[-1]]}\n"
        elif program == "ifconfig":
            stdout = f"\tinet {self.source} netmask 0xffffff00 broadcast 192.168.77.255\n"
        elif program == "ssh":
            alias = argv[-2]
            if argv[-1] == "hostname -s":
                stdout = self.hostnames[alias]
            else:
                addresses = [{
                    "flags": ["UP", "LOWER_UP"],
                    "addr_info": [{
                        "family": "inet", "scope": "global", "local": self.addresses[alias],
                        "prefixlen": self.prefixes.get(alias, 24),
                    }],
                }]
                if alias in self.interfaces:
                    addresses[0]["ifname"] = self.interfaces[alias]
                routes = [{"dst": "default", "dev": self.interfaces.get(alias), "gateway": self.gateways.get(alias, "192.168.77.1")}]
                addresses.extend(self.extra_devices.get(alias, ()))
                routes.extend(self.extra_routes.get(alias, ()))
                stdout = "\n".join([self.hostnames[alias], json.dumps(addresses), json.dumps(routes)])
        elif program == "dig":
            if "-r" in argv:
                return subprocess.CompletedProcess(argv, 1, "", "Invalid option: -r")
            if "-b" not in argv:
                return self.tailnet_reading(argv, timeout)
            name = argv[argv.index("A") - 1]
            transport = argv[-1]
            queried = name.split(".")[0]
            response = self.dns_responses.get(
                (queried, transport), self.addresses.get(queried, "192.168.77.1")
            )
            if response == "TIMEOUT":
                raise subprocess.TimeoutExpired(argv, timeout)
            if response == "NXDOMAIN":
                stdout = ";; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 4\n"
            else:
                stdout = f";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 2\n{name}. 10 IN A {response}\n"
        elif program == "dscacheutil":
            stdout = f"name: {argv[-1]}\nip_address: {self.native_address}\n"
        elif program == "curl":
            stdout = json.dumps({"source": "control-01", "stale": self.stale_summary, "payload": "secret"})
            stdout += "\n100.127.82.84\n"
        else:
            raise AssertionError(argv)
        return subprocess.CompletedProcess(argv, code, stdout, "must never appear in report")

    def tailnet_reading(self, argv, timeout):
        address = argv[1][1:]
        name, rrtype, transport = argv[2], argv[3], argv[-1]
        flags = "qr aa"
        status = "NOERROR"
        count = 1
        if rrtype == "A":
            answer = "100.127.82.84"
        else:
            answer = ("ns-a.remote.svc.unit.internal. hostmaster.remote.svc.unit.internal. "
                      "2026112701 180 60 86400 60")
        response = self.tailnet_dns_responses.get((address, transport, rrtype))
        if response == "TIMEOUT":
            raise subprocess.TimeoutExpired(argv, timeout)
        if response == "MALFORMED":
            stdout = "not a DNS answer"
        else:
            if response == "TRUNCATED":
                flags, count = "qr aa tc", 0
            elif response == "REFUSED":
                status, flags, count = "REFUSED", "qr", 0
            elif response == "NOT_AUTHORITATIVE":
                flags = "qr"
            elif response is not None:
                answer = response
            stdout = (
                f";; ->>HEADER<<- opcode: QUERY, status: {status}, id: 42\n"
                f";; flags: {flags}; QUERY: 1, ANSWER: {count}, AUTHORITY: 0, ADDITIONAL: 1\n"
                ";; OPT PSEUDOSECTION:\n"
                "; EDNS: version: 0, flags:; udp: 4096\n"
            )
            if count:
                stdout += f";; ANSWER SECTION:\n{name} 60 IN\t{rrtype}\t{answer}\n"
        return subprocess.CompletedProcess(argv, 0, stdout, "")

    def collect(self, site="home-staging", certificate=Path("/fixture/cert.pem")):
        return PREFLIGHT.collect(site, run=self.run, certificate=certificate)

    @property
    def wired_ssh(self):
        return [args for args in self.commands if Path(args[0]).name == "ssh" and args[-1] == "hostname -s"]


class SitePreflightTests(unittest.TestCase):
    def test_valid_paths_use_dynamic_b_address_and_same_trusted_pin(self):
        fixture = FieldFixture()
        report = fixture.collect("office")
        self.assertTrue(report["checks_passed"])
        self.assertFalse(report["office_accepted"])
        self.assertEqual(report["site"], "office")
        self.assertEqual(report["nodes"]["unit-node-02"]["ipv4"], "192.168.77.209")
        wired = fixture.wired_ssh[-1]
        for option in (
            "HostName=192.168.77.209", "HostKeyAlias=100.127.82.84", "StrictHostKeyChecking=yes",
            "BatchMode=yes", "ProxyJump=none", "ProxyCommand=none", "ControlPath=none",
        ):
            self.assertIn(option, wired)
        self.assertIn("192.168.77.2", wired)
        curl = [args for args in fixture.commands if Path(args[0]).name == "curl"][0]
        self.assertIn("--cacert", curl)
        self.assertNotIn("--insecure", curl)
        self.assertNotIn("--resolve", curl)
        self.assertNotIn("must never appear", json.dumps(report))
        self.assertNotIn("secret", json.dumps(report))

    def test_discovers_active_approved_ops_port_with_old_static_port_unplugged(self):
        f = FieldFixture()
        alias = "unit-ops-01"
        f.interfaces[alias], f.addresses[alias] = "enp171s0", "192.168.77.236"
        f.extra_devices[alias] = [{
            "ifname": "enp170s0", "flags": ["UP", "NO-CARRIER"],
            "addr_info": [{"family": "inet", "scope": "global", "local": "192.168.77.31", "prefixlen": 24}],
        }]
        f.extra_routes[alias] = [{"dst": "default", "dev": "enp170s0", "gateway": "192.168.77.1",
                                  "flags": ["linkdown"]}]
        report = f.collect("office")
        self.assertTrue(report["checks_passed"])
        self.assertEqual(report["nodes"][alias]["interface"], "enp171s0")
        self.assertEqual(report["nodes"][alias]["ipv4"], "192.168.77.236")
        self.assertTrue(any("HostName=192.168.77.236" in call for call in f.wired_ssh))
        self.assertFalse(any("HostName=192.168.77.31" in call for call in f.wired_ssh))

    def test_unapproved_or_ambiguous_ops_port_never_receives_lan_ssh(self):
        for interface in ("docker0", "wlan0", "enp171s0"):
            with self.subTest(interface=interface):
                f = FieldFixture()
                alias = "unit-ops-01"
                if interface == "enp171s0":
                    f.extra_devices[alias] = [{
                        "ifname": interface, "flags": ["UP", "LOWER_UP"],
                        "addr_info": [{"family": "inet", "scope": "global",
                                       "local": "192.168.77.236", "prefixlen": 24}],
                    }]
                else:
                    f.interfaces[alias] = interface
                report = f.collect()
                self.assertFalse(report["checks_passed"])
                self.assertIsNone(report["nodes"][alias]["ipv4"])
                self.assertFalse(any(call[-2] == alias for call in f.wired_ssh))

    def test_routes_on_other_interface_cannot_attest_selected_gateway(self):
        f = FieldFixture()
        f.extra_routes["unit-ops-01"] = [{"dst": "default", "dev": "wlan0", "gateway": "192.168.77.8"}]
        self.assertTrue(f.collect()["checks_passed"])

    def test_no_lan_dns_or_lan_ssh_without_router_source_on_expected_network(self):
        fixture = FieldFixture()
        fixture.source = "192.168.31.2"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["router"]["status"], "BLOCKED")
        self.assertFalse(fixture.wired_ssh)
        self.assertFalse(any(Path(args[0]).name == "dig" and "-b" in args for args in fixture.commands))

    def test_wrong_target_route_or_wrong_prefix_blocks_targeted_ssh(self):
        fixture = FieldFixture()
        fixture.target_interfaces["192.168.77.31"] = "en0"
        fixture.prefixes["unit-node-02"] = 16
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertFalse(fixture.wired_ssh)
        self.assertEqual(report["nodes"]["unit-ops-01"]["lan_ssh"]["status"], "BLOCKED")
        self.assertEqual(report["nodes"]["unit-node-02"]["tailnet_ssh"]["status"], "MISMATCH")

    def test_wrong_identity_or_unsafe_discovered_address_never_receives_ssh(self):
        fixture = FieldFixture()
        fixture.hostnames["unit-ops-01"] = "different-host"
        fixture.addresses["unit-node-02"] = "192.168.77.209\n-oStrictHostKeyChecking=no"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertFalse(fixture.wired_ssh)
        self.assertEqual(report["nodes"]["unit-ops-01"]["tailnet_ssh"]["status"], "MISMATCH")
        self.assertNotIn("no", [arg for args in fixture.commands for arg in args if arg.startswith("HostName=")])

    def test_missing_interface_metadata_is_reported_without_a_traceback(self):
        fixture = FieldFixture()
        del fixture.interfaces["unit-node-02"]
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["nodes"]["unit-node-02"]["tailnet_ssh"]["status"], "MISMATCH")

    def test_ipv4_next_hop_is_not_a_direct_route_even_on_expected_interface(self):
        fixture = FieldFixture()
        fixture.target_gateways["192.168.77.31"] = "192.168.77.3"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["nodes"]["unit-ops-01"]["lan_ssh"]["status"], "BLOCKED")

    def test_duplicate_discovery_blocks_both_wired_addresses(self):
        fixture = FieldFixture()
        fixture.addresses["unit-node-02"] = fixture.addresses["unit-ops-01"]
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertFalse(fixture.wired_ssh)
        self.assertEqual(report["nodes"]["unit-node-02"]["lan_ssh"]["status"], "BLOCKED")

    def test_wrong_gateway_keeps_wired_verification_but_fails_preflight(self):
        fixture = FieldFixture()
        fixture.gateways["unit-node-02"] = "192.168.77.3"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["nodes"]["unit-node-02"]["gateway"]["status"], "MISMATCH")
        self.assertEqual(report["nodes"]["unit-node-02"]["lan_ssh"]["status"], "PASS")

    def test_router_nxdomain_is_distinct_from_transport_timeout_and_wrong_a(self):
        fixture = FieldFixture()
        fixture.dns_responses[("unit-ops-01", "+notcp")] = "NXDOMAIN"
        fixture.dns_responses[("unit-ops-01", "+tcp")] = "TIMEOUT"
        fixture.dns_responses[("unit-node-02", "+tcp")] = "192.168.77.250"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["router"]["dns"]["tcp"]["status"], "PASS")
        self.assertEqual(report["nodes"]["unit-ops-01"]["router_dns"]["udp"]["status"], "NXDOMAIN")
        self.assertEqual(report["nodes"]["unit-ops-01"]["router_dns"]["tcp"]["status"], "UNREACHABLE")
        self.assertEqual(report["nodes"]["unit-node-02"]["router_dns"]["tcp"]["status"], "MISMATCH")
        for args in fixture.commands:
            if Path(args[0]).name == "dig" and "-b" in args:
                self.assertIn("@192.168.77.1", args)

    def test_tailnet_dns_verifies_both_replicas_and_both_transports(self):
        fixture = FieldFixture()
        report = fixture.collect()
        dns = report["tailnet_dns"]
        self.assertEqual(dns["status"], "PASS")
        self.assertEqual(dns["serial"], 2026112701)
        self.assertEqual(set(dns["replicas"]), {"unit-ops-01", "unit-node-02"})
        for replica in dns["replicas"].values():
            for protocol in ("udp", "tcp"):
                self.assertEqual(replica[protocol]["a"]["status"], "PASS")
                self.assertEqual(replica[protocol]["soa"]["serial"], 2026112701)
        queries = [args for args in fixture.commands if Path(args[0]).name == "dig" and "-b" not in args]
        self.assertEqual(len(queries), 8)
        self.assertEqual({args[1] for args in queries}, {"@100.111.221.105", "@100.127.82.84"})
        self.assertEqual({args[2] for args in queries},
                         {"ops.remote.svc.unit.internal.", "remote.svc.unit.internal."})
        self.assertEqual({args[-1] for args in queries}, {"+notcp", "+tcp"})
        for args in queries:
            self.assertIn("+norecurse", args)
            self.assertIn("+ignore", args)

    def test_tailnet_dns_missing_replica_cannot_pass_preflight(self):
        fixture = FieldFixture()
        for transport in ("+notcp", "+tcp"):
            for rrtype in ("A", "SOA"):
                fixture.tailnet_dns_responses[("100.127.82.84", transport, rrtype)] = "TIMEOUT"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["summary"]["https"]["status"], "PASS")
        dns = report["tailnet_dns"]
        self.assertEqual(dns["status"], "DEGRADED")
        self.assertEqual(dns["replicas"]["unit-node-02"]["tcp"]["soa"]["status"], "UNREACHABLE")

    def test_tailnet_dns_divergent_soa_serial_across_provider_or_transport(self):
        for address in ("100.111.221.105", "100.127.82.84"):
            with self.subTest(address=address):
                fixture = FieldFixture()
                fixture.tailnet_dns_responses[(address, "+tcp", "SOA")] = (
                    "ns-a.remote.svc.unit.internal. hostmaster.remote.svc.unit.internal. "
                    "2026112702 180 60 86400 60"
                )
                report = fixture.collect()
                self.assertFalse(report["checks_passed"])
                dns = report["tailnet_dns"]
                self.assertEqual(dns["status"], "DIVERGENT")
                self.assertEqual(dns["serials"], [2026112701, 2026112702])

    def test_tailnet_dns_distinguishes_wrong_answer_from_malformed_output(self):
        fixture = FieldFixture()
        fixture.tailnet_dns_responses[("100.111.221.105", "+notcp", "A")] = "100.111.221.105"
        fixture.tailnet_dns_responses[("100.111.221.105", "+tcp", "A")] = "MALFORMED"
        fixture.tailnet_dns_responses[("100.111.221.105", "+notcp", "SOA")] = (
            "ns-a.remote.svc.unit.internal. hostmaster.remote.svc.unit.internal. 4294967296 180 60 86400 60"
        )
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        replica = report["tailnet_dns"]["replicas"]["unit-ops-01"]
        self.assertEqual(replica["udp"]["a"]["status"], "MISMATCH")
        self.assertEqual(replica["tcp"]["a"]["status"], "MALFORMED")
        self.assertEqual(replica["udp"]["soa"]["status"], "MALFORMED")

    def test_tailnet_dns_rejects_malformed_soa_names(self):
        fixture = FieldFixture()
        fixture.tailnet_dns_responses[("100.111.221.105", "+tcp", "SOA")] = (
            "ns-a@remote.svc.unit.internal. hostmaster.remote.svc.unit.internal. 2026112701 180 60 86400 60"
        )
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["tailnet_dns"]["replicas"]["unit-ops-01"]["tcp"]["soa"]["status"], "MALFORMED")

    def test_tailnet_dns_rejects_duplicate_and_inconsistent_answer_counts(self):
        name = "ops.remote.svc.unit.internal."
        answer = f"{name} 60 IN A 100.127.82.84\n"
        head = ";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 42\n"
        response = head + ";; flags: qr aa; QUERY: 1, ANSWER: {}, AUTHORITY: 0, ADDITIONAL: 1\n"
        checks = ((2, "MISMATCH"), (1, "MALFORMED"))
        for reported_count, status in checks:
            with self.subTest(reported_count=reported_count):
                result = PREFLIGHT.authority_answer(
                    response.format(reported_count) + answer * 2, name, "A", "100.127.82.84"
                )
                self.assertEqual(result["status"], status)

    def test_tailnet_dns_refused_truncated_and_non_authoritative_are_distinct(self):
        fixture = FieldFixture()
        fixture.tailnet_dns_responses[("100.127.82.84", "+notcp", "A")] = "TRUNCATED"
        fixture.tailnet_dns_responses[("100.127.82.84", "+tcp", "A")] = "REFUSED"
        fixture.tailnet_dns_responses[("100.127.82.84", "+tcp", "SOA")] = "NOT_AUTHORITATIVE"
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        replica = report["tailnet_dns"]["replicas"]["unit-node-02"]
        self.assertEqual(replica["udp"]["a"]["status"], "TRUNCATED")
        self.assertEqual(replica["tcp"]["a"]["status"], "REFUSED")
        self.assertEqual(replica["tcp"]["soa"]["status"], "NOT_AUTHORITATIVE")

    def test_native_wrong_ip_or_missing_cert_prevents_https_with_no_override(self):
        fixture = FieldFixture()
        fixture.native_address = "192.168.77.209"
        report = fixture.collect()
        self.assertEqual(report["summary"]["native_dns"]["status"], "MISMATCH")
        self.assertEqual(report["summary"]["https"]["status"], "BLOCKED")
        self.assertFalse(any(Path(args[0]).name == "curl" for args in fixture.commands))

        fixture = FieldFixture()
        report = fixture.collect(certificate=None)
        self.assertEqual(report["summary"]["https"]["reason"], "certificate_unavailable")
        self.assertFalse(any(Path(args[0]).name == "curl" for args in fixture.commands))

    def test_stale_summary_fails_verified_https_content_check(self):
        fixture = FieldFixture()
        fixture.stale_summary = True
        report = fixture.collect()
        self.assertFalse(report["checks_passed"])
        self.assertEqual(report["summary"]["https"]["status"], "MISMATCH")


if __name__ == "__main__":
    unittest.main()

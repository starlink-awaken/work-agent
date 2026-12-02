"""Contract tests for explicitly selected 235H administrative SSH."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import unittest

ENTRYPOINT = Path(__file__).resolve().parents[1] / "ops" / "235h-field" / "connect.py"
SPEC = importlib.util.spec_from_file_location("field_connect", ENTRYPOINT)
CONNECT = importlib.util.module_from_spec(SPEC)
sys.path.insert(0, str(ENTRYPOINT.parent))
try:
    SPEC.loader.exec_module(CONNECT)
finally:
    sys.path.pop(0)


class Fixture:
    def __init__(self):
        self.calls = []
        self.launches = []
        self.media = "autoselect (1000baseT <full-duplex>)"
        self.carrier = "active"
        self.local_dns = {}
        self.lan_status = {}
        self.tailnet_status = True
        self.route_interface = {}
        self.b_address = "192.168.77.219"

    def run(self, argv, *, timeout, text, stdin):
        self.calls.append(argv)
        program = Path(argv[0]).name
        stdout = ""
        code = 0
        if program == "route":
            interface = self.route_interface.get(argv[-1], "en7")
            stdout = f"interface: {interface}\nflags: <UP,HOST,DONE>\n"
        elif program == "ifconfig":
            stdout = (f"inet 192.168.77.2 netmask 0xffffff00 broadcast 192.168.77.255\n"
                      f"media: {self.media}\nstatus: {self.carrier}\n")
        elif program == "dig":
            self.assert_dns(argv)
            owner = argv[argv.index("A") - 1]
            entries = self.local_dns.get(owner, [])
            stdout = (";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 2\n"
                      f";; flags: qr aa ra; QUERY: 1, ANSWER: {len(entries)}, AUTHORITY: 0, ADDITIONAL: 0\n")
            stdout += "".join(f"{owner} 0 IN A {ip}\n" for ip in entries)
        elif program == "ssh":
            alias = argv[-2]
            host = next(x.split("=", 1)[1] for x in argv if x.startswith("HostName="))
            tailnet, name, interface = CONNECT.preflight.NODES[alias]
            if host == tailnet:
                if not self.tailnet_status:
                    code = 255
                elif argv[-1] == "hostname -s":
                    stdout = name
                else:
                    address = self.b_address if alias == "unit-node-02" else "192.168.77.31"
                    address_row = {"family": "inet", "scope": "global", "local": address, "prefixlen": 24}
                    stdout = "\n".join([
                        name,
                        json.dumps([{"ifname": interface, "flags": ["UP", "LOWER_UP"], "addr_info": [address_row]}]),
                        json.dumps([{"dst": "default", "dev": interface, "gateway": "192.168.77.1"}]),
                    ])
            else:
                outcome = self.lan_status.get(host, name)
                code = 255 if outcome is None else 0
                stdout = outcome or ""
        else:
            raise AssertionError(argv)
        return subprocess.CompletedProcess(argv, code, stdout, "UNSAFE_RAW_FIELD")

    @staticmethod
    def assert_dns(argv):
        assert "@192.168.77.1" in argv and "-b" in argv and "192.168.77.2" in argv
        assert "+norecurse" in argv and "+ignore" in argv

    def exec(self, program, argv):
        self.launches.append((program, argv))
        return 19

    def run_cli(self, *args):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = CONNECT.main(list(args), run=self.run, exec_ssh=self.exec)
        return rc, out.getvalue(), err.getvalue()

    @property
    def ssh_calls(self):
        return [row for row in self.calls if Path(row[0]).name == "ssh"]


class LocalConnectTest(unittest.TestCase):
    def test_local_dns_keeps_working_without_tailnet(self):
        f = Fixture()
        f.local_dns["unit-ops-01.unit.internal."] = ["192.168.77.31"]
        f.tailnet_status = False
        rc, out, _ = f.run_cli("unit-ops-01", "--check")
        report = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertEqual(report["selected_via"], "lan")
        self.assertEqual(report["discovered_by"], "router_dns")
        self.assertEqual(len(f.ssh_calls), 1)
        self.assertIn("HostName=192.168.77.31", f.ssh_calls[0])
        self.assertIn("HostKeyAlias=100.111.221.105", f.ssh_calls[0])
        self.assertNotIn("UNSAFE_RAW_FIELD", out)
        self.assertFalse(f.launches)

    def test_dns_stale_wrong_pin_falls_back_to_authenticated_dhcp_discovery(self):
        f = Fixture()
        f.local_dns["unit-node-02.unit.internal."] = ["192.168.77.207"]
        f.lan_status["192.168.77.207"] = None
        rc, out, _ = f.run_cli("unit-node-02", "--via", "lan", "--check")
        report = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertEqual(report["selected_via"], "lan")
        self.assertEqual(report["discovered_by"], "tailnet_ssh")
        self.assertEqual(report["ipv4"], f.b_address)
        self.assertTrue(any("HostName=100.127.82.84" in argv for argv in f.ssh_calls))
        self.assertIn("192.168.77.2", f.ssh_calls[-1])
        self.assertFalse(f.launches)

    def test_invalid_dns_candidates_are_never_probed_as_lan(self):
        for values in (["192.168.77.1"], ["192.168.77.2"], ["192.168.77.255"],
                       ["192.168.88.3"], ["192.168.77.201", "192.168.77.203"]):
            with self.subTest(values=values):
                f = Fixture()
                f.local_dns["unit-node-02.unit.internal."] = values
                rc, out, _ = f.run_cli("unit-node-02", "--via", "lan", "--check")
                self.assertEqual(rc, 0)
                self.assertEqual(json.loads(out)["ipv4"], f.b_address)
                self.assertFalse(any(f"HostName={ip}" in row for row in f.ssh_calls for ip in values))

    def test_wifi_or_unplugged_does_not_count_as_wired(self):
        for media, carrier in (("autoselect", "active"), ("autoselect (1000baseT <full-duplex>)", "inactive")):
            with self.subTest(media=media, carrier=carrier):
                f = Fixture()
                f.media, f.carrier = media, carrier
                rc, out, _ = f.run_cli("unit-node-02", "--check")
                self.assertEqual(rc, 0)
                self.assertEqual(json.loads(out)["selected_via"], "tailnet")
                self.assertEqual(len(f.ssh_calls), 1)
                self.assertFalse(any(Path(args[0]).name == "dig" for args in f.calls))
                f = Fixture()
                f.media, f.carrier = media, carrier
                rc, out, _ = f.run_cli("unit-node-02", "--via", "lan", "--check")
                self.assertEqual(rc, 1)
                self.assertIsNone(json.loads(out)["selected_via"])
                self.assertEqual(f.ssh_calls, [])

    def test_tailnet_forced_bypasses_lan_and_launches_one_command(self):
        f = Fixture()
        args = ["printf", "%s", "a b; echo never", "$HOME", "-x"]
        rc, _, _ = f.run_cli("unit-node-02", "--via", "tailnet", "--", *args)
        self.assertEqual(rc, 19)
        self.assertEqual(len(f.calls), 1)
        self.assertEqual(len(f.launches), 1)
        program, argv = f.launches[0]
        self.assertEqual(program, "/usr/bin/ssh")
        self.assertIn("-T", argv)
        self.assertIn("HostName=100.127.82.84", argv)
        self.assertIn("HostKeyAlias=100.127.82.84", argv)
        self.assertIn("ClearAllForwardings=yes", argv)
        self.assertEqual(argv[-2], "unit-node-02")
        self.assertEqual(shlex.split(argv[-1]), args)

    def test_lan_terminal_requests_tty_and_binds_source(self):
        f = Fixture()
        f.local_dns["unit-ops-01.unit.internal."] = ["192.168.77.31"]
        rc, _, _ = f.run_cli("unit-ops-01")
        self.assertEqual(rc, 19)
        self.assertEqual(len(f.launches), 1)
        _, argv = f.launches[0]
        self.assertIn("-t", argv)
        self.assertEqual(argv[argv.index("-b") + 1], "192.168.77.2")
        self.assertEqual(argv[-1], "unit-ops-01")

    def test_route_mismatch_does_not_execute_on_forced_lan(self):
        f = Fixture()
        f.local_dns["unit-node-02.unit.internal."] = [f.b_address]
        f.route_interface[f.b_address] = "en0"
        rc, out, _ = f.run_cli("unit-node-02", "--via", "lan", "--check")
        self.assertEqual(rc, 1)
        self.assertIsNone(json.loads(out)["selected_via"])
        self.assertFalse(any(f"HostName={f.b_address}" in row for row in f.ssh_calls))
        self.assertFalse(f.launches)

    def test_invalid_alias_or_implicit_command_is_rejected(self):
        f = Fixture()
        for argv in (("other", "--check"), ("unit-ops-01", "hostname"), ("unit-ops-01", "--check", "--", "hostname")):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                CONNECT.main(list(argv), run=f.run, exec_ssh=f.exec)
        self.assertFalse(f.calls)


if __name__ == "__main__":
    unittest.main()

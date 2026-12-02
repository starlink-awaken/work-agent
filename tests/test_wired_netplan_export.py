"""Isolated contracts for the wired Netplan backup exporter."""

from __future__ import annotations

import grp
import os
import stat
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "ops" / "network-recovery" / "export_wired_netplan.py"
sys.path.insert(0, str(ROOT / "scripts"))
from _bounded_read import run_compat  # noqa: E402


STATIC = """\
# PRIVATE COMMENT
network:
  version: 2
  renderer: networkd
  ethernets:
    management:
      match:
        macaddress: "02:AA:BB:CC:DD:EE"
        name: "*"
      set-name: enp170s0
      dhcp4: false
      dhcp6: false
      accept-ra: false
      optional: true
      addresses: [192.0.2.31/24, "2001:DB8::31/64"]
      routes:
        - to: default
          via: 192.0.2.1
          metric: 100
          table: 254
          on-link: true
        - to: "2001:db8:1::/64"
          via: "2001:db8::1"
      nameservers:
        addresses: [192.0.2.53, "2001:DB8::53"]
        search: [Example.TEST, "~example.test", "~."]
"""

DHCP = """\
network:
  version: 2
  ethernets:
    enp2s0:
      dhcp4: true
      dhcp6: false
      accept-ra: true
      optional: false
"""

PRIVATE = "DO-NOT-PRINT-THIS-INPUT"


class WiredNetplanExport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.source = self.directory / "wired-source.yaml"
        self.output = self.directory / "wired-export.yaml"
        self.write_source(DHCP)

    def write_source(self, value, permissions=0o600):
        self.source.write_text(textwrap.dedent(value), encoding="utf-8")
        self.source.chmod(permissions)

    def export(self, *extra):
        return run_compat(
            [
                sys.executable, "-B", str(SCRIPT), "--source", str(self.source),
                "--output", str(self.output), *extra,
            ],
            timeout=4,
            text=True,
        )

    def retain_on_failure(self, *extra):
        self.output.write_bytes(b"previous valid export")
        before = self.output.stat()
        result = self.export(*extra)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(PRIVATE, result.stdout + result.stderr)
        self.assertEqual(self.output.read_bytes(), b"previous valid export")
        self.assertEqual(self.output.stat().st_ino, before.st_ino)
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()),
                         [self.output.name, self.source.name])

    def test_writes_normalized_wired_static_config_with_dns_and_routes(self):
        self.write_source(STATIC)
        result = self.export("--group", grp.getgrgid(os.getegid()).gr_name)
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = self.output.read_text(encoding="utf-8")
        self.assertNotIn("PRIVATE COMMENT", raw)
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o640)
        self.assertEqual(self.output.stat().st_gid, os.getegid())
        out = yaml.safe_load(raw)["network"]
        self.assertEqual(out["renderer"], "networkd")
        iface = out["ethernets"]["management"]
        self.assertEqual(iface["match"], {"macaddress": "02:aa:bb:cc:dd:ee", "name": "*"})
        self.assertEqual(iface["set-name"], "enp170s0")
        self.assertEqual(iface["addresses"], ["192.0.2.31/24", "2001:db8::31/64"])
        self.assertEqual(iface["routes"], [
            {"to": "default", "via": "192.0.2.1", "metric": 100, "table": 254, "on-link": True},
            {"to": "2001:db8:1::/64", "via": "2001:db8::1"},
        ])
        self.assertEqual(iface["nameservers"], {
            "addresses": ["192.0.2.53", "2001:db8::53"],
            "search": ["example.test", "~example.test", "~."],
        })

    def test_supports_dhcp_and_replaces_existing_export_atomically(self):
        self.output.write_bytes(b"old")
        with self.output.open("rb") as existing:
            result = self.export()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(existing.read(), b"old")
        self.assertEqual(yaml.safe_load(self.output.read_text()), yaml.safe_load(DHCP))
        self.assertEqual(self.source.read_text(), DHCP)

    def test_refuses_credential_bearing_and_unrecognized_config(self):
        for unsupported in (
            DHCP + "  wifis: {wlan0: {password: " + PRIVATE + "}}\n",
            DHCP + "  tunnels: {}\n",
            DHCP + "      auth: {password: " + PRIVATE + "}\n",
            DHCP + "      dhcp4-overrides: {use-dns: false}\n",
            DHCP + "      nameservers: {password: " + PRIVATE + "}\n",
            DHCP + "      routes: [{to: default, via: 192.0.2.1, scope: link}]\n",
        ):
            with self.subTest(unsupported=unsupported.splitlines()[-1].split(":")[0]):
                self.write_source(unsupported)
                self.retain_on_failure()

    def test_refuses_duplicates_anchors_aliases_and_multiple_documents(self):
        for malformed in (
            DHCP + "      dhcp4: false\n",
            DHCP + "  version: 2\n",
            DHCP + "  version: 1\n",
            DHCP + "      nameservers: &dns {addresses: [192.0.2.53]}\n",
            DHCP + "      nameservers: *dns\n",
            DHCP + "---\nnetwork: {}\n",
            "network: {version: 2, ethernets: {}}\n",
        ):
            with self.subTest(value=malformed.splitlines()[-1]):
                self.write_source(malformed)
                self.retain_on_failure()

    def test_refuses_heterogeneous_or_unsafe_values_without_leaking_input(self):
        for malformed in (
            DHCP.replace("version: 2", 'version: "2"'),
            DHCP.replace("dhcp4: true", 'dhcp4: "true"'),
            DHCP.replace("enp2s0:", f'"enp2s0; {PRIVATE}":'),
            DHCP + '      set-name: "enp2s0; touch marker"\n',
            DHCP + '      match: {macaddress: "02:xx:bb:cc:dd:ee"}\n',
            DHCP + '      match: {name: "*"}\n',
            DHCP + '      addresses: [192.0.2.31/33]\n',
            DHCP + '      addresses: [192.0.2.31]\n',
            DHCP + '      nameservers: {addresses: [123, 192.0.2.53]}\n',
            DHCP + f'      nameservers: {{search: ["example.com; {PRIVATE}"]}}\n',
            DHCP + '      routes: [{to: 192.0.2.0/24, via: "2001:db8::1"}]\n',
            DHCP + '      routes: [{to: default, via: 192.0.2.1, metric: true}]\n',
            DHCP + '      routes: [{to: 192.0.2.1/24, via: 192.0.2.1, metric: -1}]\n',
            DHCP + '      routes: [{to: default, via: 192.0.2.1, table: 4294967296}]\n',
        ):
            with self.subTest(value=malformed.splitlines()[-1].split(":")[0]):
                self.write_source(malformed)
                self.retain_on_failure()

    def test_refuses_group_writable_export_directory(self):
        self.directory.chmod(0o770)
        self.addCleanup(self.directory.chmod, 0o700)
        self.retain_on_failure()

    def test_refuses_group_not_on_the_system(self):
        self.retain_on_failure("--group", "nonexistent-wired-export-group")

    def test_refuses_readable_or_oversized_sources(self):
        self.source.chmod(0o640)
        self.retain_on_failure()
        self.write_source(DHCP + "# " + PRIVATE + "x" * 65_537)
        self.retain_on_failure()

    def test_does_not_follow_source_symlinks_or_block_on_a_fifo(self):
        self.source.unlink()
        other = self.directory / "unreachable-private-test"
        other.write_text(DHCP)
        other.chmod(0o600)
        self.source.symlink_to(other)
        self.addCleanup(other.unlink)
        self.output.write_bytes(b"old")
        self.assertNotEqual(self.export().returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"old")
        self.source.unlink()
        os.mkfifo(self.source, 0o600)
        self.assertNotEqual(self.export().returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"old")

    def test_does_not_overwrite_output_symlinks_or_source_hardlinks(self):
        other = self.directory / "existing"
        other.write_bytes(b"old")
        self.output.symlink_to(other)
        self.assertNotEqual(self.export().returncode, 0)
        self.assertTrue(self.output.is_symlink())
        self.assertEqual(other.read_bytes(), b"old")
        self.output.unlink()
        os.link(self.source, self.output)
        self.assertNotEqual(self.export().returncode, 0)
        self.assertEqual(self.output.stat().st_ino, self.source.stat().st_ino)
        self.assertEqual(self.source.read_text(), DHCP)


if __name__ == "__main__":
    unittest.main()

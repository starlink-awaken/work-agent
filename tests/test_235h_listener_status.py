from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    "fleet_listener_status", Path(__file__).resolve().parents[1] / "ops" / "235h-field" / "fleet-listener-status.py",
)
listener = importlib.util.module_from_spec(spec)
spec.loader.exec_module(listener)
NOW = datetime(2026, 11, 27, 8, 0, 0, tzinfo=timezone.utc)


def binding(address, port=53, *, protocol="tcp", family=4):
    return {
        "family": family, "transport": protocol, "address": address, "port": port,
        "interface": "private-interface", "private_payload": "raw-secret",
    }


def report():
    nodes = {}
    for node, hostname in (("infra-ops-01", "unit-ops-01"), ("infra-net-01", "unit-net-01")):
        address = "198.51.100.9"
        sockets = [binding(address), binding(address, protocol="udp")]
        nodes[node] = {
            "hostname": hostname, "observer_transport": "strict_ssh_tailnet", "status": "PASS",
            "unregistered_candidates": [], "platform": [binding("192.0.2.1", 40001)],
            "endpoints": {f"{node}-dns": {
                "status": "PASS", "declared_bind": address,
                "expected": sockets.copy(), "actual": sockets.copy(), "missing": [],
            }},
        }
    return {"schema": 1, "source": "control-01", "observed_at": NOW.isoformat(),
            "status": "PASS", "nodes": nodes,
            "projection": {"source": "inventory/hosts.toml", "sha256": "a" * 64}}


class TestStatus(unittest.TestCase):
    def test_fresh_pass_contains_only_sanitized_listeners(self):
        view = listener.summarize(report(), NOW)
        self.assertEqual((view["freshness"], view["reported_status"]), ("FRESH", "PASS"))
        node = view["nodes"]["infra-ops-01"]
        self.assertEqual(node["unknown_count"], 0)
        self.assertEqual(node["endpoint_count"], 1)
        ep = node["endpoints"]["infra-ops-01-dns"]
        self.assertEqual(ep["protocols"], ["tcp", "udp"])
        self.assertEqual(ep["expected"][0]["port"], 53)
        self.assertEqual(view["projection_sha256"], "a" * 64)
        for unexpected in ("private-interface", "raw-secret", "192.0.2.1", "inventory/hosts.toml"):
            self.assertNotIn(unexpected, json.dumps(view))

    def test_fleet_id_or_peer_hostname_cannot_impersonate_ops_host(self):
        for other in ("infra-ops-01", "unit-net-01"):
            raw = report()
            raw["nodes"]["infra-ops-01"]["hostname"] = other
            self.assertEqual(listener.summarize(raw, NOW)["status"], "UNAVAILABLE")

    def test_fresh_review_reports_deduplicated_actionable_unknown_bindings(self):
        raw = report()
        raw["status"] = "REVIEW"
        node = raw["nodes"]["infra-ops-01"]
        node["status"] = "REVIEW"
        node["unregistered_candidates"] = [
            binding("192.0.2.9", 39997),
            dict(binding("192.0.2.9", 39997), interface="another-interface"),
        ]
        ep = node["endpoints"]["infra-ops-01-dns"]
        ep["status"] = "MISSING"
        ep["missing"] = [ep["actual"].pop()]
        view = listener.summarize(raw, NOW)
        self.assertEqual(view["status"], "REVIEW")
        node = view["nodes"]["infra-ops-01"]
        self.assertEqual(node["unknown_count"], 1)
        self.assertEqual(node["unregistered_candidates"], [
            {"family": 4, "transport": "tcp", "address": "192.0.2.9", "port": 39997},
        ])
        self.assertNotIn("another-interface", json.dumps(view))
        self.assertNotIn("raw-secret", json.dumps(view))
        output = StringIO()
        with redirect_stdout(output):
            listener.display(view)
        self.assertIn("projection SHA-256 " + ("a" * 64), output.getvalue())
        self.assertIn("unregistered tcp/IPv4 192.0.2.9:39997", output.getvalue())
        self.assertEqual(node["endpoints"]["infra-ops-01-dns"]["missing"][0]["transport"], "udp")

    def test_undetermined_node_keeps_unknown_count_null(self):
        raw = report()
        raw["status"] = "REVIEW"
        target = "infra-net-01"
        raw["nodes"][target] = {
            "status": "UNDETERMINED", "reason": "probe_unavailable",
            "platform": [], "unregistered_candidates": [],
            "endpoints": {target + "-dns": {"status": "UNDETERMINED"}},
        }
        view = listener.summarize(raw, NOW)
        self.assertEqual(view["status"], "REVIEW")
        self.assertEqual(view["nodes"][target]["status"], "UNDETERMINED")
        self.assertIsNone(view["nodes"][target]["unknown_count"])

    def test_stale_keeps_last_verdict_separate_from_freshness(self):
        raw = report()
        view = listener.summarize(raw, NOW + timedelta(seconds=661))
        self.assertEqual((view["status"], view["freshness"], view["reported_status"]),
                         ("STALE", "STALE", "PASS"))
        self.assertEqual(view["nodes"], {})
        self.assertEqual(view["projection_sha256"], "a" * 64)
        self.assertEqual(listener.summarize(raw, NOW + timedelta(seconds=660))["status"], "PASS")

    def test_envelope_and_utc_time_are_checked(self):
        for invalid in (
            dict(report(), schema=True), dict(report(), source="another"),
            dict(report(), nodes={"infra-ops-01": {}}),
            dict(report(), observed_at="2026-11-27T08:00:00-00:00"),
            dict(report(), observed_at="2026-11-27T08:00:00"),
            dict(report(), observed_at="2026-11-27T08:00:16Z"),
            dict(report(), projection={"source": "wrong", "sha256": "raw-secret"}),
            dict(report(), status="REVIEW"),
        ):
            with self.subTest(invalid=invalid.keys()):
                self.assertEqual(listener.summarize(invalid, NOW)["status"], "UNAVAILABLE")

    def test_receiver_is_read_only_and_accepts_fresh_review(self):
        raw = report()
        raw["status"] = "REVIEW"
        raw["nodes"]["infra-ops-01"]["status"] = "REVIEW"
        raw["nodes"]["infra-ops-01"]["unregistered_candidates"] = [binding("192.0.2.9", 39997)]
        raw["observed_at"] = datetime.now(timezone.utc).isoformat()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "receipt.json"
            path.write_text(json.dumps(raw))
            original = path.read_bytes()
            output = StringIO()
            with redirect_stdout(output):
                self.assertEqual(listener.main(["--validate", str(path)]), 0)
            self.assertEqual(output.getvalue(), "")
            self.assertEqual(path.read_bytes(), original)
            raw["observed_at"] = NOW.replace(year=2000).isoformat()
            path.write_text(json.dumps(raw))
            self.assertNotEqual(listener.main(["--validate", str(path)]), 0)

    def test_invalid_files_are_unavailable_and_dont_leak_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            target = root / "target"
            target.write_text('{"duplicated":1,"duplicated":2}')
            self.assertEqual(listener.read_status(target, NOW)["status"], "UNAVAILABLE")
            target.write_bytes(b" " * 32769)
            self.assertEqual(listener.read_status(target, NOW)["status"], "UNAVAILABLE")
            link = root / "link"
            link.symlink_to(target)
            self.assertEqual(listener.read_status(link, NOW)["status"], "UNAVAILABLE")
            fifo = root / "fifo"
            os.mkfifo(fifo)
            status = listener.read_status(fifo, NOW)
            self.assertEqual(status["status"], "UNAVAILABLE")
            self.assertNotIn(temp, json.dumps(status))

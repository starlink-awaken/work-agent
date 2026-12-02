"""Contracts for the fixed Fleet Ops summary reader."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import socket
import ssl
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "ops" / "network-recovery" / "fleet_ops_summary.py"
PRIVATE = "private-diagnostic-not-for-output"
COUNTS = {"PASS": 1, "PENDING": 1, "BLOCKED": 0, "INVALID": 0}
NOW = 1796204100.5
PRIMARY = {
    "source": "control-01", "stale": False, "state_ts": 1796204000.5,
    "hosts": 1, "active_alerts": 8, "maintenance": COUNTS, "private": PRIVATE,
}
FALLBACK = {
    "schema": 1, "inventory_status": "OK", "snapshot_status": "FRESH",
    "summary": COUNTS, "hosts": [{"id": "a", "status": "PASS"}, {"id": "b", "status": "PENDING"}],
}


class FleetOpsSummary(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Fleet Ops summary client has not been implemented")
        spec = importlib.util.spec_from_file_location("fleet_ops_summary", SCRIPT)
        self.client = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.client)

    def test_primary_projects_tallies_without_confusing_sample_and_inventory(self):
        result = self.client.project_primary(PRIMARY, now=NOW)
        self.assertEqual(result["source"], "control-01")
        self.assertEqual(result["sampled_hosts"], 1)
        self.assertEqual(result["inventory_hosts"], 2)
        self.assertEqual(result["maintenance"], COUNTS)
        self.assertEqual(result["active_alerts"], 8)
        self.assertNotIn(PRIVATE, json.dumps(result))

    def test_primary_rejects_stale_wrong_source_and_malformed_counts(self):
        for fields, expected in (
            ({"stale": True}, "primary-stale"),
            ({"stale": 0}, "primary-malformed"),
            ({"source": PRIVATE}, "primary-malformed"),
            ({"state_ts": float("inf")}, "primary-malformed"),
            ({"state_ts": True}, "primary-malformed"),
            ({"active_alerts": -1}, "primary-malformed"),
            ({"hosts": 3}, "primary-malformed"),
            ({"maintenance": {"PASS": True}}, "primary-malformed"),
        ):
            with self.subTest(fields=fields), self.assertRaises(self.client.SummaryError) as caught:
                self.client.project_primary({**PRIMARY, **fields}, now=NOW)
            self.assertEqual(caught.exception.code, expected)
            self.assertFalse(caught.exception.fallback)

    def test_primary_clock_checks_age_and_future_skew_independently(self):
        for observed in (NOW - 901, NOW + 31):
            with self.subTest(observed=observed), self.assertRaises(self.client.SummaryError) as caught:
                self.client.project_primary({**PRIMARY, "state_ts": observed}, now=NOW)
            self.assertEqual(caught.exception.code, "primary-stale")
            self.assertFalse(caught.exception.fallback)
        self.client.project_primary({**PRIMARY, "state_ts": NOW - 900}, now=NOW)
        self.client.project_primary({**PRIMARY, "state_ts": NOW + 30}, now=NOW)

    def test_fallback_requires_fresh_consistent_authoritative_report(self):
        good = self.client.project_fallback(FALLBACK)
        self.assertEqual(good["inventory_hosts"], 2)
        self.assertEqual(good["maintenance"], COUNTS)
        self.assertNotIn("sampled_hosts", good)
        self.assertNotIn("active_alerts", good)
        self.assertNotIn("observed_at", good)
        for fields in (
            {"schema": True},
            {"snapshot_status": "STALE"},
            {"inventory_status": "INVALID"},
            {"hosts": []},
            {"hosts": [{"id": "a", "status": "PASS"}, {"id": "a", "status": "PENDING"}]},
            {"summary": {**COUNTS, "PASS": 2}},
        ):
            with self.subTest(fields=fields), self.assertRaises(self.client.SummaryError):
                self.client.project_fallback({**FALLBACK, **fields})

    def test_https_transport_classes(self):
        cases = (
            (ssl.SSLCertVerificationError(PRIVATE), "primary-tls", False),
            (ssl.SSLError(PRIVATE), "primary-tls", False),
            (socket.gaierror(PRIVATE), "primary-transport", True),
            (TimeoutError(PRIVATE), "primary-transport", True),
        )
        for exc, reason, retry in cases:
            with self.subTest(reason=reason), patch.object(self.client.ssl, "create_default_context"):
                with patch.object(self.client.http.client, "HTTPSConnection", side_effect=exc):
                    with self.assertRaises(self.client.SummaryError) as caught:
                        self.client.fetch_primary("public-ca.pem")
            self.assertEqual(caught.exception.code, reason)
            self.assertEqual(caught.exception.fallback, retry)

    def test_https_never_follows_redirects_or_masks_auth(self):
        cases = ((302, "primary-http-302", False), (401, "primary-http-401", False),
                 (403, "primary-http-403", False), (503, "primary-http-503", True))
        for code, reason, retry in cases:
            https = MagicMock()
            https.getresponse.return_value.status = code
            with self.subTest(code=code), patch.object(self.client.ssl, "create_default_context"):
                with patch.object(self.client.http.client, "HTTPSConnection", return_value=https) as dial:
                    with self.assertRaises(self.client.SummaryError) as caught:
                        self.client.fetch_primary("public-ca.pem")
            self.assertEqual(caught.exception.code, reason)
            self.assertEqual(caught.exception.fallback, retry)
            self.assertEqual(dial.call_args.args[:2], ("ops.remote.svc.unit.internal", 9443))
            https.request.assert_called_once()
            https.getresponse.return_value.read.assert_not_called()

    def test_fallback_only_for_allowlisted_primary_failures(self):
        for reason, retry in (("primary-http-503", True), ("primary-transport", True),
                              ("primary-tls", False), ("primary-stale", False)):
            with self.subTest(reason=reason):
                with patch.object(self.client, "read_primary",
                                  side_effect=self.client.SummaryError(reason, fallback=retry)):
                    with patch.object(self.client, "read_fallback", return_value=FALLBACK) as fallback:
                        if retry:
                            result = self.client.collect("public-ca.pem")
                            self.assertEqual(result["access_path"], "m6-ssh")
                            self.assertEqual(result["primary_failure"], reason)
                            fallback.assert_called_once()
                        else:
                            with self.assertRaises(self.client.SummaryError):
                                self.client.collect("public-ca.pem")
                            fallback.assert_not_called()

    def test_bounded_reader_rejects_timeout_and_overlong_output(self):
        with self.assertRaises(self.client.CaptureError) as timeout:
            self.client.capture([sys.executable, "-c", "import time; time.sleep(4)"], .2, 256)
        self.assertEqual(timeout.exception.code, "timeout")
        with self.assertRaises(self.client.CaptureError) as too_large:
            self.client.capture([sys.executable, "-c", "print('x' * 256)"], 2, 256)
        self.assertEqual(too_large.exception.code, "oversize")

    def test_ssh_uses_fixed_strict_command_and_redacts_non_json_output(self):
        with patch.object(self.client, "capture", return_value=(0, json.dumps(FALLBACK).encode())) as capture:
            self.assertEqual(self.client.read_fallback(), FALLBACK)
        command = capture.call_args.args[0]
        for option in ("BatchMode=yes", "StrictHostKeyChecking=yes", "UpdateHostKeys=no",
                       "ControlPath=none", "ConnectTimeout=4"):
            self.assertIn(option, command)
        self.assertEqual(command[-2:], ("home-mac-01",
            "cd ~/Project/fleet-ops && /opt/homebrew/bin/uv run --offline --script tools/maintenance_check.py --json"))
        with patch.object(self.client, "capture", return_value=(0, PRIVATE.encode())):
            with self.assertRaises(self.client.SummaryError) as caught:
                self.client.read_fallback()
        self.assertEqual(caught.exception.code, "m6-malformed")

    def test_cli_requires_ca_and_never_echoes_arbitrary_arguments(self):
        for args in ([], ["--url", PRIVATE]):
            out = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(self.client.main(args), 2)
            self.assertNotIn(PRIVATE, out.getvalue() + err.getvalue())

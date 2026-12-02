import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "235h-field"))
try:
    import publish_listeners as p
finally:
    sys.path.pop(0)


SAMPLE = {
    "status": "REVIEW", "observed_at": "2026-11-27T11:05:06+00:00",
    "nodes": {
        "infra-ops-01": {"status": "PASS", "unregistered_candidates": []},
        "infra-net-01": {"status": "UNDETERMINED", "unregistered_candidates": []},
    },
}
PROJECTION = json.dumps({
    "generated_from": "inventory/hosts.toml",
    "endpoints": [
        {"host": host, "id": f"{host}-coredns", "status": "active", "port": 53,
         "bind": address, "transport": "tcp+udp"}
        for host, address in (("infra-ops-01", "100.111.221.105"), ("infra-net-01", "100.127.82.84"))
    ],
})


class Fixture:
    def __init__(self):
        self.source = "control-01\n"
        self.projection = PROJECTION
        self.scanned = []
        self.calls = []
        self.report = SAMPLE
        self.transport = subprocess.CompletedProcess([], 0, b"LISTENER_PUBLISHED\n", b"RAW_PRIVATE_OUTPUT")

    def read(self, path, *, limit, timeout):
        if path == p.SOURCE_FILE:
            self.assert_bounded(limit, timeout)
            return p.preflight.STATUS_OK, self.source
        if path == p.listener_reconcile.PORTS:
            self.assert_bounded(limit, timeout)
            return p.preflight.STATUS_OK, self.projection
        raise AssertionError(path)

    @staticmethod
    def assert_bounded(limit, timeout):
        assert 0 < limit <= 2**20 + 1 and 0 < timeout <= 3

    def scan(self, rows):
        self.scanned.append(rows)
        return self.report

    def run(self, argv, *, input, timeout):
        self.calls.append((argv, input, timeout))
        if isinstance(self.transport, BaseException):
            raise self.transport
        return self.transport

    def execute(self):
        printed = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(errors):
            code = p.main(read=self.read, scan=self.scan, run=self.run)
        self.output = printed.getvalue() + errors.getvalue()
        return code


class PublishListenersTests(unittest.TestCase):
    def test_review_is_published_as_measurement(self):
        fixture = Fixture()
        self.assertEqual(fixture.execute(), 0)
        self.assertEqual(len(fixture.scanned), 1)
        self.assertEqual(len(fixture.calls), 1)
        argv, raw, timeout = fixture.calls[0]
        self.assertLessEqual(timeout, 16)
        self.assertLessEqual(len(raw), 32768)
        payload = json.loads(raw)
        self.assertEqual(payload["schema"], 1)
        self.assertEqual(payload["source"], "control-01")
        self.assertEqual(payload["status"], "REVIEW")
        self.assertEqual(payload["nodes"], SAMPLE["nodes"])
        self.assertEqual(payload["projection"]["source"], "inventory/hosts.toml")
        self.assertRegex(payload["projection"]["sha256"], r"^[a-f0-9]{64}$")
        self.assertIn("HostName=100.111.221.105", argv)
        self.assertIn("HostKeyAlias=100.111.221.105", argv)
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn("ControlPath=none", argv)
        self.assertNotIn("RAW_PRIVATE_OUTPUT", fixture.output)
        self.assertNotIn("unregistered_candidates", fixture.output)
        remote = argv[-1]
        self.assertIn("head -c 32769", remote)
        self.assertIn("flock -w 3", remote)
        self.assertLess(remote.index('--validate "$temp"'), remote.index('mv -fT'))

    def test_receiver_requires_current_os_name_and_ops_account_before_writing(self):
        fixture = Fixture()
        self.assertEqual(fixture.execute(), 0)
        argv, _, _ = fixture.calls[0]
        guard = '[ "$(/usr/bin/hostname -s)" = unit-ops-01 ]'
        user_guard = '[ "$(/usr/bin/id -un)" = ops ]'
        remote = argv[-1].splitlines()
        self.assertEqual([line for line in remote if "/usr/bin/hostname" in line], [guard])
        self.assertLess(remote.index(guard), remote.index('exec 9>>"$lock"'))
        self.assertLess(remote.index(user_guard), remote.index('exec 9>>"$lock"'))

    def test_wrong_source_and_invalid_projection_do_not_collect_or_publish(self):
        for source, projection, expected in [
            ("control-02\n", PROJECTION, "SOURCE_NOT_CONTROL_01"),
            ("control-01\n", "not json", "PROJECTION_INVALID"),
            ("control-01\n", " " * (2**20 + 1), "PROJECTION_INVALID"),
        ]:
            with self.subTest(expected=expected):
                fixture = Fixture()
                fixture.source = source
                fixture.projection = projection
                self.assertNotEqual(fixture.execute(), 0)
                self.assertIn(expected, fixture.output)
                self.assertEqual((fixture.scanned, fixture.calls), ([], []))

    def test_oversize_never_enters_ssh_stdin(self):
        fixture = Fixture()
        fixture.report = {**SAMPLE, "nodes": {"a": {"evidence": "z" * 32768}}}
        self.assertNotEqual(fixture.execute(), 0)
        self.assertIn("OBSERVATION_TOO_LARGE", fixture.output)
        self.assertEqual(fixture.calls, [])

    def test_transport_loss_and_missing_marker_fail_without_reporting_raw_errors(self):
        for transport in (
            subprocess.TimeoutExpired([], 16),
            OSError("RAW_PRIVATE_OUTPUT"),
            subprocess.CompletedProcess([], 1, b"", b"RAW_PRIVATE_OUTPUT"),
            subprocess.CompletedProcess([], 0, b"UNEXPECTED_OUTPUT", b""),
        ):
            with self.subTest(transport=type(transport)):
                fixture = Fixture()
                fixture.transport = transport
                self.assertNotEqual(fixture.execute(), 0)
                self.assertEqual(len(fixture.calls), 1)
                self.assertIn("PUBLICATION_", fixture.output)
                self.assertNotIn("RAW_PRIVATE_OUTPUT", fixture.output)
                self.assertNotIn("UNEXPECTED_OUTPUT", fixture.output)

    def test_bounded_publication_receives_bytes_and_never_uses_exec_environment(self):
        fixture = Fixture()
        fixture.report = {**SAMPLE, "status": "PASS"}
        self.assertEqual(fixture.execute(), 0)
        argv, raw, _ = fixture.calls[0]
        self.assertIsInstance(raw, bytes)
        self.assertNotIn(raw.decode(), argv)
        self.assertEqual(argv[-2], "unit-ops-01")
        self.assertNotIn("-n", argv)
        self.assertIn("--validate", argv[-1])
        self.assertIn("listener-reconcile.json", argv[-1])


if __name__ == "__main__":
    unittest.main()

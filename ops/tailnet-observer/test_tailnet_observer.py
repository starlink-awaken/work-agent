import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs

import tailnet_observer as observer


class Response(io.BytesIO):
    def __init__(self, value, headers=None):
        super().__init__(json.dumps(value).encode())
        self.headers = headers or {}


class ApiFixture:
    def __init__(self):
        self.responses = {
            "oauth/token": {"token_type": "Bearer", "access_token": "fictional-token"},
            "tailnet/-/acl": {"grants": [{"src": ["fixture-account"], "dst": ["fixture-host"]}]},
            "tailnet/-/dns/split-dns": {"private-fixture.example": ["100.64.0.5"]},
            "tailnet/-/dns/preferences": {"magicDNS": True},
            "tailnet/-/dns/nameservers": {"dns": ["100.64.0.6"]},
            "tailnet/-/dns/searchpaths": {"searchPaths": ["private-search.example"]},
            "tailnet/-/devices?fields=all": {
                "devices": [
                    {
                        "id": "fixture-node",
                        "name": "private-device.example",
                        "addresses": ["100.64.0.7"],
                        "authorized": True,
                        "connectedToControl": True,
                        "lastSeen": "yesterday",
                    }
                ]
            },
            "tailnet/-/services": {"vipServices": [{"name": "svc:private-fixture", "ports": ["tcp:443"]}]},
        }
        self.requests = []

    def open(self, request, *, timeout):
        self.requests.append(request)
        path = request.full_url.removeprefix("https://api.tailscale.com/api/v2/")
        value = self.responses[path]
        if isinstance(value, Exception):
            raise value
        return Response(value, {"ETag": '"api-version"'} if path.endswith("/acl") else {})


class ObserverTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.creds = self.root / "credentials"
        self.creds.mkdir()
        (self.creds / "tailnet-oauth.json").write_text(
            json.dumps({"client_id": "fictional-id", "client_secret": "fictional-secret"})
        )
        self.state = self.root / "state"
        self.state.mkdir()
        self.api = ApiFixture()

    def run_once(self):
        return observer.run(self.creds, self.state, opener=self.api)

    def read(self, name):
        return json.loads((self.state / name).read_text())

    def test_fixed_scoped_requests_and_private_summary(self):
        self.assertEqual(self.run_once()["status"], "ok")
        requests = self.api.requests
        expected = [
            "oauth/token", "tailnet/-/acl", "tailnet/-/dns/split-dns",
            "tailnet/-/dns/preferences", "tailnet/-/dns/nameservers", "tailnet/-/dns/searchpaths",
            "tailnet/-/devices?fields=all", "tailnet/-/services",
        ]
        self.assertEqual([r.full_url for r in requests], ["https://api.tailscale.com/api/v2/" + x for x in expected])
        self.assertEqual([r.get_method() for r in requests], ["POST"] + ["GET"] * 7)
        scope = parse_qs(requests[0].data.decode())["scope"][0].split()
        self.assertEqual(set(scope), {
            "policy_file:read", "dns:read", "devices:core:read",
            "devices:posture_attributes:read", "services:read",
        })
        self.assertEqual([r.get_header("Authorization") for r in requests[1:]], ["Bearer fictional-token"] * 7)
        record = self.read("last-good.json")
        self.assertEqual(record["counts"]["devices"], 1)
        self.assertEqual(record["counts"]["services"], 1)
        self.assertEqual(set(record["changes"].values()), {"baseline"})
        self.assertLess(record["last_success_at"], record["fresh_until"])
        for path in self.state.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            content = path.read_text()
            for value in ("fictional-", "private-", "fixture-account", "api-version"):
                self.assertNotIn(value, content)

    def test_transport_and_shape_failures_keep_last_good(self):
        self.run_once()
        previous = (self.state / "last-good.json").read_bytes()
        for invalid in (
            {"services": []},
            HTTPError("https://api.tailscale.com/", 403, "fictional-secret", {}, io.BytesIO(b"fictional-token")),
        ):
            with self.subTest(kind=type(invalid).__name__):
                self.api.responses["tailnet/-/services"] = invalid
                result = self.run_once()
                self.assertEqual(result["status"], "error")
                self.assertEqual(result["error"]["stage"], "services")
                self.assertEqual((self.state / "last-good.json").read_bytes(), previous)
                self.assertEqual(self.read("latest.json")["last_success_at"], json.loads(previous)["last_success_at"])
                self.assertNotIn("fictional-", (self.state / "latest.json").read_text())

    def test_dynamic_device_status_does_not_change_digest(self):
        self.run_once()
        row = self.api.responses["tailnet/-/devices?fields=all"]["devices"][0]
        row.update(connectedToControl=False, lastSeen="today", clientVersion="new-version", nodeKey="new-key")
        current = self.run_once()
        self.assertEqual(current["counts"]["devices_connected"], 0)
        self.assertEqual(current["changes"]["devices"], "unchanged")
        row["authorized"] = False
        self.assertEqual(self.run_once()["changes"]["devices"], "changed")
        row["tags"] = ["tag:fixture"]
        self.assertEqual(self.run_once()["changes"]["devices"], "changed")

    def test_all_dns_settings_share_one_fingerprint(self):
        self.run_once()
        for path, changed in (
            ("preferences", {"magicDNS": False}),
            ("nameservers", {"dns": ["100.64.0.8"]}),
            ("searchpaths", {"searchPaths": ["private-alternate.example"]}),
        ):
            with self.subTest(path=path):
                self.api.responses["tailnet/-/dns/" + path] = changed
                current = self.run_once()
                self.assertEqual(current["changes"]["split_dns"], "changed")
                self.assertEqual(current["counts"]["split_dns_routes"], 1)
                self.assertEqual(self.run_once()["changes"]["split_dns"], "unchanged")

    def test_app_policy_is_observed_privately_and_separately_from_services(self):
        initial = self.run_once()
        self.assertEqual(initial["app_connectors"]["definitions"], 0)
        self.assertEqual(initial["app_connectors"]["change"], "baseline")
        policy = self.api.responses["tailnet/-/acl"]
        key = "tailscale.com/app-connectors"
        entry = {"name": "fixture-app", "domains": ["private-app.example"],
                 "connectors": ["tag:fixture-connector"], "routes": ["192.0.2.1/32"]}
        rule = {"target": ["tag:private-target"], "app": {key: [entry]}}
        policy["nodeAttrs"] = [rule, {"target": ["*"], "attr": ["randomize-client-port"]}]
        policy["grants"][0]["app"] = {key: [{}]}
        observed = self.run_once()
        apps = observed["app_connectors"]
        self.assertEqual([apps[k] for k in ("definitions", "distinct_domain_patterns",
                         "distinct_static_routes", "distinct_connector_selectors")], [1, 1, 1, 1])
        self.assertEqual(apps["change"], "changed")
        self.assertEqual(observed["changes"]["services"], "unchanged")
        for value in ("private-app.example", "fixture-connector", "private-target", "192.0.2.1"):
            self.assertNotIn(value, (self.state / "latest.json").read_text())
        policy["grants"].clear()
        self.assertEqual(self.run_once()["app_connectors"]["change"], "unchanged")
        rule["target"] = ["tag:alternate-target"]
        self.assertEqual(self.run_once()["app_connectors"]["change"], "changed")

    def test_invalid_app_policy_does_not_replace_last_good(self):
        self.run_once()
        previous = (self.state / "last-good.json").read_bytes()
        self.api.responses["tailnet/-/acl"]["nodeAttrs"] = [
            {"target": ["*"], "app": {"tailscale.com/app-connectors": [{"domains": "a.example"}]}}]
        result = self.run_once()
        self.assertEqual(result["error"], {"stage": "app_connectors", "code": "invalid_shape"})
        self.assertEqual(previous, (self.state / "last-good.json").read_bytes())

    def test_malformed_dns_settings_preserve_last_good(self):
        self.run_once()
        previous = (self.state / "last-good.json").read_bytes()
        for stage, path, malformed in (
            ("dns_preferences", "preferences", {"magicDNS": "true"}),
            ("dns_nameservers", "nameservers", {"dns": [123]}),
            ("dns_searchpaths", "searchpaths", {"searchPaths": "private-search.example"}),
        ):
            with self.subTest(path=path):
                key = "tailnet/-/dns/" + path
                original = self.api.responses[key]
                self.api.responses[key] = malformed
                self.assertEqual(self.run_once()["error"], {"stage": stage, "code": "invalid_shape"})
                self.assertEqual((self.state / "last-good.json").read_bytes(), previous)
                self.api.responses[key] = original

    def test_oauth_scope_failure_does_not_try_bearer_requests(self):
        self.api.responses["oauth/token"] = {"token_type": "Bearer", "access_token": "x", "scope": "all"}
        result = self.run_once()
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error"]["stage"], "oauth")
        self.assertEqual(len(self.api.requests), 1)
        self.assertIsNone(result["last_success_at"])

    def test_redirect_handler_rejects_redirection(self):
        self.assertIsNone(observer.NoRedirect().redirect_request(None, None, 302, "Moved", {}, "https://other.example/"))

    def test_state_defaults_require_service_environment(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(observer.main(), 1)


if __name__ == "__main__":
    unittest.main()

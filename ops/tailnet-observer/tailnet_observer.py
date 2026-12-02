"""Collect a private, credential-free status summary from the Tailnet API."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

API = "https://api.tailscale.com/api/v2/"
SCOPES = {
    "policy_file:read", "dns:read", "devices:core:read",
    "devices:posture_attributes:read", "services:read",
}
FRESH_FOR = timedelta(minutes=30)
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_CREDENTIAL_BYTES = 16 * 1024
DEVICE_ATTRIBUTES = (
    "id", "name", "hostname", "authorized", "isExternal",
    "blocksIncomingConnections", "keyExpiryDisabled", "user", "os",
)
POLICY_LISTS = ("acls", "grants", "ssh", "tests", "sshTests", "nodeAttrs")
POLICY_MAPS = (
    "groups", "hosts", "ipsets", "tagOwners", "autoApprovers", "derpMap", "postures",
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ReadFailure(Exception):
    def __init__(self, stage, code, status=None):
        super().__init__(stage, code)
        self.details = {"stage": stage, "code": code}
        if status is not None:
            self.details["http_status"] = status


def decode_object(handle, size, stage):
    body = handle.read(size + 1)
    if len(body) > size:
        raise ReadFailure(stage, "body_too_large")
    try:
        obj = json.loads(body)
    except (ValueError, RecursionError):
        raise ReadFailure(stage, "invalid_json") from None
    if not isinstance(obj, dict):
        raise ReadFailure(stage, "invalid_shape")
    return obj


def request_json(opener, stage, path, *, form=None, token=None):
    headers = {"Accept": "application/json"}
    data = None
    if form is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urlencode(form).encode("ascii")
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    request = Request(API + path, data=data, headers=headers)
    try:
        with opener.open(request, timeout=14) as response:
            obj = decode_object(response, MAX_RESPONSE_BYTES, stage)
            return obj, response.headers.get("ETag")
    except HTTPError as error:
        error.close()
        raise ReadFailure(stage, "http_error", error.code) from None
    except OSError:
        raise ReadFailure(stage, "transport_error") from None


def access_token(credentials, opener):
    try:
        with (credentials / "tailnet-oauth.json").open("rb") as handle:
            cred = decode_object(handle, MAX_CREDENTIAL_BYTES, "credentials")
    except OSError:
        raise ReadFailure("credentials", "unavailable") from None
    if not all(isinstance(cred.get(k), str) and cred[k].strip() for k in ("client_id", "client_secret")):
        raise ReadFailure("credentials", "invalid_shape")
    result, _ = request_json(opener, "oauth", "oauth/token", form={
        "grant_type": "client_credentials",
        "client_id": cred["client_id"],
        "client_secret": cred["client_secret"],
        "scope": " ".join(sorted(SCOPES)),
    })
    token = result.get("access_token")
    token_type = result.get("token_type")
    if not isinstance(token_type, str) or token_type.lower() != "bearer":
        raise ReadFailure("oauth", "invalid_token_response")
    if not isinstance(token, str) or re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token) is None:
        raise ReadFailure("oauth", "invalid_token_response")
    scope = result.get("scope")
    if scope is not None and (not isinstance(scope, str) or set(scope.split()) != SCOPES):
        raise ReadFailure("oauth", "unexpected_scope")
    return token


def rows_by_key(obj, list_key, item_key, stage):
    rows = obj.get(list_key)
    if not isinstance(rows, list):
        raise ReadFailure(stage, "invalid_shape")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get(item_key), str) or not row[item_key]:
            raise ReadFailure(stage, "invalid_shape")
        if row[item_key] in indexed:
            raise ReadFailure(stage, "duplicate_identity")
        indexed[row[item_key]] = row
    return indexed


def string_list(value, stage):
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ReadFailure(stage, "invalid_shape")
    return value


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def app_connector_summary(policy):
    """Summarize declared routes. Device and application health need separate observations."""
    capability = "tailscale.com/app-connectors"
    definitions = []
    domains, routes, selectors = set(), set(), set()
    for rule in policy.get("nodeAttrs", []):
        if not isinstance(rule, dict) or not isinstance(rule.get("app", {}), dict):
            raise ReadFailure("app_connectors", "invalid_shape")
        if capability not in rule.get("app", {}):
            continue
        entries = rule["app"][capability]
        targets = string_list(rule.get("target"), "app_connectors")
        if not isinstance(entries, list):
            raise ReadFailure("app_connectors", "invalid_shape")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ReadFailure("app_connectors", "invalid_shape")
            domains.update(string_list(entry.get("domains", []), "app_connectors"))
            routes.update(string_list(entry.get("routes", []), "app_connectors"))
            selectors.update(string_list(entry.get("connectors", []), "app_connectors"))
            definitions.append({"target": targets, "app": entry})
    return {
        "definitions": len(definitions),
        "distinct_domain_patterns": len(domains),
        "distinct_static_routes": len(routes),
        "distinct_connector_selectors": len(selectors),
        "policy_sha256": digest(definitions),
    }


def fetch_snapshot(credentials, opener):
    token = access_token(credentials, opener)
    policy, etag = request_json(opener, "policy", "tailnet/-/acl", token=token)
    if (
        (policy and not set(POLICY_LISTS + POLICY_MAPS).intersection(policy))
        or any(not isinstance(policy.get(key, []), list) for key in POLICY_LISTS)
        or any(not isinstance(policy.get(key, {}), dict) for key in POLICY_MAPS)
    ):
        raise ReadFailure("policy", "invalid_shape")

    split_dns, _ = request_json(opener, "split_dns", "tailnet/-/dns/split-dns", token=token)
    for resolvers in split_dns.values():
        string_list(resolvers, "split_dns")
    preferences, _ = request_json(opener, "dns_preferences", "tailnet/-/dns/preferences", token=token)
    magic_dns = preferences.get("magicDNS")
    if not isinstance(magic_dns, bool):
        raise ReadFailure("dns_preferences", "invalid_shape")
    nameservers, _ = request_json(opener, "dns_nameservers", "tailnet/-/dns/nameservers", token=token)
    searchpaths, _ = request_json(opener, "dns_searchpaths", "tailnet/-/dns/searchpaths", token=token)
    dns = {
        "split_dns": split_dns,
        "magic_dns": magic_dns,
        "nameservers": string_list(nameservers.get("dns"), "dns_nameservers"),
        "search_paths": string_list(searchpaths.get("searchPaths"), "dns_searchpaths"),
    }

    obj, _ = request_json(opener, "devices", "tailnet/-/devices?fields=all", token=token)
    devices = rows_by_key(obj, "devices", "id", "devices")
    stable_devices = {}
    for key, row in devices.items():
        if not isinstance(row.get("authorized"), bool):
            raise ReadFailure("devices", "invalid_shape")
        stable_devices[key] = {
            **{attribute: row[attribute] for attribute in DEVICE_ATTRIBUTES if attribute in row},
            "addresses": sorted(string_list(row.get("addresses"), "devices")),
            "tags": sorted(string_list(row.get("tags", []), "devices")),
        }

    obj, _ = request_json(opener, "services", "tailnet/-/services", token=token)
    services = rows_by_key(obj, "vipServices", "name", "services")
    for row in services.values():
        for field in ("addrs", "ports", "tags"):
            if field in row:
                row[field] = sorted(string_list(row[field], "services"))

    return {
        "digests": {
            "policy": digest(policy), "split_dns": digest(dns),
            "devices": digest(stable_devices), "services": digest(services),
        },
        "policy_etag_digest": hashlib.sha256(etag.encode()).hexdigest() if etag else None,
        "app_connectors": app_connector_summary(policy),
        "counts": {
            "grants": len(policy.get("grants", [])),
            "acls": len(policy.get("acls", [])),
            "split_dns_routes": len(split_dns),
            "devices": len(devices),
            "devices_authorized": sum(row["authorized"] for row in devices.values()),
            "devices_connected": sum(row.get("connectedToControl") is True for row in devices.values()),
            "services": len(services),
        },
    }


def write_state(path, record):
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(record, handle, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def read_last_good(path):
    try:
        with path.open("rb") as handle:
            record = decode_object(handle, MAX_CREDENTIAL_BYTES, "state")
    except FileNotFoundError:
        return {}
    if (
        record.get("schema_version") != 1
        or record.get("status") != "ok"
        or not isinstance(record.get("digests"), dict)
        or not isinstance(record.get("last_success_at"), str)
        or not isinstance(record.get("fresh_until"), str)
    ):
        raise ReadFailure("state", "invalid_last_good")
    return record


def run(credentials, state, *, opener=None):
    if opener is None:
        opener = build_opener(ProxyHandler({}), NoRedirect())
    last_good = state / "last-good.json"
    latest = state / "latest.json"
    previous = {}
    try:
        previous = read_last_good(last_good)
        current = fetch_snapshot(credentials, opener)
    except ReadFailure as error:
        record = {
            "schema_version": 1, "status": "error",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "last_success_at": previous.get("last_success_at"),
            "fresh_until": previous.get("fresh_until"),
            "error": error.details,
        }
    else:
        now = datetime.now(timezone.utc)
        old_digests = previous.get("digests", {})
        changes = {
            key: ("baseline" if key not in old_digests else "unchanged" if old_digests[key] == value else "changed")
            for key, value in current["digests"].items()
        }
        old_apps = previous.get("app_connectors", {})
        old_apps_hash = old_apps.get("policy_sha256") if isinstance(old_apps, dict) else None
        apps = current["app_connectors"]
        apps["change"] = ("baseline" if old_apps_hash is None else
                          "unchanged" if old_apps_hash == apps["policy_sha256"] else "changed")
        record = {
            "schema_version": 1, "status": "ok", "checked_at": now.isoformat(),
            "last_success_at": now.isoformat(), "fresh_until": (now + FRESH_FOR).isoformat(),
            "changes": changes, **current,
        }
        write_state(last_good, record)
    write_state(latest, record)
    return record


def main():
    credentials = os.environ.get("CREDENTIALS_DIRECTORY", "")
    state = os.environ.get("STATE_DIRECTORY", "")
    if not os.path.isabs(credentials) or not os.path.isabs(state):
        print("TAILNET_OBSERVATION error service_environment", file=sys.stderr)
        return 1
    try:
        result = run(Path(credentials), Path(state))
    except OSError:
        print("TAILNET_OBSERVATION error state_io", file=sys.stderr)
        return 1
    if result["status"] != "ok":
        error = result["error"]
        print(f"TAILNET_OBSERVATION error {error['stage']} {error['code']}", file=sys.stderr)
        return 1
    print("TAILNET_OBSERVATION ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())

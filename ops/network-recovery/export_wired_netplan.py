#!/usr/bin/env python3
"""Project a private Netplan file into a credential-free wired backup."""

from __future__ import annotations

import argparse
import grp
import ipaddress
import os
import re
import secrets
import stat
import sys
from collections.abc import Callable
from pathlib import Path

import yaml

MAX_SOURCE_BYTES = 32 * 1024
DEVICE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,14}")
MAC = re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}")
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
PREFIX = re.compile(r"[0-9]{1,3}")


class WiredYamlLoader(yaml.SafeLoader):
    """Do not let YAML aliases or duplicate keys alter the intended mapping."""

    def __init__(self, stream: str):
        super().__init__(stream)
        self.depth = 0
        self.node_count = 0

    def compose_node(self, parent, index):
        event = self.peek_event()
        self.node_count += 1
        if (
            self.depth >= 24 or self.node_count > 1024
            or isinstance(event, yaml.AliasEvent)
            or getattr(event, "anchor", None) is not None
            or getattr(event, "tag", None) is not None
        ):
            raise ValueError
        self.depth += 1
        try:
            return super().compose_node(parent, index)
        finally:
            self.depth -= 1

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise ValueError
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if type(key) is not str or key in result:
                raise ValueError
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def mapped(value: object, fields: dict[str, Callable], required=()) -> dict:
    if type(value) is not dict or value.keys() - fields.keys() or set(required) - value.keys():
        raise ValueError
    return {key: fields[key](item) for key, item in value.items()}


def listed(value: object, normalize: Callable) -> list:
    if type(value) is not list:
        raise ValueError
    return [normalize(item) for item in value]


def text(value: object) -> str:
    if type(value) is not str or not value.isascii():
        raise ValueError
    return value


def device(value: object) -> str:
    value = text(value)
    if not DEVICE.fullmatch(value):
        raise ValueError
    return value


def match_name(value: object) -> str:
    return "*" if value == "*" else device(value)


def mac(value: object) -> str:
    value = text(value)
    if not MAC.fullmatch(value):
        raise ValueError
    return value.lower()


def boolean(value: object) -> bool:
    if type(value) is not bool:
        raise ValueError
    return value


def unsigned(value: object) -> int:
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
        raise ValueError
    return value


def unscoped(value: object) -> str:
    value = text(value)
    if "%" in value:
        raise ValueError
    return value


def cidr(value: object) -> str:
    value = unscoped(value)
    address, separator, prefix = value.partition("/")
    if not address or not separator or not PREFIX.fullmatch(prefix):
        raise ValueError
    return value


def ip(value: object) -> str:
    return str(ipaddress.ip_address(unscoped(value)))


def address(value: object) -> str:
    return str(ipaddress.ip_interface(cidr(value)))


def destination(value: object) -> str:
    return "default" if value == "default" else str(ipaddress.ip_network(cidr(value)))


def route(value: object) -> dict:
    normalized = mapped(
        value, {"to": destination, "via": ip, "metric": unsigned, "table": unsigned, "on-link": boolean},
        required=("to", "via"),
    )
    if normalized["to"] != "default" and (
        ipaddress.ip_network(normalized["to"]).version != ipaddress.ip_address(normalized["via"]).version
    ):
        raise ValueError
    return normalized


def search_domain(value: object) -> str:
    value = text(value).lower()
    if value == "~.":
        return value
    domain = value.removeprefix("~").removesuffix(".")
    if not domain or len(domain) > 253 or not all(
        DNS_LABEL.fullmatch(label) for label in domain.split(".")
    ):
        raise ValueError
    return value


def match(value: object) -> dict:
    return mapped(value, {"macaddress": mac, "name": match_name}, required=("macaddress",))


def nameservers(value: object) -> dict:
    return mapped(value, {"addresses": lambda x: listed(x, ip), "search": lambda x: listed(x, search_domain)})


def ethernets(value: object) -> dict:
    if type(value) is not dict or not value:
        raise ValueError
    fields = {
        "match": match,
        "set-name": device,
        "dhcp4": boolean,
        "dhcp6": boolean,
        "accept-ra": boolean,
        "optional": boolean,
        "addresses": lambda x: listed(x, address),
        "routes": lambda x: listed(x, route),
        "nameservers": nameservers,
    }
    result = {}
    for key, item in value.items():
        normalized = mapped(item, fields)
        if "set-name" in normalized and "match" not in normalized:
            raise ValueError
        result[device(key)] = normalized
    return result


def version(value: object) -> int:
    if type(value) is not int or value != 2:
        raise ValueError
    return value


def renderer(value: object) -> str:
    if value != "networkd":
        raise ValueError
    return "networkd"


def network(value: object) -> dict:
    return mapped(
        value, {"version": version, "ethernets": ethernets, "renderer": renderer},
        required=("version", "ethernets"),
    )


def project(contents: bytes) -> bytes:
    document = yaml.load(contents.decode("utf-8"), Loader=WiredYamlLoader)
    normalized = mapped(document, {"network": network}, required=("network",))
    return yaml.safe_dump(normalized, sort_keys=True).encode("utf-8")


def read_source(source: Path) -> tuple[bytes, os.stat_result]:
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(before.st_mode) or stat.S_IMODE(before.st_mode) != 0o600
            or before.st_uid != os.geteuid() or not 0 < before.st_size <= MAX_SOURCE_BYTES
        ):
            raise ValueError
        contents = stream.read(MAX_SOURCE_BYTES + 1)
        after = os.fstat(stream.fileno())
        if (
            len(contents) != before.st_size or after.st_size != before.st_size
            or after.st_mtime_ns != before.st_mtime_ns or after.st_ctime_ns != before.st_ctime_ns
        ):
            raise ValueError
    return contents, before


def replace_output(output: Path, contents: bytes, source_stat: os.stat_result, gid: int | None):
    directory = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        parent = os.fstat(directory)
        if parent.st_uid != os.geteuid() or parent.st_mode & 0o022:
            raise ValueError
        try:
            current = os.stat(output.name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            current = None
        if current and (
            not stat.S_ISREG(current.st_mode) or current.st_uid != os.geteuid()
            or (current.st_dev, current.st_ino) == (source_stat.st_dev, source_stat.st_ino)
        ):
            raise ValueError
        stage = ".wired-netplan-" + secrets.token_hex(12)
        fd = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(contents)
                stream.flush()
                if gid is not None:
                    os.fchown(stream.fileno(), -1, gid)
                os.fchmod(stream.fileno(), 0o640)
                os.fsync(stream.fileno())
            os.replace(stage, output.name, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(stage, dir_fd=directory)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--group")
    args = parser.parse_args(argv)
    try:
        gid = grp.getgrnam(args.group).gr_gid if args.group is not None else None
        raw, source_stat = read_source(args.source)
        replace_output(args.output, project(raw), source_stat, gid)
    except (KeyError, OSError, ValueError, yaml.YAMLError):
        print("Wired Netplan export refused.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

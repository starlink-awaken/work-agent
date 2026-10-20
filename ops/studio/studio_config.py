"""Read-only Studio declaration and explicit loopback address validation."""
from __future__ import annotations
import json
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / 'config/studio.json'

def valid_port(value: int) -> int:
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError('Backend port must be an integer in 1..65535')
    return value

def declared_port(path: Path | None = None) -> int:
    data = json.loads(Path(path or DEFAULT_CONFIG).read_text())
    if data.get('backend_bind') != '127.0.0.1':
        raise ValueError('Studio declaration must bind to 127.0.0.1')
    return valid_port(data.get('backend_port'))

def resolve_port(explicit: int | None = None, existing: int | None = None,
                 config_path: Path | None = None) -> int:
    if explicit is not None:
        return valid_port(explicit)
    if existing is not None:
        return valid_port(existing)
    return declared_port(config_path)

def base_url(port: int) -> str:
    return f'http://127.0.0.1:{valid_port(port)}'

def loopback_url(value: str, path: str = '') -> str:
    parts = urlsplit(value)
    if (parts.scheme != 'http' or parts.hostname != '127.0.0.1'
            or parts.username is not None or parts.password is not None
            or parts.query or parts.fragment or parts.path != path or parts.port is None):
        raise ValueError('Expected an explicit loopback HTTP URL without auth/query/fragment')
    valid_port(parts.port)
    if value != base_url(parts.port) + path:
        raise ValueError('Loopback URL must use its canonical form')
    return value

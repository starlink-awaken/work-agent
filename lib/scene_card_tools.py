from __future__ import annotations

from pathlib import Path
from typing import Any

from lib.scene_card_document import SceneCardDocument, load_scene_card_document, parse_scene_card_document


def load_scene_card_body(path: Path | str) -> dict[str, Any]:
    parsed = load_scene_card_document(path)
    return parsed.body


def load_scene_card_from_text(text: str, source: str | None = None) -> dict[str, Any]:
    parsed = parse_scene_card_document(text, source=source)
    return parsed.body

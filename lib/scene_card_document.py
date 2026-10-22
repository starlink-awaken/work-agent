from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import tempfile

import yaml


SCENE_CARD_PREFIX = "scene-card/"
CONFLICTING_FIELDS = frozenset(
    {
        "scene_id",
        "id",
        "lifecycle",
        "lifecycle_tier",
        "status",
        "sensitivity_class",
        "data_class",
        "data_classification",
        "approval_state",
        "activation",
    }
)


class SceneCardDocumentError(ValueError):
    pass


@dataclass(frozen=True)
class SceneCardDocument:
    body: dict[str, Any]
    frontmatter: dict[str, Any] | None
    documents: tuple[dict[str, Any], ...]
    canonical_index: int
    source_sha256: str
    structure: str
    merged: dict[str, Any] = field(repr=False)


class SafeLoader(yaml.SafeLoader):
    pass


def _deny_duplicate_keys(loader: yaml.Loader, node: yaml.MappingNode, deep: bool = False) -> dict[str, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise SceneCardDocumentError(f"DUPLICATE_KEY_FORBIDDEN: duplicate key {key!r} at line {key_node.start_mark.line + 1}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


SafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _deny_duplicate_keys)


def _compose_documents(text: str) -> list[dict[str, Any]]:
    nodes = list(_document_nodes(text))
    documents: list[dict[str, Any]] = []
    for loader, index, node in nodes:
        if _node_is_null(node):
            continue
        if not isinstance(node, yaml.MappingNode):
            raise SceneCardDocumentError(f"NON_MAPPING_DOCUMENT: document {index} is not a mapping")
        documents.append(loader.construct_object(node, deep=True))
    return documents


def _document_nodes(text: str):
    loader = SafeLoader(text)
    try:
        index = 0
        while loader.check_node():
            node = loader.get_node()
            yield loader, index, node
            index += 1
    finally:
        loader.dispose()


def _document_is_scene_card(document: dict[str, Any]) -> bool:
    schema = document.get("schema")
    return isinstance(schema, str) and schema.startswith(SCENE_CARD_PREFIX)


def _node_is_null(node: yaml.Node) -> bool:
    return (
        isinstance(node, yaml.ScalarNode)
        and node.tag == "tag:yaml.org,2002:null"
        and node.value in (None, "")
    )


def _parse_scene_card_document(text: str, source: str | None = None) -> SceneCardDocument:
    if not text.strip():
        raise SceneCardDocumentError("EMPTY_DOCUMENT: input document is empty")

    documents = _compose_documents(text)

    if not documents:
        raise SceneCardDocumentError("EMPTY_DOCUMENT: input document contains no mapping")

    if len(documents) > 2:
        raise SceneCardDocumentError(f"MULTI_DOCUMENT_FORBIDDEN: expected 1 or 2 documents, got {len(documents)}")

    if len(documents) == 1:
        body = documents[0]
        frontmatter = None
        canonical_index = 0
        structure = "single_document"
    else:
        scene_card_indexes = [index for index, document in enumerate(documents) if _document_is_scene_card(document)]
        if len(scene_card_indexes) != 1:
            raise SceneCardDocumentError(
                "AMBIGUOUS_SCENE_CARD_DOCUMENT: exactly one document must declare a scene-card schema"
            )
        canonical_index = scene_card_indexes[0]
        frontmatter = documents[1 - canonical_index]
        body = documents[canonical_index]
        structure = "frontmatter_and_body"

    for conflicting_field in sorted(CONFLICTING_FIELDS):
        if frontmatter is not None and conflicting_field in frontmatter and conflicting_field in body:
            if frontmatter[conflicting_field] != body[conflicting_field]:
                raise SceneCardDocumentError(
                    f"FRONTMATTER_BODY_CONFLICT: field {conflicting_field!r} has conflicting values "
                    f"({frontmatter[conflicting_field]!r} != {body[conflicting_field]!r})"
                )

    merged: dict[str, Any] = {}
    if frontmatter is not None:
        merged.update(frontmatter)
    merged.update(body)

    source_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return SceneCardDocument(
        body=body,
        frontmatter=frontmatter,
        documents=documents,
        canonical_index=canonical_index,
        source_sha256=source_sha256,
        structure=structure,
        merged=merged,
    )


def parse_scene_card_document(text: str, source: str | None = None) -> SceneCardDocument:
    try:
        return _parse_scene_card_document(text, source=source)
    except SceneCardDocumentError as exc:
        if source is None:
            raise
        raise SceneCardDocumentError(f"{exc} [source={source}]") from exc
    except yaml.YAMLError as exc:
        message = f"INVALID_YAML: {str(exc).replace(chr(10), ' ')}"
        if source is not None:
            message = f"{message} [source={source}]"
        raise SceneCardDocumentError(message) from exc


def _render_document(document: dict[str, Any]) -> str:
    rendered = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)
    return rendered.rstrip("\n") + "\n"


def update_scene_card_document(
    parsed: SceneCardDocument,
    lifecycle: str,
    write_path: str | Path,
) -> SceneCardDocument:
    if parsed.structure != "frontmatter_and_body":
        raise SceneCardDocumentError("MIRROR_UPDATE_ONLY_FOR_FRONTMATTER_DOCUMENTS: document has no frontmatter mirror")
    if "lifecycle" not in parsed.frontmatter or parsed.frontmatter["lifecycle"] != parsed.body["lifecycle"]:
        raise SceneCardDocumentError("LIFECYCLE_MIRROR_NOT_DECLARED: frontmatter must declare lifecycle equal to body")

    updated_frontmatter = {**parsed.frontmatter, "lifecycle": lifecycle}
    updated_body = {**parsed.body, "lifecycle": lifecycle}

    documents = [updated_frontmatter, updated_body] if parsed.canonical_index == 0 else [updated_body, updated_frontmatter]

    serialized = "".join(f"---\n{_render_document(document)}" for document in documents)

    reparsed = parse_scene_card_document(serialized)
    if reparsed.frontmatter is None or reparsed.frontmatter.get("lifecycle") != lifecycle:
        raise SceneCardDocumentError("MIRROR_UPDATE_REPARSER_VALIDATION_FAILED: updated lifecycle not visible after reparsing")

    destination = Path(write_path)
    if not destination.exists():
        raise SceneCardDocumentError("WRITE_PATH_NOT_FOUND: write path must exist before update")

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False) as handle:
        handle.write(serialized)
        temporary_path = Path(handle.name)

    temporary_path.replace(destination)
    return reparsed


def load_scene_card_document(path: str | Path) -> SceneCardDocument:
    source_path = Path(path)
    return parse_scene_card_document(source_path.read_text(encoding="utf-8"), source=str(source_path))

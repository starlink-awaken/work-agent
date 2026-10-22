from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.scene_card_document import (
    SceneCardDocumentError,
    load_scene_card_document,
    parse_scene_card_document,
    update_scene_card_document,
)
from lib.scene_card_tools import load_scene_card_body, load_scene_card_from_text


def _make_document(lifecycle: str = "shadow", include_frontmatter_mirror: bool = True) -> str:
    frontmatter = (
        "schema: metadata/v1\n"
        "scene_id: payment-review\n"
        "lifecycle: shadow\n"
        "metadata:\n"
        "  owner: governance-team\n"
        "  tags: [review, payments]\n"
    )
    body = (
        "schema: scene-card/payment-review/v1\n"
        "scene_id: payment-review\n"
        f"lifecycle: {lifecycle}\n"
        "identity:\n"
        "  systems: [payments-api]\n"
        "  environments: [production]\n"
        "  roles: [reviewer]\n"
        "  data_domains: [payments]\n"
        "  on_call: governance-team\n"
        "  sensitivity_class: S_work_internal\n"
        "  activation: enabled\n"
        "operations:\n"
        "  execute:\n"
        "    tool: payments-review\n"
    )
    return f"---\n{frontmatter}---\n{body}" if include_frontmatter_mirror else body


def test_parses_frontmatter_and_body_with_nested_yaml() -> None:
    parsed = parse_scene_card_document(_make_document())

    assert parsed.structure == "frontmatter_and_body"
    assert parsed.canonical_index == 1
    assert parsed.frontmatter is not None
    assert parsed.merged["metadata"]["tags"] == ["review", "payments"]
    assert parsed.body["identity"]["environments"] == ["production"]
    assert parsed.source_sha256 == __import__("hashlib").sha256(_make_document().encode()).hexdigest()


def test_preserves_yaml_scalars_and_types() -> None:
    document = parse_scene_card_document(
        "schema: scene-card/types/v1\n"
        "count: 3\n"
        "ratio: 0.25\n"
        "enabled: true\n"
        "absent: null\n"
        "label: 'quoted value'\n"
        "reference: https://example.invalid/api\n"
        "notes: |\n"
        "  first\n"
        "  second\n"
    )

    assert document.body["count"] == 3
    assert document.body["ratio"] == 0.25
    assert document.body["enabled"] is True
    assert document.body["absent"] is None
    assert document.body["label"] == "quoted value"
    assert document.body["reference"] == "https://example.invalid/api"
    assert document.body["notes"] == "first\nsecond\n"


def test_accepts_json_mapping_and_unindented_yaml_sequence() -> None:
    parsed = parse_scene_card_document('{"schema": "scene-card/json/v1", "scene_id": "json-card"}')
    assert parsed.body["scene_id"] == "json-card"

    unindented = parse_scene_card_document(
        "schema: scene-card/sequence/v1\n"
        "scene_id: sequence-card\n"
        "stages:\n"
        "- shadow\n"
        "- assisted\n"
    )
    assert unindented.body["stages"] == ["shadow", "assisted"]


def test_empty_and_non_mapping_documents_are_rejected() -> None:
    with pytest.raises(SceneCardDocumentError, match="EMPTY_DOCUMENT"):
        parse_scene_card_document("")
    with pytest.raises(SceneCardDocumentError, match="NON_MAPPING_DOCUMENT"):
        parse_scene_card_document("- one\n- two")


def test_duplicate_keys_are_rejected_at_root_and_nested_levels() -> None:
    with pytest.raises(SceneCardDocumentError, match="DUPLICATE_KEY_FORBIDDEN"):
        parse_scene_card_document("scene_id: first\nscene_id: second")
    with pytest.raises(SceneCardDocumentError, match="DUPLICATE_KEY_FORBIDDEN"):
        parse_scene_card_document("identity:\n  system: primary\n  system: secondary")


def test_three_documents_are_rejected() -> None:
    with pytest.raises(SceneCardDocumentError, match="MULTI_DOCUMENT_FORBIDDEN"):
        parse_scene_card_document("schema: metadata/v1\n---\nschema: scene-card/a/v1\n---\nschema: scene-card/b/v1")


def test_dual_scene_card_schema_is_rejected() -> None:
    document = "schema: scene-card/a/v1\nscene_id: one\n---\nschema: scene-card/b/v1\nscene_id: two"
    with pytest.raises(SceneCardDocumentError, match="AMBIGUOUS_SCENE_CARD_DOCUMENT"):
        parse_scene_card_document(document)


def test_conflicting_state_fields_are_rejected_but_equal_mirrors_are_accepted() -> None:
    conflicting = (
        "---\n"
        "schema: metadata/v1\n"
        "scene_id: payment-review\n"
        "lifecycle: shadow\n"
        "---\n"
        "schema: scene-card/payment-review/v1\n"
        "scene_id: payment-review\n"
        "lifecycle: routine\n"
    )
    with pytest.raises(SceneCardDocumentError, match="FRONTMATTER_BODY_CONFLICT"):
        parse_scene_card_document(conflicting)

    equal_mirrors = parse_scene_card_document(_make_document())
    assert equal_mirrors.frontmatter is not None
    assert equal_mirrors.frontmatter["lifecycle"] == equal_mirrors.body["lifecycle"]


def test_all_conflicting_fields_are_enforced() -> None:
    from lib.scene_card_document import CONFLICTING_FIELDS

    assert CONFLICTING_FIELDS == {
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


def test_yaml_error_is_wrapped_with_context() -> None:
    with pytest.raises(SceneCardDocumentError, match="INVALID_YAML"):
        parse_scene_card_document("scene_id: [unclosed")


def test_block_scalar_separator_is_not_treated_as_document_boundary() -> None:
    parsed = parse_scene_card_document(
        "schema: scene-card/notes/v1\n"
        "scene_id: separator-in-notes\n"
        "notes: |\n"
        "  before\n"
        "  ---\n"
        "  after\n"
    )

    assert parsed.structure == "single_document"
    assert parsed.body["notes"] == "before\n---\nafter\n"


def test_parse_error_includes_source_context() -> None:
    with pytest.raises(SceneCardDocumentError, match=r"INVALID_YAML.*source=/tmp/broken\.yaml"):
        parse_scene_card_document("scene_id: [unclosed", source="/tmp/broken.yaml")


def test_load_reads_document_without_writing(tmp_path: Path) -> None:
    source = tmp_path / "card.yaml"
    source.write_text(_make_document(), encoding="utf-8")
    before = source.stat().st_mtime_ns

    parsed = load_scene_card_document(source)

    assert parsed.body["scene_id"] == "payment-review"
    assert source.stat().st_mtime_ns == before


def test_shadow_to_assisted_write_round_trip(tmp_path: Path) -> None:
    source = tmp_path / "card.yaml"
    source.write_text(_make_document(), encoding="utf-8")
    parsed = parse_scene_card_document(_make_document())

    updated = update_scene_card_document(parsed, "assisted", source)

    assert updated.frontmatter["lifecycle"] == "assisted"
    assert updated.body["lifecycle"] == "assisted"
    reloaded = load_scene_card_document(source)
    assert reloaded.frontmatter["lifecycle"] == reloaded.body["lifecycle"] == "assisted"
    assert reloaded.frontmatter["metadata"]["owner"] == "governance-team"
    assert reloaded.body["operations"]["execute"]["tool"] == "payments-review"


def test_write_rejects_missing_frontmatter_mirror(tmp_path: Path) -> None:
    source = tmp_path / "card.yaml"
    source.write_text(_make_document(include_frontmatter_mirror=False), encoding="utf-8")
    parsed = parse_scene_card_document(_make_document(include_frontmatter_mirror=False))

    with pytest.raises(SceneCardDocumentError, match="MIRROR_UPDATE_ONLY_FOR_FRONTMATTER_DOCUMENTS"):
        update_scene_card_document(parsed, "assisted", source)


def test_shared_tools_return_canonical_body_and_propagate_source_errors(tmp_path: Path) -> None:
    source = tmp_path / "card.yaml"
    source.write_text(_make_document(), encoding="utf-8")
    from_text = load_scene_card_from_text(_make_document(), source=str(source))
    from_path = load_scene_card_body(source)

    assert from_text == from_path
    assert from_text["scene_id"] == "payment-review"

    broken = tmp_path / "broken.yaml"
    broken.write_text("scene_id: [unclosed", encoding="utf-8")
    with pytest.raises(SceneCardDocumentError, match="INVALID_YAML"):
        load_scene_card_body(broken)


def test_empty_all_documents_are_rejected(tmp_path: Path) -> None:
    source = tmp_path / "empty.yaml"
    source.write_text("---\n---\n", encoding="utf-8")
    with pytest.raises(SceneCardDocumentError, match="EMPTY_DOCUMENT"):
        load_scene_card_body(source)


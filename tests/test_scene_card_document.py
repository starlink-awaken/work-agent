"""场景卡解析器的合同测试（**unittest 风格**）。

⚠⚠⚠ **§5.52：这份文件原来依赖 `pytest`** ⇒ 两个毛病：

  ① **缺 pytest 的机器上整份挂掉** —— `import pytest` 抛 `ModuleNotFoundError`
     ⇒ `unittest discover` 把它变成一个 `_FailedTest` **error** ⇒
     **仓里文档化的命令**（`python3 -B -m unittest discover -s tests -p "test_*.py"`）
     **在任何没装 pytest 的机器上都跑不完**（MBP 就是）。
  ② ⚠⚠ **更隐蔽的**：**装了 pytest 的机器上，`unittest discover` 收集不到**
     pytest 风格的**模块级 `test_*` 函数** ⇒ 这 14 条断言**从来没跑过**，
     而套件照样显示 `OK` ⇒ **静默的零覆盖**（比红更危险）。

⇒ ⇒ 改成 **`unittest.TestCase`**：
  * `unittest discover` **能收集**（两台机器都真跑）
  * `pytest` **也能收集**（pytest 原生支持 `unittest.TestCase`）⇒ CI 不用改
  * **不需要 pytest** ⇒ 少一个环境依赖
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ⚠⚠⚠ **PyYAML 是这个解析器的硬依赖**（`lib/scene_card_document.py` 里
# `import yaml` 是模块级的）⇒ 缺 PyYAML 的机器上**整层不可用**。
# ⇒ **照 `scripts/memory_secret_scan.py` 的既有模式**（它也写明了
# 「换台机器（CI、/usr/bin/python3、别人的账号）import yaml 就失败」）：
# **缺依赖 ⇒ 显式 skip 并写明理由**，而不是让整份文件变成一个 `_FailedTest` error，
# **也不是**静默地「0 条断言也算通过」。
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover - 取决于机器装没装
    HAVE_YAML = False

if HAVE_YAML:
    from lib.scene_card_document import (
        SceneCardDocumentError,
        load_scene_card_document,
        parse_scene_card_document,
        update_scene_card_document,
    )
    from lib.scene_card_tools import load_scene_card_body, load_scene_card_from_text

NO_YAML_REASON = '缺 PyYAML ⇒ 场景卡解析器整层不可用（**不可用 ≠ 通过**）'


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


@unittest.skipUnless(HAVE_YAML, NO_YAML_REASON)
class SceneCardDocumentContract(unittest.TestCase):
    """场景卡解析器的合同 —— **每条断言都要真的被 `unittest discover` 收集到**。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix='scene-card-')
        self.tmp_path = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    # ── 解析 ──────────────────────────────────────────────────────────

    def test_parses_frontmatter_and_body_with_nested_yaml(self) -> None:
        parsed = parse_scene_card_document(_make_document())

        self.assertEqual(parsed.structure, "frontmatter_and_body")
        self.assertEqual(parsed.canonical_index, 1)
        self.assertIsNotNone(parsed.frontmatter)
        self.assertEqual(parsed.merged["metadata"]["tags"], ["review", "payments"])
        self.assertEqual(parsed.body["identity"]["environments"], ["production"])
        import hashlib
        self.assertEqual(
            parsed.source_sha256,
            hashlib.sha256(_make_document().encode()).hexdigest(),
        )

    def test_preserves_yaml_scalars_and_types(self) -> None:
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

        self.assertEqual(document.body["count"], 3)
        self.assertEqual(document.body["ratio"], 0.25)
        self.assertIs(document.body["enabled"], True)
        self.assertIsNone(document.body["absent"])
        self.assertEqual(document.body["label"], "quoted value")
        self.assertEqual(document.body["reference"], "https://example.invalid/api")
        self.assertEqual(document.body["notes"], "first\nsecond\n")

    def test_accepts_json_mapping_and_unindented_yaml_sequence(self) -> None:
        parsed = parse_scene_card_document(
            '{"schema": "scene-card/json/v1", "scene_id": "json-card"}')
        self.assertEqual(parsed.body["scene_id"], "json-card")

        unindented = parse_scene_card_document(
            "schema: scene-card/sequence/v1\n"
            "scene_id: sequence-card\n"
            "stages:\n"
            "- shadow\n"
            "- assisted\n"
        )
        self.assertEqual(unindented.body["stages"], ["shadow", "assisted"])

    # ── 拒绝 ──────────────────────────────────────────────────────────

    def test_empty_and_non_mapping_documents_are_rejected(self) -> None:
        with self.assertRaisesRegex(SceneCardDocumentError, "EMPTY_DOCUMENT"):
            parse_scene_card_document("")
        with self.assertRaisesRegex(SceneCardDocumentError, "NON_MAPPING_DOCUMENT"):
            parse_scene_card_document("- one\n- two")

    def test_duplicate_keys_are_rejected_at_root_and_nested_levels(self) -> None:
        with self.assertRaisesRegex(SceneCardDocumentError,
                                    "DUPLICATE_KEY_FORBIDDEN"):
            parse_scene_card_document("scene_id: first\nscene_id: second")
        with self.assertRaisesRegex(SceneCardDocumentError,
                                    "DUPLICATE_KEY_FORBIDDEN"):
            parse_scene_card_document(
                "identity:\n  system: primary\n  system: secondary")

    def test_three_documents_are_rejected(self) -> None:
        with self.assertRaisesRegex(SceneCardDocumentError, "MULTI_DOCUMENT_FORBIDDEN"):
            parse_scene_card_document(
                "schema: metadata/v1\n---\nschema: scene-card/a/v1\n---\n"
                "schema: scene-card/b/v1")

    def test_dual_scene_card_schema_is_rejected(self) -> None:
        document = ("schema: scene-card/a/v1\nscene_id: one\n---\n"
                    "schema: scene-card/b/v1\nscene_id: two")
        with self.assertRaisesRegex(SceneCardDocumentError,
                                    "AMBIGUOUS_SCENE_CARD_DOCUMENT"):
            parse_scene_card_document(document)

    def test_conflicting_state_fields_are_rejected_but_equal_mirrors_are_accepted(self) -> None:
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
        with self.assertRaisesRegex(SceneCardDocumentError,
                                    "FRONTMATTER_BODY_CONFLICT"):
            parse_scene_card_document(conflicting)

        equal_mirrors = parse_scene_card_document(_make_document())
        self.assertIsNotNone(equal_mirrors.frontmatter)
        self.assertEqual(equal_mirrors.frontmatter["lifecycle"],
                         equal_mirrors.body["lifecycle"])

    def test_all_conflicting_fields_are_enforced(self) -> None:
        from lib.scene_card_document import CONFLICTING_FIELDS

        self.assertEqual(CONFLICTING_FIELDS, {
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
        })

    def test_yaml_error_is_wrapped_with_context(self) -> None:
        with self.assertRaisesRegex(SceneCardDocumentError, "INVALID_YAML"):
            parse_scene_card_document("scene_id: [unclosed")

    def test_block_scalar_separator_is_not_treated_as_document_boundary(self) -> None:
        parsed = parse_scene_card_document(
            "schema: scene-card/notes/v1\n"
            "scene_id: separator-in-notes\n"
            "notes: |\n"
            "  before\n"
            "  ---\n"
            "  after\n"
        )

        self.assertEqual(parsed.structure, "single_document")
        self.assertEqual(parsed.body["notes"], "before\n---\nafter\n")

    def test_parse_error_includes_source_context(self) -> None:
        with self.assertRaisesRegex(SceneCardDocumentError,
                                    r"INVALID_YAML.*source=/tmp/broken\.yaml"):
            parse_scene_card_document("scene_id: [unclosed",
                                      source="/tmp/broken.yaml")

    # ── 读写 ──────────────────────────────────────────────────────────

    def test_load_reads_document_without_writing(self) -> None:
        source = self.tmp_path / "card.yaml"
        source.write_text(_make_document(), encoding="utf-8")
        before = source.stat().st_mtime_ns

        parsed = load_scene_card_document(source)

        self.assertEqual(parsed.body["scene_id"], "payment-review")
        self.assertEqual(source.stat().st_mtime_ns, before)

    def test_shadow_to_assisted_write_round_trip(self) -> None:
        source = self.tmp_path / "card.yaml"
        source.write_text(_make_document(), encoding="utf-8")
        parsed = parse_scene_card_document(_make_document())

        updated = update_scene_card_document(parsed, "assisted", source)

        self.assertEqual(updated.frontmatter["lifecycle"], "assisted")
        self.assertEqual(updated.body["lifecycle"], "assisted")
        reloaded = load_scene_card_document(source)
        self.assertEqual(reloaded.frontmatter["lifecycle"], "assisted")
        self.assertEqual(reloaded.body["lifecycle"], "assisted")
        self.assertEqual(reloaded.frontmatter["metadata"]["owner"], "governance-team")
        self.assertEqual(reloaded.body["operations"]["execute"]["tool"],
                         "payments-review")

    def test_write_rejects_missing_frontmatter_mirror(self) -> None:
        source = self.tmp_path / "card.yaml"
        source.write_text(_make_document(include_frontmatter_mirror=False),
                          encoding="utf-8")
        parsed = parse_scene_card_document(
            _make_document(include_frontmatter_mirror=False))

        with self.assertRaisesRegex(
                SceneCardDocumentError,
                "MIRROR_UPDATE_ONLY_FOR_FRONTMATTER_DOCUMENTS"):
            update_scene_card_document(parsed, "assisted", source)

    def test_shared_tools_return_canonical_body_and_propagate_source_errors(self) -> None:
        source = self.tmp_path / "card.yaml"
        source.write_text(_make_document(), encoding="utf-8")
        from_text = load_scene_card_from_text(_make_document(), source=str(source))
        from_path = load_scene_card_body(source)

        self.assertEqual(from_text, from_path)
        self.assertEqual(from_text["scene_id"], "payment-review")

        broken = self.tmp_path / "broken.yaml"
        broken.write_text("scene_id: [unclosed", encoding="utf-8")
        with self.assertRaisesRegex(SceneCardDocumentError, "INVALID_YAML"):
            load_scene_card_body(broken)

    def test_empty_all_documents_are_rejected(self) -> None:
        source = self.tmp_path / "empty.yaml"
        source.write_text("---\n---\n", encoding="utf-8")
        with self.assertRaisesRegex(SceneCardDocumentError, "EMPTY_DOCUMENT"):
            load_scene_card_body(source)


if __name__ == '__main__':
    unittest.main()

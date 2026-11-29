"""Tests for label-aware download paths and metadata extraction."""

import unittest
from pathlib import Path

import bc_core as core


class LabelTemplateTests(unittest.TestCase):
    @staticmethod
    def make_item(label: str = "") -> core.CollectionItem:
        return core.CollectionItem(
            key="a123",
            item_id=123,
            kind="album",
            artist="Example Artist",
            title="Example Album",
            album_title="Example Album",
            purchased_raw="",
            item_url="",
            redownload_url="",
            label=label,
            tralbum_type="a",
        )

    def test_extracts_simple_label(self):
        self.assertEqual(
            core.extract_release_label({"label": "Example Records"}),
            "Example Records",
        )

    def test_extracts_nested_label_object(self):
        data = {"tralbum": {"record_label": {"name": "Example Records"}}}
        self.assertEqual(core.extract_release_label(data), "Example Records")

    def test_missing_label_returns_empty_string(self):
        self.assertEqual(core.extract_release_label({"artist": "Example"}), "")

    def test_label_placeholder_builds_nested_path(self):
        path = core.build_base_path(
            Path("downloads"),
            "{label}/{artist}/{album}",
            self.make_item("Example Records"),
            "flac",
        )
        self.assertEqual(
            path,
            Path("downloads/Example Records/Example Artist/Example Album"),
        )

    def test_missing_label_uses_fallback_folder(self):
        path = core.build_base_path(
            Path("downloads"),
            "{label}/{artist}/{album}",
            self.make_item(),
            "flac",
        )
        self.assertEqual(
            path,
            Path("downloads") / core.tr("Без лейбла")
            / "Example Artist" / "Example Album",
        )

    def test_template_field_detection(self):
        self.assertTrue(core.template_uses_field("{label!s}/{artist}", "label"))
        self.assertFalse(core.template_uses_field("{artist}/{album}", "label"))
        core.validate_template("{label}/{artist}/{album}")


if __name__ == "__main__":
    unittest.main()

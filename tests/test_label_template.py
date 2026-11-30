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

    def test_page_owner_and_release_artist_are_distinct(self):
        source = """<script data-band='{"name":"Example Records"}'
            data-tralbum='{"artist":"Example Artist"}'></script>"""
        self.assertEqual(core.extract_release_page_names(source),
                         ("Example Records", "Example Artist"))

    def test_visible_page_header_and_artist_credit(self):
        source = """<div id="band-name-location"><span class="title">
            Label &amp; Co.</span></div>
            <div id="name-section"><h3>by <a>Another Artist</a></h3></div>"""
        self.assertEqual(core.extract_release_page_names(source),
                         ("Label & Co.", "Another Artist"))

    def test_ignores_unrelated_label_metadata(self):
        source = """<div id="pagedata" data-blob='{"label":"Buy now"}'></div>"""
        self.assertEqual(core.extract_release_page_names(source), ("", ""))

    def test_artist_credit_changes_only_page_layout(self):
        item = self.make_item("Example Records")
        item.artist = "Example Records"
        item.page_artist = "Example Artist"
        self.assertEqual(
            core.build_base_path(Path("downloads"), "{label}/{artist}/{album}", item, "flac"),
            Path("downloads/Example Records/Example Artist/Example Album"),
        )
        self.assertEqual(
            core.build_base_path(Path("downloads"), "{artist}/{album}", item, "flac"),
            Path("downloads/Example Records/Example Album"),
        )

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

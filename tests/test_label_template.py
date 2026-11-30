"""Tests for label-aware download paths and metadata extraction."""

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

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

    def test_http_200_release_with_challenge_script_is_accepted(self):
        source = """<script src="/_fs-ch/script.js"></script>
            <script data-band='{"name":"Example Records"}'
            data-tralbum='{"artist":"Example Artist"}'></script>"""
        self.assertEqual(core.release_response_names(200, source),
                         ("Example Records", "Example Artist"))

    def test_http_200_challenge_without_metadata_is_rejected(self):
        with self.assertRaises(core.ChallengeError):
            core.release_response_names(200, "<title>Client Challenge</title>")

    def test_http_error_is_rejected(self):
        with self.assertRaises(core.BandcampError):
            core.release_response_names(403, "<html></html>")

    def test_storefront_fallback_is_not_the_artist(self):
        self.assertEqual(core.storefront_fallback(
            "https://examplerecords.bandcamp.com/album/test"),
            "examplerecords")
        self.assertEqual(core.storefront_fallback(
            "https://examplerecords.bandcamp.com/track/test"),
            "examplerecords")
        self.assertEqual(core.storefront_fallback(
            "https://records.example.com/album/test"), "records.example.com")
        self.assertEqual(core.storefront_fallback("https://bandcamp.com/album/test"), "")

    def test_storefront_cache_does_not_reuse_artist(self):
        with patch.object(core, "make_http_session", return_value=Mock()):
            client = core.HttpClient()
        response = Mock(status_code=200, text=(
            """<script data-band='{"name":"Example Records"}'
            data-tralbum='{"artist":"First Artist"}'></script>"""))
        with patch.object(client, "request", return_value=response) as request:
            self.assertEqual(client.get_release_page_names(
                "https://examplerecords.bandcamp.com/album/first"),
                ("Example Records", "First Artist"))
            self.assertEqual(client.get_release_page_names(
                "https://examplerecords.bandcamp.com/album/second"),
                ("Example Records", ""))
            request.assert_called_once()
            self.assertFalse(request.call_args.kwargs["allow_redirects"])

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

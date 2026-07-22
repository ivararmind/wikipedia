from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from iswiki_versions.api import MediaWikiClient, archive_page, safe_filename


class FakeClient(MediaWikiClient):
    def __init__(self) -> None:
        super().__init__(api_url="https://example.test/api.php")

    def random_page(self):
        return self.page_by_title("Forsíða")

    def page_by_title(self, title):
        from iswiki_versions.api import Page

        return Page(pageid=123, title=title)

    def revisions(self, title, limit):
        from iswiki_versions.api import Revision

        return [
            Revision(
                revid=10 + index,
                parentid=9 + index,
                timestamp=f"2020-01-0{index + 1}T00:00:00Z",
                user="Example",
                comment="",
                size=12,
                sha1="abc",
                content=f"revision {index} for {title}",
            )
            for index in range(limit)
        ]


class ApiTests(unittest.TestCase):
    def test_safe_filename_keeps_portable_name(self) -> None:
        self.assertEqual(safe_filename("Ísland / saga"), "Island_saga")

    def test_archive_page_writes_metadata_and_revision_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            page_dir = archive_page(
                FakeClient(),
                Path(temp_dir),
                title="Forsíða",
                limit=2,
            )

            metadata = json.loads((page_dir / "metadata.json").read_text(encoding="utf-8"))

            self.assertEqual(metadata["page"]["title"], "Forsíða")
            self.assertEqual(metadata["revision_count"], 2)
            self.assertEqual(metadata["selection"]["mode"], "limit")
            self.assertTrue((page_dir / metadata["revisions"][0]["file"]).exists())

    def test_archive_page_can_save_newest_and_specific_version_number(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            page_dir = archive_page(
                FakeClient(),
                Path(temp_dir),
                title="Forsíða",
                version_number=4,
            )

            metadata = json.loads((page_dir / "metadata.json").read_text(encoding="utf-8"))

            self.assertEqual(metadata["revision_count"], 2)
            self.assertEqual(metadata["selection"]["mode"], "version_number")
            self.assertEqual(metadata["selection"]["requested_version_number"], 4)
            self.assertEqual(
                [revision["version_number"] for revision in metadata["revisions"]],
                [1, 4],
            )
            self.assertEqual(
                [revision["revid"] for revision in metadata["revisions"]],
                [10, 13],
            )


if __name__ == "__main__":
    unittest.main()

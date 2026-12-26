"""Checks the safe run inventory and additive compression pilot with temporary output data."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import RunArchive


class RunArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="run-archive-test-", dir=ROOT / "output")
        self.base = Path(self.temporary.name)
        self.run = self.base / "run"
        self.run.mkdir()
        self.source = self.run / "repeat.bin"
        self.data = (b"stable test bytes " * 10000)
        self.source.write_bytes(self.data)

    def tearDown(self):
        self.temporary.cleanup()

    def relative(self, path):
        return path.relative_to(ROOT).as_posix()

    def test_manifest_hashes_files_and_skips_preview_content(self):
        preview = self.run / "active-preview"
        preview.mkdir()
        (preview / "page.html").write_text("leave alone", encoding="utf-8")
        destination = self.base / "inventory.json"
        result = RunArchive.manifest(self.relative(self.run), self.relative(destination))
        self.assertEqual(["repeat.bin"], [row["path"] for row in result["files"]])
        self.assertEqual(len(self.data), result["files"][0]["bytes"])
        self.assertTrue(destination.is_file())
        with self.assertRaises(FileExistsError):
            RunArchive.manifest(self.relative(self.run), self.relative(destination))

    def test_compression_is_verified_additive_and_refuses_overwrite(self):
        destination = self.base / "repeat.bin.gz"
        original_hash = self.source.read_bytes()
        result = RunArchive.compress_copy(self.relative(self.source), self.relative(destination))
        self.assertTrue(result["verified"])
        self.assertLess(result["compressed_bytes"], result["original_bytes"])
        self.assertEqual(original_hash, self.source.read_bytes())
        with gzip.open(destination, "rb") as stream:
            self.assertEqual(self.data, stream.read())
        with self.assertRaises(FileExistsError):
            RunArchive.compress_copy(self.relative(self.source), self.relative(destination))

    def test_paths_outside_output_and_preview_are_refused(self):
        with self.assertRaises(ValueError):
            RunArchive.checked_output_path("Docs/Rules/Bulk.md")
        with self.assertRaises(ValueError):
            RunArchive.checked_output_path("output/menu-studio/index.html")
        with self.assertRaises(ValueError):
            RunArchive.checked_output_path("output")
        with self.assertRaises(ValueError):
            RunArchive.checked_output_path(self.relative(self.base / "page.html"))

    def test_html_bearing_folders_and_hardlinked_inputs_are_refused(self):
        page = self.run / "page.html"
        page.write_text("preview", encoding="utf-8")
        with self.assertRaises(ValueError):
            RunArchive.manifest(self.relative(self.run), self.relative(self.base / "inventory.json"))
        page.unlink()
        link = self.run / "hardlink.bin"
        try:
            os.link(self.source, link)
        except OSError:
            self.skipTest("Hard links are unavailable")
        with self.assertRaises(ValueError):
            RunArchive.compress_copy(self.relative(self.source), self.relative(self.base / "copy.gz"))

    def test_symlink_is_not_inventoried_or_compressed(self):
        link = self.run / "linked.bin"
        try:
            os.symlink(self.source, link)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable")
        result = RunArchive.manifest(self.relative(self.run), self.relative(self.base / "inventory.json"))
        self.assertEqual(["repeat.bin"], [row["path"] for row in result["files"]])
        with self.assertRaises(ValueError):
            RunArchive.compress_copy(self.relative(link), self.relative(self.base / "linked.gz"))

    def test_junction_directory_is_refused(self):
        target = self.run / "payload"
        target.mkdir()
        (target / "linked.bin").write_bytes(b"junction target")
        junction = self.run / "alias"
        created = subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(target)],
                                 capture_output=True, text=True, check=False)
        if created.returncode:
            self.skipTest("Junction creation is unavailable")
        with self.assertRaises(ValueError):
            RunArchive.checked_output_path(self.relative(junction / "linked.bin"))
        result = RunArchive.manifest(self.relative(self.run), self.relative(self.base / "inventory.json"))
        self.assertNotIn("alias/linked.bin", [row["path"] for row in result["files"]])


if __name__ == "__main__":
    unittest.main()

"""Manifest records and the diff after a copy."""

import os
from pathlib import Path

from keptwhen.manifest import build_manifest, diff_manifest
from tests.test_jpeg import TINY_JPEG


def test_diff_reports_a_byte_change_and_a_missing_file(tmp_path: Path) -> None:
    photo = tmp_path / "IMG_20140601_221400.jpg"
    photo.write_bytes(TINY_JPEG)
    os.utime(photo, (1_700_000_000, 1_700_000_000))
    before = build_manifest(tmp_path)
    photo.write_bytes(TINY_JPEG + b"\x00")
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    entries = diff_manifest(before, tmp_path)
    changes = {(entry.path, entry.change) for entry in entries}
    assert ("IMG_20140601_221400.jpg", "bytes_changed") in changes
    assert ("notes.txt", "added") in changes


def test_directory_skips_dotfiles_and_symlinks(tmp_path: Path) -> None:
    folder = tmp_path / "photos"
    folder.mkdir()
    (folder / ".hidden.jpg").write_bytes(TINY_JPEG)
    (folder / "IMG_20140601_221400.jpg").write_bytes(TINY_JPEG)
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(TINY_JPEG)
    link = folder / "link.jpg"
    link.symlink_to(outside)
    payload = build_manifest(folder)
    files = payload["files"]
    assert isinstance(files, list)
    names = [item["path"] for item in files if isinstance(item, dict)]
    assert names == ["IMG_20140601_221400.jpg"]

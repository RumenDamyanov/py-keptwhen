"""Command behaviour."""

from pathlib import Path

import pytest

from keptwhen.cli import main
from tests.test_jpeg import TINY_JPEG


def test_plan_is_a_dry_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    photo = tmp_path / "IMG_20140601_221400.jpg"
    photo.write_bytes(TINY_JPEG)
    before = photo.read_bytes()
    assert main(["plan", str(photo)]) == 0
    assert photo.read_bytes() == before
    captured = capsys.readouterr()
    assert "filename_only" in captured.out


def test_apply_manifest_and_diff(tmp_path: Path) -> None:
    photo = tmp_path / "IMG_20140601_221400.jpg"
    photo.write_bytes(TINY_JPEG)
    manifest = tmp_path / "before.json"
    assert main(["--offset", "+02:00", "apply", str(photo)]) == 0
    assert main(["manifest", str(tmp_path), "-o", str(manifest)]) == 0
    photo.write_bytes(TINY_JPEG + b"\x00")
    assert main(["diff", str(manifest), str(tmp_path)]) == 0


def test_missing_path_exits_with_2() -> None:
    assert main(["inspect", "missing-folder"]) == 2


def test_bad_offset_is_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--offset", "tomorrow", "plan", "."])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert "--offset" in captured.err

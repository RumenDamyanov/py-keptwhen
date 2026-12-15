"""exiftool command lines and JSON, without requiring the binary."""

from pathlib import Path

from keptwhen.exiftool import original_from_json, write_args


def test_json_original_includes_the_offset() -> None:
    payload = '[{"DateTimeOriginal": "2014:06:01 22:14:00", "OffsetTimeOriginal": "+02:00"}]'
    found = original_from_json(payload)
    assert found is not None
    assert found.display() == "2014-06-01 22:14:00 +02:00"


def test_json_falls_back_to_media_create_date() -> None:
    found = original_from_json('[{"MediaCreateDate": "2014:06:01 22:14:00"}]')
    assert found is not None
    assert found.offset_minutes is None


def test_write_args_preserve_the_file_modification_time() -> None:
    when = original_from_json(
        '[{"DateTimeOriginal": "2014:06:01 22:14:00", "OffsetTimeOriginal": "+02:00"}]'
    )
    assert when is not None
    args = write_args("exiftool", Path("clip.mov"), when, True)
    assert args[:3] == ["exiftool", "-overwrite_original", "-P"]
    assert "-DateTimeOriginal=2014:06:01 22:14:00" in args
    assert "-OffsetTimeOriginal=+02:00" in args
    assert args[-1] == "clip.mov"

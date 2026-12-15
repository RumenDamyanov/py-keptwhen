"""Which clock wins."""

from pathlib import Path

from keptwhen.model import CivilTime
from keptwhen.rank import decide


def _time(hour: int = 22, offset: int | None = 120) -> CivilTime:
    return CivilTime(2014, 6, 1, hour, 14, 0, offset)


def test_agreed_when_filename_exif_and_offset_match() -> None:
    decision = decide(
        Path("a.jpg"),
        "a.jpg",
        "jpeg",
        _time(),
        _time(offset=None),
        _time(hour=1, offset=0),
        None,
    )
    assert decision.reason == "agreed"
    assert decision.writes == ("exif_original", "exif_offset", "mtime")


def test_missing_offset_does_not_write_until_one_is_supplied() -> None:
    bare = decide(Path("a.jpg"), "a.jpg", "jpeg", _time(offset=None), None, None, None)
    assert bare.reason == "missing_offset"
    assert bare.writes == ()

    supplied = decide(
        Path("a.jpg"),
        "a.jpg",
        "jpeg",
        _time(offset=None),
        None,
        None,
        None,
        offset_override=120,
    )
    assert supplied.reason == "missing_offset"
    assert supplied.chosen is not None
    assert supplied.chosen.offset_minutes == 120
    assert supplied.writes == ("exif_original", "exif_offset", "mtime")


def test_filename_day_does_not_invent_a_time() -> None:
    decision = decide(
        Path("a.jpg"),
        "a.jpg",
        "jpeg",
        None,
        CivilTime(2014, 6, 1),
        _time(offset=0),
        None,
    )
    assert decision.reason == "filename_day"
    assert decision.writes == ()


def test_file_mtime_never_becomes_the_capture_time() -> None:
    decision = decide(Path("a.jpg"), "a.jpg", "jpeg", None, None, _time(offset=0), None)
    assert decision.reason == "file_mtime_only"
    assert decision.chosen is None
    assert decision.writes == ()


def test_filename_and_exif_on_different_days_conflict() -> None:
    decision = decide(
        Path("a.jpg"),
        "a.jpg",
        "jpeg",
        _time(),
        CivilTime(2015, 1, 2, 8, 0, 0),
        None,
        None,
    )
    assert decision.reason == "conflict"
    assert decision.writes == ()


def test_gps_disagrees_with_the_offset_original() -> None:
    # 22:14 at +02:00 is 20:14 UTC. GPS at 18:14 UTC is two hours away.
    decision = decide(
        Path("a.jpg"),
        "a.jpg",
        "jpeg",
        _time(),
        None,
        None,
        CivilTime(2014, 6, 1, 18, 14, 0, 0),
    )
    assert decision.reason == "conflict"


def test_filename_only_on_png_sets_mtime_when_offset_is_known() -> None:
    decision = decide(
        Path("a.png"),
        "a.png",
        "png",
        None,
        _time(offset=None),
        None,
        None,
        offset_override=120,
    )
    assert decision.reason == "filename_only"
    assert decision.writes == ("mtime",)


def test_heic_without_exiftool_is_left_unchanged() -> None:
    decision = decide(
        Path("a.heic"),
        "a.heic",
        "heif",
        None,
        _time(offset=None),
        None,
        None,
        exiftool_present=False,
    )
    assert decision.reason == "filename_only"
    assert decision.writes == ()
    assert "exiftool" in decision.note


def test_other_files_are_unsupported() -> None:
    decision = decide(Path("a.txt"), "a.txt", "other", None, None, None, None)
    assert decision.reason == "unsupported"

"""Filename clocks."""

from keptwhen.filename import parse_filename


def test_camera_filename() -> None:
    found = parse_filename("IMG_20140601_221400.jpg")
    assert found is not None
    assert found.display() == "2014-06-01 22:14:00"


def test_screenshot_filename() -> None:
    found = parse_filename("Screenshot_2014-06-01_22-14-00.png")
    assert found is not None
    assert found.display() == "2014-06-01 22:14:00"


def test_whatsapp_filename_has_no_time() -> None:
    found = parse_filename("IMG-20140601-WA0001.jpg")
    assert found is not None
    assert found.display() == "2014-06-01"
    assert not found.has_time


def test_invalid_calendar_day_is_ignored() -> None:
    assert parse_filename("IMG_20140231_221400.jpg") is None


def test_name_without_a_date() -> None:
    assert parse_filename("notes.txt") is None

"""A capture time taken from a file, and the decision about which one to keep."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Self

REASON_AGREED = "agreed"
REASON_EXIF_ORIGINAL = "exif_original"
REASON_FILENAME_ONLY = "filename_only"
REASON_FILENAME_DAY = "filename_day"
REASON_MISSING_OFFSET = "missing_offset"
REASON_FILE_MTIME_ONLY = "file_mtime_only"
REASON_CONFLICT = "conflict"
REASON_NO_CLOCK = "no_clock"
REASON_NEEDS_EXIFTOOL = "needs_exiftool"
REASON_UNSUPPORTED = "unsupported"
REASON_UNREADABLE = "unreadable"

WRITE_EXIF_ORIGINAL = "exif_original"
WRITE_EXIF_OFFSET = "exif_offset"
WRITE_MTIME = "mtime"

SOURCE_EXIF_ORIGINAL = "exif_original"
SOURCE_EXIF_DIGITIZED = "exif_digitized"
SOURCE_EXIF_MODIFIED = "exif_modified"
SOURCE_GPS = "gps"
SOURCE_FILENAME = "filename"
SOURCE_FILE_MTIME = "file_mtime"

NO_WRITE = frozenset(
    {
        REASON_CONFLICT,
        REASON_FILE_MTIME_ONLY,
        REASON_NO_CLOCK,
        REASON_UNSUPPORTED,
        REASON_UNREADABLE,
        REASON_FILENAME_DAY,
        REASON_NEEDS_EXIFTOOL,
    }
)


@dataclass(frozen=True)
class CivilTime:
    """A calendar time as a camera wrote it, with an optional UTC offset."""

    year: int
    month: int
    day: int
    hour: int | None = None
    minute: int | None = None
    second: int | None = None
    offset_minutes: int | None = None

    @property
    def has_time(self) -> bool:
        return self.hour is not None and self.minute is not None and self.second is not None

    def same_day(self, other: Self) -> bool:
        return (self.year, self.month, self.day) == (other.year, other.month, other.day)

    def same_clock(self, other: Self) -> bool:
        if not self.has_time or not other.has_time:
            return False
        return self.same_day(other) and (self.hour, self.minute, self.second) == (
            other.hour,
            other.minute,
            other.second,
        )

    def with_offset(self, offset_minutes: int | None) -> CivilTime:
        return CivilTime(
            self.year,
            self.month,
            self.day,
            self.hour,
            self.minute,
            self.second,
            offset_minutes,
        )

    def to_epoch(self) -> float | None:
        if not self.has_time or self.offset_minutes is None:
            return None
        assert self.hour is not None
        assert self.minute is not None
        assert self.second is not None
        local = datetime(
            self.year,
            self.month,
            self.day,
            self.hour,
            self.minute,
            self.second,
            tzinfo=timezone(timedelta(minutes=self.offset_minutes)),
        )
        return local.timestamp()

    def display(self) -> str:
        day = f"{self.year:04d}-{self.month:02d}-{self.day:02d}"
        if not self.has_time:
            return day
        clock = f"{day} {self.hour:02d}:{self.minute:02d}:{self.second:02d}"
        if self.offset_minutes is None:
            return clock
        return f"{clock} {format_offset(self.offset_minutes)}"

    def iso(self) -> str:
        day = f"{self.year:04d}-{self.month:02d}-{self.day:02d}"
        if not self.has_time:
            return day
        clock = f"{day}T{self.hour:02d}:{self.minute:02d}:{self.second:02d}"
        if self.offset_minutes is None:
            return clock
        return f"{clock}{format_offset(self.offset_minutes)}"


@dataclass(frozen=True)
class Clock:
    source: str
    when: CivilTime


@dataclass(frozen=True)
class Decision:
    path: Path
    relative: str
    reason: str
    chosen: CivilTime | None
    clocks: tuple[Clock, ...]
    writes: tuple[str, ...]
    note: str


def format_offset(minutes: int) -> str:
    sign = "+" if minutes >= 0 else "-"
    absolute = abs(minutes)
    return f"{sign}{absolute // 60:02d}:{absolute % 60:02d}"


def parse_offset(value: str) -> int | None:
    text = value.strip().upper()
    if text in {"Z", "+00:00", "+0000"}:
        return 0
    if len(text) == 6 and text[0] in "+-" and text[3] == ":":
        return _offset_parts(text[0], text[1:3], text[4:6])
    if len(text) == 5 and text[0] in "+-" and text[1:].isdigit():
        return _offset_parts(text[0], text[1:3], text[3:5])
    return None


def _offset_parts(sign: str, hours_text: str, minutes_text: str) -> int | None:
    if not hours_text.isdigit() or not minutes_text.isdigit():
        return None
    hours = int(hours_text)
    minutes = int(minutes_text)
    if hours > 14 or minutes > 59:
        return None
    total = hours * 60 + minutes
    return total if sign == "+" else -total


def from_epoch(epoch: float) -> CivilTime:
    moment = datetime.fromtimestamp(epoch, UTC)
    return CivilTime(
        moment.year,
        moment.month,
        moment.day,
        moment.hour,
        moment.minute,
        moment.second,
        0,
    )


def exif_datetime(value: str) -> CivilTime | None:
    text = value.strip()
    if len(text) < 19 or text.startswith("0000"):
        return None
    normalized = text.replace("-", ":")
    try:
        moment = datetime.strptime(normalized[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    return CivilTime(
        moment.year,
        moment.month,
        moment.day,
        moment.hour,
        moment.minute,
        moment.second,
    )


def exif_string(when: CivilTime) -> str | None:
    if not when.has_time:
        return None
    return (
        f"{when.year:04d}:{when.month:02d}:{when.day:02d} "
        f"{when.hour:02d}:{when.minute:02d}:{when.second:02d}"
    )

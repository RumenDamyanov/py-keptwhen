"""Choose the capture time that survives a copy, and say why."""

from pathlib import Path

from keptwhen.model import (
    REASON_AGREED,
    REASON_CONFLICT,
    REASON_EXIF_ORIGINAL,
    REASON_FILE_MTIME_ONLY,
    REASON_FILENAME_DAY,
    REASON_FILENAME_ONLY,
    REASON_MISSING_OFFSET,
    REASON_NEEDS_EXIFTOOL,
    REASON_NO_CLOCK,
    REASON_UNREADABLE,
    REASON_UNSUPPORTED,
    SOURCE_EXIF_ORIGINAL,
    SOURCE_FILE_MTIME,
    SOURCE_FILENAME,
    SOURCE_GPS,
    WRITE_EXIF_OFFSET,
    WRITE_EXIF_ORIGINAL,
    WRITE_MTIME,
    CivilTime,
    Clock,
    Decision,
)

GPS_CONFLICT_SECONDS = 120

CONTAINER_NEEDS_TOOL = frozenset({"heif", "video"})
JPEG = "jpeg"
SIDECAR_MTIME = frozenset({"png", "webp", "gif"})


def decide(
    path: Path,
    relative: str,
    kind: str,
    exif_original: CivilTime | None,
    filename: CivilTime | None,
    file_mtime: CivilTime | None,
    gps: CivilTime | None,
    extra_clocks: tuple[Clock, ...] = (),
    offset_override: int | None = None,
    exiftool_present: bool = False,
    unreadable: bool = False,
) -> Decision:
    clocks: list[Clock] = []
    if exif_original is not None:
        clocks.append(Clock(SOURCE_EXIF_ORIGINAL, exif_original))
    clocks.extend(extra_clocks)
    if gps is not None:
        clocks.append(Clock(SOURCE_GPS, gps))
    if filename is not None:
        clocks.append(Clock(SOURCE_FILENAME, filename))
    if file_mtime is not None:
        clocks.append(Clock(SOURCE_FILE_MTIME, file_mtime))
    found = tuple(clocks)

    if unreadable:
        return _decision(
            path,
            relative,
            REASON_UNREADABLE,
            None,
            found,
            (),
            "the file could not be read",
        )
    if kind == "other":
        return _decision(
            path,
            relative,
            REASON_UNSUPPORTED,
            None,
            found,
            (),
            "this file is not a photo or video",
        )

    if _conflicts(exif_original, filename) or _gps_conflicts(exif_original, gps):
        return _decision(
            path,
            relative,
            REASON_CONFLICT,
            None,
            found,
            (),
            "two capture clocks disagree, so nothing is written",
        )

    if exif_original is not None and exif_original.has_time:
        return _from_exif(
            path,
            relative,
            kind,
            exif_original,
            filename,
            found,
            offset_override,
            exiftool_present,
        )

    if filename is not None and filename.has_time:
        return _from_filename(
            path,
            relative,
            kind,
            filename,
            found,
            offset_override,
            exiftool_present,
        )

    if filename is not None:
        return _decision(
            path,
            relative,
            REASON_FILENAME_DAY,
            filename,
            found,
            (),
            "the file name has a day and no time, so no clock is invented",
        )

    if kind in CONTAINER_NEEDS_TOOL and not exiftool_present:
        return _decision(
            path,
            relative,
            REASON_NEEDS_EXIFTOOL,
            None,
            found,
            (),
            "container metadata needs exiftool, and it is not installed",
        )

    if file_mtime is not None:
        return _decision(
            path,
            relative,
            REASON_FILE_MTIME_ONLY,
            None,
            found,
            (),
            "the only clock is the file modification time, which a copy replaces",
        )
    return _decision(path, relative, REASON_NO_CLOCK, None, found, (), "no capture time was found")


def _from_exif(
    path: Path,
    relative: str,
    kind: str,
    exif_original: CivilTime,
    filename: CivilTime | None,
    clocks: tuple[Clock, ...],
    offset_override: int | None,
    exiftool_present: bool,
) -> Decision:
    offset = exif_original.offset_minutes
    if offset is None:
        offset = offset_override
    chosen = exif_original.with_offset(offset)
    filename_matches = (
        filename is not None and filename.has_time and exif_original.same_clock(filename)
    )
    if filename_matches and exif_original.offset_minutes is not None:
        reason = REASON_AGREED
        note = "the file name, the original time, and the offset agree"
    elif exif_original.offset_minutes is None:
        reason = REASON_MISSING_OFFSET
        note = "the original time has no OffsetTimeOriginal"
        if offset_override is not None:
            note = f"{note}; --offset supplies {chosen.display().split()[-1]}"
    else:
        reason = REASON_EXIF_ORIGINAL
        note = "DateTimeOriginal is the capture time"
    if exif_original.offset_minutes is None and offset_override is None:
        return _decision(
            path,
            relative,
            REASON_MISSING_OFFSET,
            chosen,
            clocks,
            (),
            note,
        )
    return _with_writes(path, relative, kind, reason, chosen, clocks, note, exiftool_present)


def _from_filename(
    path: Path,
    relative: str,
    kind: str,
    filename: CivilTime,
    clocks: tuple[Clock, ...],
    offset_override: int | None,
    exiftool_present: bool,
) -> Decision:
    chosen = filename.with_offset(offset_override)
    note = "the file name is the only capture time"
    if offset_override is not None:
        note = f"{note}; --offset supplies {chosen.display().split()[-1]}"
    return _with_writes(
        path,
        relative,
        kind,
        REASON_FILENAME_ONLY,
        chosen,
        clocks,
        note,
        exiftool_present,
    )


def _with_writes(
    path: Path,
    relative: str,
    kind: str,
    reason: str,
    chosen: CivilTime,
    clocks: tuple[Clock, ...],
    note: str,
    exiftool_present: bool,
) -> Decision:
    if kind in CONTAINER_NEEDS_TOOL and not exiftool_present:
        return _decision(
            path,
            relative,
            reason,
            chosen,
            clocks,
            (),
            f"{note}; exiftool is not installed, so the file is left unchanged",
        )
    writes: list[str] = []
    if kind == JPEG or kind in CONTAINER_NEEDS_TOOL:
        writes.append(WRITE_EXIF_ORIGINAL)
        if chosen.offset_minutes is not None:
            writes.extend((WRITE_EXIF_OFFSET, WRITE_MTIME))
    elif kind in SIDECAR_MTIME and chosen.offset_minutes is not None:
        writes.append(WRITE_MTIME)
        note = f"{note}; this format keeps the time as the file modification time"
    elif kind in SIDECAR_MTIME:
        note = f"{note}; an offset is required before the file modification time can be set"
    return _decision(path, relative, reason, chosen, clocks, tuple(writes), note)


def _conflicts(exif_original: CivilTime | None, filename: CivilTime | None) -> bool:
    if exif_original is None or filename is None or not exif_original.has_time:
        return False
    if filename.has_time:
        return not exif_original.same_clock(filename)
    return not exif_original.same_day(filename)


def _gps_conflicts(exif_original: CivilTime | None, gps: CivilTime | None) -> bool:
    if exif_original is None or gps is None or exif_original.offset_minutes is None:
        return False
    exif_epoch = exif_original.to_epoch()
    gps_epoch = gps.to_epoch()
    if exif_epoch is None or gps_epoch is None:
        return False
    return abs(exif_epoch - gps_epoch) > GPS_CONFLICT_SECONDS


def _decision(
    path: Path,
    relative: str,
    reason: str,
    chosen: CivilTime | None,
    clocks: tuple[Clock, ...],
    writes: tuple[str, ...],
    note: str,
) -> Decision:
    if reason in {
        REASON_CONFLICT,
        REASON_FILE_MTIME_ONLY,
        REASON_NO_CLOCK,
        REASON_UNSUPPORTED,
        REASON_UNREADABLE,
        REASON_FILENAME_DAY,
        REASON_NEEDS_EXIFTOOL,
    }:
        writes = ()
    return Decision(path, relative, reason, chosen, clocks, writes, note)

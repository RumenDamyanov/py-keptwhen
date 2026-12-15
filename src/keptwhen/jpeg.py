"""Read and write JPEG EXIF dates without recompressing the image."""

from pathlib import Path

import piexif

from keptwhen.model import CivilTime, exif_datetime, exif_string, format_offset, parse_offset

OFFSET_TIME_ORIGINAL = 36881
_EMPTY: dict[str, object] = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}


def read_jpeg(path: Path) -> tuple[CivilTime | None, CivilTime | None, CivilTime | None]:
    loaded = _load(path)
    if loaded is None:
        return None, None, None
    exif = _ifd(loaded, "Exif")
    zeroth = _ifd(loaded, "0th")
    original = _tagged(exif, piexif.ExifIFD.DateTimeOriginal, exif, OFFSET_TIME_ORIGINAL)
    digitized = _tagged(exif, piexif.ExifIFD.DateTimeDigitized, exif, 36882)
    modified = _tagged(zeroth, piexif.ImageIFD.DateTime, zeroth, 36880)
    return original, digitized, modified


def read_gps_utc(path: Path) -> CivilTime | None:
    loaded = _load(path)
    if loaded is None:
        return None
    gps = _ifd(loaded, "GPS")
    stamp = gps.get(piexif.GPSIFD.GPSDateStamp)
    clock = gps.get(piexif.GPSIFD.GPSTimeStamp)
    if not isinstance(stamp, bytes) or not isinstance(clock, tuple) or len(clock) < 3:
        return None
    parts = stamp.decode("ascii", "ignore").strip().split(":")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return None
    try:
        hour = _rational(clock[0])
        minute = _rational(clock[1])
        second = _rational(clock[2])
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    text = (
        f"{int(parts[0]):04d}:{int(parts[1]):02d}:{int(parts[2]):02d} "
        f"{hour:02d}:{minute:02d}:{second:02d}"
    )
    found = exif_datetime(text)
    if found is None:
        return None
    return found.with_offset(0)


def write_jpeg(path: Path, when: CivilTime, write_offset: bool) -> None:
    loaded = _load(path)
    exif: dict[str, object] = dict(_EMPTY if loaded is None else loaded)
    for key, value in _EMPTY.items():
        exif.setdefault(key, {} if key != "thumbnail" else value)
    block = _ifd(exif, "Exif")
    text = exif_string(when)
    if text is None:
        raise ValueError("a capture time with no clock cannot be written")
    block[piexif.ExifIFD.DateTimeOriginal] = text.encode("ascii")
    if write_offset and when.offset_minutes is not None:
        block[OFFSET_TIME_ORIGINAL] = format_offset(when.offset_minutes).encode("ascii")
    payload = piexif.dump(exif)
    piexif.insert(payload, str(path))


def scan_bytes(path: Path) -> bytes:
    """Return the entropy-coded scan, which a metadata edit must leave unchanged."""
    data = path.read_bytes()
    start = data.find(b"\xff\xda")
    if start < 0:
        return b""
    return data[start:]


def _load(path: Path) -> dict[str, object] | None:
    try:
        loaded = piexif.load(str(path))
    except (piexif.InvalidImageDataError, ValueError, OSError):
        return None
    if not isinstance(loaded, dict):
        return None
    return loaded


def _ifd(loaded: dict[str, object], name: str) -> dict[int, object]:
    block = loaded.get(name)
    if isinstance(block, dict):
        return block
    fresh: dict[int, object] = {}
    loaded[name] = fresh
    return fresh


def _tagged(
    block: dict[int, object],
    tag: int,
    offset_block: dict[int, object],
    offset_tag: int,
) -> CivilTime | None:
    raw = block.get(tag)
    if not isinstance(raw, bytes):
        return None
    found = exif_datetime(raw.decode("ascii", "ignore"))
    if found is None:
        return None
    offset_raw = offset_block.get(offset_tag)
    if isinstance(offset_raw, bytes):
        offset = parse_offset(offset_raw.decode("ascii", "ignore"))
        if offset is not None:
            return found.with_offset(offset)
    return found


def _rational(value: object) -> int:
    if isinstance(value, tuple) and len(value) == 2:
        numerator, denominator = value
        if not isinstance(numerator, int) or not isinstance(denominator, int) or denominator == 0:
            raise ValueError
        return int(round(numerator / denominator))
    if isinstance(value, int):
        return value
    raise TypeError

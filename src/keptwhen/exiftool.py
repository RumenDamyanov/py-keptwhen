"""Read and write capture times through the exiftool binary."""

import json
import shutil
import subprocess
from pathlib import Path

from keptwhen.model import CivilTime, exif_datetime, exif_string, format_offset, parse_offset

CONTAINER_SUFFIXES = {".heic", ".heif", ".mov", ".mp4", ".m4v", ".avi", ".mpg", ".mpeg", ".3gp"}


def available(binary: str | None = None) -> str | None:
    if binary:
        return binary if Path(binary).exists() else shutil.which(binary)
    return shutil.which("exiftool")


def read_args(binary: str, path: Path) -> list[str]:
    return [
        binary,
        "-json",
        "-DateTimeOriginal",
        "-OffsetTimeOriginal",
        "-CreateDate",
        "-MediaCreateDate",
        "-TrackCreateDate",
        str(path),
    ]


def write_args(binary: str, path: Path, when: CivilTime, write_offset: bool) -> list[str]:
    text = exif_string(when)
    if text is None:
        raise ValueError("a capture time with no clock cannot be written")
    args = [binary, "-overwrite_original", "-P", f"-DateTimeOriginal={text}"]
    if write_offset and when.offset_minutes is not None:
        args.append(f"-OffsetTimeOriginal={format_offset(when.offset_minutes)}")
    args.append(str(path))
    return args


def read_container(path: Path, binary: str) -> CivilTime | None:
    completed = subprocess.run(
        read_args(binary, path),
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        return None
    return original_from_json(completed.stdout)


def write_container(path: Path, when: CivilTime, write_offset: bool, binary: str) -> None:
    completed = subprocess.run(
        write_args(binary, path, when, write_offset),
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise OSError(detail or "exiftool failed")


def original_from_json(payload: str) -> CivilTime | None:
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, list) or not parsed or not isinstance(parsed[0], dict):
        return None
    row: dict[str, object] = parsed[0]
    for key in ("DateTimeOriginal", "CreateDate", "MediaCreateDate", "TrackCreateDate"):
        raw = row.get(key)
        if isinstance(raw, str):
            found = exif_datetime(raw)
            if found is not None:
                offset_raw = row.get("OffsetTimeOriginal")
                if isinstance(offset_raw, str):
                    offset = parse_offset(offset_raw)
                    if offset is not None:
                        return found.with_offset(offset)
                return found
    return None

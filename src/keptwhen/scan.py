"""Walk a file or a directory and decide the capture time of each media file."""

import os
from pathlib import Path

from keptwhen.exiftool import CONTAINER_SUFFIXES, available, read_container
from keptwhen.filename import parse_filename
from keptwhen.jpeg import read_gps_utc, read_jpeg
from keptwhen.model import SOURCE_EXIF_DIGITIZED, SOURCE_EXIF_MODIFIED, Clock, Decision, from_epoch
from keptwhen.rank import decide

JPEG_SUFFIXES = {".jpg", ".jpeg"}
SIDECAR_SUFFIXES = {".png", ".webp", ".gif"}


def inspect_path(
    path: Path,
    offset_override: int | None = None,
    exiftool_binary: str | None = None,
) -> list[Decision]:
    target = path.expanduser()
    if not target.exists():
        raise FileNotFoundError(path)
    binary = available(exiftool_binary)
    if target.is_file():
        return [inspect_file(target, target.name, offset_override, binary)]
    found: list[Decision] = []
    for current, dirs, files in os.walk(target, followlinks=False):
        dirs[:] = sorted(
            name
            for name in dirs
            if not name.startswith(".") and not Path(current, name).is_symlink()
        )
        folder = Path(current)
        for name in sorted(files):
            if name.startswith("."):
                continue
            file_path = folder / name
            if file_path.is_symlink():
                continue
            relative = file_path.relative_to(target).as_posix()
            found.append(inspect_file(file_path, relative, offset_override, binary))
    return found


def inspect_file(
    path: Path,
    relative: str,
    offset_override: int | None,
    exiftool_binary: str | None,
) -> Decision:
    kind = _kind(path)
    try:
        stat = path.stat()
    except OSError:
        return decide(path, relative, kind, None, None, None, None, unreadable=True)
    filename = parse_filename(path.name)
    file_mtime = from_epoch(stat.st_mtime)
    exif_original = None
    extra: list[Clock] = []
    gps = None
    if kind == "jpeg":
        original, digitized, modified = read_jpeg(path)
        exif_original = original
        if digitized is not None:
            extra.append(Clock(SOURCE_EXIF_DIGITIZED, digitized))
        if modified is not None:
            extra.append(Clock(SOURCE_EXIF_MODIFIED, modified))
        gps = read_gps_utc(path)
    elif kind in {"heif", "video"} and exiftool_binary:
        exif_original = read_container(path, exiftool_binary)
    return decide(
        path,
        relative,
        kind,
        exif_original,
        filename,
        file_mtime,
        gps,
        tuple(extra),
        offset_override,
        exiftool_binary is not None,
    )


def _kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in JPEG_SUFFIXES:
        return "jpeg"
    if suffix in SIDECAR_SUFFIXES:
        return suffix.removeprefix(".")
    if suffix in {".heic", ".heif"}:
        return "heif"
    if suffix in CONTAINER_SUFFIXES:
        return "video"
    return "other"

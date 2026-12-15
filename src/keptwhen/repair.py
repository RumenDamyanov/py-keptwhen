"""Write the chosen capture time back onto a file."""

import os
from pathlib import Path

from keptwhen.exiftool import write_container
from keptwhen.jpeg import write_jpeg
from keptwhen.model import WRITE_EXIF_OFFSET, WRITE_EXIF_ORIGINAL, WRITE_MTIME, Decision
from keptwhen.scan import inspect_path


def apply_path(
    path: Path,
    offset_override: int | None = None,
    exiftool_binary: str | None = None,
) -> list[tuple[Decision, bool]]:
    results: list[tuple[Decision, bool]] = []
    for decision in inspect_path(path, offset_override, exiftool_binary):
        results.append((decision, apply_decision(decision, exiftool_binary)))
    return results


def apply_decision(decision: Decision, exiftool_binary: str | None) -> bool:
    if not decision.writes or decision.chosen is None:
        return False
    previous_mtime = decision.path.stat().st_mtime
    kind = decision.path.suffix.lower()
    if WRITE_EXIF_ORIGINAL in decision.writes:
        write_offset = WRITE_EXIF_OFFSET in decision.writes
        if kind in {".jpg", ".jpeg"}:
            write_jpeg(decision.path, decision.chosen, write_offset)
        elif exiftool_binary:
            write_container(decision.path, decision.chosen, write_offset, exiftool_binary)
        else:
            return False
    if WRITE_MTIME in decision.writes:
        epoch = decision.chosen.to_epoch()
        if epoch is None:
            return WRITE_EXIF_ORIGINAL in decision.writes
        os.utime(decision.path, (epoch, epoch))
    else:
        os.utime(decision.path, (previous_mtime, previous_mtime))
    return True

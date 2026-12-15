"""A JSON record of clocks and file bytes, and the diff after a copy."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from keptwhen.model import Decision
from keptwhen.scan import inspect_path

MANIFEST_VERSION = 1


@dataclass(frozen=True)
class DiffEntry:
    path: str
    change: str
    detail: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(
    path: Path,
    offset_override: int | None = None,
    exiftool_binary: str | None = None,
) -> dict[str, object]:
    files: list[dict[str, object]] = []
    for decision in inspect_path(path, offset_override, exiftool_binary):
        files.append(_record(decision))
    return {"version": MANIFEST_VERSION, "files": files}


def write_manifest(payload: dict[str, object], destination: Path) -> None:
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def read_manifest(path: Path) -> dict[str, object]:
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict) or not isinstance(loaded.get("files"), list):
        raise ValueError("manifest must be an object with a files list")
    return loaded


def diff_manifest(
    before: dict[str, object],
    path: Path,
    offset_override: int | None = None,
    exiftool_binary: str | None = None,
) -> list[DiffEntry]:
    previous = _index(before)
    current: dict[str, dict[str, object]] = {}
    for item in _records(path, offset_override, exiftool_binary):
        name = item["path"]
        if isinstance(name, str):
            current[name] = item
    entries: list[DiffEntry] = []
    for name in sorted(set(previous) | set(current)):
        old = previous.get(name)
        new = current.get(name)
        if old is None and new is not None:
            entries.append(DiffEntry(str(name), "added", "the file was not in the manifest"))
            continue
        if new is None and old is not None:
            entries.append(DiffEntry(str(name), "missing", "the file is no longer in the folder"))
            continue
        if old is None or new is None:
            continue
        if old.get("bytes_sha256") != new.get("bytes_sha256"):
            entries.append(DiffEntry(str(name), "bytes_changed", "the file bytes changed"))
        if old.get("reason") != new.get("reason") or old.get("chosen") != new.get("chosen"):
            entries.append(
                DiffEntry(
                    str(name),
                    "clocks_changed",
                    f"{old.get('reason')} -> {new.get('reason')}",
                )
            )
    return entries


def _records(
    path: Path,
    offset_override: int | None,
    exiftool_binary: str | None,
) -> list[dict[str, object]]:
    return [_record(decision) for decision in inspect_path(path, offset_override, exiftool_binary)]


def _record(decision: Decision) -> dict[str, object]:
    try:
        digest = file_sha256(decision.path)
        size: int | None = decision.path.stat().st_size
    except OSError:
        digest = ""
        size = None
    return {
        "path": decision.relative,
        "bytes_sha256": digest,
        "size": size,
        "reason": decision.reason,
        "chosen": None if decision.chosen is None else decision.chosen.iso(),
        "writes": list(decision.writes),
        "note": decision.note,
        "clocks": [{"source": clock.source, "when": clock.when.iso()} for clock in decision.clocks],
    }


def _index(payload: dict[str, object]) -> dict[str, dict[str, object]]:
    files = payload.get("files")
    if not isinstance(files, list):
        return {}
    indexed: dict[str, dict[str, object]] = {}
    for item in files:
        if isinstance(item, dict):
            name = item.get("path")
            if isinstance(name, str):
                indexed[name] = item
    return indexed

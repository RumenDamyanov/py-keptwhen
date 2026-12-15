"""The keptwhen command."""

import argparse
import sys
from pathlib import Path

from keptwhen.manifest import build_manifest, diff_manifest, read_manifest, write_manifest
from keptwhen.model import parse_offset
from keptwhen.repair import apply_path
from keptwhen.report import render_decision, render_diff, render_summary
from keptwhen.scan import inspect_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="keptwhen",
        description="Keep the capture time of a photo or video across a copy.",
    )
    parser.add_argument(
        "--offset",
        help="UTC offset to write when the file has none, such as +02:00",
    )
    parser.add_argument("--exiftool", help="path to the exiftool binary")
    subcommands = parser.add_subparsers(dest="command", required=True)

    inspect = subcommands.add_parser("inspect", help="show every clock and the chosen time")
    inspect.add_argument("path", type=Path)
    plan = subcommands.add_parser("plan", help="show what a repair would write, and change nothing")
    plan.add_argument("path", type=Path)
    apply = subcommands.add_parser("apply", help="write the chosen time")
    apply.add_argument("path", type=Path)
    manifest = subcommands.add_parser(
        "manifest",
        help="write a JSON record of clocks and file hashes",
    )
    manifest.add_argument("path", type=Path)
    manifest.add_argument("-o", "--output", type=Path, required=True)
    diff = subcommands.add_parser("diff", help="compare a folder with a manifest")
    diff.add_argument("manifest", type=Path)
    diff.add_argument("path", type=Path)

    args = parser.parse_args(argv)
    offset = _offset(parser, args.offset)
    try:
        return _run(args.command, args, offset)
    except FileNotFoundError as exc:
        print(f"path not found: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


def _run(command: str, args: argparse.Namespace, offset: int | None) -> int:
    if command in {"inspect", "plan"}:
        decisions = inspect_path(args.path, offset, args.exiftool)
        heading = "reason" if command == "inspect" else "plan"
        for decision in decisions:
            print(render_decision(decision, heading))
        print(render_summary(decisions))
        return 0
    if command == "apply":
        results = apply_path(args.path, offset, args.exiftool)
        changed = 0
        for decision, wrote in results:
            print(render_decision(decision, "applied" if wrote else "skipped"))
            changed += int(wrote)
        print(render_summary([decision for decision, _wrote in results], changed))
        return 0
    if command == "manifest":
        payload = build_manifest(args.path, offset, args.exiftool)
        write_manifest(payload, args.output)
        files = payload["files"]
        count = len(files) if isinstance(files, list) else 0
        print(f"Wrote {count} files to {args.output}.")
        return 0
    if command == "diff":
        before = read_manifest(args.manifest)
        entries = diff_manifest(before, args.path, offset, args.exiftool)
        print(render_diff(entries))
        return 0
    return 2


def _offset(parser: argparse.ArgumentParser, value: str | None) -> int | None:
    if value is None:
        return None
    parsed = parse_offset(value)
    if parsed is None:
        parser.error("--offset must look like +02:00")
    return parsed


if __name__ == "__main__":
    sys.exit(main())

# keptwhen

[![CI](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/ci.yml/badge.svg)](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/ci.yml)
[![Analyze](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/analyze.yml/badge.svg)](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/analyze.yml)
[![Style](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/style.yml/badge.svg)](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/style.yml)
[![CodeQL](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/github-code-scanning/codeql)
[![Dependabot](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/dependabot/dependabot-updates/badge.svg)](https://github.com/RumenDamyanov/py-keptwhen/actions/workflows/dependabot/dependabot-updates)
[![codecov](https://codecov.io/gh/RumenDamyanov/py-keptwhen/branch/master/graph/badge.svg)](https://codecov.io/gh/RumenDamyanov/py-keptwhen)

`keptwhen` keeps the capture time of a photo or video across a copy. A file carries several clocks. The camera writes `DateTimeOriginal`. A newer camera also writes `OffsetTimeOriginal`. The file name often repeats that instant. The file modification time is a different clock: a cable copy, a messenger, or a new phone sets it to the moment the file arrived.

The tool reads those clocks, picks one, and says why. A repair writes the chosen instant into `DateTimeOriginal`, `OffsetTimeOriginal`, and the file modification time. It does not recompress the picture. Pixels stay as they are.

Android's gallery does not sort on "whatever date is somewhere in the file." `DATE_TAKEN` is a read-only MediaStore column. The system derives it from `DateTimeOriginal` together with `OffsetTimeOriginal` the next time it scans the file. `DATE_MODIFIED` is the file modification time, and several galleries use it for order within a day. A third-party app cannot write those columns. It can write the two EXIF tags and the file time, then the scan can catch up. That is the repair this package performs.

A time without `OffsetTimeOriginal` is a local clock with no zone. Android cannot turn it into a reliable instant. `keptwhen` does not invent an offset from the laptop's zone. Pass `--offset +02:00` when you know the zone the camera was set to. Until then, a file that already has `DateTimeOriginal` and no offset is reported as `missing_offset` and left unchanged.

The file modification time alone is never treated as the capture time. That is the time a copy just wrote.

A messenger that strips metadata is reported. The bytes that left the phone are gone from that copy, and the tool does not invent a time that the file no longer holds, except when the file name still has one.

## Install

Python 3.13 or newer.

```bash
pip install keptwhen
```

HEIC and video need the `exiftool` binary on `PATH`. JPEG, PNG, WebP, and GIF do not. Without `exiftool`, a HEIC or video file is read from its file name only, and it is left unchanged.

## One folder

`plan` changes nothing.

```bash
keptwhen plan ./DCIM
```

```text
IMG_20140601_221400.jpg
  plan: filename_only
  chosen: 2014-06-01 22:14:00 +02:00
  clocks: filename 2014-06-01 22:14:00; file_mtime 2026-12-14 18:02:11 +00:00
  write: exif_original, exif_offset, mtime
  note: the file name is the only capture time; --offset supplies +02:00
```

The command above includes `--offset +02:00`. Without it, the same file still reports `filename_only`, writes `DateTimeOriginal`, and does not move the file modification time, because a local time with no offset is not an instant.

```bash
keptwhen apply ./DCIM --offset +02:00
```

`inspect` prints the same record with the heading `reason`. `apply` writes, then prints `applied` or `skipped`.

A conflict is skipped. Two real clocks that disagree are not averaged.

```bash
keptwhen plan ./DCIM
```

```text
IMG_20140601_221400.jpg
  plan: conflict
  clocks: exif_original 2014-06-01 22:14:00 +02:00; filename 2015-01-02 08:00:00
  write: none
  note: two capture clocks disagree, so nothing is written
```

## What is written

| Reason | When | Write |
| --- | --- | --- |
| `agreed` | Original time, offset, and file name say the same instant | The three fields |
| `exif_original` | `DateTimeOriginal` wins and already has an offset | The three fields |
| `filename_only` | The file name is the only capture time | `DateTimeOriginal`. The offset and the file time only when `--offset` is set |
| `missing_offset` | The original time has no `OffsetTimeOriginal` | Nothing, until `--offset` supplies the zone |
| `filename_day` | A WhatsApp-style name has a day and no time | Nothing. No noon is invented |
| `file_mtime_only` | The only clock is the copy time | Nothing |
| `conflict` | Two capture clocks disagree | Nothing |
| `no_clock` | Nothing usable was found | Nothing |
| `needs_exiftool` | The container time cannot be read, and `exiftool` is missing | Nothing |
| `unsupported` | Not a photo or video this version handles | Nothing |
| `unreadable` | The file could not be read | Nothing |

JPEG receives `DateTimeOriginal` and, when the offset is known, `OffsetTimeOriginal`, through an in-place EXIF edit. PNG, WebP, and GIF have no EXIF write in this version. When an offset is known, their repair sets the file modification time only. HEIC and video are written by `exiftool` when that binary is installed.

`file_mtime` is listed among the clocks so you can see the copy time. It is not a candidate.

GPS time is UTC. When `DateTimeOriginal` has an offset and the two instants differ by more than two minutes, the reason is `conflict`. GPS alone does not become the capture time. A GPS time cannot be compared with a local time that has no offset, so that pair is not called a conflict.

## A copy

Write a manifest before the files move. Diff the folder after they arrive.

```bash
keptwhen manifest ./DCIM -o before.json
keptwhen diff before.json ./DCIM-copy
```

Each record stores the relative path, the SHA-256 of the file bytes, the reason, the chosen time, and every clock. `bytes_changed` means the file itself changed. `clocks_changed` means the reason or the chosen time changed and the bytes may still match. `missing` and `added` are files that do not line up. The manifest is the signature of what left the machine. It is a JSON file beside the pictures, not a mark inside the pixels.

## Defaults

| Input | Behaviour |
| --- | --- |
| A directory | Walked recursively. Dotfiles and symbolic links are skipped |
| `--offset` | Written only when the file does not already have `OffsetTimeOriginal` |
| A day-only file name | Reported as `filename_day`. The time stays unset |
| `exiftool` | Used for `.heic`, `.heif`, `.mov`, `.mp4`, `.m4v`, `.avi`, `.mpg`, `.mpeg`, and `.3gp` |

File names recognised as a full instant include `IMG_20140601_221400` and `Screenshot_2014-06-01_22-14-00`. `IMG-20140601-WA0001` is a day.

## Development

```bash
uv sync
make quality
make coverage
make wiki
```

`make quality` runs the tests, mypy, and Ruff. `make fix` formats the tree.

## Guides

Longer pages are published on the project wiki:

- [Clocks](https://github.com/RumenDamyanov/py-keptwhen/wiki/Clocks)
- [Repair](https://github.com/RumenDamyanov/py-keptwhen/wiki/Repair)
- [Manifest](https://github.com/RumenDamyanov/py-keptwhen/wiki/Manifest)
- [Files](https://github.com/RumenDamyanov/py-keptwhen/wiki/Files)
- [Examples](https://github.com/RumenDamyanov/py-keptwhen/wiki/Examples)
- [Quick-Start](https://github.com/RumenDamyanov/py-keptwhen/wiki/Quick-Start)

## Funding

[![Donate using Liberapay](https://liberapay.com/assets/widgets/donate.svg)](https://liberapay.com/RumenX/donate)

## License

MIT. See [LICENSE.md](LICENSE.md).

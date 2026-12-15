# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Read the capture clocks on a photo or video and report which one wins.
- Repair JPEG `DateTimeOriginal`, `OffsetTimeOriginal`, and the file modification time without recompressing.
- Leave a file unchanged when the offset is missing, the clocks conflict, or the only clock is the copy time.
- Write a JSON manifest and diff a folder against it after a copy.
- Read and write HEIC and video capture times when `exiftool` is installed.

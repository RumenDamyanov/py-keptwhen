# Security Policy

## Supported versions

| Version | Python | Supported |
| --- | --- | --- |
| 0.1.x | 3.13+ | Yes |

## What this tool reads

`keptwhen` reads local paths the caller supplies. It does not fetch a URL. Directory walks skip symbolic links and dotfiles. JPEG metadata is edited in place, so the compressed image scan is not recompressed. HEIC and video writes go through the `exiftool` binary when the caller has it installed. The manifest stores a SHA-256 of the file bytes and the clocks. It does not embed a mark in the pixels.

## Reporting a vulnerability

Email **contact@rumenx.com**. Do not open a public GitHub issue for a security report.

Include what you found, how to reproduce it, and the impact you see. We aim to acknowledge the report within two business days.

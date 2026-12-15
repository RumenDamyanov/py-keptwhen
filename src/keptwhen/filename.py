"""Dates written into file names by cameras, phones, and messengers."""

import re
from datetime import date

from keptwhen.model import CivilTime

_FULL = re.compile(
    r"(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})[T_ ](?P<H>\d{2})[:.\-](?P<M>\d{2})[:.\-](?P<S>\d{2})"
)
_COMPACT = re.compile(
    r"(?<!\d)(?P<y>\d{4})(?P<m>\d{2})(?P<d>\d{2})[_-](?P<H>\d{2})(?P<M>\d{2})(?P<S>\d{2})(?!\d)"
)
_WHATSAPP = re.compile(r"(?<!\d)(?P<y>\d{4})(?P<m>\d{2})(?P<d>\d{2})-WA\d+", re.IGNORECASE)


def parse_filename(name: str) -> CivilTime | None:
    stem = name.rsplit("/", 1)[-1]
    for pattern in (_FULL, _COMPACT):
        found = _civil(pattern.search(stem), with_time=True)
        if found is not None:
            return found
    return _civil(_WHATSAPP.search(stem), with_time=False)


def _civil(match: re.Match[str] | None, with_time: bool) -> CivilTime | None:
    if match is None:
        return None
    year = int(match.group("y"))
    month = int(match.group("m"))
    day = int(match.group("d"))
    try:
        date(year, month, day)
    except ValueError:
        return None
    if not with_time:
        return CivilTime(year, month, day)
    hour = int(match.group("H"))
    minute = int(match.group("M"))
    second = int(match.group("S"))
    if hour > 23 or minute > 59 or second > 59:
        return None
    return CivilTime(year, month, day, hour, minute, second)

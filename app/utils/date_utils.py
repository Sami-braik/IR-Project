import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

_MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_FULL = re.compile(r"^(\d{1,2})-([A-Za-z]{3})-(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})(?:\.\d+)?$")
_DAY_ONLY = re.compile(r"^(\d{1,2})-([A-Za-z]{3})-(\d{4})\b")


def parse_reuters_date(raw: str) -> datetime:
    """Parse a Reuters-21578 <DATE> value, e.g. '26-FEB-1987 15:15:12.41'.

    Locale-independent. If the time part is invalid (the collection has one such record,
    '31-MAR-1987 605:12:19.12'), the publication day is kept and the time is set to midnight.
    """
    value = " ".join(raw.split())

    if m := _FULL.match(value):
        day, mon, year, hh, mm, ss = m.groups()
        try:
            return datetime(int(year), _MONTHS[mon.lower()], int(day), int(hh), int(mm), int(ss))
        except (KeyError, ValueError):
            pass  # invalid time (or month): fall through to the day-only parse

    if m := _DAY_ONLY.match(value):
        day, mon, year = m.groups()
        try:
            result = datetime(int(year), _MONTHS[mon.lower()], int(day))
            logger.warning("Invalid time in Reuters date %r; using midnight.", raw)
            return result
        except (KeyError, ValueError):
            pass

    raise ValueError(f"Unrecognized Reuters date: {raw!r}")
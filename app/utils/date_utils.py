import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

DATE_FORMAT = "%d-%b-%Y %H:%M:%S"


def parse_reuters_date(raw_date: str) -> datetime:
    """
    Parse Reuters dates such as:
    26-FEB-1987 15:01:01.79

    If the time portion is malformed but the date is valid, preserve the
    publication day and use midnight. An entirely invalid date raises ValueError.
    """
    value = " ".join(raw_date.strip().split())
    value_without_fraction = value.split(".", 1)[0]

    try:
        return datetime.strptime(value_without_fraction, DATE_FORMAT)
    except ValueError as original_error:
        match = re.match(r"^(\d{1,2}-[A-Za-z]{3}-\d{4})\s+", value)
        if match:
            try:
                parsed = datetime.strptime(
                    f"{match.group(1)} 00:00:00", DATE_FORMAT
                )
                logger.warning(
                    "Invalid Reuters time %r; using midnight for date %s",
                    raw_date,
                    match.group(1),
                )
                return parsed
            except ValueError:
                pass
        raise ValueError(f"Invalid Reuters date: {raw_date!r}") from original_error

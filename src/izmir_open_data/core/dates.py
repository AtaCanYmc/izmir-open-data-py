import math
import re
from datetime import UTC, date, datetime


def format_date(value: date | datetime) -> str:
    """Format a date or datetime as YYYY-MM-DD."""
    return f"{value.year:04d}-{value.month:02d}-{value.day:02d}"


def _is_valid_calendar_date(year: int, month: int, day: int) -> bool:
    try:
        date(year, month, day)
        return True
    except ValueError:
        return False


def normalize_date(value: date | datetime | str | int | float | None) -> str | None:
    """Normalize municipal API date inputs (date, datetime, ISO-8601, DD.MM.YYYY, DD/MM/YYYY, epoch ms) to YYYY-MM-DD."""
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, datetime):
        return format_date(value)

    if isinstance(value, date):
        return format_date(value)

    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            return None
        try:
            dt = datetime.fromtimestamp(value / 1000.0, tz=UTC)
            return format_date(dt)
        except (OverflowError, OSError, ValueError):
            return None

    if not isinstance(value, str):
        return None

    trimmed = value.strip()
    if not trimmed:
        return None

    # 1. YYYY-MM-DD or YYYY-MM-DDTHH:mm:ss...
    iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:$|T|\s)", trimmed)
    if iso_match:
        year, month, day = (
            int(iso_match.group(1)),
            int(iso_match.group(2)),
            int(iso_match.group(3)),
        )
        return (
            f"{iso_match.group(1)}-{iso_match.group(2)}-{iso_match.group(3)}"
            if _is_valid_calendar_date(year, month, day)
            else None
        )

    # 2. Turkish date formats: DD.MM.YYYY or DD/MM/YYYY (with optional time)
    tr_match = re.match(r"^(\d{1,2})[./](\d{1,2})[./](\d{4})(?:$|\s)", trimmed)
    if tr_match:
        day, month, year = (
            int(tr_match.group(1)),
            int(tr_match.group(2)),
            int(tr_match.group(3)),
        )
        if not _is_valid_calendar_date(year, month, day):
            return None
        return f"{year:04d}-{month:02d}-{day:02d}"

    return None

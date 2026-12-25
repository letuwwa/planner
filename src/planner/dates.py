from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import request

MIN_YEAR = 1900
MAX_YEAR = 2200


def today() -> date:
    """Today where the user is. The container's own clock runs on UTC."""
    try:
        return datetime.now(ZoneInfo(request.cookies.get("timezone", ""))).date()
    except (ValueError, OSError, LookupError):
        return date.today()


def parse_month(value: str) -> date | None:
    """Turn "2026-12" into the first day of that month."""
    try:
        month = datetime.strptime(value, "%Y-%m").date()
    except ValueError:
        return None
    return month if MIN_YEAR <= month.year <= MAX_YEAR else None


def shift_month(month: date, by: int) -> date:
    index = month.year * 12 + month.month - 1 + by
    return date(index // 12, index % 12 + 1, 1)

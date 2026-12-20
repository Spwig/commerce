"""Checks for catalog values that admin screens send as free-form JSON.

The booking and attribute screens post JSON straight from the browser. These
values are stored in JSON fields or put into style attributes, so their type and
format are checked before saving; anything else is refused with a 400.
"""

import json
import re
from datetime import date

# A colour swatch: #RGB or #RRGGBB.
COLOR_HEX_RE = re.compile(r"#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})", re.ASCII)
ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)

MAX_REMINDERS = 10
MAX_REMINDER_HOURS = 24 * 366  # a year ahead
MAX_SPECIFIC_DATES = 366


def is_valid_color_hex(value) -> bool:
    """True if ``value`` is a colour in #RGB or #RRGGBB form."""
    return isinstance(value, str) and COLOR_HEX_RE.fullmatch(value) is not None


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def parse_reminder_hours(value) -> list[int]:
    """Return booking reminder hours as a sorted list of whole hours, or raise ValueError.

    Accepts a list (or its JSON text) of up to MAX_REMINDERS whole numbers of hours
    between 1 and MAX_REMINDER_HOURS. Duplicates are dropped.
    """
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            value = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError("Reminder hours must be a list of numbers") from error
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("Reminder hours must be a list of numbers")
    if len(value) > MAX_REMINDERS:
        raise ValueError(f"At most {MAX_REMINDERS} reminders are allowed")
    hours = set()
    for item in value:
        if not _is_int(item) or not 1 <= item <= MAX_REMINDER_HOURS:
            raise ValueError(f"Reminder hours must be whole numbers from 1 to {MAX_REMINDER_HOURS}")
        hours.add(item)
    return sorted(hours)


def parse_specific_dates(value) -> list[str]:
    """Return availability-rule dates as sorted YYYY-MM-DD strings, or raise ValueError."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("Dates must be a list of YYYY-MM-DD dates")
    if len(value) > MAX_SPECIFIC_DATES:
        raise ValueError(f"At most {MAX_SPECIFIC_DATES} dates are allowed")
    dates = set()
    for item in value:
        if not isinstance(item, str) or not ISO_DATE_RE.fullmatch(item.strip()):
            raise ValueError("Dates must be YYYY-MM-DD dates")
        try:
            dates.add(date.fromisoformat(item.strip()).isoformat())
        except ValueError as error:
            raise ValueError(f"{item.strip()} is not a date") from error
    return sorted(dates)


def parse_days_of_week(value) -> list[int]:
    """Return availability-rule weekdays as sorted numbers 0 (Monday) to 6, or raise ValueError."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("Days of the week must be a list of numbers from 0 to 6")
    days = set()
    for item in value:
        if not _is_int(item) or not 0 <= item <= 6:
            raise ValueError("Days of the week must be numbers from 0 (Monday) to 6 (Sunday)")
        days.add(item)
    return sorted(days)

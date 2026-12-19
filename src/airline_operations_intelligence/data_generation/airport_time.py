"""Timezone-aware airport operations helpers for synthetic scheduling."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DAY_START_HOUR_LOCAL = 5

DEFAULT_AIRPORT_TIMEZONES: dict[str, str] = {
    "LHR": "Europe/London",
    "AMS": "Europe/Amsterdam",
    "MAN": "Europe/London",
    "JFK": "America/New_York",
    "DXB": "Asia/Dubai",
    "MAD": "Europe/Madrid",
}


def airport_timezone(airports: tuple[dict[str, object], ...], airport_code: str) -> ZoneInfo:
    """Resolve IANA timezone for a configured airport."""
    for airport in airports:
        if str(airport["code"]) == airport_code:
            iana = airport.get("timezone")
            if isinstance(iana, str) and iana.strip():
                return ZoneInfo(iana.strip())
    fallback = DEFAULT_AIRPORT_TIMEZONES.get(airport_code)
    if fallback is None:
        raise ValueError(f"No timezone configured for airport {airport_code}")
    return ZoneInfo(fallback)


def local_operating_window_utc(
    operating_date: date,
    tz: ZoneInfo,
    *,
    day_start_hour: int = DAY_START_HOUR_LOCAL,
    window_hours: int | None,
) -> tuple[datetime, datetime]:
    """Return inclusive-start, exclusive-end UTC bounds for an origin-local operating day."""
    start_local = datetime.combine(operating_date, time(hour=day_start_hour), tzinfo=tz)
    hours = window_hours if window_hours is not None else 24
    end_local = start_local + timedelta(hours=hours)
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


def origin_local_departure_date(departure_utc: datetime, origin_tz: ZoneInfo) -> date:
    """Calendar date of scheduled departure in the origin airport timezone."""
    return departure_utc.astimezone(origin_tz).date()


def format_local_timestamp(instant_utc: datetime, tz: ZoneInfo) -> str:
    """Format an aware UTC instant as ISO-8601 with numeric offset."""
    return instant_utc.astimezone(tz).isoformat(timespec="seconds")

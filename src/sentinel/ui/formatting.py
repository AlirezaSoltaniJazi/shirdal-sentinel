"""Display helpers for times."""

from datetime import UTC, datetime


def _parse(stamp: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def local_time(stamp: str) -> str:
    """``16 Nov 2026, 19:27`` in the server's time zone."""
    parsed = _parse(stamp)
    return parsed.astimezone().strftime("%d %b %Y, %H:%M") if parsed else stamp


def time_ago(stamp: str, now: datetime | None = None) -> str:
    """``just now``, ``5 min ago``, ``3 h ago`` or ``2 days ago``."""
    parsed = _parse(stamp)
    if parsed is None:
        return stamp
    seconds = int(((now or datetime.now(UTC)) - parsed).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        return f"{seconds // 3600} h ago"
    days = seconds // 86400
    return f"{days} day{'s' if days != 1 else ''} ago"

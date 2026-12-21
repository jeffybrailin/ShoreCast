"""India civil time without requiring a system zone database."""
from datetime import datetime, timedelta, timezone


def india_zone():
    try:
        from zoneinfo import ZoneInfo

        zone = ZoneInfo("Asia/Kolkata")
        datetime.now(zone)
        return zone
    except Exception:
        return timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")


def as_india(stamp: datetime, zone=None) -> datetime:
    zone = zone or india_zone()
    if stamp.tzinfo is None:
        return stamp.replace(tzinfo=zone)
    return stamp.astimezone(zone)

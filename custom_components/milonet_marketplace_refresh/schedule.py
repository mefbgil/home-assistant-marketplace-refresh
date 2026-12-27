"""Calculate the next daily local wall-clock occurrence."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


def next_run(now: datetime, local_time: str, timezone_name: str) -> datetime:
    """Return a UTC timestamp. Skip nonexistent times and use the first fold."""
    zone = ZoneInfo(timezone_name)
    local = now.astimezone(zone)
    wall_time = time.fromisoformat(local_time)
    for offset in range(3):
        day = local.date() + timedelta(days=offset)
        wall = datetime.combine(day, wall_time)
        candidate = wall.replace(tzinfo=zone, fold=0).astimezone(timezone.utc)
        # A spring-forward gap has no matching wall-clock time.
        if candidate.astimezone(zone).replace(tzinfo=None) != wall:
            continue
        if candidate > now.astimezone(timezone.utc):
            return candidate
    raise ValueError("No valid daily schedule in next three days")

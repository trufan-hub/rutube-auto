"""Merge XMLTV schedules without duplicate or overlapping broadcasts."""
from datetime import datetime, timedelta, timezone
from bisect import bisect_left
from functools import lru_cache

@lru_cache(maxsize=200000)
def instant(value):
    parts = value.split()
    if len(parts) == 1:
        parts.append("+0000")
    if len(parts) != 2 or len(parts[0]) != 14:
        raise ValueError("Invalid XMLTV timestamp: " + value)
    return datetime.strptime(" ".join(parts), "%Y%m%d%H%M%S %z").astimezone(timezone.utc)

def interval(row):
    return instant(row[0]), instant(row[1])

def merge_schedule(primary, secondary, normalize):
    # First provider retains priority for conflicting airtimes. Lower-priority
    # providers fill uncovered intervals, including the entire future tail.
    rows, starts, ends = [], [], []
    def add(entries):
        ordered = []
        for row in entries:
            try:
                start, stop = interval(row)
            except ValueError:
                continue
            if stop > start:
                ordered.append((start, stop, row))
        for start, stop, row in sorted(ordered, key=lambda x: (x[0], x[1], x[2][2])):
            i = bisect_left(starts, start)
            if i < len(rows) and starts[i] == start:
                old = rows[i]
                if ends[i] == stop and normalize(old[2]) == normalize(row[2]):
                    rows[i] = (old[:4] + (old[4:6] if old[4] else row[4:6])
                               + (old[6:8] if old[6] else row[6:8])
                               + (old[8] or row[8],))
                continue
            if (i and ends[i-1] > start) or (i < len(rows) and starts[i] < stop):
                continue
            starts.insert(i, start)
            ends.insert(i, stop)
            rows.insert(i, row)
    add(primary)
    add(secondary)
    return rows

def coverage(schedules, now):
    """Report continuous coverage from now, tolerating gaps up to 15 minutes."""
    horizons = {}
    future_channels = 0
    for cid, entries in schedules.items():
        valid = []
        for row in entries:
            try:
                start, stop = interval(row)
            except ValueError:
                continue
            if stop > start and stop > now:
                valid.append((start, stop))
        if valid:
            future_channels += 1
        cursor = now
        for start, stop in sorted(valid):
            if start > cursor + timedelta(minutes=15):
                break
            cursor = max(cursor, stop)
        horizons[cid] = max(0, int((cursor-now).total_seconds()))
    return {
        "future_channels": future_channels,
        "channels_24h": sum(h >= 86400 for h in horizons.values()),
        "channels_48h": sum(h >= 172800 for h in horizons.values()),
        "channels_120h": sum(h >= 432000 for h in horizons.values()),
        "channel_horizon_seconds": horizons,
    }

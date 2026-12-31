"""Pure quota-surplus ranking for sharing work across AIs before resets (user 2026-12-24).

Standard library only; no file or network access. Work goes to the idle AI with the largest
quota surplus (more remaining quota than remaining window time) on its longest known window,
so quota that would be thrown away at reset is used first. Unknown quota never beats known data.
"""
from collections.abc import Mapping

WINDOW_SECONDS = {
    "5h": 5 * 3600.0,
    "week": 7 * 24 * 3600.0,
}


def surplus(bucket, now):
    """Remaining quota percent minus percent of window time left; None when unknown or expired."""
    if bucket is None or now is None:
        return None
    left = getattr(bucket, "left_percent", None)
    reset_at = getattr(bucket, "reset_at", None)
    win = getattr(bucket, "window", None)
    length = WINDOW_SECONDS.get(win)
    if left is None or not length:
        return None
    if reset_at is None:                    # an untouched window has no reset yet: all quota left, all time left
        return 0.0 if float(left) >= 100.0 else None
    try:
        remaining = (reset_at - now).total_seconds()
    except TypeError:
        return None
    if remaining <= 0:
        return None
    time_left_pct = min(100.0, (remaining / length) * 100.0)
    return float(left) - time_left_pct


def _longest_surplus(quota, now):
    if quota is None or getattr(quota, "status", None) != "ok":
        return None
    best_len = -1.0
    best_surplus = None
    for bucket in getattr(quota, "buckets", ()) or ():
        s = surplus(bucket, now)
        if s is None:
            continue
        length = WINDOW_SECONDS.get(getattr(bucket, "window", None), 0.0)
        if length > best_len or (length == best_len and (best_surplus is None or s > best_surplus)):
            best_len = length
            best_surplus = s
    return best_surplus


def _min_left(quota, now):
    if quota is None or getattr(quota, "status", None) != "ok":
        return None
    fn = getattr(quota, "min_left_percent", None)
    if callable(fn):
        return fn(now)
    return None


FRESH_LEFT = 90.0     # an almost full window takes even a big round, else that round would wait for ever


def fits(quota, need, floor, now, held=None):
    """False when a known window cannot hold `need` = {window: percent of one round} and keep `floor` percent.

    `held` = {window: percent} that rounds started after this reading already use.
    Unknown quota or unknown need never blocks: the older low-quota rules still apply.
    """
    return not any(blocking_windows(quota, need, floor, now, held))


def blocking_windows(quota, need, floor, now, held=None):
    """Yield (window, needed percent, available percent) for each bucket that blocks admission."""
    if quota is None or getattr(quota, "status", None) != "ok":
        return
    for bucket in getattr(quota, "buckets", ()) or ():
        want = need.get(getattr(bucket, "window", None))
        left = getattr(bucket, "left_percent", None)
        reset_at = getattr(bucket, "reset_at", None)
        if want is None or left is None or (reset_at is not None and reset_at <= now):
            continue
        left = float(left) - (held or {}).get(bucket.window, 0.0)
        if left < FRESH_LEFT and left - want < floor:
            yield bucket.window, want, left


def rank(agent, quota, running, now):
    """Sort key: fewest running jobs, largest surplus on longest known window, largest min_left_percent.

    Unknown surplus and unknown min_left_percent sort after every known value. No agent id is
    included so Python's stable min()/sorted() breaks ties by the caller's prefer_order(tier).
    """
    jobs = int(running.get(agent, 0)) if isinstance(running, Mapping) else int(running or 0)
    s = _longest_surplus(quota, now)
    left = _min_left(quota, now)
    return (
        jobs,
        0 if s is not None else 1,
        -s if s is not None else 0.0,
        0 if left is not None else 1,
        -float(left) if left is not None else 0.0,
    )

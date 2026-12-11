"""How fast each AI's quota is being used, and how many minutes are left at that speed (user 2026-12-11).

A fixed percent is wrong both ways: 8% can last hours on slow work, and 20% can be gone in minutes on
fast work. So the hand-over is decided by time: left / speed. Samples live in the watcher state.
"""
import datetime as dt


class BurnRate:
    def __init__(self, store, window_minutes=20, min_span_minutes=1):
        self.store = store                                   # {"agent:window": [[iso, left_percent], ...]}
        self.window = dt.timedelta(minutes=window_minutes)
        self.min_span = dt.timedelta(minutes=min_span_minutes)

    def note(self, quotas, now):
        for agent, q in (quotas or {}).items():
            at = q.observed_at or now
            for b in q.active_buckets(now):
                rows = self.store.setdefault("%s:%s" % (agent, b.window), [])
                if rows and (at <= dt.datetime.fromisoformat(rows[-1][0])):
                    continue                                 # the same reading again
                if rows and b.left_percent > rows[-1][1]:
                    del rows[:]                              # the window reset: old speed says nothing
                rows.append([at.isoformat(), b.left_percent])
                while len(rows) > 2 and at - dt.datetime.fromisoformat(rows[1][0]) >= self.window:
                    rows.pop(0)

    def minutes_left(self, agent, window, now):
        """Minutes until empty at the measured speed, or None while no speed is known."""
        rows = self.store.get("%s:%s" % (agent, window)) or []
        if len(rows) < 2:
            return None
        start, end = (dt.datetime.fromisoformat(r[0]) for r in (rows[0], rows[-1]))
        used = rows[0][1] - rows[-1][1]
        if used <= 0 or end - start < self.min_span or now - end > self.window:
            return None
        return rows[-1][1] / (used / ((end - start).total_seconds() / 60))

    def runs_out(self, agent, quota, now, margin_minutes, floor_percent):
        """The reset time to wait for when this AI will be empty before work can be saved, else None."""
        waits = []
        for b in quota.active_buckets(now):
            eta = self.minutes_left(agent, b.window, now)
            soon = eta is not None and eta < margin_minutes \
                and not (b.reset_at and b.reset_at <= now + dt.timedelta(minutes=eta))
            if b.left_percent <= floor_percent or soon:
                waits.append(b.reset_at)
        return waits

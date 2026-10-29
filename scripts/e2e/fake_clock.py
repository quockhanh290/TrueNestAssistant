from datetime import datetime, timezone, timedelta
import time

VN = timezone(timedelta(hours=7))


class FakeClock:
    def __init__(self, value="2026-10-26T07:00:00+07:00"):
        self.current = datetime.fromisoformat(value).astimezone(VN)
        time.time = self.epoch
        try:
            import db.vntime as vntime
            vntime.now = self.now
        except ImportError:
            pass

    def now(self):
        return self.current

    def epoch(self):
        return self.current.timestamp()

    def advance(self, **delta):
        self.current += timedelta(**delta)
        return self.current

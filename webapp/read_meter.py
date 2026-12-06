"""READMETER 06/12: count every signed-in broker GET /api/* per (account, UTC hour); optional soft slow-down.

Counts live in RAM and are written to table read_counts at most every FLUSH_SECONDS (or when the hour changes),
inside the request that crosses the line. Nothing but the count is kept. Defaults: soft limit OFF (0), alert OFF.
"""
import logging
import os
import threading
import time

log = logging.getLogger(__name__)

FLUSH_SECONDS = 60.0
HOUR = 3600
KEEP_SECONDS = 90 * 86400
MAX_DELAY = 3.0

_lock = threading.Lock()
_counts = {}        # (broker_id, hour_start) -> n
_dirty = set()
_last_flush = 0.0
_last_hour = None
_alerted = {}       # broker_id -> time.time() of last message
_alert_times = []


def _env_num(name, default, cast=float):
    try:
        return cast(os.environ.get(name) or default)
    except ValueError:
        return default


def reset():
    global _last_flush, _last_hour
    with _lock:
        _counts.clear()
        _dirty.clear()
        _alerted.clear()
        _alert_times.clear()
        _last_flush, _last_hour = 0.0, None


def _flush_locked(now):
    """Write dirty counts. Caller holds _lock. Never raises."""
    global _last_flush
    try:
        from db import read_counts
        read_counts.save([(b, h, _counts[(b, h)]) for (b, h) in _dirty], prune_before=now - KEEP_SECONDS)
        _dirty.clear()
        for k in [k for k in _counts if k[1] < int(now) // HOUR * HOUR]:
            _counts.pop(k, None)
    except Exception:
        log.warning("read_meter: flush failed", exc_info=True)
    _last_flush = now


def flush(now=None):
    with _lock:
        _flush_locked(time.time() if now is None else now)


def note_read(broker_id, now=None):
    """Count one read; returns this account's reads so far in the current hour. Never raises."""
    global _last_hour
    try:
        now = time.time() if now is None else now
        hour = int(now) // HOUR * HOUR
        key = (broker_id, hour)
        with _lock:
            if key not in _counts:
                from db import read_counts
                _counts[key] = read_counts.get(broker_id, hour)   # a restart in the middle of the hour keeps counting
            _counts[key] += 1
            _dirty.add(key)
            n = _counts[key]
            if now - _last_flush >= FLUSH_SECONDS or (_last_hour is not None and hour != _last_hour):
                _flush_locked(now)
            _last_hour = hour
        return n
    except Exception:
        log.warning("read_meter: count failed", exc_info=True)
        return 0


def soft_limit():
    return _env_num("READ_SOFT_LIMIT_PER_HOUR", 0, int)


def soft_delay():
    return max(0.0, min(MAX_DELAY, _env_num("READ_SOFT_DELAY_SECONDS", 1.5)))


def apply_soft_limit(broker_id, n, exempt=False):
    """Over the limit (when the limit is > 0): make this read slower, never refuse it. Returns seconds slept."""
    limit = soft_limit()
    if exempt or limit <= 0 or n <= limit:
        return 0.0
    delay = soft_delay()
    maybe_alert(broker_id, n, limit)
    if delay > 0:
        time.sleep(delay)
    return delay


# ---- ops hint: OFF by default (READ_ALERT_ENABLED=0). The wording is Khanh's to approve before it is switched on.
ALERT_TEXT = "Cảnh báo đọc nhiều: tài khoản …{tail} đọc {n} lượt trong 1 giờ (ngưỡng {m}); đã làm chậm."   # PROPOSED, not approved
ALERT_PER_ACCOUNT = 3600.0
ALERT_GLOBAL_MAX = 20


def maybe_alert(broker_id, n, limit, now=None):
    """One message per account per hour, 20 per hour overall, through public_rate._send. Returns text or None."""
    if os.environ.get("READ_ALERT_ENABLED", "0") != "1":
        return None
    try:
        import public_rate
        now = time.monotonic() if now is None else now
        with _lock:
            if now - _alerted.get(broker_id, -1e18) < ALERT_PER_ACCOUNT:
                return None
            _alert_times[:] = [t for t in _alert_times if now - t < 3600.0]
            if len(_alert_times) >= ALERT_GLOBAL_MAX:
                return None
            _alerted[broker_id] = now
            _alert_times.append(now)
        text = ALERT_TEXT.format(tail=public_rate.id_tail(broker_id), n=n, m=limit)
        public_rate._send(text)
        return text
    except Exception:
        log.warning("read_meter: alert failed", exc_info=True)
        return None

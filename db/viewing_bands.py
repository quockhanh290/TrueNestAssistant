"""Viewing day + part-of-day rule shared by the public /s/ page and the CB3 renter mini app.

Domain module (R24): imports only the standard library and db.vntime; no HTTP, no Telegram.
The hours and the 4-hour notice live here once; renter_schedule imports them (same values).

A booking from /s/ names a day and a part of the day (band). The broker still picks the exact
hour. A (day, band) is selectable when at least one hour of the band is a valid CB3 slot:
inside the 7-day window starting at the Vietnam date of now, and at least MIN_NOTICE_S away.
"""
import datetime as _dt
import time as _time

from db import vntime

VN = vntime.VN_TZ
VIEW_HOURS = (9, 10, 11, 13, 14, 15, 16, 18, 19)
MIN_NOTICE_S = 4 * 3600
WINDOW_DAYS = 7
BANDS = {"morning": (9, 10, 11), "afternoon": (13, 14, 15, 16), "evening": (18, 19)}
BAND_ORDER = tuple(BANDS)
ALL_DAY = "all_day"
# Broker-facing words (Vietnamese). Public client text lives in webapp/share_text.py (R13).
BAND_WORD_VI = {"morning": "sáng", "afternoon": "chiều", "evening": "tối"}

ERR_INVALID_BAND = "invalid_band"
ERR_INVALID_DATE = "invalid_date"
ERR_OUT_OF_RANGE = "band_out_of_range"
ERR_TOO_SOON = "band_too_soon"


def _stamp(now):
    if now is None:
        return _time.time()
    return now.timestamp() if hasattr(now, "timestamp") else float(now)


def hour_ts(day, hour):
    """Epoch of a Vietnam wall-clock hour on `day`."""
    return _dt.datetime.combine(day, _dt.time(hour), VN).timestamp()


def band_deadline_ts(day, band):
    """Start of the last confirmable hour in a booking band, Vietnam time."""
    if isinstance(day, str):
        day = _dt.date.fromisoformat(day)
    return hour_ts(day, BANDS[band][-1])


def band_start_ts(day, band):
    return hour_ts(day, BANDS[band][0])


def first_valid_hour(day, band, now=None):
    """Earliest hour (int) of the band that is at least MIN_NOTICE_S from now, or None."""
    limit = _stamp(now) + MIN_NOTICE_S
    for hour in BANDS[band]:
        if hour_ts(day, hour) >= limit:
            return hour
    return None


def confirmable_hours(day, band, now=None):
    """Hours ("HH:00") of the band the BROKER may still confirm: not yet passed.

    The 4-hour notice (MIN_NOTICE_S) is a rule for the renter who books; the broker may
    confirm a not-yet-passed hour even when it is less than 4 hours away (10/11 owner decision).
    """
    if band not in BANDS:
        return []
    limit = _stamp(now)
    return [f"{h:02d}:00" for h in BANDS[band] if hour_ts(day, h) >= limit]


def _first_text(day, band, now):
    hour = first_valid_hour(day, band, now)
    return None if hour is None else f"{hour:02d}:00"


def vn_today(now=None):
    return _dt.datetime.fromtimestamp(_stamp(now), VN).date()


def band_choices(now=None, days=WINDOW_DAYS):
    """[{date: 'YYYY-MM-DD', bands: [{band, start_ts, first_hour, ok}]}] from the Vietnam date of now."""
    stamp = _stamp(now)
    first = vn_today(stamp)
    out = []
    for i in range(days):
        day = first + _dt.timedelta(days=i)
        bands = []
        for band in BAND_ORDER:
            first_hour = _first_text(day, band, stamp)
            bands.append({"band": band, "start_ts": band_start_ts(day, band),
                          "first_hour": first_hour, "ok": first_hour is not None})
        out.append({"date": day.isoformat(), "bands": bands})
    return out


def check_band(date_text, band, now=None):
    """(ok, first_hour 'HH:MM' or None, error_code or None) for a requested (day, band)."""
    if not isinstance(band, str) or band not in BANDS:
        return False, None, ERR_INVALID_BAND
    if not isinstance(date_text, str):
        return False, None, ERR_INVALID_DATE
    try:
        day = _dt.date.fromisoformat(date_text)
    except ValueError:
        return False, None, ERR_INVALID_DATE
    stamp = _stamp(now)
    first = vn_today(stamp)
    if day < first or day >= first + _dt.timedelta(days=WINDOW_DAYS):
        return False, None, ERR_OUT_OF_RANGE
    first_hour = _first_text(day, band, stamp)
    if first_hour is None:
        return False, None, ERR_TOO_SOON
    return True, first_hour, None


def slots_for_bands(pairs, now=None):
    """Return every still-bookable hour for valid ``(ISO date, band)`` pairs.

    This is the domain counterpart of ``renter_schedule._grid`` / ``_valid_slots``:
    the seven-day Vietnam window and four-hour notice are evaluated at call time.
    Invalid or expired pairs contribute no slots.
    """
    stamp = _stamp(now)
    slots = set()
    for pair in pairs if isinstance(pairs, (list, tuple)) else ():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            continue
        date_text, band = pair
        ok, _first_hour, _error = check_band(date_text, band, stamp)
        if not ok:
            continue
        day = _dt.date.fromisoformat(date_text)
        limit = stamp + MIN_NOTICE_S
        slots.update(hour_ts(day, hour) for hour in BANDS[band] if hour_ts(day, hour) >= limit)
    return sorted(slots)


def resolve_booking_band(date_text, band_in, now=None):
    """(band, first_hour 'HH:MM' or None, error_code or None) for a booking request.

    /s/ bookings require both a date and a named band. ALL_DAY remains readable for legacy data.
    """
    if band_in not in (None, ""):
        ok, first_hour, code = check_band(date_text, band_in, now)
        if not ok:
            return None, None, code
        return band_in, first_hour, None
    return None, None, "band_required"


def band_line_vi(preferred_band, preferred_from):
    """Broker notice suffix: 'buổi tối (từ 18:00)'; empty for a whole-day or missing band."""
    word = BAND_WORD_VI.get(preferred_band or "")
    if not word:
        return ""
    return f"buổi {word}" + (f" (từ {preferred_from})" if preferred_from else "")

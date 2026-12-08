"""Harness for UX-FIX2 24/11 acceptance. Spec: docs/specs/ux-fix2-2026-11-24.md.

ACCEPTANCE FILE (rule R21): written by the gate before any code. Codex must not edit, rename, skip or
xfail anything in this folder; make the tests pass by changing product code only.

Re-uses tests/acceptance/ux_fix_2026_11_23/ux_harness.py (not edited): real server routes on a local port,
real bot jobs, a fresh temporary SQLite file per test, the shared fake clock (Harness.offset).
"""
import asyncio
import datetime as dt
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_UX = str(_HERE.parent / "ux_fix_2026_11_23")
if _UX not in sys.path:
    sys.path.insert(0, _UX)

from ux_harness import (BAND, BROKER, DAY, HOUR, PHONE, FakeBot, Web, _in_thread, all_buttons,  # noqa: E402,F401
                        callbacks, ctx_with, leaks, listing, prod_attr, q, queue_rows, run_send_tick,
                        set_vn_clock, share_page, to_broker, world)
import db  # noqa: E402,F401

VN = dt.timezone(dt.timedelta(hours=7))
LANGS = ("vi", "en", "ko", "zh", "ru")
STATES = ("pending", "confirmed", "declined", "expired", "cancelled")   # cancelled: Khanh 24/11 Q2-B
STATUS_PATH = "/s/{token}/booking-status"           # spec 1.3: POST, code in the body, never in the URL
FORBIDDEN_KEYS = {"phone", "name", "note", "booking_id", "viewing_id", "client_id", "broker_id", "token"}
SCRIPT = {
    "vi": re.compile(r"[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]", re.I),
    "ko": re.compile(r"[가-힣]"),
    "zh": re.compile(r"[一-鿿]"),
    "ru": re.compile(r"[Ѐ-ӿ]"),
}


def vn_ts(y, m, d, hour, minute=0):
    return dt.datetime(y, m, d, hour, minute, tzinfo=VN).timestamp()


def post_book(token, lid, *, date=DAY, band=BAND, name="Khach Thu", phone=PHONE, lang="vi", drop=()):
    """POST /s/<token>/book like the page does; keys in `drop` are left out of the body."""
    body = {"listing_id": lid, "name": name, "phone": phone, "note": "", "contact_channel": "zalo",
            "preferred_date": date, "band": band, "lang": lang, "consent": True}
    for k in drop:
        body.pop(k, None)
    with Web() as w:
        return w.call("POST", f"/s/{token}/book", body)


def booked(h, *, date=DAY, band=BAND, lid=None, token=None, name="Khach Thu"):
    """A fresh accepted booking. Returns dict(token, lid, code, booking_id, viewing_id, raw)."""
    lid = lid or listing("UXFIX2 Toa A")
    token = token or share_page([lid])
    status, out = post_book(token, lid, date=date, band=band, name=name)
    assert status == 200 and isinstance(out, dict) and out.get("ok"), (status, out)
    return {"token": token, "lid": lid, "code": out.get("booking_code"),
            "booking_id": out.get("booking_id"), "viewing_id": out.get("viewing_id"), "raw": out}


def status_of(token, code, lang="vi", body=None):
    """POST /s/<token>/booking-status. Returns (http status, json body)."""
    payload = {"code": code, "lang": lang} if body is None else body
    with Web() as w:
        return w.call("POST", STATUS_PATH.format(token=token), payload)


def state_of(b, lang="vi"):
    assert b["code"], "POST /s/<token>/book did not return booking_code (spec 1.3)"
    status, out = status_of(b["token"], b["code"], lang)
    assert status == 200 and isinstance(out, dict), (status, str(out)[:300])
    return out


def keys_deep(value):
    out = set()
    if isinstance(value, dict):
        for k, v in value.items():
            out.add(k)
            out |= keys_deep(v)
    elif isinstance(value, list):
        for v in value:
            out |= keys_deep(v)
    return out


def expire(now=None):
    import time
    fn = prod_attr("db.share", "expire_share_bookings")
    return fn(time.time() if now is None else now)


def sends_since(h, since):
    return [m for m in to_broker(h, since) if m["kind"] == "send"]


def drain(h, rounds=3):
    """Run the send queue a few times, 2 s apart (1 message per broker per second)."""
    for _ in range(rounds):
        run_send_tick(h)
        h.move_clock(2)


def run_dispatch(h):
    from renter import feat_renter_dispatch
    ctx = ctx_with(FakeBot(h))
    return _in_thread(lambda: asyncio.run(feat_renter_dispatch.dispatch_tick(ctx)))


def page_scripts(token):
    """Inline script text of GET /s/<token> plus every same-origin <script src> it links."""
    with Web() as w:
        status, html = w.page(token)
        assert status == 200 and isinstance(html, str), status
        parts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S | re.I)
        for src in re.findall(r"<script[^>]*\bsrc=\"([^\"]+)\"", html, re.I):
            if src.startswith("/"):
                st, body = w.call("GET", src)
                if st == 200 and isinstance(body, str):
                    parts.append(body)
    return "\n".join(parts)

"""UX-FIX2 muc 2 (Khanh 24/11/2026): the /s/ form must name a day AND a part of the day.

No more "10:00 tomorrow" when the renter picked nothing, no more whole-day (all_day) bookings from /s/.
The broker confirms with one tap on an hour inside the renter's part of the day.

Spec: docs/specs/ux-fix2-2026-11-24.md section 2. Rule R21: Codex must not edit this file.
Three tests are guards that already pass (marked GUARD): they keep what is right today from breaking.
"""
import pytest

from fix2_harness import DAY, LANGS, SCRIPT, callbacks, listing, post_book, q, share_page, to_broker, world
from ux_harness import deliver


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


def _nothing_written(h):
    assert q(h, "SELECT id FROM share_bookings") == [], "a refused booking was stored"
    assert q(h, "SELECT id FROM viewings") == [], "a refused booking made a viewing"


def _page(h):
    lid = listing("UXFIX2 Toa A")
    return share_page([lid]), lid


def test_no_day_and_no_part_of_day_is_refused(h):
    token, lid = _page(h)
    status, out = post_book(token, lid, drop=("preferred_date", "band"))
    assert status == 400 and out.get("error") == "band_required" and out.get("field") == "band", (status, out)
    _nothing_written(h)


def test_a_day_without_a_part_of_day_is_refused(h):
    """Old all_day booking (Q11) is gone from /s/."""
    token, lid = _page(h)
    status, out = post_book(token, lid, drop=("band",))
    assert status == 400 and out.get("error") == "band_required" and out.get("field") == "band", (status, out)
    _nothing_written(h)


def test_empty_band_string_is_refused_like_a_missing_one(h):
    token, lid = _page(h)
    status, out = post_book(token, lid, band="")
    assert status == 400 and out.get("error") == "band_required", (status, out)
    _nothing_written(h)


def test_whole_day_value_is_refused(h):
    """GUARD: "all_day" sent as a band is already refused (invalid_band); must stay refused."""
    token, lid = _page(h)
    status, out = post_book(token, lid, band="all_day")
    assert status == 400 and out.get("field") == "band", (status, out)
    _nothing_written(h)


def test_part_of_day_without_a_day_is_refused(h):
    """GUARD: already refused today (invalid_date); must stay refused."""
    token, lid = _page(h)
    status, out = post_book(token, lid, drop=("preferred_date",))
    assert status == 400 and out.get("field") in ("band", "date"), (status, out)
    _nothing_written(h)


def test_refusal_message_is_in_the_renter_language(h):
    token, lid = _page(h)
    texts = {}
    for lang in LANGS:
        status, out = post_book(token, lid, drop=("band",), lang=lang)
        assert status == 400 and out.get("error") == "band_required", (lang, out)
        texts[lang] = out.get("message") or ""
    for lang, pattern in SCRIPT.items():
        assert pattern.search(texts[lang]), (lang, texts[lang])
    assert texts["en"].isascii() and texts["en"].strip()
    assert len(set(texts.values())) == len(LANGS)


def test_server_has_no_default_ten_oclock_any_more(h):
    """db.share.pending_viewing_time without a valid (day, band) gives None, never "tomorrow 10:00"."""
    from db import share
    assert share.pending_viewing_time("", band=None) is None
    assert share.pending_viewing_time(DAY, band=None) is None
    assert share.pending_viewing_time(DAY, band="all_day") is None


def test_broker_message_offers_only_hours_inside_the_renter_band(h):
    """GUARD: the booking message has one button per hour of the afternoon (13-16) and no keep-the-time button."""
    token, lid = _page(h)
    status, out = post_book(token, lid)
    assert status == 200 and out.get("ok"), out
    vid = out["viewing_id"]
    deliver(h)
    sent = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(sent) == 1
    datas = callbacks(sent)
    hours = sorted(d.split(":")[2] for d in datas if d.startswith("vw:cfh:"))
    assert hours == ["13", "14", "15", "16"], datas
    assert f"vw:cf:{vid}" not in datas, "a one-tap confirm that keeps a time the renter never chose"

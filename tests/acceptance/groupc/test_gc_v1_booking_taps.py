"""GROUPC item V1: booking a viewing from a client card takes <= 4 taps (Đặt lịch
xem, căn, ngày, giờ), the best-fitting listing comes first, the time is a button.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), real path bot.on_callback:
  - "📅 Đặt lịch xem" (vw:c:<client>, feat_viewings.py:89-102) opens the DATE picker
    ("Đặt lịch cho <b>…</b> — Chọn ngày xem:", 4 days + "➡️ Xem thêm" + "❌ Hủy"),
    then time (feat_viewings.py:193-218), then the listing picker with toggles
    "⬜ Căn 1..3" + "✅ Xong, tiếp tục" (:246-283), then "✅ Xác nhận" (:310-352,
    vw_confirm :387-437) = 6 taps with one listing, 5 without;
  - the picker order (_picker_candidates, :221-243) is the client's viewed listings,
    else db.search_listings(status active, limit 12): newest first, not by fit;
    the fit order already exists: db.matching.client_matches (db/matching.py:509),
    served by GET /api/client/<id>/matches (api2.js:175-178);
  - the mini app form /viewings/new (pages-forms.js:653-) picks listings through the
    shared sheet of forms.js:393-430, which loads API.listings({q, limit: 30}), not
    the client fit order.
Plan V1 (e2e-sim-plan-2026-10-25.md:177). Owner question Q2 (spec section 3) = A is
assumed: one tap on a listing picks it, the time tap saves, the saved message
offers "Hủy lịch"; several listings go through the mini app form.
"""
import datetime as dt

import pytest

import db
from db import vntime
from gc_harness import OWNER, XF, GCHarness, buttons, labels, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _setup(h):
    """LA fits best and is created FIRST, LC is created last (newest)."""
    la = h.listing(building_name="SIM-LA", bedrooms=2, price_vnd=12_000_000)
    lb = h.listing(building_name="SIM-LB", bedrooms=3, district="Hải Châu", price_vnd=20_000_000)
    lc = h.listing(building_name="SIM-LC", bedrooms=1, district="Ngũ Hành Sơn", price_vnd=8_000_000)
    cid = h.client(name="Khách V Một", max_price=13_000_000)
    return la, lb, lc, cid


def _listing_buttons(entry, ids):
    return [b for b in buttons(entry)
            if any(i in (getattr(b, "callback_data", "") or "") for i in ids)]


def _button(entry, pred):
    for b in buttons(entry):
        if pred(b):
            return b
    return None


def test_first_screen_offers_listings_best_fit_first(h):
    la, lb, lc, cid = _setup(h)
    out = to_user(h.tap(OWNER, f"vw:c:{cid}"))
    first = _listing_buttons(out[-1], [la, lb, lc])
    assert first, f"the first screen must offer listings: {out[-1]['text']!r} {labels(out[-1])}"
    assert la in first[0].callback_data, \
        f"best-fit SIM-LA must come first: {[b.text for b in first]}"
    assert len(labels(out[-1])) <= 6


def test_four_taps_book_listing_day_and_time(h):
    la, _lb, _lc, cid = _setup(h)
    s1 = to_user(h.tap(OWNER, f"vw:c:{cid}"))                                   # tap 1
    b = _listing_buttons(s1[-1], [la])
    assert b, f"no SIM-LA button after Đặt lịch xem: {labels(s1[-1])}"
    s2 = to_user(h.tap(OWNER, b[0].callback_data))                              # tap 2
    day = _button(s2[-1], lambda x: (x.text or "").startswith("Ngày mai"))
    assert day is not None, f"no 'Ngày mai' after picking the listing: {labels(s2[-1])}"
    s3 = to_user(h.tap(OWNER, day.callback_data))                               # tap 3
    ten = _button(s3[-1], lambda x: (x.text or "").strip() == "10:00")
    assert ten is not None, f"no 10:00 button: {labels(s3[-1])}"
    s4 = to_user(h.tap(OWNER, ten.callback_data))                               # tap 4
    rows = db.list_viewings(OWNER) if hasattr(db, "list_viewings") else []
    from db import viewings as viewing_rules
    up = viewing_rules.viewings_overview(OWNER)["upcoming"]
    assert len(up) == 1, f"the 4th tap must save the viewing, found {len(up)}: {s4[-1]['text']!r}"
    v = up[0]
    want = dt.datetime.combine(vntime.today() + dt.timedelta(days=1), dt.time(10),
                               tzinfo=vntime.VN_TZ)
    assert int(v["scheduled_at"]) == int(want.timestamp())
    assert list(v.get("listing_ids") or [v.get("listing_id")]) == [la]
    assert v.get("client_id") == cid and v.get("status") == "scheduled"
    datas = [getattr(x, "callback_data", "") or "" for x in buttons(s4[-1])]
    assert any(d.startswith("vw:del:") for d in datas), \
        f"the saved message must offer 'Hủy lịch': {labels(s4[-1])}"


def test_booking_without_listing_also_takes_four_taps(h):
    _la, _lb, _lc, cid = _setup(h)
    s1 = to_user(h.tap(OWNER, f"vw:c:{cid}"))
    none = _button(s1[-1], lambda x: "không gắn căn" in (x.text or "").lower())
    assert none is not None, f"no 'Không gắn căn' on the first screen: {labels(s1[-1])}"
    s2 = to_user(h.tap(OWNER, none.callback_data))
    day = _button(s2[-1], lambda x: (x.text or "").startswith("Ngày mai"))
    s3 = to_user(h.tap(OWNER, day.callback_data))
    ten = _button(s3[-1], lambda x: (x.text or "").strip() == "10:00")
    h.tap(OWNER, ten.callback_data)
    from db import viewings as viewing_rules
    up = viewing_rules.viewings_overview(OWNER)["upcoming"]
    assert len(up) == 1 and not (up[0].get("listing_ids") or []), up


def test_bot_listing_order_equals_the_server_fit_order(h):
    """Bot = mini app: the bot order is the order of GET /api/client/<id>/matches."""
    la, lb, lc, cid = _setup(h)
    status, body = h.web("GET", f"/api/client/{cid}/matches")
    assert status == 200, body
    server = [it.get("id") or (it.get("listing") or {}).get("id") for it in body["items"]]
    out = to_user(h.tap(OWNER, f"vw:c:{cid}"))
    bot_ids = [i for b in _listing_buttons(out[-1], [la, lb, lc])
               for i in (la, lb, lc) if i in b.callback_data]
    server_fit = [i for i in server if i in (la, lb, lc)]
    assert bot_ids[:min(3, len(server_fit))] == server_fit[:3], \
        f"bot {bot_ids} vs server fit {server_fit}"
    assert all(i not in server_fit for i in bot_ids[min(3, len(server_fit)):]), \
        f"fit listing repeated after the first screen: {bot_ids} vs {server_fit}"


def test_mini_app_listing_sheet_puts_the_best_fit_first(h):
    """Real form in node: /viewings/new with the client chosen, "Thêm căn" opens the
    sheet; its first row is SIM-LA (the server fit order), not the newest SIM-LC."""
    la, _lb, lc, cid = _setup(h)
    res = h.run_page("/viewings/new", {"client_id": cid, "client_label": "Khách V Một"},
                     [{"click": "Thêm căn"}])
    html = res["snapshots"][-1]["html"]
    assert "data-id=" in html, f"the listing sheet did not open: {html[-600:]}"
    first = html.index('data-id="')
    first_id = html[first + 9: html.index('"', first + 9)]
    assert first_id == la, f"first row {first_id}, want SIM-LA {la} (newest is {lc})"


def test_mini_app_form_saves_a_viewing_with_the_same_row(h):
    """Control (green on main): POST /api/viewings writes the row the bot writes."""
    la, _lb, _lc, cid = _setup(h)
    day = (vntime.today() + dt.timedelta(days=1)).isoformat()
    status, body = h.web("POST", "/api/viewings",
                         {"client_id": cid, "listing_ids": [la], "date": day, "time": "10:00"})
    assert status in (200, 201), body
    from db import viewings as viewing_rules
    up = viewing_rules.viewings_overview(OWNER)["upcoming"]
    assert len(up) == 1 and up[0].get("status") == "scheduled"

"""VIEWINGTIME lượt 1 — acceptance (Opus, 03/12/2026). Rule R21: Codex must not edit this file.

Spec: docs/spec/viewing-time-renter-2026-12-03.md §1 (việc 1, 3, 6 — broker side, nothing in renter/).
Measured on main a4eead1b (rule R8):
  - webapp/api_clients_deals.py:683-713 _viewing_item gives listing_titles + street only: no price, no photo,
    no contact channel, no copy-ready text;
  - db/viewings.py:185-225 format_share_booking_lines: the home line is the display name only (no price, no street);
  - broker_clients/feat_viewings.py:722-737 after the broker picks the hour: no copy button.
Meaning, not sentences (G10): the copy in docs/spec/viewing-time-copy-2026-12-03.md is still CHỜ DUYỆT, so these
tests check values (price "9,5tr", street, HH:MM, dd/mm, channel name, link host), never whole sentences.
Bot = web: the copy text is checked through the bot button and through the mini app API.
"""
import datetime as dt
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "groupb"))
from gb_harness import OWNER, Harness, buttons, to_user  # noqa: E402

import db  # noqa: E402
from db import vntime  # noqa: E402

VN = vntime.VN_TZ
_REAL_TIME = time.time
STREET = "Ngô Quyền"
BUILDING = "Toà Buổi"
PRICE = "9,5tr"                     # money.price_text of FULL_PARSED price_vnd 9_500_000
PHOTO = "/media/listings/vt1.jpg"
PHONE = "0911222333"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    clock = {"t": _REAL_TIME()}
    monkeypatch.setattr(time, "time", lambda: clock["t"])
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock["t"], VN))
    harness.clock = clock
    clock["t"] = dt.datetime(2026, 12, 3, 8, 0, tzinfo=VN).timestamp()
    harness.lid = harness.listing(photos=0, building_name=BUILDING, street=STREET)
    db.add_photo_url(harness.lid, PHOTO)
    harness.token = db.create_share_page(OWNER, [harness.lid], lang="vi")
    yield harness
    harness.close()


def book(h, date="2026-12-05", band="evening", channel="zalo", listing_id=None, token=None):
    import share
    share._rate_hits.clear()
    body = {"listing_id": listing_id or h.lid, "name": "Khách Giờ", "phone": PHONE, "lang": "vi",
            "preferred_date": date, "band": band, "contact_channel": channel, "consent": True}
    status, res = h.web("POST", f"/s/{token or h.token}/book", body)
    assert status == 200 and isinstance(res, dict) and res.get("ok"), (status, res)
    return res["viewing_id"]


def api_item(h, vid):
    status, body = h.web("GET", "/api/viewings?scope=all")
    assert status == 200, body
    items = [v for v in body["viewings"] if v["id"] == vid]
    assert len(items) == 1, body
    return items[0]


def booking_notice(h):
    import asyncio
    cursor = len(h.outbox)
    h.flush_outbox()
    from renter import feat_renter_dispatch      # the sender only; this round does not change it
    asyncio.run(feat_renter_dispatch.send_tick(h.ctx(0)))
    found = [e for e in to_user(h.outbox[cursor:]) if "Khách vừa đặt lịch xem" in (e.get("text") or "")]
    assert len(found) == 1, [e.get("text") for e in to_user(h.outbox)]
    return found[0]


def copy_buttons(entry):
    return [b for b in buttons(entry) if getattr(b, "copy_text", None) is not None]


# ---------------------------------------------------------------- việc 1: căn đầy đủ trong lịch MG
def test_api_viewing_item_carries_home_price_address_and_thumb(h):
    vid = book(h)
    homes = api_item(h, vid).get("homes")
    assert isinstance(homes, list) and len(homes) == 1, homes
    home = homes[0]
    assert home.get("id") == h.lid
    assert BUILDING in (home.get("title") or "")
    assert home.get("price") == PRICE, home
    assert STREET in (home.get("address_short") or "") and "Sơn Trà" in home["address_short"], home
    assert home.get("thumb") and "vt1" in home["thumb"], home


def test_home_without_photo_has_empty_thumb_not_missing_key(h):
    bare = h.listing(photos=0, building_name="Toà Trống", street="Hồ Nghinh")
    token = db.create_share_page(OWNER, [bare], lang="vi")
    vid = book(h, listing_id=bare, token=token)
    homes = api_item(h, vid).get("homes")
    assert isinstance(homes, list) and len(homes) == 1, homes
    assert "thumb" in homes[0] and not homes[0]["thumb"], homes


def test_broker_booking_notice_shows_price_and_street(h):
    book(h)
    text = booking_notice(h).get("text") or ""
    assert PRICE in text, text
    assert STREET in text, text


# ---------------------------------------------------------------- việc 6: kênh khách chọn
def test_pending_item_shows_channel_but_no_link_and_no_copy_text(h):
    vid = book(h, channel="zalo")
    item = api_item(h, vid)
    assert item.get("contact_channel") == "zalo", item
    assert "contact_link" in item and item["contact_link"] is None, item      # number opens only after confirm
    assert "time_notice_text" in item and item["time_notice_text"] is None, item   # no time fixed yet


def test_broker_made_viewing_has_no_channel(h):
    at = dt.datetime(2026, 12, 6, 10, 0, tzinfo=VN).timestamp()
    vid = db.create_viewing(OWNER, client_name="Khách Tự Đặt", listing_id=h.lid, scheduled_at=at,
                            status="scheduled")
    item = api_item(h, vid)
    assert "contact_channel" in item and item["contact_channel"] is None, item


# ---------------------------------------------------------------- việc 3 (+6c): tin chép báo giờ
def test_confirm_in_api_gives_copy_text_with_time_home_address_and_channel_link(h):
    vid = book(h, channel="zalo")
    status, body = h.web("POST", f"/api/viewing/{vid}/confirm", {"time": "19:00"})
    assert status == 200 and body.get("status") == "scheduled", body
    item = api_item(h, vid)
    text = item.get("time_notice_text") or ""
    assert "19:00" in text and "05/12" in text, text            # Vietnam wall clock, Sat 05/12
    assert BUILDING in text and STREET in text, text
    assert len(text) <= 256, len(text)                           # Telegram copy_text limit
    assert (item.get("contact_link") or "").startswith("https://zalo.me/"), item
    assert (body.get("viewing") or {}).get("time_notice_text") == text, body   # write reply = list item


def test_reschedule_rewrites_copy_text_with_new_time(h):
    vid = book(h)
    status, body = h.web("POST", f"/api/viewing/{vid}/confirm", {"time": "18:00"})
    assert status == 200, body
    status, body = h.web("POST", f"/api/viewing/{vid}/reschedule", {"date": "2026-12-06", "time": "10:00"})
    assert status == 200, body
    text = api_item(h, vid).get("time_notice_text") or ""
    assert "10:00" in text and "06/12" in text, text
    assert "18:00" not in text and "05/12" not in text, text


def test_bot_hour_tap_gives_copy_button_naming_channel(h):
    vid = book(h, channel="zalo")
    entry = booking_notice(h)
    hour = [b for b in buttons(entry) if getattr(b, "callback_data", None) and "18:00" in (b.text or "")]
    assert len(hour) == 1, [b.text for b in buttons(entry)]
    cursor = len(h.outbox)
    h.tap(OWNER, hour[0].callback_data)
    assert db.get_viewing(vid)["status"] == "scheduled"
    edits = [e for e in to_user(h.outbox[cursor:]) if e.get("kind") == "edit"]
    assert edits, h.outbox[cursor:]
    last = edits[-1]
    assert PRICE in (last.get("text") or "") and STREET in last["text"], last.get("text")
    copies = copy_buttons(last)
    assert len(copies) == 1, [b.text for b in buttons(last)]
    copied = copies[0].copy_text.text
    assert "18:00" in copied and "05/12" in copied and STREET in copied, copied
    assert "Zalo" in (copies[0].text or ""), copies[0].text          # 6c: paste into the channel the renter chose
    api_text = api_item(h, vid).get("time_notice_text")
    assert copied == api_text, (copied, api_text)                    # bot = web

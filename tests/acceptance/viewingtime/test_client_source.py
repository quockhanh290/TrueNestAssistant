"""VIEWINGTIME việc 7 — acceptance (Opus, 03/12/2026). Rule R21: Codex must not edit this file.

Spec: docs/spec/viewing-time-renter-2026-12-03.md §6 (client source, "Thêm nhu cầu" instead of an empty
cross-broker post, prefill from the booked home, similar homes from the broker's own stock).
Measured on main a4eead1b (rule R8):
  - db/share.py:517 creates the booking client with name + phone only; db/clients.py:21 create_client has no source;
  - webapp/api_clients_deals.py:294-299 always fills `xbroker` from db/xbroker.py:295 entry_state, which looks at
    match_count only, so a client with no criteria gets the "Đăng tìm liên môi giới" entry
    (webapp/static/v3/pages-clients.js:136-138) while post_xbroker_request (db/xbroker.py:226-228) refuses it;
  - no "homes like this one" function exists (grep similar in db/: only photo_similarity.pair_score).
Meaning, not sentences (G10): only field values are checked; the labels are CHỜ DUYỆT.
"""
import datetime as dt
import sqlite3
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402
from core import config  # noqa: E402
from db import vntime  # noqa: E402

VN = vntime.VN_TZ
_REAL_TIME = time.time
PRICE = 9_500_000                    # FULL_PARSED price_vnd


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    clock = {"t": dt.datetime(2026, 12, 3, 8, 0, tzinfo=VN).timestamp()}
    monkeypatch.setattr(time, "time", lambda: clock["t"])
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock["t"], VN))
    harness.lid = harness.listing(building_name="Toà Đặt", street="Ngô Quyền")
    harness.like = harness.listing(building_name="Toà Giống", street="Hồ Nghinh", price_vnd=10_000_000)
    harness.unlike = harness.listing(building_name="Toà Khác", street="Bạch Đằng", district="Hải Châu",
                                     price_vnd=30_000_000, bedrooms=4, property_type="villa")
    harness.token = db.create_share_page(OWNER, [harness.lid], lang="vi")
    yield harness
    harness.close()


def booked_client(h, phone="0911222333"):
    import share
    share._rate_hits.clear()
    status, res = h.web("POST", f"/s/{h.token}/book", {
        "listing_id": h.lid, "name": "Khách Đặt", "phone": phone, "lang": "vi",
        "preferred_date": "2026-12-05", "band": "evening", "contact_channel": "zalo"})
    assert status == 200 and res.get("ok"), (status, res)
    cid = db.get_viewing(res["viewing_id"])["client_id"]
    assert cid
    return cid


def client_api(h, cid):
    status, body = h.web("GET", f"/api/client/{cid}")
    assert status == 200, body
    return body


# ---------------------------------------------------------------- 7a: nguồn khách
def test_booking_client_records_source_and_booked_home(h):
    cid = booked_client(h)
    body = client_api(h, cid)
    assert body.get("source") == "share_booking", body.get("source")
    assert body.get("source_listing_id") == h.lid, body
    assert "Toà Đặt" in (body.get("source_listing_title") or ""), body
    status, listing = h.web("GET", "/api/clients")
    assert status == 200, listing
    rows = [c for c in (listing.get("clients") if isinstance(listing, dict) else listing) if c["id"] == cid]
    assert rows and rows[0].get("source") == "share_booking", rows


def test_client_typed_by_broker_is_manual(h):
    cid = db.create_client(OWNER, name="Khách Tự Nhập", phone="0933444555",
                           requirements={"district": "Sơn Trà", "max_price": 12_000_000})
    assert client_api(h, cid).get("source") == "manual"


def test_old_booking_client_is_back_filled_from_share_bookings(h):
    """A client made before the column existed: the migration derives share_booking from share_bookings."""
    cid = booked_client(h)
    with sqlite3.connect(config.DB_PATH) as conn:
        conn.execute("UPDATE clients SET source=NULL, source_listing_id=NULL WHERE id=?", (cid,))
    db.init_db()                                             # migrations are idempotent and run at start
    body = client_api(h, cid)
    assert body.get("source") == "share_booking" and body.get("source_listing_id") == h.lid, body


def test_second_booking_by_known_client_keeps_first_source(h):
    cid = db.create_client(OWNER, name="Khách Quen", phone="0944555666",
                           requirements={"district": "Sơn Trà", "max_price": 12_000_000})
    again = booked_client(h, phone="0944555666")
    if again != cid:
        pytest.skip("this phone did not resolve to the known client (resolution rule, not this spec)")
    assert client_api(h, cid).get("source") == "manual"


# ---------------------------------------------------------------- 7b: không đăng tìm khi chưa có nhu cầu
def test_client_without_criteria_gets_add_needs_not_xbroker_entry(h):
    body = client_api(h, booked_client(h))
    assert body.get("xbroker") is None, body.get("xbroker")
    assert body.get("needs_requirements") is True, body


def test_client_with_criteria_keeps_xbroker_entry(h):
    cid = db.create_client(OWNER, name="Khách Có Nhu Cầu", phone="0955666777",
                           requirements={"district": "Hải Châu", "max_price": 5_000_000, "bedrooms": 3})
    body = client_api(h, cid)
    assert body.get("needs_requirements") is False, body
    assert body.get("xbroker") is not None, body       # regression guard: the entry stays for real requests


def test_server_refuses_empty_xbroker_post(h):
    """Guard (already true on a4eead1b): the server never posts an empty request."""
    cid = booked_client(h)
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {})
    assert status >= 400 or body.get("ok") is False, (status, body)
    assert not db.xbroker.request_ids()


# ---------------------------------------------------------------- 7c: điền sẵn từ căn đã đặt
def test_add_needs_prefill_comes_from_booked_home_and_is_not_saved(h):
    cid = booked_client(h)
    pre = client_api(h, cid).get("requirement_prefill")
    assert isinstance(pre, dict), pre
    assert pre.get("district") == "Sơn Trà" and pre.get("property_type") == "apartment", pre
    assert pre.get("bedrooms") == 2, pre
    assert pre.get("budget_min") is not None and pre.get("budget_max") is not None, pre
    assert pre["budget_min"] < PRICE < pre["budget_max"], pre
    stored = db.get_client(cid)
    assert stored.get("district") in (None, "") and stored.get("budget_max") is None, stored   # broker saves it


# ---------------------------------------------------------------- 7d: căn tương tự trong kho của chính môi giới
def test_similar_homes_from_own_stock_for_client_without_criteria(h):
    body = client_api(h, booked_client(h))
    similar = body.get("similar_listings")
    assert isinstance(similar, list), body.get("similar_listings")
    ids = [s.get("id") for s in similar]
    assert h.like in ids, ids
    assert h.lid not in ids, ids               # never the home already booked
    assert h.unlike not in ids, ids            # other district, 3x price, villa
    assert len(ids) <= 5, ids


def test_no_similar_block_once_client_has_criteria(h):
    cid = db.create_client(OWNER, name="Khách Có Nhu Cầu", phone="0955666777",
                           requirements={"district": "Sơn Trà", "max_price": 12_000_000})
    assert not client_api(h, cid).get("similar_listings")    # the normal Căn hợp screen takes over

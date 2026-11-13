"""B4PICK acceptance (owner decisions 29/10, sim S10 + V1).

One order for every listing picker (send to client, record a deal, book a viewing; bot and
mini app): listings this client has viewed or been sent first (most recent first), then the
listings that match the client in match order, then the rest newest first. Each screen keeps
its own filter (sendable / active / usable) but never reorders.

Two picker rows with the same display name are told apart by price; same price -> area;
still the same -> "đăng dd/mm". Never the unit number.

Measured 29/10: deal bot = 3 newest active; deal web = created_at with sent-first;
send web = fit + sent-first, send bot = fit only; same-building rows looked identical.
"""
import calendar
import pathlib
import sqlite3
import sys
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness, buttons  # noqa: E402

import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _age(h, lid, days):
    con = sqlite3.connect(h.db_path)
    con.execute("UPDATE tg_listings SET created_at = ? WHERE id = ?",
                (int(time.time()) - days * 86400, lid))
    con.commit()
    con.close()


@pytest.fixture
def world(h):
    """Client: 2PN Sơn Trà <= 12tr. Listings created oldest -> newest."""
    cid = h.client()
    seen = h.listing(building_name="Seen Tower", district="Hải Châu", bedrooms=3,
                     price_vnd=25_000_000)                      # poor match, but viewed
    fit_a = h.listing(building_name="Fit A", price_vnd=11_000_000)
    fit_b = h.listing(building_name="Fit B", price_vnd=9_000_000)
    other_old = h.listing(building_name="Other Old", district="Cẩm Lệ", bedrooms=1,
                          price_vnd=30_000_000)
    other_new = h.listing(building_name="Other New", district="Thanh Khê", bedrooms=4,
                          price_vnd=40_000_000)
    for lid, days in ((seen, 9), (fit_a, 8), (fit_b, 7), (other_old, 6), (other_new, 1)):
        _age(h, lid, days)
    h.viewing(cid, seen)
    from db import matching
    fit_order = [it["listing"]["id"] for it in matching.client_matches(
        OWNER, db.get_client(cid), include_stale=True, limit=None)["items"]]
    want = [seen] + [x for x in fit_order if x != seen]
    want += [x for x in (other_new, other_old) if x not in want]
    h.b4 = {"seen": seen, "fit_a": fit_a, "fit_b": fit_b,
            "other_old": other_old, "other_new": other_new}
    return cid, want


def _keep(order, ids):
    ids = set(ids)
    return [x for x in order if x in ids]


def test_world_has_fits_and_others(h, world):
    _, want = world
    ids = h.b4
    assert want[0] == ids["seen"] and set(want[1:3]) == {ids["fit_a"], ids["fit_b"]}
    assert want[3:] == [ids["other_new"], ids["other_old"]]


def test_shared_order_function(h, world):
    from db import send_rules
    cid, want = world
    assert send_rules.picker_listing_ids(OWNER, cid) == want


def test_send_picker_web(h, world):
    cid, want = world
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}")
    assert status == 200, body
    got = [i["id"] for i in body["items"]]
    assert got == want


def test_deal_picker_web(h, world):
    cid, want = world
    status, body = h.web("GET", f"/api/listings?client_id={cid}&limit=30")
    assert status == 200, body
    got = [i["id"] for i in body["items"]]
    assert got == want


def test_viewing_picker_web(h, world):
    cid, want = world
    status, body = h.web("GET", f"/api/client/{cid}/viewing-listings")
    assert status == 200, body
    got = [i["id"] for i in body["items"]]
    assert got == want


def test_viewing_picker_bot(h, world):
    from broker_clients import feat_viewings
    cid, want = world
    got = [l["id"] for l in feat_viewings._picker_candidates(OWNER, {"client_id": cid})]
    assert got and got == _keep(want, got) and got[0] == want[0]


def test_deal_picker_bot(h, world):
    cid, want = world
    out = h.tap(OWNER, f"deal:mc:{cid}")
    ids = [b.callback_data.split(":", 2)[2] for e in out for b in buttons(e)
           if (b.callback_data or "").startswith("deal:ml:") and b.callback_data != "deal:ml:none"]
    assert ids == want[:3], out


def test_send_picker_bot_puts_seen_first(h, world):
    from broker_clients import feat_sendclient
    cid, want = world
    rows, _suggested = feat_sendclient._candidates(OWNER, cid)
    got = [l["id"] for l in rows]
    assert got and got == _keep(want, got) and got[0] == want[0]


# --- labels -----------------------------------------------------------------------

def _row(lid, price, area, created):
    return {"id": lid, "created_at": created,
            "parsed": {"building_name": "Monarchy", "bedrooms": 2, "property_type": "apartment",
                       "price_vnd": price, "area_m2": area}}


def test_labels_differ_by_price_then_area_then_date():
    from db import listing_rules
    day = 86400
    t0 = calendar.timegm((2026, 10, 12, 5, 0, 0, 0, 0, 0))     # 12:00 Vietnam time
    rows = [_row("a", 12_000_000, 60, t0), _row("b", 14_000_000, 60, t0),
            _row("c", 12_000_000, 75, t0), _row("d", 12_000_000, 60, t0 + 3 * day)]
    labels = listing_rules.picker_labels(rows)
    assert len(set(labels.values())) == 4, labels
    assert all("Monarchy" in v for v in labels.values())
    assert "14" in labels["b"]
    assert "75" in labels["c"]
    assert "15/10" in labels["d"]


def test_unique_name_keeps_plain_label():
    from db import listing_rules
    rows = [_row("a", 12_000_000, 60, 0),
            {"id": "z", "created_at": 0, "parsed": {"building_name": "Hiyori", "bedrooms": 1}}]
    labels = listing_rules.picker_labels(rows)
    assert "đăng" not in labels["z"] and "Hiyori" in labels["z"]


def test_bot_deal_buttons_tell_same_building_apart(h):
    cid = h.client()
    a = h.listing(building_name="Monarchy", price_vnd=11_000_000, area_m2=60.0)
    b = h.listing(building_name="Monarchy", price_vnd=11_000_000, area_m2=72.0)
    out = h.tap(OWNER, f"deal:mc:{cid}")
    texts = [bt.text for e in out for bt in buttons(e)
             if (bt.callback_data or "") in (f"deal:ml:{a}", f"deal:ml:{b}")]
    assert len(texts) == 2 and texts[0] != texts[1], texts


# --- edge cases (Sonnet review 29/10) ----------------------------------------------

def test_cancelled_viewing_is_not_seen(h, world):
    from db import send_rules
    cid, _ = world
    ids = h.b4
    con = sqlite3.connect(h.db_path)
    con.execute("UPDATE viewings SET status = 'cancelled' WHERE client_id = ?", (cid,))
    con.commit()
    con.close()
    got = send_rules.picker_listing_ids(OWNER, cid)
    assert set(got[:2]) == {ids["fit_a"], ids["fit_b"]}
    assert got.index(ids["seen"]) > got.index(ids["other_new"])


def test_future_viewing_counts_as_seen(h):
    from db import send_rules
    cid = h.client()
    far = h.listing(building_name="Far", district="Cẩm Lệ", bedrooms=4, price_vnd=50_000_000)
    h.listing(building_name="Fit", price_vnd=10_000_000)
    h.viewing(cid, far, hours_ago=-48)
    assert send_rules.picker_listing_ids(OWNER, cid)[0] == far


def test_sent_listing_is_seen_and_latest_contact_first(h, world):
    from db import send_rules
    cid, _ = world
    ids = h.b4
    db.record_sent_listings(cid, [ids["other_old"]], broker_id=OWNER)   # sent now; viewing was 2h ago
    got = send_rules.picker_listing_ids(OWNER, cid)
    assert got[:2] == [ids["other_old"], ids["seen"]]
    assert set(got[2:4]) == {ids["fit_a"], ids["fit_b"]}


def test_no_client_is_newest_first(h, world):
    from db import send_rules
    ids = h.b4
    assert send_rules.picker_listing_ids(OWNER, None) == [
        ids["other_new"], ids["other_old"], ids["fit_b"], ids["fit_a"], ids["seen"]]


def test_deleted_and_foreign_listings_never_listed(h, world):
    from db import send_rules
    cid, want = world
    gone = h.listing(building_name="Gone", status="deleted")
    h.broker(7702)
    foreign = h.listing(uid=7702, building_name="Foreign")
    got = send_rules.picker_listing_ids(OWNER, cid)
    assert gone not in got and foreign not in got
    assert got == want


def test_api_titles_tell_same_building_apart(h):
    cid = h.client()
    a = h.listing(building_name="Monarchy", price_vnd=11_000_000, area_m2=60.0)
    b = h.listing(building_name="Monarchy", price_vnd=11_000_000, area_m2=72.0)
    for path in (f"/api/send/listings?client_id={cid}", f"/api/listings?client_id={cid}&limit=30"):
        status, body = h.web("GET", path)
        assert status == 200, body
        titles = {i["id"]: i.get("title") for i in body["items"] if i["id"] in (a, b)}
        assert len(titles) == 2 and titles[a] != titles[b], (path, titles)
        assert "60" in titles[a] and "72" in titles[b], (path, titles)

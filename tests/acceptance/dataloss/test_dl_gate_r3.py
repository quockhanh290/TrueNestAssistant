"""DATALOSS gate round 3 (closing gate): pins for the four defects and the two
light fixes of D:\\TrueNest\\TrueNestCodex85\\_fix_dataloss_r4.md, items 1-6,
measured by the gate probes (scratchpad probe2: test_p1/p2/p3/p5).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Two kinds of test (written against main, which has no DATALOSS code):
  - XF: behaviour main lacks; red on main by AssertionError, strict xfail.
  - control (no XF): behaviour main ALREADY has and the round-3 lane broke
    (a regression, rule R25).  Green on main, must stay green:
      item 1 clearing the electricity price of a 3500 listing in the real
             edit form saves; a water price written as text ("theo đồng hồ")
             is no false 409, in the form or on the API;
      item 2 a Nháp listing with no price takes a price from the edit form;
      item 3 after a confirmed delete the photo grid is drawn again, and a
             second x at position 1 deletes the photo shown there;
      item 5 a listing stored "fully_furnished" saves when the form sends
             the expected value "full".
Owner decisions: Q6 (25/10) Today = urgent, then no-show (newest no-show
first, fix item 4), then silent clients oldest first; 19/10 deleting the last
photo keeps the status, the listing is only hidden from sending.
"""
import re
import sqlite3
import time
from contextlib import closing

import pytest

import db
from media import listing_photos
from listings import write_core
from dl_harness import OWNER, FULL_PARSED, Harness, buttons, photo_total, stored, to_user
from test_dl_gate_r1 import last_html, puts_of, run_page

SAVED = "Đã lưu thay đổi"
CONFLICT = "Căn đã được sửa ở nơi khác"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _blank(value):
    return value is None or value == ""


def _legacy(h, lid, **over):
    """Old rows hold values today's writer refuses (text water price,
    "fully_furnished"): write them into parsed directly, as the probe did."""
    import json
    with closing(sqlite3.connect(h.db_path)) as conn:
        row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?", (lid,)).fetchone()
        parsed = json.loads(row[0])
        parsed.update(over)
        conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                     (json.dumps(parsed, ensure_ascii=False), lid))
        conn.commit()
    for k, v in over.items():
        assert stored(lid).get(k) == v, f"setup: {k} not stored as {v!r}"
    return lid


def _save_form(h, lid, typed):
    steps = [{"type": {"name": n, "value": v}} for n, v in typed] + [{"click": "Lưu thay đổi"}]
    res = run_page(h, "/listings/:id/edit", {"id": lid}, steps)
    assert puts_of(res), f"setup: the form sent no PUT ({res['clicked']})"
    return res


def _assert_saved_page(res, what):
    html = last_html(res)
    assert CONFLICT not in html, f"{what}: false conflict strip on an untouched listing: {html[-300:]}"
    assert SAVED in html, f"{what}: no '{SAVED}' card: {html[-300:]}"


# ================================================ item 1: electricity / water

def test_edit_form_clearing_electricity_price_of_3500_listing_saves_it_empty(h):
    lid = h.listing(electricity_price=3500)
    res = _save_form(h, lid, [("electricity_price", "")])
    _assert_saved_page(res, "clear electricity")
    assert _blank(stored(lid).get("electricity_price")), (
        f"electricity price not cleared: {stored(lid).get('electricity_price')!r}")


@pytest.mark.parametrize("expected", [3500, "3500", 3500.0, "3500.0"],
                         ids=["int", "text", "float", "float_text"])
def test_clearing_electricity_price_with_expected_3500_in_any_number_form_saves(h, expected):
    lid = h.listing(electricity_price=3500)
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"electricity_price": ""}, "expected": {"electricity_price": expected}})
    assert status == 200, f"expected {expected!r} vs stored 3500 refused: {status} {str(body)[:200]}"
    assert _blank(stored(lid).get("electricity_price"))


def test_electricity_price_changed_by_bot_after_load_still_conflicts(h):
    lid = h.listing(electricity_price=3500)
    db.update_listing_field(lid, "electricity_price", 4000, changed_by="bot")
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"electricity_price": 3800}, "expected": {"electricity_price": 3500}})
    assert status == 409, f"a real conflict on electricity_price was saved: {status} {str(body)[:200]}"
    assert float(stored(lid)["electricity_price"]) == 4000


def test_edit_form_on_listing_with_text_water_price_saves_and_keeps_the_text(h):
    lid = _legacy(h, h.listing(electricity_price=3500), water_price="theo đồng hồ")
    res = _save_form(h, lid, [("electricity_price", "4000")])
    _assert_saved_page(res, "text water price untouched")
    row = stored(lid)
    assert float(row["electricity_price"]) == 4000
    assert row.get("water_price") == "theo đồng hồ", f"water text lost: {row.get('water_price')!r}"


def test_edit_form_changing_text_water_price_to_a_number_is_no_false_conflict(h):
    lid = _legacy(h, h.listing(), water_price="theo đồng hồ")
    res = _save_form(h, lid, [("water_price", "100000")])
    _assert_saved_page(res, "water text -> number")
    assert float(stored(lid)["water_price"]) == 100000


def test_text_water_price_as_expected_matches_the_stored_text(h):
    lid = _legacy(h, h.listing(), water_price="theo đồng hồ")
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"water_price": 100000}, "expected": {"water_price": "theo đồng hồ"}})
    assert status == 200, f"text water price gave a false conflict: {status} {str(body)[:200]}"
    assert float(stored(lid)["water_price"]) == 100000


# ======================================= item 2: Nháp listing without price

def _draft_no_price(h):
    lid = h.listing(status="draft", price_vnd=None)
    assert db.get_listing(lid)["status"] == "draft"
    assert _blank(stored(lid).get("price_vnd")), "setup: price not empty"
    return lid


def test_edit_form_gives_a_price_to_draft_listing_without_price(h):
    lid = _draft_no_price(h)
    res = _save_form(h, lid, [("price_vnd", "9.5")])
    _assert_saved_page(res, "draft price")
    assert stored(lid)["price_vnd"] == 9_500_000, f"price not saved: {stored(lid).get('price_vnd')!r}"


@pytest.mark.parametrize("expected", [None, "", "null"], ids=["null", "blank", "null_text"])
def test_empty_expected_price_matches_empty_stored_price(h, expected):
    lid = _draft_no_price(h)
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"price_vnd": 9_500_000}, "expected": {"price_vnd": expected}})
    assert status == 200, f"expected {expected!r} vs empty stored price refused: {status} {str(body)[:200]}"
    assert stored(lid)["price_vnd"] == 9_500_000


# ============================================ item 3: mini app photo grid

URLS = [f"https://example.com/dl-gate-r3-{n}.jpg" for n in ("a", "b", "c")]
IMG_SRC = re.compile(r'<img[^>]*src="([^"]*)"')


def _listing_with_web_photos(h):
    entries = []
    for url in URLS:
        entries = listing_photos.add_entry(entries, web_url=url)
    lid = db.create_listing(OWNER, status="submitted", parsed=dict(FULL_PARSED),
                            raw_text="Cho thuê căn hộ " + "x" * 60, photos=entries,
                            missing_fields=[])
    ids = [e["id"] for e in listing_photos.list_entries(db.get_listing(lid))]
    assert len(ids) == 3, f"setup: {ids}"
    return lid, ids


def _grid(html):
    """Photo names on screen, in order (a/b/c from the URL)."""
    names = []
    for src in IMG_SRC.findall(html):
        m = re.search(r"dl-gate-r3-([abc])", src)
        if m:
            names.append(m.group(1))
    return names


def _deleted_ids(res):
    return [r["url"].split("?")[0].rstrip("/").split("/")[-1]
            for r in res["requests"] if r["method"] == "DELETE"]


def test_edit_form_redraws_photo_grid_after_confirmed_delete(h):
    lid, ids = _listing_with_web_photos(h)
    res = run_page(h, "/listings/:id/edit", {"id": lid}, [{"click": "×"}], confirm=True)
    first = res["snapshots"][0]["html"]
    assert _grid(first) == ["a", "b", "c"], f"setup: grid at open {_grid(first)}"
    html = last_html(res)
    assert _deleted_ids(res) == [ids[0]], f"DELETE sent for {_deleted_ids(res)}, want photo 1"
    assert html.count("data-photo-remove") == 2, (
        f"grid not drawn again: {html.count('data-photo-remove')} remove buttons on screen")
    assert _grid(html) == ["b", "c"], f"grid after delete shows {_grid(html)}"
    assert "2/20" in html, "photo counter not redrawn"
    assert [e["id"] for e in listing_photos.list_entries(db.get_listing(lid))] == ids[1:]


def test_second_delete_at_position_one_removes_the_photo_shown_there(h):
    lid, ids = _listing_with_web_photos(h)
    res = run_page(h, "/listings/:id/edit", {"id": lid}, [{"click": "×"}, {"click": "×"}], confirm=True)
    between = res["snapshots"][1]["html"]
    shown_first = _grid(between)[:1]
    assert shown_first == ["b"], f"after the first delete position 1 shows {_grid(between)}"
    assert _deleted_ids(res) == [ids[0], ids[1]], (
        f"second x at position 1 deleted {_deleted_ids(res)}; photo shown there was {ids[1]}")
    assert [e["id"] for e in listing_photos.list_entries(db.get_listing(lid))] == [ids[2]]
    assert _grid(last_html(res)) == ["c"], f"final grid {_grid(last_html(res))}"


# ============================================ item 4: Today follow-up order

def _set(h, cid, **cols):
    with closing(sqlite3.connect(h.db_path)) as conn:
        names = {r[1] for r in conn.execute("PRAGMA table_info(clients)")}
        for k, v in cols.items():
            if k in names:
                conn.execute(f"UPDATE clients SET {k} = ? WHERE id = ?", (v, cid))
        conn.commit()


def _noshow(h, name, ago):
    lid = h.listing()
    cid = h.client(name=name)
    vid = h.viewing(cid, lid, hours_ago=int(ago // 3600) + 2)
    assert write_core.close_viewing(OWNER, vid, "no_show").get("ok"), "setup: no-show not recorded"
    _set(h, cid, noshow_at=int(time.time()) - ago)
    return cid


def test_today_order_urgent_then_newest_noshow_then_oldest_silence(h):
    now = int(time.time())
    gap = h.client(name="Gấp")
    db.update_client(gap, broker_id=OWNER, urgency="urgent")
    im10 = h.client(name="Im10")
    _set(h, im10, last_contact_at=now - 10 * 86400)
    im4 = h.client(name="Im4")
    _set(h, im4, last_contact_at=now - 4 * 86400)
    old = _noshow(h, "NoShowOld", 2 * 86400)
    new = _noshow(h, "NoShowNew", 3600)
    from db import today
    got = [c["name"] for c in today.followup_clients_for(OWNER, limit=None)]
    assert got == ["Gấp", "NoShowNew", "NoShowOld", "Im10", "Im4"], f"bot Today order: {got}"
    status, body = h.web("GET", "/api/today")
    assert status == 200
    web = [f.get("name") for f in body.get("followups") or []]
    assert web[:5] == ["Gấp", "NoShowNew", "NoShowOld", "Im10", "Im4"], f"web Today order: {web}"
    assert {gap, new, old, im10, im4} == {f.get("id") for f in body.get("followups") or []}


# ======================================= item 5: furnishing fully_furnished

def test_stored_fully_furnished_matches_expected_full_from_the_form(h):
    lid = _legacy(h, h.listing(), furnishing="fully_furnished")
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"furnishing": "basic"}, "expected": {"furnishing": "full"}})
    assert status == 200, f"fully_furnished vs form 'full' gave a false conflict: {status} {str(body)[:200]}"
    assert stored(lid)["furnishing"] in ("basic", "semi_furnished")


def test_edit_form_on_fully_furnished_listing_saves(h):
    lid = _legacy(h, h.listing(), furnishing="fully_furnished")
    res = _save_form(h, lid, [("price_vnd", "9.9")])
    _assert_saved_page(res, "fully_furnished listing")
    assert stored(lid)["price_vnd"] == 9_900_000


def test_furnishing_changed_by_bot_after_load_still_conflicts(h):
    lid = _legacy(h, h.listing(), furnishing="fully_furnished")
    db.update_listing_field(lid, "furnishing", "empty", changed_by="bot")
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"furnishing": "basic"}, "expected": {"furnishing": "full"}})
    assert status == 409, f"a real furnishing conflict was saved: {status} {str(body)[:200]}"
    assert stored(lid)["furnishing"] == "empty"


# ============================== item 6: bot last-photo question tells truth

def _last_photo_question(h, pronoun="chị"):
    h.broker(OWNER, pronoun=pronoun)
    lid = h.listing(photos=1)
    h.tap(OWNER, f"photos:{lid}:0:s:a")
    assert h.ctx(OWNER).user_data.get("photo_delete"), "setup: photo delete prompt not open"
    out = h.text(OWNER, "1")
    return lid, out


def _confirm(out):
    for entry in reversed(to_user(out)):
        bs = buttons(entry)
        keep = [b for b in bs if "giữ" in (b.text or "").lower()]
        go = [b for b in bs if b not in keep and any(w in (b.text or "").lower() for w in ("xoá", "xóa"))]
        if keep and go:
            return entry.get("text") or "", go[0]
    return "", None


def test_bot_last_photo_question_does_not_say_listing_becomes_draft(h):
    lid, out = _last_photo_question(h)
    question, go = _confirm(out)
    assert go, f"no confirm question for the last photo: {[e.get('text') for e in to_user(out)]}"
    low = question.lower()
    assert "thành nháp" not in low, f"question says the listing becomes Nháp: {question!r}"
    assert "chị" in low.split() or low.startswith("chị"), f"question does not use the broker word: {question!r}"
    assert photo_total(lid) == 1, "deleted before the answer"


def test_bot_last_photo_delete_keeps_the_listing_status(h):
    lid, out = _last_photo_question(h)
    _question, go = _confirm(out)
    assert go, "no confirm button for the last photo"
    h.tap(OWNER, go.callback_data)
    assert photo_total(lid) == 0, "confirmed delete did not delete"
    assert db.get_listing(lid)["status"] == "submitted", (
        f"status changed after the last photo: {db.get_listing(lid)['status']!r}")

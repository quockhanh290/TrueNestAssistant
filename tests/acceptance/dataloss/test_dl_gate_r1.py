"""DATALOSS gate round 1: pins for the ten defects of the round-1 gate
(D:\\TrueNest\\TrueNestCodex85\\_fix_dataloss_r2.md, items 1-10).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decisions (_spec_dataloss.md section 8, 25/10): Q2 = A (409: nothing
saved, a strip "Căn đã được sửa ở nơi khác" + Tải lại, typed text kept);
Q5 = A (mini app offers Ghi deal after Đã thuê); Q6 = A (Today: urgent, then
no-show, then silent clients; main's silent order = oldest contact first).

Two kinds of test (written against main dce9b81, which has no DATALOSS code):
  - XF: behaviour main lacks; red on main by AssertionError, strict xfail.
  - control (no XF): behaviour main ALREADY has and the round-1 lane broke
    (a regression, rule R25).  Green on main, must stay green:
      item 1 matching expected in the form's own types must save (round 1
             answered 409 to the real edit form on an untouched listing),
      item 1 an expected key that is not in fields must not block the save,
      item 7 silent clients keep oldest-first after urgent ones,
      item 9 a "n:" (back) button of another broker's viewing shows nothing
             of that viewing; a deleted viewing answers a sentence, not a crash.
Page tests run the real v2 scripts in node through dl_page_r1.js (a copy of
the CLIENTBR-WEB runner whose UI.sheet renders into the page).
"""
import json
import shutil
import sqlite3
import subprocess
import time
from contextlib import closing

import pytest

import db
from listings import write_core
from db import today as today_mod
from dl_harness import (OWNER, ROOT, V2, Harness, buttons, followup_ids,
                        photo_total, stored, to_user, viewing_row)

NODE_R1 = ROOT / "tests" / "acceptance" / "dataloss" / "dl_page_r1.js"
OTHER = 7602
BOT_PRICE = 10_000_000


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def run_page(h, route, params, steps, confirm=True, uid=OWNER):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    cmd = ["node", str(NODE_R1), h.base_url(), str(uid), route, json.dumps(params),
           json.dumps({"steps": steps, "confirm": confirm}), str(V2)]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          timeout=120, cwd=str(ROOT))
    out = (done.stdout or "").strip().splitlines()
    assert out, f"node runner printed nothing; stderr:\n{done.stderr}"
    res = json.loads(out[-1])
    assert res.get("ok"), res.get("error")
    assert not res.get("loadErrors"), res["loadErrors"]
    return res


def bot_edits_after_first_open(h, lid, field, value):
    """The form loads the listing, then the bot writes a newer value."""
    api = h.server_mod.api
    original = api.get_listing
    state = {"done": False}

    def wrapped(*a, **k):
        res = original(*a, **k)
        if not state["done"] and len(a) > 1 and a[1] == lid:
            state["done"] = True
            db.update_listing_field(lid, field, value, changed_by="bot")
        return res
    h.mp.setattr(api, "get_listing", wrapped)
    return state


def puts_of(res):
    return [r for r in res["requests"] if r["method"] == "PUT"]


def last_html(res):
    return res["snapshots"][-1]["html"] if res.get("snapshots") else ""


# ======================================================== item 1 (controls)
# The round-1 409 check compared raw values: '9500000' != 9500000.0,
# '' != None, so the real edit form got 409 on a listing nobody touched.

FORM_TYPED_EXPECTED = [
    ("price_string", {"price_vnd": "9.8"}, {"price_vnd": "9500000"}),
    ("price_money_text", {"price_vnd": "9.8"}, {"price_vnd": "9.500.000"}),
    ("price_number", {"price_vnd": "9.8"}, {"price_vnd": 9500000}),
    ("area_string", {"area_m2": 45}, {"area_m2": "40"}),
    ("empty_description_blank", {"description": "Mô tả mới của căn hộ đủ dài"}, {"description": ""}),
    ("empty_description_null", {"description": "Mô tả mới của căn hộ đủ dài"}, {"description": None}),
    ("empty_floor_null", {"floor_number": 5}, {"floor_number": None}),
    ("empty_floor_blank", {"floor_number": 5}, {"floor_number": ""}),
    ("empty_floor_null_text", {"floor_number": 5}, {"floor_number": "null"}),
]


@pytest.mark.parametrize("case,fields,expected", FORM_TYPED_EXPECTED,
                         ids=[c[0] for c in FORM_TYPED_EXPECTED])
def test_expected_equal_to_stored_value_in_form_types_saves(h, case, fields, expected):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": fields, "expected": expected})
    assert status == 200, f"{case}: untouched listing refused: {status} {body}"
    name = next(iter(fields))
    assert stored(lid).get(name) not in (None, ""), f"{case}: {name} not saved"


def test_expected_key_not_in_fields_does_not_block_the_save(h):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"area_m2": 42}, "expected": {"area_m2": 40, "price_vnd": 1}})
    assert status == 200, f"an extra expected key blocked the save: {status} {body}"
    assert stored(lid)["area_m2"] == 42


def test_real_edit_form_saves_price_description_and_empty_floor_on_untouched_listing(h):
    lid = h.listing()
    res = run_page(h, "/listings/:id/edit", {"id": lid}, [
        {"type": {"name": "price_vnd", "value": "9.7"}},
        {"type": {"name": "description", "value": "Căn hộ thoáng, gần biển, đủ nội thất"}},
        {"type": {"name": "floor_number", "value": "5"}},
        {"click": "Lưu thay đổi"}])
    assert puts_of(res), f"setup: the form sent no PUT ({res['clicked']})"
    row = stored(lid)
    assert row["price_vnd"] == 9_700_000, f"price not saved: {row['price_vnd']} {last_html(res)[-300:]}"
    assert (row.get("description") or "").startswith("Căn hộ thoáng"), "description not saved"
    assert float(row.get("floor_number") or 0) == 5, "floor not saved"


# ============================================================= item 1 (XF)

def _stale_put(h, lid):
    db.update_listing_field(lid, "price_vnd", BOT_PRICE, changed_by="bot")
    return h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"price_vnd": 9_800_000}, "expected": {"price_vnd": 9_500_000}})


def test_conflict_answer_carries_fields_current_and_broker_word(h):
    h.broker(OWNER, pronoun="chị")
    lid = h.listing()
    status, body = _stale_put(h, lid)
    assert status == 409, f"want 409, got {status} {body}"
    assert stored(lid)["price_vnd"] == BOT_PRICE
    assert "fields" in body and "current" in body, f"409 without fields/current: {body}"
    text = body.get("error_vi") or ""
    assert "chị" in text.lower(), f"409 sentence does not use the broker word: {text!r}"
    assert "vui lòng" not in text.lower(), f"409 sentence hard-codes 'Vui lòng': {text!r}"


# ================================================================== item 2

@pytest.mark.parametrize("bad", [["x"], "x", 5, True], ids=["list", "string", "number", "bool"])
def test_expected_that_is_not_an_object_is_a_400_with_a_sentence(h, bad):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"area_m2": 41}, "expected": bad})
    assert status != 500, f"server error on expected={bad!r}: {body}"
    assert status == 400, f"expected={bad!r} accepted: {status} {body}"
    assert isinstance(body, dict) and (body.get("error_vi") or "").strip(), f"400 without error_vi: {body}"
    assert stored(lid)["area_m2"] == 40, "a refused request still wrote"


# ================================================================== item 3

RENAMED = [
    ("primary_phone", "0905999888", ("0905123456",)),
    ("street", "Hà Bổng", (None, "")),
    ("building_name", "Toà A", (None, "")),
    ("floor_number", "5", (None,)),
]


@pytest.mark.parametrize("name,typed,loaded", RENAMED, ids=[r[0] for r in RENAMED])
def test_edit_form_expected_uses_the_saved_field_name_and_loaded_value(h, name, typed, loaded):
    lid = h.listing()
    res = run_page(h, "/listings/:id/edit", {"id": lid},
                   [{"type": {"name": name, "value": typed}}, {"click": "Lưu thay đổi"}])
    puts = puts_of(res)
    assert puts, f"setup: the form sent no PUT ({res['clicked']})"
    body = puts[-1]["body"] or {}
    expected = body.get("expected")
    assert isinstance(expected, dict), f"no expected object in the PUT: {body}"
    assert set(expected) == set(body.get("fields") or {}), f"expected must cover the sent fields: {body}"
    assert name in expected and expected[name] in loaded, (
        f"{name}: expected {expected.get(name, '<missing>')!r}, want the value loaded at open {loaded}")


@pytest.mark.parametrize("name,bot_value,typed", [
    ("price_vnd", BOT_PRICE, "9.7"),
    ("primary_phone", "0905000111", "0905999888"),
], ids=["price", "renamed_phone"])
def test_edit_form_does_not_overwrite_a_newer_bot_value(h, name, bot_value, typed):
    lid = h.listing()
    state = bot_edits_after_first_open(h, lid, name, bot_value)
    res = run_page(h, "/listings/:id/edit", {"id": lid},
                   [{"type": {"name": name, "value": typed}}, {"click": "Lưu thay đổi"}])
    assert state["done"], "setup: the form never loaded the listing"
    assert puts_of(res), f"setup: the form sent no PUT ({res['clicked']})"
    assert stored(lid)[name] == bot_value, f"stale form overwrote the bot's {name}: {stored(lid)[name]!r}"


# ============================================================ item 4 (Q2)

def test_edit_form_conflict_shows_strip_with_reload_and_keeps_typed_text(h):
    lid = h.listing()
    bot_edits_after_first_open(h, lid, "price_vnd", BOT_PRICE)
    res = run_page(h, "/listings/:id/edit", {"id": lid},
                   [{"type": {"name": "price_vnd", "value": "9.7"}}, {"click": "Lưu thay đổi"}])
    assert puts_of(res), "setup: the form sent no PUT"
    assert stored(lid)["price_vnd"] == BOT_PRICE, "conflict saved the stale price"
    html = last_html(res)
    assert "Căn đã được sửa ở nơi khác" in html, f"no conflict strip: {html[-400:]}"
    assert "Tải lại" in html, "no Tải lại button on the strip"
    last_put = max(i for i, r in enumerate(res["requests"]) if r["method"] == "PUT")
    reloads = [r for r in res["requests"][last_put + 1:] if r["method"] == "GET"]
    assert not reloads, f"form reloaded by itself (typed text lost): {reloads}"
    assert "Đã lưu thay đổi" not in html, "conflict shown as saved"


# ============================================================ item 5 (E5)

def test_edit_form_asks_before_deleting_a_saved_photo(h):
    lid = h.listing(photos=3)
    res = run_page(h, "/listings/:id/edit", {"id": lid}, [{"click": "×"}], confirm=False)
    assert res["clicked"] == ["content"], f"setup: no photo remove button ({res['clicked']})"
    before = res["snapshots"][0]["html"].count("data-photo-remove")
    after = last_html(res).count("data-photo-remove")
    assert before == 3, f"setup: edit form shows {before} photos"
    assert res["confirms"], f"saved photo removed without asking (photos on screen {before} -> {after})"
    assert not [r for r in res["requests"] if r["method"] == "DELETE"], "answer No still deleted"
    assert photo_total(lid) == 3


def test_edit_form_last_photo_question_warns_more_than_a_normal_one(h):
    many = h.listing(photos=3)
    one = h.listing(photos=1)
    normal = run_page(h, "/listings/:id/edit", {"id": many}, [{"click": "×"}], confirm=False)["confirms"]
    last = run_page(h, "/listings/:id/edit", {"id": one}, [{"click": "×"}], confirm=False)["confirms"]
    assert normal and last, f"no question asked: normal={normal} last={last}"
    extra = set(last[-1].lower().split()) - set(normal[-1].lower().split())
    assert len(extra) >= 3, f"last-photo question is not stronger: {last[-1]!r} vs {normal[-1]!r}"


# ============================================================ item 6 (Q5)

def test_status_sheet_offers_record_deal_after_rented(h):
    """Row label «Ghi nhận giao dịch cho căn này ›» since FLOWFIXD 29/11 (028dc3ea) / BROKER-EN 08/12 (c946d8d7)."""
    lid = h.listing()
    res = run_page(h, "/listings/:id", {"id": lid}, [
        {"click": "Còn trống"}, {"click": "Đã thuê"}, {"click": "Ghi nhận giao dịch cho căn này"}])
    assert res["clicked"][:2] == ["content", "content"], f"setup: sheet not opened ({res['clicked']})"
    assert db.get_listing(lid)["status"] == "rented", "setup: status not changed"
    opened = [o for o in res.get("opened") or [] if o["route"] == "/deals/new"]
    assert res["clicked"][2] == "content" and opened, (
        f"no 'Ghi nhận giao dịch cho căn này' row after Đã thuê (sheet closed {res['sheetClosed']}x)")
    assert opened[-1]["params"].get("listing_id") == lid, f"deal form not prefilled: {opened[-1]}"


# ================================================================== item 7

def _silent(h, name, days):
    cid = h.client(name=name)
    with closing(sqlite3.connect(h.db_path)) as conn:      # no writer sets an old contact time
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE id = ?",
                     (int(time.time()) - days * 86400, cid))
        conn.commit()
    return cid


def _urgent(h):
    cid = h.client(name="Gấp")
    db.update_client(cid, broker_id=OWNER, urgency="urgent")
    return cid


def test_followup_order_urgent_then_oldest_silence_first(h):
    """Control (R25): main's order; round 1 put the 4-day client first."""
    s4 = _silent(h, "Im 4 ngày", 4)
    s10 = _silent(h, "Im 10 ngày", 10)
    u = _urgent(h)
    assert followup_ids() == [u, s10, s4]


def test_noshow_client_sits_after_urgent_and_before_silent_clients(h):
    s4 = _silent(h, "Im 4 ngày", 4)
    s10 = _silent(h, "Im 10 ngày", 10)
    u = _urgent(h)
    lid = h.listing()
    ns = h.client(name="Khách vắng")
    vid = h.viewing(ns, lid)
    assert write_core.close_viewing(OWNER, vid, "no_show").get("ok"), "setup: no-show not recorded"
    assert followup_ids() == [u, ns, s10, s4]


# ================================================================== item 8

def test_today_line_and_web_summary_say_khach_khong_den(h):
    lid = h.listing()
    cid = h.client(name="Khách vắng")
    vid = h.viewing(cid, lid)
    assert write_core.close_viewing(OWNER, vid, "no_show").get("ok"), "setup: no-show not recorded"
    items = [i for i in today_mod.today_items(OWNER) if i.get("kind") == "followup"]
    assert items and "Khách không đến" in (items[0].get("sub") or ""), f"bot Today line: {items}"
    status, today = h.web("GET", "/api/today")
    assert status == 200
    rows = [f for f in today.get("followups") or [] if f.get("id") == cid]
    assert rows and "Khách không đến" in (rows[0].get("summary") or ""), f"web summary: {rows}"


# ======================================================= item 9 (controls)

@pytest.mark.parametrize("data", ["vw:noshow:n:{vid}", "vw:cancelrem:n:{vid}",
                                  "vw:noshow:y:{vid}", "vw:cancelrem:y:{vid}"])
def test_other_brokers_viewing_button_shows_nothing_of_it(h, data):
    h.broker(OTHER)
    lid = h.listing()
    cid = h.client(name="Khách Bí Mật")
    vid = h.viewing(cid, lid)
    out = h.tap(OTHER, data.format(vid=vid))
    texts = " ".join(e.get("text") or "" for e in to_user(out, OTHER))
    assert "Bí Mật" not in texts and "Khách Thử" not in texts, f"client name leaked: {texts!r}"
    assert "Sơn Trà" not in texts, f"listing leaked: {texts!r}"
    assert viewing_row(vid)["status"] == "scheduled"


@pytest.mark.parametrize("data", ["vw:noshow:n:{vid}", "vw:cancelrem:n:{vid}"])
def test_back_button_of_a_deleted_viewing_answers_gone_with_menu(h, data):
    lid = h.listing()
    vid = h.viewing(h.client(), lid)
    assert db.delete_viewing(vid)
    out = h.tap(OWNER, data.format(vid=vid))
    mine = to_user(out)
    texts = " ".join(e.get("text") or "" for e in mine)
    assert "không còn nữa" in texts, f"no 'gone' sentence: {texts!r}"
    datas = [getattr(b, "callback_data", "") or "" for e in mine for b in buttons(e)]
    assert any(d.startswith("menu:") for d in datas), f"no Menu button: {datas}"


# ================================================================= item 10

def test_bot_rented_button_offers_record_deal(h):
    lid = h.listing()
    out = h.tap(OWNER, f"rented:{lid}:0:s:a")
    assert db.get_listing(lid)["status"] == "rented", "setup: rented: did not change the status"
    datas = [getattr(b, "callback_data", "") or "" for e in to_user(out) for b in buttons(e)]
    assert any(d.startswith("deal:") for d in datas), f"no Ghi deal button after rented: {datas}"

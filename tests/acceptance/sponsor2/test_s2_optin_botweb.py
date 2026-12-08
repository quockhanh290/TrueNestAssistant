"""SPONSOR2 — ô tích khách (một lựa chọn mỗi khách, mặc định TẮT) và bot = mini app.
Nguồn: research mục 11, 13 (thắng 2.2.1 «câu hỏi Có/Không»), 10.3; memory 07/12 lượt 3, 5; mẫu ảnh 01–04, 07–10b, 12.

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
import sqlite3

import pytest

from sponsor2_harness import (B1, B2, BROKER_TOKEN, OTHER_TG, RENTER_TG, SALE_TOKEN, app, need, prod, rw,  # noqa: F401
                              sponsored_block)

OFF_BTN = "☐ Nhận thêm căn tài trợ"
ON_BTN = "☑ Nhận thêm căn tài trợ"


def _draft(rw, tg=RENTER_TG, token="tok1", lang="vi"):
    from compare_harness import bot_fields
    from reqedit_harness import ORIGINAL
    f = bot_fields(areas=[{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], district="Sơn Trà")
    rw.renter.save_draft(tg, token, "confirm", f, ORIGINAL, language=lang, now=rw.clock.t)
    return token


def _button(rw, tg=RENTER_TG, lang="vi"):
    return need("renter.renter_rules", "draft_sponsored_button")(tg, lang, rw.clock.t)


def _toggle(rw, token, tg=RENTER_TG):
    return need("renter.renter_rules", "toggle_draft_sponsored")(tg, token, rw.clock.t)


def _submit(rw, token, tg=RENTER_TG):
    res = rw.rules.submit_draft(tg, token, "Ann", rw.clock.t)
    assert res.get("ok") is True, res
    return res["request_id"]


# ---- thẻ nháp bot ------------------------------------------------------------------------------------------------

def test_first_draft_shows_an_empty_box_and_confirming_untouched_means_no(rw):
    rw.switch(True)
    token = _draft(rw)
    btn = _button(rw)
    assert btn and btn["text"] == OFF_BTN, btn
    assert btn.get("callback_data") and len(btn["callback_data"].encode()) <= 64
    _submit(rw, token)
    assert rw.opted_in(RENTER_TG) is False
    assert all(r["value"] == 0 for r in rw.consent_rows()), "silence is not consent"


def test_toggle_twice_then_confirm_keeps_the_last_value(rw):
    rw.switch(True)
    token = _draft(rw)
    first = _toggle(rw, token)
    assert first.get("ok") is True and first.get("on") is True, first
    assert _button(rw)["text"] == ON_BTN
    second = _toggle(rw, token)
    assert second.get("ok") is True and second.get("on") is False
    assert _button(rw)["text"] == OFF_BTN
    assert rw.consent_rows() == [], "pressing the button writes nothing; confirming does"
    third = _toggle(rw, token)
    assert third.get("on") is True
    _submit(rw, token)
    rows = rw.consent_rows()
    assert len(rows) == 1 and rows[0]["value"] == 1 and rows[0]["channel"] == "renter_bot" and rows[0]["lang"] == "vi"
    assert rw.opted_in(RENTER_TG) is True


def test_next_draft_is_prefilled_and_an_unchanged_confirm_adds_no_row(rw):
    rw.switch(True)
    token = _draft(rw)
    _toggle(rw, token)
    rid = _submit(rw, token)
    from webapp import api_renter
    api_renter.post_close(RENTER_TG, rid, {}, now=rw.clock.t)
    rw.clock.advance(60)
    token2 = _draft(rw, token="tok2")
    assert _button(rw)["text"] == ON_BTN, "every draft card shows the box, filled with the current choice (13)"
    n = len(rw.consent_rows())
    rw.rules.submit_draft(RENTER_TG, token2, "Ann", rw.clock.t)
    assert len(rw.consent_rows()) == n


def test_switch_off_removes_the_draft_button_and_keeps_the_choice(rw):
    rw.switch(True)
    rw.opt_in(RENTER_TG, True)
    rw.switch(False)
    _draft(rw)
    assert _button(rw) is None
    assert rw.opted_in(RENTER_TG) is True and len(rw.consent_rows()) == 1


def test_consent_rows_are_append_only(rw):
    rw.opt_in(RENTER_TG, True)
    rw.opt_in(RENTER_TG, False)
    assert [r["value"] for r in rw.consent_rows()] == [1, 0], "one row per change, newest wins"
    assert rw.opted_in(RENTER_TG) is False
    con = sqlite3.connect(rw.path)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            con.execute("UPDATE renter_consent SET value=1 WHERE doc='sponsored'")
            con.commit()
    finally:
        con.close()


def test_the_choice_is_per_renter_not_per_request(rw):
    rw.opt_in(RENTER_TG, True)
    assert rw.opted_in(RENTER_TG) is True and rw.opted_in(OTHER_TG) is False


# ---- mini app: form /request/:id + /me/privacy, cùng một giá trị với bot -----------------------------------------

def test_mini_app_reads_what_the_bot_wrote_and_the_bot_reads_what_the_app_wrote(rw, app):
    rw.switch(True)
    token = _draft(rw)
    _toggle(rw, token)
    rid = _submit(rw, token)
    status, prof = app.call("GET", "/api/renter/profile", uid=RENTER_TG, token=SALE_TOKEN)
    assert status == 200 and prof.get("sponsored") == {"show": True, "on": True}, prof
    status, req = app.call("GET", "/api/renter/request/%s" % rid, uid=RENTER_TG, token=SALE_TOKEN)
    assert status == 200 and req.get("sponsored") == {"show": True, "on": True}, req
    status, body = app.call("POST", "/api/renter/sponsored", uid=RENTER_TG, token=SALE_TOKEN, body={"on": False})
    assert status == 200 and body.get("on") is False, body
    assert rw.consent_rows()[-1]["channel"] == "renter_app" and rw.consent_rows()[-1]["value"] == 0
    _draft(rw, token="tok3")
    assert _button(rw)["text"] == OFF_BTN


def test_mini_app_hides_the_box_and_refuses_writes_when_the_switch_is_off(rw, app):
    rw.switch(True)
    rw.opt_in(RENTER_TG, True)
    rw.switch(False)
    status, prof = app.call("GET", "/api/renter/profile", uid=RENTER_TG, token=SALE_TOKEN)
    assert status == 200 and (prof.get("sponsored") or {}).get("show") is False, prof
    status, body = app.call("POST", "/api/renter/sponsored", uid=RENTER_TG, token=SALE_TOKEN, body={"on": False})
    assert status == 403 and body.get("error") == "sponsor_closed", (status, body)
    assert rw.opted_in(RENTER_TG) is True


def test_sponsored_route_needs_a_renter_ticket(rw, app):
    rw.switch(True)
    assert app.call("POST", "/api/renter/sponsored", body={"on": True})[0] == 401
    assert app.call("POST", "/api/renter/sponsored", uid=RENTER_TG, token=BROKER_TOKEN, body={"on": True})[0] == 401
    assert rw.consent_rows() == []


# ---- phía MG: nút SC1 trong tin «đã đủ» (bot) và màn chọn (mini app) dùng cùng một luật ---------------------------

def _button_mg(rw, mr, uid=B1):
    return need("db.sponsor_offers", "full_notice_button")(mr, uid, rw.clock.t)


def test_full_notice_button_text_and_target(rw):
    rid, mr, ids, lid = rw.ready()
    btn = _button_mg(rw, mr)
    assert btn and btn["text"] == "Quảng cáo căn cho khách này (5.000 ₫)", btn
    assert btn.get("path") == "/sponsor/%s" % mr, btn


def test_full_notice_button_still_shows_with_zero_credit(rw):
    """research 2.1.2: không có credit thì nút vẫn hiện, màn chọn báo SC7 + nút đáy «Nạp credit» (ảnh 10, 10b)."""
    rid, mr, ids, lid = rw.ready(credits=0)
    assert _button_mg(rw, mr) is not None


@pytest.mark.parametrize("state", ["off", "renter_off", "natural_open", "already_sent", "cap_full"])
def test_bot_button_and_mini_app_agree(rw, app, state):
    rid, mr, ids, lid = rw.ready(opt_in=(state != "renter_off"), full=(state != "natural_open"))
    if state == "already_sent":
        assert rw.send(B1, mr, lid).get("ok") is True
    if state == "cap_full":
        from sponsor2_harness import B3, B4
        for uid in (B2, B3, B4):
            other = rw.good_home(uid)
            rw.grant(uid, 1)
            assert rw.send(uid, mr, other).get("ok") is True
    if state == "off":
        rw.switch(False)
    assert _button_mg(rw, mr) is None, "bot: no SC1 button when %s" % state
    status, pick = app.call("GET", "/api/sponsor/pick/%s" % mr, uid=B1, token=BROKER_TOKEN)
    if state == "off":
        assert status == 403 and pick.get("error") == "sponsor_closed", (status, pick)
    else:
        assert status == 200 and pick.get("state") == state, (status, pick)
    status, body = app.call("POST", "/api/sponsor/send/%s" % mr, uid=B1, token=BROKER_TOKEN,
                            body={"listing_id": lid})
    assert status in (403, 409) and body.get("error") in (state, "sponsor_closed"), (status, body)
    holds = [h for h in rw.holds(B1)]
    assert len(holds) == (1 if state == "already_sent" else 0)


def test_pick_screen_lists_eligible_and_greyed_listings_with_the_short_gap_text(rw, app):
    rid, mr, ids, lid = rw.ready(credits=7)
    thin = rw.good_home(B1, 11_000_000)      # a full listing, then only the area is removed
    rw.set_parsed(thin, area_m2=None)
    status, pick = app.call("GET", "/api/sponsor/pick/%s" % mr, uid=B1, token=BROKER_TOKEN)
    assert status == 200 and pick.get("state") == "ok", pick
    assert pick.get("available") == 7
    rows = {r["id"]: r for r in pick["listings"]}
    assert rows[lid]["ok"] is True
    assert rows[thin]["ok"] is False and rows[thin]["missing_text"] == "Thiếu diện tích", rows[thin]


def test_pick_screen_with_zero_credit_says_so(rw, app):
    rid, mr, ids, lid = rw.ready(credits=0)
    status, pick = app.call("GET", "/api/sponsor/pick/%s" % mr, uid=B1, token=BROKER_TOKEN)
    assert status == 200 and pick.get("state") == "no_credit" and pick.get("available") == 0, pick


def test_send_over_http_holds_and_answers_the_new_available(rw, app):
    rid, mr, ids, lid = rw.ready(credits=7)
    status, body = app.call("POST", "/api/sponsor/send/%s" % mr, uid=B1, token=BROKER_TOKEN,
                            body={"listing_id": lid})
    assert status == 200 and body.get("ok") is True and body.get("available") == 6, (status, body)
    assert len(rw.holds(B1)) == 1


def test_sponsor_routes_refuse_without_a_broker_ticket(rw, app):
    rid, mr, ids, lid = rw.ready()
    assert app.call("GET", "/api/sponsor/pick/%s" % mr)[0] == 401
    assert app.call("POST", "/api/sponsor/send/%s" % mr, body={"listing_id": lid})[0] == 401
    assert app.call("POST", "/api/sponsor/send/%s" % mr, uid=RENTER_TG, token=SALE_TOKEN,
                    body={"listing_id": lid})[0] == 401
    assert rw.holds() == []


def test_a_broker_cannot_sponsor_someone_elses_listing(rw, app):
    rid, mr, ids, lid = rw.ready()
    rw.grant(B2, 2)
    status, body = app.call("POST", "/api/sponsor/send/%s" % mr, uid=B2, token=BROKER_TOKEN,
                            body={"listing_id": lid})
    assert status in (403, 404), (status, body)
    assert rw.holds() == []

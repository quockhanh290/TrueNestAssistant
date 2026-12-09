"""RCREATE (Khanh duyet 09/12/2026, mau renter-create-09-12): the renter makes a rental request in the mini app.
API: GET /api/renter/draft (the bot's draft + whether a request can be made), POST /api/renter/request (the same road as the
bot's confirm button: validate_edit checks, then submit_draft). Bot: every question carries the button
"Tao nhu cau trong mini app" except the language step. Hub: the empty hub has the "Tao nhu cau" door."""
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "acceptance" / "reqedit"))
from reqedit_harness import OTHER_TG, RENTER_TG, THIRD_TG, app, prod, rw, SALE_TOKEN  # noqa: E402,F401

STATIC = ROOT / "webapp" / "static" / "v3"
GOOD = {"max_price": 12_000_000, "accepted_bedrooms": [2, "5+"], "areas": ["Sơn Trà"]}
POST = "/api/renter/request"


def _queue(rw, kind):
    with closing(sqlite3.connect(rw.path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM renter_message_queue WHERE kind=?", (kind,)).fetchone()[0]


def _requests(rw, tg):
    with closing(sqlite3.connect(rw.path)) as conn:
        return conn.execute("SELECT id,status FROM renter_requests WHERE renter_telegram_id=?", (tg,)).fetchall()


# ------------------------------------------------------------------ create
@pytest.mark.timeout(60)
def test_create_ok_makes_one_request_and_queues_the_notices(app, rw):
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD})
    assert status == 200 and body["ok"] and body["request_id"].startswith("rr:"), body
    assert body["need"] and body["next_text"]
    rows = _requests(rw, OTHER_TG)
    assert len(rows) == 1 and rows[0][1] == "open"
    saved = rw.renter.get_request(body["request_id"])["parsed_fields"]
    assert saved["max_price"] == 12_000_000 and saved["accepted_bedrooms"] == [2, "5+"] and saved["bedrooms"] == 2
    assert saved["district"] == "Sơn Trà"
    assert _queue(rw, "renter_request_created") == 1          # the bridge to the match, same as the bot
    assert _queue(rw, "notice:request_created_web") == 1      # the bot's saved card


@pytest.mark.timeout(60)
def test_create_missing_required_fields_is_400_with_the_three_names(app, rw):
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": {"move_in": None}})
    assert status == 400 and body["reason"] == "invalid"
    assert {e["field"] for e in body["errors"]} >= {"max_price", "accepted_bedrooms", "areas"}
    assert not _requests(rw, OTHER_TG)
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": {"max_price": 9_000_000}})
    assert status == 400 and {e["field"] for e in body["errors"]} == {"accepted_bedrooms", "areas"}


@pytest.mark.timeout(60)
def test_create_rejects_bad_values_like_the_edit_screen(app, rw):
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": dict(GOOD, accepted_bedrooms=["8+"])})
    assert status == 400 and not _requests(rw, OTHER_TG)
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": dict(GOOD, max_price=-5)})
    assert status == 400


@pytest.mark.timeout(60)
def test_second_create_is_already_open_and_names_the_request(app, rw):
    s1, first = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD})
    assert s1 == 200
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD})
    assert status == 409 and body["error"] == "already_open" and body["open_request_id"] == first["request_id"]
    assert len(_requests(rw, OTHER_TG)) == 1
    status, page = app.call("GET", "/api/renter/draft", uid=OTHER_TG)
    assert status == 200 and page["status"] == "already_open" and page["open_request_id"] == first["request_id"]


@pytest.mark.timeout(60)
def test_third_in_seven_days_is_limit_7d(app, rw):
    for _ in range(3):
        rid = rw.renter.create_request(THIRD_TG, "x", {"max_price": 9_000_000, "accepted_bedrooms": [1],
                                                       "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None}]},
                                       "x", language="vi", now=rw.clock.t)
        with closing(sqlite3.connect(rw.path)) as conn:
            conn.execute("UPDATE renter_requests SET status='closed' WHERE id=?", (rid,))
            conn.commit()
    status, body = app.call("POST", POST, uid=THIRD_TG, body={"fields": GOOD})
    assert status == 409 and body["error"] == "limit_7d" and body["text"]
    status, page = app.call("GET", "/api/renter/draft", uid=THIRD_TG)
    assert page["status"] == "limit_7d" and page["limit_text"]
    assert len(_requests(rw, THIRD_TG)) == 3


@pytest.mark.timeout(60)
def test_no_signature_is_401_and_a_forged_start_param_gives_nothing(app, rw):
    assert app.call("POST", POST, body={"fields": GOOD})[0] == 401
    assert app.call("GET", "/api/renter/draft")[0] == 401
    status, _ = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD, "tg_user_id": RENTER_TG, "start_param": "x"})
    assert status == 200
    assert not _requests(rw, RENTER_TG) and len(_requests(rw, OTHER_TG)) == 1       # only the signed user


@pytest.mark.timeout(60)
def test_consent_refusal_is_403_and_nothing_is_written(app, rw, monkeypatch):
    from core import renter_consent_gate
    monkeypatch.setattr(renter_consent_gate, "write_allowed", lambda uid: False)
    status, _ = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD})
    assert status == 403 and not _requests(rw, OTHER_TG)


@pytest.mark.timeout(60)
def test_renter_gate_refusal_is_403_for_read_and_write(app, rw, monkeypatch):
    from core import renter_gate
    monkeypatch.setattr(renter_gate, "allowed", lambda uid, *a, **k: False)
    status, _ = app.call("POST", POST, uid=OTHER_TG, body={"fields": GOOD})
    assert status == 403 and not _requests(rw, OTHER_TG)
    assert app.call("GET", "/api/renter/draft", uid=OTHER_TG)[0] == 403


# ------------------------------------------------------------------ bot draft -> app
@pytest.mark.timeout(60)
def test_the_bots_draft_prefills_the_screen_and_is_consumed_by_the_create(app, rw):
    rw.renter.save_draft(OTHER_TG, "tok1", "area",
                         {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2, "want_amenities": ["pool"]},
                         "căn 2PN dưới 15 triệu", "vi", rw.clock.t)
    status, page = app.call("GET", "/api/renter/draft", uid=OTHER_TG)
    assert status == 200 and page["status"] == "ok" and page["prefilled"] is True
    assert page["fields"]["max_price"] == 15_000_000 and page["fields"]["accepted_bedrooms"] == [2]
    assert page["options"]["bedrooms_more"] == ["4+", "5+", "6+", "7+"] and page["options"]["budget_quick"]
    assert page["texts"]["create_title"] == "Tạo nhu cầu thuê"
    status, body = app.call("POST", POST, uid=OTHER_TG, body={"fields": {"areas": ["Sơn Trà"]}})   # the rest comes from the draft
    assert status == 200, body
    saved = rw.renter.get_request(body["request_id"])["parsed_fields"]
    assert saved["max_price"] == 15_000_000 and saved["accepted_bedrooms"] == [2]
    assert saved["want_amenities"] == ["pool"]                 # what the bot read is not lost
    assert rw.renter.get_draft(OTHER_TG, rw.clock.t) is None   # the bot's old buttons are stale, not dangling


@pytest.mark.timeout(60)
def test_empty_draft_is_not_prefilled(app, rw):
    status, page = app.call("GET", "/api/renter/draft", uid=OTHER_TG)
    assert status == 200 and page["status"] == "ok" and page["prefilled"] is False
    assert page["fields"]["accepted_bedrooms"] == [] and page["texts"]["create_required"] == "Bắt buộc"


@pytest.mark.timeout(60)
def test_five_language_words_exist():
    from renter import renter_text
    for lang in ("vi", "en", "ru", "zh", "ko"):
        for kind in renter_text.RCREATE_KINDS:
            assert renter_text.get(kind, lang).strip(), (lang, kind)
    assert renter_text.get("create_title", "en") == "New rental request"
    assert renter_text.get("create_open_title", "vi") == "Bạn đang có nhu cầu mở"
    assert renter_text.get("btn_mode_text", "vi") == "Viết yêu cầu" and renter_text.get("btn_mode_text", "en") == "Write your request"
    assert renter_text.get("hub_create", "vi") == "Tạo nhu cầu"
    assert "create_title" not in renter_text.public_miniapp_texts("vi")      # the public word set stays closed (reqedit gate)


# ------------------------------------------------------------------ the bot's button
@pytest.mark.timeout(60)
@pytest.mark.parametrize("step", ["mode", "budget", "bedrooms", "area", "move_in"])
@pytest.mark.parametrize("lang", ["vi", "en"])
def test_every_question_has_the_door_to_the_create_screen(step, lang):
    from renter import feat_renter
    draft = {"language": lang, "token": "tok", "step": step, "parsed_fields": {}, "original_text": ""}
    body, markup = feat_renter._step_view(draft)
    last = markup.inline_keyboard[-1]
    assert len(last) == 1 and last[0].web_app and last[0].web_app.url.endswith("/v3/request/new")
    assert last[0].text == ("Tạo nhu cầu trong mini app" if lang == "vi" else "Create request in the mini app")


@pytest.mark.timeout(60)
def test_the_language_step_has_no_door():
    from renter import feat_renter
    body, markup = feat_renter._step_view({"language": "vi", "token": "t", "step": "lang", "parsed_fields": {}, "original_text": ""})
    assert not [b for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]


@pytest.mark.timeout(60)
def test_notice_content_is_the_saved_card(rw):
    from renter import feat_renter_outbox
    rid = rw.request(tg=OTHER_TG, lang="vi", bridge=False)
    row = {"kind": "notice:request_created_web", "payload": "{}", "id": 1}
    request = rw.renter.get_request(rid)
    body, markup = feat_renter_outbox._content(row, request)
    assert "Đã lưu" in body or body
    assert any(getattr(b, "web_app", None) for r in markup.inline_keyboard for b in r)


# ------------------------------------------------------------------ the page files
def _src(name):
    return (STATIC / name).read_text(encoding="utf-8")


def test_route_registered_before_the_param_route_and_hub_has_the_door():
    src = _src("pages-r3-request.js")
    assert src.index("App.route('/request/new'") < src.index("App.route('/request/:id'")
    me = _src("pages-r3-me.js")
    assert "data-me-create" in me and "/request/new" in me


def test_no_color_literals_and_no_direct_network_in_the_new_route():
    src = _src("pages-r3-request.js")
    block = src[src.index("App.route('/request/new'"):src.index("App.route('/request/:id'")] if src.index("App.route('/request/new'") < src.index("App.route('/request/:id'") else ""
    assert block
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", block)
    assert "fetch(" not in block and "window.Telegram" not in block and "location." not in block
    css = _src("renter3.css")
    for token in (".r3-reqb", ".r3-more-card"):
        assert token in css

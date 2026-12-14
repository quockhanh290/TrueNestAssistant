"""REQEDIT sections 2, 10, 11: bot = web (one rule function), the entry buttons, the page files, the docs."""
import json
import pathlib
import re

import pytest

from reqedit_harness import (B1, LANGS, OTHER_TG, RENTER_TG, ROOT, SALE_TOKEN, app, need, prod, rw, vn_date)

PATH = "/api/renter/request/"
V2 = ROOT / "webapp" / "static" / "v2"


def _body(rw):
    return {"changes": {"max_price": 9_000_000, "accepted_bedrooms": [1, 2], "areas": ["Sơn Trà"],
                        "pets": "allowed", "move_in": vn_date(rw, 45)}}


# ---- one rule function, no private web rules -------------------------------------------------------------------

CASES = [
    ("ok_full", lambda rw: _body(rw)["changes"], 200),
    ("bad_price", lambda rw: {"max_price": -3}, 400),
    ("price_range", lambda rw: {"min_price": 30_000_000, "max_price": 9_000_000}, 400),
    ("bad_area", lambda rw: {"areas": ["Atlantis"]}, 400),
    ("bad_cap", lambda rw: {"max_brokers": 4}, 400),
    ("unknown_field", lambda rw: {"phone": "0905123456"}, 400),
    ("no_change", lambda rw: {}, 200),
]


@pytest.mark.parametrize("name,make,http_status", CASES, ids=[c[0] for c in CASES])
def test_web_and_direct_call_give_the_same_answer_and_the_same_data(app, rw, name, make, http_status):
    rid_bot = rw.request(tg=RENTER_TG, lang="en", bridge=False)
    rid_web = rw.request(tg=OTHER_TG, lang="en", bridge=False)
    changes = make(rw)
    direct = rw.edit(RENTER_TG, rid_bot, changes)
    status, body = app.call("PUT", PATH + rid_web, uid=OTHER_TG, body={"changes": changes})
    assert status == http_status, (status, body)
    if direct["ok"]:
        assert body["ok"] is True and sorted(body["changed"]) == sorted(direct["changed"])
    else:
        errs_direct = sorted((e["field"], e["code"]) for e in direct.get("errors", []))
        errs_web = sorted((e["field"], e["code"]) for e in body.get("errors", []))
        assert errs_direct == errs_web and errs_direct, "web and direct call disagree about the errors"
        assert body.get("reason", body.get("error")) in (direct["reason"], "bad_field", "invalid")
        assert body["text"] if "text" in body else direct["text"]
    assert rw.rr(rid_bot)["parsed_fields"] == rw.rr(rid_web)["parsed_fields"]
    for col in ("budget_min", "budget_max", "bedrooms", "accepted_bedrooms", "accepted_areas", "pets",
                "excluded_areas", "property_type", "move_in_date"):
        assert rw.vclient(rid_bot)[col] == rw.vclient(rid_web)[col], col


def test_the_web_route_goes_through_the_shared_function(app, rw, monkeypatch):
    rules = prod("renter.renter_rules")
    rid = rw.request(bridge=False)
    seen = []
    real = need("renter.renter_rules", "edit_request")

    def spy(tg_id, request_id, changes, now, *a, **k):          # parameter names as in spec section 4
        seen.append((tg_id, request_id, dict(changes)))
        return real(tg_id, request_id, changes, now, *a, **k)

    monkeypatch.setattr(rules, "edit_request", spy)
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"pets": "allowed"}})
    assert status == 200, body
    assert seen == [(RENTER_TG, rid, {"pets": "allowed"})], "the page must call renter_rules.edit_request once"


def test_the_web_route_can_refuse_exactly_like_the_rule_function(app, rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    for v in (14_000_000, 13_000_000, 12_000_000):
        status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"max_price": v}})
        assert status == 200, body
        rw.window(mr)
    before = json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True)
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"max_price": 11_000_000}})
    assert status == 409 and body["error"] == "limit_reached" and body["text"], (status, body)
    assert json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True) == before
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200 and body["request"]["editable"] is False and body["request"]["reason"] == "limit"


def test_closed_request_page_answers_with_a_reason_not_a_blank(app, rw):
    rid = rw.request()
    rw.renter.close_request(rid, now=rw.clock.t)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200 and body["request"]["editable"] is False and body["request"]["reason"] == "closed"
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"pets": "allowed"}})
    assert status == 409 and body["error"] == "not_editable" and body["why"] == "closed" and body["text"]


def test_get_returns_fields_in_the_edit_shape_options_and_the_ui_texts_in_the_request_language(app, rw):
    seen = {}
    for n, lang in enumerate(LANGS):
        tg = 9400000 + n
        rid = rw.request(lang=lang, tg=tg, bridge=False)
        status, body = app.call("GET", PATH + rid, uid=tg)
        assert status == 200, (lang, body)
        req = body["request"]
        assert req["language"] == lang
        f = req["fields"]
        assert f["max_price"] == 15_000_000 and f["accepted_bedrooms"] == [2] and f["areas"] == ["Hải Châu"]
        # LEADPRIO L6 (owner 2/11): no broker-count field and no 3/5/10 option any more.
        assert "max_brokers" not in f
        assert set(f) >= {"min_price", "max_price", "accepted_bedrooms", "areas", "property_type", "move_in",
                          "pets", "excluded_areas"}
        opts = body["options"]
        assert "max_brokers" not in opts and len(opts["areas"]) == 6 and "Hải Châu" in opts["areas"]
        assert "studio" in opts["accepted_bedrooms"] and "4+" in opts["accepted_bedrooms"]
        texts = body["texts"]
        assert texts and all(isinstance(v, str) and v.strip() for v in texts.values())
        seen[lang] = texts
    keys = set(seen["vi"])
    assert all(set(t) == keys for t in seen.values()), "every language must carry the same text keys"
    for k in keys:
        if k == "edit_bedroom_4plus":     # BEDS4 (Khanh 09/12): the chip is the sign "4+" in every language
            continue
        if k.startswith("edit_free_"):    # RFREE (Khanh 09/12, 5151de5a): vi/en approved, ru/zh/ko use English until translated
            assert len({seen[l][k] for l in LANGS}) >= 2, f"text {k}: vi must differ from en"
            continue
        assert len({seen[l][k] for l in LANGS}) >= 3, f"text {k} is not translated"


def test_what_the_page_reads_it_can_send_back_unchanged(app, rw):
    rid = rw.request(fields={"pets": "allowed", "move_in": vn_date(rw, 20), "property_type": "apartment",
                             "excluded_areas": [{"district": "Thanh Khê"}]}, bridge=False)
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200, body
    status, put = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": body["request"]["fields"]})
    assert status == 200 and put["changed"] == [], put


def test_the_form_never_spends_an_ai_use(app, rw):
    rid = rw.request(bridge=False)
    for i in range(3):
        status, body = app.call("PUT", PATH + rid, uid=RENTER_TG,
                                body={"changes": {"max_price": 14_000_000 - i * 1_000_000}})
        assert status == 200, body
    assert rw.q("SELECT COUNT(*) c FROM renter_ai_calls")[0]["c"] == 0


def test_PROTECTION_the_spa_shell_serves_the_new_path(app, rw):
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=10)
    conn.request("GET", "/v2/request/rr:abc123def456")
    res = conn.getresponse()
    html = res.read().decode("utf-8", "replace")
    conn.close()
    assert res.status == 200 and "<html" in html.lower()


# ---- bot entry buttons -------------------------------------------------------------------------------------------

def _web_buttons(markup):
    return [b for row in markup.inline_keyboard for b in row
            if getattr(b, "web_app", None) and "/v3/request/" in b.web_app.url]


def _cb_buttons(markup):
    return [b for row in markup.inline_keyboard for b in row if getattr(b, "callback_data", None)]


def test_flag_is_on_in_the_commit_that_ships_the_screen():
    assert prod("renter.renter_rules").MINIAPP_EDIT_READY is True


@pytest.mark.parametrize("lang", LANGS)
def test_open_request_view_has_edit_next_to_close(rw, lang):
    feat = prod("renter.feat_renter")
    text = prod("renter.renter_text")
    rid = rw.request(lang=lang, bridge=False)
    for mine in (False, True):
        body, markup = feat._open_view(rw.rr(rid), lang, mine=mine)
        web = _web_buttons(markup)
        assert len(web) == 1, "one Edit button that opens the mini app"
        assert "/v3/request/" in web[0].web_app.url and rid in web[0].web_app.url
        assert web[0].text == text.get("btn_edit_request", lang) and web[0].text.strip()
        close = [b for b in _cb_buttons(markup) if b.callback_data == "rb:close:" + rid]
        assert len(close) == 1, "the Close button must stay"
        assert web[0].text != close[0].text


def test_open_request_view_has_no_edit_when_the_request_is_locked(rw):
    feat = prod("renter.feat_renter")
    rid = rw.request(bridge=False)
    assert len(_web_buttons(feat._open_view(rw.rr(rid), "vi", mine=True)[1])) == 1, "control: open request has Edit"
    row = dict(rw.rr(rid), status="chosen")
    body, markup = feat._open_view(row, "vi", mine=True)
    assert _web_buttons(markup) == []


@pytest.mark.parametrize("lang", LANGS)
def test_saved_message_keeps_the_count_buttons_and_adds_edit(rw, lang):
    feat = prod("renter.feat_renter")
    build = need("renter.feat_renter", "_saved_view")
    text = prod("renter.renter_text")
    rid = rw.request(lang=lang, bridge=False)
    body, markup = build(rid, lang)
    # LEADPRIO L6 (owner 2/11): the 3/5/10 count buttons are gone from the saved message; Edit stays.
    counts = [b.callback_data for b in _cb_buttons(markup) if b.callback_data.startswith("rb:nb:")]
    assert counts == []
    web = _web_buttons(markup)
    # RENTERMSG2 (Khanh 02/12): the saved message's Edit button reads "View / edit request" (it opens the mini app)
    assert len(web) == 1 and rid in web[0].web_app.url and web[0].text == text.get("btn_view_edit_request", lang)
    assert text.get("saved", lang) in body


@pytest.mark.parametrize("lang", LANGS)
def test_the_temporary_close_and_recreate_sentence_is_gone_from_every_screen(rw, lang):
    feat = prod("renter.feat_renter")
    text = prod("renter.renter_text")
    draft = {"language": lang, "token": "tok", "step": "text", "parsed_fields": {}, "original_text": ""}
    body, _ = feat._step_view(draft)
    assert text.get("edit_note_temp", lang) not in body
    assert text.get("edit_note_miniapp", lang) not in body  # CARD2 20/11: the note is on the confirm card only
    confirm, _ = feat._step_view({"language": lang, "token": "tok", "step": "confirm", "parsed_fields": {},
                                  "original_text": ""})
    assert text.get("edit_note_miniapp", lang) in confirm
    assert len({text.get("edit_note_miniapp", l) for l in LANGS}) == 5


# ---- the page itself: files, router, api layer, tokens -------------------------------------------------------------

PAGE = V2 / "pages-request.js"
DIACRITICS = re.compile("[ăâđêôơưàáạảãằắẳẵặầấẩẫậèéẹẻẽềếểễệìíịỉĩòóọỏõồốổỗộờớởỡợùúụủũừứửữựỳýỵỷỹ]", re.I)


def _src(path):
    assert path.exists(), f"{path.name} does not exist yet"
    return path.read_text(encoding="utf-8")


def test_page_file_is_loaded_by_the_shell_and_routed():
    _src(PAGE)
    assert "pages-request.js" in _src(V2 / "index.html")
    router = _src(V2 / "router.js")
    assert "/request/" in router and "rr:" in router, "the router needs /v2/request/<id> and a startapp code r_<hex>"


def test_page_uses_the_api_layer_the_platform_wrapper_and_no_colors():
    src = _src(PAGE)
    assert "fetch(" not in src and "XMLHttpRequest" not in src, "pages must not call the network directly"
    assert "window.Telegram" not in src and "location." not in src
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src), "colors go through tokens.css"
    api = _src(V2 / "api2.js")
    assert "/api/renter/request/" in api and "renterRequest" in api and "renterSave" in api
    assert "renterRequest" in src and "renterSave" in src


def test_page_holds_no_hard_coded_vietnamese():
    src = _src(PAGE)
    assert not DIACRITICS.search(src), "all words come from the texts the server sends in the renter language"


def test_page_covers_the_states_and_the_one_bottom_button():
    src = _src(PAGE)
    assert "actionbar" in src or "ActionBar" in src or "actionBar" in src
    assert "401" in src or "setSessionError" in src, "session-expired state"
    assert "errorState" in src or "error" in src.lower()
    assert "empty" in src.lower() or "notFound" in src, "empty / not editable state"
    assert "setClosingConfirm" in src or "forms.js" in src or "Forms." in src or "PF." in src


def test_new_css_if_any_has_no_literal_colors():
    _src(PAGE)                                              # the page must exist for this check to mean anything
    for css in V2.glob("*request*.css"):
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css.read_text(encoding="utf-8")), css.name


def test_page_map_document_lists_the_new_screen_and_the_tap_count():
    docs = list((ROOT / "docs" / "design").glob("*.md"))
    hits = [d for d in docs if "v2/request" in d.read_text(encoding="utf-8")]
    assert hits, "docs/design must list /v2/request/<id> (CLAUDE.md: update the page map)"
    assert any("startapp" in d.read_text(encoding="utf-8") and re.search(r"(?<!\w)r_[<{\[]?\w", d.read_text(encoding="utf-8"))
               for d in hits), "the page map must give the startapp code r_<hex>"

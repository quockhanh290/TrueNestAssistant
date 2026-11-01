"""REQEDIT extra groups (31/10): lead-only broker sees the new request, HTTP below_proposed, real /start and /my."""
import asyncio
import json
import re
import types

import pytest

from reqedit_harness import (B1, B2, B3, B4, B5, OTHER_TG, RENTER_TG, app, need, prod, rw, run)

PATH = "/api/renter/request/"
OLD = r"(?<![\d.,])15\s?(?:tr|triệu)"
NEW = r"(?<![\d.,])13\s?(?:tr|triệu)"


# ---- 1. a broker who only got the old lead opens the page after the edit -------------------------------------

def test_lead_only_broker_opening_the_page_sees_the_new_need_and_gets_no_more_messages(rw):
    from webapp import api
    rw.lister(B1)
    rw.lister(B2)
    rw.lister(B3, price=14_000_000)                       # fits 15tr, not 13tr
    rid = rw.request()
    mr = rw.mr_of(rid)
    first = rw.sent_to_all()                              # B2 and B3 got the old lead and did nothing
    assert len(rw.texts_to(first, B2)) == 1 and len(rw.texts_to(first, B3)) == 1
    before, code = api.get_propose(B2, mr)
    assert code == 200 and re.search(OLD, json.dumps(before, ensure_ascii=False)), "fixture: old need visible"
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000, "accepted_bedrooms": [2, 3]})["ok"]
    body, code = api.get_propose(B2, mr)
    assert code == 200, body
    raw = json.dumps(body, ensure_ascii=False)
    assert re.search(NEW, raw), "the page still shows the old need"
    assert not re.search(OLD, raw) and "15000000" not in raw, "old budget still on the page"
    assert str(rw.listings[B2]) in raw, "the broker's matching listing is missing"
    body3, _ = api.get_propose(B3, mr)
    assert str(rw.listings[B3]) not in json.dumps(body3, ensure_ascii=False), "a listing over the new budget is offered"
    later = rw.bot()
    rw.clock.advance(1200)
    rw.tick(later)
    rw.send_ticks(later, n=3)
    assert rw.texts_to(later, B2) == [] and rw.texts_to(later, B3) == [], "a lead-only broker was messaged again"


# ---- 2. HTTP: lowering the broker count under the proposers ---------------------------------------------------

def test_http_lowering_the_count_under_the_proposers_is_409_with_why_proposed_and_minimum(app, rw):
    for b in (B1, B2, B3, B4):
        rw.lister(b)
    rid = rw.request(fields={"max_brokers": 10})
    mr = rw.mr_of(rid)
    for b in (B1, B2, B3, B4):
        rw.proposal(b, mr)
    before = json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True)
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"max_brokers": 3}})
    assert status == 409 and body["error"] == "below_proposed", (status, body)
    assert body["why"] == "below_proposed" and body["proposed"] == 4 and body["min_allowed"] == 5, body
    assert body["text"] and "5" in body["text"]
    assert json.dumps(rw.rr(rid)["parsed_fields"], sort_keys=True) == before, "a refused save changed data"
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": {"max_brokers": 5}})
    assert status == 200 and body["ok"] is True


# ---- 3. the real /start and /my handlers ------------------------------------------------------------------------

class _Msg:
    def __init__(self):
        self.sent = []

    async def reply_text(self, body, reply_markup=None, **kw):
        self.sent.append((body, reply_markup))


def _update(tg, lang="vi"):
    msg = _Msg()
    upd = types.SimpleNamespace(effective_chat=types.SimpleNamespace(type="private"),
                                effective_user=types.SimpleNamespace(id=tg, language_code=lang),
                                effective_message=msg)
    return upd, msg


@pytest.mark.parametrize("handler", ["on_start", "on_my"])
def test_real_start_and_my_show_edit_beside_close_for_an_open_request(rw, monkeypatch, handler):
    feat = prod("feat_renter")
    monkeypatch.setattr(prod("renter_rules"), "MINIAPP_EDIT_READY", True)
    text = prod("renter_text")
    rid = rw.request(bridge=False)
    upd, msg = _update(RENTER_TG)
    run(getattr(feat, handler)(upd, types.SimpleNamespace(user_data={}, bot=None)))
    assert len(msg.sent) == 1
    markup = msg.sent[0][1]
    buttons = [b for row in markup.inline_keyboard for b in row]
    web = [b for b in buttons if getattr(b, "web_app", None) and "/v2/request/" in b.web_app.url]
    close = [b for b in buttons if getattr(b, "callback_data", None) == "rb:close:" + rid]
    assert len(close) == 1, "the Close button must stay"
    assert len(web) == 1 and "/v2/request/" in web[0].web_app.url and rid in web[0].web_app.url
    assert web[0].text == text.get("btn_edit_request", "vi")


@pytest.mark.parametrize("handler", ["on_start", "on_my"])
def test_real_start_and_my_hide_edit_when_the_broker_is_chosen(rw, monkeypatch, handler):
    feat = prod("feat_renter")
    monkeypatch.setattr(prod("renter_rules"), "MINIAPP_EDIT_READY", True)
    rid = rw.request(bridge=False)
    upd, msg = _update(RENTER_TG)
    run(getattr(feat, handler)(upd, types.SimpleNamespace(user_data={}, bot=None)))
    assert [b for row in msg.sent[0][1].inline_keyboard for b in row
                if getattr(b, "web_app", None) and "/v2/request/" in b.web_app.url], \
        "control: an open request has Edit"
    rw.renter.choose_broker(rid, B1)
    upd, msg = _update(RENTER_TG)
    run(getattr(feat, handler)(upd, types.SimpleNamespace(user_data={}, bot=None)))
    sent = msg.sent
    if sent and sent[0][1] is not None:
        assert not [b for row in sent[0][1].inline_keyboard for b in row
                if getattr(b, "web_app", None) and "/v2/request/" in b.web_app.url]

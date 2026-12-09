"""RENTERMSG2 (Khanh approved the wording 02/12/2026): two renter bot messages.

1. Saved message (feat_renter._saved_view): "saved ✅", the request in one line (🏠), the area price line, what happens
   next, and that "View / edit request" opens the mini app. "Compare offers" only once the request has an offer
   (the mini app hub rule: renter_hub.doors offers + renter_offers.offer_stats count).
2. Offers notice (outbox notice:proposals): greeting, N new homes, sent by K agents, the request line, next step.
   K = distinct agents behind exactly the N homes, from the same list (renter_offers._stats_of), recounted at send time.

Worlds: the ME-MULTI harness (CB3 clock + fake renter bot). Sample D: Hung, Mai, Tuan send one home each, Linh two.
"""
import json
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "memulti")
if _P not in sys.path:
    sys.path.insert(0, _P)

from memulti_harness import *  # noqa: E402,F401,F403
from memulti_harness import H, L, prod, rw  # noqa: E402,F401
from cb3_harness import buttons  # noqa: E402

LANGS = ("en", "vi", "ru", "zh", "ko")


def _web(markup):
    return [b for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]


def _offers_buttons(markup):
    return [b for b in _web(markup) if "/v3/offers/" in b.web_app.url]


def _first_offer(rw, mr):
    return rw.q("SELECT MIN(created_at) m FROM match_responses WHERE request_id=?", mr)[0]["m"]


def _notice_calls(rw, bot, rid):
    out = []
    for call in rw.told_calls(bot):
        urls = [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]
        if any("/offers/" in u and rid in u for u in urls):
            out.append(call)
    return out


def _db_counts(rw, mr):
    """Ground truth from the database: homes on offer and the distinct agents who sent them."""
    rows = rw.q("SELECT responder_broker_id b, listing_ids l FROM match_responses WHERE request_id=? AND listing_ids!='[]'", mr)
    homes = sum(len(json.loads(r["l"])) for r in rows)
    return homes, len({r["b"] for r in rows})


def _skip(rw, rid, listing_id, broker_id):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR IGNORE INTO renter_offer_skips(request_id,listing_id,broker_id,created_at)"
                     " VALUES (?,?,?,?)", (rid, str(listing_id), int(broker_id), rw.clock.t))
        conn.commit()


def _notice(rw, lang="vi", skip_hung=False):
    rid, mr, ids = rw.scene(lang=lang)
    if skip_hung:
        _skip(rw, rid, ids["e"], H)                  # Hung's only home: one home AND one agent fewer
    rw.clock.t = _first_offer(rw, mr) + 900          # first notice 15 minutes after the first offer
    bot = rw.tick()
    calls = _notice_calls(rw, bot, rid)
    assert len(calls) == 1, rw.told(bot)
    return rid, mr, calls[0]


# ---- message 1: saved ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", LANGS)
def test_saved_message_says_next_step_and_mini_app_and_has_no_offers_button_yet(rw, lang):
    feat, text = prod("renter.feat_renter"), prod("renter.renter_text")
    rid = rw.request(lang=lang, bridge=False)
    body, markup = feat._saved_view(rid, lang)
    assert text.get("saved", lang) in body and "✅" in body
    # RENTERCOPY 07/12 (A12): vi/en say the wait, the days and the last day ({until}); ru/zh/ko keep the 02/12 line
    assert text.get("saved_next", lang).split("—")[0] in body
    assert "Ember" in body or lang in text.COPY0707_LANGS
    assert text.get("saved_edit_hint", lang) in body
    assert "\n🏠 " in body, body
    assert rid.split(":", 1)[-1] in body, "the request code stays"
    web = _web(markup)
    assert len(web) == 1 and web[0].web_app.url.endswith("/v3/request/" + rid)
    assert web[0].text == text.get("btn_view_edit_request", lang)
    assert _offers_buttons(markup) == [], "no Compare offers before any offer"
    assert any(getattr(b, "callback_data", None) == "rb:close:" + rid for row in markup.inline_keyboard for b in row)


def test_saved_message_vi_words_and_request_line(rw):
    feat = prod("renter.feat_renter")
    rid = rw.request(lang="vi", bridge=False)
    body, _ = feat._saved_view(rid, "vi")
    assert body.startswith("Đã gửi nhu cầu thuê của bạn ✅\n🏠 ")      # RENTERCOPY 07/12 A13
    line = body.split("\n")[1]
    assert "tối đa" in line and "triệu" in line, line
    assert ("Mình đã gửi nhu cầu này tới các môi giới có căn khớp. Có đề xuất là mình nhắn bạn tại đây; nếu sau 30 phút "
            "chưa có, mình sẽ báo lại và gợi ý các căn đang có sẵn. Nhu cầu này có hiệu lực 7 ngày, tới ") in body
    # RENTERCOPY 07/12 (A14): the edit limit and the "before you send free times" lock are said
    assert "trong mini app (tối đa 3 lần, trước khi bạn gửi giờ rảnh): bấm <b>Xem / sửa nhu cầu</b> bên dưới." in body


def test_saved_message_shows_compare_offers_once_the_request_has_offers(rw):
    feat = prod("renter.feat_renter")
    rid, _mr, _ids = rw.scene()
    _, markup = feat._saved_view(rid, "vi")
    found = _offers_buttons(markup)
    assert len(found) == 1 and found[0].web_app.url.endswith("/v3/offers/" + rid)


# ---- message 2: offers notice -------------------------------------------------------------------------------------

def test_notice_vi_greets_counts_homes_and_agents_from_the_database(rw):
    rid, mr, call = _notice(rw, "vi")
    homes, agents = _db_counts(rw, mr)
    assert (homes, agents) == (5, 4), "harness: sample D is 5 homes from 4 agents"
    body = call["text"]
    assert body.startswith("Chào bạn 👋 Có <b>5 căn mới</b> hợp nhu cầu của bạn ("), body
    assert "do <b>4 môi giới</b> gửi." in body
    assert "Bấm <b>So sánh đề xuất</b> để xem ảnh, giá, vị trí từng căn." in body
    assert (call.get("kw") or {}).get("parse_mode") == "HTML", ("bold is HTML, never raw **", call)
    assert "**" not in body


def test_notice_agents_follow_exactly_the_counted_homes(rw):
    """Hung's only home is skipped: 4 homes AND 3 agents (the same list), not 4 homes and 4 agents."""
    _rid, _mr, call = _notice(rw, "en", skip_hung=True)
    assert "<b>4 new homes</b>" in call["text"] and "<b>3 agents</b>" in call["text"], call["text"]


def test_notice_payload_carries_brokers_recounted_at_send(rw):
    rid, _mr, _call = _notice(rw, "vi")
    rows = rw.q("SELECT payload FROM renter_message_queue WHERE request_id=? AND kind='notice:proposals'", rid)
    payload = json.loads(rows[0]["payload"])
    assert payload["count"] == 5 and payload["brokers"] == 4, payload


@pytest.mark.parametrize("lang", LANGS)
def test_notice_every_language_is_complete(rw, lang):
    _rid, _mr, call = _notice(rw, lang)
    body = call["text"]
    assert "5" in body and "4" in body and "{" not in body and "—" not in body.split("\n")[0], body
    assert "👋" in body and body.count("<b>") == body.count("</b>") >= 3
    text = prod("renter.renter_text")
    for kind in ("notice_offers_head", "notice_offers_next", "saved_next", "saved_edit_hint", "btn_view_edit_request",
                 "need_max", "need_move_in"):
        assert kind in text._TEXT[lang], (lang, kind)


def test_singular_and_russian_plural_forms():
    text = prod("renter.renter_text")
    one = text.notice_offers_text(1, 1, "", "en")
    assert "<b>1 new home</b>" in one and "<b>1 agent</b>" in one and "()" not in one
    assert "<b>1 căn mới</b>" in text.notice_offers_text(1, 1, "", "vi")
    ru = {n: text.notice_offers_text(n, n, "", "ru") for n in (1, 2, 5, 11, 21, 22)}
    assert "1 новый объект</b> от <b>1 риелтора" in ru[1]
    assert "2 новых объекта</b> от <b>2 риелторов" in ru[2]
    assert "5 новых объектов</b> от <b>5 риелторов" in ru[5]
    assert "11 новых объектов</b> от <b>11 риелторов" in ru[11]
    assert "21 новый объект</b> от <b>21 риелтора" in ru[21]
    assert "22 новых объекта</b> от <b>22 риелторов" in ru[22]
    assert not re.search(r"\{\w+\}", "".join(ru.values()))

"""RENTNOTIFY4 29/11 (owner popup): after the 'home changed' notice.
1 price / bedrooms notice carries 'Still want to view' / 'Skip this home' (once, only the request's renter);
2 a new value that breaks the budget / bedrooms is said in the notice and the home goes below the others;
3 a rented home cancels the renter's booked viewing of it (told inside the rented notice) and lists similar homes;
4 the broker who owns the home gets one short line about the renter's answer."""
import asyncio
import importlib
import json
import os
import time
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import db
from core import config
from db import renter as renter_db
from db import send_queue
from db.core import connect
from renter import feat_renter, feat_renter_dispatch, renter_listing_watch, renter_notify, renter_offers, renter_text
from renter import feat_renter_outbox as outbox
import test_rentnotify_29_11 as base

BROKER = base.BROKER
RENTER = 7770000
_N = [0]


@pytest.fixture(autouse=True)
def _fresh(tmp_path, monkeypatch):
    path = os.path.join(str(tmp_path), "rentnotify4.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "b7001", "Broker 7001")
    monkeypatch.setattr(renter_notify, "quiet_until", lambda t, path=None: t)


def _home(price=12_000_000, **kw):
    parsed = base._parsed(price_vnd=price, **kw)
    return db.create_listing(BROKER, raw_text="x", parsed=parsed, status="submitted")


def _request(fields=None, language="en"):
    _N[0] += 1
    return renter_db.create_request(RENTER + _N[0], "Rena", fields or {}, "need a home", language=language)


def _propose(rid, listing_ids, shortlist=()):
    mr = db.create_match_request(BROKER, "c:test%s" % _N[0], "need")
    from db import lead_priority
    lead_priority.ensure_round(mr)          # plan() would otherwise open it while it holds its own write lock
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_requests SET match_request_ids=? WHERE id=?", (json.dumps([mr]), rid))
        conn.execute(
            "INSERT INTO match_responses (id, request_id, responder_broker_id, listing_id, listing_ids,"
            " match_scores, messages, created_at, updated_at) VALUES (?,?,?,?,?,'{}','[]',?,?)",
            ("mresp:%s" % mr, mr, BROKER, listing_ids[0], json.dumps(listing_ids), time.time(), time.time()))
        for lid in shortlist:
            conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
                         (rid, BROKER, lid, time.time()))
        conn.commit()


def _uid(rid):
    return renter_db.get_request(rid)["renter_telegram_id"]


def _notice(rid, change=None):
    rows = [r for r in base._rows(rid) if change is None or r["p"]["change"] == change]
    assert rows, "no listing_changed notice for %s" % change
    return rows[-1]


def _content(row, rid, lang="en"):
    request = renter_db.get_request(rid)
    request["language"] = lang
    return outbox._content(row, request)


def _mark_sent(row):
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_message_queue SET sent_at=? WHERE id=?", (time.time(), row["id"]))
        conn.commit()


class _Query:
    def __init__(self, data, uid):
        self.data = data
        self.from_user = SimpleNamespace(id=uid)
        self.message = SimpleNamespace(reply_markup=object(), chat=SimpleNamespace(id=uid), message_id=1)
        self.answers, self.edits = [], []

    async def answer(self, text=None, **kwargs):
        self.answers.append(text)

    async def edit_message_text(self, body, reply_markup=None, parse_mode=None):
        self.edits.append(body)

    async def edit_message_reply_markup(self, reply_markup=None):
        self.edits.append(None)


def _tap(data, uid):
    query = _Query(data, uid)
    update = SimpleNamespace(callback_query=query, effective_user=SimpleNamespace(id=uid, language_code="en"),
                             effective_chat=SimpleNamespace(id=uid), effective_message=None)
    asyncio.run(feat_renter._dispatch_callback(update, SimpleNamespace(user_data={})))
    return query


def _skips(rid):
    with closing(connect()) as conn:
        return [tuple(r) for r in conn.execute("SELECT listing_id,broker_id FROM renter_offer_skips WHERE request_id=?",
                                               (rid,))]


def _broker_rows(kind):
    with closing(connect()) as conn:
        return [dict(r, p=json.loads(r["payload"])) for r in conn.execute("SELECT * FROM send_queue WHERE kind=?", (kind,))]


def _sent_text(text_kind_chat=BROKER):
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=AsyncMock()))
    asyncio.run(feat_renter_dispatch.send_tick(ctx))
    return [call.kwargs["text"] for call in ctx.bot.send_message.call_args_list if call.kwargs["chat_id"] == text_kind_chat]


def _book(rid, listing_ids, slot=None, broker=BROKER):
    slot = slot or time.time() + 86400
    viewing = db.create_viewing(broker, client_name="Rena", listing_ids=list(listing_ids), scheduled_at=slot)
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_contact_intents (request_id,broker_id,status,created_at,viewing_id,slot_at,"
                     "updated_at) VALUES (?,?,'booked',?,?,?,?)", (rid, broker, time.time(), viewing, slot, time.time()))
        conn.commit()
    return viewing


def _intent(rid):
    with closing(connect()) as conn:
        return dict(conn.execute("SELECT * FROM renter_contact_intents WHERE request_id=?", (rid,)).fetchone())


def _viewing_status(viewing):
    with closing(connect()) as conn:
        return conn.execute("SELECT status FROM viewings WHERE id=?", (viewing,)).fetchone()[0]


# ---------------------------------------------------------------------------------------------- 1: two buttons
def test_price_and_bedrooms_notices_carry_keep_and_skip_after_the_offers_button():
    lid, rid = base._scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    db.update_listing_field(lid, "bedrooms", 3)
    for change in ("price", "bedrooms"):
        row = _notice(rid, change)
        body, markup = _content(row, rid)
        assert "/offers/" in markup.inline_keyboard[0][0].web_app.url          # the way into the proposals stays first
        pair = markup.inline_keyboard[1]
        assert [b.text for b in pair] == ["Still want to view", "Skip this home"]
        assert [b.callback_data for b in pair] == ["rb:lc:k:%s" % row["id"], "rb:lc:s:%s" % row["id"]]
    db.set_listing_status(lid, "rented")
    _body, markup = _content(_notice(rid, "rented"), rid)
    assert len(markup.inline_keyboard) == 1                                    # a rented home has nothing to keep


def test_skip_writes_the_same_skip_row_as_the_offers_page_and_tells_the_broker():
    lid, rid = base._scene(via="proposal")
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    query = _tap("rb:lc:s:%s" % row["id"], _uid(rid))
    assert _skips(rid) == [(lid, BROKER)]
    assert query.edits == [renter_text.listing_change_more("en", "skip_ack")]
    note = _broker_rows("renter_home_reply")
    assert len(note) == 1 and note[0]["broker_id"] == BROKER and note[0]["p"]["choice"] == "skip"


def test_skip_of_a_shortlist_only_home_is_written_directly():
    lid, rid = base._scene()                       # held by the shortlist only: the offers page has no row for it
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:s:%s" % row["id"], _uid(rid))
    assert _skips(rid) == [(lid, BROKER)]
    with closing(connect()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM renter_shortlist WHERE request_id=?", (rid,)).fetchone()[0] == 0


def test_keep_changes_nothing_but_the_broker_hears_it_in_vietnamese_with_his_pronoun():
    lid, rid = base._scene()
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (BROKER,))
        conn.commit()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    query = _tap("rb:lc:k:%s" % row["id"], _uid(rid))
    assert _skips(rid) == [] and query.edits == [renter_text.listing_change_more("en", "keep_ack")]
    texts = _sent_text()
    from db import renter_ended
    title = renter_listing_watch._title(lid, "vi")
    # FINAL345: a title that already starts with "Căn" is not prefixed with a second "căn".
    home = ("c" + title[1:]) if title.startswith("Căn ") else "căn " + title
    assert texts == ["Khách %s vẫn muốn xem %s với giá mới." % (renter_ended.short_name("R"), home)]


def test_second_tap_does_nothing_and_does_not_queue_a_second_line():
    lid, rid = base._scene(via="proposal")
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:k:%s" % row["id"], _uid(rid))
    with closing(connect()) as conn:
        conn.execute("UPDATE send_queue SET status='sent', sent_at=? WHERE kind='renter_home_reply'", (time.time(),))
        conn.commit()
    again = _tap("rb:lc:s:%s" % row["id"], _uid(rid))                          # another button of the same notice
    assert _skips(rid) == []
    assert again.edits == [None]                                               # stale: buttons removed, nothing else
    assert [r["status"] for r in _broker_rows("renter_home_reply")] == ["sent"]


def test_another_renter_cannot_answer_for_this_request():
    lid, rid = base._scene(via="proposal")
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:s:%s" % row["id"], _uid(rid) + 99)
    assert _skips(rid) == [] and _broker_rows("renter_home_reply") == []


def test_answer_after_the_request_was_closed_is_refused():
    lid, rid = base._scene(via="proposal")
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    renter_db.close_request(rid)
    query = _tap("rb:lc:s:%s" % row["id"], _uid(rid))
    assert _skips(rid) == [] and _broker_rows("renter_home_reply") == []
    assert query.edits == [renter_text.get("already_closed", "en")]


def test_price_back_before_sending_drops_the_notice_and_its_buttons_cannot_answer():
    lid = _home()
    rid = _request({})
    _propose(rid, [lid])
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    db.update_listing_field(lid, "price_vnd", 12_000_000)
    row = _notice(rid, "price")
    assert [d for d in renter_notify.outbox_batch(time.time() + 10) if d["row"]["kind"] == "notice:listing_changed"] == []
    assert renter_listing_watch.answer(row["id"], _uid(rid), "s", time.time()) == ("stale", None)   # never sent
    assert _skips(rid) == []


def test_answer_survives_a_reload_of_the_module():
    lid, rid = base._scene(via="proposal")
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    importlib.reload(renter_listing_watch)
    assert renter_listing_watch.answer(row["id"], _uid(rid), "k", time.time())[0] == "ok"


def test_broker_who_switched_match_notices_off_hears_nothing(monkeypatch):
    lid, rid = base._scene()
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET notify_match=0 WHERE user_id=?", (BROKER,))
        conn.commit()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:k:%s" % row["id"], _uid(rid))
    assert _broker_rows("renter_home_reply") == []


def test_broker_quiet_hours_hold_the_line(monkeypatch):
    lid, rid = base._scene()
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:k:%s" % row["id"], _uid(rid))
    from db import notify
    monkeypatch.setattr(notify, "broker_quiet_until", lambda broker_id, now, path=None: now + 3600)
    assert _sent_text() == []
    with closing(connect()) as conn:                      # held: the row is pushed to the end of the quiet hours
        conn.execute("UPDATE send_queue SET next_try_at=0 WHERE kind='renter_home_reply'")
        conn.commit()
    monkeypatch.setattr(notify, "broker_quiet_until", lambda broker_id, now, path=None: now)
    assert len(_sent_text()) == 1


# ---------------------------------------------------------------------------------- 2: breaks a hard want
BUDGET = {"budget_max": 13_000_000, "accepted_bedrooms": [2]}


def test_price_over_budget_is_said_in_every_language():
    lid = _home()
    rid = _request(BUDGET)
    _propose(rid, [lid], shortlist=[lid])
    db.update_listing_field(lid, "price_vnd", 15_000_000)
    row = _notice(rid, "price")
    assert "over your budget of %s" % renter_text.money(13, "en") in _content(row, rid, "en")[0]
    assert "vượt ngân sách %s của bạn" % renter_text.money(13, "vi") in _content(row, rid, "vi")[0]
    for lang in ("ko", "zh", "ru"):
        text = _content(row, rid, lang)[0]
        assert "{" not in text and renter_text.money(13, lang) in text


def test_price_inside_the_budget_keeps_the_plain_sentence():
    lid = _home()
    rid = _request(BUDGET)
    _propose(rid, [lid], shortlist=[lid])
    db.update_listing_field(lid, "price_vnd", 12_900_000)
    body = _content(_notice(rid, "price"), rid)[0]
    assert "budget" not in body and "is now" in body


def test_bedrooms_no_longer_matching_is_said():
    lid = _home()
    rid = _request(BUDGET)
    _propose(rid, [lid], shortlist=[lid])
    db.update_listing_field(lid, "bedrooms", 3)
    row = _notice(rid, "bedrooms")
    assert "no longer matches what you need" in _content(row, rid, "en")[0]
    assert "không còn khớp nhu cầu của bạn" in _content(row, rid, "vi")[0]


def test_bedrooms_change_that_still_fits_keeps_the_plain_sentence():
    lid = _home()
    rid = _request({"budget_max": 13_000_000, "accepted_bedrooms": [2, 3]})
    _propose(rid, [lid], shortlist=[lid])
    db.update_listing_field(lid, "bedrooms", 3)
    assert "not the number" not in _content(_notice(rid, "bedrooms"), rid)[0]


def test_over_budget_home_moves_below_the_others_and_carries_a_label_in_the_offers_page_data():
    fields = dict(BUDGET, areas=["Hai Chau"], property_type="apartment")
    worse = _home(12_000_000, district="Son Tra", property_type="house")        # fits less (area, type)
    mover = _home(12_500_000)                                                   # fits everything today
    rid = _request(fields)
    _propose(rid, [mover, worse])
    request = renter_db.get_request(rid)
    _stats, before = renter_offers.hub_offers(request, time.time())
    assert [h["title"] for h in before][0] == renter_offers.safe_title(
        renter_offers.schema.normalize_parsed(db.get_listing(mover)["parsed"]), "en")
    db.update_listing_field(mover, "price_vnd", 13_500_000)                      # 4% over: still scores 4/5, ahead of 3/5
    _stats, after = renter_offers.hub_offers(request, time.time())
    assert [h["over_budget"] for h in after] == [False, True]                    # the flagged one is last, not removed
    assert "Over your budget" in after[-1]["fit_reason_text"]
    assert after[0]["over_budget"] is False


def test_skipped_home_leaves_the_proposals_for_the_page_too():
    lid = _home()
    keep = _home(12_500_000)
    rid = _request(BUDGET)
    _propose(rid, [lid, keep], shortlist=[lid])
    db.update_listing_field(lid, "price_vnd", 13_500_000)
    row = _notice(rid, "price")
    _mark_sent(row)
    _tap("rb:lc:s:%s" % row["id"], _uid(rid))
    _stats, homes = renter_offers.hub_offers(renter_db.get_request(rid), time.time())
    assert len(homes) == 1


# ------------------------------------------------------------------------------------- 3: rented + viewing
def test_rented_home_cancels_the_booked_viewing_and_tells_renter_and_broker_once():
    lid = _home()
    other = _home(11_000_000)
    rid = _request(BUDGET)
    _propose(rid, [lid, other], shortlist=[lid])
    viewing = _book(rid, [lid])
    db.set_listing_status(lid, "rented")
    assert _viewing_status(viewing) == "cancelled" and _intent(rid)["status"] == "cancelled"
    with closing(connect()) as conn:                                            # no second renter message about it
        live = conn.execute("SELECT COUNT(*) FROM renter_message_queue WHERE request_id=? AND kind='notice:viewing_changed'"
                            " AND failed_at IS NULL", (rid,)).fetchone()[0]
    assert live == 0
    row = _notice(rid, "rented")
    assert row["p"]["viewing_cancelled"]["viewing_id"] == viewing
    body, markup = _content(row, rid)
    slot = outbox._at(row["p"]["viewing_cancelled"]["slot_at"], "en")
    assert "has just been rented" in body and "Your viewing at %s for this home is cancelled." % slot in body
    note = _broker_rows("renter_viewing_cancelled")
    assert len(note) == 1 and note[0]["broker_id"] == BROKER and note[0]["p"]["home_rented"] is True
    texts = _sent_text()
    assert len(texts) == 1 and texts[0].startswith("Căn ") and "đã được đánh dấu «Đã thuê». Lịch xem lúc" in texts[0]
    assert "của khách" in texts[0] and "đã tự động hủy" in texts[0]


def test_viewing_with_other_homes_stays_and_a_past_viewing_is_left_alone():
    lid, other = _home(), _home(11_000_000)
    rid = _request(BUDGET)
    _propose(rid, [lid, other], shortlist=[lid, other])
    viewing = _book(rid, [lid, other])
    db.set_listing_status(lid, "rented")
    assert _viewing_status(viewing) != "cancelled" and _intent(rid)["status"] == "booked"
    assert _broker_rows("renter_viewing_cancelled") == []
    lid2 = _home()
    rid2 = _request(BUDGET)
    _propose(rid2, [lid2], shortlist=[lid2])
    old = _book(rid2, [lid2], slot=time.time() - 3600)
    db.set_listing_status(lid2, "rented")
    assert _viewing_status(old) != "cancelled" and _intent(rid2)["status"] == "booked"


def test_rented_notice_lists_at_most_three_similar_homes_without_broker_details():
    lid = _home()
    similar = [_home(11_000_000 + i * 100_000) for i in range(4)]
    rid = _request(BUDGET)
    _propose(rid, [lid] + similar, shortlist=[lid])
    db.set_listing_status(lid, "rented")
    body = _content(_notice(rid, "rented"), rid)[0]
    assert "Similar homes still available:" in body
    assert body.count("• ") == 3
    for secret in ("Broker 7001", "b7001", str(BROKER)):
        assert secret not in body


def test_similar_homes_skip_over_budget_skipped_and_rented_ones_and_no_promise_when_none():
    lid = _home()
    over = _home(20_000_000)
    rid = _request(BUDGET)
    _propose(rid, [lid, over], shortlist=[lid])
    db.set_listing_status(lid, "rented")
    body = _content(_notice(rid, "rented"), rid)[0]
    assert "Similar" not in body and "•" not in body                            # nothing fitting: no promise
    lid2, ok, skipped = _home(), _home(11_000_000), _home(11_200_000)
    rid2 = _request(BUDGET)
    _propose(rid2, [lid2, ok, skipped], shortlist=[lid2])
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_offer_skips(request_id,listing_id,broker_id,created_at) VALUES (?,?,?,?)",
                     (rid2, skipped, BROKER, time.time()))
        conn.commit()
    db.set_listing_status(lid2, "rented")
    assert _content(_notice(rid2, "rented"), rid2)[0].count("• ") == 1


def test_rented_then_opened_again_before_sending_still_tells_the_cancelled_viewing():
    lid = _home()
    rid = _request(BUDGET)
    _propose(rid, [lid], shortlist=[lid])
    viewing = _book(rid, [lid])
    db.set_listing_status(lid, "rented")
    db.set_listing_status(lid, "submitted")
    due = [d for d in renter_notify.outbox_batch(time.time() + 10) if d["row"]["kind"] == "notice:listing_changed"]
    assert len(due) == 1
    body = outbox._content(due[0]["row"], dict(due[0]["request"], language="en"))[0]
    assert "was cancelled earlier" in body and "available again" in body and "Similar" not in body
    assert _viewing_status(viewing) == "cancelled"                              # opening again does not bring it back


def test_rented_without_a_booked_viewing_is_the_old_notice():
    lid = _home()
    rid = _request(BUDGET)
    _propose(rid, [lid], shortlist=[lid])
    db.set_listing_status(lid, "rented")
    row = _notice(rid, "rented")
    assert "viewing_cancelled" not in row["p"] and "viewing" not in _content(row, rid)[0].lower()
    assert _broker_rows("renter_viewing_cancelled") == []


@pytest.mark.parametrize("lang", ["en", "vi", "ko", "zh", "ru"])
def test_every_new_phrase_exists_in_every_language(lang):
    for key in ("price_over", "bedrooms_miss", "cancelled", "cancelled_reopened", "similar", "keep", "skip",
                "keep_ack", "skip_ack", "over_budget", "bedrooms_miss_flag"):
        assert renter_text.listing_change_more(lang, key)
    text = renter_text.listing_changed_text(lang, "price", "H", 12_000_000, 15_000_000, budget=13_000_000)
    assert "{" not in text and "H" in text
    text = renter_text.listing_changed_text(lang, "rented", "H", at="10:00 01/12", similar=[("A", "11M")])
    assert "{" not in text and "10:00 01/12" in text and "A" in text

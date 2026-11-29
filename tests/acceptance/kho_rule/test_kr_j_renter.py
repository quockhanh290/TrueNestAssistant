"""Rule J in the client bot: k_ codes, pins and 'Xin xem'. Spec 2.J."""
import asyncio
import datetime
import types

from khorule_renter_harness import (  # noqa: F401
    INCOMPLETE, L, M, T, app, ask, kho, no_ops_send, pair, prod, put, responses, rw, stock_ok,
)
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser

UID = 886511


class Chat:
    def __init__(self, rw):
        self.rw, self.out, self.answers, self.uid, self.code = rw, [], [], UID, "en"

    def tap(self, data):
        """The real callback router of the client bot."""
        self.rw.bind()
        user, chat = FakeUser(UID, "en"), FakeChat(UID)
        msg = FakeMessage(self, chat, user, text="x")
        update = FakeUpdate(user, chat, query=FakeQuery(self, data, user, msg))
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data={}, chat_data={}, application=None, args=[],
                                    job_queue=None)
        asyncio.run(prod("renter.feat_renter").on_callback(update, ctx))


def attach(rw, lid):
    from db import public_stock
    chat = Chat(rw)
    chat.tap("rb:kp:" + public_stock.start_code(lid))
    # UX bot khach dot 1 (feat_renter.py:1133, 1687): the pin is written when the renter sends (rb:ok), and
    # sending needs one viewing slot. The bot's check_band reads vntime.now() (real clock; the world fixes only
    # time.time), so the slot is 3 days ahead of the real day; the draft token is read off the last buttons.
    token = chat.out[-1]["markup"].inline_keyboard[0][0].callback_data.split(":")[2]
    from db import vntime
    day = vntime.now().date() + datetime.timedelta(days=3)
    chat.tap("rb:kw:%s:%s:m" % (token, day.strftime("%Y%m%d")))
    # the contact steps want typed text; the draft is moved to the confirm step the way _save does (rb:ok only
    # works at "confirm", feat_renter.py:1583)
    stamp = vntime.now().timestamp()
    draft = prod("db.renter").get_draft(UID, stamp)
    prod("db.renter").save_draft(UID, draft["token"], "confirm",
                                 dict(draft["parsed_fields"], kho_channel="phone", kho_contact="0909000111"),
                                 draft["original_text"], draft["language"], stamp)
    chat.tap("rb:ok:" + token)


def units(rw):
    rw.bind()
    return prod("renter.renter_stock").stock_units(prod("db.renter").get_active_request(UID))


def test_j_old_code_attaches_the_home_at_its_current_price(rw):
    dear, cheap = pair(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    attach(rw, dear)
    assert [(u["rep"]["id"], u["price_vnd"]) for u in units(rw)] == [(cheap, 11 * M)]


def test_j_code_of_an_incomplete_main_copy_attaches(rw):
    _, cheap = pair(rw, low_over=INCOMPLETE)
    rw.request(tg=UID, lang="en", bridge=False)
    attach(rw, cheap)
    assert [(u["rep"]["id"], u["price_vnd"]) for u in units(rw)] == [(cheap, 11 * M)]


def test_j_a_pin_follows_a_cheaper_copy_that_came_later(rw):
    old = put(rw, L, 12 * M, ["later-1", "later-2"])
    rw.request(tg=UID, lang="en", bridge=False)
    attach(rw, old)
    assert [u["rep"]["id"] for u in units(rw)] == [old]
    new = put(rw, T, 11 * M, ["later-1", "later-2"])
    assert [u["rep"]["id"] for u in units(rw)] == [new]


def test_j_a_pin_follows_when_its_copy_is_rented(rw):
    dear, cheap = pair(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    attach(rw, cheap)
    assert units(rw)
    rw.set_status(cheap, "rented")
    assert [(u["rep"]["id"], u["price_vnd"]) for u in units(rw)] == [(dear, 12 * M)]


def test_j_ask_reaches_the_broker_of_the_shown_price(app, rw):
    _dear, cheap = pair(rw, low_over=INCOMPLETE)
    rid = rw.request()
    [item] = stock_ok(app, rid)["items"]
    assert item["price_vnd"] == 11 * M
    status, body = ask(app, rid, [item["key"]])
    assert status == 200, body
    assert responses(rw, rw.mr_of(rid)).get(T) == [cheap]
    assert (T, cheap) in [(r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)]


def test_j_ask_reaches_a_main_copy_that_fails_the_filter(app, rw):
    dear, cheap = pair(rw, low_over={"district": "Sơn Trà", "ward": None})  # another area than the renter's (74: not empty rooms)
    rid = rw.request()
    from khorule_renter_harness import one_home_that_fails_the_filter
    one_home_that_fails_the_filter(rw, rid, dear, cheap)
    [item] = stock_ok(app, rid)["items"]
    assert ask(app, rid, [item["key"]])[0] == 200
    assert responses(rw, rw.mr_of(rid)).get(T) == [cheap]


def test_j_a_key_seen_before_the_price_dropped_still_works(app, rw):
    put(rw, L, 12 * M, ["key-1", "key-2"])
    rid = rw.request()
    [before] = stock_ok(app, rid)["items"]
    new = put(rw, T, 11 * M, ["key-1", "key-2"])
    status, body = ask(app, rid, [before["key"]])
    assert status == 200, (status, body)
    assert responses(rw, rw.mr_of(rid)).get(T) == [new]

"""SECRETARY 29/11 (Khanh): Telegram Business secretary of the broker bot.

Decision: the bot NEVER writes to a customer by itself; it prepares a card for the broker and sends only when the broker
taps.  Tests go through the real handlers (feat_secretary.on_business_update / sweep_job / sec_cb) with updates built by
telegram.Update.de_json from the Bot API shape (rights arrive in api_kwargs on PTB 21.6), a recording fake bot, the real DB
and a clock moved at the time source (vntime.now).
"""
import asyncio
import datetime as dt
import gc
import importlib
import os
import pathlib
import re
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ApplicationHandlerStop

import db
from core import config
from db import vntime

A, B = 78401, 78402          # registered brokers
STRANGER = 78499             # connects the bot but is not a broker
CONN, CONN_B = "BC-A-1", "BC-B-1"
CUST1, CUST2 = 5001, 5002
ROOT = pathlib.Path(__file__).resolve().parents[1]
NEED_FULL = "em đang tìm nhà 2PN ở Sơn Trà dưới 15tr, dọn vào 2026-12-15"
NEED_NO_BUDGET = "em đang tìm nhà 2PN ở Sơn Trà"
NEED_EN = "Hi, looking for 2 bedroom apartment in My Khe, budget 600 USD"


# ---------------------------------------------------------------- fixtures and helpers
# SECEMBER 15/12 (lượt 6): connecting sends «Đã bật chế độ thư ký ✅» + two follow-up messages (scope, catalogue)
ACT = 3


class Clock:
    def __init__(self):
        self.t = dt.datetime(2026, 11, 29, 10, 0, tzinfo=vntime.VN_TZ).timestamp()

    def advance(self, seconds):
        self.t += seconds


class FakeBot:
    """Records every send; business_connection_id is None for the broker's own chat with the bot."""

    def __init__(self):
        self.calls = []
        self.fail_business = False
        self.fail_own = False        # the broker's own chat refuses sends (bot blocked, network)
        self.fail_delete = False
        self.deleted = []
        self._next = 100

    async def send_message(self, chat_id, text, reply_markup=None, business_connection_id=None, **kw):
        if business_connection_id and self.fail_business:
            raise TelegramError("Bad Request: BUSINESS_PEER_USAGE_MISSING")
        if not business_connection_id and self.fail_own:
            raise TelegramError("Forbidden: bot was blocked by the user")
        self._next += 1
        self.calls.append({"chat_id": chat_id, "text": text, "markup": reply_markup,
                           "business_connection_id": business_connection_id, "message_id": self._next,
                           "silent": bool(kw.get("disable_notification"))})
        return SimpleNamespace(message_id=self._next)

    async def delete_message(self, chat_id, message_id):
        if self.fail_delete:
            raise TelegramError("Bad Request: message can't be deleted")
        self.deleted.append((chat_id, message_id))

    def business(self):
        return [c for c in self.calls if c["business_connection_id"]]

    def to(self, chat_id):
        return [c for c in self.calls if c["chat_id"] == chat_id and not c["business_connection_id"]]


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    if os.path.exists(config.DB_PATH):
        import tempfile
        tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
        if not os.path.normcase(os.path.realpath(config.DB_PATH)).startswith(tmp_root + os.sep):
            raise RuntimeError(f"refusing to reset a DB outside the temp dir: {config.DB_PATH}")
        for _try in range(40):   # T2RED8 15/12: on Windows a connection of the previous test can still hold the file for a moment (tier 2: WinError 32)
            try:
                os.remove(config.DB_PATH)
                break
            except PermissionError:
                gc.collect()
                __import__("time").sleep(0.25)
        else:
            os.remove(config.DB_PATH)
    db.init_db()
    from core import broker_lang
    broker_lang.forget()      # the cache is keyed by DB path, and every test reuses the same path: a language left by
    #                           another file (a broker who chose English) must not leak into this DB
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
        db.set_tier(broker, "premium", days=0)   # SECEMBER 14/12 (Khanh): the secretary is Premium only
        from db import secretary_auto        # SECEMBER lượt 3: auto-ask is on by default; these tests are tap-only
        # SECNOTIFY 15/12: these tests count the broker's messages; the "did not answer" lines are tested in
        # test_secnotify_15_12.py, so they are switched off here
        secretary_auto.set_settings(broker, {"enabled": False, "notify_silent": "off"})
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    # SECRETARY2 04/12: the secretary is limited to configured test accounts.
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({A, B, STRANGER}), raising=False)
    yield
    gc.collect()


@pytest.fixture()
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(c.t, vntime.VN_TZ))
    return c


@pytest.fixture()
def bot():
    return FakeBot()


@pytest.fixture()
def feat():
    from broker_clients import feat_secretary
    return feat_secretary


def sql(query, args=()):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, args).fetchall()
        conn.commit()
        return [dict(r) for r in rows]


def listing(uid=A, price=9_000_000, photos=True, district="Sơn Trà", bedrooms=2):
    parsed = {"district": district, "bedrooms": bedrooms}
    if price:
        parsed["price_vnd"] = price
    return db.create_listing(uid, status="submitted", parsed=parsed, photo_file_ids=["photo"] if photos else [])


def conn_update(conn_id=CONN, user_id=A, enabled=True, rights="9.0", clock_t=None, update_id=1):
    data = {"id": conn_id, "user": {"id": user_id, "is_bot": False, "first_name": "Khanh"}, "user_chat_id": user_id,
            "date": int(clock_t or 1_700_000_000), "is_enabled": enabled}
    if rights == "9.0":    # Bot API 9.0 shape: rights object (PTB 21.6 keeps it in api_kwargs), can_reply kept for old clients
        data["rights"] = {"can_reply": True, "can_read_messages": True}
        data["can_reply"] = True
    elif rights == "no_reply":
        data["rights"] = {"can_reply": False, "can_read_messages": True}
        data["can_reply"] = False
    else:                  # Bot API 7.x shape
        data["can_reply"] = True
    return Update.de_json({"update_id": update_id, "business_connection": data}, None)


def msg_update(text, sender=CUST1, chat=CUST1, name="Anna", conn_id=CONN, when=None, chat_type="private", bot_sender=False,
               edited=False, message_id=1, update_id=2):
    message = {"message_id": message_id, "date": int(when), "chat": {"id": chat, "type": chat_type, "first_name": name},
               "from": {"id": sender, "is_bot": bot_sender, "first_name": name}, "text": text,
               "business_connection_id": conn_id}
    key = "edited_business_message" if edited else "business_message"
    return Update.de_json({"update_id": update_id, key: message}, None)


def deleted_update(message_ids, chat=CUST1, conn_id=CONN):
    return Update.de_json({"update_id": 3, "deleted_business_messages": {
        "business_connection_id": conn_id, "chat": {"id": chat, "type": "private", "first_name": "Anna"},
        "message_ids": message_ids}}, None)


def ctx_for(bot):
    return SimpleNamespace(bot=bot, user_data={})


def dispatch(feat, bot, update):
    """Run the business handler; it must always end with ApplicationHandlerStop (no other handler sees a business update)."""
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(feat.on_business_update(update, ctx_for(bot)))


def sweep(feat, bot):
    asyncio.run(feat.sweep_job(ctx_for(bot)))


def tap(feat, bot, data, user=A):
    """A broker's tap on an inline button of the secretary.  -> toasts [(text, show_alert)]."""
    toasts, edits = [], []

    async def answer(text=None, show_alert=False, **kw):
        toasts.append((text, show_alert))

    async def edit_markup(reply_markup=None, **kw):
        edits.append(("markup", reply_markup))

    async def edit_text(text, **kw):
        edits.append(("text", text))

    q = SimpleNamespace(data=data, from_user=SimpleNamespace(id=user), answer=answer,
                        edit_message_reply_markup=edit_markup, edit_message_text=edit_text)
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(feat.sec_cb(SimpleNamespace(callback_query=q), ctx_for(bot)))
    return SimpleNamespace(toasts=toasts, edits=edits)


def connect_broker(feat, bot, clock, conn_id=CONN, user_id=A, rights="9.0"):
    dispatch(feat, bot, conn_update(conn_id, user_id, True, rights, clock.t))


def customer_says(feat, bot, clock, text, **kw):
    dispatch(feat, bot, msg_update(text, when=clock.t, **kw))


def make_card(feat, bot, clock, text=NEED_FULL, cust=CUST1, name="Anna", conn_id=CONN):
    """Customer writes a need; 61 s later the sweep sends ONE card.  -> the card dict."""
    customer_says(feat, bot, clock, text, sender=cust, chat=cust, name=name, conn_id=conn_id)
    clock.advance(61)
    before = len(bot.calls)
    sweep(feat, bot)
    assert len(bot.calls) == before + 1
    cards = sql("SELECT card_id FROM business_cards ORDER BY created_at DESC, rowid DESC")
    return db.secretary.get_card(cards[0]["card_id"])


def buttons(call):
    return [b.text for row in call["markup"].inline_keyboard for b in row]


def cb_of(call, label_start):
    for row in call["markup"].inline_keyboard:
        for b in row:
            if b.text.startswith(label_start):
                return b.callback_data
    raise AssertionError(f"no button {label_start!r} in {buttons(call)}")


# ---------------------------------------------------------------- 1. connection
def test_connection_of_unregistered_person_only_points_to_registration(feat, bot, clock):
    dispatch(feat, bot, conn_update("BC-X", STRANGER, True, "9.0", clock.t))
    assert [c["chat_id"] for c in bot.calls] == [STRANGER]
    assert "đã đăng ký TrueNest" in bot.calls[0]["text"]       # feat_secretary.T_NOT_BROKER
    assert bot.calls[0]["markup"] is None
    assert sql("SELECT * FROM business_connections") == []


def test_connection_of_broker_is_stored_and_explained(feat, bot, clock):
    connect_broker(feat, bot, clock)
    rows = sql("SELECT * FROM business_connections")
    assert [(r["connection_id"], r["broker_id"], r["can_reply"], r["is_enabled"]) for r in rows] == [(CONN, A, 1, 1)]
    assert '"can_read_messages": true' in rows[0]["rights_json"]    # rights object read from api_kwargs
    first = bot.calls[0]
    assert first["chat_id"] == A and first["business_connection_id"] is None
    assert "Em chỉ gửi tin nhắn cho khách khi bạn xác nhận" in first["text"]
    assert [b.callback_data for row in first["markup"].inline_keyboard for b in row] == ["sec:off"]
    assert [b.text for row in first["markup"].inline_keyboard for b in row] == ["Tắt chế độ thư ký"]
    assert len(bot.calls) == ACT                                  # SECEMBER 15/12: + scope and catalogue messages (own file)


def test_connection_without_reply_right_is_stored_as_cannot_reply(feat, bot, clock):
    dispatch(feat, bot, conn_update(CONN, A, True, "7.x", clock.t))        # no rights object at all
    assert sql("SELECT can_reply FROM business_connections")[0]["can_reply"] == 0
    dispatch(feat, bot, conn_update("BC-NR", B, True, "no_reply", clock.t))
    assert sql("SELECT can_reply FROM business_connections WHERE connection_id='BC-NR'")[0]["can_reply"] == 0
    assert "chưa được cấp quyền gửi tin nhắn thay" in bot.to(B)[0]["text"]


def test_second_connection_update_does_not_explain_again(feat, bot, clock):
    connect_broker(feat, bot, clock)
    connect_broker(feat, bot, clock)
    assert len(bot.to(A)) == ACT
    assert len(sql("SELECT * FROM business_connections")) == 1


def test_allowed_updates_ask_for_business_types_and_keep_the_default_ones():
    from broker_clients import feat_tg_business as tg_business
    got = tg_business.allowed_updates()
    for name in ("business_connection", "business_message", "edited_business_message", "deleted_business_messages",
                 "message", "callback_query", "my_chat_member"):
        assert name in got
    assert "chat_member" not in got and "message_reaction" not in got   # Telegram's default leaves these out


# ---------------------------------------------------------------- 2. what is read, what stays silent
def test_greeting_is_silent_nothing_stored_nothing_sent(feat, bot, clock):
    connect_broker(feat, bot, clock)
    sent_before = len(bot.calls)
    for text in ("Chào chị ạ", "hôm nay ăn gì", "Hello how are you"):
        customer_says(feat, bot, clock, text)
    clock.advance(300)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_inbox") == [] and sql("SELECT * FROM business_cards") == []
    assert len(bot.calls) == sent_before


def test_full_need_makes_one_correct_card_after_the_batching_window(feat, bot, clock):
    listing(A)
    listing(A, price=11_000_000)
    listing(A, photos=False)                 # no photo: not sendable, not counted
    listing(A, district="Hải Châu")          # other district
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(30)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == []        # still gathering (60 s of quiet)
    clock.advance(31)
    sweep(feat, bot)
    card_msgs = bot.to(A)[ACT:]
    assert len(card_msgs) == 1
    text = card_msgs[0]["text"]
    assert "Khách: Anna" in text and "Khách đã cung cấp đủ thông tin chính" in text
    assert "2 căn của" in text and "dọn vào 15/12/2026" in text
    assert "Em chưa gửi tin nhắn nào cho khách" in text
    assert buttons(card_msgs[0]) == ["Gửi căn phù hợp", "Lưu khách", "Bỏ qua"]     # nothing missing: no "Gửi câu hỏi"
    sweep(feat, bot)
    assert len(bot.to(A)[ACT:]) == 1                          # one card, not one per sweep
    assert bot.business() == []


def test_messages_of_the_same_customer_are_gathered_into_one_card(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "em đang tìm nhà 2PN ở Sơn Trà", message_id=1)
    clock.advance(20)
    customer_says(feat, bot, clock, "dưới 15tr ạ", message_id=2)       # not a request alone: follow-up of the open one
    clock.advance(61)
    sweep(feat, bot)
    cards = sql("SELECT request_text FROM business_cards")
    assert len(cards) == 1 and "dưới 15tr" in cards[0]["request_text"]
    assert "Cần hỏi thêm: ngày dọn vào" in bot.to(A)[ACT]["text"]       # budget came from the second message


def test_missing_fields_become_the_right_question_in_vietnamese(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    shown = bot.to(A)[ACT]
    assert "Cần hỏi thêm: ngân sách, ngày dọn vào" in shown["text"]
    assert buttons(shown)[0] == "Gửi câu hỏi"
    tap(feat, bot, cb_of(shown, "Gửi câu hỏi"))
    (sent,) = bot.business()
    assert sent["chat_id"] == CUST1 and sent["business_connection_id"] == CONN
    # db.secretary.CLIENT_TEXT ask_intro + ask_budget + ask_move_in (order: budget, area, bedrooms, move_in)
    assert sent["text"] == ("Chào anh/chị, để tìm căn phù hợp với nhu cầu của anh/chị, anh/chị cho em xin thêm vài thông tin nhé:\n"
                            "- Ngân sách tối đa mỗi tháng khoảng bao nhiêu ạ?\n"
                            "- Anh/chị dự định chuyển vào ngày nào ạ?")
    assert sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card["card_id"],))[0]["ask_sent_at"] == clock.t


def test_missing_fields_question_in_english_for_an_english_customer(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_EN)
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    (sent,) = bot.business()
    # db.secretary.CLIENT_TEXT ask_intro (en, with the customer's first name) + ask_move_in; budget, area, bedrooms were read
    assert sent["text"] == ("Hi, Anna! To find the right place for you, could you tell me a bit more:\n"
                            "- When would you like to move in?")


def test_matches_message_has_at_most_five_own_listings_and_a_share_link(feat, bot, clock):
    mine = [listing(A, price=9_000_000 + i * 100_000) for i in range(7)]
    others = [listing(B), listing(B, price=8_000_000)]
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    shown = bot.to(A)[ACT]
    assert "7 căn của" in shown["text"]
    tap(feat, bot, cb_of(shown, "Gửi căn phù hợp"))
    (sent,) = bot.business()
    assert sent["chat_id"] == CUST1 and sent["business_connection_id"] == CONN
    page = db.share.list_share_pages(A)[0]
    assert len(page["listing_ids"]) == 5 and set(page["listing_ids"]) <= set(mine)      # Khanh 15/12: 3 -> 5
    assert not set(page["listing_ids"]) & set(others)           # another broker's listing never reaches the customer
    assert f"/s/{page['token']}" in sent["text"]                # build_client_message 'short' template with the /s/ link
    assert db.share.list_share_pages(B) == []


def test_other_brokers_listings_are_not_counted_on_my_card(feat, bot, clock):
    listing(B)
    listing(B, price=8_000_000)
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    shown = bot.to(A)[ACT]
    assert "Chưa có căn nào của" in shown["text"]
    assert "Gửi căn phù hợp" not in buttons(shown)


def test_save_client_creates_a_client_once_and_skip_deletes_the_request_text(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock)
    shown = bot.to(A)[ACT]
    res = tap(feat, bot, cb_of(shown, "Lưu khách"))
    assert res.toasts == [("Đã lưu khách ✓", False)]
    clients = db.list_clients(A, limit=10)
    assert [c["name"] for c in clients] == ["Anna"] and clients[0]["requirements_raw"] == NEED_FULL
    assert clients[0]["district"] == "Sơn Trà" and clients[0]["budget_max"] == 15_000_000
    again = tap(feat, bot, f"sec:{card['card_id']}:save")
    assert len(db.list_clients(A, limit=10)) == 1 and again.toasts[0][0] == "Đã gửi rồi."
    tap(feat, bot, f"sec:{card['card_id']}:skip")
    assert sql("SELECT * FROM business_cards") == []
    assert bot.business() == []


# ---------------------------------------------------------------- 3. never the bot's own message
def test_broker_own_message_bot_group_and_edit_are_ignored(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, msg_update(NEED_FULL, sender=A, chat=CUST1, when=clock.t))                 # the broker typing to a customer
    dispatch(feat, bot, msg_update(NEED_FULL, sender=777, chat=777, bot_sender=True, when=clock.t))  # a bot
    dispatch(feat, bot, msg_update(NEED_FULL, sender=CUST1, chat=-100123, chat_type="supergroup", when=clock.t))
    dispatch(feat, bot, msg_update(NEED_FULL, sender=CUST1, chat=CUST1, edited=True, when=clock.t))
    dispatch(feat, bot, msg_update(NEED_FULL, sender=CUST1, chat=CUST1, conn_id="BC-UNKNOWN", when=clock.t))
    assert sql("SELECT * FROM business_inbox") == []
    clock.advance(120)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == [] and len(bot.calls) == ACT   # only the explanation


def test_deleted_customer_message_leaves_the_waiting_text(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, message_id=41)
    assert len(sql("SELECT * FROM business_inbox")) == 1
    dispatch(feat, bot, deleted_update([41]))
    assert sql("SELECT * FROM business_inbox") == []


# ---------------------------------------------------------------- 4. one tap, one send
def test_tap_sends_with_the_connection_id_and_the_second_tap_does_not_send_again(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    data = cb_of(bot.to(A)[ACT], "Gửi câu hỏi")
    first = tap(feat, bot, data)
    # NUTBOT 08/12: the tap is answered before the send (no toast); the button below is the result
    assert [(c["chat_id"], c["business_connection_id"]) for c in bot.business()] == [(CUST1, CONN)]
    second = tap(feat, bot, data)
    assert len(bot.business()) == 1 and second.toasts == [("Đã gửi rồi.", False)]
    kb = [b.text for row in first.edits[-1][1].inline_keyboard for b in row]
    assert kb[0].startswith("✓ Đã gửi câu hỏi")                  # the button shows it is done
    assert sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card["card_id"],))[0]["ask_sent_at"] is not None


def test_old_button_after_reload_after_skip_and_other_brokers_button_do_not_send(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    data = f"sec:{card['card_id']}:ask"
    tap(feat, bot, data)
    assert len(bot.business()) == 1
    import db.secretary as dbs
    import broker_clients.feat_secretary as fs
    importlib.reload(dbs)
    importlib.reload(fs)
    tap(fs, bot, data)                                             # tap after reload: the lock is in the DB
    assert len(bot.business()) == 1
    card2 = make_card(fs, bot, clock, NEED_NO_BUDGET, cust=CUST2, name="Bao")
    res = tap(fs, bot, f"sec:{card2['card_id']}:ask", user=B)      # broker B taps broker A's button
    assert res.toasts == [("Thẻ này không còn khả dụng.", True)] and len(bot.business()) == 1
    assert sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card2["card_id"],))[0]["ask_sent_at"] is None
    tap(fs, bot, f"sec:{card2['card_id']}:skip")
    gone = tap(fs, bot, f"sec:{card2['card_id']}:ask")             # old message after the card was dropped
    assert gone.toasts == [("Thẻ này không còn khả dụng.", True)] and len(bot.business()) == 1


def test_two_open_cards_are_independent(feat, bot, clock):
    connect_broker(feat, bot, clock)
    c1 = make_card(feat, bot, clock, NEED_NO_BUDGET, cust=CUST1, name="Anna")
    c2 = make_card(feat, bot, clock, NEED_NO_BUDGET, cust=CUST2, name="Bao")
    tap(feat, bot, f"sec:{c2['card_id']}:ask")
    assert [(c["chat_id"]) for c in bot.business()] == [CUST2]
    tap(feat, bot, f"sec:{c1['card_id']}:ask")
    assert [(c["chat_id"]) for c in bot.business()] == [CUST2, CUST1]
    tap(feat, bot, f"sec:{c2['card_id']}:ask")
    assert len(bot.business()) == 2


def test_after_24_hours_the_broker_gets_the_text_to_copy_and_nothing_is_sent(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    clock.advance(24 * 3600)           # 61 s of batching + this: more than 24 h after the customer's message
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    assert bot.business() == []
    copy = bot.to(A)[-1]["text"]
    assert "đã quá 24 giờ kể từ tin nhắn cuối của khách" in copy and "Ngân sách tối đa mỗi tháng" in copy
    assert sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card["card_id"],))[0]["ask_sent_at"] is None


def test_without_reply_right_the_broker_gets_the_text_to_copy(feat, bot, clock):
    connect_broker(feat, bot, clock, rights="no_reply")
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    assert bot.business() == []
    assert "em chưa được cấp quyền gửi tin nhắn thay" in bot.to(A)[-1]["text"]


def test_telegram_refusing_the_send_gives_the_text_to_copy_and_keeps_the_lock(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    bot.fail_business = True
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    assert bot.business() == []
    assert "Telegram không cho phép gửi tin nhắn" in bot.to(A)[-1]["text"]
    assert sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card["card_id"],))[0]["ask_sent_at"] is not None


def test_deadline_is_shown_in_vietnam_time_when_host_date_differs(feat, bot, clock):
    clock.t = dt.datetime(2026, 11, 30, 0, 30, tzinfo=vntime.VN_TZ).timestamp()   # 29/11 17:30 UTC
    assert dt.datetime.fromtimestamp(clock.t, dt.timezone.utc).day == 29
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(61)
    sweep(feat, bot)
    assert "Có thể gửi tin nhắn đến 00:30 01/12 (giờ VN)" in bot.to(A)[ACT]["text"]


# ---------------------------------------------------------------- 5. switching off
def test_connection_turned_off_in_telegram_stops_everything_and_deletes_data(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2, name="Bao")
    dispatch(feat, bot, conn_update(CONN, A, False, "9.0", clock.t))
    for table in ("business_connections", "business_cards", "business_inbox"):
        assert sql(f"SELECT * FROM {table}") == [], table
    assert "đã xóa dữ liệu kết nối" in bot.to(A)[-1]["text"]
    sent = len(bot.calls)
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2)
    clock.advance(120)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_inbox") == [] and len(bot.calls) == sent


def test_turn_off_button_deletes_data_can_be_tapped_again_and_stops_reading(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    first = tap(feat, bot, "sec:off")
    assert first.toasts[0][0].startswith("Em đã tắt chế độ thư ký và xóa dữ liệu kết nối")
    again = tap(feat, bot, "sec:off")
    assert again.toasts == [("Chế độ thư ký đang tắt.", True)]
    assert sql("SELECT * FROM business_connections") == [] and sql("SELECT * FROM business_cards") == []
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2)
    assert sql("SELECT * FROM business_inbox") == []              # the connection still exists in Telegram: ignored


def test_turn_off_of_one_broker_leaves_the_other_brokers_connection(feat, bot, clock):
    connect_broker(feat, bot, clock)
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)
    tap(feat, bot, "sec:off", user=A)
    assert [r["broker_id"] for r in sql("SELECT broker_id FROM business_connections")] == [B]


# ---------------------------------------------------------------- 6. nothing goes to a customer unless a broker taps
def _full_scenario(feat, bot, clock):
    """Everything that can happen WITHOUT a broker tap."""
    listing(A)
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_NO_BUDGET)
    customer_says(feat, bot, clock, "Chào chị", sender=CUST2, chat=CUST2)
    dispatch(feat, bot, msg_update(NEED_FULL, sender=CUST1, chat=CUST1, edited=True, when=clock.t))
    dispatch(feat, bot, deleted_update([9]))
    clock.advance(61)
    sweep(feat, bot)
    clock.advance(10 * 3600)
    sweep(feat, bot)
    dispatch(feat, bot, conn_update(CONN, A, True, "9.0", clock.t))


def test_no_path_sends_to_a_customer_without_a_tap(feat, bot, clock):
    _full_scenario(feat, bot, clock)
    assert [c["business_connection_id"] for c in bot.calls] == [None] * len(bot.calls)    # every send went to the broker's own chat
    assert {c["chat_id"] for c in bot.calls} == {A}
    assert len(bot.calls) == ACT + 1                                                             # the explanation and one card


def test_mutation_bot_that_answers_by_itself_is_caught(feat, bot, clock, monkeypatch):
    """R5 proof that the previous test can fail: a sweep that also writes to the customer (the forbidden behaviour)."""
    from broker_clients import feat_tg_business as tg_business
    original = feat.sweep_job

    async def auto_answering_sweep(ctx):
        await original(ctx)
        for card in sql("SELECT * FROM business_cards"):
            await tg_business.send_text(ctx.bot, card["connection_id"], card["chat_id"], "auto reply")

    monkeypatch.setattr(feat, "sweep_job", auto_answering_sweep)
    _full_scenario(feat, bot, clock)
    assert bot.business()      # the scenario check above (business_connection_id set) sees it


def test_mutation_missing_lock_makes_a_second_tap_send_twice(feat, bot, clock, monkeypatch):
    """R5: the one-tap test fails when claim() stops locking."""
    import db.secretary as dbs
    monkeypatch.setattr(dbs, "claim", lambda *a, **k: True)
    monkeypatch.setattr(dbs, "sent_state", lambda card: {"ask": None, "match": None, "save": None})
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    data = cb_of(bot.to(A)[ACT], "Gửi câu hỏi")
    tap(feat, bot, data)
    tap(feat, bot, data)
    assert len(bot.business()) == 2


def test_business_send_is_called_only_after_the_lock_and_only_from_the_tap_handler():
    """Source guard: the one place that names business_connection_id in a send, and its only caller."""
    import ast
    named, callers = [], []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests/", ".coord/", ".codex-worktrees/", ".claude/")) or "node_modules" in rel:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if any(k.arg == "business_connection_id" for k in node.keywords):
                    named.append(rel)
                func = node.func
                if (isinstance(func, ast.Attribute) and func.attr == "send_text"
                        and isinstance(func.value, ast.Name) and func.value.id == "tg_business"):
                    callers.append(rel)
    assert set(named) == {"broker_clients/feat_tg_business.py"}   # SECEMBER: auto_send/auto_edit live there too
    assert callers == ["broker_clients/feat_secretary.py"]
    source = (ROOT / "broker_clients" / "feat_secretary.py").read_text(encoding="utf-8")
    send_fn = source[source.index("async def _send_kind"):source.index("async def sec_cb")]
    assert send_fn.index("secretary.claim(") < send_fn.index("tg_business.send_text(")


# ---------------------------------------------------------------- 7. privacy
def test_customer_text_is_not_logged_and_old_cards_are_purged(feat, bot, clock, caplog):
    import logging
    caplog.set_level(logging.DEBUG)
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "Chào chị, chuyện riêng của em là bí mật")
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    assert "Sơn Trà" not in caplog.text and "bí mật" not in caplog.text and "2PN" not in caplog.text
    clock.advance(3 * 86400 + 1)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == []


# ---------------------------------------------------------------- 8. wiring in bot.py
def test_bot_registers_the_business_handlers_before_every_other_group():
    from telegram.ext import Application
    import bot as bot_module
    app = Application.builder().token("123456:TEST").build()
    bot_module.install_early_handlers(app)
    # LO3 merge: GUESTMODE's group -6 holds only the GuestHandler (matches guest_message updates only, never a
    # business update); every other early handler comes after the business handlers.
    guest_only = {g for g, hs in app.handlers.items() if hs and all(type(h).__name__ == "GuestHandler" for h in hs)}
    # TOASTEN 12/12: the toast-language recorder's own group only remembers callback id -> user, never stops.
    from tgkit import lang_request
    first_group = min(g for g in app.handlers if g not in guest_only and g != lang_request.REMEMBER_GROUP)
    assert first_group == -5                                        # feat_secretary.GROUP: before the -4 channel scope and the flood gate
    business = Update.de_json({"update_id": 1, "business_message": {
        "message_id": 1, "date": 1_700_000_000, "chat": {"id": CUST1, "type": "private"},
        "from": {"id": CUST1, "is_bot": False, "first_name": "A"}, "text": "x", "business_connection_id": CONN}}, None)
    plain = Update.de_json({"update_id": 2, "message": {
        "message_id": 1, "date": 1_700_000_000, "chat": {"id": CUST1, "type": "private"},
        "from": {"id": CUST1, "is_bot": False, "first_name": "A"}, "text": "x"}}, None)
    assert not any(h.check_update(business) for g in guest_only for h in app.handlers[g])
    assert any(h.check_update(business) for h in app.handlers[-5])
    assert not any(h.check_update(plain) for h in app.handlers[-5])


# ---------------------------------------------------------------- 9. early handlers meet an update that has only business_message
def _business_only_update(sender):
    return Update.de_json({"update_id": 7, "business_message": {
        "message_id": 1, "date": 1_700_000_000, "chat": {"id": sender, "type": "private", "first_name": "A"},
        "from": {"id": sender, "is_bot": False, "first_name": "A"}, "text": "tìm nhà 2PN",
        "business_connection_id": CONN}}, None)


def test_early_handlers_do_not_fail_or_write_for_a_business_only_update(bot):
    import bot as bot_module
    from core import confirm_channel
    update = _business_only_update(B)               # B is a registered broker: a stamp would be a wrong write
    ctx = SimpleNamespace(bot=bot, user_data={}, application=SimpleNamespace(user_data={}))
    asyncio.run(confirm_channel.scope_update(update, ctx))                 # group -4
    asyncio.run(bot_module.apologize_for_late_update(update, ctx))        # group -1 (calls record_last_seen)
    assert bot.calls == []
    assert sql("SELECT last_seen_at FROM brokers WHERE user_id=?", (B,))[0]["last_seen_at"] is None
    assert sql("SELECT name FROM sqlite_master WHERE name='telegram_late_reply'") == [] or \
        sql("SELECT * FROM telegram_late_reply") == []


# ---------------------------------------------------------------- 7. review round (Opus, 29/11): A-E
def _inbox_tries():
    return [r["tries"] for r in sql("SELECT tries FROM business_inbox ORDER BY id")]


def test_A_unreadable_group_does_not_stop_the_other_cards_and_is_retried_then_dropped(feat, bot, clock, monkeypatch):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL + " ZZBAD")
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2, name="Bao")
    import db.secretary as dbs
    real = dbs.detect_lang

    def boom(text):
        if "ZZBAD" in text:
            raise ValueError("cannot read")
        return real(text)
    monkeypatch.setattr(dbs, "detect_lang", boom)
    clock.advance(61)
    sweep(feat, bot)
    cards = bot.to(A)[ACT:]
    assert len(cards) == 1 and "Bao" in cards[0]["text"]          # the good customer still gets a card
    assert _inbox_tries() == [1]                                   # the bad group is kept for the next sweep
    sweep(feat, bot)
    assert _inbox_tries() == [2] and len(bot.to(A)) == ACT + 1
    sweep(feat, bot)                                               # third failure: dropped, never a card
    assert sql("SELECT * FROM business_inbox") == [] and len(bot.to(A)) == ACT + 1


def test_A_a_group_that_fails_once_gets_its_card_on_the_next_sweep(feat, bot, clock, monkeypatch):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    import db.secretary as dbs
    real = dbs.read_request
    state = {"fail": True}

    def flaky(text):
        if state["fail"]:
            raise RuntimeError("parser crashed")
        return real(text)
    monkeypatch.setattr(dbs, "read_request", flaky)
    clock.advance(61)
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT and _inbox_tries() == [1]          # only the explanation, the text was kept
    state["fail"] = False
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT + 1 and sql("SELECT * FROM business_inbox") == []


def test_B_card_the_brokers_chat_refused_is_offered_again_without_duplicates(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(61)
    bot.fail_own = True
    sweep(feat, bot)
    row = sql("SELECT message_id FROM business_cards")
    assert len(row) == 1 and row[0]["message_id"] is None and len(bot.to(A)) == ACT
    bot.fail_own = False
    clock.advance(15)
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT + 1 and sql("SELECT message_id FROM business_cards")[0]["message_id"] is not None
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT + 1                                     # shown once, not again


def test_B_retries_have_a_cap(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(61)
    bot.fail_own = True
    for _ in range(5):
        sweep(feat, bot)
    bot.fail_own = False
    sweep(feat, bot)
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT and sql("SELECT * FROM business_cards") == []


def test_C_refused_send_keeps_the_lock_and_the_button_says_it_was_not_sent(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    bot.fail_business = True
    res = tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    labels = [b.text for row in res.edits[-1][1].inline_keyboard for b in row]
    assert "Chưa gửi được" in labels
    assert not any(label.startswith("✓ Đã gửi") for label in labels)
    bot.fail_business = False
    card_id = sql("SELECT card_id FROM business_cards")[0]["card_id"]
    again = tap(feat, bot, f"sec:{card_id}:ask")
    assert bot.business() == [] and again.toasts[0][0].startswith("Đã gửi rồi")   # still locked: one tap, one try


def test_D_deleted_customer_message_clears_the_text_on_a_built_card(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, message_id=41)
    customer_says(feat, bot, clock, "gần biển nha", message_id=42)
    clock.advance(61)
    sweep(feat, bot)
    card_id = sql("SELECT card_id FROM business_cards")[0]["card_id"]
    assert sql("SELECT request_text FROM business_cards")[0]["request_text"] != ""
    dispatch(feat, bot, deleted_update([99]))                       # an unrelated message: nothing changes
    assert sql("SELECT request_text FROM business_cards")[0]["request_text"] != ""
    dispatch(feat, bot, deleted_update([41]))
    assert sql("SELECT request_text FROM business_cards WHERE card_id=?", (card_id,)) == [{"request_text": ""}]


def test_D_old_card_is_deleted_from_the_brokers_chat_and_a_failed_delete_is_ignored(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    clock.advance(3 * 86400 + 10)
    bot.fail_delete = True
    sweep(feat, bot)                                                # must not raise
    assert sql("SELECT * FROM business_cards") == [] and bot.deleted == []
    make_card(feat, bot, clock, cust=CUST2, name="Bao")
    mid2 = bot.to(A)[-1]["message_id"]
    clock.advance(3 * 86400 + 10)
    bot.fail_delete = False
    sweep(feat, bot)
    assert bot.deleted == [(A, mid2)]


def test_E_turned_off_secretary_is_not_switched_on_by_a_new_connection_and_can_be_switched_on(feat, bot, clock):
    connect_broker(feat, bot, clock)
    tap(feat, bot, "sec:off")
    connect_broker(feat, bot, clock, conn_id="BC-A-2")             # the broker re-adds the bot in Telegram
    offer = bot.to(A)[-1]
    assert offer["text"].startswith("Chế độ thư ký của") and "đang tắt" in offer["text"] and "Bật chế độ thư ký" in buttons(offer)
    assert sql("SELECT * FROM business_connections") == []
    customer_says(feat, bot, clock, NEED_FULL, conn_id="BC-A-2")
    assert sql("SELECT * FROM business_inbox") == []
    res = tap(feat, bot, "sec:on")
    assert res.toasts == [("Đã bật chế độ thư ký ✅", False)]
    assert [r["connection_id"] for r in sql("SELECT connection_id FROM business_connections")] == ["BC-A-2"]
    customer_says(feat, bot, clock, NEED_FULL, conn_id="BC-A-2")
    clock.advance(61)
    sweep(feat, bot)
    assert len(sql("SELECT * FROM business_cards")) == 1
    assert tap(feat, bot, "sec:on").toasts == [("Chế độ thư ký đang bật.", False)]


def test_E_switch_on_without_any_connection_asks_to_add_the_bot_and_other_brokers_are_unaffected(feat, bot, clock):
    tap(feat, bot, "sec:off")                                       # off before any connection
    res = tap(feat, bot, "sec:on")
    assert res.toasts[0][1] is True and "Chat Automation" in res.toasts[0][0]
    tap(feat, bot, "sec:off")
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)     # broker B never turned it off
    assert [r["broker_id"] for r in sql("SELECT broker_id FROM business_connections")] == [B]

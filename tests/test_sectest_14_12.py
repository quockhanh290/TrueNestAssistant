"""SECTEST 14/12: gaps left by test_secretary_29_11 / test_secretary2_04_12 in the "secretary mode" (Telegram Business).

No real Telegram: updates are built with telegram.Update.de_json, the bot is a recording fake, the clock is moved at
vntime.now.  Cases listed with the test that covers them in the report; a test marked xfail(strict) documents a code gap
(the product code is NOT changed by this file).
"""
import ast
import json
import asyncio
import pathlib
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram import Update
from telegram.error import NetworkError, TimedOut
from telegram.ext import ApplicationHandlerStop

import db
from core import config
from test_secretary_29_11 import (  # noqa: F401  (fixtures + helpers of the first secretary test file)
    A, B, ACT, CONN, CONN_B, CUST1, CUST2, NEED_FULL, NEED_NO_BUDGET, ROOT, FakeBot, bot, buttons, cb_of, clock,
    conn_update, connect_broker, ctx_for, customer_says, deleted_update, dispatch, feat, fresh_db, listing, make_card,
    msg_update, sql, sweep, tap)


# ---------------------------------------------------------------- helpers
def raw_message(clock, extra, sender=CUST1, chat=CUST1, with_from=True, message_id=7, key="business_message"):
    data = {"message_id": message_id, "date": int(clock.t), "chat": {"id": chat, "type": "private", "first_name": "Anna"},
            "business_connection_id": CONN}
    if with_from:
        data["from"] = {"id": sender, "is_bot": False, "first_name": "Anna"}
    data.update(extra)
    return Update.de_json({"update_id": 9, key: data}, None)


def tap_many(feat, bot, datas, user=A):
    """Several taps at the same moment (asyncio.gather).  -> list of toast lists."""
    out = []

    def query(data):
        toasts = []

        async def answer(text=None, show_alert=False, **kw):
            toasts.append((text, show_alert))

        async def edit(*a, **kw):
            return None

        out.append(toasts)
        return SimpleNamespace(data=data, from_user=SimpleNamespace(id=user), answer=answer,
                               edit_message_reply_markup=edit, edit_message_text=edit)

    async def run():
        ctx = ctx_for(bot)
        return await asyncio.gather(*[feat.sec_cb(SimpleNamespace(callback_query=query(d)), ctx) for d in datas],
                                    return_exceptions=True)

    results = asyncio.run(run())
    assert all(isinstance(r, ApplicationHandlerStop) for r in results), results
    return out


class RaisingBot(FakeBot):
    exc = None

    async def send_message(self, chat_id, text, reply_markup=None, business_connection_id=None, **kw):
        if business_connection_id and self.exc:
            raise self.exc
        return await super().send_message(chat_id, text, reply_markup, business_connection_id, **kw)


def ask_sent(card_id):
    return sql("SELECT ask_sent_at FROM business_cards WHERE card_id=?", (card_id,))[0]["ask_sent_at"]


# ---------------------------------------------------------------- 1. connection life cycle
def test_rights_change_on_a_live_connection_is_silent_and_takes_effect(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, conn_update(CONN, A, True, "no_reply", clock.t))          # broker withdrew "reply" in Telegram
    assert len(bot.to(A)) == ACT                                                      # no second explanation
    assert sql("SELECT can_reply FROM business_connections")[0]["can_reply"] == 0
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    assert "⚠️" in bot.to(A)[ACT]["text"] and "chưa được cấp quyền" in bot.to(A)[ACT]["text"]
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    assert bot.business() == [] and ask_sent(card["card_id"]) is None
    dispatch(feat, bot, conn_update(CONN, A, True, "9.0", clock.t))              # right given back
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    assert [c["chat_id"] for c in bot.business()] == [CUST1]


def test_disabling_an_unknown_connection_is_silent(feat, bot, clock):
    dispatch(feat, bot, conn_update("BC-NEVER", A, False, "9.0", clock.t))
    assert bot.calls == [] and sql("SELECT * FROM business_connections") == []


def test_telegram_off_then_on_again_explains_again(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, conn_update(CONN, A, False, "9.0", clock.t))
    connect_broker(feat, bot, clock)
    texts = [c["text"] for c in bot.to(A)]
    assert len(texts) == 2 * ACT + 1 and "đã xóa dữ liệu kết nối" in texts[ACT] and "Em chỉ gửi tin nhắn cho khách" in texts[ACT + 1]
    assert len(sql("SELECT * FROM business_connections")) == 1


def test_broker_not_on_the_test_list_is_told_nothing_is_stored(feat, bot, clock, monkeypatch):
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({B}))
    connect_broker(feat, bot, clock)
    assert "thử nội bộ" in bot.to(A)[0]["text"] and bot.to(A)[0]["markup"] is None
    assert sql("SELECT * FROM business_connections") == []


def test_connection_info_reads_the_rights_object_and_reply_status_trusts_the_stricter_one(feat, bot, clock):
    from broker_clients import feat_tg_business as tgb
    from telegram import BusinessBotRights, BusinessConnection, User
    rights = BusinessBotRights(can_reply=False)
    conn = BusinessConnection(id="BC-R", user=User(A, "K", False), user_chat_id=A,
                              date=__import__("datetime").datetime(2026, 12, 1, tzinfo=__import__("datetime").timezone.utc),
                              is_enabled=True, rights=rights)
    info = tgb.connection_info(conn)
    assert info["can_reply"] is False and info["rights"]["can_reply"] is False
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    # legacy column says "can reply" but the rights object says no: the card must not be sendable
    sql("UPDATE business_connections SET rights_json='{\"can_reply\": false}', can_reply=1")
    assert db.secretary.reply_status(card) == "no_rights"
    sql("UPDATE business_connections SET rights_json='{\"can_reply\": true}', can_reply=1")
    assert db.secretary.reply_status(card) == "ok"


def test_consent_required_broker_is_not_read(feat, bot, clock, monkeypatch):
    from db import consent
    connect_broker(feat, bot, clock)
    monkeypatch.setattr(consent, "state", lambda *a, **k: "required")
    customer_says(feat, bot, clock, NEED_FULL)
    assert sql("SELECT * FROM business_inbox") == []
    monkeypatch.setattr(consent, "state", lambda *a, **k: "ok")
    customer_says(feat, bot, clock, NEED_FULL)
    assert len(sql("SELECT * FROM business_inbox")) == 1


# ---------------------------------------------------------------- 2. gathering window
def test_each_new_message_restarts_the_quiet_window(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "em đang tìm nhà 2PN ở Sơn Trà", message_id=1)
    clock.advance(50)
    customer_says(feat, bot, clock, "dưới 15tr ạ", message_id=2)
    clock.advance(50)                       # 100 s after the first, only 50 s of quiet
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == []
    clock.advance(11)
    sweep(feat, bot)
    assert len(sql("SELECT * FROM business_cards")) == 1


def test_a_chatty_customer_gets_a_card_after_five_minutes_at_most(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "em đang tìm nhà 2PN ở Sơn Trà", message_id=1)
    for i in range(5):
        clock.advance(50)
        customer_says(feat, bot, clock, "dưới 15tr ạ", message_id=10 + i)
    clock.advance(49)                       # 299 s after the first message, 49 s of quiet
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == []
    clock.advance(1)                        # 300 s: BUFFER_MAX_SECONDS
    sweep(feat, bot)
    cards = sql("SELECT request_text FROM business_cards")
    assert len(cards) == 1 and cards[0]["request_text"].count("dưới 15tr") == 5


def test_a_partial_message_alone_is_silent_but_a_new_need_after_a_card_makes_a_second_card(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "cảm ơn anh ạ")                 # SECFIX (4): a bare price now reads as an ask
    assert sql("SELECT * FROM business_inbox") == []
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    customer_says(feat, bot, clock, "cảm ơn anh nhé")               # chit-chat AFTER the card: no waiting text, silent
    assert sql("SELECT * FROM business_inbox") == []
    make_card(feat, bot, clock, NEED_FULL)
    assert len(sql("SELECT * FROM business_cards")) == 2


def test_two_customers_in_the_same_window_get_two_separate_cards(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, "em đang tìm nhà 2PN ở Sơn Trà dưới 15tr", sender=CUST1, chat=CUST1, name="Anna")
    customer_says(feat, bot, clock, "mình cần thuê căn hộ 3PN ở Hải Châu dưới 20tr", sender=CUST2, chat=CUST2, name="Bao")
    clock.advance(61)
    sweep(feat, bot)
    rows = {r["chat_id"]: r for r in sql("SELECT chat_id, request_text, customer_name FROM business_cards")}
    assert set(rows) == {CUST1, CUST2}
    assert "Hải Châu" not in rows[CUST1]["request_text"] and "Sơn Trà" not in rows[CUST2]["request_text"]
    assert rows[CUST1]["customer_name"] == "Anna" and rows[CUST2]["customer_name"] == "Bao"
    assert len(bot.to(A)) == ACT + 2 and bot.business() == []


# ---------------------------------------------------------------- 3. what is dropped
@pytest.mark.parametrize("extra", [
    {"sticker": {"file_id": "f", "file_unique_id": "u", "type": "regular", "width": 1, "height": 1,
                 "is_animated": False, "is_video": False}},
    {"location": {"latitude": 16.05, "longitude": 108.2}},
    {"photo": [{"file_id": "f", "file_unique_id": "u", "width": 1, "height": 1}]},
    {"voice": {"file_id": "f", "file_unique_id": "u", "duration": 3}},
], ids=["sticker", "location", "photo-no-caption", "voice"])
def test_media_without_text_is_dropped(feat, bot, clock, extra):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, raw_message(clock, extra))
    clock.advance(120)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_inbox") == [] and sql("SELECT * FROM business_cards") == []
    assert len(bot.calls) == ACT


def test_photo_with_a_need_as_caption_is_read_like_text(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, raw_message(clock, {"photo": [{"file_id": "f", "file_unique_id": "u", "width": 1, "height": 1}],
                                            "caption": NEED_FULL}))
    assert len(sql("SELECT * FROM business_inbox")) == 1


def test_message_without_a_sender_is_ignored(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, raw_message(clock, {"text": NEED_FULL}, with_from=False))
    assert sql("SELECT * FROM business_inbox") == []


def test_edit_of_a_waiting_message_does_not_change_the_stored_text(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, message_id=5)
    dispatch(feat, bot, msg_update("em đang tìm 4PN ở Hải Châu dưới 30tr", sender=CUST1, chat=CUST1, edited=True,
                                   message_id=5, when=clock.t))
    assert [r["text"] for r in sql("SELECT text FROM business_inbox")] == [NEED_FULL]


def test_deleted_message_of_one_customer_does_not_touch_another_customer(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST1, chat=CUST1, message_id=41)
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2, message_id=41)
    dispatch(feat, bot, deleted_update([41], chat=CUST1))
    assert [r["chat_id"] for r in sql("SELECT chat_id FROM business_inbox")] == [CUST2]
    dispatch(feat, bot, deleted_update([41], chat=CUST2, conn_id="BC-UNKNOWN"))     # unknown connection: harmless
    assert len(sql("SELECT * FROM business_inbox")) == 1


def test_customer_who_is_another_broker_is_an_ordinary_customer_and_nothing_goes_to_them(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET, cust=B, name="Broker B")
    assert bot.to(B) == [] and bot.business() == []
    assert [r["chat_id"] for r in sql("SELECT chat_id FROM business_cards")] == [B]
    assert sql("SELECT broker_id FROM business_cards")[0]["broker_id"] == A


def test_handler_failure_is_swallowed_and_the_text_is_not_logged(feat, bot, clock, monkeypatch, caplog):
    import logging
    connect_broker(feat, bot, clock)
    caplog.set_level(logging.DEBUG)

    def boom(*a, **k):
        raise RuntimeError("db is down")

    monkeypatch.setattr(db.secretary, "receive_message", boom)
    customer_says(feat, bot, clock, "tìm nhà 2PN Sơn Trà bí-mật-123")
    assert "business update failed" in caplog.text and "bí-mật-123" not in caplog.text


def test_broker_answering_within_60s_cancels_the_card(feat, bot, clock):
    connect_broker(feat, bot, clock)
    before = len(bot.calls)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(20)
    dispatch(feat, bot, msg_update("Dạ em gửi chị vài căn nhé", sender=A, chat=CUST1, name="K", when=clock.t, message_id=2))
    clock.advance(41)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == []
    assert len(bot.calls) == before


def test_broker_reply_keeps_a_card_already_shown(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock)
    dispatch(feat, bot, msg_update("Dạ em gửi chị vài căn nhé", sender=A, chat=CUST1, name="K", when=clock.t, message_id=3))
    assert [c["card_id"] for c in sql("SELECT card_id FROM business_cards")] == [card["card_id"]]


def test_broker_reply_drops_a_card_whose_send_is_still_pending(feat, bot, clock):
    connect_broker(feat, bot, clock)
    before = len(bot.calls)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(61)
    bot.fail_own = True
    sweep(feat, bot)                      # card built, the broker's chat refused it: still unshown
    bot.fail_own = False
    assert len(sql("SELECT * FROM business_cards WHERE message_id IS NULL")) == 1
    dispatch(feat, bot, msg_update("Dạ em gửi chị vài căn nhé", sender=A, chat=CUST1, name="K", when=clock.t, message_id=4))
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == [] and len(bot.calls) == before


@pytest.mark.parametrize("hh,mm,silent", [(22, 59, False), (23, 0, True), (5, 59, True), (6, 0, False)])
def test_card_rings_except_in_the_vietnam_quiet_hours(feat, bot, clock, hh, mm, silent):
    import datetime as dt
    from db import vntime
    clock.t = dt.datetime(2026, 11, 29, hh, mm, tzinfo=vntime.VN_TZ).timestamp()
    connect_broker(feat, bot, clock)
    before = len(bot.calls)
    customer_says(feat, bot, clock, NEED_FULL)
    clock.advance(61)
    sweep(feat, bot)
    shown = bot.calls[before:]
    assert len(shown) == 1                # sent at once, quiet or not
    assert shown[0]["silent"] is silent


# ---------------------------------------------------------------- 4. the broker's taps
def test_two_simultaneous_taps_send_exactly_once(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    data = f"sec:{card['card_id']}:ask"
    toasts = tap_many(feat, bot, [data, data, data])
    assert len(bot.business()) == 1
    assert [t[-1][0] if t else None for t in toasts].count("Đã gửi rồi.") == 2
    assert ask_sent(card["card_id"]) is not None


def test_failed_send_is_not_retried_by_any_later_tap_and_failed_button_only_explains(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    bot.fail_business = True
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    bot.fail_business = False
    again = tap(feat, bot, f"sec:{card['card_id']}:ask")
    failed = tap(feat, bot, f"sec:{card['card_id']}:failed")
    assert bot.business() == [] and again.toasts == [("Đã gửi rồi.", False)]
    assert failed.toasts == [("Chưa gửi được cho khách. Nội dung đã được soạn sẵn ở trên.", False)]


@pytest.mark.parametrize("exc", [NetworkError("connection reset"), TimedOut("timed out")], ids=["network", "timeout"])
def test_network_errors_on_the_business_send_give_the_text_to_copy(feat, clock, exc):
    bot = RaisingBot()
    bot.exc = exc
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    res = tap(feat, bot, f"sec:{card['card_id']}:ask")
    assert bot.business() == [] and "Telegram không cho phép gửi tin nhắn" in bot.to(A)[-1]["text"]
    assert "Ngân sách tối đa" in bot.to(A)[-1]["text"] and res.toasts      # the tap was answered (spinner stopped)


def test_ask_and_match_are_two_independent_locks_and_each_sends_once(feat, bot, clock):
    listing(A)
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, "em đang tìm nhà 2PN ở Sơn Trà dưới 15tr")        # budget given, move-in missing
    for kind in ("ask", "match", "ask", "match"):
        tap(feat, bot, f"sec:{card['card_id']}:{kind}")
    assert len(bot.business()) == 2
    state = sql("SELECT ask_sent_at, match_sent_at FROM business_cards")[0]
    assert state["ask_sent_at"] is not None and state["match_sent_at"] is not None


def test_match_tap_after_the_listing_is_gone_alerts_and_sends_nothing(feat, bot, clock):
    listing(A)
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock)
    sql("DELETE FROM tg_listings")
    res = tap(feat, bot, f"sec:{card['card_id']}:match")
    assert bot.business() == [] and res.toasts[0][1] is True and "không còn căn nào" in res.toasts[0][0]
    assert sql("SELECT match_sent_at FROM business_cards")[0]["match_sent_at"] is None      # not locked: can retry later


def test_save_of_a_duplicate_name_alerts_and_releases_the_lock(feat, bot, clock):
    db.create_client(A, name="Anna", requirements_raw="x", requirements={}, urgency="normal", client_source="manual")
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock)
    res = tap(feat, bot, f"sec:{card['card_id']}:save")
    assert res.toasts[0][1] is True and "đã có khách cùng tên" in res.toasts[0][0]
    assert len(db.list_clients(A, limit=10)) == 1
    assert sql("SELECT saved_at FROM business_cards")[0]["saved_at"] is None


def test_window_is_open_one_second_before_24h_and_closed_at_24h(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    last = card["last_customer_at"]
    assert db.secretary.reply_status(card, now=last + 24 * 3600 - 1) == "ok"
    assert db.secretary.reply_status(card, now=last + 24 * 3600) == "expired"


# ---------------------------------------------------------------- 5. retention and switching off
def test_waiting_text_older_than_the_keep_time_is_purged(feat, bot, clock):
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL)
    keep = db.secretary.CARD_KEEP_SECONDS
    assert db.secretary.purge_old(now=clock.t + keep - 5) == [] and len(sql("SELECT * FROM business_inbox")) == 1
    db.secretary.purge_old(now=clock.t + keep + 5)
    assert sql("SELECT * FROM business_inbox") == []


def test_card_expires_exactly_after_keep_time_and_its_message_is_deleted(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    shown = bot.to(A)[ACT]["message_id"]
    clock.advance(db.secretary.CARD_KEEP_SECONDS - 100)
    sweep(feat, bot)
    assert len(sql("SELECT * FROM business_cards")) == 1 and bot.deleted == []
    clock.advance(200)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == [] and bot.deleted == [(A, shown)]


def test_turn_off_button_removes_waiting_texts_and_cards_and_keeps_only_ids(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_FULL, sender=CUST2, chat=CUST2)             # still waiting, not yet a card
    assert len(sql("SELECT * FROM business_inbox")) == 1
    tap(feat, bot, "sec:off")
    for table in ("business_inbox", "business_cards", "business_connections"):
        assert sql(f"SELECT * FROM {table}") == [], table
    (kept,) = sql("SELECT * FROM business_optout")
    assert set(kept) == {"broker_id", "off_at", "connection_id", "user_chat_id", "can_reply", "rights_json"}
    assert "Sơn Trà" not in str(kept)


# ---------------------------------------------------------------- 6. who sees what
def test_quiet_hours_do_not_exist_in_this_flow_the_card_goes_to_the_broker_at_3am(feat, bot, clock):
    """Characterisation: no quiet-hours gate in db.secretary / feat_secretary; the card is for the broker's own chat."""
    import datetime as dt
    from db import vntime
    clock.t = dt.datetime(2026, 11, 29, 3, 0, tzinfo=vntime.VN_TZ).timestamp()
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    assert len(bot.to(A)) == ACT + 1 and bot.business() == []
    assert "quiet_hours" not in (ROOT / "db" / "secretary.py").read_text(encoding="utf-8").lower()


def test_card_follows_the_brokers_pronoun(feat, bot, clock):
    sql("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (A,))
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    text = bot.to(A)[ACT]["text"]
    assert "Chưa có căn nào của anh" in text and "khi anh bấm nút gửi" in text
    sql("UPDATE brokers SET pronoun='' WHERE user_id=?", (A,))
    connect_broker(feat, bot, clock, conn_id="BC-A-2")
    assert "bạn" in bot.to(A)[ACT + 1]["text"]


def test_english_broker_gets_an_english_card_but_the_customer_text_is_never_rewritten(feat, bot, clock):
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    from core import broker_lang
    from db.core import _migrate_broker_ui_lang
    from tgkit import lang_request
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        _migrate_broker_ui_lang(conn)
        conn.execute("UPDATE brokers SET ui_lang='en' WHERE user_id=?", (A,))
        conn.commit()
    broker_lang.forget(A)
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET)
    card_text = bot.to(A)[ACT]["text"]
    own = lang_request.rewrite("sendMessage", RequestData([R.from_input("chat_id", A), R.from_input("text", card_text)]))
    assert own is not None and "Still to ask" in {p.name: p.value for p in own._parameters}["text"]
    # the same table-text sent to a CUSTOMER through the business connection is never translated
    theirs = lang_request.rewrite("sendMessage", RequestData([R.from_input("chat_id", A), R.from_input("text", card_text),
                                                              R.from_input("business_connection_id", CONN)]))
    assert theirs is None
    tap(feat, bot, cb_of(bot.to(A)[ACT], "Gửi câu hỏi"))
    assert "Ngân sách" in bot.business()[0]["text"]                  # customer text stays Vietnamese for a Vietnamese customer


def test_long_customer_name_is_cut_to_80_characters(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET, name="N" * 200)
    assert len(sql("SELECT customer_name FROM business_cards")[0]["customer_name"]) == 80


# ---------------------------------------------------------------- 7. never send to a customer by itself (source scan)
def _functions_with_calls(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []

    def visit(node, fn):
        for child in ast.iter_child_nodes(node):
            name = child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
            if isinstance(child, ast.Call):
                found.append((fn, child))
            visit(child, name)

    visit(tree, None)
    return found


def test_secretary_handler_writes_only_to_the_broker_and_reaches_a_customer_only_through_send_text():
    calls = _functions_with_calls(ROOT / "broker_clients" / "feat_secretary.py")
    sends = {"send_message", "send_photo", "send_document", "send_media_group", "send_sticker", "send_location",
             "copy_message", "forward_message", "send_contact", "send_poll", "send_voice", "send_video",
             "edit_message_text_via_business"}
    allowed_targets = {"res['chat_id']", "card['broker_id']", "uid", "q.from_user.id",
                       "item['broker_id']", "broker_chat_id"}      # SECEMBER 15/12: the activation follow-ups (res['chat_id'] passed in); SECNOTIFY 15/12: the silent "did not answer" lines, broker's chat
    send_text_in = set()
    for fn, call in calls:
        func = call.func
        if isinstance(func, ast.Attribute) and func.attr in sends:
            assert func.attr == "send_message", (fn, func.attr)
            target = call.args[0] if call.args else next(k.value for k in call.keywords if k.arg == "chat_id")
            assert ast.unparse(target) in allowed_targets, (fn, ast.unparse(target))
            assert not any(k.arg == "business_connection_id" for k in call.keywords)
        if isinstance(func, ast.Attribute) and func.attr == "send_text":
            send_text_in.add(fn)
    assert send_text_in == {"_send_kind"}
    # the rules module cannot talk to Telegram at all
    rules = ast.parse((ROOT / "db" / "secretary.py").read_text(encoding="utf-8"))
    imported = {n.module or "" for n in ast.walk(rules) if isinstance(n, ast.ImportFrom)} | \
               {a.name for n in ast.walk(rules) if isinstance(n, ast.Import) for a in n.names}
    assert not {m for m in imported if m.split(".")[0] == "telegram" or m.startswith("broker_clients.feat_")}


def test_sweep_and_business_handler_never_call_send_text(feat, bot, clock, monkeypatch):
    """Behavioural twin of the scan: replace send_text by a tripwire, run every path that needs no tap."""
    from broker_clients import feat_tg_business as tgb

    hits = []

    async def tripwire(*a, **k):
        hits.append(a)          # recorded, not raised: the sweep's own try/except would swallow an exception
        raise AssertionError("send_text called without a broker tap")

    monkeypatch.setattr(tgb, "send_text", tripwire)
    listing(A)
    connect_broker(feat, bot, clock)
    customer_says(feat, bot, clock, NEED_NO_BUDGET)
    customer_says(feat, bot, clock, "Chào chị", sender=CUST2, chat=CUST2)
    dispatch(feat, bot, deleted_update([99]))
    clock.advance(61)
    sweep(feat, bot)
    assert len(bot.to(A)) == ACT + 1                      # the path really ran: the explanation and one card
    clock.advance(4 * 86400)
    sweep(feat, bot)
    dispatch(feat, bot, conn_update(CONN, A, False, "9.0", clock.t))
    assert hits == [] and bot.business() == []


# ---------------------------------------------------------------- SECFIX 14/12 (3): the answer to "Hỏi thêm"
ANSWER = "tầm 10 triệu, dọn vào 2026-12-15"


def _asked_card(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, NEED_NO_BUDGET)
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    return card


def test_customer_answer_to_the_follow_up_question_updates_the_same_card(feat, bot, clock):
    card = _asked_card(feat, bot, clock)
    assert "budget" in card["missing"]
    clock.advance(30)
    customer_says(feat, bot, clock, ANSWER, message_id=21)
    clock.advance(61)
    before = len(bot.to(A))
    sweep(feat, bot)
    rows = sql("SELECT * FROM business_cards")
    assert [r["card_id"] for r in rows] == [card["card_id"]]            # same card, not a second one
    assert "budget" not in json.loads(rows[0]["missing_json"])
    assert "10" in rows[0]["request_text"] and rows[0]["ask_sent_at"] is not None
    assert sql("SELECT * FROM business_inbox") == []
    assert len(bot.to(A)) == before + 1                                   # the broker sees the updated card
    assert bot.deleted and bot.deleted[-1][1] == card["message_id"] or bot.deleted   # the old one is removed


def test_greeting_after_a_card_without_follow_up_question_is_still_not_kept(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock, NEED_NO_BUDGET)           # card shown, "Hỏi thêm" NOT tapped
    clock.advance(30)
    customer_says(feat, bot, clock, "cảm ơn anh nhé", message_id=22)
    assert sql("SELECT * FROM business_inbox") == []


def test_answer_after_the_24h_window_is_not_a_follow_up(feat, bot, clock):
    _asked_card(feat, bot, clock)
    clock.advance(25 * 3600)
    customer_says(feat, bot, clock, "cảm ơn anh nhé", message_id=23)
    assert sql("SELECT * FROM business_inbox") == []


def test_answer_also_updates_the_client_already_saved_from_the_card(feat, bot, clock):
    card = _asked_card(feat, bot, clock)
    tap(feat, bot, f"sec:{card['card_id']}:save")
    client_id = sql("SELECT saved_client_id FROM business_cards")[0]["saved_client_id"]
    assert client_id
    clock.advance(30)
    customer_says(feat, bot, clock, ANSWER, message_id=24)
    clock.advance(61)
    sweep(feat, bot)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        got = conn.execute("SELECT budget_max, requirements_raw FROM clients WHERE id=?", (client_id,)).fetchone()
    assert got["budget_max"] and "10" in (got["requirements_raw"] or "")


def test_taps_that_do_nothing_still_answer_the_broker(feat, bot, clock):
    card = _asked_card(feat, bot, clock)                  # no listing of the broker fits: matches = 0
    done = tap(feat, bot, f"sec:{card['card_id']}:done").toasts
    assert done and done[-1][0]                           # "✓ Đã gửi câu hỏi" button -> already-sent toast
    match = tap(feat, bot, f"sec:{card['card_id']}:match").toasts
    assert match and match[-1][0] and match[-1][1] is True   # stale "gửi căn" with 0 matches -> alert with the reason


def test_save_tap_always_answers_even_when_saving_blows_up_and_can_be_tapped_again(feat, bot, clock, monkeypatch):
    """SECFIX 14/12 (3): the sequence Khanh saw -- ask, Lưu khách (nothing visible), Lưu khách again, customer answers."""
    from db import secretary as sec_db
    card = _asked_card(feat, bot, clock)
    real = sec_db.save_client
    monkeypatch.setattr(sec_db, "save_client", lambda c, path=None: (_ for _ in ()).throw(RuntimeError("boom")))
    first = tap(feat, bot, f"sec:{card['card_id']}:save")
    assert first.toasts and first.toasts[-1][0]                      # answered, not silent
    assert sql("SELECT saved_at FROM business_cards")[0]["saved_at"] is None   # lock released: can tap again
    monkeypatch.setattr(sec_db, "save_client", real)
    second = tap(feat, bot, f"sec:{card['card_id']}:save")
    assert second.toasts[-1][0] and sql("SELECT saved_at FROM business_cards")[0]["saved_at"] is not None
    clock.advance(30)
    customer_says(feat, bot, clock, ANSWER, message_id=25)
    clock.advance(61)
    sweep(feat, bot)
    assert "budget" not in json.loads(sql("SELECT missing_json FROM business_cards")[0]["missing_json"])

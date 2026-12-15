"""SECEMBER 14/12 (Khanh): the secretary asks the customer itself with the renter bot's questions (Premium only).

Through the real handlers (feat_secretary.on_business_update / sweep_job, feat_secretary_auto.callback) with the
recording fake bot of test_secretary_29_11, the real DB and the moved clock.
"""
import asyncio
import json
import pathlib
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest
from telegram.error import BadRequest
from telegram.ext import ApplicationHandlerStop

import db
from core import config
from test_secretary_29_11 import (  # noqa: F401  (fixtures + helpers of the first secretary test file)
    A, ACT, B, CONN, CONN_B, CUST1, CUST2, FakeBot, clock, connect_broker, ctx_for, dispatch, feat, fresh_db, msg_update,
    sql, sweep, tap)

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOTYPE = "Cần thuê căn 2pn Sơn Trà dưới 15 triệu"          # budget + bedrooms + area, no home type (the secretary asks it)
FULL = "Cần thuê nhà 2pn Sơn Trà dưới 15 triệu"            # + "nhà" = a home type, so the older tests do not meet the type question
NO_BUDGET = "Mình cần thuê căn hộ 2 phòng ngủ ở Sơn Trà"
VAGUE = "chào anh, cho em hỏi chút"
WAIT = 5 * 60 + 1


class Bot(FakeBot):
    def __init__(self):
        super().__init__()
        self.edits = []
        self.fail_edit = False

    async def send_message(self, chat_id, text, reply_markup=None, business_connection_id=None, **kw):
        sent = await super().send_message(chat_id, text, reply_markup=reply_markup,
                                          business_connection_id=business_connection_id, **kw)
        return sent

    async def edit_message_text(self, chat_id=None, message_id=None, text=None, reply_markup=None,
                                business_connection_id=None, **kw):
        if self.fail_edit:
            raise BadRequest("Message to edit not found")
        self.edits.append({"chat_id": chat_id, "message_id": message_id, "text": text, "markup": reply_markup,
                           "business_connection_id": business_connection_id})

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None,
                                        business_connection_id=None, **kw):
        self.edits.append({"chat_id": chat_id, "message_id": message_id, "text": None, "markup": reply_markup,
                           "business_connection_id": business_connection_id})


@pytest.fixture()
def bot():
    return Bot()


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    """The "anything else?" reader never reaches the network; calls are recorded."""
    from ai import free_text_ai
    calls = []

    def read(text, **kw):
        calls.append(kw.get("module"))
        return None
    monkeypatch.setattr(free_text_ai, "read", read)
    return calls


@pytest.fixture(autouse=True)
def no_renter_writes(monkeypatch):
    """Spy on the renter bot's submit / create: the secretary must never reach them."""
    from renter import renter_rules
    from db import renter
    hits = []
    monkeypatch.setattr(renter_rules, "submit_draft", lambda *a, **k: hits.append("submit_draft"))
    if hasattr(renter, "create_request"):
        monkeypatch.setattr(renter, "create_request", lambda *a, **k: hits.append("create_request"))
    return hits


@pytest.fixture()
def auto_on():
    from db import secretary_auto
    secretary_auto.set_settings(A, {"enabled": True})


def says(feat, bot, clock, text, sender=CUST1, chat=CUST1, conn_id=CONN, name="Anna", **kw):
    dispatch(feat, bot, msg_update(text, sender=sender, chat=chat, conn_id=conn_id, name=name, when=clock.t, **kw))


def to_customer(bot, chat=CUST1):
    return [c for c in bot.calls if c["business_connection_id"] and c["chat_id"] == chat]


def labels(markup):
    return [b.text for row in markup.inline_keyboard for b in row] if markup else []


def data_of(markup, label_start):
    for row in markup.inline_keyboard:
        for b in row:
            if b.text.startswith(label_start) or b.callback_data.endswith(label_start):
                return b.callback_data
    raise AssertionError(f"no button {label_start!r} in {labels(markup)}")


def press(feat_auto, bot, data, user=CUST1, message_id=500):
    toasts = []

    async def answer(text=None, show_alert=False, **kw):
        toasts.append((text, show_alert))
    q = SimpleNamespace(data=data, from_user=SimpleNamespace(id=user), answer=answer,
                        message=SimpleNamespace(message_id=message_id))
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(feat_auto.callback(SimpleNamespace(callback_query=q), ctx_for(bot)))
    return toasts


@pytest.fixture()
def fa():
    from broker_clients import feat_secretary_auto
    return feat_secretary_auto


def flow_row():
    rows = sql("SELECT * FROM business_auto_flows")
    return rows[0] if rows else None


def renter_rows():
    try:
        return sql("SELECT * FROM renter_requests")
    except sqlite3.OperationalError:
        return []


def start_full(feat, bot, clock, text=FULL):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, text)
    clock.advance(61)
    sweep(feat, bot)
    assert to_customer(bot) == [] and len(bot.to(A)) == ACT        # no card yet (the flow builds it), no question yet
    clock.advance(WAIT)
    sweep(feat, bot)
    return to_customer(bot)[-1]


# ---------------------------------------------------------------- 1. the first message is read, nothing asked twice
def check_full_asks_only_move_in_and_free(feat, fa, bot, clock, no_renter_writes):
    from db import secretary
    first = start_full(feat, bot, clock)
    budget_q = secretary.CLIENT_TEXT["ask_budget"]["vi"].lstrip("- ")
    beds_q = secretary.CLIENT_TEXT["ask_bedrooms"]["vi"].lstrip("- ").replace("{Pronoun}", "Anh/chị")
    area_q = secretary.CLIENT_TEXT["ask_area"]["vi"].lstrip("- ").replace("{Pronoun}", "Anh/chị")
    move_q = secretary.CLIENT_TEXT["ask_move_in"]["vi"].lstrip("- ").replace("{Pronoun}", "Anh/chị")
    assert move_q in first["text"]
    assert budget_q not in first["text"] and beds_q not in first["text"] and area_q not in first["text"]
    assert first["silent"] is False
    press(fa, bot, data_of(first["markup"], ":m:next"))
    free_q = bot.edits[-1]
    assert "yêu cầu gì khác" in free_q["text"] and labels(free_q["markup"]) == ["Không, bỏ qua"]
    press(fa, bot, data_of(free_q["markup"], ":fs"))
    review = bot.edits[-1]
    assert review["text"].startswith("Em ghi lại nhu cầu") and "15 triệu" in review["text"] and "Sơn Trà" in review["text"]
    assert labels(review["markup"]) == ["Đúng rồi", "Sửa"]
    press(fa, bot, data_of(review["markup"], ":ok"))
    assert "Em cảm ơn" in bot.edits[-1]["text"] and bot.edits[-1]["markup"] is None
    sweep(feat, bot)
    card = bot.to(A)[-1]
    assert "Khách đã xác nhận nhu cầu" in card["text"] and "Gửi căn phù hợp" not in card["text"]
    assert "Lưu khách" in labels(card["markup"])
    assert flow_row() is None
    assert renter_rows() == [] and no_renter_writes == []


def test_full_first_message_asks_only_move_in_and_anything_else(feat, fa, bot, clock, auto_on, no_renter_writes):
    check_full_asks_only_move_in_and_free(feat, fa, bot, clock, no_renter_writes)


def test_mutation_first_message_not_read_asks_again(feat, fa, bot, clock, auto_on, no_renter_writes, monkeypatch):
    from db import secretary_auto
    original = secretary_auto.read_text
    monkeypatch.setattr(secretary_auto, "read_text",
                        lambda text, now: {} if text == FULL else original(text, now))
    with pytest.raises(AssertionError):
        check_full_asks_only_move_in_and_free(feat, fa, bot, clock, no_renter_writes)


def test_mutation_flow_end_calls_submit_draft(feat, fa, bot, clock, auto_on, no_renter_writes, monkeypatch):
    from db import secretary_auto
    from renter import renter_rules
    original = secretary_auto.finish

    def leaky(flow, **kw):
        renter_rules.submit_draft(flow["chat_id"], "tok", "", kw.get("now"))
        return original(flow, **kw)
    monkeypatch.setattr(secretary_auto, "finish", leaky)
    with pytest.raises(AssertionError):
        check_full_asks_only_move_in_and_free(feat, fa, bot, clock, no_renter_writes)


# ---------------------------------------------------------------- 2. a vague first message: Có / Không
def test_vague_first_message_gets_yes_no_and_no_keeps_nothing(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, VAGUE)
    assert sql("SELECT * FROM business_inbox") == []
    clock.advance(WAIT)
    sweep(feat, bot)
    ask = to_customer(bot)[-1]
    # SECEMBER 15/12: the greeting (default ON) goes first in the same message; the question drops its own "Chào"
    assert ask["text"].endswith("\n\nAnh/chị đang tìm thuê nhà phải không ạ?") and ask["text"].startswith("Chào anh/chị")
    assert labels(ask["markup"]) == ["Có", "Không"]
    press(fa, bot, data_of(ask["markup"], ":n"))
    assert flow_row() is None and sql("SELECT * FROM business_inbox") == [] and sql("SELECT * FROM business_cards") == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert len(to_customer(bot)) == 1 and len(bot.to(A)) == ACT      # silence afterwards; the broker got no card


def test_yes_asks_every_question(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, VAGUE)
    clock.advance(WAIT)
    sweep(feat, bot)
    press(fa, bot, data_of(to_customer(bot)[-1]["markup"], ":y"))
    assert "Ngân sách tối đa" in bot.edits[-1]["text"] and "Chào anh/chị, để tìm căn" in bot.edits[-1]["text"]


# ---------------------------------------------------------------- 3. the broker writes -> the flow stops
def test_broker_writing_at_any_step_stops_the_flow(feat, fa, bot, clock, auto_on):
    from db import secretary
    start_full(feat, bot, clock)
    assert flow_row()["state"] == "asking"
    own = {"connection_id": CONN, "chat_id": CUST1, "chat_type": "private", "from_id": A, "from_is_bot": False,
           "text": "question", "sent_by_bot": True, "date_ts": clock.t}
    assert secretary.receive_message(own)["why"] == "own_bot" and flow_row() is not None   # our own message: not the broker
    says(feat, bot, clock, "Chào chị, em gửi căn nhé", sender=A, chat=CUST1)
    assert flow_row() is None and sql("SELECT * FROM business_inbox") == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert len(to_customer(bot)) == 1


def test_broker_answering_before_the_wait_means_no_question(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    clock.advance(60)
    says(feat, bot, clock, "Dạ em chào chị", sender=A, chat=CUST1)
    clock.advance(WAIT)
    sweep(feat, bot)
    assert to_customer(bot) == [] and flow_row() is None


# ---------------------------------------------------------------- 4. only the customer's tap counts
def check_broker_tap_refused(feat, fa, bot, clock):
    first = start_full(feat, bot, clock)
    before = flow_row()
    toasts = press(fa, bot, data_of(first["markup"], ":m:next"), user=A)
    assert toasts == [("Nút này để khách trả lời, bạn không cần bấm ạ.", True)]
    after = flow_row()
    assert (after["state"], after["step"], after["parsed_json"]) == (before["state"], before["step"], before["parsed_json"])
    assert bot.edits == []


def test_broker_tap_on_the_customers_button_is_refused(feat, fa, bot, clock, auto_on):
    check_broker_tap_refused(feat, fa, bot, clock)


def test_mutation_without_the_tapper_check_the_broker_moves_the_flow(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary_auto
    original = secretary_auto.on_tap
    monkeypatch.setattr(secretary_auto, "on_tap", lambda fid, who, *a, **k: original(
        fid, (secretary_auto.get_flow(fid) or {}).get("chat_id", who), *a, **k))
    with pytest.raises(AssertionError):
        check_broker_tap_refused(feat, fa, bot, clock)


def make_free(uid):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE brokers SET tier='free', tier_expires_at=NULL, trial_ends_at=NULL WHERE user_id=?", (uid,))
        conn.commit()


def check_free_broker_gets_nothing(feat, bot, clock):
    make_free(B)
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)
    notice = bot.to(B)[-1]
    assert "Chế độ thư ký" in notice["text"] and "Premium" in notice["text"]
    assert "💎 Xem các gói" in labels(notice["markup"])
    says(feat, bot, clock, FULL, conn_id=CONN_B)
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2, conn_id=CONN_B)
    assert sql("SELECT * FROM business_inbox") == [] and sql("SELECT * FROM business_auto_seen") == []
    clock.advance(61)
    sweep(feat, bot)
    assert sql("SELECT * FROM business_cards") == [] and len(bot.to(B)) == 1       # no second notice within 7 days
    clock.advance(7 * 86400 + 10)
    says(feat, bot, clock, FULL, conn_id=CONN_B)
    assert len(bot.to(B)) == 2                                                     # once a week while still connected


def test_free_broker_messages_are_dropped_with_a_weekly_premium_notice(feat, bot, clock):
    check_free_broker_gets_nothing(feat, bot, clock)


def test_mutation_without_the_tier_gate_free_gets_cards(feat, bot, clock, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "is_premium", lambda *a, **k: True)
    with pytest.raises(AssertionError):
        check_free_broker_gets_nothing(feat, bot, clock)


def test_trial_broker_has_the_secretary(feat, bot, clock):
    make_free(B)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE brokers SET trial_ends_at=? WHERE user_id=?", (clock.t + 60 * 86400, B))   # gate: real clock
        conn.commit()
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)
    says(feat, bot, clock, FULL, conn_id=CONN_B)
    assert len(sql("SELECT * FROM business_inbox")) == 1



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
    A, B, CONN, CONN_B, CUST1, CUST2, FakeBot, clock, connect_broker, ctx_for, dispatch, feat, fresh_db, msg_update,
    sql, sweep, tap)

ROOT = pathlib.Path(__file__).resolve().parents[1]
FULL = "Cần thuê căn 2pn Sơn Trà dưới 15 triệu"            # budget + bedrooms + area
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
    assert to_customer(bot) == [] and len(bot.to(A)) == 1        # no card yet (the flow builds it), no question yet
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
    assert ask["text"] == "Chào anh/chị, anh/chị đang tìm thuê nhà phải không ạ?"
    assert labels(ask["markup"]) == ["Có", "Không"]
    press(fa, bot, data_of(ask["markup"], ":n"))
    assert flow_row() is None and sql("SELECT * FROM business_inbox") == [] and sql("SELECT * FROM business_cards") == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert len(to_customer(bot)) == 1 and len(bot.to(A)) == 1      # silence afterwards; the broker got no card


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


# ---------------------------------------------------------------- 5. typing instead of tapping
def test_customer_can_type_every_answer(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NO_BUDGET)
    assert "Ngân sách tối đa" in first["text"] and "12 triệu" not in first["text"]
    clock.advance(30)
    says(feat, bot, clock, "12 triệu")
    assert "dự định chuyển vào" in to_customer(bot)[-1]["text"]
    clock.advance(30)
    says(feat, bot, clock, "2026-12-20")
    assert "yêu cầu gì khác" in to_customer(bot)[-1]["text"]
    clock.advance(30)
    says(feat, bot, clock, "có ban công, cho nuôi mèo")
    review = to_customer(bot)[-1]
    assert "12 triệu" in review["text"] and "20/12/2026" in review["text"] and "có ban công, cho nuôi mèo" in review["text"]
    press(fa, bot, data_of(review["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["max_price"] == 12_000_000 and card["req"]["move_in_date"] == "2026-12-20"
    assert card["free_text"] == "có ban công, cho nuôi mèo" and "Yêu cầu khác của khách" in bot.to(A)[-1]["text"]


# ---------------------------------------------------------------- 6. Sửa on the review card
def reach_review(feat, fa, bot, clock):
    first = start_full(feat, bot, clock)
    press(fa, bot, data_of(first["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    return bot.edits[-1]


def test_edit_goes_back_to_one_step_and_returns_to_the_review(feat, fa, bot, clock, auto_on):
    review = reach_review(feat, fa, bot, clock)
    press(fa, bot, data_of(review["markup"], ":ed"))
    menu = bot.edits[-1]
    assert labels(menu["markup"]) == ["Ngân sách", "Phòng ngủ", "Khu vực", "Ngày vào ở", "Yêu cầu khác", "Xong"]
    assert menu["business_connection_id"] == CONN
    press(fa, bot, data_of(menu["markup"], ":e:budget"))
    question = bot.edits[-1]
    assert "Ngân sách tối đa" in question["text"]
    press(fa, bot, data_of(question["markup"], ":b:20"))
    again = bot.edits[-1]
    assert again["text"].startswith("Em ghi lại") and "20 triệu" in again["text"] and "15 triệu" not in again["text"]
    press(fa, bot, data_of(again["markup"], ":ed"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":x"))          # Xong = Đúng rồi
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["max_price"] == 20_000_000 and card["auto_state"] == "confirmed"


def test_edit_that_telegram_refuses_is_sent_as_a_new_message(feat, fa, bot, clock, auto_on):
    review = reach_review(feat, fa, bot, clock)
    bot.fail_edit = True
    sends = len(to_customer(bot))
    press(fa, bot, data_of(review["markup"], ":ed"))
    assert len(to_customer(bot)) == sends + 1 and to_customer(bot)[-1]["markup"] is not None


# ---------------------------------------------------------------- 7. a silent customer
def test_silent_customer_still_gives_the_broker_an_unconfirmed_card(feat, fa, bot, clock, auto_on):
    start_full(feat, bot, clock)
    clock.advance(WAIT)
    sweep(feat, bot)
    card = bot.to(A)[-1]
    assert "Khách chưa xác nhận" in card["text"] and flow_row() is None
    assert renter_rows() == []


# ---------------------------------------------------------------- 8. languages (7 sentences, Khanh 14/12)
@pytest.mark.parametrize("text, lang", [
    ("Mình cần thuê căn hộ 2 phòng ngủ ở Sơn Trà", "vi"),
    ("co can nao 3pn an thuong ko", "vi"),           # measured 14/12 before the change: en (wrong)
    ("Hi, I'm looking for a 2 bedroom apartment", "en"),
    ("Здравствуйте, ищу квартиру", "ru"),
    ("你好，我想租一套公寓", "zh"),
    ("안녕하세요 아파트 찾고 있어요", "ko"),
    ("2pn 10tr", "vi"),                              # measured 14/12 before the change: en (wrong)
])
def test_language_of_seven_sentences(text, lang):
    from db import secretary, secretary_auto
    assert secretary_auto.detect_lang(text) == lang
    assert secretary.detect_lang(text) == lang


def test_language_code_then_vietnamese_as_the_last_resort():
    from db import secretary_auto
    assert secretary_auto.detect_lang("ok", "ru") == "ru"
    assert secretary_auto.detect_lang("ok", "en-US") == "en"
    assert secretary_auto.detect_lang("ok", None) == "vi"


def test_english_customer_hears_english_and_russian_gets_the_renter_bot_line(feat, fa, bot, clock, auto_on):
    from renter import renter_text
    first = start_full(feat, bot, clock, "Hi, I'm looking for a 2 bedroom apartment in Son Tra, max 15 million")
    assert first["text"].startswith("Hi, Anna! To find the right place") and "When would you like to move in?" in first["text"]
    from db import secretary_auto
    flow = {"flow_id": "x", "lang": "ru", "parsed": {}, "broker_id": A}
    assert secretary_auto.step_view(flow, "budget")["text"].startswith(renter_text.get("ask_budget", "ru"))


# ---------------------------------------------------------------- 9. quiet hours, settings off
def test_quiet_hours_send_without_sound(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import settings
    monkeypatch.setattr(settings, "is_quiet_minute", lambda minute, path=None: True)
    first = start_full(feat, bot, clock)
    assert first["silent"] is True


def check_inside_hours_asks_at_once(feat, bot, clock):
    """The test clock is 10:00 Vietnam time: a window 08:00-12:00 holds it."""
    from db import secretary_auto
    secretary_auto.set_settings(A, {"enabled": True, "hours": {"start": "08:00", "end": "12:00"}})
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    clock.advance(15)
    sweep(feat, bot)
    assert len(to_customer(bot)) == 1 and "dự định chuyển vào" in to_customer(bot)[0]["text"]


def test_inside_hours_asks_at_once_outside_hours_waits_for_the_broker(feat, bot, clock):
    from db import secretary_auto
    check_inside_hours_asks_at_once(feat, bot, clock)
    secretary_auto.set_settings(A, {"hours": {"start": "13:00", "end": "14:00"}})      # 10:00 is outside now
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2)
    clock.advance(61)
    sweep(feat, bot)
    assert to_customer(bot, CUST2) == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert len(to_customer(bot, CUST2)) == 1


def test_mutation_without_the_at_once_branch_inside_hours_waits(feat, bot, clock, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "ask_at", lambda settings, now: now + settings["wait_minutes"] * 60)
    with pytest.raises(AssertionError):
        check_inside_hours_asks_at_once(feat, bot, clock)


def test_setting_off_keeps_the_bot_silent(feat, fa, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    clock.advance(61)
    sweep(feat, bot)
    clock.advance(WAIT)
    sweep(feat, bot)
    assert to_customer(bot) == [] and flow_row() is None
    assert len(bot.to(A)) == 2           # the explanation + the usual card, as before


def test_known_customer_within_30_days_is_not_asked(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "chào anh")
    for _ in range(2):                    # "looking to rent?" then no tap: the flow is dropped
        clock.advance(WAIT)
        sweep(feat, bot)
    assert flow_row() is None and sql("SELECT * FROM business_cards") == []      # no tap: nothing kept
    clock.advance(10 * 86400)
    says(feat, bot, clock, FULL)
    assert flow_row() is None
    clock.advance(31 * 86400)
    says(feat, bot, clock, FULL)
    assert flow_row()["state"] == "pending"


def test_settings_defaults_validation_and_api():
    from db import secretary_auto
    from webapp import api
    body, status = api.get_secretary_auto(A)
    assert status == 200
    assert {k: body[k] for k in ("enabled", "wait_minutes", "hours", "scope", "tier_locked", "locked_scopes")} == {
        "enabled": False, "wait_minutes": 5, "hours": None, "scope": {"greet": False, "ask": True, "match": False},
        "tier_locked": False, "locked_scopes": ["greet", "match"]}
    body, status = api.put_secretary_auto(A, {"enabled": True, "wait_minutes": 10,
                                              "hours": {"start": "22:00", "end": "07:00"}})
    assert status == 200 and body["enabled"] and body["wait_minutes"] == 10 and body["hours"]["start"] == "22:00"
    assert api.put_secretary_auto(A, {"scope": {"match": True}})[1] == 400
    assert api.put_secretary_auto(A, {"wait_minutes": 0})[1] == 400
    with pytest.raises(ValueError):
        secretary_auto.set_settings(A, {"scope": {"greet": True}})


# ---------------------------------------------------------------- 10. Premium only (Khanh 14/12: "Gói miễn phí ko có thư ký")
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


def test_premium_ending_mid_flow_finishes_the_flow_but_takes_no_new_message(feat, fa, bot, clock, auto_on):
    start_full(feat, bot, clock, NO_BUDGET)
    make_free(A)
    clock.advance(30)
    says(feat, bot, clock, "12 triệu")
    assert "dự định chuyển vào" in to_customer(bot)[-1]["text"]          # the started flow goes on
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2)
    assert [r["chat_id"] for r in sql("SELECT chat_id FROM business_inbox")] == [CUST1]   # the new customer is dropped
    clock.advance(WAIT)
    sweep(feat, bot)
    card = bot.to(A)[-1]
    assert "Khách chưa xác nhận" in card["text"]
    tap(feat, bot, [b.callback_data for row in card["markup"].inline_keyboard for b in row
                    if b.text == "Lưu khách"][0])
    assert sql("SELECT saved_client_id FROM business_cards")[0]["saved_client_id"]   # card buttons still work


# ---------------------------------------------------------------- 11. AI ceiling
def test_ai_ceiling_reached_keeps_the_text_with_rules_only(feat, fa, bot, clock, auto_on, monkeypatch, no_ai):
    from db import secretary_auto
    first = start_full(feat, bot, clock)
    press(fa, bot, data_of(first["markup"], ":m:this"))
    monkeypatch.setattr(secretary_auto, "_ai_counts", lambda broker_id: (secretary_auto.AI_PER_BROKER_DAILY, 0.0, 0.0))
    says(feat, bot, clock, "có ban công")
    assert no_ai == [] and "có ban công" in to_customer(bot)[-1]["text"]      # no AI call, the flow goes on
    assert (secretary_auto.AI_PER_BROKER_DAILY, secretary_auto.AI_DAILY_USD, secretary_auto.AI_MONTHLY_USD) == (50, 1.0, 15.0)
    monkeypatch.setattr(secretary_auto, "_ai_counts", lambda broker_id: (0, 0.0, 0.0))   # under the ceiling
    press(fa, bot, data_of(to_customer(bot)[-1]["markup"], ":ed"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":e:free"))
    says(feat, bot, clock, "cho nuôi mèo")
    assert no_ai == ["sec_free_text"] and "cho nuôi mèo" in to_customer(bot)[-1]["text"]   # booked as the secretary




# ---------------------------------------------------------------- 12. source guards
def test_auto_sends_come_only_from_the_auto_handler_and_the_prefix_is_new():
    import ast
    import os
    callers, prefixes = set(), []
    skip = {"tests", ".coord", ".codex-worktrees", ".claude", ".git", "node_modules", "data", "logs", "venv", ".venv"}
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip and not (folder == str(ROOT) and d.startswith("."))]
        for name in files:
            if not name.endswith(".py"):
                continue
            path = pathlib.Path(folder) / name
            rel = path.relative_to(ROOT).as_posix()
            try:
                source = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if '"sxa:' in source or "'sxa:" in source or 'r"^sxa' in source:
                prefixes.append(rel)
            if "auto_send" not in source and "auto_edit" not in source:
                continue
            for node in ast.walk(ast.parse(source)):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ("auto_send", "auto_edit", "auto_edit_markup")):
                    callers.add(rel)
    assert callers == {"broker_clients/feat_secretary_auto.py"}
    assert prefixes == []          # the prefix is built from db.secretary_auto.CB only

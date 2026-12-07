"""ASKQ on the broker side (Daisy): M01 content and privacy, translation of the question, reply matching, invite button,
broker who blocked Daisy, no bridge (spec 1.4, 1.5, 1.9, 4, 5.4, 5.5; T11 T13 T14 T20 T23-T28).
Red on main 180d7e0a: no askq_dispatch step, no renter_questions table, no M01."""
import importlib
import re
import sqlite3
from contextlib import closing

from askq_harness import (  # noqa: F401
    C, E01_HEAD, L, M01_BTN_INVITE, M01_BTN_REPLY, M01_HEAD, M01_NEEDS, M01_TAIL, M03, M04_PARTS, M06, M07_VI, M08,
    NAMES, O02_PARTS, PHONES, RENTER_NAME, RENTER_PHONE, RENTER_TG, ai, app, ask_ok, asked_and_delivered, broker_says,
    broker_taps, button, count_ops, flat_buttons, is_force_reply, daisy, daisy_ctx, dump, ember, home_ok, item_for, leaks, m01_calls, one_home, only_m01,
    ops, pump, questions, reply_via_button, rw,
)


# ---- M01 and what the broker may see ----------------------------------------------------------------------------

def test_m01_reaches_the_broker_with_the_approved_lines_and_two_buttons(app, rw):
    bot = daisy(rw)
    rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot, text="Có chỗ để xe máy không?")
    text = m01["text"]
    assert text.startswith(M01_HEAD), text
    assert "«Có chỗ để xe máy không?»" in text and M01_NEEDS in text and M01_TAIL in text, text
    assert M08 not in text and "Nguyên văn" not in text, "a Vietnamese question has no original line"
    button(m01, M01_BTN_REPLY)
    button(m01, M01_BTN_INVITE)
    row = questions(rw, rid)[0]
    assert row["status"] == "sent_to_broker" and row["delivered_at"] is not None, dict(row)
    pump(rw, bot)
    assert len(m01_calls(bot)) == 1, "a second run of the job sends nothing again"


def test_t28_the_broker_never_sees_the_renter_s_name_number_or_handle(app, rw):
    bot = daisy(rw)
    _rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    text = m01["text"] + " " + " ".join(b.text + str(getattr(b, "url", "") or "") for b in
                                        flat_buttons(m01))
    assert leaks(text) == [], leaks(text)
    assert str(RENTER_TG) not in text and "@user" not in text
    assert RENTER_NAME not in text and RENTER_PHONE not in text


# ---- T11 / T13 / T14: translation of the question ---------------------------------------------------------------

def test_t11_an_english_question_reaches_the_broker_in_vietnamese_with_the_original(app, rw, ai):
    ai.replies["Is parking included?"] = "Có chỗ đậu xe không?"
    bot = daisy(rw)
    rid, key, _lid = one_home(app, rw, lang="en")
    ask_ok(app, rid, key, text="Is parking included?")
    pump(rw, bot)
    text = only_m01(bot)["text"]
    assert "«Có chỗ đậu xe không?»" in text, text
    assert re.search(r"Nguyên văn \([^)]+\): «Is parking included\?»", text), text
    assert any(c["target"] == "vi" for c in ai.calls), ai.calls


def test_t13_a_vietnamese_renter_costs_no_ai_call(app, rw, ai, monkeypatch):
    bot = daisy(rw)
    _rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    reply_via_button(bot, m01, "Có, miễn phí xe máy", monkeypatch)
    ember(rw, bot)
    assert ai.calls == [], ai.calls


def test_t14_ai_down_the_broker_still_gets_the_question_at_once_with_m08(app, rw, ai):
    bot = daisy(rw)
    rid, key, _lid = one_home(app, rw, lang="en")
    ask_ok(app, rid, key, text="Is parking included?")       # ai.replies is empty: every call fails
    pump(rw, bot)
    text = only_m01(bot)["text"]
    assert "Is parking included?" in text and M08 in text, text


# ---- T23 / T24 / T25: matching the broker's reply ----------------------------------------------------------------

def _listing_count(rw, uid=L):
    with closing(sqlite3.connect(rw.path)) as conn:
        return conn.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id=?", (uid,)).fetchone()[0]


def test_t12_reply_button_then_answer_is_passed_on(app, rw, monkeypatch):
    bot = daisy(rw)
    rid, key, _lid, m01 = asked_and_delivered(app, rw, bot)
    _tapped, replied = reply_via_button(bot, m01, "Có, miễn phí xe máy", monkeypatch)
    assert any(M03 in c["text"] for c in replied if c["chat_id"] == L), [c["text"] for c in replied]
    row = questions(rw, rid)[0]
    assert row["status"] == "answered" and row["answer_vi"] == "Có, miễn phí xe máy", dict(row)
    assert "Có, miễn phí xe máy" in item_for(home_ok(app, rid, key), "Có chỗ để xe máy không?").__repr__()


def test_t23_a_swipe_reply_on_the_m01_card_is_taken_and_makes_no_listing(app, rw):
    bot = daisy(rw)
    rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    before = _listing_count(rw)
    replied = broker_says(bot, L, "Có, miễn phí xe máy", reply_to=m01["message_id"])
    assert any(M03 in c["text"] for c in replied if c["chat_id"] == L), [c["text"] for c in replied]
    assert questions(rw, rid)[0]["status"] == "answered"
    assert _listing_count(rw) == before


def test_t24_a_plain_post_while_a_question_waits_goes_to_intake(app, rw, monkeypatch):
    monkeypatch.setenv("LISTING_AI", "0")
    bot = daisy(rw)
    rid, _key, _lid, _m01 = asked_and_delivered(app, rw, bot)
    post = ("Cho thuê căn hộ 2PN Sơn Trà, giá 12tr/tháng, full nội thất, 1 WC, trống ngay, cọc 1 tháng, "
            "thuê tối thiểu 6 tháng")
    replied = broker_says(bot, L, post)
    words = [c["text"] for c in replied if c["chat_id"] == L]
    assert not any(M03 in t or M06 in t or M04_PARTS[0] in t for t in words), words
    row = questions(rw, rid)[0]
    assert row["status"] == "sent_to_broker" and not row["answer_vi"], dict(row)
    assert replied, "the post was swallowed: Daisy answered nothing"


def test_t25_the_reply_still_matches_after_daisy_restarts(app, rw, monkeypatch):
    bot = daisy(rw)
    rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    tapped = broker_taps(bot, L, button(m01, M01_BTN_REPLY).callback_data, m01["message_id"], monkeypatch)
    prompt = [c for c in tapped if c["chat_id"] == L and is_force_reply(c)]
    assert len(prompt) == 1, [c["text"] for c in tapped]
    # restart: a new process has a new bot object, empty user_data, and every askq module loaded again
    import sys
    for name in [n for n in list(sys.modules) if "askq" in n and not n.startswith(("askq_harness", "test_askq"))]:
        importlib.reload(sys.modules[name])
    fresh = daisy(rw)
    fresh.calls.extend(bot.calls)
    replied = broker_says(fresh, L, "Có, miễn phí xe máy", reply_to=prompt[0]["message_id"], ctx=daisy_ctx(fresh))
    assert any(M03 in c["text"] for c in replied if c["chat_id"] == L), [c["text"] for c in replied]
    assert questions(rw, rid)[0]["answer_vi"] == "Có, miễn phí xe máy"


def test_a_second_answer_to_an_answered_question_gets_m06(app, rw, monkeypatch):
    bot = daisy(rw)
    rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    broker_says(bot, L, "Có, miễn phí xe máy", reply_to=m01["message_id"])
    again = broker_says(bot, L, "À quên, ô tô cũng được", reply_to=m01["message_id"])
    assert any(M06 in c["text"] for c in again if c["chat_id"] == L), [c["text"] for c in again]
    assert questions(rw, rid)[0]["answer_vi"] == "Có, miễn phí xe máy"


# ---- T26: invite button --------------------------------------------------------------------------------------

def test_t26_invite_button_sends_m07_to_the_renter_and_closes_the_question(app, rw, monkeypatch):
    bot = daisy(rw)
    rid, key, _lid, m01 = asked_and_delivered(app, rw, bot)
    broker_taps(bot, L, button(m01, M01_BTN_INVITE).callback_data, m01["message_id"], monkeypatch)
    assert questions(rw, rid)[0]["status"] == "answered"
    assert M07_VI in dump(item_for(home_ok(app, rid, key), "Có chỗ để xe máy không?"))
    ember(rw, bot)
    assert any(M07_VI in t for t in bot.texts_to(RENTER_TG)), bot.texts_to(RENTER_TG)


# ---- T20: broker blocked Daisy --------------------------------------------------------------------------------

def test_t20_a_broker_who_blocked_daisy_gets_nothing_renter_sees_c13_ops_told_once(app, rw, ops):
    from db import outbox_block
    bot = daisy(rw)
    rid, key, _lid = one_home(app, rw)
    outbox_block.mark_blocked(L, "Forbidden")
    ask_ok(app, rid, key, text="Có chỗ để xe máy không?")
    pump(rw, bot)
    pump(rw, bot)
    assert m01_calls(bot) == []
    assert questions(rw, rid)[0]["status"] == "broker_unreachable"
    assert C["C13"]["vi"] in dump(item_for(home_ok(app, rid, key), "Có chỗ để xe máy không?"))
    assert count_ops(ops, [bot], O02_PARTS) == 1, ops
    assert any(NAMES[L] in t and str(L) in t for t in ops if O02_PARTS[0] in t), ops


# ---- T27 / 1.9: Telegram only, no bridge lane ----------------------------------------------------------------

def test_t27_the_question_never_goes_into_a_bridge_table(app, rw):
    bot = daisy(rw)
    question = "Căn này có chỗ phơi đồ riêng không?"
    asked_and_delivered(app, rw, bot, text=question)
    with closing(sqlite3.connect(rw.path)) as conn:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'"
                                             " AND (name LIKE '%bridge%' OR name LIKE 'wa_%' OR name LIKE 'zalo%')")]
        for table in tables:
            rows = conn.execute(f"SELECT * FROM {table}").fetchall()
            assert question not in repr(rows), table

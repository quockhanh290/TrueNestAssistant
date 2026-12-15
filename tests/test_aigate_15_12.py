"""AIGATE 15/12 (Khanh): the AI decides whether the FIRST message of a conversation is a rental ask; the text reader is
only the fallback.  Guards: 5 AI calls per customer per day, 200 sec_intent calls per broker per day (not part of the 50
sec_free_text), the 1 USD / 15 USD pool, same words reused for 24 h, 1,000 characters, one burst = one call, no AI for a
message in the middle of a conversation.  The network is faked (sec_intent_ai._http); the ledger, the handlers, the DB are
real.  No real API call."""
import json

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, CUST1, CUST2, FULL, VAGUE, WAIT, auto_on, bot, clock, connect_broker, feat, fresh_db, no_ai, no_renter_writes,
    says, sql, sweep, to_customer)

PRIVATE = "bên anh có bán xe máy cũ không"          # the text reader says: not a rental ask
CHAT_RENT = "chào anh, em hỏi căn bên anh còn không ạ"   # the text reader says: not a rental ask; the AI says yes


@pytest.fixture(autouse=True)
def notify_each(fresh_db):
    from db import secretary_auto
    secretary_auto.set_settings(A, {"notify_silent": "each"})


@pytest.fixture()
def ai(monkeypatch):
    """The fake network.  .verdicts: text -> True/False (default: False); .mode: 'ok' | 'garbage' | 'raise'."""
    from ai import sec_intent_ai
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")

    class Fake:
        calls = []
        verdicts = {}
        mode = "ok"

    fake = Fake()
    fake.calls = []
    fake.verdicts = {CHAT_RENT: True, VAGUE: True}

    def http(body, headers, timeout):
        content = body["messages"][0]["content"]
        text = content[len("<text>"):-len("</text>")]
        fake.calls.append(content)
        if fake.mode == "raise":
            raise OSError("network down")
        if fake.mode == "garbage":
            return {"content": [{"type": "text", "text": "I think so"}], "usage": {"input_tokens": 90, "output_tokens": 5}}
        verdict = fake.verdicts.get(text, False)
        return {"content": [{"type": "text", "text": json.dumps({"rental": verdict, "confidence": 0.9})}],
                "usage": {"input_tokens": 90, "output_tokens": 12}}
    monkeypatch.setattr(sec_intent_ai, "_http", http)
    return fake


def notices(bot):
    return [c["text"] for c in bot.to(A) if c["text"].startswith("🤫")]


def inbox():
    return sql("SELECT * FROM business_inbox")


def intent_rows():
    return sql("SELECT * FROM ai_calls WHERE module='sec_intent'")


# ---------------------------------------------------------------- the AI decides
def check_ai_true_buffers_a_message_the_rules_miss(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT_RENT)
    assert len(ai.calls) == 1 and len(inbox()) == 1
    assert [r["actor_id"] for r in intent_rows()] == [A]          # booked as sec_intent for the broker


def test_ai_true_keeps_a_message_the_text_reader_misses(feat, bot, clock, ai):
    check_ai_true_buffers_a_message_the_rules_miss(feat, bot, clock, ai)


def test_ai_false_overrides_a_text_the_rules_would_take(feat, bot, clock, ai, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)                    # the rules read budget + bedrooms + area; the AI says no
    assert len(ai.calls) == 1
    assert inbox() == [] and sql("SELECT * FROM business_auto_flows") == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert to_customer(bot) == []                   # the customer hears nothing: it may be a private talk
    assert notices(bot) == ["🤫 Thư ký chưa trả lời khách Anna: tin không giống yêu cầu thuê nhà."]


def test_ai_true_skips_the_looking_to_rent_question(feat, bot, clock, ai, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, VAGUE)
    clock.advance(WAIT)
    sweep(feat, bot)
    sent = to_customer(bot)
    assert sent and "phải không ạ" not in sent[-1]["text"].split("\n")[-1] or "ngân sách" in sent[-1]["text"].lower()
    assert sql("SELECT clear FROM business_auto_flows")[0]["clear"] == 1


@pytest.mark.parametrize("mode", ["garbage", "raise"])
def test_ai_failure_falls_back_to_the_text_reader(feat, bot, clock, ai, mode):
    ai.mode = mode
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    assert len(inbox()) == 1                        # the rules still keep a clear rental ask
    says(feat, bot, clock, PRIVATE, sender=CUST2, chat=CUST2, name="Binh")
    assert len(inbox()) == 1 and len(ai.calls) == 2


def test_no_key_means_no_call_and_the_text_reader(feat, bot, clock, ai, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    assert ai.calls == [] and len(inbox()) == 1 and intent_rows() == []


def test_a_locked_broker_gets_no_ai_call(feat, bot, clock, ai, monkeypatch):
    from db import ai_budget_overrides
    monkeypatch.setattr(ai_budget_overrides, "ai_locked", lambda *a, **k: True)
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    assert ai.calls == [] and len(inbox()) == 1     # the reservation is refused: the rules decide


# ---------------------------------------------------------------- guard 3: same words, one burst, 1,000 characters
def test_the_same_words_from_the_same_customer_are_not_read_twice(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, PRIVATE)
    clock.advance(11 * 60)
    says(feat, bot, clock, "  " + PRIVATE.upper() + " ")
    assert len(ai.calls) == 1


def test_mutation_without_the_hash_cache_the_same_words_are_read_again(feat, bot, clock, ai, monkeypatch):
    from db import secretary_aigate
    counter = iter(range(10 ** 6))
    monkeypatch.setattr(secretary_aigate, "_hash", lambda text: str(next(counter)))
    with pytest.raises(AssertionError):
        test_the_same_words_from_the_same_customer_are_not_read_twice(feat, bot, clock, ai)


def test_the_cache_expires_after_a_day(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, PRIVATE)
    clock.advance(24 * 3600 + 5)
    says(feat, bot, clock, PRIVATE)
    assert len(ai.calls) == 2


def check_a_burst_is_one_call(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    for i in range(4):
        says(feat, bot, clock, PRIVATE + " " + str(i))
        clock.advance(8)
    assert len(ai.calls) == 1


def test_messages_in_a_burst_are_one_ai_call(feat, bot, clock, ai):
    check_a_burst_is_one_call(feat, bot, clock, ai)


def test_mutation_without_the_burst_window_every_message_calls(feat, bot, clock, ai, monkeypatch):
    from db import secretary_aigate
    monkeypatch.setattr(secretary_aigate, "BURST_SECONDS", 0)
    with pytest.raises(AssertionError):
        check_a_burst_is_one_call(feat, bot, clock, ai)


def test_a_rental_ask_inside_a_burst_is_still_read_by_the_rules(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "chào anh")
    clock.advance(8)
    says(feat, bot, clock, FULL)                    # inside the burst: no new AI call, the text reader keeps it
    assert len(ai.calls) == 1 and len(inbox()) == 1


def test_only_the_first_thousand_characters_go_to_the_ai(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "x" * 3000)
    assert len(ai.calls) == 1 and len(ai.calls[0]) == 1000 + len("<text></text>")
    from ai import sec_intent_ai
    assert sec_intent_ai.MAX_CHARS == 1000


def test_the_prompt_is_the_measured_one():
    from ai import sec_intent_ai
    assert sec_intent_ai.SYSTEM.startswith("You classify ONE message a person sent to a rental broker (private chat)")
    assert sec_intent_ai.SYSTEM.endswith('{"rental": true|false, "confidence": number 0..1}.')
    assert sec_intent_ai.MODEL == "claude-haiku-5-5"


def test_no_word_of_the_customer_is_kept(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, PRIVATE)
    dump = json.dumps(sql("SELECT * FROM business_intent_log"), ensure_ascii=False)
    assert dump != "[]" and "xe máy" not in dump and len(sql("SELECT * FROM business_intent_log")[0]["text_hash"]) == 32


# ---------------------------------------------------------------- only the first message
def check_middle_of_a_conversation_is_not_read(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT_RENT)                # first message: the AI says yes, the text waits
    clock.advance(90)
    says(feat, bot, clock, "khoảng 10 triệu thôi anh")
    clock.advance(90)
    says(feat, bot, clock, "ở Sơn Trà nhé")
    assert len(ai.calls) == 1 and len(inbox()) == 3


def test_a_waiting_conversation_is_not_read_again(feat, bot, clock, ai):
    check_middle_of_a_conversation_is_not_read(feat, bot, clock, ai)


def test_mutation_calling_the_ai_for_a_message_in_the_middle(feat, bot, clock, ai, monkeypatch):
    from db import secretary_aigate
    real = secretary_aigate.decide
    # the mutated gate: every message asks, and the answer is asked afresh (no burst, no cache)
    monkeypatch.setattr(secretary_aigate, "BURST_SECONDS", 0)
    monkeypatch.setattr(secretary_aigate, "_hash", lambda text: object().__repr__())
    import db.secretary as secretary
    src_waiting = secretary._rows

    def rows(query, args=(), path=None):
        if query.startswith("SELECT 1 FROM business_inbox WHERE connection_id=? AND chat_id=? LIMIT 1"):
            return []                               # "nothing waiting": the gate no longer sees the conversation
        return src_waiting(query, args, path)
    monkeypatch.setattr(secretary, "_rows", rows)
    with pytest.raises(AssertionError):
        check_middle_of_a_conversation_is_not_read(feat, bot, clock, ai)


def test_a_pending_flow_message_is_not_read(feat, bot, clock, ai, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT_RENT)
    assert sql("SELECT state FROM business_auto_flows")[0]["state"] == "pending"
    clock.advance(70)
    says(feat, bot, clock, "10 triệu nha anh")
    assert len(ai.calls) == 1


def test_a_followup_card_message_is_not_read(feat, bot, clock, ai, monkeypatch):
    import db.secretary as secretary
    monkeypatch.setattr(secretary, "open_followup_card", lambda *a, **k: {"card_id": "x"})
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "ok anh")
    assert ai.calls == []


# ---------------------------------------------------------------- wording
def test_the_new_reason_is_bilingual_and_marked_for_approval():
    from db import secretary_notice
    assert secretary_notice.REASON["too_many"]["vi"].startswith("khách nhắn quá nhiều tin")
    assert secretary_notice.REASON["too_many"]["en"].startswith("the customer sent too many messages")
    assert "too_many" in secretary_notice.REASONS and "too_many" not in secretary_notice.ERROR_REASONS
    import pathlib
    source = (pathlib.Path(__file__).resolve().parents[1] / "db" / "secretary_notice.py").read_text(encoding="utf-8")
    assert "CHO KHANH DUYET 15/12" in source.split('"too_many"')[0].splitlines()[-2]

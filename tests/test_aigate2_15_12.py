"""AIGATE 15/12 (part 2): the broker ceilings -- 200 sec_intent a day apart from the 50 sec_free_text, the broker's
general count of AI calls untouched, the secretary's USD pool counts both modules.  Fake network, real ledger."""
import pytest

from test_aigate_15_12 import (  # noqa: F401  (fixtures + helpers of part 1)
    A, CUST2, PRIVATE, ai, bot, clock, connect_broker, feat, fresh_db, no_ai, no_renter_writes, notices, notify_each,
    says)

# ---------------------------------------------------------------- guard 1: per customer per day
def five_then_sixth(feat, bot, clock, ai):
    connect_broker(feat, bot, clock)
    for i in range(6):
        says(feat, bot, clock, PRIVATE + " " + str(i))
        clock.advance(11 * 60)


def check_per_customer_cap(feat, bot, clock, ai):
    five_then_sixth(feat, bot, clock, ai)
    assert len(ai.calls) == 5                       # the sixth is read by the rules
    assert notices(bot)[-1] == ("🤫 Thư ký chưa trả lời khách Anna: khách nhắn quá nhiều tin, thư ký chỉ dùng bộ đọc "
                                "thường cho tin này.")


def test_a_customer_gets_five_ai_readings_a_day_then_the_rules(feat, bot, clock, ai):
    check_per_customer_cap(feat, bot, clock, ai)


def test_mutation_without_the_customer_cap_the_sixth_calls_the_ai(feat, bot, clock, ai, monkeypatch):
    from db import secretary_aigate
    monkeypatch.setattr(secretary_aigate, "PER_CUSTOMER_DAILY", 10 ** 6)
    with pytest.raises(AssertionError):
        check_per_customer_cap(feat, bot, clock, ai)


def test_the_cap_is_per_customer_and_per_day(feat, bot, clock, ai):
    five_then_sixth(feat, bot, clock, ai)
    says(feat, bot, clock, PRIVATE + " other", sender=CUST2, chat=CUST2, name="Binh")
    assert len(ai.calls) == 6                       # another customer has his own five
    clock.advance(24 * 3600)
    says(feat, bot, clock, PRIVATE + " tomorrow")
    assert len(ai.calls) == 7                       # a new Vietnam day


# ---------------------------------------------------------------- guard 2: 200 per broker, apart from the 50
def test_the_broker_ceiling_sends_the_rules_and_one_broker_line_a_day(feat, bot, clock, ai, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "INTENT_PER_BROKER_DAILY", 1)
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, PRIVATE)
    says(feat, bot, clock, PRIVATE, sender=CUST2, chat=CUST2, name="Binh")
    clock.advance(2 * 3600)
    says(feat, bot, clock, PRIVATE + " 2", sender=CUST2, chat=CUST2, name="Binh")
    assert len(ai.calls) == 1
    caps = [t for t in notices(bot) if "lượt đọc AI" in t]
    assert len(caps) == 1                           # once a day, not once per customer


def test_sec_intent_has_its_own_count_and_does_not_use_up_the_fifty(fresh_db):
    from ai import ai_budget
    from db import secretary_auto
    with ai_budget.acting_as(A, "broker"):
        for _ in range(60):
            assert ai_budget.settle(ai_budget.reserve("sec_intent"), "claude-haiku-5-5", 90, 12) is not None
    assert secretary_auto.ai_allowed(A) is True                          # the 50 sec_free_text are untouched
    assert secretary_auto.ai_allowed(A, "sec_intent") is True
    assert (secretary_auto.INTENT_PER_BROKER_DAILY, secretary_auto.AI_PER_BROKER_DAILY) == (200, 50)


def test_mutation_counting_sec_intent_into_the_fifty_blocks_free_text(fresh_db, monkeypatch):
    from ai import ai_budget
    from db import secretary_auto
    with ai_budget.acting_as(A, "broker"):
        for _ in range(60):
            ai_budget.settle(ai_budget.reserve("sec_intent"), "claude-haiku-5-5", 90, 12)

    def mutated(broker_id):
        conn = ai_budget._db()
        n = conn.execute("SELECT COUNT(*) FROM ai_calls WHERE actor_id=? AND module IN ('sec_free_text','sec_intent')"
                         " AND vn_day=?", (broker_id, ai_budget._day())).fetchone()[0]
        conn.close()
        return n, 0.0, 0.0
    monkeypatch.setattr(secretary_auto, "_ai_counts", mutated)
    with pytest.raises(AssertionError):
        assert secretary_auto.ai_allowed(A) is True


def test_sec_intent_does_not_use_up_the_brokers_general_ai_count(fresh_db):
    from ai import ai_budget
    with ai_budget.acting_as(A, "broker"):
        for _ in range(105):
            ai_budget.settle(ai_budget.reserve("sec_intent"), "claude-haiku-5-5", 90, 12)
        assert ai_budget.reserve("listing_parse") is not None        # the general 100 a day is still free


def test_the_pool_of_the_secretary_counts_both_modules(fresh_db, monkeypatch):
    from db import secretary_auto
    from ai import ai_budget
    with ai_budget.acting_as(A, "broker"):
        ai_budget.settle(ai_budget.reserve("sec_intent"), "claude-haiku-5-5", 100_000_000, 0)   # far above 0.5 USD
    monkeypatch.setattr(secretary_auto, "AI_DAILY_USD", 0.5)
    assert secretary_auto.ai_allowed(A, "sec_intent") is False and secretary_auto.ai_allowed(A) is False



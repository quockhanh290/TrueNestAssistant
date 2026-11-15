"""SEC3a acceptance: every AI module goes through ai_budget (spec sections 0, 3.3, 3.4, 3.5, 3.6, 3.7).
The AI is faked at the HTTP layer (urllib.request.urlopen); a blocked call must never reach it."""
import datetime as dt
import uuid

import pytest

from sec3_harness import (  # noqa: F401
    BROKER, HAIKU, OTHER, RENTER, T0, VN, app, bud, need, reply, sec, text, world,
)

LISTING_REPLY = '{"price_vnd": 12000000, "district": null, "street": null}'


def unique(prefix="Cho thuê căn hộ 2PN 12 triệu"):
    return f"{prefix} mã {uuid.uuid4().hex[:8]}"


def ai_cost(b):
    return b.mod.cost_usd(HAIKU, 1500, 90)                  # the FakeAnthropic usage


# --- listing_ai ---------------------------------------------------------------------------------------------
def test_listing_ai_call_is_counted_and_costed(bud, monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    listing_ai = need("ai.listing_ai")
    reply(bud.w.ai, LISTING_REPLY)
    with bud.mod.acting_as(BROKER, "broker"):
        listing_ai.read_listing(unique())
    assert len(bud.w.ai.calls) == 1
    assert bud.mod.calls_today(BROKER, role="broker", module="listing_ai") == 1
    assert bud.mod.spent_today_usd() == pytest.approx(ai_cost(bud))


def test_listing_ai_blocked_uses_parser_and_is_not_cached(bud, monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    listing_ai = need("ai.listing_ai")
    reply(bud.w.ai, LISTING_REPLY)
    bud.fill(BROKER, "broker", 100)
    post = unique()
    with bud.mod.acting_as(BROKER, "broker"):
        result = listing_ai.read_listing(post)
    assert bud.w.ai.calls == []                              # blocked before the request
    assert isinstance(result.get("fields"), dict)            # the parser answered
    bud.at(dt.datetime(2026, 11, 11, 0, 5, tzinfo=VN))
    with bud.mod.acting_as(BROKER, "broker"):
        listing_ai.read_listing(post)
    assert len(bud.w.ai.calls) == 1                          # next day the same text is read by the AI


# --- desc_ai via rawdesc ------------------------------------------------------------------------------------
def test_desc_ai_counts_for_the_listing_owner_and_old_cap_is_gone(bud, monkeypatch):
    rawdesc = need("db.rawdesc")
    monkeypatch.setenv("DESC_AI_DAILY_CAP", "0")             # the old 300/day cap no longer exists
    lid = bud.w.listing(description="")
    out = rawdesc.draft_from_source(bud.w.db.get_listing(lid, path=bud.w.path), door="bot", path=bud.w.path)
    # SEC8 (Khanh 12/11): one draft = desc_ai + line_ai, both counted for the listing owner (2 calls on the cap)
    assert len(bud.w.ai.calls) == 2, out
    assert bud.mod.calls_today(BROKER, role="broker", module="desc_ai") == 1
    assert bud.mod.calls_today(BROKER, role="broker", module="line_ai") == 1
    assert bud.mod.calls_today(BROKER, role="broker") == 2
    assert bud.mod.spent_today_usd() == pytest.approx(2 * ai_cost(bud))


def test_desc_ai_blocked_owner_gets_cap_without_a_call(bud):
    rawdesc = need("db.rawdesc")
    lid = bud.w.listing(description="")
    bud.fill(BROKER, "broker", 100)
    out = rawdesc.draft_from_source(bud.w.db.get_listing(lid, path=bud.w.path), door="bot", path=bud.w.path)
    assert out.get("ok") is False and out.get("kind") == "cap"
    assert bud.w.ai.calls == []


# --- reply_ai -----------------------------------------------------------------------------------------------
def test_reply_ai_counted_and_blocked(bud):
    reply_ai = need("ai.reply_ai")
    reply(bud.w.ai, '{"intent": "unclear", "fields": {}}')
    with bud.mod.acting_as(BROKER, "broker"):
        assert reply_ai.call_model({}, "ok giá 12tr") == {"intent": "unclear", "fields": {}}
    assert bud.mod.calls_today(BROKER, module="reply_ai") == 1
    bud.fill(BROKER, "broker", 99)
    with bud.mod.acting_as(BROKER, "broker"):
        assert reply_ai.call_model({}, "ok giá 13tr") is None
    assert len(bud.w.ai.calls) == 1


def test_ledger_failure_after_the_call_keeps_the_ai_answer(bud, monkeypatch):
    reply_ai = need("ai.reply_ai")

    def answer(body):
        def broken(*a, **k):
            raise RuntimeError("disk I/O error")
        monkeypatch.setattr(bud.mod, "_db", broken)          # the ledger dies while the request is in flight
        return '{"intent": "unclear", "fields": {}}'
    bud.w.ai.reply = answer
    with bud.mod.acting_as(BROKER, "broker"):
        assert reply_ai.call_model({}, "ok") == {"intent": "unclear", "fields": {}}


# --- demand_ai (renter) -------------------------------------------------------------------------------------
def test_demand_ai_counts_for_the_renter_and_blocked_falls_back(bud):
    demand_ai = need("ai.demand_ai")
    reply(bud.w.ai, '{"max_price_vnd": 12000000, "bedrooms": null, "districts": null, "move_in": null}')
    now = T0
    with bud.mod.acting_as(RENTER, "renter", lang="en"):
        demand_ai.read_demand("Looking for a 1 bedroom under 12 million", now)
    assert bud.mod.calls_today(RENTER, role="renter", module="demand_ai") == 1
    bud.fill(RENTER, "renter", 9, module="demand_ai")
    with bud.mod.acting_as(RENTER, "renter", lang="en"):
        out = demand_ai.read_demand("Looking for a 2 bedroom under 15 million", now)
    assert len(bud.w.ai.calls) == 1
    assert isinstance(out, dict)                             # the rule reader's answer
    assert bud.to(RENTER) == [("renter", RENTER, text("renter_cap", "en"))]


# --- translate ----------------------------------------------------------------------------------------------
def test_translate_counted_and_blocked(bud):
    translate = need("ai.translate")
    reply(bud.w.ai, "Nice apartment near the beach")
    with bud.mod.acting_as(BROKER, "broker"):
        assert translate._anthropic("Căn hộ đẹp gần biển", "en") is not None
    assert bud.mod.calls_today(BROKER, module="translate") == 1
    bud.fill(BROKER, "broker", 99)
    with bud.mod.acting_as(BROKER, "broker"):
        assert translate._anthropic("Căn hộ rộng gần chợ", "en") is None
    assert len(bud.w.ai.calls) == 1


def test_translate_listing_without_a_caller_counts_for_the_owner(bud, monkeypatch):
    translate = need("ai.translate")
    monkeypatch.setenv("TRANSLATION_ENABLED", "1")
    reply(bud.w.ai, "Nice apartment near the beach, quiet street")
    from rawdesc_harness import PARSED_FULL
    lid = bud.w.listing(parsed={**PARSED_FULL, "highlights": ["Gần biển, đường yên tĩnh"]})
    translate.translate_listing(lid, "en", path=bud.w.path, force=True, include_extras=True)
    assert len(bud.w.ai.calls) >= 1
    assert bud.mod.calls_today(BROKER, role="broker", module="translate") == len(bud.w.ai.calls)
    assert bud.mod.calls_today(module="translate") == len(bud.w.ai.calls)


# --- web: POST /api/listings/parse --------------------------------------------------------------------------
def test_web_parse_goes_through_the_broker_cap(app, monkeypatch):
    b = need("ai.ai_budget")
    from sec3_harness import Budget
    bb = Budget(monkeypatch, app)
    monkeypatch.setenv("LISTING_AI", "1")
    reply(app.ai, LISTING_REPLY)
    status, data = app.call("POST", "/api/listings/parse", BROKER, {"text": unique()})
    assert status == 200 and "fields" in data, data
    assert len(app.ai.calls) == 1
    assert b.calls_today(BROKER, role="broker", module="listing_ai") == 1
    bb.fill(BROKER, "broker", 99)
    status, data = app.call("POST", "/api/listings/parse", BROKER, {"text": unique()})
    assert status == 200 and "fields" in data, data           # the parser still answers
    assert len(app.ai.calls) == 1
    assert bb.to(BROKER) == [("broker", BROKER, text("broker_cap", "vi"))]


# --- wiring that a unit test cannot see --------------------------------------------------------------------
def test_bot_and_renter_flow_wiring():
    from sec3_harness import HERE
    root = HERE.parents[2]
    bot_src = (root / "bot.py").read_text(encoding="utf-8")
    assert "ai_budget" in bot_src and "acting_as" in bot_src  # spec 3.6: group -1 handler sets the broker
    renter_src = (root / "renter/feat_renter.py").read_text(encoding="utf-8")
    assert "acting_as" in renter_src and "ai_allowed" not in renter_src
    rules_src = (root / "renter/renter_rules.py").read_text(encoding="utf-8")
    assert "def ai_allowed" not in rules_src
    for name in ("ai/listing_ai.py", "ai/desc_ai.py", "ai/reply_ai.py", "ai/demand_ai.py", "ai/translate.py"):
        src = (root / name).read_text(encoding="utf-8")
        assert "ai_budget" in src, name


def test_public_page_translation_counts_for_the_owner(bud, monkeypatch):
    """Q4: an anonymous /s/ visit that starts a background translation is counted for the listing owner."""
    import time
    translate = need("ai.translate")
    monkeypatch.setenv("TRANSLATION_ENABLED", "1")
    reply(bud.w.ai, "Nice apartment near the beach, quiet street")
    from rawdesc_harness import PARSED_FULL
    lid = bud.w.listing(parsed={**PARSED_FULL, "highlights": ["Gần biển, yên tĩnh, có ban công"]})
    assert bud.mod.current_actor() is None
    translate.listing_for_public_render(bud.w.db.get_listing(lid, path=bud.w.path), "en",
                                        path=bud.w.path, schedule_missing=True)
    deadline = time.time() + 15
    while not bud.w.ai.calls and time.time() < deadline:
        time.sleep(0.05)
    time.sleep(0.3)
    assert len(bud.w.ai.calls) >= 1, "the public page did not start a translation"
    assert bud.mod.calls_today(BROKER, role="broker", module="translate") == len(bud.w.ai.calls)

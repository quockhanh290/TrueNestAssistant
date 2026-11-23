"""OPSACT turn 3, spec 4 + spec-3 sections 6, 7, 8: the day-only overrides (AI lock per person, raised cap, link
translation off), one effective budget everywhere, admin lock/unlock in db.spam; every command checks the admin
inside the function and leaves an audit row.

RED on main (reason): db/ai_budget_overrides.py, ai_budget.daily_budget_usd, ai_calls.share_token,
translate.public_visitor(token=), db.spam.admin_lock/admin_unlock, db.ops_act.audit do not exist.
"""
import json

import pytest

from opsact_r3_harness import (ADMIN, BROKER, BROKER2, BROKER3, HAIKU, IP, MIDNIGHT, STRANGER, TOK_A, TOK_B,  # noqa: F401
                               need3, outbox_rows, r3, vn)


def ov():
    return need3("db.ai_budget_overrides")


def ticket_for(r3, uid, role="broker"):
    return r3.bud.reserve("listing_ai", actor=(uid, role))


def notices_table(r3):
    have = {r["name"] for r in r3.sql("SELECT name FROM sqlite_master WHERE type='table'")}
    return r3.sql("SELECT * FROM ai_budget_notices") if "ai_budget_notices" in have else []


def settings_state(r3):
    have = {r["name"] for r in r3.sql("SELECT name FROM sqlite_master WHERE type='table'")}
    rows = r3.sql("SELECT * FROM settings") if "settings" in have else []
    audit = r3.sql("SELECT * FROM settings_audit") if "settings_audit" in have else []
    return rows, audit


# ---------------------------------------------------------------- AI lock per person

def test_lock_ai_refuses_a_non_admin_and_audits_it(r3):
    for actor in (STRANGER, BROKER, None, str(ADMIN)):
        res = ov().lock_ai(BROKER2, actor, now=r3.t, path=r3.path)
        assert (res["ok"], res["kind"]) == (False, "not_admin")
    assert ov().ai_locked(BROKER2, now=r3.t, path=r3.path) is False
    rows = r3.audit()
    assert len(rows) == 4 and all(r["ok"] == 0 and r["result"] == "not_admin" and r["action"] == "ai_lock" for r in rows)


def test_a_locked_person_is_refused_silently_until_midnight_and_others_are_not(r3):
    r3.established(BROKER2)
    r3.established(BROKER3)
    res = ov().lock_ai(BROKER2, ADMIN, now=r3.t, path=r3.path)
    assert (res["ok"], res["kind"]) == (True, "ok")
    assert res["until"] == pytest.approx(MIDNIGHT)
    assert ticket_for(r3, BROKER2) is None
    assert ticket_for(r3, BROKER3) is not None
    assert r3.bud.blocked_reason(actor=(BROKER2, "broker")) == "locked"
    assert r3.bud.muted_hit() is False
    # silent: no Telegram message, no outbox row, no "AI cap" claim for that person
    assert r3.delivered == []
    assert outbox_rows(r3.path) == []
    assert [n for n in notices_table(r3) if n["target_id"] == BROKER2] == []
    audit = r3.audit()[-1]
    assert (audit["action"], audit["target"], audit["actor_id"], audit["ok"]) == ("ai_lock", str(BROKER2), ADMIN, 1)
    r3.at(MIDNIGHT - 1)
    assert ticket_for(r3, BROKER2) is None
    r3.at(MIDNIGHT)
    assert ov().ai_locked(BROKER2, now=r3.t, path=r3.path) is False
    assert ticket_for(r3, BROKER2) is not None


def test_the_lock_is_by_telegram_id_for_every_role(r3):
    ov().lock_ai(BROKER3, ADMIN, now=r3.t, path=r3.path)
    assert ticket_for(r3, BROKER3, role="renter") is None


def test_unlock_ai_lifts_the_lock_once(r3):
    r3.established(BROKER2)
    ov().lock_ai(BROKER2, ADMIN, now=r3.t, path=r3.path)
    assert ov().unlock_ai(BROKER2, STRANGER, now=r3.t, path=r3.path)["kind"] == "not_admin"
    assert ticket_for(r3, BROKER2) is None
    assert ov().unlock_ai(BROKER2, ADMIN, now=r3.t, path=r3.path)["kind"] == "ok"
    assert ticket_for(r3, BROKER2) is not None
    assert ov().unlock_ai(BROKER2, ADMIN, now=r3.t, path=r3.path)["kind"] == "not_locked"
    assert [(a["action"], a["result"]) for a in r3.audit()] == [
        ("ai_lock", "ok"), ("ai_unlock", "not_admin"), ("ai_unlock", "ok"), ("ai_unlock", "not_locked")]


# ---------------------------------------------------------------- raised cap for today

def test_raise_cap_is_admin_only(r3):
    assert ov().raise_cap(STRANGER, now=r3.t, path=r3.path)["kind"] == "not_admin"
    assert r3.bud.daily_budget_usd() == pytest.approx(5.0)
    assert r3.audit()[-1]["ok"] == 0


def test_raise_cap_adds_half_once_a_day_and_never_writes_the_setting(r3):
    from db import settings
    before = settings_state(r3)
    res = ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    assert (res["ok"], res["kind"]) == (True, "ok") and res["budget"] == pytest.approx(7.5)
    assert r3.bud.daily_budget_usd() == pytest.approx(7.5)
    again = ov().raise_cap(ADMIN, now=r3.t + 60, path=r3.path)
    assert (again["ok"], again["kind"]) == (False, "already")
    assert r3.bud.daily_budget_usd() == pytest.approx(7.5)
    assert settings.get("AI_DAILY_BUDGET_USD", path=r3.path) == pytest.approx(5.0)
    assert settings_state(r3) == before
    assert [(a["action"], a["result"]) for a in r3.audit()] == [("cap_up", "ok"), ("cap_up", "already")]


def test_the_raised_cap_ends_at_midnight_vietnam(r3):
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    r3.at(MIDNIGHT - 1)
    assert r3.bud.daily_budget_usd() == pytest.approx(7.5)
    r3.at(MIDNIGHT)
    assert r3.bud.daily_budget_usd() == pytest.approx(5.0)
    assert ov().cap_raised(now=r3.t, path=r3.path) is False
    assert ov().raise_cap(ADMIN, now=r3.t, path=r3.path)["kind"] == "ok", "a new day may be raised again"


def test_the_raise_follows_the_budget_setting_of_the_moment(r3):
    from db import settings
    settings.set("AI_DAILY_BUDGET_USD", 4.0, ADMIN, path=r3.path)
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    assert r3.bud.daily_budget_usd() == pytest.approx(6.0)


def test_reserve_uses_the_raised_cap(r3):
    r3.spend(5.0)
    assert r3.bud.reserve("translate") is None, "control: the 5.00 budget is used up"
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    t = r3.bud.reserve("translate")
    assert t is not None
    r3.bud.settle(t, HAIKU, int(2.5e7), 0)        # 7.50 now
    assert r3.bud.reserve("translate") is None


def test_the_80_percent_mark_and_the_cap_notice_use_the_raised_cap(r3):
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    r3.spend(5.0)                                  # 100 % of the setting, 67 % of today's cap
    kinds = {n["kind"] for n in notices_table(r3)}
    assert "admin_warn" not in kinds and "admin_cap" not in kinds
    r3.spend(1.1)                                  # 6.10 > 80 % of 7.50
    assert "admin_warn" in {n["kind"] for n in notices_table(r3)}


def test_the_report_shows_the_raised_budget(r3):
    """db/ops_stats.py is outside the turn 3 file list (spec-3 section 9.1): coordinator must allow it."""
    from db import ops_stats
    ov().raise_cap(ADMIN, now=r3.t, path=r3.path)
    assert ops_stats.ai_days(["2026-11-22"], path=r3.path)[0]["budget_usd"] == pytest.approx(7.5)
    assert ops_stats.ai_days(["2026-11-21"], path=r3.path)[0]["budget_usd"] == pytest.approx(5.0)


# ---------------------------------------------------------------- translation off for one /s/ link

def test_disable_share_is_admin_only_and_keeps_the_token_out_of_the_audit(r3):
    assert ov().disable_share(TOK_A, STRANGER, now=r3.t, path=r3.path)["kind"] == "not_admin"
    assert ov().share_disabled(TOK_A, now=r3.t, path=r3.path) is False
    assert ov().disable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)["kind"] == "ok"
    assert ov().share_disabled(TOK_A, now=r3.t, path=r3.path) is True
    assert ov().share_disabled(TOK_B, now=r3.t, path=r3.path) is False
    assert TOK_A not in json.dumps(r3.audit())
    assert [(a["action"], a["ok"]) for a in r3.audit()] == [("share_off", 0), ("share_off", 1)]


def test_a_disabled_link_gets_no_ai_and_another_link_still_does(r3):
    ov().disable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)
    with r3.visitor(TOK_A):
        assert r3.bud.reserve("translate") is None
    with r3.visitor(TOK_B):
        t = r3.bud.reserve("translate")
        assert t is not None
    rows = r3.ai_rows()
    assert [(r["role"], r["share_token"]) for r in rows] == [("share", TOK_B)]
    assert r3.delivered == [] and outbox_rows(r3.path) == []


def test_share_off_ends_at_midnight_and_can_be_turned_back_on(r3):
    ov().disable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)
    assert ov().enable_share(TOK_A, STRANGER, now=r3.t, path=r3.path)["kind"] == "not_admin"
    assert ov().share_disabled(TOK_A, now=r3.t, path=r3.path) is True
    assert ov().enable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)["kind"] == "ok"
    assert ov().share_disabled(TOK_A, now=r3.t, path=r3.path) is False
    ov().disable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)
    assert ov().share_disabled(TOK_A, now=MIDNIGHT, path=r3.path) is False


def test_ai_calls_records_the_token_only_for_share_calls(r3):
    r3.share_spend(TOK_A, 0.01)
    r3.established(BROKER2)
    r3.call(BROKER2, usd=0.01)
    rows = r3.ai_rows()
    assert [(r["role"], r["share_token"]) for r in rows] == [("share", TOK_A), ("broker", None)]


class FakeResp:
    status = 200

    def __init__(self, text):
        self.body = json.dumps({"usage": {"input_tokens": 10, "output_tokens": 5},
                                "content": [{"type": "text", "text": text}]}).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_translate_on_a_disabled_link_never_calls_the_provider(r3, monkeypatch):
    import urllib.request
    from ai import translate
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    translate.clear_cache()
    hits = []

    def fake(req, timeout=None):
        hits.append(1)
        return FakeResp("Apartment near the river")
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    ov().disable_share(TOK_A, ADMIN, now=r3.t, path=r3.path)
    with r3.visitor(TOK_A):
        assert translate.translate("Căn hộ gần sông", "en") is None
    assert hits == []
    with r3.visitor(TOK_B):
        translate.translate("Căn hộ gần chợ", "en")
    assert len(hits) >= 1
    assert {r["share_token"] for r in r3.ai_rows()} == {TOK_B}


def test_the_share_page_passes_its_token_to_the_visitor_context(r3, monkeypatch):
    import contextlib
    from ai import translate
    from db import share
    from webapp import share as page
    seen = []

    @contextlib.contextmanager
    def recorder(client_ip, token=None):
        seen.append((client_ip, token))
        yield
    monkeypatch.setattr(translate, "public_visitor", recorder)
    lid = r3.listing(BROKER)
    token = share.create_share_page(BROKER, [lid], path=r3.path)
    try:
        page.render_share_page(token, requested_lang="en", client_ip=IP)
    except Exception:
        pass                                       # only the call matters here
    assert seen, "render_share_page did not open the visitor context"
    assert seen[0] == (IP, token)


# ---------------------------------------------------------------- account lock / unlock in db.spam

def test_admin_lock_refuses_a_non_admin(r3):
    from db import spam
    lock = need3("db.spam", "admin_lock")
    for actor in (STRANGER, BROKER, None):
        assert lock(BROKER, actor, path=r3.path)["kind"] == "not_admin"
    assert spam.is_muted_or_banned(BROKER, path=r3.path)[0] is False
    rows = r3.audit()
    assert len(rows) == 3 and all(r["action"] == "lock" and r["ok"] == 0 for r in rows)


def test_admin_lock_blocks_with_the_existing_message_and_unlock_lifts_it(r3):
    from db import spam
    lock, unlock = need3("db.spam", "admin_lock"), need3("db.spam", "admin_unlock")
    r3.strikes(BROKER, 2)
    assert lock(BROKER, ADMIN, path=r3.path)["kind"] == "ok"
    blocked, message = spam.is_muted_or_banned(BROKER, path=r3.path)
    assert blocked and message.startswith("🚫 Tài khoản của")
    assert lock(BROKER, ADMIN, path=r3.path)["kind"] == "already"
    assert unlock(BROKER, STRANGER, path=r3.path)["kind"] == "not_admin"
    assert spam.is_muted_or_banned(BROKER, path=r3.path)[0] is True
    assert unlock(BROKER, ADMIN, path=r3.path)["kind"] == "ok"
    assert spam.is_muted_or_banned(BROKER, path=r3.path) == (False, "")
    assert spam.get_spam_status(BROKER, path=r3.path)["strikes"] == 0
    assert unlock(BROKER, ADMIN, path=r3.path)["kind"] == "not_locked"
    events = [r["event_type"] for r in r3.sql("SELECT event_type FROM spam_events WHERE broker_id=? ORDER BY id",
                                              (BROKER,))]
    assert events.count("admin_lock") == 1 and events.count("admin_unlock") == 1
    assert [(a["action"], a["result"]) for a in r3.audit()] == [
        ("lock", "ok"), ("lock", "already"), ("unlock", "not_admin"), ("unlock", "ok"), ("unlock", "not_locked")]


def test_admin_lock_of_a_clean_account_creates_the_block(r3):
    from db import spam
    lock = need3("db.spam", "admin_lock")
    assert lock(BROKER3, ADMIN, path=r3.path)["kind"] == "ok"
    assert spam.is_muted_or_banned(BROKER3, path=r3.path)[0] is True
    st = r3.sql("SELECT banned, last_strike_at FROM spam_strikes WHERE broker_id=?", (BROKER3,))[0]
    assert st["banned"] == 1 and st["last_strike_at"] is None

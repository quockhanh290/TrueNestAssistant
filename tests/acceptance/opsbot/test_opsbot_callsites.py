"""OPSBOT spec 1.3-1.5: every admin push goes through tgkit.admin_notify.

RED on main (reason): the call site still sends with ctx.bot / ai_budget._deliver and tgkit.admin_notify is missing.
GREEN on main (behaviour that must not change): no OPS_BOT_TOKEN -> same bot, same text; bill and Premium stay on
the broker bot even with OPS_BOT_TOKEN set (spec 1.4).
"""
import os
import pathlib
import urllib.request
from types import SimpleNamespace

import pytest

from opsbot_harness import (ADMIN, OPS_TOKEN, REAL_DB, FakeBot, base_env, fake_ctx, need, run, wire)  # noqa: F401

BROKER = 88101


# ------------------------------------------------------------------ fixtures

@pytest.fixture
def health(base_env, monkeypatch):
    from tgkit import bot_health
    monkeypatch.setenv("BOT_HEALTH_DIR", str(base_env / "health"))
    bot_health._runtime.clear()
    import time
    now = time.time()
    # broker healthy, renter silent for 15 minutes
    bot_health.start_tracking("broker", now=now - 60)
    bot_health.record_result("broker", True, now=now - 5)
    bot_health.start_tracking("renter", now=now - 1000)
    bot_health.record_result("renter", True, now=now - 900)
    bot_health.record_result("renter", False, now=now - 890)
    return bot_health


def _monitor_ctx():
    return SimpleNamespace(bot=FakeBot(), job=SimpleNamespace(data={"bot_kind": "broker"}))


@pytest.fixture
def fresh_db(base_env, monkeypatch):
    from core import config
    import db
    path = str(base_env / "opsbot_calls.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
    db.init_db(path)
    db.get_or_create_broker(BROKER, "mg", "Broker A", path=path)
    return path


@pytest.fixture
def no_network(monkeypatch):
    """A product bug that posts to Telegram for real is recorded, not sent."""
    tried = []

    def refuse(*a, **k):
        tried.append(a)
        raise OSError("network disabled in OPSBOT tests")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    return tried


# ------------------------------------------------------------------ bot health monitor (table row 9)

def test_bot_down_alert_goes_through_the_ops_bot(health, wire, monkeypatch):
    from tgkit import bot_health_monitor
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    ctx = _monitor_ctx()
    run(bot_health_monitor.monitor_job(ctx))
    assert ctx.bot.sent == []
    assert [(c[0], c[2]["chat_id"], c[2]["text"]) for c in wire.calls] == \
        [(OPS_TOKEN, ADMIN, health.down_text("renter"))]


def test_bot_down_alert_without_ops_token_is_unchanged(health, no_network):
    from tgkit import bot_health_monitor
    ctx = _monitor_ctx()
    run(bot_health_monitor.monitor_job(ctx))
    assert ctx.bot.sent == [(ADMIN, health.down_text("renter"), {})]
    run(bot_health_monitor.monitor_job(ctx))        # second tick: claimed, not repeated
    assert len(ctx.bot.sent) == 1


# ------------------------------------------------------------------ deals from the bot (rows 3)

def _fixed_deal_message(monkeypatch):
    from broker_clients import feat_deals
    msg = {"text": "💵 <b>Đổi hoa hồng</b>\nBroker: A", "parse_mode": "HTML"}
    monkeypatch.setattr(feat_deals.write_core, "deal_admin_message", lambda row: msg)
    return feat_deals, msg


def test_deal_change_from_the_bot_goes_through_the_ops_bot(wire, monkeypatch):
    feat_deals, msg = _fixed_deal_message(monkeypatch)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    ctx = fake_ctx()
    run(feat_deals._notify_admin_from_audit(ctx, {"id": 1}))
    assert ctx.bot.sent == []
    assert wire.calls == [(OPS_TOKEN, "sendMessage",
                           {"chat_id": ADMIN, "text": msg["text"], "parse_mode": "HTML"})]


def test_deal_change_without_ops_token_is_unchanged(base_env, monkeypatch, no_network):
    feat_deals, msg = _fixed_deal_message(monkeypatch)
    ctx = fake_ctx()
    run(feat_deals._notify_admin_from_audit(ctx, {"id": 1}))
    assert ctx.bot.sent == [(ADMIN, msg["text"], {"parse_mode": "HTML"})]


# ------------------------------------------------------------------ AI budget (rows 6, 7)

def _inline_ai(monkeypatch):
    from ai import ai_budget
    delivered = []
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a: fn(*a))
    monkeypatch.setattr(ai_budget, "_deliver", lambda role, chat_id, text: delivered.append((role, chat_id, text)) or True)
    return ai_budget, delivered


@pytest.mark.parametrize("key,slots", [("admin_warn", {"spent": "4.10", "budget": "5.00"}),
                                       ("admin_cap", {"budget": "5.00"})])
def test_ai_budget_admin_notices_go_through_the_ops_bot(wire, monkeypatch, key, slots):
    ai_budget, delivered = _inline_ai(monkeypatch)
    from ai.ai_budget_text import text
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    ai_budget._notices([("broker", ADMIN, key, "vi", slots)])
    assert delivered == []
    assert [(c[0], c[2]["chat_id"], c[2]["text"]) for c in wire.calls] == [(OPS_TOKEN, ADMIN, text(key, "vi", **slots))]


def test_ai_budget_user_notices_stay_on_their_own_bot(base_env, monkeypatch, no_network):
    ai_budget, delivered = _inline_ai(monkeypatch)
    from ai.ai_budget_text import text
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    ai_budget._notices([("broker", 555, "broker_cap", "vi", {}), ("renter", 556, "renter_cap", "en", {})])
    assert delivered == [("broker", 555, text("broker_cap", "vi")), ("renter", 556, text("renter_cap", "en"))]


# ------------------------------------------------------------------ outbox (rows 2, 4, 5)

def test_outbox_missing_public_address_goes_through_the_ops_bot(fresh_db, wire, monkeypatch):
    import db
    from broker_clients import feat_match
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    db.queue_notification("sendlink_missing_address", payload={"broker_id": BROKER, "day": "2026-11-21"})
    ctx = fake_ctx()
    run(feat_match.process_outbox_notifications(ctx))
    assert [s for s in ctx.bot.sent if s[0] == ADMIN] == []
    assert [(c[0], c[2]["chat_id"], c[2]["text"]) for c in wire.calls] == \
        [(OPS_TOKEN, ADMIN, "Chưa cấu hình địa chỉ công khai cho liên kết chia sẻ.")]


def test_outbox_deal_change_goes_through_the_ops_bot(fresh_db, wire, monkeypatch):
    import db
    from broker_clients import feat_match
    from listings import write_core
    deal = db.create_deal(BROKER, client_name="Khách web", listing_id="tg:web", commission_vnd=1_000_000)
    write_core.save_deal_edit(BROKER, deal, BROKER, "web", "commission_vnd", "2tr")
    row = db.audit_for_admin(0)[0]
    expected = write_core.deal_admin_message(row)
    for n in db.pop_unsent_notifications():          # the web write may already have queued its own row
        db.mark_notification_sent(n["id"])
    db.queue_notification("deal_changed", payload={"audit_id": row["id"]})
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    ctx = fake_ctx()
    run(feat_match.process_outbox_notifications(ctx))
    assert [s for s in ctx.bot.sent if s[0] == ADMIN] == []
    assert wire.calls == [(OPS_TOKEN, "sendMessage",
                           {"chat_id": ADMIN, "text": expected["text"], "parse_mode": expected["parse_mode"]})]


def test_outbox_premium_request_goes_through_the_ops_bot_since_opsbot2b(fresh_db, wire, monkeypatch):
    """OPSBOT2b 15.3 (replaces the opsbot round-1 expectation): /approve now lives in the ops bot too,
    so the request notice is sent by the ops bot and says where to approve."""
    import db
    from broker_clients import feat_match
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    db.queue_notification("premium_request", payload={"broker_id": BROKER, "tier": "premium",
                                                      "request_id": "pr1", "broker_name": "Broker A"})
    ctx = fake_ctx()
    run(feat_match.process_outbox_notifications(ctx))
    assert [s for s in ctx.bot.sent if s[0] == ADMIN] == []
    assert len(wire.calls) == 1 and wire.calls[0][0] == OPS_TOKEN
    assert f"/approve {BROKER} premium" in wire.calls[0][2]["text"]
    assert "Duyệt trong bot điều hành" in wire.calls[0][2]["text"]


# ------------------------------------------------------------------ bill (row 8)

def test_bill_photo_and_its_buttons_stay_on_the_broker_bot(fresh_db, monkeypatch, no_network):
    import db
    from account import feat_payment
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    deal_id = db.create_deal(BROKER, client_name="Khách", listing_id="tg:x", commission_vnd=10_000_000)
    deal = db.get_deal(deal_id)
    ctx = fake_ctx()
    run(feat_payment.forward_receipt_to_admin(ctx, BROKER, deal, "FILE_ID_OF_BROKER_BOT"))
    assert len(ctx.bot.photos) == 1
    chat_id, photo, caption, kw = ctx.bot.photos[0]
    assert chat_id == ADMIN and photo == "FILE_ID_OF_BROKER_BOT"
    data = [b.callback_data for row in kw["reply_markup"].inline_keyboard for b in row]
    # OPSACT 2b: each button ends with the mark of this send
    token = data[0].rpartition(".")[2]
    assert token.isalnum() and data == [f"pay:confirm:{deal_id}.{token}", f"pay:reject:{deal_id}.{token}"]
    assert no_network == []


# ------------------------------------------------------------------ static gate: no other admin push path

ADMIN_PUSH_FILES = ["account/feat_premium.py", "broker_clients/feat_match.py", "broker_clients/feat_deals.py",
                    "ai/ai_budget.py", "tgkit/bot_health_monitor.py"]


@pytest.mark.parametrize("rel", ADMIN_PUSH_FILES)
def test_no_direct_send_to_the_admin_id_left(rel):
    """spec 1.3: every admin push goes through tgkit.admin_notify (bill photo excepted, spec 1.4)."""
    import re
    from opsbot_harness import ROOT
    src = (ROOT / rel).read_text(encoding="utf-8")
    bad = re.findall(r"send_message\(\s*(?:chat_id\s*=\s*)?(?:config\.ADMIN_TELEGRAM_ID|admin_id|admin)\b", src)
    assert bad == [], f"{rel}: còn gửi thẳng tới admin: {bad}"
    if rel == "ai/ai_budget.py":
        assert "admin_notify" in src

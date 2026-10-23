"""PILOTMODE round 4 gate (G5): behaviours left for the cleanup lane PILOTMODE-CLEAN.

Owner decision 21/10: deals recorded during the pilot never owe the platform fee, not
even after the pilot ends; debt ignores waived deals. Voice decision 21/10: the bot
addresses the broker by the pronoun they chose, through one shared function.
Each strict xfail below fails today on an AssertionError (measured by the gate).
"""
import asyncio

import pytest

import config
import db
import db.gate as gate
import feat_deals
import feat_match
from parity_helpers import bot_call, web_call

ADMIN, BROKER = 93001, 93002
CLEAN = "PILOTMODE-CLEAN"


@pytest.fixture(autouse=True)
def clean_db(tmp_path, monkeypatch):
    path = str(tmp_path / "pilot-clean.sqlite3")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    db.init_db(path)
    db.get_or_create_broker(ADMIN, "admin", "Admin")
    db.get_or_create_broker(BROKER, "broker", "Broker")


def _record_pilot_deal_on_bot(name="Khách pilot", amount="15tr"):
    client_id = db.create_client(BROKER, name=name)
    gate.note_bot_use(BROKER)  # bot.py:record_last_seen does this for every private update
    asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_id": client_id, "client_name": name,
                          "listing_id": None}, amount),
        BROKER, text=amount))
    deals = db.deals.list_deals(BROKER, limit=100)
    return next(d for d in deals if d.get("client_name") == name)


def test_bot_recorded_pilot_deal_is_stored_waived_and_never_debt():
    """Gate-added (passes today): the bot write path stores the waiver itself.
    Without it, mutation 'feat_deals._handle_add_deal skips mark_deal_fee_waived'
    survived every PILOTMODE test."""
    gate.set_pilot_mode(ADMIN, True)
    deal = _record_pilot_deal_on_bot()
    gate.set_pilot_mode(ADMIN, False)
    assert gate.deal_fee_waived(deal) is True
    assert db.has_unpaid_debt(BROKER) is False
    assert db.deals.month_summary(BROKER)["fee_owed_vnd"] == 0


@pytest.mark.xfail(strict=True, reason=CLEAN + ": bot /commission marks a waived pilot deal with the red debt marker")
def test_bot_commission_does_not_mark_waived_pilot_deal_as_debt():
    gate.set_pilot_mode(ADMIN, True)
    _record_pilot_deal_on_bot()
    gate.set_pilot_mode(ADMIN, False)
    messages = asyncio.run(bot_call(feat_deals.cmd_commission, BROKER, text="/commission"))
    text = messages[-1]["text"]
    # feat_deals.py:_deal_line: "🔴" = unpaid fee, "⏳" = bill sent, "✅" = paid.
    assert "Khách pilot" in text, text
    line = next(l for l in text.splitlines() if "Khách pilot" in l)
    assert "🔴" not in line, line


@pytest.mark.xfail(strict=True, reason=CLEAN + ": /api/deals puts a waived pilot deal in the bucket the mini app titles 'Còn nợ phí sàn'")
def test_web_deals_does_not_list_waived_pilot_deal_as_owed():
    gate.set_pilot_mode(ADMIN, True)
    deal = _record_pilot_deal_on_bot()
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)
    status, body = web_call("GET", "/api/deals", None, BROKER)
    assert status == 200, body
    # webapp/static/v2/api2.js:155: negotiating = "còn nợ phí sàn";
    # pages-lists.js renders it under the heading "Còn nợ phí sàn" when fees show.
    assert deal["id"] not in [d["id"] for d in body["negotiating"]]


@pytest.mark.xfail(strict=True, reason=CLEAN + ": admin /metrics debt list (db/core.py get_metrics_summary) counts waived pilot deals")
def test_admin_metrics_debt_ignores_waived_pilot_deal():
    gate.set_pilot_mode(ADMIN, True)
    _record_pilot_deal_on_bot()
    gate.set_pilot_mode(ADMIN, False)
    debts = db.get_metrics_summary(0)["debts"]
    assert BROKER not in [d["broker_id"] for d in debts], debts


@pytest.mark.xfail(strict=True, reason=CLEAN + ": pilot_ended text hard-codes 'anh/chị' instead of the broker's chosen pronoun")
def test_pilot_ended_message_uses_the_broker_pronoun():
    db.update_broker(BROKER, pronoun="chị")
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)

    class FakeBot:
        def __init__(self):
            self.sent = []

        async def send_message(self, **kwargs):
            self.sent.append(kwargs)

    fake = FakeBot()
    from types import SimpleNamespace
    asyncio.run(feat_match.process_outbox_notifications(SimpleNamespace(bot=fake),
                                                       _release_expired=False))
    assert [m["chat_id"] for m in fake.sent] == [BROKER]
    text = fake.sent[0]["text"]
    assert "anh/chị" not in text.lower() and "chị" in text.lower(), text


# ---- Gate-added regression tests (pass today); each kills one mutation that
# survived every PILOTMODE test in round 4 (M14, M15, M20, M29).

def _plain_deal(name):
    client_id = db.create_client(BROKER, name=name)
    return db.create_deal(BROKER, client_id=client_id, client_name=name,
                          commission_vnd=10_000_000)


def test_bot_edit_preview_has_no_fee_line_during_pilot():
    deal_id = _plain_deal("Khách sửa giá")
    gate.set_pilot_mode(ADMIN, True)
    state = {"deal_id": deal_id, "field": "commission_vnd"}
    messages = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_edit_deal(update, ctx, state, "12tr"),
        BROKER, text="12tr"))
    # feat_deals.py:_handle_edit_deal: preview "Hoa hồng: old → new".
    assert "Hoa hồng:" in messages[-1]["text"]
    assert "Phí sàn" not in messages[-1]["text"]


def test_bot_delete_question_has_no_fee_line_during_pilot():
    deal_id = _plain_deal("Khách xoá")
    gate.set_pilot_mode(ADMIN, True)
    messages = asyncio.run(bot_call(feat_deals.deal_delete_ask, BROKER,
                                    callback=f"deal:del:{deal_id}"))
    # feat_deals.py:deal_delete_ask: "Xoá deal <client> — <listing>, hoa hồng ...?"
    assert "Xoá deal" in messages[-1]["text"]
    assert "Phí sàn" not in messages[-1]["text"]


def test_bot_month_navigation_reads_old_deals_after_off_for_pilot_user():
    _plain_deal("Khách cũ")
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)
    messages = asyncio.run(bot_call(feat_deals.cms_nav, BROKER, callback="cms:cur"))
    # feat_deals.py:_send_commission header "Tổng hoa hồng"; send_gate would show the Pro lock.
    assert "Tổng hoa hồng" in messages[-1]["text"]
    assert "Khách cũ" in messages[-1]["text"]


def test_premium_plans_mark_pro_as_current_during_pilot():
    import feat_premium
    gate.set_pilot_mode(ADMIN, True)
    text = feat_premium._plans_text(BROKER, "anh")
    # feat_premium.py:_plans_text: "<b>{TIER_LABEL[tier]} — {price}</b>{mark}".
    current = [l for l in text.splitlines() if "đang dùng" in l]
    assert len(current) == 1 and feat_premium.TIER_LABEL["pro"] in current[0], current

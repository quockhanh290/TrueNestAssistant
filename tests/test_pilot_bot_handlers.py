"""Round 3 bot-handler contracts; these become green after manual merge."""
from contextlib import closing
import time
import asyncio
import importlib
import os
import sqlite3
from types import SimpleNamespace

import pytest

from core import config
import db
import db.gate as gate
from broker_clients import feat_deals
from account import feat_premium
from broker_clients import feat_viewings
import bot
from broker_clients import feat_match
from parity_helpers import bot_call, web_call
from core.utils import get_pronoun


ADMIN, BROKER = 91001, 91002


@pytest.fixture(autouse=True)
def bot_db(tmp_path, monkeypatch):
    path = str(tmp_path / "pilot-bot.sqlite3")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    db.init_db(path)
    db.get_or_create_broker(BROKER, "broker", "Broker")
    bot._last_seen_writes.clear()


def _pilot_off():
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)


def test_real_viewings_handler_lists_old_viewings_after_off():
    vid = db.create_viewing(BROKER, client_name="Khách", scheduled_at=int(time.time()) + 86400)
    _pilot_off()
    messages = asyncio.run(bot_call(feat_viewings.cmd_viewings, BROKER, text="/viewings"))
    assert messages and "Khách" in messages[-1]["text"]
    # Mutation proof: restoring the old Pro-only bot gate makes this xfail red.


def test_menu_viewings_callback_lists_old_viewings_after_off():
    db.create_viewing(BROKER, client_name="Khách menu", scheduled_at=int(time.time()) + 86400)
    db.mark_hint_seen(BROKER, "viewings")
    _pilot_off()
    messages = asyncio.run(bot_call(
        bot.on_callback, BROKER, callback="menu:viewings"))
    assert messages and "Khách menu" in messages[-1]["text"]
    # Mutation proof: the locked bot menu branch with the old gate makes red.


def test_real_commission_handler_after_off_separates_waived_and_charged_deals():
    gate.set_pilot_mode(ADMIN, True)
    waived_id = db.create_deal(BROKER, client_name="Khách pilot",
                               commission_vnd=10_000_000)
    gate.mark_deal_fee_waived(waived_id)
    _pilot_off()
    # DEAL30: only a deal whose renter came from TrueNest owes a fee (30%, fee switch on).
    from deal30_old_helpers import truenest_client
    os.environ["TRUENEST_FEE_ENABLED"] = "true"
    try:
        db.create_deal(BROKER, client_id=truenest_client(BROKER, name="Khách sau pilot"),
                       client_name="Khách sau pilot", commission_vnd=20_000_000)
    finally:
        os.environ.pop("TRUENEST_FEE_ENABLED", None)
    messages = asyncio.run(bot_call(feat_deals.cmd_commission, BROKER, text="/commission"))
    assert messages and "Tổng hoa hồng" in messages[-1]["text"]
    # feat_deals.py:_send_commission: the shared debt summary excludes waivers.
    assert "còn nợ: 6.000.000đ" in messages[-1]["text"]
    # Mutation proof: removing readonly=True or the fee condition makes red.


def test_real_commission_handler_hides_fee_line_during_pilot():
    gate.set_pilot_mode(ADMIN, True)
    deal_id = db.create_deal(BROKER, client_name="Khách pilot",
                             commission_vnd=10_000_000)
    gate.mark_deal_fee_waived(deal_id)
    messages = asyncio.run(bot_call(feat_deals.cmd_commission, BROKER,
                                    text="/commission"))
    assert messages and "Tổng hoa hồng" in messages[-1]["text"]
    # _manual_merge_pilot.md:_send_commission: pilot hides this exact label.
    assert "Phí giới thiệu đã trả" not in messages[-1]["text"]


def test_recording_deal_on_bot_sends_no_fee_message_during_pilot():
    gate.set_pilot_mode(ADMIN, True)
    client_id = db.create_client(BROKER, name="Khách")
    messages = asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_id": client_id, "client_name": "Khách",
                          "listing_id": None}, "15tr"),
        BROKER, text="15tr"))
    assert len(messages) == 1 and "Đã lưu giao dịch" in messages[0]["text"]
    # Mutation proof: unconditionally sending payment_instructions_text makes red.


def test_record_last_seen_records_private_user_before_throttle():
    gate.set_pilot_mode(ADMIN, True)
    update = SimpleNamespace(
        effective_user=SimpleNamespace(id=BROKER, is_bot=False),
        effective_chat=SimpleNamespace(type="private"))
    bot._last_seen_writes[BROKER] = 9999999999
    asyncio.run(bot.record_last_seen(update, None))
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_round_usage WHERE broker_id = ?", (BROKER,)).fetchone()[0] == 1
    # Mutation proof: placing note_bot_use after the throttle makes red.


def test_record_last_seen_skips_group_chats_and_bots():
    gate.set_pilot_mode(ADMIN, True)
    for user, chat in ((SimpleNamespace(id=BROKER, is_bot=False), "group"),
                       (SimpleNamespace(id=BROKER + 1, is_bot=True), "private")):
        update = SimpleNamespace(effective_user=user, effective_chat=SimpleNamespace(type=chat))
        asyncio.run(bot.record_last_seen(update, None))
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_round_usage").fetchone()[0] == 0
    # Mutation proof: removing either private-chat or is_bot guard makes red.


def test_pilot_ended_outbox_sends_once_per_broker_round():
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)
    gate.set_pilot_mode(ADMIN, False)

    class FakeBot:
        def __init__(self):
            self.sent = []

        async def send_message(self, **kwargs):
            self.sent.append(kwargs)

    fake = FakeBot()
    asyncio.run(feat_match.process_outbox_notifications(
        SimpleNamespace(bot=fake), _release_expired=False))
    asyncio.run(feat_match.process_outbox_notifications(
        SimpleNamespace(bot=fake), _release_expired=False))
    from account import feat_payment
    assert len(fake.sent) == 1
    # feat_match.py: pilot_ended dispatch recipient and exact shared template.
    assert fake.sent[0]["chat_id"] == BROKER
    assert fake.sent[0]["text"] == feat_payment.pilot_ended_text("Free", get_pronoun(BROKER))
    # Mutation proof: unknown-kind handling, wrong recipient, or old text makes
    # this strict xfail red.


def test_bot_edit_card_matches_web_without_fee_during_pilot():
    client_id = db.create_client(BROKER, name="Khách sửa")
    deal_id = db.create_deal(BROKER, client_id=client_id, client_name="Khách sửa",
                             commission_vnd=10_000_000)
    gate.set_pilot_mode(ADMIN, True)
    messages = asyncio.run(bot_call(feat_deals.deal_edit_card, BROKER,
                                    callback=f"deal:ed:{deal_id}"))
    from webapp.api_clients_deals import _deal_write_item
    web_item = _deal_write_item(db.get_deal(deal_id), True)
    assert "Phí giới thiệu" not in messages[-1]["text"]
    assert web_item["platform_fee_vnd"] is None
    # Mutation proof: the old bot card line fails the real bot-path assertion.


def test_pilot_deal_is_not_debt_or_match_refusal_after_off():
    gate.set_pilot_mode(ADMIN, True)
    client_id = db.create_client(BROKER, name="Khách nợ")
    deal_id = db.create_deal(BROKER, client_id=client_id, client_name="Khách nợ",
                             commission_vnd=10_000_000)
    gate.mark_deal_fee_waived(deal_id)
    _pilot_off()
    assert db.has_unpaid_debt(BROKER) is False
    assert db.unpaid_deals(BROKER) == []
    assert db.deals.month_summary(BROKER)["fee_owed_vnd"] == 0
    from db.match import _broker_refusal
    assert _broker_refusal(BROKER) is None
    # Mutation proof: the existing direct debt query makes this strict xfail red.


def test_bot_and_web_pilot_deals_share_one_waiver_and_read_model():
    """One pilot waiver decision is visible identically through bot and web."""
    gate.set_pilot_mode(ADMIN, True)
    bot_client = db.create_client(BROKER, name="Bot parity")
    asyncio.run(bot_call(
        lambda update, ctx: feat_deals._handle_add_deal(
            update, ctx, {"client_id": bot_client, "client_name": "Bot parity",
                          "listing_id": None}, "10tr"),
        BROKER, text="10tr"))
    from webapp.api_clients_deals import create_deal_api
    web_client = db.create_client(BROKER, name="Web parity")
    web_body, web_status = create_deal_api(
        BROKER, {"client_id": web_client, "client_name": "Web parity",
                 "commission_amount": "12tr"})
    assert web_status == 200, web_body
    bot_deal = next(d for d in db.deals.list_deals(BROKER, limit=100)
                    if d.get("client_name") == "Bot parity")
    web_deal = db.get_deal(web_body["id"])
    assert gate.deal_fee_waived(bot_deal) is True
    assert gate.deal_fee_waived(web_deal) is True
    gate.note_bot_use(BROKER)
    gate.set_pilot_mode(ADMIN, False)
    bot_text = asyncio.run(bot_call(feat_deals.cmd_commission, BROKER,
                                    text="/commission"))[-1]["text"]
    web_status, web_list = web_call("GET", "/api/deals", None, BROKER)
    assert web_status == 200
    bot_lines = {name: next(line for line in bot_text.splitlines() if name in line)
                 for name in ("Bot parity", "Web parity")}
    # feat_deals.py:_deal_line: paid/waived deals use ✅, unpaid deals use 🔴.
    assert all("\U0001f534" not in line and "\u2705" in line
               for line in bot_lines.values())
    closed_ids = {x["id"] for x in web_list["closed"]}
    assert bot_deal["id"] in closed_ids
    assert web_deal["id"] in closed_ids
    assert web_list["fee_owed_vnd"] == 0


def test_pilot_callback_handles_double_old_reload_interleaved_expired_and_other_user(monkeypatch):
    messages = asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                                    callback="pilotmode:on"))
    assert gate.pilot_mode_status()["enabled"] is True
    # feat_premium.py:_pilot_keyboard: a second open message may race the first.
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:off"))
    monkeypatch.setattr(gate, "_now", lambda: 4_000_000_000)
    # Re-tap the older "on" message after an arbitrary expiry horizon.
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:on"))
    assert gate.pilot_mode_status()["enabled"] is True
    # Double tap is idempotent and does not create a new pilot round.
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:on"))
    assert gate.pilot_mode_status()["round_no"] == 1
    importlib.reload(feat_premium)
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:off"))
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:off:confirm"))
    assert gate.pilot_mode_status()["enabled"] is False
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN,
                         callback="pilotmode:on"))
    assert gate.pilot_mode_status()["enabled"] is True
    assert gate.pilot_mode_status()["round_no"] == 2
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, BROKER,
                         callback="pilotmode:off"))
    assert gate.pilot_mode_status()["enabled"] is True
    assert messages and "chế độ dùng thử" in messages[-1]["text"].lower()
    # feat_premium.py: the callback calls the durable shared switch; a stale
    # in-memory or missing admin check makes one of these asserts fail.


def test_pilot_off_confirmation_uses_real_callback_path_and_is_reusable(monkeypatch):
    """Every confirmation transition is durable and rechecked at callback time."""
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:on"))
    asked = asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off"))
    assert gate.pilot_mode_status()["enabled"] is True
    # feat_premium.py:pilot_mode_cb: this is the exact off-question template.
    assert asked[-1]["text"] == "Kết thúc giai đoạn thử nghiệm? Các giao dịch đã ghi vẫn được miễn phí giới thiệu."

    round_before = gate.pilot_mode_status()["round_no"]
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:cancel"))
    assert gate.pilot_mode_status()["enabled"] is True
    stale = asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off:confirm"))
    assert gate.pilot_mode_status()["enabled"] is True
    assert "hết hạn" in stale[-1]["text"]

    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:on"))
    assert gate.pilot_mode_status()["round_no"] == round_before

    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off"))
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off:confirm"))
    assert gate.pilot_mode_status()["enabled"] is False

    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:on"))
    assert gate.pilot_mode_status()["enabled"] is True
    monkeypatch.setattr(gate, "_now", lambda: 5_000_301)
    asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off"))
    monkeypatch.setattr(gate, "_now", lambda: 5_000_602)
    expired = asyncio.run(bot_call(feat_premium.pilot_mode_cb, ADMIN, callback="pilotmode:off:confirm"))
    assert gate.pilot_mode_status()["enabled"] is True
    # feat_premium.py:pilot_mode_cb: expired confirmation has this exact refusal.
    assert expired[-1]["text"] == "Yêu cầu tắt chế độ dùng thử đã hết hạn."


def test_pilot_off_confirmation_rejects_non_admin_without_changing_pilot():
    gate.set_pilot_mode(ADMIN, True)
    out = asyncio.run(bot_call(feat_premium.pilot_mode_cb, BROKER, callback="pilotmode:off"))
    assert out == []
    assert gate.pilot_mode_status()["enabled"] is True


def test_zero_commission_unpaid_deal_is_red_on_bot_and_negotiating_on_web():
    db.update_broker(BROKER, tier="pro")
    deal_id = db.create_deal(BROKER, client_name="Zero fee", commission_vnd=1_000_000)
    with db.connect() as conn:
        conn.execute("UPDATE deals SET commission_vnd = 0, paid = 0 WHERE id = ?", (deal_id,))
        conn.commit()
    messages = asyncio.run(bot_call(feat_deals.cmd_commission, BROKER,
                                    text="/commission"))
    line = next(line for line in messages[-1]["text"].splitlines()
                if "Zero fee" in line)
    # feat_deals.py:_deal_line: unpaid deals use the red-dot marker.
    assert "\U0001f534" in line
    status, body = web_call("GET", "/api/deals", None, BROKER)
    assert status == 200
    # webapp/api_clients_deals.py:list_deals_api: unpaid deals stay negotiating.
    assert deal_id in {d["id"] for d in body["negotiating"]}

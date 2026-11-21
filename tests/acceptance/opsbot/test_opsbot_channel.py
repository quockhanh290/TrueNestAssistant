"""OPSBOT spec 1.1-1.2: the shared admin channel tgkit.admin_notify.

All RED on main: tgkit/admin_notify.py does not exist (need() fails with the module name).
"""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from opsbot_harness import (ADMIN, BROKER_TOKEN, OPS_TOKEN, FakeBot, base_env, need, run, wire)  # noqa: F401


def test_with_ops_token_send_sync_goes_through_the_ops_bot_only(wire, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    assert an.send_sync("xin chào", parse_mode="HTML") is True
    assert wire.calls == [(OPS_TOKEN, "sendMessage", {"chat_id": ADMIN, "text": "xin chào", "parse_mode": "HTML"})]


def test_without_ops_token_send_sync_falls_back_to_the_broker_bot_token(wire):
    an = need("tgkit.admin_notify")
    assert an.send_sync("xin chào") is True
    assert wire.calls == [(BROKER_TOKEN, "sendMessage", {"chat_id": ADMIN, "text": "xin chào"})]


def test_async_send_with_ops_token_does_not_touch_ctx_bot(wire, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    bot = FakeBot()
    assert run(an.send("tin", bot=bot)) is True
    assert bot.sent == []
    assert [c[0] for c in wire.calls] == [OPS_TOKEN]


def test_async_send_without_ops_token_uses_ctx_bot_with_only_non_none_kwargs(wire):
    an = need("tgkit.admin_notify")
    bot = FakeBot()
    assert run(an.send("tin", bot=bot)) is True
    # spec 1.2.3: same call as today, so old two-argument fakes keep working.
    assert bot.sent == [(ADMIN, "tin", {})]
    assert wire.calls == []


def test_ops_refusal_falls_back_once_to_the_broker_bot(wire, monkeypatch):
    """Khanh has not pressed Start in the ops bot yet: Telegram answers 403. The message must not be lost."""
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    wire.fail_tokens[OPS_TOKEN] = {"ok": False, "error_code": 403,
                                   "description": "Forbidden: bot can't initiate conversation with a user"}
    bot = FakeBot()
    assert run(an.send("tin", bot=bot)) is True
    assert len(wire.by(OPS_TOKEN)) == 1
    assert bot.sent == [(ADMIN, "tin", {})]


def test_ops_network_error_falls_back_and_never_logs_a_token(wire, monkeypatch, caplog):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    wire.fail_tokens[OPS_TOKEN] = OSError(f"https://api.telegram.org/bot{OPS_TOKEN}/sendMessage unreachable")
    wire.fail_tokens[BROKER_TOKEN] = OSError(f"https://api.telegram.org/bot{BROKER_TOKEN}/sendMessage unreachable")
    with caplog.at_level(logging.DEBUG):
        assert an.send_sync("tin") is False          # both down: False, never raises
    assert [c[0] for c in wire.calls] == [OPS_TOKEN, BROKER_TOKEN]
    text = caplog.text
    assert OPS_TOKEN not in text and BROKER_TOKEN not in text
    assert "OPSBOT_TEST_TOKEN" not in text


def test_no_admin_configured_sends_nothing(wire, monkeypatch):
    an = need("tgkit.admin_notify")
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    monkeypatch.delenv("ADMIN_TELEGRAM_ID", raising=False)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    bot = FakeBot()
    assert an.send_sync("tin") is False
    assert run(an.send("tin", bot=bot)) is False
    assert wire.calls == [] and bot.sent == []


def test_via_broker_skips_the_ops_bot(wire, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    bot = FakeBot()
    assert run(an.send("Duyệt: /approve 1 premium", bot=bot, via="broker")) is True
    assert wire.calls == []
    assert bot.sent == [(ADMIN, "Duyệt: /approve 1 premium", {})]


def test_callback_buttons_are_forced_through_the_broker_bot(wire, monkeypatch):
    """spec 1.2.5: the ops bot has no handler for broker-bot callbacks; a button sent there would be dead."""
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ Đã nhận tiền", callback_data="pay:confirm:d1")]])
    bot = FakeBot()
    assert run(an.send("bill", bot=bot, reply_markup=kb)) is True
    assert wire.by(OPS_TOKEN) == []
    assert len(bot.sent) == 1 and bot.sent[0][2].get("reply_markup") is kb


def test_staging_messages_carry_the_test_label(wire, monkeypatch):
    an = need("tgkit.admin_notify")
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    an.send_sync("Sao lưu lỗi")
    assert wire.calls[-1][2]["text"] == "[Bản thử] Sao lưu lỗi"
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    an.send_sync("Sao lưu lỗi")
    assert wire.calls[-1][2]["text"] == "Sao lưu lỗi"


def test_admin_id_reads_the_environment_when_config_is_empty(base_env, monkeypatch):
    an = need("tgkit.admin_notify")
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "9119")
    assert an.admin_id() == 9119
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "abc")
    assert an.admin_id() == 0


def test_admin_notify_does_not_import_the_database_layer():
    """spec 1.1: the CLI runs where there is no DB (disk-guard as root)."""
    from opsbot_harness import ROOT
    src = (ROOT / "tgkit" / "admin_notify.py")
    assert src.exists(), "tgkit/admin_notify.py chưa có"
    text = src.read_text(encoding="utf-8")
    assert "import db" not in text and "from db" not in text

"""KHOREVIEW: notify_admin sends through the separate admin bot token only (spec 0 D6, 8.3).
Red on main: tgkit/admin_notify.py does not exist."""
import io
import json
import urllib.request

import pytest

from khoreview_harness import ADMIN, BROKER_TOKEN, BUTTON_TEXT, START_URL, need, world  # noqa: F401

ADMIN_BOT_TOKEN = "222222:ADMIN_WEB_BOT"


class FakeUrlopen:
    """Stands in for the network (transport), not for the function under test (R7)."""

    def __init__(self, ok=True):
        self.ok = ok
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append((request.full_url, json.loads(request.data.decode("utf-8")), timeout))
        return io.BytesIO(json.dumps({"ok": self.ok, "result": {"message_id": 1}}).encode())


@pytest.fixture
def net(monkeypatch, world):
    from core import config
    fake = FakeUrlopen()
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setattr(config, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("OPS_BOT_TOKEN", "333333:OPS")
    return fake


def _notify():
    return need("tgkit.admin_notify", "notify_admin")


def test_sends_one_url_button_to_the_admin_with_the_admin_bot_token(net, monkeypatch):
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    assert _notify()("Kho: 5 nhóm", BUTTON_TEXT, START_URL) is True
    assert len(net.requests) == 1
    url, payload, timeout = net.requests[0]
    assert url == f"https://api.telegram.org/bot{ADMIN_BOT_TOKEN}/sendMessage"        # spec 8.3
    assert payload["chat_id"] == ADMIN
    assert payload["text"] == "Kho: 5 nhóm"
    assert payload["reply_markup"] == {"inline_keyboard": [[{"text": BUTTON_TEXT, "url": START_URL}]]}
    assert "parse_mode" not in payload                                                   # spec 8.2: plain text
    assert timeout == 10


def test_never_uses_the_broker_or_ops_token(net, monkeypatch):
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    _notify()("x", BUTTON_TEXT, START_URL)
    assert all(BROKER_TOKEN not in u and "333333:OPS" not in u for u, _, _ in net.requests)


def test_missing_token_logs_and_returns_false_without_network(net, monkeypatch, caplog):
    monkeypatch.delenv("ADMIN_BOT_TOKEN", raising=False)
    assert _notify()("x", BUTTON_TEXT, START_URL) is False
    assert net.requests == []
    assert any(r.levelname == "WARNING" for r in caplog.records)
    assert all(BROKER_TOKEN not in r.getMessage() for r in caplog.records)


def test_token_is_read_at_call_time(net, monkeypatch):
    notify = _notify()                                # imported while the token is absent
    monkeypatch.delenv("ADMIN_BOT_TOKEN", raising=False)
    assert notify("x", BUTTON_TEXT, START_URL) is False
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    assert notify("x", BUTTON_TEXT, START_URL) is True


def test_no_admin_id_returns_false_without_network(net, monkeypatch):
    from core import config
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    assert _notify()("x", BUTTON_TEXT, START_URL) is False
    assert net.requests == []


def test_telegram_refusal_and_network_error_return_false(net, monkeypatch):
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    net.ok = False
    assert _notify()("x", BUTTON_TEXT, START_URL) is False

    def boom(request, timeout=None):
        raise OSError("down")
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    assert _notify()("x", BUTTON_TEXT, START_URL) is False


def test_tick_runs_scan_and_digest_through_notify_admin(net, monkeypatch, world):
    # spec 2: `python -m db.kho_review tick` = scan() then run_digest(notify_admin); here through main(["tick"]).
    monkeypatch.setenv("ADMIN_BOT_TOKEN", ADMIN_BOT_TOKEN)
    for i in range(5):
        world.maybe_pair(i)
    main = need("db.kho_review", "main")
    assert main(["tick"]) == 0
    assert len(net.requests) == 1
    _, payload, _ = net.requests[0]
    assert payload["chat_id"] == ADMIN
    assert payload["text"].splitlines()[0] == "Kho: 5 nhóm tin cần chấm cùng căn hay khác căn (5 cặp)."
    assert main(["tick"]) == 0
    assert len(net.requests) == 1                     # no resend

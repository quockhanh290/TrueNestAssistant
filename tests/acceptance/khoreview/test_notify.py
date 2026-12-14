"""KHOREVIEW v2: the digest goes to Khanh through the ops bot (spec v2 0.2 D15, 2, 5, 8). Replaces v1 D6
(ADMIN_BOT_TOKEN / notify_admin). Red on main: db/kho_review.py does not exist; send_sync has no reply_markup.

No test talks to Telegram: tgkit.admin_notify._post is the only HTTP point (OPSBOT 1.2) and is replaced here (R7:
the transport, not the function under test)."""
import re

import pytest

from khoreview_harness import (ADMIN, BROKER_TOKEN, BUTTON_TEXT, OPS_TOKEN, START_URL, T0, app, need,  # noqa: F401
                               world)


class Wire:
    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []

    def __call__(self, token, method, payload):
        self.calls.append((token, method, payload))
        if self.ok is True or (callable(self.ok) and self.ok(token)):
            return {"ok": True, "result": {"message_id": len(self.calls)}}
        return {"ok": False, "description": "Forbidden"}


@pytest.fixture
def wire(monkeypatch, world):
    from core import config
    import tgkit.admin_notify as an
    w = Wire()
    monkeypatch.setattr(an, "_post", w)
    monkeypatch.setattr(config, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    monkeypatch.delenv("ADMIN_BOT_TOKEN", raising=False)
    return w


def _rows(payload):
    """OPSLOG 06/12 (Khanh): every ops message starts with exactly one «Xem chi tiết» row -> /v3/admin/ops/<id>.
    Checked here and removed; the rows that remain are the ones the caller asked for."""
    rows = payload["reply_markup"]["inline_keyboard"]
    head = rows[0]
    assert len(head) == 1 and head[0]["text"] == "Xem chi tiết", rows
    assert re.fullmatch(r"https://[^/]+/v3/admin/ops/[^/]+", head[0]["web_app"]["url"]), rows
    return rows[1:]


def _button(payload):
    return _rows(payload)[0][0]


def _sends(wire):
    return [c for c in wire.calls if c[1] == "sendMessage"]


def test_send_via_ops_posts_one_web_app_button_with_the_ops_token(wire):
    send = need("db.kho_review", "send_via_ops")
    assert send("Kho: 5 nhóm", BUTTON_TEXT, START_URL) is True
    assert len(wire.calls) == 1
    token, method, payload = wire.calls[0]
    assert token == OPS_TOKEN and method == "sendMessage"                                    # spec v2 5, D15
    assert payload["chat_id"] == ADMIN and payload["text"] == "Kho: 5 nhóm"
    assert _rows(payload) == [[{"text": BUTTON_TEXT, "web_app": {"url": START_URL}}]]
    assert "parse_mode" not in payload                                                       # v1 8.2: plain text


def test_send_sync_takes_reply_markup_and_keeps_its_old_shape(wire):
    # spec v2 5: L1 adds reply_markup=None to send_sync; R1 = the old call sends exactly the old payload.
    from tgkit import admin_notify
    assert admin_notify.send_sync("x") is True
    assert _rows(wire.calls[0][2]) == []                    # OPSLOG 06/12: the old call now carries only the detail row
    assert {k: v for k, v in wire.calls[0][2].items() if k != "reply_markup"} == {"chat_id": ADMIN, "text": "x"}
    markup = {"inline_keyboard": [[{"text": "a", "url": "https://x.test"}]]}
    assert admin_notify.send_sync("y", reply_markup=markup) is True
    assert _rows(wire.calls[1][2]) == markup["inline_keyboard"]


def test_staging_label_and_broker_fallback_come_from_opsbot(wire, monkeypatch):
    # spec v2 8: "[Bản thử] " and the broker-bot fallback are OPSBOT behaviour, reached through send_via_ops.
    send = need("db.kho_review", "send_via_ops")
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    wire.ok = lambda token: token == BROKER_TOKEN                     # ops bot refuses (Khanh never pressed Start)
    assert send("Kho: 5 nhóm", BUTTON_TEXT, START_URL) is True
    assert [c[0] for c in wire.calls] == [OPS_TOKEN, BROKER_TOKEN]
    assert wire.calls[-1][2]["text"] == "[Bản thử] Kho: 5 nhóm"
    assert _button(wire.calls[-1][2]) == {"text": BUTTON_TEXT, "web_app": {"url": START_URL}}


def test_admin_bot_token_alone_is_never_used(wire, monkeypatch):
    # v1 D6 replaced: ADMIN_BOT_TOKEN is not read; without ops and broker tokens nothing is sent.
    send = need("db.kho_review", "send_via_ops")
    from core import config
    monkeypatch.setenv("ADMIN_BOT_TOKEN", "222222:ADMIN_WEB_BOT")
    for name in ("OPS_BOT_TOKEN", "TELEGRAM_BOT_TOKEN", "BOT_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(config, "BOT_TOKEN", "")
    assert send("x", BUTTON_TEXT, START_URL) is False
    assert all(c[0] != "222222:ADMIN_WEB_BOT" for c in wire.calls)
    import tgkit.admin_notify as an
    assert not hasattr(need("db.kho_review"), "notify_admin") and not hasattr(an, "notify_admin")


def test_tick_sends_one_ops_message_with_a_web_app_button(wire, world):
    # spec v2 2: `python -m db.kho_review tick` = scan() -> (kho_age.tick from L2) -> run_digest(send_via_ops).
    for i in range(5):
        world.maybe_pair(i)
    main = need("db.kho_review", "main")
    assert main(["tick"]) == 0
    sends = _sends(wire)
    assert len(sends) == 1
    token, _, payload = sends[0]
    assert token == OPS_TOKEN and payload["chat_id"] == ADMIN
    assert payload["text"].splitlines()[0] == "Danh mục: 5 nhóm tin cần chấm cùng căn hay khác căn (5 cặp)."
    assert _button(payload) == {"text": BUTTON_TEXT, "web_app": {"url": START_URL}}
    assert main(["tick"]) == 0
    assert len(_sends(wire)) == 1                                                       # no resend (D4)
    meta = world.rows("SELECT value FROM kho_review_meta WHERE key='last_tick_at'")
    assert meta and float(meta[0]["value"]) > 0                                         # spec v2 2


def test_tick_send_failure_keeps_pairs_unreported(wire, world):
    wire.ok = False                                                   # ops AND broker bot refuse
    for i in range(5):
        world.maybe_pair(i)
    main = need("db.kho_review", "main")
    assert main(["tick"]) == 0                                        # exit 0 even when nothing is sent
    assert world.rows("SELECT COUNT(*) AS n FROM kho_review_pairs WHERE notified_at IS NOT NULL") == [{"n": 0}]
    wire.ok = True
    tried = len(_sends(wire))
    assert main(["tick"]) == 0
    assert len(_sends(wire)) == tried + 1                             # sent on the next tick
    assert world.rows("SELECT COUNT(*) AS n FROM kho_review_pairs WHERE notified_at IS NULL") == [{"n": 0}]


def test_ops_signed_admin_opens_the_review_api(app, monkeypatch):
    # D7 + D15: the button lives in the ops bot, so initData is signed with the ops token (OPSBOT 3.2).
    import webapp.server as server
    monkeypatch.setattr(server, "OPS_BOT_TOKEN", OPS_TOKEN)
    app.world.maybe_pair(0)
    need("db.kho_review", "scan")(path=app.world.path, now=T0)
    status, data, _ = app.call("GET", "/api/admin/khoreview", uid=ADMIN, token=OPS_TOKEN)
    assert status == 200, data
    assert len(data["groups"]) == 1
    status, _, _ = app.call("GET", "/api/admin/khoreview", uid=9101, token=OPS_TOKEN)
    assert status in (401, 403)                                       # ops-signed non-admin never gets in

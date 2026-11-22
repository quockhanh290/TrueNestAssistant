"""OPSACT turn 2, spec 2.3: send_ops_sync never falls back to the broker bot; send / send_sync stay as they were.

RED on main (reason): tgkit.admin_notify.send_ops_sync does not exist.
The send / send_sync tests are regression tests: green before and after turn 2.
"""
import pytest

from opsact_r2_harness import ADMIN, BROKER_TOKEN, OPS_TOKEN, FakeBot, need, run

BUTTONS = [[("Đã nhận tiền", "act:staging:7:confirm"), ("Chưa thấy tiền", "act:staging:7:reject")],
           [("Bỏ qua", "act:staging:7:dismiss")]]
MARKUP = {"inline_keyboard": [[{"text": "Đã nhận tiền", "callback_data": "act:staging:7:confirm"},
                               {"text": "Chưa thấy tiền", "callback_data": "act:staging:7:reject"}],
                              [{"text": "Bỏ qua", "callback_data": "act:staging:7:dismiss"}]]}
CALLBACK = {"inline_keyboard": [[{"text": "x", "callback_data": "pay:confirm:deal:x"}]]}
TEXT = "🧾 <b>Lan</b> _A_\n\nNếu bỏ mặc: x"


@pytest.fixture
def net(wire, no_network):
    return wire


def send_ops(text=TEXT, buttons=BUTTONS):
    return need("tgkit.admin_notify", "send_ops_sync")(text, buttons)


def test_goes_to_the_ops_bot_as_plain_text_with_its_buttons(net):
    assert send_ops() is True
    assert len(net.calls) == 1
    token, method, payload = net.calls[0]
    assert (token, method) == (OPS_TOKEN, "sendMessage")
    assert payload == {"chat_id": ADMIN, "text": "[Bản thử] " + TEXT, "reply_markup": MARKUP}


@pytest.mark.parametrize("env,head", [("prod", ""), ("", ""), ("staging", "[Bản thử] "), ("demo", "[demo] ")])
def test_label_follows_the_environment(net, monkeypatch, env, head):
    monkeypatch.setenv("TRUENEST_ENV", env)
    assert send_ops() is True
    assert net.calls[0][2]["text"] == head + TEXT


@pytest.mark.parametrize("token", [None, "", "   "])
def test_without_an_ops_token_it_returns_false_and_sends_nothing(net, monkeypatch, token):
    if token is None:
        monkeypatch.delenv("OPS_BOT_TOKEN")
    else:
        monkeypatch.setenv("OPS_BOT_TOKEN", token)
    assert send_ops() is False
    assert net.calls == []


def test_telegram_refusal_returns_false_and_never_uses_the_broker_bot(net):
    net.fail = True
    assert send_ops() is False
    assert [t for t, _, _ in net.calls] == [OPS_TOKEN]


@pytest.mark.parametrize("exc", [OSError("down"), TimeoutError("slow"), ValueError("bad json")])
def test_an_exception_returns_false_and_never_uses_the_broker_bot(net, monkeypatch, exc):
    from tgkit import admin_notify
    tokens = []

    def post(token, method, payload):
        tokens.append(token)
        raise exc

    monkeypatch.setattr(admin_notify, "_post", post)
    assert send_ops() is False
    assert tokens == [OPS_TOKEN]


def test_without_an_admin_id_it_returns_false(net, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", "0")
    assert send_ops() is False
    assert net.calls == []


def test_the_token_is_not_logged_when_sending_fails(net, monkeypatch, caplog):
    from tgkit import admin_notify

    def post(token, method, payload):
        raise OSError(f"https://api.telegram.org/bot{token}/sendMessage refused")

    monkeypatch.setattr(admin_notify, "_post", post)
    caplog.set_level("DEBUG")
    assert send_ops() is False
    assert OPS_TOKEN not in caplog.text and BROKER_TOKEN not in caplog.text


# ---------------------------------------------------------------- regression: the two old senders

def old_send(kind, *args, **kw):
    from tgkit import admin_notify
    return admin_notify.send_sync(*args, **kw) if kind == "sync" else run(admin_notify.send(*args, **kw))


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_old_sender_plain_text_goes_to_the_ops_bot(net, kind):
    assert old_send(kind, "Tin") is True
    assert net.calls == [(OPS_TOKEN, "sendMessage", {"chat_id": ADMIN, "text": "[Bản thử] Tin"})]


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_old_sender_with_a_callback_goes_to_the_broker_bot(net, kind):
    assert old_send(kind, "Tin", reply_markup=CALLBACK) is True
    assert [t for t, _, _ in net.calls] == [BROKER_TOKEN]
    assert net.calls[0][2]["reply_markup"] == CALLBACK


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_old_sender_still_falls_back_to_the_broker_bot(net, monkeypatch, kind):
    from tgkit import admin_notify
    tokens = []

    def post(token, method, payload):
        tokens.append(token)
        return {"ok": token == BROKER_TOKEN}

    monkeypatch.setattr(admin_notify, "_post", post)
    assert old_send(kind, "Tin") is True
    assert tokens == [OPS_TOKEN, BROKER_TOKEN]


@pytest.mark.parametrize("kind", ["sync", "async"])
def test_old_sender_without_ops_token_uses_the_broker_bot(net, monkeypatch, kind):
    monkeypatch.delenv("OPS_BOT_TOKEN")
    assert old_send(kind, "Tin", parse_mode="HTML") is True
    assert net.calls == [(BROKER_TOKEN, "sendMessage",
                          {"chat_id": ADMIN, "text": "[Bản thử] Tin", "parse_mode": "HTML"})]


def test_old_async_sender_with_a_callback_uses_the_bot_it_was_given(net):
    bot = FakeBot()
    assert old_send("async", "Tin", reply_markup=CALLBACK, bot=bot) is True
    assert [(c, t) for c, t, _ in bot.sent] == [(ADMIN, "[Bản thử] Tin")]
    assert net.calls == []

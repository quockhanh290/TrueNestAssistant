"""SECRETARY2 04/12 acceptance (written before the code): Chat Automation wording (Khanh approved verbatim),
/start bizChat<id> ("Manage Bot"), and the secretary limited to configured test accounts."""
import asyncio
from types import SimpleNamespace

import pytest

from core import config
from test_secretary_29_11 import (  # noqa: F401  (fixtures)
    A, B, CONN, CONN_B, CUST1, CUST2, STRANGER, NEED_NO_BUDGET, FakeBot, bot, buttons, clock, connect_broker,
    customer_says, feat, fresh_db, make_card, sql, sweep, tap)

T1 = "Chưa có yêu cầu thuê nào đang chờ từ khách này. Khi khách nhắn nhu cầu, em sẽ gửi thẻ cho {pn}."
T2 = "Bot chưa được kết nối. {pn} vào Cài đặt > Chat Automation để thêm bot."
T3 = "Chế độ thư ký đang thử nội bộ, em sẽ báo {pn} khi mở rộng."


@pytest.fixture(autouse=True)
def only_a_and_b(monkeypatch, fresh_db):
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({A, B, STRANGER}))


def pn(uid):
    from core.utils import get_pronoun
    return get_pronoun(uid)


def start(bot, arg, user=A):
    """The real /start handler of bot.py with a deep-link argument."""
    import bot as broker_bot
    replies = []

    async def reply_text(text, reply_markup=None, **kw):
        replies.append({"chat_id": user, "text": text, "markup": reply_markup})

    person = SimpleNamespace(id=user, username=str(user), full_name=f"Broker {user}", first_name="K",
                             language_code="vi")
    message = SimpleNamespace(reply_text=reply_text, message_id=1, chat_id=user)
    update = SimpleNamespace(effective_user=person, effective_chat=SimpleNamespace(id=user, type="private"),
                             message=message, effective_message=message)
    before = len(bot.calls)
    asyncio.run(broker_bot.cmd_start(update, SimpleNamespace(args=[arg], bot=bot, user_data={}, chat_data={})))
    return replies + bot.calls[before:]


def test_every_secretary_text_points_to_chat_automation(feat):
    texts = [feat.T_EXPLAIN, feat.T_NOT_BROKER, feat.T_OFF_DONE, feat.T_OFF_MSG, feat.T_ON_NO_CONN, feat.WHY["off"]]
    for text in texts:
        assert "Chat Automation" in text and "Business" not in text and "Chatbots" not in text, text
    assert feat.T_OFF_DONE == ("Em đã tắt chế độ thư ký và xóa dữ liệu kết nối. Bấm Bật chế độ thư ký để dùng lại. "
                               "Muốn gỡ hẳn bot: Cài đặt > Chat Automation.")
    assert len(feat.T_OFF_DONE) <= 200
    assert feat.T_ON_NO_CONN == "Để bật xong chế độ thư ký, {pn} vào Cài đặt > Chat Automation và thêm bot này."
    assert feat.T_NOT_BROKER == ("Chế độ thư ký chỉ dành cho môi giới đã đăng ký TrueNest. Bấm /start để đăng ký, "
                                 "sau đó kết nối lại bot ở Cài đặt > Chat Automation.")
    assert feat.WHY["off"] == "kết nối trong Chat Automation đã bị tắt hoặc gỡ"
    assert "ở mục Chat Automation, soạn sẵn câu hỏi" in feat.T_EXPLAIN
    assert feat.T_EXPLAIN.endswith("Để tắt chế độ thư ký, bấm nút bên dưới hoặc vào Cài đặt > Chat Automation.")
    assert "Việc kết nối lại bot ở Chat Automation sẽ không tự bật chế độ thư ký. " in feat.T_OFF_MSG


def test_card_title_and_help_page(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    assert bot.calls[-1]["text"].splitlines()[0] == "📨 Khách mới hỏi thuê (chế độ thư ký)"
    from account import help_commands
    mode = help_commands.MODES["secretary"]
    assert mode["title"] == "Thư ký trong chat riêng"
    assert mode["steps"][0] == "Cài đặt > Chat Automation, thêm bot, chọn chat"


def test_bizchat_shows_the_pending_card_again_with_its_buttons(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, text=NEED_NO_BUDGET)
    out = start(bot, f"bizChat{CUST1}")
    assert len(out) == 1 and out[0]["chat_id"] == A
    assert out[0]["text"].startswith("📨 Khách mới hỏi thuê (chế độ thư ký)")
    assert "Gửi câu hỏi" in buttons(out[0])
    data = [b.callback_data for row in out[0]["markup"].inline_keyboard for b in row]
    assert f"sec:{card['card_id']}:ask" in data
    assert not bot.business()                                     # nothing reaches the customer


def test_bizchat_keeps_the_one_send_lock(feat, bot, clock):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, text=NEED_NO_BUDGET)
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    out = start(bot, f"bizChat{CUST1}")
    assert any(b.startswith("✓ Đã gửi câu hỏi") for b in buttons(out[0]))
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    assert len(bot.business()) == 1


def test_bizchat_without_a_card_skipped_card_or_other_brokers_customer(feat, bot, clock):
    connect_broker(feat, bot, clock)
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}")] == [T1.format(pn=pn(A))]
    card = make_card(feat, bot, clock)
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}", user=B)] == [T1.format(pn=pn(B))]
    tap(feat, bot, f"sec:{card['card_id']}:skip")
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}")] == [T1.format(pn=pn(A))]


def test_bizchat_expired_card_is_not_shown(feat, bot, clock):
    connect_broker(feat, bot, clock)
    make_card(feat, bot, clock)
    clock.advance(3 * 86400 + 60)
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}")] == [T1.format(pn=pn(A))]


def test_bizchat_not_connected_off_and_unregistered(feat, bot, clock):
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}")] == [T2.format(pn=pn(A))]
    connect_broker(feat, bot, clock)
    tap(feat, bot, "sec:off")
    out = start(bot, f"bizChat{CUST1}")
    assert [c["text"] for c in out] == [feat.T_OFF_MSG.format(pn=pn(A))]
    assert buttons(out[0]) == ["Bật chế độ thư ký"]
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}", user=STRANGER)] == [feat.T_NOT_BROKER]
    import db
    assert db.get_broker(STRANGER) is None                        # the manage tap does not register anyone


@pytest.mark.parametrize("arg", ["bizChat", "bizChatabc", "bizChat-5", "bizChat5;x"])
def test_bad_bizchat_argument_is_an_ordinary_start(feat, bot, clock, arg):
    texts = [c["text"] for c in start(bot, arg)]
    assert T1.format(pn=pn(A)) not in texts and T2.format(pn=pn(A)) not in texts


def test_account_outside_the_test_list_gets_nothing_stored(feat, bot, clock, monkeypatch):
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({B}))
    connect_broker(feat, bot, clock)
    assert [c["text"] for c in bot.to(A)] == [T3.format(pn=pn(A))]
    customer_says(feat, bot, clock, NEED_NO_BUDGET)
    clock.advance(61)
    sweep(feat, bot)
    assert len(bot.calls) == 1
    assert [c["text"] for c in start(bot, f"bizChat{CUST1}")] == [T3.format(pn=pn(A))]
    assert tap(feat, bot, "sec:on").toasts == [(T3.format(pn=pn(A)), True)]


def test_account_removed_from_the_list_is_no_longer_read_or_sent_for(feat, bot, clock, monkeypatch):
    connect_broker(feat, bot, clock)
    card = make_card(feat, bot, clock, text=NEED_NO_BUDGET)
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({B}))
    customer_says(feat, bot, clock, NEED_NO_BUDGET, sender=CUST2, chat=CUST2)
    assert sql("SELECT * FROM business_inbox WHERE chat_id=?", (CUST2,)) == []
    tap(feat, bot, f"sec:{card['card_id']}:ask")
    assert not bot.business()


def test_default_test_list_is_the_owner_test_accounts(monkeypatch):
    monkeypatch.delenv("SECRETARY_TEST_IDS", raising=False)
    assert config._secretary_test_ids() == config.UNLIMITED_TELEGRAM_IDS
    monkeypatch.setenv("SECRETARY_TEST_IDS", " 11, x, 22 ")
    assert config._secretary_test_ids() == frozenset({11, 22})

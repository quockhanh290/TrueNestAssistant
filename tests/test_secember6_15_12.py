"""SECEMBER 15/12 lượt 5-6 (Khanh): the activation messages.  «Đã bật chế độ thư ký ✅» (+ Off button), then SEPARATE
messages, one idea each: scope, catalogue (+ «Mở Quản lý căn»), availability (+ «Xác nhận căn còn trống», only in ask
mode with auto-send on and the fresh UI on).  Once per activation."""
import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, CONN, auto_on, bot, clock, connect_broker, feat, fresh_db, no_ai, no_renter_writes, sql, make_free)
from test_secretary_29_11 import conn_update, dispatch

SCOPE = "Thư ký chỉ trả lời khách hỏi thuê nhà. Tin không liên quan (chuyện riêng, mua bán, dịch vụ khác...) bạn tự trả lời nhé."
CATALOGUE = ("Thư ký dựa vào danh mục cho thuê của Bạn để gửi căn cho khách, nên bạn giữ thông tin các căn chính xác và "
             "đầy đủ giúp em nhé (giá, số phòng, khu vực, ảnh, còn trống hay đã thuê).")
FRESH = ("Thư ký chỉ tự gửi những căn bạn đã xác nhận còn trống trong 7 ngày gần nhất; căn lâu chưa xác nhận sẽ không được "
         "gửi tự động. Bạn xác nhận nhiều căn cùng lúc ở mục «Căn sắp hết ưu tiên» nhé.")


@pytest.fixture(autouse=True)
def vi_broker(monkeypatch):
    from core import broker_lang as bl
    monkeypatch.setattr(bl, "broker_lang", lambda broker_id, path=None: "vi")


@pytest.fixture()
def incomplete(monkeypatch):
    from db import today
    holder = {"n": 3}
    monkeypatch.setattr(today, "incomplete_listings_for", lambda broker_id: list(range(holder["n"])))
    return holder


def ask_mode_with_auto_send(monkeypatch, share="ask", match=True, fresh=True):
    from db import availability, fresh_ui, secretary_auto
    monkeypatch.setattr(availability, "share_mode", lambda broker_id, path=None: share)
    monkeypatch.setattr(fresh_ui, "enabled", lambda path=None: fresh)
    secretary_auto.set_settings(A, {"scope": {"match": match}})


def buttons(call):
    return [b for row in call["markup"].inline_keyboard for b in row] if call["markup"] else []


def test_activation_is_separate_messages_one_idea_each_in_order(feat, bot, clock, incomplete, monkeypatch):
    ask_mode_with_auto_send(monkeypatch)
    connect_broker(feat, bot, clock)
    a, b, c, d = bot.to(A)
    assert a["text"].startswith("Đã bật chế độ thư ký ✅") and [x.callback_data for x in buttons(a)] == ["sec:off"]
    assert b["text"] == SCOPE and b["markup"] is None
    assert c["text"] == CATALOGUE + " Hiện có 3 căn đang thiếu thông tin."
    assert [x.text for x in buttons(c)] == ["Mở Quản lý căn"] and buttons(c)[0].web_app.url.endswith("/listings")
    assert d["text"] == FRESH
    assert [x.text for x in buttons(d)] == ["Xác nhận căn còn trống"] and buttons(d)[0].web_app.url.endswith("/listings/fresh")


def test_no_missing_listings_means_no_missing_line(feat, bot, clock, incomplete):
    incomplete["n"] = 0
    connect_broker(feat, bot, clock)
    assert bot.to(A)[2]["text"] == CATALOGUE


@pytest.mark.parametrize("share,match,fresh", [("auto", True, True), ("ask", False, True), ("ask", True, False)])
def test_availability_message_needs_ask_mode_and_auto_send_and_fresh_ui(feat, bot, clock, incomplete, monkeypatch,
                                                                        share, match, fresh):
    ask_mode_with_auto_send(monkeypatch, share, match, fresh)
    connect_broker(feat, bot, clock)
    assert len(bot.to(A)) == 3 and all("7 ngày gần nhất" not in c["text"] for c in bot.to(A))


def test_mutation_availability_message_sent_whatever_the_conditions(feat, bot, clock, incomplete, monkeypatch):
    from db import secretary_auto
    ask_mode_with_auto_send(monkeypatch, "auto", True, True)          # not ask mode: no availability message...
    monkeypatch.setattr(secretary_auto, "availability_message_wanted", lambda broker_id, path=None: True)   # ...unless mutant
    connect_broker(feat, bot, clock)
    with pytest.raises(AssertionError):
        assert len(bot.to(A)) == 3


def test_mutation_activation_in_one_message(feat, bot, clock, incomplete, monkeypatch):
    from broker_clients import feat_secretary

    async def merged(bot_, broker_id, chat_id):
        from db import secretary_auto
        items = secretary_auto.activation_messages(broker_id)
        await bot_.send_message(chat_id, "\n\n".join(i["text"] for i in items))
    monkeypatch.setattr(feat_secretary, "send_activation_follow_ups", merged)
    connect_broker(feat, bot, clock)
    with pytest.raises(AssertionError):
        assert len(bot.to(A)) == 3


def check_activation_once(feat, bot, clock):
    connect_broker(feat, bot, clock)
    connect_broker(feat, bot, clock)                                     # Telegram sends the same connection again
    assert len(bot.to(A)) == 3


def test_same_connection_sent_again_does_not_repeat_the_activation(feat, bot, clock, incomplete):
    check_activation_once(feat, bot, clock)


def test_mutation_activation_repeats_on_every_connection_update(feat, bot, clock, incomplete, monkeypatch):
    from db import secretary
    original = secretary.register_connection

    def always_enabled(info, path=None):
        res = original(info, path)
        return dict(res, result="enabled") if res["result"] == "updated" else res
    monkeypatch.setattr(secretary, "register_connection", always_enabled)
    with pytest.raises(AssertionError):
        check_activation_once(feat, bot, clock)


def test_switched_off_in_telegram_and_on_again_gives_the_activation_again(feat, bot, clock, incomplete):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, conn_update(CONN, A, False, "9.0", clock.t))
    connect_broker(feat, bot, clock)
    assert len([c for c in bot.to(A) if c["text"] == SCOPE]) == 2


def test_free_broker_hears_premium_instead_of_the_activation(feat, bot, clock, incomplete):
    make_free(A)
    connect_broker(feat, bot, clock)
    assert len(bot.to(A)) == 1 and "Premium" in bot.to(A)[0]["text"]


def test_english_broker_gets_the_english_activation_messages(feat, bot, clock, incomplete, monkeypatch):
    from core import broker_lang as bl
    monkeypatch.setattr(bl, "broker_lang", lambda broker_id, path=None: "en")
    ask_mode_with_auto_send(monkeypatch)
    from db import secretary_auto
    msgs = secretary_auto.activation_messages(A)
    assert [m["path"] for m in msgs] == [None, "/listings", "/listings/fresh"]
    assert msgs[0]["text"].startswith("The secretary only answers customers asking to rent a home.")
    assert msgs[1]["text"].endswith("3 listings are missing information right now.") and msgs[1]["button"] == "Open Listings"
    assert "under «Listings losing priority»" in msgs[2]["text"] and msgs[2]["button"] == "Confirm available listings"
    assert not any("Thư ký" in m["text"] for m in msgs)

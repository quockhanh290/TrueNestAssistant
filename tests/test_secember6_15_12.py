"""SECEMBER 15/12 lượt 5 (Khanh): the activation message (the explanation + the catalogue line + the Listings button).
Split from test_secember5_15_12.py to keep each file < 30 s."""
import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, CONN, auto_on, bot, clock, connect_broker, feat, fresh_db, no_ai, no_renter_writes, sql, make_free)
from test_secretary_29_11 import conn_update, dispatch


# ---------------------------------------------------------------- 3. the activation line
def activation_texts(bot):
    return [c["text"] for c in bot.to(A) if "Thư ký sẽ dựa vào" in c["text"]]


def test_activation_message_names_the_catalogue_and_the_missing_count_with_the_listings_button(feat, bot, clock, monkeypatch):
    from db import today
    from core import broker_lang as bl
    monkeypatch.setattr(bl, "broker_lang", lambda broker_id: "vi")      # another test file may leave a language cached
    monkeypatch.setattr(today, "incomplete_listings_for", lambda broker_id: [1, 2, 3])
    connect_broker(feat, bot, clock)
    (first,) = bot.to(A)
    assert first["text"].startswith("Đã bật chế độ thư ký")               # ONE activation message, not two
    assert "Thư ký sẽ dựa vào danh mục cho thuê của bạn" in first["text"] and "giữ thông tin" in first["text"]
    assert "Thư ký chỉ trả lời khách hỏi thuê nhà; tin không liên quan" in first["text"] and "bạn tự trả lời nhé." in first["text"]
    assert first["text"].endswith("Hiện có 3 căn đang thiếu thông tin.")
    buttons = [b for row in first["markup"].inline_keyboard for b in row]
    assert buttons[0].web_app.url.endswith("/listings") and [b.callback_data for b in buttons][-1] == "sec:off"


def test_no_missing_listings_means_no_missing_line(feat, bot, clock, monkeypatch):
    from db import today
    monkeypatch.setattr(today, "incomplete_listings_for", lambda broker_id: [])
    connect_broker(feat, bot, clock)
    (text,) = activation_texts(bot)
    assert "Hiện có" not in text and "thiếu thông tin" not in text


def check_activation_once(feat, bot, clock):
    connect_broker(feat, bot, clock)
    connect_broker(feat, bot, clock)                                     # Telegram sends the same connection again
    assert len(activation_texts(bot)) == 1


def test_same_connection_sent_again_does_not_repeat_the_activation(feat, bot, clock):
    check_activation_once(feat, bot, clock)


def test_mutation_activation_repeats_on_every_connection_update(feat, bot, clock, monkeypatch):
    from db import secretary
    original = secretary.register_connection

    def always_enabled(info, path=None):
        res = original(info, path)
        return dict(res, result="enabled") if res["result"] == "updated" else res
    monkeypatch.setattr(secretary, "register_connection", always_enabled)
    with pytest.raises(AssertionError):
        check_activation_once(feat, bot, clock)


def test_switched_off_in_telegram_and_on_again_gives_the_activation_again(feat, bot, clock):
    connect_broker(feat, bot, clock)
    dispatch(feat, bot, conn_update(CONN, A, False, "9.0", clock.t))
    connect_broker(feat, bot, clock)
    assert len(activation_texts(bot)) == 2


def test_free_broker_hears_premium_instead_of_the_activation(feat, bot, clock):
    make_free(A)
    connect_broker(feat, bot, clock)
    assert activation_texts(bot) == [] and len(bot.to(A)) == 1
    assert "Premium" in bot.to(A)[0]["text"]

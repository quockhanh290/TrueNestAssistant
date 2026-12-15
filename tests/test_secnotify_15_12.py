"""SECNOTIFY 15/12 (Khanh «Báo ngay từng lần» + «Đưa vào cài đặt cho môi giới tự cài»): every customer the secretary
leaves unanswered gives the broker one silent line (name + reason, never the customer's words), at most one per customer
per 10 minutes; the broker's setting notify_silent = each | digest | errors | off."""
import asyncio
import datetime as dt

import pytest

from db import vntime
from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, B, CONN, CONN_B, CUST1, CUST2, FULL, VAGUE, WAIT, auto_on, bot, clock, connect_broker, data_of, dispatch, fa,
    feat, flow_row, fresh_db, make_free, msg_update, no_ai, no_renter_writes, press, says, sql, sweep, to_customer)

CHAT = "chào anh nhé"          # private talk: never copied into a notice


@pytest.fixture(autouse=True)
def notify_default(fresh_db):
    """The shared fixture switches the lines off for the old tap-only tests; here they run with the default."""
    from db import secretary_auto
    for uid in (A, B):
        secretary_auto.set_settings(uid, {"notify_silent": "each"})


def notices(bot, uid=A):
    return [c for c in bot.to(uid) if c["text"].startswith("🤫")]


def set_mode(mode, uid=A):
    from db import secretary_auto
    secretary_auto.set_settings(uid, {"notify_silent": mode})


# ---------------------------------------------------------------- each branch
def check_not_rental_reported_and_merged(feat, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT)
    lines = notices(bot)
    assert [c["text"] for c in lines] == ["🤫 Thư ký chưa trả lời khách Anna: tin không giống yêu cầu thuê nhà."]
    assert lines[0]["silent"] is True and lines[0]["business_connection_id"] is None
    clock.advance(5 * 60)
    says(feat, bot, clock, "cảm ơn anh")                          # within 10 minutes: merged
    assert len(notices(bot)) == 1
    clock.advance(5 * 60 + 1)
    says(feat, bot, clock, "ok anh")                              # after 10 minutes: reported again
    assert len(notices(bot)) == 2
    assert all(w not in c["text"] for c in notices(bot) for w in ("chào anh nhé", "cảm ơn", "ok anh"))


def test_private_talk_is_reported_without_its_words_once_per_10_minutes(feat, bot, clock):
    check_not_rental_reported_and_merged(feat, bot, clock)


def test_mutation_without_the_notice_the_broker_hears_nothing(feat, bot, clock, monkeypatch):
    from db import secretary_notice
    monkeypatch.setattr(secretary_notice, "note", lambda *a, **k: False)
    with pytest.raises(AssertionError):
        check_not_rental_reported_and_merged(feat, bot, clock)


def test_photo_sticker_voice_and_edits_are_reported(feat, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "")                                     # no text, no caption
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2, name="Binh", edited=True)
    texts = [c["text"] for c in notices(bot)]
    assert texts == ["🤫 Thư ký chưa trả lời khách Anna: khách gửi ảnh, nhãn dán hoặc tin thoại, thư ký chỉ đọc chữ.",
                     "🤫 Thư ký chưa trả lời khách Binh: khách sửa một tin cũ, thư ký không đọc tin đã sửa."]


def test_no_tap_said_no_and_silence_are_reported(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, VAGUE)
    says(feat, bot, clock, VAGUE, sender=CUST2, chat=CUST2, name="Binh")
    assert notices(bot) == []                    # the bot will ask them itself: not a silence
    clock.advance(WAIT)
    sweep(feat, bot)
    press(fa, bot, data_of(to_customer(bot, CUST1)[-1]["markup"], ":n"))
    assert notices(bot)[-1]["text"].endswith("khách Anna: khách bấm Không (không tìm thuê).")
    clock.advance(WAIT)
    sweep(feat, bot)
    assert notices(bot)[-1]["text"].endswith("khách Binh: khách không trả lời câu hỏi có đang tìm thuê không.")
    assert all("chút" not in c["text"] for c in notices(bot))


def test_telegram_refusing_the_question_is_reported_and_the_card_still_comes(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    bot.fail_business = True
    says(feat, bot, clock, FULL)
    clock.advance(WAIT)
    sweep(feat, bot)
    texts = [c["text"] for c in bot.to(A)]
    assert any(t.startswith("🤫") and "Telegram không cho gửi tin" in t for t in texts)
    assert any("Khách chưa xác nhận" in t for t in texts)


def test_unreadable_messages_are_reported_after_the_retries(feat, bot, clock, monkeypatch):
    from db import secretary
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    monkeypatch.setattr(secretary, "read_request", lambda text: (_ for _ in ()).throw(RuntimeError("boom")))
    for _ in range(secretary.READ_TRIES):
        clock.advance(61)
        sweep(feat, bot)
    assert notices(bot)[-1]["text"].endswith("khách Anna: thư ký không đọc được tin của khách.")


def test_ai_ceiling_is_reported_once_a_day(feat, bot, clock):
    from db import secretary_auto
    from unittest import mock
    with mock.patch.object(secretary_auto, "_ai_counts", lambda b: (secretary_auto.AI_PER_BROKER_DAILY, 0.0, 0.0)):
        read = secretary_auto._ai_reader(A, "vi")
        assert read("có ban công") is None and read("có ban công") is None
    connect_broker(feat, bot, clock)
    asyncio.run(feat.flush_notices(bot))
    assert [c["text"] for c in notices(bot)] == [
        "🤫 Hôm nay thư ký đã dùng hết lượt đọc AI, phần «yêu cầu khác» của khách được đọc bằng bộ đọc thường."]


def test_not_reported_broker_own_bot_group_free_and_card_flow(feat, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT, sender=A, chat=CUST1)                                # the broker himself
    says(feat, bot, clock, CHAT, sender=999, chat=CUST1, bot_sender=True)             # another bot
    says(feat, bot, clock, CHAT, chat=-100, chat_type="group")                       # not private
    says(feat, bot, clock, FULL)                                                     # a need -> the usual card
    clock.advance(61)
    sweep(feat, bot)
    assert notices(bot) == []
    make_free(B)
    connect_broker(feat, bot, clock, conn_id=CONN_B, user_id=B)
    says(feat, bot, clock, CHAT, conn_id=CONN_B)
    assert notices(bot, B) == []                                                     # Free: the Premium line only


# ---------------------------------------------------------------- the broker's setting
def test_errors_mode_reports_only_failures(feat, bot, clock, auto_on):
    set_mode("errors")
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT)
    assert notices(bot) == []
    bot.fail_business = True
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2, name="Binh")
    clock.advance(WAIT)
    sweep(feat, bot)
    texts = [c["text"] for c in notices(bot)]       # both questions were refused; no "not a rental" line
    assert texts and all("Telegram không cho gửi tin" in t for t in texts)


def check_off_sends_nothing(feat, bot, clock):
    set_mode("off")
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, CHAT)
    says(feat, bot, clock, "", sender=CUST2, chat=CUST2)
    assert notices(bot) == [] and sql("SELECT * FROM business_notice_queue") == []


def test_off_sends_nothing(feat, bot, clock):
    check_off_sends_nothing(feat, bot, clock)


def test_mutation_setting_ignored_off_still_sends(feat, bot, clock, monkeypatch):
    from db import secretary_notice
    monkeypatch.setattr(secretary_notice, "MODES", ("each", "digest", "errors", "off"))
    original = secretary_notice.note

    def ignoring(broker_id, chat_id, name, reason, now=None, path=None):
        from db import secretary_auto
        with pytest.MonkeyPatch.context() as mp:
            real = secretary_auto.get_settings
            mp.setattr(secretary_auto, "get_settings", lambda *a, **k: dict(real(*a, **k), notify_silent="each"))
            return original(broker_id, chat_id, name, reason, now, path)
    monkeypatch.setattr(secretary_notice, "note", ignoring)
    with pytest.raises(AssertionError):
        check_off_sends_nothing(feat, bot, clock)


def check_digest(feat, bot, clock):
    set_mode("digest")
    connect_broker(feat, bot, clock)                       # 10:00 Vietnam time
    says(feat, bot, clock, CHAT)
    says(feat, bot, clock, "", sender=CUST2, chat=CUST2, name="Binh")
    sweep(feat, bot)
    assert notices(bot) == [] and len(sql("SELECT * FROM business_notice_queue")) == 2
    clock.advance(10 * 3600 + 60)                          # 20:01
    sweep(feat, bot)
    sweep(feat, bot)
    lines = notices(bot)
    assert len(lines) == 1 and lines[0]["silent"] is True
    assert lines[0]["text"] == ("🤫 Hôm nay thư ký chưa trả lời 2 lượt khách:\n"
                                "• 10:00 Anna: tin không giống yêu cầu thuê nhà\n"
                                "• 10:00 Binh: khách gửi ảnh, nhãn dán hoặc tin thoại, thư ký chỉ đọc chữ")
    assert sql("SELECT * FROM business_notice_queue") == []


def test_digest_sends_one_message_at_20h_then_clears_the_list(feat, bot, clock):
    check_digest(feat, bot, clock)


def test_mutation_digest_sent_at_once(feat, bot, clock, monkeypatch):
    from db import secretary_notice
    monkeypatch.setattr(secretary_notice, "DIGEST_HOUR", 0)
    with pytest.raises(AssertionError):
        check_digest(feat, bot, clock)


def test_setting_in_the_api_and_the_command(feat, bot, clock):
    from types import SimpleNamespace
    from webapp import api
    from broker_clients import feat_secretary_auto
    body, _ = api.get_secretary_auto(A)
    assert body["notify_silent"] == "each" and body["notify_modes"] == ["each", "digest", "errors", "off"]
    assert api.put_secretary_auto(A, {"notify_silent": "loud"})[1] == 400
    assert api.put_secretary_auto(A, {"notify_silent": "digest"})[0]["notify_silent"] == "digest"
    replies = []

    async def reply_text(text, **kw):
        replies.append(text)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=A), message=SimpleNamespace(reply_text=reply_text))
    asyncio.run(feat_secretary_auto.cmd_auto(update, SimpleNamespace(bot=bot, args=["bao", "off"])))
    assert api.get_secretary_auto(A)[0]["notify_silent"] == "off"
    assert replies[-1].startswith("Báo khi thư ký chưa trả lời khách: không báo.")

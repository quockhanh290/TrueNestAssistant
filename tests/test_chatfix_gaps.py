"""CHATFIX gaps (coordinator, Opus, 11/11/2026): kill the mutations that survived the acceptance suite.

A1m3 - every "-" counted as a minus: ranges, phones and dashes between words must NOT be negative amounts.
D1m3 - Khanh 11/11 (Q-D1): a job post gets its own refusal and is NOT counted as spam for strikes,
       on the shared refusal path (feat_intake.send_intake_refusal) while other refusals still are.
"""
import asyncio
from types import SimpleNamespace

import pytest

from intake import parser as listing_parser
from db import money


@pytest.mark.parametrize("text", ["-5 triệu", "giá -5tr", "-5000000", "giá: -12tr/tháng"])
def test_negative_amount_is_caught(text):
    assert money.has_negative_amount(text)


@pytest.mark.parametrize("text", ["10-12tr", "0901-234-567", "12tr - full nội thất", "10 - 12tr",
                                  "2PN-5tr", "5 triệu", "giá 13tr", "căn 2-3 phòng ngủ"])
def test_dash_that_is_not_a_minus_is_not_negative(text):
    assert not money.has_negative_amount(text)


def _run_refusal(monkeypatch, reason):
    from intake import feat_intake
    calls, sent = [], []

    def strike(uid, event):
        calls.append((uid, event))
        return None

    async def no_delay(update):
        return None

    async def send_message(chat_id, text, **kw):
        sent.append(text)

    monkeypatch.setattr(feat_intake.db, "maybe_strike_for_repeated_event", strike)
    monkeypatch.setattr(feat_intake.db, "refusal_opens_photo_window", lambda text, reason: False)
    monkeypatch.setattr(feat_intake, "natural_delay", no_delay)
    monkeypatch.setattr(feat_intake, "refusal_text", lambda uid, reason: "R:" + str(reason))
    update = SimpleNamespace(message=SimpleNamespace(chat=SimpleNamespace(id=1), message_id=5))
    ctx = SimpleNamespace(bot=SimpleNamespace(send_message=send_message))
    asyncio.run(feat_intake.send_intake_refusal(update, ctx, 77, "cần tuyển nhân viên", reason, strike=True))
    return calls, sent


def test_job_post_refusal_is_not_counted_as_spam(monkeypatch):
    calls, sent = _run_refusal(monkeypatch, listing_parser.JOB_REASON)
    assert calls == []
    assert sent == ["R:" + listing_parser.JOB_REASON]


def test_other_refusal_is_still_counted_as_spam(monkeypatch):
    calls, sent = _run_refusal(monkeypatch, "chưa đủ dấu hiệu bất động sản")
    assert calls == [(77, "spam_content")]
    assert len(sent) == 1

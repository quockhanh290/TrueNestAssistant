"""PRIVACYBILL 04/12: a transfer receipt must never be pushed down the listing-photo path.

Measured cause chain (code read 04/12 on b2e40765):
- account/feat_payment.py payment_instructions_text (sent after every deal with a fee) ended with
  "Chuyển xong {pn} up ảnh bill lên đây giúp em" = send the bill INTO THE CHAT;
- since DEBTGATE 52effc52 (01/12) a photo sent to the bot is never a bill: it is always a listing photo;
- since PHOTOLATEST 2505661b (01/12) a captionless photo within 10 minutes of the latest post joins that post at once;
- /v3/pay (GET /api/pay, POST /api/pay/bill) only took fees MORE than 7 days old, so a fresh fee had no bill door.

Khanh chose A (04/12, via coordinator), wording verbatim:
1. /v3/pay takes every unpaid fee, overdue or not; the publish block stays "overdue > 7 days" (db.overdue_fees).
2. last sentence of the fee message: «Chuyển xong {anh} bấm «Gửi bill» bên dưới để gửi ảnh bill cho admin. Ảnh gửi
   vào khung chat này em sẽ hiểu là ảnh căn ạ.» + a button «Gửi bill» opening /v3/pay.
3. C16: «gửi lại ảnh bill khác» -> «bấm «Đã thanh toán» gửi lại ảnh bill khác».

Run: python -m pytest tests/test_privacy_bill_04_12.py -q --timeout=120
"""
import inspect
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from account import feat_payment  # noqa: E402
import db  # noqa: E402
import test_debtgate_01_12 as dg  # noqa: E402
from test_debtgate_01_12 import core_db, w  # noqa: E402,F401  (pytest fixtures)

SENTENCE = ("Chuyển xong anh bấm «Gửi bill» bên dưới để gửi ảnh bill cho admin. "
            "Ảnh gửi vào khung chat này em sẽ hiểu là ảnh căn ạ.")


@pytest.fixture
def fee_deal(monkeypatch):
    monkeypatch.setattr(feat_payment.db.gate, "deal_fee_waived", lambda deal: False)
    monkeypatch.setattr(feat_payment, "fee_is_shown_for_deal", lambda deal: True)
    monkeypatch.setattr(feat_payment, "deal_fee_vnd", lambda deal: 3_000_000)
    monkeypatch.setattr(feat_payment, "fee_rate_of", lambda deal: 0.30)
    monkeypatch.setattr(feat_payment, "get_pronoun", lambda broker_id: "anh")
    monkeypatch.setattr(feat_payment.db.settings, "get", lambda key, *a, **k: "X")
    monkeypatch.setattr(feat_payment.config, "WEBAPP_URL", "https://app.test", raising=False)
    return {"id": "deal-privacy-000001", "broker_id": 1, "commission_vnd": 10_000_000}


# ---------------------------------------------------------------- 2. the fee message
def test_fee_instructions_never_ask_for_the_bill_in_the_chat(fee_deal):
    text = feat_payment.payment_instructions_text(fee_deal)
    assert "3tr" in text, text                                    # the fee variant of the message
    lowered = text.lower()
    assert "lên đây" not in lowered and "up ảnh bill" not in lowered, text
    assert text.rstrip().endswith(SENTENCE), text


def test_fee_instructions_carry_a_send_bill_button_to_the_pay_screen(fee_deal):
    buttons = dg.markup_buttons(feat_payment.payment_instructions_markup(fee_deal))
    assert [(t, u) for t, _c, u in buttons] == [("Gửi bill", "https://app.test/v3/pay")], buttons


def test_no_send_bill_button_when_nothing_is_owed(fee_deal, monkeypatch):
    monkeypatch.setattr(feat_payment.db.gate, "deal_fee_waived", lambda deal: True)
    assert feat_payment.payment_instructions_markup(fee_deal) is None
    monkeypatch.setattr(feat_payment.db.gate, "deal_fee_waived", lambda deal: False)
    monkeypatch.setattr(feat_payment, "deal_fee_vnd", lambda deal: 0)
    assert feat_payment.payment_instructions_markup(fee_deal) is None


def test_both_senders_of_the_fee_message_attach_the_button():
    """The two places that send the fee message (deal saved in the bot; deal saved on the web, via the outbox)."""
    from broker_clients import feat_deals, feat_match
    for module in (feat_deals, feat_match):
        src = inspect.getsource(module)
        assert src.count("payment_instructions_text(") == src.count("payment_instructions_markup("), module.__name__


# ---------------------------------------------------------------- 3. C16
def test_rejected_bill_text_points_to_the_pay_button():
    from account import debt_text
    text = debt_text.rejected_text(1)
    assert "bấm «Đã thanh toán» gửi lại ảnh bill khác" in text, text


# ---------------------------------------------------------------- 1. /v3/pay takes fees that are not overdue yet
def test_pay_screen_lists_a_fee_before_day_seven_without_blocking(core_db):
    from webapp import api
    fresh = dg.fee_deal(core_db, age_days=2, fee=900_000)
    assert db.overdue_fees(core_db)["count"] == 0, "the publish block is unchanged: 2 days is not overdue"
    body, status = api.get_pay(core_db)
    assert status == 200 and body["state"] == "due", body
    assert [d["id"] for d in body["deals"]] == [fresh] and body["total_vnd"] == 900_000, body
    assert body["deals"][0]["overdue_days"] == 0
    assert body.get("blocking") is False, body


def test_pay_screen_marks_blocking_when_a_fee_is_overdue(core_db):
    from webapp import api
    dg.two_overdue(core_db)
    dg.fee_deal(core_db, age_days=2, fee=900_000)
    body, _status = api.get_pay(core_db)
    assert body["count"] == 3 and body["total_vnd"] == 5_400_000, body
    assert body.get("blocking") is True, body


def test_bill_for_a_fresh_fee_goes_to_ops(w):
    w.set_ai("bill")
    fresh = dg.fee_deal(dg.A, age_days=2, fee=900_000)
    status, body = dg.post_pay_bill(w, dg._jpeg())
    assert status == 200, (status, body)
    assert len(dg.ops_sends(w)) == 1
    assert db.get_deal(fresh).get("bill_sent_at") is not None


# ---------------------------------------------------------------- (a) the bill doors never touch the photo folder
def test_mini_app_bill_never_lands_in_the_photo_folder():
    from account import fee_bill
    from webapp import server
    for fn in (server.Handler._pay_bill, server.Handler._upload_fee_bill,
               fee_bill.send_bill_bytes, fee_bill.send_overdue_bill):
        src = inspect.getsource(fn)
        for forbidden in ("photo_store", "_store_local_photo", "store_photo", "add_photo_url", "get_photo_dir"):
            assert forbidden not in src, (fn.__qualname__, forbidden)

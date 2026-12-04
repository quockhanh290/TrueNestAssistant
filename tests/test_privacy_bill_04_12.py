"""PRIVACYBILL 04/12: a transfer receipt must never become a listing photo.

Incident (staging 04/12): listing tg:bb03b3657d83 went public on /m/ with 4 photos that were all papers (a bank
transfer receipt with name + account number, a signed form, two statements).
Measured cause chain (code read 04/12 on b2e40765):
- account/feat_payment.py payment_instructions_text (sent after every deal with a fee) still ends with
  "Chuyển xong {pn} up ảnh bill lên đây giúp em" = send the bill INTO THE CHAT;
- since DEBTGATE 52effc52 (01/12) a photo sent to the bot is never a bill: it is always a listing photo;
- since PHOTOLATEST 2505661b (01/12) a captionless photo within 10 minutes of the latest post joins that post at once.
So the bot's own sentence sends a receipt down the listing-photo path. The bill door that exists (/v3/pay,
POST /api/pay/bill) sends the bytes to the ops bot and never writes them to the photo folder.

Run: python -m pytest tests/test_privacy_bill_04_12.py -q --timeout=120
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from account import feat_payment  # noqa: E402


@pytest.fixture
def fee_deal(monkeypatch):
    monkeypatch.setattr(feat_payment.db.gate, "deal_fee_waived", lambda deal: False)
    monkeypatch.setattr(feat_payment, "fee_is_shown_for_deal", lambda deal: True)
    monkeypatch.setattr(feat_payment, "deal_fee_vnd", lambda deal: 3_000_000)
    monkeypatch.setattr(feat_payment, "fee_rate_of", lambda deal: 0.30)
    monkeypatch.setattr(feat_payment, "get_pronoun", lambda broker_id: "anh")
    monkeypatch.setattr(feat_payment.db.settings, "get", lambda key, *a, **k: "X")
    return {"id": "deal-privacy-000001", "broker_id": 1, "commission_vnd": 10_000_000}


def test_fee_instructions_never_ask_for_the_bill_in_the_chat(fee_deal):
    """A photo sent to the chat is a listing photo (DEBTGATE). The fee message must not send the bill there."""
    text = feat_payment.payment_instructions_text(fee_deal)
    assert "3.000.000" in text or "3tr" in text.lower() or "3 triệu" in text, text   # the message is the fee one
    lowered = text.lower()
    assert "lên đây" not in lowered and "up ảnh bill" not in lowered, text


def test_mini_app_bill_never_lands_in_the_photo_folder():
    """(a) The payment-flow bill doors pass the bytes to the ops bot only: no photo-store call on their path."""
    import inspect
    from account import fee_bill
    from webapp import server
    for fn in (server.Handler._pay_bill, server.Handler._upload_fee_bill,
               fee_bill.send_bill_bytes, fee_bill.send_overdue_bill):
        src = inspect.getsource(fn)
        for forbidden in ("photo_store", "_store_local_photo", "store_photo", "add_photo_url", "get_photo_dir"):
            assert forbidden not in src, (fn.__qualname__, forbidden)

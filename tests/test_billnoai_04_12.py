"""BILLNOAI 04/12: a fee bill photo never goes to an AI (Khanh 04/12, legal Q1 "bill không qua AI").

Measured on claude/privacy-bill-04-12 @ ee253c3e: the only AI call on the bill path was
webapp/server.py:1250 `bill_vision.classify_bill(raw)` inside Handler._pay_bill (POST /api/pay/bill).
/api/deal/<id>/fee-bill (_upload_fee_bill) and the bot never called an AI on a bill.

Now: the photo goes straight to the manual review in the ops bot. The admin still gets the photo, the amount and the
confirm/reject buttons; the caption carries no AI line. The broker-facing replies are unchanged.

Run: python -m pytest tests/test_billnoai_04_12.py -q --timeout=120
"""
import glob
import inspect
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
import test_debtgate_01_12 as dg  # noqa: E402
from test_debtgate_01_12 import core_db, w  # noqa: E402,F401  (pytest fixtures)


@pytest.fixture
def no_ai(w):
    """Every way the bill could reach an AI raises: the bill classifier and the AI budget ticket."""
    from account import bill_vision
    from ai import ai_budget
    calls = []

    def forbidden(*a, **k):
        calls.append(a[:1])
        raise AssertionError("a fee bill must never reach an AI")
    w.monkeypatch.setattr(bill_vision, "classify_bill", forbidden)
    w.monkeypatch.setattr(ai_budget, "reserve", forbidden)
    w.ai_forbidden_calls = calls
    return w


@pytest.mark.parametrize("manual", [False, True])
def test_bill_goes_to_ops_review_without_any_ai_call(no_ai, manual):
    deals = dg.two_overdue(dg.A)
    status, body = dg.post_pay_bill(no_ai, dg._jpeg(), manual=manual)
    assert status == 200, (status, body)
    assert no_ai.ai_forbidden_calls == []
    sends = dg.ops_sends(no_ai)
    assert len(sends) == 1
    send = sends[0]
    assert send["photo"] == dg._jpeg(), "the admin sees the bill photo"
    caption = send["payload"].get("caption") or ""
    assert "2 khoản" in caption and "4.500.000" in caption, caption
    assert "AI" not in caption, caption
    assert "\n.\n" not in caption, "no empty note line left behind: %r" % caption
    bill_id, _token = dg.ops_decision(send, "confirm")          # confirm/reject buttons still there
    assert bill_id.startswith("many:")
    assert all(db.get_deal(d).get("bill_sent_at") for d in deals)


def test_a_photo_that_is_not_a_bill_still_goes_to_the_admin(no_ai):
    """No AI means no "not a bill" refusal: the admin decides."""
    dg.two_overdue(dg.A)
    status, body = dg.post_pay_bill(no_ai, dg._jpeg("blue"))
    assert status == 200 and body.get("error") is None, (status, body)
    assert len(dg.ops_sends(no_ai)) == 1


def test_no_app_code_calls_the_bill_classifier():
    from webapp import server
    src = inspect.getsource(server.Handler._pay_bill)
    assert "bill_vision" not in src and "classify_bill" not in src and "ai_budget" not in src
    hits = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if rel.startswith(("tests/", ".claude/", "ui/", ".coord/")) or rel == "account/bill_vision.py":
            continue
        with open(path, encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
        if "classify_bill" in text or "bill_vision" in text:
            hits.append(rel)
    assert hits == [], hits


# ---------------------------------------------------------------- /v3/pay page (KIỂM NGUỒN, not a browser run)
SENDING = "Đang gửi ảnh…"
SENT = "Đã gửi bill cho admin. TrueNest đối chiếu chuyển khoản rồi báo anh/chị qua bot."


def _pay_js():
    with open(os.path.join(ROOT, "webapp", "static", "v3", "pages-pay.js"), encoding="utf-8") as fh:
        return fh.read()


def test_step_three_shows_only_when_fees_are_enforced():
    """Fee switch off (FEETOGGLE): the publish gate (listings/write_core.py) holds nothing, so step 3 "Bấm Lưu để đăng
    tin" must read data.enforced as well as data.blocking on the line that draws it."""
    lines = [ln for ln in _pay_js().splitlines() if "Bấm Lưu để đăng tin" in ln]
    assert len(lines) == 1, lines
    assert "data.blocking && data.enforced" in lines[0], lines[0].strip()[:160]


def test_pay_page_wording_has_no_ai_step_and_no_force_button():
    js = _pay_js()
    for gone in ("Đây đúng là bill", "Đang kiểm tra", "có phải bill chuyển khoản", "data-force", "can_send_anyway"):
        assert gone not in js, gone
    assert js.count("'" + SENDING + "'") >= 3, "uploading: pill, status line and bottom button"
    assert "'" + SENT.replace("anh/chị", "__ADDRESS__") + "'" in js   # BROKER-EN 09/12: đại từ theo xưng hô đã chọn, AT('…__ADDRESS__…')


def test_new_pay_wording_has_the_approved_english():
    from webapp import broker_text
    assert broker_text.EN[SENDING] == "Sending photo…"
    assert broker_text.EN[SENT] == ("Bill sent to the admin. TrueNest will check the transfer and let you know "
                                    "in the bot.")
    with open(os.path.join(ROOT, "webapp", "static", "v3", "i18n-en.js"), encoding="utf-8") as fh:
        assert fh.read() == broker_text.js_source(), "i18n-en.js not regenerated (python tools/gen_broker_i18n.py)"

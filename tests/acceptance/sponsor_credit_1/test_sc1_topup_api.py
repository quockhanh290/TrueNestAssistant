"""SPONSOR1 (07/12/2026) — nạp credit qua mini app → bot ops duyệt (mục 5, 6 của docs/research/sponsor-credit-1-spec-07-12.md).

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
Dùng lại fixture `w` (máy chủ thật + Telegram giả) của tests/test_debtgate_01_12.py.
"""
import http.client
import json
import os
import re
import sqlite3
import sys
from unittest.mock import patch

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from core import config  # noqa: E402
import db  # noqa: E402
import test_debtgate_01_12 as dg  # noqa: E402
from test_debtgate_01_12 import w  # noqa: E402,F401  (pytest fixture)

A = dg.A
ADMIN = 99011
SC10 = "💳 Yêu cầu nạp credit: "
SC11 = "Đã cộng {n} credit quảng cáo. Số dư: {tong}."


def _set(key, value):
    from db import settings
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


def call(w, method, path, data=None, ctype="application/json", auth="tok-a"):
    c = http.client.HTTPConnection("127.0.0.1", w.port, timeout=15)
    h = {"Content-Type": ctype}
    if auth:
        h["X-Telegram-Init-Data"] = auth
    if method == "POST":
        h["Idempotency-Key"] = os.urandom(8).hex()
    try:
        c.request(method, path, data, h)
        r = c.getresponse()
        raw = r.read()
    finally:
        c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, raw.decode("utf-8", "replace")


def topup(w, amount=50000, photo=None, auth="tok-a"):
    return call(w, "POST", "/api/credit/topup?amount=%d" % amount, photo or dg._jpeg(), "image/jpeg", auth)


@pytest.fixture
def ww(w):
    """No AI may ever see a top-up bill (legal Q1 04/12)."""
    from account import bill_vision
    from ai import ai_budget

    def forbidden(*a, **k):
        raise AssertionError("a credit bill must never reach an AI")
    w.monkeypatch.setattr(bill_vision, "classify_bill", forbidden)
    w.monkeypatch.setattr(ai_budget, "reserve", forbidden)
    return w


def ledger_rows():
    con = sqlite3.connect(config.DB_PATH)
    try:
        return con.execute("SELECT kind, delta, ref FROM sponsor_credit_ledger ORDER BY id").fetchall()
    finally:
        con.close()


def credit_buttons(send):
    return [(t, d) for t, d, _u in dg.markup_buttons(send["payload"].get("reply_markup"))]


def decision_target(send, action):
    datas = [d for _t, d in credit_buttons(send) if d.startswith("bill:staging:%s:credit:" % action)]
    assert datas, credit_buttons(send)
    target = datas[0].split(":", 3)[3]
    bill_id, _dot, token = target.rpartition(".")
    return bill_id, token


# ------------------------------------------------------------------ GET /api/credit
def test_get_needs_auth(ww):
    status, _ = call(ww, "GET", "/api/credit", auth=None)
    assert status == 401


def test_switch_off_hides_price_and_refuses_topup(ww):
    status, body = call(ww, "GET", "/api/credit")
    assert status == 200, body
    assert body["enabled"] is False and body["topup_open"] is False and body["closed_reason"] == "off"
    assert body["available"] == 0 and body["pending"] is None
    for k in ("price_vnd", "options", "transfer"):
        assert k not in body, k
    status, body = topup(ww)
    assert status == 403 and body.get("error") == "sponsor_closed", (status, body)
    assert dg.ops_sends(ww) == []


def test_switch_on_shows_options_and_transfer(ww):
    _set("SPONSOR_ENABLED", True)
    status, body = call(ww, "GET", "/api/credit")
    assert status == 200 and body["topup_open"] is True and body["closed_reason"] is None
    assert body["price_vnd"] == 5000
    assert body["options"] == [{"amount_vnd": 50000, "credits": 10}, {"amount_vnd": 100000, "credits": 20},
                               {"amount_vnd": 200000, "credits": 40}]
    assert "transfer" in body


def test_paysafe_hides_topup_even_when_switch_on(ww):
    _set("SPONSOR_ENABLED", True)
    _set("PAYMENT_SAFE_MODE", True)
    status, body = call(ww, "GET", "/api/credit")
    assert body["enabled"] is True and body["topup_open"] is False and body["closed_reason"] == "paysafe"
    for k in ("price_vnd", "options", "transfer"):
        assert k not in body, k
    assert "5.000" not in json.dumps(body, ensure_ascii=False)
    status, body = topup(ww)
    assert status == 403 and body.get("error") == "sponsor_closed"


def test_amount_must_be_one_of_the_options(ww):
    _set("SPONSOR_ENABLED", True)
    for bad in (60000, 49999, 0):
        status, body = topup(ww, bad)
        assert status == 400 and body.get("error") == "bad_amount", (bad, status, body)
    assert dg.ops_sends(ww) == []


def test_topup_needs_auth_and_an_image(ww):
    _set("SPONSOR_ENABLED", True)
    status, _ = topup(ww, auth=None)
    assert status == 401
    status, _ = call(ww, "POST", "/api/credit/topup?amount=50000", b"hello", "text/plain")
    assert status == 415
    status, _ = call(ww, "POST", "/api/credit/topup?amount=50000", b"not-an-image", "image/jpeg")
    assert status == 400


# ------------------------------------------------------------------ the whole round
def test_topup_goes_to_ops_then_confirm_adds_credit_once(ww):
    from account import admin_billing
    _set("SPONSOR_ENABLED", True)
    photo = dg._jpeg()
    status, body = topup(ww, 50000, photo)
    assert status == 200, body
    assert body["state"] == "pending" and body["amount_vnd"] == 50000 and body["credits"] == 10
    sends = dg.ops_sends(ww)
    assert len(sends) == 1
    send = sends[0]
    assert send["photo"] == photo, "the admin sees the transfer photo"
    caption = send["payload"].get("caption") or ""
    assert SC10 in caption and "Broker A" in caption and "50.000 ₫ = 10 credit." in caption, caption
    labels = [t for t, _d in credit_buttons(send)]
    assert "Duyệt" in labels and "Từ chối" in labels, labels
    bill_id, token = decision_target(send, "confirm")
    assert re.fullmatch(r"credit:\d+", bill_id), bill_id

    status, body = call(ww, "GET", "/api/credit")
    assert body["pending"] == {"amount_vnd": 50000, "credits": 10, "sent_at": body["pending"]["sent_at"]}
    status, again = topup(ww, 100000)
    assert status == 409 and again.get("error") == "topup_pending", (status, again)
    assert len(dg.ops_sends(ww)) == 1

    res = admin_billing.decide_bill("confirm", bill_id, token)
    assert res["ok"] is True, res
    notice = res.get("notice") or {}
    assert notice.get("broker_id") == A and notice.get("text") == SC11.format(n=10, tong=10), notice
    assert ledger_rows() == [("topup", 10, bill_id.replace("credit:", "topup:"))]
    twice = admin_billing.decide_bill("confirm", bill_id, token)
    assert twice["ok"] is False and not twice.get("notice")
    assert len(ledger_rows()) == 1
    status, body = call(ww, "GET", "/api/credit")
    assert body["available"] == 10 and body["total"] == 10 and body["pending"] is None


def test_confirm_works_after_switch_off(ww):
    from account import admin_billing
    _set("SPONSOR_ENABLED", True)
    topup(ww)
    bill_id, token = decision_target(dg.ops_sends(ww)[0], "confirm")
    _set("SPONSOR_ENABLED", False)
    assert admin_billing.decide_bill("confirm", bill_id, token)["ok"] is True
    from db import sponsor_credit
    assert sponsor_credit.total(A) == 10


def test_wrong_token_changes_nothing(ww):
    from account import admin_billing
    _set("SPONSOR_ENABLED", True)
    topup(ww)
    bill_id, token = decision_target(dg.ops_sends(ww)[0], "confirm")
    res = admin_billing.decide_bill("confirm", bill_id, "zzz" if token != "zzz" else "yyy")
    assert res["ok"] is False and res["kind"] == "changed", res
    assert ledger_rows() == []


def test_reject_tells_the_broker_and_allows_a_new_topup(ww):
    from account import admin_billing
    _set("SPONSOR_ENABLED", True)
    topup(ww)
    bill_id, token = decision_target(dg.ops_sends(ww)[0], "reject")
    res = admin_billing.decide_bill("reject", bill_id, token)
    assert res["ok"] is True, res
    notice = res.get("notice") or {}
    assert notice.get("broker_id") == A and notice.get("text")
    urls = [u for _t, _d, u in dg.markup_buttons(notice.get("reply_markup"))]
    assert any(u and "/v3/credit" in u for u in urls), notice.get("reply_markup")
    assert ledger_rows() == []
    assert admin_billing.decide_bill("reject", bill_id, token).get("notice") is None
    status, body = call(ww, "GET", "/api/credit")
    assert body["pending"] is None
    status, _ = topup(ww)
    assert status == 200


def test_send_failure_leaves_no_pending(ww):
    from tgkit import admin_notify
    _set("SPONSOR_ENABLED", True)
    ww.monkeypatch.setattr(admin_notify, "_post_photo", lambda *a, **k: {"ok": False})
    status, body = topup(ww)
    assert status in (502, 503), (status, body)
    status, body = call(ww, "GET", "/api/credit")
    assert body["pending"] is None


def test_ops_bot_button_pattern_and_cli_accept_the_credit_id(ww):
    """The ops bot is NOT edited: its BILL_RE and ops_report's id check must already accept credit:<id>."""
    _set("SPONSOR_ENABLED", True)
    topup(ww)
    send = dg.ops_sends(ww)[0]
    src = open(os.path.join(ROOT, "deploy", "vps", "ops_bot", "ops_bot.py"), encoding="utf-8").read()
    m = re.search(r'BILL_RE = re\.compile\(\s*r"([^"]+)"\)', src)
    assert m, "BILL_RE not found"
    bill_re = re.compile(m.group(1))
    for _t, d in credit_buttons(send):
        if d.startswith("bill:"):
            assert bill_re.fullmatch(d), d
            assert len(d.encode()) <= 64, "Telegram callback_data limit"
    from tgkit import ops_report
    bill_id, token = decision_target(send, "confirm")
    args = ops_report._parser().parse_args(["--env", "staging", "bill-confirm", bill_id, token])
    assert args.deal == bill_id


def test_cli_grant_queues_sc11_and_adjust_is_silent(ww, capsys):
    from tgkit import ops_report
    rc = ops_report.main(["--env", "staging", "credit-grant", str(A), "3"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert out["ok"] is True
    from db import sponsor_credit
    assert sponsor_credit.total(A) == 3
    con = sqlite3.connect(config.DB_PATH)
    try:
        payloads = [json.loads(p) for (p,) in con.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype = 'admin_action_notice'")]
    finally:
        con.close()
    assert [p.get("text") for p in payloads] == [SC11.format(n=3, tong=3)]
    rc = ops_report.main(["--env", "staging", "credit-adjust", str(A), "-1", "sửa nhầm"])
    assert rc == 0
    assert sponsor_credit.total(A) == 2
    con = sqlite3.connect(config.DB_PATH)
    try:
        n = con.execute("SELECT COUNT(*) FROM outbox_notifications WHERE ntype = 'admin_action_notice'").fetchone()[0]
    finally:
        con.close()
    assert n == 1, "adjust does not message the broker"


# ------------------------------------------------------------------ Hồ sơ
def test_profile_carries_the_credit_line(ww):
    status, body = call(ww, "GET", "/api/profile")
    assert status == 200
    assert body["sponsor_credit"] == {"available": 0, "show": False}, "feature off and no history: hidden"
    from db import sponsor_credit
    sponsor_credit.grant(A, 7, actor="admin")
    status, body = call(ww, "GET", "/api/profile")
    assert body["sponsor_credit"] == {"available": 7, "show": True}, "switch off still shows a balance (10.3)"
    _set("SPONSOR_ENABLED", True)
    status, body = call(ww, "GET", "/api/profile")
    assert body["sponsor_credit"] == {"available": 7, "show": True}


def test_db_package_exposes_sponsor_credit_in_a_fresh_process():
    """Regression (07/12 shots): the live server answered 500 because db.sponsor_credit was only reachable after a
    test imported the submodule. A fresh interpreter must see it through `import db` alone."""
    import subprocess
    code = "import db, webapp.api, webapp.api_clients_deals; print(callable(db.sponsor_credit.available))"
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip().endswith("True"), r.stderr[-600:]

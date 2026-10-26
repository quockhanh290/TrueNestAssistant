"""CLIENTGENDER: the public /s/ page addresses the tenant by the tenant's gender.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision Q2 = B (25/10, not the proposed A): the booking replies of the
public /s/ page address the tenant by the gender of the client the page is tied
to: male -> "Anh", female -> "Chị", unknown or a page tied to no client ->
"Anh/chị". Capital at the start of a sentence, lower case inside one (as main).
The word comes from the one shared rule db.send_message.client_pronoun(client)
(spec 6.1, 6.5).
Measured on main dce9b81 (rule R8):
  - share_pages.client_id is set by the only creator, db/send_rules.py:149
    prepare_send (bot send-to-client and web POST /api/share): a send WITH a
    client stores the client id; a send without a client (MULTI "Gửi" with no
    client) stores NULL. Probe: POST /api/share with client_id -> row
    (token, 'cli:...'); without client_id -> (token, None).
  - webapp/share.py:141-146 (_share_booking_error) and :1007/:1010/:1017
    (handle_booking) write a fixed "Anh/chị" / "anh/chị".
  - Probe on main, page tied to a female client: past date ->
    "Ngày hẹn đã qua rồi ạ. Anh/chị chọn ngày khác giúp em nhé."
"""
import datetime

import pytest

import db
from cg_harness import XF, OWNER, Harness, ensure_gender_column, make_client

PAST = "Ngày hẹn đã qua rồi ạ. {W} chọn ngày khác giúp em nhé."
FAR = "Ngày hẹn quá xa rồi ạ. {W} chọn ngày gần hơn giúp em nhé."
BAD = "Ngày hẹn không hợp lệ. {W} kiểm tra lại giúp em nhé."
GONE = "Tin này không còn khả dụng. {W} liên hệ trực tiếp môi giới giúp em nhé."
OTHER = "Chưa đặt được lịch, {w} liên hệ trực tiếp môi giới giúp em nhé."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    ensure_gender_column()
    harness.broker(OWNER, pronoun="anh")
    import share  # webapp/share.py, on sys.path after Harness
    with share._rate_lock:
        share._rate_hits.clear()
    yield harness
    harness.close()


def _page(h, gender, tied=True, name="Chị Lan", status="submitted"):
    lid = h.listing(status=status)
    cid = make_client(name=name, gender=gender)
    token = db.create_share_page(OWNER, [lid], client_id=cid if tied else None)
    return token, lid


def _book(h, token, **over):
    body = {"name": "Lan", "phone": "0905777888"}
    body.update(over)
    s, out = h.web("POST", f"/s/{token}/book", body)
    assert s == 400, (s, out)
    return out["error_vi"]


def _day(delta):
    return (datetime.date.today() + datetime.timedelta(days=delta)).isoformat()


# ------------------------------------------------------------- tied to a client
@pytest.mark.parametrize("gender,W", [("female", "Chị"), ("male", "Anh")])
def test_past_date_reply_follows_tenant_gender(h, gender, W):
    token, _ = _page(h, gender)
    assert _book(h, token, preferred_date=_day(-3)) == PAST.format(W=W)


def test_too_far_reply_follows_tenant_gender(h):
    token, _ = _page(h, "female")
    assert _book(h, token, preferred_date=_day(400)) == FAR.format(W="Chị")


def test_impossible_date_reply_follows_tenant_gender(h):
    token, _ = _page(h, "male", name="Anh Minh")
    assert _book(h, token, preferred_date="2026-02-30") == BAD.format(W="Anh")


def test_unavailable_listing_reply_follows_tenant_gender(h):
    token, lid = _page(h, "female", status="rented")
    assert _book(h, token, listing_id=lid) == GONE.format(W="Chị")


def test_other_refusal_is_lower_case_inside_the_sentence(h, monkeypatch):
    token, _ = _page(h, "female")
    from db import share as share_db
    monkeypatch.setattr(share_db, "create_share_booking_with_pending",
                        lambda *a, **k: {"ok": False, "pending": {"kind": "other"}})
    assert _book(h, token) == OTHER.format(w="chị")


# ------------------------------------------------------------- controls (green on main)
def test_control_unknown_tenant_page_says_anh_chi(h):
    token, _ = _page(h, None)
    assert _book(h, token, preferred_date=_day(-3)) == PAST.format(W="Anh/chị")


def test_control_page_without_client_says_anh_chi(h):
    # a send with no client stores client_id NULL: nobody to read a gender from,
    # even when the booking name and phone match a female client of the broker
    token, _ = _page(h, "female", tied=False)
    assert _book(h, token, name="Chị Lan", preferred_date=_day(-3)) == PAST.format(W="Anh/chị")


def test_control_other_refusal_unknown_tenant_keeps_main_text(h, monkeypatch):
    token, _ = _page(h, None)
    from db import share as share_db
    monkeypatch.setattr(share_db, "create_share_booking_with_pending",
                        lambda *a, **k: {"ok": False, "pending": {"kind": "other"}})
    assert _book(h, token) == OTHER.format(w="anh/chị")

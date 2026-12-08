"""CLIENTGENDER: the public /s/ page addresses the tenant by the tenant's gender.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision Q2 = B (25/10, not the proposed A): the booking replies of the
public /s/ page address the tenant by the gender of the client the page is tied
to: male -> "Anh", female -> "Chị", unknown or a page tied to no client ->
"Anh/chị". Capital at the start of a sentence, lower case inside one (as main).
The word comes from the one shared rule db.send_message.client_pronoun(client)
(spec 6.1, 6.5).

Rewritten 26/11 (gate, after RENTERUI R24 + CLEANUP-BOOKING): a /s/ booking now
needs a day AND a part of the day (db.viewing_bands.resolve_booking_band answers
band_required for a day without one), and every date problem is answered by the
neutral band texts r_err_range / r_err_band of webapp/share_text.py, which use no
pronoun. The old gendered date sentences ("Ngày hẹn đã qua rồi ạ. Chị ...") have
no code path left (removed as dead code in 4e74c989). So:
  - the gender rule is pinned on the two replies that still carry a pronoun:
    listing no longer available, and any other refusal;
  - the date replies are pinned as neutral: the same text whatever the gender,
    and no "Anh"/"Chị" in them (a wrong pronoun cannot appear there).
"""
import datetime

import pytest

import db
from cg_harness import XF, OWNER, Harness, ensure_gender_column, make_client
from db import viewing_bands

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


def _texts():
    import share_text  # webapp/share_text.py, on sys.path after Harness
    vi = share_text.TEXT["vi"]
    return {"range": vi["r_err_range"], "band": vi["r_err_band"]}


def _page(h, gender, tied=True, name="Chị Lan", status="submitted"):
    lid = h.listing(status=status)
    cid = make_client(name=name, gender=gender)
    token = db.create_share_page(OWNER, [lid], client_id=cid if tied else None)
    return token, lid


def _day(delta):
    return (viewing_bands.vn_today(None) + datetime.timedelta(days=delta)).isoformat()


def _book(h, token, **over):
    """A booking that passes every field check (name, phone, channel, day + band) unless overridden."""
    body = {"name": "Lan", "phone": "0905777888", "contact_channel": "call", "consent": True,
            "preferred_date": _day(1), "band": "afternoon"}
    body.update(over)
    s, out = h.web("POST", f"/s/{token}/book", body)
    assert s == 400, (s, out)
    return out["error_vi"]


# ------------------------------------------------------------- tied to a client: gender rule
@pytest.mark.parametrize("gender,W", [("female", "Chị"), ("male", "Anh")])
def test_unavailable_listing_reply_follows_tenant_gender(h, gender, W):
    token, lid = _page(h, gender, status="rented")
    assert _book(h, token, listing_id=lid) == GONE.format(W=W)


def test_other_refusal_is_lower_case_inside_the_sentence(h, monkeypatch):
    token, _ = _page(h, "female")
    from db import share as share_db
    monkeypatch.setattr(share_db, "create_share_booking_with_pending",
                        lambda *a, **k: {"ok": False, "pending": {"kind": "other"}})
    assert _book(h, token) == OTHER.format(w="chị")


# ------------------------------------------------------------- date replies are neutral
@pytest.mark.parametrize("gender", ["female", "male", None])
@pytest.mark.parametrize("case,over,key", [
    ("past", {"preferred_date": None}, "range"),
    ("far", {"preferred_date": None}, "range"),
    ("impossible", {"preferred_date": "2026-02-30"}, "band"),
])
def test_date_replies_are_neutral_whatever_the_gender(h, gender, case, over, key):
    token, _ = _page(h, gender, name="Anh Minh" if gender == "male" else "Chị Lan")
    over = dict(over)
    if case == "past":
        over["preferred_date"] = _day(-3)
    elif case == "far":
        over["preferred_date"] = _day(400)
    text = _book(h, token, **over)
    assert text == _texts()[key], (case, gender, text)
    assert "Anh" not in text and "Chị" not in text and "chị" not in text, text


# ------------------------------------------------------------- controls
def test_control_unknown_tenant_unavailable_says_anh_chi(h):
    token, lid = _page(h, None, status="rented")
    assert _book(h, token, listing_id=lid) == GONE.format(W="Anh/chị")


def test_control_page_without_client_says_anh_chi(h):
    # a send with no client stores client_id NULL: nobody to read a gender from,
    # even when the booking name and phone match a female client of the broker
    token, lid = _page(h, "female", tied=False, status="rented")
    assert _book(h, token, name="Chị Lan", listing_id=lid) == GONE.format(W="Anh/chị")


def test_control_other_refusal_unknown_tenant_keeps_main_text(h, monkeypatch):
    token, _ = _page(h, None)
    from db import share as share_db
    monkeypatch.setattr(share_db, "create_share_booking_with_pending",
                        lambda *a, **k: {"ok": False, "pending": {"kind": "other"}})
    assert _book(h, token) == OTHER.format(w="anh/chị")

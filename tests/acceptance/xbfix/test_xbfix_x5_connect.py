"""XBFIX-1 item X5: the cross-broker Connect button works with a real request id.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8):
  - a real request id is "mr:" + 12 hex (db/match.py:212), so the button data
    "mresp:connect:mr:<hex>:<responder>" splits into 5 parts; match_connect_request
    returns when len(parts) != 4 (feat_match.py:1223-1225) after answer(), so
    nothing is written and nobody is told;
  - match_connect_accept / match_connect_decline return when len(parts) != 3
    (feat_match.py:1273-1275, 1298-1300); "mresp:accept:mr:<hex>" has 4;
  - no code builds a "mresp:connect:" button: _responses_text_kb
    (feat_match.py:327-356) gives only "💬 Nhắn tin (Môi giới N)".
Spec: docs/design/xbroker-v1-spec-2026-10-21.md part 4 (K1-K7, owner H8, H13,
20/10 decision 9: Connect only for brokers who proposed).
Every red test below fails on an AssertionError today (strict xfail via XF).
"""
import pytest

import db
from db.match import add_match_response, create_match_request, get_match_response
from xbfix_harness import (HOLDER, OWNER, PROPOSER, STRANGER, XF, Harness,
                           all_text, buttons, callback_datas, to_user)

SUMMARY = "2PN Hải Châu 8tr-13tr"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, "anh", "max")
    harness.broker(HOLDER, "anh", "max")
    harness.broker(PROPOSER, "chị", "max")
    harness.broker(STRANGER, "anh", "max")
    cid = db.create_client(OWNER, name="Khách X5", phone="0911000555",
                           requirements={"bedrooms": 2, "district": "Hải Châu",
                                         "min_price": 8_000_000, "max_price": 13_000_000})
    harness.rid = create_match_request(OWNER, cid, SUMMARY)
    assert harness.rid.startswith("mr:"), "setup: production request ids carry 'mr:' (db/match.py:212)"
    harness.lid = harness.listing(PROPOSER)
    add_match_response(harness.rid, HOLDER, listing_ids=[])
    add_match_response(harness.rid, PROPOSER, listing_ids=[harness.lid])
    yield harness
    harness.close()


def _connect_data(h, responder=PROPOSER):
    return f"mresp:connect:{h.rid}:{responder}"


def test_owner_response_screen_offers_connect_to_the_proposer_only(h):
    out = h.tap(OWNER, f"mresp:view:{h.rid}")
    datas = callback_datas(to_user(out, OWNER))
    assert _connect_data(h) in datas, f"K1: no Connect button for the proposer: {datas}"
    assert _connect_data(h, HOLDER) not in datas, "K1: a slot holder who proposed nothing must not get Connect"


def test_owner_connect_tap_with_real_request_id_records_owner_consent(h):
    h.tap(OWNER, _connect_data(h))
    row = get_match_response(h.rid, PROPOSER)
    assert row["requester_consent"] == 1, "X5: Connect tap did not record the owner's consent"


def test_proposer_receives_invitation_whose_accept_records_consent_and_reveals(h):
    out = h.tap(OWNER, _connect_data(h))
    invites = [e for e in to_user(out, PROPOSER)
               if any((getattr(b, "callback_data", "") or "").startswith("mresp:accept:")
                      for b in buttons(e))]
    assert len(invites) == 1, f"K3: proposer got {len(invites)} invitations with an accept button"
    accept = next(b.callback_data for b in buttons(invites[0])
                  if b.callback_data.startswith("mresp:accept:"))
    out2 = h.tap(PROPOSER, accept)
    assert get_match_response(h.rid, PROPOSER)["responder_consent"] == 1, \
        "X5: accept with a real request id did not record the proposer's consent"
    # feat_match.py:1337 and 1345: both sides get "Kết nối thành công" with the other card.
    assert "Kết nối thành công" in all_text(to_user(out2, OWNER)), "K4: owner got no contact card"
    assert "Kết nối thành công" in all_text(to_user(out2, PROPOSER)), "K4: proposer got no contact card"


def test_proposer_decline_with_real_request_id_tells_the_owner(h):
    out = h.tap(OWNER, _connect_data(h))
    decline = next((b.callback_data for e in to_user(out, PROPOSER) for b in buttons(e)
                    if (b.callback_data or "").startswith("mresp:decline:")), None)
    assert decline, "K3: invitation has no decline button"
    out2 = h.tap(PROPOSER, decline)
    assert to_user(out2, OWNER), "K5: owner not told about the decline"


# ---------------------------------------------------------------- controls (green on main, must stay green)

def test_relay_button_with_real_request_id_still_opens_the_prompt(h):
    h.tap(OWNER, f"mresp:msg:{h.rid}:{PROPOSER}")
    relaying = h.ctx(OWNER).user_data.get("relaying")   # feat_match.py:1139 sets ctx.user_data["relaying"]
    assert relaying, "relay prompt with a real request id must keep working"


def test_stranger_connect_tap_records_nothing_and_tells_nobody(h):
    out = h.tap(STRANGER, _connect_data(h))
    assert get_match_response(h.rid, PROPOSER)["requester_consent"] == 0
    assert to_user(out, PROPOSER) == [], "K6: a stranger's tap must not invite the proposer"

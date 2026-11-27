"""XBFIX-1 item X6: closing a cross-broker request tells holders and proposers once and stops the relay.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8), E2E X6: feat_match.match_request_close
(feat_match.py:538-620) only edits the group post; the holder and the proposer
get nothing; match_relay_prompt / _handle_relay_message (feat_match.py:1109-1215)
do not check the request status, so a relayed text after the close is still
forwarded ("tin gửi sau khi đóng" reached the responder).
Spec: docs/design/xbroker-v1-spec-2026-10-21.md part 3, texts Đ1 and Đ6
(owner H11, H12 21/10). The finer cases (expiry, client status, queue, N8)
stay in tests/test_xbroker_close.py, whose strict xfail marks the lane removes.
This file adds the full bot path the E2E run took: the owner's tap on the real
"mreq:close:<id>" button through bot.on_callback.
"""
import pytest

import db
from db.match import add_match_response, create_match_request, get_match_request
from xbfix_harness import (HOLDER, OWNER, PROPOSER, XF, Harness, all_text,
                           to_user)

SUMMARY = "2PN Hải Châu 8tr-13tr"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, "anh", "max")
    harness.broker(HOLDER, "anh", "max")
    harness.broker(PROPOSER, "chị", "max")
    cid = db.create_client(OWNER, name="Khách X6", phone="0911000666",
                           requirements={"bedrooms": 2, "district": "Hải Châu",
                                         "min_price": 8_000_000, "max_price": 13_000_000})
    harness.rid = create_match_request(OWNER, cid, SUMMARY)
    harness.lid = harness.listing(PROPOSER)
    add_match_response(harness.rid, HOLDER, listing_ids=[])
    add_match_response(harness.rid, PROPOSER, listing_ids=[harness.lid])
    yield harness
    harness.close()


def _close(h):
    # ACCEPT-REDS 27/11 (G4): closing is two steps since 2bbf1372 (ux-broker-rest spec 22b): ask, then confirm.
    h.tap(OWNER, f"mreq:close:{h.rid}")
    out = h.tap(OWNER, f"mreq:closeyes:{h.rid}")
    assert get_match_request(h.rid)["status"] != "open", "setup: the owner's close tap must close the request"
    return out


def test_owner_close_tells_the_holder_and_the_proposer_exactly_once(h):
    out = _close(h)
    for uid in (HOLDER, PROPOSER):
        msgs = [e for e in to_user(out, uid) if "đã đóng" in (e.get("text") or "")]
        assert len(msgs) == 1, f"Đ1: broker {uid} got {len(msgs)} 'đã đóng' messages"
        assert SUMMARY in msgs[0]["text"], f"Đ1 names the request summary: {msgs[0]['text']!r}"


def test_relay_text_after_close_is_not_forwarded(h):
    h.tap(OWNER, f"mresp:msg:{h.rid}:{PROPOSER}")
    assert h.ctx(OWNER).user_data.get("relaying"), "setup: owner relay prompt open"
    _close(h)
    out = h.text(OWNER, "tin gửi sau khi đóng")
    assert "tin gửi sau khi đóng" not in all_text(to_user(out, PROPOSER)), \
        "H12: the bot still forwards text after the request closed"
    # Đ6, second sentence (spec part 3d): "Yêu cầu này đã đóng, em không chuyển tin được nữa."
    assert "đã đóng" in all_text(to_user(out, OWNER)), "H12: the sender is not told the request closed"


# ---------------------------------------------------------------- control (green on main, must stay green)

def test_relay_text_while_open_is_forwarded(h):
    h.tap(OWNER, f"mresp:msg:{h.rid}:{PROPOSER}")
    out = h.text(OWNER, "căn này còn không chị")
    assert "căn này còn không chị" in all_text(to_user(out, PROPOSER))

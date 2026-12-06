"""GROUPB item S8: a new listing that fits old clients is announced once.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8):
  - every publication goes through write_core.submit_listing (write_core.py:29);
    on "submitted" it queues only "referral_check" (write_core.py:133); no code
    looks for the broker's clients that fit the new listing;
  - the rule that answers "which of my clients fit this listing" exists:
    db.matching.listing_clients (db/matching.py:527), used by the bot screen
    "khách phù hợp với căn này" (feat_clients.py:2008-2064, send buttons
    client:send:<client>:<listing> at feat_clients.py:2053-2055) and by
    GET /api/listing/<id>/clients (webapp/api.py:381);
  - probe on main: bot save (paste, cfm:hl_done, cfm:save) and the web
    PUT /api/listing/<id>/status {"status": "submitted"} both leave outbox rows
    ['referral_check'] and the poller sends the broker 0 messages.
Spec: _spec_groupb.md part 2 (texts S8-T1..T3), plan S8
(docs/reviews/e2e-sim-plan-2026-10-25.md:152): one message for both clients, one
send button each, no repeat when the listing is edited again.
"""
import pytest

import db
from gb_harness import (OTHER, OWNER, XF, Harness, button_with, buttons,
                        labels, to_user)

PASTE = ("Cho thuê căn hộ 2 phòng ngủ Sơn Trà, đường Hà Bổng, toà Probe Tower. "
         "Giá 9.5 triệu/tháng. Diện tích 40m2, 1 WC, full nội thất. Trống từ "
         "01/11/2026. Thuê tối thiểu 6 tháng, cọc 1 tháng. Cho nuôi thú cưng. "
         "Liên hệ 0905123456")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    yield harness
    harness.close()


def _notices(entries, uid=OWNER):
    """Messages of the poller to uid that carry a client:send button."""
    return [e for e in to_user(entries, uid)
            if any((getattr(b, "callback_data", "") or "").startswith("client:send:")
                   for b in buttons(e))]


def _send_datas(entry):
    return [b.callback_data for b in buttons(entry)
            if (getattr(b, "callback_data", "") or "").startswith("client:send:")]


def test_bot_saved_listing_announces_both_fitting_clients_in_one_message(h):
    k1 = h.client(name="Khách Một")
    k2 = h.client(name="Khách Hai")
    h.client(name="Khách Hải Châu", district="Hải Châu")          # does not fit
    h.client(uid=OTHER, name="Khách Của Chị")                      # fits, other broker
    lid, _ = h.bot_save_listing(PASTE)
    out = h.flush_outbox()
    notices = _notices(out)
    assert len(notices) == 1, f"S8: expected one notice, got {len(notices)}: {[e['text'] for e in to_user(out)]}"
    text = notices[0]["text"]
    assert "Khách Một" in text and "Khách Hai" in text, text
    assert "Khách Hải Châu" not in text, "a client outside the listing's area was announced"
    # client:send:<client>:<listing> is the existing send flow (feat_clients.py:2053-2055).
    assert sorted(_send_datas(notices[0])) == sorted(
        [f"client:send:{k1}:{lid}", f"client:send:{k2}:{lid}"]), labels(notices[0])
    assert len(buttons(notices[0])) <= 6, "rule: at most 6 buttons per message"
    assert not _notices(out, OTHER), "another broker's client must never be told about this listing"


def test_notice_speaks_with_the_broker_pronoun(h):
    h.client(name="Khách Một")
    h.bot_save_listing(PASTE)
    notices = _notices(h.flush_outbox())
    assert notices, "S8: no notice"
    # Spec text S8-T1: "🏠 Căn vừa đăng hợp với {n} khách của {pn}:" (broker says "anh").
    assert "khách của anh" in notices[0]["text"], notices[0]["text"]
    assert "anh/chị" not in notices[0]["text"]


def test_web_published_listing_gets_the_same_notice(h):
    """Bot = mini app: the web publication path (PUT status, api.py:617 ->
    listing_rules.change_listing_status -> write_core.submit_listing) announces too."""
    k1 = h.client(name="Khách Một")
    k2 = h.client(name="Khách Hai")
    lid = h.listing(status="draft", building_name="Probe Tower")
    status, body = h.web("PUT", f"/api/listing/{lid}/status", {"status": "submitted"})
    assert status == 200, body
    notices = _notices(h.flush_outbox())
    assert len(notices) == 1, f"S8 web: expected one notice, got {len(notices)}"
    assert sorted(_send_datas(notices[0])) == sorted(
        [f"client:send:{k1}:{lid}", f"client:send:{k2}:{lid}"])


def test_editing_or_republishing_the_listing_does_not_announce_again(h):
    h.client(name="Khách Một")
    h.client(name="Khách Hai")
    lid, _ = h.bot_save_listing(PASTE)
    assert len(_notices(h.flush_outbox())) == 1, "S8: first notice missing"
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": 9_000_000}})
    assert status == 200, body
    assert not _notices(h.flush_outbox()), "an edit announced the same clients again"
    # status round trip back to submitted: still the same two clients, still silent
    h.web("PUT", f"/api/listing/{lid}/status", {"status": "negotiating"})
    h.web("PUT", f"/api/listing/{lid}/status", {"status": "submitted"})
    assert not _notices(h.flush_outbox()), "re-publishing announced the same clients again"


def test_many_fitting_clients_stay_within_six_buttons_and_offer_the_full_list(h):
    for i in range(6):
        h.client(name=f"Khách Số {i + 1}")
    lid, _ = h.bot_save_listing(PASTE)
    notices = _notices(h.flush_outbox())
    assert len(notices) == 1
    assert len(buttons(notices[0])) <= 6, labels(notices[0])
    assert len(_send_datas(notices[0])) == 4, "spec S8-T2: four send buttons, then the full list"
    more = button_with(notices[0], "Xem cả 6 khách")
    assert more is not None and more.callback_data == f"lclients:{lid}:0", labels(notices[0])


def test_no_notice_when_no_client_fits(h):
    """Control (green on main, must stay green): nothing fits -> nothing sent."""
    h.client(name="Khách Hải Châu", district="Hải Châu")
    h.bot_save_listing(PASTE)
    assert not _notices(h.flush_outbox())


def test_free_broker_gets_no_match_notice(h):
    """Control for owner question Q2 option A (proposal): automatic matching is a
    Pro feature on bot and web (db.gate feature "auto_match", feat_clients.py:2015-2018),
    so a Free broker with the pilot off gets no notice."""
    db.set_tier(OWNER, "free")
    h.client(name="Khách Một")
    lid = h.listing(status="draft", building_name="Probe Tower")
    h.web("PUT", f"/api/listing/{lid}/status", {"status": "submitted"})
    assert not _notices(h.flush_outbox())

"""MATCHFIX B2 acceptance: a client marked Đã cọc or Đã kí HĐ counts as closed
(gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 23/10 (Q7, relayed by the coordinator): Đã cọc and Đã ký both count as
    closed: no matching, no new-listing alerts.
  status codes: db/client_rules.py:30 ("deposited" = Đã cọc, "contracted" =
    Đã kí HĐ).
  measured 23/10 on 45ad178: db/matching.py:79 DONE_CLIENT_STATUSES holds only
    rented and cancelled, so a deposited or contracted client is matched on
    every path and a lead DM goes out (feat_match.py:607-697).
  The only new-listing alert found on base is the cross-broker lead DM
    (feat_match.notify_matching_brokers). Any other alert path: thiếu bằng
    chứng (none found by search).
  spec = _spec_matchfix_b2.md section 3.1.
"""
import asyncio

import pytest

import db
import db.matching as matching
from db import client_rules
from mf2_harness import OTHER, OWNER, FakeCtx, Harness, fold, shared_reason

CLOSED_NEW = ("deposited", "contracted")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _client(h, status, name="Lan"):
    cid = h.client(name=name, bedrooms=2, district="Sơn Trà")
    result = client_rules.set_client_status(OWNER, cid, status)
    assert result["ok"], result                          # db/client_rules.py:90-107
    return cid


@pytest.mark.parametrize("status", CLOSED_NEW)
def test_closed_status_client_has_no_matches_and_closed_reason_bot_and_web(h, status):
    h.listing(building_name="ToaA")
    cid = _client(h, status)
    c = db.get_client(cid)
    assert not matching.client_is_matchable(c), status   # db/matching.py:88-89
    result = matching.client_matches(OWNER, c)
    assert result["items"] == [], status
    reason = shared_reason(OWNER, cid)
    assert reason and "da dong" in fold(reason), reason
    bot = h.tap(OWNER, f"client:match:{cid}")
    assert reason in h.texts(bot), h.texts(bot)
    assert not [b for b in h.buttons(bot) if b[1].startswith("client:send:")]
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    assert body.get("items") == [] and body.get("reason") == reason, body


@pytest.mark.parametrize("status", CLOSED_NEW)
def test_closed_status_client_not_in_listing_clients_bot_and_web(h, status):
    lid = h.listing(building_name="ToaB")
    closed = _client(h, status, name="Dong")
    open_ = _client(h, "negotiating", name="Mo")          # guard: still open
    ids = [i["client"]["id"] for i in
           matching.listing_clients(OWNER, {"id": lid}, limit=50)["items"]]
    assert open_ in ids, ids
    assert closed not in ids, (status, ids)
    _, body = h.web("GET", f"/api/listing/{lid}/clients")
    web_ids = [c.get("id") or (c.get("client") or {}).get("id")
               for c in body.get("items", [])]
    assert open_ in web_ids and closed not in web_ids, web_ids
    bot_text = h.texts(h.tap(OWNER, f"lclients:{lid}"))
    assert "Mo" in bot_text and "Dong" not in bot_text, bot_text


@pytest.mark.parametrize("status", CLOSED_NEW)
def test_closed_status_client_gets_no_cross_broker_listings_and_no_lead_dm(h, status):
    h.listing(uid=OTHER, building_name="KhacC")
    open_ = _client(h, "negotiating", name="Mo")
    closed = _client(h, status, name="Dong")
    ctx = FakeCtx(h)

    def dm_count(cid):
        rid = db.create_match_request(OWNER, cid, "khách 2PN Sơn Trà")
        from broker_clients import feat_match
        cursor = len(h.outbox)
        asyncio.run(feat_match.notify_matching_brokers(ctx, rid))
        sent = [e for e in h.outbox[cursor:] if e.get("chat_id") == OTHER]
        cand = db.match.request_matching_listings(
            db.get_match_request(rid), responder_broker_id=OTHER, limit=None)
        return len(sent), len(cand["items"])

    assert dm_count(open_) == (1, 1)                      # guard: an open client alerts
    assert dm_count(closed) == (0, 0), status

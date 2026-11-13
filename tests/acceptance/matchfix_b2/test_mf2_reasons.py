"""MATCHFIX B2 acceptance: closed client and client with no criteria
(gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 20/10 = memory project-match-fix-decisions-20-10:
    - a closed client (rented or cancelled) is out both ways and the screen
      says "đã đóng, mở lại để ghép" (base: db/matching.py:79-80 has the
      sentence, but the bot shows the "loosen" hint and the web sends no
      reason; measured 23/10 on 45ad178);
    - a client with no area, no budget and no bedrooms is not matched; bot
      and app remind the broker to add at least one of the three (base:
      shared matcher returns listings for it, measured 1 of 1 listed).
  spec = _spec_matchfix_b2.md sections 3.1 and 3.2.
"""
import pytest

from core import config
import db
import db.matching as matching
from db import client_rules  # noqa: F401  (makes db.client_rules reachable)
from mf2_harness import (OLD_LOOSEN_HINT, OLD_WEB_LOOSEN_HINT, OTHER, OWNER,
                         Harness, fold, render_page, shared_reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _mentions_three_criteria(text):
    t = fold(text)
    return "khu" in t and "ngan sach" in t and "phong" in t


# ---------------------------------------------------------------- closed client
def test_closed_client_bot_says_closed_not_loosen(h):
    h.listing()
    cid = h.client(bedrooms=2, district="Sơn Trà")
    db.client_rules.cancel_client(OWNER, cid)
    out = h.tap(OWNER, f"client:match:{cid}")
    text = h.texts(out)
    # feat_clients.py:1649-1699 shows _nomatch_content (1469) for any empty list.
    assert "da dong" in fold(text) and "mo lai" in fold(text), text
    assert OLD_LOOSEN_HINT not in text, text
    assert not [b for b in h.buttons(out) if b[1].startswith("client:send:")]


def test_closed_client_web_sends_shared_reason_and_page_prints_it(h, tmp_path):
    h.listing()
    cid = h.client(bedrooms=2, district="Sơn Trà")
    db.client_rules.cancel_client(OWNER, cid)
    status, body = h.web("GET", f"/api/client/{cid}/matches")
    assert status == 200, body
    reason = shared_reason(OWNER, cid)
    assert reason, "shared matcher must give a reason"      # db/matching.py:455-456
    # webapp/api.py:324-353 drops the reason today.
    assert body.get("reason") == reason, body
    assert body.get("items") == []
    _, client_body = h.web("GET", f"/api/client/{cid}")
    page = render_page(tmp_path, "/clients/:id/matches", {"id": cid},
                       {"clientMatches": body, "client": client_body})
    assert not page.get("error"), page.get("error")
    # pages-more.js:140-141 prints the generic loosen hint for every empty list.
    assert reason in page["html"], page["html"][:600]
    assert OLD_WEB_LOOSEN_HINT not in page["html"]


def test_closed_client_reason_same_on_bot_and_web(h):
    h.listing()
    cid = h.client(bedrooms=2, district="Sơn Trà")
    db.client_rules.cancel_client(OWNER, cid)
    reason = shared_reason(OWNER, cid)
    bot_text = h.texts(h.tap(OWNER, f"client:match:{cid}"))
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    assert reason and reason in bot_text, bot_text
    assert body.get("reason") == reason


# ---------------------------------------------------------------- no criteria
def test_no_criteria_client_shared_matcher_returns_nothing_with_reason(h):
    h.listing()
    cid = h.client(name="Rong", pets="có mèo")          # pets alone is not a criterion
    c = db.get_client(cid)
    result = matching.client_matches(OWNER, c)
    assert result["items"] == [], [i["listing"]["id"] for i in result["items"]]
    assert _mentions_three_criteria(result.get("reason")), result.get("reason")
    # guard: a closed client keeps its own reason, not the no-criteria one
    assert result.get("reason") != matching.DONE_CLIENT_REASON


def test_no_criteria_client_bot_asks_for_criteria_with_edit_button(h):
    h.listing()
    cid = h.client(name="Rong")
    out = h.tap(OWNER, f"client:match:{cid}")
    text = h.texts(out)
    assert _mentions_three_criteria(text), text
    assert OLD_LOOSEN_HINT not in text, text
    btns = h.buttons(out)
    assert not [b for b in btns if b[1].startswith("client:send:")], btns
    # spec 3.2: one button opens the client edit picker (feat_clients.py:1271).
    assert [b for b in btns if b[1].startswith(f"client:edit:{cid}")
            or b[1].startswith(f"client:editfield:{cid}")], btns


def test_no_criteria_client_web_empty_with_reason_and_page_prints_it(h, tmp_path):
    h.listing()
    cid = h.client(name="Rong")
    status, body = h.web("GET", f"/api/client/{cid}/matches")
    assert status == 200, body
    assert body.get("items") == [], body.get("items")
    reason = shared_reason(OWNER, cid)
    assert _mentions_three_criteria(reason), reason
    assert body.get("reason") == reason, body
    _, client_body = h.web("GET", f"/api/client/{cid}")
    page = render_page(tmp_path, "/clients/:id/matches", {"id": cid},
                       {"clientMatches": body, "client": client_body})
    assert not page.get("error"), page.get("error")
    assert reason in page["html"], page["html"][:600]
    # pages-more.js:137 tells the broker the list is "ranked by general score".
    assert "chỉ xếp theo điểm khớp chung" not in page["html"]


def test_no_criteria_client_not_in_listing_clients_bot_and_web(h):
    lid = h.listing()
    good = h.client(name="Hoa", bedrooms=2, district="Sơn Trà")
    empty = h.client(name="Rong")
    shared = matching.listing_clients(OWNER, {"id": lid}, limit=50)
    ids = [i["client"]["id"] for i in shared["items"]]
    assert empty not in ids, ids                          # db/matching.py:461
    assert good in ids, ids                               # guard: list still works
    status, body = h.web("GET", f"/api/listing/{lid}/clients")
    assert status == 200, body
    web_ids = [c.get("id") or (c.get("client") or {}).get("id")
               for c in body.get("items", [])]
    assert empty not in web_ids and good in web_ids, web_ids
    bot_text = h.texts(h.tap(OWNER, f"lclients:{lid}"))
    assert "Rong" not in bot_text and "Hoa" in bot_text, bot_text


def test_no_criteria_request_gets_no_cross_broker_listings(h):
    h.listing(uid=OTHER)
    cid = h.client(name="Rong")
    rid = db.create_match_request(OWNER, cid, "khách")
    req = db.get_match_request(rid)
    shared = db.match.request_matching_listings(req, responder_broker_id=OTHER,
                                                limit=None)
    assert shared["items"] == [], [i["listing"]["id"] for i in shared["items"]]
    status, view = h.web("GET", f"/api/propose/{rid}", uid=OTHER)
    assert status in (200, 403, 410, 422), view
    assert not (view.get("listings") or []), view.get("listings")


def test_no_criteria_client_broadcast_blocked_before_posting(h, monkeypatch):
    h.broker(OWNER, tier="max")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", -100555)
    monkeypatch.setattr(config, "BROADCAST_COOLDOWN_HOURS", 0)
    for _ in range(10):                                   # db/match.py:381-384
        h.listing()
    empty = h.client(name="Rong")
    out = h.tap(OWNER, f"client:broadcast:{empty}")
    group_posts = [e for e in out if e.get("chat_id") == -100555]
    assert group_posts == [], h.texts(group_posts)
    assert db.match.open_request_for_client(OWNER, empty) in (None, False, [], {})
    assert _mentions_three_criteria(h.texts(out)), h.texts(out)
    # guard: a client with criteria still posts (the gate is not "always off")
    good = h.client(name="Hoa", bedrooms=2, district="Sơn Trà")
    out2 = h.tap(OWNER, f"client:broadcast:{good}")
    assert [e for e in out2 if e.get("chat_id") == -100555], h.texts(out2)

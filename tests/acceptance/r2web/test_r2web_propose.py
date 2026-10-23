"""R2WEB acceptance: the web propose screen uses the client's full criteria,
the same set as the bot (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  9547929 (R2) "Not done": the propose on web passes only single fields.
  webapp/api.py:823-833 (get_propose) and 1001-1010 (submit_propose) build
    the client from budget_min, budget_max, bedrooms, district,
    property_type only (db/match.py:564-575 get_propose_request).
  owner 18/10 (memory feedback-bot-web-parity): bot = web, one shared rule.
  XB1 spec docs/design/xbroker-v1-spec-2026-10-21.md section 1 already
    covers accepted lists, ward and pet on the propose screen with 8 strict
    xfail tests in tests/test_xbroker_one_source.py; this file adds the cases
    those tests do not reach (excluded areas, studio-or-1PN, refusal with no
    write, payload and page). spec = _spec_r2web.md section 4.
"""
import pytest

import db
from r2w_harness import RESPONDER, Harness, render_page

@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_excluded_area_is_hidden_on_web_like_on_bot(h):
    keep = h.listing(district="Hải Châu")
    out = h.listing(district="Sơn Trà")
    rid, _ = h.request(bedrooms=2, max_price=15_000_000,
                       excluded_areas=["Sơn Trà"])
    bot = h.bot_set(rid)
    assert bot == {keep}, bot                             # guard: shared rule works
    web, _ = h.web_set(rid)
    assert out not in web, web                            # api.py:825-831 drops excluded_areas
    assert web == bot, (web, bot)


def test_studio_or_one_bedroom_client_same_set_on_web_and_bot(h):
    studio = h.listing(property_type="studio", bedrooms=0)
    one = h.listing(bedrooms=1)
    two = h.listing(bedrooms=2)
    rid, _ = h.request(accepted_bedrooms=["studio", 1], max_price=15_000_000)
    bot = h.bot_set(rid)
    assert {studio, one} <= bot and two not in bot, bot   # guard
    web, _ = h.web_set(rid)
    assert web == bot, (web, bot)


def test_area_list_client_same_set_on_web_and_bot(h):
    a = h.listing(district="Hải Châu")
    b = h.listing(district="Thanh Khê")
    c = h.listing(district="Sơn Trà")
    rid, _ = h.request(accepted_bedrooms=[2, 3],
                       accepted_areas=["Hải Châu", "Thanh Khê"],
                       max_price=15_000_000)
    bot = h.bot_set(rid)
    assert bot == {a, b} and c not in bot, bot
    web, _ = h.web_set(rid)
    assert web == bot, (web, bot)


def test_submit_refuses_excluded_listing_and_writes_nothing(h):
    keep = h.listing(district="Hải Châu")
    out = h.listing(district="Sơn Trà")
    rid, _ = h.request(bedrooms=2, max_price=15_000_000,
                       excluded_areas=["Sơn Trà"])
    h.hold(rid)
    status, body = h.web("POST", f"/api/propose/{rid}", {"listing_ids": [out]})
    # api.py:1001-1016 recomputes with single fields, so Sơn Trà passes today.
    assert status == 422, (status, body)
    saved = db.get_propose_response(rid, RESPONDER)
    assert not (saved and saved.get("listing_ids")), saved
    # guard: the allowed listing still goes through
    st2, b2 = h.web("POST", f"/api/propose/{rid}", {"listing_ids": [keep]})
    assert st2 == 200 and b2.get("submitted_ids") == [keep], (st2, b2)


def test_submit_mixed_keeps_only_the_listings_in_criteria(h):
    keep = h.listing(property_type="studio", bedrooms=0)
    out = h.listing(bedrooms=2)
    rid, _ = h.request(accepted_bedrooms=["studio", 1], max_price=15_000_000)
    h.hold(rid)
    status, body = h.web("POST", f"/api/propose/{rid}",
                         {"listing_ids": [keep, out]})
    assert status == 200, body
    assert body.get("submitted_ids") == [keep], body
    saved = db.get_propose_response(rid, RESPONDER)
    assert saved and saved.get("listing_ids") == [keep], saved


def test_propose_payload_carries_the_lists(h):
    h.listing(district="Hải Châu")
    rid, cid = h.request(accepted_bedrooms=["studio", 1, 2],
                         accepted_areas=["Hải Châu", "Liên Chiểu"],
                         excluded_areas=["Sơn Trà"], max_price=15_000_000)
    _, view = h.web_set(rid)
    rq = (view.get("request") or {}).get("requirements") or {}
    client = db.get_client(cid)
    for key in ("accepted_bedrooms", "accepted_areas", "excluded_areas"):
        assert key in rq, (key, rq)                       # api.py:825-831
        assert [str(x) for x in rq[key]] == [str(x) for x in client[key]], (key, rq[key])
    assert rq.get("budget_max") == 15_000_000


def test_propose_page_shows_every_area_choice_and_the_exclusion(h, tmp_path):
    h.listing(district="Hải Châu")
    rid, _ = h.request(accepted_bedrooms=[2],
                       accepted_areas=["Hải Châu", "Liên Chiểu"],
                       excluded_areas=["Ngũ Hành Sơn"], max_price=15_000_000)
    _, view = h.web_set(rid)
    page = render_page(tmp_path, "/xbroker/:id", {"id": rid}, {"propose": view})
    assert not page.get("error"), page.get("error")
    html = page["html"]
    # pages-more.js:60-70 needTags reads single fields only; no listing in
    # Liên Chiểu or Ngũ Hành Sơn exists, so only the criteria chips can print them.
    assert "Liên Chiểu" in html, html[:800]
    assert "Ngũ Hành Sơn" in html, html[:800]


def test_ward_exclusion_web_equals_bot(h):
    a = h.listing(district="Sơn Trà", ward="An Hải Bắc")
    b = h.listing(district="Sơn Trà", ward="Mân Thái")
    rid, _ = h.request(bedrooms=2, district="Sơn Trà", max_price=15_000_000,
                       excluded_areas=[{"ward": "Mân Thái"}])
    bot = h.bot_set(rid)
    assert bot == {a}, bot                                # guard: db/matching.py:216-226
    web, _ = h.web_set(rid)
    assert b not in web, web
    assert web == bot, (web, bot)

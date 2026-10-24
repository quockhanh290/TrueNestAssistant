"""WARDFORM acceptance, bot = web: a ward chosen on the web form or typed on
the bot is stored the same way, survives a bot requirement edit, is shown
with the same label, and drives the same matches on both sides
(gate round 0, rule G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 18/10 (memory feedback-bot-web-parity): bot = web, one shared rule.
  owner 18/10 (memory project-ward-decisions-18-10): match when either the
    old district or the new ward matches (locations.areas_match).
  owner 21/10 (memory project-xbroker-v1-decisions-21-10): a ward alone is
    enough in place of a district; district first, ward after.
  measured on 2d7f582:
    feat_clients.py:613-621 guided step "req" keeps only parse_query, which
      turns "An Hải" into district Sơn Trà and drops the ward;
    db/client_rules.py:150-158 merge_requirements has no ward, and
      db/clients.py update_client(requirements=...) then writes ward = None,
      so a bot requirement edit erases a ward the web stored;
    feat_clients.py:138 and :1065 print the district only;
    db/matching.py _passes_hard uses locations.areas_match(listing, client).
  spec = _spec_wardform.md sections 4.1, 4.4.
"""
import pytest

import db
from wf_harness import BOT_BROKER, WEB_BROKER, Harness


ROW_KEYS = ("district", "ward", "bedrooms", "budget_max")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _row(cid):
    c = db.get_client(cid)
    return {k: c.get(k) for k in ROW_KEYS}


def _bot_guided_add(h, uid, name, req_text):
    state = {"adding_client": {"step": "req", "name": name, "phone": ""}}
    h.bot(uid, text=req_text, user_data=state)
    h.bot(uid, callback="clientadd:urg:normal", user_data=state)
    clients = [c for c in db.list_clients(uid, limit=1000) if c.get("name") == name]
    assert len(clients) == 1, "bot guided add did not save one client"
    return clients[0]["id"]


def test_ward_only_client_typed_on_bot_matches_like_the_web_form_client(h):
    # Hòa Khánh (new ward) covers old Liên Chiểu and Hòa Vang (data/locations.json).
    lc_only = h.listing(BOT_BROKER, district="Liên Chiểu")
    hk_ward = h.listing(BOT_BROKER, ward="Hòa Khánh")
    hai_chau = h.listing(BOT_BROKER, district="Hải Châu")
    bot_cid = _bot_guided_add(h, BOT_BROKER, "Chị Thu", "2PN Hòa Khánh")
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Thảo", "ward": "Hòa Khánh", "bedrooms": 2},
                         uid=BOT_BROKER)
    assert status in (200, 201), body
    web_cid = body["id"]
    assert _row(bot_cid) == _row(web_cid)
    bot_ids = h.bot_match_ids(BOT_BROKER, bot_cid)
    web_ids, _ = h.web_match_ids(web_cid, uid=BOT_BROKER)
    assert bot_ids == web_ids
    assert {lc_only, hk_ward} <= bot_ids
    assert hai_chau not in bot_ids


def test_listing_side_skips_the_ward_client_outside_its_area_bot_equals_web(h):
    hai_chau = h.listing(BOT_BROKER, district="Hải Châu")
    lien_chieu = h.listing(BOT_BROKER, district="Liên Chiểu")
    cid = _bot_guided_add(h, BOT_BROKER, "Chị Ngân", "2PN Hòa Khánh")
    from db import matching

    def both(lid):
        bot_ids = {it["client"]["id"] for it in
                   matching.listing_clients(BOT_BROKER, db.get_listing(lid))["items"]}
        status, payload = h.web("GET", f"/api/listing/{lid}/clients", uid=BOT_BROKER)
        assert status == 200, payload
        assert {it["id"] for it in payload.get("items", [])} == bot_ids
        return bot_ids

    assert cid in both(lien_chieu)
    assert cid not in both(hai_chau)


def test_bot_guided_add_keeps_the_typed_ward_like_the_web_form(h):
    bot_cid = _bot_guided_add(h, BOT_BROKER, "Chị Lan", "2PN An Hải dưới 15tr")
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Lan", "district": "Sơn Trà", "ward": "An Hải",
                          "bedrooms": 2, "budget_max": 15_000_000}, uid=WEB_BROKER)
    assert status in (200, 201), body
    assert _row(bot_cid) == _row(body["id"]) == {
        "district": "Sơn Trà", "ward": "An Hải", "bedrooms": 2, "budget_max": 15_000_000}


def test_bot_requirement_edit_keeps_the_ward_the_web_stored(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Anh Phúc", "district": "Sơn Trà", "ward": "An Hải",
                          "bedrooms": 2}, uid=BOT_BROKER)
    assert status in (200, 201), body
    cid = body["id"]
    h.bot(BOT_BROKER, text="1PN",
          user_data={"editing_client": {"client_id": cid, "field": "requirements"}})
    row = _row(cid)
    assert row["bedrooms"] == 1
    assert (row["district"], row["ward"]) == ("Sơn Trà", "An Hải")
    # A new area typed on the bot replaces both levels.
    h.bot(BOT_BROKER, text="Hải Châu",
          user_data={"editing_client": {"client_id": cid, "field": "requirements"}})
    row = _row(cid)
    assert row["district"] == "Hải Châu" and row["ward"] in (None, "", "Hải Châu")


def test_bot_detail_shows_the_same_area_label_as_the_web(h):
    status, body = h.web("POST", "/api/clients",
                         {"name": "Chị Vy", "district": "Sơn Trà", "ward": "An Hải"},
                         uid=BOT_BROKER)
    assert status in (200, 201), body
    cid = body["id"]
    label = h.web_client(cid, uid=BOT_BROKER).get("area_label")
    assert label == "Sơn Trà · P. An Hải"
    outbox = h.bot(BOT_BROKER, callback=f"client:{cid}:0:a:a")
    text = "\n".join(m.get("text") or "" for m in outbox)
    assert label in text, text

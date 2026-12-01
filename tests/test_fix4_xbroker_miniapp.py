"""FIX4-1 (Khanh 30/11): BOT = MINI APP for the cross-broker "rented" question.
The bot tells A "Em đã hỏi MG chủ căn xác nhận ạ..." (db/xbroker_rent.py report_rented); the mini app v3 must show
the same sentence on both screens that can trigger it: Kết quả buổi xem (closed) and Ghi giao dịch."""
import pathlib
import sys

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import db  # noqa: E402
from webapp import api_clients_deals as api_deals  # noqa: E402
from deal30_harness import OTHER, OWNER, at, h, truenest_renter  # noqa: E402,F401

V3 = pathlib.Path(__file__).resolve().parent.parent / "webapp" / "static" / "v3"
# db/xbroker_rent.py:116 (the bot's sentence, shown to A)
ASKED = "Em đã hỏi MG chủ căn xác nhận ạ, căn chỉ đổi sang đã thuê khi họ đồng ý."


def test_outcome_post_returns_the_bots_sentence_for_another_brokers_listing(h):
    lid = h.listing(uid=OTHER, building_name="Toà Của MG Khác")
    a = truenest_renter(h, [lid], viewing_at=at(10, 0), tg=88002001, name="Khách X")
    # The HTTP gate (webapp/server.py OWNED_BODY_KEYS) 404s a listing_id of another broker, so the handler is called directly.
    body, status = api_deals.viewing_outcome_api(OWNER, a["viewing_id"], {"listing_id": lid, "outcome": "closed"})
    assert status == 200, body
    assert body["owner_asked_text"] == ASKED
    # another outcome (not closed) never says the owner was asked
    lid2 = h.listing(uid=OTHER, building_name="Toà Hai")
    b = truenest_renter(h, [lid2], viewing_at=at(11, 0), tg=88002002, name="Khách Y")
    body, status = api_deals.viewing_outcome_api(OWNER, b["viewing_id"], {"listing_id": lid2, "outcome": "considering"})
    assert status == 200 and not body.get("owner_asked_text")


def test_outcome_post_for_own_listing_has_no_question(h):
    lid = h.listing(uid=OWNER, building_name="Toà Của Tôi")
    a = truenest_renter(h, [lid], viewing_at=at(10, 0), tg=88002003, name="Khách Z")
    status, body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lid, "outcome": "closed"})
    assert status == 200 and not body.get("owner_asked_text")


# db/gate.py:398 usable_listing: record_deal only accepts the broker's own listing, so a deal never asks another owner today;
# the field is still passed through (null here) so the app and the bot read one result.
def test_deal_post_for_own_listing_has_null_field(h):
    lid = h.listing(uid=OWNER, building_name="Toà Của Tôi")
    cid = h.client(name="Khách Deal 2")
    status, body = h.web("POST", "/api/deals", {"client_id": cid, "listing_id": lid, "commission_amount": 5_000_000})
    assert status in (200, 201), body
    assert body["owner_asked_text"] is None


@pytest.mark.parametrize("name", ["pages-viewing-outcome.js", "pages-forms-more.js"])
def test_v3_screens_show_owner_asked_text_without_own_fetch(name):
    src = (V3 / name).read_text(encoding="utf-8")
    assert "owner_asked_text" in src and "data-owner-asked" in src
    assert "fetch(" not in src                       # CLAUDE.md rule 8: only api.js calls the network
    import re
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src)   # colors only through tokens

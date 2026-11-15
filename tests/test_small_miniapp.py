"""SMALL-MINIAPP r3: O5, O4, S7, S10 and S11 through real product paths."""
import os
import re
import subprocess
from pathlib import Path

import pytest

from core import config
import db
from parity_helpers import web_call
from webapp import api


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"
BROKER = 930301


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    path = tmp_path / "miniapp-r3.db"
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db()
    monkeypatch.setattr(config, "BOT_USERNAME", "truenest_test_bot")


def test_o5_today_onboarding_is_a_minimal_envelope_and_registered_user_gets_dashboard():
    status, body = web_call("GET", "/api/today", None, 930399)
    assert status == 200
    # webapp/api.py:get_today:1311-1316 — unregistered users receive only onboarding data.
    assert body == {"registered": False, "bot_link": "https://t.me/truenest_test_bot"}
    assert not any(key in body for key in ("viewings", "followups", "today_items", "counts"))

    db.get_or_create_broker(BROKER, "broker-r3", "Broker R3")
    status, registered = web_call("GET", "/api/today", None, BROKER)
    assert status == 200
    # webapp/api.py:get_today:1317-1329 — registered users continue to the dashboard payload.
    assert registered["registered"] is True
    assert "counts" in registered and "today_items" in registered


def test_o5_hub_opens_the_bot_link_for_the_onboarding_branch():
    hub = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    # pages-hub.js:57-64 — the onboarding button is wired to the platform opener.
    assert "r[1].registered === false" in hub
    assert "data-open-bot=\"' + esc(r[1].bot_link || '') + '\"" in hub
    assert "PF.openTelegramLink(b.getAttribute('data-open-bot'))" in hub


def test_o4_deleted_listings_do_not_count_as_inventory_for_hub_empty_action():
    db.get_or_create_broker(BROKER, "broker-r3", "Broker R3")
    deleted = db.create_listing(BROKER, status="deleted", parsed={"price_vnd": 12_000_000})
    assert deleted
    status, body = web_call("GET", "/api/today", None, BROKER)
    assert status == 200
    # webapp/api.py:get_today:1383-1384 — counts.listings excludes deleted listings.
    assert body["counts"]["listings"] == 0

    hub = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    # pages-hub.js:17-19 — zero inventory is the condition for the first-listing action.
    branch = hub.split("function todayRows", 1)[1].split("function navRows", 1)[0]
    assert "!Number((d.counts || {}).listings)" in branch
    assert "Thêm căn đầu tiên" in branch

    db.create_listing(BROKER, status="submitted", parsed={"price_vnd": 13_000_000})
    _, with_real_listing = web_call("GET", "/api/today", None, BROKER)
    assert with_real_listing["counts"]["listings"] == 1


def test_s7_bot_and_web_show_the_same_two_no_match_actions():
    from broker_clients import feat_clients

    client = {"name": "Lan", "requirements": {}}
    _, markup = feat_clients._nomatch_content(BROKER, 77, client, "Bạn")
    bot_labels = [button.text for row in markup.inline_keyboard for button in row]
    page = (V2 / "pages-more.js").read_text(encoding="utf-8")
    # feat_clients.py:1574-1579 and pages-more.js:192-194 — parity labels for no-match actions.
    expected = ["Nới tiêu chí", "Xem tất cả căn còn trống"]
    assert [label for label in bot_labels if label in expected] == expected
    assert all(label in page for label in expected)


def test_s10_listing_title_fallback_and_send_route_have_no_building_hint():
    ui = (V2 / "ui2.js").read_text(encoding="utf-8")
    # webapp/static/v2/ui2.js:613-617 — fallback combines bedrooms, area and price.
    title_body = ui.split("function listingTitle", 1)[1].split("function listingStatus", 1)[0]
    assert "l.bedroom_label" in title_body and "l.ward" in title_body and "l.district" in title_body
    assert "fmtPrice(l.price_vnd)" in title_body

    db.get_or_create_broker(BROKER, "broker-r3", "Broker R3")
    db.update_broker(BROKER, tier="pro")
    db.create_listing(BROKER, status="submitted", parsed={
        "bedrooms": 2, "district": "Sơn Trà", "price_vnd": 12_000_000,
    }, photo_file_ids=["photo"])
    body, status = api.send_listings(BROKER)
    assert status == 200
    assert body["items"][0]["title"]
    # webapp/api.py:885-888 — title is filled from the item and building_hint is absent.
    assert "building_hint" not in body["items"][0]


def test_s11_listing_detail_reaches_post_in_one_tap_and_ready_posts_in_two_from_hub():
    listings = (V2 / "pages-listings.js").read_text(encoding="utf-8")
    nav = (ROOT / "docs/design/navigation-2026-10-17.md").read_text(encoding="utf-8")
    # pages-listings.js:432 and navigation doc:125-129 — detail has a direct post action.
    assert 'href="/v2/listings/\' + id + \'/post"' in listings
    assert ("label:'Bài đăng'" in listings or "<span>Bài đăng</span>" in listings
            or "<b>Bài đăng</b>" in listings)
    # navigation doc:154 — the ready-post card opens the same post route.
    assert "/v2/tools/marketing" in nav and "/v2/listings/<id>/post" in nav
    assert "data-go=\"/listings/" in listings

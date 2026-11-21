"""W2-SHARE: duplicate-card identity and prepared Telegram shares."""
import json
import re
import sys
from pathlib import Path

import pytest

from core import config
import db
from webapp import api, share
import share_html_helpers as H
from parity_helpers import web_call


BROKER = 992602


def _dist_cards(html, label):
    """Cards that carry the distinguishing floor line (label + a number)."""
    return [t for t in H.card_texts(html)
            if re.search(re.escape(label) + r"\W{0,3}\d+", t)]


def _setup(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "w2-share.sqlite"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example")
    db.init_db()
    db.get_or_create_broker(BROKER, "w2", "W2")
    db.update_broker(BROKER, tier="pro")
    ids = []
    for floor, direction, furnishing in ((3, "east", "full"), (8, "west", "full"), (12, "south", "full")):
        ids.append(db.create_listing(BROKER, status="submitted", parsed={
            "building_name": "Same Tower", "district": "Sơn Trà",
            "bedrooms": 2, "price_vnd": 15000000, "area_m2": 70,
            "floor_number": floor, "balcony_direction": direction,
            "furnishing": furnishing,
        }, photos=[{"id": "photo-1", "web_url": "https://cdn.example/photo.jpg"}]))
    return ids, db.create_share_page(BROKER, ids)


def test_r2_duplicate_cards_have_one_translated_distinguishing_line(monkeypatch, tmp_path):
    ids, token = _setup(monkeypatch, tmp_path)
    for lang, label in (("vi", "Tầng"), ("en", "Floor"), ("ko", "층"), ("zh", "楼层"), ("ru", "Этаж")):
        html, status = share.render_share_page(token, requested_lang=lang)
        assert status == 200
        assert len(H.card_texts(html)) == 3
        assert len(_dist_cards(html, label)) == 3  # each card says its own floor
        floors = [re.search(re.escape(label) + r"\W{0,3}(\d+)", t).group(1) for t in H.card_texts(html)]
        assert floors == ["3", "8", "12"]
        assert html.count(label) >= 3  # webapp/share_text.py:dist_floor
    other = db.create_listing(BROKER, status="submitted", parsed={
        "building_name": "Other Tower", "district": "Hải Châu", "bedrooms": 1,
        "price_vnd": 9000000, "area_m2": 40, "floor_number": 5})
    mixed = db.create_share_page(BROKER, [ids[0], other])
    html, status = share.render_share_page(mixed)
    assert status == 200
    assert len(H.card_texts(html)) == 2
    assert _dist_cards(html, "Tầng") == []  # R2: unique cards keep their existing layout.


def test_prepare_share_uses_owner_and_returns_prepared_id(monkeypatch, tmp_path):
    ids, _ = _setup(monkeypatch, tmp_path)
    calls = []

    def fake_bot(method, payload):
        calls.append((method, payload))
        return {"id": "prepared-1", "expiration_date": 1890000000}, None

    monkeypatch.setattr(api, "_telegram_api", fake_bot)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    result, status = api.prepare_share(BROKER, [ids[0]])
    assert status == 200
    assert result["id"] == "prepared-1"
    assert calls[0][0] == "savePreparedInlineMessage"  # docs/design/api-coverage-2026-10-17.md:R5
    payload = calls[0][1]
    assert payload["user_id"] == BROKER
    assert payload["result"]["reply_markup"]["inline_keyboard"][0][0]["url"].endswith(result["token"])


def test_prepare_share_rejects_another_brokers_listing(monkeypatch, tmp_path):
    ids, _ = _setup(monkeypatch, tmp_path)
    db.get_or_create_broker(992603, "other", "Other")
    foreign = db.create_listing(992603, status="submitted", parsed={"building_name": "Other"})
    monkeypatch.setattr(api, "_telegram_api", lambda *args: pytest.fail("Telegram must not be called"))
    result, status = api.prepare_share(BROKER, [foreign])
    assert status == 400 or status == 404
    assert result["error"] in {"not_found", "tier_required", "bad_listing"}


def _prepared_world(monkeypatch, tmp_path):
    ids, _existing = _setup(monkeypatch, tmp_path)
    client_id = db.create_client(BROKER, name="John Smith", status="new")
    monkeypatch.setattr(api, "_telegram_api", lambda *_: (
        {"id": "prepared-send", "expiration_date": 1890000000}, None))
    webapp_dir = str(Path(__file__).resolve().parents[1] / "webapp")
    if webapp_dir not in sys.path:
        sys.path.insert(0, webapp_dir)
    import server
    monkeypatch.setattr(server.api, "_telegram_api", lambda *_: (
        {"id": "prepared-send", "expiration_date": 1890000000}, None))
    return ids[0], client_id


def _prepare_through_route(listing_id, client_id):
    status, body = web_call("POST", "/api/share/prepare", {
        "listing_ids": [listing_id], "client_id": client_id,
    }, BROKER)
    assert status == 200, body
    return body


def test_prepared_share_is_pending_until_confirm_then_counts_once(monkeypatch, tmp_path):
    listing_id, client_id = _prepared_world(monkeypatch, tmp_path)
    before = db.listing_rules.listing_activity(BROKER, listing_id)["sent_count"]

    prepared = _prepare_through_route(listing_id, client_id)
    assert db.listing_rules.listing_activity(BROKER, listing_id)["sent_count"] == before
    assert db.get_client(client_id)["sent_listings"] == []
    assert prepared["token"] not in {row["token"] for row in db.list_share_pages(BROKER)}

    first_status, first = web_call(
        "POST", f"/api/share/{prepared['token']}/confirm", {}, BROKER)
    second_status, second = web_call(
        "POST", f"/api/share/{prepared['token']}/confirm", {}, BROKER)
    assert (first_status, first["confirmed"], first["changed"]) == (200, True, True)
    assert (second_status, second["confirmed"], second["changed"]) == (200, True, False)
    assert db.listing_rules.listing_activity(BROKER, listing_id)["sent_count"] == before + 1
    assert [row["id"] for row in db.get_client(client_id)["sent_listings"]] == [listing_id]


def test_another_broker_cannot_confirm_prepared_share(monkeypatch, tmp_path):
    listing_id, client_id = _prepared_world(monkeypatch, tmp_path)
    prepared = _prepare_through_route(listing_id, client_id)
    other = BROKER + 1
    db.get_or_create_broker(other, "other", "Other")

    status, body = web_call(
        "POST", f"/api/share/{prepared['token']}/confirm", {}, other)
    assert (status, body["error"]) == (404, "not_found")
    assert db.get_client(client_id)["sent_listings"] == []


def test_prepared_pending_contract_detects_product_mutation(monkeypatch, tmp_path):
    listing_id, client_id = _prepared_world(monkeypatch, tmp_path)
    import db.share as share_rules
    monkeypatch.setattr(share_rules, "mark_share_page_prepared",
                        lambda *_args, **_kwargs: False)
    before = db.listing_rules.listing_activity(BROKER, listing_id)["sent_count"]
    with pytest.raises(AssertionError):
        _prepare_through_route(listing_id, client_id)
        assert db.listing_rules.listing_activity(BROKER, listing_id)["sent_count"] == before


def test_r2_contract_detects_product_mutation(monkeypatch, tmp_path):
    """In-process mutant proof: removing the product distinction makes this red."""
    ids, token = _setup(monkeypatch, tmp_path)
    original = share._add_distinguishing_lines
    monkeypatch.setattr(share, "_add_distinguishing_lines", lambda facts, lang="vi": facts)
    html, status = share.render_share_page(token)
    assert status == 200
    with pytest.raises(AssertionError):
        assert len(_dist_cards(html, "Tầng")) == 3
    monkeypatch.setattr(share, "_add_distinguishing_lines", original)

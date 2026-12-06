"""06/12: pin the public key set of /api/kho and /api/kho/<id> (no field_sources / rep / marks / broker ids),
robots.txt and the /kho terms line."""
from test_api import web, seed  # noqa: F401
from kho_public_harness import db  # noqa: F401

CARD_KEYS_OK = {"id", "price_vnd", "copies", "broker_count", "quality", "broker", "photos_count", "thumb", "photo_count",
                "other_prices", "price_counts", "suspect_prices", "updated_at", "district", "ward", "property_type",
                "bedrooms", "bathrooms", "area_m2", "floor_number", "furnishing", "available_from", "min_lease_months",
                "deposit_months", "pet_policy", "management_fee", "electricity_price", "water_price", "balcony_direction",
                "view", "lease_type", "pay_months", "foreigner_ok", "ev_policy", "property_subtype", "house_floors",
                "amenities", "highlights", "electricity_unit", "water_unit"}
FORBIDDEN = {"quality", "other_prices", "field_sources", "rep", "marks", "sources", "broker_id", "listing_id", "primary_phone", "phone", "info"}


def test_public_keys_are_pinned(web, db):
    seed(db)
    _, lst, _ = web.get("/api/kho")
    card = lst["items"][0]
    _, detail, _ = web.get("/api/kho/h2")
    print("CARD KEYS", sorted(card)); print("DETAIL KEYS", sorted(detail))
    for obj in (card, detail):
        assert not (set(obj) & FORBIDDEN), set(obj) & FORBIDDEN
    assert set(card) <= CARD_KEYS_OK, set(card) - CARD_KEYS_OK
    assert set(detail) <= CARD_KEYS_OK | {"photos", "description", "map", "market", "start_code", "moved_from"}, \
        set(detail) - (CARD_KEYS_OK | {"photos", "description", "map", "market", "start_code", "moved_from"})
    for p in detail["photos"]:
        assert set(p) <= {"ref", "web_url"}, p


def test_robots_and_terms(web, db):
    status, body, headers = web.get("/robots.txt")
    assert status == 200 and "text/plain" in headers["content-type"]
    assert "Disallow: /api/" in body and "Disallow: /media/" in body and "ai-train=no, ai-input=no" in body
    _, html, _ = web.get("/kho")
    assert "Không dùng chương trình tự động" in html
    _, html, _ = web.get("/kho?lang=en")
    assert "Copying content, photos or prices with automated tools" in html

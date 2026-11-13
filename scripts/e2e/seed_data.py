"""Seed data: số liệu căn là hằng số của kịch bản, còn chữ tin và ảnh của từng căn là tin + ảnh RID thật
(rid_data: chỉ số cố định, ảnh có dhash khác nhau, không còn một ảnh phẳng dùng chung)."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import _layout  # noqa: E402,F401
import os
import sqlite3

import locations


def load_seed(db, broker_id=880001, *, tier="pro", tier_expires_at=None,
              trial_ends_at=None, listing_count=None):
    """Create a broker profile and deterministic listings for one scenario.

    The defaults deliberately preserve the historical 880001 Pro fixture.
    ``listing_count`` opts N/E scenarios into an exact number of existing
    submitted listings; when omitted the legacy family-sized fixture remains.
    """
    district = locations.OLD_DISTRICTS[0]
    db.init_db()
    db.get_or_create_broker(broker_id, "sim-broker", "Sim Broker")
    db.update_broker(broker_id, tier=tier,
                     tier_expires_at=tier_expires_at,
                     trial_ends_at=trial_ends_at,
                     pronoun=bytes((97, 110, 104)).decode())
    db.set_broker_phone(broker_id, "0900000000")
    import photos
    from scripts.e2e import rid_data
    photo_cache = {}

    def seed_photo(i):
        """Ảnh thật RID thứ i, lưu vào kho ảnh (mỗi căn một ảnh khác nhau); lỗi lưu thì bỏ ảnh như trước."""
        if i not in photo_cache:
            try:
                stored = photos.store_photo_bytes(rid_data.photo(f"seed-{i}"), "image/jpeg")
                photo_cache[i] = stored[0] if stored else None
            except Exception:
                photo_cache[i] = None
        return photo_cache[i]
    listings = []
    expanded = os.environ.get("E2E_FAMILY") in {"E", "S", "R", "V"}
    legacy_statuses = (["submitted"] * 10 + ["uncertain"] * 2
                       + ["rented", "deleted", "active"]
                       if expanded else ["submitted"] * 3)
    legacy_prices = ([12_000_000, 12_000_000, 12_000_000, 9_000_000, 15_000_000,
                      10_000_000, 11_000_000, 13_000_000, 8_000_000, 14_000_000,
                      12_000_000, 12_000_000, 12_000_000, 7_000_000, 16_000_000]
                     if expanded else [12_000_000, 12_000_000, 9_000_000])
    if listing_count is None:
        statuses, prices = legacy_statuses, legacy_prices
    else:
        if listing_count < 0:
            raise ValueError("listing_count must be non-negative")
        statuses = ["submitted"] * listing_count
        prices = [legacy_prices[i % len(legacy_prices)]
                  for i in range(listing_count)]
    for i, (price, status) in enumerate(zip(prices, statuses), 1):
        listing_id = db.create_listing(
            broker_id, status=status, photo_file_ids=[f"sim-photo-{i}"],
            raw_text=rid_data.text(i),
            parsed={"district": district, "bedrooms": 2.0,
                    "price_vnd": price, "building_name": f"SIM-TOWER-{i if i <= 3 else (i % 5) or 5}",
                    "area_m2": 60.0, "furnishing": "full", "primary_phone": "0900000000"}, missing_fields=[])
        photo = seed_photo(i)
        if photo:
            db.add_photo_url(listing_id, photo)
        listings.append(listing_id)
    client = db.create_client(
        broker_id, name="Synthetic Client", status="new",
        requirements_raw="Synthetic requirements",
        requirements={"bedrooms": 2.0, "district": district,
                       "max_price": 13_000_000})
    k1 = db.create_client(broker_id, name="Khách Thử 01", status="new",
                          requirements_raw="Synthetic K1", requirements={"bedrooms": 2.0, "district": district, "max_price": 13_000_000})
    k2 = db.create_client(broker_id, name="Khách Thử 02", status="new",
                          requirements_raw="Synthetic K2", requirements={"bedrooms": 2.0, "district": district, "max_price": 13_000_000})
    k3 = db.create_client(broker_id, name="Khách Thử 03", status="new",
                          requirements_raw="Synthetic K3", requirements={})
    groups = {status: [listing_id for listing_id, item_status
                       in zip(listings, statuses) if item_status == status]
              for status in ("submitted", "uncertain", "rented", "deleted", "active")}
    groups["same_building_price"] = listings[:min(3 if expanded else 2,
                                                   len(listings))]
    return {"broker_id": broker_id, "listings": listings, "client": client,
            "clients": {"K1": k1, "K2": k2, "K3": k3},
            "groups": groups,
            "district": district}


def snapshot(path):
    with sqlite3.connect(path) as conn:
        tables = ("brokers", "tg_listings", "clients", "viewings", "deals",
                  "outbox_notifications", "match_requests")
        return {t: conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?", (t,)
        ).fetchone()[0] and conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in tables}

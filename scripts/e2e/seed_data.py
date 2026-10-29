"""Synthetic-only seed data. No RentInDanang post text is stored here."""
import os
import sqlite3
from io import BytesIO

import locations


def load_seed(db, broker_id=880001):
    district = locations.OLD_DISTRICTS[0]
    db.init_db()
    db.get_or_create_broker(broker_id, "sim-broker", "Sim Broker")
    db.update_broker(broker_id, tier="pro", pronoun=bytes((97, 110, 104)).decode())
    db.set_broker_phone(broker_id, "0900000000")
    import photos
    try:
        from PIL import Image
        image = Image.new("RGB", (1080, 1440), (220, 230, 240))
        buf = BytesIO(); image.save(buf, format="JPEG", quality=92)
        stored = photos.store_photo_bytes(buf.getvalue(), "image/jpeg")
        photo = stored[0] if stored else None
    except Exception:
        photo = None
    listings = []
    expanded = os.environ.get("E2E_FAMILY") in {"E", "S", "R", "V"}
    statuses = (["submitted"] * 10 + ["uncertain"] * 2 + ["rented", "deleted", "active"] if expanded else ["submitted"] * 3)
    prices = ([12_000_000, 12_000_000, 12_000_000, 9_000_000, 15_000_000,
              10_000_000, 11_000_000, 13_000_000, 8_000_000, 14_000_000,
              12_000_000, 12_000_000, 12_000_000, 7_000_000, 16_000_000] if expanded else [12_000_000, 12_000_000, 9_000_000])
    for i, (price, status) in enumerate(zip(prices, statuses), 1):
        listing_id = db.create_listing(
            broker_id, status=status, photo_file_ids=[f"sim-photo-{i}"],
            raw_text=f"Synthetic listing {i}",
            parsed={"district": district, "bedrooms": 2.0,
                    "price_vnd": price, "building_name": f"SIM-TOWER-{i if i <= 3 else (i % 5) or 5}",
                    "area_m2": 60.0, "furnishing": "full", "primary_phone": "0900000000"}, missing_fields=[])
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
    return {"broker_id": broker_id, "listings": listings, "client": client,
            "clients": {"K1": k1, "K2": k2, "K3": k3},
            "groups": ({"submitted": listings[:10], "uncertain": listings[10:12],
                       "rented": [listings[12]], "deleted": [listings[13]],
                       "active": [listings[14]], "same_building_price": listings[:3]}
                       if expanded else {"submitted": listings, "uncertain": [], "rented": [], "deleted": [], "active": [], "same_building_price": listings[:2]}),
            "district": district}


def snapshot(path):
    with sqlite3.connect(path) as conn:
        tables = ("brokers", "tg_listings", "clients", "viewings", "deals",
                  "outbox_notifications", "match_requests")
        return {t: conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?", (t,)
        ).fetchone()[0] and conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in tables}

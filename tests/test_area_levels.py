"""WARD1: two-level Da Nang area storage and matching."""
import os
import sqlite3
import asyncio

import pytest

from core import config
import db
from geo import locations
from db import matching
from parity_helpers import bot_call, web_call


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    path = str(tmp_path / "ward1.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(701, "area", "Area")
    return path


def test_free_text_prioritises_former_danang_unit_over_quangnam_street_names(monkeypatch):
    # G2: the former Da Nang district wins the district, but its split name
    # must not be copied into the new ward.
    dong_giang = locations.guess_area("dong giang street, son tra")
    assert dong_giang["district"] == "Sơn Trà"
    assert dong_giang["ward"] not in ("Đông Giang", "Sơn Trà")
    assert locations.guess_area("can ho an hai, da nang") == {
        "district": "Sơn Trà", "ward": "An Hải"}
    nui_thanh = locations.guess_area("nui thanh street, hai chau")
    assert nui_thanh["district"] == "Hải Châu"
    assert nui_thanh["ward"] not in ("Núi Thành", "Hải Châu")
    monkeypatch.setattr(locations, "_whole_phrase", lambda *_: False)
    assert locations.guess_area("dong giang street, son tra")["ward"] is None


def test_free_text_ignores_river_and_hills_landmarks(monkeypatch):
    """Named landmarks do not override the Hoi An area stated in the text."""
    river = "pho co hoi an, om tron song thu bon"
    hills = "hoi an - ba na hills - hue"
    assert locations.guess_area(river)["ward"] == "Hội An"
    assert locations.guess_area(hills)["ward"] == "Hội An"
    assert locations.guess_area("xa Thu Bon")["ward"] == "Thu Bồn"
    assert locations.guess_area("Ba Na")["ward"] == "Bà Nà"

    # This mutation recreates the pre-fix result in process: before the
    # landmark-only exception existed, both longer unit names won this tier.
    findall = locations.re.findall
    monkeypatch.setattr(
        locations.re, "findall",
        lambda pattern, text: [] if any(landmark in pattern for landmark in
                                        ("song\\ thu\\ bon", "ba\\ na\\ hills"))
        else findall(pattern, text),
    )
    assert locations.guess_area(river)["ward"] == "Thu Bồn"
    assert locations.guess_area(hills)["ward"] == "Bà Nà"


def _listing(ward):
    return db.create_listing(701, parsed={"price_vnd": 10_000_000,
                             "bedrooms": 1, "ward": ward},
                             photo_file_ids=["p"], status="submitted")


def test_match_accepts_either_area_level_and_rejects_other_district(monkeypatch):
    # Red before WARD1: matching compared parsed.district and client.district
    # as exact strings, so a ward-only listing never matched the old district.
    lid = _listing("An Hải")
    client = db.create_client(701, name="A", requirements={"district": "Sơn Trà"})
    row = db.get_listing(lid)
    c = db.get_client(client)
    assert locations.areas_match(row["parsed"], c)
    assert matching.client_matches(701, c)["total"] == 1
    hai_chau = db.create_client(701, name="B", requirements={"district": "Hải Châu"})
    assert matching.client_matches(701, db.get_client(hai_chau))["total"] == 0
    monkeypatch.setattr(locations, "areas_match", lambda *_: False)
    assert matching.client_matches(701, c)["total"] == 0


@pytest.mark.real_init_db
def test_backfill_is_idempotent_and_preserves_typed_levels():
    # Red before WARD1: clients had no ward column and no migration filled it.
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("INSERT INTO clients (id, broker_id, name, district, ward, requirements_raw, status, urgency, notes, viewed_listings, sent_listings, client_choice, created_at, updated_at) VALUES (?, ?, ?, ?, ?, '', 'new', 'normal', '', '[]', '[]', '', 1, 1)",
                 ("cli:typed", 701, "T", "Sơn Trà", "An Hải"))
    conn.execute("INSERT INTO tg_listings (id, broker_id, raw_text, photo_file_ids, parsed, missing_fields, status, created_at, updated_at) VALUES (?, ?, '', '[]', ?, '[]', 'draft', 1, 1)",
                 ("tg:old", 701, '{"district": "An Hải"}'))
    conn.commit(); conn.close()
    db.init_db(); first = db.get_listing("tg:old")["parsed"]
    db.init_db(); second = db.get_listing("tg:old")["parsed"]
    typed = db.get_client("cli:typed")
    assert first == second and first["district"] == "An Hải" and first["ward"] == "An Hải"
    assert typed["district"] == "Sơn Trà" and typed["ward"] == "An Hải"


def test_bot_and_web_store_the_same_area_for_the_same_text(monkeypatch):
    """Real bot intake and HTTP API both route their fields through db writes."""
    # Red before WARD1: the bot parser stored an area guess in district while
    # the web endpoint had no shared two-level normalisation.
    from intake import feat_intake
    text = "can ho dong giang street, son tra, gia 10tr, 0905123456"
    real_sleep = asyncio.sleep
    monkeypatch.setattr(feat_intake.asyncio, "sleep", lambda *_: real_sleep(0))

    async def intake(update, ctx):
        await feat_intake._process_buffer(701, {"chat_id": 701,
            "texts": [text], "photos": ["photo"]}, ctx)

    asyncio.run(bot_call(intake, 701, text="go"))
    bot_row = db.list_broker_listings(701, limit=10)[0]["parsed"]
    status, parsed = web_call("POST", "/api/listings/parse", {"text": text}, 701)
    assert status == 200
    web_fields = dict(parsed["fields"], bedrooms=1, bathrooms=1,
                      property_type="apartment", furnishing="full",
                      available_from=__import__("datetime").date.today().isoformat(),
                      min_lease_months=1, deposit_months=1, pet_policy="ask",
                      photo_urls=["/media/" + "6" * 32 + ".jpg"])
    # Another broker: the same broker posting the same home twice is now a
    # duplicate question (409, DUPUPDATE), which is not what this test checks.
    db.get_or_create_broker(702, "area2", "Area2")
    status, created = web_call("POST", "/api/listings", {"fields": web_fields}, 702)
    assert status == 201, created
    web_row = db.get_listing(created["id"])["parsed"]
    assert {k: bot_row.get(k) for k in ("district", "ward")} == {
        k: web_row.get(k) for k in ("district", "ward")}

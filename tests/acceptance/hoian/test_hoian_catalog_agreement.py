"""HOIAN acceptance: the two location catalogs agree, in both directions.

Written by the gate (round 0, base f01dfb2). Codex must not edit this file (R21).
The reader (locations.guess_area, data/danang_locations.json + danang_ward_map.json
+ danang_ward_aliases.json) and the validator (db/validate.catalog_location,
data/locations.json) are reached through the two shared functions every bot and
web client write uses: feat_clients.parse_client_freetext (bot paste,
feat_clients.py:541-549, and web POST /api/clients/parse,
webapp/api_clients_deals.py:34-37) and db.create_client (bot :824-828, web :284-290).
The handler-level path is covered in test_hoian_bot_paste.py and test_hoian_web.py;
this file loops over every catalog phrase, which is too slow through HTTP.
"""
import json
import os

import pytest

import db
from broker_clients import feat_clients
from geo import locations
from hoian_harness import UID, PHONE, fold, fresh_db

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _reader_phrases():
    data = locations._load()
    phrases = [u["name"] for u in data["admin_units"]]
    phrases += list(data["legacy_districts"])
    with open(os.path.join(ROOT, "data", "danang_ward_map.json"), encoding="utf-8") as fh:
        for entry in json.load(fh):
            phrases += [o["name"] for o in entry.get("old_units", []) if o.get("name")]
    with open(os.path.join(ROOT, "data", "danang_ward_aliases.json"), encoding="utf-8") as fh:
        phrases += [a["alias"] for a in json.load(fh)]
    return sorted(set(phrases))


def _validator_names():
    with open(os.path.join(ROOT, "data", "locations.json"), encoding="utf-8") as fh:
        cat = json.load(fh)
    names = set()
    for dist in cat.get("districts", []):
        names.add(dist["name"])
        names.update(a["name"] for a in dist.get("areas", []))
    names.update(a["name"] for a in cat.get("new_wards_2025", []))
    for ward in cat.get("new_wards_2025", []):
        names.update(i["name"] for i in ward.get("absorbed", []))
    names.update(a["name"] for a in cat.get("non_ward_areas", []))
    return sorted(n for n in names if n)


def test_hoian_every_area_the_reader_returns_is_storable(fresh_db):
    phrases = _reader_phrases()
    assert len(phrases) >= 300, len(phrases)  # 94 units + 26 legacy + old units + aliases
    refused = []
    for i, place in enumerate(phrases):
        parsed = feat_clients.parse_client_freetext(f"Chị Lan {PHONE} cần thuê 2PN ở {place} dưới 10tr")
        req = parsed["requirements"]
        try:
            db.create_client(UID, name=f"K{i}", phone="", requirements_raw=parsed["requirements_raw"],
                             requirements=req, urgency="normal")
        except db.FieldError as exc:
            if ({exc.field} | {f.get("field") for f in exc.fields}) & {"district", "ward"}:
                refused.append((place, req.get("district"), req.get("ward"), exc.reason))
    # Measured on f01dfb2: 125 of 410 phrases, 76 distinct refused wards, 122 from
    # former Quảng Nam units and 3 from Hoàng Sa.
    assert refused == []  # PINNED: red on f01dfb2


def test_hoian_every_name_the_validator_accepts_is_placeable(fresh_db):
    names = _validator_names()
    assert len(names) >= 60, len(names)
    unit_map = locations._load()["unit_map"]
    unplaced = []
    for i, name in enumerate(names):
        try:
            cid = db.create_client(UID, name=f"V{i}", requirements={"ward": name})
        except db.FieldError:
            continue  # refusing is consistent; storing an unplaceable area is not
        row = db.get_client(cid)
        if not row.get("district") and fold(row.get("ward")) not in unit_map:
            unplaced.append((name, row.get("district"), row.get("ward")))
    # Measured on f01dfb2: An Thượng, Bạch Đằng (non_ward_areas with a district in
    # data/locations.json), Phước Mỹ, Phước Ninh (old wards absorbed in 2025).
    assert unplaced == []  # PINNED: red on f01dfb2

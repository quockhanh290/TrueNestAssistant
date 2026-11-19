"""Regression contract for every value emitted by the listing editor."""
import ast
import asyncio
import os
import re
import subprocess
import sys
import tempfile
import types
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from core import config
import db
import db.listing_rules as rules
from listings import feat_listings
from intake import parser as listing_parser
from listings.listing_codes import label
from parity_helpers import bot_call, web_call


ROOT = Path(__file__).resolve().parents[1]
PAGES = (ROOT / "webapp/static/v2/pages-forms.js").read_text(encoding="utf-8")


def _form_fields(function):
    start = PAGES.index("function " + function)
    end = PAGES.find("\n  function ", start + 1)
    return set(re.findall(r"name: '([^']+)'", PAGES[start:end]))


FORM_FIELDS = _form_fields("listingSections") | _form_fields("listingEditSections")
VALUES = {
    "price_vnd": 13_000_000, "property_type": "apartment", "bedrooms": 2,
    "bathrooms": 2, "area_m2": 55, "district": "Hải Châu", "ward": "Hải Châu",
    "building_name": "The One", "street": "Bạch Đằng", "furnishing": "full",
    "deposit_months": 2, "pet_policy": "allowed", "available_from": "2099-01-01",
    "primary_phone": "0905123456",
    # updated for R2b-1 (spec-r2b1.md 1.1): the form gained landlord_phone; spaced +84 input, stored as 0912345678
    "landlord_phone": "+84 912 345 678", "description": "Căn sáng", "management_fee": 500000,
    "electricity_price": 3500, "water_price": 15000, "unit_number": "A1203", "house_number": "Số 45",   # XT2: owner-only field
    "floor_number": 12, "alley_info": "Hẻm 4 m", "balcony_direction": "northeast",
    "view": ["river"], "house_floors": 3, "min_lease_months": 6,
    "lease_type": "long_term", "electricity_unit": "per_kwh", "water_unit": "per_m3",
    "foreigner_ok": "yes", "ev_policy": "allowed", "amenities": ["Gym"],
    "highlights": ["View sông"], "private_note": "Nội bộ",
}


@pytest.fixture
def listing_db(monkeypatch):
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "listing-edit.sqlite")
        monkeypatch.setattr(config, "DB_PATH", path)
        db.init_db()
        owner = 97601
        db.get_or_create_broker(owner, "owner", "Owner")
        yield owner


def _listing(owner):
    return db.create_listing(owner, status="submitted", photo_file_ids=["photo"], parsed={
        "price_vnd": 12_000_000, "primary_phone": "0905123456",
        "district": "Hải Châu", "property_type": "apartment",
    })


def _put(owner, listing_id, fields):
    return web_call("PUT", f"/api/listing/{listing_id}", {"fields": fields}, owner)


_PKG_DIRS = ("core", "tgkit", "ai", "geo", "media", "intake", "moderation", "listings",
             "broker_clients", "reminders", "account", "renter")


def _main_source(path):
    """ce44d60 predates the package layout: topic-folder files lived at the repo root and imported each other flat
    (import config, import write_core, from utils import ...). Read the old path and rewrite only those import
    lines to the package layout; the code under comparison is unchanged."""
    head, _, tail = path.partition("/")
    old_path = tail if head in _PKG_DIRS else path
    raw = subprocess.check_output(["git", "show", "ce44d60:" + old_path], cwd=ROOT, text=True, encoding="utf-8")
    home = {}
    for pkg in _PKG_DIRS:
        for f in (ROOT / pkg).glob("*.py"):
            if f.stem != "__init__" and not (ROOT / (f.stem + ".py")).exists():
                home.setdefault(f.stem, pkg)

    def fix(m):
        indent, kind, mod, rest = m.groups()
        if mod not in home or (kind == "import" and "," in rest):
            return m.group(0)
        if kind == "import":   # import X [as Y]  ->  from pkg import X [as Y]
            return "%sfrom %s import %s%s" % (indent, home[mod], mod, rest)
        return "%sfrom %s.%s%s" % (indent, home[mod], mod, rest)   # from X import ...  ->  from pkg.X import ...

    return re.sub(r"(?m)^([ 	]*)(import|from)[ 	]+(\w+)(?![\w.])(.*)$", fix, raw)


@contextmanager
def main_versions(monkeypatch):
    """Run the relevant ce44d60 modules in memory, never on disk."""
    old_rules = types.ModuleType("main_listing_rules")
    old_rules.__file__ = str(ROOT / "db/listing_rules.py")
    exec(compile(_main_source("db/listing_rules.py"), old_rules.__file__, "exec"), old_rules.__dict__)
    old_feat = types.ModuleType("main_feat_listings")
    old_feat.__file__ = str(ROOT / "listings/feat_listings.py")
    exec(compile(_main_source("listings/feat_listings.py"), old_feat.__file__, "exec"), old_feat.__dict__)
    old_feat.listing_rules = old_rules

    webapp = str(ROOT / "webapp")
    if webapp not in sys.path:
        sys.path.insert(0, webapp)
    import api as web_api

    monkeypatch.setattr(web_api, "listing_rules", old_rules)
    monkeypatch.setattr(web_api, "EDITABLE_FIELDS", set(old_rules.EDITABLE_LISTING_FIELDS))
    yield old_rules, old_feat


def _assert_all_form_fields_are_accepted(owner):
    assert FORM_FIELDS
    assert {"pet_policy", "lease_type"} <= FORM_FIELDS
    for field in sorted(FORM_FIELDS):
        listing_id = _listing(owner)
        status, body = _put(owner, listing_id, {field: VALUES[field]})
        assert status == 200, (field, body)
        if field == "landlord_phone":   # updated for R2b-1: saved in the normalized form
            assert (db.get_listing(listing_id).get("parsed") or {}).get("landlord_phone") == "0912345678", body


def test_contract_every_add_and_edit_form_field_is_accepted(listing_db, monkeypatch):
    """The web form cannot emit an edit field that PUT rejects."""
    _assert_all_form_fields_are_accepted(listing_db)
    with main_versions(monkeypatch):
        with pytest.raises(AssertionError):
            _assert_all_form_fields_are_accepted(listing_db)


PET_PROJECTIONS = {
    "allowed": True,
    "small_only": True,
    "not_allowed": False,
    "ask": None,
}


def _assert_parser_pet_projection(policy, expected, monkeypatch):
    monkeypatch.setattr(listing_parser, "parse_pet", lambda _text: (policy, "high"))
    fields = listing_parser.parse_listing("")["fields"]
    assert fields["pet_policy"] == policy
    assert fields["pet_friendly"] is expected


@pytest.mark.parametrize(("policy", "expected"), PET_PROJECTIONS.items())
def test_parser_create_uses_the_pet_policy_projection(policy, expected, monkeypatch):
    _assert_parser_pet_projection(policy, expected, monkeypatch)


def test_parser_pet_projection_rejects_the_old_allowed_only_rule(monkeypatch):
    monkeypatch.setattr(listing_parser, "pet_friendly_from_policy",
                        lambda value: value == "allowed")
    with pytest.raises(AssertionError):
        for policy, expected in PET_PROJECTIONS.items():
            _assert_parser_pet_projection(policy, expected, monkeypatch)


def _assert_web_and_bot_pet_edits_match(owner, bot_module=feat_listings):
    for policy, expected in PET_PROJECTIONS.items():
        bot_id, web_id = _listing(owner), _listing(owner)
        callback = f"editval:{bot_id}:pet_policy:{policy}:0:s:a"
        with patch.object(bot_module, "natural_delay", new=AsyncMock()):
            asyncio.run(bot_call(bot_module.edit_value_cb, owner, callback=callback))
        status, body = _put(owner, web_id, {"pet_policy": policy})
        assert status == 200, body
        bot_parsed = db.get_listing(bot_id)["parsed"]
        web_parsed = db.get_listing(web_id)["parsed"]
        assert bot_parsed["pet_policy"] == web_parsed["pet_policy"] == policy
        assert bot_parsed["pet_friendly"] is expected
        assert web_parsed["pet_friendly"] is expected


def test_web_and_bot_pet_edits_use_the_same_projection(listing_db, monkeypatch):
    _assert_web_and_bot_pet_edits_match(listing_db)
    monkeypatch.setattr(rules, "pet_friendly_from_policy",
                        lambda value: value == "allowed")
    with pytest.raises(AssertionError):
        _assert_web_and_bot_pet_edits_match(listing_db)


def _assert_bad_enum_is_not_allowed(owner):
    listing_id = _listing(owner)
    status, body = _put(owner, listing_id, {"lease_type": "invented"})
    assert status == 400, body
    assert body["reason"] == "not_allowed", body


def test_bad_enum_value_is_still_not_allowed(listing_db, monkeypatch):
    _assert_bad_enum_is_not_allowed(listing_db)
    with main_versions(monkeypatch):
        with pytest.raises(AssertionError):
            _assert_bad_enum_is_not_allowed(listing_db)

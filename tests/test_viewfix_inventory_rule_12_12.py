"""VIEWFIX 12/12: the send gate (db.match.inventory_refusal) and the proposal screen (request_matching_listings)
judge a cross-broker request with ONE reader, db.match.request_criteria.

Staging 12/12: renter «khoảng 16tr», 2PN Sơn Trà; the broker's 16,5tr home showed 95% on the proposal screen but
the send was refused no_inventory, because the gate read the raw client row, which lost budget_approx."""
import json

import pytest

from core import config
import db
import db.clients
import db.match as xmatch

BROKER = 9212
CLIENT_ID = "renter-client:viewfix"


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "viewfix_inv.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "u9212", "B9212")
    db.create_listing(BROKER, status="submitted", raw_text="x" * 60, photo_file_ids=["p1", "p2", "p3"],
                      parsed={"price_vnd": 16_500_000, "bedrooms": 2, "district": "Sơn Trà",
                              "primary_phone": "0905123456"})

    def use(approx):
        from db import renter
        row = {"id": CLIENT_ID, "broker_id": renter.PLATFORM_BROKER_ID, "budget_max": 16_000_000,
               "bedrooms": 2, "district": "Sơn Trà", "status": "active",
               "budget_approx": False,                       # old rows: the column was never mirrored
               "requirements_raw": json.dumps({"budget_approx": approx})}
        monkeypatch.setattr(db.clients, "get_client", lambda cid, path=None: dict(row) if cid == CLIENT_ID else None)
    return use


REQUEST = {"id": "mr:viewfix", "client_id": CLIENT_ID}


def _screen_best(request):
    items = xmatch.request_matching_listings(request, responder_broker_id=BROKER, limit=None)["items"]
    return items[0]["score"] if items else None


def test_approx_budget_shown_on_screen_is_not_refused_by_the_gate(world):
    world(True)
    assert _screen_best(REQUEST) is not None and _screen_best(REQUEST) >= xmatch.MATCH_INVENTORY_MIN
    assert xmatch.inventory_refusal(REQUEST, BROKER) is None


def test_hard_budget_is_refused_on_both_sides(world):
    world(False)
    assert _screen_best(REQUEST) is None
    assert xmatch.inventory_refusal(REQUEST, BROKER)["kind"] == "no_inventory"

"""RUIFIX8 gate 1 (11/11) - building the deal_check message does not swallow a database error around the home key:
a real failure must surface (logged by the sender), not silently drop the web button.  Meaning only (G10)."""
import json
import sqlite3

import pytest

import rf8_harness  # noqa: F401

RID = "rr:rf8ob0000001"
LID = "tg:rf8oblisting"


def test_1f_offer_code_error_is_not_swallowed(monkeypatch):
    from renter import feat_renter_outbox
    from renter import renter_deal_check
    from db import renter
    monkeypatch.setattr(renter_deal_check, "home_label", lambda lid, path=None: "Home A")

    def broken(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(renter, "offer_code", broken)
    row = {"kind": "notice:deal_check", "payload": json.dumps({"listing_id": LID})}
    with pytest.raises(sqlite3.OperationalError):
        feat_renter_outbox._content(row, {"id": RID, "language": "en", "renter_telegram_id": 1})

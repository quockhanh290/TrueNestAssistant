"""VIEWINGTIME — Khanh 03/12: the renter must pick a contact channel on /s/ (no pre-selected «Gọi»).
Rule R21: Codex must not edit this file. Spec: docs/spec/viewing-time-renter-2026-12-03.md §1.5(b).
Measured on a4eead1b: webapp/share.py:806-810 pre-selects call; db/share.py:305-309 clean_contact_channel turns a
missing value into "call", so "chose Gọi" and "skipped the question" look the same in share_bookings.
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.lid = harness.listing(building_name="Toà Kênh")
    harness.token = db.create_share_page(OWNER, [harness.lid], lang="vi")
    yield harness
    harness.close()


def _book(h, **extra):
    import datetime as dt
    import share
    share._rate_hits.clear()
    day = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    body = {"listing_id": h.lid, "name": "Khách Kênh", "phone": "0911222333", "lang": "vi",
            "preferred_date": day, "band": "afternoon", "consent": True, **extra}
    return h.web("POST", f"/s/{h.token}/book", body)


def test_booking_without_channel_is_refused_and_stores_nothing(h):
    status, res = _book(h)
    assert status == 400, (status, res)
    assert res.get("error") == "channel_required" and res.get("field") == "contact_channel", res
    assert db.list_viewings(OWNER, upcoming_only=False) == []


def test_booking_with_call_chosen_is_kept_as_call(h):
    status, res = _book(h, contact_channel="call")
    assert status == 200 and res.get("ok"), (status, res)
    assert db.share.get_share_booking(res["booking_id"])["contact_channel"] == "call"


def test_form_has_no_preselected_channel(h):
    status, html = h.web("GET", f"/s/{h.token}")
    assert status == 200 and isinstance(html, str)
    group = re.search(r'data-channels[^>]*>(.*?)</div>', html, re.S)
    assert group, "channel group not found"
    chips = re.findall(r'<button[^>]*data-channel="[a-z]+"[^>]*>', group.group(1))
    assert len(chips) == 4, chips
    assert not [c for c in chips if "chip--sel" in c or 'aria-checked="true"' in c], chips

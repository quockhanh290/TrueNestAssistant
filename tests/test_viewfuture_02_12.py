"""VIEWFUTURE (02/12/2026): a result (Đã xem / Khách không đến / kết quả từng căn) is refused before the appointment.

Rule: write allowed from scheduled_at - 15 minutes (db.viewings.RESULT_EARLY_GRACE_S). Cancel and reschedule stay open.
Real paths: db.deal_outcome, listings.write_core.close_viewing, HTTP through h.web, bot taps through h.tap.
Harness: acceptance deal30 (fake clock starts 08:00, viewing at 10:00 = 2 hours ahead).
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

from core import config  # noqa: E402
import db  # noqa: E402
from db import deal_outcome, pair_events  # noqa: E402
from deal30_harness import OWNER, at, h, truenest_renter  # noqa: E402,F401
from listings import write_core  # noqa: E402


def _viewing(h):
    from db import viewings as viewing_rules
    h.mp.setattr(viewing_rules, "RESULT_EARLY_GRACE_S", 15 * 60)    # the harness switches the guard off
    lids = [h.listing(building_name="Toà Một")]
    pair_events.migrate()
    return lids, truenest_renter(h, lids, viewing_at=at(10, 0))


def _closed_events():
    pair_events.migrate()
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return conn.execute("SELECT detail FROM pair_events WHERE kind='viewing_closed'").fetchall()


def _state(vid):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        row = conn.execute("SELECT happened FROM deal_viewing_state WHERE viewing_id=?", (vid,)).fetchone()
    return row[0] if row else None


def test_future_viewing_refused_everywhere_and_writes_nothing(h):
    lids, a = _viewing(h)                                   # clock 08:00, viewing 10:00
    vid = a["viewing_id"]
    for happened in (True, False):
        with pytest.raises(ValueError, match="viewing_too_early"):
            deal_outcome.record_happened(OWNER, vid, happened, "bot")
    with pytest.raises(ValueError, match="viewing_too_early"):
        deal_outcome.record_listing_outcome(OWNER, vid, lids[0], "closed", "webapp")
    assert deal_outcome.can_record_no_show(OWNER, vid) == {"ok": False, "reason": "too_early"}
    for outcome in ("done", "no_show"):
        res = write_core.close_viewing(OWNER, vid, outcome)
        assert res["ok"] is False and res["kind"] == "too_early" and res["text_vi"]
    assert db.get_viewing(vid)["status"] == "scheduled"
    assert _state(vid) is None and _closed_events() == []


def test_web_routes_refuse_future_viewing_with_409(h):
    lids, a = _viewing(h)
    vid = a["viewing_id"]
    for path, body in ((f"/api/viewing/{vid}/outcome", {"happened": True}),
                       (f"/api/viewing/{vid}/outcome", {"no_show": True}),
                       (f"/api/viewing/{vid}/outcome", {"listing_id": lids[0], "outcome": "closing"}),
                       (f"/api/viewing/{vid}/done", {}),
                       (f"/api/viewing/{vid}/cancel", {"no_show": True})):
        status, resp = h.web("POST", path, body)
        assert status == 409, (path, body, status, resp)
        assert resp.get("error") == "too_early" and resp.get("error_vi"), resp
    assert db.get_viewing(vid)["status"] == "scheduled" and _closed_events() == []


def test_bot_buttons_refuse_future_viewing(h):
    lids, a = _viewing(h)
    vid = a["viewing_id"]
    for data in (f"dov:y:{vid}", f"dol:closed:{vid}:0", f"vw:noshow:y:{vid}", f"vw:seen:{vid}", f"vw:liked:{vid}"):
        h.tap(OWNER, data)
    assert db.get_viewing(vid)["status"] == "scheduled"
    assert _state(vid) is None and _closed_events() == []


def test_past_viewing_is_accepted(h):
    lids, a = _viewing(h)
    h.clock.set(at(10, 5))
    res = deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")
    assert res["changed"] is True
    assert [json.loads(r[0]) for r in _closed_events()] == [{"outcome": "done"}]


def test_ten_minutes_early_is_accepted(h):
    lids, a = _viewing(h)
    h.clock.set(at(9, 50))
    assert deal_outcome.record_happened(OWNER, a["viewing_id"], True, "webapp")["changed"] is True
    status, body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome",
                         {"listing_id": lids[0], "outcome": "considering"})
    assert status == 200, body


def test_thirty_minutes_early_is_refused(h):
    lids, a = _viewing(h)
    h.clock.set(at(9, 30))
    with pytest.raises(ValueError, match="viewing_too_early"):
        deal_outcome.record_happened(OWNER, a["viewing_id"], True, "bot")
    assert write_core.close_viewing(OWNER, a["viewing_id"], "done")["kind"] == "too_early"


def test_cancel_and_reschedule_future_viewing_still_work(h):
    lids, a = _viewing(h)
    status, body = h.web("POST", f"/api/viewing/{a['viewing_id']}/cancel", {})
    assert status == 200, body
    assert db.get_viewing(a["viewing_id"])["status"] == "cancelled"
    b = truenest_renter(h, lids, viewing_at=at(10, 0), tg=88001002, name="Khách B")
    res = write_core.reschedule_viewing(OWNER, b["viewing_id"], int(at(15, 0).timestamp()), source="webapp")
    assert res["ok"] is True, res


def test_ui_hides_done_button_for_future_viewing():
    root = pathlib.Path(__file__).resolve().parent.parent / "webapp" / "static"
    v3 = (root / "v3" / "pages-viewings.js").read_text(encoding="utf-8")
    v2 = (root / "v2" / "pages-lists.js").read_text(encoding="utf-8")
    assert "Sau giờ hẹn mới ghi kết quả" in v3 and "early ? [] :" in v3
    assert "early ? [] :" in v2


def test_noshow_first_tap_refused_before_time_and_confirms_in_grace(h):
    """NOSHOW (02/12): the first vw:noshow tap (the confirm prompt) obeys the same guard as vw:noshow:y."""
    from db import viewings as viewing_rules
    lids, a = _viewing(h)                                   # clock 08:00, viewing 10:00
    vid = a["viewing_id"]
    text = "\n".join(e.get("text") or "" for e in h.tap(OWNER, f"vw:noshow:{vid}"))
    assert viewing_rules.RESULT_TOO_EARLY_TEXT in text and "Ghi khách không đến?" not in text
    assert db.get_viewing(vid)["status"] == "scheduled"
    assert _state(vid) is None and _closed_events() == []
    h.clock.set(at(9, 50))                                  # inside the 15-minute grace
    text = "\n".join(e.get("text") or "" for e in h.tap(OWNER, f"vw:noshow:{vid}"))
    assert "Ghi khách không đến?" in text and viewing_rules.RESULT_TOO_EARLY_TEXT not in text
    assert db.get_viewing(vid)["status"] == "scheduled"     # confirm prompt alone writes nothing

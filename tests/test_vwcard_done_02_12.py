"""VWCARD (02/12/2026): vw:card of a finished viewing opens a read-only card ("Ghi deal" when it has a client)."""
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import db  # noqa: E402
from deal30_harness import OWNER, at, h, truenest_renter  # noqa: E402,F401

GONE = "Lịch xem không còn nữa."


def _buttons(entries):
    out = []
    for e in entries:
        for row in getattr(e.get("markup"), "inline_keyboard", None) or []:
            out += list(row)
    return out


def _text(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def _done(h, with_client=True):
    from db import viewings as viewing_rules
    h.mp.setattr(viewing_rules, "RESULT_EARLY_GRACE_S", 15 * 60)
    lids = [h.listing(building_name="Toà Một")]
    a = truenest_renter(h, lids, viewing_at=at(10, 0))
    vid = a["viewing_id"]
    h.clock.set(at(10, 5))
    h.tap(OWNER, f"vw:liked:{vid}")
    assert db.get_viewing(vid)["status"] == "done"
    if not with_client:
        from contextlib import closing
        with closing(db.connect()) as conn:
            conn.execute("UPDATE viewings SET client_id=NULL WHERE id=?", (vid,))
            conn.commit()
    return vid


def test_done_viewing_card_opens_with_deal_button(h):
    vid = _done(h)
    out = h.tap(OWNER, f"vw:card:{vid}")
    assert GONE not in _text(out) and "Toà Một" in _text(out)
    cbs = [b.callback_data for b in _buttons(out)]
    assert f"deal:vw:{vid}" in cbs and "menu:back" in cbs
    assert not any((c or "").startswith(("vw:del", "vw:fb")) for c in cbs)


def test_done_viewing_without_client_has_no_deal_button(h):
    vid = _done(h, with_client=False)
    out = h.tap(OWNER, f"vw:card:{vid}")
    assert GONE not in _text(out)
    assert not any((b.callback_data or "").startswith("deal:vw:") for b in _buttons(out))


def test_other_broker_gets_gone(h):
    vid = _done(h)
    assert GONE in _text(h.tap(OWNER + 777, f"vw:card:{vid}"))


def test_deleted_viewing_gets_gone(h):
    vid = _done(h)
    db.delete_viewing(vid)
    assert GONE in _text(h.tap(OWNER, f"vw:card:{vid}"))

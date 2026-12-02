"""DEALBTN (02/12/2026): "Ghi deal" under a finished viewing in the broker bot, client + home already filled in."""
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import db  # noqa: E402
from deal30_harness import OWNER, RENTER_NAME, at, h, truenest_renter  # noqa: E402,F401


def _viewing(h):
    from db import viewings as viewing_rules
    h.mp.setattr(viewing_rules, "RESULT_EARLY_GRACE_S", 15 * 60)
    lids = [h.listing(building_name="Toà Một")]
    return lids, truenest_renter(h, lids, viewing_at=at(10, 0))


def _deal_buttons(entries):
    out = []
    for e in entries:
        markup = e.get("markup")
        for row in getattr(markup, "inline_keyboard", None) or []:
            out += [b for b in row if (b.callback_data or "").startswith("deal:vw:")]
    return out


def _text(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def test_done_viewing_has_button_and_it_prefills_client_and_home(h):
    lids, a = _viewing(h)
    vid = a["viewing_id"]
    h.clock.set(at(10, 5))
    buttons = _deal_buttons(h.tap(OWNER, f"vw:liked:{vid}"))
    assert [b.text for b in buttons] == ["Ghi deal"]
    assert buttons[0].callback_data == f"deal:vw:{vid}" and len(buttons[0].callback_data.encode()) <= 64
    text = _text(h.tap(OWNER, buttons[0].callback_data))
    assert "Hoa hồng giao dịch này bao nhiêu" in text and RENTER_NAME in text and "Toà Một" in text, text


def test_viewing_card_of_done_viewing_has_button(h):
    lids, a = _viewing(h)
    vid = a["viewing_id"]
    h.clock.set(at(10, 5))
    h.tap(OWNER, f"vw:liked:{vid}")
    assert db.get_viewing(vid)["status"] == "done"
    from broker_clients import feat_viewings
    assert feat_viewings.deal_button_rows(db.get_viewing(vid))


def test_no_button_before_time_or_after_no_show_or_cancel(h):
    from broker_clients import feat_viewings
    lids, a = _viewing(h)
    vid = a["viewing_id"]                                       # clock 08:00, viewing 10:00
    assert _deal_buttons(h.tap(OWNER, f"vw:liked:{vid}")) == []
    assert _deal_buttons(h.tap(OWNER, f"vw:card:{vid}")) == []
    assert feat_viewings.deal_button_rows(db.get_viewing(vid)) == []
    h.tap(OWNER, f"deal:vw:{vid}")                              # a stale/forged tap writes nothing and asks nothing
    assert db.get_viewing(vid)["status"] == "scheduled"
    h.clock.set(at(10, 5))
    h.tap(OWNER, f"vw:noshow:y:{vid}")
    assert feat_viewings.deal_button_rows(db.get_viewing(vid)) == []
    assert "Hoa hồng giao dịch" not in _text(h.tap(OWNER, f"deal:vw:{vid}"))

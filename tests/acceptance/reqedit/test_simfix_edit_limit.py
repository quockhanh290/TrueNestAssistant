"""SIMFIX 5 (Khanh 28/11): every edit counts toward the 3-edit limit, also inside the 5-minute sync window."""
from reqedit_harness import RENTER_TG, app, prod, rw


def test_four_quick_edits_are_not_all_accepted(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    res = []
    for v in (14_000_000, 13_000_000, 12_000_000, 11_000_000):
        res.append(rw.edit(RENTER_TG, rid, {"max_price": v}))
        rw.clock.advance(30)
    assert [r["ok"] for r in res] == [True, True, True, False], res
    assert res[-1]["reason"] == "limit_reached"
    assert rw.mrow(mr)["change_count"] == 3
    assert rw.status(rid)["reason"] == "limit"

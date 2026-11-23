"""KHO: an ask from the stock page does not take a lead-round slot (owner 05/11, kho-spec "Chủ dự án đã trả lời" item 2).
Written by the coordinator 06/11/2026. ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail anything here.

The guard in tests/acceptance/compare/test_compare_more.py keeps db.match._held_count byte for byte, so the rule must
live outside that function (for example where hold_slot / propose_refusal / lead_priority read the count)."""
from kho_harness import ask, good, poor, responses, stock_ok, rw, app  # noqa: F401


def _six_asks(app, rw):
    """KHO-RULE (spec .coord/kho-rule/spec.md 2.K line 203-205): only homes on the kho are in the stock and can be
    asked, so the six asked homes are kho-ready (good) now; they used to be poor (< 50) homes alone."""
    uids = [77000301 + n for n in range(6)]
    for n, uid in enumerate(uids):
        good(rw, uid, 10_000_000 + n * 100_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    body = stock_ok(app, rid)
    status, answer = ask(app, rid, [i["key"] for i in body["items"]])
    assert status == 200 and answer.get("count") == 6, (status, answer)
    assert set(responses(rw, mr)) == set(uids), "control: the six asks are stored"
    return rid, mr


def test_a_lead_broker_still_gets_a_slot_after_six_asks(app, rw):
    rid, mr = _six_asks(app, rw)
    lead = 77000399
    good(rw, lead, 11_000_000)
    held = rw.match.hold_slot(mr, lead)
    assert held.get("kind") != "full", held
    assert lead in set(responses(rw, mr))


def test_five_lead_brokers_fit_beside_the_asks_and_the_sixth_waits(app, rw):
    rid, mr = _six_asks(app, rw)
    leads = [77000401 + n for n in range(6)]
    kinds = []
    for n, uid in enumerate(leads):
        good(rw, uid, 11_000_000 + n * 100_000)
        kinds.append(rw.match.hold_slot(mr, uid).get("kind"))
    assert kinds[:5].count("full") == 0, kinds
    assert kinds[5] == "full", kinds

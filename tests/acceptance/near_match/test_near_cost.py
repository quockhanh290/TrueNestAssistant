"""NEARSPEED: the close-match check on the offers page must not repeat work (27/11/2026).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Measured on a copy of the staging DB: GET offers went from ~250 ms to ~700 ms after NEARMATCH. cProfile of
near_match.can_invite: the cost is not scoring but repeated DB work - match._broker_refusal ran twice per broker
(once in _exact_left, once in candidates, ~21 ms each), and lead_priority.can_request_more ran again inside
can_invite although offers_page had just called it. These tests pin the three facts; behaviour stays as in
test_near_rule / test_near_invite / test_near_notice.
"""
from near_harness import RENTER_TG, NEXT_TO, prod, w  # noqa: F401

P = [8311, 8312]
A = [8321]


def _close(w):
    for uid in P:
        w.home(uid, price=10_500_000)
    for uid in A:
        w.home(uid, price=9_000_000, district=NEXT_TO)


def _count(monkeypatch, module, name):
    calls = []
    real = getattr(module, name)

    def spy(*a, **k):
        calls.append(a[:1])
        return real(*a, **k)
    monkeypatch.setattr(module, name, spy)
    return calls


def test_can_invite_scores_nothing_when_find_more_is_open(w, monkeypatch):
    _close(w)
    rid, _mr, _bot = w.ask()
    near = prod("db.near_match")
    lead_priority = prod("db.lead_priority")
    matching = prod("db.matching")
    monkeypatch.setattr(lead_priority, "can_request_more", lambda *a, **k: {"ok": True})
    scored = _count(monkeypatch, matching, "score")
    hard = _count(monkeypatch, matching, "_passes_hard")
    got = near.can_invite(RENTER_TG, rid, w.clock.t)
    assert got.get("reason") == "find_more", got
    assert not scored and not hard, "Find more is open: no listing is scored or filtered for close matches"


def test_can_invite_checks_each_broker_refusal_once(w, monkeypatch):
    _close(w)
    rid, _mr, _bot = w.ask()
    near = prod("db.near_match")
    match = prod("db.match")
    monkeypatch.setattr(prod("db.lead_priority"), "can_request_more",
                        lambda *a, **k: {"ok": False, "reason": "no_broker"})
    calls = _count(monkeypatch, match, "_broker_refusal")
    got = near.can_invite(RENTER_TG, rid, w.clock.t)
    assert got.get("ok") is True and got.get("count") == 3, got
    per_broker = {}
    for (bid,) in calls:
        per_broker[bid] = per_broker.get(bid, 0) + 1
    assert per_broker and max(per_broker.values()) == 1, \
        f"one scan: each broker's refusal is checked once per can_invite, got {per_broker}"


def test_offers_page_asks_find_more_once(w, monkeypatch):
    _close(w)
    rid, _mr, _bot = w.ask()
    lead_priority = prod("db.lead_priority")
    calls = _count(monkeypatch, lead_priority, "can_request_more")
    body, code = prod("webapp.api_renter").get_offers(RENTER_TG, rid)
    assert code == 200
    assert body["request"].get("can_invite_near") is True, "harness: three close brokers, none exact"
    assert len(calls) == 1, f"GET offers asks can_request_more once and reuses it, got {len(calls)}"

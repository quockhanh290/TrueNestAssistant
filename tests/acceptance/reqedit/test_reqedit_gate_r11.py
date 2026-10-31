"""REQEDIT gate round 11: behaviour the shared send-time gate relies on that no acceptance test pinned yet."""
import json, os, re, sqlite3, sys
from contextlib import closing
ROOT = os.environ.get("PROBE_ROOT")
if ROOT:
    sys.path.insert(0, os.path.join(ROOT, "tests", "acceptance", "reqedit"))
from reqedit_harness import B1, RENTER_TG, prod, rw  # noqa


def sql(rw, stmt, *args):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(stmt, args)
        conn.commit()


def leads(rw, bot, broker):
    return [t for t in rw.texts_to(bot, broker) if "Có yêu cầu thuê mới" in t]


def ticks(rw, bot, rounds=4):
    for _ in range(rounds):
        rw.clock.advance(31)
        rw.dispatch(bot)
        rw.send_ticks(bot, n=2)


def _edit_during_bridge(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request(bridge=False)
    r = prod("db.renter")
    real = r.add_match_request
    done = []

    def racing(*a, **k):
        if not done:
            done.append(rw.edit(RENTER_TG, rid, {"max_price": 16_000_000}))
        return real(*a, **k)
    monkeypatch.setattr(r, "add_match_request", racing)
    rw.dispatch(None)
    monkeypatch.setattr(r, "add_match_request", real)
    assert done and done[0]["ok"]
    return rid, rw.mr_of(rid)


# G6: a held row that had already been retried must still come back
def test_a_held_lead_that_had_retries_still_goes_out_once(rw):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    bot = rw.bot()
    row = rw.lead_row(mr, B1)
    p = json.loads(row["payload"])
    p["request_fingerprint"] = "0" * 16
    p["text"] = "CU " + p["text"]
    sql(rw, "UPDATE send_queue SET payload=?, attempts=2, next_try_at=0 WHERE id=?",
        json.dumps(p, ensure_ascii=False), row["id"])
    rw.send_ticks(bot, n=2)
    assert not leads(rw, bot, B1)
    ticks(rw, bot)
    got = leads(rw, bot, B1)
    assert len(got) == 1 and not got[0].startswith("CU ")


# G4: an edit during the bridge must also reach the market row, not only the lead text
def test_an_edit_during_the_bridge_reaches_the_market_row_after_the_sync(rw, monkeypatch):
    rid, mr = _edit_during_bridge(rw, monkeypatch)
    print("\n### bridge: summary", rw.mrow(mr)["requirements_summary"], "pending", rw.mrow(mr)["pending_sync"], flush=True)
    assert rw.mrow(mr)["pending_sync"]
    rw.clock.advance(301)
    prod("db.match").sync_requirement_change(mr, now=rw.clock.t)
    print("### bridge after sync:", rw.mrow(mr)["requirements_summary"], flush=True)
    assert re.search(r"16\s?tr", rw.mrow(mr)["requirements_summary"])


# N1: the tick reads the old stored criteria, then the edit lands, then it reads the new renter row
def test_a_tick_with_old_criteria_cannot_revive_a_lead_the_edit_dropped(rw, monkeypatch):
    rw.lister(B1, price=14_000_000)
    rid = rw.request()
    mr = rw.mr_of(rid)
    bot = rw.bot()
    m = prod("db.match")
    assert rw.edit(RENTER_TG, rid, {"max_price": 16_000_000})["ok"]
    rw.clock.advance(301)
    m.sync_requirement_change(mr, now=rw.clock.t)
    print("\n### n1 stored criteria:", (rw.mrow(mr)["requirements_snapshot"] or "")[:80], flush=True)
    assert rw.mrow(mr)["requirements_snapshot"], "fixture: stored criteria exist"
    real = m.request_open
    done = []

    def racing(*a, **k):
        out = real(*a, **k)
        if not done:
            done.append(None)
            rw.clock.advance(1)
            done[0] = rw.edit(RENTER_TG, rid, {"max_price": 10_000_000})
        return out
    monkeypatch.setattr(m, "request_open", racing)
    wrote = prod("db.renter_scan").refresh_leads(mr, now=rw.clock.t)
    monkeypatch.setattr(m, "request_open", real)
    row = rw.lead_row(mr, B1)
    print("### n1 edit", done[0]["ok"], "tick wrote", wrote, row["status"], json.loads(row["payload"]).get("text"), flush=True)
    rw.send_ticks(bot, n=2)
    got = leads(rw, bot, B1)
    print("### n1 messages", got, flush=True)
    assert not got, got


# G3b: the over-limit branch of the sync can only run for a renter request if the count passes 3
def test_a_renter_request_cannot_pass_three_changes_even_with_a_bridge_edit(rw, monkeypatch):
    rid, mr = _edit_during_bridge(rw, monkeypatch)
    m = prod("db.match")
    seen = []
    for price in (17_000_000, 18_000_000, 19_000_000):
        rw.clock.advance(301)
        m.sync_requirement_change(mr, now=rw.clock.t)
        r = rw.edit(RENTER_TG, rid, {"max_price": price})
        seen.append((price, r["ok"], rw.mrow(mr)["change_count"]))
    print("\n### count:", seen, flush=True)
    assert max(c for _p, _ok, c in seen) <= 3

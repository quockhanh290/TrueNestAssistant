"""H7: the funnel rides on GET /api/today (spec 4.3: no new network call), Premium only like the Dashboard (TIERSPLIT
06/12); ?seen=dashboard|brief feeds the gate counter (spec 4.4)."""
import time

from h7_harness import (  # noqa: F401
    DAY, F, FUNNEL_KEYS, P, RANGES, app, need, no_market, world,
)


def _today(app, uid, query=""):
    status, data, raw, _h = app.call("GET", "/api/today" + query, uid=uid)
    assert status == 200, f"GET /api/today{query} -> {status}: {raw[:300]}"
    return data


def _seed(world, broker, token):
    world.add("L" + token, broker)
    from db import share as share_db
    tok = share_db.create_share_page(broker, ["L" + token], path=world.path)
    rec = need("db.funnel", "record_open")
    now = time.time()
    assert rec(tok, broker, listing_id="L" + token, visitor_key="a", now=now, path=world.path) is True
    assert rec(tok, broker, listing_id="L" + token, visitor_key="b", now=now - 8 * DAY, path=world.path) is True
    return tok


def test_premium_gets_funnel_for_three_ranges_and_previous_ranges(app, monkeypatch):
    no_market(monkeypatch)
    _seed(app.world, P, "p")
    body = _today(app, P)
    assert not body.get("dashboard_locked"), "tiền đề: P là Premium, Dashboard mở"
    fun, prev = body.get("funnel"), body.get("funnel_prev")
    assert isinstance(fun, dict) and isinstance(prev, dict), f"thiếu funnel/funnel_prev: {sorted(body)}"
    for rng in RANGES:
        for block in (fun, prev):
            assert rng in block, f"thiếu khoảng {rng}"
            for key in FUNNEL_KEYS:
                assert key in block[rng], f"funnel[{rng}] thiếu {key}"
    assert [fun[r]["opens"] for r in RANGES] == [1, 1, 2]
    assert prev["7d"]["opens"] == 1, "lượt mở 8 ngày trước thuộc 7 ngày liền trước"
    assert prev["today"]["opens"] == 0


def test_free_broker_gets_no_funnel(app, monkeypatch):
    no_market(monkeypatch)
    _seed(app.world, F, "f")
    body = _today(app, F)
    assert body.get("dashboard_locked"), "tiền đề: F là Free, Dashboard bị khoá"
    assert not body.get("funnel"), "Free không được nhận số phễu"
    assert not body.get("funnel_prev"), "Free không được nhận số phễu kỳ trước"


def _seen(world, broker):
    now = time.time()
    return need("db.funnel", "seen_counts")(broker, now - DAY, now + DAY, path=world.path)


def test_seen_query_logs_dashboard_or_brief(app):
    _today(app, P, "?seen=dashboard")
    _today(app, P, "?seen=dashboard")
    _today(app, P, "?seen=brief")
    got = _seen(app.world, P)
    assert got.get("dashboard", 0) == 2
    assert got.get("brief", 0) == 1


def test_plain_or_unknown_seen_logs_nothing(app):
    _today(app, P)
    _today(app, P, "?seen=hack")
    got = _seen(app.world, P)
    assert got.get("dashboard", 0) == 0 and got.get("brief", 0) == 0
    assert all(v == 0 for v in got.values()), got

"""ADMINBROKERS: 500 brokers with generated data, the list answers in under one second on SQLite (spec 5.4).

One warm-up call (imports, settings cache, migrations) is not timed; the next call of each kind is.
"""
import json
import time

from adminbrokers_harness import ADMIN, DAY, HOUR, need, app, world  # noqa: F401

N = 500


def seed_500(w, now):
    brokers, listings, viewings, shares, deals, reports, reviews, leads, reqs, clients = ([] for _ in range(10))
    for i in range(N):
        uid = 100_000 + i
        seen = now - (i % 20) * DAY - 60
        tier = "premium" if i % 7 == 0 else "free"
        exp = now + (i % 10) * DAY if tier == "premium" else None
        brokers.append((uid, f"mg{i}", f"Môi giới số {i}", f"0905{i:06d}", now - 90 * DAY, now, seen, tier, exp))
        for k in range(10):
            st = ("submitted", "negotiating", "rented", "draft", "submitted")[k % 5]
            listings.append((f"L{uid}_{k}", uid, st, now - (k * 3) * DAY, now - (k * 3) * DAY))
        for k in range(5):
            sched = now + (k - 3) * DAY
            st = ("scheduled", "pending", "done", "cancelled", "scheduled")[k]
            viewings.append((f"V{uid}_{k}", uid, "", sched, st, sched - DAY, sched - DAY))
        for k in range(3):
            t = now - (k * 9 + 1) * DAY
            shares.append((f"S{uid}_{k}", uid, t, t + 30 * DAY, t))
        for k in range(2):
            t = now - (k * 20 + 2) * DAY
            deals.append((f"D{uid}_{k}", uid, "", 10_000_000, k % 2, t, t, t))
        reports.append((f"RT{uid}", f"RL{uid}", uid, "sai", now - DAY, i % 3 == 0 and 1 or 0))
        for k in range(3):
            reviews.append((f"RV{uid}_{k}", f"rq{uid}", uid, 1 + (i + k) % 5, now - (k + 1) * DAY, now - (k + 1) * DAY))
        for k in range(2):
            mid = f"MR{uid}_{k}"
            reqs.append((mid, ADMIN, "renter-client:" + mid, "open", now - 3 * DAY, now - 3 * DAY))
            leads.append((mid, uid, now - (k + 1) * DAY - HOUR, now - (k + 1) * DAY - HOUR))
        for k in range(4):
            clients.append((f"C{uid}_{k}", uid, now - 5 * DAY, now - 5 * DAY))
    w.many("INSERT OR REPLACE INTO brokers (user_id, username, display_name, phone, created_at, updated_at, last_seen_at,"
           " tier, tier_expires_at) VALUES (?,?,?,?,?,?,?,?,?)", brokers)
    w.many("INSERT INTO tg_listings (id, broker_id, status, created_at, updated_at) VALUES (?,?,?,?,?)", listings)
    w.many("INSERT INTO viewings (id, broker_id, client_name, scheduled_at, status, created_at, updated_at)"
           " VALUES (?,?,?,?,?,?,?)", viewings)
    w.many("INSERT INTO share_pages (token, broker_id, created_at, expires_at, sent_confirmed_at) VALUES (?,?,?,?,?)", shares)
    w.many("INSERT INTO deals (id, broker_id, client_name, commission_vnd, paid, closed_at, created_at, updated_at)"
           " VALUES (?,?,?,?,?,?,?,?)", deals)
    w.many("INSERT INTO listing_reports (token, listing_id, broker_id, reason, created_at, reviewed) VALUES (?,?,?,?,?,?)",
           reports)
    w.many("INSERT INTO renter_broker_review (viewing_id, request_id, broker_id, stars, tags, source, created_at, updated_at)"
           " VALUES (?,?,?,?,'[]','bot',?,?)", reviews)
    w.many("INSERT INTO match_requests (id, broker_id, client_id, status, created_at, updated_at) VALUES (?,?,?,?,?,?)", reqs)
    w.many("INSERT INTO send_queue (kind, request_id, broker_id, payload, status, attempts, next_try_at, sent_at)"
           " VALUES ('renter_lead',?,?,'{}','sent',1,?,?)", leads)
    w.many("INSERT INTO clients (id, broker_id, created_at, updated_at) VALUES (?,?,?,?)", clients)


def test_rows_for_500_brokers_under_one_second(world):
    now = time.time()
    seed_500(world, now)
    rows = need("db.admin_brokers", "rows")
    rows(now=now, path=world.path)                  # warm-up
    t0 = time.perf_counter()
    out = rows(now=now, path=world.path)
    took = time.perf_counter() - t0
    assert len(out) == N
    assert took < 1.0, f"rows() mất {took:.2f} giây cho {N} môi giới"


def test_list_api_for_500_brokers_under_one_second(app):
    now = time.time()
    seed_500(app.world, now)
    app.get("/api/admin/brokers")                   # warm-up
    for path in ("/api/admin/brokers", "/api/admin/brokers?filter=attention", "/api/admin/brokers?q=s%E1%BB%91%2012"):
        t0 = time.perf_counter()
        status, data, raw = app.get(path)
        took = time.perf_counter() - t0
        assert status == 200, raw[:300]
        assert took < 1.0, f"{path} mất {took:.2f} giây"
    status, data, _ = app.get("/api/admin/brokers?limit=200")
    assert data["totals"]["all"] == N + 2           # + ADMIN, OTHER
    assert data["totals"]["attention"] > 0
    json.dumps(data)


def test_detail_and_chart_fast_with_500_brokers(app):
    now = time.time()
    seed_500(app.world, now)
    app.get("/api/admin/brokers/100007")
    for path in ("/api/admin/brokers/100007", "/api/admin/brokers/100007/chart"):
        t0 = time.perf_counter()
        status, _, raw = app.get(path)
        took = time.perf_counter() - t0
        assert status == 200, raw[:300]
        assert took < 1.0, f"{path} mất {took:.2f} giây"

"""KHOREVIEW v2 L3: kho metrics - server-side events, hashed visitor, funnel (spec v2 0.2 D29-D30, 10).
Red on main: db/kho_metrics.py, POST /api/kho/event and GET /api/admin/khometrics do not exist; /kho writes nothing."""
import http.client
import json
import re
import sqlite3
import time
from contextlib import closing

from khoreview_harness import A, ADMIN, DAY, app, need, world  # noqa: F401

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile/15E148"
FUNNEL = [("view", "Xem danh mục"), ("detail", "Xem chi tiết căn"), ("contact", "Bấm liên hệ"),
          ("request", "Tạo yêu cầu"), ("accepted", "Môi giới nhận"), ("viewing", "Đặt lịch xem"),
          ("deal", "Chốt thuê")]
ENTRY = {"id": "kx", "district": "Hải Châu", "price_vnd": 12_000_000}


def _noon():
    """Today 12:00 in Vietnam (05:00 UTC): records a minute apart never straddle a Vietnam midnight."""
    return (int(time.time() // DAY)) * DAY + 5 * 3600


def km():
    return need("db.kho_metrics")


def _req(app, method, path, ua=UA, referer=None, body=None):
    headers = {"Content-Type": "application/json"}
    if ua is not None:
        headers["User-Agent"] = ua
    if referer:
        headers["Referer"] = referer
    conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=30)
    try:
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
        res = conn.getresponse()
        return res.status, {k.lower(): v for k, v in res.getheaders()}, res.read().decode("utf-8", "replace")
    finally:
        conn.close()


def _events(world):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.row_factory = sqlite3.Row
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='kho_events'").fetchone()
        return [dict(r) for r in conn.execute("SELECT * FROM kho_events ORDER BY id")] if exists else []


def test_events_are_recorded_server_side_without_ip_or_cookie(app):
    app.world.add("kx", A, ["X1"])
    calls = [("GET", "/kho", None), ("GET", "/api/kho", None), ("GET", "/api/kho/kx", None),
             ("POST", "/api/kho/event", {"kind": "contact", "id": "kx"})]
    for method, path, body in calls:
        status, headers, _ = _req(app, method, path, body=body)
        assert status in (200, 204), (path, status)
        if path == "/kho" and "set-cookie" in headers:
            # PUBLICGUARD L2 (001242fe, 06/12; Khanh duyệt cookie trên trang /kho, OGAUDIT 11/12): only the anti-scrape
            # page cookie tn_v, HttpOnly; the metrics never read it (visitor = daily-salted hash, checked below)
            assert re.match(r"tn_v=[^;]+; Path=/; Max-Age=\d+; SameSite=Lax; HttpOnly", headers["set-cookie"]), headers
        else:
            assert "set-cookie" not in headers, path                                     # D29: no cookie on the API
    assert _req(app, "POST", "/api/kho/event", body={"kind": "contact", "id": "kx"})[0] == 204
    events = _events(app.world)
    assert [e["kind"] for e in events] == ["visit", "list", "detail", "contact", "contact"]
    assert len({e["visitor"] for e in events}) == 1
    assert re.fullmatch(r"[0-9a-f]{16}", events[0]["visitor"])
    assert events[2]["entry_id"] == "kx" and events[2]["district"] == "Hải Châu" and events[2]["price_vnd"] == 12_000_000
    dump = json.dumps(events, ensure_ascii=False)
    assert "127.0.0.1" not in dump and "iPhone" not in dump                               # no IP, no user agent
    with closing(sqlite3.connect(app.world.path)) as conn:
        cols = {r[1] for t in ("kho_events", "kho_salts") for r in conn.execute(f"PRAGMA table_info({t})")}
    assert not cols & {"ip", "user_agent", "ua", "client_ip"}


def test_daily_salt_changes_the_visitor_hash(world):
    now = _noon()
    km().record("visit", "1.2.3.4", UA, path=world.path, now=now)
    km().record("visit", "1.2.3.4", UA, path=world.path, now=now + 60)
    km().record("visit", "1.2.3.4", UA, path=world.path, now=now + DAY)
    v = [e["visitor"] for e in _events(world)]
    assert v[0] == v[1] and v[2] != v[0]
    assert len(world.rows("SELECT day FROM kho_salts")) == 1                              # old salt deleted


def test_crawlers_are_not_counted(app):
    app.world.add("kx", A, ["X1"])
    for ua in ("TelegramBot (like TwitterBot)", "facebookexternalhit/1.1", "Googlebot/2.1", ""):
        assert _req(app, "GET", "/kho", ua=ua)[0] == 200
        assert _req(app, "GET", "/api/kho/kx", ua=ua)[0] == 200
    assert app.world.rows("SELECT name FROM sqlite_master WHERE name='kho_events'"), "kho_events missing (10.1)"
    assert _events(app.world) == []
    assert _req(app, "GET", "/kho")[0] == 200                                           # a real browser counts
    assert [e["kind"] for e in _events(app.world)] == ["visit"]


def test_contact_event_validation(app):
    app.world.add("kx", A, ["X1"])
    assert _req(app, "POST", "/api/kho/event", body={"kind": "visit", "id": "kx"})[0] == 400
    assert _req(app, "POST", "/api/kho/event", body={"kind": "contact"})[0] == 400
    assert _req(app, "POST", "/api/kho/event", body={"kind": "contact", "id": "knot"})[0] == 204
    assert _events(app.world) == []


def test_sources_from_utm_and_referrer(world, monkeypatch):
    now = _noon()
    cases = [("ua1", "https://m.facebook.com/groups/x", None, "facebook"),
             ("ua2", "https://www.google.com/", {"utm_source": "zalo"}, "zalo"),   # utm wins
             ("ua3", None, None, "direct"),
             ("ua4", "https://truenest.test/kho", None, "direct"),                 # own host ignored
             ("ua5", "https://example.org/a", None, "other"),
             ("ua6", "https://zalo.me/g/abc", None, "zalo")]
    for ua, ref, query, _ in cases:
        km().record("visit", "5.6.7.8", f"Mozilla/5.0 {ua}", referer=ref, query=query, path=world.path, now=now)
    assert [e["source"] for e in _events(world)] == [c[3] for c in cases]
    report = km().report(7, path=world.path, now=now)
    by = {r["source"]: r for r in report["by_source"]}
    assert by["zalo"]["visitors"] == 2 and by["direct"]["visitors"] == 2 and by["facebook"]["visitors"] == 1
    assert by["direct"]["label_vi"] == "Link trực tiếp" and by["facebook"]["label_vi"] == "Facebook"


def test_funnel_has_seven_steps_in_order(world):
    now = _noon()
    for i in range(3):
        km().record("visit", "9.9.9.9", f"Mozilla/5.0 v{i}", path=world.path, now=now)
    for i in range(2):
        km().record("detail", "9.9.9.9", f"Mozilla/5.0 v{i}", entry=ENTRY, path=world.path, now=now)
    km().record("contact", "9.9.9.9", "Mozilla/5.0 v0", entry=ENTRY, path=world.path, now=now)
    report = km().report(7, path=world.path, now=now)
    assert [(s["key"], s["label_vi"]) for s in report["funnel"]] == FUNNEL
    counts = [s["count"] for s in report["funnel"]]
    assert counts == [3, 2, 1, 0, 0, 0, 0]
    rates = [s["rate_prev"] for s in report["funnel"]]
    assert rates == [None, 66.7, 50.0, 0.0, None, None, None]
    assert len(report["daily"]) == 14 and report["daily"][-1]["visitors"] == 3
    assert "language" not in json.dumps(report) and "lang" not in report                  # no language split


def test_request_from_kho_is_linked_and_counted(world):
    now = _noon()
    km().link_request("rq1", "kx", "new", path=world.path, now=now)
    km().link_request("rq1", "kx", "new", path=world.path, now=now)                       # idempotent
    km().link_request("rq2", "kx", "attach", path=world.path, now=now)
    report = km().report(30, path=world.path, now=now)
    assert {s["key"]: s["count"] for s in report["funnel"]}["request"] == 2
    with closing(sqlite3.connect(world.path)) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(renter_drafts)")}
    assert "kho_entry" in cols                                                            # spec v2 10.4 (a)


def test_by_entry_district_and_price_bands(world):
    now = _noon()
    for i in range(30):
        km().record("detail", "4.4.4.4", f"Mozilla/5.0 d{i}", entry=ENTRY, path=world.path, now=now)
    km().record("detail", "4.4.4.4", "Mozilla/5.0 e", entry={"id": "ky", "district": "Sơn Trà", "price_vnd": 7_000_000},
                path=world.path, now=now)
    km().record("contact", "4.4.4.4", "Mozilla/5.0 e", entry={"id": "ky", "district": "Sơn Trà",
                                                              "price_vnd": 7_000_000}, path=world.path, now=now)
    report = km().report(7, path=world.path, now=now)
    entries = {r["entry_id"]: r for r in report["by_entry"]}
    assert entries["kx"]["detail"] == 30 and entries["kx"]["no_contact"] is True
    assert entries["ky"]["no_contact"] is False and report["by_entry"][0]["entry_id"] == "kx"
    bands = {r["band"]: r for r in report["by_price"]}
    assert bands["10–15tr"]["detail"] == 30 and bands["7–10tr"]["detail"] == 1           # lower bound goes up
    districts = {r["name"]: r for r in report["by_district"]}
    assert districts["Sơn Trà"]["contact"] == 1 and districts["Hải Châu"]["contact"] == 0


def test_days_must_be_7_or_30(app):
    status, data, _ = app.call("GET", "/api/admin/khometrics?days=10", uid=ADMIN)
    assert status == 400 and data.get("error") == "bad_request" and data.get("error_vi"), (status, data)
    status, data, _ = app.call("GET", "/api/admin/khometrics?days=30", uid=ADMIN)
    assert status == 200 and data["days"] == 30 and len(data["funnel"]) == 7, data
    assert app.call("GET", "/api/admin/khometrics?days=7", uid=9101)[0] == 403

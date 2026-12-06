"""OPSLOG 06/12 (Khanh): «Nhật ký vận hành» of the admin mini app, server side.

S: GET /api/admin/ops (tabs open / all / mg / sent, filters level / source / broker / since) and GET /api/admin/ops/{id}
merge ops_alerts + ops_action_log, ops_events, pilot_errors, ai_failures, outbox_drop_events; admin only, tokens and
phone numbers masked, no broker message text.
M: ops_events gets one row per ops message (text masked, topic, delivered ok/fail) without changing what Telegram
receives; the writer never raises; info keeps 30 days, the rest 90; an error answer of /s/ is recorded with no identity;
with an https app address every ops message carries «Xem chi tiết» as its own first row.
Each test has its own SQLite file (adminbrokers_harness.World points config.DB_PATH at it)."""
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_AB = _HERE / "acceptance" / "adminbrokers"
if str(_AB) not in sys.path:
    sys.path.insert(0, str(_AB))

from adminbrokers_harness import ADMIN, OTHER, app, world  # noqa: E402,F401

from account import ops_log  # noqa: E402
from db import ops_events  # noqa: E402

pytestmark = pytest.mark.timeout(120)
M = 9201                    # a broker
M2 = 9202
TOKEN_LIKE = "123456789:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
PHONE = "0905123456"
NOW = time.time()


def ev_rows(path):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute("SELECT * FROM ops_events ORDER BY id")]
        except sqlite3.OperationalError:
            return []


def alert(world, key, signal, status="open", created=NOW - 600, data=None, notified=None, decided=None, action=None):
    world.sql("INSERT INTO ops_alerts (key, signal, target, data, created_at, notified_at, status, decided_at, action)"
              " VALUES (?,?,?,?,?,?,?,?,?)", (key, signal, "t", json.dumps(data or {}), created, notified, status,
                                              decided, action))
    return world.sql("SELECT id FROM ops_alerts WHERE key=?", (key,))[0]["id"]


def seed_sources(world):
    """One row in every source table. Returns {name: event id}."""
    from db import pilot_log
    ids = {}
    ids["a_open"] = "a%d" % alert(world, "k1", "broker_blocked_bot", data={"broker_id": M}, created=NOW - 300)
    ids["a_done"] = "a%d" % alert(world, "k2", "bill_wait", "done", data={"broker_id": M2}, created=NOW - 7200)
    ids["a_skip"] = "a%d" % alert(world, "k3", "web_slow", "dismissed", created=NOW - 7300)
    ids["a_stale"] = "a%d" % alert(world, "k4", "web_5xx", "stale", created=NOW - 7400)
    pilot_log.record_error("bot", broker_id=M, step="nút act", kind="BadRequest", detail="x", at=NOW - 200,
                           path=world.path)
    ids["p"] = "p%d" % world.sql("SELECT id FROM pilot_errors")[0]["id"]
    world.sql("CREATE TABLE IF NOT EXISTS ai_failures (id INTEGER PRIMARY KEY AUTOINCREMENT, module TEXT NOT NULL,"
              " status INTEGER, kind TEXT NOT NULL, at REAL NOT NULL)")
    world.sql("INSERT INTO ai_failures (module, status, kind, at) VALUES ('ai.intake', 529, 'overloaded', ?)",
              (NOW - 100,))
    ids["f"] = "f%d" % world.sql("SELECT id FROM ai_failures")[0]["id"]
    from db import outbox_block
    with closing(sqlite3.connect(world.path)) as conn:
        outbox_block._ensure(conn)
        conn.execute("INSERT INTO outbox_drop_events (kind, day, n, first_at) VALUES ('weird', '2026-12-06', 3, ?)",
                     (NOW - 50,))
        conn.commit()
    ids["o"] = "o%d" % world.sql("SELECT rowid AS r FROM outbox_drop_events")[0]["r"]
    inc = ops_events.record("crit", "system", "incident", "Web không phản hồi", ref="incident:web-down:prod",
                            topic="he_thong", delivered="ok", at=NOW - 900, path=world.path)
    ops_events.record("info", "system", "resolve", "Web đã phản hồi lại", ref="incident:web-down:prod",
                      topic="he_thong", delivered="ok", at=NOW - 800, path=world.path)
    inc2 = ops_events.record("warn", "system", "incident", "Sao lưu chưa có bản mới", ref="incident:backup:prod",
                             topic="he_thong", delivered="ok", at=NOW - 400, path=world.path)
    rep = ops_events.record("info", "system", "report_daily", "Báo cáo ngày", topic="bao_cao", delivered="fail",
                            send_error="TimeoutError", at=NOW - 30, path=world.path)
    ops_events.record("warn", "bot", "broker_blocked_bot", "Môi giới đã chặn bot", ref="alert:%s" % ids["a_open"][1:],
                      topic="can_xu_ly", delivered="ok", broker_id=M, at=NOW - 290, path=world.path)
    ids.update(e_inc_closed="e%d" % inc, e_inc_open="e%d" % inc2, e_report="e%d" % rep)
    return ids


# ================================================================== S: list API
def test_ops_api_is_admin_only(app):
    assert app.call("GET", "/api/admin/ops")[0] == 401
    status, data, _ = app.get("/api/admin/ops", uid=OTHER)
    assert status == 403 and data["error"] == "not_admin"
    assert app.get("/api/admin/ops/a1", uid=OTHER)[0] == 403


def test_all_tab_merges_every_source_and_hides_mirrors(app):
    ids = seed_sources(app.world)
    status, data, _ = app.get("/api/admin/ops?tab=all")
    assert status == 200
    got = [i["id"] for i in data["items"]]
    expected = {ids[k] for k in ("a_open", "a_done", "a_skip", "a_stale", "p", "f", "o", "e_inc_closed",
                                 "e_inc_open", "e_report")}
    assert set(got) == expected and len(got) == len(expected)      # the alert mirror and the resolve row are not events
    assert got == sorted(got, key=lambda i: -next(x["at"] for x in data["items"] if x["id"] == i))   # newest first
    state = {i["id"]: i["state"] for i in data["items"]}
    assert (state[ids["a_open"]], state[ids["a_done"]], state[ids["a_skip"]], state[ids["a_stale"]]) == \
        ("open", "done", "skip", "done")
    assert (state[ids["e_inc_closed"]], state[ids["e_inc_open"]], state[ids["p"]]) == ("done", "open", None)
    blocked = next(i for i in data["items"] if i["id"] == ids["a_open"])
    assert (blocked["source"], blocked["level"], blocked["broker_id"]) == ("bot", "warn", M)
    assert next(i for i in data["items"] if i["id"] == ids["a_stale"])["level"] == "crit"


def test_open_tab_lists_open_alerts_and_unresolved_incidents_only(app):
    ids = seed_sources(app.world)
    data = app.get("/api/admin/ops?tab=open")[1]
    assert [i["id"] for i in data["items"]] == [ids["a_open"], ids["e_inc_open"]]
    assert data["open_count"] == 2 and data["total"] == 2


@pytest.mark.parametrize("query, keys", [
    ("level=crit", {"a_stale", "e_inc_closed"}),
    ("source=ai", {"f"}),
    ("source=outbox", {"o"}),
    ("broker=%d" % M, {"a_open", "p"}),
    ("since=1h", {"a_open", "p", "f", "o", "e_inc_closed", "e_inc_open", "e_report"}),
])
def test_filters(app, query, keys):
    ids = seed_sources(app.world)
    data = app.get("/api/admin/ops?tab=all&" + query)[1]
    assert {i["id"] for i in data["items"]} == {ids[k] for k in keys}


def test_broker_none_means_only_system_events(app):
    ids = seed_sources(app.world)
    data = app.get("/api/admin/ops?tab=all&broker=none")[1]
    assert data["items"] and all(i["broker_id"] is None for i in data["items"])
    assert ids["a_open"] not in {i["id"] for i in data["items"]}


@pytest.mark.parametrize("query", ["tab=nope", "level=fatal", "source=zalo", "broker=abc", "since=2y", "limit=x",
                                   "result=maybe"])
def test_bad_values_are_400(app, query):
    status, data, _ = app.get("/api/admin/ops?" + ("" if query.startswith("tab") else "tab=all&") + query)
    assert status == 400 and data["error"] == "bad_field"


def test_mg_tab_puts_system_first_then_brokers_by_open_count(app):
    seed_sources(app.world)
    app.world.broker(M, "Trần Quang Vinh")
    data = app.get("/api/admin/ops?tab=mg")[1]
    assert [i["broker_id"] for i in data["items"]] == [None, M, M2]
    vinh = data["items"][1]
    assert (vinh["events"], vinh["open"], vinh["errors"], vinh["broker_name"]) == (2, 1, 1, "Trần Quang Vinh")


def test_sent_tab_lists_messages_with_topic_result_and_event_link(app):
    ids = seed_sources(app.world)
    data = app.get("/api/admin/ops?tab=sent")[1]
    by = {i["title"]: i for i in data["items"]}
    assert len(data["items"]) == 5                               # every row with a delivery result
    assert by["Báo cáo ngày"]["delivered"] == "fail" and by["Báo cáo ngày"]["send_error"] == "TimeoutError"
    assert by["Môi giới đã chặn bot"]["event_id"] == ids["a_open"] and by["Môi giới đã chặn bot"]["topic"] == "can_xu_ly"


def test_sent_tab_result_filter(app):
    seed_sources(app.world)
    fail = app.get("/api/admin/ops?tab=sent&result=fail")[1]["items"]
    ok = app.get("/api/admin/ops?tab=sent&result=ok")[1]["items"]
    assert [i["title"] for i in fail] == ["Báo cáo ngày"] and len(ok) == 4 and all(i["delivered"] == "ok" for i in ok)


# ================================================================== S: detail API
def test_alert_detail_has_steps_message_related_kind_and_broker_window(app):
    w = app.world
    w.broker(M, "Trần Quang Vinh")
    aid = alert(w, "k1", "broker_blocked_bot", "dismissed", data={"broker_id": M}, created=NOW - 3600,
                notified=NOW - 3590, decided=NOW - 3000, action="dismiss")
    alert(w, "k0", "broker_blocked_bot", "dismissed", data={"broker_id": M2}, created=NOW - 86400)
    w.sql("INSERT INTO ops_action_log (alert_id, signal, target, action, actor_id, at, ok, result)"
          " VALUES (?, 'broker_blocked_bot', 't', 'view', ?, ?, 1, 'ok')", (aid, ADMIN, NOW - 3400))
    ops_events.record("warn", "bot", "broker_blocked_bot", "Môi giới đã chặn bot", detail="🚫 Môi giới đã chặn bot.",
                      ref="alert:%d" % aid, topic="can_xu_ly", delivered="ok", broker_id=M, at=NOW - 3590,
                      path=w.path)
    from db import pilot_log
    pilot_log.record_error("outbox", broker_id=M, step="gửi nhắc lịch", kind="Forbidden", at=NOW - 3300, path=w.path)
    pilot_log.record_error("outbox", broker_id=M, step="xa", kind="Forbidden", at=NOW - 3600 + 1200, path=w.path)
    status, d, _ = app.get("/api/admin/ops/a%d" % aid)
    assert status == 200
    assert [s["step"] for s in d["steps"]] == ["created", "notified", "action", "closed"]
    assert d["steps"][3]["how"] == "dismissed" and d["state"] == "skip"
    assert d["messages"][0]["topic"] == "can_xu_ly" and d["messages"][0]["text"].startswith("🚫")
    assert [e["kind"] for e in d["related_kind"]] == ["broker_blocked_bot"]
    assert [e["title"] for e in d["related_broker"]] == ["gửi nhắc lịch · Forbidden"]     # +20 min is outside ±10
    assert d["broker_name"] == "Trần Quang Vinh"


def test_detail_unknown_or_malformed_is_404_and_mirror_points_to_its_alert(app):
    ids = seed_sources(app.world)
    assert app.get("/api/admin/ops/a99999")[0] == 404
    assert app.get("/api/admin/ops/zz")[0] == 404
    mirror = app.world.sql("SELECT id FROM ops_events WHERE ref LIKE 'alert:%'")[0]["id"]
    assert app.get("/api/admin/ops/e%d" % mirror)[1] == {"redirect": ids["a_open"]}


def test_incident_detail_shows_its_resolve(app):
    ids = seed_sources(app.world)
    d = app.get("/api/admin/ops/" + ids["e_inc_closed"])[1]
    assert [s["step"] for s in d["steps"]] == ["created", "notified", "closed"] and d["state"] == "done"
    assert len(d["messages"]) == 2


@pytest.mark.parametrize("eid_key", ["p", "f", "o"])
def test_detail_of_each_plain_source(app, eid_key):
    ids = seed_sources(app.world)
    status, d, _ = app.get("/api/admin/ops/" + ids[eid_key])
    assert status == 200 and d["id"] == ids[eid_key] and d["tech"] and d["steps"][0]["step"] == "created"


def test_tokens_phones_and_broker_messages_never_leave(app, monkeypatch):
    w = app.world
    w.broker(M, "Thử")
    ops_events.record("warn", "bot", "x", "Gọi %s ngay" % PHONE, detail="token %s gọi +84 905 123 456" % TOKEN_LIKE,
                      broker_id=M, topic="can_xu_ly", delivered="ok", at=NOW - 60, path=w.path)
    from db import pilot_log
    pilot_log.record_error("bot", broker_id=M, step="nút x", kind="Err", detail="SĐT 090.512.3456", at=NOW - 30,
                           path=w.path)
    w.sql("INSERT INTO intake_events (broker_id, received_at, kind, text, purge_after) VALUES (?,?,?,?,?)",
          (M, NOW - 40, "text", "BÍ MẬT CĂN HỘ", NOW + 86400))
    raw = ""
    for path in ("/api/admin/ops?tab=all", "/api/admin/ops?tab=sent", "/api/admin/ops?tab=mg"):
        raw += app.get(path)[2]
    eid = [r for r in ev_rows(w.path)][0]["id"]
    raw += app.get("/api/admin/ops/e%d" % eid)[2]
    pid = w.sql("SELECT id FROM pilot_errors")[0]["id"]
    raw += app.get("/api/admin/ops/p%d" % pid)[2]
    for secret in (TOKEN_LIKE, PHONE, "905 123 456", "512.3456", "BÍ MẬT"):
        assert secret not in raw
    assert "090***" in raw and "849***" in raw


# ================================================================== M: the table
def test_mask_rules():
    assert ops_events.mask("gọi 0905123456 hoặc +84905123456 hay 090 512 3456") == "gọi 090*** hoặc 849*** hay 090***"
    assert ops_events.mask("mã 12345 giá 15000000") == "mã 12345 giá 15000000"
    assert TOKEN_LIKE not in ops_events.mask("bot" + TOKEN_LIKE)


def test_record_never_raises_and_returns_none(world, monkeypatch):
    from db import core

    def boom(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(core, "connect", boom)
    assert ops_events.record("warn", "bot", "x", "t") is None
    assert ops_events.mark_delivered(1, True) is False
    assert ops_events.purge() == 0


def test_record_cuts_and_normalises(world):
    eid = ops_events.record("loud", "nowhere", "k" * 200, "t" * 300, detail="d" * 900, broker_id=True,
                            path=world.path)
    r = ev_rows(world.path)[0]
    assert r["id"] == eid and (r["level"], r["source"], r["broker_id"]) == ("info", "system", None)
    assert (len(r["kind"]), len(r["title"]), len(r["detail"])) == (80, 120, 500)


def test_delivered_is_set_once(world):
    eid = ops_events.record("info", "system", "x", "t", path=world.path)
    assert ops_events.mark_delivered(eid, False, "TimeoutError", path=world.path) is True
    assert ops_events.mark_delivered(eid, True, path=world.path) is False
    r = ev_rows(world.path)[0]
    assert (r["delivered"], r["send_error"]) == ("fail", "TimeoutError")


def test_purge_info_30_days_others_90(world):
    day = 86400
    for title, level, age in (("i29", "info", 29), ("i31", "info", 31), ("w89", "warn", 89), ("w91", "warn", 91),
                              ("c91", "crit", 91), ("e60", "error", 60)):
        ops_events.record(level, "system", "x", title, at=NOW - age * day, path=world.path)
    assert ops_events.purge(now=NOW, path=world.path) == 3
    assert [r["title"] for r in ev_rows(world.path)] == ["i29", "w89", "e60"]


def test_daily_job_purges_ops_events(world):
    import asyncio
    import bot
    ops_events.record("info", "system", "x", "old", at=time.time() - 40 * 86400, path=world.path)
    asyncio.run(bot._purge_intake_events_job(None))
    assert ev_rows(world.path) == []


def test_title_of_drops_emoji_and_label():
    assert ops_events.title_of("[Bản thử] 🚨 Web không phản hồi (prod).\n\nchi tiết") == "Web không phản hồi (prod)."
    assert ops_events.title_of("\n⚠️ Bill chờ 6 giờ") == "Bill chờ 6 giờ"


# ================================================================== M: admin_notify
class Tg:
    def __init__(self, ok=True):
        self.calls, self.ok = [], ok

    def __call__(self, token, method, payload):
        self.calls.append((token, method, json.loads(json.dumps(payload))))
        if self.ok is True:
            return {"ok": True, "result": {}}
        if self.ok is False:
            return {"ok": False, "description": "Bad Request"}
        raise TimeoutError("slow")


@pytest.fixture
def tg(world, monkeypatch):
    from tgkit import admin_notify
    monkeypatch.setenv("OPS_BOT_TOKEN", "111:ops")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "222:broker")
    monkeypatch.setenv("OPS_ALERT_DIR", str(pathlib.Path(world.path).parent / "alerts"))
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    fake = Tg()
    monkeypatch.setattr(admin_notify, "_post", fake)
    return fake


def test_send_sync_records_the_message_and_sends_it_unchanged(world, tg, monkeypatch):
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "http://localhost:8080")   # no https: no button, payload as before
    assert admin_notify.send_sync("⚠️ Đĩa còn 5%% · gọi %s" % PHONE) is True
    assert tg.calls[0][2] == {"chat_id": ADMIN, "text": "⚠️ Đĩa còn 5%% · gọi %s" % PHONE}
    r = ev_rows(world.path)[0]
    assert (r["level"], r["source"], r["delivered"], r["topic"]) == ("warn", "system", "ok", "he_thong")
    assert PHONE not in r["detail"] and "090***" in r["detail"] and r["title"].startswith("Đĩa còn")


def test_failed_send_is_recorded_as_fail(world, tg):
    from tgkit import admin_notify
    tg.ok = None
    assert admin_notify.send_sync("🚨 Sập") is False
    r = ev_rows(world.path)[0]
    assert (r["delivered"], r["level"]) == ("fail", "crit") and r["send_error"]


def test_topic_scope_kind_gives_source_and_topic(world, tg):
    from tgkit import admin_notify
    with admin_notify.topic_scope("bill"):
        admin_notify.send_sync("🧾 Bill mới")
    r = ev_rows(world.path)[0]
    assert (r["kind"], r["source"], r["topic"]) == ("bill", "money", "can_xu_ly")


def test_recording_failure_still_sends(world, tg, monkeypatch):
    from tgkit import admin_notify

    def boom(*a, **k):
        raise RuntimeError("db gone")
    monkeypatch.setattr(ops_events, "record", boom)
    assert admin_notify.send_sync("ℹ️ tin") is True and len(tg.calls) == 1


def test_https_adds_detail_button_as_its_own_first_row(world, tg, monkeypatch):
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.vn")
    markup = {"inline_keyboard": [[{"text": "Mở", "url": "https://x.vn"}]]}
    admin_notify.send_sync("📊 Báo cáo", reply_markup=markup)
    eid = ev_rows(world.path)[0]["id"]
    rows = tg.calls[0][2]["reply_markup"]["inline_keyboard"]
    assert rows[0] == [{"text": "Xem chi tiết", "web_app": {"url": "https://app.example.vn/v3/admin/ops/e%d" % eid}}]
    assert rows[1:] == markup["inline_keyboard"]
    admin_notify.send_sync("📊 Báo cáo 2")
    assert tg.calls[1][2]["reply_markup"]["inline_keyboard"][0][0]["text"] == "Xem chi tiết"


def test_send_ops_sync_and_async_send_and_photo_are_recorded(world, tg, monkeypatch):
    import asyncio
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.vn")
    assert admin_notify.send_ops_sync("🧩 Kho chờ", [[("Mở", "act::1:x")]]) is True
    assert asyncio.run(admin_notify.send("ℹ️ async")) is True
    monkeypatch.setattr(admin_notify, "_post_photo", lambda token, payload, photo: tg(token, "sendPhoto", payload))
    assert asyncio.run(admin_notify.send_photo(b"img", "🧾 Bill ảnh", buttons=[[("Duyệt", "ok")]])) is True
    got = ev_rows(world.path)
    assert [(r["title"], r["delivered"]) for r in got] == [("Kho chờ", "ok"), ("async", "ok"), ("Bill ảnh", "ok")]
    for (_, _, payload), r in zip(tg.calls, got):
        assert payload["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"].endswith("/e%d" % r["id"])


def test_incident_and_resolve_close_in_the_log(world, tg):
    from tgkit import admin_notify
    assert admin_notify.incident("web-down:prod", "🚨 Web không phản hồi") is True
    assert admin_notify.incident("web-down:prod", "🚨 Web không phản hồi") is True    # marker: not sent twice
    rows = ev_rows(world.path)
    assert len(rows) == 1 and (rows[0]["kind"], rows[0]["ref"], rows[0]["level"]) == \
        ("incident", "incident:web-down:prod", "crit")
    body, _ = ops_log.list_view("open", {}, path=world.path)
    assert [i["id"] for i in body["items"]] == ["e%d" % rows[0]["id"]]
    assert admin_notify.resolve("web-down:prod", "✅ Web đã phản hồi lại") is True
    body, _ = ops_log.list_view("open", {}, path=world.path)
    assert body["items"] == []
    assert ev_rows(world.path)[1]["kind"] == "resolve"


# ================================================================== M: ops_act
def _fake_signal(monkeypatch):
    from account import ops_act
    texts = {"broker_blocked_bot": lambda d: "🚫 Môi giới %s đã chặn bot.\n\nNếu bỏ mặc: x" % d["name"]}
    labels = {"broker_blocked_bot": lambda d: [("Xem môi giới", "view")]}
    monkeypatch.setattr(ops_act, "_registries", lambda: ([], texts, labels, {}))
    monkeypatch.setattr(ops_act, "_read", lambda now, path: (
        [{"key": "blk:%d" % M, "signal": "broker_blocked_bot", "target": str(M),
          "data": {"broker_id": M, "name": "Vinh"}}], {"broker_blocked_bot"}))


def test_scan_message_links_its_alert_and_act_keeps_the_button(world, tg, monkeypatch):
    from account import ops_act
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.vn")
    _fake_signal(monkeypatch)
    out = ops_act.scan(path=world.path, send=admin_notify.send_ops_sync)
    assert out["sent"] == 1
    aid = world.sql("SELECT id FROM ops_alerts")[0]["id"]
    rows = tg.calls[0][2]["reply_markup"]["inline_keyboard"]
    assert rows[0] == [{"text": "Xem chi tiết", "web_app": {"url": "https://app.example.vn/v3/admin/ops/a%d" % aid}}]
    assert [b["text"] for b in rows[1]] == ["Xem môi giới"] and rows[-1][0]["text"] == "Bỏ qua"
    r = ev_rows(world.path)[0]
    assert (r["ref"], r["kind"], r["source"], r["broker_id"], r["delivered"]) == \
        ("alert:%d" % aid, "broker_blocked_bot", "bot", M, "ok")
    res = ops_act.act(aid, "dismiss", ADMIN, path=world.path)
    assert res["buttons"][0] == [("Xem chi tiết", {"web_app": {"url": "https://app.example.vn/v3/admin/ops/a%d" % aid}})]
    assert ops_act.act(aid, "dismiss", OTHER, path=world.path)["buttons"] == []
    d = ops_log.detail("a%d" % aid, path=world.path)
    assert d["state"] == "skip" and d["messages"][0]["text"].startswith("🚫 Môi giới Vinh")


def test_scan_without_https_sends_the_same_buttons_as_before(world, tg, monkeypatch):
    from account import ops_act
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "WEBAPP_URL", "http://localhost:8080")
    _fake_signal(monkeypatch)
    ops_act.scan(path=world.path, send=admin_notify.send_ops_sync)
    assert [[b["text"] for b in r] for r in tg.calls[0][2]["reply_markup"]["inline_keyboard"]] == \
        [["Xem môi giới"], ["Bỏ qua"]]


# ================================================================== M: renter page /s/
@pytest.mark.parametrize("method, path, status, out", [
    ("GET", "/s/abcdefghijkl", 500, ("error", "GET /s/abcdef… · 500")),
    ("POST", "/s/abcdefghijkl/book", 400, ("warn", "POST /s/abcdef…/book · 400")),
    ("GET", "/s/abcdefghijkl", 404, None),
    ("GET", "/s/abcdefghijkl", 429, None),
    ("GET", "/s/abcdefghijkl", 200, None),
    ("GET", "/api/listings", 500, None),
])
def test_renter_page_rule(method, path, status, out):
    assert ops_events.renter_page_line(method, path, status) == out


def test_renter_page_500_is_recorded_without_identity(app, monkeypatch):
    import share

    def boom(*a, **k):
        raise RuntimeError("kaput")
    monkeypatch.setattr(share, "render_share_page", boom)
    status = app.call("GET", "/s/abcdefghijklmnop")[0]
    assert status == 500
    rows = ev_rows(app.world.path)
    assert [(r["source"], r["level"], r["kind"], r["broker_id"]) for r in rows] == \
        [("renter_page", "error", "500", None)]
    raw = json.dumps(rows, ensure_ascii=False)
    assert "abcdefghijklmnop" not in raw and "127.0.0.1" not in raw


def test_cli_without_a_database_file_sends_and_creates_no_file(tmp_path, monkeypatch):
    """`python -m tgkit.admin_notify --env-file ...` reads BOT_DB_PATH after core.config: never create a stray DB."""
    from core import config
    from tgkit import admin_notify
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "broker_bot.db"))
    monkeypatch.setenv("BOT_DB_PATH", str(tmp_path / "later.db"))
    monkeypatch.setenv("OPS_BOT_TOKEN", "111:ops")
    fake = Tg()
    monkeypatch.setattr(admin_notify, "_post", fake)
    assert admin_notify.send_sync("⚠️ Đĩa đầy") is True and len(fake.calls) == 1
    assert list(tmp_path.iterdir()) == []

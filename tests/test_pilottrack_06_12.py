"""PILOTTRACK 06/12: progress of the trial group (core.pilot_progress), its admin API and the morning-report line.

Each test has its own SQLite file (adminbrokers_harness.World points config.DB_PATH at tmp_path)."""
import pathlib
import sys

import pytest

_AB = pathlib.Path(__file__).resolve().parent / "acceptance" / "adminbrokers"
if str(_AB) not in sys.path:
    sys.path.insert(0, str(_AB))

from adminbrokers_harness import ADMIN, OTHER, NOW, DAY, app, world  # noqa: E402,F401

from core import pilot_progress as pp  # noqa: E402

M = 9101          # a member who opened Daisy
QUIET = 9102      # a member who never wrote to the bot (no brokers row)
OUT = 9103        # opened Daisy but outside the group


def member(w, uid, in_group=1, checked=NOW - 60):
    from db import group_status
    group_status.record(uid, bool(in_group), now=checked, path=w.path)


@pytest.fixture
def g(world):
    world.broker(M, "Nguyễn Thử", created=NOW - 2 * DAY)
    member(world, M)
    member(world, QUIET)
    world.broker(OUT, "Ngoài Nhóm")
    member(world, OUT, in_group=0)
    return world


def marks(w, uid=M, tasks=None):
    d = pp.progress(w.path, tasks)
    one = [b for b in d["brokers"] if b["broker_id"] == uid]
    assert one, d
    return {t["code"]: t for t in one[0]["tasks"]}, one[0], d


def _zalo_wa(w):
    w.sql("CREATE TABLE IF NOT EXISTS zalo_links (zalo_id TEXT PRIMARY KEY, telegram_id INTEGER NOT NULL,"
          " zalo_name TEXT DEFAULT '', linked_at INTEGER NOT NULL)")
    w.sql("CREATE TABLE IF NOT EXISTS wa_links (phone TEXT PRIMARY KEY, telegram_id INTEGER NOT NULL,"
          " wa_name TEXT DEFAULT '', linked_at INTEGER NOT NULL)")


def _page(w, views=1):
    w.sql("CREATE TABLE IF NOT EXISTS broker_pages (broker_id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE,"
          " created_at REAL NOT NULL, updated_at REAL NOT NULL)")
    w.sql("CREATE TABLE IF NOT EXISTS broker_page_views (day TEXT NOT NULL, broker_id INTEGER NOT NULL,"
          " listing_id TEXT NOT NULL, views INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, broker_id, listing_id))")
    w.sql("CREATE TABLE IF NOT EXISTS broker_page_share (broker_id INTEGER NOT NULL, listing_id TEXT NOT NULL,"
          " token TEXT NOT NULL, PRIMARY KEY (broker_id, listing_id))")
    w.sql("INSERT OR IGNORE INTO broker_pages (broker_id, slug, created_at, updated_at) VALUES (?, 'thu', ?, ?)",
          (M, NOW - DAY, NOW - DAY))
    if views:
        w.sql("INSERT INTO broker_page_views (day, broker_id, listing_id, views) VALUES ('2026-12-05', ?, 'L1', ?)",
              (M, views))


def _defaults(w):
    w.sql("CREATE TABLE IF NOT EXISTS broker_listing_defaults (broker_id INTEGER NOT NULL, field TEXT NOT NULL,"
          " value TEXT NOT NULL, updated_at REAL NOT NULL, PRIMARY KEY (broker_id, field))")
    w.sql("INSERT INTO broker_listing_defaults VALUES (?, 'deposit', '1', ?)", (M, NOW - DAY))


def _reminder(w, kind):
    w.sql("INSERT INTO reminder_log (kind, ref_id, window_key, broker_id, status, created_at, sent_at)"
          " VALUES (?, 'r1', 'w1', ?, 'sent', ?, ?)", (kind, M, NOW - DAY, NOW - DAY))


SEED = {
    "T9": _page,
    "T10": lambda w: w.viewing(M, NOW - 2 * DAY, status="done", created=NOW - DAY),
    "T11": lambda w: w.sql("INSERT INTO group_memberships (chat_id, broker_id, title, added_at) VALUES (-55, ?, 'N', ?)",
                           (M, NOW - DAY)),
    "T12": lambda w: w.sql("INSERT INTO listing_duplicate_holds (token, broker_id, draft_id, held_kind, created_at,"
                           " updated_at) VALUES ('h1', ?, 'd1', 'listing', ?, ?)", (M, NOW - DAY, NOW - DAY)),
    "T13": lambda w: _reminder(w, "listing_match"),
    "T14": lambda w: _reminder(w, "morning_brief"),
    "T15": _defaults,
    "T1": lambda w: w.listing(M, created=NOW - DAY),
    "T2": lambda w: w.sql("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
                          " VALUES (?, 'draft', 'submitted', 'bot', ?)", (w.listing(M, status="draft"), NOW - DAY)),
    "T3": lambda w: w.client(M, created=NOW - DAY),
    "T4": lambda w: w.send(M, NOW - DAY),
    "T5": lambda w: w.viewing(M, NOW + DAY, created=NOW - DAY),
    "T6": lambda w: w.match_request(M, created=NOW - DAY),
    "T7": lambda w: (_zalo_wa(w), w.sql("INSERT INTO zalo_links (zalo_id, telegram_id, linked_at) VALUES ('z1', ?, ?)",
                                        (M, int(NOW - DAY)))),
}


SIDE = {"T2": {"T1"}, "T10": {"T5"}}


def test_table_is_t1_to_t15_and_t8_is_not_measured():
    assert [t.code for t in pp.TASKS] == ["T%d" % i for i in range(1, 16)]
    assert [t.code for t in pp.measured_tasks()] == ["T%d" % i for i in range(1, 16) if i != 8]
    assert {t.code for t in pp.TASKS if t.manual} == {"T12", "T13", "T14"}
    assert all(t.short and len(t.short.split()) <= 3 for t in pp.TASKS), [t.short for t in pp.TASKS]
    assert all(not any(c.isdigit() for c in t.short.replace("/m/", "")) for t in pp.TASKS)


@pytest.mark.parametrize("code", sorted(SEED))
def test_each_task_done_only_with_its_trace(g, code):
    before, _, _ = marks(g)
    assert before[code]["status"] == "todo", before[code]
    SEED[code](g)
    after, b, _ = marks(g)
    assert after[code]["status"] == "done" and after[code]["count"] == 1, after[code]
    assert after[code]["first_at"] == pytest.approx(NOW - DAY)
    others = [c for c, m in after.items() if m["status"] == "done" and c != code]
    assert set(others) <= SIDE.get(code, set()), others   # T2 seeds a listing (T1), T10 a viewing (T5)
    assert b["done"] == 1 + len(others)


def test_t2_ignores_listing_created_directly_and_admin_changes(g):
    lid = g.listing(M, status="submitted")
    g.sql("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
          " VALUES (?, NULL, 'submitted', 'bot', ?)", (lid, NOW))
    g.sql("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
          " VALUES (?, 'submitted', 'rented', 'admin', ?)", (lid, NOW))
    assert marks(g)[0]["T2"]["status"] == "todo"
    g.sql("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at)"
          " VALUES (?, 'edit:price:1', 'edit:price:2', 'broker', ?)", (lid, NOW))
    assert marks(g)[0]["T2"]["status"] == "done"


def test_t5_counts_bookings_from_share_page_too(g):
    tok = g.send(M, NOW - 3 * DAY)
    g.sql("INSERT INTO share_bookings (id, token, broker_id, created_at) VALUES ('b1', ?, ?, ?)", (tok, M, NOW - 2 * DAY))
    m = marks(g)[0]["T5"]
    assert m["status"] == "done" and m["first_at"] == pytest.approx(NOW - 2 * DAY)


def test_t7_missing_tables_count_as_not_done(g):
    assert marks(g)[0]["T7"]["status"] == "todo"
    _zalo_wa(g)
    g.sql("INSERT INTO wa_links (phone, telegram_id, linked_at) VALUES ('84900', ?, ?)", (M, int(NOW)))
    assert marks(g)[0]["T7"]["status"] == "done"


def test_t8_unmeasured_and_not_in_the_count(g):
    for seed in SEED.values():
        seed(g)
    m, b, d = marks(g)
    assert m["T8"]["status"] == "unmeasured"
    assert d["measured_n"] == 14 and b["done"] == 14 and b["all_done"] is True
    assert d["totals"] == {"members_known": 2, "opened": 1, "all_done": 1}


def test_members_only_in_group_and_never_opened_has_no_data(g):
    d = pp.progress(g.path)
    ids = [b["broker_id"] for b in d["brokers"]]
    assert sorted(ids) == [M, QUIET], ids
    quiet = [b for b in d["brokers"] if b["broker_id"] == QUIET][0]
    assert quiet["opened_at"] is None and {t["status"] for t in quiet["tasks"]} == {"nodata"} and quiet["done"] == 0


def test_unreadable_query_marks_error_not_done(g):
    bad = pp.Task("TX", "Hỏng", "lần", ("SELECT khong_co_cot FROM tg_listings WHERE broker_id = ?",), "")
    m, b, d = marks(g, tasks=(pp.TASKS[0], bad))
    assert m["TX"]["status"] == "error" and d["measured_n"] == 2 and not b["all_done"]


def test_new_task_is_one_table_entry(g):
    extra = pp.Task("T99", "Ghi deal", "deal", ("SELECT COUNT(*), MIN(created_at) FROM deals WHERE broker_id = ?",), "")
    tasks = pp.TASKS + (extra,)
    g.deal(M, closed=NOW - DAY)
    m, _, d = marks(g, tasks=tasks)
    assert d["measured_n"] == 15 and [t["code"] for t in d["tasks"]][-1] == "T99" and m["T99"]["status"] == "done"


def test_t9_page_without_any_open_is_not_done(g):
    _page(g, views=0)
    assert marks(g)[0]["T9"]["status"] == "todo"
    g.sql("INSERT INTO broker_page_share VALUES (?, 'L1', 'tokm')", (M,))
    g.sql("INSERT INTO share_bookings (id, token, broker_id, created_at) VALUES ('bm', 'tokm', ?, ?)", (M, NOW))
    assert marks(g)[0]["T9"]["status"] == "done"


def test_t10_open_viewing_is_not_a_result_but_a_deal_is(g):
    g.viewing(M, NOW + DAY)
    assert marks(g)[0]["T10"]["status"] == "todo"
    g.deal(M, closed=NOW - DAY)
    assert marks(g)[0]["T10"]["status"] == "done"


def test_t13_lead_from_others_counts_and_t14_needs_a_sent_digest(g):
    g.sql("INSERT INTO match_notifications (request_id, broker_id, sent_at) VALUES ('mr:x', ?, ?)", (M, NOW))
    g.sql("INSERT INTO reminder_log (kind, ref_id, window_key, broker_id, status, created_at)"
          " VALUES ('morning_brief', 'r9', 'w9', ?, 'failed', ?)", (M, NOW))
    g.sql("INSERT INTO reminder_log (kind, ref_id, window_key, broker_id, status, created_at, sent_at)"
          " VALUES ('client_backlog', 'r8', 'w8', ?, 'sent', ?, ?)", (M, NOW, NOW))
    m = marks(g)[0]
    assert m["T13"]["status"] == "done" and m["T14"]["status"] == "todo"


def test_funnel_gate_and_terms(g, monkeypatch):
    from db import consent
    f = pp.progress(g.path)["funnel"]
    assert f["gate_out"] == 1                              # OUT
    monkeypatch.setattr(consent, "enabled", lambda path=None: False)
    assert pp.progress(g.path)["funnel"]["terms_pending"] is None
    monkeypatch.setattr(consent, "enabled", lambda path=None: True)
    assert pp.progress(g.path)["funnel"]["terms_pending"] == 1     # M opened Daisy, nothing accepted
    consent.accept(M, consent.TOS_VERSION, consent.PRIVACY_VERSION, now=NOW, path=g.path)
    assert pp.progress(g.path)["funnel"]["terms_pending"] == 0


def test_no_status_table_means_no_members(world):
    world.sql("DROP TABLE IF EXISTS broker_group_status")
    assert pp.progress(world.path)["brokers"] == []


# ---------------------------------------------------------------- morning report line
def _gate(monkeypatch, enabled=True, chat=-100123):
    from core import group_gate
    monkeypatch.setattr(group_gate, "enabled", lambda: enabled)
    monkeypatch.setattr(group_gate, "group_id", lambda: chat)
    pp.clear_count_cache()


def test_report_line_with_group(g, monkeypatch):
    _gate(monkeypatch)
    for seed in SEED.values():
        seed(g)
    lines = pp.report_lines(g.path, fetch=lambda chat: 7)
    assert lines == ["• Nhóm thử nghiệm: 7 thành viên (Telegram) · 1 đã mở Daisy · 1 làm đủ 14 việc đo được",
                     "• Kẹt trước khi bắt đầu: 1 ở cổng nhóm · Điều khoản: không áp dụng (cổng đồng ý đang tắt)"], lines


def test_report_line_group_not_configured(g, monkeypatch):
    _gate(monkeypatch, chat=None)
    assert pp.report_lines(g.path, fetch=lambda chat: 7) == ["• Nhóm thử nghiệm: chưa cấu hình mã nhóm"]


def test_report_line_telegram_error_keeps_the_rest(g, monkeypatch):
    _gate(monkeypatch)

    def boom(chat):
        raise RuntimeError("Bad Request: chat not found")
    lines = pp.report_lines(g.path, fetch=boom)
    assert lines[0].startswith("• Nhóm thử nghiệm: không đọc được số thành viên · 1 đã mở Daisy"), lines


def test_report_line_db_error(g, monkeypatch):
    _gate(monkeypatch)

    def broken(*a, **k):
        raise RuntimeError("database is locked")
    monkeypatch.setattr(pp, "progress", broken)
    assert pp.report_lines(g.path, fetch=lambda chat: 7) == ["• Nhóm thử nghiệm: không đọc được số nhóm"]


def test_report_line_gate_off(g, monkeypatch):
    _gate(monkeypatch, enabled=False)
    lines = pp.report_lines(g.path, fetch=lambda chat: pytest.fail("no Telegram call when the gate is off"))
    assert lines[0] == "• Nhóm thử nghiệm: không đọc được số thành viên · 1 đã mở Daisy · 0 làm đủ 14 việc đo được"
    assert "Cổng nhóm đang tắt" in lines[2]


def test_ops_report_block_survives_failure(monkeypatch):
    from tgkit import ops_report

    def broken(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(pp, "report_lines", broken)
    assert ops_report._pilot_lines() == ["• Nhóm thử nghiệm: không đọc được số nhóm"]


# ---------------------------------------------------------------- API
@pytest.mark.parametrize("path", ["/api/admin/pilot", "/api/admin/pilot/%d" % M])
def test_api_permissions(app, monkeypatch, path):
    _gate(monkeypatch, enabled=False)
    app.world.broker(M, "Nguyễn Thử")
    member(app.world, M)
    status, data, _ = app.get(path, uid=OTHER)
    assert status == 403 and data.get("error") == "not_admin", (status, data)
    status, _, _ = app.call("GET", path)
    assert status == 401
    status, data, raw = app.get(path, uid=ADMIN)
    assert status == 200, raw[:300]
    assert data["measured_n"] == 14 and len(data["tasks"]) == 15


def test_api_list_shape_and_detail_404(app, monkeypatch):
    _gate(monkeypatch)
    monkeypatch.setattr(pp, "_fetch_count", lambda chat: 5)
    app.world.broker(M, "Nguyễn Thử")
    member(app.world, M)
    status, data, _ = app.get("/api/admin/pilot")
    assert status == 200 and data["group"] == {"state": "on", "member_count": 5}
    assert [b["broker_id"] for b in data["brokers"]] == [M]
    status, _, _ = app.get("/api/admin/pilot/%d" % OTHER)
    assert status == 404
    status, _, _ = app.get("/api/admin/pilot/abc")
    assert status == 404

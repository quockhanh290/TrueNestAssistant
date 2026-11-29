"""OUTCOMEUI (Khanh duyet 29/11): man "Ket qua buoi xem" /viewings/:id/outcome cho mini app moi gioi v3.

Mau: ui/mock-v3-outcome-2026-11-29/ (README.md). Quy tac: bot = mini app, cung ham may chu (db/deal_outcome.py).
Moi test di bang duong that: bot.on_callback (h.tap), tick nhac, hoac HTTP that qua h.web.
Dung harness acceptance deal30 (khong sua tep trong do).
"""
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

from core import config  # noqa: E402
import db  # noqa: E402
from deal30_harness import OTHER, OWNER, at, h, tick, truenest_renter, with_prefix  # noqa: E402,F401
from gb_harness import buttons  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
V3 = ROOT / "webapp" / "static" / "v3"
BASE = "https://x.example"


def _rows(sql, *args):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args)]


def _state(vid):
    row = _rows("SELECT happened FROM deal_viewing_state WHERE viewing_id = ?", vid)
    return row[0]["happened"] if row else None


def _outcomes(vid):
    return {r["listing_id"]: r["outcome"] for r in _rows("SELECT listing_id, outcome FROM deal_outcomes WHERE viewing_id = ?", vid)}


def _two_viewings(h):
    """Two identical TrueNest viewings (2 homes each): one answered by the bot, one by the mini app."""
    lids = [h.listing(building_name="Toà Một"), h.listing(building_name="Toà Hai")]
    a = truenest_renter(h, lids, viewing_at=at(10, 0), tg=88001001, name="Khách A")
    b = truenest_renter(h, lids, viewing_at=at(10, 0), tg=88001002, name="Khách B")
    return lids, a, b


def test_get_lists_homes_with_recorded_outcome(h):
    lids, a, _b = _two_viewings(h)
    # webapp/api_clients_deals.py viewing_outcome_info_api: one row per home, outcome None until recorded
    status, body = h.web("GET", f"/api/viewing/{a['viewing_id']}/outcome")
    assert status == 200, body
    assert [x["listing_id"] for x in body["homes"]] == lids
    assert [x["outcome"] for x in body["homes"]] == [None, None]
    assert body["open"] is True and body["happened"] is None and body["client_name"] == "Khách A"
    assert body["client_id"] == a["client_id"]
    assert "Toà Một" in body["homes"][0]["title"]
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[0], "outcome": "closed"})
    status, body = h.web("GET", f"/api/viewing/{a['viewing_id']}/outcome")
    assert [x["outcome"] for x in body["homes"]] == ["closed", None] and body["open"] is True
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[1], "outcome": "dropped"})
    status, body = h.web("GET", f"/api/viewing/{a['viewing_id']}/outcome")
    assert body["open"] is False                      # nothing left to ask: the screen shows the "da co ket qua" state


def test_miniapp_save_gives_same_db_result_as_bot_buttons(h):
    lids, a, b = _two_viewings(h)
    h.tap(OWNER, f"dol:closed:{a['viewing_id']}:0")           # bot (feat_viewings.vw_outcome_home)
    h.tap(OWNER, f"dol:considering:{a['viewing_id']}:1")
    for lid, code in zip(lids, ("closed", "considering")):    # mini app: the two calls the screen's save button makes
        status, body = h.web("POST", f"/api/viewing/{b['viewing_id']}/outcome", {"listing_id": lid, "outcome": code})
        assert status == 200, body
    assert _outcomes(a["viewing_id"]) == _outcomes(b["viewing_id"]) == {lids[0]: "closed", lids[1]: "considering"}
    assert _state(a["viewing_id"]) == _state(b["viewing_id"]) == 1
    # closed queues the neutral renter question for that home only (renter/renter_notify.py DEAL_CHECK_KIND), same both ways
    for req in (a['request_id'], b['request_id']):
        got = _rows("SELECT payload FROM renter_message_queue WHERE kind = 'notice:deal_check' AND request_id = ?", req)
        assert [__import__('json').loads(r['payload'])['listing_id'] for r in got] == [lids[0]], got


def test_another_broker_is_blocked_on_get_and_post(h):
    lids, a, _b = _two_viewings(h)
    status, _body = h.web("GET", f"/api/viewing/{a['viewing_id']}/outcome", uid=OTHER)
    assert status == 404
    status, _body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[0], "outcome": "closed"}, uid=OTHER)
    assert status == 404
    status, _body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"no_show": True}, uid=OTHER)
    assert status == 404
    assert _outcomes(a["viewing_id"]) == {} and _state(a["viewing_id"]) is None
    assert db.get_viewing(a["viewing_id"])["status"] == "scheduled"


def test_own_client_viewing_has_no_outcome_screen(h):
    lid = h.listing(building_name="Toà Riêng")
    own = h.viewing(h.client(name="Khách Riêng"), lid, client_name="Khách Riêng")
    status, _body = h.web("GET", f"/api/viewing/{own}/outcome")
    assert status == 404                                      # buổi khách riêng giữ nguyên: không có màn này
    status, _body = h.web("POST", f"/api/viewing/{own}/outcome", {"listing_id": lid, "outcome": "closed"})
    assert status == 404


def test_no_show_from_miniapp_equals_bot_no_show(h):
    _lids, a, b = _two_viewings(h)
    h.tap(OWNER, f"vw:noshow:y:{a['viewing_id']}")            # bot: feat_viewings.py vw_noshow "y"
    status, body = h.web("POST", f"/api/viewing/{b['viewing_id']}/outcome", {"no_show": True})
    assert status == 200 and body["no_show"] is True, body
    va, vb = db.get_viewing(a["viewing_id"]), db.get_viewing(b["viewing_id"])
    assert va["status"] == vb["status"] == "cancelled"
    assert va["notes"] == vb["notes"]                         # same "Khách không đến" note from write_core.close_viewing
    assert _state(a["viewing_id"]) == _state(b["viewing_id"]) == 0
    status, body = h.web("GET", f"/api/viewing/{b['viewing_id']}/outcome")
    assert body["happened"] is False and body["open"] is False
    # an outcome after the no-show is refused (db.deal_outcome.record_listing_outcome: viewing_no_show)
    status, body = h.web("POST", f"/api/viewing/{b['viewing_id']}/outcome", {"listing_id": _lids[0], "outcome": "closed"})
    assert status == 400 and _outcomes(b["viewing_id"]) == {}


def test_no_show_refused_after_a_home_has_an_outcome(h):
    lids, a, _b = _two_viewings(h)
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[0], "outcome": "closing"})
    status, body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"no_show": True})
    assert status == 409 and body["error"] == "has_outcome", body      # bot: "đã có căn ghi kết quả nên không ghi khách không đến được"
    assert db.get_viewing(a["viewing_id"])["status"] == "scheduled" and _state(a["viewing_id"]) == 1
    status, body = h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"no_show": "yes"})
    assert status == 400


def test_viewings_list_flags_truenest_and_open(h):
    lids, a, _b = _two_viewings(h)
    own = h.viewing(h.client(name="Khách Riêng"), lids[0], client_name="Khách Riêng", hours_ago=30)
    status, body = h.web("GET", "/api/viewings?scope=all")
    assert status == 200, body
    by = {v["id"]: v for v in body["viewings"] + body["awaiting_feedback"]}
    assert by[a["viewing_id"]]["truenest"] is True and by[a["viewing_id"]]["outcome_open"] is True
    assert by[own]["truenest"] is False and by[own]["outcome_open"] is False
    for lid, code in zip(lids, ("closed", "dropped")):
        h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lid, "outcome": code})
    status, body = h.web("GET", "/api/viewings?scope=all")
    by = {v["id"]: v for v in body["viewings"] + body["awaiting_feedback"]}
    assert by[a["viewing_id"]]["truenest"] is True and by[a["viewing_id"]]["outcome_open"] is False


def _app_buttons(markup):
    rows = markup.inline_keyboard
    return [(b.text, b.web_app.url) for row in rows for b in row if getattr(b, "web_app", None)]


def test_home_question_has_open_in_app_button_v3(h, monkeypatch):
    from reminders import feat_remind_viewings as rv
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    lids, a, _b = _two_viewings(h)
    viewing = db.get_viewing(a["viewing_id"])
    _text, markup = rv.home_question(viewing, 0, at(12, 5))
    assert _app_buttons(markup) == [("📱 Mở trong app", f"{BASE}/v3/viewings/{a['viewing_id']}/outcome")]
    # the four outcome buttons and no-show stay (reminders/feat_remind_viewings.py home_question)
    data = [bt.callback_data for row in markup.inline_keyboard for bt in row if bt.callback_data]
    assert [d for d in data if d.startswith("dol:")] == [f"dol:{c}:{a['viewing_id']}:0" for c in ("closed", "closing", "considering", "dropped")]
    assert f"vw:noshow:{a['viewing_id']}" in data
    assert "notify:off:notify_viewing" not in data           # BTN6: six buttons at most; the app row takes that slot
    from tgkit.keyboard_policy import MAX_BUTTONS, ROW_LABEL_LIMIT
    assert len([bt for row in markup.inline_keyboard for bt in row]) <= MAX_BUTTONS
    for row in markup.inline_keyboard:
        for bt in row:
            assert len(bt.text) <= ROW_LABEL_LIMIT[len(row)], bt.text


def test_home_question_keeps_v2_buttons_without_app_row(h, monkeypatch):
    from reminders import feat_remind_viewings as rv
    monkeypatch.setattr(config, "WEBAPP_UI", "v2")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    _lids, a, _b = _two_viewings(h)
    _text, markup = rv.home_question(db.get_viewing(a["viewing_id"]), 0, at(12, 5))
    assert _app_buttons(markup) == []
    assert markup.inline_keyboard[-1][0].callback_data == "notify:off:notify_viewing"   # v2 unchanged


def test_the_reminder_tick_sends_the_new_button(h, monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    _lids, a, _b = _two_viewings(h)
    sent = with_prefix(tick(h, at(12, 5)), "dol:")
    assert sent, "setup: the per-home question was not sent"
    urls = {u for e in sent for _t, u in _app_buttons(e["markup"])}
    assert f"{BASE}/v3/viewings/{a['viewing_id']}/outcome" in urls


def test_viewing_outcome_url_shape(monkeypatch):
    from core import utils
    monkeypatch.setattr(config, "WEBAPP_UI", "v3")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    assert utils.viewing_outcome_url("vw:abc123def456") == BASE + "/v3/viewings/vw:abc123def456/outcome"
    assert utils.viewing_outcome_url("") is None
    monkeypatch.setattr(config, "WEBAPP_UI", "v2")
    assert utils.viewing_outcome_url("vw:abc123def456") is None


# ---------------------------------------------------------------- cổng giao diện (CLAUDE.md "Cổng kiểm khi nộp một màn")
NEW_FILES = ("pages-viewing-outcome.js", "outcome3.css")


@pytest.mark.parametrize("name", NEW_FILES)
def test_no_hex_color_in_new_ui_files(name):
    text = (V3 / name).read_text(encoding="utf-8")
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", text), name


def test_new_page_never_touches_telegram_location_or_fetch():
    text = (V3 / "pages-viewing-outcome.js").read_text(encoding="utf-8")
    for bad in ("window.Telegram", "location.search", "fetch("):
        assert bad not in text, bad
    assert "API.viewingOutcome" in text and "'/api/" not in text      # đường gọi chỉ qua api2.js


def test_page_is_registered_in_index_and_route_exists():
    index = (V3 / "index.html").read_text(encoding="utf-8")
    assert "/static/v3/pages-viewing-outcome.js" in index and "/static/v3/outcome3.css" in index
    assert "'pages-viewing-outcome'" in index                       # tệp môi giới: khách thuê không tải
    assert "App.route('/viewings/:id/outcome'" in (V3 / "pages-viewing-outcome.js").read_text(encoding="utf-8")


def test_startapp_code_vo_maps_to_outcome_route():
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    router = (ROOT / "webapp/static/v2/router.js").read_text(encoding="utf-8")
    m = re.search(r"var outcomeScreen = .*?\n.*?\n", router)
    assert m and "vo_" in m.group(0)
    script = ("const s=require('fs').readFileSync(process.argv[1],'utf8');const m=/outcomeScreen = (\\/.*?\\/)\\.exec/.exec(s);"
              "const re=eval(m[1]);const r=re.exec('vo_0123456789ab');console.log('/viewings/vw:'+r[1]+'/outcome', re.test('vo_xyz'))")
    out = subprocess.run(["node", "-e", script, str(ROOT / "webapp/static/v2/router.js")], capture_output=True, text=True, timeout=30).stdout.split()
    assert out == ["/viewings/vw:0123456789ab/outcome", "false"], out


# ---- OUTCOMEUI review fixes (29/11): the app and the bot never overwrite each other -------------------------------
def _sent_edits(h, monkeypatch):
    import asyncio
    from broker_clients import feat_match
    edits = []

    async def fake_edit(self, chat_id=None, message_id=None, text=None, **kw):
        edits.append({"chat_id": chat_id, "message_id": message_id, "text": text})

    monkeypatch.setattr(type(h.ctx(0).bot), "edit_message_text", fake_edit)

    def flush():
        asyncio.run(feat_match.send_outbox_notifications(h.ctx(0)))
        return edits
    return flush


def _remember_home_messages(vid, n=2):
    from db import deal_outcome
    for i in range(n):
        deal_outcome.record_home_message(vid, i, OWNER, 9000 + i)


def test_app_save_retires_only_that_homes_bot_question(h, monkeypatch):
    lids, a, _b = _two_viewings(h)
    _remember_home_messages(a["viewing_id"])
    flush = _sent_edits(h, monkeypatch)
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[1], "outcome": "closed"})
    edits = flush()
    assert [(e["message_id"], e["text"]) for e in edits] == [(9001, "✓ Đã ghi: khách đã chốt")]


def test_old_bot_button_does_not_overwrite_an_app_result(h):
    lids, a, _b = _two_viewings(h)
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"listing_id": lids[0], "outcome": "closed"})
    out = h.tap(OWNER, f"dol:dropped:{a['viewing_id']}:0")        # the stale message still had four buttons
    assert _outcomes(a["viewing_id"]) == {lids[0]: "closed"}
    assert any("đã ghi khách đã chốt rồi" in (e.get("text") or "") for e in out), out
    h.tap(OWNER, f"dol:considering:{a['viewing_id']}:1")          # a home with no result still records
    assert _outcomes(a["viewing_id"])[lids[1]] == "considering"


def test_app_no_show_retires_every_bot_question(h, monkeypatch):
    _lids, a, _b = _two_viewings(h)
    _remember_home_messages(a["viewing_id"])
    flush = _sent_edits(h, monkeypatch)
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"no_show": True})
    assert sorted((e["message_id"], e["text"]) for e in flush()) == [(9000, "✓ Khách không đến"), (9001, "✓ Khách không đến")]


def test_happened_false_open_viewing_is_not_labelled_answered(h):
    _lids, a, _b = _two_viewings(h)
    h.web("POST", f"/api/viewing/{a['viewing_id']}/outcome", {"happened": False})
    status, body = h.web("GET", "/api/viewings")
    row = next(v for v in body["viewings"] if v["id"] == a["viewing_id"])
    assert row["outcome_happened"] is False                       # the page keeps the old buttons, not "Đã ghi kết quả"
    assert "outcome_happened" in (V3 / "pages-viewings.js").read_text(encoding="utf-8")


def test_cancelled_viewing_get_is_not_open(h):
    _lids, a, _b = _two_viewings(h)
    from listings import write_core
    write_core.close_viewing(OWNER, a["viewing_id"], "cancelled")
    status, body = h.web("GET", f"/api/viewing/{a['viewing_id']}/outcome")
    assert status == 200 and body["status"] == "cancelled" and body["open"] is False
    assert "Lịch này đã huỷ" in (V3 / "pages-viewing-outcome.js").read_text(encoding="utf-8")

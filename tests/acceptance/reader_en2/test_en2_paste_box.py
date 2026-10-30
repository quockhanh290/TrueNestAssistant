"""READER-EN2 acceptance, part F: the "Dán tin khách" box on the mini app
Thêm khách form (owner answer Q9, popup 23/10/2026; gate round 0, rules
G1/G9). Spec: _spec_reader_en2.md section 3.4.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Owner Q9 (23/10): add a paste box to the mini app Thêm khách form. The broker
pastes the message, taps Đọc, the page calls the existing POST
/api/clients/parse through api2.js, and the form is filled with the area
(two districts included), budget, bedroom count and move-in date; the broker
can change anything before Lưu khách; the box has the four states (loading,
empty, network error, 401); bot paste and mini app paste of the same text
save the same row.

Real paths only (rule R7): a real webapp.server on port 0 with WEBAPP_DEV
(server.DEV_MODE) and the demo broker query, headless Chromium at 390px,
the real /v2/clients/new page, the real POST /api/clients/parse route (the
state tests wrap it, the wrapped call still runs the real route), the real
POST /api/clients behind Lưu khách, a fresh temporary SQLite file.

Page hooks the tests read (spec 3.4, the only DOM contract added):
  textarea[data-paste-text]   the paste box
  [data-paste-read]           the Đọc tin button
  [data-paste-state]          idle | loading | empty | error | done
plus the existing form hooks (input/select name=..., [data-chips=bedrooms]
button[aria-pressed], .actionbar__btn--main = Lưu khách).

On b4c2be1 the page has no paste box, so every browser test is red at its
first wait for textarea[data-paste-text] (AssertionError from the helper).
All texts are written for these tests; phones are made-up 0905 444 xxx.
"""
import threading
import time
from datetime import date
from pathlib import Path

import pytest

import db
from en2_harness import OWNER, Harness


WEB = 7502                    # a second broker, so the duplicate check never fires
ST, NHS = "Sơn Trà", "Ngũ Hành Sơn"
TODAY = date(2026, 10, 23)

BEACH_TEXT = ("Khách Nam 0905444601: looking for a 2PN apartment, budget 12-15tr, "
              "near the beach is a must, move in on 15 November.")
# Refreshed on 3d84d4a: owner ruling 24/10 (HOIAN name clash) reads a bare
# "Hải Châu" as the district with no ward, so the text says "phường Hải Châu"
# to keep a ward read (main 3d84d4a: district Hải Châu, ward Hải Châu on the
# bot paste and the web parse); the ward rules below need a ward to drop.
HAICHAU_TEXT = "Khách Oanh 0905444602: cần căn 2PN ở phường Hải Châu, tầm 10tr, dọn vào 1/12."
NOTHING_TEXT = "Chào em, mai anh gọi lại nhé."

ROW_KEYS = ("name", "phone", "district", "ward", "accepted_areas", "budget_min",
            "budget_max", "bedrooms", "property_type", "move_in_date",
            "budget_approx", "requirements_raw", "urgency")


def project(row):
    row = row or {}
    out = {}
    for k in ROW_KEYS:
        v = row.get(k)
        if k == "accepted_areas":
            v = sorted(a for a in (v or []) if a)
        elif k in ("budget_min", "budget_max", "bedrooms") and v not in (None, ""):
            v = float(v)
        elif k == "budget_approx":
            v = bool(v)
        elif v == "":
            v = None
        out[k] = v
    return out


@pytest.fixture
def env(monkeypatch, tmp_path):
    from webapp import server
    h = Harness(monkeypatch, tmp_path)
    h.freeze_today(TODAY)
    db.get_or_create_broker(WEB, f"user{WEB}", f"User {WEB}")
    db.update_broker(WEB, pronoun="anh", phone="0905123457")
    db.set_tier(WEB, "pro")
    monkeypatch.setattr(server, "DEV_MODE", True)
    calls = {"n": 0, "mode": [], "release": threading.Event()}
    original = next(r for r in server.ROUTES if r.pattern == "/api/clients/parse")

    def wrapped(req):
        # The tests choose what the next call does; "real" runs the real route.
        calls["n"] += 1
        mode = calls["mode"].pop(0) if calls["mode"] else "real"
        if mode == "slow":
            calls["release"].wait(5)
        if mode == "500":
            return {"error": "server_error"}, 500
        if mode == "401":
            return {"error": "unauthorized"}, 401
        return original.fn(req)

    monkeypatch.setattr(server, "ROUTES", [r for r in server.ROUTES if r.pattern != "/api/clients/parse"]
                        + [server.Route("POST", "/api/clients/parse", wrapped)])
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    # Playwright's sync API runs an event loop in this thread, and the bot
    # harness uses asyncio.run: the browser starts on the first open_form,
    # after any bot paste of the test.
    state = {"h": h, "base": base, "calls": calls, "pw": None, "browser": None}
    try:
        yield state
    finally:
        calls["release"].set()
        if state["browser"]:
            state["browser"].close()
        if state["pw"]:
            state["pw"].stop()
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=2)


def open_form(env):
    if env["browser"] is None:
        from playwright.sync_api import sync_playwright
        env["pw"] = sync_playwright().start()
        env["browser"] = env["pw"].chromium.launch(headless=True)
    page = env["browser"].new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page.goto(env["base"] + "/v2/clients/new?demo=1&broker_id=" + str(WEB), wait_until="domcontentloaded")
    page.locator("input[name=name]").wait_for(timeout=8000)
    box = page.locator("textarea[data-paste-text]")
    # b4c2be1: the Thêm khách form has no paste box
    assert box.count() == 1, "no Dán tin khách box on /v2/clients/new"
    return page


def paste_state(page):
    return page.locator("[data-paste-state]").first.get_attribute("data-paste-state")


def wait_state(page, state, timeout=8000):
    end = time.time() + timeout / 1000
    while time.time() < end:
        if paste_state(page) == state:
            return
        page.wait_for_timeout(50)
    assert paste_state(page) == state, (paste_state(page), state)


def read(page, text):
    page.locator("textarea[data-paste-text]").fill(text)
    page.locator("[data-paste-read]").click()


def form_values(page):
    pressed = page.locator("[data-chips=bedrooms] button[aria-pressed=true]")
    return {
        "name": page.locator("input[name=name]").input_value(),
        "budget_min": page.locator("input[name=budget_min]").input_value().replace(".", ""),
        "budget_max": page.locator("input[name=budget_max]").input_value().replace(".", ""),
        "bedrooms": pressed.first.get_attribute("data-v") if pressed.count() else None,
        "district": page.locator("select[name=district]").input_value(),
        "move_in_date": page.locator("input[name=move_in_date]").input_value(),
    }


def save(page):
    before = {c["id"] for c in db.list_clients(WEB, limit=1000)}
    page.locator(".actionbar__btn--main").click()
    page.get_by_text("Đã lưu khách").first.wait_for(timeout=8000)
    new = [c for c in db.list_clients(WEB, limit=1000) if c["id"] not in before]
    assert len(new) == 1, new
    return db.get_client(new[0]["id"])


CASES = [
    ("beach_two_districts", BEACH_TEXT,
     {"budget_min": "12000000", "budget_max": "15000000", "bedrooms": "2", "district": "",
      "move_in_date": "2026-11-15"}),
    ("one_district_tam", HAICHAU_TEXT,
     {"budget_min": "", "budget_max": "10000000", "bedrooms": "2", "district": "Hải Châu",
      "move_in_date": "2026-12-01"}),
]


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_paste_box_fills_the_form_and_saves_the_same_row_as_the_bot_paste(env, case):
    _id, text, shown = case
    bot_row = env["h"].paste_client(text, uid=OWNER)
    assert bot_row is not None, "bot paste saved nothing"
    page = open_form(env)
    read(page, text)
    wait_state(page, "done")
    got = form_values(page)
    assert {k: got[k] for k in shown} == shown, got
    assert got["name"], got
    if not shown["district"]:
        # two districts have no single select value: the page names both on
        # one line (the district select lists them one option per line)
        line = [ln for ln in page.inner_text("body").split("\n") if ST in ln and NHS in ln]
        assert line, "the two beach districts are not shown together"
    web_row = save(page)
    assert project(web_row) == project(bot_row), (project(web_row), project(bot_row))
    if not shown["district"]:
        assert sorted(web_row.get("accepted_areas") or []) == sorted([ST, NHS])
    else:
        assert web_row.get("budget_approx"), "tầm 10tr lost its approx flag on the web save"


def test_broker_changes_before_saving_win_and_drop_what_no_longer_fits(env):
    """Everything the box fills is editable: a changed date is saved as typed;
    choosing a district replaces the two beach districts; changing the
    district drops the ward read with the old one; changing the budget drops
    the "tầm" flag read for the old budget (spec 3.4 rules 4-6)."""
    page = open_form(env)
    read(page, BEACH_TEXT)
    wait_state(page, "done")
    page.locator("input[name=move_in_date]").fill("2026-12-05")
    page.locator("select[name=district]").select_option("Hải Châu")
    row = project(save(page))
    assert (row["move_in_date"], row["district"], row["accepted_areas"]) == ("2026-12-05", "Hải Châu", []), row
    page = open_form(env)
    read(page, HAICHAU_TEXT)
    wait_state(page, "done")
    page.locator("select[name=district]").select_option("Sơn Trà")
    page.locator("input[name=budget_max]").fill("12000000")
    page.locator("input[name=budget_max]").blur()  # the bottom bar hides while a text field has focus
    row = project(save(page))
    assert (row["district"], row["budget_max"]) == ("Sơn Trà", 12_000_000.0), row
    assert row["ward"] != "Hải Châu", row
    assert row["budget_approx"] is False, row
    # must stay: an untouched paste keeps the ward and the flag
    page = open_form(env)
    read(page, HAICHAU_TEXT.replace("0905444602", "0905444603"))
    wait_state(page, "done")
    row = project(save(page))
    assert (row["district"], row["ward"], row["budget_approx"]) == ("Hải Châu", "Hải Châu", True), row


def test_empty_box_and_a_message_with_nothing_to_read(env):
    """Empty: tapping Đọc with an empty box sends no request and says so. A
    message the reader finds nothing in fills nothing (no name invented from
    the first words) and says so; the broker types the form by hand."""
    page = open_form(env)
    assert paste_state(page) == "idle"
    page.locator("[data-paste-read]").click()
    wait_state(page, "empty")
    assert env["calls"]["n"] == 0, "an empty box must not call /api/clients/parse"
    read(page, NOTHING_TEXT)
    wait_state(page, "empty")
    assert env["calls"]["n"] == 1
    got = form_values(page)
    assert (got["name"], got["budget_max"], got["district"]) == ("", "", ""), got
    # must read: the same box then reads a real message
    read(page, HAICHAU_TEXT)
    wait_state(page, "done")
    assert form_values(page)["district"] == "Hải Châu"


def test_loading_then_network_error_keeps_the_form_and_retries(env):
    calls = env["calls"]
    calls["mode"] = ["slow", "500", "real"]
    page = open_form(env)
    page.locator("input[name=budget_max]").fill("9000000")
    read(page, BEACH_TEXT)
    wait_state(page, "loading")
    assert page.locator("[data-paste-read]").is_disabled(), "Đọc must be disabled while reading"
    calls["release"].set()
    wait_state(page, "done")
    assert form_values(page)["budget_max"] == "15000000"
    page = open_form(env)
    page.locator("input[name=budget_max]").fill("9000000")
    read(page, HAICHAU_TEXT)
    wait_state(page, "error")
    got = form_values(page)
    assert (got["budget_max"], got["district"]) == ("9000000", ""), got
    assert page.locator("textarea[data-paste-text]").input_value() == HAICHAU_TEXT
    page.locator("[data-paste-read]").click()
    wait_state(page, "done")
    assert form_values(page)["district"] == "Hải Châu"
    assert calls["n"] == 3


def test_expired_session_shows_the_session_screen(env):
    env["calls"]["mode"] = ["401"]
    page = open_form(env)
    read(page, BEACH_TEXT)
    page.get_by_text("Phiên đã hết hạn").first.wait_for(timeout=8000)
    assert page.locator("textarea[data-paste-text]").count() == 0, "the form must give way to the session screen"


def test_the_page_reads_through_api2_only():
    """Rule B8: the paste box calls /api/clients/parse through api2.js (the
    only API layer); no other v2 file calls fetch."""
    root = Path("webapp/static/v2")
    # b4c2be1: api2.js has no call for the client parse route
    assert "/api/clients/parse" in (root / "api2.js").read_text(encoding="utf-8")
    others = [p.name for p in root.glob("*.js") if p.name != "api2.js"
              and "fetch(" in p.read_text(encoding="utf-8")]
    assert others == []

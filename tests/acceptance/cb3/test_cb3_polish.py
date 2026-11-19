"""CB3 polish after gate round 8: one rule left open in 13d, the action bar after a safe-area event, and the "should look
at" items of cb3-shots-review-r8.md that the approved mock, the spec or the other v2 pages settle.

Standards used (nothing invented here):
- spec-cb3.md 13d: booking again on telegram adds the line "Telegram: <account>" to the client note, once.
- repo CLAUDE.md: the bottom action never covers the end of the page; a screen has four states (loading, empty, network,
  401); the 401 and loading looks come from the other v2 pages (ui2.js errorState: icon + title + "open it again from the
  bot" text, no retry; ui2.js skeleton: .skels/.skel).
- ui/mock-cb3-2026-11-01 (approved 1/11): pick title "Khach muon xem N can", a photo box on every home, price as
  "12,5tr" (the shared UI.fmtPrice), a visible grey box for the "cannot be chosen" legend, a day label that is not cut in
  two by a wrap, "Dung so Telegram" as a button with an outline.
Not real Telegram. These tests are red on purpose where the product is wrong.
"""
import json
import sqlite3
from contextlib import closing

import pytest

from cb3_harness import (BROKER_TOKEN, L, MAIN, NAMES, RENTER_TG, SCHED, PICK, app, booked, broker_key, confirm,
                         get_times, page_of, phone, prod, rw, stage, view, vn_ts)

FAR = (vn_ts(3, 9), vn_ts(3, 14))
BROKER_NOTE = "Khách cần tầng thấp, có mèo"
PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="


# ---- A. 13d: the telegram line is not written twice -------------------------------------------------------------------

def test_rebook_on_telegram_keeps_a_telegram_line_the_broker_already_has_once(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR, channel="telegram", contact="@hoa_thue")
    rw.deliver()
    rw.tick()
    cid = rw.intent(s.rid, L)["client_id"]
    assert cid
    with closing(sqlite3.connect(rw.path)) as conn:
        written = [x for x in (conn.execute("SELECT notes FROM clients WHERE id=?", (cid,)).fetchone()[0] or "")
                   .splitlines() if x.startswith("Telegram:")]
        assert len(written) == 1, "the first booking writes the line once"
        line = written[0]
        # the broker keeps the line in his own note and adds words of his own
        conn.execute("UPDATE clients SET notes=? WHERE id=?", (BROKER_NOTE + "\n" + line, cid))
        conn.commit()
    key = broker_key(page_of(app, s.rid), NAMES[L])
    assert app.call("POST", SCHED + s.rid + "/cancel", uid=RENTER_TG, body={"key": key})[0] == 200
    rw.deliver()
    status, body = app.call("POST", SCHED + s.rid, uid=RENTER_TG, body={"slots": list(FAR)})
    assert status == 200, (status, body)
    rw.deliver()
    status, body = confirm(app, s.rid, L, FAR[1])
    assert status == 200, (status, body)
    notes = [r for r in rw.clients(L)][0]["notes"] or ""
    assert BROKER_NOTE in notes
    assert notes.splitlines().count(line) == 1, notes


# ---- B. the action bar after a safe-area event that arrives while the keyboard hides it -------------------------------

EVENTS = """
(() => { const w = window.Telegram.WebApp; window.__ev = {};
  w.onEvent = function (name, fn) { (window.__ev[name] = window.__ev[name] || []).push(fn); };
  window.__fire = function (name) { (window.__ev[name] || []).forEach(function (fn) { fn(); }); }; })();
"""

BAR_H = "() => { const v = document.querySelector('[data-schedule-page]').closest('.view');" \
        " return parseFloat(getComputedStyle(v).getPropertyValue('--actionbar-h')) || 0; }"


def schedule_ready(app, rw, phone, **kw):
    rid, _, _ = rw.scene()
    from cb3_harness import pick_homes
    pick_homes(app, rid, L)
    p = phone(**kw)
    p.page.add_init_script(EVENTS)
    p.schedule(rid, '[data-schedule-state="ready"]')
    return rid, p


def test_a_safe_area_event_during_the_keyboard_does_not_leave_the_bar_unmeasured(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    p.tap('[data-day="2026-11-04"] [data-band="morning"]')
    p.wait(MAIN)
    p.page.focus("[data-contact-input]")
    p.page.set_viewport_size({"width": 390, "height": 480})       # the keyboard takes the lower part
    p.page.wait_for_timeout(300)
    assert p.visible(MAIN) == [], "set-up: the bar hides while the keyboard is open"
    p.page.evaluate("() => { window.__fire('safeAreaChanged'); window.__fire('contentSafeAreaChanged'); }")
    p.page.wait_for_timeout(100)
    p.page.set_viewport_size({"width": 390, "height": 844})       # the keyboard closes
    p.page.evaluate("() => document.activeElement && document.activeElement.blur()")
    p.page.wait_for_timeout(400)
    assert p.visible(MAIN), "set-up: the bar is back"
    real = p.page.locator(".actionbar[data-chrome]").first.evaluate("el => el.getBoundingClientRect().height")
    assert real > 0
    assert abs(p.page.evaluate(BAR_H) - real) <= 1.5, (p.page.evaluate(BAR_H), real)
    p.scroll_end()
    assert p.bottom_of(".schedule-bottom-note") <= p.top_of_bar() + 0.5, "the bar covers the end of the page"


# ---- C. should-look items with a standard ---------------------------------------------------------------------------

BG = """(el) => { const rgb = s => { const m = s.match(/[\\d.]+/g) || []; return [+m[0]||0, +m[1]||0, +m[2]||0, m.length > 3 ? +m[3] : 1]; };
  for (let n = el; n; n = n.parentElement) { const c = rgb(getComputedStyle(n).backgroundColor); if (c[3] > 0) return c.slice(0, 3).join(','); }
  return '255,255,255'; }"""


def broker_pick(app, rw, phone, **kw):
    s = stage(app, rw)
    p = phone(tg=L, token=BROKER_TOKEN, **kw)
    p.pick(s.rid, '[data-pick-state="ready"]')
    return s, p


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_cannot_choose_legend_has_a_visible_box(app, rw, phone, scheme):
    _, p = broker_pick(app, rw, phone)
    p.page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
    word = prod("renter.renter_text").get("pick_legend_busy", "vi")
    swatch = p.page.locator(".schedule-legend span", has_text=word).first.locator(":scope > *").first
    box = swatch.bounding_box()
    assert box and box["width"] > 4 and box["height"] > 4, box
    assert swatch.evaluate(BG) != swatch.evaluate("el => (" + BG.strip() + ")(el.parentElement)"), \
        "the box has the colour of the page, so it cannot be seen"


def test_a_day_label_is_not_cut_in_two_by_a_wrap(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    bad = p.page.evaluate("""() => [...document.querySelectorAll('[data-day]')].map(day => {
      const label = day.firstElementChild.firstElementChild;
      const leaves = label.children.length ? [...label.children] : [label];
      return leaves.map(el => { const s = getComputedStyle(el); const fs = parseFloat(s.fontSize);
        const lh = parseFloat(s.lineHeight) || fs * 1.3; return [el.textContent.trim(), el.getBoundingClientRect().height, lh]; });
    }).flat().filter(x => x[1] > x[2] * 1.25)""")
    assert bad == [], bad


def test_use_telegram_number_looks_like_a_button(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    look = p.page.locator("[data-share-phone]").first.evaluate("""el => { const s = getComputedStyle(el);
      const a = c => { const m = c.match(/[\d.]+/g) || []; return m.length > 3 ? +m[3] : 1; };
      const bg = (""" + BG.strip() + """);
      return { border: parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none' && a(s.borderTopColor) > 0,
               fill: a(s.backgroundColor) > 0 && bg(el) !== bg(el.parentElement) }; }""")
    assert look["border"] or look["fill"], look


def plant_photos(rw, ids):
    with closing(sqlite3.connect(rw.path)) as conn:
        for lid in ids:
            conn.execute("UPDATE tg_listings SET photos=? WHERE id=?",
                         (json.dumps([{"id": "p1", "telegram_file_id": "1", "web_url": PIXEL}]), lid))
        conn.commit()


def test_the_pick_title_counts_the_homes(app, rw, phone):
    s, p = broker_pick(app, rw, phone)
    n = p.count(".schedule-home")
    assert n >= 2
    title = p.text("[data-pick-page] h1")
    import re
    assert [int(x) for x in re.findall(r"\d+", title)] == [n], title


def test_a_home_with_a_photo_shows_the_photo(app, rw, phone):
    s = stage(app, rw)
    plant_photos(rw, [s.ids["a"], s.ids["d"]])
    status, body = view(app, s.rid, L)
    assert status == 200 and all(h.get("thumb") for h in body["homes"]), "set-up: the answer carries the photos"
    p = phone(tg=L, token=BROKER_TOKEN)
    p.pick(s.rid, '[data-pick-state="ready"]')
    assert p.count(".schedule-home img") == p.count(".schedule-home") >= 2


def test_the_pick_price_uses_the_shared_money_format(app, rw, phone):
    s, p = broker_pick(app, rw, phone)
    text = p.text("[data-pick-page]")
    import re
    for vnd in (11_000_000, 12_000_000):
        want = p.page.evaluate("v => window.TrueNestUI.fmtPrice(v)", vnd)
        assert want and re.search(r"(?<![\d,])" + re.escape(want) + r"(?!\w)", text), (want, text)
    assert "triệu" not in text


def hang(url_part):
    def hook(route):
        if url_part in route.request.url and route.request.method == "GET":
            return True            # never answered: the screen stays in its loading state
        return False
    return hook


@pytest.mark.parametrize("which", ["schedule", "pick"])
def test_the_loading_state_is_a_skeleton_not_a_line_of_text(app, rw, phone, which):
    s = stage(app, rw)
    if which == "schedule":
        p = phone(hook=hang(SCHED + s.rid))
        p.schedule(s.rid, '[data-schedule-state="loading"]')
        state = '[data-schedule-state="loading"]'
    else:
        p = phone(tg=L, token=BROKER_TOKEN, hook=hang(PICK + s.rid))
        p.pick(s.rid, '[data-pick-state="loading"]')
        state = '[data-pick-state="loading"]'
    assert p.count(state + " .skels .skel") >= 1, "the other v2 pages show UI.skeleton while loading"


@pytest.mark.parametrize("which", ["schedule", "pick"])
def test_the_401_state_says_what_to_do_like_the_other_pages(app, rw, phone, which):
    s = stage(app, rw)
    if which == "schedule":
        p = phone(token=BROKER_TOKEN)                  # a wrong session
        p.schedule(s.rid, '[data-schedule-state="session"]')
        state = '[data-schedule-state="session"]'
    else:
        p = phone()                                    # the renter's session on a broker screen
        p.pick(s.rid, '[data-pick-state="session"]')
        state = '[data-pick-state="session"]'
    assert p.count(state + " svg") >= 1, "an icon, like ui2.js errorState"
    assert p.count(state + " h1, " + state + " h2, " + state + " h3") >= 1, "a title"
    # the schedule screen is the renter's (RENTERFIX3 B1, e6e2afee): hub_expired sentence + the open-the-bot action; the broker pick screen keeps "mở lại"
    expected = "Mở bot" if which == "schedule" else "mở lại"
    assert expected in p.text(state), "it tells the user to open the app again"
    assert p.count(state + " [data-retry]") == 0, "a retry cannot help when the session is wrong"

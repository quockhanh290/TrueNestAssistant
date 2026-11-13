"""CB3 polish round 2: what the screenshots of round 1 (cb3fix-shots-review.md) still showed wrong.

Standards used:
- owner choice 2/11: the disabled "Gui lich ranh" button stays disabled, its text readable (WCAG AA 4.5:1), light and dark.
- ui/mock-cb3-2026-11-01: a day label is shown whole, weekday and date stacked, never cut with an ellipsis.
- the legend explains the slot boxes, so every legend box is visible on the page in light as well as dark.
- ui2.js errorState is the 401 look; it already says the session ended, the page adds no second line saying the same.
Not real Telegram.
"""
import pytest

from cb3_harness import L, MAIN, app, phone, prod, rw  # noqa: F401
from test_cb3_polish import broker_pick, schedule_ready  # noqa: F401

CONTRAST = """(el) => {
  const rgba = s => { const m = s.match(/[\\d.]+/g) || []; return [+m[0]||0, +m[1]||0, +m[2]||0, m.length > 3 ? +m[3] : 1]; };
  let op = 1; for (let n = el; n; n = n.parentElement) op *= parseFloat(getComputedStyle(n).opacity);
  let page = [255, 255, 255];
  for (let n = el.parentElement; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor); if (c[3] > 0) { page = c; break; } }
  const over = (top, a, under) => top.slice(0, 3).map((v, i) => v * a + under[i] * (1 - a));
  const s = getComputedStyle(el); const bgc = rgba(s.backgroundColor), fgc = rgba(s.color);
  const bg = over(bgc, bgc[3] * op, page.slice(0, 3));
  const fg = over(fgc, fgc[3] * op, bg);
  const lum = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126*r + 0.7152*g + 0.0722*b; };
  const a = lum(fg), b = lum(bg); return { ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), opacity: op, disabled: el.disabled }; }"""


def set_scheme(p, scheme):
    p.page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
    p.page.wait_for_timeout(100)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_disabled_send_button_text_can_be_read(app, rw, phone, scheme):
    _, p = schedule_ready(app, rw, phone)
    set_scheme(p, scheme)
    look = p.page.locator(MAIN).first.evaluate(CONTRAST)
    assert look["disabled"], "set-up: nothing chosen yet, so the send button is disabled"
    assert look["ratio"] >= 4.5, look


def test_a_day_label_is_shown_whole(app, rw, phone):
    _, p = schedule_ready(app, rw, phone)
    cut = p.page.evaluate("""() => [...document.querySelectorAll('[data-day]')].flatMap(day => {
      const label = day.firstElementChild.firstElementChild;
      const leaves = label.children.length ? [...label.children] : [label];
      return leaves.filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.textContent.trim()); })""")
    assert p.page.locator("[data-day]").count() >= 2
    assert cut == [], cut


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_every_legend_box_has_a_visible_edge_or_fill(app, rw, phone, scheme):
    _, p = broker_pick(app, rw, phone)
    set_scheme(p, scheme)
    weak = p.page.evaluate("""() => [...document.querySelectorAll('.schedule-legend span > :first-child')].map(el => {
      const rgba = s => { const m = s.match(/[\\d.]+/g) || []; return [+m[0]||0, +m[1]||0, +m[2]||0, m.length > 3 ? +m[3] : 1]; };
      const lum = c => { const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126*r + 0.7152*g + 0.0722*b; };
      const ratio = (x, y) => { const a = lum(x), b = lum(y); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
      let page = [255, 255, 255, 1];
      for (let n = el.parentElement; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor); if (c[3] > 0) { page = c; break; } }
      const s = getComputedStyle(el); const edge = rgba(s.borderTopColor), fill = rgba(s.backgroundColor);
      const best = Math.max(parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== 'none' && edge[3] > 0 ? ratio(edge, page) : 1,
                            fill[3] > 0 ? ratio(fill, page) : 1);
      return [el.parentElement.textContent.trim(), Math.round(best * 100) / 100]; }).filter(x => x[1] < 1.3)""")
    assert p.page.locator(".schedule-legend span").count() >= 2
    assert weak == [], weak


@pytest.mark.parametrize("which", ["schedule", "pick"])
def test_the_401_state_does_not_say_the_session_ended_twice(app, rw, phone, which):
    from cb3_harness import BROKER_TOKEN, stage
    s = stage(app, rw)
    if which == "schedule":
        p = phone(token=BROKER_TOKEN)
        p.schedule(s.rid, '[data-schedule-state="session"]')
        state = '[data-schedule-state="session"]'
    else:
        p = phone()
        p.pick(s.rid, '[data-pick-state="session"]')
        state = '[data-pick-state="session"]'
    text = p.text(state)
    assert "Phiên đã hết hạn" in text, "set-up: the shared errorState is shown"
    own = prod("renter.renter_text").get(which + "_session", "vi")
    assert own not in text, (own, text)

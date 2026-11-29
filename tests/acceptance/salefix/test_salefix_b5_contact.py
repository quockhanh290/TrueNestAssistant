"""B5 — the "Use Telegram number" button on /schedule must work or be absent; never present and dead.

Spec: .coord/clientbot/salefix-spec.md B5. Two states are acceptable and the test accepts either:
  (a) Telegram can share a contact (isVersionAtLeast('6.9') and WebApp.requestContact exists): the button
      [data-share-phone] is visible, nothing covers it, and tapping it calls WebApp.requestContact once;
  (b) Telegram cannot: the button is not on the page at all.
A button that is on the page but covered / disabled / that does not reach requestContact is the bug.
"""
from salefix_harness import *  # noqa: F401,F403
from salefix_harness import L, RENTER_TG, app, phone, pick_homes, rw  # noqa: F401

ON_TOP = """() => { const b = document.querySelector('[data-share-phone]'); if (!b) return 'absent';
  const r = b.getBoundingClientRect();
  if (r.width < 4 || r.height < 4) return 'zero-size';
  if (b.disabled || b.getAttribute('aria-disabled') === 'true') return 'disabled';
  b.scrollIntoView({block: 'center'});   /* always: a button inside the viewport rect can still sit under the fixed
     bottom bar at scroll 0 (measured 29/11: button y 795-841, bar 774-844 of 844); the page reserves 82 px under its
     content, so after scrolling it must be clear. A bar or sheet that covers it even then is the bug. */
  const r2 = b.getBoundingClientRect();
  const hit = document.elementFromPoint(r2.left + r2.width / 2, r2.top + r2.height / 2);
  return hit && (hit === b || b.contains(hit)) ? 'ok' : 'covered by ' + (hit ? hit.tagName + '.' + hit.className : 'nothing'); }"""


def _open(app, rw, phone, **kw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    p = phone(**kw)
    p.schedule(rid, '[data-schedule-state="ready"]')
    return p


def test_share_phone_button_works_when_telegram_can_share(app, rw, phone):
    p = _open(app, rw, phone)               # harness stub: version 8.0, requestContact counted in window.__asked
    p.wait("[data-share-phone]")
    state = p.page.evaluate(ON_TOP)
    assert state == "ok", f"the button is on the page but cannot be tapped: {state}"
    p.tap("[data-share-phone]")
    assert p.page.evaluate("window.__asked") == 1, "tapping the button did not reach WebApp.requestContact"


def test_share_phone_button_is_absent_when_telegram_cannot_share(app, rw, phone):
    p = _open(app, rw, phone, old_telegram=True)    # isVersionAtLeast() is false for every version
    p.page.wait_for_timeout(300)
    assert p.count("[data-share-phone]") == 0, "an old Telegram cannot share a contact, the button must be hidden"


SLOW_SHARE = """(() => { const w = window.Telegram.WebApp; window.__asked = 0;
  w.requestContact = function (cb) { window.__asked += 1; if (cb) cb(true); }; })();"""


def test_phone_shared_a_moment_after_the_tap_still_fills_the_box(app, rw, phone):
    """Found cause (B5): the page reloads 100 ms after requestContact answers (pages-schedule.js:72), but the number
    reaches the server only when the bot receives the contact message, a second or more later. So the tap looks dead.
    Here the bot stores the shared number 1.2 s after the tap; within 8 s the contact box must show it."""
    import threading
    from db import renter
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    p = phone()
    p.page.add_init_script(SLOW_SHARE)
    p.schedule(rid, '[data-schedule-state="ready"]')
    p.wait("[data-share-phone]")
    value = "0905123456"

    def bot_receives_the_contact():
        rw.bind()
        renter.save_contact_share(RENTER_TG, value, path=rw.path)
    timer = threading.Timer(1.2, bot_receives_the_contact)
    timer.start()
    p.tap("[data-share-phone]")
    try:
        p.page.wait_for_function(
            r"v => { const i = document.querySelector('[data-contact-input]'); return i && i.value.replace(/\D/g,'').includes(v); }",
            arg=value, timeout=8000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError("the shared number never appeared in the contact box after the tap: "
                             + str(exc)[:120]) from None
    finally:
        timer.cancel()

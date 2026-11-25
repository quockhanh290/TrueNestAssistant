"""v3 Lich ranh: the four states + no-hours / no-home, dark scheme, English, v2 untouched. Spec §2, §1, §4.
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
"""
import json

from s3_harness import (EN, MAIN, READY, STATE, VI, L, T, app, phone, pick_homes, ready, rewrite_hook, rw,  # noqa: F401
                        schedule_api)

SCHEDULE_GET = "/api/renter/schedule/"


def _open(p, rid, state):
    p.go("/v3/schedule/" + rid, STATE.format(state))


def _liked(app, rw, lang="vi"):
    rid, _, _ = rw.scene(lang=lang)
    pick_homes(app, rid, L, T)
    return rid


def test_loading_state_has_skeleton_and_no_button(app, rw, phone):
    rid = _liked(app, rw)

    def hang(route):                       # the schedule answer never arrives
        return route.request.method == "GET" and SCHEDULE_GET in route.request.url
    p = phone(hook=hang)
    _open(p, rid, "loading")
    assert p.count("[data-schedule3] .sk, [data-schedule3] [data-skeleton]") >= 3, "loading shows a skeleton (mock 04)"
    assert p.main_button() is None or p.page.locator(MAIN).first.is_disabled()


def test_no_free_hour_is_its_own_state(app, rw, phone):
    rid = _liked(app, rw)

    def none_free(body):
        for s in body["slots"]:
            s["state"], s["selected"] = "too_soon", False
    p = phone(hook=rewrite_hook(none_free))
    _open(p, rid, "noslots")
    assert VI["s3_noslots_title"] in p.text("[data-schedule3]")
    assert p.main_button() is None, "no send button when nothing can be picked"
    p.tap("[data-schedule3] [data-state-block] button")
    p.page.wait_for_url("**/offers/" + rid + "*", timeout=4000)


def test_no_home_state(app, rw, phone):
    rid, _, _ = rw.scene()                    # nothing liked yet
    assert schedule_api(app, rid)["summary"]["homes"] == 0
    p = phone()
    _open(p, rid, "empty")
    assert VI["s3_nohome_title"] in p.text("[data-schedule3]")
    assert p.main_button() is None


def test_network_error_then_retry(app, rw, phone):
    rid = _liked(app, rw)
    net = {"up": False, "after": 0}

    def down_until_retry(route):
        if route.request.method == "GET" and SCHEDULE_GET in route.request.url:
            if not net["up"]:
                route.fulfill(status=503, content_type="application/json", body=json.dumps({"error": "down"}))
                return True
            net["after"] += 1
        return False
    p = phone(hook=down_until_retry)
    _open(p, rid, "error")
    assert VI["s3_error_title"] in p.text("[data-schedule3]")
    assert p.main_button() is None
    net["up"] = True
    p.tap("[data-schedule3] [data-retry]")
    p.wait(READY)
    assert net["after"] >= 1, "Retry did not ask the server again"


def test_session_expired(app, rw, phone):
    rid = _liked(app, rw)

    def expired(route):
        if route.request.method == "GET" and SCHEDULE_GET in route.request.url:
            route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "unauthorized"}))
            return True
        return False
    p = phone(hook=expired)
    _open(p, rid, "session")
    assert VI["s3_session_title"] in p.text("[data-schedule3]")
    assert p.main_button() is None


def test_dark_scheme_follows_tokens_not_user_theme(app, rw, phone):
    rid, p = ready(app, rw, phone, dark=True)
    assert p.page.evaluate("() => document.documentElement.getAttribute('data-scheme')") == "dark"
    tap = f'[data-slot]:not([disabled])'
    p.tap(tap)
    got = p.page.evaluate("""() => {
      const cs = getComputedStyle(document.documentElement);
      const probe = document.createElement('i'); document.body.appendChild(probe);
      const resolve = v => { probe.style.color = v; const c = getComputedStyle(probe).color; return c; };
      const on = document.querySelector('[data-slot][aria-pressed="true"]');
      const page = document.querySelector('[data-schedule3]');
      const card = document.querySelector('[data-s3-sum]');
      return { primary: resolve(cs.getPropertyValue('--b-primary').trim()), slot: getComputedStyle(on).backgroundColor,
               surface: resolve(cs.getPropertyValue('--b-surface').trim()), card: getComputedStyle(card).backgroundColor,
               ink: resolve(cs.getPropertyValue('--b-ink').trim()), text: getComputedStyle(page).color };
    }""")
    assert got["slot"] == got["primary"], f"picked hour is not --b-primary in dark: {got}"
    assert got["card"] == got["surface"], f"summary tile is not --b-surface in dark: {got}"
    assert got["text"] == got["ink"], f"page text is not --b-ink in dark: {got}"


def test_english_renter_gets_english_copy(app, rw, phone):
    rid, p = ready(app, rw, phone, lang="en")
    assert p.text("h1").strip() == EN["s3_heading"]
    assert p.main_button().strip() == EN["s3_send_none"]


def test_v2_screen_and_default_picker_untouched(app, rw, phone):
    rid = _liked(app, rw)
    p = phone()
    p.go("/v2/schedule/" + rid, '[data-schedule-page][data-schedule-state="ready"]')
    assert p.count("[data-schedule3]") == 0, "/v2/schedule must keep the v2 screen"
    p.tap("[data-schedule-day-open]")
    p.wait(".dpk[data-dpk]")
    assert p.count(".dpk--v3") == 0 and p.count("[data-dpk-hint]") == 0 and p.count("[data-dpk-legend]") == 0, \
        "without the new options the shared day picker must draw exactly as before"

"""Ngon ngu mini app khach (Khanh chot 16/11): mac dinh theo Telegram, ma rong hoac ngoai 5 ngon ngu (vi/en/ru/zh/ko)
thi tieng Anh o MOI man (ke ca hub); co dong "Ngon ngu" trong Rieng tu de chon 5 ngon ngu, chon xong moi man doi chu.
May chu doi chu theo header X-App-Lang. Chay JS that trong Chromium voi may chu that."""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for _d in ("renterui2", "c2", "cb3", "compare"):
    _p = str(_HERE.parent / _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from rui2_harness import ME_STATE, L, app, go, phone, rw  # noqa: E402,F401  (fixtures)
from c2_harness import RENTER_TG  # noqa: E402

from renter import renter_text  # noqa: E402

NAMES = {"vi": "Tiếng Việt", "en": "English", "ru": "Русский", "zh": "中文", "ko": "한국어"}
PRIVACY = "[data-privacy-page][data-privacy-state='ready']"


def _world(rw):
    """One request whose own language is Vietnamese, so a different shown language can only come from the renter."""
    rid, mr, lid = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2, bathrooms=2,
                                       floor_number=7)
    return rid


def _watch(p):
    seen = []
    p.page.on("request", lambda r: seen.append((r.url, r.headers.get("x-app-lang"))) if "/api/renter/" in r.url and r.resource_type in ("fetch", "xhr") else None)
    return seen


@pytest.mark.parametrize("telegram,shown", [("ko", "ko"), ("zh-hans", "zh"), ("ru", "ru"), ("vi", "vi"),
                                            ("fr", "en"), ("", "en")])
def test_default_follows_telegram_and_falls_back_to_english_on_every_screen(app, rw, phone, telegram, shown):
    rid = _world(rw)
    p = phone(lang=telegram)
    seen = _watch(p)
    go(p, "/v2/me", ME_STATE.format("ready"))
    hub = renter_text.hub_texts(shown)
    assert hub["hub_row_privacy"] in p.text("[data-me-row='privacy']"), "hub in the expected language"
    go(p, "/v2/offers/" + rid, "[data-offers-page]")
    p.page.wait_for_function("t => document.body.innerText.includes(t)", arg=renter_text.get("offer_head_title", shown))
    assert renter_text.get("offer_head_title", shown) in p.text(), "offers screen in the expected language"
    go(p, "/v2/schedule/" + rid, "[data-schedule-page]")
    schedule = [value for key, value in renter_text.public_schedule_texts(shown).items()
                if key.startswith("schedule_") and "{" not in value]
    assert len(schedule) >= 5, "control: schedule words to look for"
    try:
        p.page.wait_for_function("words => words.some(w => document.body.innerText.includes(w))", arg=schedule)
    except Exception:  # noqa: BLE001
        raise AssertionError("schedule screen is not in the expected language: " + p.text()[:200]) from None
    api = [lang for url, lang in seen]
    assert api and set(api) == {shown}, "every renter API call tells the server the language: " + str(set(api))


def test_privacy_has_a_language_row_and_the_page_lists_five_languages(app, rw, phone):
    rid = _world(rw)
    p = phone(lang="vi")
    go(p, "/v2/me/privacy", PRIVACY)
    row = "[data-privacy-row='language']"
    assert p.count(row) == 1
    assert renter_text.get("privacy_language", "vi") in p.text(row)
    assert NAMES["vi"] in p.text(row + " [data-row-value]"), "the current language is the value"
    assert p.count(row + " .me-chevron") == 1 and p.count(row + " [data-row-icon] svg") == 1
    p.tap(row)
    p.wait("[data-language-page]")
    assert p.count("[data-language-option]") == 5
    assert [p.text("[data-language-option='%s']" % code).strip() for code in NAMES] == list(NAMES.values())
    assert p.count("[data-language-option='vi'][aria-checked='true']") == 1
    assert p.count("[data-language-option][aria-checked='true']") == 1


def test_choosing_a_language_changes_every_screen_and_is_remembered(app, rw, phone):
    rid = _world(rw)
    p = phone(lang="vi")
    seen = _watch(p)
    go(p, "/v2/me/language", "[data-language-page]")
    p.tap("[data-language-option='ko']")
    p.wait("[data-language-option='ko'][aria-checked='true']")          # the page reloaded and reads the saved choice
    assert p.page.evaluate("() => localStorage.getItem('renter_lang')") == "ko"
    del seen[:]
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert renter_text.hub_texts("ko")["hub_row_privacy"] in p.text("[data-me-row='privacy']")
    go(p, "/v2/offers/" + rid, "[data-offers-page]")
    p.page.wait_for_function("t => document.body.innerText.includes(t)", arg=renter_text.get("offer_head_title", "ko"))
    go(p, "/v2/me/privacy", PRIVACY)
    assert NAMES["ko"] in p.text("[data-privacy-row='language'] [data-row-value]")
    assert {lang for url, lang in seen} == {"ko"}, "the server is told Korean on every call"
    # the choice beats the Telegram language, and back to a supported one works the same way
    p.tap("[data-privacy-row='language']")
    p.wait("[data-language-page]")
    p.tap("[data-language-option='en']")
    p.wait("[data-language-option='en'][aria-checked='true']")
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert renter_text.hub_texts("en")["hub_row_privacy"] in p.text("[data-me-row='privacy']")


def test_choosing_the_current_language_does_not_reload(app, rw, phone):
    _world(rw)
    p = phone(lang="vi")
    go(p, "/v2/me/language", "[data-language-page]")
    p.page.evaluate("() => { window.__same = 1; }")
    p.tap("[data-language-option='vi']")
    assert p.page.evaluate("() => window.__same") == 1, "no reload when the language does not change"


def test_server_shows_the_language_in_x_app_lang_and_ignores_unknown_ones(app, rw):
    rid = _world(rw)
    korean = renter_text.hub_texts("ko")["hub_row_privacy"]
    vietnamese = renter_text.hub_texts("vi")["hub_row_privacy"]
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG, extra={"X-App-Lang": "ko"})
    assert status == 200 and body["texts"]["hub_row_privacy"] == korean
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG)
    assert body["texts"]["hub_row_privacy"] == vietnamese, "no header: the request's own language, as before"
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG, extra={"X-App-Lang": "fr"})
    assert body["texts"]["hub_row_privacy"] == vietnamese, "an unknown language never reaches the screen"
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG, extra={"X-App-Lang": "zh-Hans"})
    assert body["texts"]["hub_row_privacy"] == renter_text.hub_texts("zh")["hub_row_privacy"]
    status, page = app.call("GET", "/api/renter/offers/" + rid, uid=RENTER_TG, extra={"X-App-Lang": "ru"})
    assert page["texts"]["offer_head_title"] == renter_text.get("offer_head_title", "ru")
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG)
    assert body["texts"]["hub_row_privacy"] == vietnamese, "the language does not leak into the next request"


def test_fallback_script_follows_the_same_fallback_rule():
    import json
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    root = pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2" / "renter-fallback.js"
    script = ("global.window = global; require(%s); const F = window.TrueNestRenterFallback;"
              "console.log(JSON.stringify(['vi','en','ru','zh','ko','fr','','zh-Hans','EN-us', null].map(l => [F.norm(l), F.texts(l).hub_expired])));"
              % json.dumps(str(root)))
    out = subprocess.run([node, "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout.strip().splitlines()[-1])
    expected = ["vi", "en", "ru", "zh", "ko", "en", "en", "zh", "en", "en"]
    assert [pair[0] for pair in got] == expected
    for (lang, text) in got:
        assert text == renter_text.hub_texts(lang)["hub_expired"]


@pytest.mark.parametrize("telegram,shown", [("vi", "vi"), ("ko", "ko"), ("fr", "en")])
def test_new_renter_with_no_data_can_still_change_language_from_privacy(app, rw, phone, telegram, shown):
    """Khanh 16/11: a brand-new renter (empty privacy state) is who needs the language row most."""
    p = phone(lang=telegram)                       # no request in this world: the privacy screen is empty
    go(p, "/v2/me/privacy", "[data-privacy-page][data-privacy-state='empty']")
    row = "[data-privacy-row='language']"
    assert p.count(row) == 1
    assert renter_text.hub_texts(shown)["privacy_language"] in p.text(row)
    assert NAMES[shown] in p.text(row + " [data-row-value]")
    assert p.count(row + " .me-chevron") == 1 and p.count(row + " [data-row-icon] svg") == 1
    p.tap(row)
    p.wait("[data-language-page]")
    p.tap("[data-language-option='ru']" if shown != "ru" else "[data-language-option='en']")
    other = "ru" if shown != "ru" else "en"
    p.wait("[data-language-option='%s'][aria-checked='true']" % other)
    go(p, "/v2/me/privacy", "[data-privacy-page][data-privacy-state='empty']")
    assert NAMES[other] in p.text("[data-privacy-row='language'] [data-row-value]")

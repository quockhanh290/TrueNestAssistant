"""Hub /v2/me dua ve mau B (UI/mock-renter-2026-11-08/b/s6-hub-B.html), 15/11/2026.

Luat moi: (1) the anh lon day be ngang, dai gia nhan dac, (2) chon yeu cau bang chip luon thay khi co >= 2 yeu cau,
(3) Hom nay toi da 3 dong co icon + huy hieu gio / diem moi, (4) the de xuat nam TREN Hom nay, (5) vua 390x844 khong cuon,
(6) noi dung chua vung an toan phia tren cua Telegram. Chay JS that trong Chromium voi may chu that."""
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_R2 = str(_HERE.parent / "renterui2")
if _R2 not in sys.path:
    sys.path.insert(0, _R2)

from rui2_harness import ME_STATE, go, rect  # noqa: E402
from rui2_harness import app, phone, rw  # noqa: E402,F401  (fixtures)

CARD = "[data-offers-card]"


def _enrich(p, today=True, requests=True, fresh=2):
    def handler(route):
        resp = route.fetch()
        d = resp.json()
        rid = d["request"]["id"]
        if requests:
            d["requests"] = [d["request"], {"id": "rr:other000001", "summary": "Hai Chau 2PN", "status": "open", "created_at": 1}]
        if today:
            d["today"] = [
                {"kind": "viewing", "path": "/booked/" + rid, "title": "Lich xem", "sub": "16/11 · 10:00, 11:00"},
                {"kind": "debrief", "path": "/debrief/" + rid, "title": "Buoi xem hom qua", "sub": "1 cham"},
                {"kind": "new_offers", "path": "/offers/" + rid, "title": "De xuat moi", "sub": "Can: 2"},
                {"kind": "keep", "path": "/kept/" + rid, "title": "Thu 4 bi cat", "sub": "x"}]
        for row in d["rows"]:
            if row["kind"] == "offers":
                row["new"] = fresh
        route.fulfill(response=resp, body=json.dumps(d))
    p.page.route("**/api/renter/me*", handler)


def test_offers_card_is_a_wide_photo_with_a_solid_price_band(app, rw, phone):
    rw.scene()
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    card, photo, band = rect(p, CARD), rect(p, CARD + " .me-offers-card__ph"), rect(p, CARD + " .me-offers-card__band")
    assert photo["right"] - photo["left"] >= card["right"] - card["left"] - 24, "photo fills the card width (mau B), not a small square"
    assert photo["bottom"] - photo["top"] >= 120, photo
    assert photo["bottom"] <= band["top"] + 1, "the band sits under the photo"
    solid = p.page.evaluate("""() => { const b = document.querySelector('.me-offers-card__band');
        const probe = document.createElement('i'); probe.style.background = 'var(--c-primary)'; document.body.appendChild(probe);
        const want = getComputedStyle(probe).backgroundColor; probe.remove(); return getComputedStyle(b).backgroundColor === want; }""")
    assert solid, "the band is the solid primary colour of the palette"
    assert p.text(CARD + " [data-offers-range]").strip() and p.text(CARD + " [data-offers-count]").strip()


def test_new_chip_on_the_photo_only_when_there_are_new_offers(app, rw, phone):
    rw.scene()
    p = phone()
    _enrich(p, today=False, requests=False, fresh=3)
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.text(CARD + " [data-offers-new]").strip() == "Mới"   # MOCKB 15/11: mau ghi chu "Moi", so luong nam o data-count
    assert p.page.get_attribute(CARD + " [data-offers-new]", "data-count") == "3"


def test_no_new_chip_when_nothing_is_new(app, rw, phone):
    rw.scene()
    q = phone()
    _enrich(q, today=False, requests=False, fresh=0)
    go(q, "/v2/me", ME_STATE.format("ready"))
    assert q.count(CARD + " [data-offers-new]") == 0


def test_two_requests_are_chips_all_visible_without_a_tap(app, rw, phone):
    rw.scene()
    p = phone()
    _enrich(p, today=False)
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-request-option]") == 2
    assert p.visible("[data-request-option]"), "chips need no opening tap"
    assert p.page.eval_on_selector_all("[data-request-option][aria-current='true']", "e => e.length") == 1
    first, card = rect(p, "[data-request-picker]"), rect(p, CARD)
    assert first["bottom"] <= card["top"], "the chips sit above the card"
    assert p.page.evaluate("document.documentElement.scrollWidth") <= 390


def test_one_request_has_no_chips(app, rw, phone):
    rw.scene()
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-request-picker]") == 0


def test_today_is_capped_at_three_rows_with_icon_and_badge(app, rw, phone):
    rw.scene()
    p = phone()
    _enrich(p, requests=False)
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-today-row]") == 3, "four items in the JSON, three drawn"
    assert p.count("[data-today-row] [data-row-icon] svg") == 3
    assert p.text("[data-today-row][data-kind='viewing'] [data-today-badge='time']").strip() == "10:00"
    assert p.count("[data-today-row][data-kind='debrief'] [data-today-badge='new']") == 1
    today, card = rect(p, "[data-today]"), rect(p, CARD)
    assert card["bottom"] <= today["top"], "mau B: the offers card is above Today"


def test_whole_hub_fits_one_390x844_screen_without_scrolling(app, rw, phone):
    rw.scene()
    p = phone()
    _enrich(p)          # worst usual case: two requests, three Today rows, the card, four doors
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.page.evaluate("document.documentElement.scrollHeight") <= 844
    assert p.count(".actionbar[data-chrome] .actionbar__btn") == 0, "no bottom action button on the hub"


def test_content_starts_below_the_telegram_top_inset(app, rw, phone):
    rw.scene()
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    p.page.evaluate("document.documentElement.style.setProperty('--tg-safe-area-inset-top', '60px');"
                    "document.documentElement.style.setProperty('--tg-content-safe-area-inset-top', '43px')")
    p.page.wait_for_timeout(100)
    top = p.page.evaluate("document.querySelector('[data-greeting]').getBoundingClientRect().top")
    assert top >= 103, ("greeting must sit below the 103 px Telegram header", top)


# MOCKB 15/11 (Khanh quyet): ba chu cua mau B phai co dung nguyen van tren trang chinh khach.
def test_three_mock_texts_are_exact_in_the_hub(app, rw, phone):
    rw.scene()
    p = phone()
    _enrich(p, today=False, requests=False, fresh=2)
    go(p, "/v2/me", ME_STATE.format("ready"))
    name = p.text("[data-greeting] [data-avatar]").strip()      # chu cai dau cua ten
    greeting = p.text("[data-greeting-text]").strip()
    assert greeting.startswith("Chào ") and len(greeting) > len("Chào "), greeting
    assert "{name}" not in greeting and name
    assert p.text(CARD + " [data-offers-new]").strip() == "Mới"
    assert p.text(CARD + " [data-offers-unit]").strip() == "VND / tháng"


def test_three_mock_texts_exist_in_all_five_languages_with_english_as_source():
    from renter import renter_text
    en = renter_text.hub_texts("en")
    assert (en["hub_new_badge"], en["hub_price_unit"], en["hub_greeting"]) == ("New", "VND / month", "Hi, {name}")
    vi = renter_text.hub_texts("vi")
    assert (vi["hub_new_badge"], vi["hub_price_unit"], vi["hub_greeting"]) == ("Mới", "VND / tháng", "Chào {name}")
    for lang in ("ru", "zh", "ko"):
        t = renter_text.hub_texts(lang)
        for key in ("hub_new_badge", "hub_price_unit", "hub_greeting"):
            assert t[key] and t[key] != en[key], (lang, key)
        assert "{name}" in t["hub_greeting"] and "VND" in t["hub_price_unit"]

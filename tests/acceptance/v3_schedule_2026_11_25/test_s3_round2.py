"""v3 Lich ranh, round 2 (Opus, 26/11/2026): Khanh's choice for screen 05 + photo fallback.
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it; change product code only.

Decisions (coordinator relay, Khanh by popup 26/11):
- Screen 05 (no free hour) uses copy B, which names all three reasons a hour is closed. Screens 05b, 06, 07 keep copy A.
- A home photo that fails to load falls back to the empty photo tile, never the browser's broken-image glyph.
Measured bugs pinned here (shot 05-het-gio-light.png 25/11): the body read "Gio xem cua 3 ban chon" (noun missing) and
the body text overlapped the "Ve man so sanh" button.
"""
from s3_harness import STATE, L, T, app, phone, pick_homes, ready, rewrite_hook, rw, schedule_api  # noqa: F401

NOSLOTS_B = {
    "vi": "Trong 7 ngày tới, giờ xem của {homes} bạn chọn đã qua, đã có người đặt, hoặc cách bây giờ chưa đủ 4 tiếng. "
          "Bạn có thể chọn thêm căn khác.",
    "en": "Over the next 7 days, the viewing hours of the {homes} you picked have passed, are already booked, "
          "or are less than 4 hours away. You can pick more homes.",
}
HOMES_PHRASE = {"vi": "{n} căn", "en": "{n} homes"}


def _noslots(app, rw, phone, lang):
    rid, _, _ = rw.scene(lang=lang)
    pick_homes(app, rid, L, T)
    n = schedule_api(app, rid)["summary"]["homes"]
    assert n >= 2, "scene must hold several homes so the plural phrase is checked"

    def none_free(body):
        for s in body["slots"]:
            s["state"], s["selected"] = "too_soon", False
    p = phone(hook=rewrite_hook(none_free), lang=lang)
    p.go("/v3/schedule/" + rid, STATE.format("noslots"))
    return p, n


def _body_text(p):
    return " ".join(p.page.locator("[data-schedule3] [data-state-block] p").first.inner_text().split())


def test_screen_05_uses_copy_b_with_the_home_count_and_noun_vi(app, rw, phone):
    p, n = _noslots(app, rw, phone, "vi")
    want = NOSLOTS_B["vi"].format(homes=HOMES_PHRASE["vi"].format(n=n))
    assert _body_text(p) == want


def test_screen_05_uses_copy_b_en(app, rw, phone):
    p, n = _noslots(app, rw, phone, "en")
    want = NOSLOTS_B["en"].format(homes=HOMES_PHRASE["en"].format(n=n))
    assert _body_text(p) == want


def test_screen_05_ru_zh_ko_have_their_own_copy_b():
    import importlib
    rt = importlib.import_module("renter.renter_text")
    en = rt.public_schedule_texts("en")["s3_noslots_body"]
    assert "4" in en and "7" in en
    for lang in ("ru", "zh", "ko"):
        txt = rt.public_schedule_texts(lang)["s3_noslots_body"]
        assert txt != en, f"{lang} copy must be translated, not English"
        assert "4" in txt and "7" in txt, f"{lang} copy B must keep the 7 days and the 4 hours"


def test_screen_05b_names_the_real_shortlist_button():
    """The comparison screen's button is offer_shortlist (vi "Lưu", en "Shortlist"); "Ưng ý"/"Like" exists nowhere else."""
    import importlib
    rt = importlib.import_module("renter.renter_text")
    for lang in ("vi", "en", "ru", "zh", "ko"):
        texts = rt.public_schedule_texts(lang)
        button = [v for k, v in vars(rt).items() if isinstance(v, dict) and isinstance(v.get(lang), dict)
                  and "offer_shortlist" in v[lang]][0][lang]["offer_shortlist"]
        assert button in texts["s3_nohome_body"], f"{lang}: 05b must name the button '{button}'"
    assert "Ưng ý" not in rt.public_schedule_texts("vi")["s3_nohome_body"]


def test_english_counts_of_one_are_singular(app, rw, phone):
    from s3_harness import MAIN, slot_sel, vn_ts
    rid, p = ready(app, rw, phone, lang="en")
    p.tap(slot_sel(vn_ts(0, 15)))
    assert p.page.locator(MAIN).first.inner_text().strip() == "Send 1 free hour"
    tile = " ".join(p.text("[data-s3-sum]").split())
    assert "1 free hour picked" in tile and "free hours" not in tile, tile
    assert "1 day" in tile and "1 days" not in tile, tile


SUB_ONE = "Chọn mọi giờ bạn rảnh. Môi giới sẽ chốt một giờ."
SUB_MANY = "Chọn mọi giờ bạn rảnh. Mỗi môi giới sẽ chốt một giờ."


def test_sub_says_each_agent_confirms_one_hour_when_homes_span_agents(app, rw, phone):
    """Khanh 26/11 "kiem roi doi neu dung". Measured in renter/renter_schedule.py: confirm() books per (request, broker)
    intent and refuses another broker's booked hour within 1 h, so two agents each confirm their own hour."""
    rid, p = ready(app, rw, phone)
    assert schedule_api(app, rid)["summary"]["brokers"] >= 2
    assert " ".join(p.text(".s3-sub, [data-s3-sub]").split()) == SUB_MANY


def test_sub_keeps_the_single_agent_sentence_for_one_agent(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)
    assert schedule_api(app, rid)["summary"]["brokers"] == 1
    p = phone()
    p.go("/v3/schedule/" + rid, '[data-schedule3][data-schedule-state="ready"]')
    assert " ".join(p.text(".s3-sub, [data-s3-sub]").split()) == SUB_ONE


def test_sub_many_is_translated():
    import importlib
    rt = importlib.import_module("renter.renter_text")
    texts = {lang: rt.public_schedule_texts(lang) for lang in ("en", "vi", "ru", "zh", "ko")}
    key = [k for k, v in texts["vi"].items() if v == SUB_MANY]
    assert key, "vi copy for several agents missing"
    for lang in ("ru", "zh", "ko"):
        assert texts[lang][key[0]] not in (texts["en"][key[0]], texts[lang]["s3_sub"]), lang
    assert texts["en"][key[0]] != texts["en"]["s3_sub"]


def test_send_button_counts_free_hours_vi(app, rw, phone):
    from s3_harness import MAIN, slot_sel, vn_ts
    rid, p = ready(app, rw, phone)
    p.tap(slot_sel(vn_ts(0, 15)))
    assert p.page.locator(MAIN).first.inner_text().strip() == "Gửi 1 giờ rảnh"
    p.tap(slot_sel(vn_ts(0, 16)))
    assert p.page.locator(MAIN).first.inner_text().strip() == "Gửi 2 giờ rảnh"


def test_screen_05_body_does_not_overlap_the_button(app, rw, phone):
    p, _ = _noslots(app, rw, phone, "vi")
    body = p.page.locator("[data-schedule3] [data-state-block] p").first.bounding_box()
    btn = p.page.locator("[data-schedule3] [data-state-block] button").first.bounding_box()
    assert body["y"] + body["height"] <= btn["y"] + 0.5, f"text {body} overlaps button {btn}"


def test_broken_home_photo_falls_back_to_the_empty_tile(app, rw, phone):
    def break_first_photo(body):
        body["homes"][0]["thumb"] = "/static/v3/__no_such_photo__.jpg"
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone(hook=rewrite_hook(break_first_photo))
    p.go("/v3/schedule/" + rid, '[data-schedule3][data-schedule-state="ready"]')
    first = p.page.locator("[data-schedule-home]").first
    first.locator("[data-photo-empty]").wait_for(state="visible", timeout=4000)
    broken = p.page.evaluate("""() => [...document.querySelectorAll('[data-schedule3] [data-schedule-home] img')]
        .filter(i => i.complete && i.naturalWidth === 0 && i.offsetParent !== null).length""")
    assert broken == 0, "a failed photo still shows the broken-image glyph"

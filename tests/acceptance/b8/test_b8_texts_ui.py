"""B8 spec 2 + 4 and the repo UI rules: the wording keys in five languages (en + vi checked for meaning, ru / zh / ko
must exist), the admin screen /v2/admin/reviews (reached from /admin, wins the router over /admin/:group, four states,
colours only through tokens, network only through the API layer) and the review step of the renter debrief page.
G10: ideas, not whole sentences.
"""
import re

import pytest

from b8_harness import REVIEW_TAGS, ROOT, prod

V2 = ROOT / "webapp" / "static" / "v2"
KEYS = ("review_ask", "review_skip", "review_optional", "review_send", "review_thanks") + tuple(
    "review_tag_" + code for code in REVIEW_TAGS)
EN_WORD = {"on_time": "time", "as_described": "listing", "helpful": "help", "no_pressure": "pressure",
           "late": "late", "not_as_described": "listing", "pushy_deposit": "deposit", "extra_fees": "fee"}
VI_WORD = {"on_time": "giờ", "as_described": "mô tả", "helpful": "nhiệt tình", "no_pressure": "ép",
           "late": "muộn", "not_as_described": "mô tả", "pushy_deposit": "cọc", "extra_fees": "phí"}


def _text(kind, lang, **slots):
    rt = prod("renter.renter_text")
    assert kind in rt._TEXT[lang], f"renter_text {lang} has no {kind}"
    return rt.get(kind, lang, **slots)


@pytest.mark.parametrize("lang", ["en", "vi", "ru", "zh", "ko"])
def test_every_review_key_exists_in_every_language(lang):
    rt = prod("renter.renter_text")
    missing = [k for k in KEYS if k not in rt._TEXT[lang] or not str(rt._TEXT[lang][k]).strip()]
    assert not missing, f"{lang} misses {missing}"


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_the_question_names_the_broker_and_says_it_stays_private(lang):
    got = _text("review_ask", lang, broker="Linh Trần", at="09:00 04/11")
    assert "Linh Trần" in got, got
    low = got.lower()
    if lang == "en":
        assert "agent" in low and "broker" not in low.replace("linh trần", "") and re.search(r"\b(not|n't|never)\b", low) and "see" in low, got
    else:
        assert "môi giới" in low and "không" in low and ("thấy" in low or "xem" in low), got


@pytest.mark.parametrize("lang,words", [("en", EN_WORD), ("vi", VI_WORD)])
def test_chip_labels_carry_their_meaning_and_are_distinct(lang, words):
    labels = {code: _text("review_tag_" + code, lang) for code in REVIEW_TAGS}
    for code, word in words.items():
        assert word in labels[code].lower(), (lang, code, labels[code])
    assert len(set(labels.values())) == len(labels), labels


def test_en_and_vi_are_different_texts():
    for kind in ("review_ask", "review_optional", "review_thanks"):
        assert _text(kind, "en", broker="A", at="x") != _text(kind, "vi", broker="A", at="x"), kind


def test_skip_and_send_words():
    assert "skip" in _text("review_skip", "en").lower() and "bỏ qua" in _text("review_skip", "vi").lower()
    assert "send" in _text("review_send", "en").lower() and "gửi" in _text("review_send", "vi").lower()


# ---- the admin screen ----------------------------------------------------------------------------------------------------

def _scripts():
    """The v2 page scripts in the order index.html loads them."""
    html = (V2 / "index.html").read_text(encoding="utf-8")
    return [V2 / name for name in re.findall(r'src="/static/v2/([\w.-]+\.js)"', html)]


def _routes():
    out = []
    for f in _scripts():
        for m in re.finditer(r"App\.route\(\s*'([^']+)'", f.read_text(encoding="utf-8")):
            out.append((m.group(1), f, m.start()))
    return out


def _first_match(path):
    """The router: first registered pattern wins (router.js match)."""
    for pattern, f, pos in _routes():
        rx = "^" + re.sub(r":([a-z]+)", r"([^/]+)", pattern) + "$"
        if re.match(rx, path):
            return pattern, f, pos
    return None


def _review_page_code():
    hit = _first_match("/admin/reviews")
    assert hit and hit[0] == "/admin/reviews", f"/v2/admin/reviews must open its own screen, router gives {hit and hit[0]}"
    text = hit[1].read_text(encoding="utf-8")
    nxt = text.find("App.route(", hit[2] + 10)
    return hit[1], text[hit[2]: nxt if nxt > 0 else len(text)]


def test_admin_reviews_route_wins_over_the_group_route():
    _review_page_code()
    detail = _first_match("/admin/reviews/77000101")
    assert detail and detail[0].startswith("/admin/reviews/"), f"the broker detail has its own route, got {detail}"


def test_admin_hub_links_to_the_reviews_screen():
    text = (V2 / "pages-admin.js").read_text(encoding="utf-8")
    start = text.find("App.route('/admin',")
    assert start >= 0
    seg = text[start: text.find("App.route(", start + 10)]
    assert "/admin/reviews" in seg, "the /admin screen has a row to /admin/reviews (2 taps from the hub)"


def test_admin_reviews_screen_has_the_four_states():
    _, code = _review_page_code()
    assert "UI.load(" in code, "loading + error through UI.load"
    assert re.search(r"empty|EMPTY|Chưa có", code), "an empty state"
    assert re.search(r"errorHtml|401|sessionExpired", code), "a session-expired (401) state"


def test_admin_reviews_files_use_tokens_and_the_api_layer():
    f, _ = _review_page_code()
    text = f.read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", text), f"hex colour in {f.name}"
    for banned in ("fetch(", "window.Telegram", "location.search", "XMLHttpRequest"):
        assert banned not in text, f"{banned} in {f.name}"
    api = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "/api/admin/reviews" in api, "the API layer has the admin reviews call"
    for other in V2.glob("*.js"):
        if other.name != "api2.js":
            assert "/api/admin/reviews" not in other.read_text(encoding="utf-8"), f"URL outside api2.js: {other.name}"


def test_admin_reviews_has_no_bottom_button():
    _, code = _review_page_code()
    assert "actionbar" not in code.lower() and "ActionBar" not in code, "a summary list has no bottom button"


# ---- the renter debrief page: the review step --------------------------------------------------------------------------

def test_debrief_page_shows_the_review_step_through_the_api_layer():
    page = (V2 / "pages-debrief.js").read_text(encoding="utf-8")
    assert "review_due" in page, "the debrief page reads review_due"
    api = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "/api/renter/review/" in api, "the API layer posts the review"
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", page)
    for banned in ("fetch(", "window.Telegram", "location.search"):
        assert banned not in page, banned

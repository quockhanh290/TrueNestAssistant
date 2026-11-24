"""KHO-V3 (Khanh 23/11/2026, decision 78; spec .coord/kho-v3/spec.md): /kho in the v3 look (palette cl, light/dark)
and the "many prices" story of a merged home, approved mock ui/mock-kho-v3-2026-11-23 + ui/mock-kho-gia-2026-11-22.
Decision 78 wording (verbatim): "Đừng ghi là gộp từ n tin, ghi là có n môi giới đăng tin này ở các mức giá khác nhau,
tin có mức giá tốt nhất được chọn hiển thị." n counts distinct brokers, one sentence per case (popup "Theo từng ca")."""
import json
import os
import re
import shutil
import subprocess

import pytest

from kho_public_harness import A, B, C, D, HASH, NAMES, add, db, flip  # noqa: F401
from test_api import Web, seed  # noqa: F401

import webapp.server as server  # noqa: E402
import kho_public  # noqa: E402

from db import public_stock as ps  # noqa: E402

STATIC = os.path.join(os.path.dirname(server.__file__), "static")
KHO = os.path.join(STATIC, "kho")
NODE = shutil.which("node")
HERE = os.path.dirname(__file__)


def _read(*parts):
    with open(os.path.join(STATIC, *parts), encoding="utf-8") as fh:
        return fh.read()


@pytest.fixture
def web(db, monkeypatch):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    kho_public.reset()
    w = Web()
    yield w
    w.close()
    kho_public.reset()


# ---- data: distinct broker count -------------------------------------------------------------------------------------

def test_a_card_counts_distinct_brokers_not_posts(db):
    """Same home: A posts twice (13M, 12M), B once (11M) -> 3 copies, 2 brokers."""
    add(db, "a1", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "a2", A, hashes=[HASH[0], flip(HASH[1], 2)], price_vnd=12_000_000)
    add(db, "b1", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=11_000_000)
    out = ps.public_stock(db)
    assert len(out) == 1, [e["id"] for e in out]
    assert out[0]["copies"] == 3 and out[0]["broker_count"] == 2


def test_a_single_post_has_broker_count_one(db):
    add(db, "solo", A)
    assert ps.public_stock(db)[0]["broker_count"] == 1


def test_broker_count_never_leaks_who(db, web):
    add(db, "dear", A, hashes=[HASH[0], HASH[1]], price_vnd=13_000_000)
    add(db, "cheap", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=11_000_000)
    for url in ("/api/kho", "/api/kho/cheap"):
        status, body, _ = web.get(url)
        assert status == 200
        text = body if isinstance(body, str) else json.dumps(body)
        assert str(A) not in text and str(B) not in text and NAMES[A] not in text, url
    status, body, _ = web.get("/api/kho/cheap")
    data = json.loads(body) if isinstance(body, str) else body
    assert data["broker_count"] == 2


# ---- shell: v3 tokens, self-hosted fonts -----------------------------------------------------------------------------

def test_the_shell_uses_v3_tokens_and_no_v2_tokens(web):
    status, html, _ = web.get("/kho")
    assert status == 200
    assert "/static/v3/tokens.css" in html
    assert "/static/v2/tokens.css" not in html
    assert "fonts.googleapis" not in html and "fonts.gstatic" not in html


def test_fonts_are_self_hosted():
    css = _read("kho", "kho.css")
    faces = re.findall(r"@font-face\s*\{[^}]*\}", css)
    families = {re.search(r"font-family:\s*'([^']+)'", f).group(1) for f in faces}
    assert {"Be Vietnam Pro", "Space Grotesk"} <= families, families
    for f in faces:
        url = re.search(r"url\(([^)]+)\)", f).group(1).strip("'\"")
        assert url.startswith("/static/") and url.endswith(".woff2"), url
        assert os.path.exists(os.path.join(STATIC, url[len("/static/"):])), url


def test_no_colour_codes_in_kho_files():
    for name in ("kho.css", "kho-ui.js", "kho-data.js", "kho-i18n.js"):
        src = _read("kho", name)
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src), name
        assert not re.search(r"rgba?\(|hsla?\(", src), name


def test_kho_css_reads_v3_token_names():
    """The v3 palette is the one in tokens.css (:root = cl). kho.css must read variables tokens.css defines."""
    tokens = _read("v3", "tokens.css")
    defined = set(re.findall(r"(--[\w-]+)\s*:", tokens))
    css = _read("kho", "kho.css")
    own = set(re.findall(r"(--[\w-]+)\s*:", css))
    used = set(re.findall(r"var\((--[\w-]+)", css))
    missing = sorted(used - defined - own)
    assert not missing, missing


# ---- data layer in node: the price story ------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def node_out():
    if not NODE:
        pytest.skip("node not installed")
    run = subprocess.run([NODE, os.path.join(HERE, "kho_v3_node.js"), KHO], capture_output=True, text=True,
                         encoding="utf-8", timeout=30)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_price_story_exists(node_out):
    assert node_out["hasPriceStory"], "KhoData.priceStory(entry, lang) is missing (spec 3)"


def test_a_single_post_tells_no_story(node_out):
    assert node_out["story"]["single"]["vi"] is None


def test_many_brokers_many_prices_uses_khanh_words(node_out):
    s = node_out["story"]["manyBrokersManyPrices"]["vi"]
    assert s["kind"] == "brokers_prices"
    assert s["text"] == ("Có 2 môi giới đăng tin này ở các mức giá khác nhau. "
                         "Tin có mức giá tốt nhất được chọn hiển thị.")
    assert [p["price_vnd"] for p in s["prices"]] == [12_500_000, 13_500_000]
    assert [p["count"] for p in s["prices"]] == [2, 1]
    assert [p["best"] for p in s["prices"]] == [True, False]
    assert node_out["money13"] in s["listLine"] and s["listLine"].startswith("Còn được rao ở")


def test_many_brokers_one_price(node_out):
    s = node_out["story"]["manyBrokersOnePrice"]["vi"]
    assert s["kind"] == "brokers_same_price"
    assert s["text"] == "Có 2 môi giới đăng tin này cùng giá."
    assert s["listLine"] is None, "one price: nothing else to list on the row"


def test_one_broker_many_prices(node_out):
    s = node_out["story"]["oneBrokerManyPrices"]["vi"]
    assert s["kind"] == "one_broker_prices"
    assert s["text"] == "Môi giới đã rao căn này ở 2 mức giá, hiện giá tốt nhất."
    assert node_out["money13"] in s["listLine"]


def test_a_suspect_price_is_listed_and_flagged_not_hidden(node_out):
    s = node_out["story"]["suspect"]["vi"]
    by = {p["price_vnd"]: p for p in s["prices"]}
    assert by[175_000_000]["suspect"] is True and by[13_500_000]["suspect"] is False
    assert by[12_500_000]["best"] is True
    assert node_out["money175"] not in s["listLine"], "the row lists the normal other prices only"
    assert s.get("suspectLine") and "có thể sai" in s["suspectLine"]


def test_the_story_is_translated_in_every_language(node_out):
    for case in ("manyBrokersManyPrices", "manyBrokersOnePrice", "oneBrokerManyPrices"):
        texts = {lang: node_out["story"][case][lang]["text"] for lang in node_out["story"][case]}
        assert len(set(texts.values())) == 5, (case, texts)
        assert all(t and t.strip() for t in texts.values())
        assert all("{" not in t for t in texts.values()), "placeholders filled"


def test_every_key_is_translated(node_out):
    assert node_out["notTranslated"] == []


def test_no_merged_from_n_posts_wording_left(node_out):
    """Decision 78: never "Gộp từ n tin" again."""
    assert not [v for v in node_out["viValues"] if re.search(r"(?i)gộp từ", v)]


# ---- browser: the approved screens draw the story ---------------------------------------------------------------------

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def page(web, db):
    # 3 posts, 2 brokers (A twice). Not 3 brokers: photos shared by >= 3 brokers count as common photos
    # (same_unit COMMON_BROKERS), so a 3-broker fixture would not merge on photos alone.
    add(db, "a1", A, hashes=[HASH[0], HASH[1]], price_vnd=13_500_000)
    add(db, "a2", A, hashes=[HASH[0], flip(HASH[1], 2)], price_vnd=12_500_000)
    add(db, "b1", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=12_500_000)
    add(db, "solo", D, hashes=[HASH[2], HASH[3]], price_vnd=9_000_000)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="6"/>'
    with pw.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:
            pytest.skip("chromium not available: %s" % exc)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="vi-VN")
        pg = ctx.new_page()
        pg.route("**/cdn.truenest.test/**", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body=svg))
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.base = "http://127.0.0.1:%d" % web.port
        yield pg
        browser.close()


def _card_id(page):
    return [e for e in ps.public_stock(kho_public.DB_PATH) if e["copies"] == 3][0]["id"]


def test_list_row_tells_the_other_price(page):
    page.goto(page.base + "/kho?view=list")
    page.wait_for_selector(".group .row")
    rows = page.locator(".group .row")
    assert rows.count() == 2
    text = page.inner_text(".group")
    assert "Còn được rao ở 13,5tr" in text
    assert "Gộp từ" not in text
    assert page.errors == []


def test_detail_story_and_price_sheet(page):
    cid = _card_id(page)
    page.goto(page.base + "/kho/" + cid)
    page.wait_for_selector(".mk")
    body = page.inner_text("#kho")
    assert "Có 2 môi giới đăng tin này ở các mức giá khác nhau" in body
    assert "Gộp từ" not in body
    page.click("[data-act=prices]")
    page.wait_for_selector(".sheet")
    sheet = page.inner_text(".sheet")
    assert "12,5tr" in sheet and "13,5tr" in sheet and "Giá tốt nhất" in sheet
    assert "0901234567" not in page.inner_text("body") and NAMES[A] not in sheet, "the sheet never names who"
    assert page.errors == []


def test_single_home_has_no_story_line(page):
    page.goto(page.base + "/kho/solo")
    page.wait_for_selector(".mk")
    assert page.locator("[data-act=prices]").count() == 0
    assert "môi giới đăng tin này" not in page.inner_text("#kho")


def test_dark_scheme_follows_the_device(page):
    page.emulate_media(color_scheme="light")
    page.goto(page.base + "/kho")
    page.wait_for_selector(".hm-t")
    light = page.evaluate("getComputedStyle(document.body).backgroundColor")
    page.emulate_media(color_scheme="dark")
    page.goto(page.base + "/kho")
    page.wait_for_selector(".hm-t")
    assert page.evaluate("document.documentElement.getAttribute('data-scheme')") == "dark"
    dark = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert light != dark
    assert page.errors == []


# ---- KHO-V3 1b: gaps found when grading the screenshots against the mock (23/11) --------------------------------------

def test_list_chips_match_mock_and_fit_390(page):
    page.goto(page.base + "/kho?view=list")
    page.wait_for_selector(".group:not([aria-busy]) .row")
    texts = [t.strip() for t in page.locator("button.chip[data-act=sheet]").all_inner_texts()]
    assert any("Bộ lọc" in t for t in texts), texts
    assert any(t.replace(" ", "").endswith("PN") for t in texts), texts
    assert not any("Phòng ngủ" in t for t in texts), texts
    # The chip row may scroll sideways (6 chips: Loai nha + sort kept from K3c); the page itself never does.
    assert page.evaluate("() => document.documentElement.scrollWidth <= 390")


def test_list_row_shows_update_date(page):
    page.goto(page.base + "/kho?view=list")
    page.wait_for_selector(".group:not([aria-busy]) .row")
    for text in page.locator(".group .row").all_inner_texts():
        assert re.search(r"\b\d{1,2}/\d{1,2}\b", text), text


def test_home_hero_has_city_and_update_line(page):
    page.goto(page.base + "/kho")
    page.wait_for_selector(".hm-n")
    hero = page.evaluate("() => document.querySelector('.hm-n').closest('section,div.hero,div.card,div').innerText")
    assert "Đà Nẵng" in hero and re.search(r"[Cc]ập nhật", hero), hero


def test_detail_bottom_button_is_pinned_in_the_first_view(page):
    page.goto(page.base + "/kho/" + _card_id(page))
    page.wait_for_selector(".bar")
    box = page.locator(".bar").bounding_box()
    assert box and box["y"] + box["height"] <= 844 + 1 and box["y"] >= 844 - 140, box

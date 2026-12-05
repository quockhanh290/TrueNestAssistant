"""Trang cong khai /s/<token> ve mau B (s1-list), 15/11/2026.

Luat moi: (1) anh dau luon la ban thu nho, ban goc chi o data-full; (2) moi <img> co width/height;
(3) danh sach co dau trang kieu B: 5 chip tron EN VI RU ZH KO, chip 'con N ngay', tieu de 'N can cho ban',
the moi gioi, the noi bat (anh + gia + 3 o thong so), muc 'Can khac' voi n-1 dong; (4) chu moi du 5 ngon ngu.
Chay trang that qua render_share_page tren DB tam (world cua DESCSRC)."""
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
DESCSRC = HERE.parent / "descsrc"
if str(DESCSRC) not in sys.path:
    sys.path.insert(0, str(DESCSRC))

from descsrc_harness import BROKER, world  # noqa: E402,F401


def _photo(i):
    return {"id": f"p_{i:032x}", "telegram_file_id": "", "web_url": f"/media/{i:032x}.jpg"}


def _page(world, n_listings, lang="en", photos=True, token_kw=None):
    from db import share as share_db
    from webapp import share
    ids = []
    for i in range(n_listings):
        lid = world.listing(description="x")
        if photos:
            import json
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(world.path)) as c:
                c.execute("UPDATE tg_listings SET photos=? WHERE id=?",
                          (json.dumps([_photo(i * 2 + 1), _photo(i * 2 + 2)]), lid))
                c.commit()
        ids.append(lid)
    token = share_db.create_share_page(BROKER, ids, title="", lang=lang, **(token_kw or {}))
    html, status = share.render_share_page(token, lang)
    assert status == 200
    return html


def _imgs(html):
    return re.findall(r"<img\b[^>]*>", html)


def test_first_photo_is_the_thumbnail_on_a_single_home_page(world):
    html = _page(world, 1)
    first = [t for t in _imgs(html) if 'class="map"' not in t][0]
    src = re.search(r' src="([^"]+)"', first).group(1)
    full = re.search(r'data-full="([^"]+)"', first).group(1)
    assert src.endswith(".thumb.jpg"), first
    assert full == src[:-len(".thumb.jpg")], "the original stays only as the onerror fallback"
    assert 'fetchpriority="high"' in first and 'loading="lazy"' not in first


def test_every_img_has_width_and_height(world):
    for n in (1, 3):
        for tag in _imgs(_page(world, n)):
            assert re.search(r' width="\d+"', tag) and re.search(r' height="\d+"', tag), tag


def test_list_page_feature_photo_is_a_thumbnail(world):
    html = _page(world, 3)
    feature = html[html.index("data-feature"):]
    first = _imgs(feature)[0]
    assert re.search(r' src="[^"]+\.thumb\.jpg"', first), first


def test_list_header_is_the_b_look(world):
    html = _page(world, 3)
    nav = re.search(r'<nav class="langsw".*?</nav>', html, re.S).group(0)
    assert re.findall(r">(EN|VI|RU|ZH|KO)<", nav) == ["EN", "VI", "RU", "ZH", "KO"]
    assert "data-expires" in html and "days left" in html
    assert "<h1>3 homes selected for you</h1>" in html
    assert "rt-brand" not in html.split('id="v-can-1"')[0], "no brand block above the list"
    assert "data-broker-card" in html.split('id="v-can-1"')[0]


def test_list_has_feature_card_and_more_homes_rows(world):
    html = _page(world, 4)
    listing = html.split('id="v-can-1"')[0]
    assert listing.count("data-feature ") + listing.count("data-feature>") == 1
    assert listing.count('class="lrow"') == 3, "feature card = home 1, the other 3 are rows"
    assert re.search(r'More homes</h2>|More homes<small>', listing)
    assert listing.count('class="spec"') == 4 and "class=\"spec-grid spec-grid--3\"" not in listing, "one row of 4 cells: bedrooms, bathrooms, area, furnishing (05/12)"


@pytest.mark.parametrize("lang,days,more", [
    ("vi", "còn 30 ngày", "Thêm căn khác"), ("en", "30 days left", "More homes"),
    ("ko", "30일 남음", "다른 집"), ("zh", "还剩 30 天", "更多房源"), ("ru", "осталось дней: 30", "Другие варианты")])
def test_new_words_exist_in_five_languages(world, lang, days, more):
    html = _page(world, 3, lang=lang)
    assert days in html and more in html
    assert "{n}" not in html


def test_vi_new_words_pass_the_pronoun_scan():
    """Chu vi moi khong chua xung ho (anh/chi/em/minh...)."""
    from webapp import share
    for w in share._LIST_TEXT.values():
        assert not re.search(r"\b(anh|chị|em|mình|tôi|quý)\b", w[0], re.I), w[0]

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
    # SREDESIGN 07/12: the Rc logo <img> opens the page now; the first HOME photo is the first one that carries data-full
    first = [t for t in _imgs(html) if "data-full=" in t][0]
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
    # SREDESIGN 07/12: no feature card any more; the first row of the many-homes page carries the first photo
    html = _page(world, 3)
    rows = html[html.index('class="s2-rows"'):]
    first = _imgs(rows)[0]
    assert re.search(r' src="[^"]+\.thumb\.jpg"', first), first


def test_list_header_is_the_b_look(world):
    # SREDESIGN 07/12: logo head (every view), heading, broker block with the days-left box, one row per home
    html = _page(world, 3)
    nav = re.search(r'<div class="rt-langmenu">.*?</div>', html, re.S).group(0)     # the dropdown list of the five chips
    assert re.findall(r">(EN|VI|RU|ZH|KO)<", nav) == ["EN", "VI", "RU", "ZH", "KO"]
    assert "data-expires" in html and "days left" in html
    assert "<h1>3 homes selected for you</h1>" in html
    listing = html.split('id="v-can-1"')[0]
    assert "s2-logo" in listing and "TrueNest" in listing, "logo head above the list"
    assert 'class="s2-mb"' in listing and "data-broker-card" not in listing, "picked-by block; contact ways live on the detail"


def test_list_has_one_row_per_home_and_no_feature_card(world):
    html = _page(world, 4)
    listing = html.split('id="v-can-1"')[0]
    assert "data-feature" not in listing and "More homes" not in listing
    assert listing.count('class="lrow s2-lrow"') == 4, "SREDESIGN 07/12: every home is one equal surface row"
    assert 'class="spec"' not in listing, "the spec bar lives on the detail; rows carry one icon line"


@pytest.mark.parametrize("lang,days", [
    ("vi", "ngày còn lại"), ("en", "days left"), ("ko", "일 남음"), ("zh", "剩余天数"), ("ru", "дн. осталось")])
def test_new_words_exist_in_five_languages(world, lang, days):
    # vi + en approved 07/12; ko / zh / ru are proposals awaiting approval
    html = _page(world, 3, lang=lang)
    assert days in html
    # BOOKALL 08/12 (6206abce): the page carries its client word table as JSON in data-* attributes (data-bk-t ...),
    # where "{n}" is a template the script fills; only the text a renter can read must have no unfilled slot.
    import re as _re
    # (and client templates in attributes such as «Gửi yêu cầu cho {n} căn →»): read the text between tags only
    shown = _re.sub(r"<[^>]*>", " ", _re.sub(r"(?is)<(script|style).*?</>", " ", html))
    assert "{n}" not in shown


def test_vi_new_words_pass_the_pronoun_scan():
    """Chu vi moi khong chua xung ho (anh/chi/em/minh...)."""
    from webapp import share
    for w in share._LIST_TEXT.values():
        assert not re.search(r"\b(anh|chị|em|mình|tôi|quý)\b", w[0], re.I), w[0]

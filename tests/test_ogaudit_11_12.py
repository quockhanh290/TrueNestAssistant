"""OGAUDIT 11/12 (Khanh: «căn chia sẻ từ trang môi giới cá nhân chưa có thẻ xem trước»): the /m/ listing detail and the
/m/ compare page carry the same drawn preview card as /s/ (option 1 of 07/12), with /m/ privacy (no building name)."""
import html as _html
import os
import re
import sys
from unittest.mock import patch

from PIL import Image

import db
from webapp import og_image, share
from test_ogimg_07_12 import ME, world  # noqa: F401  (pytest fixture)


def _tags(page_html):
    head = page_html.split("</head>")[0]
    tags = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[a-z:_]+)" content="([^"]*)">', head))
    return {k: _html.unescape(v) for k, v in tags.items()}


def _detail(lid, lang="vi"):
    return share.render_stock_detail(ME, db.get_listing(lid), lang, self_href="/m/nam/%s" % lid, back_href="/m/nam")


def test_m_detail_has_the_drawn_card_without_building(world):
    lid = world["mk"]([world["photos"][0]])
    og = _tags(_detail(lid))
    assert og["og:site_name"] == "TrueNest"
    assert "Azura" not in og["og:title"] and "Azura" not in og.get("og:description", "")    # /m/ privacy
    assert "15,5 triệu / tháng" in og["og:title"]
    assert og["og:description"] == "2 PN · 72 m² · Sơn Trà · Còn trống"
    key = share.stock_og_key(ME, [lid])
    assert re.fullmatch(rf"https://share\.example/media/og/{re.escape(key)}-[0-9a-f]{{12}}\.jpg", og["og:image"])
    assert og["og:image:width"] == "1200" and og["og:image:height"] == "630"
    assert og["twitter:card"] == "summary_large_image"
    name = og["og:image"].rsplit("/media/", 1)[1]
    assert og_image.serve_path(name)                       # the /media/og/ route serves it
    with Image.open(world["dir"] / "og" / name.split("/", 1)[1]) as im:
        assert im.size == (1200, 630)


def test_m_detail_english(world):
    lid = world["mk"]([world["photos"][0]])
    og = _tags(_detail(lid, "en"))
    assert "/media/og/" in og["og:image"] and "Azura" not in og["og:title"]
    assert "month" in og["og:title"]


def test_m_detail_card_failure_keeps_the_photo(world, monkeypatch):
    lid = world["mk"]([world["photos"][0]])
    monkeypatch.setattr(og_image, "ensure", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    og = _tags(_detail(lid))
    assert og["og:image"] == "https://share.example" + world["photos"][0]


def test_m_compare_has_a_card(world):
    a = world["mk"]([world["photos"][0]], price_vnd=9_500_000)
    b = world["mk"]([world["photos"][1]], price_vnd=12_000_000, district="Hải Châu")
    rows = [db.get_listing(a), db.get_listing(b)]
    page = share.render_stock_compare(ME, rows, "vi", detail_hrefs=["/m/nam/" + a, "/m/nam/" + b], back_href="/m/nam",
                                      self_href="/m/nam/so-sanh", ids="%s,%s" % (a, b))
    og = _tags(page)
    assert og["og:title"] == share.share_text.compare_n("vi", 2)
    assert "Trần Hoàng Nam" in og["og:description"] and "Azura" not in og["og:description"]
    assert re.fullmatch(r"https://share\.example/media/og/m_\d+_[A-Za-z0-9_]+-[0-9a-f]{12}\.jpg", og["og:image"])


def test_key_is_safe_and_bounded():
    assert share.stock_og_key(12, ["tg:ab-cd"]) == "m_12_tg_ab_cd"
    long = share.stock_og_key(12, ["x" * 40, "y" * 40])
    assert len(long) <= 64 and re.fullmatch(r"[A-Za-z0-9_]+", long)
    assert og_image.NAME_RE.fullmatch("og/%s-%s.jpg" % (long, "0" * 12))     # the key passes the /media/og/ name check


def test_m_route_detail_serves_the_card(world):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp"))
    from webapp import broker_page as m      # imports broker_page_copy from webapp/ (as the server runs it)
    lid = world["mk"]([world["photos"][0]])
    with patch.object(m.bp, "resolve_public", return_value="ok"), \
            patch.object(m.bp, "broker_id_for_slug", return_value=ME), \
            patch.object(m.bp, "listing_on_page", return_value=True), \
            patch.object(m.bp, "get_page", return_value={"palette": "cl", "seo_index": 1}), \
            patch.object(m, "_gate_closed", return_value=False), \
            patch.object(m.kho_public._rate, "hit", return_value=True):
        status, body, _h = m.detail_for("nam/%s" % lid, "", {}, "1.2.3.4", user_agent="TelegramBot (like TwitterBot)")
    assert status == 200
    assert "/media/og/m_" in _tags(body)["og:image"]


def test_premium_and_legal_have_tags(world):
    from webapp import legal_public, premium_page
    page = premium_page.page("vi")
    og = _tags(page[0] if isinstance(page, tuple) else page)
    assert og["og:title"] == premium_page.TEXTS["vi"]["title"]
    assert og["og:description"] == premium_page.TEXTS["vi"]["lead"]
    assert og["og:image"] == "https://share.example" + share.LANDING_OG_IMAGE
    body, status = legal_public.render("privacy", "vi")
    og = _tags(body.replace("<main>", "</head><main>", 1))
    assert status == 200 and og["og:title"] and og["og:image"].endswith(share.LANDING_OG_IMAGE)

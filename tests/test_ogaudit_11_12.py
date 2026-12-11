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


def _detail(lid, lang="vi", og_wait=10):
    return share.render_stock_detail(ME, db.get_listing(lid), lang, self_href="/m/nam/%s" % lid, back_href="/m/nam",
                                     og_wait=og_wait)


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
                                      self_href="/m/nam/so-sanh", ids="%s,%s" % (a, b), og_wait=10)
    og = _tags(page)
    assert og["og:title"] == share.share_text.compare_n("vi", 2)
    assert og["og:description"] == "9,5 – 12 triệu / tháng · Sơn Trà · Hải Châu"     # no broker read on the page path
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


def _bp():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp"))
    from webapp import broker_page as m
    return m


def test_m_page_has_a_drawn_card_with_count_name_areas_price(world):
    m = _bp()
    ph = world["photos"]
    items = [{"id": "a%d" % i, "photos": [ph[i % 4]], "area": area, "price": price, "ptype": "apartment"}
             for i, (area, price) in enumerate([("Sơn Trà", 9_000_000), ("Sơn Trà", 12_000_000), ("Hải Châu", 6_500_000)])]
    page = {"broker_id": ME, "og_image_listing_id": "a2", "og_description": "", "cover_url": "", "avatar_url": ""}
    broker = db.get_broker(ME)
    sections = [("all", "", items)]
    spec_seen = {}
    real = og_image.ensure
    og_image_ensure = lambda key, spec, wait=1.0: spec_seen.update(key=key, spec=spec) or real(key, spec, wait=10)
    with patch.object(og_image, "ensure", og_image_ensure):
        html = m._og(page, broker, items, sections, "vi")
    og = _tags(html + "</head>")
    assert og["og:site_name"] == "TrueNest"
    assert re.fullmatch(r"https://share\.example/media/og/mp_\d+_vi-[0-9a-f]{12}\.jpg", og["og:image"])
    spec = spec_seen["spec"]
    assert spec["price_big"] == "3" and spec["price_small"] == "căn cho thuê ở Đà Nẵng"
    assert spec["name"] == "Trần Hoàng Nam" and spec["initial"] == "T" and spec["avatar"] is None
    assert spec["photos"][0] == ph[2]                          # the picked og listing first
    assert spec["specs"] == [["home", "Sơn Trà · Hải Châu"], ["tag", "từ 6,5 triệu / tháng"]]


def test_m_page_without_listings_keeps_the_landing_image(world):
    m = _bp()
    page = {"broker_id": ME, "og_image_listing_id": "", "og_description": "", "cover_url": "", "avatar_url": ""}
    og = _tags(m._og(page, db.get_broker(ME), [], [], "vi") + "</head>")
    assert og["og:image"].endswith(share.LANDING_OG_IMAGE)


def test_avatar_photo_and_initial_both_draw(world):
    base = {"lang": "vi", "kind": "many", "photos": [world["photos"][0]], "price_big": "3", "price_small": "căn",
            "name": "Nam", "specs": [], "status": None, "initial": "N"}
    for avatar in (None, world["photos"][1], "/media/khong-co.jpg"):
        data = og_image.render(dict(base, avatar=avatar))
        assert data[:2] == b"\xff\xd8"


def test_m_404_and_expired_s_link_have_the_landing_image(world):
    m = _bp()
    og = _tags(m.not_found_html("vi"))
    assert og["og:image"].endswith(share.LANDING_OG_IMAGE) and og["og:title"] == "TrueNest"
    body, status = share.render_share_page("khongcotoken1")
    og = _tags(body)
    assert status == 404 and og["og:image"].endswith(share.LANDING_OG_IMAGE) and og["og:title"]


def test_kho_card(world, monkeypatch):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp"))
    from webapp import kho_public
    ph = world["photos"]
    entries = [{"district": d, "price_vnd": p, "photos": [{"web_url": ph[i]}]}
               for i, (d, p) in enumerate([("Sơn Trà", 7_000_000), ("Sơn Trà", 9_000_000), ("Hải Châu", 15_000_000)])]
    monkeypatch.setattr(kho_public, "_stock", lambda lang, path=None: entries)
    monkeypatch.setattr(share, "OG_RENDER_WAIT", 10.0)
    og = kho_public._og("vi", share)
    assert og["title"] == "Kho TrueNest"
    assert og["description"] == "3 căn cho thuê · Sơn Trà · Hải Châu · từ 7 triệu / tháng"
    assert og["rendered"].startswith("/media/og/kho_vi-")
    assert kho_public._og("ko", share)["title"] == "TrueNest Listings"
    monkeypatch.setattr(kho_public, "_stock", lambda lang, path=None: [])
    assert kho_public._og("vi", share) == {"site_name": "TrueNest", "title": "Kho TrueNest", "image": share.LANDING_OG_IMAGE}


def test_english_cards_fold_place_names(world, monkeypatch):
    m = _bp()
    items = [{"id": "a1", "photos": [world["photos"][0]], "area": "Hải Châu", "price": 9_000_000, "ptype": "apartment"}]
    page = {"broker_id": ME, "og_image_listing_id": "", "og_description": "", "cover_url": "", "avatar_url": ""}
    seen = {}
    monkeypatch.setattr(og_image, "ensure", lambda key, spec, wait=1.0: seen.update(spec=spec))
    m._og(page, db.get_broker(ME), items, [("all", "", items)], "en")
    assert seen["spec"]["specs"][0] == ["home", "Hai Chau"]


def test_a_person_never_draws_or_waits(world, monkeypatch):
    """Khanh 11/12 «không làm chậm app»: a person's request only checks for a card on disk; the bot's request draws it."""
    lid = world["mk"]([world["photos"][0]])
    drawn = []
    real = og_image.ensure
    monkeypatch.setattr(og_image, "ensure", lambda *a, **k: drawn.append(1) or real(*a, **k))
    og = _tags(_detail(lid, og_wait=0))
    assert not drawn and og["og:image"] == "https://share.example" + world["photos"][0]     # photo fallback
    og = _tags(_detail(lid, og_wait=10))                                                       # the preview bot
    assert drawn and "/media/og/" in og["og:image"]
    drawn.clear()
    og = _tags(_detail(lid, og_wait=0))                                                        # next person: cached card
    assert not drawn and "/media/og/" in og["og:image"]


def test_og_wait_by_user_agent():
    m = _bp()
    assert m._og_wait("TelegramBot (like TwitterBot)") == share.OG_RENDER_WAIT
    assert m._og_wait("facebookexternalhit/1.1") == share.OG_RENDER_WAIT
    assert m._og_wait("Mozilla/5.0 (iPhone) Safari/604.1") == 0


def test_kho_person_does_not_build_the_stock(world, monkeypatch):
    from webapp import kho_public
    calls = []
    monkeypatch.setattr(kho_public, "_stock", lambda lang, path=None: calls.append(1) or [])
    kho_public.reset()
    og = kho_public._og("vi", share, "Mozilla/5.0 (iPhone) Safari/604.1")
    assert not calls and og["title"] == "Kho TrueNest"


def test_expired_s_link_still_previews(world):
    """A cancelled / expired /s/ link answers 410 with the expired screen; its preview = that heading + landing image."""
    from db import share as share_db
    lid = world["mk"]([world["photos"][0]])
    token = db.create_share_page(ME, [lid], lang="vi")
    share_db.cancel_share_page(token, ME)
    body, status = share.render_share_page(token)
    og = _tags(body)
    assert status == 410
    assert og["og:title"] == share.share_text.text("vi", share._STATE_KEYS["expired"][0])
    assert og["og:image"].endswith(share.LANDING_OG_IMAGE)

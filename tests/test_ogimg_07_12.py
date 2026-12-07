"""OGIMG 07/12: link preview of /s/ pages - og tags (1 / many / missing fields / language), the drawn 1200x630 card
(size, no tofu, cache), and that a Pillow failure never breaks the page."""
import html as _html
import io
import os
import re

import pytest
from PIL import Image

import db
from core import config
from webapp import og_image, share

ME = 880701
VI_TEXT = "Sơn Trà · Hải Châu · triệu / tháng · Còn trống"


def _jpeg(color, size=(1600, 1000)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG", quality=90)
    return buf.getvalue()


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "og.sqlite"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example")
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    monkeypatch.setattr(share, "OG_RENDER_WAIT", 10.0)       # the test machine may be slow; production keeps 1 s
    os.makedirs(tmp_path / "photos")
    db.init_db()
    db.get_or_create_broker(ME, "u_og", "Trần Hoàng Nam")
    db.update_broker(ME, tier="pro", display_name="Trần Hoàng Nam")
    names = []
    for i, color in enumerate(((180, 120, 90), (60, 120, 200), (90, 90, 90), (200, 200, 180))):
        name = f"{i:032x}.jpg"
        (tmp_path / "photos" / name).write_bytes(_jpeg(color))
        names.append("/media/" + name)

    def mk(photo_urls=(), status="submitted", **parsed):
        base = {"bedrooms": 2, "district": "Sơn Trà", "price_vnd": 15_500_000, "area_m2": 72,
                "bathrooms": 2, "building_name": "Azura", "property_type": "apartment"}
        base.update(parsed)
        base = {k: v for k, v in base.items() if v is not None}
        photos = [{"id": f"p{j}", "telegram_file_id": f"f{j}", "web_url": u} for j, u in enumerate(photo_urls)]
        return db.create_listing(ME, status=status, parsed=base, photos=photos)
    return {"mk": mk, "photos": names, "dir": tmp_path / "photos"}


def _head(token):
    page, status = share.render_share_page(token)
    assert status == 200
    head = page.split("</head>")[0]
    tags = dict(re.findall(r'<meta property="(og:[a-z:_]+)" content="([^"]*)">', head))
    return {k: _html.unescape(v) for k, v in tags.items()}


def _card_file(world, url):
    assert url.startswith("https://share.example/media/og/")
    return world["dir"] / "og" / url.rsplit("/", 1)[1]


def test_one_listing_tags_and_card(world):
    lid = world["mk"]([world["photos"][0]])
    token = db.create_share_page(ME, [lid], lang="vi")
    og = _head(token)
    assert og["og:site_name"] == "TrueNest"
    assert og["og:title"] == "Azura · 15,5 triệu / tháng"
    assert og["og:description"] == "2 PN · 72 m² · Sơn Trà · Còn trống"
    assert re.fullmatch(rf"https://share\.example/media/og/{re.escape(token)}-[0-9a-f]{{12}}\.jpg", og["og:image"])
    path = _card_file(world, og["og:image"])
    assert path.stat().st_size < 200 * 1024
    with Image.open(path) as im:
        assert im.size == (1200, 630) and im.format == "JPEG"
    assert og["og:image:width"] == "1200" and og["og:image:height"] == "630"


def test_many_listings_tags(world):
    a = world["mk"]([world["photos"][0]], price_vnd=9_500_000)
    b = world["mk"]([world["photos"][1]], district="Hải Châu", building_name="Monarchy", price_vnd=18_000_000)
    c = world["mk"]([world["photos"][2]], building_name="Wonder", price_vnd=12_000_000)
    token = db.create_share_page(ME, [a, b, c], lang="vi")
    og = _head(token)
    assert og["og:title"] == "3 căn chọn riêng cho bạn"
    assert og["og:description"] == "Trần Hoàng Nam · 9,5 – 18 triệu / tháng · Sơn Trà · Hải Châu"
    with Image.open(_card_file(world, og["og:image"])) as im:
        assert im.size == (1200, 630)


def test_missing_fields_are_dropped_not_dashed(world):
    lid = world["mk"]([], bedrooms=None, area_m2=None, bathrooms=None)
    token = db.create_share_page(ME, [lid], lang="vi")
    og = _head(token)
    assert og["og:description"] == "Sơn Trà · Còn trống"
    assert "-" not in og["og:description"] and "None" not in og["og:description"]
    # no photo: the clay card is still drawn
    with Image.open(_card_file(world, og["og:image"])) as im:
        assert im.size == (1200, 630)


def test_other_languages_fall_back_to_english(world):
    lid = world["mk"]([world["photos"][0]])
    page = {"listing_ids": [lid], "broker_id": ME}
    for lang in ("en", "ko", "ru", "zh"):
        out = share._og_tags("tok_en_1", page, lang, "Nam", "bạn", wait=None)
        assert out["title"] == "Azura · 15.5M ₫ / month", lang
        assert out["description"] == "2 BR · 72 m² · Son Tra · Available", lang
    many = share._og_tags("tok_en_2", {"listing_ids": [lid, world["mk"]([], price_vnd=7_000_000)], "broker_id": ME},
                          "ko", "Nam", "bạn", wait=None)
    assert many["title"] == "2 homes selected for you"
    assert many["description"] == "Nam · 7 – 15.5M ₫ / month · Son Tra"


def test_no_tofu_in_vietnamese_text():
    for family in ("body500", "body600"):
        assert og_image.missing_glyphs(VI_TEXT, family) == [], family
    assert og_image.missing_glyphs("9,5 – 18 15,5 7", "num700") == []
    # negative control: the latin subset alone cannot draw «ơ» - the per-glyph fallback is what makes it work
    assert not og_image._has_glyph("be-vietnam-pro-500-latin.woff2", 40, "ơ")
    assert og_image._has_glyph("be-vietnam-pro-500-vietnamese.woff2", 40, "ơ")


@pytest.mark.parametrize("n_photos,kind", [(1, "one"), (3, "many"), (4, "many"), (0, "one")])
def test_card_layouts_size(n_photos, kind):
    spec = {"lang": "vi", "kind": kind, "photos": [f"p{i}" for i in range(n_photos)], "price_big": "9,5 – 18",
            "price_small": "triệu / tháng", "name": "3 căn chọn riêng cho bạn",
            "specs": [["bed", "2 Phòng ngủ"], ["area", "72 m²"], ["bath", "2 Phòng tắm"]],
            "status": ["open", "Còn trống"] if kind == "one" else None}
    noisy = lambda _u: Image.effect_noise((1600, 1000), 80).convert("RGB")   # worst case for JPEG size
    data = og_image.render(spec, photo_loader=noisy)
    assert len(data) < 200 * 1024
    with Image.open(io.BytesIO(data)) as im:
        assert im.size == (1200, 630)


def test_pillow_failure_keeps_page_and_old_photo(world, monkeypatch):
    lid = world["mk"]([world["photos"][0]])
    token = db.create_share_page(ME, [lid], lang="vi")

    def boom(*_a, **_k):
        raise OSError("pillow broke")
    monkeypatch.setattr(og_image, "render", boom)
    og = _head(token)
    assert og["og:image"] == "https://share.example" + world["photos"][0]
    assert og["og:title"] == "Azura · 15,5 triệu / tháng"
    monkeypatch.setenv("OG_PRERENDER", "sync")
    assert share.prerender_og(token) is None          # link creation path: no exception either


def test_unreadable_photo_keeps_old_photo(world):
    lid = world["mk"](["/media/" + "f" * 32 + ".jpg"])       # listed but missing on disk
    token = db.create_share_page(ME, [lid], lang="vi")
    assert _head(token)["og:image"] == "https://share.example/media/" + "f" * 32 + ".jpg"


def test_prerender_and_cache_follow_price(world, monkeypatch):
    lid = world["mk"]([world["photos"][0]])
    token = db.create_share_page(ME, [lid], lang="vi")
    monkeypatch.setenv("OG_PRERENDER", "sync")
    first = share.prerender_og(token)
    assert first and (world["dir"] / "og" / first.rsplit("/", 1)[1]).is_file()
    calls = []
    real = og_image.render
    monkeypatch.setattr(og_image, "render", lambda *a, **k: calls.append(1) or real(*a, **k))
    assert _head(token)["og:image"].endswith(first)      # cached: not drawn again
    assert calls == []
    row = db.get_listing(lid)
    parsed = dict(row["parsed"], price_vnd=16_000_000)
    db.update_listing(lid, parsed=parsed)
    second = _head(token)["og:image"]
    assert not second.endswith(first) and calls == [1]
    assert sorted(p.name for p in (world["dir"] / "og").iterdir()) == [second.rsplit("/", 1)[1]]


def test_serve_path_is_strict(world):
    assert og_image.serve_path("og/../og.sqlite") is None
    assert og_image.serve_path("og/abc/def-0123456789ab.jpg") is None
    assert og_image.serve_path("og/nope-0123456789ab.jpg") is None

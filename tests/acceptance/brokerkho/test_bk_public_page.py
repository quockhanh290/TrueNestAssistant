"""BROKER-KHO spec 6 + 7.1: the public page /m/<name>. Google switch -> robots meta/header, og: link card,
the shared 404 page, header H1/H2, palette + list style, groups, no street number / post phone / raw post."""
import re

from brokerkho_harness import COPY, E, F, P, PHONES, POST_PHONE, app, open_page, world  # noqa: F401


def _meta(raw, prop):
    m = re.search(r'<meta (?:property|name)="' + re.escape(prop) + r'" content="([^"]*)"', raw)
    return m.group(1) if m else None


def test_google_switch_on_by_default_no_noindex(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    _s, data, _r, _ = app.page_settings(P)
    assert data.get("seo_index") is True, "công tắc C25 mặc định bật (Khanh 03/12)"
    status, _d, raw, headers = app.m(slug)
    assert status == 200, f"/m/{slug} phải 200, nhận {status}"
    assert "noindex" not in (_meta(raw, "robots") or "")
    assert "noindex" not in headers.get("x-robots-tag", "")


def test_google_switch_off_adds_noindex_meta_and_header(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, data, raw, _ = app.put(P, seo_index=False)
    assert status == 200, f"PUT seo_index phải 200, nhận {status} {raw[:200]}"
    _s, _d, raw, headers = app.m(slug)
    assert "noindex" in (_meta(raw, "robots") or ""), "tắt công tắc: <meta name=robots content=noindex>"
    assert "noindex" in headers.get("x-robots-tag", ""), "và X-Robots-Tag: noindex"
    app.put(P, seo_index=True)
    assert "noindex" not in (_meta(app.m(slug)[2], "robots") or "")


def test_link_card_og_title_and_auto_description(app):
    w = app.world
    w.add("L1", P, price_vnd=9_000_000, district="Sơn Trà", property_type="apartment")
    w.add("L2", P, price_vnd=15_000_000, district="Sơn Trà", property_type="apartment")
    w.add("L3", P, price_vnd=7_000_000, district="Hải Châu", property_type="house")
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    title = _meta(raw, "og:title") or ""
    assert re.fullmatch(r"Trần Minh Anh · 3 căn cho thuê ở .+", title), f"og:title theo O1: {title!r}"
    desc = _meta(raw, "og:description") or ""
    assert re.fullmatch(r".+ ở Sơn Trà từ 9tr/tháng\. Xem ảnh, giá và đặt lịch xem\.", desc), \
        f"og:description tự sinh theo O2 (khu nhiều căn nhất, giá thấp nhất của khu đó): {desc!r}"
    assert _meta(raw, "og:type") == "website"


def test_link_card_uses_the_broker_description_when_set(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert app.put(P, og_description="Căn hộ ven biển Sơn Trà, xem nhà cả cuối tuần")[0] == 200
    assert _meta(app.m(slug)[2], "og:description") == "Căn hộ ven biển Sơn Trà, xem nhà cả cuối tuần"


def test_the_shared_404_page(app):
    status, _d, raw, headers = app.m("khong-co-ai")
    assert status == 404
    for key in ("N1", "N2", "N3"):
        assert COPY[key] in raw, f"404 chung thiếu câu {key} (COPY.md mục D)"
    assert _meta(raw, "og:title") == "TrueNest", "O3: link hết hạn không lộ tên MG"
    assert "noindex" in (_meta(raw, "robots") or "") and "noindex" in headers.get("x-robots-tag", "")


def test_no_street_number_no_post_phone_no_raw_post(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert POST_PHONE not in raw, "số trong bài đăng không lên trang danh mục"
    for secret in ("12 Bạch Đằng", "Secret Tower", "Cho thuê 12"):
        assert secret not in raw, f"{secret!r}: không ghi số nhà, tên toà, bài gốc (M3, spec 7.1)"
    assert PHONES[P] in raw.replace(" ", "") or "tel:" in raw, "nút Gọi (K5) dùng số hồ sơ của MG"


def test_header_h1_without_cover_h2_with_cover(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert 'data-kho-head="h1"' in app.m(slug)[2], "bỏ trống ảnh bìa thì về H1 (Khanh 03/12)"
    assert app.put(P, cover_url="/media/pub/cover_P.jpg")[0] == 200
    raw = app.m(slug)[2]
    assert 'data-kho-head="h2"' in raw and "/media/pub/cover_P.jpg" in raw


def test_cover_must_be_an_uploaded_media_url(app):
    open_page(app, P)
    status, data, _r, _ = app.put(P, cover_url="https://evil.example/x.jpg")
    assert status == 400 and data.get("error") == "bad_field" and data.get("field") == "cover_url", data


def test_palette_and_list_style_reach_the_page(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert re.search(r'<html[^>]*data-palette="cl"', raw) and re.search(r'<html[^>]*data-list="chat"', raw), \
        "mặc định bộ cl + kiểu chat"
    assert app.put(P, palette="clo", list_style="luoi")[0] == 200
    raw = app.m(slug)[2]
    assert re.search(r'<html[^>]*data-palette="clo"', raw) and re.search(r'<html[^>]*data-list="luoi"', raw)
    status, data, _r, _ = app.put(P, list_style="bang")
    assert status == 400 and data.get("field") == "list_style", "chỉ 4 kiểu chat/dense/luoi/anh (CLAUDE.md v3)"


def test_page_uses_the_real_v3_row_and_css(app):
    # M-MAUD 11/12: thẻ «Căn nổi bật» bỏ <template data-ft-rows> (chỉ bảng «Căn đã lưu» đã bỏ dùng nó), nên 1 căn duy nhất
    # chỉ còn là thẻ nổi bật; cần căn thứ 4 (ngoài 3 căn nổi bật tự động) để có dòng a.v3-lr.
    for lid in ("L1", "L2", "L3", "L4"):
        app.world.add(lid, P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert re.search(r'<a class="v3-lr[^"]*"[^>]*data-id="L\d"', raw), "dòng căn dùng markup a.v3-lr như Quản lý căn"
    for css in ("/static/v3/tokens.css", "/static/v2/app2.css", "/static/v3/v3.css"):
        assert css in raw, f"nạp CSS thật {css} (README mục 1.1)"
    assert "googleapis.com/css" not in raw and "fonts.googleapis" not in raw


def test_groups_featured_first_then_broker_groups(app):
    w = app.world
    for lid, price in (("L1", 9_000_000), ("L2", 10_000_000), ("L3", 11_000_000)):
        w.add(lid, P, price_vnd=price)
    slug = open_page(app, P)
    status, data, raw, _ = app.call("POST", "/api/broker-page/groups", uid=P, body={"title": "Gần biển"})
    assert status == 201, f"tạo nhóm phải 201, nhận {status} {raw[:200]}"
    gid = data["id"]
    status, _d, raw, _ = app.call("PUT", f"/api/broker-page/groups/{gid}", uid=P, body={"listing_ids": ["L3"]})
    assert status == 200, raw[:200]
    page = app.m(slug)[2]
    i_feat, i_group = page.find(COPY["K11"]), page.find("Gần biển")
    assert 0 <= i_feat < i_group, "nhóm «Căn nổi bật» (K11) đứng đầu, nhóm MG đặt theo sau (spec 7.1)"
    assert page.find('data-id="L3"', i_group) > i_group, "L3 nằm dưới nhóm «Gần biển»"


def test_public_copy_on_the_list_page(app):
    app.world.add("L1", P, district="Sơn Trà")
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    for key in ("K6", "K7", "K8", "K10"):
        assert COPY[key] in raw, f"thiếu câu {key} nguyên văn (COPY.md mục A)"
    # K15 (Khanh 11/12): icon bot nằm ngay trước «Ember», nên so chữ sau khi bỏ thẻ
    assert COPY["K15"] in re.sub(r"<svg.*?</svg>\s*|<[^>]+>", "", raw, flags=re.S), "thiếu câu K15 nguyên văn"


def test_empty_stock_keeps_header_and_says_k17(app):
    slug = open_page(app, P)
    status, _d, raw, _ = app.m(slug)
    assert status == 200, "kho 0 căn vẫn mở trang (K17: vẫn hiện đầu trang và nút liên hệ)"
    assert "Trần Minh Anh chưa có căn nào đang cho thuê. Nhắn môi giới để hỏi thêm." in raw


def test_english_page(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug, "lang=en")[2]
    assert re.search(r'<html[^>]*lang="en"', raw)
    flat = re.sub(r"<svg.*?</svg>\s*|<[^>]+>", "", raw, flags=re.S)
    assert "Nothing fits?" in flat and "Message Ember" in flat, "K15 en (Khanh 11/12)"
    for text in ("Map","Search by name or area…"):
        assert text in raw, f"bản en theo COPY.md: thiếu {text!r}"


def test_powered_by_footer_and_ember_button(app):
    """Khanh 11/12: «Nhắn Ember» button with the bot icon; the page ends with «Powered by (logo) TrueNest» -> landing."""
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert re.search(r'<div class="m-nofit"><span class="m-nofit__q">Chưa ưng căn nào\?</span><a class="tn-btn kh-nofit"[^>]*>Nhắn <span class="m-ember"><svg[^>]*>.*?M12 8V4H8.*?</svg> Ember</span></a>', raw, re.S)
    foot = re.search(r'<a class="m-powered" href="([^"]+)">(.*?)</a>', raw, re.S)
    assert foot and foot.group(1) == "/gioi-thieu"
    assert "Powered by" in foot.group(2) and "truenest-mark-small.svg" in foot.group(2) and "<b>TrueNest</b>" in foot.group(2)
    assert raw.index("m-powered") > raw.index("kh-nofit")
    en = app.m(slug, "lang=en")[2]
    assert 'class="m-powered" href="/gioi-thieu?lang=en"' in en


def test_english_page_queues_translation_of_its_homes(app, monkeypatch):
    """Khanh 11/12 «mô tả căn ko tự dịch khi đổi sang tiếng anh»: /m/?lang=en queues its homes' translations, so the
    detail page opens translated; the Vietnamese page queues nothing."""
    from ai import translate
    calls = []
    monkeypatch.setattr(translate, "schedule_listings_translation", lambda ids, lang, path=None: calls.append((list(ids), lang)))
    app.world.add("L1", P)
    slug = open_page(app, P)
    app.m(slug)
    assert calls == []
    # MTRANSGUARD 12/12: a bot (and the harness without a User-Agent) queues nothing; a browser does
    app.call("GET", f"/m/{slug}?lang=en", headers={"User-Agent": "Mozilla/5.0 Safari"})
    assert len(calls) == 1 and calls[0][1] == "en" and len(calls[0][0]) >= 1, calls

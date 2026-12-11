"""MPROFILE 10/12/2026 (Khanh duyệt mẫu ui/mpage-fb-2026-12-10/): đầu trang /m/<tên> kiểu profile.

Kiểm: bìa mặc định C4 khi MG chưa đặt cover_url (ảnh của MG khi có); không còn khối «Thông tin», không còn hàng nút liên hệ
ở đầu trang; nút nổi liên hệ + bảng trượt từ đáy đủ mọi kênh MG có (không giới hạn 3); aria; hai tab chia đều không đổ bóng;
nút xem dạng lưới (aria-pressed, nhớ bằng localStorage); «Căn nổi bật» kiểu H2 nằm dưới hai tab; 0 mã hex; bản en không sót
chữ Việt. Ảnh chụp 390x844 chỉ chạy khi đặt MPROFILE_SHOTS=<thư mục> (không phải test quyết định đạt/trượt)."""
import json
import os
import pathlib
import re

import pytest

from brokerkho_harness import COPY, P, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
STATIC = ROOT / "webapp" / "static"
VI_ONLY = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
WA = "84905123456"


def _channels(app, uid=P, tg="linh_agent", zalo="0905123456", wa=WA):
    stored = {"telegram": {"show": bool(tg), "value": tg or ""}, "zalo": {"show": bool(zalo)},
              "whatsapp": {"show": bool(wa), "value": wa or ""}}
    app.world.exec("UPDATE brokers SET zalo=?, username=?, contact_channels=? WHERE user_id=?",
                   (zalo or "", tg or "", json.dumps(stored), uid))


def _header(raw):
    m = re.search(r"<header\b.*?</header>", raw, re.S)
    assert m, "trang phải có <header>"
    return m.group(0)


def _sheet(raw):
    m = re.search(r'<div class="m-sheet mf-sh"[^>]*>.*?</div></div>', raw, re.S)
    return m.group(0) if m else ""


def _text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


# ------------------------------------------------------------------ đầu trang
def test_default_cover_c4_without_cover_url_and_the_brokers_photo_with_it(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    head = _header(app.m(slug)[2])
    assert 'data-cover="default"' in head and "mf-cover--c4" in head, "chưa đặt ảnh bìa: bìa C4 mặc định (Khanh 10/12)"
    assert 'class="mf-roof"' in head and "TrueNest" in head and 'class="bm-bg"' in head, "hoạ tiết mái nhà + logo + chữ TrueNest"
    assert "background-image" not in head and "<img" not in head.split('class="mf-id"')[0], "bìa C4 vẽ bằng SVG/CSS, không tệp ảnh"
    assert app.put(P, cover_url="/media/pub/cover_P.jpg")[0] == 200
    head = _header(app.m(slug)[2])
    assert 'data-cover="photo"' in head and "url(/media/pub/cover_P.jpg)" in head and "mf-roof" not in head


def test_profile_header_avatar_stats_occupation_and_no_info_block(app):
    for lid, area in (("L1", "Hải Châu"), ("L2", "Sơn Trà"), ("L3", "Sơn Trà")):
        app.world.add(lid, P, district=area)
    app.world.exec("UPDATE brokers SET bio=? WHERE user_id=?", ("Chuyên căn hộ ven biển.", P))
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    head = _header(raw)
    assert "--sz:92px" in head and "mf-av" in head, "ảnh đại diện 92px đè mép bìa"
    assert re.search(r'<p class="mf-stats">3 căn · 2 khu vực</p>', head), _text(head)
    assert "Môi giới · " in head and "Chuyên căn hộ ven biển." in head
    for gone in ("mf-info", ">Thông tin<", "kh-act", "tel:", "zalo.me", "t.me/"):
        assert gone not in head, "đầu trang không còn khối Thông tin / hàng nút liên hệ: thấy %r" % gone
    en = _header(app.m(slug, "lang=en")[2])
    assert '<p class="mf-stats">3 homes · 2 areas</p>' in en and "Agent · " in en


def test_english_singular_one_home_one_area(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert '<p class="mf-stats">1 home · 1 area</p>' in _header(app.m(slug, "lang=en")[2])
    assert '<p class="mf-stats">1 căn · 1 khu vực</p>' in _header(app.m(slug)[2])


# ------------------------------------------------------------------ nút nổi + bảng kênh
def test_fab_and_sheet_list_every_channel_not_capped_at_three(app):
    app.world.add("L1", P)
    _channels(app)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    fab = re.search(r'<button type="button" class="mf-fab"[^>]*>', raw)
    assert fab, "nút nổi liên hệ"
    for attr in ('aria-label="%s"' % COPY.get("K44", "Liên hệ"), 'aria-haspopup="dialog"', 'aria-expanded="false"',
                 'aria-controls="mf-contact"'):
        assert attr in fab.group(0), attr
    sheet = _sheet(raw)
    assert 'id="mf-contact"' in sheet and 'role="dialog"' in sheet and 'aria-modal="true"' in sheet and " hidden" in sheet
    chans = re.findall(r'<a class="mf-sh__r" data-ch="(\w+)" href="([^"]+)"', sheet)
    assert [c for c, _h in chans] == ["call", "telegram", "zalo", "whatsapp"], chans
    assert len(chans) == 4, "4 kênh > 3: bỏ giới hạn 3 nút cũ"
    hrefs = dict(chans)
    assert hrefs["call"] == "tel:0901234567" and hrefs["telegram"] == "https://t.me/linh_agent"
    assert hrefs["zalo"] == "https://zalo.me/0905123456" and hrefs["whatsapp"] == "https://wa.me/" + WA
    assert sheet.count('class="brand-badge"') == 3, "Telegram/Zalo/WhatsApp dùng huy hiệu logo S3"
    labels = re.findall(r'<span class="mf-sh__l">([^<]+)</span>', sheet)
    assert labels == ["Gọi", "Telegram", "Zalo", "WhatsApp"], labels
    assert "Call" in _sheet(app.m(slug, "lang=en")[2])


def test_only_the_channels_the_broker_has(app):
    app.world.add("L1", P)
    _channels(app, tg="", zalo="", wa="")
    slug = open_page(app, P)
    chans = re.findall(r'data-ch="(\w+)"', _sheet(app.m(slug)[2]))
    assert chans == ["call"], chans
    app.world.exec("UPDATE brokers SET phone='' WHERE user_id=?", (P,))
    raw = app.m(slug)[2]
    assert "mf-fab" not in raw and "data-contact-sheet" not in raw, "không kênh nào thì không có nút nổi"


def test_empty_stock_still_has_the_fab(app):
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert "data-contact-open" in raw and "0 căn · 0 khu vực" in raw


# ------------------------------------------------------------------ tab, lưới, căn nổi bật
def test_tabs_grid_button_and_featured_under_the_tabs(app):
    for lid in ("L1", "L2", "L3", "L4"):
        app.world.add(lid, P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    i_tab, i_feat, i_search = raw.find('data-tab="list"'), raw.find('data-group="featured"'), raw.find("data-search")
    assert 0 <= i_tab < i_feat < i_search, "Căn nổi bật nằm DƯỚI hai tab (Khanh: «vẫn để nằm dưới 2 nút»)"
    assert raw.find(COPY["K11"]) > i_tab
    feat = re.search(r'<section class="m-group m-ft" data-group="featured">.*?</section>', raw, re.S).group(0)
    assert len(re.findall(r'<a class="m-ft__c" data-id=', feat)) == 3 and "data-ft-dots" in feat
    assert 'class="m-ft__pr v3-num"' in feat
    btn = re.search(r'<button type="button" class="v3-sq m-view"[^>]*>', raw).group(0)
    assert 'data-view-grid' in btn and 'aria-pressed="false"' in btn and 'aria-label="Xem dạng lưới"' in btn
    assert 'aria-label="Grid view"' in app.m(slug, "lang=en")[2]
    sb = re.search(r'<div class="v3-sb">.*?</div>', raw, re.S).group(0)
    assert sb.index("data-filter") < sb.index("data-view-grid"), "nút lưới đặt cạnh nút lọc"


def test_css_tabs_have_no_shadow_and_the_selected_tab_is_primary():
    css = (STATIC / "m" / "m.css").read_text(encoding="utf-8")
    sel = re.search(r'\.kh-tabs\.v3-tabs a\[aria-selected="true"\]\{([^}]*)\}', css).group(1)
    assert "background:var(--b-primary)" in sel and "color:var(--b-on-primary)" in sel and "box-shadow:none" in sel
    assert "box-shadow:none" in re.search(r"\.kh-tabs\.v3-tabs a\{([^}]*)\}", css).group(1)
    assert "scroll-snap-type:x mandatory" in css and "aspect-ratio:16/10" in css and "aspect-ratio:4/3" in css


def test_no_hex_colour_in_the_page_files_and_the_rendered_body(app):
    for p in (STATIC / "m" / "m.css", STATIC / "m" / "m.js", STATIC / "m" / "m-data.js", ROOT / "webapp" / "broker_page.py"):
        assert not HEX.search(p.read_text(encoding="utf-8")), "%s có mã hex (màu chỉ qua tokens.css)" % p.name
    app.world.add("L1", P)
    _channels(app)
    slug = open_page(app, P)
    body = app.m(slug)[2].split("<body", 1)[1]
    assert not HEX.search(body), HEX.search(body)


def test_english_page_has_no_vietnamese_in_the_new_parts(app):
    app.world.add("L1", P, district="Hai Chau", ward="Hai Chau")
    app.world.add("L2", P, district="Hai Chau", ward="Hai Chau")
    _channels(app)
    app.world.exec("UPDATE brokers SET display_name='Linh Nguyen', name='Linh Nguyen' WHERE user_id=?", (P,))
    slug = open_page(app, P)
    raw = app.m(slug, "lang=en")[2]
    parts = [_header(raw), _sheet(raw), re.search(r'<div class="v3-tabs kh-tabs".*?</div>', raw, re.S).group(0),
             re.search(r'<section class="m-group m-ft".*?<template', raw, re.S).group(0),
             re.search(r'<button type="button" class="mf-fab"[^>]*>', raw).group(0),
             re.search(r'<button type="button" class="v3-sq m-view"[^>]*>', raw).group(0)]
    for part in parts:
        visible = _text(part) + " " + " ".join(re.findall(r'aria-label="([^"]*)"', part))
        assert not VI_ONLY.search(visible), "bản en còn chữ Việt: %r" % visible[:300]


# ------------------------------------------------------------------ trình duyệt
def _jpeg(route, seed=0):
    from io import BytesIO
    from PIL import Image, ImageDraw
    w, h = 800, 600
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    top = [(122, 146, 170), (164, 132, 110), (110, 150, 140), (150, 140, 170)][seed % 4]
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(c * (1 - t) + 225 * t) for c in top))
    d.rectangle([w * 0.22, h * 0.18, w * 0.78, h], fill=(214, 204, 186))
    d.rectangle([w * 0.3, h * 0.3, w * 0.45, h * 0.55], fill=(150, 175, 196))
    d.rectangle([w * 0.55, h * 0.3, w * 0.7, h * 0.55], fill=(150, 175, 196))
    buf = BytesIO(); img.save(buf, "JPEG", quality=80)
    route.fulfill(status=200, content_type="image/jpeg", body=buf.getvalue())


def _handler(route):
    url = route.request.url
    if "/media/" in url:
        m = re.search(r"/L(\d+)_", url)
        _jpeg(route, int(m.group(1)) if m else 3)
    elif url.startswith("http://127.0.0.1"):
        route.continue_()
    else:
        route.abort()


def _seed_many(app):
    rows = (("L1", 8_000_000, "Hải Châu", 1, 35), ("L2", 9_500_000, "Sơn Trà", 2, 43), ("L3", 11_000_000, "Ngũ Hành Sơn", 2, 51),
            ("L4", 7_000_000, "Hải Châu", 1, 30), ("L5", 13_000_000, "Sơn Trà", 3, 80), ("L6", 6_500_000, "Thanh Khê", 0, 28),
            ("L7", 15_000_000, "Hải Châu", 2, 70), ("L8", 10_000_000, "Ngũ Hành Sơn", 2, 60))
    for lid, price, area, beds, m2 in rows:
        app.world.add(lid, P, price_vnd=price, district=area, ward="", street="", bedrooms=beds, area_m2=m2,
                      property_type="studio" if beds == 0 else "apartment", available_from="")
    app.world.exec("UPDATE brokers SET bio=?, display_name='Linh Nguyen', name='Linh Nguyen' WHERE user_id=?",
                   ("Chuyên căn hộ cho thuê dài hạn khu biển Mỹ Khê và trung tâm Hải Châu. Phản hồi trong ngày.", P))
    _channels(app)


def _open(p, app, slug, scheme="light", lang="vi"):
    page = p.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
    page.route("**/*", _handler)
    page.goto("http://127.0.0.1:%d/m/%s%s" % (app.port, slug, "?lang=en" if lang == "en" else ""), wait_until="networkidle")
    page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
    return page


@pytest.mark.timeout(120)
def test_browser_fab_sheet_tabs_grid_and_featured(app):
    sync = pytest.importorskip("playwright.sync_api")
    _seed_many(app)
    slug = open_page(app, P)
    with sync.sync_playwright() as p:
        try:
            br = p.chromium.launch()
        except Exception as exc:  # trình duyệt chưa cài
            pytest.skip(str(exc))
        page = _open(br, app, slug)
        geo = page.evaluate("""() => {
          const q = s => document.querySelector(s), cs = e => getComputedStyle(e);
          const fab = q('.mf-fab'), cov = q('.mf-cover'), av = q('.mf-av');
          const tabs = [...document.querySelectorAll('.kh-tabs a')];
          const sel = tabs.find(a => a.getAttribute('aria-selected') === 'true');
          const probe = document.createElement('i'); probe.style.color = 'var(--b-primary)'; document.body.appendChild(probe);
          return {fab: [fab.offsetWidth, fab.offsetHeight, cs(fab).position, Math.round(innerWidth - fab.getBoundingClientRect().right),
                        Math.round(innerHeight - fab.getBoundingClientRect().bottom)],
                  fabBg: cs(fab).backgroundColor, primary: cs(probe).color, cover: cov.offsetHeight, avatar: av.offsetWidth,
                  tabShadow: tabs.map(a => cs(a).boxShadow), tabW: tabs.map(a => Math.round(a.getBoundingClientRect().width)),
                  selBg: cs(sel).backgroundColor, padBottom: parseFloat(cs(q('main')).paddingBottom),
                  snap: cs(q('[data-ft-track]')).scrollSnapType, ftW: q('.m-ft__c').offsetWidth, trackW: q('[data-ft-track]').clientWidth};
        }""")
        assert geo["fab"][:3] == [56, 56, "fixed"] and geo["fab"][3] == 16 and geo["fab"][4] >= 16, geo["fab"]
        assert geo["fabBg"] == geo["primary"] == geo["selBg"], geo
        assert geo["cover"] == 130 and geo["avatar"] == 92, geo
        assert geo["tabShadow"] == ["none", "none"], "hai tab không đổ bóng (Khanh 10/12)"
        assert abs(geo["tabW"][0] - geo["tabW"][1]) <= 1 and geo["tabW"][0] > 150, geo["tabW"]
        assert geo["padBottom"] >= 88, "trang có đệm đáy để nút nổi không che căn cuối"
        assert geo["snap"].startswith("x") and geo["ftW"] == geo["trackW"], geo
        # bảng liên hệ: mở bằng nút, đóng bằng chạm nền, Esc, vuốt xuống
        sheet = page.locator("[data-contact-sheet]")
        page.click(".mf-fab")
        assert sheet.is_visible() and page.get_attribute(".mf-fab", "aria-expanded") == "true"
        assert page.locator(".mf-sh__r").count() == 4
        page.mouse.click(195, 80)
        assert not sheet.is_visible() and page.get_attribute(".mf-fab", "aria-expanded") == "false"
        page.click(".mf-fab"); page.keyboard.press("Escape")
        assert not sheet.is_visible()
        page.click(".mf-fab")
        page.evaluate("""() => { const b = document.querySelector('[data-contact-box]');
          const t = (type, y) => b.dispatchEvent(new TouchEvent(type, {touches: type === 'touchend' ? [] : [new Touch({identifier: 1, target: b, clientY: y})], bubbles: true}));
          t('touchstart', 600); t('touchmove', 700); t('touchend', 0); }""")
        assert not sheet.is_visible(), "vuốt xuống đóng bảng"
        # lưới: bật, nhớ sau khi tải lại, tắt
        page.click("[data-view-grid]")
        assert page.get_attribute("html", "data-list") == "luoi" and page.get_attribute("[data-view-grid]", "aria-pressed") == "true"
        cols = page.evaluate("getComputedStyle(document.querySelector('.m-group:not(.m-ft) .v3-lst')).gridTemplateColumns.split(' ').length")
        assert cols == 2
        page.reload(wait_until="networkidle")
        assert page.get_attribute("html", "data-list") == "luoi", "lựa chọn lưới nhớ bằng localStorage"
        page.click("[data-view-grid]")
        assert page.get_attribute("html", "data-list") == "chat" and page.get_attribute("[data-view-grid]", "aria-pressed") == "false"
        # căn nổi bật: lướt sang thẻ 2 thì chấm 2 sáng
        page.evaluate("const t=document.querySelector('[data-ft-track]'); t.scrollLeft = t.clientWidth + 10")
        page.wait_for_function("document.querySelectorAll('[data-ft-dots] i')[1].classList.contains('is-on')", timeout=3000)
        br.close()


SCENES = ("dau", "bia-anh", "fab-mo", "luoi", "noi-bat")


@pytest.mark.timeout(240)
@pytest.mark.skipif(not os.environ.get("MPROFILE_SHOTS"), reason="ảnh chụp chỉ khi đặt MPROFILE_SHOTS")
def test_screenshots_390(app):
    sync = pytest.importorskip("playwright.sync_api")
    out = pathlib.Path(os.environ["MPROFILE_SHOTS"]); out.mkdir(parents=True, exist_ok=True)
    _seed_many(app)
    slug = open_page(app, P)
    report = {}
    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        for scheme, lang, tag in (("dark", "vi", "vi-toi"), ("light", "vi", "vi-sang"), ("dark", "en", "en-toi")):
            for n, scene in enumerate(SCENES, 1):
                app.put(P, cover_url="/media/pub/cover_P.jpg" if scene == "bia-anh" else "")
                page = _open(br, app, slug, scheme, lang)
                page.evaluate("localStorage.clear()")
                if scene == "fab-mo":
                    page.click(".mf-fab"); page.wait_for_timeout(250)
                elif scene == "luoi":
                    page.click("[data-view-grid]")
                    page.evaluate("document.querySelector('.v3-sb').scrollIntoView({block:'start'})")
                elif scene == "noi-bat":
                    page.evaluate("document.querySelector('.kh-tabs').scrollIntoView({block:'start'})")
                page.wait_for_timeout(200)
                whole = page.evaluate("""() => [...document.querySelectorAll('.m-ft__c, .m-group:not(.m-ft) .v3-lr')].filter(e => {
                    const r = e.getBoundingClientRect(); return e.offsetParent && r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth;
                  }).length""")
                name = "%d-%s-%s.png" % (n, scene, tag)
                page.screenshot(path=str(out / name))
                report[name] = whole
                page.close()
        br.close()
    (out / "can-tron-khung.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

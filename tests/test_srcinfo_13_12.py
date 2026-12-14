"""SRCINFO 13/12 (Khanh): khối «Nguồn tin» cuối trang chi tiết căn v3, chỉ môi giới chủ căn thấy.

Luật duyệt: chỉ GET /api/listing/<id> của chủ căn có `source`; khách, trang /s/, môi giới khác không bao giờ có.
Không tên người gửi. Zalo/WhatsApp: Kênh + Nhận lúc + phụ đề cầu, không có Nhóm. Nhóm chỉ với căn từ nhóm Telegram
(group_listing_origin). Căn gõ trong mini app ghi kênh 'app' («Gõ trong ứng dụng», «Tạo lúc»). Căn cũ NULL: ẩn cả khối.
Không huy hiệu kênh ở dòng danh sách Quản lý căn.
Ảnh 390px sáng/tối (3 ca) ghi vào ui/srcinfo-code-2026-12-13/.
Chạy: python -m pytest tests/test_srcinfo_13_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import importlib.util
import sys
import threading
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

BROKER, OTHER = 791312, 791313
SHOT_DIR = ROOT / "ui" / "srcinfo-code-2026-12-13"
GROUP = "Cho thuê Đà Nẵng 24h"
AT = dt.datetime(2026, 12, 9, 14, 32, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh")).timestamp()
FULL = {"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà", "ward": "An Hải",
        "property_type": "apartment", "area_m2": 68, "furnishing": "full", "pet_policy": "ask",
        "street": "Võ Nguyên Giáp", "primary_phone": "0905111222", "landlord_phone": "0905333444",
        "highlights": ["Gần biển Mỹ Khê"],
        "description": "Căn hộ 2 phòng ngủ, nội thất đầy đủ, cách biển 5 phút đi bộ."}

# Câu Khanh duyệt nguyên văn 13/12 (vi -> en).
APPROVED = {
    "Nguồn tin": "Source",
    "Kênh": "Channel",
    "Nhóm": "Group",
    "Nhận lúc": "Received",
    "Tạo lúc": "Created",
    "Gõ trong ứng dụng": "Typed in the app",
    "Chuyển tiếp qua cầu Zalo": "Forwarded through the Zalo link",
    "Chuyển tiếp qua cầu WhatsApp": "Forwarded through the WhatsApp link",
    "Chỉ môi giới của căn này thấy, khách không thấy": "Only this listing's broker sees this. Clients do not.",
}


def _make(db, channel, *, group=None, raw="tin", note=None):
    lid, _ = db.create_listing(BROKER, raw_text=raw, status="submitted", parsed=dict(FULL), lenient=True,
                               source_channel=channel)
    from db.core import connect
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at=? WHERE id=?", (AT, lid))
        if note:
            conn.execute("UPDATE tg_listings SET private_note=? WHERE id=?", (note, lid))
        if group:
            conn.execute("INSERT INTO group_listing_origin (listing_id, title, group_id, created_at) VALUES (?,?,?,?)",
                         (lid, group, -100123, AT))
        conn.commit()
    return lid


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from core import config
    import db
    old = config.DB_PATH
    config.DB_PATH = str(tmp_path_factory.mktemp("srcinfo") / "srcinfo.db")
    db.init_db()
    db.get_or_create_broker(BROKER, "srcinfo", "Src Info")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
    db.get_or_create_broker(OTHER, "srcother", "Src Other")
    note = "Chủ nhà hay đổi giá, gọi trước khi dẫn khách."
    w = SimpleNamespace(db=db,
                        tg=_make(db, "telegram", group=GROUP, raw="tin nhóm", note=note),
                        zalo=_make(db, "zalo", raw="tin zalo", note=note),
                        zalo_grp=_make(db, "zalo", group="Nhóm không được hiện", raw="tin zalo 2", note=note),
                        wa=_make(db, "whatsapp", raw="tin wa"),
                        app=_make(db, "app", raw="tin app", note=note),
                        old=_make(db, None, raw="tin cũ"))
    yield w
    config.DB_PATH = old


# ----- máy chủ: ai thấy -------------------------------------------------------------------------------------------

def test_owner_gets_source_with_channel_group_and_time(world):
    from webapp import api
    body, status = api.get_listing(BROKER, world.tg)
    assert status == 200
    assert body["source"] == {"channel": "telegram", "group": GROUP, "at": AT}
    assert set(body["source"]) == {"channel", "group", "at"}, "không bao giờ có tên người gửi"


def test_other_broker_gets_nothing(world):
    from webapp import api
    body, status = api.get_listing(OTHER, world.tg)
    assert status == 404 and "source" not in body


def test_shared_paths_never_carry_source(world):
    """listing_detail / listing_summary dùng cho /s/, khách, kho chéo, phản hồi sửa: không có `source`."""
    from webapp import api
    row = world.db.get_listing(world.tg)
    assert "source" not in api.listing_detail(row, viewer_id=BROKER)
    assert "source" not in api.listing_summary(row)
    body, _ = api.get_listings(BROKER)
    items = body["items"] if isinstance(body, dict) else body
    assert items and all("source" not in it and "source_channel" not in it for it in items), \
        "danh sách không mang kênh (không có huy hiệu dòng)"


def test_share_page_s_has_no_source(world):
    import share
    from db import share as share_db
    for lid in (world.tg, world.zalo, world.app):
        world.db.update_listing(lid, photo_urls=["/media/%s-0.jpg" % lid])
    made = share_db.create_share_page(BROKER, [world.tg, world.zalo, world.app])
    token = made["token"] if isinstance(made, dict) else made
    share._rate_hits.clear()
    html, status = share.render_share_page(token, requested_lang="vi")
    assert status == 200 and "Gần biển Mỹ Khê" in html, "trang /s/ phải vẽ được căn"
    for text in (GROUP, "Nguồn tin", "Gõ trong ứng dụng", "Chuyển tiếp qua cầu", "Chỉ môi giới của căn này"):
        assert text not in html, "trang /s/ lộ %r" % text


# ----- máy chủ: dữ liệu -------------------------------------------------------------------------------------------

def test_app_created_listing_records_app_channel_not_telegram(world):
    from webapp import api
    fields = {k: v for k, v in FULL.items() if k not in ("highlights", "description", "landlord_phone", "ward")}
    fields.update(street="Lê Đình Dương", available_from=dt.date.today().isoformat(), min_lease_months=1,
                  deposit_months=1, photo_urls=["/media/" + "b" * 32 + ".jpg"])
    body, status = api.create_listing(BROKER, {"fields": fields})
    assert status == 201, body
    assert world.db.get_listing(body["id"])["source_channel"] == "app"
    detail, _ = api.get_listing(BROKER, body["id"])
    assert detail["source"]["channel"] == "app" and detail["source"]["group"] is None


def test_app_channel_still_counts_as_telegram_chat(world):
    """Căn 'app' vẫn thuộc khung chat Telegram như trước (ghép ảnh, kênh xác nhận); chỉ hiển thị là khác."""
    from core import confirm_channel
    from intake import review_queue
    assert confirm_channel.channel_of_listing({}, world.app) == "telegram"
    ids = [c["target_id"] for c in review_queue.bridge_join_candidates(BROKER, AT + 60, channel="telegram")]
    assert world.app in ids and world.zalo not in ids


def test_null_channel_hides_block_server_side(world):
    from webapp import api
    body, _ = api.get_listing(BROKER, world.old)
    assert body["source"] is None


def test_zalo_never_has_group(world):
    from webapp import api
    for lid in (world.zalo, world.zalo_grp):
        assert api.get_listing(BROKER, lid)[0]["source"] == {"channel": "zalo", "group": None, "at": AT}
    assert api.get_listing(BROKER, world.wa)[0]["source"]["group"] is None


def test_approved_wording_vi_en_in_table_and_generated_file():
    spec = importlib.util.spec_from_file_location("bt_srcinfo", ROOT / "webapp" / "broker_text.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for vi, en in APPROVED.items():
        assert mod.EN.get(vi) == en, "%r -> %r, duyệt %r" % (vi, mod.EN.get(vi), en)
    gen = (ROOT / "webapp" / "static" / "v3" / "i18n-en.js").read_text(encoding="utf-8")
    assert gen == mod.js_source(), "i18n-en.js phải sinh lại bằng tools/gen_broker_i18n.py"
    src = (ROOT / "webapp" / "static" / "v3" / "pages-listings.js").read_text(encoding="utf-8")
    for vi in APPROVED:
        assert "'%s'" % vi in src, "pages-listings.js thiếu câu %r" % vi
    for banned in ("Căn nhập trước", "Nguồn: Zalo", "Người gửi", "Where it came from"):
        assert banned not in src, "câu không duyệt %r" % banned


# ----- trình duyệt thật 390px ---------------------------------------------------------------------------------------

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

READ = """() => {
  const box = document.querySelector('.v3-src');
  const secs = [...document.querySelectorAll('.tn-sec')].map(e => e.textContent.trim());
  if (!box) return {secs, box: null};
  const rows = [...box.querySelectorAll('.tn-row')].map(r => {
    const lb = r.querySelector('.tn-row__lb'), sub = r.querySelector('.tn-row__sub');
    return {k: r.getAttribute('data-src'), lb: lb.firstChild.textContent, sub: sub ? sub.textContent : '',
            val: r.querySelector('.tn-row__val').textContent};
  });
  const note = document.querySelector('.v3-src-note');
  return {secs, box: true, rows, note: note && note.textContent.trim(), last: !!note && !note.nextElementSibling};
}"""


@pytest.fixture(scope="module")
def web(world):
    from playwright.sync_api import sync_playwright
    import server
    old_dev = server.DEV_MODE
    server.DEV_MODE = True
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    th.join(timeout=2)
    server.DEV_MODE = old_dev


def _open(web, path, scheme="light", lang=None, wait=".v3-who"):
    ctx = web.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                  device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    if lang:
        ctx.add_init_script("localStorage.setItem('tn3.lang','%s')" % lang)
    page = ctx.new_page()
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (web.base, path, BROKER),
              wait_until="networkidle")
    page.wait_for_selector(wait, timeout=8000)
    page.wait_for_timeout(400)
    page._ctx = ctx
    return page


def _detail(web, lid, scheme="light", lang=None, shot=None):
    page = _open(web, "/listings/" + lid, scheme, lang)
    try:
        got = page.evaluate(READ)
        if shot:
            SHOT_DIR.mkdir(parents=True, exist_ok=True)
            name = "%s-%s.png" % (shot, "sang" if scheme == "light" else "toi")
            page.screenshot(path=str(SHOT_DIR / name), full_page=True)
        return got
    finally:
        page._ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_browser_telegram_group_block_last_after_private_note(world, web, scheme):
    got = _detail(web, world.tg, scheme, shot="01-telegram-nhom")
    assert got["secs"][-2:] == ["Ghi chú riêng", "Nguồn tin"], "«Nguồn tin» phải cuối trang, ngay sau «Ghi chú riêng»: %s" % got["secs"]
    assert [(r["k"], r["lb"], r["sub"], r["val"]) for r in got["rows"]] == [
        ("channel", "Kênh", "", "Telegram"), ("group", "Nhóm", "", GROUP), ("at", "Nhận lúc", "", "09/12/2026 · 14:32")]
    assert got["note"] == "Chỉ môi giới của căn này thấy, khách không thấy" and got["last"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_browser_zalo_has_no_group_row(world, web, scheme):
    got = _detail(web, world.zalo_grp, scheme, shot="02-zalo")
    assert [(r["k"], r["lb"], r["sub"], r["val"]) for r in got["rows"]] == [
        ("channel", "Kênh", "Chuyển tiếp qua cầu Zalo", "Zalo"), ("at", "Nhận lúc", "", "09/12/2026 · 14:32")]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_browser_app_typed(world, web, scheme):
    got = _detail(web, world.app, scheme, shot="03-go-trong-ung-dung")
    assert [(r["k"], r["lb"], r["val"]) for r in got["rows"]] == [
        ("channel", "Kênh", "Gõ trong ứng dụng"), ("at", "Tạo lúc", "09/12/2026 · 14:32")]


def test_browser_whatsapp_subtitle(world, web):
    got = _detail(web, world.wa)
    assert got["rows"][0]["sub"] == "Chuyển tiếp qua cầu WhatsApp" and len(got["rows"]) == 2


def test_browser_null_hides_whole_block(world, web):
    got = _detail(web, world.old)
    assert got["box"] is None and "Nguồn tin" not in got["secs"]


def test_browser_english_wording(world, web):
    got = _detail(web, world.zalo, lang="en")
    assert got["secs"][-1] == "Source"
    assert [(r["lb"], r["sub"]) for r in got["rows"]] == [("Channel", "Forwarded through the Zalo link"), ("Received", "")]
    assert got["note"] == "Only this listing's broker sees this. Clients do not."
    got = _detail(web, world.app, lang="en")
    assert (got["rows"][0]["lb"], got["rows"][0]["val"]) == ("Channel", "Typed in the app")
    assert got["rows"][1]["lb"] == "Created"


def test_browser_list_rows_have_no_channel_badge(world, web):
    page = _open(web, "/listings", wait=".v3-lr")
    try:
        rows = page.evaluate("""() => [...document.querySelectorAll('.v3-lr')].map(r => ({text: r.textContent,
            src: r.querySelectorAll('[data-source],[data-src],.v3-src,[aria-label^="Nguồn"]').length}))""")
    finally:
        page._ctx.close()
    assert len(rows) >= 5
    for r in rows:
        assert r["src"] == 0
        for word in ("Zalo", "WhatsApp", "Telegram", "Gõ trong ứng dụng", "Nguồn"):
            assert word not in r["text"], "dòng danh sách có chữ kênh %r" % word

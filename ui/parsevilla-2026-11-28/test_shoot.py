"""Chụp 390x844 PARSEVILLA (Khanh 28/11): diện tích đất + sàn của villa, khu suy ra quận. Code thật, bộ màu cl.

Máy chủ thật chạy trong pytest với SQLite tạm; căn gieo từ tin villa RID thật (tests/fixtures/parsevilla_rid_villas.json,
đã che số), parsed do intake.parser.parse_listing thật đọc. Thẻ bot: chữ + nút do listings.feat_listings._detail_content
thật dựng, đặt vào một bong bóng chat kiểu Telegram (khung bong bóng là mô phỏng, nội dung là thật).

Chạy: python -m pytest ui/parsevilla-2026-11-28/test_shoot.py -q -p no:cacheprovider
"""
import html
import importlib.util
import json
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pw_api = pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_villa", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
OUT = HERE / "png"
CASES = ("both_vi_nam_viet_a", "land_only", "euro_village", "both_en")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    sys.path.insert(0, str(ROOT))
    from core import config
    import db
    import server
    from intake import parser

    posts = {p["case"]: p["text"] for p in json.loads(
        (ROOT / "tests" / "fixtures" / "parsevilla_rid_villas.json").read_text(encoding="utf-8"))["posts"]}
    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("parsevilla") / "parsevilla.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(R.BROKER, "parsevilla", "Villa Thử")
    db.update_broker(R.BROKER, name="Môi giới Thử", phone="0901234567", zalo="0901234567", status="active")
    ids, parsed_by = {}, {}
    for key in reversed(CASES):                       # newest first in the list = CASES order
        text = posts[key].replace("<PHONE>", "0905000111")
        parsed = dict(parser.parse_listing(text)["fields"], primary_phone="0905000111")
        lid, _ = db.create_listing(R.BROKER, raw_text=text, status="submitted",
                                   photo_file_ids=["fake-%s-%d" % (key, i) for i in range(3)],
                                   parsed=parsed, lenient=True)
        ids[key], parsed_by[key] = lid, parsed
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = pw_api.sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, ids=ids,
                          parsed=parsed_by, db=db)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def test_parsed_fields_are_what_the_shots_claim(world):
    p = world.parsed
    assert (p["both_vi_nam_viet_a"]["land_area_m2"], p["both_vi_nam_viet_a"]["floor_area_m2"]) == (250, 388)
    assert p["both_vi_nam_viet_a"]["district"] == "Ngũ Hành Sơn"
    assert p["land_only"]["land_area_m2"] == 800 and "floor_area_m2" not in p["land_only"]
    assert (p["euro_village"]["district"], p["euro_village"]["ward"]) == ("Sơn Trà", "An Hải")


BUBBLE = """<!doctype html><meta charset=utf-8><style>
@font-face{font-family:BVL;src:url('%(fl)s')}@font-face{font-family:BVV;src:url('%(fv)s')}
body{margin:0;background:#cfd9c6;font:15px/1.38 BVL,BVV,system-ui,sans-serif;color:#000}
.top{height:56px;background:#fff;display:flex;align-items:center;padding:0 16px;font-weight:600;border-bottom:1px solid #ddd}
.top small{display:block;font-weight:400;color:#8a8a8a;font-size:13px}
.wrap{padding:12px 10px}.b{background:#fff;border-radius:14px 14px 14px 4px;padding:8px 12px;max-width:330px;white-space:pre-wrap;word-wrap:break-word}
.kb{max-width:354px;margin-top:4px}.kb div{display:flex;gap:4px;margin-top:4px}
.kb span{flex:1;text-align:center;background:rgba(0,0,0,.18);color:#fff;border-radius:8px;padding:9px 4px;font-size:14px;font-weight:500}
</style><div class=top><div>TrueNest Assistant<small>bot</small></div></div><div class=wrap><div class=b>%(text)s</div><div class=kb>%(kb)s</div></div>"""


def _bot_card(world, key, name):
    from listings import feat_listings
    text, kb = feat_listings._detail_content(world.db.get_listing(world.ids[key]), 0, "all")
    rows = "".join("<div>%s</div>" % "".join("<span>%s</span>" % html.escape(b.text) for b in row)
                   for row in kb.inline_keyboard)
    fonts = ROOT / "webapp" / "static" / "v2" / "fonts"
    page_html = BUBBLE % {"fl": (fonts / "be-vietnam-pro-400-latin.woff2").as_uri(),
                          "fv": (fonts / "be-vietnam-pro-400-vietnamese.woff2").as_uri(),
                          "text": text.replace("\n", "<br>"), "kb": rows}
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.set_content(page_html)
    page.wait_for_timeout(300)
    OUT.mkdir(exist_ok=True)
    page.screenshot(path=str(OUT / name))
    ctx.close()
    return text


def _v3(world, path, ready, name, scheme):
    page, ctx = R.open_page(SimpleNamespace(**dict(vars(world), ids=world.ids)), path, ready, scheme=scheme)
    try:
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / name))
        return page.inner_text("body")
    finally:
        ctx.close()


def test_shoot_bot_cards(world):
    t1 = _bot_card(world, "both_vi_nam_viet_a", "01-bot-the-can-dat-san.png")
    assert "Diện tích: Đất 250 m² · Sàn 388 m²" in t1
    t2 = _bot_card(world, "land_only", "02-bot-the-can-mot-so.png")
    assert "Diện tích: 150m²" in t2 and "Đất" not in t2.split("Diện tích:")[1].split("\n")[0]


@pytest.mark.parametrize("scheme, n", [("light", 3), ("dark", 4)])
def test_shoot_v3_list(world, scheme, n):
    body = _v3(world, "/listings", "a.v3-lr", "%02d-v3-danh-sach-%s.png" % (n, "sang" if scheme == "light" else "toi"), scheme)
    assert "Đất 250 · Sàn 388 m²" in body


@pytest.mark.parametrize("key, label, start", [
    ("both_vi_nam_viet_a", "chi-tiet-dat-san-khu-nam-viet-a", 5),
    ("land_only", "chi-tiet-mot-so-dien-tich", 7),
    ("euro_village", "chi-tiet-khu-euro-village-ra-quan", 9),
])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_v3_detail(world, key, label, start, scheme):
    n = start + (0 if scheme == "light" else 1)
    body = _v3(world, "/listings/%s" % world.ids[key], ".tn-detail-work",
               "%02d-v3-%s-%s.png" % (n, label, "sang" if scheme == "light" else "toi"), scheme)
    if key == "both_vi_nam_viet_a":
        assert "250 · 388 m²" in body and "Đất · Sàn" in body and "Ngũ Hành Sơn" in body
    if key == "euro_village":
        assert "Sơn Trà" in body or "An Hải" in body

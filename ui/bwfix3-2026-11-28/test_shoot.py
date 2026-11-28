"""Chụp 390x844 BWFIX3 (28/11): nút đáy chi tiết căn NHÁP v3. Code thật, máy chủ thật, SQLite tạm, bộ màu cl.

01-02: nháp còn thiếu mục bắt buộc -> "Bổ sung thông tin" | "Hẹn xem" (sáng / tối).
03-04: nháp đủ mục bắt buộc mà chưa đăng -> "Đăng tin" | "Hẹn xem" (sáng / tối).
05-06: danh sách căn (phương án B, Khanh 28/11): căn trong tòa ghi tên tòa ở dòng đầu, căn không tòa ghi tên đường.
07-08: chi tiết căn trong tòa: đầu màn là tên tòa.
   (05-06 vòng 3: nháp đủ mục ghi «Chưa đăng», nháp thiếu mục «Bổ sung»; trống/sắp trống chỉ cho căn đã đăng.)
09-10: Căn hợp với khách: dòng đầu tên tòa (không có thì đường), loại + PN ở hàng 2 (sáng / tối).

Chạy: python -m pytest ui/bwfix3-2026-11-28/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pw_api = pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_bwfix3", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
OUT = HERE / "png"
TEXT = ("Cho thuê nhà 3PN đường Lê Duẩn, Hải Châu, giá 18tr/tháng, full nội thất, cọc 1 tháng. "
        "Liên hệ 0905000111")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    sys.path.insert(0, str(ROOT))
    from core import config
    import db
    import server
    from intake import parser

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("bwfix3") / "bwfix3.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(R.BROKER, "bwfix3", "Môi giới Thử")
    db.update_broker(R.BROKER, name="Môi giới Thử", phone="0901234567", zalo="0901234567", status="active")
    base = dict(parser.parse_listing(TEXT)["fields"], primary_phone="0905000111", street="Lê Duẩn",
                district="Hải Châu", bedrooms=3.0, property_type="house", furnishing="full",
                price_vnd=18_000_000.0, deposit_months=1.0)
    full = dict(base, bathrooms=2.0, available_from="2026-12-01", min_lease_months=6, pet_policy="not_allowed")
    ids = {}
    for key, parsed in (("thieu", base), ("du", full)):
        lid, _ = db.create_listing(R.BROKER, raw_text=TEXT, status="draft",
                                   photo_file_ids=["fake-%s-%d" % (key, i) for i in range(3)],
                                   parsed=parsed, lenient=True)
        ids[key] = lid
    cosmo = dict(full, building_name="Sun Cosmo Residence", street="Trần Thị Lý", district="Hải Châu",
                 bedrooms=1.0, property_type="apartment", price_vnd=12_000_000.0)
    lid, _ = db.create_listing(R.BROKER, raw_text=TEXT, status="submitted",
                               photo_file_ids=["fake-cosmo-%d" % i for i in range(3)], parsed=cosmo, lenient=True)
    ids["toa"] = lid
    street = dict(full, street="Nguyễn Văn Linh", district="Hải Châu", bedrooms=2.0, price_vnd=13_000_000.0)
    lid, _ = db.create_listing(R.BROKER, raw_text=TEXT, status="submitted",
                               photo_file_ids=["fake-nvl-%d" % i for i in range(3)], parsed=street, lenient=True)
    ids["duong"] = lid
    ids["khach"] = db.create_client(R.BROKER, name="Chị Lan", requirements={"district": "Hải Châu"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = pw_api.sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, ids=ids, db=db)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


@pytest.mark.parametrize("key, label, start, main", [
    ("thieu", "nhap-thieu-muc", 1, "Bổ sung thông tin"),
    ("du", "nhap-du-muc-chua-dang", 3, "Đăng tin"),
])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_draft_detail(world, key, label, start, main, scheme):
    n = start + (0 if scheme == "light" else 1)
    page, ctx = R.open_page(world, "/listings/%s" % world.ids[key], ".tn-detail-work", scheme=scheme)
    try:
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / ("%02d-v3-chi-tiet-%s-%s.png" % (n, label, "sang" if scheme == "light" else "toi"))))
        body = page.inner_text("body")
    finally:
        ctx.close()
    assert main in body and "Gửi khách" not in body, body[-400:]


@pytest.mark.parametrize("scheme, n", [("light", 5), ("dark", 6)])
def test_shoot_list_head(world, scheme, n):
    page, ctx = R.open_page(world, "/listings", "a.v3-lr", scheme=scheme)
    try:
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / ("%02d-v3-danh-sach-ten-toa-%s.png" % (n, "sang" if scheme == "light" else "toi"))))
        heads = page.eval_on_selector_all(".v3-lr__t", "els => els.map(e => e.textContent.trim())")
    finally:
        ctx.close()
    assert "Sun Cosmo Residence" in heads and "Lê Duẩn" in heads and "Trần Thị Lý" not in heads, heads



@pytest.mark.parametrize("scheme, n", [("light", 7), ("dark", 8)])
def test_shoot_detail_head_building(world, scheme, n):
    page, ctx = R.open_page(world, "/listings/%s" % world.ids["toa"], ".tn-detail-work", scheme=scheme)
    try:
        page.screenshot(path=str(OUT / ("%02d-v3-chi-tiet-can-trong-toa-%s.png" % (n, "sang" if scheme == "light" else "toi"))))
        head = page.inner_text("h1.tn-dn")
    finally:
        ctx.close()
    assert head.strip() == "Sun Cosmo Residence", head


@pytest.mark.parametrize("scheme, n", [("light", 9), ("dark", 10)])
def test_shoot_matches_head(world, scheme, n):
    page, ctx = R.open_page(world, "/clients/%s/matches" % world.ids["khach"], ".v3-ml", scheme=scheme)
    try:
        page.screenshot(path=str(OUT / ("%02d-v3-can-hop-ten-toa-%s.png" % (n, "sang" if scheme == "light" else "toi"))))
        l1 = page.eval_on_selector_all(".v3-ml__l1", "els => els.map(e => e.textContent.trim())")
    finally:
        ctx.close()
    assert "Sun Cosmo Residence" in l1 and "Nguyễn Văn Linh" in l1, l1

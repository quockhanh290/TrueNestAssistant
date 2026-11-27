"""So ảnh bổ sung (không sửa test_sweep.py): 03b đã chọn 2 căn + 5 kind Cần xem (draft/dup/hold/photohold/stray).
Chạy: python -m pytest .coord/v3-cutover-step01/sweep/test_compare_extra.py -q -p no:cacheprovider
Ảnh vào ui/v3-cutover-sweep-2026-11-27/chua-co-mau-7/36-..., 37-... Dữ liệu bịa, SQLite tạm.
"""
import importlib.util
import json
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("sweep_mod", HERE / "test_sweep.py")
S = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(S)
world = S.world
ext = S.ext
OUT = S.SHOTS / "chua-co-mau-7"
BROKER = S.BROKER


@pytest.fixture(scope="module")
def extra(world, ext):
    import db
    ids = {}
    base = {"district": "Sơn Trà", "street": "Nguyễn Văn Thoại", "bedrooms": 3, "bathrooms": 2, "property_type": "house",
            "area_m2": 90, "primary_phone": "0905000222"}
    lid, _ = db.create_listing(BROKER, raw_text="Nhà nháp 3PN Nguyễn Văn Thoại", status="draft",
                               photo_file_ids=["fx-d-%d" % i for i in range(3)], parsed=base, lenient=True)
    ids["draft"] = lid
    new_id, _ = db.create_listing(BROKER, raw_text="Tin trùng 2PN Hồ Xuân Hương 12tr", status="draft",
                                  photo_file_ids=["fx-u-0"],
                                  parsed={"district": "Sơn Trà", "street": "Hồ Xuân Hương", "bedrooms": 2, "price_vnd": 12_000_000,
                                          "property_type": "apartment", "primary_phone": "0905000111"}, lenient=True)
    hold = db.create_duplicate_hold(BROKER, new_id, "listing", [world.ids["l1"]], chat_id=BROKER)
    ids["dup"] = hold["token"]
    row, _ = db.create_paste_draft(BROKER, BROKER, raw_text="Cho thuê căn hộ 2PN An Thượng 12tr, ban công, máy giặt riêng",
                                   photo_file_ids=["fx-h-0"], source="text")
    ids["hold"] = row["id"]
    row, _ = db.create_paste_draft(BROKER, BROKER, raw_text="", photo_file_ids=["fx-p-%d" % i for i in range(4)], source="photo")
    ids["photohold"] = row["id"]
    ids["stray"] = db.hold_photos_for_choice(BROKER, ["fx-s-0", "fx-s-1"])
    req = urllib.request.Request(world.base + "/api/canxem", headers={"X-Telegram-Init-Data": S.signed_init()})
    items = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))["items"]
    (OUT / "_items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    ids["_items"] = items
    return ids


def test_matches_selected2(world, ext):
    OUT.mkdir(parents=True, exist_ok=True)
    page, ctx, _ = S.new_page(world, S.concrete(world, ext, "/clients/{c1}/matches"))
    try:
        S.settle(page)
        btns = page.locator(".v3-ml__pick")
        btns.nth(0).click()
        btns.nth(1).click()
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "36-clients-id-matches-da-chon-2.png"))
    finally:
        ctx.close()


@pytest.mark.parametrize("kind,num", [("draft", "37"), ("dup", "38"), ("hold", "39"), ("photohold", "40"), ("stray", "41")])
def test_kind(world, ext, extra, kind, num):
    items = extra["_items"]
    # tìm mục theo kind trong danh sách API (id thật do máy chủ trả)
    cands = [i for i in items if i.get("kind") == kind]
    if not cands:
        pytest.skip("không có mục kind=%s; kinds có: %s" % (kind, sorted({i.get("kind") for i in items})))
    it = cands[0]
    page, ctx, _ = S.new_page(world, "/canxem/%s/%s" % (kind, it["id"]))
    try:
        S.settle(page)
        page.screenshot(path=str(OUT / ("%s-canxem-%s.png" % (num, kind))))
        (OUT / ("_text-%s.txt" % kind)).write_text(page.evaluate("document.getElementById('app').innerText"), encoding="utf-8")
    finally:
        ctx.close()


def test_list_all_kinds(world, ext, extra):
    page, ctx, _ = S.new_page(world, "/canxem")
    try:
        S.settle(page)
        page.screenshot(path=str(OUT / "42-canxem-du-5-nhom.png"))
    finally:
        ctx.close()


def test_probe_listing_clients(world, ext):
    """Thăm dò: API khách hợp với căn l1 trả gì (đối chiếu với /clients/c1/matches có Hợp 100 cho l1)."""
    req = urllib.request.Request(world.base + "/api/listing/%s/clients" % world.ids["l1"], headers={"X-Telegram-Init-Data": S.signed_init()})
    body = urllib.request.urlopen(req, timeout=15).read().decode("utf-8")
    (OUT / "_probe-listing-clients.json").write_text(body, encoding="utf-8")


def test_listing_clients_with_data(world, ext):
    """Chụp /listings/:id/clients ở căn có khách khớp (l1 là căn đã thuê nên ảnh 31 rỗng)."""
    found = None
    for k in sorted(k for k in world.ids if k.startswith("l") and k[1:].isdigit()):
        req = urllib.request.Request(world.base + "/api/listing/%s/clients" % world.ids[k], headers={"X-Telegram-Init-Data": S.signed_init()})
        if json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8")).get("count"):
            found = k
            break
    if not found:
        pytest.skip("không căn nào trong thế giới bịa có khách khớp")
    page, ctx, _ = S.new_page(world, "/listings/%s/clients" % urllib.parse.quote(str(world.ids[found]), safe=""))
    try:
        S.settle(page)
        page.screenshot(path=str(OUT / "43-listings-id-clients-co-khach.png"))
    finally:
        ctx.close()

"""Chụp 390x844 hai chỗ XBROKER3 (30/11) từ code thật, bộ màu cl, sáng + tối.

01: màn "Yêu cầu đang tìm" tab Gửi tới tôi, nhóm "Đã đề xuất": dòng "Chưa xem" và dòng "Người đăng đã xem lúc ...".
02: toast sau khi đăng tìm mà chưa có môi giới nào có căn khớp (cùng câu với bot).

Chạy: python -m pytest ui/mock-xbroker3-2026-11-30/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import time
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_xb3", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

POSTER = 790999


_DONE = []


def _seed(world):
    import db
    if _DONE:
        lonely = db.create_client(R.BROKER, name="Khách Lẻ", requirements={"bedrooms": 9, "district": "Cẩm Lệ", "max_price": 1_000_000})
        db.touch_contact(lonely, broker_id=R.BROKER)
        return lonely
    db.get_or_create_broker(POSTER, "poster", "Poster")
    db.update_broker(POSTER, name="Chị Hạnh Bí Mật", phone="0911000222", status="active")
    mine = db.list_broker_listings(R.BROKER, limit=5)
    real = db.match.settings.get
    db.match.settings.get = lambda key, path=None: (
        0 if key == "BROADCAST_COOLDOWN_HOURS" else 99 if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT")
        else real(key, path))
    reqs = []
    for i, (name, req) in enumerate((("Khách A", {"bedrooms": 2, "district": "Sơn Trà", "max_price": 14_000_000}),
                                     ("Khách B", {"bedrooms": 1, "district": "Hải Châu", "max_price": 9_000_000}))):
        cid = db.create_client(POSTER, name=name, requirements=req)
        db.touch_contact(cid, broker_id=POSTER)
        res = db.post_xbroker_request(POSTER, cid, "web")
        assert res["ok"], res
        db.match.add_match_response(res["request_id"], R.BROKER, listing_ids=[mine[i % len(mine)]["id"]])
        reqs.append(res["request_id"])
    # (giới hạn nới giữ nguyên cho tới hết phiên chụp: lần đăng của "Khách Lẻ" cũng cần)
    # yêu cầu thứ hai: người đăng đã mở bảng, yêu cầu thứ nhất thì chưa
    db.xbroker.mark_board_seen(reqs[1], POSTER)
    lonely = db.create_client(R.BROKER, name="Khách Lẻ", requirements={"bedrooms": 9, "district": "Cẩm Lệ", "max_price": 1_000_000})
    db.touch_contact(lonely, broker_id=R.BROKER)
    _DONE.append(True)
    return lonely


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_xbroker3(world, scheme):
    import db
    lonely = _seed(world)
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    tag = "sang" if scheme == "light" else "toi"
    page, ctx = R.open_page(world, "/xbroker", ".tn-sent", scheme=scheme)
    try:
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / ("01-da-de-xuat-%s.png" % tag)))
        txt = page.inner_text("body")
        assert "Chưa xem" in txt and "Đã xem lúc" in txt
        assert "Hạnh" not in txt and "Khách A" not in txt and "0911000222" not in txt
    finally:
        ctx.close()
    page, ctx = R.open_page(world, "/clients/" + lonely, "[data-xpost]", scheme=scheme)
    try:
        page.click("[data-xpost]")
        page.wait_for_selector(".tn-toast, [role=status]", timeout=8000)
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("02-toast-chua-co-mg-%s.png" % tag)))
        assert "Chưa có môi giới nào có căn khớp" in page.inner_text("body")
    finally:
        ctx.close()

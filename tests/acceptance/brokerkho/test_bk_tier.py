"""BROKER-KHO spec 4 + 6: the page is premium only. Free -> the shared 404 and 402 in the mini app; premium -> 200;
premium ends -> 404 at once, the name stays the broker's; premium again -> the old link opens again.
Hiding a listing works on every tier."""
import re

from brokerkho_harness import COPY, E, F, P, Q, app, open_page, world  # noqa: F401


def _not_found_like(app, path):
    status, _data, raw, headers = app.call("GET", path)
    assert status == 404, f"{path}: phải trả 404 chung (spec 6), nhận {status}"
    assert COPY["N1"] in raw and COPY["N2"] in raw, f"{path}: 404 phải là trang chung N1/N2 (COPY.md mục D)"
    return raw


def test_premium_sees_the_page(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, raw, headers = app.m(slug)
    assert status == 200, f"/m/{slug} của MG premium phải 200, nhận {status}"
    assert "text/html" in headers.get("content-type", "")
    assert 'data-id="L1"' in raw, "căn đang cho thuê phải có dòng trên trang (spec 5.2)"
    assert headers.get("x-frame-options") == "DENY", "trang công khai không được nhúng khung (như /s/)"


def test_free_broker_has_no_page_and_the_mini_app_says_premium(app):
    app.world.add("L1", F)
    status, data, raw, _ = app.page_settings(F)
    assert status == 402, f"GET /api/broker-page cho MG free phải 402 (spec 3.1), nhận {status}"
    assert data.get("error") == "tier_required" and data.get("feature") == "s_stock", data
    assert data.get("text_vi") == COPY["C37"].format(you="anh"), "MG free thấy đúng câu C37 (COPY.md)"
    assert not app.world.rows("SELECT * FROM broker_pages WHERE broker_id=?", (F,)), \
        "MG free không được tạo trang/tên (spec 3.1)"
    _not_found_like(app, "/m/hoa-le")


def test_expired_premium_is_404_at_once_and_keeps_the_name(app):
    app.world.add("L1", E)
    slug = open_page(app, E)
    assert app.m(slug)[0] == 200
    app.world.end_premium(E)
    _not_found_like(app, f"/m/{slug}")
    status, data, _raw, _ = app.page_settings(E)
    assert status == 402 and data.get("state") == "expired" and data.get("slug") == slug, data
    assert data.get("text_vi") == COPY["C39"].format(slug=slug, you="anh"), "hết premium: câu C39 (COPY.md)"
    status, data, _raw, _ = app.rename(P, slug)
    assert status == 409 and data.get("error") == "slug_taken", \
        f"tên của MG hết premium vẫn giữ cho MG đó, người khác không lấy được (Khanh 03/12), nhận {status} {data}"


def test_premium_again_reopens_the_old_link(app):
    app.world.add("L1", E)
    slug = open_page(app, E)
    app.world.end_premium(E)
    assert app.m(slug)[0] == 404
    app.world.set_premium(E)
    status, _d, raw, _ = app.m(slug)
    assert status == 200 and 'data-id="L1"' in raw, "lên premium lại thì link cũ mở lại được (Khanh 03/12)"


def test_hidden_listing_is_not_on_the_page_nor_in_the_json(app):
    app.world.add("L1", P)
    app.world.add("L2", P, price_vnd=9_000_000)
    slug = open_page(app, P)
    status, data, raw, _ = app.call("PUT", "/api/broker-page/hidden", uid=P, body={"listing_id": "L2", "hidden": True})
    assert status == 200, f"ẩn căn phải 200, nhận {status} {raw[:200]}"
    _s, _d, page, _ = app.m(slug)
    assert 'data-id="L1"' in page and 'data-id="L2"' not in page, "căn ẩn không hiện trên /m/ (spec 5.2)"
    status, data, _raw, _ = app.call("GET", f"/api/m/{slug}/listings")
    assert status == 200 and [i["id"] for i in data["items"]] == ["L1"], data
    status, data, _raw, _ = app.page_settings(P)
    assert data["counts"] == {"shown": 1, "hidden": 1}, "ô xem trước C3 đếm căn hiện/ẩn (spec 7.2)"
    app.call("PUT", "/api/broker-page/hidden", uid=P, body={"listing_id": "L2", "hidden": False})
    assert 'data-id="L2"' in app.m(slug)[2], "bỏ ẩn thì căn hiện lại"


def test_free_broker_can_hide_a_listing_too(app):
    app.world.add("L9", F)
    status, data, raw, _ = app.call("PUT", "/api/broker-page/hidden", uid=F, body={"listing_id": "L9", "hidden": True})
    assert status == 200, f"ẩn căn được với mọi gói (Khanh 03/12), MG free nhận {status} {raw[:200]}"
    assert app.world.rows("SELECT * FROM broker_page_hidden WHERE broker_id=? AND listing_id='L9'", (F,))


def test_hiding_someone_elses_listing_is_404(app):
    app.world.add("LQ", Q)
    app.world.add("LP", P)
    own = app.call("PUT", "/api/broker-page/hidden", uid=P, body={"listing_id": "LP", "hidden": True})[0]
    assert own == 200, f"route ẩn căn phải có (spec 3.2), căn của chính MG nhận {own}"
    status, _d, _raw, _ = app.call("PUT", "/api/broker-page/hidden", uid=P, body={"listing_id": "LQ", "hidden": True})
    assert status == 404, "listing_id của MG khác: 404 như mọi route sở hữu (server._ownership_ok)"


def test_only_open_listings_are_shown(app):
    app.world.add("Lok", P)
    app.world.add("Lrent", P, status="rented")
    app.world.add("Ldraft", P, status="draft")
    app.world.add("Ldel", P, status="deleted")
    slug = open_page(app, P)
    page = app.m(slug)[2]
    assert 'data-id="Lok"' in page
    for lid in ("Lrent", "Ldraft", "Ldel"):
        assert f'data-id="{lid}"' not in page, f"{lid}: chỉ căn đang cho thuê lên trang kho (spec 5.2)"
    assert re.search(r"Môi giới · [^<·]+ · 1 căn", page), "K2 đếm đúng số căn đang hiện"


def test_the_404_is_the_same_page_whatever_the_reason(app):
    app.world.add("L1", E)
    slug = open_page(app, E)
    app.world.end_premium(E)
    expired = _not_found_like(app, f"/m/{slug}")
    unknown = _not_found_like(app, "/m/khong-co-ai")
    free = _not_found_like(app, "/m/hoa-le")
    bad = _not_found_like(app, "/m/A%20b")
    assert expired == unknown == free == bad, "mọi trường hợp không mở được trả CÙNG một trang (chống dò, spec 6)"

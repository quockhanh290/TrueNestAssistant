"""BROKER-KHO tên trang /m/<tên>, luật Khanh chốt 04/12/2026 (thay spec 5.1–5.4 cũ: tự đặt tên, gợi ý, 30 ngày một lần).

- Tên trang = username Telegram viết thường, giữ nguyên gạch dưới; đồng bộ mỗi khi MG mở màn Trang kho (initData).
- Không có username, hoặc username trùng tên hệ thống: dùng mã số Telegram /m/<user id>.
- Đổi username (hoặc mất username): tên cũ chuyển hướng 301 trong 90 ngày.
- Username trùng tên cũ đang chuyển hướng của MG khác: username thắng, bỏ chuyển hướng kia (như t.me).
- Username trùng tên hiện tại (chưa đồng bộ) của MG khác: username thắng, MG kia sang mã số.
- Bỏ ô tự đặt tên: không còn PUT /api/broker-page/slug.
- Migration: trang có sẵn đổi sang username (theo brokers.username) hoặc mã số, tên cũ chuyển hướng 90 ngày.
"""
import pathlib
import sqlite3
import time
from contextlib import closing

import pytest

from brokerkho_harness import COPY, DAY, F, P, Q, app, bp, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
PAGE_JS = ROOT / "webapp" / "static" / "v3" / "pages-broker-page.js"
API2 = ROOT / "webapp" / "static" / "v2" / "api2.js"
C40 = "Theo username Telegram của {you}"
C41 = ("{You} chưa có username Telegram nên link dùng tên tạm. Đặt username trong Telegram (Cài đặt › Tên người dùng) "
       "rồi mở lại màn này, link sẽ đổi theo.")


def _settings(app, uid):
    status, data, raw, _ = app.page_settings(uid)
    assert status == 200, raw[:200]
    return data


def test_no_username_uses_the_telegram_id(app):
    app.world.add("L1", P)
    data = _settings(app, P)
    assert data["slug"] == str(P), f"không có username thì tên trang là mã số Telegram, nhận {data['slug']!r}"
    assert data.get("slug_is_username") is False
    assert data.get("name_note_vi") == C41.format(You="Anh", you="anh"), "câu nhắc đặt username (Khanh duyệt 04/12)"
    status, _d, raw, _ = app.m(str(P))
    assert status == 200 and 'data-id="L1"' in raw, f"/m/{P} phải mở được trang"


def test_username_is_the_page_name_lower_case_with_underscore(app):
    app.world.add("L1", P)
    app.usernames[P] = "Minh_Anh"
    data = _settings(app, P)
    assert data["slug"] == "minh_anh", f"tên trang = username viết thường, giữ gạch dưới, nhận {data['slug']!r}"
    assert data.get("slug_is_username") is True and not data.get("name_note_vi")
    assert data.get("name_sub_vi") == C40.format(you="anh")
    status, _d, raw, _ = app.m("minh_anh")
    assert status == 200 and 'data-id="L1"' in raw, "/m/minh_anh phải mở được (gạch dưới hợp lệ)"
    status, _d, _raw, headers = app.m("Minh_Anh")
    assert status == 301 and headers.get("location") == "/m/minh_anh", "chữ hoa chuyển về chữ thường"
    assert app.call("GET", "/api/m/minh_anh/listings")[0] == 200, "API công khai nhận tên có gạch dưới"
    row = app.world.rows("SELECT username FROM brokers WHERE user_id=?", (P,))[0]
    assert row["username"] == "Minh_Anh", "đồng bộ cả brokers.username theo initData"


def test_changing_username_redirects_the_old_name_for_90_days(app):
    app.world.add("L1", P)
    app.usernames[P] = "old_name"
    assert _settings(app, P)["slug"] == "old_name"
    app.usernames[P] = "new_name"
    assert _settings(app, P)["slug"] == "new_name", "mở lại màn sau khi đổi username: tên đổi theo, không giới hạn 30 ngày"
    status, _d, _raw, headers = app.m("old_name", "lang=en")
    assert status == 301 and headers.get("location") == "/m/new_name?lang=en", (status, headers.get("location"))
    app.world.exec("UPDATE broker_page_aliases SET expires_at=? WHERE slug=?", (time.time() - 1, "old_name"))
    status, _d, raw, _ = app.m("old_name")
    assert status == 404 and COPY["N1"] in raw, "quá 90 ngày: tên cũ là 404 chung"


def test_losing_the_username_falls_back_to_the_id_and_redirects(app):
    app.world.add("L1", P)
    app.usernames[P] = "minh_anh"
    _settings(app, P)
    app.usernames.pop(P)
    assert _settings(app, P)["slug"] == str(P)
    status, _d, _raw, headers = app.m("minh_anh")
    assert status == 301 and headers.get("location") == f"/m/{P}"


@pytest.mark.parametrize("name", ["support", "settings", "static", "login", "media", "staging", "truenest"])
def test_a_reserved_username_uses_the_id(app, name):
    app.usernames[P] = name
    assert _settings(app, P)["slug"] == str(P), f"username {name!r} trùng tên hệ thống -> mã số"


def test_username_wins_over_another_brokers_old_redirect(app):
    app.world.add("LP", P)
    app.world.add("LQ", Q)
    app.usernames[P] = "foo_bar"
    _settings(app, P)
    app.usernames[P] = "p_new"
    _settings(app, P)                                  # foo_bar is now P's old name, redirecting
    app.usernames[Q] = "foo_bar"                       # Telegram gave the freed username to Q
    assert _settings(app, Q)["slug"] == "foo_bar", "username thắng chuyển hướng cũ của MG khác"
    status, _d, raw, _ = app.m("foo_bar")
    assert status == 200 and 'data-id="LQ"' in raw and 'data-id="LP"' not in raw, "/m/foo_bar là trang của Q"


def test_username_wins_over_another_brokers_stale_name(app):
    app.world.add("LP", P)
    app.world.add("LQ", Q)
    app.usernames[P] = "foo_bar"
    _settings(app, P)                                  # P later renames in Telegram but never reopens the screen
    app.usernames[Q] = "foo_bar"
    assert _settings(app, Q)["slug"] == "foo_bar"
    row = app.world.rows("SELECT slug FROM broker_pages WHERE broker_id=?", (P,))[0]
    assert row["slug"] == str(P), f"MG đang giữ tên cũ chuyển sang mã số, nhận {row['slug']!r}"
    status, _d, raw, _ = app.m(str(P))
    assert status == 200 and 'data-id="LP"' in raw
    status, _d, raw, _ = app.m("foo_bar")
    assert status == 200 and 'data-id="LQ"' in raw


def test_rename_route_is_gone(app):
    open_page(app, P)
    status = app.call("PUT", "/api/broker-page/slug", P, {"slug": "minh-anh"})[0]
    assert status in (404, 405), f"bỏ ô tự đặt tên: route đổi tên không còn, nhận {status}"
    assert "renameBrokerPage" not in API2.read_text(encoding="utf-8")
    js = PAGE_JS.read_text(encoding="utf-8")
    assert 'data-act="slug"' not in js and "data-slug" not in js, "màn cài đặt không còn ô tự đặt tên"
    assert "name_note_vi" in js and "name_sub_vi" in js, "màn hiện dòng phụ C40 / câu nhắc C41 từ máy chủ"


def test_free_broker_still_gets_402(app):
    status, data, _raw, _ = app.page_settings(F)
    assert status == 402 and data.get("error") == "tier_required"


def test_migration_moves_old_names_to_username_or_id(world):
    """Trang tạo trước 04/12 có tên tự đặt / tự sinh: lần migrate đầu đổi sang username (brokers.username) hoặc mã số,
    tên cũ chuyển hướng 90 ngày; chạy lại không đổi gì."""
    now = time.time()
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE brokers SET username='MinhAnh_P' WHERE user_id=?", (P,))
        conn.execute("UPDATE brokers SET username=NULL WHERE user_id=?", (Q,))
        conn.execute("DELETE FROM broker_page_meta")
        for uid, slug in ((P, "tran-minh-anh"), (Q, "tran-minh-anh-2")):
            conn.execute("INSERT INTO broker_pages(broker_id, slug, slug_changed_at, created_at, updated_at)"
                         " VALUES (?,?,?,?,?)", (uid, slug, now - 5 * DAY, now, now))
        conn.commit()
    import db
    db.init_db(world.path)
    pages = {r["broker_id"]: r["slug"] for r in world.rows("SELECT broker_id, slug FROM broker_pages")}
    assert pages == {P: "minhanh_p", Q: str(Q)}, pages
    aliases = {r["slug"]: r["broker_id"] for r in world.rows("SELECT slug, broker_id FROM broker_page_aliases")}
    assert aliases == {"tran-minh-anh": P, "tran-minh-anh-2": Q}, aliases
    exp = world.rows("SELECT MIN(expires_at) AS e FROM broker_page_aliases")[0]["e"]
    assert exp > now + 89 * DAY, "tên cũ chuyển hướng 90 ngày"
    world.exec("UPDATE brokers SET username='other_p' WHERE user_id=?", (P,))
    db.init_db(world.path)
    assert world.rows("SELECT slug FROM broker_pages WHERE broker_id=?", (P,))[0]["slug"] == "minhanh_p", \
        "migration chỉ chạy một lần; sau đó tên đồng bộ khi MG mở màn"


def test_page_name_for_is_pure():
    name_for = bp().page_name_for
    assert name_for(123, "Minh_Anh") == "minh_anh"
    assert name_for(123, None) == "123"
    assert name_for(123, "") == "123"
    assert name_for(123, "support") == "123"
    assert name_for(123, "bad name!") == "123", "username không đúng dạng Telegram -> mã số"

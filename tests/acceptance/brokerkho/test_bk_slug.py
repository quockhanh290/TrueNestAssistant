"""BROKER-KHO spec 5: the /m/<name> rules. Valid names, reserved names, taken names, one rename per 30 days,
old name 301 for 90 days (then the shared 404), suggestions from the broker's name."""
import re
import time

import pytest

from brokerkho_harness import COPY, DAY, F, P, Q, app, bp, open_page, world  # noqa: F401


def test_the_suggested_name_drops_accents_and_takes_a_number_when_taken(app):
    assert open_page(app, P) == "tran-minh-anh", "gợi ý tên = tên MG bỏ dấu, gạch nối (spec 5.3)"
    assert open_page(app, Q) == "tran-minh-anh-2", "tên đã có người dùng thì thêm số (spec 5.3)"
    assert open_page(app, P) == "tran-minh-anh", "mở lại không đổi tên"


VALID = ["abc", "minh-anh", "a1-b2", "nha-dep-son-tra-2026", "a" * 30]
INVALID = ["ab", "a" * 31, "1abc", "-abc", "abc-", "ab--cd", "minh anh", "minh_anh", "trần", "abc.def", ""]
RESERVED = ["admin", "api", "kho", "truenest", "static", "media", "help", "staging", "v3"]
# One server per test, names looped inside (keeps the file under 30 s); every message names its case.


def test_valid_names_are_accepted(app):
    open_page(app, P)
    for name in VALID:
        app.world.exec("UPDATE broker_pages SET slug_changed_at=NULL WHERE broker_id=?", (P,))
        status, data, raw, _ = app.rename(P, name)
        assert status == 200 and data.get("slug") == name, f"{name!r} hợp lệ (spec 5.1), nhận {status} {raw[:200]}"


def test_invalid_names_are_refused_with_c34(app):
    open_page(app, P)
    for name in INVALID:
        status, data, _raw, _ = app.rename(P, name)
        assert status == 400 and data.get("error") == "bad_slug", f"{name!r} phải bị từ chối (spec 5.1): {status} {data}"
        assert data.get("error_vi") == COPY["C34"], name


def test_upper_case_is_folded_to_lower_case(app):
    open_page(app, P)
    status, data, _raw, _ = app.rename(P, "Minh-Anh")
    assert status == 200 and data.get("slug") == "minh-anh", "chữ hoa được hạ thành chữ thường (spec 5.1)"


def test_reserved_names_read_as_taken_with_a_suggestion(app):
    open_page(app, P)
    for name in RESERVED:
        status, data, _raw, _ = app.rename(P, name)
        assert status == 409 and data.get("error") == "slug_taken", f"{name!r} nằm trong danh sách cấm (spec 5.2): {data}"
        suggest = data.get("suggest")
        assert suggest and suggest != name and re.fullmatch(r"[a-z][a-z0-9-]{2,29}", suggest), data
        assert data.get("error_vi") == COPY["C33"].format(suggest=suggest), name


def test_a_name_taken_by_another_broker_is_409_whatever_the_case(app):
    open_page(app, P)
    open_page(app, Q)
    assert app.rename(P, "minh-anh")[0] == 200
    status, data, _raw, _ = app.rename(Q, "MINH-ANH")
    assert status == 409 and data.get("error") == "slug_taken", data
    assert data.get("suggest") == "minh-anh-2", "gợi ý = tên + số nhỏ nhất còn trống (spec 5.3)"


def test_second_rename_within_30_days_is_refused_with_c35(app):
    open_page(app, P)
    status, data, _raw, _ = app.rename(P, "minh-anh")
    assert status == 200
    assert data.get("can_rename_after"), "trả mốc được đổi tên lần sau (spec 3.2)"
    status, data, _raw, _ = app.rename(P, "minh-anh-moi")
    assert status == 409 and data.get("error") == "rename_too_soon", f"đổi lần 2 trong 30 ngày phải bị từ chối: {data}"
    text = data.get("error_vi") or ""
    assert re.fullmatch(r"Anh đổi tên được lần nữa sau \d{2}/\d{2}/\d{4}\.", text), \
        f"câu C35 với {{you}}=anh viết hoa đầu câu, ngày dd/mm/yyyy giờ Việt Nam (spec 5.4): {text!r}"


def test_the_first_name_given_by_the_system_does_not_count_as_a_rename(app):
    open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200, "tên tự gợi ý không tính là một lần đổi (spec 5.4)"


def test_renaming_to_the_same_name_is_a_free_no_op(app):
    open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200
    status, data, _raw, _ = app.rename(P, "minh-anh")
    assert status == 200 and data.get("slug") == "minh-anh", "đặt lại đúng tên đang có: 200, không tính lần đổi"


def test_rename_is_allowed_again_after_30_days(app):
    open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200
    app.world.exec("UPDATE broker_pages SET slug_changed_at=? WHERE broker_id=?", (time.time() - 31 * DAY, P))
    assert app.rename(P, "minh-anh-moi")[0] == 200


def test_the_old_name_redirects_301_for_90_days_then_is_the_shared_404(app):
    app.world.add("L1", P)
    old = open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200
    status, _d, _raw, headers = app.m(old)
    assert status == 301 and headers.get("location") == "/m/minh-anh", \
        f"tên cũ chuyển hướng 301 sang tên mới (spec 5.4), nhận {status} {headers.get('location')}"
    status, _d, _raw, headers = app.m(old, "lang=en")
    assert status == 301 and headers.get("location") == "/m/minh-anh?lang=en", "giữ chuỗi truy vấn khi chuyển hướng"
    app.world.exec("UPDATE broker_page_aliases SET expires_at=? WHERE slug=?", (time.time() - 1, old))
    status, _d, raw, _ = app.m(old)
    assert status == 404 and COPY["N1"] in raw, "quá 90 ngày: tên cũ là 404 chung"


def test_nobody_else_can_take_an_old_name_for_90_days(app):
    old = open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200
    open_page(app, Q)
    status, data, _raw, _ = app.rename(Q, old)
    assert status == 409 and data.get("error") == "slug_taken", "tên cũ trong 90 ngày không ai khác lấy được"


def test_the_owner_may_take_back_the_old_name(app):
    old = open_page(app, P)
    assert app.rename(P, "minh-anh")[0] == 200
    app.world.exec("UPDATE broker_pages SET slug_changed_at=? WHERE broker_id=?", (time.time() - 31 * DAY, P))
    status, data, _raw, _ = app.rename(P, old)
    assert status == 200 and data.get("slug") == old, "chính MG lấy lại tên cũ của mình được (spec 5.4)"
    assert app.m("minh-anh")[0] == 301, "tên vừa bỏ thành tên cũ chuyển hướng"


def test_upper_case_link_redirects_to_the_lower_case_name(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    status, _d, _raw, headers = app.m(slug.upper())
    assert status == 301 and headers.get("location") == f"/m/{slug}"


def test_free_broker_cannot_rename(app):
    status, data, _raw, _ = app.rename(F, "hoa-le")
    assert status == 402 and data.get("error") == "tier_required"


def test_validate_slug_is_a_pure_function():
    validate = bp().validate_slug
    assert validate("Minh-Anh") == "minh-anh"
    for bad in ("ab", "ab--c", "trần"):
        with pytest.raises(ValueError):
            validate(bad)

"""SPONSOR1 (07/12/2026) — điều kiện căn (mục 3) + cài đặt/cổng (mục 4) của docs/research/sponsor-credit-1-spec-07-12.md.

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
import datetime
import glob
import os
import sys
import time
from unittest.mock import patch

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

from core import config  # noqa: E402
import db  # noqa: E402

DAY = 86400
ADMIN = 99021


def _photos(n):
    from media.listing_photos import add_entry
    entries = []
    for i in range(n):
        entries = add_entry(entries, telegram_file_id="f%d" % i)
    return entries


def full_listing(now, **parsed_extra):
    parsed = {"price_vnd": 12_000_000, "district": "Sơn Trà", "primary_phone": "0905123456", "bedrooms": 2,
              "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
              "available_from": datetime.date.today().isoformat(), "min_lease_months": 6, "deposit_months": 1,
              "pet_policy": "ask", "area_m2": 68}
    parsed.update(parsed_extra)
    parsed = {k: v for k, v in parsed.items() if v is not None}
    return {"id": 1, "status": "active", "parsed": parsed,
            "photos": _photos(3),
            "confirmed_at": now - 2 * DAY, "updated_at": now - 2 * DAY}


@pytest.fixture
def rules():
    from db import sponsor_rules
    return sponsor_rules


def test_full_listing_is_ok(rules):
    now = time.time()
    g = rules.listing_gaps(full_listing(now), now=now)
    assert g == {"ok": True, "missing": [], "stale": False, "price_warning": False, "inactive": False}


def test_monthly_costs_are_not_required(rules):
    now = time.time()
    lst = full_listing(now)
    for k in ("electricity_price", "water_price", "management_fee", "amenities", "description"):
        assert k not in lst["parsed"]
    assert rules.listing_gaps(lst, now=now)["ok"] is True


def test_two_photos_and_no_area(rules):
    now = time.time()
    lst = full_listing(now, area_m2=None)
    lst["photos"] = _photos(2)
    g = rules.listing_gaps(lst, now=now)
    assert g["ok"] is False
    assert g["missing"] == ["photos", "area_m2"]
    assert rules.missing_text_vi(g["missing"]) == "Thiếu ảnh (cần 3), diện tích"


@pytest.mark.parametrize("missing, text", [
    (["area_m2"], "Thiếu diện tích"),
    (["photos"], "Thiếu ảnh (cần 3)"),
    ([], ""),
])
def test_missing_text(rules, missing, text):
    assert rules.missing_text_vi(missing) == text


def test_required_field_missing_keeps_required_order(rules):
    now = time.time()
    lst = full_listing(now, deposit_months=None, bedrooms=None)
    g = rules.listing_gaps(lst, now=now)
    assert g["missing"] == ["bedrooms", "deposit_months"]
    assert rules.missing_text_vi(g["missing"]) == "Thiếu số phòng ngủ, tiền cọc"


def test_zero_area_counts_as_missing(rules):
    now = time.time()
    assert rules.listing_gaps(full_listing(now, area_m2=0), now=now)["missing"] == ["area_m2"]


def test_confirmation_must_be_within_14_days(rules):
    now = time.time()
    lst = full_listing(now)
    lst["confirmed_at"] = now - 13 * DAY
    assert rules.listing_gaps(lst, now=now)["stale"] is False
    lst["confirmed_at"] = now - 15 * DAY
    g = rules.listing_gaps(lst, now=now)
    assert g["stale"] is True and g["ok"] is False and g["missing"] == []
    lst["confirmed_at"] = None
    lst["updated_at"] = now - 1 * DAY
    assert rules.listing_gaps(lst, now=now)["stale"] is False, "falls back to updated_at like CONFIRMED_SQL"


def test_rented_listing_is_inactive(rules):
    now = time.time()
    lst = full_listing(now)
    lst["status"] = "rented"
    g = rules.listing_gaps(lst, now=now)
    assert g["inactive"] is True and g["ok"] is False


def test_price_in_description_that_disagrees_is_flagged(rules):
    now = time.time()
    lst = full_listing(now, description="Cho thuê căn hộ 2PN giá 20 triệu/tháng")
    g = rules.listing_gaps(lst, now=now)
    assert g["price_warning"] is True and g["ok"] is False


def test_rules_never_call_ai(rules, monkeypatch):
    from ai import ai_budget
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no AI")))
    now = time.time()
    rules.listing_gaps(full_listing(now, description="giá 12 triệu"), now=now)


# ------------------------------------------------------------------ settings + gate
@pytest.fixture
def cfg(monkeypatch, tmp_path):
    path = str(tmp_path / "sponsor1s.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    from db import settings, gate
    return settings, gate


def _set(settings, key, value):
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


def test_settings_registered_in_money_with_defaults(cfg):
    settings, gate = cfg
    for key, default in (("SPONSOR_ENABLED", False), ("SPONSOR_PRICE_VND", 5000), ("SPONSOR_MIN_TOPUP_VND", 50000)):
        spec = settings.REGISTRY[key]
        assert spec.group == "money" and spec.default == default, key
        assert settings.MENU_OF.get(key, spec.group) == "money"
    assert settings.REGISTRY["SPONSOR_ENABLED"].label_vi == "Căn tài trợ"
    assert settings.REGISTRY["SPONSOR_ENABLED"].help_vi == (
        "Bật thì môi giới gửi được căn tài trợ cho khách đã đồng ý nhận; tắt thì ẩn mục tài trợ và không trừ credit "
        "của căn chưa được mở.")
    assert settings.REGISTRY["SPONSOR_PRICE_VND"].label_vi == "Giá căn tài trợ"
    assert settings.REGISTRY["SPONSOR_MIN_TOPUP_VND"].label_vi == "Nạp tối thiểu"
    assert gate.sponsor_enabled() is False
    assert gate.sponsor_price_vnd() == 5000 and gate.sponsor_min_topup_vnd() == 50000


def test_switch_and_paysafe_drive_topup_open(cfg):
    settings, gate = cfg
    assert gate.sponsor_topup_open() is False
    _set(settings, "SPONSOR_ENABLED", True)
    assert gate.sponsor_enabled() is True and gate.sponsor_topup_open() is True
    _set(settings, "PAYMENT_SAFE_MODE", True)
    assert gate.sponsor_enabled() is True and gate.sponsor_topup_open() is False, "PAYSAFE hides the top-up only"
    _set(settings, "PAYMENT_SAFE_MODE", False)
    _set(settings, "SPONSOR_ENABLED", False)
    assert gate.sponsor_topup_open() is False


def test_topup_options_follow_settings(cfg):
    settings, gate = cfg
    assert gate.sponsor_topup_options() == [{"amount_vnd": 50000, "credits": 10}, {"amount_vnd": 100000, "credits": 20},
                                            {"amount_vnd": 200000, "credits": 40}]
    _set(settings, "SPONSOR_PRICE_VND", 10000)
    _set(settings, "SPONSOR_MIN_TOPUP_VND", 30000)
    assert gate.sponsor_topup_options() == [{"amount_vnd": 30000, "credits": 3}, {"amount_vnd": 60000, "credits": 6},
                                            {"amount_vnd": 120000, "credits": 12}]


def test_only_gate_and_settings_read_the_switch():
    hits = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if rel.startswith(("tests/", ".claude/", "ui/", ".coord/", "docs/")) or rel in ("db/settings.py", "db/gate.py"):
            continue
        with open(path, encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
        if '"SPONSOR_ENABLED"' in text or "'SPONSOR_ENABLED'" in text:
            hits.append(rel)
    assert hits == [], hits

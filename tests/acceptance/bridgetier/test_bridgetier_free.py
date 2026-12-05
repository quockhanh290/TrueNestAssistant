"""BRIDGEFREE acceptance (05/12/2026). Khanh chốt: cầu Zalo/WhatsApp thuộc gói MIỄN PHÍ (thay Q3 04/12).

Một công tắc duy nhất: TIER_PREMIUM_BRIDGE (bảng quyền ADMINSETTINGS), mặc định TẮT.
- Tắt (mặc định), kể cả khi PILOT_MODE tắt: môi giới Miễn phí dùng cầu đầy đủ; không chặn, không C1–C4,
  /linkzalo /linkwhatsapp và API cấp mã chạy như cũ.
- Luật Premium của BRIDGETIER chỉ chạy khi admin bật công tắc VÀ PILOT_MODE tắt. Chưa chạy thì không kích hoạt
  (không ghi activated_at, không chụp danh sách chuyển tiếp): 30 ngày chỉ bắt đầu đếm khi luật thật sự chạy.
ACCEPTANCE FILE: người code không sửa/skip/xfail tệp này; chỉ sửa code sản phẩm.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_bridgetier import (  # noqa: E402,F401
    ADMIN, F, L, P, U, Z, World, _cmd, _forward, call, make_ctx, need, refusal,
)


@pytest.fixture
def free(monkeypatch, tmp_path):
    """DB mới, PILOT_MODE tắt, công tắc để mặc định."""
    world = World(monkeypatch, str(tmp_path / "bridgefree.db"))
    from db import gate
    assert not gate.pilot_mode_status(path=world.path)["enabled"], "fixture: PILOT_MODE tắt"
    return world


def _activated(world):
    if not world.has_table("bridge_tier_meta"):
        return None
    rows = world.rows("SELECT value FROM bridge_tier_meta WHERE key='activated_at'")
    return float(rows[0]["value"]) if rows else None


def _premium_only(world, on=True):
    from db import settings
    settings.set("TIER_PREMIUM_BRIDGE", on, ADMIN, path=world.path)


def test_bridge_is_a_free_feature_by_default(free):
    from db import gate, settings
    assert gate.FEATURE_TIER["bridge"] == "free"
    assert settings.get("TIER_PREMIUM_BRIDGE", free.path) is False
    assert gate.feature_refusal(F, "bridge") is None
    assert gate.feature_refusal(U, "bridge") is None


def test_free_broker_post_goes_through_with_pilot_off(free):
    assert refusal(F) is None and refusal(U) is None and refusal(L) is None
    ctx = make_ctx()
    _forward(ctx, F)
    assert ctx.application.update_queue.items, "Free + PILOT_MODE tắt -> tin qua cầu vào hàng như cũ"
    texts = " ".join(c["text"] for c in ctx.bot.calls)
    assert "chưa được đăng" not in texts and "quyền của gói Premium" not in texts, "không C3"


def test_free_broker_links_and_api_work_with_pilot_off(free):
    text, _kb = _cmd("cmd_linkzalo", F)
    assert "quyền của gói Premium" not in text, "không C4"
    assert free.code_rows(F) == 1, "Free vẫn được cấp mã nối Zalo"
    text, _kb = _cmd("cmd_linkwhatsapp", U)
    assert "quyền của gói Premium" not in text
    assert free.code_rows(U) == 1, "Free vẫn được cấp mã nối WhatsApp"
    code, data = call("POST", "/api/bridges/code", L, {"channel": "zalo"})
    assert code == 200 and data.get("code"), (code, data)
    code, data = call("GET", "/api/bridges", F)
    assert code == 200 and (data.get("tier") or {}).get("locked") is False, data.get("tier")


def test_no_tier_notices_and_no_activation_by_default(free):
    assert need("db.bridge_tier", "due_notices")() == [], "không C1/C2"
    refusal(F)
    _forward(make_ctx(), Z)
    assert _activated(free) is None, "chưa kích hoạt, 30 ngày chưa đếm"


def test_turning_premium_only_on_starts_the_rules_and_snapshots_then(free):
    refusal(F)
    free.link_zalo(L)
    _premium_only(free)
    assert refusal(F) is not None, "admin bật -> Free không nối bị chặn"
    assert refusal(L) is None, "L đang nối lúc bật -> được chuyển tiếp"
    assert _activated(free) is not None
    g = free.grace(L)
    assert g is not None and g.get("eligible") == 1


def test_premium_only_on_but_pilot_on_keeps_bridge_free_without_activation(free):
    from db import gate
    assert gate.set_pilot_mode(ADMIN, True, path=free.path)["kind"] == "ok"
    _premium_only(free)
    assert refusal(F) is None
    assert need("db.bridge_tier", "due_notices")() == []
    assert _activated(free) is None, "PILOT_MODE bật -> chưa đếm 30 ngày"
    assert gate.set_pilot_mode(ADMIN, False, path=free.path)["kind"] == "ok"
    assert refusal(F) is not None
    assert _activated(free) is not None


def test_turning_premium_only_off_again_frees_the_bridge_and_keeps_the_activation(free):
    _premium_only(free)
    assert refusal(F) is not None
    at = _activated(free)
    _premium_only(free, False)
    assert refusal(F) is None
    assert need("db.bridge_tier", "due_notices")() == []
    assert _activated(free) == at
    _premium_only(free)
    assert _activated(free) == at


def test_premium_broker_unaffected(free):
    assert refusal(P) is None
    _premium_only(free)
    assert refusal(P) is None

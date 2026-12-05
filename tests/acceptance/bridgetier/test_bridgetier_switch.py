"""BRIDGESWITCH acceptance (05/12/2026): công tắc BRIDGE_TIER_ENABLED cho luật cầu Premium (BRIDGETIER).

Điều phối 05/12: prod ngày đầu chạy PILOT_MODE; mặc định phải giữ hành vi cũ (cầu miễn phí) tới khi admin bật.
Luật cầu chỉ có hiệu lực khi BRIDGE_TIER_ENABLED bật VÀ PILOT_MODE tắt. Khi chưa hiệu lực:
- không chặn ai, không báo C1/C2, trang cầu không khoá;
- KHÔNG kích hoạt (không ghi activated_at), để 30 ngày chuyển tiếp chỉ bắt đầu đếm khi luật thật sự chạy
  và danh sách người được chuyển tiếp chụp đúng lúc đó.
ACCEPTANCE FILE: người code không sửa/skip/xfail tệp này; chỉ sửa code sản phẩm.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from test_bridgetier import (  # noqa: F401  (fixture helpers)
    ADMIN, DAY, F, L, P, U, Z, World, _cmd, _forward, call, make_ctx, need, refusal,
)


@pytest.fixture
def off(monkeypatch, tmp_path):
    """DB mới, công tắc để mặc định (không ai bật)."""
    return World(monkeypatch, str(tmp_path / "bridgeswitch.db"))


def _activated(world):
    if not world.has_table("bridge_tier_meta"):
        return None
    rows = world.rows("SELECT value FROM bridge_tier_meta WHERE key='activated_at'")
    return float(rows[0]["value"]) if rows else None


def _enable(world, on=True):
    from db import settings
    settings.set("BRIDGE_TIER_ENABLED", on, ADMIN, path=world.path)


def test_switch_setting_exists_and_defaults_off(off):
    from db import settings
    assert settings.get("BRIDGE_TIER_ENABLED", off.path) is False
    spec = settings._spec("BRIDGE_TIER_ENABLED")
    assert spec is not None


def test_switch_off_free_broker_uses_the_bridge_like_before(off):
    assert refusal(F) is None and refusal(U) is None and refusal(L) is None
    ctx = make_ctx()
    _forward(ctx, F)
    assert ctx.application.update_queue.items, "công tắc tắt -> tin qua cầu vào hàng như cũ"
    assert not any("chưa được đăng" in c["text"] for c in ctx.bot.calls), "không báo C3 khi công tắc tắt"


def test_switch_off_link_commands_and_api_work_like_before(off):
    _cmd("cmd_linkzalo", F)
    assert off.code_rows(F) == 1, "công tắc tắt -> Free vẫn được cấp mã nối"
    code, data = call("POST", "/api/bridges/code", U, {"channel": "zalo"})
    assert code == 200 and data.get("code"), (code, data)
    code, data = call("GET", "/api/bridges", F)
    assert code == 200 and (data.get("tier") or {}).get("locked") is False, data.get("tier")


def test_switch_off_sends_no_tier_notices_and_does_not_activate(off):
    due = need("db.bridge_tier", "due_notices")
    assert due() == []
    refusal(F)
    _forward(make_ctx(), Z)
    assert _activated(off) is None, "công tắc tắt -> chưa kích hoạt, chưa bắt đầu đếm 30 ngày"


def test_grace_snapshot_is_taken_when_the_switch_is_turned_on(off):
    refusal(F)                         # chạy code khi công tắc tắt: không được chụp danh sách
    off.link_zalo(L)                   # L nối khi luật chưa chạy -> vẫn là người đang dùng cầu
    _enable(off)
    assert refusal(L) is None, "L đang nối lúc bật công tắc -> được chuyển tiếp"
    assert refusal(F) is not None, "F không nối -> bị chặn ngay khi bật"
    at = _activated(off)
    assert at is not None
    g = off.grace(L)
    assert g is not None and g.get("eligible") == 1


def test_switch_on_but_pilot_on_keeps_bridge_free_and_does_not_activate(off):
    from db import gate
    assert gate.set_pilot_mode(ADMIN, True, path=off.path)["kind"] == "ok"
    _enable(off)
    assert refusal(F) is None
    assert need("db.bridge_tier", "due_notices")() == []
    assert _activated(off) is None, "PILOT_MODE bật -> 30 ngày chưa được đếm"
    assert gate.set_pilot_mode(ADMIN, False, path=off.path)["kind"] == "ok"
    assert refusal(F) is not None
    assert _activated(off) is not None


def test_turning_the_switch_off_again_frees_the_bridge_and_keeps_the_activation(off):
    _enable(off)
    assert refusal(F) is not None
    at = _activated(off)
    _enable(off, False)
    assert refusal(F) is None, "admin tắt lại -> cầu miễn phí như cũ"
    assert need("db.bridge_tier", "due_notices")() == []
    assert _activated(off) == at, "ngày kích hoạt không bị ghi lại"
    _enable(off)
    assert _activated(off) == at


def test_premium_unaffected_by_the_switch(off):
    assert refusal(P) is None
    _enable(off)
    assert refusal(P) is None

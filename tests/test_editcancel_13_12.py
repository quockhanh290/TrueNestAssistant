"""EDITCANCEL 13/12/2026: «❌ Giữ nguyên» trong bước sửa một trường của THẺ XÁC NHẬN phải vẽ lại
đúng thẻ đó (giữ dữ liệu, ghi chú, dòng «↗️»), ở cả 3 kênh, qua đường thật bot.on_callback.

Gốc lỗi: bot._LEAVE_STEP_PREFIXES coi «editcancel:» là nút rời bước, nên release_pending_steps
xoá thẻ xác nhận của kênh TRƯỚC khi edit_cancel_cb chạy -> «Còn N tin nháp» + trang chi tiết.
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_zalofwd_13_12 import (CASES, IDS, OWNER, _cards, _fwd_card, _line,  # noqa: E402,F401
                                _open_price_edit, _tap, h)
import db  # noqa: E402
from core import confirm_channel as _cc  # noqa: E402


@pytest.mark.timeout(120)
@pytest.mark.parametrize("channel,source", CASES, ids=IDS)
def test_keep_button_redraws_the_card_via_router(h, channel, source):
    lid = _fwd_card(h, channel, source)
    _open_price_edit(h, lid, channel)
    before = db.get_listing(lid)["parsed"].get("price_vnd")
    out = _tap(h, OWNER, f"editcancel:{lid}:0:a", channel)
    texts = [e.get("text") or "" for e in out]
    cards = _cards(out)
    assert cards and _line(source) in cards[-1], texts
    assert not any("tin nháp" in t for t in texts), texts
    ud = h.ctx(OWNER).user_data
    assert (ud.get(_cc.card_key(channel)) or {}).get("listing_id") == lid
    assert not ud.get(_cc.scoped_key("editing", channel))
    assert db.get_listing(lid)["parsed"].get("price_vnd") == before


@pytest.mark.timeout(120)
def test_keep_button_on_detail_screen_still_leaves_steps(h):
    """Ngoài thẻ xác nhận (không có thẻ cho căn này) nút vẫn rời bước như cũ."""
    lid = _fwd_card(h, "telegram", "Kênh X")
    h.ctx(OWNER).user_data.pop("confirming", None)
    h.ctx(OWNER).user_data["editing"] = {"listing_id": lid, "field": "price_vnd"}
    _tap(h, OWNER, f"editcancel:{lid}:0:a", "telegram")
    assert not h.ctx(OWNER).user_data.get("editing")

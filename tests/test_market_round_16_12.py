"""MKROUND 16/12 (Khanh): % «tin ghi» do AI doc -> so nguyen + «khoảng»/«about»; phia khach giu le."""
import pytest

from db.market import copy as C
from db.market.blocks import _lease
from webapp.api_market import _insight_text


def test_pct_about_rounding():
    assert C.fmt_pct_about(11.24, "vi") == "11"
    assert C.fmt_pct_about(11.5, "en") == "12"          # nua len
    assert C.fmt_pct_about(0.4, "vi") == "0"            # < 0,5: giu «khoảng 0%», khong luat rieng
    assert "chỉ khoảng 0% tin ghi" in C.text("mk2.ins.lease.why", "vi").replace("{field_pct}", C.fmt_pct_about(0.4))


@pytest.mark.parametrize("lang,ask,field", [("vi", "57,0%", "khoảng 11%"), ("en", "57.0%", "about 11%")])
def test_lease_why_and_foreign_why(lang, ask, field):
    p = {"ask_pct": 57.04, "field_pct": 11.24, "foreign_pct": 30.0}
    _, why = _insight_text({"kind": "lease", "params": p}, lang)
    assert ask in why and field in why and "11,2" not in why and "11.2" not in why
    p = {"foreign_pct": 30.0, "wifi": 40.0, "quiet": 20.0, "workspace": 10.0, "field_wifi": 11.24}
    _, why = _insight_text({"kind": "foreign", "params": p}, lang)
    assert field in why and ("40,0%" in why or "40.0%" in why)  # phia khach giu le


def test_mk3_src_text_but_bar_value_unchanged():
    b = _lease({"ask_pct": 57.04, "field_pct": 11.24}, {}, "vi")
    assert "khoảng 11%" in str(b) and "11,2" not in str(b)
    assert "11.24" in str(b) or 11.24 in str(b)  # gia tri so cua thanh giu nguyen
    assert "about 11%" in str(_lease({"ask_pct": 57.04, "field_pct": 11.24}, {}, "en"))

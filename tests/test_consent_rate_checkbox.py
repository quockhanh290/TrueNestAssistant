"""Khanh 04/12: the first consent checkbox reads the fee rate from settings (TRUENEST_FEE_RATE).
CONSENTCOPY 06/12: wording changed (fee applies only to clients dealt through TrueNest), approved verbatim by Khanh."""
import re
from pathlib import Path

from db import broker_terms, settings
from db.core import init_db
from webapp import broker_text

ROOT = Path(__file__).resolve().parent.parent
CHK_TAIL_VI = (", chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi "
               "được quản lý thông qua hệ thống TrueNest.")
CHK_VI = "Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng" + CHK_TAIL_VI
CHK_EN = ("I accept the Terms of use, including the {rate} client introduction fee, which applies only to clients who deal "
          "with me through the TrueNest system, not to my own clients that I manage in the TrueNest system.")


def test_checkbox_rate_follows_the_setting(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "is_admin", lambda uid: True)
    db = str(tmp_path / "t.db")
    init_db(db)
    assert broker_terms.numbers(db)["rate_text"] == "25%"
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=1, path=db)
    assert broker_terms.numbers(db)["rate_text"] == "20%"
    vi = CHK_VI.replace("{rate}", broker_terms.numbers(db)["rate_text"])
    assert vi == "Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách 20% hoa hồng" + CHK_TAIL_VI


def test_checkbox_text_is_a_template_fed_by_the_api_rate():
    js = (ROOT / "webapp" / "static" / "v3" / "pages-terms.js").read_text(encoding="utf-8")
    assert CHK_VI in js and "25%" not in js and "30%" not in js
    assert re.search(r"rate:\s*\(d\.numbers && d\.numbers\.rate_text\)", js)
    assert broker_text.EN[CHK_VI] == CHK_EN

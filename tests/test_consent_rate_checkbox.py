"""Khanh 04/12: the first consent checkbox reads the fee rate from settings (TRUENEST_FEE_RATE), wording unchanged."""
import re
from pathlib import Path

from db import broker_terms, settings
from db.core import init_db
from webapp import broker_text

ROOT = Path(__file__).resolve().parent.parent
CHK_VI = "Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng."
CHK_EN = "I accept the Terms of use, including the {rate} client introduction fee."


def test_checkbox_rate_follows_the_setting(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "is_admin", lambda uid: True)
    db = str(tmp_path / "t.db")
    init_db(db)
    assert broker_terms.numbers(db)["rate_text"] == "30%"
    settings.set("TRUENEST_FEE_RATE", 0.25, actor=1, path=db)
    assert broker_terms.numbers(db)["rate_text"] == "25%"
    vi = CHK_VI.replace("{rate}", broker_terms.numbers(db)["rate_text"])
    assert vi == "Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách 25% hoa hồng."


def test_checkbox_text_is_a_template_fed_by_the_api_rate():
    js = (ROOT / "webapp" / "static" / "v3" / "pages-terms.js").read_text(encoding="utf-8")
    assert CHK_VI in js and "30%" not in js
    assert re.search(r"rate:\s*\(d\.numbers && d\.numbers\.rate_text\)", js)
    assert broker_text.EN[CHK_VI] == CHK_EN

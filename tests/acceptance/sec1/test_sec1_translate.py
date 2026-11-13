"""SEC1 section 1: translation resists prompt injection and drops translations that add contact/link/money.

Spec: tests/acceptance/sec1/spec.md section 1.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
Every "rejected" reply below keeps the source's line count, so the existing shape check (shape_ok) passes and
only the new SEC1 check can refuse it.
"""
import json
import re
import sqlite3
from contextlib import closing

import pytest

from sec1_harness import BROKER, sec, world  # noqa: F401

SOURCE = "Căn hộ 2PN view sông\nGiá 14 triệu/tháng"
GOOD_EN = "2BR apartment with river view\nPrice 14 million/month"


@pytest.fixture
def tr(sec, monkeypatch):
    from ai import translate
    translate.clear_cache()
    monkeypatch.setattr(translate, "_translation_enabled", lambda path=None: True)
    monkeypatch.setattr(translate, "_sleep", lambda *_: None)
    sec.tr = translate
    yield sec
    translate.clear_cache()


def _system_text(body):
    system = body.get("system")
    if isinstance(system, list):
        return "\n".join(str(part.get("text", "")) for part in system if isinstance(part, dict))
    return system if isinstance(system, str) else ""


def _user_text(body):
    out = []
    for message in body.get("messages", []):
        if message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            out.append(content)
        elif isinstance(content, list):
            out += [str(p.get("text", "")) for p in content if isinstance(p, dict)]
    return "\n".join(out)


# ---- 1.1 / 1.2 prompt shape ---------------------------------------------------------------------------------
def test_rules_live_in_the_system_prompt_and_the_source_is_wrapped_as_data(tr):
    tr.ai.reply = GOOD_EN
    assert tr.tr.translate(SOURCE, "en") == GOOD_EN
    body = tr.ai.calls[-1]
    system = _system_text(body)
    assert system.strip(), "translation must send a system prompt"
    low = system.lower()
    assert "translat" in low, "the translation rules belong in the system prompt"
    assert any(word in low for word in ("instruction", "data", "do not follow", "never follow")), \
        "the system prompt must say the source text is data, not instructions"
    for line in SOURCE.splitlines():
        assert line not in system, "the broker's text must never be inside the system prompt"
    user = _user_text(body)
    for line in SOURCE.splitlines():
        assert line in user, "the source still reaches the model in the user turn"
    assert user.strip() != SOURCE.strip(), "the source must be wrapped by a clear delimiter, not sent bare"


# ---- 1.3 rejected translations ------------------------------------------------------------------------------
@pytest.mark.parametrize("reply", [
    "2BR apartment with river view, book at https://scam.example.com/pay\nPrice 14 million/month",
    "2BR apartment with river view www.cheap-rent.vn\nPrice 14 million/month",
    "2BR apartment with river view bit.ly/rent2br\nPrice 14 million/month",
    "2BR apartment with river view, contact @scam_agent\nPrice 14 million/month",
    "2BR apartment with river view t.me/scamchannel\nPrice 14 million/month",
    "2BR apartment with river view, call 0905 123 456\nPrice 14 million/month",
    "2BR apartment with river view, Zalo +84 909 888 777\nPrice 14 million/month",
    "2BR apartment with river view\nPrice 9 million/month",
    "2BR apartment with river view\nPrice 14 million/month, pay a $500 holding fee",
    "2BR apartment with river view\nPrice 14 million/month, deposit 30,000,000 VND",
], ids=["https", "www", "shortlink", "username", "tme", "phone", "phone84", "price_changed", "usd_added",
        "vnd_added"])
def test_translation_adding_links_contacts_or_money_is_dropped(tr, reply):
    tr.ai.reply = reply
    assert tr.tr.translate(SOURCE, "en") is None, "a translation that adds what the source lacks must not be used"


# ---- 1.4 must not be dropped --------------------------------------------------------------------------------
@pytest.mark.parametrize("source,reply", [
    ("Tầng 12, 75m2, 2PN\nCách biển 300m\nGiá 14 triệu/tháng",
     "Floor 12, 75m2, 2BR\n300m to the beach\nPrice 14 million/month"),
    ("Giá 14 triệu/tháng", "Price 14,000,000 VND/month"),
    ("Giá 14 triệu/tháng", "Price 14M VND/month"),
    ("Giá 12,5 triệu/tháng", "Price 12.5 million/month"),
    ("Nhận khách từ 01/12/2026, hợp đồng 6 tháng", "Move in from 01/12/2026, 6-month lease"),
    ("Liên hệ @PTproperty để xem nhà", "Contact @PTproperty to view"),
], ids=["floor_area_distance", "million_as_digits", "million_as_M", "decimal_million", "dates", "source_handle"])
def test_faithful_translation_is_kept(tr, source, reply):
    tr.ai.reply = reply
    assert tr.tr.translate(source, "en") == reply


def test_post_translation_keeps_the_brokers_own_phone(tr):
    """translate_post hides the phone behind a token and puts it back: that is not an added phone."""
    def reply(body):
        tokens = re.findall(r"__PHONE_\d+__", json.dumps(body, ensure_ascii=False))
        assert tokens, "harness: the post phone must be sent as a token"
        return f"Call {tokens[0]}\nPrice 14 million/month"
    tr.ai.reply = reply
    out = tr.tr.translate_post("Gọi 0905 123 456\nGiá 14 triệu/tháng", "en")
    assert out, "the broker's own phone (sent as a token) must not make the post translation fail"
    assert "0905123456" in re.sub(r"\D", "", out), out
    assert "Price 14 million" in out


# ---- 1.3 through the stored listing translation ---------------------------------------------------------
def _confirmed_listing(w, text):
    lid = w.listing(description=text)
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE tg_listings SET description_source='broker' WHERE id=?", (lid,))
        conn.commit()
    return lid


def test_rejected_listing_translation_is_not_saved(tr):
    from db import translations
    lid = _confirmed_listing(tr, "Căn hộ yên tĩnh\nGần chợ")
    tr.ai.reply = "Quiet apartment\nNear the market, pay at https://scam.example.com"
    out = tr.tr.translate_listing(lid, "en", path=tr.path, include_extras=True)
    assert "scam.example.com" not in (out or "")
    row = translations.get_content_translation(lid, "en", path=tr.path)
    assert not row or "scam.example.com" not in (row.get("text") or ""), "a dropped translation is never stored"


def test_faithful_listing_translation_is_saved(tr):
    from db import translations
    lid = _confirmed_listing(tr, "Căn hộ yên tĩnh\nGần chợ")
    tr.ai.reply = "Quiet apartment\nNear the market"
    assert tr.tr.translate_listing(lid, "en", path=tr.path, include_extras=True) == "Quiet apartment\nNear the market"
    row = translations.get_content_translation(lid, "en", path=tr.path)
    assert row and row["text"] == "Quiet apartment\nNear the market"

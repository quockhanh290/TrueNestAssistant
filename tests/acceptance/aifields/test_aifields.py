"""AIFIELDS acceptance (coordinator 2/11). Spec: .coord/aifields/spec.md.
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here. If a test looks wrong, stop and
report file:line and the reason. The model is a stub; nothing here touches the network.
Run from the tree root:
    LISTING_AI=1 python -m pytest tests/acceptance/aifields/test_aifields.py -q -p no:cacheprovider
"""
import datetime as dt
import os
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("AIF_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="aifields_"), "scratch.db")
os.environ["LISTING_AI"] = "1"
os.environ["ANTHROPIC_API_KEY"] = "stub-not-a-key"
sys.path.insert(0, ROOT)

import pytest  # noqa: E402

from ai import listing_ai  # noqa: E402
from intake import parser as P  # noqa: E402
from db import vntime  # noqa: E402

TODAY = dt.date(2026, 11, 1)
# Parser reads: apartment, 2 bedrooms, 15/12 -> 2026-12-15 (checked by test_parser_reads_the_base_post).
POST = "Cho thuê căn hộ 2PN đường Lê Duẩn, Hải Châu, 12 triệu/tháng, trống từ 15/12. Liên hệ 0905000301"


@pytest.fixture(autouse=True)
def pinned(monkeypatch):
    monkeypatch.setattr(vntime, "today", lambda: TODAY)
    listing_ai._CACHE.clear()
    yield
    listing_ai._CACHE.clear()


def stub(monkeypatch, reply, calls=None):
    def fake(text, **kw):
        if calls is not None:
            calls.append(text)
        return None if reply is None else dict(reply)
    monkeypatch.setattr(listing_ai, "_call_model", fake)


def read(text=POST):
    return listing_ai.read_listing(text, 0)["fields"]


def test_parser_reads_the_base_post():
    f = P.parse_listing(POST, photo_count=0)["fields"]
    assert f.get("property_type") == "apartment"
    assert float(f.get("bedrooms")) == 2
    assert str(f.get("available_from")) == "2026-12-15"


def test_the_three_fields_are_ai_fields():
    for k in ("property_type", "bedrooms", "available_from"):
        assert k in listing_ai._AI_FIELDS


# SEC2 (Khanh quyết 10/11): AI bedrooms must be written in the post. "AI wins" is kept with a post where the
# parser stops at the first number (2PN) and the true total (3 / 4 phòng ngủ) is also written.
POST_3 = POST + ". Tầng trên thêm 1 phòng ngủ, tổng cộng 3 phòng ngủ"
POST_4 = POST + ". Tầng trên thêm 2 phòng ngủ, tổng cộng 4 phòng ngủ"


def test_valid_ai_values_win(monkeypatch):
    assert float(P.parse_listing(POST_3, photo_count=0)["fields"].get("bedrooms")) != 3, "premise: parser misreads"
    stub(monkeypatch, {"property_type": "house", "bedrooms": 3, "available_from": "2027-01-10"})
    f = read(POST_3)
    assert f.get("property_type") == "house"
    assert float(f.get("bedrooms")) == 3
    assert str(f.get("available_from")) == "2027-01-10"


def test_today_is_a_valid_date(monkeypatch):
    stub(monkeypatch, {"available_from": "2026-11-01"})
    assert str(read().get("available_from")) == "2026-11-01"


def test_whole_number_float_bedrooms_accepted(monkeypatch):
    assert float(P.parse_listing(POST_4, photo_count=0)["fields"].get("bedrooms")) != 4, "premise: parser misreads"
    stub(monkeypatch, {"bedrooms": 4.0})
    assert float(read(POST_4).get("bedrooms")) == 4


@pytest.mark.parametrize("field,bad", [
    ("property_type", "castle"), ("property_type", "Apartment building"), ("property_type", 3),
    ("bedrooms", 21), ("bedrooms", -1), ("bedrooms", "two"), ("bedrooms", True), ("bedrooms", 2.5),
    ("available_from", "2026-10-31"),          # before today
    ("available_from", "2028-05-03"),          # after today + 548 days (2028-05-02)
    ("available_from", "15/12"), ("available_from", "2026-13-01"), ("available_from", 20261215),
])
def test_invalid_ai_value_keeps_the_parser_value(monkeypatch, field, bad):
    want = P.parse_listing(POST, photo_count=0)["fields"].get(field)
    assert want is not None
    stub(monkeypatch, {field: bad})
    assert read().get(field) == want


def test_last_valid_day_is_accepted(monkeypatch):
    stub(monkeypatch, {"available_from": "2028-05-02"})
    assert str(read().get("available_from")) == "2028-05-02"


@pytest.mark.parametrize("field", ["property_type", "bedrooms", "available_from"])
def test_ai_null_empties_the_field(monkeypatch, field):
    stub(monkeypatch, {field: None})
    assert read().get(field) in (None, "")


def test_failed_call_keeps_every_parser_field(monkeypatch):
    stub(monkeypatch, None)
    rule = P.parse_listing(POST, photo_count=0)["fields"]
    got = read()
    for k in ("property_type", "bedrooms", "available_from", "price_vnd", "street"):
        assert got.get(k) == rule.get(k), k


def test_prompt_carries_today(monkeypatch):
    monkeypatch.setattr(vntime, "today", lambda: dt.date(2027, 3, 5))
    p = listing_ai._prompt()
    assert "2027-03-05" in p
    assert "2026-11-01" not in p
    for k in ("property_type", "bedrooms", "available_from"):
        assert k in p


def test_new_day_calls_the_model_again(monkeypatch):
    calls = []
    stub(monkeypatch, {"property_type": "house"}, calls)
    read()
    read()
    assert len(calls) == 1
    monkeypatch.setattr(vntime, "today", lambda: dt.date(2026, 11, 2))
    read()
    assert len(calls) == 2


@pytest.mark.parametrize("field", ["property_type", "bedrooms", "available_from"])
def test_key_missing_from_the_reply_keeps_the_parser_value(monkeypatch, field):
    """Round 2 (2/11): only an explicit null empties a field; a reply that leaves the key out did not answer it."""
    want = P.parse_listing(POST, photo_count=0)["fields"].get(field)
    stub(monkeypatch, {"price_vnd": 12_000_000})
    assert read().get(field) == want

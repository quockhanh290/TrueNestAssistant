"""PTYPEINFER 15/12 (Khanh): a home type counts only when the renter typed one. The model must not turn "2 phòng ngủ"
into a căn hộ; no type typed -> the Ember bot asks "Loại nhà". Fake model, no network."""
import datetime as dt
import io
import json

import pytest

from ai import ai_budget, ai_health, demand_ai
from renter import renter_rules as rules

NOW = dt.datetime(2026, 12, 15, 10)
NO_TYPE = "Mình cần thuê 2 phòng ngủ ở Sơn Trà, tầm 12 triệu"


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def fake_model(monkeypatch):
    def run(text, answer):
        body = json.dumps({"content": [{"type": "text", "text": json.dumps(answer)}], "usage": {}}).encode()
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-real")
        monkeypatch.setattr(demand_ai.urllib.request, "urlopen", lambda *a, **k: _Resp(body))
        monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: object())
        monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
        monkeypatch.setattr(ai_health, "ok", lambda *a, **k: None)
        return demand_ai._read_demand(text, NOW, [])
    return run


def _answer(kind):
    return {"max_price_vnd": 12000000, "bedrooms": [2], "districts": ["Sơn Trà"], "property_type": kind}


def test_a_type_the_text_never_names_is_dropped_and_ember_asks(fake_model):
    parsed = fake_model(NO_TYPE, _answer("apartment"))
    assert "property_type" not in parsed and "property_types" not in parsed
    assert parsed["bedrooms"] == 2
    assert rules.next_draft_step(parsed, NO_TYPE, 1, "ember") == "ptype"


@pytest.mark.parametrize("text,kind", [
    ("Cần thuê căn hộ 2 phòng ngủ ở Sơn Trà 12 triệu", "apartment"),
    ("Cần thuê nhà 2 phòng ngủ ở Sơn Trà 12 triệu", "house"),
    ("Cần thuê studio ở Sơn Trà 8 triệu", "studio"),
    ("thuê 아파트 2룸 미케 12 triệu", "apartment"),
    ("снять квартиру 2 комнаты Сон Тя 12 триệu", "apartment"),
    ("租公寓 两居 山茶 12 triệu", "apartment"),
])
def test_a_type_the_text_names_is_kept(fake_model, text, kind):
    parsed = fake_model(text, _answer(kind))
    assert parsed.get("property_type") == kind
    assert rules.next_draft_step(parsed, text, 1, "ember") != "ptype"


def test_several_types_in_the_text_keep_the_list(fake_model):
    text = "Cần thuê biệt thự hoặc nhà phố 3 phòng ngủ ở Sơn Trà, giá dưới 30 triệu"
    parsed = fake_model(text, _answer("villa"))
    assert parsed["property_types"] == ["house", "villa"] and "property_type" not in parsed


def test_a_wrong_model_type_loses_to_the_rule_type(fake_model):
    parsed = fake_model("Cần thuê nhà nguyên căn Sơn Trà 12 triệu", _answer("apartment"))
    assert parsed["property_type"] == "house"


def test_the_secretary_reader_is_rules_only():
    parsed = demand_ai._fallback(NO_TYPE, NOW)
    assert "property_type" not in parsed and "property_types" not in parsed

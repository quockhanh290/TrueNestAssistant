"""RENTERINTAKEA 03/12 (Khanh quyết, ba lỗi bộ đọc luật Opus đã nêu): test chấp nhận, Opus viết.

ACCEPTANCE FILE: người code không sửa, đổi tên, skip hay xfail gì ở đây; chỉ sửa code sản phẩm.

1. «đậu đỗ xe oto» (hai động từ liền nhau rồi mới «xe oto») là muốn chỗ để ô tô: softreq "car".
2. Tin chỉ ghi tháng, mà tháng đó là tháng hiện tại, không được ra ngày 01 đã qua: ngày vào = hôm nay.
   Cả đường luật (AI lỗi) lẫn đường AI trả "YYYY-MM". Tháng sau vẫn là ngày 01 của tháng đó.
3. «не студия» (không phải studio) không phải bằng chứng studio (0 phòng); «студия» vẫn là.
AI không bao giờ được gọi thật: urlopen bị thay; ai_budget / ai_health bị thay (không ghi DB).
"""
import datetime as dt
import json
import os
import tempfile
import urllib.request

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="ruleread_fix_"), "t.db"))

from ai import ai_budget, ai_health, demand_ai  # noqa: E402
from db import softreq  # noqa: E402

NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
TODAY = "2026-12-03"


class _Resp:
    def __init__(self, text):
        self.body = json.dumps({"content": [{"type": "text", "text": text}],
                                "usage": {"input_tokens": 1, "output_tokens": 1}}).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


@pytest.fixture
def read(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: {"t": 1})
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "ok", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "failed", lambda *a, **k: None)

    def run(text, answer=None):
        def urlopen(req, timeout=None, **_k):
            if answer is None:
                raise OSError("AI down")       # rules only
            return _Resp(answer)
        monkeypatch.setattr(urllib.request, "urlopen", urlopen)
        return demand_ai.read_demand_ex(text, NOW)["parsed"]
    return run


# ---- 1. car ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Cần căn hộ 2 phòng ngủ Sơn Trà, đường rộng rãi, đậu đỗ xe oto",
    "Cần nhà nguyên căn, có chỗ đậu đỗ xe ô tô",
    "cần chỗ đỗ đậu xe oto",
])
def test_double_verb_car_parking_is_car(text):
    assert "car" in softreq.extract_keys(text)


@pytest.mark.parametrize("text", [
    "có chỗ đậu xe oto",          # đã đúng trước đây, phải giữ
    "đỗ xe oto được",
])
def test_old_car_phrases_still_car(text):
    assert "car" in softreq.extract_keys(text)


@pytest.mark.parametrize("text", [
    "có chỗ để xe máy",
    "nhà gần bến xe, không cần chỗ đậu",
])
def test_no_car_without_car_word(text):
    assert "car" not in softreq.extract_keys(text)


def test_double_verb_car_reaches_the_request(read):
    got = read("Cần căn hộ 2 phòng ngủ Sơn Trà, tối đa 15 triệu, đậu đỗ xe oto")
    assert "car" in (got.get("softreq_keys") or [])


# ---- 2. month-only = current month ----------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Cần phòng vào ở tháng 12, tối đa 5 triệu",
    "Cần căn hộ 1 phòng ngủ, vào ở đầu tháng 12",
])
def test_rules_current_month_is_today_not_a_past_first(read, text):
    assert read(text).get("move_in") == TODAY


def test_rules_next_month_is_still_the_first(read):
    assert read("Cần phòng vào ở tháng 1, tối đa 5 triệu").get("move_in") == "2027-01-01"


def test_ai_month_only_current_month_is_today(read):
    got = read("Нужна квартира, 1 спальня, заезд декабрь 2026", '{"bedrooms":[1],"move_in":"2026-12"}')
    assert got.get("move_in") == TODAY


def test_ai_month_only_next_month_is_still_the_first(read):
    got = read("我1月份想租一间公寓", '{"move_in":"2027-01","property_type":"apartment"}')
    assert got.get("move_in") == "2027-01-01"


def test_ai_exact_future_day_unchanged(read):
    got = read("Ищу квартиру с 22 декабря", '{"move_in":"2026-12-22","property_type":"apartment"}')
    assert got.get("move_in") == "2026-12-22"


# ---- 3. не студия ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    "Нужна квартира, не студия, до 15 млн",
    "1 отдельная спальня (не студия)",
    "квартира НЕ студия",
])
def test_negated_studio_is_not_studio_evidence(text):
    assert 0 not in demand_ai.bedroom_evidence(text)


@pytest.mark.parametrize("text", [
    "Ищу студию в Сон Тра",
    "Нужна студия до 8 млн",
])
def test_plain_studio_is_still_studio_evidence(text):
    assert 0 in demand_ai.bedroom_evidence(text)


def test_negated_studio_keeps_the_real_count():
    assert demand_ai.bedroom_evidence("Нужна квартира, не студия, 2 спальни") == {2}


def test_ai_studio_dropped_when_text_says_not_studio(read):
    got = read("Нужна квартира, не студия, 2 спальни, до 15 млн", '{"bedrooms":[0,2],"property_type":"apartment"}')
    assert got.get("bedroom_options") == [2]

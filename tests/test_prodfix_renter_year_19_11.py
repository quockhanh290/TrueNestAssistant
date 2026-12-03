"""PRODFIX 19/11 viec 1: ngay don vao khong co nam -> lan toi gan nhat >= hom nay (gio VN).

Loi that (tgweb-run 19/11): khach go "vao o dau thang 12" tren bot khach staging (AI that); tin "Co yeu cau
thue moi" gui moi gioi ghi "Ngay don vao: 01/12/2024". AI khong biet hom nay la ngay nao nen doan nam; gia tri
AI thang gia tri cua bo luat (fill_missing_from_rules chi dien truong AI de trong), nen 2024 duoc luu.
AI khong bao gio duoc goi that: urlopen bi thay bang ham gia.
"""
import datetime as dt
import json
import os
import tempfile
import urllib.request

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="prodfix_year_"), "t.db"))

from ai import ai_budget, demand_ai  # noqa: E402
from broker_clients.client_request import parse_client_request  # noqa: E402
from renter import renter_post  # noqa: E402

NOW = dt.datetime(2026, 11, 19, 10, 0)
TEXT = "Mình cần thuê 1 phòng ngủ gần biển Mỹ Khê, tối đa 12 triệu, vào ở đầu tháng 12"


class _Resp:
    def __init__(self, body):
        self.body = json.dumps(body).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: {"t": 1})
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    seen = []

    def install(move_in):
        def fake(req, timeout=None, **_k):
            seen.append(json.loads(req.data.decode("utf-8")))
            body = {"max_price_vnd": 12_000_000, "bedrooms": [1], "districts": ["Sơn Trà"],
                    "move_in": move_in, "off_topic": False}
            return _Resp({"content": [{"type": "text", "text": json.dumps(body)}],
                          "usage": {"input_tokens": 1, "output_tokens": 1}})
        monkeypatch.setattr(urllib.request, "urlopen", fake)
        return seen
    return install


def test_ai_guessed_past_year_rolls_to_next_occurrence(ai):
    ai("2024-12-01")
    assert demand_ai.read_demand(TEXT, NOW)["move_in"] == "2026-12-01"


def test_ai_past_month_day_without_year_goes_next_year(ai):
    ai("2026-03-05")
    assert demand_ai.read_demand("thuê studio dọn vào 5/3, 8 triệu", NOW)["move_in"] == "2027-03-05"


def test_ai_future_date_kept(ai):
    ai("2027-01-05")
    assert demand_ai.read_demand("thuê studio dọn vào 5/1, 8 triệu", NOW)["move_in"] == "2027-01-05"


def test_ai_year_the_renter_wrote_is_kept(ai):
    ai("2027-12-01")
    assert demand_ai.read_demand("studio 8 triệu, dọn vào tháng 12 năm 2027", NOW)["move_in"] == "2027-12-01"


def test_prompt_tells_the_model_today_in_vietnam(ai):
    seen = ai("2026-12-01")
    demand_ai.read_demand(TEXT, NOW)
    assert "2026-11-19" in seen[0]["system"]


def test_ai_guessed_year_same_month_stays_this_month(ai):
    # month level, same rule as the parser (SALEFIX B7: "đầu tháng 11" said in November = this November)
    # Khanh quyết 03/12 (RENTERINTAKE A mục 2): the current month never reads as a past day: today, not 01/11.
    ai("2025-11-01")
    assert demand_ai.read_demand("studio 8 triệu, dọn vào đầu tháng 11", NOW)["move_in"] == "2026-11-19"


def test_rules_month_behind_today_goes_next_year():
    assert parse_client_request("studio 8 triệu, dọn vào 5/3", reference_time=NOW)["move_in"] == "2027-03-05"


def test_rules_dau_thang_12_is_this_year():
    assert parse_client_request(TEXT, reference_time=NOW)["move_in"] == "2026-12-01"


def test_broker_post_shows_the_rolled_year(ai):
    ai("2024-12-01")
    fields = demand_ai.read_demand(TEXT, NOW)
    post = renter_post.build_broker_post({"parsed_fields": json.dumps(fields)})
    assert "01/12/2026" in post and "2024" not in post

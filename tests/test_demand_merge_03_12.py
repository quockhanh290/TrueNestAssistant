"""RENTERINTAKEA 03/12: the AI read a field right but the final demand lost it (holdout 2, stored answers).

Each case replays an AI answer stored in .coord/renterintakea-gate/out2_new.jsonl through the real
read_demand_ex. AI is never called: urlopen is replaced. ai_health / ai_budget are stubbed (no DB write).
- h2-31-ru: "1 отдельная спальня ... (не студия)" + move_in "2026-12" -> both lost.
- h2-32/36/37-ru: "одной или двумя спальнями" -> AI [1, 2], final [2].
- h2-41/43-zh, h2-13-vi: month-only move_in "2027-01" -> lost.
- h2-02-vi: the answer holds two JSON objects with prose between -> unreadable, rules-only result.
"""
import datetime as dt
import json
import os
import tempfile
import urllib.request

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="demand_merge_"), "t.db"))

from ai import ai_budget, ai_health, demand_ai  # noqa: E402

NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))

H2_31 = ("Здравствуйте всем! Ищу квартиру в Дананге в районе Ми Ан. Мои требования: * 1 отдельная спальня "
         "(не студия) * Гостиная * Отдельная кухня * Полностью меблирована * Кондиционер * Балкон * Бюджет: "
         "максимум 9 миллионов донгов в месяц * Дата заезда: декабрь 2026 * Срок аренды: минимум 6 месяцев")
H2_31_AI = ('{"max_price_vnd":9000000,"bedrooms":[1],"districts":["Ngũ Hành Sơn"],"move_in":"2026-12",'
            '"lease_months":6,"furnishing":"full","property_type":"apartment"}')
H2_32 = ("Ищу квартиру с одной или двумя спальнями на 3 месяца, начиная с 22 декабря, в Дананге, рядом с "
         "пляжем и всей необходимой инфраструктурой.")
H2_32_AI = ('{"bedrooms":[1,2],"districts":["Sơn Trà"],"move_in":"2026-12-22","lease_months":3,'
            '"property_type":"apartment","softreq_keys":["near_beach","near_amenities"]}')
H2_43 = "你好,我想为我们1月份的度假找一栋漂亮的别墅,大约住2到3个月。请在评论区发给我你们的房源。"
H2_43_AI = '{"move_in":"2027-01","property_type":"villa"}'
H2_02 = ("Hi, Mình tìm căn hộ hoặc nhà nhỏ (1-2 tầng) cho thuê ngắn hạn (3-4 tháng) từ 1/2027. Khu vực: "
         "Thanh khê/Sơn Trà 2-3 ngủ, 2 vệ sinh. full nội thất Đuờng rộng rãi, đậu đỗ xe oto")
H2_02_AI = ('{"max_price_vnd":null,"property_type":"apartment","bedrooms":[2,3],"districts":["Thanh Khê",'
            '"Sơn Trà"],"move_in":"2027-01-01","lease_months":3,"furnishing":"full","softreq_keys":["car"]}\n\n'
            'Wait, I need to correct that: the lease is "3-4 tháng", so the integer lease_months must be a '
            'single value. I\'ll keep the lower bound, which is 3.\n\n'
            '{"bedrooms":[2,3],"districts":["Thanh Khê","Sơn Trà"],"move_in":"2027-01-01","lease_months":3,'
            '"furnishing":"full","property_type":"apartment","softreq_keys":["car"]}')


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
def replay(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: {"t": 1})
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "ok", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "failed", lambda *a, **k: None)

    def run(text, answer):
        monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=None, **_k: _Resp(answer))
        return demand_ai.read_demand_ex(text, NOW)["parsed"]
    return run


def test_h2_31_digit_adjective_bedroom_survives_negated_studio(replay):
    got = replay(H2_31, H2_31_AI)
    assert got.get("bedroom_options") == [1] and got.get("bedrooms") == 1


def test_h2_31_month_only_move_in_kept(replay):
    got = replay(H2_31, H2_31_AI)
    assert str(got.get("move_in") or "").startswith("2026-12")


@pytest.mark.parametrize("text", [
    H2_32,
    "Ищу квартиру с одной или двумя спальнями рядом с пляжем Ми Кхе на 4 месяца",
    "Я приезжаю 18 ноября и ищу квартиру с одной или двумя спальнями (полностью меблированную).",
])
def test_ru_one_or_two_bedrooms_keeps_both(replay, text):
    got = replay(text, H2_32_AI)
    assert got.get("bedroom_options") == [1, 2] and got.get("bedrooms") == 1


def test_zh_month_only_move_in_becomes_first_of_month(replay):
    got = replay(H2_43, H2_43_AI)
    assert got.get("move_in") == "2027-01-01"


def test_h2_02_answer_with_self_correction_is_still_read(replay):
    got = replay(H2_02, H2_02_AI)
    assert got.get("bedroom_options") == [2, 3]
    assert str(got.get("move_in") or "").startswith("2027-01")
    assert "car" in (got.get("softreq_keys") or [])


# ---- guards that must stay as they are --------------------------------------------------------------------
def test_unsupported_ai_bedroom_still_dropped(replay):
    got = replay("Ищу квартиру с двумя спальнями в Шон Тра", H2_32_AI)
    assert got.get("bedroom_options") == [2]


@pytest.mark.parametrize("bad", ["2026-13", "2026-1", "12-2026", "2026-12-40"])
def test_invalid_move_in_still_rejected(replay, bad):
    got = replay("Thuê căn hộ 2 phòng ngủ Sơn Trà", '{"bedrooms":[2],"move_in":"%s"}' % bad)
    assert not got.get("move_in")

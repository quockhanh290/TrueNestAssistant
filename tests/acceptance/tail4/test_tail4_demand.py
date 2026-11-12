"""TAIL4 bug 2 acceptance (Opus, round 0, 12/11/2026; G1, G10: meaning only).

Spec: .coord/tail4/spec.md section 2. The AI branch of demand_ai (demand_ai.py:44-60 _validated, used at :155)
accepts any bedroom list the model returns; the listing AI branch refuses a bedroom count the text does not
support (listing_ai.py:567 _bedrooms_grounded, used at :755). After the fix the renter demand reader keeps an AI
bedroom option only when the text supports it (spec 2.2), and lets the shared rule reader fill the field instead.

The AI is never called: urllib.request.urlopen is replaced by a fake that returns the model JSON (the same seam
as tests/acceptance/clientbot/cb_harness.FakeAI). ai_budget.reserve/settle are stubbed (budget is not under test).
read_demand_ex is the function feat_renter.py:428/:463 calls.

data/demand_rows.json = demand_gold + demand_holdout (100 owner-checked renter sentences, 5 languages).
Tests named test_guard_* are green on main 3c8538c and must stay green; the others are strict xfail (red today).
"""
import datetime as dt
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

import pytest

os.environ["LISTING_AI"] = "0"
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="tail4_"), "tail4.db"))
_HERE = Path(__file__).resolve().parent
_ROOT = str(_HERE.parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import ai_budget  # noqa: E402
import demand_ai  # noqa: E402

RED = pytest.mark.xfail(strict=True, reason="TAIL4 bug 2: demand AI bedrooms not checked against the text")
NOW = dt.datetime(2026, 11, 12, 10, 0)
ROWS = json.loads((_HERE / "data" / "demand_rows.json").read_text(encoding="utf-8"))["rows"]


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
    """ai(model_json) -> the fake model answers model_json to every call."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: {"tail4": 1})
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    state = {"calls": 0}

    def install(model_json):
        def fake(req, timeout=None, **_k):
            state["calls"] += 1
            return _Resp({"content": [{"type": "text", "text": json.dumps(model_json, ensure_ascii=False)}],
                          "usage": {"input_tokens": 10, "output_tokens": 5}})
        monkeypatch.setattr(urllib.request, "urlopen", fake)
        return state
    return install


def _model(bedrooms, price=None, districts=None):
    # demand_ai.py:121 the model returns exactly these keys
    return {"max_price_vnd": price, "bedrooms": bedrooms, "districts": districts or [], "move_in": None,
            "off_topic": False}


def _options(parsed):
    # demand_ai.py:59-60 bedroom_options = sorted list, bedrooms = its first item
    return parsed.get("bedroom_options"), parsed.get("bedrooms")


# --- red today: the model invents or widens a bedroom count -----------------------------------------------
INVENTED = {   # text, model bedrooms, expected bedroom_options after the fix
    # real sentences from .coord/readfix4/probe_zh.py: 二房东 = sublandlord, not 2 rooms (SEC5, listing_ai.py:533)
    "zh_sublandlord": ("我是二房东，美溪附近公寓出租，月租800万越南盾", [2], None),
    "zh_no_sublandlord": ("想找公寓，不要二房东，预算1500万", [2], None),
    # holdout H-vi-01 (no room count at all)
    "vi_no_count": ("tim phong gan cho han, tam 8 trieu thoi", [1], None),
    # holdout2 run 2/3 (.coord/clientbot/gate-h2-run2.txt): the model widened "2卧室" to 2-4
    "zh_widened": ("想在美溪海滩附近租2卧室,预算2000万越南盾左右", [2, 3, 4], [2]),
}


@RED
@pytest.mark.parametrize("key", sorted(INVENTED))
def test_ai_bedrooms_without_support_in_text_are_dropped(ai, key):
    text, model_beds, want = INVENTED[key]
    state = ai(_model(model_beds, price=8_000_000))
    parsed = demand_ai.read_demand_ex(text, NOW)["parsed"]
    assert state["calls"] == 1                      # the AI branch ran (not the no-key fallback)
    opts, first = _options(parsed)
    assert opts == want, (key, opts)
    assert first == (want[0] if want else None), (key, first)
    assert parsed.get("max_price") == 8_000_000     # other AI fields untouched


def test_guard_supported_ai_bedrooms_kept(ai):
    state = ai(_model([2], price=12_000_000))
    parsed = demand_ai.read_demand_ex("Cần thuê căn 2PN ở Hải Châu, tầm 12 triệu/tháng", NOW)["parsed"]
    assert state["calls"] == 1
    assert _options(parsed) == ([2], 2)


# --- guard: a perfect model (owner-checked answer) is never cut by the evidence rule ---------------------------
# Spec 2.4: measured on main, listing_ai._bedrooms_in alone would wrongly cut 21 of 112 correct answers
# (студия, 单间, 스튜디오, "1-2 спальни", "3br+", "и больше", "двумя спальнями", "однушка", "三个卧室").
_WITH = [r for r in ROWS if r["bedroom_options"]]


@pytest.mark.parametrize("row", _WITH, ids=[r["id"] for r in _WITH])
def test_guard_correct_ai_answer_is_kept(ai, row):
    ai(_model(sorted(row["bedroom_options"])))
    parsed = demand_ai.read_demand_ex(row["text"], NOW)["parsed"]
    opts, first = _options(parsed)
    assert opts == sorted(row["bedroom_options"]), (row["id"], opts, row["text"])
    assert first == min(row["bedroom_options"])


def test_data_is_what_the_spec_measured():
    assert len(ROWS) == 100 and len(_WITH) == 73

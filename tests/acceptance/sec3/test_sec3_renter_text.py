"""SEC3a acceptance: the renter bot uses the new 10/day cap end to end, and the notice texts (spec 3.4, 3.5, 4)."""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "clientbot"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from cb_harness import U1, U2, env  # noqa: E402,F401
from sec3_harness import need  # noqa: E402

LANGS = ("vi", "en", "ru", "zh", "ko")


@pytest.fixture
def renv(env, monkeypatch):
    b = need("ai.ai_budget")
    sent = []
    monkeypatch.setattr(b, "_now", env.clock.ts)
    monkeypatch.setattr(b, "_spawn", lambda fn, *a, **k: fn(*a, **k))
    monkeypatch.setattr(b, "_deliver", lambda role, chat_id, text: sent.append((role, int(chat_id), text)) or True)
    env.sent = sent
    env.budget = b
    return env


def test_renter_gets_10_ai_reads_a_day_then_rules_and_one_notice(renv):
    ai = renv.ai({"max_price_vnd": 12_000_000})
    for i in range(10):
        renv.say(U1, "Ищу квартиру номер %d" % i, "ru")
    assert len(ai.calls) == 10                                  # was 5 before SEC3a
    renv.say(U1, "Ищу квартиру одиннадцатый раз", "ru")
    renv.say(U1, "Ищу квартиру двенадцатый раз", "ru")
    assert len(ai.calls) == 10                                  # the 11th and 12th are read by the rules only
    mine = [s for s in renv.sent if s[1] == U1]
    assert mine == [("renter", U1, need("ai.ai_budget_text", "text")("renter_cap", "ru"))]
    assert renv.budget.calls_today(U1, role="renter", module="demand_ai") == 10
    renv.say(U2, "Ищу квартиру", "ru")
    assert len(ai.calls) == 11                                  # another account has its own allowance


def test_renter_allowance_reopens_at_vietnam_midnight(renv):
    ai = renv.ai({"max_price_vnd": 12_000_000})
    for i in range(11):
        renv.say(U1, "Ищу квартиру номер %d" % i, "ru")
    assert len(ai.calls) == 10
    now = renv.clock.now                                         # 10:00 VN
    renv.clock.advance(hours=24 - now.hour, minutes=-now.minute)  # 00:00 VN next day
    renv.say(U1, "Ищу квартиру снова", "ru")
    assert len(ai.calls) == 11


def test_notice_texts_exist_in_five_languages_and_admin_texts_in_vietnamese():
    t = need("ai.ai_budget_text", "text")
    for key in ("broker_cap", "renter_cap"):
        seen = set()
        for lang in LANGS:
            s = t(key, lang)
            assert isinstance(s, str) and s.strip(), (key, lang)
            seen.add(s)
        assert len(seen) == 5, key                              # five real translations, not one copy
        assert t(key, "xx") == t(key, "en")                     # unknown language -> English
    for key in ("admin_warn", "admin_cap"):
        s = t(key, "vi", spent="4.10", budget="5.00")
        assert "5.00" in s
    assert "0:00" in t("broker_cap", "vi") and "0:00" in t("renter_cap", "vi")


def test_notice_texts_pass_the_pronoun_gate():
    root = HERE.parents[2]
    src = (root / "ai/ai_budget_text.py").read_text(encoding="utf-8")
    import importlib.util
    spec = importlib.util.spec_from_file_location("pron_check_sec3", root / "scripts" / "dev" / "pron_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.scan_source("ai/ai_budget_text.py", src) == []

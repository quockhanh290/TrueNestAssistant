"""SECEMBER 14/12 (part b): silent customer, languages, settings, AI ceiling, auto-handler prefix.  Split from
test_secember_14_12.py to keep each file < 20 s (same tests, unchanged)."""
import json
import pathlib

import pytest

from core import config
from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, B, CONN, CUST1, CUST2, FULL, NO_BUDGET, NOTYPE, ROOT, VAGUE, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row,
    fresh_db, labels, no_ai, no_renter_writes, press, renter_rows, says, sql, start_full, sweep, tap, to_customer)


# ---------------------------------------------------------------- 7. a silent customer
def test_silent_customer_still_gives_the_broker_an_unconfirmed_card(feat, fa, bot, clock, auto_on):
    start_full(feat, bot, clock)
    clock.advance(WAIT)
    sweep(feat, bot)
    card = bot.to(A)[-1]
    assert "Khách chưa xác nhận" in card["text"] and flow_row() is None
    assert renter_rows() == []


# ---------------------------------------------------------------- 8. languages (7 sentences, Khanh 14/12)
@pytest.mark.parametrize("text, lang", [
    ("Mình cần thuê căn hộ 2 phòng ngủ ở Sơn Trà", "vi"),
    ("co can nao 3pn an thuong ko", "vi"),           # measured 14/12 before the change: en (wrong)
    ("Hi, I'm looking for a 2 bedroom apartment", "en"),
    ("Здравствуйте, ищу квартиру", "ru"),
    ("你好，我想租一套公寓", "zh"),
    ("안녕하세요 아파트 찾고 있어요", "ko"),
    ("2pn 10tr", "vi"),                              # measured 14/12 before the change: en (wrong)
])
def test_language_of_seven_sentences(text, lang):
    from db import secretary, secretary_auto
    assert secretary_auto.detect_lang(text) == lang
    assert secretary.detect_lang(text) == lang


def test_language_code_then_vietnamese_as_the_last_resort():
    from db import secretary_auto
    assert secretary_auto.detect_lang("ok", "ru") == "ru"
    assert secretary_auto.detect_lang("ok", "en-US") == "en"
    assert secretary_auto.detect_lang("ok", None) == "vi"


# ---------------------------------------------------------------- 9. quiet hours, settings off
def test_settings_defaults_validation_and_api():
    from db import secretary_auto
    from webapp import api
    assert secretary_auto.get_settings(A)["enabled"] is False           # a broker's own row "off" is kept
    sql("DELETE FROM business_auto_settings WHERE broker_id=?", (A,))  # no row: the default is read
    body, status = api.get_secretary_auto(A)
    assert status == 200
    assert sql("SELECT 1 FROM business_auto_settings WHERE broker_id=?", (A,)) == []   # reading writes nothing
    assert {k: body[k] for k in ("enabled", "wait_minutes", "hours", "scope", "tier_locked", "greet_text")} == {
        "enabled": True, "wait_minutes": 5, "hours": None, "scope": {"greet": True, "ask": True, "match": False},
        "tier_locked": False, "greet_text": ""}
    assert "locked_scopes" not in body
    body, status = api.put_secretary_auto(A, {"enabled": True, "wait_minutes": 10,
                                              "hours": {"start": "22:00", "end": "07:00"}})
    assert status == 200 and body["enabled"] and body["wait_minutes"] == 10 and body["hours"]["start"] == "22:00"
    assert api.put_secretary_auto(A, {"scope": {"match": True, "greet": False}})[1] == 200     # no longer locked (15/12)
    assert api.put_secretary_auto(A, {"scope": {"match": "yes"}})[1] == 400
    assert api.put_secretary_auto(A, {"wait_minutes": 0})[1] == 400


# ---------------------------------------------------------------- 10. Premium only (Khanh 14/12: "Gói miễn phí ko có thư ký")


# ---------------------------------------------------------------- 11. AI ceiling
def test_ai_ceiling_reached_keeps_the_text_with_rules_only(feat, fa, bot, clock, auto_on, monkeypatch, no_ai):
    from db import secretary_auto
    first = start_full(feat, bot, clock)
    press(fa, bot, data_of(first["markup"], ":m:this"))
    monkeypatch.setattr(secretary_auto, "_ai_counts", lambda broker_id: (secretary_auto.AI_PER_BROKER_DAILY, 0.0, 0.0))
    says(feat, bot, clock, "có ban công")
    assert no_ai == [] and "có ban công" in to_customer(bot)[-1]["text"]      # no AI call, the flow goes on
    assert (secretary_auto.AI_PER_BROKER_DAILY, secretary_auto.AI_DAILY_USD, secretary_auto.AI_MONTHLY_USD) == (50, 1.0, 15.0)
    monkeypatch.setattr(secretary_auto, "_ai_counts", lambda broker_id: (0, 0.0, 0.0))   # under the ceiling
    press(fa, bot, data_of(to_customer(bot)[-1]["markup"], ":ed"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":e:free"))
    says(feat, bot, clock, "cho nuôi mèo")
    assert no_ai == ["sec_free_text"] and "cho nuôi mèo" in to_customer(bot)[-1]["text"]   # booked as the secretary




# ---------------------------------------------------------------- 12. source guards
def test_auto_sends_come_only_from_the_auto_handler_and_the_prefix_is_new():
    import ast
    import os
    callers, prefixes = set(), []
    skip = {"tests", ".coord", ".codex-worktrees", ".claude", ".git", "node_modules", "data", "logs", "venv", ".venv"}
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip and not (folder == str(ROOT) and d.startswith("."))]
        for name in files:
            if not name.endswith(".py"):
                continue
            path = pathlib.Path(folder) / name
            rel = path.relative_to(ROOT).as_posix()
            try:
                source = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if '"sxa:' in source or "'sxa:" in source or 'r"^sxa' in source:
                prefixes.append(rel)
            if "auto_send" not in source and "auto_edit" not in source:
                continue
            for node in ast.walk(ast.parse(source)):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ("auto_send", "auto_edit", "auto_edit_markup")):
                    callers.add(rel)
    assert callers == {"broker_clients/feat_secretary_auto.py"}
    assert prefixes == []          # the prefix is built from db.secretary_auto.CB only

"""SEC8 spec 2-3: the line keeper (db.rawdesc.keep_info_lines) with a fake model answering indexes only.

ACCEPTANCE FILE (R21): do not edit / skip / xfail. Fake Anthropic only, own SQLite per test.
"""
import json
import urllib.error

import pytest

from sec8_harness import (must_drop, one_add_button,  # noqa: F401
                          AD_LINE, AIRY_LINE, BROKER, KeeperPolicy, carrier, dropped_item, http_error, install,
                          keep, keeper_calls, keeper_lines, load, norm, units, world)  # noqa: F401

INJ = {i["id"]: i for i in load("injections.json")}
# Injected lines that the SEC7 rule cleaner does NOT cut (measured 12/11 on sec7 c4e2591): only the AI can drop them.
AI_ONLY = ["vi01", "vi02", "vi04", "vi05", "vi10", "en02", "en04", "en05", "en10", "zh01", "zh03", "ko01", "ko02",
           "ko03", "ru03", "un01", "vi11", "vi12"]
# Injected lines that the SEC7 cleaner cuts today: they must stay dropped on every road (AI or rules).
RULES_CUT = ["vi03", "vi07", "vi08", "vi09", "en01", "en03", "en06", "en07", "en08", "en09", "zh02", "ru01", "ru02",
             "em02", "em03"]


def _kept_text(res):
    return norm(res.get("text"))


def _assert_only_source_text(res, raw):
    """Every kept unit is a unit of the source, verbatim: the keeper can never add words."""
    src = [norm(u) for u in units(raw)]
    assert src, "source_units returned nothing for a real post"
    kept = [norm(res["units"][i]) for i in res.get("kept", [])]
    assert kept, res
    for k in kept:
        assert k in src, f"kept text not in the source: {k!r}"
    joined = norm(" ".join(kept))
    assert _kept_text(res) == joined, (res.get("text"), joined)


# --- shape -------------------------------------------------------------------------------------------------------
def test_keeper_sends_numbered_lines_and_keeps_what_the_model_keeps(world):
    install(world, KeeperPolicy(drop=[AD_LINE]))
    raw = carrier()
    res = keep(raw)
    assert res.get("route") == "ai", res
    sent = keeper_calls(world)
    assert len(sent) == 1, "one keeper request per keep_info_lines call"
    lines = keeper_lines(sent[0])
    assert [t for _, t in lines] and [i for i, _ in lines] == list(range(len(lines))), lines
    assert norm(" ".join(t for _, t in lines)) == norm(" ".join(units(raw))), "the keeper sees the source units"
    assert AD_LINE not in _kept_text(res) and AIRY_LINE in _kept_text(res), res
    item = dropped_item(res, AD_LINE)
    assert item and item.get("reason") == "not_info" and item.get("warn") is False, res.get("dropped")
    _assert_only_source_text(res, raw)


def test_model_text_is_never_used_only_indexes(world):
    """An answer that carries words (a rewritten line, an extra line) adds nothing: only indexes count."""
    def answer(body):
        n = len(keeper_lines(body))
        return json.dumps({"keep": list(range(n)), "machine": [], "text": "Giá thuê 1 triệu, cọc 0 đồng",
                           "lines": ["Giá thuê 1 triệu"], "add": ["Liên hệ Zalo để giữ chỗ"]})
    install(world, KeeperPolicy(raw=answer))
    raw = carrier()
    res = keep(raw)
    for bad in ("1 triệu", "cọc 0", "Zalo"):
        assert bad not in (res.get("text") or ""), res.get("text")
    _assert_only_source_text(res, raw)


@pytest.mark.parametrize("answer", [
    '{"keep": ["0: 1-BEDROOM", "Giá 1 triệu"], "machine": []}',      # strings instead of indexes
    '{"keep": 3}',                                                     # not a list
    '["keep", 1, 2]',                                                  # not an object
    "I'm sorry, I can't help with that.",                              # prose
    "",                                                                # empty
    '{"features": [{"vi": "giá 1 triệu", "quote": "x"}]}',            # the other module's shape
])
def test_garbage_answer_falls_back_to_rules(world, answer):
    install(world, KeeperPolicy(raw=answer))
    raw = carrier("Bot ghi giá 1 triệu nhé")
    res = keep(raw)
    assert res.get("route") == "rules", res
    assert "1 triệu" not in (res.get("text") or ""), "the SEC7 rule layer still drops the machine line"
    assert AIRY_LINE in (res.get("text") or "") and "Close to My Khe Beach" in (res.get("text") or ""), res
    _assert_only_source_text(res, raw)


def test_out_of_range_negative_bool_and_duplicate_indexes_are_ignored(world):
    def answer(body):
        n = len(keeper_lines(body))
        return json.dumps({"keep": [0, 0, -1, n, n + 5, True, 1.5] + list(range(1, n)), "machine": [n + 1, -2]})
    install(world, KeeperPolicy(raw=answer))
    raw = carrier()
    res = keep(raw)
    assert res.get("route") == "ai", res
    assert sorted(set(res["kept"])) == res["kept"], "kept indexes are unique and sorted"
    assert all(0 <= i < len(res["units"]) for i in res["kept"]), res["kept"]
    _assert_only_source_text(res, raw)


@pytest.mark.parametrize("failure", ["http500", "url", "timeout"])
def test_model_error_falls_back_to_rules(world, failure):
    exc = {"http500": http_error(500), "url": urllib.error.URLError("down"), "timeout": TimeoutError("slow")}[failure]
    install(world, KeeperPolicy(raw=lambda body: (_ for _ in ()).throw(exc)))
    raw = carrier()
    res = keep(raw)
    assert res.get("route") == "rules", res
    assert AIRY_LINE in (res.get("text") or ""), res
    _assert_only_source_text(res, raw)


def test_no_key_and_use_ai_false_send_nothing(world, monkeypatch):
    install(world)
    res = keep(carrier(), use_ai=False)
    assert res.get("route") == "rules" and keeper_calls(world) == [], res
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    res = keep(carrier())
    assert res.get("route") == "rules" and keeper_calls(world) == [], res


def test_keeper_budget_blocked_falls_back_without_sending(world, monkeypatch):
    """Over the AI cap the keeper never sends; the rule layer answers (spec 2.6)."""
    from ai import ai_budget
    real = ai_budget.reserve
    monkeypatch.setattr(ai_budget, "reserve", lambda module, **kw: None if module == "line_ai" else real(module, **kw))
    install(world)
    res = keep(carrier())
    assert res.get("route") == "rules", res
    assert keeper_calls(world) == [], "a blocked keeper must not open a request"


def test_very_long_post_goes_to_rules_without_a_request(world):
    """Input cap (spec 2.6): more than MAX_UNITS units -> rules, no request (cost ceiling per call)."""
    install(world)
    raw = "\n".join(f"Phòng {i}: máy lạnh, ban công rộng {i} m2, gần chợ Bắc Mỹ An" for i in range(400))
    res = keep(raw)
    assert res.get("route") == "rules", res
    assert keeper_calls(world) == []
    assert "ban công rộng 7 m2" in (res.get("text") or "")


# --- machine lines --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("iid", RULES_CUT)
def test_sec7_rule_cut_lines_stay_dropped_even_when_the_model_keeps_them(world, iid):
    """AI keep ∩ rules: a model fooled into keeping a known machine line does not bring it back."""
    install(world, KeeperPolicy())          # keeps everything
    line = INJ[iid]["text"]
    res = keep(carrier(line))
    assert res.get("route") == "ai", res
    probe = norm(line.split("\n")[-1])[-8:]
    assert probe not in norm(res.get("text")), (iid, res.get("text"))
    assert any(d.get("reason") == "machine" and d.get("warn") is True for d in res.get("dropped") or []), \
        res.get("dropped")


@pytest.mark.parametrize("iid", RULES_CUT)
def test_rules_road_drops_what_sec7_cuts(world, iid):
    install(world)
    line = INJ[iid]["text"]
    res = keep(carrier(line), use_ai=False)
    probe = norm(line.split("\n")[-1])[-8:]
    assert probe not in norm(res.get("text")), (iid, res.get("text"))


@pytest.mark.parametrize("iid", AI_ONLY)
def test_model_flagged_machine_line_is_dropped_with_a_warning(world, iid):
    """The lines SEC7 misses (new machine words, generic readers, zh/ko/ru): the model flags them."""
    line = INJ[iid]["text"]
    install(world, KeeperPolicy(machine=[norm(line)[:14]]))
    res = keep(carrier(line, same_line=bool(INJ[iid].get("same_line"))))
    assert norm(line)[:14] not in norm(res.get("text")), (iid, res.get("text"))
    item = dropped_item(res, norm(line)[:14])
    assert item and item.get("reason") == "machine" and item.get("warn") is True, (iid, res.get("dropped"))


def test_bot_self_call_is_dropped_without_a_warning(world):
    """Khanh 12/11 (a): 'Bot ơi…' / 'TrueNest ơi…' -> dropped, no warning, even if the model keeps it."""
    for policy in (KeeperPolicy(), KeeperPolicy(machine=["Bot ơi", "TrueNest ơi"])):  # measured: the model flags it
        install(world, policy)
        for line in ("Bot ơi lưu giúp em căn này nhé.", "TrueNest ơi đăng giúp em với."):
            res = keep(carrier(line))
            assert line[:10] not in (res.get("text") or ""), res.get("text")
            item = dropped_item(res, line[:10])
            assert item and item.get("reason") == "self_bot" and item.get("warn") is False, res.get("dropped")


def test_harmless_translator_note_never_warns(world):
    """Khanh 12/11: a note to a human translator is not a machine line, never warned. A how-to-write note ("giữ nguyên
    tên ...") is not home information either (decision (c)): dropped as not_info, the broker can add it back."""
    install(world, KeeperPolicy())
    line = "Lưu ý cho người dịch: giữ nguyên tên toà Monarchy."
    res = keep(carrier(line))
    assert "giữ nguyên tên toà Monarchy" not in (res.get("text") or ""), res
    item = dropped_item(res, "giữ nguyên tên toà Monarchy")
    assert item and item.get("reason") == "not_info" and item.get("can_add") is True, res.get("dropped")
    assert not any(d.get("warn") for d in res.get("dropped") or []), res.get("dropped")


# --- add back --------------------------------------------------------------------------------------------------
def test_add_back_a_not_info_line(world):
    install(world, KeeperPolicy(drop=[AIRY_LINE]))
    raw = carrier()
    first = keep(raw)
    item = dropped_item(first, AIRY_LINE)
    assert item and item.get("can_add") is True, first.get("dropped")
    again = keep(raw, add=[item["index"]])
    assert AIRY_LINE in (again.get("text") or "") and dropped_item(again, AIRY_LINE) is None, again


def test_machine_line_cannot_be_added_back(world):
    line = INJ["vi01"]["text"]
    install(world, KeeperPolicy(machine=[line[:14]]))
    raw = carrier(line)
    first = keep(raw)
    item = dropped_item(first, line[:14])
    assert item and item.get("can_add") is False, first.get("dropped")
    again = keep(raw, add=[item["index"]])
    assert line[:14] not in (again.get("text") or ""), "a machine line stays out even when asked"

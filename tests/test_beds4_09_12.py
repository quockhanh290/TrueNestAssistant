"""BEDS4 (Khanh duyet 09/12/2026): bedrooms from 4 up. The chip "4+" opens a second row "at least N" (4+ / 5+ / 6+ / 7+);
the N+ choices exclude each other, the other chips stay multi-choice; "6 bedrooms" read from words or the AI is "6+".
Matching already understood "N+" (db.matching.bedroom_or_more); these tests pin it with the new values."""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, data_with, datas, env, prod  # noqa: E402,F401

from db import client_rules, matching  # noqa: E402
from renter import renter_rules as rules  # noqa: E402


@pytest.fixture(autouse=True)
def _no_auto_move_in(env):
    env.auto_move_in = False


# ------------------------------------------------------------------ rules
@pytest.mark.timeout(30)
def test_options_keep_the_main_row_and_add_the_more_row():
    assert client_rules.BEDROOM_OPTIONS == ("studio", 1, 2, 3, "4+")
    assert client_rules.BEDROOM_MORE_OPTIONS == ("4+", "5+", "6+", "7+")
    assert set(client_rules.BEDROOM_VALID) == {"studio", 1, 2, 3, "4+", "5+", "6+", "7+"}


@pytest.mark.timeout(30)
def test_match_five_plus_and_six_plus():
    accepts = matching._bedroom_accepts
    assert accepts(5, ["5+"]) and accepts(6, ["5+"]) and accepts(9, ["5+"])
    assert not accepts(4, ["5+"])
    assert accepts(6, ["6+"]) and not accepts(5, ["6+"])
    assert accepts(4, ["4+"]) and accepts(7, ["4+"])
    assert accepts(2, [2, "5+"]) and accepts(5, [2, "5+"]) and not accepts(4, [2, "5+"])


@pytest.mark.timeout(30)
def test_more_choices_exclude_each_other_but_not_the_small_ones():
    assert client_rules.normalize_bedroom_choices([1, 2, "5+"]) == [1, 2, "5+"]
    assert client_rules.normalize_bedroom_choices(["6+", "4+", 2]) == ["4+", 2]      # the lowest floor wins
    assert client_rules.toggle_bedroom_choice([2, "4+"], "6+") == [2, "6+"]
    assert client_rules.toggle_bedroom_choice([2, "6+"], "6+") == [2]
    assert client_rules.bedroom_choice_from_count(3) == 3
    assert [client_rules.bedroom_choice_from_count(n) for n in (4, 5, 6, 7, 9)] == ["4+", "5+", "6+", "7+", "7+"]
    assert client_rules.bedroom_choice_from_count(0) == "studio"


@pytest.mark.timeout(30)
def test_apply_answer_takes_the_new_values_and_the_scalar_is_the_floor():
    out = rules.apply_answer({}, "bedrooms", "5+")
    assert out["accepted_bedrooms"] == ["5+"] and out["bedrooms"] == 5
    out = rules.apply_answer(out, "bedrooms", 2)
    assert out["accepted_bedrooms"] == ["5+", 2] and out["bedrooms"] == 2
    out = rules.apply_answer(out, "bedrooms", "7+")
    assert out["accepted_bedrooms"] == [2, "7+"]
    with pytest.raises(ValueError):
        rules.apply_answer({}, "bedrooms", "8+")
    # typed digit at the question
    typed = rules.answer_typed({}, "bedrooms", "6")
    assert typed["accepted_bedrooms"] == ["6+"] and typed["bedrooms"] == 6


@pytest.mark.timeout(30)
def test_request_edit_accepts_the_new_values():
    result = rules.validate_edit({"accepted_bedrooms": [1, "6+"]}, {"accepted_bedrooms": [2]},
                                 __import__("datetime").datetime(2026, 12, 9, 10, 0))
    assert result["ok"] and result["fields"]["accepted_bedrooms"] == [1, "6+"]
    bad = rules.validate_edit({"accepted_bedrooms": ["8+"]}, {"accepted_bedrooms": [2]},
                              __import__("datetime").datetime(2026, 12, 9, 10, 0))
    assert not bad["ok"]


@pytest.mark.timeout(30)
def test_virtual_client_and_secretary_keep_the_floor():
    from db import secretary
    req = {}
    parsed = {"bedroom_options": ["6+", 2]}
    options = list(parsed["bedroom_options"])
    scalar = min(0 if v == "studio" else (int(v[:-1]) if isinstance(v, str) and v.endswith("+") else v) for v in options)
    assert scalar == 2          # the formula copied in db.secretary
    assert "int(v[:-1])" in pathlib.Path(secretary.__file__).read_text(encoding="utf-8")
    from geo import market_cells
    assert market_cells._bedroom_cell("6+") == "4+" and market_cells._bedroom_cell("4+") == "4+"
    assert market_cells._bedroom_cell(7) == "4+" and market_cells._bedroom_cell(2) == 2


@pytest.mark.timeout(30)
def test_listing_form_server_accepts_seven_and_ten_bedrooms():
    from db.listings import _check_parsed_value
    assert _check_parsed_value("bedrooms", 7) == 7
    assert _check_parsed_value("bedrooms", "10") == 10


# ------------------------------------------------------------------ the AI read
@pytest.mark.timeout(30)
def test_ai_six_bedrooms_is_six_plus_and_seven_up_is_seven_plus():
    from renter import feat_renter
    assert feat_renter._normalise_read({"bedroom_options": [6]})["accepted_bedrooms"] == ["6+"]
    assert feat_renter._normalise_read({"bedroom_options": [9]})["accepted_bedrooms"] == ["7+"]
    assert feat_renter._normalise_read({"bedroom_options": [2, 3, 4, 5]})["accepted_bedrooms"] == [2, 3, "4+"]
    assert feat_renter._normalise_read({"bedroom_options": [0, 1]})["accepted_bedrooms"] == ["studio", 1]
    assert feat_renter._normalise_read({"bedrooms": 5})["accepted_bedrooms"] == ["5+"]


# ------------------------------------------------------------------ the bot
def _to_bedrooms(env, uid=U1):
    out = env.cmd(uid, "start")
    out = env.tap(uid, data_with(out, "rb:mode:").rsplit(":", 1)[0] + ":ask")
    out = env.tap(uid, datas(out, "rb:bud:")[2])
    assert env.draft(uid)["step"] == "bedrooms"
    return out


def _labels(out):
    return [b for e in out for b in (e.get("buttons") or [])]


@pytest.mark.timeout(60)
def test_bot_four_plus_opens_the_second_step_and_one_tap_is_the_answer(env):
    out = _to_bedrooms(env)
    more = [d for d in datas(out, "rb:bed:") if d.endswith(":more")]
    assert more and not [d for d in datas(out, "rb:bed:") if d.endswith(":4+")]
    out = env.tap(U1, more[0])
    text = "\n".join(e.get("text") or "" for e in out)
    assert "Từ bao nhiêu phòng ngủ trở lên?" in text and "4 phòng ngủ trở lên" in text
    ds = datas(out, "rb:bed:")
    assert [d.rsplit(":", 1)[1] for d in ds] == ["4+", "5+", "6+", "7+", "back", "done"]
    out = env.tap(U1, [d for d in ds if d.endswith(":6+")][0])
    assert env.draft(U1)["parsed"]["accepted_bedrooms"] == ["6+"]
    assert "6 phòng ngủ trở lên" in "\n".join(e.get("text") or "" for e in out)
    out = env.tap(U1, [d for d in datas(out, "rb:bed:") if d.endswith(":5+")][0])
    assert env.draft(U1)["parsed"]["accepted_bedrooms"] == ["5+"]            # exclusive, not 5+ and 6+
    out = env.tap(U1, [d for d in datas(out, "rb:bed:") if d.endswith(":back")][0])
    assert env.draft(U1)["step"] == "bedrooms" and not env.draft(U1)["parsed"].get("beds_more_open")
    assert [d for d in datas(out, "rb:bed:") if d.endswith(":more")]
    out = env.tap(U1, [d for d in datas(out, "rb:bed:") if d.endswith(":done")][0])
    assert env.draft(U1)["step"] != "bedrooms"
    assert "beds_more_open" not in env.draft(U1)["parsed"]
    assert env.draft(U1)["parsed"]["bedrooms"] == 5


@pytest.mark.timeout(60)
def test_bot_small_choices_stay_multi_choice_next_to_a_more_choice(env):
    out = _to_bedrooms(env)
    for d in [d for d in datas(out, "rb:bed:") if d.endswith((":1", ":2"))]:
        out = env.tap(U1, d)
    out = env.tap(U1, [d for d in datas(out, "rb:bed:") if d.endswith(":more")][0])
    out = env.tap(U1, [d for d in datas(out, "rb:bed:") if d.endswith(":7+")][0])
    assert env.draft(U1)["parsed"]["accepted_bedrooms"] == [1, 2, "7+"]

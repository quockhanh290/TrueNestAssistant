"""A4: the button path asks the move-in time after the area step (4 buttons, "Not sure" skips).

Real path (R7): on_start -> taps through feat_renter.on_callback; progress read from the DB draft (R11).
"""
import datetime as dt
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import (ASK_MOVE_IN, MOVE_IN_BUTTONS, VN, buttons, datas, env, first_of_month, prod,  # noqa: E402,F401
                         vn_today)
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _real_move_in_step(env):
    env.auto_move_in = False        # RENTERCOPY 07/12: this file looks at the date step itself


def _to_area_done(env, uid, lang):
    out = env.cmd(uid, "start", lang)
    ask = [d for d in datas(out) if d.startswith("rb:mode:") and d.endswith(":ask")]
    assert ask, out
    out = env.tap(uid, ask[0], lang)
    out = env.tap(uid, [d for d in datas(out) if d.startswith("rb:bud:")][3], lang)        # 15 million
    out = env.tap(uid, [d for d in datas(out) if d.startswith("rb:bed:") and d.endswith(":2")][0], lang)
    out = env.tap(uid, [d for d in datas(out) if d.startswith("rb:bed:") and d.endswith(":done")][0], lang)
    out = env.tap(uid, [d for d in datas(out) if d.startswith("rb:area:") and d.endswith(":sontra")][0], lang)
    return env.tap(uid, [d for d in datas(out) if d.startswith("rb:area:") and d.endswith(":done")][0], lang)


def _move_in_buttons(out):
    data = [d for d in datas(out) if d.startswith("rb:mi:")]
    return data


def test_a4_button_path_asks_move_in_after_area(env):
    for n, lang in enumerate(("vi", "en")):
        uid = 881400 + n
        out = _to_area_done(env, uid, lang)
        body = " ".join(e["text"] for e in out)
        assert ASK_MOVE_IN[lang] in body, (lang, body)
        labels = [t for t, d in buttons(out) if d and d.startswith("rb:mi:")]
        assert labels == MOVE_IN_BUTTONS[lang], (lang, labels)
        assert env.draft(uid)["step"] == "move_in", env.draft(uid)
    # RENTERCOPY 07/12 (Khanh): the written road asks the move-in date too when the text gave none.
    out = env.say(881420, "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu", "vi")
    assert env.draft(881420)["step"] == "move_in" and _move_in_buttons(out), out
    # ...and a text missing the area goes area -> move_in
    out = env.say(881421, "Cần thuê căn 2 phòng ngủ giá dưới 15 triệu", "vi")
    area_done = [d for d in datas(out) if d.startswith("rb:area:") and d.endswith(":done")]
    pick = [d for d in datas(out) if d.startswith("rb:area:") and d.endswith(":sontra")]
    assert pick and area_done, out
    env.tap(881421, pick[0], "vi")
    env.tap(881421, area_done[0], "vi")
    assert env.draft(881421)["step"] == "move_in", env.draft(881421)


def test_a4_each_choice_sets_the_vietnam_date(env):
    today = vn_today(env)
    want = {0: today.isoformat(), 1: first_of_month(today, 1).isoformat(), 2: first_of_month(today, 2).isoformat()}
    for index, iso in want.items():
        uid = 881410 + index
        choices = _move_in_buttons(_to_area_done(env, uid, "vi"))
        assert len(choices) == 4, choices
        out = env.tap(uid, choices[index], "vi")
        draft = env.draft(uid)
        assert draft["step"] == "confirm" and draft["parsed"].get("move_in") == iso, (index, draft)
        assert any(d.startswith("rb:ok:") for d in datas(out)), out
    uid = 881419                                   # "Chưa rõ": no date, straight to the confirm card
    choices = _move_in_buttons(_to_area_done(env, uid, "vi"))
    env.tap(uid, choices[3], "vi")
    draft = env.draft(uid)
    assert draft["step"] == "confirm" and not draft["parsed"].get("move_in"), draft
    # an old move-in button after the answer changes nothing (R11: tap on an old message)
    env.tap(uid, choices[1], "vi")
    assert env.draft(uid)["step"] == "confirm" and not env.draft(uid)["parsed"].get("move_in")


def test_a4_vietnam_date_not_host_date():
    # R12: 2026-12-31 18:30 UTC is already 2027-01-01 in Vietnam.
    rules = prod("renter.renter_rules")
    now = dt.datetime(2026, 12, 31, 18, 30, tzinfo=dt.timezone.utc)
    fn = getattr(rules, "move_in_choice", None)
    assert fn is not None, "renter_rules.move_in_choice(choice, now) is the shared date rule (spec A4)"
    assert fn("this", now) == "2027-01-01"
    assert fn("next", now) == "2027-02-01"
    assert fn("later", now) == "2027-03-01"
    assert fn("unsure", now) is None
    assert fn("this", now.timestamp()) == "2027-01-01"


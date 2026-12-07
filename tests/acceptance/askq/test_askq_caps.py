"""ASKQ caps (decision e 07/12): at most 3 waiting questions and 10 questions per Vietnam day, per renter request
(spec 1.3 step 5, T16-T17). Red on main 180d7e0a: the route and the table do not exist."""
from askq_harness import (  # noqa: F401
    C, DAY, HOUR, app, ask, ask_ok, dump, one_home, pump, questions, rw, set_questions, daisy,
)


def test_t16_a_fourth_waiting_question_is_refused(app, rw):
    rid, key, _lid = one_home(app, rw)
    for i in range(3):
        ask_ok(app, rid, key, text=f"Câu hỏi số {i + 1} về căn?")
    pump(rw, daisy(rw))
    assert sorted(r["status"] for r in questions(rw, rid)) == ["sent_to_broker"] * 3
    status, body = ask(app, rid, key, text="Câu hỏi số 4 về căn?")
    assert status == 409 and body.get("error") == "too_many_pending", (status, body)
    assert C["C08"]["vi"] in dump(body), body
    assert len(questions(rw, rid)) == 3


def test_t16_an_answered_or_expired_question_frees_a_place(app, rw):
    rid, key, _lid = one_home(app, rw)
    for i in range(3):
        ask_ok(app, rid, key, text=f"Câu hỏi số {i + 1} về căn?")
    set_questions(rw, status="expired")
    ask_ok(app, rid, key, text="Câu hỏi số 4 về căn?")
    assert len(questions(rw, rid)) == 4


def test_t17_the_eleventh_question_of_a_vietnam_day_waits_for_tomorrow(app, rw):
    rid, key, _lid = one_home(app, rw)
    for i in range(10):
        ask_ok(app, rid, key, text=f"Câu hỏi thứ {i + 1} hôm nay?")
        set_questions(rw, status="answered", answer_vi="Dạ có", answered_at=rw.clock.t)
        rw.clock.advance(60)
    status, body = ask(app, rid, key, text="Câu hỏi thứ 11 hôm nay?")
    assert status == 429 and body.get("error") == "daily_cap", (status, body)
    assert C["C09"]["vi"] in dump(body), body
    assert len(questions(rw, rid)) == 10
    rw.at(1, 0, 5)              # 00:05 the next day, Vietnam time
    ask_ok(app, rid, key, text="Câu hỏi thứ 11 hôm nay?")
    assert len(questions(rw, rid)) == 11


def test_t17_the_day_is_the_vietnam_day_not_utc(app, rw):
    """23:30 VN and 00:30 VN the next day are the same UTC day (16:30 / 17:30 UTC) but two Vietnam days."""
    rid, key, _lid = one_home(app, rw)
    rw.at(0, 23, 30)
    for i in range(10):
        ask_ok(app, rid, key, text=f"Câu hỏi đêm {i + 1}?")
        set_questions(rw, status="answered", answer_vi="Dạ có", answered_at=rw.clock.t)
        rw.clock.advance(10)
    rw.at(1, 0, 30)
    ask_ok(app, rid, key, text="Câu hỏi sau nửa đêm?")
    assert len(questions(rw, rid)) == 11

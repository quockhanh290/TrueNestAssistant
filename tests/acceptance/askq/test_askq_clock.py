"""ASKQ never silent (decision e 07/12: nudge 2 h, ops 6 h, expiry 48 h, clock from the moment M01 reaches the broker;
spec 1.7, T21-T22, M05 M09 O01). Red on main 180d7e0a: no askq_dispatch step."""
from askq_harness import (  # noqa: F401
    C, HOUR, L, M05_PARTS, M09_PARTS, NAMES, O01_PARTS, SLOTS, app, ask_ok, asked_and_delivered, broker_says, confirm,
    count_ops, daisy, dump, home_ok, item_for, m01_calls, one_home, only_m01, ops, page_of, pick_homes, post_times, pump,
    questions, rw,
)

QUESTION = "Có chỗ để xe máy không?"


def _m05(bot):
    return [c for c in bot.sent_to(L) if all(p in c["text"] for p in M05_PARTS)]


def test_t21_nudge_at_2h_ops_at_6h_expiry_at_48h_each_once(app, rw, ops):
    bot = daisy(rw)
    rid, key, _lid, _m01 = asked_and_delivered(app, rw, bot, text=QUESTION)
    start = questions(rw, rid)[0]["delivered_at"]
    assert start is not None
    rw.clock.t = start + 2 * HOUR - 60
    pump(rw, bot)
    assert _m05(bot) == []
    rw.clock.t = start + 2 * HOUR + 60
    pump(rw, bot)
    pump(rw, bot)
    assert len(_m05(bot)) == 1, bot.texts_to(L)
    assert QUESTION[:20] in _m05(bot)[0]["text"]
    assert C["C18"]["vi"] in dump(item_for(home_ok(app, rid, key), QUESTION))
    rw.clock.t = start + 6 * HOUR - 60
    pump(rw, bot)
    assert count_ops(ops, [bot], O01_PARTS) == 0
    rw.clock.t = start + 6 * HOUR + 60
    pump(rw, bot)
    pump(rw, bot)
    assert count_ops(ops, [bot], O01_PARTS) == 1, ops
    assert any(NAMES[L] in t and str(L) in t for t in ops if O01_PARTS[0] in t), ops
    assert C["C12"]["vi"] in dump(item_for(home_ok(app, rid, key), QUESTION))
    rw.clock.t = start + 48 * HOUR + 60
    pump(rw, bot)
    row = questions(rw, rid)[0]
    assert row["status"] == "expired", dict(row)
    body = home_ok(app, rid, key)
    assert C["C21"]["vi"] in dump(item_for(body, QUESTION))
    assert body["home"]["askq"]["pending"] == 0
    assert len(_m05(bot)) == 1 and count_ops(ops, [bot], O01_PARTS) == 1, "each step once"


def test_t21_a_booked_viewing_stops_the_nudges_and_the_answer_still_goes_with_m09(app, rw, ops):
    for broker in (L,):
        rw.named_broker(broker)
    rid, _mr, _ids = rw.scene()
    keys = pick_homes(app, rid, L)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    bot = daisy(rw)
    ask_ok(app, rid, keys[0], text=QUESTION)
    pump(rw, bot)
    only_m01(bot)
    status, body = confirm(app, rid, L, SLOTS[0])
    assert status == 200, (status, body)
    start = questions(rw, rid)[0]["delivered_at"]
    rw.clock.t = start + 6 * HOUR + 60
    pump(rw, bot)
    assert _m05(bot) == [] and count_ops(ops, [bot], O01_PARTS) == 0
    replied = broker_says(bot, L, "Có, miễn phí xe máy", reply_to=only_m01(bot)["message_id"])
    assert any(all(p in c["text"] for p in M09_PARTS) for c in replied if c["chat_id"] == L), \
        [c["text"] for c in replied]
    assert questions(rw, rid)[0]["status"] == "answered"


def test_t22_broker_quiet_hours_hold_m01_and_the_clock_starts_when_it_arrives(app, rw):
    from db import notify
    bot = daisy(rw)
    rid, key, _lid = one_home(app, rw)
    notify.set_quiet_hours(L, {"mode": "custom", "start": "22:00", "end": "07:00"})
    rw.at(0, 23, 0)
    ask_ok(app, rid, key, text=QUESTION)
    pump(rw, bot)
    assert m01_calls(bot) == []
    item = dump(item_for(home_ok(app, rid, key), QUESTION))
    assert C["C06"]["vi"].split("{t}")[0] in item and "07:00" in item, item
    rw.at(1, 7, 1)
    pump(rw, bot)
    only_m01(bot)
    rw.at(1, 9, 0)              # 10 hours after the question, under 2 hours after M01
    pump(rw, bot)
    assert _m05(bot) == []
    rw.at(1, 9, 3)
    pump(rw, bot)
    assert len(_m05(bot)) == 1

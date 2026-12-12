"""Decisions 22, 26, 27, 30, 33, 35, 36, 38, 39, 40, 41, 44, 49. Spec 2.M, 4.5.

Price-neutral: homes of one price, equal prices, or the price of the card the server returned. Main price: test_kr_b54_*.

TECHNICAL CONTRACT, not decided by the owner: POST .../ask takes "seen_prices": {key: price} beside "keys". A home
whose price differs is not sent and comes back in "price_changed": [{"key", ...the approved question and its two labels}].
"Có" in the app is the same POST with that key and the new price. The bot sends the same question with two buttons.
"""
import asyncio
import re
import types

import pytest

from khorule_ask_harness import (  # noqa: F401
    L, M, NAMES, RENTER_TG, STOCK, T, app, confirm_at, homes, named, no_ops_send, pair, prod, put, refused, rw,
    scheduled, sql,
)
from khorule_harness import walk
from khorule_renter_harness import stock_ok
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser
from cb2b_harness import buttons  # after the KHO harness, which puts its folder on sys.path

# RENTERCOPY 747e1702 (07/12, Khanh): the question and the two buttons are the reviewed copy in renter_text, not a copy here.
_RT = prod("renter.renter_text")
QUESTION = (re.escape(_RT._PRICE_CHANGED["vi"][0]).replace(r"\{home\}", ".+")
            .replace(r"\{old\}", "%s triệu").replace(r"\{new\}", "%s triệu"))
YES, NO = _RT.price_changed_button("yes", "vi"), _RT.price_changed_button("no", "vi")
RAISED = ("Khách muốn xem căn {home} của anh/chị. Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}. "
          "Nếu đồng ý thì nhận khách này ở giá {quoted}, tin vẫn ghi {own}. Không theo được giá thì bỏ qua.")
NUDGE = ("Khách vẫn đang chờ câu trả lời của anh/chị. {home}: nhận khách này ở {quoted} (tin ghi {own}) hoặc bỏ qua.")
MANY = "Khách chọn 2 căn của anh/chị. Có thể nhận căn này và bỏ căn kia."


def price(rw, lid, value):
    sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?", (int(value), lid))


def proposed(rw):
    import json
    return {lid for row in rw.q("SELECT listing_ids FROM match_responses WHERE renter_asked=1")
            for lid in json.loads(row["listing_ids"])}


def seen(app, rid):
    items = stock_ok(app, rid)["items"]
    assert items, "fixture: the stock is not empty"
    return {item["key"]: item["price_vnd"] for item in items}


def press(app, rid, prices, keys=None):
    keys = list(prices if keys is None else keys)
    status, body = app.call("POST", STOCK + rid + "/ask", uid=RENTER_TG,
                            body={"keys": keys, "seen_prices": {key: prices[key] for key in keys}})
    assert status == 200, (status, body)
    return body


def strings(body):
    return [value for _key, value in walk(body) if isinstance(value, str)]


def asked_again(body, key, old, new):
    changed = body.get("price_changed")
    assert isinstance(changed, list) and [c["key"] for c in changed] == [key], body
    texts = strings(changed)
    assert [t for t in texts if re.fullmatch(QUESTION % (old, new), t)], texts
    assert YES in texts and NO in texts, texts


class Renter:
    """The renter's chat with the client bot."""

    def __init__(self, rw):
        self.rw, self.out, self.answers, self.uid, self.code = rw, [], [], RENTER_TG, "vi"

    def question(self, old, new):
        calls = self.rw.told_calls(self.rw.tick())
        found = [c for c in calls if re.search(QUESTION % (old, new), c["text"])]
        assert len(found) == 1, [c["text"] for c in calls]
        choices = buttons(found[0])
        assert [b.text for b in choices] == [YES, NO]
        return {b.text: b.callback_data for b in choices}

    def tap(self, data):
        self.rw.bind()
        user, chat = FakeUser(RENTER_TG, "vi"), FakeChat(RENTER_TG)
        update = FakeUpdate(user, chat, query=FakeQuery(self, data, user, FakeMessage(self, chat, user, text="x")))
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data={}, chat_data={}, application=None, args=[],
                                    job_queue=None)
        asyncio.run(prod("renter.feat_renter").on_callback(update, ctx))


def stale_page(app, rw, new=12 * M):
    """The renter saw 11 million, then the broker changed the price, then the renter presses."""
    lid = put(rw, T, 11 * M)
    rid = rw.request()
    before = seen(app, rid)
    assert list(before.values()) == [11 * M], before
    price(rw, lid, new)
    return types.SimpleNamespace(lid=lid, rid=rid, key=next(iter(before)), before=before)


@pytest.mark.parametrize("new,text", [(12 * M, "12"), (10_500_000, "10,5")])
def test_n_decision_26_a_changed_price_is_not_sent_and_is_asked_again(app, rw, new, text):
    s = stale_page(app, rw, new)
    body = press(app, s.rid, s.before)
    assert proposed(rw) == set(), "not sent at either price"
    asked_again(body, s.key, "11", text)


def test_n_decision_40_yes_in_the_app_sends_at_the_new_price_in_one_tap(app, rw):
    s = stale_page(app, rw)
    asked_again(press(app, s.rid, s.before), s.key, "11", "12")
    body = press(app, s.rid, {s.key: 12 * M})
    assert not body.get("price_changed"), body
    assert proposed(rw) == {s.lid}


def test_n_decision_40_yes_in_the_bot_sends_at_the_new_price_in_one_tap(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    chat.tap(chat.question("11", "12")[YES])
    assert proposed(rw) == {s.lid}
    rw.table("renter_ask_prices")
    assert [r["quoted_price_vnd"] for r in rw.q("SELECT * FROM renter_ask_prices WHERE listing_id=?", s.lid)] == [12 * M]


def test_n_decision_41_changed_again_is_asked_again_in_the_app(app, rw):
    s = stale_page(app, rw)
    asked_again(press(app, s.rid, s.before), s.key, "11", "12")
    price(rw, s.lid, 13 * M)
    body = press(app, s.rid, {s.key: 12 * M})
    assert proposed(rw) == set()
    asked_again(body, s.key, "12", "13")


def test_n_decision_41_changed_again_is_asked_again_in_the_bot(app, rw):
    s = stale_page(app, rw)
    press(app, s.rid, s.before)
    chat = Renter(rw)
    yes = chat.question("11", "12")[YES]
    price(rw, s.lid, 13 * M)
    chat.tap(yes)
    assert proposed(rw) == set()
    again = [o["text"] for o in chat.out if o.get("text")] + rw.told(rw.tick())
    assert [t for t in again if re.search(QUESTION % ("12", "13"), t)], again


@pytest.mark.parametrize("answer", [YES, NO])
def test_n_decision_44_the_other_home_is_sent_whatever_the_answer(app, rw, answer):
    x = put(rw, T, 11 * M)
    y = put(rw, L, 9 * M)
    rid = rw.request()
    before = seen(app, rid)
    assert sorted(before.values()) == [9 * M, 11 * M], before
    price(rw, x, 12 * M)
    body = press(app, rid, before)
    assert proposed(rw) == {y}
    asked_again(body, next(k for k, v in before.items() if v == 11 * M), "11", "12")
    chat = Renter(rw)
    chat.tap(chat.question("11", "12")[answer])
    assert proposed(rw) == ({x, y} if answer == YES else {y})


def test_n_decision_22_the_quote_is_the_price_of_the_card_he_pressed(app, rw):
    dear, cheap = pair(rw)                                   # whichever price the card shows
    rid = rw.request()
    before = seen(app, rid)
    assert len(before) == 1
    press(app, rid, before)
    rw.table("renter_ask_prices")
    rows = rw.q("SELECT * FROM renter_ask_prices WHERE request_id=?", rid)
    assert {r["listing_id"] for r in rows} == {dear, cheap}
    assert {r["quoted_price_vnd"] for r in rows} == set(before.values())


# ---- 27, 38: the broker raises his own price after the press


def raised(app, rw):
    def alone(rw):
        lid = put(rw, T, 11 * M)
        return lid, lid

    s = scheduled(app, rw, build=alone)
    price(rw, s.cheap, 11_500_000)
    return s


def test_n_decision_27_the_screen_asks_him_for_the_price_the_renter_saw(app, rw):
    s = raised(app, rw)
    home = homes(app, s.rid, T)[0]
    assert (home.get("agree_price_vnd"), home["price_vnd"]) == (11 * M, 11_500_000), home


@pytest.mark.parametrize("agreed", [None, 11_500_000])
def test_n_decision_27_no_contact_without_the_agreement(app, rw, agreed):
    s = raised(app, rw)
    refused(app, rw, s.rid, T, s.slots[0], {s.cheap: agreed} if agreed else None)


def test_n_decision_27_he_agrees_and_his_listing_keeps_its_price(app, rw):
    s = raised(app, rw)
    status, body = confirm_at(app, s.rid, T, s.slots[0], {s.cheap: 11 * M})
    assert status == 200, body
    rw.table("renter_ask_prices")
    assert [r["agreed_price_vnd"] for r in rw.q("SELECT * FROM renter_ask_prices WHERE request_id=?", s.rid)] == [11 * M]
    assert rw.db.get_listing(s.cheap)["parsed"]["price_vnd"] == 11_500_000


def approved(template, **slots):
    """The approved words, with the broker's own pronoun and any home name."""
    from db.brokers import with_pronoun
    text = with_pronoun(template.format(home="\x00", **slots), T)
    return re.escape(text).replace(re.escape("\x00"), ".+").replace("\x00", ".+")


def to_broker(calls):
    found = [c for c in calls if c["method"] == "send_message" and c["chat_id"] == T]
    assert found, "fixture: the broker got a message"
    return found


def test_n_decision_38_the_words(app, rw):
    raised(app, rw)
    text = to_broker(rw.deliver().calls)[-1]["text"]
    assert re.search(approved(RAISED, quoted="11 triệu", own="11,5 triệu"), text), text


def test_n_decision_34_the_nudge_words(app, rw):
    raised(app, rw)
    bot = rw.deliver()
    rw.at(0, 20, 5)
    rw.bind()
    assert prod("db.renter").queue_viewing_nudges(rw.clock.t), "fixture: the broker is nudged"
    first = len(bot.calls)
    rw.deliver(bot)
    text = to_broker(bot.calls[first:])[-1]["text"]
    assert re.search(approved(NUDGE, quoted="11 triệu", own="11,5 triệu"), text), text


# ---- 30, 35, 39: several homes of one broker


def two_homes(app, rw):
    def build(rw):
        return (put(rw, T, 11 * M, building_name="Alpha House"), put(rw, T, 9 * M, building_name="Beta House"))

    return scheduled(app, rw, build=build)                   # s.dear = Alpha, s.cheap = Beta


def test_n_decision_35_two_buttons_choose_homes_beside_choose_time(app, rw):
    two_homes(app, rw)
    call = to_broker(rw.deliver().calls)[-1]
    texts = [b.text for b in buttons(call)]
    assert "Chọn căn (2)" in texts and "Chọn giờ xem" in texts, texts


def test_n_decision_35_the_words_for_several_homes(app, rw):
    two_homes(app, rw)
    text = to_broker(rw.deliver().calls)[-1]["text"]
    from db.brokers import with_pronoun
    assert with_pronoun(MANY, T) in text, text
    assert re.search(r"(?m)^[12]\. .+: 11 triệu\.$", text) and re.search(r"(?m)^[12]\. .+: 9 triệu\.$", text), text


def test_n_decision_39_the_booked_message_names_the_home_not_taken(app, rw):
    s = two_homes(app, rw)
    status, body = confirm_at(app, s.rid, T, s.slots[0], chosen=[s.dear])
    assert status == 200, body
    rw.at(0, 12)
    sent = rw.told(rw.tick())
    booked = [t for t in sent if NAMES[T] in t]
    assert len(booked) == 1, sent
    words = re.escape(NAMES[T]) + r" nhận cho bạn xem [^\n]*Alpha House[^\n]*, không nhận [^\n]*Beta House[^\n]*\."
    assert re.search(words, booked[0]), booked[0]


# ---- 33, 36


@pytest.mark.parametrize("chosen", ["anh", "chị", ""])
@pytest.mark.parametrize("text", ["Anh/chị xem giúp.", "Cảm ơn. Anh/chị xem giúp."])
def test_n_decision_33_the_capital_pronoun_is_not_half_replaced(rw, chosen, text):
    rw.bind()
    from db import brokers
    row = {"pronoun": chosen}
    word = brokers.broker_pronoun(None, broker=row).capitalize()
    assert brokers.with_pronoun(text, broker=row) == text.replace("Anh/chị", word)


def test_n_decision_36_the_label_is_in_the_served_kho(rw):
    """A static check: the words are approved, the place waits for the mock."""
    import pathlib
    root = pathlib.Path(prod("db").__file__).resolve().parents[1] / "webapp"
    files = [root / "kho_public.py"] + [p for p in (root / "static" / "kho").rglob("*")
                                       if p.suffix in (".js", ".html", ".json")]
    assert len(files) > 1, "fixture: the kho page is here"
    label = "Yêu cầu được gửi tới mọi môi giới đang rao căn này"
    assert [p.name for p in files if label in p.read_text(encoding="utf-8")]


# ---- 49


def reported(app, rw, how):
    def twins(rw):
        names = ["rt-1", "rt-2"]
        return put(rw, L, 11 * M, names), put(rw, T, 11 * M, names)

    s = scheduled(app, rw, build=twins)
    rw.bind()
    if how in ("rented", "rented_then_deleted"):
        assert rw.db.set_listing_status(s.dear, "rented")
    if how in ("deleted", "rented_then_deleted"):
        assert rw.db.set_listing_status(s.dear, "deleted")
    return s


GONE = ["rented", "deleted", "rented_then_deleted"]
REPORTED = ["rented", "rented_then_deleted"]                 # 64: who only removed his listings still takes


@pytest.mark.parametrize("door", ["pick", "shared_function"])
def test_n_decision_64_who_only_removed_takes_at_the_locked_price(app, rw, door):
    s = reported(app, rw, "deleted")
    [home] = homes(app, s.rid, L)
    due = home.get("agree_price_vnd")
    assert due in (None, 11 * M), home
    agreed = {home["listing_id"]: due} if due else None
    if door == "pick":
        status, body = confirm_at(app, s.rid, L, s.slots[0], agreed)
    else:
        rw.bind()
        body, status = prod("renter.renter_schedule").confirm(L, s.rid, s.slots[0], agreed_prices=agreed)
    assert status == 200, (status, body)


@pytest.mark.parametrize("how", REPORTED)
def test_n_decision_49_who_reported_it_rented_cannot_take_the_time(app, rw, how):
    s = reported(app, rw, how)
    refused(app, rw, s.rid, L, s.slots[0])


@pytest.mark.parametrize("how", REPORTED)
def test_n_decision_49_the_shared_function_refuses(app, rw, how):
    s = reported(app, rw, how)
    before = rw.snapshot(s.rid)
    rw.bind()
    body, status = prod("renter.renter_schedule").confirm(L, s.rid, s.slots[0])
    assert status in (400, 409), (status, body)
    assert rw.snapshot(s.rid) == before


@pytest.mark.parametrize("how", GONE)
def test_n_control_decision_49_the_other_broker_still_takes_it(app, rw, how):
    """CONTROL (green before the change)."""
    s = reported(app, rw, how)
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200

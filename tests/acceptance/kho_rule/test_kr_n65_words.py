"""Decisions 57, 62, 65 (38 beside them): the words, and the same price in the bot and on /pick. Spec 2.M.

Every message is built when it goes out: late, retried, invited again or a reminder, it takes the price of rule 64.
Not pinned: the line of a home of decision 38 inside a message of several homes, translations.
"""
import re

import pytest

from khorule_min_harness import (  # noqa: F401
    ABOVE, ALPHA, BETA, BETWEEN, BOOKED_LOWER, DROPPED_59, L, LINE_SHARED, LOWER, LOWEST, LOWEST_LINE, MANY, NAMES, OWN, OWN_BETA,
    QUOTE, RAISED, RAISES, REMINDER, SHARED, T, agreements, alone, app, asked, booked_text, bridged, cancelled_by_renter,
    confirm_at, dearer, homes, no_ops_send, nudged, post_times, put, remove, reprice, row, rw, said, taken_at, texts,
    to, twins, two_homes, under, words,
)

EDITS = {"as_asked": (None, OWN), "lowered": (LOWER, LOWER), **{k: (v, OWN) for k, v in RAISES.items()}}
edits = pytest.mark.parametrize("new,due", list(EDITS.values()), ids=list(EDITS))


def edit(rw, lid, new):
    if new is not None:
        reprice(rw, lid, new)


def has_65(sent, due, others=1):
    """1c (12/12): with other brokers on the home the approved shared words, alone the words of 65."""
    pattern = words(SHARED, price=said(due), n=others) if others else words(LOWEST, own=said(due))
    assert any(re.search(pattern, t) for t in sent), sent
    assert not any(DROPPED_59 in t for t in sent), "decision 59 is out"


@edits
def test_n65_sent_late_the_invitation_has_the_locked_price(app, rw, new, due):
    s = asked(app, rw)
    edit(rw, s.cheap, new)
    taken_at(app, s.rid, due)                                # bot = web
    has_65(texts(rw.deliver().calls), due)


@edits
def test_n65_sent_again_after_a_failed_send(app, rw, new, due):
    s = asked(app, rw)
    bot = rw.bot()
    send, failed = bot.send_message, []

    async def flaky(*args, **kw):
        if kw.get("chat_id") == T and not failed:
            failed.append(1)
            raise RuntimeError("the line is down")
        return await send(*args, **kw)

    bot.send_message = flaky
    rw.deliver(bot)
    assert failed and not to(bot.calls), "fixture: the first send failed"
    edit(rw, s.cheap, new)
    rw.clock.advance(90)
    rw.deliver(bot)
    taken_at(app, s.rid, due)
    has_65(texts(bot.calls), due)


@edits
def test_n65_invited_again_after_the_renter_cancelled(app, rw, new, due):
    s = asked(app, rw)
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, OWN))[0] == 200
    cancelled_by_renter(app, rw, s.rid)
    edit(rw, s.cheap, new)
    assert post_times(app, s.rid)[0] == 200
    taken_at(app, s.rid, due)
    has_65(texts(rw.deliver().calls), due)


@edits
def test_n62_the_reminder_of_who_is_under_has_no_price(app, rw, new, due):
    s = asked(app, rw)
    bot = rw.deliver()
    has_65(texts(bot.calls), OWN)
    edit(rw, s.cheap, new)
    taken_at(app, s.rid, due)
    [text] = texts(nudged(rw, bot))
    assert re.fullmatch(words(REMINDER, n=1), text.strip()), text


@pytest.mark.parametrize("build", [twins, bridged], ids=["two_photos", "through_another_broker"])
@pytest.mark.parametrize("change", ["as_asked", "cheap_removed", "cheap_raised"])
def test_n65_two_listings_of_one_home_are_one_message(app, rw, build, change):
    s = asked(app, rw, build)
    if change == "cheap_removed":
        remove(rw, s.cheap)
    elif change == "cheap_raised":
        reprice(rw, s.cheap, ABOVE)
    bot = rw.deliver()
    sent = texts(bot.calls)
    assert len(sent) == 1, sent
    has_65(sent, OWN, others=0 if build is twins else 1)   # two photos of his own: nobody else posts it
    [text] = texts(nudged(rw, bot))
    assert re.fullmatch(words(REMINDER, n=1), text.strip()), text


@pytest.mark.parametrize("build", [dearer, alone], ids=["was_dearer", "was_at_the_price_asked"])
def test_n65_who_lowers_under_the_price_asked_gets_those_words(app, rw, build):
    s = asked(app, rw, build)
    reprice(rw, s.cheap, OWN)
    taken_at(app, s.rid, OWN)
    has_65(texts(rw.deliver().calls), OWN, others=0 if build is alone else 1)


def test_n38_at_the_price_asked_then_raised_keeps_its_own_words(app, rw):
    s = asked(app, rw, alone)
    reprice(rw, s.cheap, ABOVE)
    taken_at(app, s.rid, QUOTE)
    [text] = texts(rw.deliver().calls)
    assert re.search(words(RAISED, quoted=said(QUOTE), own=said(ABOVE)), text), text
    assert "Giá thấp nhất" not in text and DROPPED_59 not in text, text


def test_n65_who_is_dearer_does_not_get_those_words(app, rw):
    s = asked(app, rw, dearer)
    taken_at(app, s.rid, QUOTE)
    [text] = texts(rw.deliver().calls)
    # Decision 79 (23/11) adds "Giá thấp nhất trên thị trường ..." for a dearer broker; decision 65's own-price
    # words ("... anh/chị đã đăng") still never reach him.
    assert said(QUOTE) in text and "đã đăng" not in text.lower(), text


@edits
def test_n65_the_line_in_a_message_of_several_homes(app, rw, new, due):
    s = asked(app, rw, two_homes)
    edit(rw, s.cheap, new)
    bot = rw.deliver()
    [text] = texts(bot.calls)
    assert re.search(words(MANY), text), text
    for name, amount in ((ALPHA, due), (BETA, OWN_BETA)):
        found = []
        for i in (1, 2):
            # 1c P1 (Khanh 12/12): L posts Alpha too, THIRD posts Beta too, so each home has one other broker
            pattern = words(LINE_SHARED, i=i, home="\x00" + name + "\x00", price=said(amount), n=1)
            found += re.findall("(?m)^%s$" % pattern.replace("[^\\n]+?", "[^\\n]*?"), text)
        assert len(found) == 1, (name, text)
    assert {h.get("listing_id"): h.get("agree_price_vnd") for h in homes(app, s.rid, T)} == \
        {s.cheap: due, s.dear: OWN_BETA}


def test_n62_the_reminder_of_several_homes_has_no_price(app, rw):
    asked(app, rw, two_homes)
    bot = rw.deliver()
    assert "mức giá nhận khách" in texts(bot.calls)[-1], "fixture: he is under the price asked (1c P1 words)"
    [text] = texts(nudged(rw, bot))
    assert re.fullmatch(words(REMINDER, n=2), text.strip()), text


def test_n38_inside_several_homes_the_price_taken_is_the_one_asked(app, rw):
    """The words of that line wait; the price does not."""
    def build(rw):
        mine, _ = alone(rw)
        other = put(rw, T, 9_000_000)
        return mine, other

    s = asked(app, rw, build)
    reprice(rw, s.dear, ABOVE)
    found = {h.get("listing_id"): h.get("agree_price_vnd") for h in homes(app, s.rid, T)}
    assert found == {s.dear: QUOTE, s.cheap: None}
    assert confirm_at(app, s.rid, T, s.slots[0], {s.dear: QUOTE})[0] == 200
    assert agreements(rw, s.rid, T) == {s.dear: QUOTE}


def test_n22_when_nobody_else_asks_that_price_any_more_it_is_still_taken(app, rw):
    """The words wait (several homes); the price does not."""
    s = asked(app, rw, dearer)
    reprice(rw, s.dear, ABOVE)
    agreed = taken_at(app, s.rid, QUOTE)
    assert confirm_at(app, s.rid, T, s.slots[0], agreed)[0] == 200
    assert agreements(rw, s.rid, T) == agreed


# ---- 57, for the renter


def booked_lower(due, quoted=QUOTE, home="\x00"):
    text = BOOKED_LOWER.format(broker=NAMES[T], home=home, price=said(due), quoted=said(quoted))
    return "[^\\n]*?".join(re.escape(part) for part in text.split("\x00"))


@edits
def test_n57_the_booked_message_says_the_lower_price(app, rw, new, due):
    s = asked(app, rw)
    edit(rw, s.cheap, new)
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, due))[0] == 200
    text = booked_text(rw)
    assert re.search(booked_lower(due), text), text


@pytest.mark.parametrize("later", [LOWER, BETWEEN, ABOVE], ids=["lowered", "raised", "raised_above"])
def test_n57_it_is_the_price_of_the_confirm_not_of_the_send(app, rw, later):
    s = asked(app, rw)
    assert confirm_at(app, s.rid, T, s.slots[0], taken_at(app, s.rid, OWN))[0] == 200
    reprice(rw, s.cheap, later)
    text = booked_text(rw)
    assert re.search(booked_lower(OWN), text), text


@pytest.mark.parametrize("case", ["at_the_price_asked", "dearer", "raised_after_asking"])
def test_n57_only_when_the_price_taken_is_lower(app, rw, case):
    build = {"at_the_price_asked": alone, "dearer": dearer, "raised_after_asking": alone}[case]
    s = asked(app, rw, build)
    if case == "raised_after_asking":
        reprice(rw, s.cheap, ABOVE)
    home = row(app, s.rid)
    due = None if case == "at_the_price_asked" else QUOTE
    assert home.get("agree_price_vnd") == due, home
    assert confirm_at(app, s.rid, T, s.slots[0], {home["listing_id"]: due} if due else None)[0] == 200
    assert "thấp hơn" not in booked_text(rw)


def test_n57_lowered_after_the_confirm_is_not_a_lower_price_taken(app, rw):
    s = asked(app, rw, alone)
    home = row(app, s.rid)
    assert home.get("agree_price_vnd") is None
    assert confirm_at(app, s.rid, T, s.slots[0])[0] == 200
    reprice(rw, s.cheap, OWN)
    assert "thấp hơn" not in booked_text(rw)


def test_n57_goes_with_decision_39_in_the_one_booked_message(app, rw):
    s = asked(app, rw, two_homes)
    assert confirm_at(app, s.rid, T, s.slots[0], {s.cheap: OWN}, [s.cheap])[0] == 200
    text = booked_text(rw)
    assert re.search(booked_lower(OWN, home="\x00" + ALPHA + "\x00"), text), text
    skipped = (re.escape(NAMES[T]) + r" nhận cho bạn xem [^\n]*" + ALPHA + r"[^\n]*, không nhận [^\n]*" + BETA
               + r"[^\n]*\.")
    assert re.search(skipped, text), text
    assert BETA not in "".join(re.findall(r"căn [^\n]*? ở giá", text)), "no price for the home not taken"

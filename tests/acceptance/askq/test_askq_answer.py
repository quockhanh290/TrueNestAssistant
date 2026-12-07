"""ASKQ: the renter gets the answer, in the mini app and through Ember (spec 1.6, 4, 5.3; T12 T14 T15 T19, decisions
b and e 07/12). Red on main 180d7e0a: nothing stores or sends an answer yet."""
from askq_harness import (  # noqa: F401
    C, E01_HEAD, E02, L, flat_buttons, RENTER_TG, ai, app, ask_ok, asked_and_delivered, daisy, dump, ember, has_digits_run, home_ok,
    item_for, one_home, only_m01, ops, pump, questions, reply_via_button, rw, web_app_urls,
)

Q_EN = "Is parking included?"
A_VI = "Có, miễn phí xe máy"
A_EN = "Yes, free motorbike parking"


def _en_answered(app, rw, ai, monkeypatch, translation=A_EN):
    ai.replies[Q_EN] = "Có chỗ đậu xe không?"
    ai.replies[A_VI] = translation
    bot = daisy(rw)
    rid, key, _lid = one_home(app, rw, lang="en")
    ask_ok(app, rid, key, text=Q_EN)
    pump(rw, bot)
    reply_via_button(bot, only_m01(bot), A_VI, monkeypatch)
    pump(rw, bot)
    return bot, rid, key


def _e01(bot, lang):
    found = [c for c in bot.sent_to(RENTER_TG) if E01_HEAD[lang] in c["text"]]
    assert len(found) == 1, bot.texts_to(RENTER_TG)
    return found[0]


def test_answer_reaches_a_vietnamese_renter_in_the_app_and_in_ember(app, rw, monkeypatch):
    bot = daisy(rw)
    rid, key, _lid, m01 = asked_and_delivered(app, rw, bot)
    reply_via_button(bot, m01, A_VI, monkeypatch)
    item = item_for(home_ok(app, rid, key), "Có chỗ để xe máy không?")
    assert A_VI in dump(item) and C["AUTO"]["vi"] not in dump(item), item
    ember(rw, bot)
    e01 = _e01(bot, "vi")
    assert "«Có chỗ để xe máy không?»" in e01["text"] and f"→ {A_VI}" in e01["text"], e01["text"]
    urls = web_app_urls(e01)
    assert [b.text for b in flat_buttons(e01) if getattr(b, "web_app", None)] == [E02["vi"]]
    assert any(f"/offers/{rid}/home/{key}" in u for u in urls), urls
    assert questions(rw, rid)[0]["renter_delivery"] == "sent"


def test_t12_an_english_renter_gets_the_translation_with_the_auto_label_and_the_original(app, rw, ai, monkeypatch):
    bot, rid, key = _en_answered(app, rw, ai, monkeypatch)
    row = questions(rw, rid)[0]
    assert row["answer_vi"] == A_VI and row["answer_tr"] == A_EN, dict(row)
    body = home_ok(app, rid, key)
    item = item_for(body, Q_EN)
    assert A_EN in dump(item) and A_VI in dump(item) and C["AUTO"]["en"] in dump(item), item
    assert C["C17"]["en"] in dump(body)
    ember(rw, bot)
    e01 = _e01(bot, "en")
    assert f'"{Q_EN}"' in e01["text"] and f"→ {A_EN}" in e01["text"], e01["text"]
    assert C["AUTO"]["en"] in e01["text"], "decision (b): the translated answer carries «Auto-translated»"
    assert [b.text for b in flat_buttons(e01) if getattr(b, "web_app", None)] == [E02["en"]]


def test_t14_ai_down_the_renter_gets_the_original_with_c16(app, rw, ai, monkeypatch):
    bot, rid, key = _en_answered(app, rw, ai, monkeypatch, translation=None)
    item = item_for(home_ok(app, rid, key), Q_EN)
    assert A_VI in dump(item) and C["C16"]["en"] in dump(item), item
    assert C["AUTO"]["en"] not in dump(item), "nothing was translated: no «Auto-translated» label"
    ember(rw, bot)
    e01 = _e01(bot, "en")
    assert A_VI in e01["text"] and C["C16"]["en"] in e01["text"], e01["text"]


def test_t15_a_translation_that_adds_a_number_is_not_used(app, rw, ai, monkeypatch):
    bot, rid, key = _en_answered(app, rw, ai, monkeypatch, translation="Yes, call 0905 123 456 for parking")
    item = item_for(home_ok(app, rid, key), Q_EN)
    assert "0905" not in dump(item) and A_VI in dump(item), item
    ember(rw, bot)
    e01 = _e01(bot, "en")
    assert not has_digits_run(e01["text"]), e01["text"]


def test_t19_renter_blocked_ember_answer_stays_in_the_app_no_retry_no_broker_notice(app, rw, monkeypatch):
    from telegram.error import Forbidden
    bot = daisy(rw)
    rid, key, _lid, m01 = asked_and_delivered(app, rw, bot)
    reply_via_button(bot, m01, A_VI, monkeypatch)
    to_broker_before = len(bot.sent_to(L))
    bot.fail_for[RENTER_TG] = Forbidden("bot was blocked by the user")
    ember(rw, bot)
    tries = [c for c in bot.sent_to(RENTER_TG) if E01_HEAD["vi"] in c["text"]]
    assert len(tries) == 1, bot.texts_to(RENTER_TG)
    assert questions(rw, rid)[0]["renter_delivery"] == "blocked"
    rw.clock.advance(days=1)
    ember(rw, bot)
    pump(rw, bot)
    assert len([c for c in bot.sent_to(RENTER_TG) if E01_HEAD["vi"] in c["text"]]) == 1, "no retry"
    assert len(bot.sent_to(L)) == to_broker_before, "the broker is not told"
    assert A_VI in dump(item_for(home_ok(app, rid, key), "Có chỗ để xe máy không?"))


def test_an_answer_at_night_goes_to_the_renter_at_once(app, rw, monkeypatch):
    """Decision (e) 07/12: the renter asked, so the answer is not held until morning."""
    bot = daisy(rw)
    rid, _key, _lid, m01 = asked_and_delivered(app, rw, bot)
    rw.at(0, 23, 30)
    reply_via_button(bot, m01, A_VI, monkeypatch)
    ember(rw, bot)
    assert len([c for c in bot.sent_to(RENTER_TG) if E01_HEAD["vi"] in c["text"]]) == 1, bot.texts_to(RENTER_TG)

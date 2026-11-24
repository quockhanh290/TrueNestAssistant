"""S12 (owner decisions 04/11): when a request is closed or expires the renter is asked ONCE whether to keep her list of
liked homes; kept = read-only in /my (rented homes say so), dropped = gone from her screens, no answer = kept. Each broker
with a visit or a received contact gets ONE short notice without a reason. Spec: .coord/clientbot/s5-s12-spec.md."""
from s5s12_harness import *  # noqa: F401,F403
from s5s12_harness import (CONTACT, FULL, H, L, M, NAMES, OTHER_TG, RENTER_TG, SHORT, T, Tapper, answer_all, answer_keep, page_ok, post,
                           app, at_ask, about_renter, booked_at, broker_texts, callbacks, confirm, contacts_ok,
                           end_closed, end_expired, get_kept, keep_asks, kept_ok, need, phone, pick_homes, prod, rw,
                           row_of, stage, titles)
from cb_harness import lang_ok  # noqa: E402


def two_picks(app, rw, **kw):
    """Linh confirmed (2 homes) and the viewing is over and answered liked; Tuan ticked (1 home) and never confirmed."""
    s = booked_at(app, rw, uids=(L, T), **kw)
    s.l_titles = titles(app, s.rid, NAMES[L])
    at_ask(s, L)
    answer_all(app, s, "liked")
    return s


def asks(rw, bot):
    return keep_asks(rw, bot)


def first_ask(rw, bot):
    found = asks(rw, bot)
    assert found, "the renter was not asked whether to keep her list"
    return found[0]


# ---- the question to the renter ---------------------------------------------------------------------------------------

def test_closing_asks_once_with_two_buttons(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    bot = rw.tick()
    calls = asks(rw, bot)
    assert len(calls) == 1 and len(callbacks(calls[0])) == 2
    assert all(len(c.encode("utf-8")) <= 64 for c in callbacks(calls[0]))
    assert len(rw.log(s.rid, "notice:keep_ask")) == 1
    rw.at(3, 10)
    assert asks(rw, rw.tick()) == [], "never twice"
    assert len(rw.log(s.rid, "notice:keep_ask")) == 1


def test_expiry_asks_too(app, rw):
    s = two_picks(app, rw)
    end_expired(rw, s.rid)
    assert len(asks(rw, rw.tick())) == 1


def test_no_question_while_the_request_is_open(app, rw):
    s = two_picks(app, rw)
    assert asks(rw, rw.tick()) == []
    assert rw.log(s.rid, "notice:keep_ask") == []


def test_an_empty_list_asks_nothing(app, rw):
    rid, _, _ = rw.scene()                                    # nothing ticked
    assert rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"
    assert asks(rw, rw.tick()) == []
    assert rw.log(rid, "notice:keep_ask") == []


def test_the_question_waits_out_the_quiet_hours(app, rw):
    s = stage(app, rw)
    rw.at(0, 23)
    end_closed(rw, s.rid)
    assert asks(rw, rw.tick()) == []
    rw.at(1, 6, 59)
    assert asks(rw, rw.tick()) == []
    rw.at(1, 7)
    assert len(asks(rw, rw.tick())) == 1


def test_the_question_follows_the_language_of_the_request(app, rw):
    s = stage(app, rw, lang="en")
    end_closed(rw, s.rid)
    calls = asks(rw, rw.tick())
    assert len(calls) == 1 and lang_ok(calls[0]["text"], "en"), calls[0]["text"] if calls else None


# ---- the answer, in the bot and in the mini app ---------------------------------------------------------------------------

def test_keep_button_keeps_the_list(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    call = first_ask(rw, rw.tick())
    Tapper(rw).tap(callbacks(call)[0])
    body = kept_ok(app, s.rid)
    assert body["choice"] == "keep" and len(body["homes"]) == 3


def test_drop_button_empties_the_list(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    call = first_ask(rw, rw.tick())
    Tapper(rw).tap(callbacks(call)[1])
    body = kept_ok(app, s.rid)
    assert body["choice"] == "drop" and body["homes"] == []


def test_a_second_tap_does_not_change_the_answer(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    call = first_ask(rw, rw.tick())
    Tapper(rw).tap(callbacks(call)[0])
    Tapper(rw).tap(callbacks(call)[1])
    assert kept_ok(app, s.rid)["choice"] == "keep", "asked once, answered once"


def test_no_answer_means_keep(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    rw.tick()
    body = kept_ok(app, s.rid)
    assert body["choice"] is None and len(body["homes"]) == 3


def test_the_api_answers_like_the_buttons(app, rw):
    s = two_picks(app, rw)
    end_expired(rw, s.rid)
    assert answer_keep(app, s.rid, "drop")[0] == 200
    assert kept_ok(app, s.rid)["homes"] == []
    assert answer_keep(app, s.rid, "keep")[0] == 200, "she may change her mind in the app"
    assert len(kept_ok(app, s.rid)["homes"]) == 3


def test_the_api_refuses_while_the_request_is_open_and_bad_words(app, rw):
    s = two_picks(app, rw)
    assert answer_keep(app, s.rid, "drop")[0] == 409
    end_closed(rw, s.rid)
    assert answer_keep(app, s.rid, "maybe")[0] == 400
    assert kept_ok(app, s.rid)["choice"] is None


def test_only_the_owner_reads_or_answers(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    assert kept_ok(app, s.rid)["status"] == "closed", "control: the owner reads it"
    assert get_kept(app, s.rid, uid=OTHER_TG)[0] in (403, 404)
    assert answer_keep(app, s.rid, "drop", uid=OTHER_TG)[0] in (403, 404)
    assert get_kept(app, s.rid, uid=None)[0] == 401
    assert kept_ok(app, s.rid)["choice"] is None


# ---- what the list holds ------------------------------------------------------------------------------------------------------

def test_the_list_is_the_liked_homes_plus_the_ticked_ones(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    homes = kept_ok(app, s.rid)["homes"]
    got = [h["title"] for h in homes]
    assert len(homes) == 3, got                               # Linh's 2 liked + Tuan's 1 ticked; Mai and Hung were never ticked
    for title in s.l_titles:
        assert title in got
    verdicts = sorted(str(h["verdict"]) for h in homes)
    assert verdicts == ["None", "liked", "liked"], verdicts


def test_a_home_that_is_no_longer_for_rent_is_marked_gone(app, rw):
    s = two_picks(app, rw)
    gone = s.ids["a"]
    rw.set_status(gone, "rented")
    end_closed(rw, s.rid)
    homes = kept_ok(app, s.rid)["homes"]
    assert sum(1 for h in homes if h["gone"]) == 1 and sum(1 for h in homes if not h["gone"]) == 2


def test_my_shows_the_kept_list_read_only(app, rw):
    s = two_picks(app, rw)
    rw.set_status(s.ids["a"], "rented")
    end_closed(rw, s.rid)
    out = Tapper(rw).my()
    text = " ".join(str(e.get("text") or "") for e in out if isinstance(e, dict))
    for title in s.l_titles:
        assert title in text, (title, text[:300])
    assert "đã cho thuê" in text, "the rented home says so"
    # RENTERFIX1 K6 / RENTERFIX4 (1): màn /my khi yêu cầu đã kết thúc luôn có nút "Tạo yêu cầu mới" (rb:new:go); không phải nút sửa danh sách.
    assert not [b for e in out if isinstance(e, dict) for b in (getattr(e.get("markup"), "inline_keyboard", None) or [])
                for b in b if getattr(b, "callback_data", None) and b.callback_data != "rb:new:go"], "read-only: no list action buttons"


def test_my_shows_nothing_of_a_dropped_list(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    assert answer_keep(app, s.rid, "drop")[0] == 200
    out = Tapper(rw).my()
    text = " ".join(str(e.get("text") or "") for e in out if isinstance(e, dict))
    for title in s.l_titles:
        assert title not in text


def test_an_open_request_is_not_touched_by_the_new_view(app, rw):
    s = two_picks(app, rw)
    out = Tapper(rw).my()
    assert out, "control: /my answers for an open request"
    assert kept_ok(app, s.rid)["homes"] == [], "nothing to show before the end"


# ---- the broker notice ---------------------------------------------------------------------------------------------------------

def test_a_broker_with_a_visit_gets_one_short_notice(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    rw.tick()
    bot = rw.deliver()
    texts = about_renter(bot, L)
    assert len(texts) == 1, texts
    text = texts[0]
    assert SHORT in text and "đóng" in text
    assert FULL not in text and CONTACT not in text and "rr:" not in text
    assert "hết hạn" not in text


def test_expiry_notice_says_expired_and_gives_no_reason(app, rw):
    s = two_picks(app, rw)
    end_expired(rw, s.rid)
    rw.tick()
    texts = about_renter(rw.deliver(), L)
    assert len(texts) == 1 and "hết hạn" in texts[0] and "đóng" not in texts[0]


def test_only_brokers_with_a_visit_or_a_received_contact_are_told(app, rw):
    s = two_picks(app, rw)                                    # Linh confirmed; Tuan only ticked and was asked; Mai, Hung unrelated
    end_closed(rw, s.rid)
    rw.tick()
    bot = rw.deliver()
    assert len(about_renter(bot, L)) == 1
    for uid in (T, M, H):
        assert about_renter(bot, uid) == [], uid


def test_two_brokers_with_visits_each_get_one(app, rw):
    s = two_picks(app, rw)
    assert confirm(app, s.rid, T, s.slots[3])[0] == 200
    end_closed(rw, s.rid)
    rw.tick()
    bot = rw.deliver()
    # Tuan's visit (day 2) is still ahead: he is told by the cancellation, Linh (visit over) by the closing notice
    assert len(about_renter(bot, L)) == 1
    cancelled = [t for t in broker_texts(bot, T) if "hủy" in t or "hủy" in t or SHORT in t]
    assert len(cancelled) == 1, cancelled


def test_the_notice_is_sent_once(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    rw.tick()
    rw.deliver()
    rw.at(3, 10)
    rw.tick()
    bot = rw.deliver()
    assert about_renter(bot, L) == []



def test_a_future_visit_gets_the_cancellation_and_nothing_more(app, rw):
    s = booked_at(app, rw)
    rw.at(0, 12)                                              # tomorrow 09:00 is still ahead
    end_closed(rw, s.rid)
    rw.tick()
    bot = rw.deliver()
    told = [t for t in broker_texts(bot, L) if "hủy" in t or "hủy" in t or SHORT in t]
    assert len(told) == 1, told
    assert rw.viewings(L)[0]["status"] == "cancelled"


def test_no_broker_text_carries_her_number_or_full_name(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    rw.tick()
    bot = rw.deliver()
    for uid in (L, T, M, H):
        for text in broker_texts(bot, uid):
            assert CONTACT not in text and FULL not in text, (uid, text)


# ---- words and screen -------------------------------------------------------------------------------------------------------------

KEEP_KEYS = ("keep_ask", "keep_yes", "keep_no", "keep_title", "keep_gone", "keep_empty")


def test_every_new_word_exists_in_five_languages_with_the_same_blanks(app, rw):
    import re
    text = prod("renter.renter_text")
    for key in KEEP_KEYS:
        shapes = set()
        for lang in ("vi", "en", "ru", "zh", "ko"):
            try:
                value = text.get(key, lang)
            except (KeyError, ValueError) as exc:
                raise AssertionError(f"{key}/{lang} is missing: {exc!r}")
            assert value and value.strip(), (key, lang)
            shapes.add(tuple(sorted(re.findall(r"\{\w+\}", value))))
        assert len(shapes) == 1, (key, shapes)
    assert "đã cho thuê" in text.get("keep_gone", "vi")


def test_the_broker_words_exist_in_vietnamese():
    table = prod("renter.renter_text").BROKER_VIEWING_TEXT
    for key in ("closed", "expired"):
        assert key in table and "{name}" in table[key], key
    assert "đóng" in table["closed"] and "hết hạn" in table["expired"]


def test_the_kept_screen_lists_the_homes_and_marks_the_gone_one(app, rw, phone):
    s = two_picks(app, rw)
    rw.set_status(s.ids["a"], "rented")
    end_closed(rw, s.rid)
    p = phone()
    p.go("/v2/kept/" + s.rid, "[data-kept-page]")
    p.wait('[data-kept-state="ready"]')
    assert p.count("[data-kept-home]") == 3 and p.count("[data-kept-gone]") == 1


# ---- owner answers 05/11 (spec section 9) ------------------------------------------------------------------------------------

def test_a_home_marked_not_liked_is_not_in_the_kept_list(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    s.l_titles = titles(app, s.rid, NAMES[L])
    at_ask(s, L)
    hs = [h for v in page_ok(app, s.rid)["viewings"] for h in v["homes"]]
    assert len(hs) == 2
    assert post(app, s.rid, hs[0]["key"], "liked")[0] == 200
    assert post(app, s.rid, hs[1]["key"], "disliked")[0] == 200
    end_closed(rw, s.rid)
    # 06/11 S12FLAKE: Linh's and Tuan's homes can share one fallback title and the two Linh homes come in UUID order,
    # so counting by title was flaky; check by verdict instead (coordinator 06/11).
    got = kept_ok(app, s.rid)["homes"]
    assert sorted(str(h.get("verdict")) for h in got) == ["None", "liked"], got  # liked home + Tuan's never-viewed home
    assert len(got) == 2, got


def test_my_shows_the_kept_list_for_30_days_then_hides_it(app, rw):
    s = two_picks(app, rw)
    end_closed(rw, s.rid)
    ended = rw.clock.t
    assert answer_keep(app, s.rid, "keep")[0] == 200

    def my_text():
        out = Tapper(rw).my()
        return " ".join(str(e.get("text") or "") for e in out if isinstance(e, dict))
    rw.clock.t = ended + 29 * 86400
    assert all(t in my_text() for t in s.l_titles), "day 29: still shown"
    rw.clock.t = ended + 31 * 86400
    assert not any(t in my_text() for t in s.l_titles), "day 31: hidden"

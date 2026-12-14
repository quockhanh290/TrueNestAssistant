"""CB3 gate round 4: the twelve blocking faults, as behaviour. Spec: spec-cb3.md sections 13b and 13c.

ACCEPTANCE FILE: written by the gate. Codex must not edit, rename, skip or xfail anything here.
These tests read the words that really leave the bot, the rows that really stay in the tables, and the real pages in
Chromium at 390 px. Not real Telegram: the fake bot accepts an empty text, so every test on a message checks the text.

CONTRACT added by 13c:
- renter words: notice_proposals {n}, notice_no_offer, notice_nudge, notice_expired, notice_booked {details},
  notice_declined, notice_broker_silent, notice_slots_gone, notice_viewing_changed {at}, notice_viewing_cancelled {at},
  in renter_text, five languages, no two alike.
- broker words: BROKER_VIEWING_TEXT["cancelled"] {at}.
- GET schedule: "bookings": [{"key", "broker_name", "broker_phone", "slot_at"}], only hours booked now.
- Schedule DOM: [data-booking=key], inside it [data-cancel-booking=key]; [data-schedule-error] with role=alert.
  RENTERUI4 (owner 08/11/2026): [data-booking] / [data-cancel-booking] moved to the "Booked viewings" screen
  /v2/booked/<rid>; the two UI tests below follow them there (GET schedule still lists "bookings").
- Pick DOM: [data-pick-error] with role=alert; [data-pick-state=closed] when nothing can be done any more.
- Offers DOM: [data-viewing-status] holds offer_viewing_pending, offer_viewing_booked {at}, offer_viewing_declined, with
  at = "HH:MM dd/mm" Vietnam time; a home the renter did not tick has no such mark.
- Words: pick_closed, pick_error_confirm, pick_error_decline, schedule_error_contact, schedule_error_no_broker,
  schedule_error_send, schedule_cancel_booking, schedule_cancel_confirm, offer_viewing_*.
"""
import json
import pathlib
import re
import sqlite3
from contextlib import closing
from urllib.parse import unquote

import pytest

from cb3_harness import (BROKER_TOKEN, CONTACT, LANGS, L, M, MAIN, N1, NAMES, PHONES, RENTER_TG, ROOT, SCHED, SECONDARY,
                         SON_TRA, SLOTS, T, app, booked, broker_key, confirm, decline, get_times, home_keys, ints, leaks, offer_homes,
                         page_of, phone, pick_homes, post_shortlist, post_times, prod, rw, slot_states, stage, view,
                         vn_ts)

@pytest.fixture(autouse=True)
def fast_disk(monkeypatch):
    """Each test here opens hundreds of short SQLite connections and commits with an fsync; on this disk that is
    ~40% of the 5 s a test costs (180 tests, 16 min under load). The tests check what the bot sends and stores,
    not durability, so each one runs inside the product's own connection pool (db.core.reuse_connections, as the
    bot does) and with synchronous=OFF on the few connections the pool opens. Product code and assertions are
    untouched."""
    import sqlite3
    from db import core
    real = sqlite3.connect

    def connect(*a, **k):
        conn = real(*a, **k)
        conn.execute("PRAGMA synchronous=OFF")
        return conn
    monkeypatch.setattr(sqlite3, "connect", connect)
    with core.reuse_connections():
        yield


@pytest.fixture(autouse=True)
def quiet_hours_22_to_7(monkeypatch):
    """The night scenes here are built on the renter quiet hours 22:00-07:00 (the default until KHOINVITE 09/12,
    0d47262c, moved it to 23:00-06:00). The hours are an admin setting (RENTER_QUIET_START/END); the scenes pin the
    old values through the setting's own env override so they keep testing «held until the quiet hours end»."""
    monkeypatch.setenv("RENTER_QUIET_START", "22:00")
    monkeypatch.setenv("RENTER_QUIET_END", "07:00")


MARK = "§"
FAR = (vn_ts(3, 9), vn_ts(3, 14))
KEYS = {"proposals": "notice_offers_next",  # RENTERMSG2 (02/12): the fixed sentence of the new offers notice
        # KHOINVITE 09/12 (0d47262c): notice:no_offer is now the one stock suggestion (milestone 1 words)
        "round_full": "notice_round_full", "no_offer": "notice_kho_invite_1", "nudge": "notice_nudge",
        "expired": "notice_expired", "booked": "notice_booked", "declined": "notice_declined",
        "broker_silent": "notice_broker_silent", "slots_gone": "notice_slots_gone",
        "viewing_changed": "notice_viewing_changed", "viewing_cancelled": "notice_viewing_cancelled",
        "debrief_ask": "debrief_ask", "debrief_remind": "debrief_remind", "debrief_done": "debrief_done",
        "prep_evening": "prep_evening_one", "prep_soon": "prep_soon_head2",
        "invite_expired": "notice_invite_expired"}  # RENTERFIX5 T3: the S8 head line without the ko particle; the other four languages copy prep_soon_head
NEW_WORDS = ("pick_closed", "pick_error_confirm", "pick_error_decline", "schedule_error_contact",
             "schedule_error_no_broker", "schedule_error_send", "schedule_cancel_booking", "schedule_cancel_confirm",
             "offer_viewing_pending", "offer_viewing_booked", "offer_viewing_declined")
VIETNAMESE = re.compile("[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳýỵỷỹ]", re.I)
HOUR_FORM = "09:00 04/11"
TOMORROW_BUT_ONE = '[data-day="2026-11-05"]'
TOMORROW = '[data-day="2026-11-04"]'


def calendar_day(p, selector):
    # Khanh 24/11: lịch tự vẽ; chỉ đổi cách chọn ngày, không đổi ý nghĩa ca kiểm.
    day = re.search(r'data-day="([^"]+)', selector).group(1)
    p.tap('[data-schedule-day-open]')
    p.tap(f'.dpk [data-dpk-day="{day}"]')
    return day


def rt():
    return prod("renter.renter_text")


def words(key, lang):
    """The fixed parts of one text, without its slots."""
    assert key in rt().KINDS, f"{key} is not a text key"
    holes = {h: MARK for h in re.findall(r"\{(\w+)\}", str(rt()._TEXT[lang][key]))}
    holes.update(n=MARK, at=MARK, details=MARK)
    found = [part.strip() for part in rt().get(key, lang, **holes).split(MARK) if part.strip()]
    assert found, f"{key} has no words in {lang}"
    return found


def says(text, key, lang):
    if key == "notice_booked" and lang in rt().COPY0707_LANGS:
        key = "notice_booked_tail"      # RENTERCOPY 07/12 (B3): vi/en build the booked message from head/lines/tail
    return all(part in text for part in words(key, lang))


def ticks(rw, bot, n=4, step=31):
    for _ in range(n):
        rw.clock.t += step
        rw.tick(bot)
    return bot


def urls(call):
    markup = call["kw"].get("reply_markup")
    if markup is None:
        return []
    return [b.web_app.url for row in markup.inline_keyboard for b in row if getattr(b, "web_app", None)]


def labels(call):
    markup = call["kw"].get("reply_markup")
    return [] if markup is None else [b.text for row in markup.inline_keyboard for b in row]


def pick_messages(bot, uid):
    # v3 pending viewings (docs/design/v3-pending-viewings-spec-2026-11-23.md section 4): the main button of the
    # "renter sent times" message now opens /viewings?tab=pending; only the "see each home" button keeps /pick/.
    return [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == uid
            and [u for u in urls(c) if "/pick/" in u or "/viewings" in u]]


def renter_cancel(app, rid, key):
    return app.call("POST", SCHED + rid + "/cancel", uid=RENTER_TG, body={"key": key})


def wc():
    return prod("listings.write_core")


def close(rw, rid):
    assert prod("renter.renter_rules").close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"


# ---- one way to reach every notice, by day or by night --------------------------------------------------------------

def go(rw, night, day):
    rw.at(day, 23, 30) if night else rw.at(day, 11)
    return day


def scene_proposals(app, rw, lang, night):
    rid, _, _ = rw.scene(lang=lang)
    return rid, go(rw, night, 0)


def scene_round_full(app, rw, lang, night):
    # LEADPRIO L7 (owner 2/11): the fifth proposal fills the round (cap fixed at 5) and the renter gets notice:round_full.
    rid, mr, _ = rw.scene(lang=lang)
    fifth = rw.home(N1, 12_000_000, building_name="Pearl", area_m2=65, pet_policy="ask", deposit_months=1,
                    furnishing="full", bathrooms=1)
    rw.offer(N1, mr, [fifth])
    return rid, go(rw, night, 0)


def scene_no_offer(app, rw, lang, night):
    # KHOINVITE 09/12 (0d47262c): notice:no_offer is sent only when the stock has a home for the request (no stock, no
    # message: tests/acceptance/kho/test_kho_invite.py, which also builds the real stock). Here only the words and the
    # quiet hours are checked, so the stock is taken as non-empty.
    from renter import renter_stock
    rw.mp.setattr(renter_stock, "has_stock", lambda row: True)
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"}, lang=lang)
    return rid, go(rw, night, 0)


def scene_nudge(app, rw, lang, night):
    rid, _, _ = rw.scene(lang=lang)
    rw.at(0, 9)
    rw.tick()
    return rid, go(rw, night, 1)


def scene_expired(app, rw, lang, night):
    rid, _, _ = rw.scene(lang=lang)
    rw.at(0, 9)
    rw.tick()
    day = go(rw, night, 10)
    rw.renter.expire_requests(now=rw.clock.t)
    assert rw.rr(rid)["status"] == "expired"
    return rid, day


def scene_invite_expired(app, rw, lang, night):
    # FLOWFIX-A F3 (Khanh 29/11): an invitation nobody answers ends after 48 hours; the renter is told once, with the
    # way to other agents / homes. Day 2 is past 48 hours from the day-0 invitation, day or night.
    s = stage(app, rw, uids=(L,), slots=FAR, lang=lang)
    day = go(rw, night, 2)
    rw.dispatch()
    assert rw.intent(s.rid, L)["status"] == "expired"
    return s.rid, day


def scene_booked(app, rw, lang, night):
    s = stage(app, rw, uids=(L,), slots=FAR, lang=lang)
    day = go(rw, night, 0)
    assert confirm(app, s.rid, L, FAR[0])[0] == 200
    return s.rid, day


def scene_declined(app, rw, lang, night):
    s = stage(app, rw, slots=FAR, lang=lang)
    day = go(rw, night, 0)
    assert decline(app, s.rid, T)[0] == 200
    return s.rid, day


def scene_broker_silent(app, rw, lang, night):
    s = stage(app, rw, uids=(L,), slots=FAR, lang=lang)
    return s.rid, go(rw, night, 1)


def scene_slots_gone(app, rw, lang, night):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),), lang=lang)
    return s.rid, go(rw, night, 1)


def scene_changed(app, rw, lang, night):
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()
    day = go(rw, night, 0)
    assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(3, 15), source="bot")["ok"]
    return s.rid, day


def scene_cancelled(app, rw, lang, night):
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()
    day = go(rw, night, 0)
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    return s.rid, day


def scene_debrief_ask(app, rw, lang, night):
    """S9: the viewing at 09:00 on day 3 is asked about from 10:00."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()  # the booked notice leaves now, not together with the S9 one
    return s.rid, go(rw, night, 3)


def scene_debrief_remind(app, rw, lang, night):
    """S9: the ask went out at 11:00 on day 3 and nothing was tapped; the reminder is due 24 hours later."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()  # the booked notice leaves now, not together with the S9 one
    rw.at(3, 11)
    ticks(rw, rw.bot())
    return s.rid, go(rw, night, 4)


def scene_debrief_done(app, rw, lang, night):
    """S9: every home of the only viewing got its one tap after the ask."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()  # the booked notice leaves now, not together with the S9 one
    rw.at(3, 11)
    ticks(rw, rw.bot())
    status, page = app.call("GET", "/api/renter/debrief/" + s.rid, uid=RENTER_TG)
    assert status == 200, (status, page)
    homes = [h for v in page["viewings"] for h in v["homes"]]
    for i, h in enumerate(homes):
        # S9ONE (07/11): the viewing closes on Done at the last home; without it the end message waits 120 s
        body = {"home": h["key"], "verdict": "liked", "tags": []}
        if i == len(homes) - 1:
            body["finish"] = True
        status, body = app.call("POST", "/api/renter/debrief/" + s.rid, uid=RENTER_TG, body=body)
        assert status == 200, (status, body)
    return s.rid, go(rw, night, 3)


def scene_prep_evening(app, rw, lang, night):
    """S8: the viewing at 09:00 on day 3 is announced at 20:00 on day 2 (the night case lives in tests/acceptance/s8)."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()  # the booked notice leaves now, not together with the S8 one
    rw.at(2, 20)
    return s.rid, 2


def scene_prep_soon(app, rw, lang, night):
    """S8: thirty minutes before the viewing at 09:00 on day 3; by design it ignores quiet hours."""
    s = booked(app, rw, uids=(L,), slots=FAR, lang=lang)
    rw.tick()
    rw.at(2, 20)
    ticks(rw, rw.bot())  # the evening message leaves first
    rw.at(3, 8, 30)
    return s.rid, 3


SCENES = {"proposals": scene_proposals, "round_full": scene_round_full, "no_offer": scene_no_offer, "nudge": scene_nudge, "expired": scene_expired,
          "booked": scene_booked, "declined": scene_declined, "broker_silent": scene_broker_silent,
          "slots_gone": scene_slots_gone, "viewing_changed": scene_changed, "viewing_cancelled": scene_cancelled,
          "debrief_ask": scene_debrief_ask, "debrief_remind": scene_debrief_remind, "debrief_done": scene_debrief_done,
          "prep_evening": scene_prep_evening, "prep_soon": scene_prep_soon, "invite_expired": scene_invite_expired}
# S8 messages are tied to the viewing hour (20:00 the evening before, 30 minutes before), so they have no night scene here
# S9ONE (07/11): the end message after a Done tap answers the renter's own tap, so like prep_soon it ignores quiet hours
NIGHT_SCENES = [name for name in SCENES if not name.startswith("prep_") and name != "debrief_done"]


# ---- all notices: words ----------------------------------------------------------------------------------------------

def test_every_notice_kind_in_the_code_has_a_scene_here():
    found = set()
    for name in ("renter/renter_notify.py", "renter/renter_schedule.py", "listings/write_core.py", "renter/feat_renter_outbox.py", "renter/renter_rules.py"):
        found |= set(re.findall(r"notice:([a-z_]+)", pathlib.Path(ROOT, name).read_text("utf-8")))
    # DEAL30: notice:deal_check has its own scenes in all five languages in deal30/test_deal30_renter_check.py.
    found -= {"deal_check"}
    # KHO RULE (24/11): notice:price_changed has its own scenes in tests/acceptance/kho_rule.
    found -= {"price_changed"}
    # S9B (coordinator 10/11): followup_remind / followup_movein have their own scenes in tests/acceptance/s9b.
    found -= {"followup_remind", "followup_movein"}
    # RENTNOTIFY (Khanh 29/11): notice:listing_changed has its own scenes at the end of this file (its words come from
    # renter_text.listing_changed_text, one text per change, not from one KINDS key).
    found -= {"listing_changed"}
    # RENTERTIMESACK (Khanh 02/12): notice:times_sent has its own scenes in all five languages in
    # tests/acceptance/rentertimesack (its words come from renter_text.notice_times_sent_text, not one KINDS key).
    found -= {"times_sent"}
    # OFFERBAL e88a0812 (Khanh 07/12, section 9; ru/zh/ko 18258c8f): notice:auto_more / notice:auto_none have their own
    # scenes in tests/acceptance/offerbal (OB5 and «nobody left to invite»).
    found -= {"auto_more", "auto_none"}
    # ASKQ cd017bc6 (Khanh 07/12, 42 approved codes): notice:askq_answer has its own scenes in tests/acceptance/askq.
    found -= {"askq_answer"}
    # RCREATE 590190da (Khanh 09/12): notice:request_created_web (the request made in the mini app, echoed as the bot's
    # saved card) has its own scenes in tests/test_rcreate_09_12.py.
    found -= {"request_created_web"}
    assert found and found - set(KEYS) == set()


@pytest.mark.parametrize("name", list(SCENES))
@pytest.mark.parametrize("lang", LANGS)
def test_every_notice_leaves_in_its_own_words_in_every_language(app, rw, name, lang):
    SCENES[name](app, rw, lang, False)
    bot = ticks(rw, rw.bot())
    hits = [c for c in rw.told_calls(bot) if says(c["text"], KEYS[name], lang)]
    assert len(hits) == 1, rw.told(bot)
    text = hits[0]["text"]
    assert text.strip()
    for other, key in KEYS.items():
        assert other == name or not says(text, key, lang), f"{name} reads like {other}"
    if lang != "vi":
        assert not VIETNAMESE.search(" ".join(labels(hits[0]))), labels(hits[0])
        # these carry broker names and home titles, which keep their Vietnamese letters
        assert name in ("booked", "debrief_ask", "debrief_remind", "debrief_done", "prep_evening", "prep_soon") or not VIETNAMESE.search(text), text


@pytest.mark.parametrize("lang", LANGS)
def test_no_two_notices_share_their_words_and_none_falls_back_to_english(lang):
    render = {key: "|".join(words(key, lang)) for key in KEYS.values()}
    assert len(set(render.values())) == len(KEYS), render
    if lang != "en":
        assert [k for k, v in render.items() if v == "|".join(words(k, "en"))] == []


@pytest.mark.parametrize("lang", LANGS)
def test_the_new_interface_words_exist_in_every_language(lang):
    for key in NEW_WORDS:
        assert words(key, lang)
        assert lang == "en" or words(key, lang) != words(key, "en"), key


def test_the_reminder_leads_to_the_offers_not_to_editing(app, rw):
    rid, _ = scene_nudge(app, rw, "vi", False)
    bot = ticks(rw, rw.bot())
    call = [c for c in rw.told_calls(bot) if says(c["text"], "notice_nudge", "vi")][0]
    assert any("/offers/" in u and rid in u for u in urls(call)), urls(call)
    assert not says(call["text"], "notice_no_offer", "vi"), "she has offers; 'no offer yet' is false"


def test_the_expired_message_offers_no_edit(app, rw):
    scene_expired(app, rw, "vi", False)
    bot = ticks(rw, rw.bot())
    call = [c for c in rw.told_calls(bot) if says(c["text"], "notice_expired", "vi")][0]
    assert not [u for u in urls(call) if "/request/" in u]


# ---- all notices: quiet hours ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", NIGHT_SCENES)
def test_no_notice_reaches_the_renter_before_seven(app, rw, name):
    _, day = SCENES[name](app, rw, "vi", True)
    bot = ticks(rw, rw.bot(), n=3)
    rw.at(day + 1, 0, 30)
    rw.tick(bot)
    rw.at(day + 1, 6, 59, 30)
    rw.tick(bot)
    assert rw.told(bot) == []
    rw.at(day + 1, 7, 0, 1)
    ticks(rw, bot, n=3)
    # the round_full scene has five proposals, so the usual proposals notice comes with the round_full one
    assert len(rw.told(bot)) == (2 if name == "round_full" else 1), rw.told(bot)


def test_a_failed_send_does_not_retry_into_quiet_hours(app, rw):
    s = stage(app, rw, slots=FAR)
    rw.at(0, 21, 59, 50)
    assert decline(app, s.rid, T)[0] == 200
    failing = rw.bot()
    failing.fail_for[RENTER_TG] = OSError("network")
    rw.tick(failing)
    rw.at(0, 22, 0, 30)
    bot = rw.tick()
    assert rw.told(bot) == [], "22:00 has passed; the retry waits for 07:00"
    rw.at(1, 7, 0, 1)
    assert len(rw.told(ticks(rw, rw.bot(), n=3))) == 1


def test_a_reminder_to_a_broker_waits_for_seven_too(app, rw):
    stage(app, rw, uids=(L,), slots=FAR)
    rw.at(0, 22, 30)
    rw.dispatch()
    assert rw.asks(L, kind="renter_viewing_nudge") == []
    rw.at(1, 7, 0, 1)
    rw.dispatch()
    assert len(rw.asks(L, kind="renter_viewing_nudge")) == 1


# ---- fault 1: one message per set of hours ---------------------------------------------------------------------------

def test_the_too_close_message_goes_once_however_many_ticks_pass(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    rw.at(1, 10, 0, 1)
    bot = ticks(rw, rw.bot(), n=20, step=30)
    assert len(rw.told(bot)) == 1, rw.told(bot)
    assert len(rw.log(s.rid, "notice:slots_gone")) == 1


def test_the_too_close_message_does_not_pile_up_overnight(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    night = rw.bot()
    for hour, minute in ((23, 0), (23, 30)):
        rw.at(1, hour, minute)
        rw.tick(night)
    for hour in range(0, 7):
        rw.at(2, hour)
        rw.tick(night)
    rw.at(2, 7, 0, 1)
    bot = ticks(rw, rw.bot(), n=4)
    assert len(rw.notices(s.rid, "notice:slots_gone")) == 1
    assert len(rw.told(bot)) == 1, rw.told(bot)


# ---- fault 2: a failed confirm opens nothing ---------------------------------------------------------------------------

def assert_nothing_opened(app, rw, s, uid, status, body):
    assert status != 200, body
    assert leaks(body) == []
    intent = rw.intent(s.rid, uid)
    assert (intent["status"], intent["slot_at"], intent["viewing_id"]) == ("pending", None, None)
    assert rw.viewings(uid) == []
    assert rw.clients(uid) == [], [dict(c) for c in rw.clients(uid)]
    code, listed = app.call("GET", "/api/clients", uid=uid, token=BROKER_TOKEN)
    assert code == 200 and leaks(listed) == [], "the broker can read the renter in his own client list"
    assert rw.notices(s.rid, "notice:booked") == []


def drop_homes(rw, rid, status="deleted"):
    for row in rw.shortlist(rid):
        rw.set_status(row["listing_id"], status)


def break_viewings(rw):
    """Make the confirm fail while it writes the viewing row.

    Changed 24/11/2026: these tests used drop_homes() to make the confirm fail, but decision 64 of the kho rule
    (.coord/kho-rule/spec.md:251-253) lets a broker who removed his own listings still confirm at the locked price,
    so that no longer fails. The fault is now a SQLite trigger, like the notice:booked test below."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("CREATE TRIGGER stop_viewing BEFORE INSERT ON viewings BEGIN SELECT RAISE(ABORT, 'disk full'); END")
        conn.commit()


def mend_viewings(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DROP TRIGGER stop_viewing")
        conn.commit()


def test_a_confirm_that_fails_on_the_viewing_leaves_no_client(app, rw):
    s = stage(app, rw, uids=(T,))
    break_viewings(rw)
    status, body = confirm(app, s.rid, T, SLOTS[0])
    assert_nothing_opened(app, rw, s, T, status, body)


def test_a_broker_who_removed_his_own_homes_can_still_confirm(app, rw):
    """Decision 64 (.coord/kho-rule/spec.md:251-253, test n64_gone): removing his own listings (not reporting them
    rented) does not break the booking; the confirm goes through."""
    s = stage(app, rw, uids=(T,))
    drop_homes(rw, s.rid)
    status, body = confirm(app, s.rid, T, SLOTS[0])
    assert status == 200, body
    assert len(rw.viewings(T)) == 1


def test_a_confirm_that_fails_after_the_viewing_leaves_no_viewing_and_no_client(app, rw):
    s = stage(app, rw, uids=(T,))
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("CREATE TRIGGER stop_booked BEFORE INSERT ON renter_notice_log WHEN NEW.kind='notice:booked'"
                     " BEGIN SELECT RAISE(ABORT, 'disk full'); END")
        conn.commit()
    status, body = confirm(app, s.rid, T, SLOTS[0])
    assert_nothing_opened(app, rw, s, T, status, body)


def test_a_failed_confirm_keeps_a_client_the_broker_already_had(app, rw):
    """Control: green today; it stops the repair from deleting the broker's own row."""
    s = stage(app, rw, uids=(T,))
    made = prod("db.clients").create_client(T, name="Khách cũ của Tuấn", phone=CONTACT, status="new")
    break_viewings(rw)
    assert confirm(app, s.rid, T, SLOTS[0])[0] != 200
    assert [(c["id"], c["name"]) for c in rw.clients(T)] == [(made, "Khách cũ của Tuấn")]


def test_after_a_failed_confirm_the_broker_can_confirm_again(app, rw):
    """Control: green today; the retry must make one client, not two."""
    s = stage(app, rw, uids=(T,))
    break_viewings(rw)
    assert confirm(app, s.rid, T, SLOTS[0])[0] != 200
    mend_viewings(rw)
    assert confirm(app, s.rid, T, SLOTS[0])[0] == 200
    assert len(rw.clients(T)) == 1 and len(rw.viewings(T)) == 1


# ---- fault 3: homes sent stay sent, and a broker with no home left gets nothing ------------------------------------

def test_opening_the_offers_again_shows_the_homes_already_sent_as_ticked(app, rw, phone):
    s = stage(app, rw, uids=(L,), slots=FAR)
    page = page_of(app, s.rid)
    sent = home_keys(page, L)
    p = phone()
    p.open(s.rid)
    for key in sent:
        assert p.page.locator(f'[data-view="list"] [data-select-home="{key}"]').get_attribute("aria-pressed") == "true"
    assert str(len(sent)) in p.main_button()


def test_adding_a_home_after_sending_keeps_the_old_ones_and_asks_only_the_new_broker(app, rw, phone):
    s = stage(app, rw, uids=(L,), slots=FAR)
    page = page_of(app, s.rid)
    new = home_keys(page, T)[0]
    p = phone()
    p.open(s.rid)
    p.tick_home(new)
    assert "3" in p.main_button()
    p.tap(MAIN)
    p.wait('[data-schedule-state="ready"]')
    assert sorted(r["broker_id"] for r in rw.shortlist(s.rid)) == sorted([L, L, T])
    assert rw.intent(s.rid, L)["status"] == "pending"
    p.tap(MAIN)
    p.page.wait_for_timeout(500)
    assert rw.intent(s.rid, T)["status"] == "pending"
    assert len(rw.asks(L)) == 1 and len(rw.asks(T)) == 1


def test_a_home_that_is_gone_is_not_ticked_again(app, rw, phone):
    s = stage(app, rw, uids=(L,), slots=FAR)
    rw.set_status(s.ids["a"], "rented")
    p = phone()
    p.open(s.rid)
    assert "1" in (p.main_button() or "")
    p.tap(MAIN)
    p.wait('[data-schedule-state="ready"]')
    assert [r["listing_id"] for r in rw.shortlist(s.rid)] == [s.ids["d"]]


def test_dropping_all_homes_of_a_waiting_broker_ends_his_turn(app, rw):
    s = stage(app, rw, slots=FAR)
    keep = home_keys(page_of(app, s.rid), T)
    assert post_shortlist(app, s.rid, keep)[0] == 200
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    status, body = confirm(app, s.rid, L, FAR[0])
    assert status == 409 and body.get("error") == "not_available", (status, body)
    assert leaks(body) == [] and rw.clients(L) == [] and rw.viewings(L) == []
    assert confirm(app, s.rid, T, FAR[0])[0] == 200


def test_a_dropped_broker_is_not_chased(app, rw):
    s = stage(app, rw, slots=FAR)
    assert post_shortlist(app, s.rid, home_keys(page_of(app, s.rid), T))[0] == 200
    rw.at(0, 21)
    rw.dispatch()
    assert rw.asks(L, kind="renter_viewing_nudge") == []
    rw.at(1, 9)
    rw.plan()
    assert [r["ref"] for r in rw.log(s.rid, "notice:broker_silent")] == [str(T)]


def test_homes_added_back_ask_the_dropped_broker_again(app, rw):
    s = stage(app, rw, slots=FAR)
    page = page_of(app, s.rid)
    assert post_shortlist(app, s.rid, home_keys(page, T))[0] == 200
    assert post_shortlist(app, s.rid, home_keys(page, T) + home_keys(page, L))[0] == 200
    rw.deliver()
    assert post_times(app, s.rid, FAR)[0] == 200
    assert rw.intent(s.rid, L)["status"] == "pending"
    assert len(pick_messages(rw.deliver(rw.bot()), L)) == 1
    assert confirm(app, s.rid, L, FAR[0])[0] == 200


def test_dropping_one_of_two_homes_keeps_the_broker_and_books_the_other(app, rw):
    """Control: green today."""
    s = stage(app, rw, uids=(L,), slots=FAR)
    keep = home_keys(page_of(app, s.rid), L)[0]
    assert post_shortlist(app, s.rid, [keep])[0] == 200
    assert rw.intent(s.rid, L)["status"] == "pending"
    assert confirm(app, s.rid, L, FAR[0])[0] == 200
    assert len(json.loads(rw.viewings(L)[0]["listing_ids"])) == 1


# ---- fault 5: a cancel says cancel ---------------------------------------------------------------------------------

def test_a_broker_cancel_tells_the_renter_it_is_cancelled_and_which_hour(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.tick()
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    text = rw.told(ticks(rw, rw.bot()))[0]
    assert says(text, "notice_viewing_cancelled", "vi") and not says(text, "notice_viewing_changed", "vi")
    assert HOUR_FORM in text


def test_a_move_then_a_cancel_gives_the_renter_two_messages(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.tick()
    assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(3, 15), source="bot")["ok"]
    bot = ticks(rw, rw.bot())
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    ticks(rw, bot)
    told = rw.told(bot)
    assert len(told) == 2, told
    assert says(told[1], "notice_viewing_cancelled", "vi")


def test_moving_back_and_forth_tells_the_renter_each_time(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.tick()
    bot = rw.bot()
    for hour in ((3, 15), (3, 9), (3, 15)):
        assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(*hour), source="bot")["ok"]
        ticks(rw, bot)
    assert len(rw.told(bot)) == 3, rw.told(bot)


def test_the_renter_is_not_told_of_her_own_cancel(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.tick()
    assert renter_cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    assert rw.told(ticks(rw, rw.bot())) == []


def test_a_renter_cancel_on_the_schedule_route_gives_her_no_changed_or_cancelled_message_but_a_broker_cancel_does(app, rw):
    s = booked(app, rw, uids=(L, T), slots=FAR)
    assert confirm(app, s.rid, T, FAR[1])[0] == 200
    t_viewing = rw.intent(s.rid, T)["viewing_id"]
    assert t_viewing and t_viewing != s.viewing_id
    rw.tick()
    bot = rw.bot()
    assert renter_cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    ticks(rw, bot, n=6)
    own = rw.told(bot)
    assert not [t for t in own if says(t, "notice_viewing_changed", "vi") or says(t, "notice_viewing_cancelled", "vi")], own
    assert wc().close_viewing(T, t_viewing, "cancelled")["ok"]
    ticks(rw, bot, n=6)
    told = rw.told(bot)
    assert len(told) == 1 and says(told[0], "notice_viewing_cancelled", "vi"), told


# ---- fault 7: the broker hears of a cancel ---------------------------------------------------------------------------

def broker_cancel_by_renter(app, rw, s):
    assert renter_cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200


def broker_close_by_renter(app, rw, s):
    close(rw, s.rid)


def _cancel_parts(way):
    # PRODFIX 19/11 viec 8 (K7, RB-41b): closing the request sends the broker ONE "the renter closed the request"
    # message (closed_cancelled) instead of the bare per-visit cancel line; a single-visit cancel keeps "cancelled".
    kind = "closed_cancelled" if way is broker_close_by_renter else "cancelled"
    rendered = rt().broker_viewing_text(kind, L, at=MARK, name=MARK)
    return [p.strip() for p in rendered.split(MARK) if p.strip()]


@pytest.mark.parametrize("way", [broker_cancel_by_renter, broker_close_by_renter], ids=["cancel", "close"])
def test_the_broker_receives_words_when_the_renter_cancels(app, rw, way):
    s = booked(app, rw, uids=(L,))
    rw.deliver()
    way(app, rw, s)
    bot = rw.deliver(rw.bot())
    calls = [c for c in bot.calls if c["chat_id"] == L and c["method"] == "send_message"]
    assert len(calls) == 1, [c["text"] for c in calls]
    text = calls[0]["text"]
    assert text.strip(), "Telegram refuses an empty message"
    assert "cancelled" in rt().BROKER_VIEWING_TEXT
    parts = _cancel_parts(way)
    assert parts and all(part in text for part in parts) and HOUR_FORM in text, text
    assert not [u for u in urls(calls[0]) if "/xbroker/" in u], "a cancel does not invite a proposal"
    assert not [x for x in labels(calls[0]) if "Gửi đề xuất" in x]
    assert leaks(text) == []
    assert [r["status"] for r in rw.asks(L, kind="renter_viewing_cancelled")] == ["sent"]


# ---- fault 8: no reminder about a dead request -------------------------------------------------------------------

def test_no_reminder_for_a_request_the_renter_closed(app, rw):
    s = stage(app, rw, uids=(L,), slots=FAR)
    close(rw, s.rid)
    rw.at(0, 21)
    rw.dispatch()
    assert rw.asks(L, kind="renter_viewing_nudge") == []


def test_no_reminder_for_an_expired_request(app, rw):
    s = stage(app, rw, uids=(L,), slots=FAR)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET status='expired' WHERE id=?", (s.rid,))
        conn.commit()
    rw.at(0, 21)
    rw.dispatch()
    assert rw.asks(L, kind="renter_viewing_nudge") == []


@pytest.mark.parametrize("kind", ["renter_viewing_ask", "renter_viewing_nudge"])
def test_a_queued_message_with_a_pick_button_is_dropped_when_the_request_closes(app, rw, kind):
    s = stage(app, rw, uids=(L,), slots=FAR)
    if kind == "renter_viewing_nudge":
        rw.deliver()
        rw.at(0, 21)
        rw.dispatch()
        assert len(rw.asks(L, kind=kind)) == 1
    close(rw, s.rid)
    bot = rw.deliver(rw.bot())
    assert [c["text"] for c in bot.calls if c["chat_id"] == L and [u for u in urls(c) if "/pick/" in u]] == []


# ---- faults 9, 10, 11, 12: the real pages ----------------------------------------------------------------------------

def schedule_posts(p):
    return [body for url, body in p.sent if "/api/renter/schedule/" in url and not url.endswith("/cancel")]


def test_resending_leaves_out_an_hour_that_became_too_close(app, rw, phone):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14), vn_ts(2, 14)))
    rw.at(1, 11)
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="ready"]')
    p.tap(MAIN)
    p.page.wait_for_timeout(500)
    assert [sorted(b["slots"]) for b in schedule_posts(p)] == [[vn_ts(2, 14)]]
    assert rw.availability(s.rid) == [vn_ts(2, 14)]


def test_the_too_close_message_can_be_answered_on_the_page(app, rw, phone):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    rw.at(1, 11)
    assert len(rw.told(ticks(rw, rw.bot()))) == 1
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="ready"]')
    day = calendar_day(p, TOMORROW_BUT_ONE); p.tap(f'[data-detail-day="{day}"] [data-band="afternoon"]')
    p.tap(MAIN)
    p.page.wait_for_timeout(500)
    assert rw.availability(s.rid) and all(slot >= vn_ts(2, 13) for slot in rw.availability(s.rid))
    assert rw.told(ticks(rw, rw.bot())) == []
    assert confirm(app, s.rid, L, vn_ts(2, 14))[0] == 200


def test_resending_works_when_a_booked_hour_is_close(app, rw, phone):
    s = booked(app, rw, uids=(L, T), slots=(vn_ts(1, 9), vn_ts(1, 10), vn_ts(1, 14), vn_ts(2, 9)))
    rw.at(1, 7)
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="ready"]')
    p.tap(MAIN)
    p.page.wait_for_timeout(500)
    assert [sorted(b["slots"]) for b in schedule_posts(p)] == [[vn_ts(1, 14), vn_ts(2, 9)]]
    assert vn_ts(1, 9) in rw.availability(s.rid) and vn_ts(2, 9) in rw.availability(s.rid)


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_a_ticked_home_is_marked_in_words_on_the_next_open(app, rw, phone, lang):
    """Replaces test_a_chosen_broker_is_marked_on_the_next_open_too."""
    s = booked(app, rw, uids=(L, T, M), lang=lang)
    assert decline(app, s.rid, T)[0] == 200
    page = page_of(app, s.rid)
    p = phone(lang=lang)
    p.open(s.rid)
    p.wait("[data-viewing-status]")

    def mark(uid):
        key = home_keys(page, uid)[0]
        return p.text(f'[data-view="list"] [data-home="{key}"] [data-viewing-status]')
    at = HOUR_FORM if lang == "vi" else "Wed, 4 Nov, 09:00"  # the mini app writes the hour in the viewer's own date style
    assert mark(L) == rt().get("offer_viewing_booked", lang, at=at)
    assert mark(T) == rt().get("offer_viewing_declined", lang)
    assert mark(M) == rt().get("offer_viewing_pending", lang)
    p.to_view("compare")
    shown = p.page.locator('[data-view="compare"] [data-viewing-status]').all_inner_texts()
    assert shown and not set(shown) & {"pending", "booked", "declined"}, shown


def test_a_home_she_did_not_tick_carries_no_mark(app, rw, phone):
    rid, _, _ = rw.scene()
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    ticked, other = home_keys(page_of(app, rid), L)
    assert post_shortlist(app, rid, [ticked])[0] == 200
    assert post_times(app, rid, FAR)[0] == 200
    state = {h["key"]: h["viewing_state"] for h in page_of(app, rid)["homes"]}
    assert state[ticked] == "pending" and state[other] is None
    p = phone()
    p.open(rid)
    p.wait("[data-viewing-status]")
    assert p.count('[data-view="list"] [data-viewing-status]') == 1


CONFIRM_SPY = """
(() => { window.__confirms = []; window.__answer = %s;
  window.Telegram.WebApp.showConfirm = function (m, cb) { window.__confirms.push(m); cb(window.__answer); }; })();
"""


def test_the_schedule_answer_lists_only_the_hours_booked_now(app, rw):
    s = booked(app, rw)
    status, body = get_times(app, s.rid)
    key = broker_key(page_of(app, s.rid), NAMES[L])
    assert status == 200
    # 06/11: SALEFIX B9 adds the home titles to each booking; compare the four booking fields, extra keys allowed.
    four = ("key", "broker_name", "broker_phone", "slot_at")
    assert [{k: b.get(k) for k in four} for b in body.get("bookings") or []] == [
        {"key": key, "broker_name": NAMES[L], "broker_phone": PHONES[L], "slot_at": s.slot}]


# RENTERUI4 (owner 08/11/2026): a fixed viewing lives on its own screen "Booked viewings" (/v2/booked/<rid>); the
# schedule screen only picks free hours. Same meaning (the renter cancels one booking after a showConfirm), new screen.


def test_the_renter_cancels_one_booking_on_the_schedule_page(app, rw, phone):
    s = booked(app, rw)
    key = broker_key(page_of(app, s.rid), NAMES[L])
    p = phone()
    p.page.add_init_script(CONFIRM_SPY % "true")
    p.go("/v2/booked/" + s.rid, f'[data-booking="{key}"]')
    card = p.text(f'[data-booking="{key}"]')
    assert NAMES[L] in card and PHONES[L] in card and "09:00" in card, card
    p.tap(f'[data-cancel-booking="{key}"]')
    p.wait(f'[data-booking="{key}"]', state="detached")
    assert p.page.evaluate("window.__confirms") == [rt().get("schedule_cancel_confirm", "vi")]
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    assert slot_states(view(app, s.rid, T)[1])[s.slot] == "free"
    assert len(rw.asks(L, kind="renter_viewing_cancelled")) == 1


def test_saying_no_to_the_question_keeps_the_booking(app, rw, phone):
    s = booked(app, rw)
    key = broker_key(page_of(app, s.rid), NAMES[L])
    p = phone()
    p.page.add_init_script(CONFIRM_SPY % "false")
    p.go("/v2/booked/" + s.rid, f'[data-booking="{key}"]')
    p.tap(f'[data-cancel-booking="{key}"]')
    p.page.wait_for_timeout(300)
    assert p.page.evaluate("window.__confirms")
    assert rw.intent(s.rid, L)["status"] == "booked" and p.count(f'[data-booking="{key}"]') == 1


def fail_post(tail, status=None, code=None):
    def hook(route):
        req = route.request
        if req.method != "POST" or not unquote(req.url.split("?")[0]).endswith(tail):
            return False
        if status is None:
            route.abort()
        else:
            route.fulfill(status=status, content_type="application/json", body=json.dumps({"error": code}))
        return True
    return hook


def ready_to_send(app, rw, phone, **kw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone(**kw)
    p.schedule(rid, '[data-schedule-state="ready"]')
    day = calendar_day(p, TOMORROW); p.tap(f'[data-detail-day="{day}"] [data-band="afternoon"]')
    return rid, p


def assert_schedule_error(p, rid, rw, key, typed):
    p.wait('[data-schedule-error][role="alert"]')
    assert rt().get(key, "vi") in p.text("[data-schedule-error]")
    assert p.count('[data-schedule-state="ready"]') == 1
    assert p.page.input_value("[data-contact-input]") == typed, "what she typed stays"
    assert p.page.locator('[data-detail-day="2026-11-04"] [data-band="afternoon"]').get_attribute("aria-pressed") == "true"
    assert rw.availability(rid) == []


def test_a_wrong_contact_is_told_on_the_page(app, rw, phone):
    rid, p = ready_to_send(app, rw, phone)
    p.page.fill("[data-contact-input]", "0905")
    p.tap(MAIN)
    assert_schedule_error(p, rid, rw, "schedule_error_contact", "0905")


def test_no_broker_left_is_told_on_the_page(app, rw, phone):
    rid, p = ready_to_send(app, rw, phone)
    p.hook = fail_post("/" + rid, 409, "no_broker")
    p.page.fill("[data-contact-input]", CONTACT)
    p.tap(MAIN)
    assert_schedule_error(p, rid, rw, "schedule_error_no_broker", CONTACT)


def test_a_lost_network_on_send_is_told_on_the_page(app, rw, phone):
    rid, p = ready_to_send(app, rw, phone)
    p.hook = fail_post("/" + rid)
    p.page.fill("[data-contact-input]", CONTACT)
    p.tap(MAIN)
    assert_schedule_error(p, rid, rw, "schedule_error_send", CONTACT)


@pytest.mark.parametrize("status,code", [(500, "booking_failed"), (400, "bad_slot"), (None, None)],
                         ids=["server", "bad_slot", "network"])
def test_a_failed_confirm_is_told_on_the_page(app, rw, phone, status, code):
    s = stage(app, rw, uids=(L,))
    p = phone(tg=L, token=BROKER_TOKEN, hook=fail_post("/confirm", status, code))
    p.pick(s.rid, '[data-pick-state="ready"]')
    p.tap(MAIN)
    p.wait('[data-pick-error][role="alert"]')
    assert rt().get("pick_error_confirm", "vi") in p.text("[data-pick-error]")
    assert p.main_button(), "he can try again"


@pytest.mark.parametrize("status,code", [(500, "write_failed"), (None, None)], ids=["server", "network"])
def test_a_failed_decline_is_told_on_the_page(app, rw, phone, status, code):
    s = stage(app, rw, uids=(L,))
    p = phone(tg=L, token=BROKER_TOKEN, hook=fail_post("/decline", status, code))
    p.pick(s.rid, '[data-pick-state="ready"]')
    p.tap(SECONDARY)
    p.wait('[data-pick-error][role="alert"]')
    assert rt().get("pick_error_decline", "vi") in p.text("[data-pick-error]")


# ---- cheap items from the non blocking list -----------------------------------------------------------------------

def test_a_nudge_held_overnight_is_dropped_once_she_has_chosen(app, rw):
    rid, _, _ = rw.scene()
    rw.at(0, 9)
    rw.tick()
    rw.at(1, 23, 30)
    rw.tick()
    assert len(rw.notices(rid, "notice:nudge")) == 1
    pick_homes(app, rid, L)
    rw.at(2, 7, 0, 1)
    assert rw.told(ticks(rw, rw.bot(), n=3)) == []


def test_silence_held_overnight_is_dropped_once_the_broker_has_confirmed(app, rw):
    s = stage(app, rw, uids=(L,), slots=FAR)
    rw.at(1, 23, 30)
    rw.tick()
    assert len(rw.notices(s.rid, "notice:broker_silent")) == 1
    assert confirm(app, s.rid, L, FAR[0])[0] == 200
    rw.at(2, 7, 0, 1)
    told = rw.told(ticks(rw, rw.bot(), n=3))
    assert len(told) == 1 and NAMES[L] in told[0], told


def test_too_close_held_overnight_is_dropped_once_she_has_sent_new_hours(app, rw):
    s = stage(app, rw, uids=(L,), slots=(vn_ts(1, 14),))
    rw.at(1, 23, 30)
    rw.tick()
    assert rw.notices(s.rid, "notice:slots_gone")
    assert post_times(app, s.rid, [vn_ts(3, 14)])[0] == 200
    rw.at(2, 7, 0, 1)
    assert rw.told(ticks(rw, rw.bot(), n=3)) == []


def test_the_count_held_overnight_is_the_count_at_seven(app, rw):
    rid, _, ids = rw.scene()
    rw.at(0, 23, 30)
    rw.tick()
    assert len(rw.notices(rid, "notice:proposals")) == 1
    rw.set_status(ids["a"], "rented")
    rw.at(1, 7, 0, 1)
    told = rw.told(ticks(rw, rw.bot(), n=3))
    assert len(told) == 1 and offer_homes(told[0]) == [4], told   # RENTERMSG2: n from the bold homes part


def test_two_moves_overnight_give_one_message_with_the_last_hour(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.tick()
    rw.at(0, 23, 0)
    assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(3, 14), source="bot")["ok"]
    rw.at(0, 23, 10)
    assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(3, 15), source="bot")["ok"]
    rw.at(1, 7, 0, 1)
    told = rw.told(ticks(rw, rw.bot(), n=3))
    assert len(told) == 1 and "15:00" in told[0] and "14:00" not in told[0], told


def test_a_move_then_a_cancel_overnight_gives_only_the_cancel(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.tick()
    rw.at(0, 23, 0)
    assert wc().reschedule_viewing(L, s.viewing_id, vn_ts(3, 14), source="bot")["ok"]
    rw.at(0, 23, 10)
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    rw.at(1, 7, 0, 1)
    told = rw.told(ticks(rw, rw.bot(), n=3))
    assert len(told) == 1 and says(told[0], "notice_viewing_cancelled", "vi"), told


def closed_after_booking(app, rw):
    return booked(app, rw, uids=(L,))


def closed_after_decline(app, rw):
    s = stage(app, rw, uids=(L,))
    assert decline(app, s.rid, L)[0] == 200
    return s


def closed_after_cancel(app, rw):
    s = booked(app, rw, uids=(L,))
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    return s


def closed_after_request_end(app, rw):
    s = stage(app, rw, uids=(L,))
    close(rw, s.rid)
    return s


@pytest.mark.parametrize("make", [closed_after_booking, closed_after_decline, closed_after_cancel,
                                  closed_after_request_end], ids=["booked", "declined", "cancelled", "closed"])
def test_the_pick_page_opened_again_offers_nothing_to_press(app, rw, phone, make):
    s = make(app, rw)
    p = phone(tg=L, token=BROKER_TOKEN)
    p.pick(s.rid, '[data-pick-state="closed"]')
    assert rt().get("pick_closed", "vi") in p.text("[data-pick-page]")
    assert p.main_button() is None
    assert p.visible(SECONDARY) == []


def test_the_pick_page_still_offers_both_buttons_while_waiting(app, rw, phone):
    """Control: green today."""
    s = stage(app, rw, uids=(L,))
    p = phone(tg=L, token=BROKER_TOKEN)
    p.pick(s.rid, '[data-pick-state="ready"]')
    assert p.main_button() and p.visible(SECONDARY)


@pytest.mark.parametrize("tail,body", [("/cancel", {}), ("/reschedule", {"scheduled_at": vn_ts(3, 15)})],
                         ids=["cancel", "reschedule"])
def test_viewing_writes_need_their_idempotency_key_again(app, rw, tail, body):
    s = booked(app, rw, uids=(L,), slots=FAR)
    url = f"/api/viewing/{s.viewing_id}{tail}"
    status, answer = app.call("POST", url, uid=L, token=BROKER_TOKEN, body=body, extra={"Idempotency-Key": ""})
    assert status == 400 and answer.get("error") == "idempotency_key_required", (status, answer)
    once = app.call("POST", url, uid=L, token=BROKER_TOKEN, body=body, extra={"Idempotency-Key": "k-1"})
    again = app.call("POST", url, uid=L, token=BROKER_TOKEN, body=body, extra={"Idempotency-Key": "k-1"})
    assert once == again and once[0] == 200
    assert len(rw.notices(s.rid, "notice:viewing_changed")) == 1


# ---- 13d: the renter cancels, changes her mind, and books the same broker again ------------------------------------

def cancelled_by_her(app, rw, uids=(L,), **kw):
    s = booked(app, rw, uids=uids, slots=FAR, **kw)
    rw.deliver()
    rw.tick()
    s.key = broker_key(page_of(app, s.rid), NAMES[L])
    assert renter_cancel(app, s.rid, s.key)[0] == 200
    rw.deliver()
    return s


def times_only(app, rid, slots=FAR):
    """The second send from the page: the contact is already saved."""
    return app.call("POST", SCHED + rid, uid=RENTER_TG, body={"slots": list(slots)})


def asked_again(app, rw, uids=(L,), **kw):
    s = cancelled_by_her(app, rw, uids=uids, **kw)
    status, body = times_only(app, s.rid)
    assert status == 200, (status, body)
    return s


def test_booking_the_same_broker_again_goes_the_whole_way(app, rw):
    s = asked_again(app, rw)
    intent = rw.intent(s.rid, L)
    assert (intent["status"], intent["slot_at"], intent["viewing_id"]) == ("pending", None, None)
    bot = rw.deliver(rw.bot())
    calls = [c for c in bot.calls if c["chat_id"] == L and c["method"] == "send_message"]
    assert len(calls) == 1 and calls[0]["text"].strip(), [c["text"] for c in calls]
    assert pick_messages(bot, L) and leaks(calls[0]["text"]) == []
    status, page = view(app, s.rid, L)
    assert status == 200 and leaks(page) == [] and slot_states(page)[FAR[1]] == "free"
    status, answer = confirm(app, s.rid, L, FAR[1])
    assert status == 200, (status, answer)
    assert len(rw.clients(L)) == 1, "no second client for the same person"
    live = [v for v in rw.viewings(L) if v["status"] == "scheduled"]
    assert len(live) == 1 and live[0]["id"] == rw.intent(s.rid, L)["viewing_id"]
    told = rw.told(ticks(rw, rw.bot()))
    # RENTERCOPY 07/12 (B4, Khanh duyệt): "Giờ xem đã đổi sang {at} (thay cho {old})" names the time, not the agent
    assert len(told) == 1 and "14:00" in told[0] and "09:00" in told[0], told


def test_booking_again_on_a_telegram_contact_makes_no_second_client(app, rw):
    s = asked_again(app, rw, channel="telegram", contact="@hoa_thue")
    rw.deliver()
    assert confirm(app, s.rid, L, FAR[1])[0] == 200
    assert len(rw.clients(L)) == 1


def test_a_new_number_reaches_the_broker_only_at_the_second_confirm(app, rw):
    s = cancelled_by_her(app, rw)
    fresh = "0977111222"
    assert post_times(app, s.rid, FAR, contact=fresh)[0] == 200
    assert fresh not in json.dumps([dict(c) for c in rw.clients(L)], ensure_ascii=False)
    assert fresh not in json.dumps(view(app, s.rid, L)[1], ensure_ascii=False)
    status, answer = confirm(app, s.rid, L, FAR[1])
    assert status == 200 and answer["contact"] == fresh, (status, answer)
    assert [c["phone"] for c in rw.clients(L)] == [fresh]


def test_a_broker_who_cancelled_is_not_asked_again(app, rw):
    """Control: green today."""
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.deliver()
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    assert times_only(app, s.rid)[0] == 200
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    assert pick_messages(rw.deliver(rw.bot()), L) == []


def test_a_broker_is_asked_again_only_once(app, rw):
    s = asked_again(app, rw)
    assert len(pick_messages(rw.deliver(rw.bot()), L)) == 1
    assert confirm(app, s.rid, L, FAR[1])[0] == 200
    assert renter_cancel(app, s.rid, s.key)[0] == 200
    cancels = rw.deliver(rw.bot())
    assert len(cancels.to(L)) == 1 and cancels.to(L)[0]["text"].strip(), "the second cancel still reaches him"
    status, body = times_only(app, s.rid)
    assert status == 200 and body.get("rebook_refused") == 1, (status, body)
    assert rw.intent(s.rid, L)["status"] == "cancelled"
    assert pick_messages(rw.deliver(rw.bot()), L) == []


def test_dropping_and_adding_back_counts_as_the_one_time(app, rw):
    s = stage(app, rw, slots=FAR)
    rw.deliver()
    page = page_of(app, s.rid)
    both = home_keys(page, T) + home_keys(page, L)
    for expected, refused in ((1, 0), (0, 1)):
        assert post_shortlist(app, s.rid, home_keys(page, T))[0] == 200
        assert post_shortlist(app, s.rid, both)[0] == 200
        status, body = post_times(app, s.rid, FAR)
        assert status == 200 and body.get("rebook_refused", 0) == refused, (status, body)
        assert len(pick_messages(rw.deliver(rw.bot()), L)) == expected


def test_the_page_says_when_a_broker_cannot_be_asked_again(app, rw, phone):
    s = asked_again(app, rw)
    assert confirm(app, s.rid, L, FAR[1])[0] == 200
    assert renter_cancel(app, s.rid, s.key)[0] == 200
    p = phone()
    p.schedule(s.rid, '[data-schedule-state="ready"]')
    p.tap(MAIN)
    p.wait('[data-schedule-error][role="alert"]')
    assert rt().get("schedule_rebook_limit", "vi") in p.text("[data-schedule-error]")


def test_a_broker_asked_again_is_reminded_again(app, rw):
    s = asked_again(app, rw)
    rw.deliver()
    rw.at(0, 21)
    rw.dispatch()
    bot = rw.deliver(rw.bot())
    assert len(pick_messages(bot, L)) == 1, "the 12 hour reminder of the new ask"
    assert rw.intent(s.rid, L)["reminded_at"] is not None


def test_a_decline_of_the_second_ask_is_told_to_the_renter(app, rw):
    s = asked_again(app, rw)
    assert decline(app, s.rid, L)[0] == 200
    told = rw.told(ticks(rw, rw.bot()))
    assert len(told) == 1 and says(told[0], "notice_declined", "vi"), told


def test_a_broker_asked_again_gets_no_not_chosen_message(app, rw):
    s = asked_again(app, rw, uids=(L, T))
    rw.match.close_request(s.mr, reason="expired")
    close(rw, s.rid)
    ids = [n["broker_id"] for n in rw.match.pending_close_notices()]
    assert L not in ids and T in ids, ids


# ---- 13d: the cancel to a broker is the one exception to quiet hours ----------------------------------------------

@pytest.mark.parametrize("way", [broker_cancel_by_renter, broker_close_by_renter], ids=["cancel", "close"])
def test_the_cancel_reaches_the_broker_at_half_past_eleven(app, rw, way):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.deliver()
    rw.at(0, 23, 30)
    way(app, rw, s)
    bot = rw.deliver(rw.bot())
    assert rw.clock.t < vn_ts(0, 23, 31)
    calls = bot.to(L)
    assert len(calls) == 1, [c["text"] for c in calls]
    parts = _cancel_parts(way)
    assert all(part in calls[0]["text"] for part in parts) and "09:00 06/11" in calls[0]["text"], calls[0]["text"]


def test_nothing_else_moves_at_half_past_eleven(app, rw):
    s = booked(app, rw, slots=FAR)
    rw.deliver()
    rw.tick()
    rw.at(0, 23, 30)
    assert renter_cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    rw.dispatch()
    night = rw.deliver(rw.bot())
    assert len(night.to(L)) == 1 and night.to(L)[0]["text"].strip()
    assert night.to(T) == [], "the reminder to the other broker waits"
    assert rw.told(ticks(rw, rw.bot())) == [], "the renter hears nothing at night"
    rw.at(1, 7, 0, 1)
    rw.dispatch()
    assert len(pick_messages(rw.deliver(rw.bot()), T)) == 1, "the reminder goes at seven"


def test_a_broker_cancel_at_night_reaches_the_renter_at_seven(app, rw):
    s = booked(app, rw, uids=(L,), slots=FAR)
    rw.deliver()
    rw.tick()
    rw.at(0, 23, 30)
    assert wc().close_viewing(L, s.viewing_id, "cancelled")["ok"]
    assert rw.told(ticks(rw, rw.bot())) == [], "the one exception is the message to the broker"
    rw.at(1, 7, 0, 1)
    told = rw.told(ticks(rw, rw.bot()))
    assert len(told) == 1 and "09:00 06/11" in told[0], told


# ---- 13d: booking again keeps what the broker wrote on the client row -------------------------------------------

BROKER_NUMBER, BROKER_NOTE = "0905123456", "Khách cần tầng thấp, có mèo"


def broker_edits_then_rebook(app, rw, edit, contact_again=None, **kw):
    """Booked, the broker edits the client row, the renter cancels and sends times again, the broker confirms."""
    s = booked(app, rw, uids=(L,), slots=FAR, **kw)
    rw.deliver()
    rw.tick()
    cid = rw.intent(s.rid, L)["client_id"]
    assert cid
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE clients SET " + edit + " WHERE id=?", (cid,))
        conn.commit()
    assert renter_cancel(app, s.rid, broker_key(page_of(app, s.rid), NAMES[L]))[0] == 200
    rw.deliver()
    if contact_again is None:
        status, body = times_only(app, s.rid)
    else:
        status, body = post_times(app, s.rid, FAR, kw.get("channel", "phone"), contact_again)
    assert status == 200, (status, body)
    rw.deliver()
    status, body = confirm(app, s.rid, L, FAR[1])
    assert status == 200, (status, body)
    rows = rw.clients(L)
    assert len(rows) == 1 and rows[0]["id"] == cid, "the same client row"
    return dict(rows[0])


def test_rebook_with_the_same_number_keeps_the_brokers_number_and_note(app, rw):
    row = broker_edits_then_rebook(app, rw, f"phone='{BROKER_NUMBER}', notes='{BROKER_NOTE}'")
    assert row["phone"] == BROKER_NUMBER, row["phone"]
    assert row["notes"] == BROKER_NOTE, row["notes"]


def test_rebook_with_a_new_number_takes_the_number_and_keeps_the_note(app, rw):
    """Control for the note on the phone channel; the number rule is the 13d D2 line."""
    fresh = "0977111222"
    row = broker_edits_then_rebook(app, rw, f"phone='{BROKER_NUMBER}', notes='{BROKER_NOTE}'", contact_again=fresh)
    assert row["phone"] == fresh
    assert row["notes"] == BROKER_NOTE, row["notes"]


def test_rebook_on_telegram_keeps_the_brokers_note(app, rw):
    row = broker_edits_then_rebook(app, rw, f"notes='{BROKER_NOTE}'", channel="telegram", contact="@hoa_thue")
    assert BROKER_NOTE in (row["notes"] or ""), row["notes"]
    assert (row["notes"] or "").count("@hoa_thue") == 1, row["notes"]


def test_rebook_on_telegram_with_a_new_account_adds_a_line(app, rw):
    row = broker_edits_then_rebook(app, rw, f"notes='{BROKER_NOTE}'", contact_again="@hoa_moi",
                                   channel="telegram", contact="@hoa_thue")
    notes = row["notes"] or ""
    assert BROKER_NOTE in notes and "@hoa_moi" in notes, notes


# ---- RENTNOTIFY: the broker changes a home the renter is looking at -------------------------------------------------
# Khanh 29/11 (RENTNOTIFY): a renter who has a home in his proposals or shortlist is told by the renter bot at once, EACH
# time the broker changes its price, its number of bedrooms or marks it rented. The message never shows the broker's
# name or phone. A closed request is not told. A home the renter pressed Skip on is not told. Quiet hours hold it until
# 07:00 like every other notice. Same rule as every notice above: five languages, none falls back to English.

LISTING_CHANGES = {
    "price": (lambda rw, lid: rw.db.update_listing_field(lid, "price_vnd", 13_500_000), 12_000_000, 13_500_000),
    "bedrooms": (lambda rw, lid: rw.db.update_listing_field(lid, "bedrooms", 3), 2, 3),
    "rented": (lambda rw, lid: rw.db.set_listing_status(lid, "rented"), None, None),
}


def listing_changed_words(change, lang):
    """The fixed parts of the approved text for one change, without its slots."""
    texts = rt()._LISTING_CHANGED.get(lang)
    assert texts and change in texts, f"listing_changed has no {lang} words for {change}"
    text = texts[change]
    if change == "bedrooms":
        # RENTNOTIFY4 (agreed 30/11): the scene's renter asked for 2 bedrooms, so 2 -> 3 no longer fits and she gets
        # the "bedrooms_miss" text (home moved to the end of the proposals), not the plain bedrooms text.
        text = rt()._LISTING_CHANGED_MORE[lang]["bedrooms_miss"]
    return [part.strip() for part in re.split(r"\{\w+\}", text) if part.strip()]


def listing_changed_calls(rw, bot, change, lang):
    return [c for c in rw.told_calls(bot) if all(w in c["text"] for w in listing_changed_words(change, lang))]


def scene_listing_changed(app, rw, lang, night, change="price"):
    """One home proposed to the renter (the proposals notice already delivered), then the broker changes it."""
    rw.at(0, 9)
    rid, _mr, lid = rw.one_home_request(lang=lang)
    rw.at(0, 10)
    ticks(rw, rw.bot())                     # the proposals notice leaves now, not together with this one
    day = go(rw, night, 0)
    LISTING_CHANGES[change][0](rw, lid)
    return rid, day, lid


@pytest.mark.parametrize("change", list(LISTING_CHANGES))
@pytest.mark.parametrize("lang", LANGS)
def test_a_changed_home_is_told_once_in_its_own_words_in_every_language(app, rw, lang, change):
    rid, _, _ = scene_listing_changed(app, rw, lang, False, change)
    bot = ticks(rw, rw.bot())
    assert len(rw.told(bot)) == 1, rw.told(bot)               # one save, one message
    hits = listing_changed_calls(rw, bot, change, lang)
    assert len(hits) == 1, rw.told(bot)
    text = hits[0]["text"]
    _, old, new = LISTING_CHANGES[change]
    if change == "price":
        assert rt().money(old / 1_000_000, lang) in text and rt().money(new / 1_000_000, lang) in text, text
    if change == "bedrooms":
        assert str(old) in text and str(new) in text, text
    assert NAMES[L] not in text and PHONES[L] not in text, text  # never the broker
    assert any("/offers/" + rid in u for u in urls(hits[0])), urls(hits[0])
    if lang != "en":                                           # no English fallback
        assert not all(w in text for w in listing_changed_words(change, "en")), text
    if lang != "vi":
        assert not VIETNAMESE.search(" ".join(labels(hits[0]))), labels(hits[0])


@pytest.mark.parametrize("change", list(LISTING_CHANGES))
def test_a_changed_home_waits_for_seven_like_every_notice(app, rw, change):
    _, day, _ = scene_listing_changed(app, rw, "vi", True, change)
    bot = ticks(rw, rw.bot(), n=3)
    rw.at(day + 1, 0, 30)
    rw.tick(bot)
    rw.at(day + 1, 6, 59, 30)
    rw.tick(bot)
    assert rw.told(bot) == []
    rw.at(day + 1, 7, 0, 1)
    ticks(rw, bot, n=3)
    assert len(listing_changed_calls(rw, bot, change, "vi")) == 1, rw.told(bot)


def test_every_price_change_is_told_even_back_to_the_old_price(app, rw):
    """Khanh 29/11 "every time": 12 -> 13.5 -> 12 -> 13.5 is three messages, the second with the price going back."""
    _rid, _, lid = scene_listing_changed(app, rw, "vi", False, "price")
    bot = ticks(rw, rw.bot())
    rw.db.update_listing_field(lid, "price_vnd", 12_000_000)
    ticks(rw, bot)
    rw.db.update_listing_field(lid, "price_vnd", 13_500_000)
    ticks(rw, bot)
    hits = listing_changed_calls(rw, bot, "price", "vi")
    assert len(hits) == 3, rw.told(bot)
    second = hits[1]["text"]
    assert second.index(rt().money(12, "vi")) < second.index(rt().money(13.5, "vi")), second


def test_rented_again_after_reopening_is_told_again(app, rw):
    _rid, _, lid = scene_listing_changed(app, rw, "vi", False, "rented")
    bot = ticks(rw, rw.bot())
    rw.db.set_listing_status(lid, "submitted")                 # the broker reopens it: no message for that
    ticks(rw, bot)
    assert len(rw.told(bot)) == 1, rw.told(bot)
    rw.db.set_listing_status(lid, "rented")
    ticks(rw, bot)
    assert len(listing_changed_calls(rw, bot, "rented", "vi")) == 2, rw.told(bot)


def test_another_field_of_the_home_tells_nothing(app, rw):
    """Only price, bedrooms and rented: another edit of the same home leaves no message."""
    rw.at(0, 9)
    _rid, _mr, lid = rw.one_home_request(lang="vi")
    rw.at(0, 10)
    ticks(rw, rw.bot())
    rw.db.update_listing_field(lid, "area_m2", 80)
    assert rw.told(ticks(rw, rw.bot())) == []


def test_a_closed_request_is_not_told_of_a_change(app, rw):
    rw.at(0, 9)
    rid, _mr, lid = rw.one_home_request(lang="vi")
    rw.at(0, 10)
    ticks(rw, rw.bot())
    close(rw, rid)
    for do, _old, _new in LISTING_CHANGES.values():
        do(rw, lid)
    bot = ticks(rw, rw.bot())
    assert [c for ch in LISTING_CHANGES for c in listing_changed_calls(rw, bot, ch, "vi")] == [], rw.told(bot)


def test_a_home_the_renter_skipped_is_not_told_of_a_change(app, rw):
    rw.at(0, 9)
    rid, _mr, lid = rw.one_home_request(lang="vi")
    rw.at(0, 10)
    ticks(rw, rw.bot())
    key = page_of(app, rid)["homes"][0]["key"]
    assert app.call("POST", "/api/renter/offers/" + rid + "/skip", uid=RENTER_TG, body={"key": key})[0] == 200
    for do, _old, _new in LISTING_CHANGES.values():
        do(rw, lid)
    bot = ticks(rw, rw.bot())
    assert [c for ch in LISTING_CHANGES for c in listing_changed_calls(rw, bot, ch, "vi")] == [], rw.told(bot)

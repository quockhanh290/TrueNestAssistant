"""CB3 spec section 4 and 3: the sender to renters, its retries, and the old queue rows it must not touch."""
import inspect
import pathlib

import pytest

from cb3_harness import (HOUR, LANGS, OTHER_TG, RENTER_TG, ROOT, T0, app, need, prod, rw)


@pytest.fixture(autouse=True)
def stock_has_a_home(rw):
    """KHOINVITE 09/12 (0d47262c): notice:no_offer (now the stock suggestion, at RENTER_NO_OFFER_INVITE_MINUTES = 30)
    is planned only when the stock has a home for the request. These scenes test the sender, so the stock is taken as
    non-empty; the real stock and the milestones have their own scenes in tests/acceptance/kho/test_kho_invite.py."""
    from renter import renter_stock
    rw.mp.setattr(renter_stock, "has_stock", lambda row: True)


def due(rw, *tgs):
    """Requests with no offer, two hours old: the plain 'no offer yet' message is due for each."""
    rids = [rw.request(tg=tg) for tg in tgs]
    rw.clock.advance(hours=2)
    rw.plan()
    assert len(rw.notices()) == len(tgs), "harness: one due row per request"
    return rids


def errors():
    from telegram.error import Forbidden, NetworkError, RetryAfter, TimedOut
    return Forbidden, NetworkError, RetryAfter, TimedOut


# ---- schema ----------------------------------------------------------------------------------------------------

def test_the_new_tables_and_columns_exist_and_migrate_runs_twice(rw):
    for table, cols in {
        "renter_shortlist": {"request_id", "broker_id", "listing_id", "created_at"},
        "renter_availability": {"request_id", "slot_at"},
        "renter_contact_share": {"renter_telegram_id", "phone", "created_at"},
        "renter_notice_log": {"request_id", "kind", "ref", "created_at"},
        "renter_requests": {"contact_channel", "phone_verified", "availability_sent_at"},
        "renter_contact_intents": {"listing_count", "notified_at", "reminded_at", "renter_told_at", "slot_at",
                                   "viewing_id", "updated_at"},
        "renter_message_queue": {"attempts", "next_try_at", "failed_at"},
    }.items():
        rw.table(table)
        assert cols <= rw.columns(table), (table, cols - rw.columns(table))
    rw.renter.migrate(rw.path)
    rw.renter.migrate(rw.path)


def test_an_old_database_keeps_its_rows_after_migrate(rw):
    rid = rw.request(bridge=False)
    before = [r["id"] for r in rw.q("SELECT id FROM renter_message_queue")]
    assert before
    rw.renter.migrate(rw.path)
    row = rw.q("SELECT * FROM renter_message_queue WHERE id=?", before[0])[0]
    assert row["request_id"] == rid and row.get("attempts") == 0 and row["sent_at"] is None


# ---- the trap: renter_request_created belongs to dispatch_once ---------------------------------------------------

def test_the_old_row_is_not_sent_to_the_renter_and_stays_unsent(rw):
    rid = rw.request(bridge=False)
    old = rw.q("SELECT * FROM renter_message_queue WHERE request_id=? AND kind='renter_request_created'", rid)
    assert len(old) == 1
    bot = rw.tick()
    assert rw.told_calls(bot) == [], "the sale bot sent a row that is not a notice"
    after = rw.q("SELECT * FROM renter_message_queue WHERE id=?", old[0]["id"])[0]
    assert after["sent_at"] is None and after.get("attempts") == 0


def test_dispatch_once_still_bridges_after_a_tick(rw):
    rid = rw.request(bridge=False)
    rw.tick()
    assert rw.rr(rid)["match_request_ids"] == []
    rw.dispatch()
    assert rw.rr(rid)["match_request_ids"], "the request was not bridged"
    assert not rw.q("SELECT 1 FROM renter_message_queue WHERE request_id=? AND kind='renter_request_created'"
                    " AND sent_at IS NULL", rid)


def test_another_kind_without_the_prefix_is_left_alone_too(rw):
    rid = rw.request(bridge=False)
    rw.renter.queue_message(RENTER_TG, "something_else", {"request_id": rid}, request_id=rid)
    assert rw.told_calls(rw.tick()) == []


def test_the_broker_bot_never_messages_a_renter(rw):
    due(rw, RENTER_TG)
    bot = rw.bot()
    rw.dispatch(bot)
    rw.deliver(bot)
    assert rw.told_calls(bot) == []
    assert rw.notices()[0]["sent_at"] is None


def test_the_job_is_registered_on_the_sale_bot_only():
    sale = pathlib.Path(ROOT, "renter_bot.py").read_text("utf-8") + pathlib.Path(ROOT, "renter/feat_renter.py").read_text("utf-8")
    assert "renter_tick" in sale and "run_repeating" in sale
    assert "renter_tick" not in pathlib.Path(ROOT, "bot.py").read_text("utf-8")


# ---- plan is pure ------------------------------------------------------------------------------------------------

def test_plan_has_the_agreed_shape_and_never_imports_telegram():
    plan = need("renter.renter_notify", "plan")
    assert list(inspect.signature(plan).parameters)[:2] == ["now", "path"]
    assert "telegram" not in inspect.getsource(prod("renter.renter_notify")).lower().replace("renter_telegram_id", "")


def test_plan_decides_from_the_time_it_is_given_not_from_a_clock(rw):
    rid = rw.request()
    rw.plan(T0 + 30 * 60 - 1)                      # the world clock says T0 here (milestone 1 = 30 min, KHOINVITE)
    assert rw.notices(rid) == []
    rw.plan(T0 + 30 * 60)
    assert len(rw.notices(rid)) == 1, "the clock of the world was read instead of now"


def test_plan_ignores_a_late_world_clock(rw):
    rid = rw.request()
    rw.clock.advance(hours=5)
    rw.plan(T0 + 20 * 60)                          # before milestone 1 (30 min since KHOINVITE; was 2 h)
    assert rw.notices(rid) == []


# ---- delivery ----------------------------------------------------------------------------------------------------

def test_a_due_row_is_sent_once_and_stamped(rw):
    due(rw, RENTER_TG)
    bot = rw.tick()
    assert len(rw.told(bot)) == 1
    row = rw.notices()[0]
    assert row["sent_at"] == rw.clock.t and row["failed_at"] is None
    rw.clock.advance(60)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1


def test_retry_after_waits_as_told_and_costs_no_attempt(rw):
    _, _, RetryAfter, _ = errors()
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = RetryAfter(30)
    start = rw.clock.t
    rw.tick(bot)
    row = rw.notices()[0]
    assert row["sent_at"] is None and row["failed_at"] is None and row["attempts"] == 0
    assert start + 30 <= row["next_try_at"] <= start + 40, row["next_try_at"] - start
    bot.fail_for.clear()
    rw.clock.t = start + 29
    rw.tick(bot)
    assert len(bot.attempts) == 1, "it did not wait"
    rw.clock.t = row["next_try_at"]
    rw.tick(bot)
    assert len(bot.delivered) == 1 and rw.notices()[0]["attempts"] == 0


def test_repeated_retry_after_never_gives_up(rw):
    _, _, RetryAfter, _ = errors()
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = RetryAfter(1)
    for _ in range(8):
        rw.tick(bot)
        rw.clock.advance(2)
    row = rw.notices()[0]
    assert len(bot.attempts) == 8 and row["attempts"] == 0 and row["failed_at"] is None


@pytest.mark.parametrize("name", ["NetworkError", "TimedOut"])
def test_a_transient_network_error_backs_off_and_never_fails(rw, name):
    """TGOUT-A (20/11, d2bfebf1): a passing network fault costs none of the five attempts; it waits 30..300 s, forever."""
    Forbidden, NetworkError, RetryAfter, TimedOut = errors()
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = NetworkError("down") if name == "NetworkError" else TimedOut()
    gaps = []
    for n in range(1, 9):                          # well past five
        rw.tick(bot)
        row = rw.notices()[0]
        assert len(bot.attempts) == n, "the row was not tried again when due"
        assert row["attempts"] == 0, f"a transient fault used up an attempt on try {n}"
        assert row["transient_attempts"] == n
        assert row["failed_at"] is None and row["sent_at"] is None, f"the row ended on try {n}"
        gaps.append(row["next_try_at"] - rw.clock.t)
        rw.clock.t = row["next_try_at"]
    assert gaps == [30, 60, 120, 240, 300, 300, 300, 300], f"wrong backing off: {gaps}"
    bot.fail_for.clear()
    rw.tick(bot)
    assert len(bot.delivered) == 1 and rw.notices()[0]["sent_at"] is not None, "still pending, so it must go out"


def test_a_non_transient_error_backs_off_and_stops_after_five(rw):
    """BadRequest is a real Telegram answer (tg_retry.is_transient is False): five attempts, then failed_at."""
    from telegram.error import BadRequest
    from tgkit import tg_retry
    err = BadRequest("chat not found")
    assert not tg_retry.is_transient(err), "harness: this case needs a non-transient error"
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = err
    gaps = []
    for attempt in range(1, 6):
        rw.tick(bot)
        row = rw.notices()[0]
        assert row["attempts"] == attempt and row["sent_at"] is None
        assert row["transient_attempts"] == 0
        if attempt < 5:
            assert row["failed_at"] is None and row["next_try_at"] > rw.clock.t
            gaps.append(row["next_try_at"] - rw.clock.t)
            rw.clock.t = row["next_try_at"]
    assert row["failed_at"] is not None, "five failures must end the row"
    assert gaps == sorted(gaps) and gaps[0] < gaps[-1], f"no backing off: {gaps}"
    rw.clock.advance(days=1)
    rw.tick(bot)
    assert len(bot.attempts) == 5


def test_a_network_error_then_success_delivers_once(rw):
    _, NetworkError, _, _ = errors()
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = NetworkError("down")
    rw.tick(bot)
    bot.fail_for.clear()
    rw.clock.t = rw.notices()[0]["next_try_at"]
    rw.tick(bot)
    assert len(bot.delivered) == 1 and rw.notices()[0]["sent_at"] is not None


def test_forbidden_stops_at_once(rw):
    Forbidden, *_ = errors()
    due(rw, RENTER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = Forbidden("blocked")
    rw.tick(bot)
    assert rw.notices()[0]["failed_at"] is not None and rw.notices()[0]["sent_at"] is None
    rw.clock.advance(days=2)
    rw.tick(bot)
    assert len(bot.attempts) == 1


@pytest.mark.parametrize("name", ["Forbidden", "NetworkError", "RetryAfter"])
def test_a_failing_row_does_not_block_the_next_one(rw, name):
    Forbidden, NetworkError, RetryAfter, _ = errors()
    due(rw, RENTER_TG, OTHER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = {"Forbidden": Forbidden("x"), "NetworkError": NetworkError("x"), "RetryAfter": RetryAfter(30)}[name]
    rw.tick(bot)
    assert [c for c, _ in bot.delivered] == [OTHER_TG], "the row after the failing one was not sent in the same tick"


def test_a_plain_exception_does_not_stop_the_job(rw):
    due(rw, RENTER_TG, OTHER_TG)
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = ValueError("bad row")
    rw.tick(bot)
    assert [c for c, _ in bot.delivered] == [OTHER_TG]


def test_a_row_of_a_closed_request_is_not_sent(rw):
    rid = rw.at(0, 20) and rw.request()
    rw.at(0, 22, 30)
    rw.plan()
    assert len(rw.notices(rid)) == 1
    assert rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"
    rw.at(1, 7)
    assert rw.told(rw.tick()) == []


def test_each_language_gets_its_own_words(rw):
    tgs = [9300001 + i for i in range(len(LANGS))]
    rids = {tg: rw.request(tg=tg, lang=lang) for tg, lang in zip(tgs, LANGS)}
    assert len(rids) == 5
    rw.clock.advance(hours=2)
    bot = rw.tick()
    bodies, labels = [], []
    for tg in tgs:
        calls = rw.told_calls(bot, tg)
        assert len(calls) == 1
        bodies.append(calls[0]["text"])
        labels.append(calls[0]["kw"]["reply_markup"].inline_keyboard[0][0].text)
    assert all(b.strip() and "{" not in b for b in bodies)
    assert len(set(bodies)) == 5 and len(set(labels)) == 5, "a language fell back to another one"


def test_the_application_really_schedules_the_tick_every_thirty_seconds():
    """Behaviour, not source text: the built bot holds a repeating job that runs renter_tick."""
    app = prod("renter.feat_renter").build_application("123456:TESTTOKEN")
    jobs = [j for j in app.job_queue.jobs() if getattr(j.callback, "__name__", "") == "renter_tick"]
    assert len(jobs) == 1 and jobs[0].trigger.interval.total_seconds() == 30

"""DEAL30 rules D8-D9: after the broker reports closed/closing, the renter gets ONE neutral question that never says
what the broker said; quiet hours 23:00-06:00 (KHOINVITE 09/12) and 3 hours since the last message; the answer only goes to the renter's
record. ACCEPTANCE FILE: do not edit (R21). Owner decision 07/11 point 8 + CB3 cadence.

Measured on 0ab7a90: renter_notify.py:17 quiet_until, :340 outbox_batch (notice:% rows, next_try_at), :235 ENDED_KINDS.
"""
import json
import sqlite3
import uuid
from contextlib import closing

from core import config
import db
from deal30_harness import (OWNER, RENTER_NAME, RENTER_TG, at, fee_on, h, need, prod, record,  # noqa: F401
                            renter_rows, set_clock, truenest_renter)

LANGS = ("en", "vi", "ru", "zh", "ko")
KIND = "notice:deal_check"
# words that would tell the renter what the broker said (point 8: "không nêu lời môi giới")
LEAK_EN = ("broker", "agent", "closed", "confirm", "said", "report")
LEAK_VI = ("môi giới", "chốt", "báo", "xác nhận")
LEAK_OTHER = {"ru": ("брокер", "агент", "риелтор", "подтверд", "сказал"),
              "zh": ("经纪", "中介", "确认", "成交"),
              "ko": ("중개", "브로커", "에이전트", "말했")}


def _report_closed(h, tn, lid, outcome="closed"):
    dout = prod("db.deal_outcome")
    need("db.deal_outcome", "record_happened")(OWNER, tn["viewing_id"], True, "bot")
    need("db.deal_outcome", "record_listing_outcome")(OWNER, tn["viewing_id"], lid, outcome, "bot")
    return dout


def _due(h, now):
    set_clock(h, now)
    return need("renter.renter_notify", "outbox_batch")(now.timestamp())


def _due_kinds(h, now):
    batch = _due(h, now)
    return [item["row"]["kind"] for item in batch]


def test_question_is_neutral_in_all_languages():
    rt = prod("renter.renter_text")
    for kind in ("deal_check_ask", "deal_check_deposited", "deal_check_negotiating", "deal_check_not_renting",
                 "deal_check_thanks"):
        assert kind in rt.KINDS, f"renter_text kind {kind} missing"
    for lang in LANGS:
        ask = rt.get("deal_check_ask", lang, home="Toà Neutral 7")
        assert "Toà Neutral 7" in ask, (lang, ask)
        low = ask.lower()
        assert not [w for w in LEAK_EN if w in low], (lang, ask)
        if lang == "vi":
            assert not [w for w in LEAK_VI if w in low], ask
        assert not [w for w in LEAK_OTHER.get(lang, ()) if w in low], (lang, ask)
        answers = [rt.get(k, lang) for k in ("deal_check_deposited", "deal_check_negotiating",
                                              "deal_check_not_renting")]
        assert all(a.strip() for a in answers) and len(set(answers)) == 3, (lang, answers)


def test_closed_report_queues_one_question_with_no_broker_words(h):
    lid = h.listing(building_name="Toà Hỏi Khách")
    tn = truenest_renter(h, [lid])
    _report_closed(h, tn, lid)
    rows = renter_rows(KIND)
    assert len(rows) == 1 and rows[0]["renter_telegram_id"] == RENTER_TG, rows
    payload = json.loads(rows[0]["payload"] or "{}")
    assert payload.get("listing_id") == lid, payload
    broker = db.get_broker(OWNER)
    shown = json.dumps(payload, ensure_ascii=False)
    for secret in (broker.get("display_name"), broker.get("name"), "0905123456"):
        assert not secret or secret not in shown, f"broker detail {secret!r} in the renter payload"


def test_deal_check_waits_for_quiet_hours_and_three_hours(h):
    """One fake clock: the broker reports at 23:10, the renter is asked from 06:00; then the 3 hour gap."""
    lid1, lid2 = h.listing(building_name="Toà Đêm"), h.listing(building_name="Toà Ba Giờ")
    tn1 = truenest_renter(h, [lid1])
    set_clock(h, at(23, 10))
    _report_closed(h, tn1, lid1)
    assert KIND not in _due_kinds(h, at(23, 30)), "23:00-06:00 is quiet"
    assert KIND not in _due_kinds(h, at(5, 55, plus_days=1)), "still quiet at 05:55"
    assert KIND in _due_kinds(h, at(6, 5, plus_days=1))

    tn2 = truenest_renter(h, [lid2], tg=88007010, name="Vy Renter")
    sent = at(12, 0, plus_days=2).timestamp()
    with closing(sqlite3.connect(config.DB_PATH)) as conn:     # a message SENT to this renter at 12:00
        conn.execute("INSERT INTO renter_message_queue (id, renter_telegram_id, request_id, kind, payload,"
                     " created_at, sent_at, next_try_at) VALUES (?,?,?,?,?,?,?,?)",
                     ("rmq:" + uuid.uuid4().hex[:12], 88007010, tn2["request_id"], "notice:booked", "{}",
                      sent, sent, sent))
        conn.commit()
    set_clock(h, at(12, 30, plus_days=2))
    _report_closed(h, tn2, lid2, outcome="closing")
    mine = lambda batch: [i for i in batch if i["row"]["kind"] == KIND  # noqa: E731
                          and i["row"]["request_id"] == tn2["request_id"]]
    assert not mine(_due(h, at(13, 0, plus_days=2)))
    assert not mine(_due(h, at(14, 59, plus_days=2))), "3 hours after 12:00 is 15:00"
    assert mine(_due(h, at(15, 1, plus_days=2)))


def test_other_outcomes_do_not_ask_the_renter(h):
    """D8: considering, dropped, a no-show and happened = False never queue the renter question."""
    lids = [h.listing(building_name=f"Toà Không Hỏi {i}") for i in range(2)]
    tn = truenest_renter(h, lids)
    need("db.deal_outcome", "record_happened")(OWNER, tn["viewing_id"], True, "bot")
    need("db.deal_outcome", "record_listing_outcome")(OWNER, tn["viewing_id"], lids[0], "considering", "bot")
    need("db.deal_outcome", "record_listing_outcome")(OWNER, tn["viewing_id"], lids[1], "dropped", "webapp")
    no_show = truenest_renter(h, [h.listing(building_name="Toà Vắng")], tg=88007011, name="Phuc Renter")
    need("db.deal_outcome", "record_happened")(OWNER, no_show["viewing_id"], False, "bot")
    tapped = truenest_renter(h, [h.listing(building_name="Toà Bấm Vắng")], tg=88007012, name="Thu Renter")
    h.tap(OWNER, "vw:noshow:y:" + tapped["viewing_id"])        # the bot no-show confirm (feat_viewings.py:701)
    assert renter_rows(KIND) == []
    assert need("db.deal_outcome", "listing_outcomes")(tn["viewing_id"]) == {lids[0]: "considering",
                                                                            lids[1]: "dropped"}


def test_renter_is_asked_once_and_the_answer_never_changes_the_deal(h):
    lid = h.listing(building_name="Toà Một Lần")
    tn = truenest_renter(h, [lid])
    fee_on()
    _report_closed(h, tn, lid)
    _report_closed(h, tn, lid, outcome="closing")              # broker changes the answer: no second question
    assert len(renter_rows(KIND)) == 1
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    need("renter.renter_deal_check", "record_answer")(RENTER_TG, tn["request_id"], lid, "not_renting")
    assert need("renter.renter_deal_check", "answers")(tn["request_id"]) == {lid: "not_renting"}
    after = db.get_deal(deal["id"])
    assert (after.get("source"), int(after.get("fee_vnd") or 0)) == ("truenest", 3_000_000), after
    assert db.has_unpaid_debt(OWNER) is True
    # another renter cannot answer for this request
    try:
        need("renter.renter_deal_check", "record_answer")(88009999, tn["request_id"], lid, "deposited")
    except (LookupError, PermissionError, ValueError):
        pass
    assert need("renter.renter_deal_check", "answers")(tn["request_id"]) == {lid: "not_renting"}

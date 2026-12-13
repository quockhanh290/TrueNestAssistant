"""FEERENEW 13/12 (Khanh duyet 13/12): lease renewal of a TrueNest rent deal.

~7 days before the lease ends the renter is asked «ở tiếp?»; «Ở tiếp» asks the deal's broker the renewal months; the
months make a new deal (renewal_of) charged on those months like a new deal (Điều khoản 2.1), outside the 90-day window
too. «Khách không gia hạn» after «Ở tiếp» leaves a mismatch for the admin."""
import asyncio
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import types
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_renewal, deal_source, gate, vntime  # noqa: E402
from deal30_harness import (ADMIN, BANK, OTHER, OWNER, RENTER_TG, fee_on, h, record, setting,  # noqa: E402,F401
                            truenest_renter)
from gb_harness import FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402

M = 1_000_000
STRANGER = 88007999


@pytest.fixture
def tn(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toà Mới", price_vnd=10 * M)
    renter = truenest_renter(h, [lid])
    renter["listing_id"] = lid
    return renter


def _deal(h, tn, **kw):
    _result, deal = record(h, client_id=tn["client_id"], listing_id=tn["listing_id"], commission_vnd=None, **kw)
    assert deal["source"] == "truenest" and deal["fee_full_months"] == 12, deal
    return deal


def _rows(kind=deal_renewal.KIND):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM renter_message_queue WHERE kind=? ORDER BY created_at",
                                              (kind,))]


def _ts(y, m, d, hour=9):
    return vntime.to_ts(dt.datetime(y, m, d, hour, 0))


def _ask(h, deal):
    """Move the clock to the question, return (row, request, text, markup) of the renter notice."""
    from renter import feat_renter_outbox, renter_notify
    row = [r for r in _rows() if json.loads(r["payload"])["deal_id"] == deal["id"]][0]
    h.clock.set(row["next_try_at"])
    due = [d for d in renter_notify.outbox_batch(row["next_try_at"]) if d["row"]["kind"] == deal_renewal.KIND]
    assert len(due) == 1, due
    text, markup = feat_renter_outbox._content(due[0]["row"], due[0]["request"])
    return due[0]["row"], due[0]["request"], text, markup


def _renter_tap(h, uid, data, markup=None):
    from renter import feat_renter
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid), text="q")
    msg.reply_markup = markup
    q = FakeQuery(h, data, FakeUser(uid), msg)
    cursor = len(h.outbox)
    asyncio.run(feat_renter._dispatch_callback(FakeUpdate(callback_query=q), h.ctx(uid)))
    return q, h.outbox[cursor:]


def _cbs(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def _labels(entries):
    return [b.text for e in entries for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]


def _texts(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def _renewals(of):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM deals WHERE renewal_of=?", (of,))]
    return [db.get_deal(i) for i in ids]


def _stay_and_ask_broker(h, deal):
    _row, _req, _text, markup = _ask(h, deal)
    stay = [c for c in _cbs(markup) if c.endswith(":s")][0]
    _renter_tap(h, RENTER_TG, stay, markup)
    return h.flush_outbox()


def _hex(deal):
    return deal["id"].split(":", 1)[1]


# ---------------------------------------------------------------- schedule

def test_question_queued_7_days_before_end_without_move_in_lease_blank_is_12(h, tn):
    deal = _deal(h, tn)                                  # closed today 10/11/2026, no lease months -> 12
    rows = _rows()
    assert len(rows) == 1 and rows[0]["next_try_at"] == _ts(2027, 11, 3)
    assert json.loads(rows[0]["payload"]) == {"deal_id": deal["id"], "listing_id": tn["listing_id"],
                                              "ends": "2027-11-10"}


def test_question_follows_move_in_and_lease_months(h, tn):
    _deal(h, tn, move_in_date="2026-12-01", lease_months=6)
    assert [r["next_try_at"] for r in _rows()] == [_ts(2027, 5, 25)]


def test_editing_the_deal_moves_the_unsent_question(h, tn):
    deal = _deal(h, tn, lease_months=6)
    assert [r["next_try_at"] for r in _rows()] == [_ts(2027, 5, 3)]
    db.deals.update_deal(deal["id"], OWNER, OWNER, "bot", lease_months=24, move_in_date="2026-11-20")
    rows = _rows()
    assert len(rows) == 1 and rows[0]["next_try_at"] == _ts(2028, 11, 13)
    assert json.loads(rows[0]["payload"])["ends"] == "2028-11-20"


def test_own_client_deal_is_not_asked(h, tn):
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    record(h, client_id=cid, listing_id=None, commission_vnd=None)
    assert _rows() == []


# ---------------------------------------------------------------- renter

def test_renter_question_text_and_stranger_cannot_answer(h, tn):
    from renter import renter_text
    deal = _deal(h, tn)
    _row, _req, text, markup = _ask(h, deal)
    date = renter_text.day_text(dt.date(2027, 11, 10), "en")
    assert text == f"Your lease for {deal_renewal.home_label(tn['listing_id'])} ends soon (around {date}). Will you stay on?", text
    assert [b.text for row in markup.inline_keyboard for b in row] == ["🏠 Staying on", "Not staying"]
    stay = [c for c in _cbs(markup) if c.endswith(":s")][0]
    _renter_tap(h, STRANGER, stay, markup)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM deal_renewals").fetchone()[0] == 0
    assert h.outbox_rows(deal_renewal.NTYPE) == []
    _q, out = _renter_tap(h, RENTER_TG, stay, markup)
    assert "Thanks, noted." in _texts(out) and "Staying on" in _texts(out)


def test_vietnamese_renter_text(h, tn):
    from renter import renter_text
    assert renter_text.get("renew_ask", "vi", home="Toà Mới", date="10/11") == \
        "Hợp đồng thuê căn Toà Mới của bạn sắp hết hạn (khoảng 10/11). Bạn có ở tiếp không?"
    assert (renter_text.get("renew_stay", "vi"), renter_text.get("renew_leave", "vi")) == ("🏠 Ở tiếp", "Không ở tiếp")
    assert renter_text.get("deal_check_thanks", "vi") == "Cảm ơn bạn, mình đã ghi lại."
    for lang in ("ru", "zh", "ko"):
        assert "{home}" not in renter_text.get("renew_ask", lang, home="X", date="1") and \
            renter_text.get("renew_ask", lang, home="X", date="1") != renter_text.get("renew_ask", "en", home="X", date="1")


def test_not_staying_does_not_ask_the_broker(h, tn):
    deal = _deal(h, tn)
    _row, _req, _text, markup = _ask(h, deal)
    leave = [c for c in _cbs(markup) if c.endswith(":l")][0]
    _renter_tap(h, RENTER_TG, leave, markup)
    assert h.outbox_rows(deal_renewal.NTYPE) == []


# ---------------------------------------------------------------- broker

def test_staying_on_asks_the_broker_with_month_buttons(h, tn):
    deal = _deal(h, tn)
    out = _stay_and_ask_broker(h, deal)
    msgs = [e for e in out if e.get("chat_id") == OWNER and e.get("markup")
            and any(c.startswith("rnw:") for c in _cbs(e["markup"]))]
    assert len(msgs) == 1, out
    home = deal_renewal.home_label(tn["listing_id"])
    assert msgs[0]["text"] == (f"🔁 Khách Hoa Renter báo sẽ ở tiếp căn {home}. Gia hạn bao nhiêu tháng ạ? "
                               "Chọn nhanh hoặc gõ số tháng.")
    assert _labels(msgs) == ["3 tháng", "6 tháng", "12 tháng", "24 tháng", "Khách không gia hạn"]
    hexid = _hex(deal)
    assert _cbs(msgs[0]["markup"]) == [f"rnw:{hexid}:{n}" for n in (3, 6, 12, 24)] + [f"rnw:{hexid}:x"]
    # answering "stay" again never queues a second broker question
    deal_renewal.record_renter_answer(RENTER_TG, deal["id"], "stay")
    assert len(h.outbox_rows(deal_renewal.NTYPE)) == 1


def test_six_months_makes_a_renewal_deal_charged_by_months_after_90_days(h, tn):
    deal = _deal(h, tn)
    status_before = db.get_listing(tn["listing_id"])["status"]
    _stay_and_ask_broker(h, deal)
    assert deal_source.truenest_link(OWNER, tn["client_id"], tn["listing_id"]) is None    # a year later: window over
    out = h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    renewals = _renewals(deal["id"])
    assert len(renewals) == 1
    new = renewals[0]
    assert (new["lease_months"], new["source"], new["fee_reason"], new["fee_basis"]) == (6, "truenest", "charged", "rent")
    assert new["fee_vnd"] == 1_200_000                   # 10 tr x 6/12 x 25% = 1.250.000 -> down 1.200.000
    assert new["fee_full_months"] == 12 and new["fee_base_vnd"] == 10 * M and new["fee_base_source"] == "listing"
    assert (new["client_id"], new["listing_id"], new["renter_request_id"]) == \
        (deal["client_id"], deal["listing_id"], deal["renter_request_id"])
    assert new["move_in_date"] == "2027-11-10"
    assert "Đã ghi gia hạn 6 tháng cho khách Hoa Renter." in _texts(out)
    assert BANK in _texts(out)                           # the payment message of a recorded deal
    assert db.get_listing(tn["listing_id"])["status"] == status_before
    # the renewal deal asks again before ITS end: 10/11/2027 + 6 months = 10/05/2028
    nxt = [r for r in _rows() if json.loads(r["payload"])["deal_id"] == new["id"]]
    assert len(nxt) == 1 and nxt[0]["next_try_at"] == _ts(2028, 5, 3)


def test_double_tap_and_typed_after_make_one_renewal(h, tn):
    deal = _deal(h, tn)
    _stay_and_ask_broker(h, deal)
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    second = h.tap(OWNER, f"rnw:{_hex(deal)}:12")
    assert len(_renewals(deal["id"])) == 1 and _renewals(deal["id"])[0]["lease_months"] == 6
    assert "Đã ghi gia hạn" not in _texts(second)


def test_typed_months_record_the_renewal(h, tn):
    deal = _deal(h, tn)
    h.ctx(0).application = types.SimpleNamespace(user_data={OWNER: h.ctx(OWNER).user_data})
    _stay_and_ask_broker(h, deal)
    assert h.ctx(OWNER).user_data["adding_deal"] == {"step": "renew", "deal_id": deal["id"]}
    out = h.text(OWNER, "9")
    new = _renewals(deal["id"])
    assert len(new) == 1 and new[0]["lease_months"] == 9 and new[0]["fee_vnd"] == 1_800_000   # 1.875.000 -> down
    assert "Đã ghi gia hạn 9 tháng cho khách Hoa Renter." in _texts(out)
    assert "adding_deal" not in h.ctx(OWNER).user_data


def test_trial_mode_keeps_a_shadow_fee(h, tn):
    deal = _deal(h, tn)
    _stay_and_ask_broker(h, deal)
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    out = h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    new = _renewals(deal["id"])[0]
    assert (new["fee_reason"], new["fee_vnd"], new["fee_shadow_vnd"]) == ("pilot", 0, 1_200_000)
    assert BANK not in _texts(out)


def test_fee_switch_off_charges_nothing(h, tn):
    deal = _deal(h, tn)
    _stay_and_ask_broker(h, deal)
    setting("TRUENEST_FEE_ENABLED", False)
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    new = _renewals(deal["id"])[0]
    assert (new["fee_reason"], new["fee_vnd"], new["fee_shadow_vnd"]) == ("switch_off", 0, 0)


def test_not_renewing_after_staying_on_is_flagged(h, tn):
    deal = _deal(h, tn)
    _stay_and_ask_broker(h, deal)
    h.tap(OWNER, f"rnw:{_hex(deal)}:x")
    assert _renewals(deal["id"]) == []
    flagged = deal_renewal.mismatches()
    assert [r["deal_id"] for r in flagged] == [deal["id"]]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        kinds = [r[0] for r in conn.execute("SELECT kind FROM pair_events WHERE request_id=?",
                                            (tn["request_id"],))]
    assert "renewal_mismatch" in kinds and "renewal_answered" in kinds
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")                  # a later tap does not turn it into a renewal
    assert _renewals(deal["id"]) == []


def test_another_broker_cannot_answer(h, tn):
    deal = _deal(h, tn)
    _stay_and_ask_broker(h, deal)
    h.tap(OTHER, f"rnw:{_hex(deal)}:6")
    assert h.last_query.answers[-1]["show_alert"] is True
    h.tap(OTHER, f"rnw:{_hex(deal)}:x")
    assert _renewals(deal["id"]) == [] and deal_renewal.mismatches() == []


def test_english_broker(h, tn):
    deal = _deal(h, tn)
    db.core.set_broker_ui_lang(OWNER, "en")
    out = _stay_and_ask_broker(h, deal)
    msg = [e for e in out if e.get("chat_id") == OWNER and e.get("markup")][0]
    home = deal_renewal.home_label(tn["listing_id"])
    assert msg["text"] == (f"🔁 Hoa Renter says they will stay on at {home}. How many months is the renewal? "
                           "Tap one or type the number of months.")
    assert _labels([msg]) == ["3 months", "6 months", "12 months", "24 months", "Client is not renewing"]
    done = h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    assert "Renewal of 6 months recorded for Hoa Renter." in _texts(done)

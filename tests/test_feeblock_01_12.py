"""FEEBLOCK (Khanh 01/12/2026) product tests added by the coder, on top of tests/acceptance/feeblock/.

Covers what the acceptance files do not: every terms_missing stop (hold a slot, send homes, confirm an invitation),
the /api/terms page data and the append-only acceptance, an invitation sent before the terms rule needs no
agreement, and fee_overdue reading the very same count DEBTGATE uses.
"""
import pathlib
import sqlite3
import sys
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance" / "feeblock"
sys.path.insert(0, str(_ACC))

import pytest  # noqa: E402
from feeblock_harness import (  # noqa: E402
    HOUR, L, T, M, accept, app, booked, confirm, gate, owe, prod, rw, stage, terms,
)
from cb3_harness import BROKER_TOKEN  # noqa: E402


@pytest.fixture(autouse=True)
def _fee_on(monkeypatch):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")


def _rows(rw, uid):
    with closing(sqlite3.connect(rw.path)) as conn:
        try:
            return conn.execute("SELECT * FROM broker_terms_acceptance WHERE broker_id=?", (uid,)).fetchall()
        except sqlite3.OperationalError:
            return []


def _rule_from_in_an_hour(rw):
    """The terms rule starts one hour from now: what is made now (proposals, invitations) is older than the rule."""
    from db.ops_act import signal_mark
    signal_mark(terms().RULE_MARK, now=rw.clock.t + HOUR, path=rw.path)


def _after_rule(rw):
    rw.clock.advance(2 * HOUR)


def _stage_after_rule(rw, app):
    """The proposals exist, THEN the rule starts, THEN the renter invites Linh (an invitation newer than the rule)."""
    from types import SimpleNamespace
    from feeblock_harness import SLOTS, pick_homes, post_times
    for uid in (L, T):
        rw.named_broker(uid)
    _rule_from_in_an_hour(rw)
    rid, mr, ids = rw.scene()
    _after_rule(rw)
    pick_homes(app, rid, L)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    return SimpleNamespace(rid=rid, slots=list(SLOTS))


# --- terms_missing stops only the broker's own action -----------------------------------------------------------

def test_confirm_needs_the_terms_when_the_invitation_is_newer_than_the_rule(rw, app):
    s = _stage_after_rule(rw, app)
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 403 and body["error"] == "terms_required", (status, body)
    assert rw.intent(s.rid, L)["status"] == "pending", "nothing was booked"
    accept(L)
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 200, (status, body)


def test_an_invitation_sent_before_the_rule_needs_no_agreement(rw, app):
    _rule_from_in_an_hour(rw)                # the rule starts AFTER the invitation is sent
    s = stage(app, rw, uids=(L,))
    status, body = confirm(app, s.rid, L, s.slots[0])
    assert status == 200, (status, body)
    assert not _rows(rw, L), "no agreement was written for him"


def test_hold_and_propose_stop_on_terms_but_not_for_a_broker_who_agreed(rw):
    match = prod("db.match")
    for uid in (L, T):
        rw.named_broker(uid)
    _rule_from_in_an_hour(rw)
    rid, mr, ids = rw.scene()
    _after_rule(rw)
    with closing(sqlite3.connect(rw.path)) as conn:       # the same request, made after the rule began
        conn.execute("UPDATE match_requests SET created_at=? WHERE id=?", (rw.clock.t, mr))
        conn.commit()
    req = match.get_match_request(mr)
    assert match.terms_refusal(L, req)["kind"] == "terms"
    assert match.terms_refusal(L, req)["text_vi"].startswith("Để nhận khách TrueNest")
    accept(T)
    assert match.terms_refusal(T, req) is None
    newcomer = 77000999                     # nobody of sample D: has not answered this request ("already")
    rw.named_broker(newcomer)
    hold = match.hold_slot(mr, newcomer)
    assert hold["kind"] == "terms", hold
    propose = match.propose_refusal(newcomer, req, [])
    assert propose and propose["kind"] == "terms", propose


def test_terms_never_apply_to_a_broker_request_only_to_a_truenest_renter(rw):
    match = prod("db.match")
    terms().rule_since()
    rw.named_broker(L)
    broker_request = {"id": "x", "broker_id": M, "created_at": rw.clock.t}      # another broker's own client
    assert match.terms_refusal(L, broker_request) is None


def test_terms_missing_does_not_hide_the_broker_from_the_renter(rw, app):
    """The renter still sees the proposals of a broker who has not agreed: only his own action waits."""
    from feeblock_harness import NAMES, offer_names, page_of
    for uid in (L, T):
        rw.named_broker(uid)
    _rule_from_in_an_hour(rw)
    rid, mr, ids = rw.scene()
    _after_rule(rw)
    assert gate(L) == (False, "terms_missing")
    assert NAMES[L] in offer_names(page_of(app, rid))


# --- /api/terms ------------------------------------------------------------------------------------------------

def test_api_terms_returns_eight_articles_with_numbers_from_the_settings(rw, app):
    rw.named_broker(L)
    status, body = app.call("GET", "/api/terms", uid=L, token=BROKER_TOKEN)
    assert status == 200 and body["accepted"] is False
    assert [a["n"] for a in body["articles"]] == [1, 2, 3, 4, 5, 6, 7, 8]
    text = " ".join(c["text"] for a in body["articles"] for c in a["clauses"])
    settings = prod("db.settings")
    assert body["numbers"]["window_days"] == settings.get("TRUENEST_FEE_WINDOW_DAYS") == 90
    assert body["numbers"]["grace_days"] == prod("db.deals").DEBT_GRACE_DAYS == 7
    assert "bằng 30% hoa hồng bạn nhận được" in text and "trong vòng 90 ngày" in text
    assert "Quá 7 ngày chưa trả" in text and "«Tôi đồng ý»" in text
    assert body["version"] == terms().CURRENT_VERSION


def test_the_numbers_follow_the_settings(rw, app, monkeypatch):
    settings = prod("db.settings")
    real = settings.get

    def fake(key, *a, **k):
        return {"TRUENEST_FEE_RATE": 0.25, "TRUENEST_FEE_WINDOW_DAYS": 60}.get(key, real(key, *a, **k))
    monkeypatch.setattr(settings, "get", fake)
    rw.named_broker(L)
    _, body = app.call("GET", "/api/terms", uid=L, token=BROKER_TOKEN)
    text = " ".join(c["text"] for a in body["articles"] for c in a["clauses"])
    assert "25% hoa hồng" in text and "60 ngày" in text and "30%" not in text and "90 ngày" not in text
    assert "(25% hoa hồng)" in prod("db.brokers").plan_cards()[0]["note_vi"]


def test_post_accept_writes_one_row_and_a_second_post_adds_none(rw, app):
    rw.named_broker(L)
    v = terms().CURRENT_VERSION
    for _ in range(2):
        status, body = app.call("POST", "/api/terms/accept", uid=L, token=BROKER_TOKEN, body={"version": v})
        assert status == 200 and body["accepted"] is True
    assert len(_rows(rw, L)) == 1
    assert gate(L) == (True, None)
    _, page = app.call("GET", "/api/terms", uid=L, token=BROKER_TOKEN)
    assert page["accepted"] is True and page["accepted_at"]


def test_post_accept_refuses_an_old_version_and_writes_nothing(rw, app):
    rw.named_broker(L)
    status, body = app.call("POST", "/api/terms/accept", uid=L, token=BROKER_TOKEN, body={"version": "1999-01-01"})
    assert status == 409 and body["error"] == "stale_version"
    assert not _rows(rw, L)


def test_the_acceptance_table_refuses_update_and_delete(rw):
    rw.named_broker(L)
    accept(L)
    with closing(sqlite3.connect(rw.path)) as conn:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE broker_terms_acceptance SET terms_version='x'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM broker_terms_acceptance")
    assert len(_rows(rw, L)) == 1


# --- fee_overdue is the DEBTGATE count, not a second rule -------------------------------------------------------

def test_fee_overdue_follows_db_overdue_fees_and_nothing_else(rw, monkeypatch):
    rw.named_broker(L)
    accept(L)
    deals = prod("db.deals")
    calls = []

    def fake(broker_id, now=None, path=None):
        calls.append(broker_id)
        return {"count": 1, "total_vnd": 1, "oldest_overdue_days": 1, "deal_ids": [1]}
    monkeypatch.setattr(deals, "overdue_fees", fake)
    assert gate(L) == (False, "fee_overdue")
    assert calls, "the gate asked db.deals.overdue_fees"


def test_the_grace_is_the_debtgate_constant(rw, monkeypatch):
    rw.named_broker(L)
    accept(L)
    owe(rw, L, 5)
    assert gate(L) == (True, None)
    monkeypatch.setattr(prod("db.deals"), "DEBT_GRACE_DAYS", 3)
    assert gate(L) == (False, "fee_overdue")


def test_plan_cards_note_names_the_rate_and_no_premium_inclusion(rw):
    for card in prod("db.brokers").plan_cards():
        assert card["note_vi"] == ("Gói Premium không miễn phí giới thiệu khách; phí tại điều này áp dụng cho cả gói Premium. "
                                   "Phí khách TrueNest (30% hoa hồng) áp dụng cho mọi gói.")


# --- Q7 sentences 1 and 2, group url button, /v2 fallback (gate follow-up 01/12) ---------------------------------

def _outbox(rw):
    import json
    with closing(sqlite3.connect(rw.path)) as conn:
        return [json.loads(r[0]) for r in conn.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype='admin_action_notice' ORDER BY created_at")]


def test_q7_sentence_1_names_the_amount_and_days_in_the_limited_lead(rw):
    rw.named_broker(L)
    owe(rw, L, 9)
    text = terms().lead_limited_text(L)
    pn = prod("db.brokers").broker_pronoun(L)
    assert text == (f"Có khách TrueNest mới phù hợp với căn của {pn}, nhưng em chưa gửi được chi tiết: khoản phí "
                    f"1.500.000 ₫ đã quá hạn 2 ngày. Thanh toán xong là {pn} nhận khách lại ngay."), text
    limited = prod("db.renter_scan")._limited_payload("rr:x", {"kind": "debt"}, "fp", broker_id=L, path=rw.path)
    assert limited["text"] == text and "công nợ phí sàn" not in limited["text"]


def _tick(rw, error=None, fresh_timer=True):
    """Run the real send_tick of the renter dispatcher against a fake bot; returns [(chat_id, text, buttons)] for every
    send ATTEMPT (a bot that raises `error` still records the attempt). fresh_timer=False keeps the once-a-minute timer."""
    import asyncio
    from types import SimpleNamespace
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, reply_markup=None, **kw):
            rows = reply_markup.inline_keyboard if reply_markup else []
            sent.append((chat_id, text, [b for r in rows for b in r]))
            if error is not None:
                raise error
            return SimpleNamespace(message_id=len(sent))
    dispatch = prod("renter.feat_renter_dispatch")
    if fresh_timer:
        dispatch.reset_first_block_timer()
    asyncio.run(dispatch.send_tick(SimpleNamespace(bot=Bot())))
    return sent

def _mine(sent):
    return [m for m in sent if m[0] == L]


def test_q7_sentence_2_goes_out_from_send_tick_without_any_lead_and_only_once(rw):
    rw.named_broker(L)
    owe(rw, L, 9)
    mine = _mine(_tick(rw))
    assert len(mine) == 1, mine
    pn = prod("db.brokers").broker_pronoun(L)
    # FEEPAUSE (Khanh 06/12/2026): the approved wording replaces the 01/12 one; the button is «Đã thanh toán»
    assert mine[0][1] == (f"{pn[:1].upper() + pn[1:]} đang có khoản phí giới thiệu khách chưa thanh toán. "
                          f"TrueNest tạm ngừng chuyển khách mới cho {pn} tới khi thanh toán xong. "
                          "Tin đăng và khách hiện có vẫn dùng bình thường.")
    assert [b.text for b in mine[0][2]] == ["Đã thanh toán"]
    assert mine[0][2][0].web_app.url.endswith("/v3/pay")
    assert not _mine(_tick(rw)), "the next tick (and a restart: the state is in the database) is silent"


def test_q7_sentence_2_is_not_sent_when_nothing_is_overdue(rw):
    rw.named_broker(L)
    owe(rw, L, 5)
    assert not _mine(_tick(rw))


def test_q7_paying_the_oldest_fee_while_another_is_overdue_is_not_a_new_period(rw):
    rw.named_broker(L)
    oldest = owe(rw, L, 12)
    owe(rw, L, 9)
    assert len(_mine(_tick(rw))) == 1
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE deals SET paid=1 WHERE id=?", (oldest,))
        conn.commit()
    assert gate(L) == (False, "fee_overdue")
    assert not _mine(_tick(rw)), "still inside the same debt period"


def test_q7_a_new_period_after_all_overdue_fees_were_paid_says_it_again(rw):
    rw.named_broker(L)
    first = owe(rw, L, 9)
    assert len(_mine(_tick(rw))) == 1
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE deals SET paid=1 WHERE id=?", (first,))
        conn.commit()
    assert not _mine(_tick(rw))          # back to zero: the period ends
    owe(rw, L, 9)
    assert len(_mine(_tick(rw))) == 1


def test_q7_sentence_2_is_the_first_thing_the_broker_gets_from_the_tick(rw):
    rw.named_broker(L)
    owe(rw, L, 9)
    assert "tạm ngừng chuyển khách mới" in _mine(_tick(rw))[0][1]


def test_q7_forbidden_send_is_handled_for_the_debt_period_and_never_resent(rw):
    from telegram.error import Forbidden
    rw.named_broker(L)
    owe(rw, L, 9)
    assert len(_mine(_tick(rw, error=Forbidden("bot was blocked by the user")))) == 1
    rw.clock.t += 2 * HOUR
    assert not _mine(_tick(rw)), "Forbidden = nobody can reach him: not retried inside the same debt period"
    rw.clock.t += 24 * HOUR
    assert not _mine(_tick(rw))


def test_q7_transient_send_error_is_retried_only_after_the_backoff(rw):
    from telegram.error import NetworkError
    rw.named_broker(L)
    owe(rw, L, 9)
    assert len(_mine(_tick(rw, error=NetworkError("timeout")))) == 1
    rw.clock.t += 5 * 60
    assert not _mine(_tick(rw)), "a failed attempt is not repeated every tick"
    rw.clock.t += 40 * 60
    assert not _mine(_tick(rw)), "still inside the one-hour backoff"
    rw.clock.t += 20 * 60
    assert len(_mine(_tick(rw))) == 1, "after an hour it is tried again"
    assert not _mine(_tick(rw)), "and once Telegram took it, never again"


def test_q7_first_block_scan_runs_at_most_once_a_minute(rw, monkeypatch):
    rw.named_broker(L)
    owe(rw, L, 9)
    calls = []
    bt = terms()
    real = bt.first_block_due
    monkeypatch.setattr(bt, "first_block_due", lambda *a, **k: calls.append(1) or real(*a, **k))
    _tick(rw)
    for _ in range(5):
        rw.clock.t += 5
        _tick(rw, fresh_timer=False)
    assert len(calls) == 1, calls
    rw.clock.t += 60
    _tick(rw, fresh_timer=False)
    assert len(calls) == 2


def test_group_reply_uses_a_url_button_never_web_app(monkeypatch):
    from core import config
    monkeypatch.setattr(config, "BOT_USERNAME", "truenest_testbot")
    markup = prod("account.terms_text").terms_link_markup()
    button = markup.inline_keyboard[0][0]
    assert button.url == "https://t.me/truenest_testbot?startapp=terms"
    assert button.web_app is None


def test_group_button_falls_back_to_the_running_bots_username(monkeypatch):
    from core import config
    monkeypatch.setattr(config, "BOT_USERNAME", "")
    text = prod("account.terms_text")
    assert text.terms_link_markup(bot_username="live_bot").inline_keyboard[0][0].url == \
        "https://t.me/live_bot?startapp=terms"
    assert text.terms_link_markup() is None, "only when neither is known"


def test_v2_terms_required_navigates_inside_the_webview_not_to_the_outside_browser():
    import json
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    root = pathlib.Path(__file__).resolve().parent
    out = subprocess.run([node, str(root / "js_probe_terms_nav.js"), str(root.parent / "webapp/static/v2/platform.js"),
                          str(root.parent / "webapp/static/v2/router.js")], capture_output=True, text=True,
                         timeout=60, check=True).stdout
    probe = json.loads(out)
    assert probe["same"] is True and probe["other"] is False
    assert probe["hook_calls"] == [["assign", "https://app.test/v3/terms"]], probe       # no openLink, no window.open


# --- FEEPAUSE (Khanh 06/12/2026): every plan, paused while owing, back after paying, nobody paused while the fee is off

def test_feepause_fee_switch_off_pauses_nobody_and_says_nothing(rw, monkeypatch):
    rw.named_broker(L)
    owe(rw, L, 30)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "false")
    assert terms().is_fee_blocked(L) is False
    assert prod("db.match")._broker_refusal(L) is None
    assert not _mine(_tick(rw)), "fee waived: no pause notice"


def test_feepause_owing_pauses_then_paying_reopens_and_the_notice_went_once(rw):
    from feeblock_harness import pay
    rw.named_broker(L)
    deal = owe(rw, L, 9)
    assert prod("db.match")._broker_refusal(L)["kind"] == "debt"
    first = _mine(_tick(rw))
    assert len(first) == 1 and [b.text for b in first[0][2]] == ["Đã thanh toán"]
    assert not _mine(_tick(rw)) and not _mine(_tick(rw)), "the pause notice is said exactly once"
    pay(rw, deal)
    assert prod("db.match")._broker_refusal(L) is None
    assert terms().is_fee_blocked(L) is False
    assert not _mine(_tick(rw)), "paying says nothing new"


def test_feepause_paid_premium_is_paused_too(rw):
    from feeblock_harness import premium
    premium(rw, L)
    owe(rw, L, 9)
    assert prod("db.match")._broker_refusal(L)["kind"] == "debt"
    assert len(_mine(_tick(rw))) == 1


# --- FEEPAUSE 2 (Khanh 06/12/2026, after the first report) -------------------------------------------------------
# 1. A renter who ticked the broker's homes BEFORE the broker went overdue keeps the broker; only new renters stop.
# 2. Trial mode on = no lead is held for debt (old debts too, fee switch on too); the debt stays, the hold comes back
#    when trial mode goes off.
# 3. The per-lead message: «hợp với» -> «phù hợp với», button «Thanh toán phí» -> «Đã thanh toán» (/v3/pay).

def _pilot(rw, monkeypatch, on):
    monkeypatch.setattr(prod("db.gate").config, "is_admin", lambda actor: True)
    assert prod("db.gate").set_pilot_mode(1, on, path=rw.path)["kind"] == "ok"


def test_feepause2_renter_who_ticked_before_the_mark_keeps_the_broker(rw, app):
    from feeblock_harness import NAMES, T, accept_all, offer_names, page_of, pick_homes, post_times, viewing_asks
    accept_all(rw)
    rid, _mr, _ids = rw.scene()
    owe(rw, L, 7 + 23 * HOUR / 86400)
    pick_homes(app, rid, L, T)
    rw.clock.advance(2 * HOUR)
    assert terms().is_fee_blocked(L), "Linh is overdue now"
    assert NAMES[L] in offer_names(page_of(app, rid)), "ticked before the mark: still on the page"
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    asks = viewing_asks(rw, rid)
    assert L in asks and T in asks


def test_feepause2_a_new_renter_after_the_mark_is_not_sent(rw, app):
    from feeblock_harness import NAMES, T, accept_all, offer_names, page_of, pick_homes, post_times, viewing_asks
    accept_all(rw)
    rid, _mr, _ids = rw.scene()
    owe(rw, L, 8)                      # overdue since yesterday, nothing ticked yet
    assert NAMES[L] not in offer_names(page_of(app, rid))
    pick_homes(app, rid, T)
    status, _ = post_times(app, rid)
    assert status == 200 and L not in viewing_asks(rw, rid)


def test_feepause2_trial_mode_holds_no_lead_even_for_an_old_debt_then_off_holds_again(rw, app, monkeypatch):
    from feeblock_harness import NAMES, accept_all, offer_names, page_of
    accept_all(rw)
    rid, _mr, _ids = rw.scene()
    deal = owe(rw, L, 30)              # an old debt, fee switch on (autouse fixture)
    _pilot(rw, monkeypatch, True)
    assert terms().is_fee_blocked(L) is False
    assert prod("db.match")._broker_refusal(L) is None
    assert NAMES[L] in offer_names(page_of(app, rid))
    first = _mine(_tick(rw))
    assert not [m for m in first if "tạm ngừng chuyển khách mới" in m[1]], "trial mode: no pause notice"
    assert [m for m in first if "chưa gửi được chi tiết" not in m[1] and "Có yêu cầu thuê mới" in m[1]],         "trial mode: the full lead reaches Linh"
    assert any(d["id"] == deal for d in rw.db.unpaid_deals(L)), "the debt stays on the books"
    _pilot(rw, monkeypatch, False)
    assert terms().is_fee_blocked(L) is True
    assert prod("db.match")._broker_refusal(L)["kind"] == "debt"
    assert NAMES[L] not in offer_names(page_of(app, rid))
    assert len([m for m in _mine(_tick(rw)) if "tạm ngừng chuyển khách mới" in m[1]]) == 1,         "trial mode off: paused again, said once"


def test_feepause2_per_lead_message_reads_phu_hop_voi(rw):
    rw.named_broker(L)
    owe(rw, L, 9)
    pn = prod("db.brokers").broker_pronoun(L)
    assert terms().lead_limited_text(L) == (
        f"Có khách TrueNest mới phù hợp với căn của {pn}, nhưng em chưa gửi được chi tiết: khoản phí "
        f"1.500.000 ₫ đã quá hạn 2 ngày. Thanh toán xong là {pn} nhận khách lại ngay.")
    fallback = prod("db.renter_scan")._limited_payload("rr:x", {"kind": "debt"}, "fp", path=rw.path)["text"]
    assert "phù hợp với căn" in fallback and " hợp với căn" not in fallback.replace("phù hợp với căn", "")


def test_feepause2_per_lead_button_is_da_thanh_toan():
    import inspect
    src = inspect.getsource(prod("renter.feat_renter_dispatch"))
    assert '"Thanh toán phí"' not in src, "every debt button in the lead sender reads «Đã thanh toán»"

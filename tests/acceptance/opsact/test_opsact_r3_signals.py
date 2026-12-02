"""OPSACT turn 3, spec 4 + spec-3 sections 1, 3, 4, 5: S01-S06 are raised at the threshold, not below, once, and go
stale when the condition ends.

RED on main (reason): account/ops_signals_ai.py does not exist; ops_act has no MODULES registry;
translate.public_visitor takes no token; db.spam.admin_lock and the three REGISTRY keys are missing.
"""
import pytest

from opsact_r3_harness import (BROKER, BROKER2, DAY, HOUR, MIDNIGHT, NEXT_DAY, SIGNALS, TOK_A, TOK_B, ADMIN, R3,  # noqa: F401
                               need3, paragraphs, r3, vn)

DISMISS = ("Bỏ qua", "dismiss")
BUTTONS = {
    "ai_spend": [("Khoá AI Minh tới 0:00", "ai_lock"), ("Nâng trần hôm nay", "cap_up"), DISMISS],
    "ai_cap": [("Nâng trần hôm nay", "cap_up"), DISMISS],
    "ai_new_broker": [("Khoá AI tới 0:00", "ai_lock"), DISMISS],
    "ai_share": [("Tắt dịch link Kx7q…", "share_off"), DISMISS],
    "spam_lock": [("Gỡ khoá", "unlock"), ("Khoá tài khoản", "lock"), DISMISS],
    # Lượt 5 (spec-5 mục 2): mô-đun data thêm ("Ẩn căn","hide") sau Hủy phạt; Bỏ qua luôn cuối.
    "report_fake": [("Hủy phạt", "revoke"), ("Ẩn căn", "hide"), DISMISS],
}
TEXTS = {
    "ai_spend": ["🤖 AI đã dùng 3.15/5.00 USD lúc 00:30.",
                 "Nếu bỏ mặc: có thể chạm trần trong ngày, bot lùi về bộ đọc luật.",
                 "Nên làm: xem ai dùng nhiều nhất (Minh: 3 lượt)."],
    "ai_cap": ["⛔ AI chạm trần 5.00 USD lúc 00:30.",
               "Nếu bỏ mặc: mọi người dùng bộ đọc luật tới 0:00.",
               "Nên làm: nâng trần riêng hôm nay nếu là dùng thật."],
    "ai_new_broker": ["🆕 Tài khoản mới Lan Anh tạo 1 ngày trước dùng 30 lượt AI.",
                      "Nếu bỏ mặc: tài khoản rác ăn ngân sách AI.",
                      "Nên làm: khoá AI nếu không phải môi giới thật."],
    "ai_share": ["🌐 Dịch trang khách dùng 1.10/1.00 USD hôm nay.",
                 "Nếu bỏ mặc: khách nước ngoài thấy bản tiếng Việt.",
                 "Nên làm: tắt dịch link dùng nhiều nhất."],
    "spam_lock": ["🚫 Lan Anh bị khoá tự động (2 lần).",
                  "Nếu bỏ mặc: khoá nhầm thì môi giới thật không làm việc được.",
                  "Nên làm: xem rồi gỡ nếu nhầm."],
    "report_fake": ["🏚️ Căn Hải Châu của Lan Anh bị báo ảo (Đã cho thuê rồi).",
                    "Nếu bỏ mặc: khách gặp căn ảo, hoặc môi giới bị phạt oan.",
                    "Nên làm: xem rồi hủy phạt hoặc ẩn căn."],
}


# ---------------------------------------------------------------- registry

def test_ops_act_loads_a_fixed_list_of_signal_modules():
    mods = need3("account.ops_act", "MODULES")
    assert tuple(mods) == ("account.ops_signals_creds",    # CREDPROBE (02/12): first, its probe feeds ai_broken
                           "account.ops_signals_money", "account.ops_signals_ai",
                           "account.ops_signals_system", "account.ops_signals_data",
                           "account.ops_signals_bridge",   # BRIDGEMON M5 (24/11)
                           "account.ops_signals_gaps",     # OPSACT turn 6 (28/11)
                           "account.ops_signals_deal",    # DEALGAP (01/12)
                           "account.ops_signals_outbox")   # OUTBOXDROP (02/12)


def test_the_ai_module_declares_the_registry_tables():
    mod = need3("account.ops_signals_ai")
    names = {fn.__name__ for fn in mod.READERS}
    assert names == set(SIGNALS)
    for table in ("TEXTS", "LABELS", "ACTIONS"):
        assert hasattr(mod, table), f"ops_signals_ai.{table}"
    assert set(mod.TEXTS) == set(SIGNALS) and set(mod.LABELS) == set(SIGNALS)


# ---------------------------------------------------------------- raised once, with its text and buttons

@pytest.mark.parametrize("signal", SIGNALS)
def test_each_signal_is_raised_with_four_parts_and_its_buttons(r3, signal):
    _, aid, text, buttons = r3.ready(signal)
    assert paragraphs(text) == TEXTS[signal]
    assert buttons == BUTTONS[signal]
    row = r3.alert(aid)
    assert row["status"] == "open" and row["notified_at"] == pytest.approx(r3.t)


@pytest.mark.parametrize("signal", SIGNALS)
def test_a_second_scan_does_not_report_again(r3, signal):
    _, aid, _, _ = r3.ready(signal)
    sent = len(r3.sink.delivered)
    r3.after(300)
    res = r3.scan()
    assert res["created"] == 0 and len(r3.sink.delivered) == sent
    assert len(r3.alerts(signal)) == 1


@pytest.mark.parametrize("signal", SIGNALS)
def test_dismissed_is_not_reported_again_the_same_day(r3, signal):
    _, aid, _, _ = r3.ready(signal)
    assert r3.act(aid, "dismiss")["kind"] == "dismissed"
    sent = len(r3.sink.delivered)
    r3.after(600)
    r3.scan()
    assert len(r3.sink.delivered) == sent and len(r3.alerts(signal)) == 1


def test_the_keys_follow_the_contract(r3):
    # ai_cap seeds spend >= the daily cap, which blocks later seeding through reserve: seed it last.
    for signal in sorted(SIGNALS, key=lambda s: s == "ai_cap"):
        r3.ready(signal)
    keys = {r["signal"]: r["key"] for r in r3.alerts()}
    rid = r3.sql("SELECT id FROM listing_reports")[0]["id"]
    strike = int(r3.sql("SELECT last_strike_at FROM spam_strikes WHERE broker_id=?", (BROKER,))[0]["last_strike_at"])
    assert keys["ai_spend"] == "ai_spend:2026-11-22"
    assert keys["ai_cap"] == "ai_cap:2026-11-22"
    assert keys["ai_new_broker"] == f"ai_new_broker:{BROKER}:2026-11-22"
    assert keys["ai_share"] == "ai_share:2026-11-22"
    assert keys["spam_lock"] == f"spam_lock:{BROKER}:{strike}"
    assert keys["report_fake"] == f"report_fake:{rid}"


def test_the_full_link_token_is_never_in_a_message_or_a_log(r3):
    _, aid, text, buttons = r3.ready("ai_share")
    r3.act(aid, "share_off")
    blob = repr(r3.sink.delivered) + repr(r3.log()) + repr(r3.audit())
    for tok in (TOK_A, TOK_B):
        assert tok not in blob


# ---------------------------------------------------------------- S01 thresholds

def test_s01_below_60_percent_is_not_raised(r3):
    need3("account.ops_signals_ai")
    r3.established(BROKER2)
    r3.calls(BROKER2, 2, usd=1.45)            # 2.90 of 5.00 = 58 %
    r3.scan()
    assert r3.alerts("ai_spend") == []


def test_s01_crossed_at_noon_is_not_raised(r3):
    need3("account.ops_signals_ai")
    r3.at(vn(22, 12, 0))
    r3.established(BROKER2)
    r3.calls(BROKER2, 3, usd=1.05)
    r3.scan()
    assert r3.alerts("ai_spend") == []


def test_s01_crossed_before_noon_and_scanned_after_noon_is_raised_with_the_crossing_time(r3):
    need3("account.ops_signals_ai")
    r3.established(BROKER2)
    r3.at(vn(22, 11, 0))
    r3.call(BROKER2, usd=1.5)
    r3.at(vn(22, 11, 59))
    r3.call(BROKER2, usd=1.6)                 # 3.10 >= 3.00 at 11:59
    r3.at(vn(22, 12, 3))
    r3.scan()
    rows = r3.alerts("ai_spend")
    assert len(rows) == 1
    text = r3.sink.delivered[-1][0]
    assert paragraphs(text)[0] == "🤖 AI đã dùng 3.10/5.00 USD lúc 11:59."


def test_s01_an_open_alert_stays_open_after_noon(r3):
    _, aid, _, _ = r3.ready("ai_spend")
    r3.at(vn(22, 15, 0))
    r3.scan()
    assert r3.alert(aid)["status"] == "open"


def test_s01_is_raised_again_on_the_next_day_once(r3):
    _, aid, _, _ = r3.ready("ai_spend")
    r3.at(NEXT_DAY)
    r3.calls(BROKER2, 3, usd=1.05)
    r3.scan()
    rows = r3.alerts("ai_spend")
    assert [r["key"] for r in rows] == ["ai_spend:2026-11-22", "ai_spend:2026-11-23"]
    assert r3.alert(aid)["status"] == "stale"


# ---------------------------------------------------------------- S02 thresholds

def test_s02_below_the_budget_is_not_raised(r3):
    need3("account.ops_signals_ai")
    r3.spend(4.99)
    r3.scan()
    assert r3.alerts("ai_cap") == []


def test_s02_goes_stale_when_the_budget_setting_is_raised_above_the_spend(r3):
    from db import settings
    _, aid, _, _ = r3.ready("ai_cap")
    settings.set("AI_DAILY_BUDGET_USD", 10.0, ADMIN, path=r3.path)
    r3.after(300)
    sent = len(r3.sink.delivered)
    r3.scan()
    assert r3.alert(aid)["status"] == "stale" and len(r3.sink.delivered) == sent


# ---------------------------------------------------------------- S03 thresholds

def test_s03_one_call_under_the_personal_cap_is_not_raised(r3):
    need3("account.ops_signals_ai")
    r3.created(BROKER, 1)
    r3.calls(BROKER, 29)
    r3.scan()
    assert r3.alerts("ai_new_broker") == []


def test_s03_an_account_of_three_days_or_more_is_not_new(r3):
    need3("account.ops_signals_ai")
    r3.created(BROKER, 3)
    r3.calls(BROKER, 30)
    r3.scan()
    assert r3.alerts("ai_new_broker") == []


def test_s03_a_new_account_with_a_complete_listing_is_not_in_the_pool(r3):
    need3("account.ops_signals_ai")
    r3.created(BROKER, 1)
    r3.established(BROKER)
    r3.calls(BROKER, 30)
    r3.scan()
    assert r3.alerts("ai_new_broker") == []


def test_s03_the_pool_cap_raises_one_alert_for_the_heaviest_user(r3):
    need3("account.ops_signals_ai")
    r3.created(BROKER, 1)
    r3.created(BROKER2, 2)
    r3.calls(BROKER, 5, usd=0.15)             # 0.75
    r3.calls(BROKER2, 2, usd=0.15)            # pool 1.05 >= AI_NEW_BROKER_DAILY_USD 1.00
    r3.scan()
    rows = r3.alerts("ai_new_broker")
    assert [r["key"] for r in rows] == [f"ai_new_broker:{BROKER}:2026-11-22"]
    assert paragraphs(r3.sink.delivered[-1][0])[0] == "🆕 Tài khoản mới Lan Anh tạo 1 ngày trước dùng 5 lượt AI."


def test_s03_reads_the_personal_cap_from_the_registry(r3):
    from db import settings
    need3("account.ops_signals_ai")
    settings.set("AI_NEW_BROKER_DAILY_CAP", 5, ADMIN, path=r3.path)
    r3.created(BROKER, 1)
    r3.calls(BROKER, 5)
    r3.scan()
    assert len(r3.alerts("ai_new_broker")) == 1


# ---------------------------------------------------------------- S04 thresholds

def test_s04_below_the_share_cap_is_not_raised(r3):
    need3("account.ops_signals_ai")
    r3.share_spend(TOK_A, 0.99)
    r3.scan()
    assert r3.alerts("ai_share") == []


def test_s04_reads_the_share_cap_from_the_registry(r3):
    from db import settings
    need3("account.ops_signals_ai")
    settings.set("AI_SHARE_DAILY_USD", 0.5, ADMIN, path=r3.path)
    r3.share_spend(TOK_A, 0.6)
    r3.scan()
    assert len(r3.alerts("ai_share")) == 1
    assert paragraphs(r3.sink.delivered[-1][0])[0] == "🌐 Dịch trang khách dùng 0.60/0.50 USD hôm nay."


def test_s04_without_a_link_token_has_only_dismiss(r3):
    from ai import ai_budget
    need3("account.ops_signals_ai")
    with ai_budget.share_context():           # an old caller that knows no token
        ticket = ai_budget.reserve("translate")
        ai_budget.settle(ticket, "claude-haiku-5-5", int(1.2e7), 0)
    r3.scan()
    rows = r3.alerts("ai_share")
    assert len(rows) == 1
    from opsact_r3_harness import coded
    assert coded(r3.sink.delivered[-1][1], rows[0]["id"]) == [DISMISS]


# ---------------------------------------------------------------- S05 thresholds

def test_s05_a_warning_strike_is_not_a_lock(r3):
    need3("account.ops_signals_ai")
    r3.strikes(BROKER, 1)
    r3.scan()
    assert r3.alerts("spam_lock") == []


def test_s05_a_lock_made_by_the_admin_is_not_reported(r3):
    need3("account.ops_signals_ai")
    lock = need3("db.spam", "admin_lock")
    assert lock(BROKER, ADMIN, path=r3.path)["kind"] == "ok"
    r3.scan()
    assert r3.alerts("spam_lock") == []


def test_s05_a_ban_has_no_lock_button(r3):
    need3("account.ops_signals_ai")
    r3.strikes(BROKER, 4)
    r3.scan()
    rows = r3.alerts("spam_lock")
    assert len(rows) == 1
    from opsact_r3_harness import coded
    assert coded(r3.sink.delivered[-1][1], rows[0]["id"]) == [("Gỡ khoá", "unlock"), DISMISS]
    assert paragraphs(r3.sink.delivered[-1][0])[0] == "🚫 Lan Anh bị khoá tự động (4 lần)."


def test_s05_a_new_strike_is_a_new_lock(r3):
    _, aid, _, _ = r3.ready("spam_lock")
    r3.after(2 * HOUR)
    r3.strikes(BROKER, 1)                     # strike 3 = 24 h
    r3.scan()
    rows = r3.alerts("spam_lock")
    assert len(rows) == 2 and rows[0]["status"] == "stale" and rows[1]["status"] == "open"


# ---------------------------------------------------------------- S06 thresholds

def test_s06_a_report_without_a_penalty_is_not_raised_in_turn_3(r3):
    from db import share
    need3("account.ops_signals_ai")
    lid = r3.listing(BROKER)
    share.create_listing_report("shrpending01", lid, BROKER, "price_wrong", path=r3.path)
    r3.scan()
    assert r3.alerts("report_fake") == []


def test_s06_hide_button_comes_from_turn_5(r3):
    """Lượt 3 không có nút Ẩn căn; từ lượt 5 (spec-5 mục 2) mô-đun data thêm nó, đứng sau Hủy phạt."""
    _, aid, _, buttons = r3.ready("report_fake")
    codes = [code for _, code in buttons]
    assert "hide" in codes and codes.index("hide") > codes.index("revoke")


# ---------------------------------------------------------------- stale

def _end(r3, signal, made):
    if signal in ("ai_spend", "ai_cap", "ai_new_broker", "ai_share"):
        r3.at(NEXT_DAY)
    elif signal == "spam_lock":
        r3.after(HOUR + 60)
    else:
        from db import share
        assert share.revoke_report_penalty(made, path=r3.path)
        r3.after(60)


@pytest.mark.parametrize("signal", SIGNALS)
def test_an_open_alert_goes_stale_when_its_condition_ends(r3, signal):
    made, aid, _, _ = r3.ready(signal)
    _end(r3, signal, made)
    sent = len(r3.sink.delivered)
    res = r3.scan()
    assert r3.alert(aid)["status"] == "stale"
    assert res["stale"] >= 1 and len(r3.sink.delivered) == sent


@pytest.mark.parametrize("signal", SIGNALS)
def test_a_button_after_the_condition_ended_is_stale_and_does_nothing(r3, signal):
    made, aid, _, buttons = r3.ready(signal)
    code = buttons[0][1]
    _end(r3, signal, made)
    res = r3.act(aid, code)
    assert (res["ok"], res["kind"]) == (False, "stale")
    assert r3.alert(aid)["status"] == "stale"
    assert r3.audit() == [] or all(not a["ok"] for a in r3.audit())


# ---------------------------------------------------------------- the three registry keys

def test_the_three_ai_caps_are_in_the_registry_with_their_defaults(r3):
    from db import settings
    expect = {"AI_SHARE_DAILY_USD": 1.0, "AI_NEW_BROKER_DAILY_USD": 1.0, "AI_NEW_BROKER_DAILY_CAP": 30}
    for key, default in expect.items():
        assert key in settings.REGISTRY, key
        assert settings.REGISTRY[key].default == default
        assert settings.get(key, path=r3.path) == default
    assert isinstance(settings.get("AI_NEW_BROKER_DAILY_CAP", path=r3.path), int)

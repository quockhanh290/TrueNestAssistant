"""CONSENTGATE group 4: the Daisy bot gate (spec section 6).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

The gate is driven directly: account.consent_gate.gate(update, context) with real PTB Update objects and a bot that
records every call (harness RecBot). The wiring test reads the handler list of a real Application built by the same
install functions main() calls.
Not covered here (checked by hand / later rounds): a group message of a broker who has not agreed (group intake
reaches on_text from group -5, before this gate), the T-GRACE-DM after a normal message, the consent_ok web->bot
note with T-THANKS, the outbox T-GRACE-DM on the day the flag is first switched on.
Red today: account.consent_gate does not exist.
"""
import inspect
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    ADMIN, HOUR, L, NEWB, STRANGER, RecBot, callback_update, count, flag_off, has_terms_button, message_update,
    new_broker, old_broker, prod, rule_on, run_gate, rw, spec_vi,
)


def _texts(bot, uid):
    return [c["text"] for c in bot.sends(uid)]


def test_a_message_before_agreeing_is_held_with_the_button_and_nothing_is_written(rw):
    new_broker(rw)
    before = count(rw, "intake_events")
    bot = RecBot()
    stopped = run_gate(message_update(bot, NEWB, "Cho thuê căn hộ 2PN Sơn Trà 12 triệu, gọi 0905111222"), bot)
    assert stopped is True, "the gate must raise ApplicationHandlerStop"
    sends = bot.sends(NEWB)
    assert [c["text"] for c in sends] == [spec_vi("T-HOLD")]
    assert has_terms_button(sends[0]), "T-HOLD carries the web_app button «Đọc và đồng ý» to /v3/terms"
    assert count(rw, "intake_events") == before


def test_a_photo_before_agreeing_is_held_too(rw):
    new_broker(rw)
    bot = RecBot()
    assert run_gate(message_update(bot, NEWB, "ảnh căn", photo=True), bot) is True
    assert _texts(bot, NEWB) == [spec_vi("T-HOLD")]


def test_the_second_message_within_a_minute_is_stopped_silently(rw):  # CONSENTNUDGE 06/12
    new_broker(rw)
    bot = RecBot()
    assert run_gate(message_update(bot, NEWB, "tin 1"), bot) is True
    rw.clock.advance(30)
    assert run_gate(message_update(bot, NEWB, "tin 2"), bot) is True
    assert _texts(bot, NEWB) == [spec_vi("T-HOLD")]
    rw.clock.advance(31)
    assert run_gate(message_update(bot, NEWB, "tin 3"), bot) is True
    assert _texts(bot, NEWB) == [spec_vi("T-HOLD"), spec_vi("T-HOLD-SHORT")]
    assert has_terms_button(bot.sends(NEWB)[1])


def test_consentnudge_sequence_full_silent_short_then_full_on_a_new_day(rw):
    """CONSENTNUDGE 06/12: first of the day T-HOLD; inside 60 s silent; later same day T-HOLD-SHORT + button;
    new Vietnam day T-HOLD again."""
    new_broker(rw)
    bot = RecBot()
    run_gate(message_update(bot, NEWB, "tin 1"), bot)
    rw.clock.advance(5)
    run_gate(message_update(bot, NEWB, "tin 2"), bot)
    rw.clock.advance(56)
    run_gate(message_update(bot, NEWB, "tin 3"), bot)
    assert _texts(bot, NEWB) == [spec_vi("T-HOLD"), spec_vi("T-HOLD-SHORT")]
    assert all(has_terms_button(c) for c in bot.sends(NEWB))
    rw.clock.advance(24 * HOUR)
    run_gate(message_update(bot, NEWB, "tin 4"), bot)
    assert _texts(bot, NEWB)[-1] == spec_vi("T-HOLD")


def test_start_before_agreeing_says_t_start_and_stores_no_profile(rw):
    """/start <payload> of a Telegram user with no brokers row: T-START + button, no onboarding question. A brokers
    row may be created, but only with user_id and created_at (no username / display_name / name / phone)."""
    rule_on(rw)
    rw.clock.advance(HOUR)
    bot = RecBot()
    assert run_gate(message_update(bot, STRANGER, "/start ref_abc"), bot) is True
    sends = bot.sends(STRANGER)
    assert [c["text"] for c in sends] == [spec_vi("T-START")]
    assert has_terms_button(sends[0])
    rows = rw.q("SELECT * FROM brokers WHERE user_id=?", STRANGER)
    for row in rows:
        assert not any(row.get(k) for k in ("username", "display_name", "name", "phone")), row


def test_a_button_tap_before_agreeing_gets_the_short_popup(rw):
    new_broker(rw)
    bot = RecBot()
    assert run_gate(callback_update(bot, NEWB, "menu"), bot) is True
    answers = bot.answers()
    assert len(answers) == 1 and answers[0]["text"] == spec_vi("T-HOLD-SHORT")
    assert bot.sends(NEWB) == []


def test_grace_is_not_stopped(rw):
    old_broker(rw, L)
    bot = RecBot()
    assert run_gate(message_update(bot, L, "Cho thuê căn 3PN"), bot) is False
    assert spec_vi("T-HOLD") not in _texts(bot, L)


def test_the_admin_is_not_stopped(rw):
    rule_on(rw)
    rw.clock.advance(HOUR)
    rw.named_broker(ADMIN, name="Admin")
    bot = RecBot()
    assert run_gate(message_update(bot, ADMIN, "Cho thuê căn 3PN"), bot) is False
    assert bot.calls == []


def test_an_agreed_broker_is_not_stopped(rw):
    new_broker(rw)
    prod("db.consent").accept(NEWB, prod("db.consent").TOS_VERSION, prod("db.consent").PRIVACY_VERSION)
    bot = RecBot()
    assert run_gate(message_update(bot, NEWB, "Cho thuê căn 3PN"), bot) is False
    assert bot.calls == []


def test_flag_off_the_gate_does_nothing(rw):
    rw.clock.advance(HOUR)
    flag_off(rw)
    bot = RecBot()
    assert prod("db.consent").state(STRANGER) == "off"
    assert run_gate(message_update(bot, STRANGER, "/start"), bot) is False
    assert run_gate(message_update(bot, STRANGER, "Cho thuê căn 2PN"), bot) is False
    assert run_gate(callback_update(bot, STRANGER), bot) is False
    assert bot.calls == []
    assert rw.q("SELECT 1 FROM brokers WHERE user_id=?", STRANGER) == []


def test_bot_registers_the_gate_after_the_channel_scope_and_before_the_flood_gate():
    """Spec 6: after _cc.scope_update (group -4), before the flood gate and every handler that reads/writes a
    message. Built with the install functions main() calls (install_flood_gate, install_early_handlers, and
    install_consent_gate when it exists, which main() must then call)."""
    import bot as bot_module
    from core.flood_gate import FloodGate
    from telegram.ext import Application
    gate_mod = prod("account.consent_gate")
    app_ = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot_module.install_flood_gate(app_)
    bot_module.install_early_handlers(app_)
    extra = getattr(bot_module, "install_consent_gate", None)
    if extra is not None:
        extra(app_)
        assert "install_consent_gate(app)" in inspect.getsource(bot_module.main)

    def groups_of(pred):
        return sorted({g for g, hs in app_.handlers.items() for h in hs if pred(h)})

    gate_groups = groups_of(lambda h: getattr(getattr(h, "callback", None), "__module__", "") == gate_mod.__name__)
    scope_groups = groups_of(lambda h: getattr(h, "callback", None) is bot_module._cc.scope_update)
    flood_groups = groups_of(lambda h: isinstance(h, FloodGate))
    assert gate_groups, "no handler of account.consent_gate is registered"
    assert scope_groups and flood_groups
    assert len(gate_groups) == 1
    assert scope_groups[0] < gate_groups[0] < flood_groups[0], (scope_groups, gate_groups, flood_groups)
    # nothing that reads messages sits between the scope and the gate
    between = [g for g in app_.handlers if scope_groups[0] < g < gate_groups[0]]
    assert between == [], between

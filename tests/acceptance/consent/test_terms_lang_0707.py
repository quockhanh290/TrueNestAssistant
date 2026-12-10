"""TERMSLANG 07/07: the mini app language (tn3.lang, default vi) picks the legal text; Telegram's language_code is
never used for brokers. Khanh 09/12 bỏ TERMSLANG «bot chỉ nói tiếng Việt»: the bot now speaks brokers.ui_lang (the
mini app language saved on the server, default vi); these tests keep the parts still true (language_code ignored,
default vi) and test_c expects the English thank-you. New rule: tests/test_broker_botlang_09_12.py."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    BROKER_TOKEN, NEWB, RecBot, app, callback_update, message_update, new_broker, rw, run_gate, spec_vi,  # noqa: F401
)
from test_consent_review_fixes import good_body, run_outbox_job, sign_init  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _stored_langs(rw):
    return {r["lang"] for r in rw.q("SELECT lang FROM consent_texts")}


def test_a_english_telegram_gets_the_vietnamese_terms_message(rw):
    new_broker(rw)
    bot = RecBot()
    assert run_gate(message_update(bot, NEWB, "Cho thuê căn hộ 2PN Sơn Trà 12 triệu", code="en"), bot) is True
    texts = [c["text"] for c in bot.sends(NEWB)] + [c.get("text", "") for c in bot.calls if c.get("method") != "send_message"] \
        if hasattr(bot, "calls") else [c["text"] for c in bot.sends(NEWB)]
    assert texts, "the gate must answer"
    from account.consent_text import TEXTS
    assert all(t not in {TEXTS[k]["en"] for k in ("T-START", "T-HOLD", "T-HOLD-SHORT")} for t in texts)
    assert texts[0] in {TEXTS[k]["vi"] for k in ("T-START", "T-HOLD", "T-HOLD-SHORT")}


def test_a2_gate_lang_is_vi_for_any_language_code():
    from types import SimpleNamespace
    from account import consent_gate
    for code in ("en", "vi", "fr", None):
        assert consent_gate._lang(SimpleNamespace(effective_user=SimpleNamespace(language_code=code))) == "vi"


def test_b_legal_pages_follow_the_mini_app_language_not_the_renter_language():
    js = (ROOT / "webapp/static/v3/pages-terms.js").read_text(encoding="utf-8")
    assert "userLanguage" not in js
    assert re.search(r"API\.legal\(kind, UI\.lang && UI\.lang\(\) === 'en' \? 'en' : 'vi'\)", js)
    assert "lang: UI.lang && UI.lang() === 'en' ? 'en' : 'vi'" in js        # acceptTerms sends the UI language
    ui = (ROOT / "webapp/static/v2/ui2.js").read_text(encoding="utf-8")
    assert "prefGet('tn3.lang')" in ui and "return v === 'en' && root.TrueNestI18nEN ? 'en' : 'vi'" in ui


def test_c_accept_with_lang_en_stores_en_and_thanks_in_english(rw, app, monkeypatch):
    """Khanh 09/12 bỏ TERMSLANG: was «thanks in Vietnamese»; the page language (en) is now his ui_lang, so the
    bot's thank-you is the approved English T-THANKS."""
    new_broker(rw)
    body = dict(good_body(), lang="en")
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "vi"), body=body)
    assert code == 200
    assert _stored_langs(rw) == {"en"}
    bot = RecBot()
    run_outbox_job(monkeypatch, bot)
    from account.consent_text import TEXTS
    import bot as bot_module
    # CONSENTFIX 08/12 (Khanh: «Hỏi Anh/Chị luôn»): no pronoun chosen yet, so the welcome + pronoun question follows.
    assert [c["text"] for c in bot.sends(NEWB)] == [TEXTS["T-THANKS"]["en"], bot_module._onboard2_greeting(NEWB)[0]]


def test_c2_accept_without_lang_or_bad_lang_stores_vi_even_for_english_telegram(rw, app):
    new_broker(rw)
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "en"), body=good_body())
    assert code == 200
    assert _stored_langs(rw) == {"vi"}

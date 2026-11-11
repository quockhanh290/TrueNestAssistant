"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 3.3.

Bot = mini app (owner rule 18/10): the language a first send uses comes from
ONE shared function. The mini app review screen starts with lang = null
(webapp/static/v2/pages-more.js:130) and the server picks the default
(db/send_rules.py:117-118 _effective_send_language). The bot's first tap on
"Xong" must land on the same language, through the same public function
send_rules.default_send_language(client) (spec 3.3).
Each side goes through its real entry: bot.on_callback, POST /api/send/preview.
"""
import pytest

from s2c_harness import Harness

A = 83201


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=True)
    harness.broker(A)
    return harness


def _bot_first_lang(h, cid, lids):
    h.pick(A, cid, lids)
    cur, _ = h.tap(A, "send2client:done")
    assert h.errors == [], h.errors
    text = h.composed(A, cur)
    assert text is not None, "bot did not compose on the first Xong tap"
    return h.page_lang(h.token(text))


@pytest.mark.parametrize("lang", [None, "vi", "en", "ko", "zh", "ru"])
def test_bot_first_send_language_equals_web_review_default(h, lang):
    lids = h.listings(A, 2)
    c_web = h.client(A, language=lang, name="Web")
    c_bot = h.client(A, language=lang, name="Bot")
    web_lang = h.web_preview_lang(A, c_web, lids)
    assert web_lang == (lang or "vi")
    assert _bot_first_lang(h, c_bot, lids) == web_lang


def test_both_sides_follow_the_one_shared_default_function(h, monkeypatch):
    """Mutate the shared rule: both sides must follow it (no private copy)."""
    import db.send_rules as send_rules
    monkeypatch.setattr(send_rules, "default_send_language", lambda client: "zh")
    lids = h.listings(A, 1)
    c_web = h.client(A, language="en", name="Web")
    c_bot = h.client(A, language="en", name="Bot")
    assert h.web_preview_lang(A, c_web, lids) == "zh"
    assert _bot_first_lang(h, c_bot, lids) == "zh"

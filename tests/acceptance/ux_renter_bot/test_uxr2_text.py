"""UX bot khách đợt 2, section 4: wording (five languages, English is the source, only renter/renter_text.py changes).
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 4. Câu chữ" (4.1-4.5).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

4.1 reads the label of the real rb:ok button on the real kho confirm card, never a hard-coded word.
4.4 loads renter_text a second time with the Vietnamese address word replaced by a marker: every [[you]]/[[You]]
becomes the marker, so a "bạn" that is still there was typed by hand.
"""
import json
import re
import types
import unicodedata

import pytest

from uxr_harness import (  # noqa: F401
    KHO_CODE, UID, Renter, data_with, datas, draft_of, kho_to_confirm, prod, rows, rw, seed_kho, world)

LANGS = ("en", "vi", "ru", "zh", "ko")


def _text():
    return prod("renter.renter_text")


def _table(lang):
    return _text()._TEXT[lang]


def _plain(label):
    """A button label without emoji / symbols / variation selectors and outer spaces, case-folded."""
    kept = "".join(ch for ch in label if unicodedata.category(ch) not in ("So", "Sk", "Mn", "Cf")
                   and ch not in "️‍")
    return kept.strip().casefold()


# ---------------------------------------------------------------- 4.1 khostart_intro names the real send button

def _kho_intro_and_ok_label(world, lang):
    seed_kho(world)
    renter = Renter(world, UID, lang)
    renter.start(KHO_CODE)
    bubble = renter.newest_with("rb:kw:")
    assert bubble is not None, f"harness: /start {KHO_CODE} opens the kho draft ({lang})"
    # only the khostart_intro paragraph: the step question after it may say "confirm" for another reason
    intro = bubble.text.split("\n\n")[0]
    card = kho_to_confirm(renter, bubble)
    ok = [label for row in rows(card) for label, d in row if d and d.startswith("rb:ok:")]
    assert ok, f"harness: the kho confirm card carries rb:ok: {rows(card)}"
    return intro, ok[0]


@pytest.mark.parametrize("lang", LANGS)
def test_kho_intro_names_the_label_of_the_send_button_on_the_kho_confirm_card(world, lang):
    intro, label = _kho_intro_and_ok_label(world, lang)
    assert _plain(label) in intro.casefold(), \
        f"[{lang}] khostart_intro must tell the renter to tap the real button {label!r}; intro is {intro!r}"


# ---------------------------------------------------------------- 4.2 debrief_ask: no "finished?" question

def test_debrief_ask_en_is_the_approved_sentence():
    assert _table("en")["debrief_ask"] == "Your {at} viewing with {broker}: how was this home? One tap per home.", \
        f"en debrief_ask: {_table('en')['debrief_ask']!r}"


def test_debrief_ask_vi_is_the_approved_sentence():
    want = _text()._renter_vi("Buổi xem lúc {at} với {broker}: [[you]] thấy căn này thế nào? Mỗi căn một chạm.")
    assert _table("vi")["debrief_ask"] == want, f"vi debrief_ask: {_table('vi')['debrief_ask']!r}"


@pytest.mark.parametrize("lang,word", [("en", "finished"), ("vi", "xong chưa"), ("ru", "закончил"),
                                       ("zh", "结束了吗")])
def test_debrief_ask_asks_no_finished_question(lang, word):
    line = _table(lang)["debrief_ask"]
    assert word not in line.casefold(), f"[{lang}] debrief_ask still asks {word!r}: {line!r}"


@pytest.mark.parametrize("lang", LANGS)
def test_guard_debrief_ask_keeps_time_and_agent(lang):          # GUARD
    line = _table(lang)["debrief_ask"]
    assert "{at}" in line and "{broker}" in line, f"[{lang}] {line!r}"


# ---------------------------------------------------------------- 4.3 debrief_stop = Hide this message, rb:ds deletes

OLD_STOP = {"ru": "Закончить", "zh": "到此为止", "ko": "여기서 끝내기"}


def test_debrief_stop_en_and_vi_say_hide_this_message():
    assert _table("en")["debrief_stop"] == "Hide this message", _table("en")["debrief_stop"]
    assert _table("vi")["debrief_stop"] == "Ẩn tin này", _table("vi")["debrief_stop"]


@pytest.mark.parametrize("lang", ("ru", "zh", "ko"))
def test_debrief_stop_ru_zh_ko_are_translated_from_the_new_english(lang):
    assert _table(lang)["debrief_stop"] != OLD_STOP[lang], \
        f"[{lang}] debrief_stop still says the old 'stop here': {_table(lang)['debrief_stop']!r}"


def _done_bubble(world):
    rid = world.request(tg=UID, lang="en", bridge=False)
    renter = Renter(world, UID, "en")
    outbox = prod("renter.feat_renter_outbox")
    body, markup = outbox._content({"kind": "notice:debrief_done", "payload": json.dumps({"tap": True})},
                                   prod("db.renter").get_request(rid))
    q = renter.show(body, markup)
    return renter, q


def _record_deletes(renter, q, fail=False):
    calls = []

    async def message_delete(*_a, **_k):
        calls.append("message.delete")
        if fail:
            raise RuntimeError("Message can't be deleted for everyone")   # Telegram: older than 48 hours
        return True

    async def bot_delete(*_a, **_k):
        calls.append("bot.delete_message")
        if fail:
            raise RuntimeError("Message can't be deleted for everyone")
        return True
    q.delete = message_delete
    renter.bot.delete_message = bot_delete
    return calls


def test_rbds_deletes_the_message(world):
    renter, q = _done_bubble(world)
    calls = _record_deletes(renter, q)
    renter.tap(q, data_with(q, "rb:ds:"))
    assert calls, "Hide this message (rb:ds) must delete the message (query.message.delete or bot.delete_message)"


def test_rbds_when_delete_fails_removes_the_keyboard(world):
    renter, q = _done_bubble(world)
    calls = _record_deletes(renter, q, fail=True)
    renter.tap(q, data_with(q, "rb:ds:"))
    assert calls, "rb:ds must try to delete the message first"
    assert not rows(q), f"when the delete fails (message older than 48 h) the keyboard is removed: {rows(q)}"


# ---------------------------------------------------------------- 4.4 no hand-typed "bạn" in Vietnamese renter copy

_MARK = "⁣YOU⁣"
_BAN = re.compile(r"(?<!\w)[Bb]ạn(?!\w)")
_EXTRA_KEYS = ("notice_round_full", "debrief_ask", "debrief_remind")      # TX:942, 1016, 1019


def _marked_module():
    real = _text()
    with open(real.__file__, encoding="utf-8") as handle:
        source = handle.read()
    assert '_you = "bạn"' in source, "harness: renter_text keeps the address word in _you"
    module = types.ModuleType("renter_text_marked")
    module.__file__ = real.__file__
    exec(compile(source.replace('_you = "bạn"', f'_you = "{_MARK}"', 1), real.__file__, "exec"), module.__dict__)
    return module


def _checked_keys():
    return tuple(dict.fromkeys(tuple(_text().DEBRIEF_KINDS) + _EXTRA_KEYS))


def test_vietnamese_debrief_lines_use_the_address_word_not_a_typed_ban():
    marked = _marked_module()
    bad = {key: marked._VI[key] for key in _checked_keys() if key in marked._VI and _BAN.search(marked._VI[key])}
    assert not bad, f"{len(bad)} Vietnamese lines still type 'bạn' by hand (use [[you]]/[[You]]): {bad}"


def test_vietnamese_debrief_lines_have_no_raw_address_placeholder():
    raw = {key: _table("vi")[key] for key in _checked_keys() if "[[" in _table("vi").get(key, "")}
    assert not raw, f"[[you]] must be rendered (through _renter_vi), never shown raw: {raw}"


# ---------------------------------------------------------------- 4.5 stale names /my

def test_stale_en_is_the_approved_sentence():     # RENTERCOPY 07/12 (Khanh duyệt cả bảng 07/12): C5 sends to /start
    assert _table("en")["stale"] == "This button is out of date. Tap /start and I'll take you to your current request.", \
        _table("en")["stale"]


@pytest.mark.parametrize("lang", LANGS)
def test_stale_names_the_my_command_in_every_language(lang):
    if lang in ("vi", "en"):        # RENTERCOPY 07/12 C5: vi/en name /start; ru/zh/ko keep /my until translated
        assert "/start" in _table(lang)["stale"], _table(lang)["stale"]
        return
    assert "/my" in _table(lang)["stale"], f"[{lang}] stale must name /my: {_table(lang)['stale']!r}"


def test_stale_toast_on_a_dead_button_names_my(world):
    renter = Renter(world, UID, "en")
    q = renter.show("old", None)
    renter.tap(q, "rb:bud:deadtoken:15")
    assert any("/start" in t for t in renter.toasts()), f"the stale toast must name /start (RENTERCOPY C5): {renter.toasts()}"


def test_guard_my_is_a_real_command_of_the_renter_bot():          # GUARD
    import inspect
    feat = prod("renter.feat_renter")
    assert hasattr(feat, "on_my") and 'CommandHandler("my", on_my)' in inspect.getsource(feat), \
        "the stale sentence may only name /my while /my is a renter-bot command"

"""GROUPD item S1 (and the bot half of S5): send from the client card in 3 taps.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), probe through bot.on_callback:
  - client card -> "📤 Gửi tin cho khách 💎" (send2client:start:<cid>) -> tick
    (send2client:toggle:<lid>) -> "✅ Xong, tạo tin nhắn" (send2client:done)
    shows "Chọn ngôn ngữ tin nhắn gửi cho <b>..</b> (1 căn):" with 5 language
    buttons (feat_sendclient.py:331-362); the message comes only on the 4th
    tap (send2client:lang:<code>, feat_sendclient.py:365-416);
  - the composed message has "🌐 Đổi ngôn ngữ" wired to send2client:done
    (feat_sendclient.py:414-415), the same callback as the picker;
  - nothing is remembered: the next send asks again.
Plan gate (docs/reviews/bot-ux-review-2026-10-24.md:297, plan S1 :145): one
listing, client with a known language: from the client card to the composed
message <= 3 taps. The E2E sim counted "✅ Đã gửi cho khách" as a 5th tap; the
review gate stops at the composed message, so 3 taps here.
Owner question Q1 of _spec_groupd.md: tests follow the proposed answer A
(unknown language: ask once, remember the choice).
"""
import pytest

import db
from gd_harness import (COMPOSED, OTHER, OWNER, PICKER, XF, Harness, buttons,
                        composed_text, language_of, make_client, send_taps,
                        share_lang, texts, to_user, token_in)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    harness.lid = harness.listing(building_name="Toa Lang")
    yield harness
    harness.close()


def _labels(entries):
    out = []
    for e in to_user(entries):
        out += [b.text for b in buttons(e)]
    return out


def test_known_english_client_gets_the_message_on_the_third_tap(h):
    cid = make_client(language="en")
    out = send_taps(h, cid, h.lid)
    msg = composed_text(out)
    assert msg is not None, texts(out)
    assert msg.startswith("Hi "), msg
    assert not any(PICKER in t for t in texts(out)), texts(out)


def test_known_vietnamese_client_is_not_asked_either(h):
    cid = make_client(language="vi")
    msg = composed_text(send_taps(h, cid, h.lid))
    assert msg is not None and msg.startswith("Chào "), msg


def test_auto_language_link_carries_the_client_language(h):
    cid = make_client(language="en")
    msg = composed_text(send_taps(h, cid, h.lid))
    assert msg is not None, "no composed message on the third tap"
    token = token_in(msg)
    assert token and share_lang(token) == "en", (token, msg)


def test_change_language_still_opens_the_picker_and_remembers(h):
    cid = make_client(language="en")
    out = send_taps(h, cid, h.lid)
    assert composed_text(out) is not None, texts(out)
    change = [b for e in to_user(out) for b in buttons(e) if "Đổi ngôn ngữ" in b.text]
    assert len(change) == 1, _labels(out)
    picker = h.tap(OWNER, change[0].callback_data)
    assert any(PICKER in t for t in texts(picker)), texts(picker)
    codes = [b.callback_data for e in to_user(picker) for b in buttons(e)
             if b.callback_data.startswith("send2client:lang:")]
    assert len(codes) == 5, codes
    msg = composed_text(h.tap(OWNER, "send2client:lang:ko"))
    assert msg is not None and "Hi " not in msg, msg
    # S2CFAST 11/11 (spec 8.5): the language is saved when the send is recorded.
    h.tap(OWNER, "send2client:sent")
    assert language_of(cid) == "ko"


def test_unknown_client_is_asked_once_then_remembered(h):
    """GROUPD Q1-A replaced by S2CFAST 11/11: no question; Vietnamese, then the
    language chosen with the change button is remembered once the send is recorded."""
    cid = make_client(language=None)
    first = send_taps(h, cid, h.lid)
    assert not any(PICKER in t for t in texts(first)), texts(first)
    msg = composed_text(first)
    assert msg is not None and not msg.startswith("Hi "), texts(first)
    h.tap(OWNER, "send2client:lang:pick")
    assert composed_text(h.tap(OWNER, "send2client:lang:en")) is not None
    h.tap(OWNER, "send2client:sent")
    assert language_of(cid) == "en"
    second = send_taps(h, cid, h.lid)
    msg = composed_text(second)
    assert msg is not None and msg.startswith("Hi "), texts(second)


def test_control_unknown_client_is_asked_with_five_languages(h):
    """S2CFAST 11/11: the change-language button on the composed message opens
    the screen with all five languages."""
    cid = make_client(language=None)
    out = send_taps(h, cid, h.lid)
    change = [b for e in to_user(out) for b in buttons(e) if "Đổi ngôn ngữ" in b.text]
    assert len(change) == 1, _labels(out)
    picker = h.tap(OWNER, change[0].callback_data)
    assert any(PICKER in t for t in texts(picker)), texts(picker)
    codes = [l for l in _labels(picker)]
    assert len([c for c in codes if c.split(" ", 1)[-1] in
                ("Tiếng Việt", "English", "한국어", "中文", "Русский")]) == 5, codes


def test_control_old_language_button_still_composes(h):
    """Control (green on main): an old send2client:lang:<code> button still works."""
    cid = make_client(language=None)
    send_taps(h, cid, h.lid)
    msg = composed_text(h.tap(OWNER, "send2client:lang:en"))
    assert msg is not None and msg.startswith("Hi "), msg


def test_control_other_broker_cannot_send_to_my_client(h):
    cid = make_client(language=None)
    h.tap(OTHER, f"send2client:start:{cid}")
    out = h.tap(OTHER, "send2client:done")
    assert composed_text(out, uid=OTHER) is None
    assert language_of(cid) in (None, "<no language column>")

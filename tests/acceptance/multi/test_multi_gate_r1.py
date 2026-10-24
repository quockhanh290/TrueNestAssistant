"""MULTI gate round 1: NEW tests for product bugs the gate reproduced (G1).

ACCEPTANCE FILE (R21): Codex must not edit this file; only delete a marker
line once the test passes.
NEW1 the bot template choice is lost when the broker changes language
     (feat_sendclient.s2c_lang calls prepare_send without the saved template).
NEW2 Mẫu ngắn and Mẫu nhắc xem nhà are not translated: db/send_message.TEMPLATES
     fills en, ko, zh, ru with the Vietnamese body (setdefault to vi).
NEW3 the Quay lại button of the bot template menu (send2client:backtpl) has no
     route in bot.on_callback, so the tap does nothing.
"""
import pytest

from mt_harness import Harness, buttons


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI gate r1: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _setup(h, uid):
    me = h.broker(uid)
    ids = h.listings(me, 3, "GR")
    cid = h.client(me)
    return me, ids, cid


def test_bot_template_survives_language_change(h):
    me, ids, cid = _setup(h, 7901)
    h.compose(me, cid, ids[:2], "vi")
    short_vi, _menu = h.bot_template_copy(me, "short")
    assert short_vi and "#so-sanh" not in short_vi, f"setup: Mẫu ngắn has no comparison line: {short_vi!r}"
    # Đổi ngôn ngữ on the composed screen (feat_sendclient.s2c_lang keyboard: send2client:done)
    h.tap(me, "send2client:done")
    h.tap(me, "send2client:lang:en")
    msg, _ = h.copy(me)
    assert msg, "no client message after the language change"
    # spec O3: the template choice lasts for the compose session
    assert "#so-sanh" not in msg, f"language change brought back Mẫu chào: {msg!r}"


@pytest.mark.parametrize("key", ["short", "viewing"])
@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_templates_are_translated(h, key, lang):
    me, ids, cid = _setup(h, 7911)
    s_vi, vi = h.web("POST", "/api/send/preview",
                     {"listing_ids": ids[:2], "client_id": cid, "lang": "vi", "template": key}, me)
    s_x, other = h.web("POST", "/api/send/preview",
                       {"listing_ids": ids[:2], "client_id": cid, "lang": lang, "template": key}, me)
    assert s_vi == 200 and s_x == 200, f"preview: {s_vi} {s_x}"
    first_vi = (vi.get("text") or "").splitlines()[0]
    first_x = (other.get("text") or "").splitlines()[0]
    # spec O3 / O6: all three templates in the 5 languages, translated from the Vietnamese
    assert first_x != first_vi, f"[{key}/{lang}] first line is the Vietnamese text: {first_x!r}"


def test_template_menu_back_returns_to_composed(h):
    me, ids, cid = _setup(h, 7921)
    h.compose(me, cid, ids[:2], "vi")
    h.tap(me, "send2client:tplmenu")
    since = h.tap(me, "send2client:backtpl")
    shown = [m for m in h.to(me, since) if m.get("markup") is not None]
    assert shown, "Quay lại on the template menu showed nothing"
    kb = [d for _t, d in buttons(shown[-1])]
    assert "send2client:copy" in kb, f"Quay lại must show the composed message again: {kb}"

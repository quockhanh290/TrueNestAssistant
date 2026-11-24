"""ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

KHO-A1 words and buttons: every new line in vi/en/ko/zh/ru (really translated), button labels fit the row so the
renter can tell them apart (tgkit.keyboard_policy.ROW_LABEL_LIMIT), callback_data within Telegram's 64 bytes.
"""
from kho_a1_harness import LANGS5, UID, Chat, code_of, datas, no_ops_send, pair, pick_times, prod, rw  # noqa: F401

REQUIRED = (
    "kho_a1_when_ask", "kho_a1_band_morning", "kho_a1_band_afternoon", "kho_a1_band_evening", "kho_a1_when_none",
    "kho_a1_when_too_soon", "kho_a1_when_expired", "kho_a1_contact_ask", "kho_a1_btn_telegram", "kho_a1_btn_phone",
    "kho_a1_btn_zalo", "kho_a1_btn_whatsapp", "kho_a1_contact_type", "kho_a1_contact_bad", "kho_a1_confirm_times",
    "kho_a1_confirm_contact", "kho_a1_btn_send", "kho_a1_sent", "kho_a1_no_broker",
)
SLOTS = {"handle": "@ann_rent", "channel": "Zalo", "times": "04/11 13:00", "contact": "@ann_rent", "n": 2}
SAME_EVERYWHERE = {"kho_a1_btn_zalo", "kho_a1_btn_whatsapp", "kho_a1_btn_telegram"}   # brand names may stay as is


def test_every_new_line_exists_in_five_languages_and_is_translated():
    t = prod("renter.renter_text")
    kinds = getattr(t, "KHO_A1_KINDS", None)
    assert kinds, "renter_text.KHO_A1_KINDS is missing"
    assert set(REQUIRED) <= set(kinds), sorted(set(REQUIRED) - set(kinds))
    for kind in kinds:
        english = t.get(kind, "en", **SLOTS)
        assert english.strip(), kind
        for lang in LANGS5[1:]:
            line = t.get(kind, lang, **SLOTS)          # KeyError = the language table lacks the line
            assert line.strip(), (kind, lang)
            if kind not in SAME_EVERYWHERE:
                assert line != english, (kind, lang, "not translated")
    for lang in LANGS5:
        assert "@ann_rent" in t.get("kho_a1_btn_telegram", lang, **SLOTS), lang
        assert "2" in t.get("kho_a1_sent", lang, **SLOTS), lang


def _fit(rows):
    from tgkit.keyboard_policy import labels_overflow
    return not labels_overflow(rows)


def test_buttons_fit_and_callbacks_are_short_in_every_language(rw):
    dear, _ = pair(rw)
    for i, lang in enumerate(LANGS5):
        chat = Chat(rw, uid=UID + 10 + i, code=lang)
        out = chat.start(code_of(dear))
        assert chat.draft()["step"] == "kho_when", lang
        when = [e for e in out if e.get("markup")][-1]
        assert _fit(when["markup"].inline_keyboard), (lang, [[b.text for b in r] for r in when["markup"].inline_keyboard])
        ticked = chat.tap(datas([when])[0])               # one band ticked: the mark must still fit
        marked = [e for e in ticked if e.get("markup")]
        assert marked and _fit(marked[-1]["markup"].inline_keyboard), lang
        contact = [e for e in pick_times(chat) if e.get("markup")]
        assert contact and _fit(contact[-1]["markup"].inline_keyboard), lang
        for data in datas(out + ticked + contact):
            assert len(data.encode("utf-8")) <= 64, data

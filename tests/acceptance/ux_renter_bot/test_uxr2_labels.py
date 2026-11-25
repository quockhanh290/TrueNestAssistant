"""UX bot khách đợt 2, section 6.2: short button labels.
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 6. Thừa bước" 6.2 and decision D4 (Khanh 25/11).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Rule: a label on a row of two or more buttons is at most 20 characters, a label alone on its row at most 30, counted
with len() after the slots are filled, in all five languages. Each group is measured on the row it really sits on
(spec list). kho_a1_btn_telegram carries the renter's own {handle} and is not measured.
"""
import pytest

from uxr_harness import prod  # noqa: F401

LANGS = ("en", "vi", "ru", "zh", "ko")
TWO_ROW, ONE_ROW = 20, 30


def _text():
    return prod("renter.renter_text")


def _keys(prefix):
    return sorted(k for k in _text().KINDS if k.startswith(prefix))


def _over(keys, limit):
    found = []
    for lang in LANGS:
        for key in keys:
            label = _text().get(key, lang)
            if len(label) > limit:
                found.append(f"{lang} {key} {label!r} {len(label)}/{limit}")
    return found


def _followup_button_keys():
    # answer_deposited_signed is the label the progress row really shows for "deposited" (feat_renter.followup_content)
    return [k for k in _text().FOLLOWUP_KINDS if not k.endswith("_ask")] + ["answer_deposited_signed"]


GROUPS = {
    "debrief_verdict (row of 2)": (lambda: _keys("debrief_verdict_"), TWO_ROW),
    "followup buttons (row of 1)": (_followup_button_keys, ONE_ROW),
    "khostart_btn (row of 1)": (lambda: _keys("khostart_btn_"), ONE_ROW),
    "kho_a1 phone/zalo/whatsapp (row of 3)": (
        lambda: ["kho_a1_btn_phone", "kho_a1_btn_zalo", "kho_a1_btn_whatsapp"], TWO_ROW),
    "kho_a1_btn_send (row of 1)": (lambda: ["kho_a1_btn_send"], ONE_ROW),
}


@pytest.mark.parametrize("group", sorted(GROUPS))
def test_button_labels_fit_their_row(group):
    keys_fn, limit = GROUPS[group]
    keys = keys_fn()
    assert keys, f"harness: no key found for {group}"
    over = _over(keys, limit)
    assert not over, f"{group}: {len(over)} labels too long:\n" + "\n".join(over)


D4 = {"khostart_btn_close_new": "Close old, start new", "khostart_btn_attach": "Add to my open request",
      "khostart_btn_attach_old": "Add to the old request"}


@pytest.mark.parametrize("key", sorted(D4))
def test_d4_english_short_labels(key):
    assert _text().get(key, "en") == D4[key], f"D4 en {key}: {_text().get(key, 'en')!r}"


def test_d4_vietnamese_attach_label():
    assert _text().get("khostart_btn_attach", "vi") == "Gắn vào yêu cầu đang mở", _text().get("khostart_btn_attach", "vi")

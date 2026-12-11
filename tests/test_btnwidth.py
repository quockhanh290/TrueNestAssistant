"""BTNWIDTH (Khanh 16/11): one-per-row numbered buttons show what the button can hold.

Measured on Telegram Web at 390px: a one-per-row button holds 34-39 characters,
but the bot cut names at 20-24 ("1. 1PN · Hà Kỳ Ngộ, Sơ…").  These tests pin:
- a real listing label that fits the button is shown in full;
- a label longer than the button is still cut with "…" and listed in full in the text;
- no caller passes its own small limit again.
"""
import ast
import pathlib

from intake import feat_intake
from tgkit import keyboard_policy
from tgkit.keyboard_policy import (
    MARKED_LABEL_MAX, NUM_LABEL_MAX, ROW_LABEL_LIMIT, labels_overflow, numbered_label)
from telegram import InlineKeyboardButton

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHORT = "1PN · Hà Kỳ Ngộ, Sơn Trà · 14tr"            # 31 ký tự, vừa nút trên 390px
LONG = "2PN · Khuê Mỹ Đông 7, Ngũ Hành Sơn · 14tr nội thất"


def test_measured_label_fits_in_full():
    assert numbered_label(1, SHORT) == "1. " + SHORT
    assert len(numbered_label(9, "x" * 60)) <= ROW_LABEL_LIMIT[1]
    marked = "🏠 " + numbered_label(9, "x" * 60, MARKED_LABEL_MAX)
    assert len(marked) <= ROW_LABEL_LIMIT[1]


def test_limits_follow_measurement():
    # 390px Telegram Web: one button holds >= 34 characters on one line.
    assert NUM_LABEL_MAX + len("1. ") >= 34
    assert ROW_LABEL_LIMIT[1] <= 39
    assert ROW_LABEL_LIMIT[1] >= NUM_LABEL_MAX + len("1. ")


def test_overflow_check_matches_one_row_width():
    ok = [[InlineKeyboardButton("1. " + SHORT, callback_data="a")]]
    too_long = [[InlineKeyboardButton("1. " + LONG, callback_data="a")]]
    assert not labels_overflow(ok)
    assert labels_overflow(too_long)


def test_photo_choice_button_shows_full_label_and_cuts_long_one():
    targets = [{"kind": "draft", "id": "d1", "label": SHORT},
               {"kind": "draft", "id": "d2", "label": LONG}]
    rows, body = feat_intake._photo_choice_rows(targets, "h1")
    texts = [r[0].text for r in rows]
    assert texts[0] == "1. " + SHORT
    assert texts[1].startswith("2. 2PN · Khuê Mỹ Đông 7") and texts[1].endswith("…")
    assert len(texts[1]) <= ROW_LABEL_LIMIT[1]
    assert "2. " + LONG in body


def _numbered_label_calls():
    calls = []
    for path in sorted(ROOT.rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests", ".coord", "scripts", "venv", ".venv", ".git", ".claude", "ui/")):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and getattr(node.func, "id", getattr(node.func, "attr", "")) == "numbered_label"):
                calls.append((rel, node))
    return calls


def test_no_caller_hard_codes_a_small_limit():
    calls = _numbered_label_calls()
    assert len(calls) >= 6, calls
    bad = []
    for rel, node in calls:
        limit = node.args[2] if len(node.args) > 2 else next(
            (k.value for k in node.keywords if k.arg == "max_len"), None)
        if isinstance(limit, ast.Constant):
            bad.append(f"{rel}:{node.lineno} max_len={limit.value}")
    assert not bad, bad


def test_module_constants_exported():
    assert keyboard_policy.MARKED_LABEL_MAX == NUM_LABEL_MAX - 3

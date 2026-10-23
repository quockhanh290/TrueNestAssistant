"""Shared Telegram inline-keyboard limits for BTN6.

Telegram messages must carry no more than six inline buttons, with no more
than three buttons in a row.  Long lists are deliberately truncated here;
callers provide a mini-app URL or a continuation callback for the rest.
"""
from telegram import InlineKeyboardButton, WebAppInfo

MAX_BUTTONS = 6
MAX_PER_ROW = 3


def cap_rows(rows, *, more_url=None, more_callback=None, more_text="Xem thêm",
             keep_tail=0):
    """Keep a keyboard within BTN6 while retaining row/button structure.

    The first five buttons remain actionable.  The sixth slot is reserved for
    the continuation action, when supplied.  Existing callback data is not
    changed for buttons that remain visible.
    """
    flat = [button for row in rows for button in row]
    tail = flat[-keep_tail:] if keep_tail else []
    head = flat[:-keep_tail] if keep_tail else flat
    slots = MAX_BUTTONS - len(tail) - (1 if (more_url or more_callback) else 0)
    flat = head[:max(0, slots)] + tail
    if more_url:
        flat.append(InlineKeyboardButton(more_text, web_app=WebAppInfo(url=more_url)))
    elif more_callback:
        flat.append(InlineKeyboardButton(more_text, callback_data=more_callback))
    return [flat[i:i + MAX_PER_ROW] for i in range(0, len(flat), MAX_PER_ROW)]


def assert_capped(markup):
    """Test/runtime assertion for a built markup."""
    rows = markup.inline_keyboard
    assert sum(len(row) for row in rows) <= MAX_BUTTONS
    assert all(len(row) <= MAX_PER_ROW for row in rows)
    return markup

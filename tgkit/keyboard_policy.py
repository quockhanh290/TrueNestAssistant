"""Shared Telegram inline-keyboard limits for BTN6.

Telegram messages must carry no more than six inline buttons, with no more
than three buttons in a row.  Long lists are deliberately truncated here;
callers provide a mini-app URL or a continuation callback for the rest.
"""
import logging

from telegram import InlineKeyboardButton, WebAppInfo

log = logging.getLogger("linh")

MAX_BUTTONS = 6
MAX_PER_ROW = 3

# BTNFIT: a button label that does not fit the button is cut by Telegram, so
# the broker cannot tell two items apart.  Visible widths (characters) for
# 1 / 2 / 3 buttons in a row.  BTNWIDTH (Khanh 16/11): measured on Telegram
# Web at 390px (button 285 / 141 / 94 px, font 500 14px Roboto, real listing
# labels): one button per row holds 34-39 characters on one line, two hold
# 17-18, three hold 9-12.  The one-per-row limit was a 28 guess that cut
# labels the button could show.  Native iOS/Android clients are not measured.
ROW_LABEL_LIMIT = {1: 39, 2: 18, 3: 12}
APP_HINT_TEXT = "📱 Xem đầy đủ trong app"
APP_HINT_TEXT_EN = "📱 See everything in the app"
# Name part of a numbered one-per-row button: "n. " + 36 chars = 39 (STAGEFIX 16/11: 34 cut "6,5tr" to "6,5…" with 50px still free).
NUM_LABEL_MAX = 36
# Same with a leading emoji/mark ("🏠 ", "✅ "): an emoji is about two
# characters wide, so the name gives up three.
MARKED_LABEL_MAX = NUM_LABEL_MAX - 3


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
    cut = len(head) - max(0, slots)
    if cut > 0:
        log.warning("keyboard_policy.cap_rows: cut %d button(s) silently "
                    "(more_url=%s)", cut, bool(more_url))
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


def numbered_label(number, label, max_len=NUM_LABEL_MAX):
    """Short button label "3. Nguyen Van A" for an item that the message
    text lists in full under the same number."""
    label = " ".join(str(label or "").split())
    if len(label) > max_len:
        label = label[:max_len - 1].rstrip() + "…"
    return f"{number}. {label}".rstrip()


def labels_overflow(rows):
    """True when some button label is wider than its row can show."""
    for row in rows:
        limit = ROW_LABEL_LIMIT.get(len(row), ROW_LABEL_LIMIT[3])
        for button in row:
            if len(button.text or "") > limit:
                return True
    return False


def with_app_hint(rows, url, *, keep_tail=0, force=False, text=APP_HINT_TEXT):
    """Keep the row layout and add one "view everything in the app" row.

    The row is added when a label does not fit its button, the list is longer
    than BTN6 allows, or ``force``.  It goes before the last ``keep_tail``
    rows (Back/Menu) and takes one of the six slots.  Working buttons always
    win: when the keyboard has no free slot the hint is skipped and a warning
    is logged, so callers must show at most ``MAX_BUTTONS - 1 - tail`` items
    (see ``item_budget``).
    """
    rows = [list(row) for row in rows]
    total = sum(len(row) for row in rows)
    already = any(
        getattr(button.web_app, "url", None) == url
        for row in rows for button in row if button.web_app)
    needed = force or total > MAX_BUTTONS or labels_overflow(rows)
    if not needed or already:
        return rows
    if total >= MAX_BUTTONS:
        log.warning("keyboard_policy.with_app_hint: %d buttons, no free slot, "
                    "hint skipped (%s)", total, url)
        return rows
    pos = len(rows) - keep_tail
    hint = [InlineKeyboardButton(text, web_app=WebAppInfo(url=url))]
    return rows[:pos] + [hint] + rows[pos:]


def item_budget(other_buttons=1):
    """How many one-button item rows fit next to ``other_buttons`` fixed
    buttons (Back, Cancel, nav...) once the app-hint slot is reserved."""
    return max(1, MAX_BUTTONS - 1 - other_buttons)

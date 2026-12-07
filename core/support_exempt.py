"""06/12: the one door a BANNED account may still use - the /hotro support command and its reply flow.

Every bot-side ban gate asks is_support_exempt(update, ctx) first; True = let the update through.
Never raises: anything unreadable counts as "not exempt" (a ban is never lifted by a malformed update).
"""

import time

SUPPORT_COMMAND = "/hotro"
SUPPORT_COMMANDS = ("/hotro", "/baoloi")        # HOTRO 07/12: /baoloi là tên khác của /hotro
SUPPORT_CALLBACK_PREFIX = "hotro:"
SUPPORT_FLAG = "hotro_active"


def _is_command(text):
    parts = (text or "").strip().split(None, 1)
    if not parts:
        return False
    head = parts[0].lower()
    return any(head == c or head.startswith(c + "@") for c in SUPPORT_COMMANDS)


def is_support_exempt(update, ctx=None) -> bool:
    try:
        msg = getattr(update, "message", None)
        text = getattr(msg, "text", None) if msg is not None else None
        if isinstance(text, str) and _is_command(text):
            return True
        cq = getattr(update, "callback_query", None)
        data = getattr(cq, "data", None) if cq is not None else None
        if isinstance(data, str) and data.startswith(SUPPORT_CALLBACK_PREFIX):
            return True
        user_data = getattr(ctx, "user_data", None) if ctx is not None else None
        flag = user_data.get(SUPPORT_FLAG) if user_data is not None else None
        if flag is True:
            return True
        if isinstance(flag, (int, float)) and not isinstance(flag, bool) and flag > time.time():
            return True                         # HOTRO: the flag holds the wait's end; an expired wait is no door
    except Exception:
        return False
    return False

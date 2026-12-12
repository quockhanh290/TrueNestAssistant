"""Mask contact details before listing text crosses an AI network boundary."""
from __future__ import annotations

import re


_EMAIL = re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_LINK = re.compile(
    r"(?i)(?<!\w)(?:https?://|www\.|zalo\.me/|wa\.me/|fb\.com/|facebook\.com/|m\.me/)\S+"
)
_SEP = r"(?:, |[ .,\-])"
_PHONE = re.compile(
    rf"(?<!\d)(?:\+?84|0){_SEP}?(?:[35789](?:{_SEP}?\d){{8}}|2(?:{_SEP}?\d){{9}})(?!\d)"
)


def mask(text: str) -> str:
    """Replace links, email addresses, and Vietnamese phone-shaped numbers."""
    value = str(text or "")
    value = _LINK.sub("[LINK]", value)
    value = _EMAIL.sub("[EMAIL]", value)
    return _PHONE.sub("[SĐT]", value)

"""BRIDGEEMOJI (Khanh 28/11): numbered choices on the Zalo / WhatsApp bridge.

One place for how a choice number is WRITTEN (1..9 keycap emoji, 10 the ten keycap, 11+ plain
"11.") and how a typed number is READ ("1", "1.", the keycap and the ten keycap all mean the
same). Imported by intake/bridge_relay.py, bridge_save.py and whatsapp_bridge/bridge.py; the
Zalo JS only needs the reading side for its "short answer" test (zalo_bridge/core.js)."""
from __future__ import annotations

import re

_KEYCAP = "\ufe0f\u20e3"
TEN = "\U0001F51F"
_READ = re.compile(r"\s*(?:(\d+)\.?|(\d)\ufe0f?\u20e3|(" + TEN + r"))\s*")
_PREFIX = re.compile(r"^\s*(?:\d+[.)]|\d\ufe0f?\u20e3|" + TEN + r")\s*")


def format_number(n: int) -> str:
    """Marker put before choice n: keycap for 1-9, the ten keycap for 10, "11." from 11 on."""
    n = int(n)
    if 1 <= n <= 9:
        return f"{n}{_KEYCAP}"
    if n == 10:
        return TEN
    return f"{n}."


def format_choice(n: int, label: str) -> str:
    return f"{format_number(n)} {label}"


def parse_number(text) -> int | None:
    """The number a broker typed ("1", "1.", keycap, ten keycap), or None for anything else."""
    m = _READ.fullmatch("" if text is None else str(text))
    if not m:
        return None
    return int(m.group(1) or m.group(2)) if (m.group(1) or m.group(2)) else 10


def strip_number_prefix(label: str) -> str:
    """Drop a leading "1. " / "1) " / keycap the bot itself put in front of a label."""
    return _PREFIX.sub("", str(label or ""))

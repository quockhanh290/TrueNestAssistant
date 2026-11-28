"""LINKQR (Khanh 28/11): one QR maker for the mini app (data URL) and the bot (PNG bytes).

The QR is drawn on the server with segno (pure Python, pinned in requirements.txt),
so the mini app loads no CDN and the bot and the app show the very same picture.
"""
from __future__ import annotations

import base64
import io

import segno


def qr_png(url: str, scale: int = 8, border: int = 2) -> bytes:
    """PNG bytes of a QR code holding exactly `url`, or b"" when there is no url."""
    if not url:
        return b""
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="png", scale=scale, border=border)
    return buf.getvalue()


def qr_data_url(url: str) -> str:
    """"data:image/png;base64,..." for an <img src>, or "" when there is no url."""
    png = qr_png(url)
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii") if png else ""

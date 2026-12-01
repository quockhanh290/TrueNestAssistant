"""DEBTGATE (Khanh 01/12/2026): one AI look at the photo a broker uploads as a transfer bill.

classify_bill(photo_bytes) -> "bill" | "not_bill" | "unavailable".
"unavailable" covers every failure (no key, budget cap, network, unreadable answer): the caller then still
sends the photo to the admin, marked "AI chưa xem được". Same call model and cost cap as ai/listing_ai.py
(ai_budget reserve/settle), model claude-haiku-5-5."""
from __future__ import annotations

import base64
import json
import logging
import os
import time
import urllib.request
from io import BytesIO

from ai.anthropic_headers import anthropic_headers

log = logging.getLogger(__name__)

_MODEL = "claude-haiku-5-5"
_URL = "https://api.anthropic.com/v1/messages"
_VERSION = "2023-06-01"
_MAX_SIDE = 1568
_PROMPT = (
    "You check one image uploaded by a real-estate broker in Vietnam as proof of a bank transfer. "
    "Answer with exactly one JSON object: {\"is_bill\": true} if the image is a screenshot or photo of a bank or "
    "e-wallet transfer confirmation (it shows an amount and a transfer note, from a banking or MoMo/ZaloPay "
    "type app or a bank receipt), otherwise {\"is_bill\": false}. No other text.")


def _shrunk_jpeg(photo):
    """The bill as a JPEG of at most 1568 px on the long side (smaller, cheaper request)."""
    from PIL import Image
    with Image.open(BytesIO(photo)) as image:
        image = image.convert("RGB")
        image.thumbnail((_MAX_SIDE, _MAX_SIDE))
        out = BytesIO()
        image.save(out, "JPEG", quality=85)
        return out.getvalue()


def classify_bill(photo):
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return "unavailable"
    from ai import ai_budget, ai_health
    ticket = ai_budget.reserve("bill_vision")
    if ticket is None:
        return "unavailable"
    started = time.monotonic()
    input_tokens = output_tokens = 0
    ok = False
    try:
        data = base64.b64encode(_shrunk_jpeg(bytes(photo))).decode("ascii")
        payload = json.dumps({
            "model": _MODEL, "max_tokens": 40, "system": _PROMPT,
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}},
                {"type": "text", "text": "Is this a bank transfer bill?"}]}],
        }).encode("utf-8")
        req = urllib.request.Request(_URL, data=payload, method="POST", headers=anthropic_headers(key, _VERSION))
        with urllib.request.urlopen(req, timeout=20) as response:
            answer = json.loads(response.read().decode("utf-8"))
        ai_health.ok("bill_vision")
        usage = answer.get("usage") if isinstance(answer, dict) else None
        if isinstance(usage, dict):
            input_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)
        raw = next((p.get("text") for p in answer.get("content", [])
                    if isinstance(p, dict) and p.get("type") == "text"), None)
        if not isinstance(raw, str):
            return "unavailable"
        start, end = raw.find("{"), raw.rfind("}")
        verdict = json.loads(raw[start:end + 1]).get("is_bill") if 0 <= start < end else None
        if not isinstance(verdict, bool):
            return "unavailable"
        ok = True
        return "bill" if verdict else "not_bill"
    except Exception as exc:
        try:
            ai_health.failed("bill_vision", exc, started=started)
        except Exception:
            pass
        log.warning("bill vision failed: %s", type(exc).__name__)
        return "unavailable"
    finally:
        ai_budget.settle(ticket, _MODEL, input_tokens, output_tokens, ok=ok)

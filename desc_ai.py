"""RAWDESC: ask Claude for 1-3 Vietnamese sentences about what a forwarded post says beyond the bot lines.

Same shape as reply_ai.py (a fourth copy of the urllib call on purpose: merging the clients is its own lane).
Never logs the API key, the post text or the answer.
"""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.request
from pathlib import Path

MODEL = "claude-haiku-5-5"
URL = "https://api.anthropic.com/v1/messages"
VERSION = "2023-06-01"
MAX_TOKENS = 300
TIMEOUT = 12
_LAST_COST_USD = 0.0


def last_cost_usd():
    return _LAST_COST_USD


def _sentences(raw):
    """Pull ``{"sentences": [str, ...]}`` out of the model text; None when the shape is wrong."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        return None
    value = json.loads(raw[start:end + 1])
    items = value.get("sentences") if isinstance(value, dict) else None
    if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
        return None
    return items


def call_model(source, known, *, timeout=TIMEOUT):
    """Return the model's sentences (possibly an empty list), or None on any failure."""
    global _LAST_COST_USD
    _LAST_COST_USD = 0.0
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    started = time.monotonic()
    try:
        system = (Path(__file__).with_name("data") / "desc_ai_prompt.txt").read_text(encoding="utf-8")
        body = json.dumps({
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "thinking": {"type": "disabled"},
            "system": system,
            "messages": [{"role": "user", "content": json.dumps(
                {"source": source or "", "known": known or {}},
                ensure_ascii=False, separators=(",", ":"))}],
        }, ensure_ascii=False).encode("utf-8")
        headers = {"content-type": "application/json", "x-api-key": key,
                   "anthropic-version": VERSION}
        workspace = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
        if workspace:
            headers["anthropic-workspace-id"] = workspace
        request = urllib.request.Request(URL, data=body, method="POST", headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data.get("content") if isinstance(data, dict) else None
        raw = next((part.get("text") for part in (content or [])
                    if isinstance(part, dict) and part.get("type") == "text"), None)
        usage = data.get("usage") if isinstance(data, dict) else {}
        input_tokens = int((usage or {}).get("input_tokens") or 0)
        output_tokens = int((usage or {}).get("output_tokens") or 0)
        # Haiku 5.5 list price, $0.10 in / $0.50 out per million (same figure as reply_ai.py).
        _LAST_COST_USD = (input_tokens * 0.10 + output_tokens * 0.50) / 1_000_000
        result = _sentences(raw) if isinstance(raw, str) else None
        logging.getLogger(__name__).info(
            "desc_ai latency=%.3f input_tokens=%s output_tokens=%s cost_usd=%.6f valid=%s",
            time.monotonic() - started, input_tokens, output_tokens, _LAST_COST_USD,
            result is not None)
        return result
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "desc_ai failed latency=%.3f error=%s", time.monotonic() - started, type(exc).__name__)
        return None

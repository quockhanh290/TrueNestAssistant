"""RAWDESC3: ask Claude for a list of features ({"vi", "quote"}) found in a forwarded post; the machine checks them.

Same shape as reply_ai.py (a fourth copy of the urllib call on purpose: merging the clients is its own lane).
Never logs the API key, the post text or the answer.
"""

from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401

import json
import logging
import os
import time
import urllib.request
from pathlib import Path

MODEL = "claude-haiku-5-5"
URL = "https://api.anthropic.com/v1/messages"
VERSION = "2023-06-01"
MAX_TOKENS = 1600
TIMEOUT = 25
_LAST_COST_USD = 0.0


def last_cost_usd():
    return _LAST_COST_USD


def _features(raw):
    """Pull the ``features`` list out of ``{"features": [...]}``; None when the shape is wrong.
    Elements are returned as they are: a broken element is dropped later, it does not spoil the answer."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        return None
    value = json.loads(raw[start:end + 1])
    items = value.get("features") if isinstance(value, dict) else None
    if not isinstance(items, list):
        return None
    return items


def call_model(source, known, *, timeout=TIMEOUT):
    """Return the model's raw feature list (possibly empty), or None on any failure."""
    global _LAST_COST_USD
    _LAST_COST_USD = 0.0
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    import ai_budget
    ticket = ai_budget.reserve("desc_ai")
    if ticket is None:
        return None
    started = time.monotonic()
    input_tokens = output_tokens = 0
    try:
        system = (Path(__file__).resolve().parent.parent.joinpath("data") / "desc_ai_prompt.txt").read_text(encoding="utf-8")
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
        result = _features(raw) if isinstance(raw, str) else None
        logging.getLogger(__name__).info(
            "desc_ai latency=%.3f input_tokens=%s output_tokens=%s cost_usd=%.6f valid=%s",
            time.monotonic() - started, input_tokens, output_tokens, _LAST_COST_USD,
            result is not None)
        return result
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "desc_ai failed latency=%.3f error=%s", time.monotonic() - started, type(exc).__name__)
        return None
    finally:
        ai_budget.settle(ticket, MODEL, input_tokens, output_tokens)

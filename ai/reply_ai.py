"""Opt-in Claude classifier for ambiguous short broker replies."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import urllib.request
from pathlib import Path

from db.reply_log import mask_phones


MODEL = "claude-haiku-5-5"
URL = "https://api.anthropic.com/v1/messages"
VERSION = "2023-06-01"
MAX_TOKENS = 400
TIMEOUT = 4.0
INTENTS = frozenset({
    "supplement", "correct", "conflict", "status_update", "new_listing",
    "renter_request", "unclear",
})
# BRIDGELANE 27/11: per thread. understand_reply runs in to_thread workers, so two brokers'
# calls overlap; a module global let one broker's cost be recorded against the other.
_COST = threading.local()


def enabled():
    from db import settings
    return settings.get("REPLY_AI")


def last_cost_usd():
    return getattr(_COST, "usd", 0.0)


def _mask(value):
    if isinstance(value, dict):
        return {key: _mask(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_mask(item) for item in value]
    return mask_phones(value) if isinstance(value, str) else value


def _clean_result(value):
    if not isinstance(value, dict) or value.get("intent") not in INTENTS:
        return None
    if not isinstance(value.get("fields"), dict):
        return None
    return {"intent": value["intent"], "fields": value["fields"]}


def call_model(context, text, *, timeout=TIMEOUT):
    """Return a validated classification, swallowing all API failures."""
    _COST.usd = 0.0
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    from db import vntime
    template = (Path(__file__).resolve().parent.parent.joinpath("data") / "reply_ai_prompt.txt").read_text(
        encoding="utf-8")
    system = template.replace("{today}", vntime.today().isoformat())
    body = json.dumps({
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "thinking": {"type": "disabled"},
        "system": system,
        "messages": [{"role": "user", "content": json.dumps(
            {"context": _mask(context or {}), "text": mask_phones(text)},
            ensure_ascii=False, separators=(",", ":"))}],
    }, ensure_ascii=False).encode("utf-8")
    headers = {
        "content-type": "application/json", "x-api-key": key,
        "anthropic-version": VERSION,
    }
    workspace = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
    if workspace:
        headers["anthropic-workspace-id"] = workspace
    from ai import ai_budget
    ticket = ai_budget.reserve("reply_ai")
    if ticket is None:
        return None
    started = time.monotonic()
    input_tokens = output_tokens = 0
    ok = False                # OPSACT S21: True only when the answer was usable
    try:
        request = urllib.request.Request(URL, data=body, method="POST", headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        usage = data.get("usage") if isinstance(data, dict) else {}
        input_tokens = int((usage or {}).get("input_tokens") or 0)
        output_tokens = int((usage or {}).get("output_tokens") or 0)
        content = data.get("content") if isinstance(data, dict) else None
        raw = next((part.get("text") for part in (content or [])
                    if isinstance(part, dict) and part.get("type") == "text"), None)
        if not isinstance(raw, str):
            return None
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < start:
            return None
        result = _clean_result(json.loads(raw[start:end + 1]))
        ok = result is not None
        # Haiku 5.5 list price, $0.10 in / $0.50 out per million (was logged
        # at 2/10, 20x high).  The daily caps count calls, not this figure.
        _COST.usd = (input_tokens * 0.10 + output_tokens * 0.50) / 1_000_000
        logging.getLogger(__name__).info(
            "reply_ai latency=%.3f input_tokens=%s output_tokens=%s cost_usd=%.6f intent=%s",
            time.monotonic() - started, input_tokens, output_tokens,
            _COST.usd,
            result.get("intent") if result else "invalid")
        return result
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "reply_ai failed latency=%.3f error=%s",
            time.monotonic() - started, type(exc).__name__)
        return None
    finally:
        ai_budget.settle(ticket, MODEL, input_tokens, output_tokens, ok=ok)

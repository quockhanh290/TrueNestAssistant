"""SEC8: one cheap Haiku 5.5 pass that sorts the lines of a forwarded rental post into keep / drop / machine.

The model answers with line INDEXES only ({"keep": [int], "machine": [int]}); it can never add a word to the text.
Same urllib shape as desc_ai.py. Never logs the API key, the post text or the answer.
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
MAX_TOKENS = 400
TIMEOUT = 15
MAX_UNITS = 120
MAX_CHARS = 8000
_LAST_COST_USD = 0.0


def last_cost_usd():
    return _LAST_COST_USD


def _indexes(value, n):
    """Unique valid indexes of a model list (bool, float, str, negative, >= n are ignored); None when not a list."""
    if not isinstance(value, list):
        return None
    out = set()
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            continue
        if 0 <= item < n:
            out.add(item)
    return out


def parse_answer(raw, n):
    """{"keep": set, "machine": set} from the model text, or None when the answer is not usable."""
    if not isinstance(raw, str):
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        value = json.loads(raw[start:end + 1])
    except ValueError:
        return None
    if not isinstance(value, dict):
        return None
    keep = _indexes(value.get("keep"), n)
    if not keep:                    # not a list, or nothing valid in it: treated as a failed answer
        return None
    machine = _indexes(value.get("machine"), n) or set()
    return {"keep": keep, "machine": machine}


def classify(units, *, timeout=TIMEOUT):
    """Ask the model which of ``units`` to keep. {"keep": set, "machine": set} or None on any failure / block."""
    global _LAST_COST_USD
    _LAST_COST_USD = 0.0
    units = list(units or [])
    if not units or len(units) > MAX_UNITS or sum(len(u) for u in units) > MAX_CHARS:
        return None
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    from ai import ai_budget
    ticket = ai_budget.reserve("line_ai")
    if ticket is None:
        return None
    started = time.monotonic()
    input_tokens = output_tokens = 0
    ok = False                # OPSACT S21: True only when the answer was usable
    try:
        system = (Path(__file__).resolve().parent.parent.joinpath("data") / "line_keep_prompt.txt").read_text(encoding="utf-8")
        body = json.dumps({
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "thinking": {"type": "disabled"},
            "system": system,
            "messages": [{"role": "user", "content": json.dumps(
                {"lines": [f"{i}: {u}" for i, u in enumerate(units)]},
                ensure_ascii=False, separators=(",", ":"))}],
        }, ensure_ascii=False).encode("utf-8")
        headers = {"content-type": "application/json", "x-api-key": key, "anthropic-version": VERSION}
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
        _LAST_COST_USD = (input_tokens * 0.10 + output_tokens * 0.50) / 1_000_000
        result = parse_answer(raw, len(units))
        ok = result is not None
        logging.getLogger(__name__).info(
            "line_ai latency=%.3f input_tokens=%s output_tokens=%s cost_usd=%.6f valid=%s",
            time.monotonic() - started, input_tokens, output_tokens, _LAST_COST_USD, result is not None)
        return result
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "line_ai failed latency=%.3f error=%s", time.monotonic() - started, type(exc).__name__)
        return None
    finally:
        ai_budget.settle(ticket, MODEL, input_tokens, output_tokens, ok=ok)

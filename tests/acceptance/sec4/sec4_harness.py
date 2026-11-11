"""SEC4 acceptance harness (round 0, Opus, 11/11/2026). Spec: tests/acceptance/sec4/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: every world is reused from an earlier lane.
* ``world`` (RAWDESC): own temporary SQLite file (checked != broker_bot.db), urllib.request.urlopen = FakeAnthropic,
  real HTTPS refused.  ``world.ai.reply`` may be a callable(body) -> model text.
* ``lai`` (SEC2): the listing AI reader on top of ``world``; ``lai.answer(fields)`` sets the fake model answer.
* ``env`` (CB1 / SEC2 section B): the renter bot with fake Telegram objects; ``env.ai(*replies)`` = fake model.
* ``bot_world`` (SEC3b): the broker bot (real bot.on_text) on its own SQLite file, nothing reaches Telegram.
Test cases are written by the gate for this lane; none is copied from the expired holdout set 2.
"""
import importlib
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec2"), str(HERE.parent / "sec3b"), str(HERE.parent / "rawdesc"),
          str(HERE.parent / "clientbot"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import world  # noqa: E402,F401
from sec2_harness import (LANGS, TG_CODE, U1, ai_quota_rows, env, lai, snapshot, texts)  # noqa: E402,F401
from sec3b_harness import REDIRECT_VI, bot_world, events, strikes  # noqa: E402,F401


def need(module, attr=None):
    """New SEC4 product code: missing = a clear failure in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (SEC4 spec): {exc}")
    if attr is not None and not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (SEC4 spec)")
    return getattr(mod, attr) if attr else mod


def clean(text):
    from db import descsrc
    return descsrc.clean_public_text(text)


def sequence(*texts_out):
    """A fake-model reply function: the i-th call answers texts_out[i] (the last one repeats)."""
    left = list(texts_out)

    def reply(_body):
        return left.pop(0) if len(left) > 1 else left[0]
    return reply


def renter_read(**extra):
    """The JSON the renter demand model answers: the four fields of SEC2 plus SEC4 keys."""
    base = {"max_price_vnd": None, "bedrooms": None, "districts": None, "move_in": None}
    base.update(extra)
    return base


def read_listing(lai, text):
    result = lai.la.read_listing(text, photo_count=1)
    return result["fields"], result.get("confidence", {})


def system_of(body):
    system = body.get("system")
    if isinstance(system, list):
        return "\n".join(str(part.get("text", "")) for part in system if isinstance(part, dict))
    return system if isinstance(system, str) else ""


def json_dump(value):
    return json.dumps(value, ensure_ascii=False)

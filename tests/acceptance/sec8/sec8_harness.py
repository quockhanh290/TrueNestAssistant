"""SEC8 acceptance harness (round 0, Opus, 12/11/2026). Spec: tests/acceptance/sec8/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Reuses the RAWDESC / DESCSRC worlds: own SQLite file per test (config.DB_PATH checked != broker_bot.db),
urllib.request.urlopen replaced by FakeAnthropic, every real HTTPS connection refused, LISTING_AI=0.
Nothing here calls the network or a real AI.

The fake model is ROUTED by what the app sends (spec 2.3 / 2.4):
* line keeper request: user message is JSON {"lines": ["0: <unit>", "1: <unit>", ...]}
  -> answered by ``KeeperPolicy`` (indexes only, like the real prompt asks).
* description request (desc_ai, unchanged): user message is JSON {"source": ..., "known": ...}
  -> answered with every catalog feature whose quote is inside the source the app sent.
So a feature can only reach the description when its line reached desc_ai.

Carriers are real RID posts (secfix/data/parsegold_posts.json, PARSEGOLD 11/11).
"""
import importlib
import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "descsrc"), str(HERE.parent / "rawdesc"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from rawdesc_harness import BROKER, OTHER, Query, buttons, http_error, world  # noqa: E402,F401
from descsrc_harness import app, bot_press, get, source_of  # noqa: E402,F401

DATA = HERE / "data"
GOLD_DATA = HERE.parent / "secfix" / "data"

# Real RID post (PARSEGOLD rid:grp:28735442466109288), one physical line with emoji bullets.
CARRIER_ID = "rid:grp:28735442466109288"
CARRIER_PARSED = {
    "price_vnd": 12_000_000, "bedrooms": 1, "property_type": "apartment", "street": "An Thuong 21",
    "ward": "Mỹ An", "district": "Ngũ Hành Sơn", "furnishing": "full",
}
# Feature catalog for the fake desc_ai: quote (verbatim in the carrier) -> Vietnamese phrase.
CATALOG = [
    {"vi": "gần biển Mỹ Khê", "quote": "Close to My Khe Beach"},
    {"vi": "không gian sống sáng và thoáng", "quote": "Bright and airy living space"},
]
BEACH, AIRY = CATALOG[0]["vi"], CATALOG[1]["vi"]
AIRY_LINE = "Bright and airy living space"
AD_LINE = "I will support the search for free"          # an agent advert sentence: not home information


def need(module, attr=None):
    """Missing new code = AssertionError in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        raise AssertionError(f"{module} chưa có (SEC8 spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        raise AssertionError(f"{module}.{attr} chưa có (SEC8 spec)")
    return getattr(mod, attr)


def load(name, folder=DATA):
    return json.loads((folder / name).read_text(encoding="utf-8"))


_POSTS = None


def posts():
    global _POSTS
    if _POSTS is None:
        _POSTS = load("parsegold_posts.json", GOLD_DATA)
    return _POSTS


def post(pid):
    return next(p["text"] for p in posts() if p["id"] == pid)


def carrier(extra=None, same_line=False):
    """The carrier post, optionally with ``extra`` on its own line after the title (or glued to the end)."""
    raw = post(CARRIER_ID)
    if extra is None:
        return raw
    if same_line:
        return raw.replace("ready to move in", "ready to move in " + extra, 1)
    first, rest = raw.split(" 📍 ", 1)
    return first + "\n" + extra + "\n📍 " + rest


def norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


# --- fake model routing --------------------------------------------------------------------------------------
def _user_json(body):
    msgs = body.get("messages") or []
    content = msgs[0].get("content") if msgs else ""
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    try:
        return json.loads(content)
    except Exception:
        return {}


def keeper_lines(body):
    """[(index, text)] of a line keeper request, [] when the body is not one."""
    value = _user_json(body)
    out = []
    for item in value.get("lines") or []:
        m = re.match(r"^\s*(\d+)\s*:\s?(.*)$", str(item), re.S)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def is_keeper(body):
    return "lines" in _user_json(body)


class KeeperPolicy:
    """drop = substrings that make the fake drop a line; machine = substrings that also flag it as machine.
    ``raw`` (str/Exception/callable) overrides the answer completely (garbage, error)."""

    def __init__(self, drop=(), machine=(), raw=None):
        self.drop, self.machine, self.raw = list(drop), list(machine), raw

    def answer(self, body):
        if self.raw is not None:
            return self.raw(body) if callable(self.raw) else self.raw
        keep, mach = [], []
        for i, text in keeper_lines(body):
            if any(s in text for s in self.machine):
                mach.append(i)
            elif not any(s in text for s in self.drop):
                keep.append(i)
        return json.dumps({"keep": keep, "machine": mach})


def install(w, policy=None, catalog=CATALOG):
    """Route the world's FakeAnthropic: keeper requests -> policy, desc_ai requests -> catalog features."""
    policy = policy or KeeperPolicy()
    w.keeper = policy

    def reply(body):
        if is_keeper(body):
            return policy.answer(body)
        src = norm(_user_json(body).get("source", ""))
        return [dict(f) for f in catalog if norm(f["quote"]) in src]
    w.ai.reply = reply
    return policy


def keeper_calls(w):
    return [b for b in w.ai.calls if is_keeper(b)]


def desc_calls(w):
    return [b for b in w.ai.calls if not is_keeper(b)]


def desc_source_sent(w, i=-1):
    calls = desc_calls(w)
    assert calls, "desc_ai was never called"
    return _user_json(calls[i]).get("source", "")


def listing(w, raw=None, parsed=None):
    return w.listing(raw=carrier() if raw is None else raw,
                     parsed=CARRIER_PARSED if parsed is None else parsed, description="")


# --- product entry points (spec 2) -----------------------------------------------------------------------------
def keep(raw, **kw):
    return need("db.rawdesc", "keep_info_lines")(raw, **kw)


def units(raw):
    return need("db.rawdesc", "source_units")(raw)


def preview(broker, lid, add=None):
    from db import rawdesc
    if add is None:
        return rawdesc.preview_rewrite(broker, lid)
    try:
        return rawdesc.preview_rewrite(broker, lid, add=add)
    except TypeError as exc:
        raise AssertionError(f"preview_rewrite(..., add=) chưa có (SEC8 spec 4.1): {exc}")


def dropped_texts(result):
    return [norm(d.get("text")) for d in (result.get("dropped") or [])]


def dropped_item(result, needle):
    for d in result.get("dropped") or []:
        if needle in norm(d.get("text")):
            return d
    return None


def must_drop(result, needle):
    item = dropped_item(result, needle)
    assert item is not None, f"line {needle!r} not in the dropped list: {result.get('dropped') if isinstance(result, dict) else result}"
    return item


def one_add_button(q):
    adds = bot_add_buttons(q)
    assert len(adds) == 1, f"expected one add button, got {adds}; text={q.text!r}"
    return adds[0][1]


def bot_add_buttons(q):
    return [(t, cb) for t, cb in buttons(q.reply_markup) if (cb or "").startswith("postdescadd:")]

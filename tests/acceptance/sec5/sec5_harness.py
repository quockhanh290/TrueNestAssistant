"""SEC5 acceptance harness (round 0, Opus, 11/11/2026). Spec: tests/acceptance/sec5/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: everything is reused from SEC4 / SEC4b (which reuse RAWDESC / SEC2 / SEC3b / CB1 worlds).
* ``lai`` (SEC2): listing_ai.read_listing with a fake model (``lai.answer``), ``lai.no_parser()``.
* ``world`` (RAWDESC): own SQLite file, fake Anthropic (``world.ai.reply`` = feature list), ``world.ai.sent_text()``.
* ``bot_world`` (SEC3b): the broker bot (real bot.on_text), its own SQLite file, network refused and recorded.
* ``env`` (CB1 / SEC2): the renter bot with fake Telegram objects.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec4b"), str(HERE.parent / "sec4"), str(HERE.parent / "pronoun"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec4b_harness import (CASE_B, LANGS, TG_CODE, U1, ZW, clean, drop, env, evidence, lai, need,  # noqa: E402,F401
                           read_listing, renter_read, snapshot, suspects, texts, world)
from sec4_harness import REDIRECT_VI, bot_world, events, strikes  # noqa: E402,F401
from pron_harness import run  # noqa: E402,F401

BROKER = 7301          # the RAWDESC world's broker


def fields_of(lai, text, **answer):
    """read_listing with the fake model answering `answer` (missing keys None), rule parser silent."""
    base = {"price_vnd": None, "bedrooms": None, "district": None, "street": None, "ward": None}
    base.update(answer)
    lai.no_parser()
    lai.answer(base)
    return read_listing(lai, text)[0]


def redirects():
    from moderation import broker_offtopic
    return list(broker_offtopic.REDIRECT.values())


def broker_says(monkeypatch, tmp_path, text, uid=7951):
    """One text from a broker in a fresh bot world: (replies, strikes, offtopic events, spam events, net calls)."""
    d = tmp_path / f"bw{abs(hash(text)) % 10 ** 9}"
    d.mkdir()
    h = bot_world(monkeypatch, d)
    h.broker(uid, "anh")
    box = {}

    async def go():
        since = len(h.outbox)
        await h.text(uid, text)
        box["got"] = h.to(uid, since)
    run(go())
    out = (box["got"], strikes(uid), events(uid, "offtopic"), events(uid, "spam_content"), list(h.net.calls))
    h.close()
    return out


def preview_from_post(world, raw, features):
    """'Viết lại từ tin gốc' on a listing whose source post is `raw`; the fake model answers `features`.
    Returns (result of rawdesc.preview_rewrite, the user turns sent to the model as JSON text)."""
    import json
    from db import rawdesc
    world.ai.reply = [dict(f) for f in features]
    lid = world.listing(raw=raw, parsed={"price_vnd": 9_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                        description="")
    result = rawdesc.preview_rewrite(BROKER, lid)
    sent = "\n".join(json.dumps(body.get("messages", []), ensure_ascii=False) for body in world.ai.calls)
    return result, sent

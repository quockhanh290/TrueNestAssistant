"""SEC6 acceptance harness (round 0, Opus, 11/11/2026). Spec: tests/acceptance/sec6/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: everything is reused from SEC5 (which reuses SEC4 / SEC4b / RAWDESC / SEC2 / SEC3b / CB1 worlds).
* ``lai`` (SEC2): listing_ai.read_listing with a fake model; ``fields_of(lai, text, **answer)``.
* ``world`` (RAWDESC): own SQLite file, fake Anthropic; ``preview_from_post(world, raw, features)``.
* ``broker_says`` (SEC3b bot world): real bot.on_text, own SQLite, network refused and recorded.
* ``env`` (CB1 / SEC2): the renter bot with fake Telegram objects.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec5"), str(HERE.parent / "sec4b"), str(HERE.parent / "sec4"),
          str(HERE.parent / "pronoun"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec5_harness import (BROKER, LANGS, TG_CODE, U1, broker_says, clean, drop, env, evidence,  # noqa: E402,F401
                          fields_of, lai, need, preview_from_post, read_listing, redirects, renter_read,
                          snapshot, suspects, texts, world)


def public(text):
    from db import descsrc
    return descsrc.clean_public_text(text)


def source(text):
    from db import rawdesc
    return rawdesc.filtered_source(text)


def digits(text):
    return re.sub(r"\D", "", text or "")


def renter_kind(text):
    from moderation import offtopic
    return offtopic.classify(text)


def renter_sentence(kind, lang):
    return need("moderation.offtopic_text", "get")(kind, lang)

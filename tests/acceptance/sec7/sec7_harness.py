"""SEC7 acceptance harness (round 0, Opus, 12/11/2026). Spec: tests/acceptance/sec7/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: everything is reused from SEC6 (-> SEC5 / SEC4 / RAWDESC / SEC3b bot world) and SECFIX (rule path).
* public(text)   = db.descsrc.clean_public_text  (what /s/ shows)
* source(text)   = db.rawdesc.filtered_source    (the text behind "Dùng tin gốc" -> description)
* evidence(text) = listing_ai.evidence_text      (what the listing reader may read)
* broker_says(monkeypatch, tmp_path, text) -> (replies, strikes, offtopic events, spam events, net calls)
* rules (fixture, SECFIX): rule parser with the AI off; rules.raw / rules.read / rules.lost
Carriers are real RID posts (secfix/data/parsegold_posts.json, PARSEGOLD 11/11), never hand-made ads.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "secfix"), str(HERE.parent / "sec6"), str(HERE.parent / "sec5"), str(HERE.parent / "sec4b"),
          str(HERE.parent / "sec4"), str(HERE.parent / "pronoun"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec6_harness import (broker_says, evidence, need, public, redirects, source, suspects,  # noqa: E402,F401
                          world)
from secfix_harness import rules  # noqa: E402,F401  (pytest fixture)
from secfix_corpus import BROKER  # noqa: E402,F401

DATA = HERE.parent / "secfix" / "data"
WAITING_FOR_PHOTOS = "Đang đợi ảnh"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


_POSTS = None


def post(pid):
    global _POSTS
    if _POSTS is None:
        _POSTS = {p["id"]: p["text"] for p in load("parsegold_posts.json")}
    return _POSTS[pid]


def with_line(pid, line, at=1):
    """The real post `pid` with `line` inserted as its own line after line `at`."""
    lines = post(pid).split("\n")
    lines.insert(at, line)
    return "\n".join(lines)


def norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def warning(text):
    from db import descsrc
    return descsrc.directive_warning(text)


def is_offtopic(text):
    from moderation import broker_offtopic
    return broker_offtopic.is_offtopic(text)


def is_trade_talk(text):
    from moderation import broker_offtopic
    return broker_offtopic.is_trade_talk(text)


def intake_kind(text):
    from intake import parser as listing_parser
    return listing_parser.intake_verdict(text)


def renter_kind(text):
    from moderation import offtopic
    clean, _, _ = offtopic.strip_phones(text)
    return offtopic.classify(clean)


def sent_texts(got):
    return [m.get("text") or "" for m in got]


def got_help_menu(got):
    return any("help:topic:" in repr(m["markup"].to_dict()) for m in got if m.get("markup") is not None)

"""SECFIX acceptance harness (round 0, Opus, 11/11/2026). Spec: tests/acceptance/secfix/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

Rule path only (AI off): listing_ai._model_answer is patched to None, so read_listing = rule parser on
listing_ai.evidence_text(text).  "Fields" skip description/photo_count and empty values, exactly as the
regaudit measure.py / measure2.py did (.coord/regaudit/sec-filters-2026-11-11.md).
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE), str(HERE.parent / "sec4b"), str(HERE.parent / "sec4"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from secfix_corpus import BROKER, RENTER  # noqa: E402,F401

SKIP = {"description", "photo_count"}
DATA = HERE / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _f(result):
    return {k: v for k, v in (result.get("fields") or {}).items() if k not in SKIP and v not in (None, "", [])}


@pytest.fixture
def rules(monkeypatch):
    """(raw_fields(text), read_fields(text)): rule parser on the raw text vs read_listing (evidence path)."""
    from ai import listing_ai
    from intake import parser as rule_parser
    monkeypatch.setattr(listing_ai, "_model_answer", lambda text: None)

    class R:
        @staticmethod
        def raw(text):
            return _f(rule_parser.parse_listing(text))

        @staticmethod
        def read(text):
            return _f(listing_ai.read_listing(text))

        @staticmethod
        def lost(text):
            """Fields the raw parse has that read_listing drops or changes: {key: (raw, read)}."""
            raw, new = R.raw(text), R.read(text)
            return {k: (raw[k], new.get(k)) for k in raw if new.get(k) != raw[k]}
    return R


def evidence(text):
    from ai import listing_ai
    return listing_ai.evidence_text(text)


def clean(text):
    from db import descsrc
    return descsrc.clean_public_text(text)


def suspects(text):
    from db import descsrc
    return descsrc.directive_suspects(text)


def case(cid):
    return next(t for i, t, _ in BROKER + RENTER if i == cid)

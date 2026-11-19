"""DUPUPDATE2 L4 mutation switch (pytest only, no file is edited).

    L4_MUTANT=ignore_accept   the web form's "update" takes every changed field whatever accept_fields says
    L4_MUTANT=no_preview      the 409 of the web form carries no preview

Each mutant must turn at least one test of this folder red:
    $env:L4_MUTANT='ignore_accept'; python -m pytest tests/acceptance/dupupdate2_l4 -q
"""
import os

import pytest


@pytest.fixture(autouse=True)
def _l4_mutant(monkeypatch):
    mutant = os.environ.get("L4_MUTANT", "")
    if not mutant:
        yield
        return
    import db.listing_dupupdate as dupupdate
    original_update = dupupdate.update_listing_from_duplicate
    if mutant == "ignore_accept":
        def mutated(*args, **kwargs):
            kwargs["accept_fields"] = dupupdate.ALL_CHANGES
            return original_update(*args, **kwargs)
        monkeypatch.setattr(dupupdate, "update_listing_from_duplicate", mutated)
    elif mutant == "no_preview":
        monkeypatch.setattr(dupupdate, "dup_update_preview", lambda *a, **k: None)
    else:
        raise AssertionError(f"unknown L4_MUTANT {mutant!r}")
    yield

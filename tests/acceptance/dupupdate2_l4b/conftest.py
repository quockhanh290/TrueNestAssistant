"""DUPUPDATE2 L4b mutation switch (pytest only, no file is edited).

    L4B_MUTANT=ignore_fill   the shared rule drops accept_fill / add_photos (fills every empty field, adds photos)

The mutant must turn at least one test of this folder red:
    $env:L4B_MUTANT='ignore_fill'; python -m pytest tests/acceptance/dupupdate2_l4b/test_l4b_server.py -q
"""
import os

import pytest


@pytest.fixture(autouse=True)
def _l4b_mutant(monkeypatch):
    mutant = os.environ.get("L4B_MUTANT", "")
    if not mutant:
        yield
        return
    import db
    import db.listing_dupupdate as dupupdate
    original = dupupdate.update_listing_from_duplicate
    if mutant == "ignore_fill":
        def mutated(*args, **kwargs):
            kwargs.pop("accept_fill", None)
            kwargs.pop("add_photos", None)
            return original(*args, **kwargs)
        monkeypatch.setattr(dupupdate, "update_listing_from_duplicate", mutated)
        monkeypatch.setattr(db, "update_listing_from_duplicate", mutated, raising=False)
    else:
        raise AssertionError(f"unknown L4B_MUTANT {mutant!r}")
    yield

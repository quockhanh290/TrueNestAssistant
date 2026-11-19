"""DUPUPDATE2 L3 mutation switch (pytest only, no file is edited).

    L3_MUTANT=accept_all    update applies every changed field whatever accept_fields says
    L3_MUTANT=no_fill       update does not fill the fields the old home lacks
    L3_MUTANT=no_dup_count  preview stops counting the photos dropped as duplicates

Each mutant must turn at least one test of this folder red:
    $env:L3_MUTANT='accept_all'; python -m pytest tests/acceptance/dupupdate2_l3 -q
"""
import os

import pytest


@pytest.fixture(autouse=True)
def _l3_mutant(monkeypatch):
    mutant = os.environ.get("L3_MUTANT", "")
    if not mutant:
        yield
        return
    import db
    import db.listing_dupupdate as dupupdate
    original_update = dupupdate.update_listing_from_duplicate
    original_preview = dupupdate.dup_update_preview

    if mutant == "accept_all":
        def mutated(*args, **kwargs):
            if kwargs.get("accept_fields") is not None:
                kwargs["accept_fields"] = dupupdate.ALL_CHANGES
            return original_update(*args, **kwargs)
    elif mutant == "no_fill":
        def mutated(broker_id, old_id, **kwargs):
            old = db.get_listing(old_id) or {}
            fill, _change = dupupdate._plan_fields(kwargs.get("parsed"), old.get("parsed") or {})
            drop = {item["field"] for item in fill}
            kwargs["parsed"] = {k: v for k, v in dict(kwargs.get("parsed") or {}).items() if k not in drop}
            return original_update(broker_id, old_id, **kwargs)
    elif mutant == "no_dup_count":
        def mutated_preview(*args, **kwargs):
            out = original_preview(*args, **kwargs)
            if out:
                out["photos_dup"] = 0
            return out
        monkeypatch.setattr(dupupdate, "dup_update_preview", mutated_preview)
        mutated = None
    else:
        raise AssertionError(f"unknown L3_MUTANT {mutant!r}")
    if mutated is not None:
        monkeypatch.setattr(dupupdate, "update_listing_from_duplicate", mutated)
        monkeypatch.setattr(db, "update_listing_from_duplicate", mutated)
    yield

"""HIDEBTN (Khanh 04/12): a listing hidden from the broker page also leaves the shared /kho; /m/ already hides it.
A merged card loses only the hidden broker's copy; a card with no copy left disappears. Show again brings it back."""
import hashlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "kho_public"))

from kho_public_harness import A, B, db, add  # noqa: E402,F401

from db import broker_page as bp  # noqa: E402
from db import public_stock as ps  # noqa: E402


def _h(tag, i):
    return int(hashlib.sha256(f"{tag}-{i}".encode()).hexdigest()[:16], 16)


def _home(tag):
    return [_h(tag, i) for i in range(4)]


def _prices(path):
    return sorted(e["price_vnd"] for e in ps.public_stock(path))


def test_hidden_listing_leaves_kho_and_returns_when_shown(db):
    add(db, "a1", A, hashes=_home("x"), price_vnd=12_000_000)
    add(db, "a2", A, hashes=_home("y"), price_vnd=9_000_000)
    assert _prices(db) == [9_000_000, 12_000_000], "fixture: both cards on the danh mục"
    bp.set_hidden(A, "a2", True, path=db)
    assert _prices(db) == [12_000_000]
    assert "a2" not in bp.shown_listing_ids(A, db) and "a1" in bp.shown_listing_ids(A, db)      # /m/ hides it too
    bp.set_hidden(A, "a2", False, path=db)
    assert _prices(db) == [9_000_000, 12_000_000]
    assert "a2" in bp.shown_listing_ids(A, db)


def test_merged_card_loses_only_the_hidden_brokers_copy(db):
    add(db, "a1", A, hashes=_home("h"), price_vnd=12_000_000)
    add(db, "b1", B, hashes=_home("h"), price_vnd=13_000_000)
    cards = ps.public_stock(db)
    assert len(cards) == 1 and cards[0]["copies"] == 2 and cards[0]["price_vnd"] == 12_000_000, "fixture: one merged card"
    bp.set_hidden(A, "a1", True, path=db)
    cards = ps.public_stock(db)
    assert len(cards) == 1, "B still has a copy: the card stays"
    assert cards[0]["copies"] == 1 and cards[0]["price_vnd"] == 13_000_000, "shown with B's copy, not A's"
    bp.set_hidden(B, "b1", True, path=db)
    assert ps.public_stock(db) == [], "no copy left: the card is gone"


def test_hide_mark_of_another_broker_does_not_hide_my_copy(db):
    add(db, "a1", A, hashes=_home("z"), price_vnd=12_000_000)
    bp.set_hidden(B, "a1", True, path=db)        # B cannot hide A's listing (the API checks owner; the db must not trust it)
    assert _prices(db) == [12_000_000]

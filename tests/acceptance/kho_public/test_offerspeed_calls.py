"""OFFERSPEED 28/11/2026: the renter's offers page (GET /api/renter/offers/{rid}) took 56 s on a kho of 273 homes.

Mechanism (measured with cProfile on the round-4 sandbox DB): the kho checks every home's price against its market
cell (unit_pick.price_info, decision 54/68), and each check read every active listing and re-grouped the whole market
(geo.market._market_cells -> same_unit.constrained_groups) only to leave that one home's group out: N homes x a
grouping of N homes = N^2. The fix reads and groups once per request (geo.market.cells_scope) and lets each home drop
its own group. These tests pin the number of heavy calls per request, not a clock, so they do not flicker."""
import pytest

from kho_public_harness import A, B, C, D, HASH, add, db, flip  # noqa: F401

from db import public_stock as ps
from db import same_unit
from geo import market


def _fill(path, n):
    """n homes in one market cell (Hải Châu, 2 bedrooms, apartment) at different prices, four brokers, plus one real
    home posted by two brokers (shared photos) so a group of two is left out together."""
    brokers = (A, B, C, D)
    for i in range(n):
        add(path, f"h{i:03d}", brokers[i % 4], price_vnd=9_000_000 + 250_000 * i)
    add(path, "pair_a", A, hashes=[HASH[0], HASH[1]], price_vnd=12_100_000)
    add(path, "pair_b", B, hashes=[HASH[0], flip(HASH[1], 4)], price_vnd=11_900_000)


def _count(monkeypatch):
    counts = {"base": 0, "groups": 0}
    real_base, real_groups = market._market_base, same_unit.constrained_groups

    def base(*a, **k):
        counts["base"] += 1
        return real_base(*a, **k)

    def groups(*a, **k):
        counts["groups"] += 1
        return real_groups(*a, **k)

    monkeypatch.setattr(market, "_market_base", base)
    monkeypatch.setattr(same_unit, "constrained_groups", groups)
    return counts


@pytest.mark.parametrize("n", [6, 12])
def test_the_kho_reads_the_market_once_per_request(db, monkeypatch, n):
    _fill(db, n)
    counts = _count(monkeypatch)
    entries, _index = ps.stock_index(db)
    assert len(entries) == n + 1, "fixture: every home is on the kho (the pair is one home)"
    assert counts["base"] == 1
    # the kho groups its copies, its link lookup, and the market: a fixed number, not one per home
    assert counts["groups"] <= 3, counts


def test_heavy_calls_do_not_grow_with_the_kho(db, tmp_path, monkeypatch):
    from db import core
    small = db
    big = str(tmp_path / "big.db")
    core.init_db(big)
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(small)) as src, closing(sqlite3.connect(big)) as dst:
        dst.executemany("INSERT INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                        " VALUES (?,?,?,?,?,?)",
                        src.execute("SELECT user_id, name, display_name, phone, created_at, updated_at"
                                    " FROM brokers").fetchall())
        dst.commit()
    _fill(small, 5)
    _fill(big, 20)
    counts = _count(monkeypatch)
    ps.stock_index(small)
    few = dict(counts)
    counts.update(base=0, groups=0)
    ps.stock_index(big)
    assert counts == few, (few, counts)


def test_the_offers_page_kho_grouping_reads_the_market_once(db, monkeypatch):
    """renter_offers._kho_units (the offers page) goes through stock_index on the configured database."""
    from contextlib import closing
    from core import config
    from db.core import connect
    from renter import renter_offers
    _fill(db, 8)
    monkeypatch.setattr(config, "DB_PATH", db)
    with closing(connect(db)) as conn:
        copies = ps.kho_copies(conn, db)
    counts = _count(monkeypatch)
    units = renter_offers._kho_units(copies, set())
    assert len(units) == 9
    assert counts["base"] == 1
    assert counts["groups"] <= 4, counts


def test_cells_left_out_inside_a_scope_equal_a_fresh_read(db):
    """Same answer as before the fix: for every home, the cells without its group are exactly those of a fresh read."""
    _fill(db, 7)
    ids = [f"h{i:03d}" for i in range(7)] + ["pair_a", "pair_b", "not_a_listing", None]
    fresh = {lid: market._market_cells(db, lid) for lid in ids}
    with market.cells_scope():
        scoped = {lid: market._market_cells(db, lid) for lid in ids}
    assert scoped == fresh
    key = ("Hải Châu", 2, "apartment")
    assert len(fresh[None][key]) == 8, "fixture: 7 homes + the pair counted once"
    assert len(fresh["pair_a"][key]) == 7 and fresh["pair_a"] == fresh["pair_b"], "the pair leaves together"


def test_a_scope_ends_with_the_request(db):
    """Outside a scope every call reads fresh: a home added after a request is seen by the next one."""
    _fill(db, 5)
    with market.cells_scope():
        before = market._market_cells(db)
    add(db, "late", C, price_vnd=20_000_000)
    after = market._market_cells(db)
    key = ("Hải Châu", 2, "apartment")
    assert len(after[key]) == len(before[key]) + 1

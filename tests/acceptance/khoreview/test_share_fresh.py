"""SHAREFRESH (Khanh 04/12/2026): a confirmed SEND of a share page softly extends the freshness of its listings.
Rule: effective freshness = max(confirmed_at, min(last_shared_at, confirmed_at + N days)), N = setting
SHARE_FRESH_MAX_DAYS (default 7, 0 = off). confirmed_at itself never changes. Only a confirmed send counts: composing a
page or viewing /s/<token> does not. A rented or held home is not shown again by a share."""
import sqlite3
import time
from contextlib import closing

import pytest

from khoreview_harness import A, ADMIN, B, DAY, world  # noqa: F401


def _age(world, lid, days):
    ts = time.time() - days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?",
                     (ts, ts, ts, lid))
        conn.commit()


def _row(world, lid):
    return world.rows("SELECT confirmed_at, updated_at, last_shared_at FROM tg_listings WHERE id=?", (lid,))[0]


def _page(world, broker, ids):
    from db import share
    return share.create_share_page(broker, ids, path=world.path, prepared=True)


def _send(world, broker, token):
    from db import prepared_share
    return prepared_share.confirm_send(broker, token, path=world.path)


def _set_n(world, n):
    from db import settings
    settings.set("SHARE_FRESH_MAX_DAYS", n, actor=ADMIN, path=world.path)


def test_confirmed_send_extends_freshness_and_keeps_confirmed_at(world):
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)                              # >= 19 days: hidden from the kho (db/kho_age.py:86)
    before = _row(world, "sx")
    assert "sx" not in world.stock_ids()
    assert _send(world, A, _page(world, A, ["sx"]))["ok"]
    after = _row(world, "sx")
    assert after["confirmed_at"] == before["confirmed_at"]            # never touched
    assert after["updated_at"] == before["updated_at"]
    assert after["last_shared_at"] is not None
    assert "sx" in world.stock_ids()                                  # effective = confirmed + 7d = 13 days old


def test_composed_but_unsent_page_does_not_extend(world):
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)
    _page(world, A, ["sx"])                                           # prepared, never confirmed
    assert _row(world, "sx")["last_shared_at"] is None
    assert "sx" not in world.stock_ids()


def test_page_view_does_not_extend(world):
    from db import share
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)
    token = _page(world, A, ["sx"])
    share.get_share_page(token, path=world.path, bump_view=True)
    assert _row(world, "sx")["last_shared_at"] is None
    assert "sx" not in world.stock_ids()


def test_same_send_twice_counts_once_and_other_brokers_listing_is_not_marked(world):
    world.add("sx", A, ["X1"])
    world.add("sy", B, ["Y1"])
    token = _page(world, A, ["sx", "sy"])
    _send(world, A, token)
    first = _row(world, "sx")["last_shared_at"]
    assert _row(world, "sy")["last_shared_at"] is None                # not the sender's listing
    time.sleep(0.01)
    _send(world, A, token)
    assert _row(world, "sx")["last_shared_at"] == first


def test_setting_zero_turns_the_signal_off(world):
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)
    _set_n(world, 0)
    _send(world, A, _page(world, A, ["sx"]))
    assert "sx" not in world.stock_ids()


def test_extension_is_capped_at_n_days_after_confirmed_at(world):
    from db import listings
    world.add("sx", A, ["X1"])
    _age(world, "sx", 30)
    _send(world, A, _page(world, A, ["sx"]))                          # effective = 30 - 7 = 23 days old: still hidden
    assert "sx" not in world.stock_ids()
    row = world.listing("sx")
    assert listings.fresh_ts(row) == pytest.approx(row["confirmed_at"] + 7 * DAY)
    _set_n(world, 14)                                                 # 16 days old: visible again (19-day hide)
    assert "sx" in world.stock_ids()


def test_rented_listing_is_not_shown_again(world):
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)
    _send(world, A, _page(world, A, ["sx"]))
    world.set_status("sx", "rented")
    assert "sx" not in world.stock_ids()


def test_listing_not_submitted_at_send_time_is_not_marked(world):
    world.add("sx", A, ["X1"], status="rented")
    _send(world, A, _page(world, A, ["sx"]))
    assert _row(world, "sx")["last_shared_at"] is None


def test_held_home_is_not_shown_again_by_a_share(world):
    from db import kho_age
    world.add("sx", A, ["X1"])
    _age(world, "sx", 20)
    _send(world, A, _page(world, A, ["sx"]))
    with closing(sqlite3.connect(world.path)) as conn:
        kho_age.migrate(conn)                                         # db/kho_age.py:60
        conn.execute("INSERT INTO kho_age_holds(id, listing_ids, rented_ids, available_ids, created_at)"
                     " VALUES ('h1', '[\"sx\"]', '[]', '[\"sx\"]', ?)", (time.time(),))
        conn.commit()
    assert "sx" not in world.stock_ids()


def test_matching_hide_after_60_days_uses_the_extended_freshness(world):
    from db import matching
    world.add("sx", A, ["X1"])
    _age(world, "sx", 63)
    assert matching.freshness(world.listing("sx"))["stale"] is True
    _set_n(world, 14)
    _send(world, A, _page(world, A, ["sx"]))
    assert matching.freshness(world.listing("sx"))["stale"] is False   # 63 - 14 = 49 days
    assert matching.freshness(world.listing("sx"), now=time.time() + 20 * DAY)["stale"] is True


def test_stale_reminder_age_uses_the_extended_freshness(world):
    from db import today
    world.add("sx", A, ["X1"])
    _age(world, "sx", 16)
    assert today.listing_needs_refresh(world.listing("sx")) == 16
    _send(world, A, _page(world, A, ["sx"]))
    assert today.listing_needs_refresh(world.listing("sx")) is None    # 9 days

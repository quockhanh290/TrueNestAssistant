"""H7: the numbers of one range (spec 2) and the client rows (Khanh 8.1), plus the gate counter (spec 4.4).

broker_funnel(broker, start, end): opens, contact_taps + by_channel (share_contact_clicks), bookings (share_bookings),
hot_listings (<= 3), clients (<= 3). A client row only when the link has client_id, that client belongs to the link's
broker, and the client did not come from TrueNest (clients.source != 'renter_bot'). Every open still counts in the total.
"""
from h7_harness import (  # noqa: F401
    CHANNELS, DAY, HOUR, MIN, NOW, P, Q, TODAY0, TODAY_END, bf, booking, click, client, listing, need, no_market,
    opens, share, world,
)

WEEK = (TODAY_END - 7 * DAY, TODAY_END)


def test_contact_taps_total_and_by_channel_inside_the_range(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "L1", P)
    share(world, "tok", P, ["L1"])
    for ch, at in (("phone", NOW - DAY), ("phone", NOW - 2 * DAY), ("zalo", NOW - HOUR), ("telegram", NOW - 3 * DAY),
                   ("whatsapp", NOW - 10 * DAY)):
        click(world, "tok", P, ch, at)
    click(world, "tok", Q, "phone", NOW - DAY)                       # another broker's tap
    out = bf(world, P, *WEEK)
    assert out["contact_taps"] == 4
    assert {ch: out["by_channel"].get(ch, 0) for ch in CHANNELS} == {"phone": 2, "zalo": 1, "whatsapp": 0,
                                                                   "telegram": 1}


def test_bookings_inside_the_range_only(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "L1", P)
    share(world, "tok", P, ["L1"])
    booking(world, "tok", P, "L1", NOW - DAY)
    booking(world, "tok", P, "L1", NOW - 9 * DAY)
    assert bf(world, P, *WEEK)["bookings"] == 1
    assert bf(world, P, TODAY_END - 30 * DAY, TODAY_END)["bookings"] == 2


def test_empty_range_is_all_zero(world, monkeypatch):
    no_market(monkeypatch)
    out = bf(world, P, *WEEK)
    assert out["opens"] == 0 and out["contact_taps"] == 0 and out["bookings"] == 0
    assert out["hot_listings"] == [] and out["clients"] == []


def test_hot_listings_are_part_of_the_funnel(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "LH", P)
    share(world, "tLH", P, ["LH"])
    opens(world, "tLH", P, 5, listing_id="LH")
    rows = bf(world, P, *WEEK)["hot_listings"]
    assert rows
    assert [r["listing_id"] for r in rows] == ["LH"]


def _client_world(world):
    listing(world, "L1", P)
    client(world, "CMINE", P, "Chị Mai")
    client(world, "CTN", P, "Khách TrueNest", source="renter_bot")
    client(world, "CQ", Q, "Khách của Q")
    share(world, "tMine", P, ["L1"], client_id="CMINE")
    share(world, "tTN", P, ["L1"], client_id="CTN")
    share(world, "tForeign", P, ["L1"], client_id="CQ")              # client_id of another broker's client
    share(world, "tNone", P, ["L1"])


def test_client_row_only_for_the_brokers_own_added_client(world, monkeypatch):
    no_market(monkeypatch)
    _client_world(world)
    opens(world, "tMine", P, 2, listing_id="L1", at=NOW - DAY)
    opens(world, "tTN", P, 1, listing_id="L1", at=NOW - DAY)
    opens(world, "tForeign", P, 1, listing_id="L1", at=NOW - DAY)
    opens(world, "tNone", P, 1, listing_id="L1", at=NOW - DAY)
    click(world, "tMine", P, "zalo", NOW - DAY + HOUR, client_id="CMINE")
    click(world, "tTN", P, "phone", NOW - DAY + HOUR, client_id="CTN")
    out = bf(world, P, *WEEK)
    assert out["opens"] == 5, "mọi lượt mở vẫn cộng vào tổng"
    assert out["contact_taps"] == 2, "mọi lượt bấm vẫn cộng vào tổng"
    rows = out["clients"]
    assert rows, "khách của chính MG có mở link phải có dòng"
    assert [r["client_id"] for r in rows] == ["CMINE"]
    row = rows[0]
    assert row["name"] == "Chị Mai"
    assert row["opens"] == 2 and row["taps"] == 1
    assert TODAY0 - 2 * DAY <= float(row["last_open_at"]) < TODAY_END
    text = repr(out)
    for hidden in ("Khách TrueNest", "Khách của Q", "CTN", "CQ"):
        assert hidden not in text, f"{hidden} không được lộ trong phễu"


def test_client_rows_newest_open_first_at_most_three(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "L1", P)
    order = [("C1", 5 * DAY), ("C2", 1 * DAY), ("C3", 3 * DAY), ("C4", 2 * DAY)]
    for cid, ago in order:
        client(world, cid, P, "Khách " + cid)
        share(world, "t" + cid, P, ["L1"], client_id=cid)
        opens(world, "t" + cid, P, 1, listing_id="L1", at=NOW - ago)
    rows = bf(world, P, *WEEK)["clients"]
    assert rows
    assert [r["client_id"] for r in rows] == ["C2", "C4", "C3"]


def test_client_rows_follow_the_range(world, monkeypatch):
    no_market(monkeypatch)
    listing(world, "L1", P)
    client(world, "COLD", P, "Khách cũ")
    share(world, "tOld", P, ["L1"], client_id="COLD")
    opens(world, "tOld", P, 1, listing_id="L1", at=NOW - 12 * DAY)
    assert bf(world, P, *WEEK)["clients"] == []
    rows = bf(world, P, TODAY_END - 30 * DAY, TODAY_END)["clients"]
    assert rows
    assert [r["client_id"] for r in rows] == ["COLD"]


def test_seen_counts_dashboard_and_brief_inside_the_range(world):
    log_seen = need("db.funnel", "log_seen")
    seen_counts = need("db.funnel", "seen_counts")
    log_seen(P, "dashboard", now=NOW - DAY, path=world.path)
    log_seen(P, "dashboard", now=NOW, path=world.path)
    log_seen(P, "brief", now=NOW - 2 * DAY, path=world.path)
    log_seen(P, "brief", now=NOW - 20 * DAY, path=world.path)
    log_seen(Q, "dashboard", now=NOW, path=world.path)
    got = seen_counts(P, *WEEK, path=world.path)
    assert got.get("dashboard", 0) == 2
    assert got.get("brief", 0) == 1

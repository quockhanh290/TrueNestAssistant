"""DUPCMP acceptance tests, data layer (Opus, round 0, 12/11/2026; gate rules G1, G10-G12, R21).

Spec: .coord/dupcmp/spec.md. Owner decisions 12/11 (mock ui/mock-dupcompare-2026-11-12/ approved): the
"Cần xem -> Tin trùng" screen shows both posts' photos, a server-grouped compare table (price + address
pinned, "Khác nhau" then "Giống nhau hoặc thiếu tin"), the old home's status + date, both raw texts, and
a pick card per old home when the question names several.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here; make the tests
pass in product code. If a test looks wrong, stop and report file:line and the reason.

Real paths (R7): review_queue.get_item (the one function bot and web share) on a temporary SQLite file,
and the real HTTP server through cx_harness.web for the API pass-through and the update guards.
Post texts are real forwarded posts (cases.py, copied from the approved mock). test_guard_* are green on
5eb3235 on purpose (behaviour that exists and must stay); every other test is a strict xfail that is red
by AssertionError on 5eb3235. Never import this file outside pytest.

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/dupcmp -q -p no:cacheprovider
"""
import datetime as _dt
import json
import re
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402
import db  # noqa: E402
from cases import CASE1_NEW, CASE1_OLDS, CASE2_NEW, CASE2_OLDS  # noqa: E402
from cx_harness import OTHER, OWNER, POST, Harness  # noqa: E402

SECRET = "777001:DUPCMP-SECRET-TOKEN"
TG_URL = re.compile(r"/api/tgphoto/[A-Za-z0-9_\-]+\.[0-9a-fA-F]+")
PINS = ["price_vnd", "address"]
# spec 1: row order of the compare table
ORDER = ["price_vnd", "address", "district", "bedrooms", "bathrooms", "property_type", "area_m2",
         "floor_number", "furnishing", "available_from", "deposit_months", "min_lease_months",
         "pet_policy"]
XF = pytest.mark.xfail(strict=True, raises=AssertionError,
                       reason="DUPCMP round 0: compare-on-the-spot not built yet (spec .coord/dupcmp/spec.md)")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    webapp = str(ROOT / "webapp")
    if webapp not in sys.path:
        sys.path.insert(0, webapp)
    import server
    monkeypatch.setattr(server, "BOT_TOKEN", SECRET)
    monkeypatch.setattr(config, "BOT_TOKEN", SECRET, raising=False)
    return harness


_SEQ = [0]


def mk(h, rec, uid=OWNER, status=None, created=None, **over):
    """A listing from a real post of cases.py; its photos get their own Telegram file ids."""
    _SEQ[0] += 1
    parsed = dict(rec["parsed"])
    parsed.update(over)
    parsed = {k: v for k, v in parsed.items() if v is not None}
    lid = db.create_listing(uid, status=status or rec["status"], parsed=parsed, raw_text=rec["raw"],
                            photo_file_ids=[f"f{_SEQ[0]}_{i}" for i in range(rec["photos"])])
    if created is not None:
        h.sql("UPDATE tg_listings SET created_at=? WHERE id=?", (created, lid))
    return lid


def dup(h, new_rec, old_ids, uid=OWNER, **over):
    """The question the bot holds: the new post is a draft listing held against old_ids."""
    new_id = mk(h, new_rec, uid, status="draft", **over)
    hold = db.create_duplicate_hold(uid, new_id, "listing", list(old_ids), chat_id=uid)
    return hold["token"], new_id


def detail(kind, raw_id, uid=OWNER, token=SECRET):
    import review_queue
    out = review_queue.get_item(uid, kind, raw_id, photo_token=token)
    assert out.get("ok"), out
    return out


def olds_of(d):
    olds = d.get("olds")
    assert isinstance(olds, list), ("spec 1: get_item must return 'olds', a list (one entry per old home)",
                                    sorted(d))
    return olds


def rows_by_key(entry):
    rows = entry.get("rows")
    assert isinstance(rows, list) and rows, ("spec 1: each old entry carries 'rows'", sorted(entry))
    return {r["key"]: r for r in rows}


# =============================================================== guards (green on 5eb3235)
def test_guard_today_keys_stay(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    d = detail("dup", token)
    assert d["old"]["id"] == old and d["old_ids"] == [old], d
    assert isinstance(d.get("diff"), list) and "price_vnd" in d["diff"], d.get("diff")
    assert d["new"]["fields"].get("price_vnd") == 20_000_000, d["new"]
    assert len(d["thumbs"]) == CASE1_NEW["photos"] and all(TG_URL.search(u) for u in d["thumbs"]), d["thumbs"]


def test_guard_update_refuses_old_id_outside_the_hold(h):
    old = mk(h, CASE1_OLDS[0])
    mine_elsewhere = mk(h, CASE2_OLDS[2])                 # owned, but not named by the question
    token, _ = dup(h, CASE1_NEW, [old])
    before = (h.photo_count(old), h.photo_count(mine_elsewhere))
    status, body = h.act("dup", token, "update", {"old_id": mine_elsewhere})
    assert status == 400 and body.get("error") == "bad_target", (status, body)   # api_canxem.py:17
    assert (h.photo_count(old), h.photo_count(mine_elsewhere)) == before
    assert db.get_duplicate_hold(OWNER, token)["status"] == "open"


def test_guard_update_refuses_another_brokers_old_home_in_the_hold(h):
    mine = mk(h, CASE2_OLDS[0])
    foreign = mk(h, CASE2_OLDS[1], uid=OTHER)
    token, _ = dup(h, CASE2_NEW, [mine, foreign])
    before = h.photo_count(foreign)
    status, body = h.act("dup", token, "update", {"old_id": foreign})
    assert status != 200 and not body.get("ok"), (status, body)
    assert h.photo_count(foreign) == before
    assert db.get_listing(foreign)["broker_id"] == OTHER
    assert db.get_duplicate_hold(OWNER, token)["status"] == "open", "a refused update leaves the question open"


def test_guard_update_second_pick_updates_only_that_home(h):
    olds = [mk(h, rec) for rec in CASE2_OLDS]
    token, _ = dup(h, CASE2_NEW, olds)
    before = [h.photo_count(o) for o in olds]
    status, body = h.act("dup", token, "update", {"old_id": olds[1]})
    assert status == 200 and body.get("listing_id") == olds[1], (status, body)
    after = [h.photo_count(o) for o in olds]
    assert after[1] > before[1] and after[0] == before[0] and after[2] == before[2], (before, after)


# =============================================================== 1. photos of both posts (D1, D6)
@XF
def test_new_and_old_photos_both_come_back(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    d = detail("dup", token)
    assert d["new"].get("thumbs") == d["thumbs"], ("spec 1: new.thumbs = the item's thumbs", d["new"])
    olds = olds_of(d)
    assert [o["id"] for o in olds] == [old], olds
    thumbs = olds[0].get("thumbs") or []
    assert len(thumbs) == CASE1_OLDS[0]["photos"], thumbs
    assert all(TG_URL.search(u or "") for u in thumbs), thumbs
    assert not set(thumbs) & set(d["thumbs"]), "old photos are the OLD home's, not the new post's again"
    assert olds[0].get("photo_count") == CASE1_OLDS[0]["photos"], olds[0]


@XF
def test_without_a_photo_token_no_photo_url_is_made(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    d = detail("dup", token, token=None)
    olds = olds_of(d)
    assert olds[0].get("thumbs") == [] and olds[0].get("photo_count") == CASE1_OLDS[0]["photos"], olds[0]


@XF
def test_old_kept_post_shows_its_held_photos(h):
    kept = h.kept_text(text=CASE1_OLDS[0]["raw"], photos=("k1", "k2", "k3"))
    token, _ = dup(h, CASE1_NEW, [kept])
    olds = olds_of(detail("dup", token))
    assert [o["id"] for o in olds] == [kept] and olds[0].get("kind") == "hold", olds
    thumbs = olds[0].get("thumbs") or []
    assert len(thumbs) == 3 and all(TG_URL.search(u or "") for u in thumbs), thumbs


@XF
def test_another_brokers_old_home_is_left_out_entirely(h):
    foreign = mk(h, CASE2_OLDS[1], uid=OTHER)
    mine = mk(h, CASE2_OLDS[0])
    token, _ = dup(h, CASE2_NEW, [foreign, mine])
    d = detail("dup", token)
    olds = olds_of(d)
    assert [o["id"] for o in olds] == [mine], olds
    assert d["old"]["id"] == mine, ("spec 1: old = the first OWNED old entry", d["old"])
    dumped = json.dumps({k: v for k, v in d.items() if k != "old_ids"}, ensure_ascii=False)
    assert "Hyori" not in dumped and "VinaRental" not in dumped, "the other broker's text must not leak"
    foreign_photos = {e.get("telegram_file_id") for e in
                      __import__("listing_photos").list_entries(db.get_listing(foreign))}
    assert not any(f and f in dumped for f in foreign_photos)


# =============================================================== 2. compare table (D2)
@XF
def test_case1_rows_pins_then_differences_then_the_rest(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    entry = olds_of(detail("dup", token))[0]
    rows = entry["rows"] if isinstance(entry.get("rows"), list) else []
    keys = [r.get("key") for r in rows]
    assert sorted(keys) == sorted(ORDER), keys
    assert keys[:2] == PINS and [r["group"] for r in rows[:2]] == ["pin", "pin"], rows[:2]
    # real post pair: 20tr vs 22tr; 25/11 vs 12/11; allowed vs not_allowed; 12 vs 3 months; 1 vs 2 months
    want_diff = ["available_from", "deposit_months", "min_lease_months", "pet_policy"]
    groups = [r["group"] for r in rows]
    assert keys[2:2 + len(want_diff)] == want_diff, keys
    assert groups[2:] == ["diff"] * 4 + ["same"] * 7, groups
    rest = [k for k in ORDER if k not in PINS and k not in want_diff]
    assert keys[6:] == rest, ("same group keeps the row order", keys)
    assert entry.get("diff_count") == 4 and entry.get("same_count") == 7, entry


@XF
def test_one_side_empty_is_never_a_difference(h):
    old = mk(h, CASE1_OLDS[0])                       # area 100 m2, no floor
    token, _ = dup(h, CASE1_NEW, [old])              # floor 4, no area
    by = rows_by_key(olds_of(detail("dup", token))[0])
    assert by["area_m2"]["new"] is None and by["area_m2"]["old"] == 100, by["area_m2"]
    assert by["floor_number"]["new"] == 4 and by["floor_number"]["old"] is None, by["floor_number"]
    for key in ("area_m2", "floor_number"):
        assert by[key]["differs"] is False and by[key]["group"] == "same", by[key]


@XF
def test_pinned_price_row_marks_a_difference_but_stays_pinned(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    entry = olds_of(detail("dup", token))[0]
    by = rows_by_key(entry)
    assert by["price_vnd"]["new"] == 20_000_000 and by["price_vnd"]["old"] == 22_000_000, by["price_vnd"]
    assert by["price_vnd"]["differs"] is True and by["price_vnd"]["group"] == "pin"
    assert entry["diff"][:1] == ["price_vnd"] and "price_vnd" in (detail("dup", token).get("diff") or [])
    same = [k for k, r in by.items() if r["group"] == "same"]
    assert all(by[k]["differs"] is False for k in same), same


@XF
def test_address_contained_in_the_other_is_a_supplement(h):
    old = mk(h, CASE1_OLDS[0])                       # street + ward
    token, _ = dup(h, CASE1_NEW, [old])              # ward only
    row = rows_by_key(olds_of(detail("dup", token))[0])["address"]
    assert row["new"] and row["old"] and row["new"] != row["old"], row
    assert row["new"].split(",")[-1].strip().lower() in row["old"].lower(), row
    assert row["differs"] is False and row["group"] == "pin", row


@XF
def test_address_letter_case_does_not_make_a_difference(h):
    old = mk(h, CASE2_NEW)                                       # The Monarchy, An Hải
    token, new_id = dup(h, CASE2_NEW, [old])
    # create_listing canonicalises building names (db/listings._canonicalize_create_location),
    # so the upper-case spelling is written straight into the stored record (coordinator G2 12/11).
    from contextlib import closing
    with closing(db.connect()) as conn:
        stored = json.loads(conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (new_id,)).fetchone()[0])
        stored["building_name"] = "THE MONARCHY"
        if isinstance(stored.get("location"), dict) and stored["location"].get("building_name"):
            stored["location"]["building_name"] = "THE MONARCHY"
        conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(stored, ensure_ascii=False), new_id))
        conn.commit()
    row = rows_by_key(olds_of(detail("dup", token))[0])["address"]
    assert "MONARCHY" in (row["new"] or "") and "Monarchy" in (row["old"] or ""), row
    assert row["differs"] is False, row


@XF
def test_different_addresses_are_a_difference(h):
    old = mk(h, CASE2_OLDS[0])                       # Núi Thành
    token, _ = dup(h, CASE2_NEW, [old])              # The Monarchy, An Hải
    d = detail("dup", token)
    row = rows_by_key(olds_of(d)[0])["address"]
    assert "Monarchy" in (row["new"] or "") and "Núi Thành" in (row["old"] or ""), row
    assert row["differs"] is True and row["group"] == "pin", row
    assert "address" in (d.get("diff") or []), d.get("diff")


@XF
def test_address_label_is_vietnamese(h):
    old = mk(h, CASE1_OLDS[0])
    token, _ = dup(h, CASE1_NEW, [old])
    d = detail("dup", token)
    labels = {r["key"]: r.get("label") for r in olds_of(d)[0]["rows"]}
    assert labels.get("address") == "Địa chỉ", labels          # spec 1 / mock.js ROWS
    assert labels.get("price_vnd") and labels.get("deposit_months"), labels


# =============================================================== 3. status, date, raw texts (D3)
@XF
@pytest.mark.parametrize("status,label", [
    ("submitted", "Đang đăng"), ("active", "Đang đăng"), ("rented", "Đã thuê"),
    ("negotiating", "Đang thương lượng"), ("deposited", "Đã cọc"),
    ("draft", "Nháp"), ("pending_info", "Nháp")])
def test_old_status_label(h, status, label):
    old = mk(h, CASE1_OLDS[0])
    h.sql("UPDATE tg_listings SET status=? WHERE id=?", (status, old))
    token, _ = dup(h, CASE1_NEW, [old])
    entry = olds_of(detail("dup", token))[0]
    assert entry.get("status") == status and entry.get("status_label") == label, entry


@XF
def test_old_date_is_the_vietnam_posting_date(h):
    # 2026-11-10 18:30 UTC = 11/11 01:30 in Vietnam, still 10/11 on a Calgary host (rule R12).
    created = _dt.datetime(2026, 11, 10, 18, 30, tzinfo=_dt.timezone.utc).timestamp()
    old = mk(h, CASE1_OLDS[0], created=created)
    token, _ = dup(h, CASE1_NEW, [old])
    entry = olds_of(detail("dup", token))[0]
    assert entry.get("date_label") == "11/11", (entry.get("date_label"), time.strftime("%d/%m", time.localtime(created)))


VN = _dt.timezone(_dt.timedelta(hours=7))


def _split_day_moment():
    """A moment in the last 24 h whose Vietnam date differs from the host's local date (R12), so the
    hold is still open (3-day TTL) whatever day the suite runs. Falls back to now on a UTC+7 host."""
    now = int(time.time())
    for back in range(0, 86400, 1800):
        ts = now - back
        if _dt.datetime.fromtimestamp(ts, VN).date() != _dt.datetime.fromtimestamp(ts).date():
            return ts
    return now


@XF
def test_new_post_carries_its_vietnam_date(h):
    old = mk(h, CASE1_OLDS[0])
    token, new_id = dup(h, CASE1_NEW, [old])
    created = _split_day_moment()
    h.sql("UPDATE tg_listings SET created_at=? WHERE id=?", (created, new_id))
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?", (created, token))
    d = detail("dup", token)
    want = _dt.datetime.fromtimestamp(created, VN).strftime("%d/%m")
    assert d["new"].get("date_label") == want, (d["new"].get("date_label"), want)


@XF
def test_both_raw_texts_reach_the_owner_unmasked(h):
    old = mk(h, CASE1_OLDS[0])
    token, new_id = dup(h, CASE1_NEW, [old])
    h.sql("UPDATE tg_listings SET raw_text=? WHERE id=?", (POST, new_id))   # carries 0905123456
    d = detail("dup", token)
    assert d["new"].get("raw_text") == POST and "0905123456" in d["new"]["raw_text"], d["new"].get("raw_text")
    assert olds_of(d)[0].get("raw_text") == CASE1_OLDS[0]["raw"], olds_of(d)[0].get("raw_text")


# =============================================================== 4. several old homes (D4)
@XF
def test_three_old_homes_each_with_its_own_comparison(h):
    olds_ids = [mk(h, rec) for rec in CASE2_OLDS]
    token, _ = dup(h, CASE2_NEW, olds_ids)
    d = detail("dup", token)
    olds = olds_of(d)
    assert [o["id"] for o in olds] == olds_ids, ("hold.old_ids order", olds)
    assert [len(o.get("thumbs") or []) for o in olds] == [r["photos"] for r in CASE2_OLDS]
    assert [rows_by_key(o)["price_vnd"]["old"] for o in olds] == [25_000_000, 22_000_000, 16_000_000]
    assert all(rows_by_key(o)["price_vnd"]["new"] == 12_000_000 for o in olds)
    assert [o.get("status_label") for o in olds] == ["Đang đăng"] * 3, olds
    # each comparison is against its OWN old home: property type studio vs house / apartment / apartment
    assert [rows_by_key(o)["property_type"]["differs"] for o in olds] == [True, True, True]
    assert [rows_by_key(o)["furnishing"]["differs"] for o in olds] == [False, True, False]
    assert d["old"]["id"] == olds_ids[0] and d.get("diff") == olds[0].get("diff"), d.get("diff")


@XF
def test_api_passes_the_comparison_through(h):
    olds_ids = [mk(h, rec) for rec in CASE2_OLDS]
    token, _ = dup(h, CASE2_NEW, olds_ids)
    status, body = h.web("GET", f"/api/canxem/dup/{token}")
    assert status == 200, (status, body)
    olds = olds_of(body)
    assert [o["id"] for o in olds] == olds_ids
    assert all(TG_URL.search(u or "") for o in olds for u in (o.get("thumbs") or [None])), olds
    assert body["new"].get("raw_text") == CASE2_NEW["raw"]
    assert "telegram_file_id" not in json.dumps(body) and SECRET not in json.dumps(body)


# =============================================================== 5. the duplicate draft (D5)
@XF
def test_duplicate_draft_uses_the_same_comparison(h):
    old = mk(h, CASE1_OLDS[0])
    street = db.get_listing(old)["parsed"].get("street")
    assert street, "fixture: the old home needs a street (DUPFIX L2 fields rule)"
    draft = mk(h, CASE1_NEW, status="draft", street=street)
    status, d = h.web("GET", f"/api/canxem/draft/{draft}")
    assert status == 200 and (d.get("old") or {}).get("id") == old, ("fixture: draft must match", status, d.get("old"))
    olds = olds_of(d)
    assert [o["id"] for o in olds] == [old]
    rows = olds[0]["rows"]
    assert [r["key"] for r in rows[:2]] == PINS, rows[:2]
    assert len(olds[0].get("thumbs") or []) == CASE1_OLDS[0]["photos"]
    assert d["new"].get("raw_text") == CASE1_NEW["raw"] and olds[0].get("raw_text") == CASE1_OLDS[0]["raw"]

"""AVAIL L1 (Khanh 10/12/2026): «căn còn trống», lượt 1. Spec docs/design/availability-spec-2026-12-10.md, 10.2 ca 1-11,
25-28. Scope (khung đầu đặc tả): every spread along the same-home group touches ONLY the TrueNest catalogue card; another
broker's own listing never changes (status, confirmed_at, logs).

Out of L1 (later rounds): kho_marks / bad news (L2), ask on share (L3), implicit signals (L4); db/matching.py is not
touched in this round (another session owns the freshness score), so ca 25 checks /s/ only."""
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pytest

from khoreview_harness import A, ADMIN, B, C, DAY, ROOT, world  # noqa: F401

PHOTOS = ["P1", "P2", "P3"]
COLS = ("status", "confirmed_at", "last_shared_at", "updated_at")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    for key in ("AVAIL_MIN_SHARED_PHOTOS", "AVAIL_MAX_PRICE_GAP_PCT", "AVAIL_NEW_POST_DAYS", "AVAIL_UNCERTAIN_DAYS",
                "AVAIL_HIDE_DAYS"):
        monkeypatch.delenv(key, raising=False)


def av():
    from db import availability
    return availability


def _text(world, lid, text):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET raw_text=? WHERE id=?", (text, lid))
        conn.commit()


def _add(world, lid, broker, photos, status="submitted", **over):
    world.add(lid, broker, photos, status=status, **over)
    _text(world, lid, f"Cho thuê căn hộ đẹp mã {lid} liên hệ môi giới {broker} xem nhà ngay")
    return lid


def _age(world, lid, days):
    ts = time.time() - days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL WHERE id=?",
                     (ts, ts, ts, lid))
        conn.commit()


def _state(world, *lids):
    q = ",".join("?" * len(lids))
    rows = world.rows(f"SELECT id, {', '.join(COLS)} FROM tg_listings WHERE id IN ({q}) ORDER BY id", lids)
    logs = {}
    for table, col in (("listing_refresh_log", "listing_id"), ("tg_events", "listing_id"),
                       ("tg_listing_status_log", "listing_id")):
        if world.rows("SELECT name FROM sqlite_master WHERE name=?", (table,)):
            logs[table] = world.rows(f"SELECT COUNT(*) AS n FROM {table} WHERE {col} IN ({q})", lids)[0]["n"]
    return rows, logs


def _group_fresh(world):
    if not world.rows("SELECT name FROM sqlite_master WHERE name='kho_group_fresh'"):
        return {}
    return {r["listing_id"]: r["fresh_at"] for r in world.rows("SELECT listing_id, fresh_at FROM kho_group_fresh")}


def _kho_ids(world):
    from db import public_stock
    from db.core import connect
    with closing(connect(world.path)) as conn:
        return sorted(l["id"] for _, l in public_stock.kho_copies(conn, world.path))


def trio(world):
    """A acts; B and C hold the same home (>= 3 shared photos); B and C are 25 days old."""
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS, price_vnd=11_000_000)
    _add(world, "kc", C, PHOTOS, price_vnd=12_500_000)
    _age(world, "kb", 25)
    _age(world, "kc", 25)
    return "ka", "kb", "kc"


# ---- paths of L1 (ca 1: every path, one case each) ----------------------------------------------------------------

def _p_e1_new_post(world):
    from listings import write_core
    world.set_status("ka", "draft")
    world.set_parsed("ka", pet_policy=None, location=None)          # the harness value is not a code the publish validator knows
    out = write_core.submit_listing(A, listing_id="ka", duplicate_action="new", check_missing=False)
    assert out.get("ok") and world.listing("ka")["status"] == "submitted", out
    return True


def _p_e2_repost(world):
    import db
    db.refresh_listing("ka", A, "available", source="bot", avail_kind="repost")
    return True


def _p_e3_bot(world):
    from db import listing_rules
    assert listing_rules.refresh_listing(A, "ka", "available", source="bot")["ok"]
    return True


def _p_e3_web(world):
    from db import listing_rules
    assert listing_rules.refresh_listing(A, "ka", "available", source="web")["ok"]
    return True


def _p_kho_read(world):
    world.stock_ids()
    _kho_ids(world)
    return False


def _p_kho_tick_and_dashboard(world):
    from db import kho_age
    kho_age.tick(path=world.path)
    kho_age.dashboard(path=world.path)
    return False


PATHS = {"e1_new_post": _p_e1_new_post, "e2_repost": _p_e2_repost, "e3_bot": _p_e3_bot, "e3_web": _p_e3_web,
         "kho_read": _p_kho_read, "kho_tick_dashboard": _p_kho_tick_and_dashboard}


@pytest.mark.parametrize("name", sorted(PATHS))
def test_01_other_brokers_listings_never_change(world, on, name):
    trio(world)
    before = _state(world, "kb", "kc")
    spreads = PATHS[name](world)
    assert _state(world, "kb", "kc") == before, name
    if spreads:                       # the path really ran the spread (not a vacuous invariant)
        assert set(_group_fresh(world)) == {"kb", "kc"}, name


def test_02_domain_module_never_writes_listings():
    src = (ROOT / "db" / "availability.py").read_text(encoding="utf-8")
    assert not re.search(r"UPDATE\s+tg_listings", src, re.I)
    assert not re.search(r"INSERT\s+INTO\s+(listing_refresh_log|tg_events|tg_listing_status_log)", src, re.I)
    assert "refresh_listing(" not in src


# ---- refresh the catalogue card (E1, E2, E3) ----------------------------------------------------------------------

def test_03_new_post_shows_the_old_copy_of_the_other_broker_again(world, on):
    _add(world, "kb", B, PHOTOS, price_vnd=10_500_000)              # 14,3 % gap (default max 15 %, Khanh 10/12)
    _age(world, "kb", 20)
    assert "kb" not in _kho_ids(world)                               # 20 days >= 19: hidden before
    _add(world, "ka", A, PHOTOS, status="draft")
    _p_e1_new_post(world)
    assert "kb" in _kho_ids(world) and "ka" in _kho_ids(world)
    assert world.stock_ids()                                         # the card is on /kho
    row = world.listing("kb")
    assert row["status"] == "submitted" and av().own_state(row) == "uncertain"     # own age still 20 days on /s/ (15 < 20 <= 21)


def test_04_two_shared_photos_do_not_spread_unless_the_threshold_says_so(world, on, monkeypatch):
    _add(world, "ka", A, ["P1", "P2", "XA"])
    _add(world, "kb", B, ["P1", "P2", "XB"])
    assert av().on_confirmed("ka", "confirm") == 0
    monkeypatch.setenv("AVAIL_MIN_SHARED_PHOTOS", "2")
    assert av().on_confirmed("ka", "confirm") == 1 and "kb" in _group_fresh(world)


def test_05_price_gap(world, on):
    _add(world, "ka", A, PHOTOS)                                     # 12 M
    _add(world, "kb", B, PHOTOS, price_vnd=9_600_000)                # 25 % gap
    assert av().on_confirmed("ka", "confirm") == 0
    world.set_parsed("kb", price_vnd=None)                           # one side without a price passes
    assert av().on_confirmed("ka", "confirm") == 1


def test_05b_default_price_gap_is_15_pct(world, on):
    """Khanh 10/12 (sau số đo avail-pricegap-10-12): mặc định giá lệch tối đa 15%."""
    from db import settings
    assert settings.get("AVAIL_MAX_PRICE_GAP_PCT") == 15
    _add(world, "ka", A, PHOTOS)                                     # 12 M
    _add(world, "kb", B, PHOTOS, price_vnd=10_400_000)               # 15,4 % gap
    assert av().on_confirmed("ka", "confirm") == 0
    world.set_parsed("kb", price_vnd=10_500_000)                     # 14,3 % gap
    assert av().on_confirmed("ka", "confirm") == 1


def test_06_same_broker_never_spreads(world, on):
    _add(world, "ka", A, ["P1", "P2", "P3", "P4", "P5"])
    _add(world, "ka2", A, ["P1", "P2", "P3", "P4", "P5"])
    assert av().on_confirmed("ka", "confirm") == 0 and _group_fresh(world) == {}


def test_07_admin_different_label_blocks(world, on):
    from db import kho_review
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS)
    with closing(sqlite3.connect(world.path)) as conn:
        kho_review._migrate_kho_review(conn)
        conn.execute("INSERT INTO kho_review_labels(a_id, b_id, label, labeled_by, labeled_at) VALUES (?,?,?,?,?)",
                     ("ka", "kb", "different", ADMIN, time.time()))
        conn.commit()
    assert av().on_confirmed("ka", "confirm") == 0


def _label(world, a, b, label):
    from db import kho_review
    with closing(sqlite3.connect(world.path)) as conn:
        kho_review._migrate_kho_review(conn)
        conn.execute("INSERT INTO kho_review_labels(a_id, b_id, label, labeled_by, labeled_at) VALUES (?,?,?,?,?)",
                     (min(a, b), max(a, b), label, ADMIN, time.time()))
        conn.commit()


def _open_pairs(world):
    from db import kho_review
    with closing(sqlite3.connect(world.path)) as conn:
        kho_review._migrate_kho_review(conn)
        conn.row_factory = sqlite3.Row
        return {(r["a_id"], r["b_id"]): dict(r) for r in
                conn.execute("SELECT * FROM kho_review_pairs WHERE state='open'").fetchall()}


def test_07b_admin_same_label_spreads_past_price_and_photos(world, on):
    """Khanh 10/12: cặp Khanh đã chấm «cùng căn» luôn được lan, bỏ qua giá lệch và số ảnh chung (cạnh trực tiếp)."""
    _add(world, "ka", A, PHOTOS)                                     # 12 M
    _add(world, "kb", B, ["P1"], price_vnd=8_000_000)                # 1 shared photo, 50 % gap
    _add(world, "kc", C, ["X1", "X2"], price_vnd=7_000_000)          # 0 shared photo
    assert av().on_confirmed("ka", "confirm") == 0
    _label(world, "ka", "kb", "same")
    _label(world, "ka", "kc", "same")
    assert av().on_confirmed("ka", "confirm") == 2
    assert {"kb", "kc"} <= set(_group_fresh(world))


def test_07c_same_label_still_needs_live_other_broker(world, on):
    _add(world, "ka", A, PHOTOS)
    _add(world, "ka2", A, ["Y1"])                                    # same broker
    _add(world, "kr", B, ["Y2"], status="rented")                    # not live
    _label(world, "ka", "ka2", "same")
    _label(world, "ka", "kr", "same")
    assert av().on_confirmed("ka", "confirm") == 0


def test_07d_price_blocked_pair_goes_to_admin_queue_once(world, on):
    """Khanh 10/12: cặp ≥ 3 ảnh chung nhưng giá lệch quá ngưỡng → hàng chấm cặp kho (không lan), lý do duyệt nguyên văn
    «Chung {x} ảnh, giá lệch {y}%»."""
    from db import kho_review
    _add(world, "ka", A, PHOTOS)                                     # 12 M
    _add(world, "kb", B, PHOTOS, price_vnd=9_600_000)                # 25 % gap
    assert av().on_confirmed("ka", "confirm") == 0
    pairs = _open_pairs(world)
    assert list(pairs) == [("ka", "kb")]
    assert kho_review.reason_vi(dict(pairs[("ka", "kb")], diff=json.loads(pairs[("ka", "kb")]["diff"]))) ==         "Chung 3 ảnh, giá lệch 25%"
    av().on_confirmed("ka", "confirm")                               # twice -> still one open pair
    assert len(_open_pairs(world)) == 1
    kho_review.scan(world.path)                                      # the hourly scan keeps it open
    assert ("ka", "kb") in _open_pairs(world)
    _label(world, "ka", "kb", "same")                                # Khanh answers "same" -> next confirm spreads
    assert av().on_confirmed("ka", "confirm") == 1 and "kb" in _group_fresh(world)


def test_07e_queue_skips_labeled_different_and_small_overlap(world, on):
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS, price_vnd=9_600_000)                # 25 % gap, labeled different
    _add(world, "kc", C, ["P1", "P2"], price_vnd=9_600_000)          # 2 photos: below the gate, no queue
    _label(world, "ka", "kb", "different")
    av().on_confirmed("ka", "confirm")
    assert _open_pairs(world) == {}


def test_07f_off_queues_nothing(world, monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS, price_vnd=9_600_000)
    av().on_confirmed("ka", "confirm")
    assert _open_pairs(world) == {}


def test_08_no_bridging(world, on):
    _add(world, "ka", A, ["P1", "P2", "P3"])
    _add(world, "kb", B, ["P1", "P2", "P3", "Q1", "Q2", "Q3"])
    _add(world, "kc", C, ["Q1", "Q2", "Q3"])
    av().on_confirmed("ka", "new_post")
    assert set(_group_fresh(world)) == {"kb"}


def test_09_old_forwarded_post_does_not_spread(world, on):
    ka, kb, _ = trio(world)
    assert av().on_confirmed(ka, "new_post", origin_ts=time.time() - 10 * DAY) == 0
    assert av().on_confirmed(ka, "new_post", origin_ts=time.time() - 3 * DAY) == 2
    assert world.listing(ka)["status"] == "submitted"


def test_10_verbatim_copy_does_not_refresh_that_copy(world, on):
    ka, kb, kc = trio(world)
    _text(world, ka, world.listing(kb)["raw_text"])
    assert av().on_confirmed(ka, "new_post") == 1
    assert set(_group_fresh(world)) == {kc}
    assert av().on_confirmed(ka, "confirm") >= 1                     # 2.1 is for new posts only: E3 still spreads
    assert set(_group_fresh(world)) == {kb, kc}


def test_11_receiver_gets_no_refresh_log_and_no_penalty(world, on):
    trio(world)
    _p_e3_bot(world)
    rows = world.rows("SELECT listing_id, broker_id FROM listing_refresh_log")
    assert all(r["listing_id"] == "ka" and r["broker_id"] == A for r in rows) and rows
    ev = world.rows("SELECT listing_id, source_listing_id, source_broker_id, impact FROM availability_events")
    assert sorted(r["listing_id"] for r in ev) == ["kb", "kc"]
    assert {(r["source_listing_id"], r["source_broker_id"], r["impact"]) for r in ev} == {("ka", A, "kho_fresh")}


# ---- age filter (section 5) ---------------------------------------------------------------------------------------

def test_25_share_page_uses_own_age(world, on):
    from webapp import share
    from db import settings
    # Khanh 10/12 (bổ sung): «ẩn khỏi khách» mặc định 21 ngày (thay 40, rồi 30); «chưa chắc» 15, bài mới 7 giữ nguyên.
    assert (settings.get("AVAIL_HIDE_DAYS"), settings.get("AVAIL_UNCERTAIN_DAYS"),
            settings.get("AVAIL_NEW_POST_DAYS")) == (21, 15, 7)
    ids = ("k14", "k16", "k20", "k22")
    for lid in ids:
        _add(world, lid, B, [f"Z{lid}"])
        _age(world, lid, int(lid[1:]))
    states = {lid: av().own_state(world.listing(lid)) for lid in ids}
    assert states == {"k14": "ok", "k16": "uncertain", "k20": "uncertain", "k22": "hidden"}
    shown = [r["id"] for r in share._page_rows({"listing_ids": list(ids), "broker_id": B})]
    assert shown == ["k14", "k16", "k20"]


def _suggest(world, ids, monkeypatch=None):
    import db
    from db import matching
    rows = [db.get_listing(lid) for lid in ids]
    return matching._rank(rows, {}, None, False)


def test_25b_suggestions_use_own_age(world, on):
    """Spec 5 (Khanh 10/12): gợi ý cho khách của MG (db/matching.py) theo tuổi riêng: quá «chưa chắc» (15) xếp sau
    căn chắc; quá «ẩn khỏi khách» (21, thay 60) thì ẩn mặc định."""
    ids = ("m03", "m16", "m22")
    for lid in ids:
        _add(world, lid, B, [f"Z{lid}"])
        _age(world, lid, int(lid[1:]))
    out = _suggest(world, ids)
    shown = [item["listing"]["id"] for item in out["items"]]
    assert shown == ["m03", "m16"], shown
    assert out["hidden_stale_ids"] == ["m22"]


def test_25c_uncertain_by_age_ranks_after_sure(world, on, monkeypatch):
    from db import matching
    ids = ("u03", "u16")
    for lid in ids:
        _add(world, lid, B, [f"Z{lid}"])
        _age(world, lid, int(lid[1:]))
    # Score the 16-day copy far above, so only the uncertain rule can put it second.
    real = matching.raw_score
    monkeypatch.setattr(matching, "raw_score", lambda l, c, now=None: 1000 if l["id"] == "u16" else real(l, c, now=now))
    monkeypatch.setattr(matching, "score", lambda l, c, now=None: 1000 if l["id"] == "u16" else 1)
    shown = [item["listing"]["id"] for item in _suggest(world, ids)["items"]]
    assert shown == ["u03", "u16"], shown


def test_25d_suggestions_off_keep_sixty_days(world, monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    ids = ("o22", "o59", "o61")
    for lid in ids:
        _add(world, lid, B, [f"Z{lid}"])
        _age(world, lid, int(lid[1:]))
    out = _suggest(world, ids)
    assert sorted(item["listing"]["id"] for item in out["items"]) == ["o22", "o59"]
    assert out["hidden_stale_ids"] == ["o61"]


def test_26_kho_uses_group_age(world, on):
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS)
    _age(world, "ka", 3)
    _age(world, "kb", 20)
    assert "kb" not in _kho_ids(world)                               # no group confirmation yet
    av().on_confirmed("ka", "confirm", at=time.time() - 3 * DAY)
    assert "kb" in _kho_ids(world)                                   # the group confirmed 3 days ago


def test_27_admin_thresholds_apply_at_once_and_refuse_hide_below_uncertain(world, on):
    from db import settings
    _add(world, "k12", B, ["Z12"])
    _age(world, "k12", 12)
    assert av().own_state(world.listing("k12")) == "ok"
    for y in (21, 22):                                               # defaults Z=21: Y >= Z is refused
        with pytest.raises(settings.SettingError):
            settings.set("AVAIL_UNCERTAIN_DAYS", y, ADMIN, path=world.path)
    with pytest.raises(settings.SettingError):
        settings.set("AVAIL_HIDE_DAYS", 15, ADMIN, path=world.path)          # Z = Y=15 refused
    settings.set("AVAIL_UNCERTAIN_DAYS", 10, ADMIN, path=world.path)
    settings._invalidate(world.path)
    assert av().own_state(world.listing("k12")) == "uncertain"
    settings.set("AVAIL_HIDE_DAYS", 20, ADMIN, path=world.path)
    settings._invalidate(world.path)
    with pytest.raises(settings.SettingError) as err:
        settings.set("AVAIL_UNCERTAIN_DAYS", 20, ADMIN, path=world.path)       # hide must stay above "uncertain"
    assert err.value.code == "out_of_range"
    with pytest.raises(settings.SettingError):
        settings.set("AVAIL_HIDE_DAYS", 10, ADMIN, path=world.path)
    labels = {i["key"]: i for i in settings.describe(world.path) if i["key"].startswith("AVAIL_")}
    assert labels["AVAIL_ENABLED"]["label_vi"] == "Bật lan trạng thái căn" and labels["AVAIL_ENABLED"]["menu"] == "avail"
    assert labels["AVAIL_HIDE_DAYS"]["label_vi"] == "Ẩn khỏi khách sau"


def test_28_off_means_origin_main(world, monkeypatch):
    monkeypatch.delenv("AVAIL_ENABLED", raising=False)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    from db import kho_age
    ka, kb, kc = trio(world)
    before = _state(world, kb, kc)
    hidden_before = _kho_ids(world)
    _p_e3_bot(world)
    assert _state(world, kb, kc) == before
    assert _group_fresh(world) == {} and _kho_ids(world) == hidden_before and kb not in hidden_before
    _age(world, kb, 41)
    assert av().own_state(world.listing(kb)) == "ok"                 # /s/ untouched when off
    assert av().on_confirmed(ka, "confirm") == 0
    monkeypatch.setenv("TRUENEST_ENV", "staging")                    # default on staging (spec 8)
    assert av().enabled() is True
    assert kho_age.dashboard(path=world.path)["buckets"]


def test_text_module_matches_the_approved_table():
    table = (ROOT / "docs" / "design" / "availability-cau-duyet-2026-12-10.md").read_text(encoding="utf-8")
    from db.availability_text import TEXTS
    for code, entry in TEXTS.items():
        line = next(l for l in table.splitlines() if l.startswith(f"| {code} "))
        assert f"| {entry['vi']} |" in line and f"| {entry['en']} |" in line, code
    js = (ROOT / "webapp" / "static" / "v3" / "pages-admin3.js").read_text(encoding="utf-8")
    assert f"label: '{TEXTS['A17']['vi']}'" in js and TEXTS["A18"]["vi"] in js

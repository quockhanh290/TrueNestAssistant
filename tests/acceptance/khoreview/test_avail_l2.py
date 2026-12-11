"""AVAIL L2 (Khanh 10/12/2026): «căn còn trống», lượt 2 = dấu ẩn thẻ kho. Spec docs/design/availability-spec-2026-12-10.md
khung đầu tệp, 1.4.2, 2 (E4, E4b, E5, E6, E10), 2.3, 2.4, 3, 7, 8, 10.2 ca 1 (phần L2) + 12-19, 11 (L2), và «Quyết định
Khanh 10/12» cuối tệp (mới nhất thắng): KHÔNG đổi căn của MG khác; tin xấu chỉ đặt dấu ẩn thẻ kho; A báo căn của B đã
thuê -> KHÔNG ẩn thẻ kho, giữ XRENTCONFIRM (29/11).

ACCEPTANCE FILE: written by the gate; the coder makes these pass by changing product code only.

Real paths used wherever one exists (so internal names are not forced):
  E4 bot   = listing_rules.refresh_listing(broker, id, "rented", source="bot")
  E4 web   = listing_rules.change_listing_status(broker, id, "rented", source="web")   (webapp/api.py:1071)
  E4 deal  = deals.create_deal(broker, listing_id=id, ...)
  E4b      = listing_rules.change_listing_status(broker, id, "deposited", ...)
  E5/E6    = renter.renter_deal_check.record_answer(..., "deposited" | "negotiating" | "not_renting")
  lift     = the setter's own "Còn trống" (listing_rules.refresh_listing ... "available") or status back to submitted
  Hiện     = kho_age.hold_action(ADMIN, hold_id, "show")
  reading  = public_stock.kho_copies / public_stock.public_stock (the kho_age.excluded_ids door)

API this file ASSUMES (spec 1.4.2 and 3 name them; written here so the coder knows what is fixed):
  * table kho_marks(id, trigger_listing_id, trigger_broker_id, kind, listing_ids JSON, created_at, lifted_at,
    lifted_reason, lifted_by); kind in rented | deal | deposited | deposit_said. listing_ids = trigger + the peers that
    pass gate 1.2 at that moment. Open = lifted_at IS NULL. The table exists once availability runs with AVAIL on
    (created by migrate, like kho_group_fresh).
  * db.availability.on_bad_news(listing_id, kind)  (path kw optional, like on_confirmed); off -> sets nothing, falsy.
    One open mark per (trigger listing, kind).
  * db.availability.tick(path=None, now=None)  (same shape as kho_age.tick); idempotent.
  * a lift by «relisted» writes kho_marks.lifted_reason='relisted' and ONE availability_events row impact='kho_mark_lift'.
  * a lift by Hiện writes kho_marks.lifted_by = the admin id.
  * the deal path marks kind 'deal' (set_listing_status is called with changed_by="deal").
  * a hold made from a mark (2.3, < AVAIL_KHO_MARK_RELEASE_DAYS) is a kho_age_holds row whose listing_ids holds the
    group, made at once (no tick needed); when _detect_holds (21/11) would make a hold for the same reports, it is the
    SAME id (INSERT OR IGNORE), so Khanh gets one message and one Hiện frees the card for good.
  * kho_age.dashboard(...) carries the approved A29 and A30 sentences (db/availability_text.py) when AVAIL is on.
Not checked here (no stable hook yet): deal_gap still firing after E5 (account/ops_signals_deal.py, needs 3 days of
history and its own harness) — 14 only checks the listing stays untouched and the card hides.
"""
import json
import sqlite3
import time
from contextlib import closing

import pytest

from khoreview_harness import A, ADMIN, B, C, D, DAY, Recorder, world  # noqa: F401

PHOTOS = ["P1", "P2", "P3"]
COLS = ("status", "confirmed_at", "last_shared_at", "updated_at")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    for key in ("AVAIL_MIN_SHARED_PHOTOS", "AVAIL_MAX_PRICE_GAP_PCT", "AVAIL_NEW_POST_DAYS", "AVAIL_UNCERTAIN_DAYS",
                "AVAIL_HIDE_DAYS", "AVAIL_KHO_MARK_RELEASE_DAYS"):
        monkeypatch.delenv(key, raising=False)


def av():
    from db import availability
    return availability


# ---- helpers (same shape as test_avail_l1) ------------------------------------------------------------------------

def _add(world, lid, broker, photos, status="submitted", **over):
    world.add(lid, broker, photos, status=status, **over)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET raw_text=? WHERE id=?",
                     (f"Cho thuê căn hộ đẹp mã {lid} liên hệ môi giới {broker} xem nhà ngay", lid))
        conn.commit()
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
    for table in ("listing_refresh_log", "tg_events", "tg_listing_status_log"):
        if world.rows("SELECT name FROM sqlite_master WHERE name=?", (table,)):
            logs[table] = world.rows(f"SELECT COUNT(*) AS n FROM {table} WHERE listing_id IN ({q})", lids)[0]["n"]
    return rows, logs


def _kho_ids(world):
    from db import public_stock
    from db.core import connect
    with closing(connect(world.path)) as conn:
        return sorted(l["id"] for _, l in public_stock.kho_copies(conn, world.path))


def _table(world, name):
    return bool(world.rows("SELECT name FROM sqlite_master WHERE name=?", (name,)))


def _marks(world, open_only=False):
    """kho_marks rows with listing_ids decoded into the set `ids`; [] when the table does not exist."""
    if not _table(world, "kho_marks"):
        return []
    rows = world.rows("SELECT * FROM kho_marks" + (" WHERE lifted_at IS NULL" if open_only else "")
                      + " ORDER BY created_at, id")
    for r in rows:
        r["ids"] = set(json.loads(r["listing_ids"]))
    return rows


def _holds(world, open_only=True):
    if not _table(world, "kho_age_holds"):
        return []
    rows = world.rows("SELECT * FROM kho_age_holds" + (" WHERE resolved_at IS NULL" if open_only else ""))
    for r in rows:
        r["ids"] = set(json.loads(r["listing_ids"]))
    return rows


def _lift_events(world):
    if not _table(world, "availability_events"):
        return []
    return world.rows("SELECT * FROM availability_events WHERE impact='kho_mark_lift'")


def _backdate(world, trigger, days):
    """The mark set by `trigger` (and the trigger's own status change) happened `days` ago. Needs kho_marks (L2)."""
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE kho_marks SET created_at=created_at-? WHERE trigger_listing_id=?", (days * DAY, trigger))
        conn.execute("UPDATE tg_listings SET updated_at=updated_at-? WHERE id=?", (days * DAY, trigger))
        conn.commit()


def trio(world, days=2):
    """A acts; B and C hold the same home (3 shared photos, prices within 15 %), all confirmed `days` ago, all on kho."""
    _add(world, "ka", A, PHOTOS)                                     # 12 M
    _add(world, "kb", B, PHOTOS, price_vnd=11_500_000)
    _add(world, "kc", C, PHOTOS, price_vnd=12_500_000)
    for lid in ("ka", "kb", "kc"):
        _age(world, lid, days)
    assert {"ka", "kb", "kc"} <= set(_kho_ids(world))               # fixture: the card is on the kho before
    return "ka", "kb", "kc"


def _rent(world, broker, lid, how="bot"):
    from db import deals, listing_rules
    if how == "bot":
        out = listing_rules.refresh_listing(broker, lid, "rented", source="bot")
    elif how == "web":
        out = listing_rules.change_listing_status(broker, lid, "rented", source="web")
    elif how == "deal":
        out = deals.create_deal(broker, client_name="Khách thử", commission_vnd=5_000_000, listing_id=lid, return_result=True)
        assert out["listing_rented"], out
        return out
    elif how == "deposited":
        out = listing_rules.change_listing_status(broker, lid, "deposited", source="bot")
    else:
        raise AssertionError(how)
    assert out["ok"], out
    return out


def _available(world, broker, lid):
    from db import listing_rules
    out = listing_rules.refresh_listing(broker, lid, "available", source="bot")
    assert out["ok"], out
    return out


_RQ = [0]


def _say(world, lid, answer):
    """The renter answers the DEAL30 question about `lid` (E5 = "deposited", E6 = "negotiating")."""
    from db import renter
    from renter import renter_deal_check
    renter.migrate(world.path)
    _RQ[0] += 1
    rid, tg, now = f"rq_avail_{_RQ[0]}", 88_000_000 + _RQ[0], time.time()
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status, created_at,"
                     " expires_at) VALUES (?,?,?,?,?,?,?,?)",
                     (rid, tg, "Khách", "0977000111", "vi", "chosen", now - 3600, now + 7 * DAY))
        conn.commit()
    return renter_deal_check.record_answer(tg, rid, lid, answer, path=world.path)


def _new_post(world, lid, broker):
    """E1 through the real publish door (as test_avail_l1._p_e1_new_post)."""
    from listings import write_core
    _add(world, lid, broker, PHOTOS, status="draft")
    world.set_parsed(lid, pet_policy=None, location=None)
    out = write_core.submit_listing(broker, listing_id=lid, duplicate_action="new", check_missing=False)
    assert out.get("ok") and world.listing(lid)["status"] == "submitted", out


def _ops(monkeypatch):
    from db import kho_review
    rec = Recorder()
    monkeypatch.setattr(kho_review, "send_via_ops", rec)
    return rec


# ---- ca 1 (phần L2): mọi đường L2 không đổi căn của B, C -------------------------------------------------------------

def _open_mark_with(*ids):
    def check(world):
        assert any(set(ids) <= m["ids"] for m in _marks(world, open_only=True)), _marks(world)
    return check


def _no_marks(world):
    assert _table(world, "kho_marks") and _marks(world) == []


def _all_lifted(world):
    assert _marks(world) and not _marks(world, open_only=True), _marks(world)


def _held(world):
    assert _marks(world, open_only=True) and any("kb" in h["ids"] for h in _holds(world)), _holds(world)


def _relisted(world):
    assert [m["lifted_reason"] for m in _marks(world)] == ["relisted"] and len(_lift_events(world)) == 1


def _pre_d_mark(days):
    """D (a 4th broker, same home) reports D's copy rented `days` ago: the mark B and C must not feel."""
    def pre(world):
        _add(world, "kd", D, PHOTOS)
        _age(world, "kd", 2)
        _rent(world, D, "kd")
        _backdate(world, "kd", days)
    return pre


def _pre_hold(world):
    _pre_d_mark(20)(world)
    _available(world, A, "ka")


def _step_hold_show(world):
    from db import kho_age
    hold = _holds(world)[0]
    kho_age.hold_action(ADMIN, hold["id"], "show", path=world.path)


def _step_relisted(world):
    _available(world, A, "ka")
    av().tick(path=world.path, now=time.time())
    av().tick(path=world.path, now=time.time())


def _step_ticks(world):
    from db import kho_age
    kho_age.tick(path=world.path)
    av().tick(path=world.path, now=time.time())
    kho_age.dashboard(path=world.path)


PATHS = {
    #  name: (pre-step, step, proof the step really ran)
    "e4_bot": (None, lambda w: _rent(w, A, "ka", "bot"), _open_mark_with("ka", "kb", "kc")),
    "e4_web": (None, lambda w: _rent(w, A, "ka", "web"), _open_mark_with("ka", "kb", "kc")),
    "e4_deal": (None, lambda w: _rent(w, A, "ka", "deal"), _open_mark_with("ka", "kb", "kc")),
    "e4b_deposited": (None, lambda w: _rent(w, A, "ka", "deposited"), _open_mark_with("ka", "kb", "kc")),
    "e5_deposit_said": (None, lambda w: _say(w, "ka", "deposited"), _open_mark_with("ka", "kb", "kc")),
    "e6_may_close": (None, lambda w: _say(w, "ka", "negotiating"), _no_marks),
    "lift_by_setter": (lambda w: _rent(w, A, "ka"), lambda w: _available(w, A, "ka"), _all_lifted),
    "hold_from_mark": (_pre_d_mark(20), lambda w: _available(w, A, "ka"), _held),
    "relisted_tick": (_pre_d_mark(31), _step_relisted, _relisted),
    "hold_show": (_pre_hold, _step_hold_show, _all_lifted),
    "kho_ticks_dashboard": (lambda w: _rent(w, A, "ka"), _step_ticks, _open_mark_with("kb", "kc")),
}


@pytest.mark.parametrize("name", sorted(PATHS))
def test_01_l2_other_brokers_listings_never_change(world, on, monkeypatch, name):
    _ops(monkeypatch)
    trio(world)
    pre, step, proof = PATHS[name]
    if pre:
        pre(world)
    before = _state(world, "kb", "kc")
    step(world)
    assert _state(world, "kb", "kc") == before, name
    proof(world)                                                     # not a vacuous invariant


# ---- dấu ẩn (E4, E4b, E5) ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how,kind", [("bot", "rented"), ("web", "rented"), ("deal", "deal")])
def test_12_rented_hides_the_card_but_not_the_other_brokers_listing(world, on, how, kind):
    from webapp import share
    ka, kb, kc = trio(world)
    assert world.stock_ids()                                         # the card is on /kho before
    _rent(world, A, ka, how)
    assert world.listing(ka)["status"] == "rented"
    marks = _marks(world, open_only=True)
    assert len(marks) == 1 and marks[0]["kind"] == kind and marks[0]["trigger_listing_id"] == ka, marks
    assert marks[0]["trigger_broker_id"] == A and {ka, kb, kc} <= marks[0]["ids"]
    kho = _kho_ids(world)
    assert kb not in kho and kc not in kho                           # /kho, bot khách, renter_stock read kho_copies
    assert world.stock_ids() == []                                   # the whole card left /kho
    for lid in (kb, kc):
        row = world.listing(lid)
        assert row["status"] == "submitted" and av().own_state(row) == "ok"
    shown = [r["id"] for r in share._page_rows({"listing_ids": [kb], "broker_id": B})]
    assert shown == [kb]                                             # still on B's /s/


def test_12b_one_open_mark_per_trigger_and_kind(world, on):
    ka, kb, _ = trio(world)
    _rent(world, A, ka)
    av().on_bad_news(ka, "rented")
    av().on_bad_news(ka, "rented")
    assert len([m for m in _marks(world, open_only=True) if m["trigger_listing_id"] == ka]) == 1


def test_13_deposited_hides_like_rented(world, on):
    ka, kb, kc = trio(world)
    _rent(world, A, ka, "deposited")
    assert world.listing(ka)["status"] == "deposited"
    marks = _marks(world, open_only=True)
    assert [m["kind"] for m in marks] == ["deposited"] and {kb, kc} <= marks[0]["ids"]
    assert kb not in _kho_ids(world) and kc not in _kho_ids(world)
    assert world.listing(kb)["status"] == "submitted"


def test_14_renter_says_deposited_hides_the_card_and_keeps_the_listing(world, on):
    ka, kb, kc = trio(world)
    before = _state(world, ka, kb, kc)
    assert _say(world, ka, "deposited")["changed"]
    assert _state(world, ka, kb, kc) == before                       # E5: no own listing changes, not even A's
    marks = _marks(world, open_only=True)
    assert [m["kind"] for m in marks] == ["deposit_said"] and {ka, kb, kc} <= marks[0]["ids"]
    assert not {ka, kb, kc} & set(_kho_ids(world))


@pytest.mark.parametrize("answer", ["negotiating", "not_renting"])
def test_14b_other_renter_answers_change_nothing(world, on, answer):
    ka, kb, kc = trio(world)
    before = _state(world, ka, kb, kc)
    _say(world, ka, answer)
    assert _state(world, ka, kb, kc) == before
    assert {ka, kb, kc} <= set(_kho_ids(world))
    assert av().on_bad_news is not None                              # the L2 entry point exists (else: L2 not built)
    assert _marks(world) == []                                       # E6: no spread


# ---- gỡ dấu (2.3) --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how", ["available", "status_submitted"])
def test_15_setter_takes_it_back(world, on, how):
    from db import listing_rules
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    assert kb not in _kho_ids(world)
    if how == "available":
        _available(world, A, ka)
    else:
        out = listing_rules.change_listing_status(A, ka, "submitted", source="web")
        assert out["ok"], out
    assert _marks(world) and _marks(world, open_only=True) == []
    assert {ka, kb, kc} <= set(_kho_ids(world))


def test_15b_deposit_said_lifted_by_the_owner_of_that_listing(world, on):
    ka, kb, kc = trio(world)
    _say(world, ka, "deposited")
    assert kb not in _kho_ids(world)
    _available(world, A, ka)                                         # A owns the listing the renter spoke about
    assert _marks(world) and _marks(world, open_only=True) == []
    assert {ka, kb, kc} <= set(_kho_ids(world))


@pytest.mark.parametrize("days", [5, 20])
def test_16_other_broker_available_inside_window_makes_one_hold(world, on, monkeypatch, days):
    """5 days: the 21/11 window also sees it (same hold id); 20 days: only the mark path can make the hold."""
    from db import kho_age
    rec = _ops(monkeypatch)
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    _backdate(world, ka, days)
    _available(world, B, kb)                                         # B: "Còn trống" on B's own copy
    assert world.listing(ka)["status"] == "rented"                   # nobody touches A's listing
    holds = _holds(world)
    assert len(holds) == 1 and kb in holds[0]["ids"], holds          # made at once, before any tick
    assert len(_marks(world, open_only=True)) == 1                   # the mark stays
    assert kb not in _kho_ids(world) and kc not in _kho_ids(world)
    kho_age.tick(path=world.path)
    kho_age.tick(path=world.path)
    assert len(rec.calls) == 1, rec.calls                            # Khanh told once
    assert len(_holds(world)) == 1
    kho_age.hold_action(ADMIN, holds[0]["id"], "show", path=world.path)
    assert _holds(world) == [] and _marks(world, open_only=True) == []
    lifted = _marks(world)[0]
    assert lifted["lifted_at"] is not None and lifted["lifted_by"] == ADMIN
    kho_age.tick(path=world.path)                                    # the 21/11 detector must not hide it again
    assert {kb, kc} <= set(_kho_ids(world))


@pytest.mark.parametrize("how", ["confirm", "new_post"])
def test_17_after_release_days_the_mark_lifts_as_relisted(world, on, monkeypatch, how):
    _ops(monkeypatch)
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    _backdate(world, ka, 31)
    if how == "confirm":
        _available(world, B, kb)
    else:
        _new_post(world, "kd", D)                                    # another broker posts the home again
    for _ in range(2):                                               # tick twice = once
        av().tick(path=world.path, now=time.time())
    marks = _marks(world)
    assert len(marks) == 1 and marks[0]["lifted_at"] is not None and marks[0]["lifted_reason"] == "relisted", marks
    assert len(_lift_events(world)) == 1
    assert _holds(world) == []
    assert {kb, kc} <= set(_kho_ids(world))
    assert world.listing(ka)["status"] == "rented"


def test_17b_release_days_read_from_admin_setting(world, on, monkeypatch):
    monkeypatch.setenv("AVAIL_KHO_MARK_RELEASE_DAYS", "40")
    _ops(monkeypatch)
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    _backdate(world, ka, 31)
    _available(world, B, kb)
    av().tick(path=world.path, now=time.time())
    assert len(_marks(world, open_only=True)) == 1 and _lift_events(world) == []
    assert any(kb in h["ids"] for h in _holds(world))                # 31 < 40: a hold, Khanh decides
    assert kb not in _kho_ids(world)


def test_17c_tick_without_fresh_news_lifts_nothing(world, on):
    ka, kb, _ = trio(world)
    _rent(world, A, ka)
    _backdate(world, ka, 45)
    av().tick(path=world.path, now=time.time())
    assert len(_marks(world, open_only=True)) == 1 and _lift_events(world) == []
    assert kb not in _kho_ids(world)


def test_18_two_reports_two_marks(world, on):
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    _rent(world, C, kc, "deposited")
    assert len(_marks(world, open_only=True)) == 2
    _available(world, A, ka)                                         # A takes back A's mark only
    still = _marks(world, open_only=True)
    assert [m["trigger_listing_id"] for m in still] == [kc]
    assert kb not in _kho_ids(world)                                 # C's mark still hides B's copy
    assert world.listing(kb)["status"] == "submitted"


# ---- XRENTCONFIRM 29/11 giữ, A báo căn của B không ẩn thẻ (Khanh 10/12 ý 4) -----------------------------------------

def test_19_a_reports_b_listing_rented_changes_nothing(world, on):
    from db import deals
    ka, kb, kc = trio(world)
    before = _state(world, kb, kc)
    out = deals.create_deal(A, client_name="Khách thử", commission_vnd=5_000_000, listing_id=kb, return_result=True)
    assert out["deal_id"] and not out["listing_rented"]
    assert world.listing(kb)["status"] == "submitted"
    assert _state(world, kb, kc)[0] == before[0]                     # status/confirmed_at/last_shared_at/updated_at
    assert _marks(world, open_only=True) == []                       # no hidden card from A's word about B
    assert {kb, kc} <= set(_kho_ids(world))


def test_19b_when_b_presses_rented_the_card_hides(world, on):
    from db import deals
    ka, kb, kc = trio(world)
    deals.create_deal(A, client_name="Khách thử", commission_vnd=5_000_000, listing_id=kb, return_result=True)
    _rent(world, B, kb)
    assert world.listing(kb)["status"] == "rented"
    assert any(m["trigger_listing_id"] == kb for m in _marks(world, open_only=True))
    assert ka not in _kho_ids(world) and kc not in _kho_ids(world)


# ---- bảng tuổi kho + công tắc --------------------------------------------------------------------------------------

def test_dashboard_shows_a29_and_a30(world, on):
    from db import kho_age
    from db.availability_text import TEXTS
    ka, _, _ = trio(world)
    _rent(world, A, ka)
    dump = json.dumps(kho_age.dashboard(path=world.path), ensure_ascii=False)
    assert TEXTS["A29"]["vi"] in dump and TEXTS["A30"]["vi"] in dump


def test_off_sets_no_mark(world, monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    ka, kb, kc = trio(world)
    _rent(world, A, ka)
    _say(world, kb, "deposited")
    assert _marks(world) == []
    assert {kb, kc} <= set(_kho_ids(world))
    assert not av().on_bad_news(ka, "rented")
    assert _marks(world) == []

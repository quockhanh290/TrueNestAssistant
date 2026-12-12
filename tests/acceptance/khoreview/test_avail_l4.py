"""AVAIL L4 (Khanh 10/12/2026): «căn còn trống», lượt 4 = tín hiệu ngầm. Spec docs/design/availability-spec-2026-12-10.md
mục 6, 10.2 ca 1 (phần L4) và ca 29, mục 11 dòng L4. Hợp đồng giả định: docs/design/availability-l4-api-2026-12-11.md.

ACCEPTANCE FILE (Opus viết): người code không sửa, đổi tên, skip hay xfail tệp này; làm cho xanh bằng mã sản phẩm.

Phạm vi:
- 4 tín hiệu MẠNH trên căn của MG làm hành động: confirmed_at = lúc đó, rồi on_confirmed lan thẻ kho. Không ghi
  listing_refresh_log (MG không chủ động bấm «Còn trống»).
  MG nhận buổi xem (confirm_viewing), MG nhận lịch đặt từ /s/ (confirm_viewing của buổi sinh từ share_bookings),
  MG trả «chưa thuê» câu liên MG (xbroker_rent.answer yes=False), MG nhận căn trong buổi xem (answer_viewing_listing ok).
- 3 tín hiệu YẾU: cột tg_listings.soft_signal_at; giảm giá (tăng giá: không gì), dời lịch xem, khách debrief ưng /
  chưa ưng. Độ tươi = max(xác nhận, min(chia sẻ, xác nhận + N), min(tín hiệu, xác nhận + N)), N = SHARE_FRESH_MAX_DAYS
  (mặc định 7). Không ghi nhật ký phạt; thẻ kho nhận giá trị đã có trần.
- Căn MG khác không bao giờ đổi; AVAIL tắt = như main (không ghi cột, không lan).
Số đo dùng đồng hồ thật kẹp hai đầu [t0, t1] cho «bây giờ», còn mọi mốc cũ do test đặt nên các phép so có trần là
phép so bằng (xác nhận cũ + 7 ngày)."""
import datetime as dt
import sqlite3
import time
from contextlib import closing

import pytest

from khoreview_harness import A, B, C, D, DAY, world  # noqa: F401

PHOTOS = ["P1", "P2", "P3"]
OTHER_HOME = ["Q1", "Q2", "Q3"]
CAP = 7 * DAY                                     # SHARE_FRESH_MAX_DAYS mặc định (db/settings.py)
BASE_COLS = ("status", "confirmed_at", "last_shared_at", "updated_at")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    for key in ("AVAIL_MIN_SHARED_PHOTOS", "AVAIL_MAX_PRICE_GAP_PCT", "AVAIL_NEW_POST_DAYS", "AVAIL_UNCERTAIN_DAYS",
                "AVAIL_HIDE_DAYS", "SHARE_FRESH_MAX_DAYS"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def off(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    monkeypatch.delenv("SHARE_FRESH_MAX_DAYS", raising=False)


# ---- dựng dữ liệu ---------------------------------------------------------------------------------------------------

def _exec(world, sql, args=()):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute(sql, args)
        conn.commit()


def _add(world, lid, broker, photos, **over):
    world.add(lid, broker, photos, **over)
    _exec(world, "UPDATE tg_listings SET raw_text=? WHERE id=?",
          (f"Cho thuê căn hộ đẹp mã {lid} liên hệ môi giới {broker} xem nhà ngay", lid))
    return lid


def _has_col(world, col):
    return any(r["name"] == col for r in world.rows("PRAGMA table_info(tg_listings)"))


def _age(world, lid, days):
    ts = time.time() - days * DAY
    sets = "created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL"
    if _has_col(world, "soft_signal_at"):
        sets += ", soft_signal_at=NULL"
    _exec(world, f"UPDATE tg_listings SET {sets} WHERE id=?", (ts, ts, ts, lid))
    return ts


def _trio(world):
    """A làm hành động trên ka; kb (B) và kc (C) cùng căn (3 ảnh chung); ka2 là căn khác của A."""
    _add(world, "ka", A, PHOTOS)                                   # 12 M
    _add(world, "kb", B, PHOTOS, price_vnd=11_000_000)
    _add(world, "kc", C, PHOTOS, price_vnd=12_500_000)
    _add(world, "ka2", A, OTHER_HOME, district="Sơn Trà", building_name="Other Tower", street="9 Ngo Quyen")


def _reset(world, ka_days=20):
    """Đặt lại tuổi sau khi dựng buổi xem / trang chia sẻ (dựng có thể đã làm tươi): ka, ka2 `ka_days` ngày, kb, kc 25
    ngày, xoá kho_group_fresh. Trả về mốc xác nhận cũ của ka."""
    conf = _age(world, "ka", ka_days)
    _age(world, "ka2", ka_days)
    _age(world, "kb", 25)
    _age(world, "kc", 25)
    if world.rows("SELECT name FROM sqlite_master WHERE name='kho_group_fresh'"):
        _exec(world, "DELETE FROM kho_group_fresh")
    return conf


def _others(world):
    """Ảnh chụp căn B, C (cột + mọi nhật ký) cho bất biến ca 1."""
    cols = BASE_COLS + (("soft_signal_at",) if _has_col(world, "soft_signal_at") else ())
    rows = world.rows(f"SELECT id, {', '.join(cols)} FROM tg_listings WHERE id IN ('kb','kc') ORDER BY id")
    logs = {}
    for table in ("listing_refresh_log", "tg_events", "tg_listing_status_log"):
        if world.rows("SELECT name FROM sqlite_master WHERE name=?", (table,)):
            logs[table] = world.rows(f"SELECT COUNT(*) AS n FROM {table} WHERE listing_id IN ('kb','kc')")[0]["n"]
    return rows, logs


def _refresh_log(world, lid):
    if not world.rows("SELECT name FROM sqlite_master WHERE name='listing_refresh_log'"):
        return 0
    return world.rows("SELECT COUNT(*) AS n FROM listing_refresh_log WHERE listing_id=?", (lid,))[0]["n"]


def _group_fresh(world):
    if not world.rows("SELECT name FROM sqlite_master WHERE name='kho_group_fresh'"):
        return {}
    return {r["listing_id"]: r["fresh_at"] for r in world.rows("SELECT listing_id, fresh_at FROM kho_group_fresh")}


def _kho_ids(world):
    from db import public_stock
    from db.core import connect
    with closing(connect(world.path)) as conn:
        return sorted(l["id"] for _, l in public_stock.kho_copies(conn, world.path))


def _row(world, lid):
    return world.listing(lid)


def _soft(world, lid):
    assert _has_col(world, "soft_signal_at"), "cột tg_listings.soft_signal_at chưa có (L4, mục 6)"
    return world.rows("SELECT soft_signal_at FROM tg_listings WHERE id=?", (lid,))[0]["soft_signal_at"]


def _fresh(world, lid):
    from db import listings
    return listings.fresh_ts(_row(world, lid))


def _vn(days, hh):
    from db import vntime
    day = (vntime.now() + dt.timedelta(days=days)).date()
    return dt.datetime.combine(day, dt.time(hh, 0), tzinfo=vntime.VN_TZ).timestamp()


def _viewing(ids, status):
    from listings import write_core
    out = write_core.schedule_viewing(A, client_name="", listing_ids=ids, scheduled_at=_vn(2, 10), status=status)
    assert out.get("ok") and out.get("viewing_id"), ("dựng: tạo buổi xem", out)
    return out["viewing_id"]


def _share_viewing(ids):
    import db
    from db import share as share_db, vntime
    token = share_db.create_share_page(A, ids)
    page = db.get_share_page(token, bump_view=False)
    day = (vntime.now() + dt.timedelta(days=2)).date().isoformat()
    res = share_db.create_share_booking_with_pending(
        page, token, "Emma Wilson", "0905123456", listing_ids=ids, preferred_date=day, preferred_band="morning",
        contact_channel="zalo")
    assert res.get("ok") and res.get("viewing_id"), ("dựng: đặt lịch từ /s/", res)
    assert world_rows_booking(res["viewing_id"]), "dựng: share_bookings có dòng của buổi xem"
    return res["viewing_id"]


def world_rows_booking(viewing_id):
    from db import share as share_db
    with closing(share_db.connect()) as conn:
        return conn.execute("SELECT id FROM share_bookings WHERE viewing_id=?", (viewing_id,)).fetchall()


def _debrief_home(world, lid, broker=A, rid="rq_l4"):
    """Một yêu cầu khách thuê đã xem căn `lid` của `broker` 2 giờ trước; trả về (tg_id, request_id, home_key)."""
    import db
    from db import renter
    renter.migrate(world.path)
    now = time.time()
    slot = now - 2 * 3600
    vid = db.create_viewing(broker, listing_ids=[lid], scheduled_at=slot)
    tg = 5550001
    _exec(world, "INSERT INTO renter_requests(id, renter_telegram_id, created_at, expires_at) VALUES (?,?,?,?)",
          (rid, tg, now - 3 * DAY, now + 30 * DAY))
    _exec(world, "INSERT INTO renter_contact_intents(request_id, broker_id, status, created_at, viewing_id, slot_at)"
                 " VALUES (?,?,?,?,?,?)", (rid, broker, "booked", now - DAY, vid, slot))
    _exec(world, "INSERT INTO renter_shortlist(request_id, broker_id, listing_id, created_at) VALUES (?,?,?,?)",
          (rid, broker, lid, now - DAY))
    _exec(world, "INSERT INTO renter_offer_codes(request_id, kind, target, code) VALUES (?,?,?,?)",
          (rid, "home", lid, "h1"))
    return tg, rid, "h1"


# ---- các đường L4: mỗi đường = (dựng, hành động) -------------------------------------------------------------------

def _setup_viewing(world):
    return {"vid": _viewing(["ka"], "pending")}


def _act_viewing(world, ctx):
    from listings import write_core
    out = write_core.confirm_viewing(A, ctx["vid"], source="web", hour="10:00")
    assert out.get("ok") and out.get("kind") == "confirmed", out


def _setup_share(world):
    return {"vid": _share_viewing(["ka"])}


def _setup_viewing_listing(world):
    return {"vid": _viewing(["ka2", "ka"], "pending")}


def _act_viewing_listing(world, ctx):
    from listings import write_core
    out = write_core.answer_viewing_listing(A, ctx["vid"], "ka", True, source="web")
    assert out.get("ok") and out.get("listing_state") == "ok", out


def _setup_xrent(world):
    from db import xbroker_rent
    out = xbroker_rent.report_rented(D, "ka", "deal")
    assert out.get("kind") == "asked", ("dựng: MG D báo căn của A đã thuê", out)
    return {"cid": out["confirm_id"]}


def _act_xrent(world, ctx):
    from db import xbroker_rent
    out = xbroker_rent.answer(ctx["cid"], A, False)
    assert out == {"ok": True, "kind": "kept"}, out
    assert _row(world, "ka")["status"] == "submitted"


def _setup_none(world):
    return {}


def _act_price_bot(world, ctx):
    from db import listing_rules
    out = listing_rules.edit_listing_field(A, "ka", "price_vnd", 11_500_000, source="bot")
    assert out.get("ok"), out
    assert (_row(world, "ka")["parsed"] or {}).get("price_vnd") == 11_500_000


def _act_price_db(world, ctx):
    import db
    db.update_listing_field("ka", "price_vnd", 11_500_000)
    assert (_row(world, "ka")["parsed"] or {}).get("price_vnd") == 11_500_000


def _setup_scheduled(world):
    return {"vid": _viewing(["ka"], "scheduled")}


def _act_reschedule(world, ctx):
    from listings import write_core
    out = write_core.reschedule_viewing(A, ctx["vid"], _vn(2, 11), source="web")
    assert out.get("ok") and out.get("kind") == "rescheduled", out


def _setup_debrief(world):
    return {"home": _debrief_home(world, "ka")}


def _debrief_act(verdict, **kw):
    def act(world, ctx):
        from renter import renter_debrief
        tg, rid, home = ctx["home"]
        _body, status = renter_debrief.record(tg, rid, home, verdict, now=time.time(), **kw)
        assert status == 200, (verdict, _body, status)
    return act


STRONG = {
    "viewing_confirmed": (_setup_viewing, _act_viewing),
    "share_booking_confirmed": (_setup_share, _act_viewing),
    "viewing_listing_ok": (_setup_viewing_listing, _act_viewing_listing),
    "xrent_not_rented": (_setup_xrent, _act_xrent),
}
WEAK = {
    "price_drop_bot": (_setup_none, _act_price_bot),
    "price_drop_db": (_setup_none, _act_price_db),
    "viewing_moved": (_setup_scheduled, _act_reschedule),
    "debrief_liked": (_setup_debrief, _debrief_act("liked")),
    "debrief_disliked": (_setup_debrief, _debrief_act("disliked")),
}


def _run(world, paths, name, ka_days=20):
    _trio(world)
    setup, act = paths[name]
    ctx = setup(world)
    conf = _reset(world, ka_days)
    before = _others(world)
    log_before = _refresh_log(world, "ka")
    t0 = time.time()
    act(world, ctx)
    t1 = time.time()
    return conf, before, log_before, t0, t1


# ---- ca 1 (phần L4): căn MG khác không bao giờ đổi, và đường đó thật sự lan ----------------------------------------

@pytest.mark.parametrize("name", sorted(STRONG) + sorted(WEAK))
def test_01_l4_other_brokers_listings_never_change(world, on, name):
    paths = {**STRONG, **WEAK}
    _conf, before, _log, _t0, _t1 = _run(world, paths, name)
    assert _others(world) == before, name
    assert set(_group_fresh(world)) == {"kb", "kc"}, (name, "đường L4 phải lan thẻ kho của nhóm", _group_fresh(world))


# ---- tín hiệu mạnh ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(STRONG))
def test_29a_strong_signal_confirms_own_listing_and_card(world, on, name):
    conf, _before, log_before, t0, t1 = _run(world, STRONG, name)
    ka = _row(world, "ka")
    assert t0 <= ka["confirmed_at"] <= t1, (name, "confirmed_at của căn A = lúc MG làm", ka["confirmed_at"] - conf)
    assert ka["status"] == "submitted"
    from db import availability
    assert availability.own_state(ka) == "ok"                       # 20 ngày «chưa chắc» -> 0 ngày
    gf = _group_fresh(world)
    assert gf.get("kb") == pytest.approx(ka["confirmed_at"]) and gf.get("kc") == pytest.approx(ka["confirmed_at"])
    assert {"ka", "kb", "kc"} <= set(_kho_ids(world))               # trước: cả ba ≥ 19 ngày, ẩn
    assert _refresh_log(world, "ka") == log_before, "tín hiệu mạnh không ghi listing_refresh_log (luật phạt)"


def test_29a2_strong_signal_before_is_hidden(world, on):
    """Mốc so cho 29a: trước tín hiệu, ka 20 ngày và kb/kc 25 ngày đều không ở kho."""
    _trio(world)
    _reset(world)
    assert not {"ka", "kb", "kc"} & set(_kho_ids(world))


def test_29b_viewing_confirm_only_refreshes_the_homes_the_broker_kept(world, on):
    """Nhận buổi xem nhưng bỏ ka2 (chủ nhà không đồng ý): chỉ ka tươi; ka2 (state no) giữ nguyên."""
    from listings import write_core
    _trio(world)
    vid = _viewing(["ka", "ka2"], "pending")
    _reset(world)
    old2 = _row(world, "ka2")["confirmed_at"]
    t0 = time.time()
    out = write_core.confirm_viewing(A, vid, source="web", hour="10:00", ok_listing_ids=["ka"])
    assert out.get("ok"), out
    assert _row(world, "ka")["confirmed_at"] >= t0
    assert _row(world, "ka2")["confirmed_at"] == pytest.approx(old2)


def test_29c_answer_viewing_listing_no_is_not_a_signal(world, on):
    from listings import write_core
    _trio(world)
    vid = _viewing(["ka2", "ka"], "pending")
    conf = _reset(world)
    out = write_core.answer_viewing_listing(A, vid, "ka", False, source="web")
    assert out.get("ok") and out.get("listing_state") == "no", out
    assert _row(world, "ka")["confirmed_at"] == pytest.approx(conf)
    assert _group_fresh(world) == {}
    assert _soft(world, "ka") is None


def test_29d_xrent_yes_is_not_a_freshness_signal(world, on):
    """MG chủ trả «Đúng, đã thuê»: căn sang rented, không có lần xác nhận còn trống nào."""
    from db import xbroker_rent
    _trio(world)
    cid = xbroker_rent.report_rented(D, "ka", "deal")["confirm_id"]
    conf = _reset(world)
    assert xbroker_rent.answer(cid, A, True)["kind"] == "rented"
    ka = _row(world, "ka")
    assert ka["status"] == "rented" and ka["confirmed_at"] == pytest.approx(conf)
    assert _group_fresh(world) == {}
    assert _soft(world, "ka") is None


# ---- tín hiệu yếu -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(WEAK))
def test_29e_weak_signal_soft_fresh_capped_at_seven_days(world, on, name):
    conf, _before, log_before, t0, t1 = _run(world, WEAK, name, ka_days=20)
    ka = _row(world, "ka")
    soft = _soft(world, "ka")
    assert soft is not None and t0 <= soft <= t1, (name, soft)
    assert ka["confirmed_at"] == pytest.approx(conf), (name, "tín hiệu yếu không đổi confirmed_at")
    assert _fresh(world, "ka") == pytest.approx(conf + CAP), (name, "20 ngày -> 13 ngày, trần 7 ngày")
    from db import availability
    assert availability.own_state(ka) == "ok"                       # 13 ngày ≤ 15
    gf = _group_fresh(world)
    assert gf.get("kb") == pytest.approx(conf + CAP) and gf.get("kc") == pytest.approx(conf + CAP), (name, gf)
    assert {"ka", "kb", "kc"} <= set(_kho_ids(world))               # 13 ngày < 19
    assert _refresh_log(world, "ka") == log_before, (name, "tín hiệu yếu không ghi nhật ký phạt")


@pytest.mark.parametrize("name", ["viewing_moved", "price_drop_bot"])
def test_29f_weak_signal_on_a_young_listing_is_the_signal_itself(world, on, name):
    """ka 3 ngày tuổi: xác nhận + 7 ngày còn ở tương lai, nên độ tươi = đúng lúc tín hiệu."""
    conf, _before, _log, t0, t1 = _run(world, WEAK, name, ka_days=3)
    soft = _soft(world, "ka")
    assert soft is not None and t0 <= soft <= t1
    assert _fresh(world, "ka") == pytest.approx(soft)
    assert _row(world, "ka")["confirmed_at"] == pytest.approx(conf)


def test_29g_price_rise_or_same_price_is_nothing(world, on):
    from db import listing_rules
    _trio(world)
    conf = _reset(world)
    assert listing_rules.edit_listing_field(A, "ka", "price_vnd", 12_500_000, source="bot").get("ok")
    assert listing_rules.edit_listing_field(A, "ka", "price_vnd", 12_500_000, source="web").get("ok")
    assert _soft(world, "ka") is None
    assert _row(world, "ka")["confirmed_at"] == pytest.approx(conf)
    assert _fresh(world, "ka") == pytest.approx(conf)
    assert _group_fresh(world) == {}


def test_29h_debrief_not_viewed_is_no_signal(world, on):
    from renter import renter_debrief
    _trio(world)
    tg, rid, home = _debrief_home(world, "ka")
    conf = _reset(world)
    _body, status = renter_debrief.record(tg, rid, home, "not_viewed", reason="renter_busy", now=time.time())
    assert status == 200, _body
    assert _soft(world, "ka") is None and _row(world, "ka")["confirmed_at"] == pytest.approx(conf)
    assert _group_fresh(world) == {}


def test_29i_soft_and_share_extensions_do_not_stack_past_the_cap(world, on):
    """Chia sẻ rồi giảm giá: hai gia hạn cùng trần, không cộng dồn quá xác nhận + 7 ngày."""
    from db import listing_rules
    _trio(world)
    conf = _reset(world)
    _exec(world, "UPDATE tg_listings SET last_shared_at=? WHERE id='ka'", (time.time(),))
    assert listing_rules.edit_listing_field(A, "ka", "price_vnd", 11_500_000, source="bot").get("ok")
    assert _soft(world, "ka") is not None
    assert _fresh(world, "ka") == pytest.approx(conf + CAP)


# ---- AVAIL tắt: như main -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(STRONG) + sorted(WEAK))
def test_28_l4_off_is_main(world, off, name):
    paths = {**STRONG, **WEAK}
    conf, before, log_before, _t0, _t1 = _run(world, paths, name)
    ka = _row(world, "ka")
    assert _others(world) == before
    if name == "xrent_not_rented":
        assert ka["status"] == "submitted"
    assert ka["confirmed_at"] == pytest.approx(conf), (name, "tắt: không ghi confirmed_at")
    assert _soft(world, "ka") is None, (name, "tắt: không ghi soft_signal_at (cột vẫn có, do migrate)")
    assert _group_fresh(world) == {}, name
    assert _refresh_log(world, "ka") == log_before

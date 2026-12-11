"""Bộ dựng market.db từ bản chụp đêm Radar — test chấp nhận (lô L0).

Đặc tả: docs/design/market-bulletin-spec-2026-12-11.md mục 13; nguồn luật: docs/design/
market-bulletin-radar-pipeline-2026-12-11.md mục 0 («CẬP NHẬT 11/12»), 2.2–2.3, 3, 4.3, 5.1.
Bản chụp mini + số tính tay: tests/market_build_fixture.py. Lược đồ đích = tests/market_bulletin_fixture.py (hợp đồng).
Đỏ tới khi có db/market/build.py.
"""
import hashlib
import importlib
import json
import os
import re
import sqlite3
import stat
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import market_build_fixture as BF  # noqa: E402
import market_bulletin_fixture as MF  # noqa: E402

TOL = 0.051  # «đúng tới 0,1»


def _mod():
    try:
        return importlib.import_module("db.market.build")
    except ImportError as e:
        pytest.fail(f"thiếu module db.market.build (đặc tả mục 13, lô L0): {e}")


def run_build(snap_dir, out, now=BF.NOW, **kw):
    return _mod().build(snapshot_dir=str(snap_dir), out=str(out), now=now, **kw)


def ro(path):
    return sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)


def q(path, sql, args=()):
    con = ro(path)
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def meta(path):
    return dict(q(path, "SELECT key, value FROM meta"))


def cell(path, district, bed):
    con = ro(path)
    con.row_factory = sqlite3.Row
    try:
        r = con.execute("SELECT * FROM price_lookup WHERE district=? AND bed=?", (district, bed)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


def dump(path):
    """Nội dung mọi bảng, không phụ thuộc thứ tự dòng."""
    out = {}
    con = ro(path)
    try:
        for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            out[t] = sorted(con.execute(f'SELECT * FROM "{t}"').fetchall(), key=repr)
    finally:
        con.close()
    return out


def dir_state(d):
    return {fn: BF.file_state(os.path.join(d, fn)) for fn in sorted(os.listdir(d))} if os.path.isdir(d) else {}


@pytest.fixture
def snaps(tmp_path):
    d = tmp_path / "backup-staging"
    BF.make_snapshots(str(d))
    return d


@pytest.fixture
def built(tmp_path, snaps):
    out = tmp_path / "market" / "market.db"
    assert run_build(snaps, out) == 0
    return out


# ------------------------------------------------------------------ hợp đồng lược đồ + meta

def _schema(con):
    res = {}
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        res[t] = [(r[1], (r[2] or "").upper(), r[3], r[5]) for r in con.execute(f'PRAGMA table_info("{t}")')]
    return res


def test_luoc_do_khop_hop_dong_codex(built):
    ref = sqlite3.connect(":memory:")
    ref.executescript(MF.SCHEMA)
    con = ro(built)
    try:
        assert _schema(con) == _schema(ref)
        idx = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        assert {"supply_offer_day", "demand_post_day"} <= idx
        assert con.execute("PRAGMA journal_mode").fetchone()[0].lower() == "delete"
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        con.close()


def test_meta(built):
    m = meta(built)
    assert m["budget_window_days"] == "90"
    assert m["built_at"] == BF.NOW.isoformat(timespec="seconds")
    assert m["snapshot_stamp"] == BF.STAMP_SWEEP
    assert m["snapshot_stamp_supply"] == BF.STAMP_SUPPLY
    assert m["data_day"] == BF.DATA_DAY
    assert (m["week_start"], m["week_end"], m["prev_week_start"]) == (BF.WEEK_START, BF.WEEK_END, BF.PREV_START)
    assert m["status"] == "ok"
    assert m["schema_version"] == "1"
    assert (m["supply_from"], m["supply_to"]) == ("2026-10-26", BF.DATA_DAY)
    assert m["demand_since"] == "2026-09-01"
    assert m["radar_last_run_at"] == "2026-11-29 23:58:00"


# ------------------------------------------------------------------ số đúng

def test_price_lookup_du_36_o(built):
    rows = q(built, "SELECT district, bed FROM price_lookup")
    assert len(rows) == BF.EXPECTED["price_lookup_rows"]
    dists = {d for d, _ in rows}
    assert dists == {"Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Hoà Vang",
                     "Hội An", "Tất cả"}
    assert {b for _, b in rows} == {"studio", "1", "2", "3+"}
    empty = cell(built, "Hội An", "2")
    assert empty["supply_n"] == 0 and empty["demand_n"] == 0
    assert empty["supply_median"] is None and empty["demand_median"] is None


@pytest.mark.parametrize("key", sorted(BF.EXPECTED["cells"]), ids=lambda k: f"{k[0]}|{k[1]}")
def test_o_gia_va_khach_dung_so_tinh_tay(built, key):
    exp = BF.EXPECTED["cells"][key]
    got = cell(built, *key)
    assert got is not None, key
    for f, v in exp.items():
        if f == "week_le":
            le = json.loads(got["week_supply_le"])
            for lvl, pct in v.items():
                assert le[lvl] == pytest.approx(pct, abs=TOL), (key, f, lvl)
        elif f == "demand_ge":
            ge = json.loads(got["demand_ge"])
            for lvl, pct in v.items():
                assert ge[lvl] == pytest.approx(pct, abs=TOL), (key, f, lvl)
        elif v is None:
            assert got[f] is None, (key, f)
        elif isinstance(v, int):
            assert got[f] == v, (key, f)
        else:
            assert got[f] == pytest.approx(v, abs=TOL), (key, f)


def test_luoi_muc_gia_05_tr_tu_3_toi_40(built):
    got = cell(built, "Sơn Trà", "2")
    want = [MF.key(x) for x in MF.levels()]
    assert sorted(json.loads(got["demand_ge"]), key=float) == want
    assert sorted(json.loads(got["week_supply_le"]), key=float) == want
    assert json.loads(cell(built, "Liên Chiểu", "3+")["demand_ge"]) == {}   # không ai ghi ngân sách


def test_supply_hist_theo_o_2_tr(built):
    xs = [15, 18, 20, 21, 22, 25, 25]
    edges = [6 + 2 * i for i in range(18)]
    want = [0] * 19
    for x in xs:
        want[sum(1 for e in edges if x >= e)] += 1
    want = [round(100 * c / len(xs), 1) for c in want]
    got = json.loads(cell(built, "Sơn Trà", "2")["supply_hist"])
    assert got == pytest.approx(want, abs=TOL)


def test_market_week_so_tuan(built):
    for (ws, metric, dim), v in BF.EXPECTED["week"].items():
        rows = q(built, "SELECT value FROM market_week WHERE week_start=? AND metric=? AND dim=?", (ws, metric, dim))
        assert rows, (ws, metric, dim)
        assert rows[0][0] == pytest.approx(v, abs=TOL), (ws, metric, dim)
    weeks = {r[0] for r in q(built, "SELECT DISTINCT week_start FROM market_week")}
    assert weeks == {BF.WEEK_START, BF.PREV_START}


# ------------------------------------------------------------------ bảng thô

def test_supply_offer_35_ngay_bo_trung_bo_ban(built):
    assert q(built, "SELECT count(*) FROM supply_offer")[0][0] == BF.EXPECTED["supply_offer_n"]
    rows = {r["post_id"]: r for r in BF.supply_rows()}
    keys = {r[0] for r in q(built, "SELECT k FROM supply_offer")}
    for pid, r in rows.items():
        excluded = r["dup_of"] or r["kind"] != "rent" or r["first_seen_date"] < "2026-10-26"
        assert (BF.k16(pid) in keys) == (not excluded), pid
    days = q(built, "SELECT min(day), max(day) FROM supply_offer")[0]
    assert days[0] >= "2026-10-26" and days[1] == BF.DATA_DAY


def test_supply_offer_truong_tach(built):
    def row(pid):
        con = ro(built)
        con.row_factory = sqlite3.Row
        try:
            return dict(con.execute("SELECT * FROM supply_offer WHERE k=?", (BF.k16(pid),)).fetchone())
        finally:
            con.close()
    on = row(BF.FLAG_ROW_ON)
    assert (on["district"], on["bed"], on["ptype"], on["price_m"]) == ("Sơn Trà", "2", "apartment", 15.0)
    assert [on[c] for c in ("has_term", "has_avail", "pets_ok", "has_includes", "has_wifi", "has_ac",
                            "has_kitchen")] == [1] * 7
    off = row(BF.FLAG_ROW_OFF)
    assert [off[c] for c in ("has_term", "has_avail", "pets_ok", "has_includes", "has_wifi", "has_ac",
                             "has_kitchen")] == [0] * 7
    by_price = {r["price_vnd"]: r["post_id"] for r in BF.supply_rows() if r["district"] == "Son Tra"}
    assert row(by_price[150_000_000])["price_m"] is None
    assert row(by_price[500_000])["price_m"] is None
    zero = [r["post_id"] for r in BF.supply_rows() if r["bedrooms"] == 0.0][0]
    assert row(zero)["bed"] == "studio"
    none_d = [r["post_id"] for r in BF.supply_rows() if r["district"] is None][0]
    assert row(none_d)["district"] is None


def test_demand_post_bo_trung_giu_gio_som(built):
    assert q(built, "SELECT count(*) FROM demand_post")[0][0] == BF.EXPECTED["demand_post_n"]
    ks = [r[0] for r in q(built, "SELECT k FROM demand_post")]
    assert len(set(ks)) == len(ks) and all(re.fullmatch(r"[0-9a-f]{40}", k) for k in ks)
    rows = q(built, "SELECT ts, day, budget_m FROM demand_post WHERE budget_m = 14")
    assert rows == [(BF.DUP_EARLY_TS, "2026-11-18", 14.0)]
    assert q(built, "SELECT count(*) FROM demand_post WHERE source != 'sweep'")[0][0] == 0
    assert q(built, "SELECT count(*) FROM demand_post WHERE is_vi = 0")[0][0] == 1
    assert q(built, "SELECT count(*) FROM demand_post WHERE budget_m IS NULL AND bed = '2'")[0][0] == 1  # 200 tr
    multi = [json.loads(r[0]) for r in q(built, "SELECT districts FROM demand_post WHERE budget_m = 22")]
    assert multi == [["Hải Châu", "Thanh Khê"]]
    topics = [set(json.loads(r[0])) for r in q(built, "SELECT topics FROM demand_post WHERE bed='studio' "
                                                       "AND budget_m = 8")]
    assert len(topics) == 1 and {"wifi", "quiet"} <= topics[0]


def test_ngan_sach_cua_so_truot_90_ngay(built):
    assert q(built, "SELECT min(day) FROM demand_post")[0][0] == "2026-09-01"
    assert q(built, "SELECT count(*) FROM demand_post WHERE ts < ?", (BF.ts_vn("2026-09-01", 0, 0),))[0][0] == 0
    assert q(built, "SELECT count(*) FROM demand_post WHERE budget_m = 30")[0][0] == 0   # bài 31/08 23:30


def test_bai_truoc_luc_he_quet_chay_bi_bo(tmp_path):
    d = tmp_path / "snap"
    BF.make_snapshots(str(d), runs_start="2026-09-05 00:00:00")
    out = tmp_path / "m" / "market.db"
    assert run_build(d, out) == 0
    assert cell(out, "Sơn Trà", "2")["demand_n"] == 10
    assert q(out, "SELECT count(*) FROM demand_post")[0][0] == BF.EXPECTED["demand_post_n"] - 1
    assert meta(out)["demand_since"] == "2026-09-05"


@pytest.mark.parametrize("extra,status", [(12, "ok"), (11, "thieu_cau")])
def test_status_theo_so_bai_khach_ngay_D(tmp_path, extra, status):
    d = tmp_path / "snap"
    BF.make_snapshots(str(d), extra_day_posts=extra)
    out = tmp_path / "m" / "market.db"
    assert run_build(d, out) == 0
    assert meta(out)["status"] == status


# ------------------------------------------------------------------ riêng tư

FORBIDDEN_COLS = {"message_text", "text", "poster_name", "poster_id", "phones", "street_raw", "street_norm",
                  "price_raw", "post_id", "group_id", "image_urls", "url", "link", "name"}


def test_khong_chu_bai_ten_sdt_ma_bai(built):
    con = ro(built)
    try:
        tables = [t for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for t in tables:
            cols = [r[1] for r in con.execute(f'PRAGMA table_info("{t}")')]
            assert not (set(c.lower() for c in cols) & FORBIDDEN_COLS), (t, cols)
            for row in con.execute(f'SELECT * FROM "{t}"'):
                for c, v in zip(cols, row):
                    if not isinstance(v, str):
                        continue
                    for bad in BF.FAKE_PHONES + BF.FAKE_NAMES + (BF.FAKE_STREET, BF.POST_PREFIX, "http"):
                        assert bad not in v, (t, c, v)
                    if c == "k" or (t == "meta" and row[0] == "code_release"):
                        continue          # mã băm hex có thể chứa dãy số dài
                    assert not re.search(r"\d{9,}", v.replace(" ", "")), (t, c, v)
    finally:
        con.close()
    raw = open(built, "rb").read()      # cả trang trống / bị xoá: chữ bài không bao giờ được ghi vào tệp
    for bad in BF.FAKE_PHONES + BF.FAKE_NAMES + (BF.FAKE_STREET, BF.POST_PREFIX):
        assert bad.encode("utf-8") not in raw, bad


# ------------------------------------------------------------------ chỉ đọc bản chụp

def test_ban_chup_khong_doi_sau_khi_dung(tmp_path, snaps):
    before = dir_state(str(snaps))
    files = [os.path.join(snaps, f) for f in os.listdir(snaps)]
    for f in files:
        os.chmod(f, stat.S_IREAD)
    try:
        assert run_build(snaps, tmp_path / "m" / "market.db") == 0
    finally:
        for f in files:
            os.chmod(f, stat.S_IREAD | stat.S_IWRITE)
    assert dir_state(str(snaps)) == before          # cỡ, mtime_ns, băm; không thêm -journal/-wal/-shm


# ------------------------------------------------------------------ chọn bản chụp, thiếu thì thoát 3

CASES = {
    "chi_co_ban_hom_qua": dict(sweep=False, supply=False),
    "thieu_supply_hom_nay": dict(supply=False),
    "thieu_sweep_hom_nay": dict(sweep=False),
    "ban_chup_qua_moi_duoi_5_phut": dict(age_seconds=60),
    "thu_muc_rong": None,
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_thieu_ban_chup_thoat_3_giu_market_db_cu(tmp_path, case):
    d = tmp_path / "snap"
    d.mkdir()
    if CASES[case] is not None:
        BF.make_snapshots(str(d), **CASES[case])
    mdir = tmp_path / "market"
    out = mdir / "market.db"
    MF.build_market_db(str(out))
    before = dir_state(str(mdir))
    assert run_build(d, out) == 3
    assert dir_state(str(mdir)) == before        # market.db cũ giữ nguyên byte, không market.new.db, không bản lưu


def test_thieu_ban_chup_khong_co_market_cu_thi_khong_tao(tmp_path):
    d = tmp_path / "snap"
    BF.make_snapshots(str(d), supply=False)
    out = tmp_path / "market" / "market.db"
    assert run_build(d, out) == 3
    assert not out.exists()


def test_chon_ban_moi_nhat_du_5_phut(tmp_path, snaps):
    newer = os.path.join(snaps, "sweep-20261130-043800.db")     # mới hơn nhưng chưa đủ 5 phút: bỏ qua
    BF.write_sweep(newer, empty=True)
    BF.set_age(newer, 60)
    out = tmp_path / "m" / "market.db"
    assert run_build(snaps, out) == 0
    assert meta(out)["snapshot_stamp"] == BF.STAMP_SWEEP
    assert q(out, "SELECT count(*) FROM demand_post")[0][0] == BF.EXPECTED["demand_post_n"]


def test_chon_ban_moi_nhat_trong_ngay(tmp_path, snaps):
    later = "20261130-051500"
    p = os.path.join(snaps, f"sweep-{later}.db")
    BF.write_sweep(p, extra_day_posts=11)                        # bản chụp lại trong ngày, đủ 5 phút
    BF.set_age(p, 400)
    out = tmp_path / "m" / "market.db"
    assert run_build(snaps, out) == 0
    m = meta(out)
    assert m["snapshot_stamp"] == later and m["status"] == "thieu_cau"


# ------------------------------------------------------------------ chạy lại, đặt nguyên tử, bản lưu

def test_chay_hai_lan_cung_noi_dung(tmp_path, snaps):
    a, b = tmp_path / "a" / "market.db", tmp_path / "b" / "market.db"
    assert run_build(snaps, a) == 0
    assert run_build(snaps, b) == 0
    assert dump(a) == dump(b)
    assert run_build(snaps, a, force=True) == 0
    assert dump(a) == dump(b)


def test_luot_bu_khi_da_xong_thoat_0_khong_dung(tmp_path, built, snaps):
    before = dir_state(str(built.parent))
    assert run_build(snaps, built) == 0
    assert dir_state(str(built.parent)) == before


def test_dat_nguyen_tu_va_giu_3_ban_truoc(tmp_path, snaps):
    mdir = tmp_path / "market"
    out = mdir / "market.db"
    MF.build_market_db(str(out))                                   # data_day 2026-11-28
    old = BF.file_state(str(out))[2]
    for day in ("20261121", "20261122", "20261123"):
        (mdir / f"market.{day}.db").write_bytes(b"x")
    assert run_build(snaps, out) == 0
    names = sorted(os.listdir(mdir))
    backups = [n for n in names if re.fullmatch(r"market\.\d{8}\.db", n)]
    assert backups == ["market.20261122.db", "market.20261123.db", "market.20261128.db"]
    assert BF.file_state(str(mdir / "market.20261128.db"))[2] == old
    assert "market.new.db" not in names
    assert meta(out)["data_day"] == BF.DATA_DAY


# ------------------------------------------------------------------ dòng lệnh

def _cli(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-m", "db.market.build", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=60)


def test_cli_thoat_3_khi_thieu(tmp_path):
    (tmp_path / "snap").mkdir()
    r = _cli("--snapshot-dir", str(tmp_path / "snap"), "--out", str(tmp_path / "m" / "market.db"),
             "--now", BF.NOW.isoformat())
    assert r.returncode == 3, r.stderr[-2000:]


def test_cli_dung_thanh_cong(tmp_path, snaps):
    out = tmp_path / "m" / "market.db"
    r = _cli("--snapshot-dir", str(snaps), "--out", str(out), "--now", BF.NOW.isoformat())
    assert r.returncode == 0, r.stderr[-2000:]
    assert meta(out)["data_day"] == BF.DATA_DAY

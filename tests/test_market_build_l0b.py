"""Bộ dựng market.db lô L0b: chỉ số tuần, topic_trend, insight_week — test chấp nhận.

Đặc tả: docs/design/market-bulletin-spec-2026-12-11.md mục 14 (14.2 chỉ số, 14.3 topic_trend, 14.4 luật chọn phát hiện).
Bản chụp mini + số tính tay: tests/market_build_l0b_fixture.py. Hàm chọn phát hiện thuần: db/market/insights.py.
Đỏ tới khi có lô L0b (build.py ghi đủ chỉ số + db/market/insights.py + nhãn chủ đề trong copy.py).
"""
import importlib
import json
import math
import os
import re
import sqlite3
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import market_build_fixture as BF  # noqa: E402
import market_build_l0b_fixture as LF  # noqa: E402

TOL = 0.051  # «đúng tới 0,1»
W, P = LF.WEEK_START, LF.PREV_START
DISTRICTS = ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu", "Hoà Vang", "Hội An")
FIELDS = ("contract_term", "availability", "pets_allowed", "price_includes", "wifi", "ac", "kitchen")


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as e:
        pytest.fail(f"thiếu module {name} (đặc tả mục 14, lô L0b): {e}")


def ro(path):
    return sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)


def rows(path, sql, args=()):
    con = ro(path)
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def week_map(path):
    return {(ws, m, d): (v, n) for ws, m, d, v, n in rows(path, "SELECT week_start, metric, dim, value, n FROM market_week")}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("l0b")
    LF.make_snapshots(str(tmp / "snap"))
    out = tmp / "market" / "market.db"
    assert _mod("db.market.build").build(snapshot_dir=str(tmp / "snap"), out=str(out), now=LF.NOW) == 0
    return out


def z2(k1, n1, k2, n2):
    """Tính tay theo 14.3 (số đếm thô), độc lập với code sản phẩm."""
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (k1 / n1 - k2 / n2) / se


# ------------------------------------------------------------------ 14.2 chỉ số tuần

@pytest.mark.parametrize("key", sorted(LF.EXPECTED_WEEK), ids=lambda k: "|".join(k))
def test_chi_so_tuan_dung_so_tinh_tay(built, key):
    got = week_map(built)
    assert key in got, f"thiếu dòng market_week {key}"
    value, n = LF.EXPECTED_WEEK[key]
    assert got[key][0] == pytest.approx(value, abs=TOL), key
    assert got[key][1] == n, (key, "n phải là mẫu số với chỉ số %")


def test_topic_pct_du_moi_ma_chu_de_ca_hai_tuan(built):
    ids = set(importlib.import_module("db.market.reader").TOPIC_IDS)
    got = week_map(built)
    for ws in (W, P):
        dims = {d for (s, m, d) in got if s == ws and m == "topic_pct"}
        assert dims == ids, (ws, sorted(ids ^ dims))
    assert got[(P, "topic_pct", "wifi")][0] == pytest.approx(20.0, abs=TOL)


def test_foreign_topic_pct_chi_khi_co_bai_tieng_nuoc_ngoai(built):
    ids = set(importlib.import_module("db.market.reader").TOPIC_IDS)
    got = week_map(built)
    assert {d for (s, m, d) in got if s == W and m == "foreign_topic_pct"} == ids
    assert not [k for k in got if k[0] == P and k[1] == "foreign_topic_pct"], "tuần P không có bài tiếng nước ngoài"


def test_truong_tin_va_quan_du_dim(built):
    got = week_map(built)
    assert {d for (s, m, d) in got if s == W and m == "field_pct"} == set(FIELDS)
    for metric in ("district_demand_pct", "district_supply_pct"):
        assert {d for (s, m, d) in got if s == W and m == metric} == set(DISTRICTS), metric
    # không có trường tin cho yên tĩnh / chỗ làm việc / cọc: không bịa dòng
    for bad in ("quiet", "workspace", "deposit"):
        assert (W, "field_pct", bad) not in got


def test_ngan_sach_chi_ghi_loai_can_co_ngan_sach(built):
    got = week_map(built)
    assert (W, "budget_median", "studio") not in got        # không bài khách studio có ngân sách
    assert (W, "budget_ge_apt", "studio") not in got
    assert (W, "budget_median", "2") in got


def test_mau_so_0_khong_chia_khong_ghi_null(tmp_path):
    """Bản chụp cũ (fixture L0): tuần P không có tin cho thuê -> không dòng field_pct/district_supply_pct cho P."""
    snap = tmp_path / "s"
    BF.make_snapshots(str(snap))
    out = tmp_path / "m" / "market.db"
    assert _mod("db.market.build").build(snapshot_dir=str(snap), out=str(out), now=BF.NOW) == 0
    got = week_map(out)
    assert not [k for k in got if k[0] == P and k[1] in ("field_pct", "district_supply_pct")]
    assert all(v is not None for (s, m, d), (v, n) in got.items() if m.endswith("_pct")), "không ghi NULL"
    assert (W, "topic_pct", "wifi") in got                    # tuần W có bài khách: vẫn có chỉ số


# ------------------------------------------------------------------ 14.3 topic_trend

def test_topic_trend_moi_ma_chi_tuan_W(built):
    ids = set(importlib.import_module("db.market.reader").TOPIC_IDS)
    got = rows(built, "SELECT week_start, topic FROM topic_trend")
    assert {t for ws, t in got if ws == W} == ids
    assert not [1 for ws, _ in got if ws != W]


@pytest.mark.parametrize("topic", sorted(LF.W_TOPIC_COUNTS))
def test_topic_trend_z_hai_ti_le_tren_so_dem_tho(built, topic):
    r = rows(built, "SELECT pct, prev_pct, z, n, prev_n FROM topic_trend WHERE week_start=? AND topic=?", (W, topic))
    assert r, topic
    pct, prev_pct, z, n, prev_n = r[0]
    k1, k2 = LF.W_TOPIC_COUNTS[topic], LF.P_TOPIC_COUNTS[topic]
    assert (n, prev_n) == (LF.W_N, LF.P_N)
    assert pct == pytest.approx(100 * k1 / LF.W_N, abs=TOL)
    assert prev_pct == pytest.approx(100 * k2 / LF.P_N, abs=TOL)
    assert z == pytest.approx(z2(k1, LF.W_N, k2, LF.P_N), abs=0.006), topic


def test_topic_trend_so_mau_cua_fixture(built):
    z = dict(rows(built, "SELECT topic, z FROM topic_trend WHERE week_start=?", (W,)))
    assert z["deposit"] == pytest.approx(2.30, abs=0.006)
    assert z["elevator"] == pytest.approx(3.12, abs=0.006)
    assert z["kitchen"] == pytest.approx(-4.12, abs=0.006)
    assert z["pets"] == 0.0                                    # cả hai tuần 0 %: se = 0 -> z = 0


# ------------------------------------------------------------------ 14.4 insight_week (qua bộ dựng)

def test_insight_week_chon_dung_5_phat_hien_theo_luat(built):
    got = rows(built, "SELECT rank, kind, params FROM insight_week WHERE week_start=? ORDER BY rank", (W,))
    assert [(r, k) for r, k, _ in got] == [(r, k) for r, k, _ in LF.EXPECTED_INSIGHTS]
    for (rank, kind, raw), (_, _, want) in zip(got, LF.EXPECTED_INSIGHTS):
        params = json.loads(raw)
        for key, value in want.items():
            assert key in params, (kind, key)
            if isinstance(value, str):
                assert params[key] == value, (kind, key)
            else:
                assert params[key] == pytest.approx(value, abs=TOL), (kind, key, params[key])


def test_insight_trend_bo_chu_de_khong_nhan_du_z_cao_hon(built):
    got = rows(built, "SELECT params FROM insight_week WHERE kind='trend'")
    assert len(got) == 1 and json.loads(got[0][0])["topic"] == "deposit"   # elevator z 3,12 nhưng không có nhãn


def test_bo_du_lieu_cu_it_bai_khong_doc_phat_hien(tmp_path):
    """Fixture L0: tuần W chỉ 23 bài khách < 30 -> insight_week rỗng (không độn)."""
    snap = tmp_path / "s"
    BF.make_snapshots(str(snap))
    out = tmp_path / "m" / "market.db"
    assert _mod("db.market.build").build(snapshot_dir=str(snap), out=str(out), now=BF.NOW) == 0
    assert rows(out, "SELECT count(*) FROM insight_week")[0][0] == 0


def test_khong_chu_bai_ten_sdt_trong_bang_moi(built):
    allowed_str = set(DISTRICTS) | set(importlib.import_module("db.market.reader").TOPIC_IDS) | {"studio", "1", "2", "3+"}
    for (raw,) in rows(built, "SELECT params FROM insight_week"):
        for key, value in json.loads(raw).items():
            if isinstance(value, str):
                assert value in allowed_str, (key, value)
            else:
                assert isinstance(value, (int, float)), (key, value)
    blob = open(built, "rb").read()
    for bad in BF.FAKE_PHONES + BF.FAKE_NAMES + (BF.FAKE_STREET, BF.POST_PREFIX, "Hello, I am", "Long term lease"):
        assert bad.encode("utf-8") not in blob, bad
    for t in ("market_week", "topic_trend", "insight_week"):
        for row in rows(built, f'SELECT * FROM "{t}"'):
            for v in row:
                if isinstance(v, str):
                    assert not re.search(r"\d{9,}", v.replace(" ", "")), (t, v)


# ------------------------------------------------------------------ 14.4 hàm thuần select_insights (ca biên)

def _ins():
    return _mod("db.market.insights")


def M(value, n):
    return {"value": value, "n": n}


def base_week():
    """Tuần đủ điều kiện cả 5 phát hiện (dạng store.load_market)."""
    w = {
        ("demand_n", ""): M(411, 411), ("supply_n", ""): M(15545, 15545), ("foreign_n", ""): M(242, 242),
        ("topic_pct", "lease_term"): M(57.0, 411), ("topic_pct", "move_in"): M(36.0, 411),
        ("topic_pct", "wifi"): M(17.0, 411), ("topic_pct", "deposit"): M(10.5, 411),
        ("topic_pct", "elevator"): M(80.0, 411),               # không nhãn: không chặn «nhiều nhất»
        ("field_pct", "contract_term"): M(7.9, 15545), ("field_pct", "wifi"): M(5.8, 15545),
        ("foreign_topic_pct", "lease_term"): M(63.0, 242), ("foreign_topic_pct", "wifi"): M(26.0, 242),
        ("foreign_topic_pct", "quiet"): M(22.0, 242), ("foreign_topic_pct", "workspace"): M(14.0, 242),
        ("budget_median", "2"): M(16.0, 41), ("apt_median", "2"): M(20.0, 1314), ("budget_ge_apt", "2"): M(39.0, 41),
        ("budget_median", "1"): M(11.0, 94), ("apt_median", "1"): M(12.0, 2278), ("budget_ge_apt", "1"): M(45.0, 94),
        ("budget_median", "3+"): M(23.7, 10), ("apt_median", "3+"): M(33.0, 155), ("budget_ge_apt", "3+"): M(10.0, 10),
        ("area_pct", ""): M(41.0, 411),
    }
    for d, dem, sup in (("Sơn Trà", 63.0, 29.0), ("Ngũ Hành Sơn", 54.0, 36.0), ("Hải Châu", 22.0, 16.0)):
        w[("district_demand_pct", d)] = M(dem, 169)
        w[("district_supply_pct", d)] = M(sup, 15545)
    return w


def base_prev():
    return {("demand_n", ""): M(397, 397), ("supply_n", ""): M(17051, 17051)}


def base_trends():
    t = lambda pct, prev, z: {"pct": pct, "prev_pct": prev, "z": z, "n": 411, "prev_n": 397}
    return {"deposit": t(10.5, 6.0, 2.3), "kitchen": t(5.0, 12.5, -3.1), "quiet": t(18.0, 14.1, 1.99),
            "elevator": t(20.0, 2.0, 7.5)}


def pick(week=None, prev=None, trends=None, **params):
    out = _ins().select_insights(week if week is not None else base_week(), prev if prev is not None else base_prev(),
                                 trends if trends is not None else base_trends(), params or None)
    return out


def kinds(out):
    return [x["kind"] for x in out]


def test_ham_thuan_du_5_theo_thu_tu_rank_lien():
    out = pick()
    assert kinds(out) == ["lease", "gap", "area", "foreign", "trend"]
    assert [x["rank"] for x in out] == [1, 2, 3, 4, 5]
    by = {x["kind"]: x["params"] for x in out}
    assert by["gap"]["bed"] == "2" and by["gap"]["gap"] == 4.0 and by["gap"]["share_ge"] == 39.0  # 3+ lệch hơn nhưng 10 khách
    assert by["area"]["district"] == "Sơn Trà"                 # MARKETVIZ2 13/12: 106 khách / 4.508 tin = 2,4 trên 100 tin
    assert by["trend"]["topic"] == "deposit"                   # elevator z 7,5 nhưng không nhãn
    assert by["foreign"]["foreign_pct"] == pytest.approx(58.9, abs=TOL)
    assert {k: by["lease"][k] for k in ("ask_pct", "field_pct", "foreign_pct")} == \
        {"ask_pct": 57.0, "field_pct": 7.9, "foreign_pct": 63.0}


def test_tuan_duoi_30_bai_khach_khong_phat_hien_nao():
    w = base_week()
    w[("demand_n", "")] = M(29, 29)
    assert pick(week=w) == []


@pytest.mark.parametrize("change", [
    (("topic_pct", "lease_term"), M(29.9, 411)),     # dưới LEASE_ASK_MIN
    (("field_pct", "contract_term"), M(15.1, 15545)),# tin ghi > 15 %
    (("topic_pct", "move_in"), M(57.1, 411)),        # thời hạn không còn là chủ đề nhiều nhất
    (("foreign_n", ""), M(9, 9)),                    # < 10 bài nước ngoài (và kéo theo bỏ «foreign»)
], ids=["it_khach_hoi", "tin_ghi_nhieu", "khong_nhieu_nhat", "it_bai_nuoc_ngoai"])
def test_phat_hien_thoi_han_bo_khi_khong_du_dieu_kien(change):
    w = base_week()
    w[change[0]] = change[1]
    assert "lease" not in kinds(pick(week=w))


def test_phat_hien_thoi_han_bang_nhau_van_la_nhieu_nhat():
    w = base_week()
    w[("topic_pct", "move_in")] = M(57.0, 411)
    assert "lease" in kinds(pick(week=w))


def test_phat_hien_thoi_han_thieu_truong_tin_thi_bo():
    w = base_week()
    del w[("field_pct", "contract_term")]
    assert "lease" not in kinds(pick(week=w))


def test_phat_hien_gia_lech():
    w = base_week()
    w[("budget_median", "2")] = M(18.1, 41)          # lệch 1,9 tr < 2
    w[("budget_median", "1")] = M(10.0, 94)          # lệch 2,0 tr: đủ
    out = {x["kind"]: x["params"] for x in pick(week=w)}
    assert out["gap"]["bed"] == "1" and out["gap"]["gap"] == 2.0
    w[("budget_median", "1")] = M(10.0, 29)          # < 30 ngân sách
    assert "gap" not in kinds(pick(week=w))


def test_phat_hien_gia_lech_khach_tra_cao_hon_thi_bo_va_lam_tron_05():
    w = base_week()
    w[("budget_median", "2")] = M(21.0, 41)
    w[("budget_median", "1")] = M(13.0, 94)
    assert "gap" not in kinds(pick(week=w))
    w = base_week()
    w[("budget_median", "2")] = M(16.8, 41)          # 20 − 16,8 = 3,2 -> «khoảng 3»
    assert {x["kind"]: x["params"] for x in pick(week=w)}["gap"]["gap"] == 3.0
    w[("budget_median", "2")] = M(16.7, 41)          # 3,3 -> 3,5
    assert {x["kind"]: x["params"] for x in pick(week=w)}["gap"]["gap"] == 3.5


def test_phat_hien_khu():
    # MARKETVIZ2 13/12 (Khanh duyệt): khu có số khách trên 100 tin cao nhất, cần ≥ 5 khách nêu khu
    # (bản cũ của test này kiểm luật «hiệu phần khách − phần tin ≥ 15 điểm, ≥ 30 bài nêu khu»).
    w = base_week()
    w[("district_supply_pct", "Sơn Trà")] = M(48.1, 15545)   # Sơn Trà 106 / 7.477 = 1,4; Ngũ Hành Sơn 91 / 5.596 = 1,6
    out = {x["kind"]: x["params"] for x in pick(week=w)}
    assert out["area"]["district"] == "Ngũ Hành Sơn" and out["area"]["k"] == 1.6
    w = base_week()
    for d in ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu"):
        w[("district_demand_pct", d)] = M(2.0, 169)          # 2% × 169 = 3 khách < 5
    assert "area" not in kinds(pick(week=w))


@pytest.mark.parametrize("change", [
    (("foreign_n", ""), M(29, 29)),
    (("foreign_topic_pct", "wifi"), M(19.9, 242)),
    (("field_pct", "wifi"), M(10.1, 15545)),
], ids=["it_bai", "it_hoi_wifi", "tin_ghi_wifi_nhieu"])
def test_phat_hien_khach_nuoc_ngoai_bo_khi_khong_du(change):
    w = base_week()
    w[change[0]] = change[1]
    assert "foreign" not in kinds(pick(week=w))


def test_phat_hien_xu_huong():
    t = base_trends()
    t["wifi"] = {"pct": 17.0, "prev_pct": 9.0, "z": 3.4, "n": 411, "prev_n": 397}
    assert {x["kind"]: x["params"] for x in pick(trends=t)}["trend"]["topic"] == "wifi"   # z lớn nhất có nhãn
    t = base_trends()
    t["deposit"]["z"] = 1.99
    assert "trend" not in kinds(pick(trends=t))                                         # quiet 1,99, kitchen giảm
    t = base_trends()
    t["deposit"]["prev_n"] = 29
    assert "trend" not in kinds(pick(trends=t))


def test_khong_do_rank_lien_khi_bo_phat_hien_giua():
    w = base_week()
    w[("budget_median", "2")] = M(19.0, 41)          # bỏ gap
    for d in ("Sơn Trà", "Ngũ Hành Sơn", "Hải Châu"):
        w[("district_demand_pct", d)] = M(2.0, 169)  # bỏ area: < 5 khách nêu khu (MARKETVIZ2 13/12)
    w[("budget_median", "1")] = M(11.5, 94)
    out = pick(week=w)
    assert kinds(out) == ["lease", "foreign", "trend"]
    assert [x["rank"] for x in out] == [1, 2, 3]


def test_nguong_la_tham_so_co_ten():
    p = _ins().PARAMS
    for k in ("MIN_DEMAND_N", "LEASE_ASK_MIN", "LEASE_FIELD_MAX", "LEASE_FOREIGN_MIN_N", "GAP_MIN_N", "GAP_MIN_M",
              "AREA_MIN_CLIENTS", "FOREIGN_MIN_N", "FOREIGN_ASK_MIN", "FOREIGN_FIELD_MAX", "Z_MIN",
              "TREND_MIN_PREV_N"):
        assert k in p, k
    assert "area" not in kinds(pick(AREA_MIN_CLIENTS=200))   # tham số truyền vào thay ngưỡng mặc định
    assert "area" in kinds(pick())


def test_nhan_chu_de_trong_bang_cau():
    copy = _mod("db.market.copy")
    labeled = copy.TOPIC_LABELED
    assert len(labeled) == 20 and labeled[0] == "lease_term" and "deposit" in labeled and "elevator" not in labeled
    ids = set(importlib.import_module("db.market.reader").TOPIC_IDS)
    for t in labeled:
        assert t in ids, t
        assert copy.MARKET_TEXT.get(f"mk2.topic.{t}"), t

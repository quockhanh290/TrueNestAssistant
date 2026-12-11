"""Bộ dựng market.db mẫu cho test Bản tin thị trường (đặc tả docs/design/market-bulletin-spec-2026-12-11.md).

Lược đồ đúng mục 2.2–2.3 của docs/design/market-bulletin-radar-pipeline-2026-12-11.md (giao diện cố định).
Số % được TÍNH từ danh sách ngân sách / giá tổng hợp ngay trong tệp này, nên mọi số trên thẻ kiểm tay được:

  Sơn Trà · 2PN      52 khách có ngân sách: 15×25, 6×20, 16×16, 15×12  -> từ 22 tr 28,8 %, trung vị 16
                     tuần này 100 tin: 30×15, 32×20, 38×25            -> chào ≤ 22 tr: 62 %
  Tất cả · 2PN      160 khách: 43×25, 20×20, 50×16, 47×12             -> từ 22 tr 26,9 %, từ 20 tr 39,4 %
  Tất cả · studio   197 khách: 81×10, 16×8, 100×6                     -> từ 8,5 tr 41,1 %, từ 8 tr 49,2 % (+8,1 điểm)
  Ngũ Hành Sơn · studio 40 khách: 22×10, 8×8, 10×6                    -> từ 8,5 tr 55 % (không sinh thẻ giá)
  Hải Châu · 1PN     20 khách (< 30), tuần này 50 tin: 10×9, 9×10, 31×12 -> rẻ hơn 62 % tin, 4 bài khách tuần
  Thanh Khê · 2PN    29 khách, ai cũng 12 tr   (biên: 29 < 30, không sinh thẻ giá)
  Cẩm Lệ · 2PN       30 khách, ai cũng 12 tr   (biên: 30, sinh thẻ giá)
"""
import json
import os
import sqlite3
import statistics

WEEK_START, WEEK_END = "2026-11-23", "2026-11-29"
PREV_START, PREV_END = "2026-11-16", "2026-11-22"
DATA_DAY = "2026-11-28"


def levels():
    """Lưới mức giá 0,5 tr từ 3 tới 40 tr (khoá JSON viết kiểu '%g': '8', '8.5', '22')."""
    return [x / 2 for x in range(6, 81)]


def key(x):
    return "%g" % x


def pct(k, n):
    return round(100.0 * k / n, 1) if n else None


def ge_map(budgets):
    return {key(t): pct(sum(1 for b in budgets if b >= t), len(budgets)) for t in levels()} if budgets else {}


def le_map(prices):
    return {key(t): pct(sum(1 for p in prices if p <= t), len(prices)) for t in levels()} if prices else {}


def rep(*pairs):
    out = []
    for n, v in pairs:
        out += [v] * n
    return out


def default_cells():
    """(district, bed) -> dict(budgets, week_prices, supply30, demand_n, demand_day_n, demand_week_n)."""
    return {
        ("Sơn Trà", "2"): dict(budgets=rep((15, 25), (6, 20), (16, 16), (15, 12)),
                               week_prices=rep((30, 15), (32, 20), (38, 25)),
                               supply30=rep((300, 15), (320, 20), (380, 25)),
                               demand_n=73, demand_day_n=3, demand_week_n=12),
        ("Tất cả", "2"): dict(budgets=rep((43, 25), (20, 20), (50, 16), (47, 12)),
                              week_prices=rep((100, 15), (120, 20), (90, 25)),
                              supply30=rep((900, 15), (1000, 20), (800, 25)),
                              demand_n=230, demand_day_n=9, demand_week_n=41),
        ("Tất cả", "studio"): dict(budgets=rep((81, 10), (16, 8), (100, 6)),
                                   week_prices=rep((200, 7), (300, 8), (100, 9)),
                                   supply30=rep((900, 7), (1200, 8), (400, 9)),
                                   demand_n=260, demand_day_n=8, demand_week_n=50),
        ("Ngũ Hành Sơn", "studio"): dict(budgets=rep((22, 10), (8, 8), (10, 6)),
                                         week_prices=rep((20, 7), (20, 8), (19, 9)),
                                         supply30=rep((200, 7), (250, 8), (150, 9)),
                                         demand_n=55, demand_day_n=3, demand_week_n=11),
        ("Hải Châu", "1"): dict(budgets=rep((10, 12), (10, 9)),
                                week_prices=rep((10, 9), (9, 10), (31, 12)),
                                supply30=rep((100, 9), (90, 10), (300, 12)),
                                demand_n=26, demand_day_n=0, demand_week_n=4),
        ("Thanh Khê", "2"): dict(budgets=rep((29, 12)), week_prices=rep((40, 18)), supply30=rep((200, 18)),
                                 demand_n=35, demand_day_n=1, demand_week_n=5),
        ("Cẩm Lệ", "2"): dict(budgets=rep((30, 12)), week_prices=rep((40, 18)), supply30=rep((200, 18)),
                              demand_n=36, demand_day_n=1, demand_week_n=5),
    }


def default_trends():
    # topic -> (pct, prev_pct, z, n, prev_n)
    return {
        "deposit": (10.5, 6.0, 2.3, 411, 397),
        "kitchen": (5.0, 12.5, -3.1, 411, 397),      # giảm: không sinh thẻ
        "quiet": (18.0, 14.1, 1.99, 411, 397),       # |z| < 2: không sinh thẻ
        "lease_term": (57.0, 50.0, 2.0, 411, 397),   # tăng, đủ ngưỡng, nhưng chưa có câu thẻ duyệt -> không sinh thẻ
    }


def default_week():
    # (week_start, metric, dim) -> (value, n)
    w, p = WEEK_START, PREV_START
    return {
        (w, "demand_n", ""): (411, 411), (p, "demand_n", ""): (397, 397),
        (w, "supply_n", ""): (15545, 15545), (p, "supply_n", ""): (17051, 17051),
        (w, "foreign_n", ""): (242, 242), (p, "foreign_n", ""): (230, 230),
        (w, "foreign_topic_pct", "wifi"): (26.0, 242), (w, "foreign_topic_pct", "quiet"): (22.0, 242),
        (w, "foreign_topic_pct", "lease_term"): (63.0, 242), (w, "foreign_topic_pct", "workspace"): (14.0, 242),
        (w, "field_pct", "wifi"): (5.8, 15545), (w, "field_pct", "contract_term"): (7.9, 15545),
        (w, "topic_pct", "lease_term"): (57.0, 411), (w, "topic_pct", "deposit"): (10.5, 411),
        (w, "apt_median", "2"): (20.0, 1314), (p, "apt_median", "2"): (19.0, 1301),
    }


def default_insights():
    return [
        (1, "lease", {"ask_pct": 57, "field_pct": 7.9, "foreign_pct": 63}),
        (2, "gap", {"bed": "2", "budget_median": 16.0, "supply_median": 20.0, "gap": 4, "share_ge": 39}),
        (3, "area", {"district": "Sơn Trà", "demand_pct": 63, "supply_pct": 29}),
        (4, "foreign", {"foreign_pct": 59, "wifi": 26, "quiet": 22, "workspace": 14, "field_wifi": 5.8}),
        (5, "trend", {"topic": "deposit", "prev_pct": 6.0, "pct": 10.5}),
    ]


NOISE_THIS = rep((400, 10), (500, 20), (414, 30))
NOISE_PREV = rep((420, 10), (480, 20), (401, 30))


def default_offers():
    """supply_offer: 2PN căn hộ tuần này và tuần trước (cho mũi tên giá tuần).
    Chênh trung bình +0,25 tr, KTC 95 % Welch [−0,35; +0,86] chứa 0 -> không mũi tên (giống ca thật 22–28/11:
    +0,25 tr, bootstrap [−0,51; +1,01])."""
    rows = []
    for i, p in enumerate(NOISE_THIS):
        rows.append(("w%05d" % i, "2026-11-25", "Sơn Trà", "2", "apartment", float(p)))
    for i, p in enumerate(NOISE_PREV):
        rows.append(("p%05d" % i, "2026-11-18", "Sơn Trà", "2", "apartment", float(p)))
    return rows


SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE supply_offer (k TEXT PRIMARY KEY, day TEXT NOT NULL, district TEXT, bed TEXT, ptype TEXT, price_m REAL,
  has_term INT, has_avail INT, pets_ok INT, has_includes INT, has_wifi INT, has_ac INT, has_kitchen INT);
CREATE INDEX supply_offer_day ON supply_offer(day);
CREATE TABLE demand_post (k TEXT PRIMARY KEY, ts INTEGER NOT NULL, day TEXT NOT NULL, source TEXT NOT NULL,
  bed TEXT, budget_m REAL, districts TEXT NOT NULL, topics TEXT NOT NULL, is_vi INT NOT NULL);
CREATE INDEX demand_post_day ON demand_post(day);
CREATE TABLE price_lookup (district TEXT NOT NULL, bed TEXT NOT NULL,
  supply_n INT, supply_p25 REAL, supply_median REAL, supply_p75 REAL, supply_hist TEXT,
  demand_n INT, demand_budget_n INT, demand_median REAL, demand_ge TEXT,
  week_supply_n INT, week_supply_median REAL, week_supply_le TEXT,
  demand_day_n INT, demand_week_n INT, PRIMARY KEY (district, bed));
CREATE TABLE market_week (week_start TEXT NOT NULL, metric TEXT NOT NULL, dim TEXT NOT NULL DEFAULT '',
  value REAL, n INT, PRIMARY KEY (week_start, metric, dim));
CREATE TABLE topic_trend (week_start TEXT NOT NULL, topic TEXT NOT NULL,
  pct REAL, prev_pct REAL, z REAL, n INT, prev_n INT, PRIMARY KEY (week_start, topic));
CREATE TABLE insight_week (week_start TEXT NOT NULL, rank INT NOT NULL, kind TEXT NOT NULL, params TEXT NOT NULL,
  PRIMARY KEY (week_start, rank));
"""


def _q(xs, q):
    xs = sorted(xs)
    return statistics.quantiles(xs, n=4, method="inclusive")[q] if len(xs) > 1 else xs[0]


def build_market_db(path, *, data_day=DATA_DAY, status="ok", cells=None, trends=None, week=None,
                    insights=None, offers=None, budget_window_days=90):
    """Dựng market.db mẫu ở `path` (ghi đè). Trả về path."""
    if os.path.exists(path):
        os.remove(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cells = default_cells() if cells is None else cells
    trends = default_trends() if trends is None else trends
    week = default_week() if week is None else week
    insights = default_insights() if insights is None else insights
    offers = default_offers() if offers is None else offers
    con = sqlite3.connect(path)
    try:
        con.executescript(SCHEMA)
        meta = {"schema_version": "1", "data_day": data_day, "week_start": WEEK_START, "week_end": WEEK_END,
                "prev_week_start": PREV_START, "built_at": data_day + "T03:31:00+07:00",
                "radar_last_run_at": data_day + "T23:58:00+07:00", "demand_since": "2026-10-11",
                "demand_gap": "2026-10-18..2026-10-30", "supply_from": "2026-10-30", "supply_to": data_day,
                "status": status, "code_release": "test", "budget_window_days": str(budget_window_days)}
        con.executemany("INSERT INTO meta VALUES (?,?)", list(meta.items()))
        for (dist, bed), c in cells.items():
            b, wp, s30 = c["budgets"], c["week_prices"], c["supply30"]
            con.execute("INSERT INTO price_lookup VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                dist, bed, len(s30), _q(s30, 0), statistics.median(s30), _q(s30, 2), json.dumps([]),
                c["demand_n"], len(b), statistics.median(b) if b else None, json.dumps(ge_map(b)),
                len(wp), statistics.median(wp) if wp else None, json.dumps(le_map(wp)),
                c["demand_day_n"], c["demand_week_n"]))
        for (ws, metric, dim), (value, n) in week.items():
            con.execute("INSERT INTO market_week VALUES (?,?,?,?,?)", (ws, metric, dim, value, n))
        for topic, (p, pp, z, n, pn) in trends.items():
            con.execute("INSERT INTO topic_trend VALUES (?,?,?,?,?,?,?)", (WEEK_START, topic, p, pp, z, n, pn))
        for rank, kind, params in insights:
            con.execute("INSERT INTO insight_week VALUES (?,?,?,?)", (WEEK_START, rank, kind, json.dumps(params)))
        for k, day, dist, bed, ptype, price in offers:
            con.execute("INSERT INTO supply_offer (k, day, district, bed, ptype, price_m) VALUES (?,?,?,?,?,?)",
                        (k, day, dist, bed, ptype, price))
        con.commit()
    finally:
        con.close()
    return path


def broker_listings():
    """Căn đã chuẩn hoá (đầu vào của hàm thuần cards), đúng 5 thẻ như mẫu ảnh 02/03."""
    return [
        {"id": "tg:aaaaaaaaaaa1", "title": "2PN Võ Nguyên Giáp", "price_m": 22.0, "bed": "2", "district": "Sơn Trà",
         "fields": {"wifi": False, "quiet": False, "lease_term": True, "deposit": True}},
        {"id": "tg:aaaaaaaaaaa2", "title": "Studio Nguyễn Văn Thoại", "price_m": 8.5, "bed": "studio",
         "district": "Ngũ Hành Sơn", "fields": {"wifi": True, "quiet": False, "lease_term": True, "deposit": True}},
        {"id": "tg:aaaaaaaaaaa3", "title": "Sông Hàn Residence 1PN", "price_m": 10.0, "bed": "1",
         "district": "Hải Châu", "fields": {"wifi": True, "quiet": True, "lease_term": True, "deposit": True}},
    ]

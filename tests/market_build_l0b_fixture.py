"""Bản chụp Radar mini cho lô L0b (chỉ số tuần, topic_trend, insight_week) — đặc tả mục 14.

Bộ dữ liệu RIÊNG (không đụng tests/market_build_fixture.py), dùng lại lược đồ + giờ chạy của fixture cũ:
NOW = 30/11/2026 04:40 VN -> D = 29/11, tuần W = 23–29/11, tuần trước P = 16–22/11.
Mọi bài, tên, SĐT, mã bài dưới đây là GIẢ.

SỐ TÍNH TAY (EXPECTED_* bên dưới):
Tin cho thuê tuần W: 40 tin căn hộ (32 tin 2PN: 16 tin 18 tr + 16 tin 22 tr -> trung vị 20,0; 8 studio 8 tr)
  quận: Sơn Trà 8 (20,0 %), Hải Châu 16 (40,0 %), Ngũ Hành Sơn 12 (30,0 %), không rõ 4
  trường: contract_term 2 (5,0 %), availability 6 (15,0 %), pets allowed 2 (5,0 %), price_includes 4 (10,0 %),
          wifi 2 (5,0 %), ac 8 (20,0 %), kitchen 0 (0,0 %)
Tin tuần P: 30 tin 2PN Hải Châu 19 tr.
Bài khách tuần W: 44 bài, đều 2PN; 30 tiếng Anh (foreign), 14 tiếng Việt.
  quận: Sơn Trà 20, Hải Châu 12, Ngũ Hành Sơn 8, không nêu khu 4 -> có nêu khu 40/44 = 90,9 %;
        trong 40 bài nêu khu: Sơn Trà 50,0 %, Hải Châu 30,0 %, Ngũ Hành Sơn 20,0 %
  ngân sách: 10×12, 24×16, 10×22 -> trung vị 16,0 (n 44); ≥ 20 tr (trung vị giá chào 2PN tuần) 10/44 = 22,7 %
  chủ đề (cả tuần): lease_term 25 (56,8 %), deposit 10 (22,7 %), elevator 12 (27,3 %), wifi 9 (20,5 %),
        quiet 6 (13,6 %), workspace 3 (6,8 %)
  chủ đề trên 30 bài tiếng nước ngoài: lease_term 15 (50,0 %), wifi 9 (30,0 %), quiet 6 (20,0 %),
        workspace 3 (10,0 %), deposit 4 (13,3 %), elevator 8 (26,7 %); foreign_n 30 = 68,2 % bài tuần
Bài khách tuần P: 30 bài tiếng Việt, Sơn Trà 2PN 15 tr; lease_term 15 (50,0 %), kitchen 10 (33,3 %), deposit 1 (3,3 %),
  wifi 6 (20,0 %), quiet 4 (13,3 %)
topic_trend (z hai tỉ lệ gộp, n = 44 / prev_n = 30): deposit z ≈ 2,30 (tăng, có nhãn -> phát hiện «trend»);
  elevator z ≈ 3,12 (tăng nhưng KHÔNG có nhãn chủ đề -> bỏ); kitchen giảm (z ≈ −4,12); lease_term, wifi, quiet,
  workspace |z| < 2.
"""
import os
import sqlite3

import market_build_fixture as BF

NOW, DATA_DAY = BF.NOW, BF.DATA_DAY
WEEK_START, WEEK_END, PREV_START = BF.WEEK_START, BF.WEEK_END, BF.PREV_START
W_DAYS = ["2026-11-%02d" % d for d in range(23, 30)]
P_DAYS = ["2026-11-%02d" % d for d in range(16, 23)]

EN_DIST = {"Sơn Trà": "Son Tra", "Hải Châu": "Hai Chau", "Ngũ Hành Sơn": "Ngu Hanh Son"}


# ------------------------------------------------------------------ tin cho thuê
def supply_rows():
    rows = []

    def add(day, price, bed, ptype, dist, **extra):
        i = len(rows) + 1
        r = dict(post_id=f"{BF.POST_PREFIX}L{i:04d}", first_seen_date=day, kind="rent",
                 price_vnd=int(price * 1_000_000), bedrooms=bed, property_type=ptype, district=dist, dup_of=None,
                 contract_term=None, availability=None, pets=None, price_includes="[]", amenities="[]")
        r.update(extra)
        r.update(phones='["%s"]' % BF.FAKE_PHONES[0], has_phone=1, price_raw=f"{price} tr lh {BF.FAKE_PHONES[2]}",
                 street_raw=BF.FAKE_STREET, poster_id="poster_" + r["post_id"], group_id="group_9000000001",
                 parsed_at=day + "T12:00:00+07:00")
        rows.append(r)

    # tuần W: 40 tin. quận theo chỉ số i (0..39): 0–7 Sơn Trà, 8–23 Hải Châu, 24–35 Ngũ Hành Sơn, 36–39 không rõ
    for i in range(40):
        dist = "Son Tra" if i < 8 else "Hai Chau" if i < 24 else "Ngu Hanh Son" if i < 36 else None
        if i < 32:
            price, bed, ptype = (18 if i % 2 == 0 else 22), 2.0, "apartment"
        else:
            price, bed, ptype = 8, None, "studio"
        extra = {}
        if i < 2:
            extra["contract_term"] = "12 months"
        if i < 6:
            extra["availability"] = "now"
        if i in (10, 11):
            extra["pets"] = "allowed"
        if i in (12, 13, 14, 15):
            extra["price_includes"] = '["water"]'
        am = []
        if i in (20, 21):
            am.append("wifi")
        if 24 <= i < 32:
            am.append("ac")
        if am:
            extra["amenities"] = '["%s"]' % '", "'.join(am)
        add(W_DAYS[i % 7], price, bed, ptype, dist, **extra)
    # tuần P: 30 tin 2PN Hải Châu 19 tr
    for i in range(30):
        add(P_DAYS[i % 7], 19, 2.0, "apartment", "Hai Chau")
    return rows


# ------------------------------------------------------------------ bài khách
def _code(i):
    return BF._code(100 + i)


EN_SUFFIX = {"lease": " Long term lease.", "wifi": " Good wifi needed.", "quiet": " Quiet place.",
             "desk": " Need a desk.", "deposit": " What deposit?", "elevator": " Need elevator."}
VI_SUFFIX = {"lease": " Thuê dài hạn.", "deposit": " Hỏi cọc.", "elevator": " Cần thang máy.",
             "kitchen": " Cần bếp riêng.", "wifi": " Cần wifi.", "quiet": " Yên tĩnh."}


def _en(i, dist, budget, tags):
    where = f" in {EN_DIST[dist]}" if dist else ""
    return (f"Hello, I am {_code(i)} looking for a 2 bedroom apartment{where}, budget {budget} million VND per month."
            + "".join(EN_SUFFIX[t] for t in tags) + f" WhatsApp {BF.FAKE_PHONES[1]}")


def _vi(i, dist, budget, tags):
    return (f"Bạn {_code(i)} cần thuê căn hộ 2 phòng ngủ ở {dist}, ngân sách {budget} triệu/tháng."
            + "".join(VI_SUFFIX[t] for t in tags) + f" Liên hệ {BF.FAKE_PHONES[0]}")


def week_posts():
    """[(day, text)] tuần W: 30 tiếng Anh + 14 tiếng Việt (xem số tính tay ở đầu tệp)."""
    out = []
    # tiếng Anh E0..E29: quận Sơn Trà 0–13, Hải Châu 14–21, Ngũ Hành Sơn 22–25, không nêu khu 26–29
    for i in range(30):
        dist = "Sơn Trà" if i < 14 else "Hải Châu" if i < 22 else "Ngũ Hành Sơn" if i < 26 else None
        tags = []
        if i < 15:
            tags.append("lease")
        if i < 9:
            tags.append("wifi")
        if 9 <= i < 15:
            tags.append("quiet")
        if 15 <= i < 18:
            tags.append("desk")
        if 18 <= i < 22:
            tags.append("deposit")
        if 22 <= i < 30:
            tags.append("elevator")
        out.append((i, "en", dist, tags))
    # tiếng Việt V0..V13: Sơn Trà 0–5, Hải Châu 6–9, Ngũ Hành Sơn 10–13
    for j in range(14):
        dist = "Sơn Trà" if j < 6 else "Hải Châu" if j < 10 else "Ngũ Hành Sơn"
        tags = []
        if j < 10:
            tags.append("lease")
        if j < 6:
            tags.append("deposit")
        if j >= 10:
            tags.append("elevator")
        out.append((30 + j, "vi", dist, tags))
    # ngân sách theo thứ tự 44 bài: 10×12, 24×16, 10×22 (bài không nêu khu 26–29 đều 16)
    budgets = [12] * 10 + [16] * 24 + [22] * 10
    nodist = [k for k, (_, _, dist, _) in enumerate(out) if dist is None]
    for k in nodist:                       # đổi chỗ để 4 bài không nêu khu nhận 16
        budgets.remove(16)
    budgets_iter = iter(budgets)
    texts = []
    for k, (i, lang, dist, tags) in enumerate(out):
        b = 16 if dist is None else next(budgets_iter)
        text = _en(i, dist, b, tags) if lang == "en" else _vi(i, dist, b, tags)
        texts.append((W_DAYS[k % 7], text))
    return texts


def prev_posts():
    out = []
    for i in range(30):
        tags = ((["lease"] if i < 15 else []) + (["kitchen"] if 15 <= i < 25 else []) + (["deposit"] if i == 25 else [])
                + (["wifi"] if i < 6 else []) + (["quiet"] if 6 <= i < 10 else []))
        out.append((P_DAYS[i % 7], _vi(200 + i, "Sơn Trà", 15, tags)))
    return out


def demand_rows():
    rows = []
    for k, (day, text) in enumerate(week_posts() + prev_posts()):
        rows.append(dict(post_id=f"{BF.POST_PREFIX}Q{k:04d}", creation_time=BF.ts_vn(day, 8 + k % 12, k % 60),
                         message_text=text, is_demand=1, intent="QUESTION", poster_name=BF.FAKE_NAMES[k % 2]))
    return rows


# ------------------------------------------------------------------ số tính tay
W_N, P_N, FOREIGN_N = 44, 30, 30
W_TOPIC_COUNTS = {"lease_term": 25, "deposit": 10, "elevator": 12, "wifi": 9, "quiet": 6, "workspace": 3, "kitchen": 0}
P_TOPIC_COUNTS = {"lease_term": 15, "deposit": 1, "elevator": 0, "wifi": 6, "quiet": 4, "workspace": 0, "kitchen": 10}
FOREIGN_TOPIC_COUNTS = {"lease_term": 15, "wifi": 9, "quiet": 6, "workspace": 3, "deposit": 4, "elevator": 8}

EXPECTED_WEEK = {  # (week_start, metric, dim) -> (value, n); n = mẫu số với chỉ số %
    (WEEK_START, "topic_pct", "lease_term"): (56.8, 44),
    (WEEK_START, "topic_pct", "deposit"): (22.7, 44),
    (WEEK_START, "topic_pct", "elevator"): (27.3, 44),
    (WEEK_START, "topic_pct", "wifi"): (20.5, 44),
    (WEEK_START, "topic_pct", "quiet"): (13.6, 44),
    (WEEK_START, "topic_pct", "workspace"): (6.8, 44),
    (WEEK_START, "topic_pct", "kitchen"): (0.0, 44),
    (PREV_START, "topic_pct", "lease_term"): (50.0, 30),
    (PREV_START, "topic_pct", "kitchen"): (33.3, 30),
    (PREV_START, "topic_pct", "deposit"): (3.3, 30),
    (WEEK_START, "foreign_topic_pct", "lease_term"): (50.0, 30),
    (WEEK_START, "foreign_topic_pct", "wifi"): (30.0, 30),
    (WEEK_START, "foreign_topic_pct", "quiet"): (20.0, 30),
    (WEEK_START, "foreign_topic_pct", "workspace"): (10.0, 30),
    (WEEK_START, "foreign_topic_pct", "deposit"): (13.3, 30),
    (WEEK_START, "field_pct", "contract_term"): (5.0, 40),
    (WEEK_START, "field_pct", "availability"): (15.0, 40),
    (WEEK_START, "field_pct", "pets_allowed"): (5.0, 40),
    (WEEK_START, "field_pct", "price_includes"): (10.0, 40),
    (WEEK_START, "field_pct", "wifi"): (5.0, 40),
    (WEEK_START, "field_pct", "ac"): (20.0, 40),
    (WEEK_START, "field_pct", "kitchen"): (0.0, 40),
    (WEEK_START, "area_pct", ""): (90.9, 44),
    (WEEK_START, "district_demand_pct", "Sơn Trà"): (50.0, 40),
    (WEEK_START, "district_demand_pct", "Hải Châu"): (30.0, 40),
    (WEEK_START, "district_demand_pct", "Ngũ Hành Sơn"): (20.0, 40),
    (WEEK_START, "district_demand_pct", "Cẩm Lệ"): (0.0, 40),
    (PREV_START, "district_demand_pct", "Sơn Trà"): (100.0, 30),
    (WEEK_START, "district_supply_pct", "Sơn Trà"): (20.0, 40),
    (WEEK_START, "district_supply_pct", "Hải Châu"): (40.0, 40),
    (WEEK_START, "district_supply_pct", "Ngũ Hành Sơn"): (30.0, 40),
    (WEEK_START, "district_supply_pct", "Cẩm Lệ"): (0.0, 40),
    (PREV_START, "district_supply_pct", "Hải Châu"): (100.0, 30),
    (WEEK_START, "budget_median", "2"): (16.0, 44),
    (PREV_START, "budget_median", "2"): (15.0, 30),
    (WEEK_START, "budget_ge_apt", "2"): (22.7, 44),
    (PREV_START, "budget_ge_apt", "2"): (0.0, 30),
    (WEEK_START, "apt_median", "2"): (20.0, 32),
    (WEEK_START, "apt_median", "studio"): (8.0, 8),
    (WEEK_START, "supply_n", ""): (40, 40),
    (WEEK_START, "demand_n", ""): (44, 44),
    (WEEK_START, "foreign_n", ""): (30, 30),
    (PREV_START, "foreign_n", ""): (0, 0),
}

EXPECTED_INSIGHTS = [  # (rank, kind, params con phải có)
    (1, "lease", {"ask_pct": 56.8, "field_pct": 5.0, "foreign_pct": 50.0}),
    (2, "gap", {"bed": "2", "budget_median": 16.0, "supply_median": 20.0, "gap": 4.0, "share_ge": 22.7}),
    (3, "area", {"district": "Sơn Trà", "k": 250.0, "clients": 20, "listings": 8}),   # MARKETVIZ2 13/12: 20 khách / 8 tin × 100
    (4, "foreign", {"foreign_pct": 68.2, "wifi": 30.0, "quiet": 20.0, "workspace": 10.0, "field_wifi": 5.0}),
    (5, "trend", {"topic": "deposit", "pct": 22.7, "prev_pct": 3.3}),
]


def make_snapshots(dirpath, age_seconds=600):
    os.makedirs(dirpath, exist_ok=True)
    sweep = os.path.join(dirpath, f"sweep-{BF.STAMP_SWEEP}.db")
    supply = os.path.join(dirpath, f"supply-{BF.STAMP_SUPPLY}.db")
    BF._write_db(sweep, BF.SWEEP_SCHEMA, "stories", demand_rows())
    con = sqlite3.connect(sweep)
    try:
        con.execute("INSERT INTO runs (run_id, started_at, finished_at, group_id, verdict) VALUES (?,?,?,?,?)",
                    ("run0", "2026-08-01 00:00:00", "2026-11-29 23:58:00", "group_9000000001", "ok"))
        con.commit()
    finally:
        con.close()
    BF._write_db(supply, BF.SUPPLY_SCHEMA, "supply_items", supply_rows())
    for p in (sweep, supply):
        BF.set_age(p, age_seconds)
    return {"sweep": sweep, "supply": supply}

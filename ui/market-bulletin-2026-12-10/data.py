"""Số cho mẫu bản tin thị trường (10/12/2026). Chỉ đọc bản chép Radar 28/11, chỉ giai đoạn Radar chạy.

Chạy từ gốc repo:
    PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/data.py --radar D:/TrueNest/radar-backup-2026-11-28

Ngày mẫu D = 28/11/2026 (ngày đủ cuối cùng của bản chép; 29/11 chỉ có 116 tin vì bản chép cắt giữa ngày).
Tuần mẫu W = 22–28/11, tuần trước P = 15–21/11. Ngày theo giờ Việt Nam.
Đầu ra data.json: chỉ số tổng hợp, không có chữ bài, tên, số điện thoại.
"""
from __future__ import annotations

import argparse, collections, json, os, statistics, sys
from datetime import date, datetime, timedelta, timezone

ROOT = os.getcwd()
RQ = os.path.join(ROOT, "docs", "research", "renter-questions-2026-12-10")
sys.path.insert(0, RQ)
sys.path.insert(0, ROOT)
import measure as M  # noqa: E402
import rules  # noqa: E402

VN = timezone(timedelta(hours=7))
D = date(2026, 11, 28)
W = [D - timedelta(days=i) for i in range(6, -1, -1)]          # 22..28/11
P = [d - timedelta(days=7) for d in W]                          # 15..21/11
PREV7 = [D - timedelta(days=i) for i in range(7, 0, -1)]        # 21..27/11

DIST_VI = {"Son Tra": "Sơn Trà", "Ngu Hanh Son": "Ngũ Hành Sơn", "Hai Chau": "Hải Châu", "Thanh Khe": "Thanh Khê",
           "Cam Le": "Cẩm Lệ", "Lien Chieu": "Liên Chiểu", "Hoa Vang": "Hoà Vang", "Hoi An": "Hội An"}
TOPIC_VI = {"lease_term": "Thời hạn thuê", "move_in": "Ngày vào ở", "ask_photos": "Xin ảnh/video kèm giá",
            "kitchen": "Bếp riêng, nấu ăn", "near_beach": "Gần biển", "furnished": "Nội thất", "light": "Ánh sáng, cửa sổ",
            "wifi": "Wifi", "quiet": "Yên tĩnh", "washer": "Máy giặt", "balcony": "Ban công", "aircon": "Điều hoà",
            "pool_gym": "Hồ bơi / gym", "workspace": "Chỗ làm việc", "view": "View", "pets": "Thú cưng",
            "no_noise_construction": "Không gần công trình", "utilities": "Giá điện nước", "deposit": "Cọc",
            "no_mold": "Không ẩm mốc"}


def med(xs):
    return round(statistics.median(xs), 1) if xs else None


def bed_key(b):
    if b is None:
        return None
    return "studio" if b == 0 else ("1" if b == 1 else ("2" if b == 2 else "3+"))


def supply(radar):
    p = M.ro(os.path.join(radar, "supply.db"))
    q = ("select first_seen_date, price_vnd, bedrooms, property_type, district, contract_term, availability, pets, amenities, price_includes "
         "from supply_items where dup_of is null and kind='rent' and first_seen_date between ? and ?")
    rows = p.execute(q, (P[0].isoformat(), D.isoformat())).fetchall()
    # 30 ngày trước D để so giá: từ mốc Radar
    rows30 = p.execute(q, ("2026-10-30", (D - timedelta(days=1)).isoformat())).fetchall()
    types = collections.Counter(r[3] for r in rows)
    by_day = collections.Counter(r[0] for r in rows)

    def pick(days):
        s = {d.isoformat() for d in days}
        return [r for r in rows if r[0] in s]

    def apt_prices(rs):
        g = collections.defaultdict(list)
        for r in rs:
            if r[3] not in ("apartment", "studio", "condo") or not r[1] or not (1e6 <= r[1] <= 1e8):
                continue
            k = "studio" if r[3] == "studio" else bed_key(r[2])
            if k:
                g[k].append(r[1] / 1e6)
        return {k: {"n": len(g[k]), "median": med(g[k])} for k in ("studio", "1", "2", "3+")}

    def dist(rs):
        c = collections.Counter(DIST_VI.get(r[4], r[4] or "Không rõ") for r in rs)
        n = len(rs)
        return [[k, v, M.pct(v, n)] for k, v in c.most_common(9)]

    def fields(rs):
        n = len(rs)
        has = lambda i: sum(1 for r in rs if r[i] not in (None, "", "[]"))
        am = collections.Counter()
        for r in rs:
            try:
                for a in json.loads(r[8] or "[]"):
                    am[a] += 1
            except Exception:
                pass
        return {"n": n, "price": M.pct(has(1), n), "contract_term": M.pct(has(5), n), "availability": M.pct(has(6), n),
                "pets_allowed": M.pct(sum(1 for r in rs if r[7] == "allowed"), n), "price_includes": M.pct(has(9), n),
                "wifi": M.pct(am["wifi"], n), "ac": M.pct(am["ac"], n), "kitchen": M.pct(am["kitchen"], n)}

    day = pick([D])
    return {
        "property_types_W+P": types.most_common(8),
        "by_day": dict(sorted(by_day.items())),
        "day": {"date": D.isoformat(), "n": len(day), "prev7_avg": round(sum(by_day[d.isoformat()] for d in PREV7) / 7),
                "districts": dist(day), "apt_prices": apt_prices(day), "fields": fields(day)},
        "apt_prices_30d_before_D": apt_prices(rows30),
        "week": {"n": len(pick(W)), "prev_n": len(pick(P)), "districts": dist(pick(W)),
                 "apt_prices": apt_prices(pick(W)), "apt_prices_prev": apt_prices(pick(P)), "fields": fields(pick(W))},
    }


def demand(radar):
    posts, meta = M.load_demand(radar, M.parse_since("2026-10-30 16:49:36"))

    def vday(ts):
        return datetime.fromtimestamp(ts, VN).date()

    by_day = collections.Counter(vday(r[1]).isoformat() for r in posts)
    sel = lambda days: [r for r in posts if vday(r[1]) in set(days)]
    perW, perP, perD = M.analyse_demand(sel(W)), M.analyse_demand(sel(P)), M.analyse_demand(sel([D]))
    sW, sP = M.stats_block(perW), M.stats_block(perP)
    top = sorted(TOPIC_VI, key=lambda t: -sW["topics"][t][0])
    topics = [{"id": t, "vi": TOPIC_VI[t], "n": sW["topics"][t][0], "pct": sW["topics"][t][1],
               "prev_pct": sP["topics"][t][1], "delta_pp": round(sW["topics"][t][1] - sP["topics"][t][1], 1)} for t in top]
    return {
        "meta": meta,
        "by_day": dict(sorted(by_day.items())),
        "day": {"n": len(perD), "prev7_avg": round(sum(by_day[d.isoformat()] for d in PREV7) / 7, 1),
                "foreign": sum(1 for r in perD if not r["vi"]), "areas": M.areas_top(perD)["districts"][:4]},
        "week": {"n": sW["n"], "prev_n": sP["n"], "foreign": sum(1 for r in perW if not r["vi"]),
                 "topics": topics, "req_mean": sW["req_per_post_optional"]["mean"],
                 "budget": M.budget_by_bedrooms(perW), "budget_prev": M.budget_by_bedrooms(perP),
                 "areas": M.areas_top(perW), "areas_prev": M.areas_top(perP)["districts"]},
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--radar", required=True)
    a = ap.parse_args()
    out = {"note": "Bản chép Radar 28/11; chỉ từ lượt chạy đầu 30/10/2026 16:49 VN; ngày mẫu 28/11, tuần 22–28/11 so 15–21/11",
           "supply": supply(a.radar), "demand": demand(a.radar)}
    fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()

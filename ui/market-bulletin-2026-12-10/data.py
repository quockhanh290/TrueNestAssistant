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


EDGES = [6 + 2 * i for i in range(18)]  # 6, 8, ..., 40 (triệu); thêm ô «< 6» và «≥ 40»


def hist(xs):
    """Phần trăm theo ô giá rộng 2 tr: [<6, 6–8, ..., 38–40, ≥40]."""
    c = [0] * (len(EDGES) + 1)
    for x in xs:
        i = 0
        while i < len(EDGES) and x >= EDGES[i]:
            i += 1
        c[i] += 1
    n = len(xs) or 1
    return [round(100 * v / n, 1) for v in c]


def supply_grid(radar):
    """Giá chào căn hộ/studio 30 ngày tới D theo quận × số phòng (p25, trung vị, p75)."""
    p = M.ro(os.path.join(radar, "supply.db"))
    d0 = (D - timedelta(days=29)).isoformat()
    rows = p.execute("select district, property_type, bedrooms, price_vnd from supply_items where dup_of is null and kind='rent' "
                     "and first_seen_date between ? and ? and price_vnd between 1000000 and 100000000 and property_type in ('apartment','condo','studio')",
                     (d0, D.isoformat())).fetchall()
    g = collections.defaultdict(list)
    for dist, pt, b, pr in rows:
        k = "studio" if pt == "studio" else bed_key(b)
        if not k:
            continue
        for dd in (DIST_VI.get(dist, dist), "Tất cả"):
            g[f"{dd}|{k}"].append(pr / 1e6)
    q = lambda xs, f: round(M.quant(xs, f), 1)
    return {"from": d0, "to": D.isoformat(), "edges": EDGES, "cells": {k: {"n": len(v), "p25": q(v, .25), "median": med(v), "p75": q(v, .75), "hist": hist(v)} for k, v in g.items()}}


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


# ---------------------------------------------------------------- số cho gợi ý hành động (thêm 10/12 tối)
# Ba căn MINH HOẠ của môi giới (loại, quận, giá triệu) — chỉ căn là giả; số thị trường quanh chúng là thật.
PROFILES = [("2", "Sơn Trà", 22.0), ("studio", "Ngũ Hành Sơn", 8.5), ("1", "Hải Châu", 10.0)]
THRESH = [6, 7, 8, 8.5, 9, 10, 11, 12, 14, 15, 16, 17, 18, 20, 22, 25, 30]


def post_districts(p):
    out = set()
    for a in p.get("areas") or []:
        if a.get("district"):
            out.add(a["district"])
    if p.get("district"):
        out.add(p["district"])
    return out


PULSE_START = "2026-10-11 10:11:30"  # min(pulse_pages_seen.seen_at): lần quét đầu của hệ pulse cũ


def load_pulse_demand(pulse_db):
    """Tin tìm thuê của hệ Radar cũ (demand pulse), chỉ bài đăng từ lần quét đầu (bỏ bài cuộn ngược).
    Khanh 10/12: gộp pulse cũ, CHỈ tin tìm thuê; tin cho thuê cũ không dùng."""
    from broker_clients import client_request as cr
    c = M.ro(pulse_db)
    t0 = M.parse_since(PULSE_START)
    rows = c.execute("select post_id, created_ts, group_id, text from pulse_posts where pulse_type='demand' and created_ts>=?", (t0,)).fetchall()
    ok = [r for r in rows if cr.is_renter_request(r[3] or "")]
    return rows, ok


def actions(radar, pulse_db=None):
    posts, _ = M.load_demand(radar, M.parse_since("2026-10-30 16:49:36"))
    vday = lambda ts: datetime.fromtimestamp(ts, VN).date()
    posts = [r for r in posts if vday(r[1]) <= D]
    base = {"sweep_posts": len(posts)}
    if pulse_db:
        raw, ok = load_pulse_demand(pulse_db)
        seen = {M.text_key(r[3]) for r in posts}
        add = []
        for r in sorted(ok, key=lambda r: r[1]):
            k = M.text_key(r[3])
            if k not in seen:
                seen.add(k); add.append(r)
        posts = add + posts
        base.update({"pulse_demand_flag": len(raw), "pulse_is_renter_request": len(ok), "pulse_added_distinct": len(add),
                     "pulse_first": min(vday(r[1]) for r in add).isoformat(), "pulse_last": max(vday(r[1]) for r in add).isoformat()})
    base["total"] = len(posts)
    per = M.analyse_demand(posts)
    for r, raw in zip(per, posts):
        r["day"] = vday(raw[1])
        b = r["p"].get("bedrooms")
        r["g"] = bed_key(b)
        if r["g"] == "studio" or r["p"].get("property_type") == "studio":
            r["g"] = "studio"
        v = M.budget_vnd(r["p"])
        r["bud"] = v / 1e6 if v and 1e6 <= v <= 1e8 else None
        r["dist"] = post_districts(r["p"])
    Wset = set(W)
    share = {}
    for g in ("studio", "1", "2"):
        xs = [r["bud"] for r in per if r["g"] == g and r["bud"]]
        share[g] = {"n": len(xs), "ge": {str(t): M.pct(sum(1 for x in xs if x >= t), len(xs)) for t in THRESH}}
    prof = []
    sp = M.ro(os.path.join(radar, "supply.db"))
    rev = {v: k for k, v in DIST_VI.items()}
    for g, dist, price in PROFILES:
        m30 = [r for r in per if r["g"] == g and dist in r["dist"]]
        mW = [r for r in m30 if r["day"] in Wset]
        b30 = [r["bud"] for r in m30 if r["bud"]]
        bed = {"studio": None, "1": 1, "2": 2}[g]
        q = ("select price_vnd from supply_items where dup_of is null and kind='rent' and first_seen_date between ? and ? and district=? and price_vnd between 1000000 and 100000000 and "
             + ("property_type='studio'" if g == "studio" else "property_type in ('apartment','condo') and bedrooms=%d" % bed))
        sup = [x[0] / 1e6 for x in sp.execute(q, (W[0].isoformat(), D.isoformat(), rev[dist])).fetchall()]
        prof.append({"g": g, "dist": dist, "price": price, "demand_day": sum(1 for r in m30 if r["day"] == D), "demand_week": len(mW), "demand_30d": len(m30),
                     "demand_30d_with_budget": len(b30), "budget_median_30d": med(b30),
                     "share_budget_ge_price_30d": M.pct(sum(1 for x in b30 if x >= price), len(b30)),
                     "supply_week": len(sup), "supply_median_week": med(sup),
                     "supply_share_le_price": M.pct(sum(1 for x in sup if x <= price), len(sup))})
    foreign_topics = {}
    fw = [r for r in per if r["day"] in Wset and not r["vi"]]
    for t in ("lease_term", "wifi", "quiet", "workspace", "no_noise_construction"):
        foreign_topics[t] = M.pct(sum(1 for r in fw if t in r["topics"]), len(fw))
    LEVELS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 25, 30, 35, 40]
    grid_d = {}
    for dist in DIST_VI.values():
        for g in ("studio", "1", "2", "3+"):
            xs = [r["bud"] for r in per if (r["g"] == g or (g == "3+" and r["g"] == "3+")) and dist in r["dist"] and r["bud"]]
            nall = sum(1 for r in per if r["g"] == g and dist in r["dist"])
            grid_d[f"{dist}|{g}"] = {"n": nall, "n_budget": len(xs), "median": med(xs), "hist": hist(xs),
                                     "ge": {str(t): M.pct(sum(1 for x in xs if x >= t), len(xs)) for t in LEVELS} if xs else {}}
    allg = {}
    for g in ("studio", "1", "2", "3+"):
        xs = [r["bud"] for r in per if r["g"] == g and r["bud"]]
        allg[g] = {"n_budget": len(xs), "median": med(xs), "ge": {str(t): M.pct(sum(1 for x in xs if x >= t), len(xs)) for t in LEVELS}}
    return {"base": base, "demand_grid": grid_d, "demand_by_bed": allg, "budget_share_30d": share, "profiles": prof, "foreign_week_n": len(fw), "foreign_week_topics": foreign_topics}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--radar", required=True)
    ap.add_argument("--pulse", default=None, help="bản chép DB hệ pulse cũ (chỉ lấy tin tìm thuê)")
    a = ap.parse_args()
    out = {"note": "Bản chép Radar 28/11; chỉ từ khi dựng hệ quét hiện tại 30/10/2026 16:49 VN (hệ pulse cũ chạy trước đó, chưa dùng); ngày mẫu 28/11, tuần 22–28/11 so 15–21/11",
           "supply": supply(a.radar), "supply_grid": supply_grid(a.radar), "demand": demand(a.radar), "actions": actions(a.radar, a.pulse)}
    fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()

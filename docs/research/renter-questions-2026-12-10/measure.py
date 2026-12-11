"""Do yeu cau khach thue (bai "can thue" cua Radar) va doi chieu voi tin dang cho thue.

Chay lai:
    python docs/research/renter-questions-2026-12-10/measure.py \
        --radar D:/TrueNest/radar-backup-2026-11-28 \
        --nhatot D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db \
        --out docs/research/renter-questions-2026-12-10/results.json \
        [--since radar]                      # chi bai dang tu lan chay dau cua Radar (ban 10/12 dung cach nay)
        [--dump-sample C:/tmp/sample.json]   # chi cho nguoi doc; KHONG commit (chua van ban that)

Khong co --since = cach chay cu (moi bai, ket qua luu o results-full-2024.json).

Moi DB mo che do chi doc (mode=ro, immutable). Khong goi AI, khong dung khoa API: dem bang tu khoa
(rules.py) + bo doc yeu cau cua chinh TrueNest (broker_clients.client_request, db.softreq,
db.request_fields) de do "he thong doc duoc bao nhieu".  Script phai chay tu thu muc goc repo TrueNest.

Dau ra results.json chi chua so tong hop, khong co van ban, ten hay so dien thoai.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import re
import sqlite3
import statistics
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.getcwd())

import rules  # noqa: E402


def ro(path):
    p = path.replace("\\", "/")
    return sqlite3.connect(f"file:{p}?mode=ro&immutable=1", uri=True)


def text_key(t):
    return re.sub(r"[^a-z0-9]+", " ", rules.fold(t))[:140]


def pct(n, d):
    return round(100.0 * n / d, 1) if d else None


def quant(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * q
    lo = int(i)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


# ------------------------------------------------------------------ nhu cau khach
VN = timezone(timedelta(hours=7))


def parse_since(v):
    """'YYYY-MM-DD' hoac 'YYYY-MM-DD HH:MM:SS', gio Viet Nam (runs.started_at / stories.first_seen_at ghi gio VN)."""
    if not v:
        return None
    fmt = "%Y-%m-%d %H:%M:%S" if " " in v else "%Y-%m-%d"
    return int(datetime.strptime(v, fmt).replace(tzinfo=VN).timestamp())


def radar_start(radar):
    """Lan chay dau tien cua Radar: min(runs.started_at), gio VN."""
    s = ro(os.path.join(radar, "sweep.db"))
    return s.execute("select min(started_at) from runs").fetchone()[0]


def load_demand(radar, since_ts=None):
    from broker_clients import client_request as cr

    s = ro(os.path.join(radar, "sweep.db"))
    rows = s.execute("select post_id, creation_time, group_id, message_text from stories where is_demand=1").fetchall()
    before_since = 0
    if since_ts is not None:
        before_since = sum(1 for r in rows if (r[1] or 0) < since_ts)
        rows = [r for r in rows if (r[1] or 0) >= since_ts]
    total_flag = len(rows)
    ok = [r for r in rows if cr.is_renter_request(r[3] or "")]
    seen = {}
    for r in sorted(ok, key=lambda r: r[1] or 0):
        seen.setdefault(text_key(r[3]), r)
    posts = list(seen.values())
    meta = {
        "stories_is_demand": total_flag,
        "after_is_renter_request": len(ok),
        "distinct_text": len(posts),
        "first": datetime.fromtimestamp(min(r[1] for r in posts), timezone.utc).strftime("%Y-%m-%d"),
        "last": datetime.fromtimestamp(max(r[1] for r in posts), timezone.utc).strftime("%Y-%m-%d"),
        "groups": len({r[2] for r in posts}),
    }
    if since_ts is not None:
        meta["since_ts"] = since_ts
        meta["stories_is_demand_before_since"] = before_since
    return posts, meta


def reader_tokens(text):
    """Cac 'the' ma bo doc cua TrueNest tim thay trong tin khach (hop cua 4 bo doc)."""
    from broker_clients import client_request as cr
    from db import softreq

    p = cr.parse_client_request(text) or {}
    tok = set()
    for k in ("max_price", "min_price", "bedrooms", "property_type", "district", "ward", "furnishing", "pets", "move_in",
              "lease_months", "lease_note", "pets_required", "high_floor", "min_floor", "min_area_m2", "min_bathrooms"):
        if p.get(k) not in (None, [], "", False):
            tok.add(k)
    for a in p.get("want_amenities") or []:
        tok.add("amen:" + a)
    for a in p.get("amenities") or []:
        tok.add("amen:" + str(a))
    if p.get("want_views"):
        tok.add("views")
    if p.get("want_lease_type"):
        tok.add("lease_type")
    if p.get("needs_foreigner_ok"):
        tok.add("foreigner_ok")
    if p.get("needs_ev"):
        tok.add("ev")
    for k in softreq.extract_keys(text):
        tok.add("soft:" + k)
    for label in cr.read_soft_needs(text):
        tok.add("softneed:" + label)
    return p, tok


# chu de -> the cua bo doc TrueNest (None = khong co bo doc nao)
READER_MAP = {
    "furnished": ["furnishing", "amen:furnished"],
    "pets": ["pets", "pets_required"],
    "car_parking": ["soft:car"],
    "parking": ["amen:parking", "soft:car"],
    "quiet": ["soft:quiet", "amen:quiet", "softneed:Yên tĩnh"],
    "no_noise_construction": ["soft:no_construction"],
    "no_mold": ["soft:no_mold"],
    "light": ["softneed:Nhiều ánh sáng"],
    "balcony": ["amen:balcony"],
    "kitchen": ["amen:kitchen", "soft:private_kitchen"],
    "washer": ["amen:washing_machine", "amen:washing machine"],
    "aircon": ["amen:ac"],
    "wifi": ["amen:wifi"],
    "pool_gym": ["amen:pool", "amen:gym"],
    "elevator": ["amen:elevator"],
    "floor": ["high_floor", "min_floor"],
    "view": ["views"],
    "workspace": ["soft:workspace"],
    "safety": ["amen:security"],
    "ev": ["ev"],
    "bathroom": ["min_bathrooms", "soft:private_bath"],
    "shared_private": None,
    "area_size": ["min_area_m2"],
    "deposit": None,
    "utilities": None,
    "mgmt_fee": None,
    "negotiable": None,
    "contract": None,
    "invoice": None,
    "registration": None,
    "foreigner": ["foreigner_ok"],
    "near_beach": ["soft:near_beach", "amen:near beach"],
    "near_school": None,
    "near_amenities": ["soft:near_amenities"],
    "near_center": None,
    "family_kids": None,
    "couple": ["softneed:Cặp đôi"],
    "solo": None,
    "area_by_map": None,
    "ask_photos": None,
    "ask_location": None,
    "ask_price": None,
    "move_in": ["move_in"],
    "lease_term": ["lease_months", "lease_note", "lease_type"],
}


def analyse_demand(posts):
    n = len(posts)
    per = []
    for pid, ts, gid, text in posts:
        text = text or ""
        p, tok = reader_tokens(text)
        tp = rules.topics_in(text, "demand")
        per.append({
            "post_id": pid, "ts": ts, "vi": rules.is_vietnamese(text), "topics": tp, "p": p, "tok": tok,
            "len": len(text),
        })
    return per


def budget_vnd(p):
    v = p.get("max_price") or p.get("min_price")
    if p.get("price_basis") == "per_person":
        return None
    return v


def stats_block(per):
    n = len(per)
    out = {"n": n}
    # tan suat chu de
    cnt = collections.Counter()
    for r in per:
        for t in r["topics"]:
            cnt[t] += 1
    # truong co ban lay tu bo doc (khong tu tu khoa)
    core = {
        "budget": sum(1 for r in per if budget_vnd(r["p"])),
        "bedrooms": sum(1 for r in per if r["p"].get("bedrooms") is not None),
        "property_type": sum(1 for r in per if r["p"].get("property_type")),
        "area_any": sum(1 for r in per if r["p"].get("district") or r["p"].get("ward")),
    }
    out["core"] = {k: [v, pct(v, n)] for k, v in core.items()}
    out["topics"] = {t: [cnt[t], pct(cnt[t], n)] for t in rules.TOPIC_IDS}
    # so yeu cau tren moi bai: (a) cac chu de "tuy chon" (khong tinh core 4 + move_in + lease_term)
    optional = [t for t in rules.TOPIC_IDS if t not in ("move_in", "lease_term")]
    counts_opt = [len([t for t in r["topics"] if t in optional]) for r in per]
    counts_all = [len(r["topics"]) + sum(1 for k in ("budget",) if budget_vnd(r["p"]))
                  + (1 if r["p"].get("bedrooms") is not None else 0)
                  + (1 if r["p"].get("district") or r["p"].get("ward") else 0)
                  + (1 if r["p"].get("property_type") else 0) for r in per]
    out["req_per_post_optional"] = {"mean": round(statistics.mean(counts_opt), 2), "median": statistics.median(counts_opt),
                                    "p90": quant(counts_opt, 0.9), "zero": pct(sum(1 for c in counts_opt if c == 0), n)}
    out["req_per_post_all"] = {"mean": round(statistics.mean(counts_all), 2), "median": statistics.median(counts_all),
                               "p90": quant(counts_all, 0.9)}
    hist = collections.Counter(min(c, 8) for c in counts_opt)
    out["req_hist_optional"] = {str(k): hist[k] for k in sorted(hist)}
    return out


def budget_by_bedrooms(per):
    groups = collections.defaultdict(list)
    drop = 0
    for r in per:
        b = r["p"].get("bedrooms")
        v = budget_vnd(r["p"])
        if b is None or not v:
            continue
        if not (1_000_000 <= v <= 100_000_000):
            drop += 1
            continue
        key = "studio/0" if b == 0 else ("1" if b == 1 else ("2" if b == 2 else "3+"))
        groups[key].append(v / 1e6)
    res = {}
    for k in ("studio/0", "1", "2", "3+"):
        xs = groups.get(k, [])
        res[k] = {"n": len(xs), "p25": round(quant(xs, .25), 1) if xs else None, "median": round(statistics.median(xs), 1) if xs else None,
                  "p75": round(quant(xs, .75), 1) if xs else None}
    res["_dropped_out_of_range"] = drop
    return res


def areas_top(per):
    dist = collections.Counter(); ward = collections.Counter(); both = 0
    for r in per:
        seen_d = set(); seen_w = set()
        for a in r["p"].get("areas") or []:
            d = a.get("district"); w = a.get("ward"); nm = a.get("name")
            if d: seen_d.add(d)
            if w: seen_w.add(w)
            elif nm and a.get("level") != "district": seen_w.add(nm)
        for d in seen_d: dist[d] += 1
        for w in seen_w: ward[w] += 1
    n = len(per)
    return {"districts": [[k, v, pct(v, n)] for k, v in dist.most_common(8)],
            "wards": [[k, v, pct(v, n)] for k, v in ward.most_common(15)],
            "any_area": sum(1 for r in per if r["p"].get("district") or r["p"].get("ward"))}


def reader_coverage(per):
    res = {}
    for t in rules.TOPIC_IDS:
        have = [r for r in per if t in r["topics"]]
        m = READER_MAP.get(t)
        if not have:
            continue
        if m is None:
            res[t] = {"posts": len(have), "read": 0, "pct_read": 0.0, "reader": None}
        else:
            k = sum(1 for r in have if any(x in r["tok"] for x in m))
            res[t] = {"posts": len(have), "read": k, "pct_read": pct(k, len(have)), "reader": m}
    return res


def budget_tier(v):
    if v is None:
        return None
    m = v / 1e6
    return "<=7tr" if m <= 7 else ("7-10tr" if m <= 10 else ("10-15tr" if m <= 15 else ">15tr"))


# ------------------------------------------------------------------ tin dang cho thue
def nhatot_topics(db):
    c = ro(db)
    n = 0
    cnt = collections.Counter()
    labels = collections.Counter()
    param_hits = collections.Counter()
    for (pj,) in c.execute("select payload_json from source_payloads"):
        o = json.loads(pj)
        sp = o.get("source_payload") or {}
        text = " ".join([sp.get("subject") or "", sp.get("body") or ""])
        tp = rules.topics_in(text, "supply")
        for prm in sp.get("params") or []:
            lab = prm.get("label")
            labels[lab] += 1
            val = prm.get("value")
            if lab and val and "nội thất" in lab.lower():
                tp.add("furnished")
        n += 1
        for t in tp:
            cnt[t] += 1
    return n, cnt, labels


def fb_supply_topics(radar, since_ts, cap, seed=7):
    s = ro(os.path.join(radar, "sweep.db"))
    rows = s.execute("select message_text from stories where intent='LISTING' and is_demand=0 and creation_time>=?", (since_ts,)).fetchall()
    seen = {}
    for (t,) in rows:
        if not t or len(t) < 60:
            continue
        seen.setdefault(text_key(t), t)
    texts = list(seen.values())
    total = len(texts)
    random.Random(seed).shuffle(texts)
    texts = texts[:cap]
    cnt = collections.Counter()
    for t in texts:
        for x in rules.topics_in(t, "supply"):
            cnt[x] += 1
    return len(texts), total, cnt


def supply_structured(radar, since_ts=None):
    W = f" and posted_at>={int(since_ts)}" if since_ts is not None else ""
    p = ro(os.path.join(radar, "supply.db"))
    n = p.execute(f"select count(*) from supply_items where dup_of is null and kind='rent'{W}").fetchone()[0]
    res = {"n": n}
    for col in ("pets", "deposit", "contract_term", "floor", "beach_distance", "availability", "owner_or_agent", "direction"):
        k = p.execute(f"select count(*) from supply_items where dup_of is null and kind='rent'{W} and {col} is not null and {col}!=''").fetchone()[0]
        res[col] = [k, pct(k, n)]
    res["pets_allowed"] = p.execute(f"select count(*) from supply_items where dup_of is null and kind='rent'{W} and pets='allowed'").fetchone()[0]
    res["pets_no"] = p.execute(f"select count(*) from supply_items where dup_of is null and kind='rent'{W} and pets='no'").fetchone()[0]
    for col, key in (("price_includes", "price_includes"), ("amenities", "amenities")):
        k = p.execute(f"select count(*) from supply_items where dup_of is null and kind='rent'{W} and {col} not in ('[]','') and {col} is not null").fetchone()[0]
        res[key] = [k, pct(k, n)]
    am = collections.Counter()
    for (a,) in p.execute(f"select amenities from supply_items where dup_of is null and kind='rent'{W} and amenities is not null"):
        try:
            for x in json.loads(a):
                am[x] += 1
        except Exception:
            pass
    res["amenity_values"] = {k: [v, pct(v, n)] for k, v in am.most_common(14)}
    inc = collections.Counter()
    for (a,) in p.execute(f"select price_includes from supply_items where dup_of is null and kind='rent'{W} and price_includes not in ('[]','')"):
        try:
            for x in json.loads(a):
                inc[x] += 1
        except Exception:
            pass
    res["price_includes_values"] = {k: [v, pct(v, n)] for k, v in inc.most_common(8)}
    return res


def questions_in_comments(radar, since_ts=None):
    """Cau hoi/dap trong binh luan duoi bai khach (dem so luong, khong doc ten)."""
    i = ro(os.path.join(radar, "insights.db"))
    rows = i.execute("select post_id, body_text from demand_post_comments").fetchall()
    if since_ts is not None:
        s = ro(os.path.join(radar, "sweep.db"))
        keep = {r[0] for r in s.execute("select post_id from stories where is_demand=1 and creation_time>=?", (since_ts,))}
        rows = [r for r in rows if r[0] in keep]
    rows = [(r[1],) for r in rows]
    n = len(rows)
    q = [r[0] for r in rows if r[0] and "?" in r[0] and len(r[0]) < 400]
    cnt = collections.Counter()
    for t in q:
        for x in rules.topics_in(t, "demand"):
            cnt[x] += 1
    return {"comments": n, "with_question_mark": len(q), "topics": dict(cnt.most_common(12))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--radar", required=True)
    ap.add_argument("--nhatot", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fb-since", default=None,
                    help="mac dinh 2026-09-01 (UTC) nhu ban cu; neu co --since thi mac dinh bang --since")
    ap.add_argument("--since", default=None,
                    help="chi lay bai dang tu moc nay (gio VN, 'YYYY-MM-DD' hoac 'YYYY-MM-DD HH:MM:SS'); "
                         "'radar' = lan chay dau tien cua Radar (min runs.started_at). Bo trong = cach chay cu.")
    ap.add_argument("--fb-cap", type=int, default=20000)
    ap.add_argument("--dump-sample", default=None)
    a = ap.parse_args()

    since_label = radar_start(a.radar) if a.since == "radar" else a.since
    since_ts = parse_since(since_label)
    posts, meta = load_demand(a.radar, since_ts)
    if since_ts is not None:
        meta["since"] = since_label + " (gio VN)"
        meta["radar_first_run"] = radar_start(a.radar) + " (gio VN)"
    per = analyse_demand(posts)
    res = {"meta": meta}
    vi = [r for r in per if r["vi"]]
    fo = [r for r in per if not r["vi"]]
    # kiem tra nhan ngon ngu bang nhan AI san co cua Radar (lead_analysis.lang), chi de do do khop
    try:
        an = ro(os.path.join(a.radar, "analysis.db"))
        lang = dict(an.execute("select post_id, lang from lead_analysis").fetchall())
        agree = tot = 0
        conf = collections.Counter()
        for r in per:
            L = lang.get(r["post_id"])
            if not L:
                continue
            ai_vi = L.lower().startswith("vi")
            tot += 1
            agree += (ai_vi == r["vi"])
            conf[(("vi" if r["vi"] else "foreign"), L.lower()[:2])] += 1
        res["lang_check"] = {"compared": tot, "agree": agree, "pct": pct(agree, tot),
                             "pairs": {f"{k[0]}|{k[1]}": v for k, v in conf.most_common(8)}}
    except Exception as e:  # noqa: BLE001
        res["lang_check"] = {"error": str(e)[:80]}
    res["all"] = stats_block(per)
    res["vi"] = stats_block(vi)
    res["foreign"] = stats_block(fo)
    res["lang_split"] = {"vi": len(vi), "foreign": len(fo)}
    # phan khuc gia
    tiers = collections.defaultdict(list)
    for r in per:
        t = budget_tier(budget_vnd(r["p"]))
        if t:
            tiers[t].append(r)
    res["tiers"] = {k: stats_block(v) for k, v in tiers.items()}
    res["budget_by_bedrooms"] = budget_by_bedrooms(per)
    res["budget_by_bedrooms_vi"] = budget_by_bedrooms(vi)
    res["budget_by_bedrooms_foreign"] = budget_by_bedrooms(fo)
    res["areas"] = areas_top(per)
    res["areas_vi"] = areas_top(vi)
    res["areas_foreign"] = areas_top(fo)
    res["reader"] = reader_coverage(per)
    res["comments"] = questions_in_comments(a.radar, since_ts)
    # cung
    if a.fb_since:
        since, fb_label = int(datetime.strptime(a.fb_since, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()), a.fb_since
    elif since_ts is not None:
        since, fb_label = since_ts, meta["since"]
    else:
        since, fb_label = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp()), "2026-09-01"
    nt_n, nt_cnt, nt_labels = nhatot_topics(a.nhatot)
    fb_n, fb_total, fb_cnt = fb_supply_topics(a.radar, since, a.fb_cap)
    res["nhatot"] = {"n": nt_n, "topics": {t: [nt_cnt[t], pct(nt_cnt[t], nt_n)] for t in rules.TOPIC_IDS},
                     "param_labels": dict(nt_labels.most_common(25))}
    res["fb_supply"] = {"n": fb_n, "distinct_since": fb_total, "since": fb_label,
                        "topics": {t: [fb_cnt[t], pct(fb_cnt[t], fb_n)] for t in rules.TOPIC_IDS}}
    res["supply_structured"] = supply_structured(a.radar, since_ts)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.dump_sample:
        rnd = random.Random(11)
        pick = rnd.sample(range(len(per)), min(60, len(per)))
        dump = [{"i": i, "post_id": per[i]["post_id"], "text": posts[i][3][:700], "vi": per[i]["vi"],
                 "topics": sorted(per[i]["topics"]), "tok": sorted(per[i]["tok"])} for i in pick]
        json.dump(dump, open(a.dump_sample, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"meta": meta, "lang": res["lang_split"], "req_all": res["all"]["req_per_post_all"],
                      "req_opt": res["all"]["req_per_post_optional"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

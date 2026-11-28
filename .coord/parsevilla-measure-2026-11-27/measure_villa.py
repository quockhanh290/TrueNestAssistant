"""PARSEVILLA đo trước (27/11, chưa có đặc tả): bộ đọc luật trên các tin RID mà RID ghi là villa.
RID cũng là một bộ đọc máy, không phải đáp án: số ở đây là "lệch với RID", cần xem mẫu để biết bên nào đúng.
    python -m pytest -q -s .coord/parsevilla-measure-2026-11-27/measure_villa.py -p no:cacheprovider
Ghi result.json (đếm + mẫu lệch, số điện thoại đã che)."""
import json
import os
import re
import sqlite3
import unicodedata
from collections import Counter
from pathlib import Path

DB = "file:D:/RentInDanang/rental-leads/rental.db?mode=ro"
PHONE = re.compile(r"\+?\d[\d \-.]{8,14}\d")


def _fold(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower().strip()


def _district_key(s):
    return re.sub(r"^(quan|district)\s+|\s+district$", "", _fold(s))


def test_measure_villa():
    from intake import parser
    con = sqlite3.connect(DB, uri=True)
    rows = con.execute(
        "select id, full_text, property_type, bedrooms, price_vnd, district_std, street_norm, area_m2 "
        "from listings where property_type = ? and full_text is not null order by id", (os.environ.get("PTYPE", "villa"),)).fetchall()
    assert len(rows) > 100
    c = Counter()
    samples = {k: [] for k in ("type", "bedrooms", "price", "district", "street_missing", "area")}
    ptypes = Counter()
    for pid, text, rtype, rbed, rprice, rdist, rstreet, rarea in rows:
        f = parser.parse_listing(text)["fields"]
        ptypes[f.get("property_type")] += 1
        snippet = PHONE.sub("<PHONE>", text[:500])
        if f.get("property_type") != "villa":
            c["type_not_villa"] += 1
            samples["type"].append([pid, f.get("property_type"), snippet])
        if rbed:
            c["rid_has_bedrooms"] += 1
            if f.get("bedrooms") is None:
                c["bedrooms_missing"] += 1
                samples["bedrooms"].append([pid, None, rbed, snippet])
            elif float(f["bedrooms"]) != float(rbed):
                c["bedrooms_differ"] += 1
                samples["bedrooms"].append([pid, f["bedrooms"], rbed, snippet])
        if rprice:
            c["rid_has_price"] += 1
            if f.get("price_vnd") is None:
                c["price_missing"] += 1
                samples["price"].append([pid, None, rprice, snippet])
            elif abs(float(f["price_vnd"]) - float(rprice)) > 0.05 * float(rprice):
                c["price_differ"] += 1
                samples["price"].append([pid, f["price_vnd"], rprice, snippet])
        if rdist:
            c["rid_has_district"] += 1
            if not f.get("district"):
                c["district_missing"] += 1
            elif _district_key(f["district"]) != _district_key(rdist):
                c["district_differ"] += 1
                samples["district"].append([pid, f["district"], rdist, snippet])
        if not f.get("street"):
            c["street_missing"] += 1
            if rstreet:
                c["street_missing_rid_has"] += 1
                samples["street_missing"].append([pid, rstreet, snippet])
        if rarea:
            c["rid_has_area"] += 1
            if f.get("area_m2") is None:
                c["area_missing"] += 1
            elif abs(float(f["area_m2"]) - float(rarea)) > 1:
                c["area_differ"] += 1
                samples["area"].append([pid, f["area_m2"], rarea, snippet])
    out = {"n": len(rows), "counts": dict(c), "parser_property_type": dict(ptypes),
           "samples": {k: v[:25] for k, v in samples.items()}}
    print(json.dumps({"n": out["n"], "counts": out["counts"], "ptype": out["parser_property_type"]},
                     ensure_ascii=False), flush=True)
    Path(__file__).with_name("result_%s.json" % os.environ.get("PTYPE", "villa")).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

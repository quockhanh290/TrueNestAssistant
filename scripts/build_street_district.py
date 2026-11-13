"""Build the learned street -> legacy district evidence table.

The input databases are opened read-only.  Run manually from the project root:
    python scripts/build_street_district.py
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
from collections import Counter, defaultdict
import json
import os
import re
import sqlite3
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import locations  # noqa: E402

NHATOT_DB = r"D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db"
RENTAL_DB = r"D:\RentInDanang\rental-leads\rental.db"
HOLDOUTS = (
    r"D:\TrueNest\TrueNestPARSEGOLD\holdout_new.json",
    r"D:\TrueNest\TrueNestPARSEGOLD\holdout_old.json",
)
OUTPUT = os.path.join(ROOT, "data", "street_district_learned.json")
WARD_OUTPUT = os.path.join(ROOT, "data", "street_ward_learned.json")
COUNTS_OUTPUT = os.path.join(ROOT, "data", "street_district_counts.json")


def _fold_d(value):
    """GEOLITE: unicodedata NFD leaves the Vietnamese "đ" as is, and address_norm of the source already dropped
    it ("tran hung ao"); fold it to "d" before any other step."""
    return str(value or "").replace("đ", "d").replace("Đ", "D")


def _norm_text(value):
    value = unicodedata.normalize("NFD", str(value or "")).lower()
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", value).strip()


def _district(value):
    folded = _norm_text(value)
    for district in locations.OLD_DISTRICTS:
        if _norm_text(district) == folded or _norm_text(district) in folded:
            return district
    return None


def _street_key(value):
    """Use the same accent-free, punctuation-free key as listing_ai lookup."""
    text = _norm_text(value)
    text = re.sub(r"[^a-z0-9/.-]+", " ", text).strip()
    text = re.sub(r"^(?:uong|duong|street|st|kiet|hem|alley)\s+", "", text)
    text = re.sub(r"^\d+(?:\s*[/.-]\s*\d+)*\s+", "", text)
    key = locations._strip_road_prefix(text)
    if len(key) < 3 or not re.search(r"[a-z]", key):
        return None
    return key


def _nhatot_street_key(address_norm):
    text = _norm_text(address_norm)
    before = text.split(" phuong ", 1)[0].split(" xa ", 1)[0]
    return _street_key(re.sub(r"^(?:uong|duong)\s+", "", before))


def _restore_d(street, display_name):
    """GEOLITE: street_norm lost its "đ"; take the key from the first segment of display_name when it differs
    from the stored key only by restored "d"s."""
    if not street:
        return street
    first = _street_key(_fold_d(str(display_name or "").split(",", 1)[0]))
    if (first and first != street and len(first) > len(street)
            and first.replace("d", "") == street.replace("d", "")):
        return first
    return street


def _ward_from_display(display_name):
    match = re.search(r"\b(?:phuong|xa)\s+([^,]+)", _norm_text(display_name))
    if not match:
        return None
    wanted = match.group(1).strip()
    for entry in locations._load().get("unit_map", {}).values():
        if _norm_text(entry.get("new_unit")) == wanted:
            return entry["new_unit"]
    return None


def _old_address_ward(address_norm):
    text = _norm_text(address_norm)
    match = re.search(r"\bphuong\s+(.+?)\s+quan\s+", text)
    if not match:
        return None
    wanted = match.group(1).strip()
    matches = []
    for entry in locations._load().get("unit_map", {}).values():
        for old in entry.get("old_units", []):
            if old.get("part") == "toàn bộ" and _norm_text(old.get("name")) == wanted:
                matches.append(entry["new_unit"])
    return matches[0] if len(set(matches)) == 1 else None


def _holdout_texts():
    result = set()
    for path in HOLDOUTS:
        with open(path, encoding="utf-8") as fh:
            rows = json.load(fh)
        for row in rows:
            if isinstance(row, dict):
                result.add(_norm_text(row.get("text")))
    return result


def _is_holdout(text, holdouts):
    norm = _norm_text(text)
    return bool(norm and norm in holdouts)


def _add(counts, street, district):
    if street and district:
        counts[street][district] += 1


def build():
    holdouts = _holdout_texts()
    counts = defaultdict(Counter)
    all_counts = defaultdict(Counter)
    ward_counts = defaultdict(Counter)
    skipped = 0

    with sqlite3.connect("file:" + NHATOT_DB + "?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT address_norm, district_norm, normalized_json "
            "FROM normalized_observations WHERE address_norm IS NOT NULL "
            "AND district_norm IS NOT NULL"
        )
        for address_norm, district_norm, normalized_json in rows:
            try:
                obj = json.loads(normalized_json)
            except (TypeError, ValueError):
                obj = {}
            text = obj.get("text") or address_norm
            if _is_holdout(text, holdouts):
                skipped += 1
                continue
            # GEOLITE: the accented address keeps the "đ" that address_norm lost.
            street = _nhatot_street_key(_fold_d(obj.get("address") or address_norm))
            district = _district(district_norm)
            ward = _old_address_ward(address_norm)
            _add(counts, street, district)
            _add(all_counts, street, district)
            _add(ward_counts, street, ward)

    with sqlite3.connect("file:" + RENTAL_DB + "?mode=ro", uri=True) as db:
        rows = db.execute("SELECT street_norm, display_name FROM street_geo WHERE ok=1")
        for street_norm, display_name in rows:
            street = _street_key(street_norm)
            street = _restore_d(street, display_name)
            ward = _ward_from_display(display_name)
            _add(ward_counts, street, ward)

    learned = {}
    for street, district_counts in counts.items():
        total = sum(district_counts.values())
        district, count = district_counts.most_common(1)[0]
        ratio = count / total
        if total >= 3 and ratio >= 0.90:
            learned[street] = {"district": district, "count": total, "ratio": round(ratio, 4)}
    learned_wards = {}
    for street, ward_counter in ward_counts.items():
        total = sum(ward_counter.values())
        ward, count = ward_counter.most_common(1)[0]
        if total >= 3 and count / total >= 0.90:
            learned_wards[street] = {"ward": ward, "count": total,
                                     "ratio": round(count / total, 4)}

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(learned.items())), fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(WARD_OUTPUT, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(learned_wards.items())), fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(COUNTS_OUTPUT, "w", encoding="utf-8") as fh:
        json.dump({street: dict(sorted(counter.items()))
                   for street, counter in sorted(all_counts.items())},
                  fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("learned_streets=" + str(len(learned)))
    print("holdout_skipped=" + str(skipped))
    print("output=" + OUTPUT)
    print("learned_wards=" + str(len(learned_wards)))
    print("counted_streets=" + str(len(all_counts)))
    print("counts_output=" + COUNTS_OUTPUT)
    return learned


if __name__ == "__main__":
    build()

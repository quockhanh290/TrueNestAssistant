"""Compare the legacy street/district table with read-only nhatot evidence."""
import json
import re
import sqlite3
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(r"D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db")
OUTPUT_PATH = ROOT / "data" / "street_district_conflicts.json"


def norm(value):
    value = unicodedata.normalize("NFD", value or "")
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return value.replace("đ", "d").replace("Đ", "D").lower()


def street_key(value):
    return re.sub(r"^(duong|street|st)\s+", "", norm(value)).strip()


def legacy_streets():
    catalog = json.loads((ROOT / "data" / "locations.json").read_text(encoding="utf-8"))
    values = {}
    for district in catalog.get("districts", []):
        name = district.get("name")
        for area in district.get("areas", []):
            for street in area.get("streets", []):
                key = street_key(street)
                if key:
                    values.setdefault(key, set()).add(name)
    return {key: next(iter(names)) for key, names in values.items()
            if len(names) == 1}


def main():
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as db:
        rows = [row[0] for row in db.execute(
            "SELECT address_norm FROM normalized_observations "
            "WHERE address_norm IS NOT NULL")]
    conflicts = {}
    for key, catalog_district in legacy_streets().items():
        addresses = [address for address in rows if re.search(
            r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", address)]
        districts = []
        for address in addresses:
            match = re.search(r"\bquan\s+(.+?)\s+a nang\b", address)
            if match:
                districts.append(match.group(1).strip())
        counts = Counter(districts)
        n = sum(counts.values())
        expected = norm(catalog_district)
        if n >= 3 and counts[expected] / n < 0.60:
            conflicts[key] = {
                "catalog_district": catalog_district,
                "n": n,
                "district_counts": dict(counts),
                "catalog_share": counts[expected] / n,
            }
    OUTPUT_PATH.write_text(json.dumps(conflicts, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(f"wrote {len(conflicts)} conflicts to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

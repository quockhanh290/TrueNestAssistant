"""Report legacy studio client rows that a future migration would normalize.

This script is deliberately read-only.  It has no apply flag and refuses the
production filename; run it against a copied or explicitly approved temp DB.
"""
import argparse
import json
import os
import sqlite3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sqlite_path")
    args = parser.parse_args()
    if os.path.basename(args.sqlite_path).lower() == "broker_bot.db":
        parser.error("refusing broker_bot.db; use a copy")
    uri = "file:" + os.path.abspath(args.sqlite_path) + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, bedrooms, property_type, accepted_bedrooms"
            " FROM clients"
            " WHERE id NOT LIKE 'renter-client:%'"
            "   AND bedrooms = 0 AND lower(coalesce(property_type, '')) = 'studio'"
            "   AND (accepted_bedrooms IS NULL OR accepted_bedrooms IN ('', '[]'))"
            "   AND status NOT IN ('rented', 'cancelled')"
        ).fetchall()
        shape_rows = conn.execute(
            "SELECT property_type, bedrooms, COUNT(*) AS n FROM clients"
            " WHERE id NOT LIKE 'renter-client:%'"
            "   AND status NOT IN ('rented', 'cancelled')"
            "   AND ((lower(coalesce(property_type, '')) = 'studio'"
            "         AND (bedrooms IN (0, 1, 2, 3, 4) OR bedrooms IS NULL))"
            "        OR (bedrooms = 0 AND trim(coalesce(property_type, '')) = ''))"
            " GROUP BY property_type, bedrooms"
        ).fetchall()
    other_shapes = {
        "studio_type_bedrooms_0": 0,
        "studio_type_bedrooms_1": 0,
        "studio_type_bedrooms_2": 0,
        "studio_type_bedrooms_3": 0,
        "studio_type_bedrooms_4": 0,
        "studio_type_bedrooms_empty": 0,
        "bedrooms_0_without_type": 0,
    }
    for row in shape_rows:
        ptype = (row["property_type"] or "").strip().lower()
        bedrooms = row["bedrooms"]
        if ptype == "studio":
            key = ("studio_type_bedrooms_empty" if bedrooms is None
                   else f"studio_type_bedrooms_{int(bedrooms)}")
            if key in other_shapes:
                other_shapes[key] += row["n"]
        elif bedrooms == 0:
            other_shapes["bedrooms_0_without_type"] += row["n"]
    print(json.dumps({
        "would_convert": len(rows),
        "legacy_shapes": other_shapes,
        "target_form": {"bedrooms": 0, "property_type": "studio",
                        "accepted_bedrooms": ["studio"]},
        "apply": False,
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

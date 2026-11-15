"""Optional WARD1 corpus regression gate; no database writes."""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from geo import locations

CORPUS = "D:/RentInDanang/rental-leads/rental.db"


def main():
    if not os.path.exists(CORPUS):
        print("SKIP: proxy corpus is absent")
        return 0
    conn = sqlite3.connect("file:" + CORPUS + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT district_std, full_text FROM listings WHERE district_source='explicit'").fetchall()
    wrong = none = 0
    for row in rows:
        ward = locations.find_ward(row["full_text"] or "")
        if not ward:
            none += 1
            continue
        old = locations.old_districts_for_ward(ward)
        if not any(locations._norm(d) == locations._norm(row["district_std"]) for d in old):
            wrong += 1
    print("WARD1 corpus rows=%d wrong=%d none=%d" % (len(rows), wrong, none))
    assert len(rows) == 4008
    assert wrong <= 19
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""K0: measure the /kho stock on a READ-ONLY COPY of the real database (never opens the real file for writing).
usage: python .coord/kho/k0_measure.py <path to broker_bot.db>"""
import json
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from db import listing_rules, listings, public_stock as ps  # noqa: E402

src = sys.argv[1]
tmp = os.path.join(tempfile.mkdtemp(), "copy.db")
with closing(sqlite3.connect("file:%s?mode=ro" % src.replace("\\", "/"), uri=True)) as a, closing(sqlite3.connect(tmp)) as b:
    a.backup(b)
with closing(sqlite3.connect(tmp)) as conn:
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT l.* FROM tg_listings l JOIN brokers b ON b.user_id=l.broker_id WHERE b.user_id>0").fetchall()
items = [listings._listing_dict(r) for r in rows]
live = [x for x in items if x["status"] == ps.LIVE_STATUS]
q = [(listing_rules.listing_quality(x), x) for x in live]
over = [x for s, x in q if s > ps.QUALITY_MIN]
full = [x for x in over if not listing_rules.critical_missing_fields(x, allow_legacy_pet_friendly=True)]
strict = [x for x in over if not listing_rules.critical_missing_fields(x)]
stock = ps.public_stock(tmp)
print("tong tin (MG that):", len(items), "| theo trang thai:", dict(Counter(x["status"] for x in items)))
print("dang song (submitted):", len(live), "| so MG co tin dang song:", len({x["broker_id"] for x in live}))
print("diem > 65:", len(over), "| + du 12 truong:", len(full), "| (neu khong cho pet_friendly cu):", len(strict))
print("so muc /kho (sau gom cung can):", len(stock), "| muc co >=2 ban:", sum(1 for e in stock if e["copies"] > 1),
      "| so MG lien he khac nhau:", len({e["broker"]["name"] for e in stock}))
miss = Counter()
for s, x in q:
    if s > ps.QUALITY_MIN:
        miss.update(listing_rules.critical_missing_fields(x, allow_legacy_pet_friendly=True))
print("truong thieu nhieu nhat trong nhom diem >65:", dict(miss.most_common(5)))
# self-checks
assert len(stock) <= len(full) <= len(over) <= len(live) <= len(items)
assert sum(e["copies"] for e in stock) == len(full) - 0 or sum(e["copies"] for e in stock) <= len(full)
print("self-check OK: stock <= du12 <= >65 <= song <= tong; copies khong vuot du12")

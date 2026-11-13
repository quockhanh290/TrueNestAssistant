"""Latency gate for R2b-2. Usage: python latency_r2b2.py <repo root>  (temp DB only)."""
import json, os, sqlite3, statistics, sys, tempfile, time
root = os.path.abspath(sys.argv[1])
tmp = tempfile.mkdtemp()
os.environ["BOT_DB_PATH"] = os.path.join(tmp, "lat.db")
os.environ.setdefault("BOT_TOKEN", "x")
sys.path.insert(0, root); sys.path.insert(0, os.path.join(root, "webapp"))
os.chdir(root)
import db
db.init_db()
import webapp.api as api
B = 7001
db.get_or_create_broker(B, "lat", "Lat")
lids = []
for i in range(40):
    lids.append(db.create_listing(B, status="submitted" if i % 4 else "rented", photo_file_ids=[f"p{i}"],
        raw_text=f"x{i}", parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "street": "Hà Bổng", "bedrooms": 2.0,
        "bathrooms": 2.0, "price_vnd": 9e6 + i * 1e5, "building_name": f"Alpha{i}", "area_m2": 60.0,
        "furnishing": "full", "primary_phone": "0911222333"}, missing_fields=[]))
for i in range(25):
    db.create_client(B, name=f"K{i}", phone="0901111111", urgency="normal", requirements_raw="2PN Sơn Trà",
        requirements={"bedrooms": 2.0, "district": "Sơn Trà", "max_price": 15e6})
c = sqlite3.connect(os.environ["BOT_DB_PATH"]); now = time.time()
for i in range(60):
    ids = [lids[(i + k) % 40] for k in range(1 + i % 3)]
    c.execute("INSERT INTO share_pages (token, broker_id, client_id, listing_ids, created_at, expires_at, view_count) VALUES (?,?,NULL,?,?,?,?)",
              (f"t{i}", B, json.dumps(ids), now, now + 86400, i % 5))
for i in range(12):
    c.execute("INSERT INTO viewings (id, broker_id, client_id, client_name, listing_id, listing_ids, scheduled_at, status, created_at, updated_at) VALUES (?,?,NULL,'K',?,?,?,?,?,?)",
              (f"v{i}", B, lids[i], "[]", now + 86400, "scheduled", now, now))
c.commit(); c.close()

def timed(fn, n=30, warm=5):
    for _ in range(warm): fn()
    ts = []
    for _ in range(n):
        t = time.perf_counter(); fn(); ts.append((time.perf_counter() - t) * 1000)
    return ts
def pct(ts, p):
    s = sorted(ts); return s[min(len(s) - 1, int(round(p * (len(s) - 1))))]
det = []
for lid in lids[:10]:
    det += timed(lambda: api.get_listing(B, lid))
lst = timed(lambda: api.get_listings(B, q="Alpha", status="active"))
print(json.dumps({"root": root, "listings": 40, "clients": 25, "pages": 60, "viewings": 12,
    "detail_p50": round(pct(det, .5), 1), "detail_p95": round(pct(det, .95), 1),
    "list_p50": round(pct(lst, .5), 1), "list_p95": round(pct(lst, .95), 1)}))

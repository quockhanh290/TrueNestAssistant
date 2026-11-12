"""PHOTOFIX2 do hien trang tren ban sao DB (chi doc sqlite, khong import app)."""
import json, sqlite3, sys, collections
path = sys.argv[1]
c = sqlite3.connect("file:" + path + "?mode=ro", uri=True); c.row_factory = sqlite3.Row
rows = [dict(r) for r in c.execute("select id,broker_id,status,photos,photo_urls,photo_file_ids,photo_hashes,photo_phashes from tg_listings")]
st = collections.Counter(); orphan_l = 0; orphan_k = 0; tgkeys = 0; live = 0
for r in rows:
    if r["status"] == "deleted": continue
    live += 1
    ents = json.loads(r["photos"] or "[]")
    urls = set()
    for e in ents:
        u = e.get("web_url")
        if not u: st["telegram_only"] += 1
        elif u.startswith("/media/"): st["local_media"] += 1
        elif u.startswith("http"): st["r2_http"] += 1
        else: st["other"] += 1
        if u: urls.add(u)
        if e.get("telegram_file_id"): urls.add("telegram:" + e["telegram_file_id"])
    keys = set(json.loads(r["photo_hashes"] or "{}")) | set(json.loads(r["photo_phashes"] or "{}"))
    tgkeys += sum(1 for k in keys if k.startswith("telegram:"))
    extra = {k for k in keys if k not in urls}
    if extra: orphan_l += 1; orphan_k += len(extra)
print("tin chua xoa", live, "trang thai anh", dict(st))
print("khoa hash telegram:", tgkeys, "| tin co hash khong thuoc anh hien tai", orphan_l, "so khoa", orphan_k)
for t in ("listing_duplicate_holds",):
    try:
        print(t, [tuple(x) for x in c.execute(f"select status,count(*) from {t} group by status")])
        print("hold mo tro toi tin da xoa/gop:", c.execute(f"select count(*) from {t} h join tg_listings l on l.id=h.listing_id where h.status='open' and l.status='deleted'").fetchone()[0])
    except Exception as e: print(t, e)
st = {r["id"]: r["status"] for r in rows}
op = [dict(x) for x in c.execute("select token,draft_id,old_ids,held_kind from listing_duplicate_holds where status='open'")]
dd = sum(1 for h in op if st.get(h["draft_id"]) == "deleted")
od_all = sum(1 for h in op if json.loads(h["old_ids"] or "[]") and all(st.get(o) == "deleted" for o in json.loads(h["old_ids"])))
od_any = sum(1 for h in op if any(st.get(o) == "deleted" for o in json.loads(h["old_ids"] or "[]")))
print("hold mo:", len(op), "| tin moi da xoa:", dd, "| moi tin cu da xoa:", od_all, "| co it nhat 1 tin cu da xoa:", od_any)
print("tin da xoa:", sum(1 for v in st.values() if v == "deleted"), "| tin co duplicate_of:", c.execute("select count(*) from tg_listings where duplicate_of is not null and duplicate_of!=''").fetchone()[0])

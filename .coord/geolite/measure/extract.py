import json, sqlite3, sys
sys.path.insert(0,"D:/TrueNest/TrueNestGEOLITE"); sys.path.insert(0,"D:/TrueNest/TrueNestGEOLITE/scripts")
import locations, build_street_district as B
out=[]
with sqlite3.connect("file:"+B.NHATOT_DB+"?mode=ro",uri=True) as db:
    for a,d,nj in db.execute("select address_norm,district_norm,normalized_json from normalized_observations where address_norm is not null and district_norm is not null"):
        try: o=json.loads(nj)
        except Exception: o={}
        dist=B._district(d)
        if not dist: continue
        body=((o.get("title") or "")+"\n"+(o.get("description") or "")).strip()
        if len(body)<20: continue
        out.append({"t":body,"d":dist,"street":B._nhatot_street_key(a)})
json.dump(out,open("posts.json","w",encoding="utf-8"),ensure_ascii=False)
print(len(out))

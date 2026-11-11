import json, sys, os
root=sys.argv[1]; os.chdir(root); sys.path.insert(0,root)
import parser as P
posts=json.load(open("C:/tmp/geolite/audit/posts.json",encoding="utf-8"))
res=[]
for p in posts:
    try:
        r=P.parse_listing(p["t"]); d=(r.get("fields") or {}).get("district")
        if isinstance(d,dict): d=d.get("value")
    except Exception as e: d="ERR"
    res.append(d)
json.dump(res,open("C:/tmp/geolite/audit/"+sys.argv[2],"w",encoding="utf-8"),ensure_ascii=False)
print(sum(1 for r in res if r),len(res))

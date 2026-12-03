import json,re,unicodedata,collections,sys
sys.argv=["x"]; 
exec(open("score.py",encoding="utf8").read().replace("\nmain()\n","\n"))
def fold(s): return "".join(c for c in unicodedata.normalize("NFD",s.lower()) if unicodedata.category(c)!="Mn").replace("đ","d")
PT=re.compile(r"căn hộ|can ho|apartment|квартир|公寓|아파트|chung cư",re.I)
BR=re.compile(r"studio|студ|单间|开间|원룸|스튜디오",re.I)
for t in ("new","old"):
    recs=[json.loads(l) for l in open(f"out_{t}.jsonl",encoding="utf8")]
    c=collections.Counter(); rows=[]
    for r in recs:
        h=H[r["id"]]; got=norm(r["final"]); exp=expect_norm(h); amb=amb_norm(h); tx=h["text"]
        for f in ("property_type","districts","bedrooms"):
            if f in exp or f not in got or f in amb: continue
            if f=="property_type": a=bool(PT.search(tx))
            elif f=="bedrooms": a=bool(BR.search(tx)) 
            else: a=any(fold(d) in fold(tx) for d in got[f]) or (got[f]==["Hội An"] and "hoi an" in fold(tx))
            c[(f,"a" if a else "b")]+=1
            if not a: rows.append((r["id"],f))
    print(t,dict(c)); print(" b:",rows)

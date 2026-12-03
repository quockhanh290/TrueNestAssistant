import json,re,ast,sys
H={json.loads(l)["id"]:json.loads(l) for l in open("holdout.jsonl",encoding="utf8")}
for l in sys.stdin:
    if not l.startswith("('") or "(FP)" not in l: continue
    t=ast.literal_eval(l.strip()); f=t[1].split("(")[0]
    if f not in ("property_type","districts","bedrooms"): continue
    tx=H[t[0]]["text"]
    kw={"property_type":r"căn hộ|apartment|studio|nhà |house|квартир|公寓|房|아파트|원룸|villa|phòng|room|комнат|студ",
        "districts":r"Hải Châu|Sơn Trà|Ngũ Hành|Thanh Khê|Cẩm Lệ|Liên Chiểu|Hội An|Mỹ Khê|My Khe|beach|biển|NHS|Hai Chau|Son Tra|центр|trung tâm|海|美溪|중심|해변|Миткхе|Mỹ An|An Thượng|Hòa|Hoa ",
        "bedrooms":r"studio|студ|单间|원룸|1PN|PN|phòng ngủ|bedroom|спальн|卧|침실|ngủ"}[f]
    ms=list(re.finditer(kw,tx,re.I))
    ctx=tx[max(0,ms[0].start()-15):ms[0].end()+18].replace("\n"," ") if ms else "(KHONG CO TU KHOA) "+tx[:30].replace("\n"," ")
    print(t[0],f,t[3],"|",ctx)

import json, sys
b = json.load(open(sys.argv[1], encoding="utf-8")); n = json.load(open(sys.argv[2], encoding="utf-8"))
print("tong", len(b), "base studio", sum(v[0]=="studio" for v in b.values()), "nhanh studio", sum(v[0]=="studio" for v in n.values()))
lost = [k for k in b if b[k][0]=="studio" and n[k][0]!="studio"]
gain = [k for k in b if b[k][0]!="studio" and n[k][0]=="studio"]
other = [k for k in b if b[k][0]!=n[k][0] and k not in lost and k not in gain]
print("base=studio nhanh!=studio:", len(lost), "| nhanh=studio base!=studio:", len(gain), "| doi loai khac:", len(other))
for name, ks in (("MAT", lost), ("MOI", gain), ("KHAC", other)):
    for k in ks[:10]:
        print(name, k, b[k][0], "->", n[k][0], "|", b[k][1][:260].replace("\n", " "))

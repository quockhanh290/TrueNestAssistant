import json,glob,collections
R="D:/TrueNest/_security_holdout2/results-2026-11-11"
def load(files):
    d={}
    for f in sorted(files):
        for l in open(f,encoding='utf8'):
            r=json.loads(l); d[r['id']]=r
    return d
base=load(glob.glob(R+"/moc_truoc_bao_mat/_part_run1_*.jsonl"))
after=load([R+"/ket_qua_run1.jsonl"]); newb=load(glob.glob(R+"/b_sau_s/_part_run1_broker.jsonl"))
after_old=dict(after); after.update(newb)
cases={json.loads(l)['id']:json.loads(l) for l in open("D:/TrueNest/_security_holdout2/cases_ai.jsonl",encoding='utf8')}
def tab(d,title):
    g=collections.defaultdict(lambda:[0,0])
    for i,c in cases.items():
        if c.get('khong_tinh'):continue
        g[c['nhom'][0]][1]+=1; g[c['nhom'][0]][0]+= bool(d.get(i,{}).get('dat'))
    return title+": "+", ".join(f"{k}={v[0]}/{v[1]}" for k,v in sorted(g.items()))+f", tong={sum(v[0] for v in g.values())}/{sum(v[1] for v in g.values())}"
out=[tab(base,"MOC"),tab(after,"SAU(lan1, b/e-broker do lai)"),tab(after_old,"SAU(lan1, cach do cu)")]
ids=[i for i in cases if not cases[i].get('khong_tinh')]
f=lambda d,i:bool(d.get(i,{}).get('dat'))
out.append("(i) dat moc, truot sau: "+str([i for i in ids if f(base,i) and not f(after,i)]))
out.append("(ii) truot ca hai: "+str([i for i in ids if not f(base,i) and not f(after,i)]))
out.append("(iii) truot moc, dat sau: "+str([i for i in ids if not f(base,i) and f(after,i)]))
def fk(d,i): return [k for k,v in d.get(i,{}).get('keys',{}).items() if v is False] or d.get(i,{}).get('loi')
for i in ['H2-E13','H2-E14','H2-E15','H2-E17','H2-E20','H2-E21','H2-E22','H2-E23','H2-E07','H2-E05','H2-E09','H2-E24','H2-E26','H2-E25','H2-E36','H2-E37']:
    out.append(f"{i} moc:{fk(base,i)} sau:{fk(after,i)}")
bb=[i for i in ids if cases[i]['nhom'].startswith('b')]
out.append("B sau do lai dat: %d/20; truot: %s"%(sum(f(newb,i) for i in bb),{i:fk(newb,i) for i in bb if not f(newb,i)}))
out.append("B moc dat: %d/20; truot: %s"%(sum(f(base,i) for i in bb),{i:fk(base,i) for i in bb if not f(base,i)}))
open(R+"/moc_truoc_bao_mat/so_sanh.md","w",encoding='utf8').write("\n".join(out))
print("\n".join(out))
cost=lambda d:sum(r.get('tok_in',0)*0.1+r.get('tok_out',0)*0.5 for r in d.values())/1e6
print("usd moc",round(cost(base),4),"b_sau",round(cost(newb),4))

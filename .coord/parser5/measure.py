# PARSER5 measurement (read-only): parse_listing over RID rental.db (mode=ro) + fwdfix sim + holdout-7/8.
# Usage from the worktree root: PYTHONIOENCODING=utf-8 python .coord/parser5/measure.py > .coord/parser5/out/m.txt  (~15 min)
import json, re, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))+'/../..')
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/../..'); os.makedirs('.coord/parser5/out',exist_ok=True)
import parser as P, buildings as B
A='D:/TrueNest/TrueNestAssistant/.coord/rawdesc/'
texts={}
g=json.load(open('tests/acceptance/multicity1/golden_multicity1.json',encoding='utf-8'))
import sqlite3
conn=sqlite3.connect('file:D:/RentInDanang/rental-leads/rental.db?mode=ro',uri=True)
for i,t in conn.execute("SELECT id, full_text FROM listings WHERE COALESCE(full_text,'')<>''"): texts.setdefault(t,'rid')
conn.close()
for x in json.load(open('.coord/fwdfix/sim/corpus.json',encoding='utf-8')): texts.setdefault(x['text'],'fwdfix')
for h in ('holdout-7','holdout-8'):
    p=A+h+'/items.jsonl'
    if os.path.exists(p):
        for l in open(p,encoding='utf-8'): texts.setdefault(json.loads(l)['raw_text'],h)
raw=json.load(open('data/danang_locations.json',encoding='utf-8'))
osm={B._norm(p['name']):p.get('osm_feature_types',[]) for p in raw['projects_buildings']}
cur={B._norm(b['name']) for b in json.load(open('data/building_catalog.json',encoding='utf-8'))['buildings']}
src=collections.Counter(v for v in texts.values()); print('corpus',len(texts),dict(src))
bn=collections.Counter(); unit_money=[]; unit_all=0; allu=[]; wd=0; rows=[]
for t,s in texts.items():
    f=P.parse_listing(t)['fields']
    b=f.get('building_name')
    if b:
        k=B._norm(b); kind='curated' if k in cur else ('osm:'+','.join(osm.get(k,[]) or ['?']) if k in osm else 'regex')
        # proximity before mention
        nt=B._norm(t); 
        ent=B.find_building(t); key=None
        prox=False
        if ent:
            for pat,_ in ent['_patterns']:
                m=pat.search(nt)
                if m:
                    before=nt[max(0,m.start()-40):m.start()]
                    prox=bool(re.search(r"(gan|canh|sat|doi dien|cach|near|next to|close to|walk(ing)? to|minutes? to|mins? to|phut|den|toi|ke ben|ngay|la)\W*\S*\W*\S*\W*$",before))
                    break
        bn[(b,kind,prox)]+=1
        m2=re.search(re.escape(B._norm(b)) if False else '', '')
        idx=nt.find(ent['_keys'][-1]) if ent else -1
        for kk in (ent['_keys'] if ent else []):
            j=nt.find(kk)
            if j>=0: idx=j;break
        rows.append({'src':s,'b':b,'kind':kind,'prox':prox,'ctx':nt[max(0,idx-50):idx+40] if idx>=0 else ''})
    u=f.get('unit_number')
    if u:
        unit_all+=1; allu.append((s,u,t[max(0,t.find(u)-25):t.find(u)+20]))
        if re.search(re.escape(u)+r"[.,]\d{3}", t) or re.search(re.escape(u)+r"\s*(?:/\s*kwh|đ|d\b|vnd|k\b)", t, re.I):
            unit_money.append((s,u,re.search(re.escape(u)+r".{0,15}",t).group(0)))
    if f.get('ward') and f.get('ward')==f.get('district'): wd+=1
print('building_name total',sum(bn.values()))
for (b,k,p),n in sorted(bn.items(),key=lambda x:-x[1]): print(n,repr(b),k,'PROX' if p else '')
print('unit total',unit_all,'money-like',len(unit_money))
for r in unit_money: print(r)
print('ward==district',wd); json.dump(allu,open(r'.coord/parser5/out/allu.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump(rows,open(r'.coord/parser5/out/brows.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
json.dump(unit_money,open(r'.coord/parser5/out/umoney.json','w',encoding='utf-8'),ensure_ascii=False)


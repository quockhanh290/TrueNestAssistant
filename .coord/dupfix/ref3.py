import sys, json, collections
sys.path.insert(0, r'D:/TrueNest/TrueNestDUPFIX')
import os; os.environ['BOT_DB_PATH']=r'C:/nonexistent.db'
from db import listings as L
F=json.load(open(r'D:/TrueNest/TrueNestDUPFIX/tests/acceptance/dupfix/fixture_rid302.json',encoding='utf-8'))
rows=F['listings']; idx={r['id']:i for i,r in enumerate(rows)}
pc=lambda h: bin(int(h,16)).count('1')
allh=[pc(h) for r in rows for p in r['photos'] for h in p if h]
print('hashes',len(allh),'popcount<=8',sum(1 for x in allh if x<=8),'>=56',sum(1 for x in allh if x>=56),'min',min(allh),'max',max(allh))
def near(a,b): return (int(a,16)^int(b,16)).bit_count()<=5
def hashes(r): return [h for p in r['photos'] for h in p if h]
# listing-level near index: for each listing i, photo j -> set of listing idx having a near hash
photo_near={}
flat=[(i,j,h) for i,r in enumerate(rows) for j,p in enumerate(r['photos']) for h in p if h]
for i,j,h in flat:
    s=photo_near.setdefault((i,j),set())
for a in range(len(flat)):
    i,j,h=flat[a]; x=int(h,16)
    for b in range(a+1,len(flat)):
        i2,j2,h2=flat[b]
        if i2!=i and (x^int(h2,16)).bit_count()<=5:
            photo_near[(i,j)].add(i2); photo_near[(i2,j2)].add(i)
def common(i,j,upto,k):  # photo j of listing i in >=k listings among rows[:upto+1] (incl itself)
    return 1+sum(1 for x in photo_near[(i,j)] if x<=upto) >= k
def street_same(a,b):
    return bool(L._street_key(a) and L._street_key(b) and not L._streets_differ(a,b))
BRDIFF=True
def _br_differ(a,b):
    x,y=a.get('bedrooms'),b.get('bedrooms')
    try: return x is not None and y is not None and float(x)!=float(y)
    except (TypeError,ValueError): return False
def rule(i,k=3,mode='new'):
    new=rows[i]; olds=range(i)
    best=None;bc=0
    for o in reversed(olds):
        cnt=0
        for j,p in enumerate(new['photos']):
            if mode=='new' and common(i,j,i,k): continue
            # does old o have a near photo that is not common?
            hit=False
            for jj,pp in enumerate(rows[o]['photos']):
                if mode=='new' and common(o,jj,i,k): continue
                if any(a and b and near(a,b) for a in p for b in pp): hit=True;break
            cnt+=hit
        if not cnt: continue
        if BRDIFF and _br_differ(new['fields'], rows[o]['fields']): continue
        if cnt==1 and len(new['photos'])>1 and L._fields_contradict(new['fields'], rows[o]['fields']): continue
        if cnt>bc: best,bc=o,cnt
    if best is not None: return [rows[best]['id']]
    out=[]
    for o in reversed(olds):
        if mode=='new' and hashes(new) and hashes(rows[o]): continue
        p,op=new['fields'],rows[o]['fields']
        br,obr,pr,opr=p.get('bedrooms'),op.get('bedrooms'),p.get('price_vnd'),op.get('price_vnd')
        if br is None or obr is None or float(br)!=float(obr): continue
        if not pr or not opr or abs(pr-opr)/opr>0.10: continue
        b=(p.get('building_name') or '').lower(); ob=(op.get('building_name') or '').lower()
        if not ((b and b==ob) or street_same(p.get('street'), op.get('street'))): continue
        out.append(rows[o]['id'])
    return out[:3]
pairs2=[]
for i in range(len(rows)):
    for o in range(i):
        n=sum(1 for p in rows[i]['photos'] if any(a and b and near(a,b) for a in p for pp in rows[o]['photos'] for b in pp))
        if n>=2: pairs2.append((i,o,n))
print('pairs>=2',len(pairs2))
for k in (4,):
    res=collections.Counter(); bad=[]
    for pr in F['pairs']:
        ids=rule(idx[pr['new']],k)
        res[(pr['asked_by'],pr['label'],'asked_old' if pr['old'] in ids else ('asked_other' if ids else 'not'))]+=1
        if pr['label']=='same' and pr['old'] not in ids: bad.append((pr['new'],pr['old'],ids))
    kept=[(i,o,n) for i,o,n in pairs2 if rows[o]['id'] in rule(i,k)]
    miss=[(rows[i]['id'],rows[o]['id'],n,rule(i,k)) for i,o,n in pairs2 if rows[o]['id'] not in rule(i,k)]
    print('k',k, sorted(res.items())); print('   wrong', [(pr['new'],pr['old']) for pr in F['pairs'] if pr['label']!='same' and pr['old'] in rule(idx[pr['new']],k)]); print('   same-miss',bad); print('   >=2 kept',len(kept),'miss',miss)

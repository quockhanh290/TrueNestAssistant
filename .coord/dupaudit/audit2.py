import os, sys, json, collections
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
os.environ['BOT_DB_PATH']=S+'/db/copy.db'
sys.path.insert(0, r'D:/TrueNest/TrueNestAssistant')
exec(open(S+'/scripts/audit.py',encoding='utf-8').read().split("holds=[dict(h)")[0])
def fields_ok(new, old):
    p, op = new['p'], old['p']
    br, obr = p.get('bedrooms'), op.get('bedrooms'); pr, opr = p.get('price_vnd'), op.get('price_vnd')
    if br is not None and obr is not None and float(br)!=float(obr): return 'br'
    if pr and opr and abs(float(pr)-float(opr))/float(opr)>0.10: return 'price'
    b=(p.get('building_name') or '').strip().lower(); ob=(op.get('building_name') or '').strip().lower()
    d=(p.get('district') or '').strip().lower(); od=(op.get('district') or '').strip().lower()
    if not ((b and ob and b==ob) or (d and od and d==od)): return 'loc'
    if not (b and ob and b==ob) and L._streets_differ(p.get('street'), L._old_parsed({'parsed':op,'raw_text':old['raw_text']}).get('street')): return 'street'
    if br is None and not pr: return 'empty'
    st_new = bool(L._street_key(p.get('street'))); st_old=bool(L._street_key(L._old_parsed({'parsed':op,'raw_text':old['raw_text']}).get('street')))
    return 'OK' + ('' if st_new and st_old else '-nostreet')
holds=[dict(h) for h in c.execute("select * from listing_duplicate_holds where held_kind='listing'")]
res=collections.Counter(); flagged=set(); firstpairs=[]
for h in holds:
    new=by.get(h['draft_id']); olds=json.loads(h['old_ids'])
    for k,oid in enumerate(olds):
        old=by.get(oid)
        if not new or not old: res['missing']+=1; continue
        flagged.add(frozenset((new['id'],oid)))
        n,common,cross,mind=shared(new,old)
        tag = 'photo' if n else ('text' if _normal_intake_text(new['raw_text'])==_normal_intake_text(old['raw_text']) else 'fields:'+fields_ok(new,old))
        older = old['created_at'] < new['created_at']
        res[(k==0, tag, older)]+=1
        if k==0: firstpairs.append((tag,new,old,n,common))
for k,v in sorted(res.items(), key=str): print(k,v)
# reverse: same-broker pairs with >=2 shared photos (any), and >=2 non-common
rs=[r for r in rows if r['broker_id']==9119079238]
cand=collections.Counter(); miss=[]
for i,a in enumerate(rs):
    for b in rs[i+1:]:
        n,common,cross,mind=shared(a,b)
        if n>=1:
            key=('>=2' if n>=2 else '1', 'flag' if frozenset((a['id'],b['id'])) in flagged else 'noflag')
            cand[key]+=1
            if n>=2 and key[1]=='noflag': miss.append((a,b,n,common))
print('reverse',cand)
# are missed ones linked transitively? group components of flagged
import itertools
parent={}
def f(x):
    parent.setdefault(x,x)
    while parent[x]!=x: x=parent[x]
    return x
for p in flagged:
    a,b=tuple(p); parent[f(a)]=f(b)
trans=sum(1 for a,b,n,cm in miss if f(a['id'])==f(b['id']))
print('missed >=2', len(miss), 'of which same flagged component', trans)
noq=[(a,b,n,cm) for a,b,n,cm in miss if f(a['id'])!=f(b['id'])]
for a,b,n,cm in noq[:8]:
    print(n,cm, brief(a)['price'],brief(a)['br'],brief(a)['dist'],brief(a)['street'],'|',brief(b)['price'],brief(b)['br'],brief(b)['dist'],brief(b)['street'], a['created_at']<b['created_at'])
    print('   ',a['raw_text'][:70].replace('\n',' '),'||',b['raw_text'][:70].replace('\n',' '))
# text-identical pairs
tx=collections.Counter(_normal_intake_text(r['raw_text']) for r in rs)
print('identical text groups', sum(1 for v in tx.values() if v>1))
# zero/degenerate hashes
deg=sum(1 for r in rs for h in r['dh'].values() if bin(int(h,16)).count('1') in range(0,6) or bin(int(h,16)).count('1')>58)
print('degenerate dhash', deg, 'total dhash', sum(len(r['dh']) for r in rs))

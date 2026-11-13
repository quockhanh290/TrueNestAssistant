import os, sys, json, re, sqlite3, collections
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
os.environ['BOT_DB_PATH']=S+'/db/copy.db'
sys.path.insert(0, r'D:/TrueNest/TrueNestAssistant')
import config; assert config.DB_PATH.endswith('copy.db'), config.DB_PATH
from db import listings as L
from db.paste_drafts import _normal_intake_text
c=sqlite3.connect(S+'/db/copy.db'); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from tg_listings where status!='deleted'")]
for r in rows:
    r['p']=json.loads(r['parsed'] or '{}')
    r['dh']=json.loads(r['photo_hashes'] or '{}'); r['ph']=json.loads(r['photo_phashes'] or '{}')
    r['phones']=set(re.sub(r'\D','',m) for m in re.findall(r'(?:\+?84|0)[\d .\-]{8,13}\d', r['raw_text'] or ''))
    r['phones']={p[-9:] for p in r['phones'] if len(p)>=9}
by={r['id']:r for r in rows}
# photo frequency: per dhash how many listings have a near hash
allh=[(r['id'],h) for r in rows for h in r['dh'].values()]
def ham(a,b): return L._hamming_hex(a,b)
freq={}
for lid,h in allh:
    if h in freq: continue
    freq[h]=len({l2 for l2,h2 in allh if ham(h,h2)<=5})
def groups(r):
    g=[]
    for u in set(r['dh'])|set(r['ph']):
        g.append([x for x in (r['dh'].get(u), r['ph'].get(u)) if x])
    return g
def shared(a,b):
    """photos of a matching any stored hash of b (same as code, cross type)"""
    stored=list(b['dh'].values())+list(b['ph'].values())
    n=0; common=0; cross=0; mind=64
    for u in set(a['dh'])|set(a['ph']):
        best=64; same_type=64
        for x in (a['dh'].get(u), a['ph'].get(u)):
            if not x: continue
            for y in stored: best=min(best,ham(x,y))
        if a['dh'].get(u):
            for y in b['dh'].values(): same_type=min(same_type,ham(a['dh'][u],y))
        if a['ph'].get(u):
            for y in b['ph'].values(): same_type=min(same_type,ham(a['ph'][u],y))
        if best<=5:
            n+=1; mind=min(mind,best)
            if same_type>5: cross+=1
            dh=a['dh'].get(u)
            if dh and freq.get(dh,1)>=3: common+=1
    return n, common, cross, mind
def why(new, old):
    n,common,cross,mind=shared(new,old)
    if n:
        return 'photo', (n,common,cross,mind)
    t=_normal_intake_text(new['raw_text'])
    if t and t==_normal_intake_text(old['raw_text']): return 'text', None
    return 'fields', None
def brief(r):
    p=r['p']
    return dict(id=r['id'], price=p.get('price_vnd'), br=p.get('bedrooms'), area=p.get('area_m2'), dist=p.get('district'),
                street=p.get('street'), bld=p.get('building_name'), type=p.get('property_type'), nph=len(r['dh']),
                phones=sorted(r['phones']), text=(r['raw_text'] or '')[:110].replace('\n',' '))
holds=[dict(h) for h in c.execute("select * from listing_duplicate_holds where held_kind='listing'")]
out=[]
for h in holds:
    new=by.get(h['draft_id'])
    for oid in json.loads(h['old_ids']):
        old=by.get(oid)
        if not new or not old: out.append(dict(hold=h['token'],missing=True)); continue
        kind,info=why(new,old)
        out.append(dict(hold=h['token'],status=h['status'],nold=len(json.loads(h['old_ids'])),kind=kind,info=info,
            samephone=bool(new['phones']&old['phones']), new=brief(new), old=brief(old),
            sametext=_normal_intake_text(new['raw_text'])==_normal_intake_text(old['raw_text'])))
json.dump(out, open(S+'/pairs.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('holds',len(holds),'pairs',len(out))
print(collections.Counter((o.get('kind'),o.get('nold')) for o in out))
print('first-old kind', collections.Counter(o['kind'] for o in out if o.get('new') and json.loads([h for h in holds if h['token']==o['hold']][0]['old_ids'])[0]==o['old']['id']))
print('photo common/cross', collections.Counter((o['info'][0],o['info'][1],o['info'][2]) for o in out if o.get('kind')=='photo'))
print('samephone', collections.Counter((o.get('kind'),o.get('samephone')) for o in out))
print('top freq hashes', sorted(freq.items(), key=lambda x:-x[1])[:12])

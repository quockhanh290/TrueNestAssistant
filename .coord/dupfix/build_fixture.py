"""Build the anonymised DUPFIX fixture from a COPY of broker_bot.db (never the real file)."""
import os, sys, json, sqlite3
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
os.environ['BOT_DB_PATH']=S+'/db/copy.db'; sys.path.insert(0, r'D:/TrueNest/TrueNestDUPFIX')
import config; assert config.DB_PATH.endswith('copy.db')
from db import listings as L
c=sqlite3.connect(S+'/db/copy.db'); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from tg_listings where status!='deleted' and broker_id=9119079238 order by created_at, id")]
alias={}; out=[]
for i,r in enumerate(rows):
    a='L%03d'%(i+1); alias[r['id']]=a
    p=json.loads(r['parsed'] or '{}'); dh=json.loads(r['photo_hashes'] or '{}'); ph=json.loads(r['photo_phashes'] or '{}')
    street=L._old_parsed({'parsed':p,'raw_text':r['raw_text']}).get('street')
    urls=sorted(set(dh)|set(ph), key=lambda u: list(dh).index(u) if u in dh else 999)
    fields={k:p.get(k) for k in ('bedrooms','price_vnd','district','building_name','property_type','area_m2')}
    fields['street']=street
    out.append({'id':a,'fields':{k:v for k,v in fields.items() if v is not None},
                'photos':[[dh.get(u), ph.get(u)] for u in urls]})
suf={r['id'][-6:]:alias[r['id']] for r in rows}
first=json.load(open(r'D:/TrueNest/TrueNestDUPFIX/.coord/dupaudit/pairs-76.json',encoding='utf-8'))
SAME={'750c2b','3ce777','f24019','fb6280','dd71a0','0648e3','119f54','90ab7c','d341cf','f36bee','7ecfe0','b70590'}
BUILDING={'d72af3','107073','a3d285'}
MAYBE_FIELDS={'bdbfb5','638753','615808','46c505','529b0e','53d41c','9f06d9','b04775'}
pairs=[]
for f in first:
    n=f['new']['id'][-6:]; o=f['old']['id'][-6:]
    if f['tag']=='photo':
        label='same' if n in SAME else 'building' if n in BUILDING else 'unclear'
    else:
        label='unclear' if n in MAYBE_FIELDS else 'different'
    pairs.append({'new':suf[n],'old':suf[o],'asked_by':'photo' if f['tag']=='photo' else 'fields','label':label})
# 13th same-home photo pair: Yen Bai, from the answered hold (one shared photo)
pairs.append({'new':suf['638753'],'old':suf['750c2b'],'asked_by':'photo','label':'same','note':'answered hold, not in the 76'})
doc={'about':'DUPFIX fixture (12/11/2026): 302 listings of the test account 9119079238 as they were on 11/11, '
 'anonymised (no text, no phone, no URL; ids L001.. in creation order). photos = [dHash, pHash] per photo. '
 'street = the street the rule reads (stored or parsed from the post). pairs = the 76 open duplicate questions '
 '(new -> first old) + 1 answered pair, labelled by hand from the post text (.coord/dupaudit/dup-2026-11-12.md).',
 'broker':'B1','listings':out,'pairs':pairs}
json.dump(doc, open(r'D:/TrueNest/TrueNestDUPFIX/tests/acceptance/dupfix/fixture_rid302.json','w',encoding='utf-8'), ensure_ascii=False, indent=0)
import collections; print(len(out), collections.Counter((p['asked_by'],p['label']) for p in pairs))

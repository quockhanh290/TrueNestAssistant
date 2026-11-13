import os, sys, json, collections
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
exec(open(S+"/scripts/audit2.py",encoding="utf-8").read().split("res=collections.Counter(); flagged")[0])
ev=collections.defaultdict(set)
for r in c.execute("select listing_id, old_status from tg_events where old_status like 'edit:%'"):
    ev[r[0]].add(r[1].split(':')[1])
holds=[dict(h) for h in c.execute("select * from listing_duplicate_holds where held_kind='listing' and status='open'")]
cnt=collections.Counter(); rows_out=[]
for h in holds:
    new=by.get(h['draft_id']); oid=json.loads(h['old_ids'])[0]; old=by.get(oid)
    n,common,cross,mind=shared(new,old)
    tag='photo' if n else 'fields:'+fields_ok(new,old)
    filled=sorted(ev[new['id']] & {'bedrooms','price_vnd','district','street','building_name'})
    filled_old=sorted(ev[old['id']] & {'bedrooms','price_vnd','district'})
    ph_new = bool(new['phones']); ph_old=bool(old['phones'])
    cnt[(tag.split('-')[0], 'newfilled:'+','.join(filled) if filled else '-')]+=1
    rows_out.append(dict(tag=tag,n=n,common=common,new=brief(new),old=brief(old),filled=filled,filled_old=filled_old))
for k,v in sorted(cnt.items(),key=str): print(k,v)
json.dump(rows_out, open(S+'/first.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
# how many listings had randomly filled district/bedrooms/price overall
print('random filled any of district/bedrooms/price:', sum(1 for k,v in ev.items() if v & {'district','bedrooms','price_vnd'}))

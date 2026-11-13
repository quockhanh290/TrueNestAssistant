import json,sys
S=r'C:/Users/quock/AppData/Local/Temp/claude/22bc2b4d8afdcdbd/8216e1da-9a3b-448f-b889-fe28dbb9ea95/scratchpad'
P=json.load(open(S+'/pairs.json',encoding='utf-8'))
kind=sys.argv[1]; lim=int(sys.argv[2]); seen=set(); i=0
for o in P:
    if o.get('kind')!=kind or o['hold'] in seen: continue
    seen.add(o['hold']); i+=1
    if i>lim: break
    n,o_=o['new'],o['old']
    f=lambda r: f"{r['id'][-6:]} {r['price']} {r['br']}PN {r['area']}m2 {r['dist']}|{r['street']}|{r['bld']} {r['type']} ph{r['nph']} tel{r['phones'][:1]}"
    print(f"#{i} {o['info']} sametel={o['samephone']} nold={o['nold']}\n  N {f(n)}\n    {n['text'][:100]}\n  O {f(o_)}\n    {o_['text'][:100]}")

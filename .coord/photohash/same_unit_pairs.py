import sqlite3,json,numpy as np,collections,pickle,sys
DB="file:D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db?mode=ro"
c=sqlite3.connect(DB,uri=True)
acc={};name={}
for eid,p in c.execute("select external_id,payload_json from source_payloads"):
    s=json.loads(p).get("seller") or {}
    acc[eid]=s.get("account_id");name[eid]=s.get("account_name")
print("accounts",len(set(acc.values())),ascii(collections.Counter(zip(acc.values(),name.values())).most_common(4)))
rows=[(e,i,u,h) for e,i,u,h in c.execute("select external_id,media_index,image_url,dhash from media_fingerprints where dhash is not null")]
H=np.array([int(r[3],16) for r in rows],dtype=np.uint64)
E=[r[0] for r in rows]
cnt=collections.Counter(r[3] for r in rows)
print("top repeated hashes",cnt.most_common(5))
# popcount distance, chunked
N=len(H);res=[]
T=np.array([bin(i).count('1') for i in range(65536)],dtype=np.uint8)
for s in range(0,N,400):
    x=np.bitwise_xor(H[s:s+400,None],H[None,:])
    d=T[x.view(np.uint16)].reshape(x.shape+(4,)).sum(-1,dtype=np.uint8)
    ii,jj=np.nonzero(d<=10)
    for a,b in zip(ii+s,jj):
        if a<b and E[a]!=E[b]: res.append((a,b,int(d[a-s,b])))
print("photo pairs <=10 between different listings",len(res))
pickle.dump((rows,res,acc,name),open("C:/Users/quock/AppData/Local/Temp/claude/d--TrueNest-TrueNestAssistant/d97e65d8-0fa9-486c-be43-6df321154c0f/scratchpad/pp.pkl","wb"))

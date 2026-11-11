import json, collections, unicodedata, re
P=json.load(open("posts.json",encoding="utf-8")); B=json.load(open("before.json",encoding="utf-8")); A=json.load(open("after.json",encoding="utf-8"))
def n(x): return unicodedata.normalize("NFC",x) if x else None
B=[n(x) for x in B]; A=[n(x) for x in A]; G=[n(p["d"]) for p in P]
print("posts",len(P),"with truth",sum(1 for g in G if g),"before has",sum(1 for b in B if b),"after has",sum(1 for a in A if a))
def acc(R): 
    ok=sum(1 for r,g in zip(R,G) if r==g); wr=sum(1 for r,g in zip(R,G) if r and r!=g); em=sum(1 for r in R if not r)
    return ok,wr,em
for nm,R in (("before",B),("after",A)):
    ok,wr,em=acc(R); print(nm,"correct",ok,"wrong",wr,"empty",em,"acc_all %.2f%%"%(100*ok/len(G)),"acc_of_answered %.2f%%"%(100*ok/(ok+wr)))
cat=collections.Counter(); ex=collections.defaultdict(list); bad=collections.Counter(); good=collections.Counter()
for i,(b,a,g) in enumerate(zip(B,A,G)):
    if b==a: continue
    if b and a: k="A->B"
    elif b and not a: k="co->trong"
    else: k="trong->co"
    bs="" if not b else ("dung" if b==g else "sai"); as_="" if not a else ("dung" if a==g else "sai")
    key=(k,bs or "trong",as_ or "trong"); cat[key]+=1; ex[key].append(i)
    st=P[i]["street"]
    if as_=="sai" and bs!="sai" : bad[st]+=1
    if bs=="sai" and as_!="sai": good[st]+=1
for k,v in sorted(cat.items()): print(k,v)
print("changed total",sum(cat.values()))
print("worst (after wrong, before not):",bad.most_common(5)); print("best:",good.most_common(5))
for k,ids in sorted(ex.items()):
    print("==",k,len(ids))
    for i in ids[:3]: print("  ",P[i]["street"],"| truth",G[i],"| before",B[i],"| after",A[i],"|"," ".join(P[i]["t"].split())[:110])
twelve=["tran ngoc suong","an cu 3","do dang tuyen","ba bang nhan","truong xuan nam"]
for t in twelve:
    c=collections.Counter(G[i] for i,p in enumerate(P) if p["street"]==t)
    bc=collections.Counter(B[i] for i,p in enumerate(P) if p["street"]==t); ac=collections.Counter(A[i] for i,p in enumerate(P) if p["street"]==t)
    print(t,"truth",dict(c),"before",dict(bc),"after",dict(ac))

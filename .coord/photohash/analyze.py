import pickle,sqlite3,collections,json,random
SP="C:/Users/quock/AppData/Local/Temp/claude/d--TrueNest-TrueNestAssistant/d97e65d8-0fa9-486c-be43-6df321154c0f/scratchpad/"
rows,res,acc,name=pickle.load(open(SP+"pp.pkl","rb"))
CD=31143821
c=sqlite3.connect("file:D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db?mode=ro",uri=True)
obs={r[0]:r[1:] for r in c.execute("select external_id,district_norm,bedrooms,area_m2,price_vnd,address_norm from normalized_observations")}
cl={r[0]:r[1] for r in c.execute("select external_id,cluster_id from dedup_clusters")}
def same_attr(a,b):
    A,B=obs.get(a),obs.get(b)
    if not A or not B: return False
    if not A[0] or A[0]!=B[0]: return False
    if A[1] is None or A[1]!=B[1]: return False
    if not A[2] or not B[2] or abs(A[2]-B[2])/max(A[2],B[2])>0.10: return False
    return True
# per threshold: dict (la,lb)-> (set A photo idx, set B photo idx)
out={}
for T in (0,3,5,8,10):
    m=collections.defaultdict(lambda:[set(),set()])
    for a,b,d in res:
        if d>T: continue
        ea,eb=rows[a][0],rows[b][0]
        if acc[ea]==acc[eb]: continue
        k=(ea,eb) if ea<eb else (eb,ea)
        if ea>eb: a,b=b,a
        m[k][0].add(rows[a][1]);m[k][1].add(rows[b][1])
    out[T]={k:min(len(v[0]),len(v[1])) for k,v in m.items()}
pickle.dump(out,open(SP+"pairs.pkl","wb"))
def grp(k,cdflag):
    return cdflag
print("T | cat | n1 | n2 | n3+ | n3+ & attrs | n1&attrs | n2&attrs")
for T in out:
    for cat in ("nonCD","withCD"):
        cnt=collections.Counter()
        for (a,b),n in out[T].items():
            isCD=(acc[a]==CD or acc[b]==CD)
            if (cat=="withCD")!=isCD: continue
            g=min(n,3); cnt[g]+=1
            if same_attr(a,b): cnt[("a",g)]+=1
        print(T,cat,cnt[1],cnt[2],cnt[3],cnt[("a",3)],cnt[("a",1)],cnt[("a",2)])
# how many listings per hash cross-account sharing: mega pairs
# cluster agreement at T=5
cnt=collections.Counter()
for (a,b),n in out[5].items():
    cnt[(min(n,3), cl[a]==cl[b])]+=1
print("T5 same existing cluster",sorted(cnt.items()))

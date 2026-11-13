import pickle,sqlite3,random,collections,json,os,io,urllib.request,concurrent.futures as cf
from PIL import Image,ImageDraw
SP="C:/Users/quock/AppData/Local/Temp/claude/d--TrueNest-TrueNestAssistant/d97e65d8-0fa9-486c-be43-6df321154c0f/scratchpad/"
rows,res,acc,name=pickle.load(open(SP+"pp.pkl","rb")); out=pickle.load(open(SP+"pairs.pkl","rb"))
exec(open("analyze.py").read().split("# per threshold")[0].split("rows,res,acc,name=")[0]) if False else None
CD=31143821
c=sqlite3.connect("file:D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db?mode=ro",uri=True)
obs={r[0]:r[1:] for r in c.execute("select external_id,district_norm,bedrooms,area_m2,price_vnd,address_norm from normalized_observations")}
def same_attr(a,b):
    A,B=obs.get(a),obs.get(b)
    if not A or not B or not A[0] or A[0]!=B[0] or A[1] is None or A[1]!=B[1] or not A[2] or not B[2]: return False
    return abs(A[2]-B[2])/max(A[2],B[2])<=0.10
# matched photo pairs at T=5 per listing pair
mp=collections.defaultdict(list)
for a,b,d in res:
    if d>5: continue
    ea,eb=rows[a][0],rows[b][0]
    if acc[ea]==acc[eb]: continue
    if ea>eb: a,b,ea,eb=b,a,eb,ea
    mp[(ea,eb)].append((rows[a][2],rows[b][2],d))
rnd=random.Random(20261102)
groups=collections.defaultdict(list)
for k,n in out[5].items():
    isCD=acc[k[0]]==CD or acc[k[1]]==CD
    g=("CD" if isCD else "non",min(n,3),same_attr(*k))
    groups[g].append(k)
sample=[]
for g in sorted(groups,key=str):
    pool=sorted(groups[g]); rnd.shuffle(pool)
    q=9 if g[0]=="non" else 0
    sample+= [(g,k) for k in pool[:q]]
cdpool=sorted(sum([groups[g] for g in groups if g[0]=="CD"],[])); rnd.shuffle(cdpool)
sample+=[(("CD",),k) for k in cdpool[:6]]
print(len(sample),{str(g):len(v) for g,v in groups.items()})
os.makedirs("img",exist_ok=True)
def get(u):
    f="img/"+str(abs(hash(u)))+".jpg"
    f="img/"+__import__("hashlib").md5(u.encode()).hexdigest()+".jpg"
    if not os.path.exists(f):
        import time
        for t in range(3):
            try: open(f,"wb").write(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30).read()); break
            except Exception as e:
                err=str(e); time.sleep(1+t)
        else:
            print("FAIL",err,u[-50:]); return None
    return f
items=[]
for i,(g,k) in enumerate(sample):
    m=sorted(mp[k],key=lambda x:x[2])[:2]
    items.append((i,g,k,m))
urls=[u for it in items for m in it[3] for u in m[:2]]
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(get,urls))
W=230
def tile(u):
    f=get(u)
    try: im=Image.open(f).convert("RGB"); im.thumbnail((W,W)); 
    except Exception: im=Image.new("RGB",(W,W),(200,0,0))
    t=Image.new("RGB",(W,W),(255,255,255)); t.paste(im,(0,0)); return t
meta=[]
for chunk in range(0,len(items),3):
    part=items[chunk:chunk+3]
    can=Image.new("RGB",(W*4+10,(W+18)*len(part)),(255,255,255)); dr=ImageDraw.Draw(can)
    for r,(i,g,k,m) in enumerate(part):
        y=r*(W+18); dr.text((2,y+2),f"#{i} matched-photos-d={[x[2] for x in m]}",fill=(0,0,0))
        for j,mm in enumerate(m):
            can.paste(tile(mm[0]),(j*2*W+j*5,y+16)); can.paste(tile(mm[1]),(j*2*W+W+j*5,y+16)) if False else can.paste(tile(mm[1]),(j*2*W+j*5+W,y+16))
    can.save(f"montage_{chunk//3:02d}.jpg",quality=80)
for i,g,k,m in items: meta.append(dict(i=i,group=str(g),a=k[0],b=k[1],n=out[5][k],attrs=obs.get(k[0]),attrs_b=obs.get(k[1]),acct=[name[k[0]],name[k[1]]]))
json.dump(meta,open("sample_meta.json","w"),ensure_ascii=True,indent=0)

import importlib.util, re, subprocess, sys, unicodedata, json, collections
spec=importlib.util.spec_from_file_location("cities","cities.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
info=m.city_info()
def fold(s): return m._fold(s)
d=list(info["districts"]); terms=set()
for x in d: terms|={x,fold(x),fold(x).replace(" ","_"),fold(x).replace(" ","")}
terms|={info["name_vi"],info["name_en"],"danang","Đà Nẵng","Da Nang"}
# wards from ward_map
try:
    wm=json.load(open("data/danang_ward_map.json",encoding="utf8"))
except Exception: wm=None
terms={t for t in terms if len(t)>3}
pat=re.compile("|".join(sorted(map(re.escape,terms),key=len,reverse=True)),re.I)
files=subprocess.check_output(["git","ls-files","*.py","*.js"],text=True).split("\n")
out=[]
for f in files:
    if not f or f.split("/")[0] in("data","UI","docs","stitch_ui","node_modules") or "/vendor/" in f or ".coord" in f: continue
    if f.startswith(("tests/","scripts/","ui/")) or "test_" in f.rsplit("/",1)[-1]: continue
    try: lines=open(f,encoding="utf8").read().split("\n")
    except Exception: continue
    n=sum(1 for l in lines if pat.search(l)); nd=sum(1 for l in lines if re.search("|".join(map(re.escape,[x for x in terms if x not in (info["name_vi"],info["name_en"],"danang","Da Nang")])),l,re.I))
    if n: out.append((n,f,nd))
for n,f,nd in sorted(out,reverse=True): print(n,nd,f)

if len(sys.argv)>1:
    for n,f,nd in sorted(out,reverse=True):
        if f=="cities.py": continue
        for i,l in enumerate(open(f,encoding="utf8").read().split("\n"),1):
            if pat.search(l): print(f"{f}:{i}: {l.strip()[:110]}")

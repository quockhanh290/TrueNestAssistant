"""Dem cho tests/ tham chieu truc tiep ten trong feat_intake (ast). python -I."""
import ast, os, json, collections, re
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
T=os.path.join(ROOT,"tests")
MODS=["feat_intake","feat_clients","feat_listings","parser","bot","db.core","webapp.api"]
an=json.load(open(os.path.join(ROOT,".coord","split","analysis.json"),encoding="utf-8"))
res={}
for M in MODS:
    short=M.split(".")[-1] if M in("db.core","webapp.api") else M
    attr=collections.Counter(); patch=collections.Counter(); frm=collections.Counter(); files=set(); patch_files=set()
    for dp,_,fs in os.walk(T):
        for f in fs:
            if not f.endswith(".py"): continue
            p=os.path.join(dp,f)
            try: tree=ast.parse(open(p,encoding="utf-8").read())
            except Exception: continue
            alias=set(); hit=False
            for n in ast.walk(tree):
                if isinstance(n,ast.Import):
                    for a in n.names:
                        if a.name==M: alias.add(a.asname or a.name)
                elif isinstance(n,ast.ImportFrom):
                    if n.module==M:
                        for a in n.names: frm[a.name]+=1; hit=True
                    elif n.module==M.rsplit(".",1)[0] and "." in M:
                        for a in n.names:
                            if a.name==M.rsplit(".",1)[1]: alias.add(a.asname or a.name)
                    elif n.module is None or True:
                        for a in n.names:
                            if a.name==M and n.module is None: alias.add(a.asname or a.name)
            for n in ast.walk(tree):
                if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in alias:
                    attr[n.attr]+=1; hit=True
                # setattr / patch.object (alias, "name")
                if isinstance(n,ast.Call) and n.args:
                    a0=n.args[0]
                    fn=n.func
                    nm=fn.attr if isinstance(fn,ast.Attribute) else getattr(fn,"id","")
                    if nm in("setattr","object","delattr") and isinstance(a0,ast.Name) and a0.id in alias and len(n.args)>1 and isinstance(n.args[1],ast.Constant) and isinstance(n.args[1].value,str):
                        patch[n.args[1].value]+=1; patch_files.add(f)
                    if nm in("setattr","patch","delattr") and isinstance(a0,ast.Constant) and isinstance(a0.value,str) and a0.value.startswith(M+"."):
                        patch[a0.value[len(M)+1:]]+=1; patch_files.add(f)
                    # bot.feat_intake.x
                if isinstance(n,ast.Call):
                    nm=n.func.attr if isinstance(n.func,ast.Attribute) else ""
                    if nm in("setattr","object") and n.args and isinstance(n.args[0],ast.Attribute) and isinstance(n.args[0].value,ast.Name) and False: pass
            if hit: files.add(f)
    res[M]=dict(files=len(files),attr_refs=sum(attr.values()),attr_names=len(attr),from_imports=sum(frm.values()),from_names=len(frm),patches=sum(patch.values()),patch_names=len(patch),patch_files=len(patch_files),top_patch=patch.most_common(12),top_attr=attr.most_common(8))
    if M=="feat_intake":
        cl={f:c["id"] for c in an["feat_intake.py"]["clusters"] for f in c["funcs"]}
        bycl=collections.Counter(); bycl_names=collections.defaultdict(set)
        for nme,c in list(patch.items()):
            bycl[cl.get(nme,"non-func")]+=c; bycl_names[cl.get(nme,"non-func")].add(nme)
        res[M]["patch_by_cluster"]=dict(bycl); res[M]["patch_names_by_cluster"]={k:len(v) for k,v in bycl_names.items()}
        a2=collections.Counter()
        for nme,c in attr.items(): a2[cl.get(nme,"non-func")]+=c
        res[M]["attr_by_cluster"]=dict(a2)
        res[M]["unresolved_patch"]=[n for n in patch if n not in cl]
json.dump(res,open(os.path.join(ROOT,".coord","split","tests_scan.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
for k,v in res.items(): print(k,{a:b for a,b in v.items() if not a.startswith("top")})

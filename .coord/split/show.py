import json,sys
d=json.load(open('.coord/split/analysis.json',encoding='utf-8'))
t=sys.argv[1]; r=d[t]
print(t,r['total_lines'],'funcs',r['n_funcs'],'sumfunclines',sum(f['lines'] for f in r['funcs'].values()))
for c in r['clusters']:
    fs=c['funcs']
    print(f"C{c['id']} lines={c['lines']} n={len(fs)} in={c['in_edges']} out={c['out_edges']} shared={c['shared_keys']} keys={len(c['keys'])}")
    print("   ", ', '.join(f"{f}({r['funcs'][f]['lines']})" for f in fs[:14]), '...' if len(fs)>14 else '')
print('sharedvars',r['shared_module_vars'])
print('globals',r['global_writes'])

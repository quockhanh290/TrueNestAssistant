"""Gom ket qua do CONCUR: bang top ham chan vong lap + do tre phan hoi dau. Chay: python -I aggregate.py"""
import json, glob, os, re, collections
V5 = "C:/tmp/multibroker/v5"
def load(p): return json.load(open(p, encoding="utf-8"))
rows = []
for p in sorted(glob.glob(V5 + "/wd_*.json")):
    tag = os.path.basename(p)[3:-5]
    if tag == "smoke" : continue
    r = os.path.join(V5, tag + ".json")
    if not os.path.exists(r): continue
    wd, res = load(p), load(r)
    t1 = res["T1_s"]; per = res.get("per_send", [])
    t1s = [x["T1"] for x in per if x.get("T1") is not None]
    ok5 = sum(1 for v in t1s if v < 5)
    cfg = re.sub(r"_r\d+$", "", tag)
    print(f"{tag}: sends {res['n_sends']} run {res['run_seconds']}s stall {wd['stall_s']}s/{wd['wall_s']}s "
          f"({100*wd['stall_s']/max(wd['wall_s'],1):.0f}%) lag p95 {res['loop_lag_ms']['p95']} p99 {res['loop_lag_ms']['p99']} max {res['loop_lag_ms']['max']} ms "
          f"T1 p50 {t1['p50']} p95 {t1['p95']} noT1 {res['no_T1']} T1<5s {ok5}/{res['n_sends']} cpu_sys {res['cpu_sys_pct']['mean']} cpu_proc {res['cpu_proc_pct']['mean']}")
    rows.append((cfg, tag, wd, res))
# gom ham theo cau hinh
by = collections.defaultdict(lambda: [collections.Counter(), collections.Counter(), collections.Counter(), 0.0, 0.0])
for cfg, tag, wd, res in rows:
    a = by[cfg]
    for k, s, n in wd["by_func"]: a[0][k] += s; a[1][k] += n
    for k, s in wd["by_leaf"]: a[2][k] += s
    a[3] += wd["stall_s"]; a[4] += wd["wall_s"]
for cfg, a in sorted(by.items()):
    print(f"\n== {cfg}: stall {a[3]:.1f}s / wall {a[4]:.1f}s ({100*a[3]/max(a[4],1):.0f}%)")
    for k, s in a[0].most_common(10):
        print(f"  {k:55s} {s:7.2f}s {a[1][k]:4d} lan {100*s/max(a[3],1e-9):5.1f}%")
    print("  -- leaf (cho dang goi, gom C-call sqlite ve execute/commit/_tc):")
    for k, s in a[2].most_common(6): print(f"  {k:55s} {s:7.2f}s")

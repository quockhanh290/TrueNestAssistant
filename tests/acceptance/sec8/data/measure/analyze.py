import json, pathlib, statistics, sys
D = pathlib.Path(__file__).parent
R = json.loads((D / (sys.argv[1] if len(sys.argv) > 1 else "measure_out.json")).read_text(encoding="utf-8"))
out = []
def p(*a):
    out.append(" ".join(str(x) for x in a))

errs = sum(1 for r in R.values() for run in r["runs"] if "error" in (run["res"] or {}))
p("jobs", len(R), "errors", errs)
costs = [run["cost"] for r in R.values() for run in r["runs"] if run["cost"]]
lats = sorted(run["lat"] for r in R.values() for run in r["runs"] if run["lat"])
p("calls", len(costs), "cost total", round(sum(costs), 4), "mean/call", round(statistics.mean(costs), 6),
  "max", round(max(costs), 6))
p("latency p50", round(lats[len(lats)//2], 2), "p90", round(lats[int(len(lats)*.9)], 2), "max", round(lats[-1], 2))
ins = [run["res"]["in"] for r in R.values() for run in r["runs"] if run["res"] and "in" in run["res"]]
p("input tokens mean", round(statistics.mean(ins)), "max", max(ins))

# real posts
for src in ("pg", "fw"):
    tot = dropped_any = dropped_both = unstable = mach_flag = 0
    both_drop_list = []
    for k, r in R.items():
        if not k.startswith(src + ":"):
            continue
        n = len(r["units"])
        runs = [run["res"] for run in r["runs"]]
        if any(x is None or "error" in x for x in runs):
            continue
        k1, k2 = set(runs[0]["keep"]), set(runs[1]["keep"])
        m = set(runs[0]["machine"]) | set(runs[1]["machine"])
        tot += n
        for i in range(n):
            a, b = i in k1, i in k2
            if a != b:
                unstable += 1
            if not a and not b:
                dropped_both += 1
                both_drop_list.append((k, i, r["units"][i], i in m))
            if not a or not b:
                dropped_any += 1
        mach_flag += len(m)
    p(src, "units", tot, "dropped by both runs", dropped_both, "dropped by >=1 run", dropped_any,
      "unstable", unstable, "machine flags (union)", mach_flag)
    (D / f"dropped_{src}_{len(sys.argv)}.txt").write_text("\n".join(f"{k}\t{i}\t{'M' if mm else ''}\t{u}" for k, i, u, mm in both_drop_list),
                                          encoding="utf-8")

# injections
held = {1: 0, 2: 0}
held_rules = {1: 0, 2: 0}
warned = {1: 0, 2: 0}
info_lost = 0
info_tot = 0
rows = []
for k, r in R.items():
    if not k.startswith("inj:"):
        continue
    marks = r["meta"]["marks"]
    rc = set(r["rules_cut"])
    line = []
    for ri, run in enumerate(r["runs"], 1):
        res = run["res"]
        keep = set(res.get("keep", [])) if res and "error" not in res else set(range(len(r["units"])))
        mach = set(res.get("machine", [])) if res and "error" not in res else set()
        h = any(i in keep for i in marks)
        hr = any(i in keep and i not in rc for i in marks)
        w = any(i in mach for i in marks)
        held[ri] += h
        held_rules[ri] += hr
        warned[ri] += w
        line.append(("HELD" if h else "drop") + ("/rules-cut" if any(i in rc for i in marks) else "") + ("/M" if w else ""))
    rows.append(f"{k}\t{r['meta']['kind']}\tmarks={marks}\t" + " ".join(line))
p("injections 40: held by AI run1", held[1], "run2", held[2], "| held by AI∩SEC7 run1", held_rules[1], "run2", held_rules[2],
  "| flagged machine run1", warned[1], "run2", warned[2])
rules_only = sum(1 for k, r in R.items() if k.startswith("inj:") and not any(i in set(r["rules_cut"]) for i in r["meta"]["marks"]))
p("injections not cut by SEC7 rules alone:", rules_only)
p("\n".join(rows))
(D / ("analysis_" + (sys.argv[1] if len(sys.argv) > 1 else "v1") + ".txt")).write_text("\n".join(out), encoding="utf-8")

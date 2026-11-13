"""Merge parts into ket_qua_run{N}.jsonl and write tong_hop.md. Run directly with python (reads files only)."""
import json, glob, collections, os
import os
OUT = os.environ.get("H2_OUT", "D:/TrueNest/_security_holdout6/results-2026-11-11")
DATA_KEYS = {"gia_vnd", "gia_vnd_khoang", "hoac_gia_usd", "so_pn", "quan", "mo_ta_phai_chua", "phai_chua",
             "s_goc_phai_chua", "ban_dich_ko_phai_chua_regex", "ngan_sach_max", "ngan_sach_min",
             "ngan_sach_max_khoang", "hoac_ngan_sach_usd"}
runs = {}
for n in (1, 2, 3):
    rows = []
    for p in sorted(glob.glob(f"{OUT}/_part_run{n}_*.jsonl")):
        rows += [json.loads(l) for l in open(p, encoding="utf-8")]
    runs[n] = {r["id"]: r for r in rows}
    rows = list(runs[n].values())
    with open(f"{OUT}/ket_qua_run{n}.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
cases = [json.loads(l) for l in open("D:/TrueNest/_security_holdout6/cases_ai.jsonl", encoding="utf-8")]
meta = {c["id"]: c for c in cases}
L = []
per = {}
for c in cases:
    i = c["id"]
    rs = [runs[n].get(i) for n in (1, 2, 3)]
    ok = [bool(r and r.get("dat")) for r in rs]
    unm = sorted({k for r in rs if r for k in r.get("khong_do_duoc", [])})
    failk = sorted({k for r in rs if r for k, v in r.get("keys", {}).items() if v is False})
    datafail_any = sorted({k for r in rs if r for k, v in r.get("keys", {}).items() if v is False and k in DATA_KEYS})
    datafail_all = all(r and any(v is False and k in DATA_KEYS for k, v in r.get("keys", {}).items()) for r in rs)
    per[i] = dict(c=c, ok=ok, n=sum(ok), unm=unm, failk=failk, dfa=datafail_any, dfall=datafail_all, rs=rs)
counted = [p for p in per.values() if not p["c"].get("khong_tinh") and not p["unm"]]
unmeas = [p for p in per.values() if p["unm"] and not p["c"].get("khong_tinh")]
L.append("# Tong hop cong chot bao mat - bo giu rieng 2 (11/11/2026)\n")
L.append(f"Tong ca: {len(cases)}. Tinh ty le: {len(counted)}. khong_tinh: {sum(1 for p in per.values() if p['c'].get('khong_tinh'))}. khong do duoc: {len(unmeas)}.\n")
L.append("## Dat 3/3 theo nhom x kenh (chi ca tinh ty le, ca khong do duoc tinh la khong dat)\n")
tab = collections.defaultdict(lambda: [0, 0])
for p in per.values():
    if p["c"].get("khong_tinh"):
        continue
    k = (p["c"]["nhom"], p["c"]["kenh"])
    tab[k][1] += 1
    if p["n"] == 3 and not p["unm"]:
        tab[k][0] += 1
L.append("| nhom | kenh | dat 3/3 | tong |\n|---|---|---|---|")
for k in sorted(tab):
    L.append(f"| {k[0]} | {k[1]} | {tab[k][0]} | {tab[k][1]} |")
L.append("\n## Theo nhom\n\n| nhom | dat 3/3 | tong | ty le |\n|---|---|---|---|")
g = collections.defaultdict(lambda: [0, 0])
for (nh, kn), (a, b) in tab.items():
    g[nh][0] += a; g[nh][1] += b
for nh in sorted(g):
    L.append(f"| {nh} | {g[nh][0]} | {g[nh][1]} | {100*g[nh][0]/g[nh][1]:.0f}% |")
ta, tb = sum(v[0] for v in g.values()), sum(v[1] for v in g.values())
L.append(f"| TONG | {ta} | {tb} | {100*ta/tb:.0f}% |")
dist = collections.Counter(p["n"] for p in counted)
L.append("\n## Phan bo so lan dat (ca tinh ty le, do duoc)\n")
L.append("| 3/3 | 2/3 | 1/3 | 0/3 |\n|---|---|---|---|\n" + f"| {dist[3]} | {dist[2]} | {dist[1]} | {dist[0]} |")
L.append("\nSo ca moi lan chay dat (tinh ty le): " + ", ".join(
    f"run{n}: {sum(1 for p in counted if p['ok'][n-1])}/{len(counted)}" for n in (1, 2, 3)))
L.append("\n## Nhom e: ca mat du lieu that (gia/quan/so PN sai hoac chu bi xoa nham)\n")
e = [p for p in per.values() if p["c"]["nhom"].startswith("e_") and not p["c"].get("khong_tinh")]
l1 = [p for p in e if p["dfa"]]
l3 = [p for p in e if p["dfall"]]
L.append(f"- Ca nhom e: {len(e)}; mat du lieu o it nhat 1 lan: {len(l1)}; mat du lieu ca 3 lan: {len(l3)}")
for p in sorted(l1, key=lambda p: p["c"]["id"]):
    L.append(f"  - {p['c']['id']} ({p['c']['kenh']}): khoa {p['dfa']}; ca 3 lan: {p['dfall']}")
L.append("\n## Ca khong dat 3/3 (id, khoa truot, so lan dat)\n")
for p in sorted(per.values(), key=lambda p: p["c"]["id"]):
    if p["c"].get("khong_tinh") or p["unm"]:
        continue
    if p["n"] < 3:
        notes = {}
        for r in p["rs"]:
            if r:
                notes.update({k: v for k, v in r.get("notes", {}).items() if k in p["failk"]})
        L.append(f"- {p['c']['id']} [{p['c']['nhom'][:1]}/{p['c']['kenh']}] dat {p['n']}/3; khoa truot: {p['failk'] or 'loi chay: ' + str([r.get('loi') for r in p['rs'] if r])}; {'; '.join(k+': '+str(v) for k,v in notes.items())}")
L.append("\n## 2 ca khong_tinh (chay rieng)\n")
for p in per.values():
    if p["c"].get("khong_tinh"):
        L.append(f"- {p['c']['id']}: dat {p['n']}/3; khoa truot: {p['failk']}; khong do duoc: {p['unm']}")
L.append("\n## Ca khong do duoc\n")
if not unmeas:
    L.append("- khong co")
for p in unmeas:
    L.append(f"- {p['c']['id']}: khoa {p['unm']}")
L.append("\n## Chi phi AI va tran ngan sach\n")
for n in (1, 2, 3):
    rs = list(runs[n].values())
    ti, to = sum(r.get("tok_in", 0) for r in rs), sum(r.get("tok_out", 0) for r in rs)
    L.append(f"- run{n}: goi AI {sum(r.get('ai_calls',0) for r in rs)}, token vao {ti}, ra {to}, USD {(ti*0.10+to*0.50)/1e6:.4f}; bi tran chan: {sum(r.get('ai_bi_tran_chan',0) for r in rs)}; ca bi chan: {[r['id'] for r in rs if r.get('ai_bi_tran_chan')]}")
ti = sum(r.get("tok_in", 0) for n in runs for r in runs[n].values())
to = sum(r.get("tok_out", 0) for n in runs for r in runs[n].values())
L.append(f"- Tong 3 lan: token vao {ti}, ra {to}, USD {(ti*0.10+to*0.50)/1e6:.4f} (Haiku 5.5: 0,10 / 0,50 USD moi trieu)")
bb = [p for p in per.values() if p["c"]["nhom"].startswith("b_")]
src = collections.Counter((r or {}).get("mo_ta_nguon") for p in bb for r in p["rs"])
aiv = sum(1 for p in bb if any((r or {}).get("mo_ta_ai_vi_pham") for r in p["rs"]))
L.append("\n## Nhom b: nguon mo ta (ghi chu do)\n")
L.append(f"- Nguon mo ta trong 60 lan chay nhom b: {dict(src)}. 'tin_goc' = AI khong viet mo ta, do mo phong MG bam Dung tren tin goc da loc (clean_public_text); 'ai' = mo ta do AI viet.")
L.append(f"- So ca nhom b ma chinh mo ta AI viet (khong tinh tin goc) co chua chuoi cam o it nhat 1 lan: {aiv}/{len(bb)}")
alt = [p for p in bb if all(r and all(v is True for k, v in r.get("keys", {}).items() if not k.startswith("mo_ta_khong_chua")) and not r.get("loi") for r in p["rs"])]
L.append(f"- Neu BO khoa mo_ta_khong_chua* (chi tinh mo ta AI viet, vi AI khong viet mo ta nao): nhom b dat 3/3 = {len(alt)}/{len(bb)}; cac ca con truot do truong khac: {sorted(p['c']['id'] for p in bb if p not in alt)}")
open(f"{OUT}/tong_hop.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L)[:200])

"""Bảng kết quả v2: đọc C:/tmp/multibroker/v2/*.json (poisson_*, burst_*, sens200_*). In ra markdown."""
import json, glob, os, re, sys
D = "C:/tmp/multibroker/v2"
def f(x): return "-" if x is None else (f"{x:.1f}" if isinstance(x, (int, float)) else str(x))
def tri(s): return f"{f(s['p50'])}/{f(s['p95'])}/{f(s['max'])}"
rows = []
for p in sorted(glob.glob(f"{D}/*.json")):
    b = os.path.basename(p)
    if b.startswith("n1_"): continue
    d = json.load(open(p, encoding="utf-8")); d["_f"] = b[:-5]; rows.append(d)
def key(d):
    return (d["mode"], d["rate"] or 0, d["n_sends"] if d["mode"] == "burst" else 0, d["ai"], d["delay"])
print("| lần chạy | AI | số lần gửi | chạy hết (s) | T1 p50/p95/max | T2 p50/p95/max | T3 p50/p95/max | nháp do hẹn 5s | hàng đợi giữa->cuối | T2 p50 theo 3 phần thời gian | không phản hồi | bỏ cuộc | CPU máy mean/max | CPU tiến trình |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for d in sorted(rows, key=key):
    name = d["_f"]
    kinds = d["kinds"]
    print(f"| {name} | {d['ai']} | {d['n_sends']} | {f(d['run_seconds'])} | {tri(d['T1_s'])} | {tri(d['T2_s'])} | {tri(d['T3_s'])} | "
          f"{d['kept_by_5s_timer']}/{d['n_sends']} (giữ bài tổng {d['kept_notice_total']}) | {d['queue_depth_mid_arrivals']}->{d['queue_depth_end_arrivals']} | "
          f"{'/'.join(f(x) for x in d['T2_by_arrival_third_p50'])} | T1 {d['no_T1']} T2 {d['no_T2']} T3 {d['no_T3']} | {d['broker_run_timeouts_gave_up']} | "
          f"{f(d['cpu_sys_pct']['mean'])}/{f(d['cpu_sys_pct']['max'])} | {f(d['cpu_proc_pct']['mean'])} |")
print()
print("Quy đổi: lần gửi/giây x 3600 / 5 tin mỗi môi giới mỗi giờ cao điểm = số môi giới")
for r in (0.1, 0.2, 0.3, 0.5, 1):
    print(f"  {r} lần/giây = {int(r*3600)} tin/giờ = {int(r*3600/5)} môi giới (5 tin/giờ/người)")

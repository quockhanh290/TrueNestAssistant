#!/bin/bash
# Do tran khi bat xu ly song song (chi de do, khong phai ban sua): cung bot.main(), them concurrent_updates(256).
# Chua co khoa theo nguoi, nen so loi/ca khong co phan hoi la mot phan ket qua.
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MB_CONCURRENT=256
cd "$(dirname "$0")"
sed -i 's/^    return _real_builder().request(REQ).get_updates_request(FakeReq(0.5))$/    b = _real_builder().request(REQ).get_updates_request(FakeReq(0.5))\n    return b.concurrent_updates(int(os.environ["MB_CONCURRENT"])) if os.environ.get("MB_CONCURRENT") else b/' mb_harness.py
grep -n "MB_CONCURRENT" mb_harness.py
OUT=/c/tmp/multibroker/v3; mkdir -p $OUT
for r in 1 2 4 8; do for ai in off on; do
  timeout 900 python mb_harness.py --mode poisson --rate $r --dur 120 --ai $ai --out $OUT/c_${r}_${ai}.json > $OUT/c_${r}_${ai}.log 2>&1 &
  while [ "$(jobs -r | wc -l)" -ge 3 ]; do wait -n; done
done; done
wait
python - <<'E'
import json,glob,os
for p in sorted(glob.glob("C:/tmp/multibroker/v3/c_*.json"),key=lambda x:(float(os.path.basename(x).split("_")[1]),x)):
    d=json.load(open(p,encoding="utf-8"))
    print(os.path.basename(p)[:-5],"sends",d["n_sends"],"run",d["run_seconds"],"span",d.get("arrival_span_s"),"T1",d["T1_s"]["p50"],d["T1_s"]["p95"],"T2",d["T2_s"]["p50"],d["T2_s"]["p95"],"T3",d["T3_s"]["p50"],d["T3_s"]["p95"],"noT2",d.get("no_T2"),"noT3",d.get("no_T3"),"kept",d.get("kept_by_5s_timer"),"q",d.get("queue_depth_max"),"cpu",d["cpu_proc_pct"]["mean"],"errs",d.get("handler_errors"),d.get("locked"))
E
echo CEILING_DONE

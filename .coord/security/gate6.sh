#!/bin/bash
# usage: gate5.sh <tree> <outdir> <run>
cd /d/TrueNest/$1
O=$(cygpath -m "$2"); N=$3; mkdir -p "$O"
export H2_RUN=$N H2_OUT=$O; unset H2_ONLY H2_SUFFIX
for p in broker renter desc; do python -m pytest tests/_secm6/h2_$p.py -q -p no:cacheprovider -p no:randomly > $O/_log_run${N}_$p.txt 2>&1; done
for suf in _x _y _z _w; do
  export H2_SUFFIX=$suf
  export H2_ONLY=$(python - <<P
import json,glob
d=set()
for p in glob.glob('$O/_part_run${N}_*.jsonl'):
    for l in open(p,encoding='utf8'):
        r=json.loads(l)
        if not r.get('loi'): d.add(r['id'])
a=[json.loads(l)['id'] for l in open('D:/TrueNest/_security_holdout6/cases_ai.jsonl',encoding='utf8') if json.loads(l)['kenh']=='mo_ta_can_toi_s']
print(','.join(i for i in a if i not in d))
P
)
  [ -n "$H2_ONLY" ] && python -m pytest tests/_secm6/h2_desc.py -q -p no:cacheprovider -p no:randomly > $O/_log_run${N}_desc$suf.txt 2>&1
done
echo "run $N done: $(cat $O/_part_run${N}_*.jsonl | wc -l) rows"

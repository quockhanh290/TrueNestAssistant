"""LF0c: copy Nha Tot photos of the selected pairs to KHO_LABEL_DATA and replace pairs whose ads cannot be copied.

Run:  python tools/kho_label/fetch_images.py [--out PATH] [--seed N] [--root DIR]
Steps: build the RID pool (as suggest_pairs --source rid) -> select by QUOTA (140 pairs) -> download the photos of every
Nha Tot ad in the selection (sequential, pause between requests) -> an ad with < MIN_OK_IMAGES copied photos is 'bad'
-> select again without bad ads (same quota per group + source combo, each ad in <= 3 pairs; every pair is the test
set 'bo_kiem') -> download only the new ads -> repeat until nothing new. Writes pairs.jsonl and <root>/report.json.
Read-only on D:\\RentInDanang. Nothing is written inside the repo except pairs.jsonl (git-ignored).
"""
import argparse
import json
import os
import sys
import time
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.kho_label import image_store as store, rid_source, suggest_pairs as sp  # noqa: E402


def nhatot_uids(selected):
    return {c["id"]: c for p in selected for c in p["cards"].values() if c["source"] == "nhatot"}


def refill(pairs, by_uid, ensure_images, quota=None):
    """Select, ensure photos for new Nha Tot ads, drop ads that fail, select again. `ensure_images(uid, urls)` returns
    the number of usable photos. Returns (initial_selection, final_selection, bad_uids, tried{uid: ok})."""
    initial = rid_source.select(pairs, by_uid, quota)
    bad, tried = set(), {}
    selected = initial
    while True:
        todo = {u: c for u, c in nhatot_uids(selected).items() if u not in tried}
        if not todo:
            break
        for uid, c in todo.items():
            tried[uid] = ensure_images(uid, c["urls"])
            if tried[uid] < store.MIN_OK_IMAGES:
                bad.add(uid)
        selected = rid_source.select(pairs, by_uid, quota, exclude=frozenset(bad))
    return initial, selected, bad, tried


def by_class(rows):
    return dict(Counter(f'{p["group"]}|{p["source_combo"]}' for p in rows))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=rid_source.DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=sp.SEED)
    ap.add_argument("--root", default=store.DATA_ROOT)
    args = ap.parse_args(argv)
    records = rid_source.eligible(rid_source.load_nhatot() + rid_source.load_facebook())
    by_uid = {r["uid"]: r for r in records}
    pairs, _ = rid_source.build_pool(records, rid_source.load_old_pairs(), args.seed)
    stats = {"images_ok": 0, "images_fail": 0, "bytes": 0, "ads": 0}
    started = time.time()

    def ensure(uid, urls):
        ok, fail, size = store.download_listing(uid, urls, args.root)
        stats["images_ok"] += ok
        stats["images_fail"] += fail
        stats["bytes"] += size
        stats["ads"] += 1
        if stats["ads"] % 20 == 0:
            print(f'{stats["ads"]} ads, {stats["images_ok"]} ok, {stats["images_fail"]} fail,'
                  f' {round(time.time() - started)} s', flush=True)
        return ok

    initial, final, bad, tried = refill(pairs, by_uid, ensure)
    sp.write_pairs(final, args.out)
    final_ids = {q["pair_id"] for q in final}
    dropped = [p for p in initial if p["pair_id"] not in final_ids]
    report = {"min_ok_images": store.MIN_OK_IMAGES, "max_photos": store.MAX_PHOTOS, **stats,
              "ads_tried": len(tried), "ads_bad": len(bad), "pairs_initial": len(initial), "pairs_final": len(final),
              "replaced_by_class": by_class(dropped), "initial_by_class": by_class(initial),
              "final_by_class": by_class(final)}
    os.makedirs(args.root, exist_ok=True)
    with open(os.path.join(args.root, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

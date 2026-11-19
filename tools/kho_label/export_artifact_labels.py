"""LF0d: turn labels read from the Artifact database into labels.jsonl in the old label_app format.

Usage:  python tools/kho_label/export_artifact_labels.py DUMP.json [--pairs PATH] [--out labels.jsonl]
DUMP.json = what ArtifactData `list`/`query` returned for the `labels` collection (any JSON that contains the label
documents anywhere inside it: a list, {"docs":[...]}, {"documents":[{"id":..,"data":{..}}]} ...).
Rows: pair_id, a, b, label, group, split, ts, started_at, ended_at, seconds (exactly as label_app.append_label writes).
Free-text notes go to a separate <out>.notes.jsonl so the LF measurement reads the same file as before.
The last label per pair (largest ts) wins; unknown pair ids and unknown labels are reported and skipped.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = ("same", "different", "skip")
FIELDS = ("pair_id", "a", "b", "label", "group", "split", "ts", "started_at", "ended_at", "seconds")


def find_docs(node):
    """Every dict that looks like a label document, wherever it sits in the dump (a doc may wrap it as `data`)."""
    if isinstance(node, dict):
        if "pair_id" in node and "label" in node:
            yield node
            return
        for value in node.values():
            yield from find_docs(value)
    elif isinstance(node, list):
        for value in node:
            yield from find_docs(value)


def convert(dump, pair_ids):
    """(rows, notes, problems). rows are in pairs.jsonl order."""
    best, problems = {}, []
    for doc in find_docs(dump):
        pid = doc.get("pair_id")
        if pid not in pair_ids:
            problems.append(f"pair không có trong pairs.jsonl: {pid}")
            continue
        if doc.get("label") not in LABELS:
            problems.append(f"nhãn lạ ({doc.get('label')!r}) ở {pid}")
            continue
        ts = doc.get("ts") or 0
        if pid not in best or ts >= (best[pid].get("ts") or 0):
            best[pid] = doc
    rows, notes = [], []
    for pid in pair_ids:
        doc = best.get(pid)
        if not doc:
            continue
        rows.append({k: doc.get(k) for k in FIELDS})
        if doc.get("note"):
            notes.append({"pair_id": pid, "note": doc["note"]})
    return rows, notes, problems


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--pairs", default=os.path.join(HERE, "pairs.jsonl"))
    ap.add_argument("--out", default=os.path.join(HERE, "labels.jsonl"))
    args = ap.parse_args(argv)
    with open(args.pairs, encoding="utf-8") as fh:
        pair_ids = [json.loads(line)["pair_id"] for line in fh if line.strip()]
    with open(args.dump, encoding="utf-8") as fh:
        dump = json.load(fh)
    rows, notes, problems = convert(dump, pair_ids)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    if notes:
        with open(args.out + ".notes.jsonl", "w", encoding="utf-8", newline="\n") as fh:
            for row in notes:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    for line in problems:
        print("BỎ QUA:", line, file=sys.stderr)
    print(f"Đã ghi {len(rows)}/{len(pair_ids)} nhãn vào {args.out} ({len(notes)} ghi chú, {len(problems)} dòng bị bỏ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

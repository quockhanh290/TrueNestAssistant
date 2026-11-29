"""ZALOGROUP probe summary (read-only).

Usage: python scripts/ops/zalo_group_probe_summary.py --log <bridge log> [--db <staging db>]

Reads the lines ``{"kind":"zalo_group_probe",...}`` written by zalo_bridge/groupprobe.js (journalctl
output with a prefix per line is fine).  Prints per group: message count, share with a sender id,
counts by message type; and, with --db, how many distinct senders match a Zalo id linked in table
``zalo_links`` (db/zalo.py).  The match uses the same sha256[:16] as the bridge; the db is opened
``mode=ro``.  Prints counts only; group ids show their last 4 characters, sender ids never.
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from urllib.parse import quote


def uid_hash(uid) -> str:
    return hashlib.sha256(str(uid).encode()).hexdigest()[:16]


def read_records(lines):
    out = []
    for line in lines:
        i = line.find('{"kind":"zalo_group_probe"')
        if i < 0:
            continue
        try:
            rec = json.loads(line[i:])
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("kind") == "zalo_group_probe":
            out.append(rec)
    return out


def linked_hashes(db_path):
    uri = "file:" + quote(str(db_path).replace("\\", "/"), safe="/:") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        return {uid_hash(r[0]) for r in conn.execute("SELECT zalo_id FROM zalo_links")}
    finally:
        conn.close()


def summarize(records, linked=None):
    per = defaultdict(lambda: {"n": 0, "with_uid": 0, "types": Counter(), "senders": set()})
    for r in records:
        g = per[str(r.get("threadId", ""))[-4:]]
        g["n"] += 1
        uid = r.get("uidFrom") or {}
        if uid.get("present"):
            g["with_uid"] += 1
            if r.get("uidHash"):
                g["senders"].add(r["uidHash"])
        g["types"][r.get("msgType", "?")] += 1
    total = len(records)
    with_uid = sum(g["with_uid"] for g in per.values())
    all_senders = set().union(*[g["senders"] for g in per.values()]) if per else set()
    res = {"total": total, "with_uid": with_uid, "groups": {}, "senders": len(all_senders),
           "matched": None}
    for k, g in per.items():
        res["groups"][k] = {"n": g["n"], "with_uid": g["with_uid"], "types": dict(g["types"]),
                            "senders": len(g["senders"]),
                            "matched": None if linked is None else len(g["senders"] & linked)}
    if linked is not None:
        res["matched"] = len(all_senders & linked)
    return res


def _pct(a, b):
    return f"{100.0 * a / b:.0f}%" if b else "n/a"


def render(res):
    lines = [f"group messages: {res['total']}",
             f"with sender id: {res['with_uid']} ({_pct(res['with_uid'], res['total'])})",
             f"distinct senders: {res['senders']}"]
    if res["matched"] is not None:
        lines.append(f"senders linked to a Zalo DM account: {res['matched']} of {res['senders']}")
    for k, g in sorted(res["groups"].items(), key=lambda kv: -kv[1]["n"]):
        extra = "" if g["matched"] is None else f" matched={g['matched']}"
        lines.append(f"group ...{k}: n={g['n']} with_uid={g['with_uid']} senders={g['senders']}{extra} "
                     f"types={g['types']}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--db")
    a = ap.parse_args(argv)
    with open(a.log, encoding="utf-8", errors="replace") as f:
        recs = read_records(f)
    linked = linked_hashes(a.db) if a.db else None
    print(render(summarize(recs, linked)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

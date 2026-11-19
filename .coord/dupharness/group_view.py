"""Dump the 4-listing wrong-merge group (T extended, 'x' mode) with edge reasons and shared photos, as JSON.
Usage: python .coord/dupharness/group_view.py OUT.json   (read-only; temp DB only)"""
import itertools, json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H
import harness_k as K

IDS = ["fb:28625708753749327", "fb:28625983350388534", "fb:28626012717052264", "nt:135006800"]


def main(out):
    with tempfile.TemporaryDirectory(prefix="dupgrp-", ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        os.environ["BOT_DB_PATH"] = str(temp / "bootstrap.db")
        sys.path.insert(0, str(K.ROOT))
        from core import config
        config.DB_PATH = str(temp / "bootstrap.db")
        import db
        from db import listings as db_listings
        from media import photos as photos_mod
        pairs, labels, rec_prod, info = K.load_k(photos_mod)
        rec_x = K.merged(rec_prod)
        path = temp / "k_x.db"
        config.DB_PATH = str(path)
        H.build_db(db, path, rec_x)
        engine = H.make_t_engine(db_listings, path, rec_x)
        pop = list(rec_x.values())
        edges = []
        for a, b in itertools.combinations(IDS, 2):
            yes, reason = engine(rec_x[a], rec_x[b])
            shared = []
            for ia, (_, _, da, pa) in enumerate(info[a]["used"]):
                for ib, (_, _, db_, pb) in enumerate(info[b]["used"]):
                    if any(H.hamming(x, y) <= 5 for x in (da, pa) for y in (db_, pb) if x and y):
                        shared.append([info[a]["used"][ia][0], info[b]["used"][ib][0]])
            old = [p for p in pairs if {p["a"], p["b"]} == {a, b}]
            edges.append({"a": a, "b": b, "t_says_same": bool(yes), "reason": reason, "shared_photos": shared,
                          "old_label": labels[old[0]["pair_id"]] if old else None,
                          "old_pair_id": old[0]["pair_id"] if old else None})
        cards = {}
        for p in pairs:
            for c in p["cards"].values():
                if c["id"] in IDS:
                    cards[c["id"]] = c
        Path(out).write_text(json.dumps({"cards": cards, "edges": edges}, ensure_ascii=False), encoding="utf-8")
        for e in edges:
            print(e["a"], e["b"], e["t_says_same"], e["reason"], "shared", len(e["shared_photos"]), "old", e["old_label"])


if __name__ == "__main__":
    main(sys.argv[1])

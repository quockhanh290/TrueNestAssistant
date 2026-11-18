"""LF0b: tests for tools/kho_label/rid_source.py (RID copy / filter / exclude the 213 old pairs). Temp files only."""
import json
import os
import sqlite3
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from tools.kho_label import label_app, rid_source as rs, suggest_pairs as sp  # noqa: E402

H = ["0000000000000000", "ffffffffffffffff", "0f0f0f0f0f0f0f0f", "f0f0f0f0f0f0f0f0", "5555555555555555",
     "aaaaaaaaaaaaaaaa", "3333333333333333", "cccccccccccccccc", "0ff00ff00ff00ff0", "00ff00ff00ff00ff"]


def _nt(ext, seller, hashes, status="active", district="Quận Hải Châu", beds=2, area=50, price=12000000):
    return {"external_id": ext, "listing_status": status, "seller": {"account_id": seller} if seller else {},
            "image_dhashes": hashes, "images": [f"https://cdn.test/{ext}/{i}.jpg" for i in range(len(hashes))],
            "price_vnd": price, "district": district, "bedrooms": beds, "area_m2": area, "title": "t" + ext,
            "description": "d" + ext, "source_url": f"https://www.nhatot.com/{ext}.htm", "project": {"name": ""},
            "address": "x"}


def _files(tmp_path):
    rows = [
        _nt("1", 11, [H[0], H[1]]),
        _nt("2", 22, [H[0], H[2]]),                       # 1 photo shared with 1, same specs
        _nt("3", 33, [H[3], H[4]]),                       # same specs as 1, no shared photo
        _nt("4", 44, [H[5], H[6]], status="deleted"),     # deleted: never loaded
        _nt("5", 11, [H[1], H[7]]),                       # same seller as 1, shares H[1]
        _nt("6", None, [H[8], H[9]]),                     # no seller: dropped
    ]
    nt_path = tmp_path / "nt.json"
    nt_path.write_text(json.dumps(rows), encoding="utf-8")
    fb_path = tmp_path / "fb.db"
    conn = sqlite3.connect(fb_path)
    conn.execute("CREATE TABLE listings (id TEXT, source_post_id TEXT, title TEXT, excerpt TEXT, full_text TEXT,"
                 " price_vnd INT, bedrooms REAL, area_m2 REAL, district_std TEXT, phones TEXT, post_url TEXT,"
                 " image_urls TEXT, street_norm TEXT, qc_verdict TEXT)")
    conn.execute("CREATE TABLE image_phashes (post_id TEXT, img_index INT, phash TEXT)")

    def fb(pid, phones, hashes, qc="PASS", district="Hai Chau"):
        conn.execute("INSERT INTO listings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     ("grp:" + pid, pid, None, "ex", "full " + pid, 12000000, 2, 50, district, phones,
                      f"https://facebook.com/{pid}", json.dumps([f"https://r2.test/{pid}/{i}.jpg"
                                                                for i in range(len(hashes))]), "st", qc))
        for i, h in enumerate(hashes):
            conn.execute("INSERT INTO image_phashes VALUES (?,?,?)", (pid, i, h))

    fb("F1", "+84 905 111 222, 0909", [H[4], H[8]])       # shares H[4] with nhatot 3
    fb("F2", "0905111222", [H[9], H[6]])                  # same seller as F1 after normalising the phone
    fb("F3", "0900", [H[5], H[7]], qc="FAIL")             # qc FAIL: dropped
    conn.commit()
    conn.close()
    old = tmp_path / "old.jsonl"
    old.write_text(json.dumps({"left_id": "1", "right_id": "3", "label": 0}) + "\n", encoding="utf-8")
    return str(nt_path), str(fb_path), str(old)


def test_loaders_filter_and_normalise(tmp_path):
    nt_path, fb_path, _ = _files(tmp_path)
    nt = rs.load_nhatot(nt_path)
    assert sorted(r["ext_id"] for r in nt) == ["1", "2", "3", "5"]          # deleted and seller-less dropped
    assert {r["ext_id"] for r in rs.load_nhatot(nt_path, include_deleted=True)} == {"1", "2", "3", "4", "5"}
    fb = rs.load_facebook(fb_path)
    assert sorted(r["ext_id"] for r in fb) == ["F1", "F2"]
    assert {r["seller"] for r in fb} == {"fb:0905111222"}                  # +84 905 ... == 0905 ...


def test_loading_never_changes_the_source_files(tmp_path):
    nt_path, fb_path, old = _files(tmp_path)
    before = {p: (os.path.getmtime(p), os.path.getsize(p)) for p in (nt_path, fb_path, old)}
    rs.run(str(tmp_path / "o.jsonl"), nhatot_json=nt_path, fb_db=fb_path, old_labels=old)
    assert before == {p: (os.path.getmtime(p), os.path.getsize(p)) for p in (nt_path, fb_path, old)}
    assert not [f for f in os.listdir(tmp_path) if f.endswith(("-wal", "-journal", "-shm"))]


def test_old_labelled_pair_is_excluded_and_counted(tmp_path):
    nt_path, fb_path, old = _files(tmp_path)
    records = rs.eligible(rs.load_nhatot(nt_path) + rs.load_facebook(fb_path))
    pairs, stats = rs.build_pool(records, set())
    assert "nt:1|nt:3" in {p["pair_id"] for p in pairs}
    pairs, stats = rs.build_pool(records, rs.load_old_pairs(old))
    ids = {p["pair_id"] for p in pairs}
    assert "nt:1|nt:3" not in ids and stats["excluded_old"] == 1
    assert stats["ambiguous"] - stats["excluded_old"] == len(pairs)        # the two numbers must agree
    assert rs.load_old_pairs(old) == {frozenset(("1", "3"))}


def test_kinds_groups_and_combos(tmp_path):
    nt_path, fb_path, old = _files(tmp_path)
    records = rs.eligible(rs.load_nhatot(nt_path) + rs.load_facebook(fb_path))
    pairs, _ = rs.build_pool(records, rs.load_old_pairs(old))
    by = {p["pair_id"]: p for p in pairs}
    assert by["nt:1|nt:2"]["kind"] == "one_photo_rule_yes" and by["nt:1|nt:2"]["group"] == "cross_broker"
    assert by["nt:1|nt:5"]["group"] == "same_broker" and by["nt:1|nt:5"]["kind"] == "same_broker_photo"
    assert by["fb:F1|fb:F2"]["group"] == "same_broker" and by["fb:F1|fb:F2"]["source_combo"] == "facebook|facebook"
    assert by["fb:F1|nt:3"]["source_combo"] == "facebook|nhatot"
    assert all(p["same_broker"] == (p["group"] == "same_broker") for p in pairs)
    assert all(p["split"] in ("held_out", "train") for p in pairs)
    assert not [p for p in pairs if "nt:4" in p["pair_id"]]


def test_select_caps_listing_use_and_embeds_cards(tmp_path):
    nt_path, fb_path, old = _files(tmp_path)
    records = rs.eligible(rs.load_nhatot(nt_path) + rs.load_facebook(fb_path))
    by_uid = {r["uid"]: r for r in records}
    pairs, _ = rs.build_pool(records, rs.load_old_pairs(old))
    chosen = rs.select(pairs, by_uid, quota={("cross_broker", "nhatot|nhatot"): 5, ("same_broker", "nhatot|nhatot"): 5})
    assert chosen and {p["source_combo"] for p in chosen} == {"nhatot|nhatot"}
    use = {}
    for p in chosen:
        for uid in (p["a"], p["b"]):
            use[uid] = use.get(uid, 0) + 1
        assert p["cards"]["a"]["id"] == p["a"] and p["cards"]["a"]["urls"]
    assert max(use.values()) <= rs.PER_LISTING_CAP
    assert len({p["pair_id"] for p in chosen}) == len(chosen)


def test_main_rid_source_flag_writes_pairs_and_label_page_uses_cards(tmp_path, monkeypatch, capsys):
    nt_path, fb_path, old = _files(tmp_path)
    monkeypatch.setattr(rs, "NHATOT_JSON", nt_path)
    monkeypatch.setattr(rs, "FB_DB", fb_path)
    monkeypatch.setattr(rs, "OLD_LABELS", old)
    original = rs.run
    monkeypatch.setattr(rs, "run", lambda out, seed, deleted: original(out, seed, deleted, nt_path, fb_path, old))
    out = tmp_path / "pairs.jsonl"
    sp.main(["--source", "rid", "--out", str(out)])
    assert "cross_broker" in capsys.readouterr().out
    pairs = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
    pair = next(p for p in pairs if p["pair_id"] == "nt:1|nt:2")
    page = label_app.render_page(str(tmp_path / "does-not-exist.db"), pairs, {}, pair)   # no DB needed for RID pairs
    assert "Nhà Tốt" in page and "khác người bán" in page and 'referrerpolicy="no-referrer"' in page
    assert "https://cdn.test/1/0.jpg" in page and "Mở tin gốc" in page


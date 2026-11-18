"""LF0c: local photo copies, pair replacement when photos are missing, the /img route and the per-pair timing."""
import http.client
import json
import os
import sys
import threading
import time
from http.server import HTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from tools.kho_label import fetch_images as fi, image_store as store, label_app, rid_source as rs  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"x" * 50


def _card(uid, source="nhatot", n=7):
    return {"id": uid, "source": source, "urls": [f"https://cdn.test/{uid}/{i}.jpg" for i in range(n)],
            "price_vnd": 1, "district": "d", "bedrooms": 1, "area_m2": 1, "seller": "s", "status": None, "url": None,
            "title": "", "text": ""}


def test_sniff_and_resolve_block_traversal(tmp_path):
    assert store.sniff(JPG)[0] == "jpg" and store.sniff(b"<html>") is None
    assert store.sniff(b"RIFF1234WEBP")[0] == "webp" and store.sniff(b"RIFF1234WAVE") is None
    folder = tmp_path / "images" / "nt_1"
    folder.mkdir(parents=True)
    (folder / "0.jpg").write_bytes(JPG)
    (tmp_path / "secret.jpg").write_bytes(JPG)
    assert store.resolve("nt_1/0.jpg", str(tmp_path)).endswith("0.jpg")
    for bad in ("../secret.jpg", "nt_1/../../secret.jpg", "..%2f/0.jpg", "nt_1/0.jpg/x", "nt_1/0.exe", "/0.jpg", "nt_2/0.jpg"):
        assert store.resolve(bad, str(tmp_path)) is None


def test_download_listing_skips_bad_and_non_image(tmp_path):
    answers = {0: JPG, 1: None, 2: b"<html>404</html>"[:0] or None, 3: JPG}
    calls = []

    def fetch(url):
        calls.append(url)
        return answers[int(url.rsplit("/", 1)[1].split(".")[0])]
    urls = [f"https://cdn.test/a/{i}.jpg" for i in range(4)]
    ok, fail, size = store.download_listing("nt:9", urls, str(tmp_path), fetch=fetch, pause=0)
    assert (ok, fail, size) == (2, 2, 2 * len(JPG))
    assert store.local_indexes("nt:9", str(tmp_path)) == [0, 3]
    store.download_listing("nt:9", urls, str(tmp_path), fetch=fetch, pause=0)    # resume: copies are not fetched again
    assert len(calls) == 4 + 2


def test_fetch_one_rejects_non_https_and_non_image():
    assert store.fetch_one("http://x/a.jpg") is None

    class Resp:
        def __init__(self, data):
            self.data = data

        def read(self, n=-1):
            return self.data

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    assert store.fetch_one("https://x/a.jpg", opener=lambda req, timeout: Resp(JPG)) == JPG
    assert store.fetch_one("https://x/a.jpg", opener=lambda req, timeout: Resp(b"<html>")) is None


def _pool():
    """Nha Tot pairs nt:i|nt:i+1 (cross seller), one source combo, so replacement is easy to follow."""
    by_uid, pairs = {}, []
    for i in range(8):
        by_uid[f"nt:{i}"] = {"uid": f"nt:{i}", "source": "nhatot", "seller": f"s{i}", "status": "active", "url": None,
                             "title": "", "text": "", "urls": [f"https://cdn.test/{i}/{k}.jpg" for k in range(7)],
                             "parsed": {}}
    for i in range(7):
        a, b = f"nt:{i}", f"nt:{i + 1}"
        pairs.append({"pair_id": f"{a}|{b}", "a": a, "b": b, "same_broker": False, "group": "cross_broker",
                      "source_combo": "nhatot|nhatot", "kind": "same_specs_no_photo", "priority": 60 - i,
                      "split": "train", "reason": "r", "rule_f_same": False})
    return pairs, by_uid


def test_select_all_pairs_are_the_test_set_and_quota_matches_the_brief():
    assert sum(v for (g, _), v in rs.QUOTA.items() if g == "cross_broker") == 100
    assert sum(v for (g, _), v in rs.QUOTA.items() if g == "same_broker") == 40
    assert rs.QUOTA[("cross_broker", "nhatot|nhatot")] + rs.QUOTA[("cross_broker", "facebook|facebook")] \
        + rs.QUOTA[("cross_broker", "facebook|nhatot")] == 100
    assert rs.QUOTA[("same_broker", "nhatot|nhatot")] == rs.QUOTA[("same_broker", "facebook|facebook")] == 20
    pairs, by_uid = _pool()
    chosen = rs.select(pairs, by_uid, quota={("cross_broker", "nhatot|nhatot"): 3})
    assert len(chosen) == 3 and {p["split"] for p in chosen} == {"bo_kiem"}


def test_refill_replaces_pairs_with_ads_that_have_under_two_photos_keeping_quota():
    pairs, by_uid = _pool()
    quota = {("cross_broker", "nhatot|nhatot"): 3}
    good = {"nt:0": 7, "nt:1": 1, "nt:2": 2, "nt:3": 7, "nt:4": 0, "nt:5": 7, "nt:6": 3, "nt:7": 7}
    asked = []

    def ensure(uid, urls):
        asked.append(uid)
        return good[uid]
    initial, final, bad, tried = fi.refill(pairs, by_uid, ensure, quota)
    assert [p["pair_id"] for p in initial] == ["nt:0|nt:1", "nt:1|nt:2", "nt:2|nt:3"]
    assert bad == {"nt:1", "nt:4"}                       # 1 and 0 photos fail; exactly 2 is enough
    assert len(final) == 3                               # quota kept
    ids = {u for p in final for u in (p["a"], p["b"])}
    assert not ids & bad and all(good[u] >= store.MIN_OK_IMAGES for u in ids)
    assert len(asked) == len(set(asked))                 # each ad is downloaded once only
    assert {p["pair_id"] for p in initial} - {p["pair_id"] for p in final} == {"nt:0|nt:1", "nt:1|nt:2"}
    assert fi.by_class(final) == {"cross_broker|nhatot|nhatot": 3}


def test_facebook_ads_are_never_downloaded():
    pairs, by_uid = _pool()
    by_uid["nt:1"]["source"] = "facebook"
    asked = []
    fi.refill(pairs, by_uid, lambda uid, urls: asked.append(uid) or 7, {("cross_broker", "nhatot|nhatot"): 1})
    assert "nt:1" not in asked


def test_page_uses_local_copy_else_link(tmp_path):
    folder = tmp_path / "images" / "nt_5"
    folder.mkdir(parents=True)
    (folder / "0.jpg").write_bytes(JPG)
    (folder / "2.jpg").write_bytes(JPG)
    item = label_app.item_from_card(_card("nt:5"))
    page = label_app.render_listing(item, str(tmp_path))
    assert "/img/nt_5/0.jpg" in page and "/img/nt_5/2.jpg" in page and "cdn.test" not in page
    assert "ảnh hết hạn" not in page
    other = label_app.render_listing(label_app.item_from_card(_card("nt:6")), str(tmp_path))
    assert "https://cdn.test/nt:6/0.jpg" in other and "ảnh hết hạn" in other        # no copy: falls back to the link
    fb = label_app.render_listing(label_app.item_from_card(_card("fb:1", "facebook")), str(tmp_path))
    assert "https://cdn.test/fb:1/0.jpg" in fb


def _serve(tmp_path, pairs):
    pairs_path, labels_path = tmp_path / "p.jsonl", tmp_path / "l.jsonl"
    pairs_path.write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    server = HTTPServer(("127.0.0.1", 0), label_app.make_handler("x.db", str(pairs_path), str(labels_path), str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, labels_path


def _req(server, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
    conn.request(method, path, body, {"Content-Type": "application/x-www-form-urlencoded"} if body else {})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, resp.getheader("Content-Type"), data


def test_img_route_serves_only_copies_and_labels_get_start_end_seconds(tmp_path):
    folder = tmp_path / "images" / "nt_5"
    folder.mkdir(parents=True)
    (folder / "0.jpg").write_bytes(JPG)
    (tmp_path / "secret.txt").write_text("no")
    pair = {"pair_id": "nt:5|fb:1", "a": "nt:5", "b": "fb:1", "group": "cross_broker", "split": "bo_kiem",
            "reason": "r", "cards": {"a": _card("nt:5"), "b": _card("fb:1", "facebook")}}
    server, labels_path = _serve(tmp_path, [pair])
    try:
        assert _req(server, "GET", "/img/nt_5/0.jpg")[:2] == (200, "image/jpeg")
        assert _req(server, "GET", "/img/nt_5/0.jpg")[2] == JPG
        assert _req(server, "GET", "/img/../secret.txt")[0] == 404
        assert _req(server, "GET", "/img/nt_5/../../secret.txt")[0] == 404
        assert _req(server, "GET", "/img/nt_9/0.jpg")[0] == 404
        assert server.server_address[0] == "127.0.0.1"
        _req(server, "GET", "/")
        time.sleep(0.05)
        _req(server, "GET", "/")                                  # reload does not reset the start time
        time.sleep(0.05)
        status, _, _ = _req(server, "POST", "/label", "pair_id=nt%3A5%7Cfb%3A1&label=same")
        assert status == 303
    finally:
        server.shutdown()
    row = json.loads(labels_path.read_text(encoding="utf-8").splitlines()[0])
    assert row["label"] == "same" and row["split"] == "bo_kiem"
    assert row["started_at"] < row["ended_at"] or row["started_at"] == row["ended_at"]
    assert len(row["started_at"]) == 25 and len(row["ended_at"]) == 25            # ISO with offset
    assert 0.1 <= row["seconds"] < 5


def test_append_label_seconds_computed_and_none_without_start(tmp_path):
    path = str(tmp_path / "l.jsonl")
    pair = {"pair_id": "a|b", "a": "a", "b": "b"}
    label_app.append_label(path, pair, "skip", started=1.7e9, ended=1.7e9 + 12.34)
    label_app.append_label(path, pair, "skip")
    first, second = [json.loads(x) for x in open(path, encoding="utf-8")]
    assert first["seconds"] == 12.3 and first["started_at"] and first["ended_at"]
    assert second["seconds"] is None and second["started_at"] is None and second["ended_at"]

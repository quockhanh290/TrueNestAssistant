"""DUPUPDATE2-L2 acceptance (Opus, round 0, 17/11/2026). Spec: D:/TrueNest/handoff-2026-11-17/dupupdate2-spec.md
sections 4, 5, 6.  ACCEPTANCE FILE (R21): the coder must not edit, rename, skip or xfail anything here; make the
tests pass by changing product code only.

Owner decision (Khanh 17/11): "xác nhận với môi giới trước khi lưu".
  1. Table web_photo_hashes(url, broker_id, dhash, phash, created_at) is written ONLY by the server, when it receives
     POST /api/photos.  A hash sent by the browser (query of /api/photos, or fields of POST /api/listings) is ignored.
  2. Web create whose photos match a photo of a home of the SAME broker (bot home with hashes, or web home) -> 409
     duplicate_listing + candidates; nothing is saved.
  3. Same photos but the old home belongs to ANOTHER broker -> no 409.
  4. Broker B sends a URL uploaded by broker A -> A's hash is not used (lookup by url + broker_id).
  5. Old photos from before L2 (URL not in the table) -> old behaviour: no false 409, no 500.
  6. A web draft (draft/pending_info) completed by PUT /api/listing/<id> that duplicates an old home -> 409 of the same
     shape; the draft stays a draft.  The same PUT with top-level body key duplicate_action="new" -> submitted.
  7. Photos added to an existing web home (PUT photo_add_urls), then the bot finalises a home with the same photos ->
     duplicate found.
  8. Bot = web: same photo set -> same duplicate verdict whatever made the old home and whatever makes the new one.

Real path: real webapp.server routes on 127.0.0.1 with signed initData (tests/acceptance/sec1 harness, which reuses
the rawdesc World: own temp SQLite, no network, no AI).  Photos are REAL RentInDanang photos (E2E_RID_PHOTOS, default
photos/ of the main checkout), never flat colour images.  R2 is off; PHOTO_DIR is a temp folder.
The bot side is the shared finaliser the bot uses: a draft with the photo hashes the bot computes
(prepare_photo_bytes + dHash/pHash of the prepared bytes, as fetch_photo_sync does), stored with db.add_photo_hash,
then write_core.submit_listing(duplicate_action="ask").
Never import this file outside pytest (db.init_db has side effects).
"""
import os
import pathlib
import sqlite3
import sys
import tempfile
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE.parent / "sec1"
for p in (str(SEC1), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401  (web fixtures)
from rawdesc_harness import BROKER, OTHER  # noqa: E402

RID_DIR = os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"
TABLE = "web_photo_hashes"

# The old home (made first) and the incoming home share bedrooms (DUPFIX2 L5) but nothing else that the text or
# strict-fields rules could match: only the photos can say "same home".
OLD_FIELDS = {"district": "Sơn Trà", "building_name": "OLDLHAI", "bedrooms": 2.0, "bathrooms": 1.0,
              "property_type": "apartment", "furnishing": "full", "available_from": "2026-12-01",
              "min_lease_months": 6, "deposit_months": 1, "pet_policy": "not_allowed",
              "primary_phone": "0905123456", "price_vnd": 9_400_000.0}
# DUPFIX3 (20/11): two different building names now cancel a photo match (Ocean View vs Monarchy), so the incoming
# post names no building -- a repost where the broker left the building out, not a second building.
NEW_FIELDS = dict(OLD_FIELDS, building_name=None, price_vnd=15_500_000.0, street="Lê Đức Thọ")


# ---------------------------------------------------------------- real photos
_PICKED = []


def _dist(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def bot_hashes(raw):
    """dHash + pHash exactly as the bot gets them (fetch_photo_sync: prepare, then hash the prepared bytes)."""
    from media import photos
    data, _compressed, reason = photos.prepare_photo_bytes(raw)
    assert not reason, reason
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return photos.compute_dhash(tmp), photos.compute_phash(tmp)
    finally:
        os.unlink(tmp)


def real_photos(n):
    """n real RID photos [{"name", "bytes", "dhash", "phash"}], every pair >= 20 bits apart on both hashes."""
    if len(_PICKED) < n:
        if not os.path.isdir(RID_DIR):
            pytest.fail(f"RID photo folder missing: {RID_DIR} (set E2E_RID_PHOTOS)")
        names = sorted(f for f in os.listdir(RID_DIR)
                       if f.lower().endswith(".jpg") and not f.lower().endswith(".thumb.jpg"))
        for name in names[:400]:
            if len(_PICKED) >= 6:
                break
            if any(c["name"] == name for c in _PICKED):
                continue
            with open(os.path.join(RID_DIR, name), "rb") as f:
                raw = f.read()
            if len(raw) < 20_000:
                continue
            dh, ph = bot_hashes(raw)
            if not dh or not ph or not 12 <= bin(int(dh, 16)).count("1") <= 52:
                continue
            if any(_dist(dh, c["dhash"]) < 20 or _dist(ph, c["phash"]) < 20 for c in _PICKED):
                continue
            _PICKED.append({"name": name, "bytes": raw, "dhash": dh, "phash": ph})
    assert len(_PICKED) >= n, f"only {len(_PICKED)} usable RID photos"
    return _PICKED[:n]


# ---------------------------------------------------------------- world helpers
@pytest.fixture
def w(app, monkeypatch, tmp_path):
    from media import photos
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    return app


def broker(w, uid):
    w.db.get_or_create_broker(uid, username=f"l2_{uid}", display_name=f"L2 {uid}", path=w.path)
    return uid


def upload(w, uid, pic, query=""):
    code, body = w.call("POST", "/api/photos" + query, uid, raw=pic["bytes"], ctype="image/jpeg")
    assert code == 201 and body.get("url"), ("upload must work", code, body)
    return body["url"]


def bot_home(w, uid, pics, *, fields=OLD_FIELDS, status="submitted", hashes=True):
    """A home made in the bot: Telegram photos, hashes stored the bot way (key = telegram:<file_id>)."""
    fids = [f"AgADl2{uid}{i}{p['name'][:8]}" for i, p in enumerate(pics)]
    lid = w.db.create_listing(uid, raw_text=f"{fields.get('building_name')} bot {uid} " + "x" * 30,
                              photo_file_ids=fids, parsed=dict(fields), status=status, path=w.path)
    if hashes:
        for fid, p in zip(fids, pics):
            w.db.add_photo_hash(lid, f"telegram:{fid}", p["dhash"], p["phash"], path=w.path)
    return lid


def bot_incoming(w, uid, pics, fields=NEW_FIELDS):
    """The bot finalises a new home with these photos; returns the id of the old home it calls a duplicate."""
    from listings import write_core
    lid = bot_home(w, uid, pics, fields=fields, status="draft")
    res = write_core.submit_listing(uid, lid, source="bot", duplicate_action="ask", check_missing=True)
    if res.get("kind") == "possible_duplicate":
        return str((res.get("duplicate") or {}).get("id"))
    return None


def web_post(w, uid, urls, fields=NEW_FIELDS, **extra):
    body = {"fields": {**fields, "photo_add_urls": list(urls)}}
    body.update(extra)
    return w.call("POST", "/api/listings", uid, body)


def web_home(w, uid, pics, fields=OLD_FIELDS):
    code, body = web_post(w, uid, [upload(w, uid, p) for p in pics], fields=fields)
    assert code == 201, ("making the old web home must work", code, body)
    return body["id"]


def cand_ids(body):
    return [str(c.get("id")) for c in (body.get("candidates") or [])] if isinstance(body, dict) else []


def live(w, uid):
    return [r for r in w.db.list_broker_listings(uid, limit=200, path=w.path) if r["status"] != "deleted"]


def table_rows(w):
    with closing(sqlite3.connect(w.path)) as conn:
        conn.row_factory = sqlite3.Row
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if TABLE not in names:
            pytest.fail(f"bảng {TABLE} chưa có: POST /api/photos chưa lưu mã ảnh ở máy chủ (spec mục 4)")
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({TABLE})")}
        need = {"url", "broker_id", "dhash", "phash", "created_at"}
        assert need <= cols, f"{TABLE} thiếu cột {sorted(need - cols)}"
        return [dict(r) for r in conn.execute(f"SELECT * FROM {TABLE}")]


# ================================================================= 1. table written by the server only
def test_1_upload_writes_server_hash_row_and_ignores_client_hash(w):
    p1, p2 = real_photos(2)
    url = upload(w, BROKER, p1)
    fake_d, fake_p = p2["dhash"], p2["phash"]                    # a client lying with another photo's codes
    url2 = upload(w, BROKER, p1, query=f"?dhash={fake_d}&phash={fake_p}")
    rows = {r["url"]: r for r in table_rows(w)}
    assert url in rows and url2 in rows, f"mỗi lần tải lên phải có một dòng: {sorted(rows)}"
    for u in (url, url2):
        r = rows[u]
        assert int(r["broker_id"]) == BROKER, r
        assert r["dhash"] and _dist(r["dhash"], p1["dhash"]) <= 5, ("dHash do máy chủ tính từ ảnh", r)
        assert r["phash"] and _dist(r["phash"], p1["phash"]) <= 5, ("pHash do máy chủ tính từ ảnh", r)
        assert r["dhash"] != fake_d and r["phash"] != fake_p, "hash trình duyệt gửi kèm phải bị bỏ qua"
        assert r["created_at"], r


def test_1b_client_hash_in_create_body_is_not_evidence(w):
    """A browser that sends the codes of an old photo with a URL it never uploaded must not get a photo match."""
    p1, p2 = real_photos(2)
    old = bot_home(w, BROKER, [p1, p2])
    fake = {"https://example.com/l2-fake/1.jpg": p1["dhash"], "https://example.com/l2-fake/2.jpg": p2["dhash"]}
    code, body = web_post(w, BROKER, list(fake), fields={**NEW_FIELDS, "photo_hashes": fake})
    assert code != 409, f"hash từ trình duyệt không phải bằng chứng ảnh: {code} {body}"
    assert code < 500, (code, body)
    code, body = web_post(w, BROKER, list(fake), dhashes=list(fake.values()))
    assert code != 409 and code < 500, f"khoá lạ ở thân không được dùng làm mã ảnh: {code} {body}"
    assert all(r["id"] == old or not (r.get("photo_hashes") or {}) for r in live(w, BROKER)), \
        "không căn nào được lưu mã ảnh do trình duyệt gửi"


# ================================================================= 2. same broker, same photos -> 409
def test_2_web_create_matching_bot_home_photos_answers_409(w):
    p1, p2 = real_photos(2)
    old = bot_home(w, BROKER, [p1, p2])
    urls = [upload(w, BROKER, p) for p in (p1, p2)]
    code, body = web_post(w, BROKER, urls)
    assert code == 409, f"ảnh trùng căn bot cùng môi giới phải 409, được {code}: {body.get('status') if isinstance(body, dict) else body}"
    assert body.get("error") == "duplicate_listing", body
    assert str(old) in cand_ids(body), (old, body.get("candidates"))
    assert [r["id"] for r in live(w, BROKER)] == [old], "lần bị 409 không được lưu căn mới"


def test_2b_web_create_matching_web_home_photos_answers_409(w):
    p1, p2 = real_photos(2)
    old = web_home(w, BROKER, [p1, p2])
    urls = [upload(w, BROKER, p) for p in (p1, p2)]             # same photos uploaded again (new URLs)
    code, body = web_post(w, BROKER, urls)
    assert code == 409, f"ảnh trùng căn web cùng môi giới phải 409, được {code}"
    assert body.get("error") == "duplicate_listing" and str(old) in cand_ids(body), body
    assert [r["id"] for r in live(w, BROKER)] == [old]
    code, body = web_post(w, BROKER, urls, duplicate_action="new")
    assert code == 201 and body.get("status") == "submitted", ("Vẫn tạo mới phải tạo được", code, body)


# ================================================================= 3. other broker -> no 409
def test_3_same_photos_of_another_broker_is_not_a_duplicate(w):
    p1, p2 = real_photos(2)
    bot_home(w, OTHER, [p1, p2])
    urls = [upload(w, BROKER, p) for p in (p1, p2)]
    code, body = web_post(w, BROKER, urls)
    assert code == 201 and body.get("status") == "submitted", (code, body)


# ================================================================= 4. a URL uploaded by another broker carries no hash
def test_4_url_uploaded_by_another_broker_gives_no_hash(w):
    p1, p2 = real_photos(2)
    bot_home(w, BROKER, [p1, p2])
    urls_of_other = [upload(w, OTHER, p) for p in (p1, p2)]
    code, body = web_post(w, BROKER, urls_of_other)
    assert code == 201, f"mã ảnh tra theo url + broker_id; ảnh của người khác không được dùng: {code} {body}"
    new = [r for r in live(w, BROKER) if str(r["id"]) == str(body.get("id"))]
    assert new and not (new[0].get("photo_hashes") or {}), "căn của B không được nhận mã ảnh A tải lên"


# ================================================================= 5. photos from before L2
def test_5_legacy_urls_without_row_keep_old_behaviour(w):
    p1, p2 = real_photos(2)
    old = bot_home(w, BROKER, [p1, p2])
    legacy = ["https://example.com/l2-legacy/1.jpg", "/media/" + "0" * 32 + ".jpg"]
    code, body = web_post(w, BROKER, legacy)
    assert code == 201 and body.get("status") == "submitted", f"ảnh cũ không có mã: không 409 nhầm, không 500: {code} {body}"
    # a legacy web home (no codes) and a new web save with the same legacy URL but other fields: still fine
    code, body = web_post(w, BROKER, legacy[:1], fields=dict(NEW_FIELDS, building_name="BACHAN", price_vnd=21_000_000.0))
    assert code == 201, (code, body)
    assert str(old) in [str(r["id"]) for r in live(w, BROKER)]


# ================================================================= 6. web draft completed on the web
def _draft(w, uid, fields):
    """A draft opened on the web (bot handoff shape): no photos, deposit missing -> pending_info."""
    parsed = {k: v for k, v in fields.items() if k != "deposit_months"}
    return w.db.create_listing(uid, raw_text="", parsed=parsed, status="pending_info",
                               missing_fields=["deposit_months", "photos"], path=w.path)


def _put(w, uid, lid, fields, **top):
    body = {"fields": fields}
    body.update(top)
    return w.call("PUT", f"/api/listing/{lid}", uid, body)


def test_6_web_draft_duplicate_by_fields_answers_409_then_new_submits(w):
    """Isolates the "ask" change of section 5: the old home has no photo codes, the fields rule decides."""
    old = bot_home(w, BROKER, [real_photos(1)[0]], hashes=False)
    draft = _draft(w, BROKER, OLD_FIELDS)                       # same bedrooms, price, building as the old home
    code, body = _put(w, BROKER, draft, {"deposit_months": 1, "photo_add_urls": ["https://example.com/l2-draft/1.jpg"]})
    assert code == 409, f"nháp hoàn tất mà trùng căn cũ phải 409 (đang gọi duplicate_action='new'), được {code}"
    assert body.get("error") == "duplicate_listing" and str(old) in cand_ids(body), body
    row = w.db.get_listing(draft, path=w.path)
    assert row and row["status"] in ("draft", "pending_info"), f"nháp phải còn, chưa đăng: {row and row['status']}"
    code, body = _put(w, BROKER, draft, {}, duplicate_action="new")   # expected body: top-level duplicate_action
    assert code == 200, (code, body)
    assert w.db.get_listing(draft, path=w.path)["status"] == "submitted", "Vẫn tạo mới phải đăng nháp"


def test_6b_web_draft_duplicate_by_photo_answers_409(w):
    p1, p2 = real_photos(2)
    old = bot_home(w, BROKER, [p1, p2])
    draft = _draft(w, BROKER, NEW_FIELDS)
    urls = [upload(w, BROKER, p) for p in (p1, p2)]
    code, body = _put(w, BROKER, draft, {"deposit_months": 1, "photo_add_urls": urls})
    assert code == 409, f"nháp có ảnh trùng căn cũ phải 409, được {code}"
    assert body.get("error") == "duplicate_listing" and str(old) in cand_ids(body), body
    assert w.db.get_listing(draft, path=w.path)["status"] in ("draft", "pending_info")


# ================================================================= 7. photos added to a web home, then the bot
def test_7_photos_added_on_web_edit_are_found_by_the_bot(w):
    p1, p2, p3 = real_photos(3)
    web = web_home(w, BROKER, [p3], fields=OLD_FIELDS)
    urls = [upload(w, BROKER, p) for p in (p1, p2)]
    code, body = _put(w, BROKER, web, {"photo_add_urls": urls})
    assert code == 200, (code, body)
    codes = list((w.db.get_listing(web, path=w.path).get("photo_hashes") or {}).values())
    assert len(codes) >= 3, f"căn web phải có mã của mọi ảnh (1 lúc tạo + 2 lúc sửa), có {len(codes)}"
    assert bot_incoming(w, BROKER, [p1, p2]) == str(web), "bot phải bắt trùng với ảnh vừa thêm trên web"


# ================================================================= 8. bot = web
def test_8_bot_equals_web_on_same_photo_set(w):
    p1, p2 = real_photos(2)
    got, uid = {}, 7400
    for old_kind in ("bot", "web"):
        for new_kind in ("bot", "web"):
            uid += 1
            broker(w, uid)                                       # own broker: photos never "common" (>= 3 homes)
            old = bot_home(w, uid, [p1, p2]) if old_kind == "bot" else web_home(w, uid, [p1, p2])
            if new_kind == "bot":
                found = bot_incoming(w, uid, [p1, p2])
            else:
                code, body = web_post(w, uid, [upload(w, uid, p) for p in (p1, p2)])
                found = str(cand_ids(body)[0]) if code == 409 and cand_ids(body) else None
            got[f"cũ {old_kind} -> mới {new_kind}"] = found == str(old)
    assert all(got.values()), f"bot = web: cùng bộ ảnh phải cùng kết quả trùng: {got}"


# ================================================================= mutations (for the gate, after L2 is coded)
def mutation_guide():
    """Not a test.  After L2 is green, the gate runs each mutation with monkeypatch (or a throwaway edit) and
    re-runs this file; every mutation must turn at least the named tests red.

    M1 "bỏ ghi bảng": make the write into web_photo_hashes a no-op in the /api/photos handler, e.g.
       monkeypatch the new writer (db.<module>.save_web_photo_hash or whatever L2 names it) to `lambda *a, **k: None`.
       -> red: test_1_upload_writes_server_hash_row_and_ignores_client_hash, test_2_*, test_2b_*, test_6b_*,
          test_7_*, test_8_* (web cases).
    M2 "bỏ add_photo_hash" on the web save path: monkeypatch the call in webapp/api.py create_listing/update_listing
       (e.g. `monkeypatch.setattr(api.db, "add_photo_hash", lambda *a, **k: False)` inside a web-only test, since
       the bot helper here also uses db.add_photo_hash through w.db; or delete the line in api.py).
       -> red: test_2b_* (old web home has no codes), test_7_* (codes count), test_8_* (cũ web cases).
       (If L2 passes the codes straight to find_duplicate_listing without storing them, test_7 and test_8 still go red.)
    M3 "đổi lại new ở nháp": put duplicate_action="new" back in api.update_listing's draft hand-off.
       -> red: test_6_web_draft_duplicate_by_fields_answers_409_then_new_submits, test_6b_*.
    M4 "tra theo url, bỏ broker_id": look the table up by url only.
       -> red: test_4_url_uploaded_by_another_broker_gives_no_hash.
    M5 "tin hash từ trình duyệt": take ?dhash/&phash from the /api/photos query.
       -> red: test_1_upload_writes_server_hash_row_and_ignores_client_hash.
    """

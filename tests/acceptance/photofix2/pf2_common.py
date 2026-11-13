"""Shared helpers for the PHOTOFIX2 acceptance tests (Opus, round 0, 12/11/2026).

Spec: .coord/photofix2/spec.md. ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything
in this folder; make the tests pass in product code. If a test looks wrong, stop and report file:line and the reason.

Every test gets a fresh temporary SQLite file (never broker_bot.db) and a fresh PHOTO_DIR. Never import this file
outside pytest (importing the app before a test points it at a database; see feedback 07/11).
Network is faked at ONE boundary, urllib.request.urlopen (same shape as tests/acceptance/photoinv/pi_harness.py):
Telegram getFile + file download answer real RID photo bytes; Cloudflare R2 PUT/HEAD is an in-memory bucket that can
be told to fail. Nothing reaches the network.
Photos are REAL RentInDanang photos (E2E_RID_PHOTOS, default photos/ of the main checkout), chosen from
scripts/e2e/fixtures/rid_photo_manifest.json so every pair is far apart; never flat pictures (feedback 11/11).
"""
import asyncio
import http.client
import itertools
import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="photofix2_"), "import.db"))
os.environ["LISTING_AI"] = "0"
os.environ.pop("R2_PHOTOS_ENABLED", None)

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT), str(ROOT / "webapp")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core import config  # noqa: E402
import db  # noqa: E402
from media import listing_photos  # noqa: E402
from media import photos  # noqa: E402

BROKER = 7801
BROKER_B = 7802
BOT_TOKEN = "777000:PHOTOFIX2-TEST-TOKEN"
R2_BASE = "https://pub-photofix2-test.r2.dev"
RID_DIR = os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"
MANIFEST = ROOT / "scripts" / "e2e" / "fixtures" / "rid_photo_manifest.json"

PARSED = {"district": "Sơn Trà", "street": "Đường Hồ Nghinh", "bedrooms": 2, "price_vnd": 12_000_000,
          "property_type": "apartment", "area_m2": 60}
OTHER = {"district": "Hải Châu", "street": "Đường Bạch Đằng", "bedrooms": 4, "price_vnd": 40_000_000,
         "property_type": "house", "area_m2": 200}

_SEQ = itertools.count(1)
_RID = []


def fresh_db(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "photofix2.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setenv("PHOTO_DIR", os.path.join(str(tmp_path), "media"))
    monkeypatch.setattr(config, "BOT_TOKEN", BOT_TOKEN, raising=False)
    db.init_db()
    for uid in (BROKER, BROKER_B):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, tier="premium", pronoun="chị")
        db.set_broker_phone(uid, "0905123456")
    photos._fetch_cache.clear()
    return path


def _dist(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def rid_photos(n):
    """n real RID photos: [{"file", "path", "bytes", "dhash", "phash"}], every pair >= 20 bits apart."""
    if len(_RID) < n:
        if not os.path.isdir(RID_DIR):
            raise AssertionError(f"RID photo folder missing: {RID_DIR} (set E2E_RID_PHOTOS)")
        pool = json.loads(MANIFEST.read_text(encoding="utf-8"))["photos"]
        chosen = list(_RID)
        for item in pool:
            if len(chosen) >= 12:
                break
            path = os.path.join(RID_DIR, item["file"])
            if not os.path.isfile(path) or any(item["file"] == c["file"] for c in chosen):
                continue
            dh, ph = photos.compute_dhash(path), photos.compute_phash(path)
            if not dh or not ph or not 12 <= bin(int(dh, 16)).count("1") <= 52:
                continue
            if any(_dist(dh, c["dhash"]) < 20 or _dist(ph, c["phash"]) < 20 for c in chosen):
                continue
            with open(path, "rb") as f:
                chosen.append({"file": item["file"], "path": path, "bytes": f.read(), "dhash": dh, "phash": ph})
        _RID[:] = chosen
    assert len(_RID) >= n, f"only {len(_RID)} usable RID photos"
    return _RID[:n]


def listing_with_photos(pics, uid=BROKER, status="submitted", parsed=None, web=True):
    """A listing whose entries carry a Telegram file id AND (web=True) a stored URL, hashes under that URL,
    exactly as photo_store._upload_entry leaves a stored photo (photo_store.py:51-59)."""
    n = next(_SEQ)
    made = []
    for i in range(len(pics)):   # stable entry ids, as the bot writes them (listing_photos.add_entry)
        made = listing_photos.add_entry(made, telegram_file_id=f"pf2_{n}_{i}",
                                        web_url=f"https://example.com/pf2/{n}/{i}.jpg" if web else None)
    lid = db.create_listing(uid, status=status, parsed=dict(parsed or PARSED),
                            raw_text=f"PHOTOFIX2 fixture R{n} " + "x" * 40, photos=made)
    if web:
        for entry, pic in zip(listing_photos.list_entries(db.get_listing(lid)), pics):
            db.add_photo_hash(lid, entry["web_url"], pic["dhash"], pic["phash"])
    return lid


def entries(lid):
    return listing_photos.list_entries(db.get_listing(lid))


def hash_keys(lid):
    row = db.get_listing(lid)
    return set(row.get("photo_hashes") or {}) | set(row.get("photo_phashes") or {})


def hash_values(lid):
    row = db.get_listing(lid)
    return set((row.get("photo_hashes") or {}).values()) | set((row.get("photo_phashes") or {}).values())


def groups(lid):
    row = db.get_listing(lid)
    dh, ph = dict(row.get("photo_hashes") or {}), dict(row.get("photo_phashes") or {})
    return [tuple(v for v in (dh.get(k), ph.get(k)) if v) for k in dict.fromkeys(list(dh) + list(ph))]


def named(result):
    if not result:
        return set()
    return {result["id"]} | {c["id"] for c in (result.get("candidates") or [])}


# ---------------------------------------------------------------- network boundary
class _Resp:
    def __init__(self, body, ctype="application/json"):
        self._body, self.status, self.headers = body, 200, {"Content-Type": ctype}

    def read(self, *_a):
        return self._body

    def getcode(self):
        return 200

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


class FakeNet:
    """Telegram + R2 behind urllib.request.urlopen.

    tg: file_id -> bytes (a file id in tg_down fails getFile). r2_down=True fails every R2 call with HTTP 500;
    r2_fail_next=k fails the next k PUTs of an ORIGINAL object (thumbnails ``*.thumb.jpg`` never fail on purpose).
    """

    def __init__(self):
        self.tg, self.tg_down = {}, set()
        self.r2_objects, self.r2_puts = {}, []
        self.r2_down, self.r2_fail_next = False, 0
        self._lock = threading.Lock()

    def urlopen(self, url, data=None, timeout=None, **_kw):
        body, verb = data, ("PUT" if data is not None else "GET")
        if isinstance(url, urllib.request.Request):
            body = url.data if url.data is not None else data
            verb = url.get_method()
            url = url.full_url
        parsed = urlparse(str(url))
        if parsed.netloc == "api.cloudflare.com" and "/r2/buckets/" in parsed.path:
            key = parsed.path.split("/objects/", 1)[-1]
            with self._lock:
                if verb == "PUT":
                    self.r2_puts.append(key)
                if self.r2_down:
                    raise urllib.error.HTTPError(str(url), 500, "r2 down", {}, None)
                if verb == "PUT" and self.r2_fail_next and not key.endswith(".thumb.jpg"):
                    self.r2_fail_next -= 1
                    raise urllib.error.HTTPError(str(url), 503, "r2 busy", {}, None)
                if verb == "PUT":
                    self.r2_objects[key] = body
                    return _Resp(b"{}")
                if key in self.r2_objects:
                    return _Resp(b"", "application/octet-stream")
            raise urllib.error.HTTPError(str(url), 404, "no such key", {}, None)
        if parsed.netloc != "api.telegram.org":
            raise urllib.error.URLError(f"network blocked in test: {url}")
        if parsed.path.endswith("/getFile"):
            fid = (parse_qs(parsed.query).get("file_id") or [None])[0]
            if fid not in self.tg or fid in self.tg_down:
                return _Resp(json.dumps({"ok": False, "description": "Bad Request: wrong file_id"}).encode())
            return _Resp(json.dumps({"ok": True, "result": {"file_id": fid, "file_path": f"photos/{fid}.jpg"}}).encode())
        if "/file/bot" in parsed.path:
            fid = parsed.path.rsplit("/", 1)[-1][:-len(".jpg")]
            if fid not in self.tg or fid in self.tg_down:
                raise urllib.error.HTTPError(str(url), 404, "not found", {}, None)
            return _Resp(self.tg[fid], "image/jpeg")
        raise urllib.error.URLError(f"unexpected Telegram call: {url}")

    def puts_of(self, prefix_free_name):
        with self._lock:
            return sum(1 for key in self.r2_puts if key.endswith(prefix_free_name))


def install_net(monkeypatch, tmp_path, net, r2=True):
    monkeypatch.setattr(urllib.request, "urlopen", net.urlopen)
    if r2:
        token_file = os.path.join(str(tmp_path), "r2_token.txt")
        with open(token_file, "w", encoding="utf-8") as f:
            f.write("fake-r2-token")
        for key, value in {"R2_ACCOUNT_ID": "abc123def456", "R2_TOKEN_FILE": token_file,
                           "R2_BUCKET": "truenest-images", "R2_PUBLIC_BASE": R2_BASE}.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(photos, "R2_ENABLED", True)
    # Spec 1.1: the waits between R2 attempts are a module tuple; tests never sleep for real.
    monkeypatch.setattr(photos, "R2_PUT_DELAYS", (0, 0, 0, 0, 0), raising=False)


def telegram_listing(net, pics, uid=BROKER, status="submitted"):
    """A listing whose photos are still only in Telegram (what the bot writes on receipt)."""
    n = next(_SEQ)
    fids = []
    for i, pic in enumerate(pics):
        fid = f"tg_{n}_{i}"
        net.tg[fid] = pic["bytes"]
        fids.append(fid)
    made = []
    for fid in fids:
        made = listing_photos.add_entry(made, telegram_file_id=fid)
    lid = db.create_listing(uid, status=status, parsed=dict(PARSED),
                            raw_text=f"PHOTOFIX2 telegram R{n} " + "x" * 40, photos=made)
    return lid, fids


# ---------------------------------------------------------------- web (real server, demo auth)
class Web:
    def __init__(self, monkeypatch):
        import server
        monkeypatch.setattr(server, "DEV_MODE", True)
        monkeypatch.setattr(server, "BOT_TOKEN", BOT_TOKEN, raising=False)
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

    def call(self, method, path, uid, body=None):
        path += ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=30)
        try:
            payload = json.dumps(body).encode() if body is not None else None
            headers = {"Content-Type": "application/json"} if payload is not None else {}
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            text = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return resp.status, json.loads(text)
        except ValueError:
            return resp.status, text

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


# ---------------------------------------------------------------- bot (fake CallbackQuery)
class FakeQuery:
    def __init__(self, uid, data):
        self.data = data
        self.from_user = SimpleNamespace(id=uid, first_name="Test", username=None)
        self.message = SimpleNamespace(chat_id=uid, message_id=900, chat=SimpleNamespace(id=uid))
        self.edits = []

    async def answer(self, *a, **k):
        return True

    async def edit_message_text(self, text, *a, **k):
        self.edits.append(text)
        return True


def tap(handler, uid, data):
    q = FakeQuery(uid, data)
    update = SimpleNamespace(callback_query=q, effective_user=q.from_user,
                             effective_chat=SimpleNamespace(id=uid), message=None)
    ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace(), chat_data={}, bot_data={})
    asyncio.run(handler(update, ctx))
    return q


def run(coro):
    return asyncio.run(coro)

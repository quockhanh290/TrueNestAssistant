"""Shared harness for the PHOTOINV acceptance tests (round 0).

Spec: .coord/photoinv/spec.md (main checkout D:/TrueNest/TrueNestAssistant).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only:
  bot = feat_intake.on_photo / bot.on_text / bot.on_callback with the fake
        Telegram objects of tests/test_flows.py, forwards shaped like
        python-telegram-bot 21.6 (forward_origin, as tests/acceptance/fwdfix);
  web = the real webapp/server.py Handler on 127.0.0.1 port 0 (demo auth,
        DEV_MODE patched on, as tests/acceptance/dataloss does).
Telegram's servers are faked at ONE boundary, urllib.request.urlopen:
getFile (GET query or POST JSON) and the file download both answer from
self.tg_files; every other URL raises. Nothing reaches the network, and the
tests do not care which helper (photos._get_file_path, api._telegram_api...)
the product uses to reach Telegram.
Every test gets a fresh temporary SQLite file (test_flows sets BOT_DB_PATH
under the temp folder) and a fresh PHOTO_DIR.
"""
import asyncio
import datetime
import hashlib
import http.client
import io
import json
import os
import random
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

_ROOT = Path(__file__).resolve().parents[3]
ROOT_DIR = str(_ROOT)
for _p in (str(_ROOT), str(_ROOT / "tests"), str(_ROOT / "webapp")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["LISTING_AI"] = "0"
os.environ.pop("R2_PHOTOS_ENABLED", None)

import test_flows as tf  # noqa: E402  (sets a temp BOT_DB_PATH before config is read)
from core import config  # noqa: E402
import db  # noqa: E402
from media import listing_photos  # noqa: E402

BOT_TOKEN = "777000:PHOTOINV-SECRET-TOKEN-do-not-leak"
CHANNEL = "Kênh BĐS"
TEXT_A = ("Cho thuê căn hộ 2PN 1WC Sơn Trà 12tr/tháng full nội thất, "
          "trống từ 20/10, thuê tối thiểu 1 tháng, cọc 1 tháng, pet allowed, "
          "liên hệ 0905123456")
TEXT_B = ("Cho thuê căn hộ 3PN 2WC Hải Châu 18tr/tháng full nội thất, "
          "trống từ 20/10, thuê tối thiểu 6 tháng, cọc 1 tháng, pet allowed, "
          "liên hệ 0905123456")
WAIT_S = 4.0      # how long a background download may take in a test


def jpeg_bytes(seed):
    """A small, valid, distinct JPEG for each seed (same seed -> same bytes)."""
    from PIL import Image
    rnd = random.Random(seed)
    img = Image.new("RGB", (64, 64))
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256))
                 for _ in range(64 * 64)])
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


class _Resp:
    def __init__(self, body, ctype):
        self._body = body
        self.status = 200
        self.headers = {"Content-Type": ctype}

    def read(self, *_a):
        return self._body

    def getcode(self):
        return 200

    def info(self):
        return self.headers

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


R2_BASE = "https://pub-photoinv-test.r2.dev"


class FakeNet:
    """Telegram + Cloudflare R2 behind urllib.request.urlopen, nothing else.

    tg_files: file_id -> bytes (missing: getFile fails). r2_objects: key -> bytes
    written by PUT; r2_fail=True makes every R2 call fail with HTTP 500.
    """

    def net_init(self):
        self.tg_files = {}
        self.tg_calls = []
        self.r2_objects = {}
        self.r2_calls = []
        self.r2_fail = False
        self._lock = threading.Lock()

    def r2_env(self, folder):
        """Environment that turns R2 on with a fake account (no real token)."""
        token_file = os.path.join(folder, "r2_token.txt")
        with open(token_file, "w", encoding="utf-8") as f:
            f.write("fake-r2-token")
        return {"R2_PHOTOS_ENABLED": "1", "R2_ACCOUNT_ID": "abc123def456",
                "R2_TOKEN_FILE": token_file, "R2_BUCKET": "truenest-images",
                "R2_PUBLIC_BASE": R2_BASE}

    def _fake_urlopen(self, url, data=None, timeout=None, **_kw):
        body = data
        verb = "PUT" if data is not None else "GET"
        if isinstance(url, urllib.request.Request):
            body = url.data if url.data is not None else data
            verb = url.get_method()
            url = url.full_url
        parsed = urlparse(str(url))
        if parsed.netloc == "api.cloudflare.com" and "/r2/buckets/" in parsed.path:
            key = parsed.path.split("/objects/", 1)[-1]
            with self._lock:
                self.r2_calls.append((verb, key))
            if self.r2_fail:
                raise urllib.error.HTTPError(str(url), 500, "r2 down", {}, None)
            if verb == "PUT":
                self.r2_objects[key] = body
                return _Resp(b"{}", "application/json")
            if key in self.r2_objects:
                return _Resp(b"", "application/octet-stream")
            raise urllib.error.HTTPError(str(url), 404, "no such key", {}, None)
        if parsed.netloc != "api.telegram.org":
            raise urllib.error.URLError(f"network blocked in test: {url}")
        if parsed.path.endswith("/getFile"):
            file_id = (parse_qs(parsed.query).get("file_id") or [None])[0]
            if file_id is None and body:
                try:
                    file_id = json.loads(body.decode("utf-8")).get("file_id")
                except (ValueError, AttributeError):
                    file_id = parse_qs(body.decode("utf-8")).get("file_id", [None])[0]
            with self._lock:
                self.tg_calls.append(("getFile", file_id))
            if file_id not in self.tg_files:
                return _Resp(json.dumps({"ok": False, "error_code": 400,
                                         "description": "Bad Request: wrong file_id"}).encode(),
                             "application/json")
            return _Resp(json.dumps({"ok": True, "result": {
                "file_id": file_id, "file_unique_id": "u" + file_id,
                "file_size": len(self.tg_files[file_id]),
                "file_path": f"photos/{file_id}.jpg"}}).encode(), "application/json")
        if "/file/bot" in parsed.path:
            file_id = parsed.path.rsplit("/", 1)[-1][:-len(".jpg")]
            with self._lock:
                self.tg_calls.append(("download", file_id))
            if file_id not in self.tg_files:
                raise urllib.error.HTTPError(str(url), 404, "not found", {}, None)
            return _Resp(self.tg_files[file_id], "image/jpeg")
        raise urllib.error.URLError(f"unexpected Telegram call in test: {url}")

    def downloads(self, file_id):
        with self._lock:
            return sum(1 for kind, fid in self.tg_calls
                       if kind == "download" and fid == file_id)


class Net(FakeNet):
    """FakeNet for pytest-style tests."""

    def __init__(self):
        self.net_init()

    def tg_photo(self, file_id, seed=None):
        self.tg_files[file_id] = jpeg_bytes(seed if seed is not None else file_id)
        return file_id


class PhotoInvCase(FakeNet, tf.LinhFlowTest):
    """LinhFlowTest + fake Telegram file servers + the real webapp server."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.photo_dir = tempfile.mkdtemp(prefix="photoinv_photos_")
        self._env = patch.dict(os.environ, {"PHOTO_DIR": self.photo_dir,
                                            "BOT_TOKEN": BOT_TOKEN,
                                            "TELEGRAM_BOT_TOKEN": BOT_TOKEN})
        self._env.start()
        self.net_init()
        self._p_cfg = patch.object(config, "BOT_TOKEN", BOT_TOKEN)
        self._p_cfg.start()
        self._p_urlopen = patch("urllib.request.urlopen", self._fake_urlopen)
        self._p_urlopen.start()
        import server
        self.server_mod = server
        self._p_dev = patch.object(server, "DEV_MODE", True)
        self._p_tok = patch.object(server, "BOT_TOKEN", BOT_TOKEN)
        self._p_dev.start()
        self._p_tok.start()
        self._srv = None
        self._thread = None
        self._origin_id = 0
        self._fwd_clock = 1_900_000_000.0

    async def asyncTearDown(self):
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()
            self._thread.join(timeout=5)
        self._p_tok.stop()
        self._p_dev.stop()
        self._p_urlopen.stop()
        self._p_cfg.stop()
        self._env.stop()
        await super().asyncTearDown()
        shutil.rmtree(self.photo_dir, ignore_errors=True)

    # -- fake Telegram -------------------------------------------------
    def tg_photo(self, file_id, seed=None):
        self.tg_files[file_id] = jpeg_bytes(seed if seed is not None else file_id)
        return file_id

    # -- sending, shaped like production --------------------------------
    def _origin(self):
        self._origin_id += 1
        when = self._fwd_clock - 3600
        return SimpleNamespace(
            type="channel", chat=SimpleNamespace(title=CHANNEL),
            date=datetime.datetime.fromtimestamp(when, tz=datetime.timezone.utc),
            message_id=self._origin_id)

    async def fwd_album(self, uid, file_ids, caption, mg_id="mg1"):
        for fid in file_ids:
            self.tg_files.setdefault(fid, jpeg_bytes(fid))
        origin = self._origin()
        for i, fid in enumerate(file_ids):
            msg = self._msg(uid, photo_ids=[fid],
                            caption=caption if i == 0 else None,
                            media_group_id=mg_id)
            msg.forward_origin = origin
            await tf.feat_intake.on_photo(tf.MockUpdate(message=msg), self.ctx(uid))
        await self.drain()

    async def typed_post(self, uid, text, file_ids):
        """Typed text, then single photos, then the collection buffer flushes."""
        for fid in file_ids:
            self.tg_files.setdefault(fid, jpeg_bytes(fid))
        await self.text(uid, text)
        for fid in file_ids:
            await self.photo(uid, fid)
        await self.fire_flush(uid)

    def confirming_id(self, uid):
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, f"no draft waiting for Lưu: {self.texts()[-4:]}")
        return cfm["listing_id"]

    async def save(self, uid, listing_id):
        await self.cb(uid, f"cfm:save:{listing_id}")

    async def wait_until(self, cond, timeout=WAIT_S):
        """Poll with the real event loop so background tasks and threads run."""
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while loop.time() < end:
            if cond():
                return True
            await self._real_sleep(0.02)
        return bool(cond())

    # -- what is stored ---------------------------------------------------
    def entries(self, listing_id):
        return listing_photos.list_entries(db.get_listing(listing_id))

    def stored_urls(self, listing_id):
        return [e.get("web_url") for e in self.entries(listing_id)]

    def all_have_web_url(self, listing_id):
        es = self.entries(listing_id)
        return bool(es) and all(e.get("web_url") for e in es)

    def hash_keys(self, listing_id):
        return dict(db.get_listing(listing_id).get("photo_hashes") or {})

    # -- web ----------------------------------------------------------------
    def _port(self):
        if self._srv is None:
            srv = self.server_mod
            self._srv = srv.Server(("127.0.0.1", 0), srv.Handler)
            self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
            self._thread.start()
        return self._srv.server_address[1]

    def _request(self, method, path, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self._port(), timeout=30)
        try:
            conn.request(method, path, headers=headers or {})
            resp = conn.getresponse()
            return resp.status, resp.getheader("Content-Type") or "", resp.read()
        finally:
            conn.close()

    def api(self, path, uid):
        """GET an authenticated broker route as `uid` (demo auth)."""
        path += ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"
        status, _ctype, body = self._request("GET", path)
        text = body.decode("utf-8", "replace")
        try:
            return status, json.loads(text), text
        except ValueError:
            return status, None, text

    def browser_get(self, url):
        """What an <img src=url> does: plain GET, no initData header, no demo."""
        parsed = urlparse(url)
        if parsed.scheme in ("http", "https") and parsed.hostname not in ("127.0.0.1", "localhost"):
            raise AssertionError(f"photo URL points off this server: {url}")
        path = parsed.path + (("?" + parsed.query) if parsed.query else "")
        return self._request("GET", path)

    def api_photos(self, listing_id, uid):
        status, data, text = self.api(f"/api/listing/{listing_id}", uid)
        self.assertEqual(status, 200, text[:300])
        return data.get("photos") or [], text


def sha(data):
    return hashlib.sha256(data).hexdigest()

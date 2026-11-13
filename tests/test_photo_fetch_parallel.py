"""Photo work after the 07/11 measurements (owner popup 07/11):
- the duplicate check only hashes: no local file, no R2 copy;
- a photo hashed for the duplicate check is not downloaded again at save;
- getFile retries after a timeout instead of losing the photo;

Run: PYTHONUTF8=1 python -m pytest tests/test_photo_fetch_parallel.py -q -p no:cacheprovider
"""
import asyncio
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("BOT_DB_PATH", os.path.join(
    tempfile.mkdtemp(prefix="photofetch_"), "scratch.db"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from media import photos  # noqa: E402


def _jpeg():
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover
        return b"\xff\xd8\xff\xe0" + b"0" * 2000
    out = io.BytesIO()
    Image.new("RGB", (64, 48), (120, 30, 200)).save(out, "JPEG")
    return out.getvalue()


class FetchAndHash(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        photos._fetch_cache.clear()
        self.calls = {"getfile": 0, "download": 0, "local": 0, "r2": 0}
        data = _jpeg()

        def getfile(file_id, token):
            self.calls["getfile"] += 1
            return "photos/x.jpg"

        def download(path, token):
            self.calls["download"] += 1
            return data

        def local(data, ext):
            self.calls["local"] += 1
            return "/photos/a.jpg"

        def r2(local_url):
            self.calls["r2"] += 1
            return "https://r2.example/a.jpg"

        self._p = [patch.object(photos, "_get_file_path", getfile),
                   patch.object(photos, "_download_file", download),
                   patch.object(photos, "_store_local_photo", local),
                   patch.object(photos, "_r2_url_for_local", r2),
                   patch.object(photos, "R2_ENABLED", True)]
        for p in self._p:
            p.start()

    def tearDown(self):
        for p in self._p:
            p.stop()
        photos._fetch_cache.clear()

    async def test_duplicate_check_stores_nothing(self):
        await photos.photo_hashes("f1", "tok")
        self.assertEqual((self.calls["local"], self.calls["r2"]), (0, 0), self.calls)
        self.assertEqual(self.calls["download"], 1)

    async def test_save_after_hash_downloads_once(self):
        d1, p1 = await photos.photo_hashes("f2", "tok")
        url, d2, p2 = await photos.upload_photo("f2", "tok")
        self.assertEqual(url, "https://r2.example/a.jpg")
        self.assertEqual((d1, p1), (d2, p2))
        self.assertEqual((self.calls["getfile"], self.calls["download"]), (1, 1), self.calls)
        self.assertNotIn("f2", photos._fetch_cache)   # stored photo leaves the cache

    async def test_cache_is_bounded(self):
        for i in range(photos._FETCH_CACHE_LIMIT + 5):
            await photos.photo_hashes("g%d" % i, "tok")
        self.assertEqual(len(photos._fetch_cache), photos._FETCH_CACHE_LIMIT)


class GetFileRetry(unittest.TestCase):
    def test_timeout_then_success(self):
        attempts = []

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def urlopen(url, timeout):
            attempts.append(timeout)
            if len(attempts) < 3:
                raise TimeoutError("timed out")
            return Resp(b'{"ok": true, "result": {"file_path": "photos/y.jpg"}}')

        with patch("urllib.request.urlopen", urlopen):
            self.assertEqual(photos._get_file_path("fid", "tok"), "photos/y.jpg")
        self.assertEqual(len(attempts), 3)
        self.assertTrue(all(t <= 6 for t in attempts), attempts)

    def test_gives_up_after_three(self):
        def urlopen(url, timeout):
            raise TimeoutError("timed out")

        with patch("urllib.request.urlopen", urlopen):
            self.assertIsNone(photos._get_file_path("fid", "tok"))


class ParallelStore(unittest.IsolatedAsyncioTestCase):
    async def test_store_runs_several_at_once_and_keeps_order(self):
        from media import photo_store
        live = {"now": 0, "peak": 0}
        entries = [{"id": "e%d" % i, "telegram_file_id": "t%d" % i} for i in range(10)]

        async def store_entry(listing_id, entry_id, file_id, token, retry):
            live["now"] += 1
            live["peak"] = max(live["peak"], live["now"])
            await asyncio.sleep(0.01)
            live["now"] -= 1
            return entry_id != "e3"

        with patch.object(photo_store.db, "get_listing", lambda _id: {"id": _id}),                 patch.object(photo_store.listing_photos, "list_entries", lambda _l: entries),                 patch.object(photo_store, "_store_entry", store_entry):
            res = await photo_store.store_new_photos("L1", "tok")
        self.assertEqual(res, [e["id"] != "e3" for e in entries])
        self.assertGreater(live["peak"], 1)
        self.assertLessEqual(live["peak"], photo_store.STORE_PARALLEL)


if __name__ == "__main__":
    unittest.main()
